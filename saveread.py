#!/usr/bin/env python3
"""
Game Save Manager 15.9.0: looks INSIDE saves. How far is each copy of a game's save, which one is furthest, and one way to show
copies next to each other (furthest, restore, "changed in two places", keep in step). settles() (15.9.0) may name the save to keep when
both devices changed it (ConflictPolicy Furthest); which readers may do that stands in SETTLES.

    python savemanager.py furthest                 every game whose copies differ: which one is furthest
    python savemanager.py furthest "Zelda"         one game: all its copies and versions; you may choose one to use

Everything that compares only reads. A date or a size never decides: a copied old save has a new date. A copy is called furthest
only when nothing read from it is lower than in any other copy; more play time but fewer hearts is "not sure". What is known
about each game's save is in docs/SAVE_FORMATS.md. A new game = one function read_...() and one line in READERS.
"""
import hashlib
import json
import re
import struct
import textwrap
import zlib

import gameids
import memcards
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BIGGEST = 24 * 1024 * 1024                 # a larger file is not read for progress
SV_PAD = bytes.fromhex("A092D10607DB32A1AE01F5C51E844FE353CA37F4A7B04DA018B7C297DA5F532B75FA4816F8D48A6F6105F4E2FD04B5A30FFC4492CB32E61BB9B12E01B0565336D2D1503DDE5B2E0E52FDDF2F7BCA6350A4675D2317C052E1A6307C2BB670365B2A276933F5637B363F269BA3ED7A5300A448B3509E14A052DE7E102B1B776E")
TIME_NAME = re.compile(r"^(?:my|m_|f|n)?_?(?:total|game|overall)?_?(?:play_?time|time_?played|played_?time)_?(?:total)?_?(?:in)?_?"
                       r"(?:sec|secs|seconds|s)?_?\d*$", re.I)


def hours(seconds):
    seconds = int(seconds)
    return f"{seconds // 3600}:{seconds % 3600 // 60:02} h"


def fact(label, number, shown=None):
    """One thing read from a save. number: higher = further (None = only shown)."""
    return {"label": label, "number": number, "shown": str(number if shown is None else shown)}


READ_ONCE = None                           # 15.9.0: {path: bytes} while settles() works: the readers and the slots share what was read


def load(files, name):
    path, kept = files.get(name), READ_ONCE

    if kept is not None and path in kept:
        return kept[path]

    data = path.read_bytes() if path is not None and path.stat().st_size <= BIGGEST else None

    if kept is not None and path is not None:
        kept[path] = data

    return data


# ---------------------------------------------------------------- one game each (docs/SAVE_FORMATS.md)
def slots_echoes(files):
    """{slot: its facts}, the slots in use."""
    data, slots = load(files, "save.meta") or b"", {}

    for number, found in enumerate(re.finditer(rb"Sm\x01\0", data), start=1):
        at = found.start()

        if at + 208 <= len(data) and struct.unpack_from("<I", data, at + 0x18)[0]:
            place = data[at + 0x30:at + 0x70].split(b"\0")[0].decode("utf-8", "replace")
            hearts, start = data[at + 0x26], place.startswith("OP_")      # 15.6.0: in the opening Link has 20 hearts; that is the start, not the end
            slots[f"slot {number}"] = [fact("Hearts", 0 if start else hearts, f"{hearts} (only the opening)" if start else None), fact("Place", None, place)]

    return slots


def read_echoes(files):
    return max(slots_echoes(files).values(), key=lambda facts: facts[0]["number"], default=None)


def unpack(data, at=0, depth=0):
    """MessagePack (Kirby): (value, where the next one starts)."""
    if depth > 60:
        raise ValueError("too deep")

    code = data[at]
    at += 1

    def many(count, at, pairs):
        found = {} if pairs else []

        for _ in range(count):
            value, at = unpack(data, at, depth + 1)

            if pairs:
                inner, at = unpack(data, at, depth + 1)
                found[str(value) if isinstance(value, (list, dict)) else value] = inner
            else:
                found.append(value)

        return found, at

    if code < 0x80:
        return code, at
    if code >= 0xe0:
        return code - 256, at
    if code < 0xa0:
        return many(code & 15, at, code < 0x90)
    if code < 0xc0:
        return data[at:at + (code & 31)].decode("utf-8", "replace"), at + (code & 31)
    if code in (0xc0, 0xc2, 0xc3):
        return {0xc0: None, 0xc2: False, 0xc3: True}[code], at

    plain = {0xca: ">f", 0xcb: ">d", 0xcc: ">B", 0xcd: ">H", 0xce: ">I", 0xcf: ">Q", 0xd0: ">b", 0xd1: ">h", 0xd2: ">i", 0xd3: ">q"}

    if code in plain:
        return struct.unpack_from(plain[code], data, at)[0], at + struct.calcsize(plain[code])

    width = {0xc4: 1, 0xc5: 2, 0xc6: 4, 0xd9: 1, 0xda: 2, 0xdb: 4, 0xdc: 2, 0xdd: 4, 0xde: 2, 0xdf: 4}.get(code)

    if width is None:
        raise ValueError(hex(code))

    length, at = int.from_bytes(data[at:at + width], "big"), at + width

    if code >= 0xdc:
        return many(length, at, code >= 0xde)

    return (data[at:at + length].decode("utf-8", "replace") if code >= 0xd9 else data[at:at + length]), at + length


def read_kirby(files):
    data, found = load(files, "file0"), {}
    names = {"ClearPercentCache": "Percent", "ClearedStoryStageKindMax": "Story stage"}

    def keep(key, value):
        if key in names:
            if isinstance(value, dict):
                value = next((v for v in value.values() if isinstance(v, (int, float)) and not isinstance(v, bool)), None)

            if isinstance(value, (int, float)):
                found[key] = max(value, found.get(key, 0))

    def walk(value):
        if isinstance(value, dict):
            if isinstance(value.get(1), str) and 4 in value:                  # {1: name, 4: value}
                keep(value[1], value[4])

            for key, inner in value.items():
                keep(key, inner)
                walk(inner)
        elif isinstance(value, list):
            for inner in value:
                walk(inner)

    if data:
        walk(unpack(data)[0])

    return [fact(label, found[key], f"{found[key]:.4g}") for key, label in names.items() if key in found]


def read_rabbids(files):
    found = [int(n) for name in files if name.upper().endswith(".SAVE")
             for n in re.findall(rb'"myMaxChapterCompletedCount"\s*:\s*(\d+)', load(files, name) or b"")]
    return found and [fact("Chapters done", max(found))]


def read_sparks(files):
    name = next((n for n in files if n.endswith("SHK_Metadata.SAVE")), None)
    data, facts = load(files, name) if name else None, []

    if not data:
        return None

    text = zlib.decompressobj().decompress(data[4:], BIGGEST)
    found = lambda pattern: [float(n) for n in re.findall(pattern, text)]
    times = [t / 1000 for t in found(rb"myPlayTime = \{ myMilliseconds = l?(\d+)")]

    if times:
        facts.append(fact("Play time", max(times), hours(max(times))))

    for label, word in (("Main quests", rb"MainQuests"), ("Side quests", rb"SideQuests"), ("Memories", rb"EchoMemories")):
        done = found(rb"my" + word + rb"CompletionRatio = ([\d.]+)")

        if done:
            facts.append(fact(label, max(done), f"{max(done) * 100:.0f}%"))

    return facts


def dread_slot(data):
    here = {}

    for key in ("PlayTime", "ITEM_MAX_LIFE"):                                   # name, zero byte, 8 bytes, the value
        at = data.find(key.encode() + b"\0")

        if at >= 0 and at + len(key) + 13 <= len(data):
            here[key] = struct.unpack_from("<f", data, at + len(key) + 9)[0]

    return here


def dread_facts(best):
    facts = [fact("Play time", best["PlayTime"], hours(best["PlayTime"]))] if best else []
    return facts + ([fact("Energy", best["ITEM_MAX_LIFE"], f"{best['ITEM_MAX_LIFE']:g}")] if 0 < best.get("ITEM_MAX_LIFE", 0) < 5000 else [])


def read_dread(files):
    best = {}

    for name in files:
        if name.endswith("common.bmssv"):
            here = dread_slot(load(files, name) or b"")

            if best.get("PlayTime", 0) < here.get("PlayTime", 0) < 4e6:
                best = here

    return dread_facts(best)


def read_kart(files):
    data = load(files, "userdata.dat")

    if not data or len(data) < 0x760:
        return None

    cups = data[0x710:0x760]
    return [fact("Cup trophies", sum(1 for b in cups if b in (1, 2, 3))), fact("Gold trophies", cups.count(3)),
            fact("Gold star cups", data[0x610:0x660].count(3))]


def read_scarlet(files):
    """Pokemon Scarlet / Violet: blocks scrambled with their own key. Only trusted when the whole file reads without an error."""
    raw = load(files, "main")

    if not raw or len(raw) < 1000:
        return None

    size, played, at = len(raw) - 32, b"", 0
    pad = (SV_PAD * (size // len(SV_PAD) + 1))[:size]
    data = (int.from_bytes(raw[:size], "little") ^ int.from_bytes(pad, "little")).to_bytes(size, "little")
    widths = {3: 1, 8: 1, 9: 2, 10: 4, 11: 8, 12: 1, 13: 2, 14: 4, 15: 8, 16: 4, 17: 8}

    def step(seed):
        seed ^= (seed << 2) & 0xffffffff
        seed ^= seed >> 15
        return seed ^ ((seed << 13) & 0xffffffff)

    while at < size:
        key = seed = struct.unpack_from("<I", data, at)[0]
        at, count = at + 4, 0

        for _ in range(bin(key).count("1")):
            seed = step(seed)

        def one():
            nonlocal seed, count
            value = (seed >> (count * 8)) & 255
            count += 1

            if count == 4:
                seed, count = step(seed), 0

            return value

        def length_here():
            return struct.unpack_from("<I", data, at)[0] ^ (one() | one() << 8 | one() << 16 | one() << 24)

        kind = data[at] ^ one()
        at += 1

        if kind in (1, 2, 3):
            continue

        if kind == 4:
            length, at = length_here(), at + 4
        elif kind == 5:
            length = length_here()
            length, at = length * widths[data[at + 4] ^ one()], at + 5
        else:
            length = widths[kind]

        if length > size - at:
            raise ValueError("not read to the end")

        if key == 0xEDAFF794:
            played = bytes(data[at + i] ^ one() for i in range(length))

        at += length

    if len(played) < 4:
        return None

    hour, minute = struct.unpack_from("<HH", played)
    return [fact("Play time", hour * 3600 + minute * 60, f"{hour}:{minute:02} h")]


def read_bloodborne(files):
    times = [struct.unpack_from("<I", data, 8)[0] / 1000 for name in files if re.search(r"userdata000\d$", name)
             for data in [load(files, name)] if data and len(data) > 12]
    times = [t for t in times if 0 < t < 4e6]
    return times and [fact("Play time", max(times), hours(max(times)))]


def lttp_slot(part):
    """(crystals, pendants, hearts) of one slot of 0x500 bytes, or None when it is not in use."""
    bits = lambda value: bin(value).count("1")
    used = len(part) == 0x500 and part[0x3e5:0x3e7] == b"\xaa\x55"
    return (bits(part[0x37a] & 127), bits(part[0x374] & 7), part[0x36c] / 8) if used else None


def lttp_facts(crystals, pendants, hearts):
    return [fact("Crystals", crystals), fact("Pendants", pendants), fact("Hearts", hearts, f"{hearts:g}")]


def read_lttp(files):
    for name, path in files.items():
        data = load(files, name) if path.stat().st_size <= 32768 else b""
        found = [slot for slot in (lttp_slot(data[at:at + 0x500]) for at in (0, 0x500, 0xa00)) if slot]

        if found:
            return lttp_facts(*max(found))

    return None


def slots_minish(files):
    """{slot: its facts}, the slots in use (or deleted: they look the same)."""
    for name, path in files.items():
        data = (load(files, name) or b"")[:8192] if path.stat().st_size <= 140000 else b""

        if data and b"AGBZELDA" not in data:                 # some emulators keep every 8 bytes the other way round
            data = b"".join(data[i:i + 8][::-1] for i in range(0, len(data), 8))

        if len(data) == 8192 and b"AGBZELDA" in data:
            return {f"slot {number}": [fact("Hearts", data[at + 0xab] / 8, f"{data[at + 0xab] / 8:g}")]
                    for number, at in enumerate((0x80, 0x580, 0xa80), start=1) if data[at + 0xab] not in (0, 255)}

    return {}


def read_minish(files):
    return max(slots_minish(files).values(), key=lambda facts: facts[0]["number"], default=None)


# ---------------------------------------------------------------- whole families of games
def table_value(data, key, end):
    """The value beside this fingerprint in the table of pairs from 0x28 to `end` (the last one counts), or None. Searched, not unpacked:
    15.9.0, a save of 20 MB took more than a second."""
    word, at = struct.pack("<I", key), data.rfind(struct.pack("<I", key), 0x28, end)

    while at >= 0 and (at - 0x28) % 8:                       # found across two numbers, or as a value
        at = data.rfind(word, 0x28, at + 3)

    return struct.unpack_from("<I", data, at + 4)[0] if at >= 0 else None


def zelda_slot(data):
    """(play time, most health) of one progress.sav, or None."""
    if data[:4] != b"\4\3\2\1" or len(data) < 48:
        return None

    size = min(struct.unpack_from("<I", data, 8)[0], len(data))
    end = 0x28 + max(0, size - 0x28) // 8 * 8
    time, life = table_value(data, 0xE573F564, end), table_value(data, 0xFBE01DA1, end)      # Playtime, PlayerStatus.MaxLife
    return (time, life) if time is not None and time < 4e7 else None


def zelda_facts(time, life):
    return [fact("Play time", time, hours(time))] + ([fact("Hearts", life / 4, f"{life / 4:g}")] if life and life <= 160 else [])


def read_zelda_table(files):
    """Ocarina of Time (Switch 2, Longshot) and Tears of the Kingdom: <slot>/progress.sav is a list of (fingerprint of a name, value)."""
    best = None

    for name in files:
        if name.split("/")[-1] == "progress.sav":
            here = zelda_slot(load(files, name) or b"")

            if here and (best is None or here[0] > best[0]):
                best = here

    return zelda_facts(*best) if best else None


def sfo(data):
    """The text fields of a PSP / PS3 / PS4 PARAM.SFO."""
    if data[:4] != b"\0PSF":
        return {}

    keys, values, count = struct.unpack_from("<III", data, 8)
    found = {}

    for i in range(min(count, 100)):
        key, kind, length, _, where = struct.unpack_from("<HHIII", data, 20 + i * 16)

        if kind == 0x204:
            name = data[keys + key:].split(b"\0")[0].decode("utf-8", "replace")
            found[name] = data[values + where:values + where + length].rstrip(b"\0").decode("utf-8", "replace")

    return found


def read_sfo(files):
    """Each save folder whose text (what the console shows) names its play time or level."""
    facts = []

    for name in sorted(files):
        if name.upper().split("/")[-1] != "PARAM.SFO":
            continue

        info = sfo(load(files, name) or b"")
        text = " ".join(info.get(k, "") for k in ("SAVEDATA_TITLE", "SUB_TITLE", "SAVEDATA_DETAIL", "DETAIL"))
        folder = name.split("/")[-2] if "/" in name else ""
        title = (" ".join(info.get("TITLE", "").split())[:26] or folder) + (f" [{folder[-8:]}]" if folder else "")
        time = re.search(r"(?<![\d:/.])(\d{1,3}):([0-5]\d)(?::([0-5]\d))?(?![\d:])", text) if re.search(r"(?i)time|play|clear", text) else None
        level = re.search(r"(?i)\b(?:lv|lvl|level)\.?\s*:?\s*(\d{1,3})\b", text)

        if time:
            seconds = int(time[1]) * 3600 + int(time[2]) * 60 + int(time[3] or 0)
            facts.append(fact(f"{title} time", seconds, hours(seconds)))

        if level:
            facts.append(fact(f"{title} level", int(level[1])))

    return facts


def times_in_json(data):
    found, todo = [], [(json.loads(data.decode("utf-8-sig")), 0)]

    while todo:
        value, depth = todo.pop()
        inner = value.values() if isinstance(value, dict) else value

        if isinstance(value, dict):
            found += [v for k, v in value.items() if isinstance(v, (int, float)) and not isinstance(v, bool) and TIME_NAME.match(str(k))]

        if depth < 8:
            todo += [(v, depth + 1) for v in inner if isinstance(v, (dict, list))]

    return found


def times_in_unreal(data):
    forms, found = {b"Float": "<f", b"Double": "<d", b"Int": "<i", b"Int64": "<q", b"UInt32": "<I"}, []

    for hit in re.finditer(rb"([\x20-\x7e]{3,60})\0.\0\0\0(Float|Double|Int|Int64|UInt32)Property\0", data, re.S):
        if TIME_NAME.match(hit[1].decode()) and hit.end() + 17 <= len(data):     # size (4), index (4), a zero byte, the value
            found.append(struct.unpack_from(forms[hit[2]], data, hit.end() + 9)[0])

    return found


def read_named_time(files):
    """JSON and Unreal Engine saves that hold the play time under a plain name (PlayTime, TotalPlayTimeSeconds ...)."""
    times = []

    for path in list(files.values())[:200]:
        if path.suffix.lower() in (".png", ".jpg", ".dds", ".bak", ".log") or not 2 < path.stat().st_size <= BIGGEST:
            continue

        with open(path, "rb") as f:
            start = f.read(16)

        try:
            if start.startswith(b"GVAS"):
                times += times_in_unreal(path.read_bytes())
            elif start.lstrip(b"\xef\xbb\xbf \r\n\t")[:1] in (b"{", b"["):
                times += times_in_json(path.read_bytes())
        except (ValueError, RecursionError, struct.error):
            continue

    times = [t for t in times if 0 < t < 1e9]                                # also leaves out "not a number"
    return times and [fact("Play time", max(times), hours(max(times)))]


# (title ID or words in the name, reader, True = a good guess, said as "probably")
READERS = [("01008CF01BAAC000", read_echoes, False), ("01004D300C5AE000", read_kirby, False), ("010067300059A000", read_rabbids, False),
           ("0100317013770000", read_sparks, False), ("010093801237C000", read_dread, False), ("0100152000022000", read_kart, False),
           ("0100A3D008C5C000", read_scarlet, False), ("01008F6008C5E000", read_scarlet, False), ("bloodborne", read_bloodborne, True),
           ("link to the past", read_lttp, False), ("minish cap", read_minish, False)]
PROGRESS_FORMAT = 2                        # 16.0: one higher whenever a reader (here or in memcards.py) says something else than before: what is remembered of old versions is read again
FAMILIES = [(read_zelda_table, False), (read_sfo, True), (read_named_time, True)]
DAMAGED = (OSError, ValueError, IndexError, KeyError, struct.error, zlib.error, TypeError, RecursionError, OverflowError)


def read(files, title="", name=""):
    """{"facts": [...], "guess": bool, "by": the reader} of one copy ({relative name: Path}), or None when nothing could be read. A memory
    card also has "unread": {game: (kind of progress, fingerprints)}, see memcards.facts, and "saves": every save by itself, see memcards.each_save."""
    what = f"{title} {name}".lower()

    try:
        found = memcards.saves(files)                        # 16.0: read once for both
        card = memcards.facts(files, found) if found is not None else None
        each = memcards.each_save(files, found) if card else None
    except (OSError, ValueError, IndexError, KeyError, struct.error, TypeError, OverflowError):
        card = None

    if card:
        return {"facts": card[0], "guess": True, "unread": card[1], "saves": each, "by": memcards.facts}

    for reader, guess in [(reader, guess) for key, reader, guess in READERS if key.lower() in what] or FAMILIES:
        try:
            facts = reader(files)
        except DAMAGED:
            facts = None                                    # a damaged save or a newer layout: "cannot be read", never a crash

        if facts:
            return {"facts": facts, "guess": guess, "by": reader}

    return None


def card_names(sm):
    return lambda code: gameids.name_of(sm, code[:4] if len(code) == 6 else code)[0]


def read_game(sm, game, files):
    memcards.NAME = card_names(sm)
    return read(files, str(game.get("SwitchTitleID") or ""), f"{game.get('Name', '')} {sm.also_known(game)}")


def numbers(reading):
    return {f["label"]: f["number"] for f in (reading or {}).get("facts", []) if f["number"] is not None}


def judge(readings):
    """(number of the furthest copy or None, why). A copy must be at least as far as every other in everything that was read."""
    sides = [numbers(r) for r in readings]

    if len(sides) < 2 or not all(sides):
        return None, "progress could not be read in every copy"

    labels = list(dict.fromkeys(label for side in sides for label in side))
    value = lambda side, label: side.get(label, -1)
    top = [n for n, side in enumerate(sides) if all(value(side, l) >= value(other, l) for other in sides for l in labels)]

    for one, other in ((a, b) for a in top for b in range(len(sides)) if a != b):
        first, second = (readings[n].get("unread", {}) for n in (one, other))
        clash = next((game for game in first if game in second and (first[game][0] != second[game][0] or (
            sides[one].get(game) == sides[other].get(game) and second[game][1] - first[game][1]))), None)

        if clash:                                            # 15.6.0: a card with a further game A never hides another game B
            return None, f"{clash.split(' [')[0]} is not the same in them, and how far that game is cannot be read"

    if len(top) > 1:
        return None, "the furthest copies read the same (" + ", ".join(str(n + 1) for n in top) + ")"

    if not top:
        return None, "one copy has more of one thing, another more of something else"

    shown = lambda n, label: next((f["shown"] for f in readings[n]["facts"] if f["label"] == label), "nothing")
    second = max((n for n in range(len(sides)) if n != top[0]), key=lambda n: [value(sides[n], l) for l in labels])
    higher = [l for l in labels if value(sides[top[0]], l) > value(sides[second], l)][:2]
    name = lambda label: label.split(" [")[0] if " [" in label else label.lower()
    return top[0], ", ".join(f"{name(l)} {shown(top[0], l)} against {shown(second, l)}" if l in sides[second] else f"{name(l)} is only there" for l in higher)


def save_name(label):
    """A game on a card as it is shown. A game called by its ID gets its name here when memcards.NAME knows it by now."""
    name, _, code = label.partition(" [")
    return memcards.NAME(name) or name if name == code[:-1] else name


def card_saves(readings):
    """
    16.0: every save on the memory cards of two or more copies, side by side: [{"game", "label": 'Parasite Eve save 2', "each": the save in each copy, None =
    not on that card (memcards.each_save), "several": one of the cards has more than one save of that game}]. [] when they are no cards.
    """
    cards = [(reading or {}).get("saves") for reading in readings]

    if None in cards:
        return []

    games, rows = {}, []

    for key in sorted({key for card in cards for key in card}):
        games.setdefault(next(card[key]["game"] for card in cards if key in card), []).append(key)

    for game, keys in sorted(games.items()):
        several = any(sum(key in card for key in keys) > 1 for card in cards)
        rows += [{"game": game, "label": save_name(game) + (f" save {n}" if len(keys) > 1 else ""), "each": [card.get(key) for card in cards], "several": several}
                 for n, key in enumerate(keys, start=1)]

    return rows


def saves_there(mine, theirs):
    """16.0: ["Parasite Eve save 2 is only there"]: the saves that a card has more, or that are further on it, than this one. Of a game that this card does not have at
    all, further_there says it itself."""
    known, have, more = {save["digest"] for save in (mine.get("saves") or {}).values()}, mine.get("unread", {}), []

    for row in card_saves([mine, theirs]):
        here, there = row["each"]

        if there and row["game"] in have and there["digest"] not in known:
            if not here:
                more.append(f"{row['label']} is only there")
            elif there["kind"] == here["kind"] and there["number"] > here["number"]:
                more.append(f"{row['label']} {there['short']} against {here['short']} here")

    return more


def further_there(sm, game, here, there):
    """
    15.9.1: what is further in the save on the NAS (there) than in the one of this device (here), both {relative name: Path}: a text, or ""
    when nothing is, or when it cannot be read. For a device without a sync history, whose newer date says nothing. One thing is enough
    (one game on a memory card, one slot): that one would be lost, however far the rest is. It never chooses, so a guess counts too.
    """
    # not read_game: see _settles
    mine, theirs = (read(files, str(game.get("SwitchTitleID") or ""), str(game.get("Name") or "")) for files in (here, there))

    if not mine or not theirs or mine["by"] is not theirs["by"] or odd(sm, here, there):
        return ""

    ours, other = numbers(mine), numbers(theirs)
    kind = lambda reading, label: reading.get("unread", {}).get(label, ("",))[0]      # a card: a play time says nothing against a percent
    more = [label for label in other if other[label] > ours.get(label, -1) and (label not in ours or kind(mine, label) == kind(theirs, label))]
    shown = lambda reading, label: next(f["shown"] for f in reading["facts"] if f["label"] == label)
    name = lambda label: label.split(" [")[0] if " [" in label else label.lower()
    more = [f"{name(label)} {shown(theirs, label)} against {shown(mine, label)} here" if label in ours else f"{name(label)} is only there"
            for label in more] or saves_there(mine, theirs)      # 16.0: the best save of a game hid a second one
    text = ", ".join(more[:2]) + (f" and {len(more) - 2} more" if len(more) > 2 else "")
    return ("probably " if mine["guess"] or theirs["guess"] else "") + f"further ({text})" if more else ""


def further_here(sm, game, here, there):
    """
    16.0: can both saves be read, and is the one of this device (here) further in everything than the one on the NAS (there)? A guess counts: its date says so too. But
    a reader that knows only the highest play time saw 41 hours against 40 and not that the second slot of 30 hours was missing here: no file may be missing, no file with a
    play time of its own may be lower, and nothing else may be lost.
    """
    what = str(game.get("SwitchTitleID") or ""), str(game.get("Name") or "")
    mine, theirs = (read(files, *what) for files in (here, there))

    if not mine or not theirs or mine["by"] is not theirs["by"] or odd(sm, here, there) or judge([mine, theirs])[0] != 0 or saves_there(mine, theirs):
        return False

    if any(name not in here for name in there if not NO_PROGRESS.search(name)) or lost(sm, game, there, here):
        return False

    timed = {name: read_named_time({name: path}) for name, path in there.items()} if mine["by"] is read_named_time and len(there) < 200 else {}
    return all((read_named_time({name: here[name]}) or [{"number": -1}])[0]["number"] >= facts[0]["number"] for name, facts in timed.items() if facts and name in here)


def by_game(readings):
    """Memory cards hold many games: [(game, [numbers of the copies that are furthest in it], what it says there)], only where they differ."""
    sides, rows = [numbers(r) for r in readings], []

    for label in dict.fromkeys(l for r in readings for l in (r or {}).get("unread", {})):
        values = [side.get(label, -1) for side in sides]
        best = max(values)

        if min(values) < best:
            first = values.index(best)
            rows.append((label.split(" [")[0], [n for n, v in enumerate(values) if v == best],
                         next(f["shown"] for f in readings[first]["facts"] if f["label"] == label)))

    return rows


def short(reading, room=60):
    """One line: 'Hearts 11, Place Hyrule Castle'."""
    text = ", ".join(f"{f['label'].split(' [')[0]} {f['shown']}" for f in (reading or {}).get("facts", []))
    return text if len(text) <= room else text[:room - 3] + "..."


# ---------------------------------------------------------------- 16.0: many versions of one game (savemanager.timeline)
def to_keep(sm, game, files):
    """What read_game and every_slot say of one copy, fit for JSON, so that a version is read only once. None = how far it is cannot be read."""
    reading = read_game(sm, game, files)

    if not reading:
        return None

    kept = {"facts": reading["facts"], "guess": reading["guess"], "unread": {name: [kind, sorted(prints)] for name, (kind, prints) in reading.get("unread", {}).items()},
            "slots": every_slot(sm, files, reading)}
    return dict(kept, saves=reading["saves"]) if reading.get("saves") is not None else kept


def opened(sm, game, files):
    """16.12: the names of the files that were opened to find out how far this save is (to_keep), for the note next to a backup. Most of a large save says nothing about it: of Tears of
    the Kingdom 24 of 666 files. Also when it cannot be read: then these are the ones that are tried each time."""
    found = set()
    to_keep(sm, game, {name: sm.seen_file(path, seen=path.stat(), told=found.add, called=name) for name, path in files.items()})
    return sorted(found)


def compare_kept(sm, kept, titles):
    """compare_copies of copies that were read before (to_keep)."""
    memcards.NAME = card_names(sm)
    readings = [one and dict(one, unread={name: (kind, set(prints)) for name, (kind, prints) in one["unread"].items()}) for one in kept]
    return compare_copies(sm, None, [None] * len(kept), titles, kept={"readings": readings, "slots": [one["slots"] if one else {} for one in kept]})


def far_text(sm, one, room=70):
    """One line of what was read of a copy: 'Play time 21:04 h, Hearts 11'. "" = cannot be read."""
    facts = compare_kept(sm, [one], [""])["facts"] if one else []
    text = ", ".join(f"{fact['label']} {fact['shown'][0]}" for fact in facts)
    return text if len(text) <= room else text[:room - 3] + "..."


def furthest_of(sm, copies):
    """
    (numbers of the copies that are further than all others, is it a guess?), ([], False) = none can be named. copies: [{"files", "kept": to_keep, "same": a mark that is equal for
    copies of the same save}]. As in show(): one with other files than the first (another game's save?) is not ranked. A copy that cannot be read is no rival.
    """
    ranked = [n for n, copy in enumerate(copies) if copy["kept"] and not odd(sm, copies[0]["files"], copy["files"])]
    first = {}

    for n in ranked:
        first.setdefault(copies[n]["same"], n)

    if len(first) < 2:
        return [], False

    data = compare_kept(sm, [copies[n]["kept"] for n in first.values()], [""] * len(first))
    return ([n for n in ranked if copies[n]["same"] == list(first)[data["best"]]], data["probably"]) if data["best"] is not None else ([], False)


# ---------------------------------------------------------------- copies
def copy_of(label, files, **more):
    stats = [p.stat() for p in files.values()]
    return dict({"label": label, "files": files, "count": len(files), "size": sum(s.st_size for s in stats),
                 "newest": max((s.st_mtime for s in stats), default=None)}, **more)


def same_file(one, two, sm=None):
    a, b = one.stat(), two.stat()

    if a.st_size != b.st_size:
        return False

    if sm:                                                  # 16.12: what is known already is not read again
        return abs(a.st_mtime - b.st_mtime) <= 2 or sm.file_hash(one) == sm.file_hash(two)

    return abs(a.st_mtime - b.st_mtime) <= 2 or hashlib.sha256(one.read_bytes()).digest() == hashlib.sha256(two.read_bytes()).digest()


def same_files(one, two):
    """The same save? Size and date first (a backup keeps both); only when the dates differ the files themselves."""
    return set(one) == set(two) and all(same_file(path, two[name]) for name, path in one.items())


def gather(sm, game, settings, platform, roots, versions=False):
    """Every different copy of a game's save: this device, its emulators / recomps in step, the NAS, the local backups.
    [{"label", "files", "count", "size", "newest", "also": other places with the same save, "use": how it can be chosen}]."""
    exclude = list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))
    leave = list(game.get("Exclude", []))                    # 15.6.0: what this game leaves out now is left out of older backups too
    found, title = [], str(game.get("SwitchTitleID") or "").upper()

    def add(label, files, use):
        twin = next((copy for copy in found if files and same_files(files, copy["files"])), None)

        if twin:
            twin["also"].append(label)
        elif files:
            found.append(copy_of(label, files, also=[], use=use))

    save_set = sm.get_save_set(game, settings, platform)

    if save_set and save_set.exists():
        add("This device", save_set.files(game.get("Include", []), exclude), ("here",))

    if title:
        import instep

        for group in instep.groups(sm, settings, platform):
            for copy in group["copies"] if group["title"] == title else []:
                if copy["path"].exists():
                    add(copy["name"], sm.list_files(copy["path"], [], list(group["exclude"]) + exclude), ("step", group["name"], copy["name"]))

    for where, root in roots:
        folder = sm.game_dir(root, game["Name"])

        if not folder.is_dir():
            continue

        current = folder / "Current"

        if current.exists():
            add(f"{where} backup, from {sm.read_meta(folder).get('last_device') or '?'}", sm.list_files(current, [], leave), ("backup", current))

        for version in sorted((folder / "Versions").iterdir(), reverse=True) if (folder / "Versions").is_dir() else []:
            clash = "ConflictCopy" in version.name

            if version.is_dir() and not version.name.endswith(".partial") and not sm.is_not_whole(version) and (versions or clash):
                files = {k: v for k, v in sm.list_files(version, [], leave).items() if k != sm.PIN_FILE}
                add(f"Version {sm.format_time(sm.version_time(version))}, {sm.version_device(version.name) or '?'}"
                    + (" (changed in two places)" if clash else ""), files, ("backup", version))

    return found


def odd(sm, one, other):
    """Why `other` may not be a save of the same game ("" = it looks fine). Such a copy is named, never ranked."""
    if not one or not other:
        return ""

    shape = lambda names: {re.sub(r"\d+", "#", name).lower() for name in names}

    if not shape(one) & shape(other):
        return "not one file name in common: another game's save?"

    return "files and folders laid out differently: mixed up with another save?" if sm.layout_clash(one, other) else ""


# ---------------------------------------------------------------- 15.9.0: the furthest save settles a conflict by itself
def print_of(sm, files, names):
    return sm.digest_of({name: sm.file_hash(files[name]) for name in names})


def slots_in_folders(sm, files, marker, facts_of):
    """A folder for each slot, `marker` is the file with the progress: everything in that folder belongs to the slot. Without a folder only
    the marker does: what lies beside it may be another slot."""
    homes = sorted({name.rpartition("/")[0] for name in files if name.split("/")[-1] == marker}, key=len, reverse=True)
    inside = {home: [] for home in homes}

    for name in files:
        home = next((h for h in homes if (name.startswith(h + "/") if h else name == marker)), None)

        if home is not None:
            inside[home].append(name)

    slots = {home or "the save": (facts_of(load(files, f"{home}/{marker}" if home else marker) or b""), print_of(sm, files, names))
             for home, names in inside.items()}
    return slots, {name for names in inside.values() for name in names}


def slots_zelda(sm, files, reading):
    def facts_of(data):                                      # cut off = shorter than it says itself: not read
        here = zelda_slot(data) if len(data) >= 48 and struct.unpack_from("<I", data, 8)[0] <= len(data) else None
        return here and zelda_facts(*here)

    return slots_in_folders(sm, files, "progress.sav", facts_of)


def slots_dread(sm, files, reading):
    def facts_of(data):
        here = dread_slot(data)
        return dread_facts(here) if 0 < here.get("PlayTime", 0) < 4e6 else None

    return slots_in_folders(sm, files, "common.bmssv", facts_of)


def slots_scarlet(sm, files, reading):
    """One save for each player: main, and backup = the game's own earlier copy of it."""
    own = {name for name in ("main", "backup") if name in files}
    return {"the save": (reading["facts"], print_of(sm, files, own))}, own


# Boomerang, hookshot, rods, medallions, tools, flute, gloves, boots, flippers, pearl, sword, shield, armour, magic: never lost again (the shield
# can be). A wrong place in this list only makes it ask more. Bow, powder, bottles and pieces of heart go up and down: lttp_more counts those.
LTTP_ITEMS = (*range(0x345, 0x34d), 0x341, 0x342, 0x34d, 0x34e, *range(0x350, 0x358), 0x359, 0x35a, 0x35b, 0x37b)


def lttp_more(part):
    return [("Bow", (part[0x340] + 1) // 2), ("Powder", part[0x344] // 2), ("Bottles", sum(1 for b in part[0x35c:0x360] if b)),
            ("Pieces of heart", part[0x36c] // 8 * 4 + part[0x36b])]


def slots_lttp(sm, files, reading):
    """Three slots, each kept twice by the game (the second one at + 0xF00 is used when the first is damaged). Two that differ: one of them
    is damaged and it is not known which, so that slot cannot be read. A slot of one byte repeated was never used. Third: the player's name."""
    slots, owned = {}, set()

    for name, path in files.items():
        data, here, found = load(files, name) if path.stat().st_size <= 32768 else b"", {}, False

        for number, at in enumerate((0, 0x500, 0xa00), start=1):
            twice = [p for p in (data[at:at + 0x500], data[at + 0xf00:at + 0x1400]) if lttp_slot(p)]
            part, found = twice[0] if twice else data[at:at + 0x500], found or bool(twice)
            read = lttp_slot(part) if len(set(twice)) == 1 else None
            have = [(f"{what} {bit + 1}", part[where] >> bit & 1)                    # which ones, not only how many
                    for what, where, count in (("Crystal", 0x37a, 7), ("Pendant", 0x374, 3)) for bit in range(count)] + lttp_more(part) if read else []
            have = [dict(fact(what, number), silent=True) for what, number in have + [(f"Item {at:x}", part[at]) for at in LTTP_ITEMS if read]]

            if read or len(set(part)) > 1:
                here[f"{name}\0slot {number}"] = (lttp_facts(*read) + [fact("Part of the story", part[0x3c5])] + have if read else None,
                                                  hashlib.sha256(part if read else data[at:at + 0x500] + data[at + 0xf00:at + 0x1400]).hexdigest(),
                                                  part[0x3d9:0x3e5])

        if found:                                            # else it is another file, not a save of this game
            slots.update(here)
            owned.add(name)

    return slots, owned


def cut_off(kept, lost, name, progress):
    """Further, but damaged by a crash or a full disk while the game saved? The numbers stand at the start of a file, so they can still be read.
    The file with the progress must not be smaller than the other one, nor end in zeroes where that one does not. Another file of the slot:
    only when nothing is left in it."""
    ours, other = load(kept, name), load(lost, name)

    if ours is None or other is None:                        # too large to look at
        return False

    left, right = len(ours.rstrip(b"\0")), len(other.rstrip(b"\0"))
    return (len(ours) < len(other) or left + 1024 < right) if progress else not left and right > 0


# May a reader settle a conflict by itself? Only when it sees EVERY slot of the save, each by itself: with only the best or the sum of all
# slots a further slot 1 hides a lost slot 2. reader: (its slots or None, files it knows that hold no progress of their own, why). A guess
# never settles, and a new reader never does until it stands here.
SETTLES = {
    read_zelda_table: (slots_zelda, ("option.sav",), "a folder for each slot, each with its own play time and hearts"),
    read_dread: (slots_dread, (), "a folder for each slot, each with its own play time and energy"),
    read_scarlet: (slots_scarlet, ("backup",), "the game has one save for each player, and its play time is read"),
    read_lttp: (slots_lttp, (), "all three slots are read: the name, which crystals, pendants and items, hearts, part of the story"),
    # 15.9.4: looked at one by one (docs/SAVE_FORMATS.md, "Why these six ask"); none of them shows enough of a slot
    read_echoes: (None, (), "only the hearts and the place of each slot are known: hours of story without a new heart would be lost unseen"),
    read_kirby: (None, (), "only the highest percent is known, not to which save file of the game it belongs: another one can be further on the other side"),
    read_rabbids: (None, (), "only the most finished chapters of all its files are known: not which file is which slot, nor what was done inside a chapter"),
    read_sparks: (None, (), "only the longest play time in its list of saves is known: another save in that list can be further on the other side"),
    read_kart: (None, (), "trophies are counted, but coins, rating and records are not read: both devices can be further in something else"),
    read_minish: (None, (), "only the hearts of each slot are known: items and story are not, and a slot that was deleted looks like one that is in use"),
    read_bloodborne: (None, (), "its play time is a good guess"),
    read_sfo: (None, (), "it reads the text the console shows: a guess"),
    read_named_time: (None, (), "it finds the play time by a general rule: a guess"),
    memcards.facts: (None, (), "on a memory card not every game can be read"),
}


SLOTS_SEEN = {read_echoes: slots_echoes, read_minish: slots_minish}       # 15.9.4: only shown on the comparison screen, they never decide


def every_slot(sm, files, reading):
    """15.9.4: {slot: what was read of it} for the comparison screen, {} when the reader cannot tell the slots apart. An empty list = a slot
    that cannot be read."""
    if not reading or reading["guess"]:
        return {}

    try:
        if reading["by"] in SLOTS_SEEN:
            return SLOTS_SEEN[reading["by"]](files)

        slots_of = SETTLES.get(reading["by"], (None,))[0]
        found = slots_of(sm, files, reading)[0] if slots_of else {}
    except DAMAGED:
        return {}

    named = {key.split("\0")[-1]: [f for f in facts or [] if not f.get("silent")] for key, (facts, *_) in found.items()}
    return named if len(named) == len(found) else {}        # two files with slots of the same name


def slot_further_in_other(best, other):
    """The first slot that is further, or only there, in the copy that was not called the furthest."""
    for name, facts in other.items():
        have = {f["label"]: f["number"] for f in best.get(name, []) if f["number"] is not None}

        if any(f["number"] is not None and f["number"] > have.get(f["label"], -1) for f in facts) and (
                short({"facts": facts}, 99) != short({"facts": best.get(name, [])}, 99)):      # 20:00 h against 20:00 h is not further
            return name

    return None


def settles(sm, game, here, there, keep=None):
    """
    15.9.0, ConflictPolicy Furthest: which of two saves changed on both devices is the one to keep? here = this device's save, there = the one
    on the NAS, both {relative name: Path}. ("mine" | "nas" | None, why). Only reads. It names one only when nothing can be lost by it that
    this program can see: read exactly, every slot by itself, no slot lower or missing in it, nothing unknown in the other one. Else None:
    you are asked. keep (16.0): a dict that gets what was read ("readings", "slots"), so that the question can show it without a second look at the NAS.
    """
    global READ_ONCE
    READ_ONCE = {}

    keep = {} if keep is None else keep

    try:
        answer = _settles(sm, game, here, there, keep)

        if answer[0] is None and keep:
            keep["slots"] = [every_slot(sm, files, reading) for files, reading in zip((here, there), keep["readings"])]

        return answer
    except DAMAGED as error:
        return None, f"the saves could not be read ({error.__class__.__name__})"
    finally:
        READ_ONCE = None


def _settles(sm, game, here, there, keep):
    names = ("on this device", "on the NAS")

    if not here or not there:
        return None, "there is a save on one side only"

    strange = odd(sm, here, there)

    if strange:
        return None, strange.rstrip("?")

    # not read_game: looking up the name of a game called by its ID can walk through all ROM folders, and a game is waiting to start
    readings = [read(files, str(game.get("SwitchTitleID") or ""), str(game.get("Name") or "")) for files in (here, there)]

    if not all(readings):
        return None, "how far this game's save is cannot be read"

    if readings[0]["by"] is not readings[1]["by"]:
        return None, "the two saves are not of the same kind"

    keep["readings"] = readings
    slots_of, harmless, reason = SETTLES.get(readings[0]["by"], (None, (), "it is not known whether every slot of the save is read"))

    if slots_of is None or any(r["guess"] or r.get("unread") for r in readings):
        return None, reason

    (mine, own), (theirs, others) = (slots_of(sm, files, reading) for files, reading in zip((here, there), readings))
    slots, keys = (mine, theirs), sorted(set(mine) | set(theirs))
    several = len({key.split("\0")[0] for key in keys if "\0" in key}) > 1
    title = lambda key: key.replace("\0", " ") if several else key.split("\0")[-1]
    label = lambda key, what: what if len(keys) == 1 else f"{title(key)}: {what[:1].lower()}{what[1:]}"
    changed = [key for key in keys if key not in mine or key not in theirs or mine[key][1] != theirs[key][1]]

    for key in changed:
        for side, where in zip(slots, names):
            if key in side and not side[key][0]:
                return None, f"{title(key)} {where} cannot be read"

    # judge() decides, on what was read from each slot
    best, why = judge([{"facts": [dict(f, label=label(key, f["label"])) for key in keys for f in side.get(key, ((),))[0] or ()]} for side in slots])

    if best is None:
        def ahead_in(one, two):
            return [key for key in changed if key in one and (key not in two or any(
                f["number"] > next((g["number"] for g in two[key][0] if g["label"] == f["label"]), -1) for f in one[key][0]))]

        first, second = ahead_in(mine, theirs), ahead_in(theirs, mine)
        apart = next(((a, b) for a in first for b in second if a != b), None)

        if apart:
            return None, f"{title(apart[0])} is further {names[0]}, {title(apart[1])} {names[1]}"

        return None, "the two saves read the same, but they are not the same" if "read the same" in why else why

    winner, loser = slots[best], slots[1 - best]
    shown = []

    for key in changed:
        if key not in loser:
            shown.append(f"{title(key)} is only there")
            continue

        ahead, behind = winner[key][0], {f["label"]: f for f in loser[key][0]}
        unread = next((f["label"] for f in ahead if f["label"] not in behind), None)

        if unread:                                           # "against nothing" would not be true
            return None, f"{label(key, unread)} cannot be read {names[1 - best]}"

        if winner[key][2:] != loser[key][2:]:
            return None, f"{title(key)} has another player's name {names[0]} than {names[1]}: two different games"

        more = [(f, behind[f["label"]]) for f in ahead if not f.get("silent")            # silent: only stops a choice, never makes one
                and f["number"] > behind[f["label"]]["number"] and f["shown"] != behind[f["label"]]["shown"]]      # 20:00 h against 20:00 h is no reason

        if not more:
            return None, f"{title(key)} reads the same in both, but it is not the same"

        far = next((f for what in ("Play time", "Hearts") for f in ahead if f["label"] == what), None)
        near = far and behind.get(far["label"])

        # both went on from the same save: less than half of it is a new game in an old slot. Without a play time so is what a new game starts with
        if near and (near["number"] * 2 < far["number"] or (far["label"] == "Hearts" and near["number"] <= 3)):
            return None, f"{label(key, far['label'])} {far['shown']} against {near['shown']}: a new game may have been started {names[1 - best]}"

        shown += [f"{label(key, f['label'])} {f['shown']} against {other['shown']}" for f, other in more[:2]]

    kept, lost, in_slots = (here, there)[best], (here, there)[1 - best], (own, others)[1 - best]

    for name in sorted(lost):                                # what the reader does not know may be a slot, a profile or an unlocked part
        if name.split("/")[-1].lower() in harmless:
            continue

        if name not in kept:                                 # also inside the folder of a slot
            return None, f"{name} is only {names[1 - best]}, and what it holds is not known"

        if not sm.files_differ(lost[name], kept[name]):
            continue

        if name not in in_slots:
            return None, f"{name} is not the same in them, and what it holds is not known"

        if cut_off(kept, lost, name, slots_of is slots_lttp or name.split("/")[-1] in ("progress.sav", "common.bmssv", "main")):
            return None, f"{name} {names[best]} may be damaged: it is further, but less is in it"

    text = ", ".join(shown[:3]) + (f" and {len(shown) - 3} more" if len(shown) > 3 else "")
    return ("mine", "nas")[best], text[:1].upper() + text[1:]


# ---------------------------------------------------------------- the comparison screen
def slots_changed(sm, game, old, new):
    """15.9.31: ["slot 2: 5 (was 4)", ...]: the slots (of a memory card: the games) that differ between two copies of a save; [] when they cannot be told apart."""
    readings = [read_game(sm, game, files) for files in (old, new)]

    if None in readings or readings[0]["by"] is not readings[1]["by"]:
        return []

    if "unread" in readings[0]:                             # a memory card has a fact for each game on it, and 16.0: each save when a game has several
        rows = [row for row in card_saves(readings) if row["several"]]
        several = {row["game"] for row in rows}
        sides = [dict({f["label"].split(" [")[0]: f["shown"] for f in reading["facts"] if f["label"] not in several},
                      **{row["label"]: row["each"][n]["short"] for row in rows if row["each"][n]}) for n, reading in enumerate(readings)]
    else:
        slots = [every_slot(sm, files, reading) for files, reading in zip((old, new), readings)]
        sides = [{name: short({"facts": facts}, 40) or "cannot be read" for name, facts in side.items()} for side in slots]

    return [f"{name}: {sides[1].get(name, 'gone')} (was {sides[0].get(name, 'empty')})" for name in sorted(set(sides[0]) | set(sides[1])) if sides[0].get(name) != sides[1].get(name)]


JUNK = re.compile(r"\.(?:png|jpe?g|bmp|gif|webp|tga|dds|mp4|webm|avi|mkv|log|dmp|tmp|bak|old)$|cache|crash|screenshot|thumb", re.I)
NO_PROGRESS = re.compile(JUNK.pattern + r"|auto_?save|quick_?save|backup|replay|ghost", re.I)
ONLY_SETTINGS = re.compile(r"option|setting|config|prefs|preference|keybind|\.(?:ini|cfg|conf)$", re.I)
AGAIN = "was much smaller for a while"                       # 16.0: a save that waits and is as big as before again, but nothing proves that it is the one from before


def weight(files):
    return sum(path.stat().st_size for path in files.values())


def with_progress(old, new):
    """
    16.0: the two copies without what games throw away themselves (screenshots, logs, old autosaves). But a game that only saves by itself has nothing but an autosave beside
    its options: when no other save is left in the old one, the autosaves are the save.
    """
    for useless in (NO_PROGRESS, JUNK):
        some = {name: path for name, path in old.items() if not useless.search(name)}
        real = weight({name: path for name, path in some.items() if not ONLY_SETTINGS.search(name)})

        if real >= 1024 or real and weight({name: path for name, path in old.items() if not JUNK.search(name)}) < 64 * 1024:
            return some, {name: path for name, path in new.items() if not useless.search(name)}

    return old, new


def much_the_same(sm, old, new):
    """16.0: are nine tenths of what is in the old save still at the same place in the new one? Then the save from before is back and was played on; a new game that has grown to the same size is not."""
    same = total = 0

    for name, path in old.items():
        data, other = load(old, name), load(new, name) if name in new else b""

        if data is None:                                    # too big to look into
            total += path.stat().st_size
            same += path.stat().st_size if name in new and not sm.files_differ(path, new[name]) else 0
            continue

        for at in range(0, len(data), 256):
            block = data[at:at + 256]
            much = len(block) - block.count(0) - block.count(255)
            total += much
            same += much if other is not None and other[at:at + 256] == block else 0

    return total > 0 and same * 10 >= total * 9


def goes_on_elsewhere(old, new):
    """16.0: a play time that fell belongs to one small file, and the bigger rest of the save went on (a game played in runs writes the time of the run): nothing is lost."""
    timed = {name for name, path in old.items() if read_named_time({name: path})}
    rest = [{name: path for name, path in files.items() if name not in timed and not NO_PROGRESS.search(name)} for files in (old, new)]
    return (weight(rest[0]) * 2 >= weight(old) and weight(rest[1]) >= weight(rest[0])
            and any(name not in rest[0] or load(rest[0], name) != load(rest[1], name) for name in rest[1]))


def lost(sm, game, old, new, all_back=False, more=None):
    """
    16.0: does this save (new) suddenly hold much less than the last backup (old)? Both {relative name: Path}. What is lost, in a few words, or "". Only reads.
    First what can be read of the progress: a slot or a game on a card that is gone, or less than half of the play time. Read exactly and nothing lost = "",
    whatever the size. Else the size, without what games throw away themselves and without zeroes at the end of a file.
    all_back: the strict question for a save that waits already: "" only when this is proved to be the old save, or one that goes on from it: read, and nothing in it is lower, or
    nine tenths of it are the same. A new game that has only grown to the size of the old one is not. What cannot be compared is not back.
    more: a dict that gets "sizes": [before, now] when the size alone says it.
    """
    global READ_ONCE
    READ_ONCE = {}

    try:
        return _lost(sm, game, old, new, all_back, {} if more is None else more)
    except DAMAGED as error:
        return f"the two could not be compared: {error.__class__.__name__}" if all_back else ""
    finally:
        READ_ONCE = None


def _lost(sm, game, old, new, all_back, more):
    strange = odd(sm, old, new)                              # many games make up a new file name for a new game: then only the size can be compared

    if strange and all_back:
        return f"it {AGAIN}: its files have other names now than in the save from before"

    if strange and sm.another_games_save(str(game.get("Name") or ""), new, old):
        return ""                                            # wrong_save has its own answer to that

    # not read_game: see _settles
    before, now = (None, None) if strange else (read(files, str(game.get("SwitchTitleID") or ""), str(game.get("Name") or "")) for files in (old, new))
    proved = False
    name = lambda label: label.split(" [")[0]

    def less(had, have):
        """What is lower in have, both [fact]: with a play time only that one counts, else everything else must be no higher."""
        shown = {f["label"]: f for f in have if f["number"] is not None}
        pairs = [(f, shown.get(f["label"])) for f in had if f["number"] is not None]
        time = [(f, other) for f, other in pairs if other and f["label"] == "Play time"]
        lower = [(f, other) for f, other in time or pairs if (other["number"] if other else 0) * (1 if all_back else 2) < f["number"]]

        if not lower or not all_back and not time and any(other and other["number"] > f["number"] for f, other in pairs):
            return ""

        f, other = lower[0]
        return f"{name(f['label'])} {other['shown'] if other else 'nothing'}, it was {f['shown']}"

    if before and (not before["guess"] or before.get("unread")):
        if not now or now["by"] is not before["by"]:
            return "how far it is cannot be read any more"

        if "unread" in before:                               # a card always has the same size
            facts = [{f["label"]: f for f in reading["facts"]} for reading in (before, now)]

            for label, (kind, _) in before["unread"].items():
                if label not in now["unread"]:
                    return f"{name(label)} is gone from the memory card"

                one, other = facts[0][label], facts[1][label]

                if kind == now["unread"][label][0] and (kind == "time" or all_back) and other["number"] * (1 if all_back else 2) < one["number"]:
                    return f"{name(label)} {other['shown']}, it was {one['shown']}"

                # its name is on the card again: a new game has that as well. Without a play time only the very same save proves something
                if all_back and (kind != now["unread"][label][0] or kind != "time" and before["unread"][label][1] - now["unread"][label][1]):
                    return f"it {AGAIN}: {name(label)} is on the memory card, but it is not the save from before"

            return ""

        slots = [every_slot(sm, files, reading) for files, reading in ((old, before), (new, now))]

        for slot, facts in slots[0].items():
            if slot not in slots[1]:
                return f"{slot} is gone"

            if facts and not slots[1][slot]:
                return f"{slot} cannot be read any more"

            if less(facts, slots[1][slot]):
                return f"{slot}: {less(facts, slots[1][slot])}"

        if SETTLES.get(before["by"], (None,))[0]:            # every slot is read
            return "" if slots[0] else less(before["facts"], now["facts"])

    if before and now and now["by"] is before["by"]:         # a guess, or only the best value: it can say that something is lost, never that nothing is
        if less(before["facts"], now["facts"]) and not (before["by"] is read_named_time and goes_on_elsewhere(old, new)):
            return less(before["facts"], now["facts"])

        proved = any(f["label"] == "Play time" for f in before["facts"])
    elif before and all_back:
        return "how far it is cannot be read any more"

    old, new = with_progress(old, new)
    differ = {name for name in {*old, *new} if name not in old or name not in new or sm.files_differ(old[name], new[name])}

    def filled(files):                                       # some games keep a file of one size and fill it with zeroes
        size = 0

        for name, path in files.items():
            data = load(files, name) if name in differ else None
            size += path.stat().st_size if data is None else len(data.rstrip(b"\0"))

        return size

    have, had = filled(new), weight(old)
    other = lambda: f"it {AGAIN}: it is {sm.human_size(have)} now, but most of it is not the save from before" if all_back and not proved and not much_the_same(sm, old, new) else ""

    if have >= had:                                          # most backups end here: the old one, maybe on the NAS, is not read
        return other()

    had = filled(old)
    more["sizes"] = [had, have]

    if had >= 1024 and not have:
        return "nothing is left in it" if new else "its files are gone"

    if had >= 64 * 1024 and have * 2 < had or all_back and have * 10 < had * 9:
        return f"{sm.human_size(have)}, it was {sm.human_size(had)}"

    more.pop("sizes")
    return other()


def compared_row(label, cells, **more):
    """One line of a comparison: what each copy has (a fact, or None = not there). best: the copies that are furthest in it, [] when that cannot be said."""
    numbers = [cell["number"] if cell else None for cell in cells]
    ranks = [number if cell else -1 for cell, number in zip(cells, numbers)]
    shown, best = [cell["shown"] if cell else "-" for cell in cells], max(ranks) if None not in ranks else None
    return dict({"label": label, "shown": shown, "short": [cell.get("short", cell["shown"]) if cell else "-" for cell in cells], "numbers": numbers,
                 "best": [n for n, rank in enumerate(ranks) if rank == best] if best is not None and min(ranks) < best else [], "differs": len(set(shown)) > 1}, **more)


def card_row(row):
    kinds = {save["kind"] for save in row["each"] if save}
    cells = [save and dict(save, number=save["number"] if len(kinds) == 1 and (kinds != {""} or None in row["each"]) else None) for save in row["each"]]
    return compared_row(row["label"], cells, differs=len({save and save["digest"] for save in row["each"]}) > 1)


def saved_rows(sm, cards):
    """
    16.11: for each save on a memory card that is not the same in the copies: when the game wrote it, as the card says (PS2), and on which card it is. Most PS2 games tell nothing of
    how far they are, and then this is what you can choose by. It never decides: no side is called best.
    """
    rows = []

    for row in cards:
        if len({save and save["digest"] for save in row["each"]}) > 1 and any(save and save.get("saved") for save in row["each"]):
            places = {save["card"] for save in row["each"] if save and save.get("card")}
            label = save_name(row["game"]) + (f", {places.pop()}" if len(places) == 1 else "") if row["several"] else row["label"]
            when = [sm.format_time(save["saved"]) if save and save.get("saved") else "not known" if save else "-" for save in row["each"]]
            rows.append(compared_row(f"{label}: saved", [{"number": None, "shown": text} for text in when], differs=True))

    return rows


def slot_label(name):
    """slot_00 -> Slot 1: a game counts its slots from 1, its folders from 0. Everything else as it is called."""
    name = name.split("/")[-1]
    number = re.fullmatch(r"slot_(\d+)", name)
    return f"Slot {int(number[1]) + 1}" if number else name[:1].upper() + name[1:]


def slot_rows(slots):
    """Every slot of the copies side by side: [{"name", "label", "shown": one text for each copy, "differs", "facts": a row for each thing that was read}]."""
    said = lambda copy, name: short({"facts": copy[name]}, 99) or "cannot be read" if name in copy else "-"
    names, rows = sorted({name for copy in slots for name in copy}), []
    labels = [slot_label(name) for name in names]

    for name, label in zip(names, labels):
        label, shown = label if labels.count(label) == 1 else name, [said(copy, name) for copy in slots]
        read = list(dict.fromkeys(f["label"] for copy in slots for f in copy.get(name, [])))

        def cell(copy, what):
            if name not in copy:
                return None

            return next((f for f in copy[name] if f["label"] == what), fact(what, None, "-" if copy[name] else "cannot be read"))

        facts = [compared_row(f"{label}: {what[:1].lower()}{what[1:]}", [cell(copy, what) for copy in slots]) for what in read]
        rows.append({"name": name, "label": label, "shown": shown, "differs": len(set(shown)) > 1, "facts": facts or [compared_row(label, [cell(copy, "") for copy in slots])]})

    return rows


def compare_data(sm, game, left, right, titles, about=None):
    """
    16.0: two copies of a save next to each other as data: the one source of every screen and panel that shows a comparison (side_by_side, compare_short,
    compare_cells). Only reads; a file that cannot be read raises. See compare_copies for what is in it, and for more than two copies.
    """
    return compare_copies(sm, game, (left, right), titles, about)


def compare_copies(sm, game, copies, titles, about=None, kept=None):
    """
    16.0: any number of copies ({relative name: Path}) next to each other. No copy has a meaning of its own ("here", "the other one"): that is in the titles.
    Every list with one thing for each copy has the order of `copies`; a copy is named by its number from 0. Only lists, dicts, texts and numbers: fit for JSON.
      sides    [{"title", "device", "saved", "backed_up" (seconds; None = not known), "newest", "size", "files", "only": how many files no other copy has}]
      rows     what to show: [{"label": "Slot 1: play time", "shown": ["6:10 h", "7:45 h"], "short", "numbers", "best": [1], "differs"}]: a line for each fact
               of each slot when the save has more than one that can be told apart, else a line for each fact. A memory card: a line for each game, and for
               each save that is not the same when a card has more than one save of that game. "-" = not in that copy. best: furthest in this line ([] = nobody)
      facts    the lines without the slots; slots: [{"name", "label", "shown", "differs", "facts"}]
      cards    True: they are memory cards. only: of those [{"side", "saves": [{"label", "shown"}]}]: the saves that no other copy has
      same, different     files that are in every copy
      state    same | further | split (one is further in this, another in that) | unsure | unread | other (not a save of the same game?)
      best     the number of the furthest copy or None; probably: that is a guess; why; verdict: all of it in one sentence
    about: for each copy None or {"device", "saved", "backed_up"}; without "saved" the newest file counts. kept: {"readings", "slots"} that were read before:
    then no file is looked at, and sides has only the titles.
    """
    readings = kept["readings"] if kept else [read_game(sm, game, files) for files in copies]
    slots = kept["slots"] if kept else [every_slot(sm, files, reading) for files, reading in zip(copies, readings)]      # 15.9.4
    sides, same, both, strange = [], None, [], ""

    for number, title in enumerate(titles):
        known = dict((about[number] if about else None) or {})
        side = {"title": title, "device": known.get("device"), "saved": known.get("saved"), "backed_up": known.get("backed_up")}

        if not kept:
            here, files = copy_of(title, copies[number]), copies[number]
            side.update(newest=here["newest"], size=here["size"], files=here["count"], saved=side["saved"] or here["newest"],
                        only=sum(1 for name in files if not any(name in other for n, other in enumerate(copies) if n != number)))

        sides.append(side)

    if not kept:
        both = [name for name in copies[0] if all(name in files for files in copies[1:])]
        same = sum(1 for name in both if all(same_file(copies[0][name], files[name], sm) for files in copies[1:]))
        strange = next((text if len(copies) == 2 else f"{titles[n]}: {text}" for n, text in enumerate(odd(sm, copies[0], files) for files in copies) if n and text), "")

    cards, facts = card_saves(readings), []

    for label in dict.fromkeys(f["label"] for reading in readings for f in (reading or {}).get("facts", [])):
        each = [row for row in map(card_row, (row for row in cards if row["game"] == label and row["several"])) if row["differs"]]
        found = [next((f for f in (reading or {}).get("facts", []) if f["label"] == label), None) for reading in readings]
        facts += each or [compared_row(save_name(label) if cards else label.split(" [")[0], found)]

    told = saved_rows(sm, cards)
    dated = {row["label"] for row in cards if any(save and save.get("saved") for save in row["each"])}
    facts = [row for row in facts if not (row["label"] in dated and row["differs"] and len(set(row["short"])) == 1)] + told      # the same words on both sides say nothing

    rows = slot_rows(slots)
    rows = rows if len(rows) > 1 else []
    alone = [(n, [{"label": row["label"], "shown": row["each"][n]["shown"]} for row in cards if row["each"][n] and row["each"].count(None) == len(titles) - 1])
             for n in range(len(titles))]
    state, best, why, sentence = compare_verdict(titles, readings, slots, cards, strange, same is not None and all(same == len(files) for files in copies))
    pretty = {row["name"]: row["label"] for row in rows}
    return {"sides": sides, "cards": bool(cards), "rows": [line for row in rows for line in row["facts"]] or facts, "facts": facts, "slots": rows,
            "only": [{"side": n, "saves": saves} for n, saves in alone if saves], "same": same, "different": None if same is None else len(both) - same,
            "state": state, "best": best, "probably": best is not None and any(r["guess"] for r in readings), "why": why,
            "verdict": sentence(lambda name: pretty.get(name, name)), "verdict_raw": sentence(str)}


def compare_verdict(titles, readings, slots, cards, strange, same):
    """(state, number of the furthest copy or None, why, a function that makes the sentence; it gets what turns the name of a slot into its shown name)."""
    names, (best, why) = [title.upper() for title in titles], judge(readings)
    why = why.replace("(1, 2)", "").strip() if len(titles) == 2 else re.sub(r"\(([\d, ]+)\)$", lambda m: f"({', '.join(titles[int(n) - 1] for n in m[1].split(','))})", why)
    always = lambda text: lambda name: text
    others = [n for n in range(len(titles)) if n != best]

    if strange:
        return "other", None, strange, always(strange[0].upper() + strange[1:])

    if same:
        return "same", None, "", always("The same save.")

    if cards:                                                # 16.0: every save on the cards is looked at as a slot is
        slots = [{row["label"]: [fact(row["each"][n]["kind"] or "save", row["each"][n]["number"], row["each"][n]["short"])] for row in cards if row["each"][n]}
                 for n in range(len(titles))]

    if best is not None:                                     # 15.9.4: the best slot alone decided this line
        other, name = next(((n, name) for n in others for name in [slot_further_in_other(slots[best], slots[n])] if name), (None, None))

        if name:
            return "split", None, why, lambda label: (f"No copy is further in everything: the furthest {'save' if cards else 'slot'} is in {names[best]} ({why}), "
                                                      f"but {label(name)} is {'only' if cards and name not in slots[best] else 'further'} in {names[other]}.")

        return "further", best, why, always(f"{'Probably further' if any(r['guess'] for r in readings) else 'Further'}: {names[best]}  ({why})")

    if not all(numbers(r) for r in readings):
        return "unread", None, why, always("How far this game is cannot be read; a newer date alone does not prove more progress.")

    if cards and why.startswith("the furthest copies read the same"):      # 16.0: only the best save of each game was looked at
        ahead = []

        for n, title in enumerate(names):
            mine = [(row["label"], row["each"]) for row in cards if row["each"][n]]
            further = [label for label, each in mine if any(save and save["kind"] == each[n]["kind"] and save["number"] < each[n]["number"] for save in each)]
            alone = [label for label, each in mine if None in each]

            if further or alone:
                ahead.append((title, further, alone))

        if len(ahead) == 1:
            title, further, alone = ahead[0]
            text = f"{further[0]} is further in {title}" if further else f"{title} has {len(alone)} save{'' if len(alone) == 1 else 's'} more"
            return "unsure", None, text, always(f"Not the same: {text}.")

        if ahead:
            text = ", ".join(f"{further[0]} is further in {title}" if further else f"{alone[0]} is only in {title}" for title, further, alone in ahead)
            return "split", None, text, always(f"No copy is further in everything: {text}.")

        if all(save and save["digest"] == row["each"][0]["digest"] for row in cards for save in row["each"]):
            return "same", None, "", always("The saves on the cards are the same; only the rest of the card is not.")

    return "unsure", None, why, always(f"Not sure which is further: {why}.")


def side_by_side(sm, left, right, titles, game, width=82, about=None):
    """
    Two copies next to each other: a line for each fact, the higher / newer one marked. left / right: {relative name: Path}.
    Returns the lines (the normal menus print them, gaming mode shows them above its choices). Everything in them comes from compare_data (16.0).
    """
    data = compare_data(sm, game, left, right, titles, about)
    sides, cards = data["sides"], data["cards"]
    wide = min(25, max([16] + [len(row["label"]) + 2 for row in data["facts"]]))
    col = (width - 4 - wide) // 2
    cut = lambda text, room=col - 1: text if len(text) <= room else text[:room - 3] + "..."
    lines = [f"  {'':<{wide}}{cut(titles[0].upper()):<{col}}{cut(titles[1].upper())}", "  " + "-" * (width - 4)]

    def row(label, values, shown, word, brief=None):
        marks = ["", ""]

        if None not in values and values[0] != values[1]:
            marks[0 if values[0] > values[1] else 1] = f"  <- {word}"

        number = re.search(r" save \d+$", label) if brief else None      # a long name keeps the number of its save
        label = cut(label[:number.start()], wide - 1 - len(number[0])) + number[0] if number else cut(label, wide - 1)
        shown = [b if brief and len(str(s)) > col - 1 - len(m) else s for s, b, m in zip(shown, brief or shown, marks)]
        cells = [cut(str(s), col - 1 - len(m)) + m for s, m in zip(shown, marks)]
        lines.append(f"  {label:<{wide}}{cells[0]:<{col}}{cells[1]}".rstrip())

    facts = [line for line in data["facts"] if line["differs"]] if len(data["facts"]) > 6 else data["facts"]

    for line in facts[:8]:
        row(line["label"], line["numbers"], line["shown"], "further", line["short"] if cards else None)

    if len(facts) > 8 and cards:
        lines.append(f"  ... and {len(facts) - 8} more")

    for slot in [slot for slot in data["slots"] if slot["differs"]][:max(8 - min(len(data["facts"]), 8), 3)]:
        row(slot["name"].split(" [")[0].capitalize(), (None, None), slot["shown"], "")

    row("Newest file", [int(side["newest"] // 60) if side["newest"] else None for side in sides], [sm.format_time(side["newest"]) for side in sides], "newer")

    if about:
        for label, shown in (("Made on", [side["device"] or "-" for side in sides]), ("Backed up", [sm.format_time(side["backed_up"]) for side in sides])):
            if set(shown) != {"-"}:
                row(label, (None, None), shown, "")

    row("Size", (None, None), [f"{sm.human_size(side['size'])} in {side['files']} file(s)" for side in sides], "")
    lines.append(f"  {'Files':<{wide}}{data['same']} the same, {data['different']} different, {sides[0]['only']} only left, {sides[1]['only']} only right")
    last = [f"  => {data['verdict_raw']}"] + [f"  {only_text(titles[one['side']].upper(), one['saves'])}" for one in data["only"]]
    return lines + [part for line in last for part in textwrap.wrap(line, width, initial_indent="  ", subsequent_indent="     ")]


def only_text(title, saves):
    """16.0: 'Only in PC: 1 save (Parasite Eve save 2: PE-03/02:04:55/DAY2).'"""
    return (f"Only in {title}: {len(saves)} save{'' if len(saves) == 1 else 's'} (" + ", ".join(f"{save['label']}: {save['shown']}" for save in saves[:2])
            + (f" and {len(saves) - 2} more" if len(saves) > 2 else "") + ").")


def compare_short(sm, game, left, right, titles, most=5, kept=None):
    """
    16.0: the comparison in a few lines for a question that pops up: which one is further, and what is not the same. Without a table: a pop-up has no fixed
    width for its letters. [] when nothing can be read. kept: what settles() read of the two (its keep); without it they are read here, once.
    """
    memcards.NAME = card_names(sm)

    if not kept:                                             # not read_game: see _settles
        readings = [read(files, str(game.get("SwitchTitleID") or ""), str(game.get("Name") or "")) for files in (left, right)]
        kept = {"readings": readings, "slots": [every_slot(sm, files, reading) for files, reading in zip((left, right), readings)]}

    data = compare_copies(sm, game, (left, right), titles, kept=kept)

    if data["state"] == "unread":
        return []

    rows = [row for row in data["rows"] if row["differs"]]
    return [data["verdict"]] + [f"{row['label']}: " + ", ".join(f"{shown if shown != '-' else 'nothing'} ({title})" for shown, title in zip(row["short"], titles))
                                for row in rows[:most - 1]] + ([f"... and {len(rows) - most + 1} more"] if len(rows) > most - 1 else [])


def compare_cells(sm, data, most=12):
    """
    16.0: a comparison as the rows of the panel (FORMAT 1 in deckpanel.py): a table with a column for each copy, however many there are, the furthest value of
    a line green; under it which copy is furthest and why. More than `most` lines: only those that differ, and how many are left out.
    """
    line = lambda label, texts, best=(): {"kind": "cells", "cells": [{"text": label, "level": "dim"}] + [{"text": text, "level": "ok"} if n in best else text for n, text in enumerate(texts)]}
    rows = data["rows"] if len(data["rows"]) <= most else [row for row in data["rows"] if row["differs"]]
    titles, saved = [side["title"] for side in data["sides"]], [side["saved"] for side in data["sides"]]
    table = [{"kind": "cells", "cells": [{"text": text, "level": "dim"} for text in ["", *titles]]}]
    table += [line("Saved", [sm.format_time(when) for when in saved])] if any(saved) else []
    table += [line(row["label"], row["short"], row["best"]) for row in rows[:most]]
    table += [{"small": f"... and {len(rows) - most} more"}] if len(rows) > most else []

    if data["best"] is not None:
        return table + [{"text": f"{'Probably furthest' if data['probably'] else 'Furthest'}: {titles[data['best']]}", "small": f"Nothing that can be read is lower in it: {data['why']}.", "level": "ok"}]

    alone = " ".join(only_text(titles[one["side"]], one["saves"]) for one in data["only"])
    return table + [dict({"text": data["verdict"], "level": "ok" if data["state"] == "same" else "warn"}, **({"small": alone} if alone else {}))]


def show(sm, copies, readings):
    """All copies of one game, numbered. Returns the number of the furthest (from 0) or None."""
    strange = [odd(sm, copies[0]["files"], copy["files"]) for copy in copies] if copies else []
    ranked = [n for n in range(len(copies)) if not strange[n]]
    best, why = judge([readings[n] for n in ranked])
    best = ranked[best] if best is not None else None

    for number, (copy, reading) in enumerate(zip(copies, readings), start=1):
        print(f"\n {number:>2}  {copy['label']}{'    <== FURTHEST' if best == number - 1 else ''}")
        print(f"       {strange[number - 1] or short(reading, 74) or '(how far cannot be read)'}")
        print(f"       newest file {sm.format_time(copy['newest'])}, {sm.human_size(copy['size'])}, {copy['count']} file(s)"
              + (f"; also in {len(copy['also'])} more place(s)" if copy["also"] else ""))

    if len(ranked) > 1:
        print("\n  " + (f"Furthest: {best + 1}  ({why})" + (". Read by a general rule: check it in the game." if any(r["guess"] for r in readings) else "")
                        if best is not None else f"Not sure which is furthest: {why}."))
        rows = by_game([readings[n] for n in ranked])

        for game, where, text in rows[:15]:                  # a memory card: each game on it
            print(f"     {game[:44]:<46}furthest in {', '.join(str(ranked[n] + 1) for n in where)}: {text[:60]}")

        if len(rows) > 15:
            print(f"     ... and {len(rows) - 15} more games that differ")

        # 16.0: a second save of a game stands behind the best one; it is named when not every card has it
        extra = [row for row in card_saves([readings[n] for n in ranked]) if row["several"] and None in row["each"]]

        for row in extra[:8]:
            where = [str(ranked[n] + 1) for n, save in enumerate(row["each"]) if save]
            print(f"     {row['label'][:44]:<46}only in {', '.join(where)}: {next(save['shown'] for save in row['each'] if save)[:60]}")

        if len(extra) > 8:
            print(f"     ... and {len(extra) - 8} more saves that not every card has")

    return best


def use_copy(sm, game, copy, config, platform):
    """Puts the chosen copy in the place of this device's save, by the ways that keep the old one."""
    settings, use = config.get("Settings", {}), copy["use"]

    if use[0] == "here":
        return "That is the save this device uses now. Nothing to do; it is sent with the next backup."

    if use[0] == "step":
        import instep
        return instep.choose(sm, settings, platform, use[1], use[2])

    return sm.restore_version(game, use[1], config, platform)


def one_game(sm, game, config, platform, roots, look):
    settings = config.get("Settings", {})

    with sm.Progress("Reading every copy"):
        copies = gather(sm, game, settings, platform, roots, versions=True)
        readings = [read_game(sm, game, copy["files"]) for copy in copies]

    print(f"\n{sm.shown_name(game)}: {len(copies)} different cop{'y' if len(copies) == 1 else 'ies'}")
    show(sm, copies, readings)

    if len(copies) < 2 or look:
        return 0

    pick = sm.ask("\nUse which copy on this device? Your save is kept first. (number, Enter = cancel): ").strip()

    if not (pick.isdigit() and 1 <= int(pick) <= len(copies)):
        print("Nothing was changed.")
        return 0

    chosen, here = copies[int(pick) - 1], next((c for c in copies if c["use"][0] == "here"), None)

    if here and chosen is not here:
        print("\n" + "\n".join(side_by_side(sm, chosen["files"], here["files"], ("The copy you chose", "This device now"), game)))

        if sm.ask("\nClose the game first. Use that copy? [y/N]: ").strip().lower() != "y":
            print("Nothing was changed.")
            return 0

    if chosen is here:
        result = use_copy(sm, game, chosen, config, platform)
    else:
        import solving

        with solving.replacing(sm, config, platform, game, solving.typed(sm)) as why:      # 16.0: not while the game is open
            result = why or use_copy(sm, game, chosen, config, platform)

            if chosen["use"][0] == "step" and sm.did_what(result) == "kept":
                sm.finish_linked(config, platform)          # 16.0: its entries go to the NAS at once, as after a choice in NEEDS YOU

    print(result)
    sm.plog.info("FURTHEST %s: chose %s: %s", game["Name"], chosen["label"], result)

    if chosen["use"][0] not in ("here", "step") and sm.did_what(result) == "restored":      # 15.9.4: a restore, so the same question as after one
        sm.choose_after_restore(game, settings, platform, sm.get_device_name(settings, platform))

    return 0


def run(sm, config, platform, args):
    """python savemanager.py furthest [game] [--look]"""
    settings = config.get("Settings", {})
    roots = [(name, Path(root)) for name, root in zip(("NAS", "Local"), sm.get_roots(settings, platform)) if root and sm.reachable(root)]

    if not any(name == "NAS" for name, _ in roots):
        print("(The NAS is not reachable: only what is on this device is compared.)")

    if getattr(args, "game", None) or getattr(args, "ask", False):
        game = sm.choose_game(config["Games"], getattr(args, "game", None))
        return 1 if game is None else one_game(sm, game, config, platform, roots, getattr(args, "look", False))

    games = sm.available_games(config["Games"], settings, platform)
    away, unsure, blind, mixed, fine = [], [], [], [], 0

    def look_at(game):
        try:
            copies = gather(sm, game, settings, platform, roots)
            return game, copies, [read_game(sm, game, copy["files"]) for copy in copies] if len(copies) > 1 else []
        except OSError as error:
            return game, None, error.__class__.__name__

    if games:
        sm.also_known(games[0])                             # the name lists are read once, before the threads start

    with sm.Progress("Comparing the copies of every game", total=len(games)) as bar, ThreadPoolExecutor(8) as pool:      # mostly waiting for the NAS
        for game, copies, readings in pool.map(look_at, games):
            bar.step(game["Name"])

            if copies is None:
                unsure.append((game, f"could not be compared ({readings})"))
                continue

            strange = [(copy["label"], odd(sm, copies[0]["files"], copy["files"])) for copy in copies]
            mixed += [(game, f"{label}: {text}") for label, text in strange if text]
            readings = [r for r, (_, text) in zip(readings, strange) if not text]
            copies = [c for c, (_, text) in zip(copies, strange) if not text]
            best, why = judge(readings)

            if len(copies) < 2 or (best is not None and copies[best]["use"][0] == "here"):
                fine += 1
            elif best is not None:
                away.append((game, f"{copies[best]['label']}  ({why})" + (", probably" if any(r["guess"] for r in readings) else "")))
            elif all(numbers(r) for r in readings):
                more = [name for name, where, _ in by_game(readings) if 0 not in where]
                unsure.append((game, "further in another copy: " + ", ".join(more) if more else why))
            else:
                blind.append((game, f"{len(copies)} different copies"))

    for heading, rows in (("FURTHER SOMEWHERE ELSE than on this device", away), ("NOT SURE", unsure),
                          ("DIFFERENT COPIES, how far they are cannot be read", blind),
                          ("MAY NOT BE A SAVE OF THIS GAME (left out of the comparison)", mixed)):
        if rows:
            print(f"\n{heading}: {len(rows)}")

            for game, text in rows:
                print(f"   {sm.shown_name(game)[:50]:<52}{text}")

    print(f"\n{fine} game(s): this device has the furthest save, or there is only one. Nothing was changed.")
    print('One game with all its versions, and choose:  python savemanager.py furthest "<game>"')
    sm.plog.info("FURTHEST all: %d elsewhere, %d not sure, %d not readable, %d fine", len(away), len(unsure), len(blind), fine)
    return 0
