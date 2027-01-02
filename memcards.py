#!/usr/bin/env python3
"""
Game Save Manager 15.6.0: looks inside memory cards. PS1 (.mcd .mcr .srm .gme .vmp), PS2 (.ps2, a folder card, one game's folder) and
GameCube (.gci, .raw). Only reads, but for Ps2Card (16.7), which puts one game on a PS2 card in memory; instep.py writes it. saveread.py asks facts(files); what each format looks like is in docs/SAVE_FORMATS.md.

Every game on a card becomes one fact: the play time, percent or level that the game itself writes in the name of its save (what the
console's own card screen shows), or hearts for two Zelda games. A game that writes nothing of the kind gets a fingerprint ("unread"):
when two copies differ in such a game no copy is called furthest because of the others.
each_save (16.0) has every save on the card by itself: a second save of a game that one card has and the other one has not is seen there.
"""
import hashlib
import re
import struct
import unicodedata
from datetime import datetime, timedelta, timezone

PS1_SIZE = 131072
PS2_MAGIC = b"Sony PS2 Memory Card Format"
BIGGEST = 40 * 1024 * 1024
NAME = lambda code: ""                     # saveread sets it: game ID -> name (gameids.py)


def plain(raw, code="cp932"):
    """A title as the console shows it, in ordinary letters."""
    return " ".join(unicodedata.normalize("NFKC", raw.decode(code, "replace")).replace("�", " ").split())


# ---------------------------------------------------------------- the cards: [(id, text, bytes)]
def ps1(raw):
    """None = no PS1 card; else its saves."""
    start = next((at for at in (0, 128, 3904) if raw[at:at + 2] == b"MC" and len(raw) >= at + PS1_SIZE and raw[at + 127] == 0x0e), None)

    if start is None:
        return None

    card, found = raw[start:start + PS1_SIZE], []

    for number in range(1, 16):
        entry = card[number * 128:number * 128 + 128]

        if entry[0] != 0x51:                                 # 0x51 = the first block of a save
            continue

        blocks, here = [], number

        while 1 <= here <= 15 and here not in blocks:
            blocks.append(here)
            here = struct.unpack_from("<H", card, here * 128 + 8)[0] + 1

        data = b"".join(card[n * 8192:n * 8192 + 8192] for n in blocks)
        title = data[4:68]
        end = next((i for i in range(0, 64, 2) if title[i:i + 2] == b"\0\0"), 64)
        found.append((entry[10:30].split(b"\0")[0].decode("latin-1"), plain(title[:end].split(b"\0")[0]), data))

    return found


def icon_title(icon):
    if icon[:4] != b"PS2D":
        return ""

    title, cut = icon[0xc0:0x104], struct.unpack_from("<H", icon, 6)[0]     # the second line of the title starts at byte `cut`
    title = title[:cut] + b" " + title[cut:] if 0 < cut < 68 and cut % 2 == 0 else title
    return plain(title.split(b"\0")[0])


class Save(tuple):
    """16.11: one save as the readers give it, and besides: saved = when the game wrote it, by the card itself (seconds, 0 = not known); card = the card it is on."""
    saved, card = 0, ""

    @classmethod
    def of(cls, parts, saved=0, card=""):
        made = cls(parts)
        made.saved, made.card = saved, card
        return made


def index_time(text):
    """When the game wrote a save on a card that is a folder: PCSX2 keeps it in _pcsx2_index, by the clock of Japan. The dates of the files on a NAS are those of the upload."""
    times = [int(n) for n in re.findall(r"timeModified: (\d{9,11})\b", text)]
    return max(times) - 9 * 3600 if times else 0


def ps2_save(name, files, saved=0):
    """One game's folder: (id, text, bytes). Icons and the emulator's own notes are left out."""
    keep = {k: v for k, v in files.items() if not k.startswith("_pcsx2_") and k != "icon.sys" and not k.lower().endswith((".ico", ".icn"))}
    return Save.of((name, icon_title(files.get("icon.sys", b"")), b"".join(k.encode("utf-8", "replace") + b"\0" + keep[k] for k in sorted(keep))), saved)


def ps2(raw):
    """None = no PS2 card; else its saves. Pages may have 16 more bytes each (error check)."""
    if not raw.startswith(PS2_MAGIC):
        return None

    page, per_cluster = struct.unpack_from("<HH", raw, 0x28)
    clusters, first, _, root = struct.unpack_from("<IIII", raw, 0x30)
    tables = struct.unpack_from("<32I", raw, 0x50)

    if page != 512 or not 1 <= per_cluster <= 16 or not 0 < clusters <= 1 << 20:
        raise ValueError("a card of another shape")

    step, size = page + 16 if len(raw) >= clusters * per_cluster * (page + 16) else page, page * per_cluster
    cluster = lambda n: b"".join(raw[(n * per_cluster + i) * step:(n * per_cluster + i) * step + page] for i in range(per_cluster))
    each, known = size // 4, {}

    def after(n):
        block = n // each

        if block not in known:
            table = struct.unpack_from("<I", cluster(tables[block // each]), block % each * 4)[0]
            known[block] = struct.unpack(f"<{each}I", cluster(table))

        return known[block][n % each]

    def read(n, length):
        parts, seen = [], set()

        while len(parts) * size < length and n not in seen:
            seen.add(n)
            parts.append(cluster(first + n))
            n = after(n)

            if n == 0xffffffff or not n & 0x80000000:
                break

            n &= 0x7fffffff

        return b"".join(parts)[:length]

    def entries(n, count):
        table = read(n, min(count, 4096) * 512)

        for at in range(0, len(table), 512):
            mode, _, length = struct.unpack_from("<HHI", table, at)
            name = table[at + 64:at + 96].split(b"\0")[0].decode("latin-1")

            if mode & 0x8000 and name not in (".", ".."):
                yield name, mode, length, struct.unpack_from("<I", table, at + 16)[0], ps2_time(table[at + 24:at + 32])

    found = []

    for name, mode, length, where, _ in entries(root, struct.unpack_from("<I", read(root, 512), 4)[0]):
        if mode & 0x20:
            inside = [one for one in entries(where, length) if one[1] & 0x10]
            found.append(ps2_save(name, {n: read(c, size_) for n, _, size_, c, _ in inside}, max((one[4] for one in inside), default=0)))

    return found


def gci(raw):
    """One GameCube save: 64 bytes about it, then the save itself. (id, text, bytes, its name on the card: a game can have more than one)."""
    blocks, text = struct.unpack_from(">H", raw, 0x38)[0], struct.unpack_from(">I", raw, 0x3c)[0]

    if len(raw) != 64 + blocks * 8192 or not re.match(rb"[A-Z0-9]{6}", raw):
        return None

    both = raw[64 + text:64 + text + 64] if text < len(raw) else b""
    return raw[:6].decode(), " ".join(plain(part.split(b"\0")[0]) for part in (both[:32], both[32:]) if part), raw[64:], raw[8:40].split(b"\0")[0].decode("latin-1")


def gamecube(raw):
    """None = no GameCube card; else its saves. The list and the block table are kept twice: the newer one counts."""
    if len(raw) < 0x80000 or len(raw) % 0x80000 or struct.unpack_from(">H", raw, 0x22)[0] * 0x20000 != len(raw):
        return None

    newer = lambda a, b, at, form: a if struct.unpack_from(form, raw, a + at)[0] >= struct.unpack_from(form, raw, b + at)[0] else b
    names, table, found = newer(0x2000, 0x4000, 0x1ffa, ">h"), newer(0x6000, 0x8000, 4, ">h"), []

    for at in range(names, names + 127 * 64, 64):
        if raw[at] == 0xff:
            continue

        here, count = struct.unpack_from(">HH", raw, at + 0x36)
        parts = []

        while 5 <= here < len(raw) // 8192 and len(parts) < count:
            parts.append(raw[here * 8192:here * 8192 + 8192])
            here = struct.unpack_from(">H", raw, table + here * 2)[0]

        save = gci(raw[at:at + 64] + b"".join(parts))

        if save:
            found.append(save)

    return found


def saves(files):
    """[(system, id, text, bytes)] of every card in {relative name: Path}, a GameCube save with its name on the card behind it; None when there is no card at all."""
    found, seen, folders = [], False, {}

    def add(system, some, card=""):
        nonlocal seen

        if some is not None:
            seen = True
            found.extend(Save.of((system, *save), getattr(save, "saved", 0), card) for save in some)

    for name, path in sorted(files.items()):                 # 16.0: two cards in one save: the same order in every copy
        size, low, (folder, slash, last) = path.stat().st_size, name.lower(), name.rpartition("/")

        if folder + slash + "icon.sys" in files:
            folders.setdefault(folder, {})[last] = path
        elif size in (PS1_SIZE, PS1_SIZE + 128, PS1_SIZE + 3904) and not low.endswith((".png", ".jpg")):
            add("PS1", ps1(path.read_bytes()))
        elif low.endswith((".ps2", ".mc2", ".bin")) and 0x100000 <= size <= BIGGEST:
            with open(path, "rb") as f:
                card = f.read(28).startswith(PS2_MAGIC)

            add("PS2", ps2(path.read_bytes()) if card else None, last)
        elif low.endswith((".gci", ".raw", ".gcp")) and 8192 <= size <= BIGGEST:
            raw = path.read_bytes()
            one = gci(raw) if low.endswith(".gci") else None
            add("GC", [one] if one else None if low.endswith(".gci") else gamecube(raw))

    for folder, inside in folders.items():
        if inside["icon.sys"].stat().st_size >= 0x104 and sum(p.stat().st_size for p in inside.values()) <= BIGGEST:
            icon = inside["icon.sys"].read_bytes()

            if icon[:4] == b"PS2D":
                raw = {n: p.read_bytes() for n, p in inside.items()}
                above, _, own = folder.rpartition("/")
                add("PS2", [ps2_save(own or "this game", raw, index_time(raw.get("_pcsx2_index", b"").decode("latin-1")))], above.split("/")[-1])

    return found if seen else None


# ---------------------------------------------------------------- how far
def zelda(code, data):
    """Hearts in The Wind Waker (4 units a heart) and Twilight Princess (5 pieces a heart): the most of the three slots."""
    start, slot, unit, least = {"GZL": (0x2008, 0x770, 4, 12), "GZ2": (0x4008, 0xa94, 5, 15)}.get(code[:3], (0, 0, 1, 0))
    found = [struct.unpack_from(">H", data, start + n * slot)[0] for n in range(3)] if start and len(data) >= start + 3 * slot else []
    found = [n for n in found if least <= n <= 20 * unit]
    return max(found) / unit if found else None


def progress(system, code, text, data):
    """(number, words) or None. A clock time next to a date is no play time; the GameCube writes only dates."""
    if system == "GC":
        hearts = zelda(code, data)
        return hearts and (hearts, "hearts", f"{hearts:g} hearts")

    if re.search(r"\d{1,4}[/.-]\d{1,2}[/.-]\d{1,4}(?!\d*:)", text):
        return None

    time = re.search(r"(?<![\d:])(\d{1,3}):([0-5]\d)(?::([0-5]\d))?(?![\d:])", text)
    percent = re.findall(r"%(\d{1,3})(?!\d)", text) or re.findall(r"(?<!\d)(\d{1,3}) ?%", text)
    level = re.search(r"(?i)(?<![a-z])(?:lv|lvl|level)[. :]*(\d{1,3})(?!\d)", text)

    if time:
        return int(time[1]) * 3600 + int(time[2]) * 60 + int(time[3] or 0), "time", text

    return (max(map(int, percent)), "percent", text) if percent else (int(level[1]), "level", text) if level else None


def game_id(system, code):
    """BASLUS-00067DRAX00 -> SLUS-00067: all saves of one game together. GameCube: with the maker, so a changed game stays apart."""
    disc = re.match(r"B[A-Z]([A-Z]{4})[-P_]?(\d{5})", code)
    return f"{disc[1]}-{disc[2]}" if disc else code


def label_of(system, code):
    """The game as facts() calls it, the same in every copy; what is in brackets is not shown."""
    game = game_id(system, code)
    return f"{NAME(game) or game} [{game}]"


def in_short(read, text):
    """The play time, percent or level alone, for a narrow column: '2:04:55'."""
    if not read:
        return text or "a save"

    number, kind, words = read

    if kind == "time":
        return f"{number // 3600}:{number % 3600 // 60:02}" + (f":{number % 60:02}" if number % 60 else " h")

    return {"percent": f"{number}%", "level": f"level {number}"}.get(kind, words)


def each_save(files, found=None):
    """
    16.0: every save on the cards by itself: {key: {"game": as in facts, "kind", "number": how far (0 = cannot be read), "shown": the save's own text,
    "short", "digest"}}. The key is its name on the card (with the ID of the game in it): that stays the same when a card is copied or its blocks are moved.
    The same name on two cards of one save: '#2' behind the second one. found: what saves(files) gave, when that was asked already.
    """
    each = {}

    for one in (saves(files) if found is None else found) or ():
        system, code, text, data, *name = one

        if code[2:] == "DATA-SYSTEM":
            continue

        base, copy, read = " ".join((system, code, *name)), 2, progress(system, code, text, data)
        key = base

        while key in each:
            key, copy = f"{base} #{copy}", copy + 1

        each[key] = {"game": label_of(system, code), "kind": read[1] if read else "", "number": read[0] if read else 0, "shown": read[2] if read else text or "a save",
                     "short": in_short(read, text), "digest": hashlib.sha256(data).hexdigest(), "saved": getattr(one, "saved", 0), "card": getattr(one, "card", "")}

    return each


def facts(files, found=None):
    """(facts, {game: fingerprint of what cannot be read}) for the copy, or None when it has no memory card. found: as for each_save."""
    found = saves(files) if found is None else found

    if found is None:
        return None

    games, rows, unread = {}, [], {}

    for system, code, text, data, *_ in found:
        if code[2:] != "DATA-SYSTEM":                        # the console's own settings
            games.setdefault((system, game_id(system, code)), []).append((code, text, data))

    total = sum(map(len, games.values()))
    rows.append({"label": "Memory card", "number": 1 if total else 0, "shown": f"{total} save(s)" if total else "empty"})

    for (system, code), each in sorted(games.items()):
        read = [progress(system, c, text, data) for c, text, data in each]
        words, label, kinds = each[0][1], label_of(system, each[0][0]), {r[1] for r in read if r}

        if None not in read and len(kinds) == 1:
            best = max(read)
            rows.append({"label": label, "number": best[0], "shown": best[2] + (f" (best of {len(each)})" if len(each) > 1 else "")})
            kind = kinds.pop()
        else:
            rows.append({"label": label, "number": 0, "shown": f"{len(each)} save(s)" + (f": {words}" if words else "")})
            kind = ""

        # with a play time the same number is the same save; with a level or hearts it may still be another one
        unread[label] = kind, set() if kind == "time" else {hashlib.sha256(data).hexdigest() for _, _, data in each}


    return rows, unread


# ---------------------------------------------------------------- 16.7: one game on a PS2 card that is a file, read whole and written (keep in step with a card that is a folder)
def _masks():
    odd = lambda b: bin(b).count("1") & 1
    return [sum(odd(b & m) << i for i, m in enumerate((0x55, 0x33, 0x0f, 0x00, 0xaa, 0xcc, 0xf0))) for b in range(256)], [odd(b) for b in range(256)]


MASKS, ODD = _masks()
PS2_DIR, PS2_FILE, FREE, LAST = 0x8427, 0x8497, 0x7fffffff, 0xffffffff


def ecc(page):
    """The 16 bytes behind a page of 512 on a card: three control bytes for each 128."""
    out = bytearray()

    for at in range(0, 512, 128):
        columns, one, two = 0x77, 0x7f, 0x7f

        for n, byte in enumerate(page[at:at + 128]):
            columns ^= MASKS[byte]

            if ODD[byte]:
                one ^= ~n & 0x7f
                two ^= n

        out += bytes((columns, one, two))

    return bytes(out) + bytes(4)


def ps2_time(raw):
    """The date of a file on a card (the clock of a PS2 is Japan's) as seconds; 0 = none."""
    try:
        return datetime(raw[6] | raw[7] << 8, raw[5], raw[4], raw[3], raw[2], raw[1], tzinfo=timezone(timedelta(hours=9))).timestamp()
    except ValueError:
        return 0


def ps2_date(seconds):
    d = datetime.fromtimestamp(seconds, timezone(timedelta(hours=9)))
    return bytes((0, d.second, d.minute, d.hour, d.day, d.month, d.year & 255, d.year >> 8))


class Ps2Card:
    """
    A PS2 card in one file, in memory. games() = its saves; put(name, files) replaces one of them, and nothing else. What is written is read back from the new card and compared,
    also every other game on it, before anybody gets it (image()). A card of another shape, or one that is full, raises OSError and nothing was written.
    """
    def __init__(self, raw):
        self.raw = bytearray(raw)

        if not raw.startswith(PS2_MAGIC):
            raise OSError("this is no PS2 memory card in one file")

        page, self.per = struct.unpack_from("<HH", raw, 0x28)
        clusters, self.first, self.count, self.root = struct.unpack_from("<IIII", raw, 0x30)
        self.tables, self.size = struct.unpack_from("<32I", raw, 0x50), 512 * self.per

        if page != 512 or not 1 <= self.per <= 16 or not 0 < clusters <= 1 << 20 or len(raw) < clusters * self.size:
            raise OSError("a memory card of another shape")

        self.step, self.each = 528 if len(raw) >= clusters * self.per * 528 else 512, self.size // 4
        self.count = min(self.count, clusters - self.first)

    # ---- clusters
    def read(self, n):
        return b"".join(self.raw[(n * self.per + i) * self.step:(n * self.per + i) * self.step + 512] for i in range(self.per))

    def write(self, n, data):
        for i in range(self.per):
            at, page = (n * self.per + i) * self.step, data[i * 512:i * 512 + 512]
            self.raw[at:at + self.step] = page + (ecc(page) if self.step == 528 else b"")

    def spot(self, n):
        """(cluster, place in it) of the entry for n in the table of clusters."""
        block = n // self.each
        return struct.unpack_from("<I", self.read(self.tables[block // self.each]), block % self.each * 4)[0], n % self.each * 4

    def after(self, n):
        where, at = self.spot(n)
        return struct.unpack_from("<I", self.read(where), at)[0]

    def link(self, n, value):
        where, at = self.spot(n)
        table = bytearray(self.read(where))
        struct.pack_into("<I", table, at, value)
        self.write(where, bytes(table))

    def chain(self, n):
        found = []

        while n != LAST & 0x7fffffff and n != LAST:
            if n in found or n >= self.count:
                raise OSError("the list of this memory card is damaged")

            found.append(n)
            n = self.after(n)

            if n != LAST and not n & 0x80000000:
                raise OSError("the list of this memory card is damaged")

            n = n if n == LAST else n & 0x7fffffff

        return found

    def data(self, n, length):
        return b"".join(self.read(self.first + one) for one in self.chain(n))[:length] if length else b""

    def store(self, data):
        """Writes this on free places of the card: the first one."""
        need, found = max(1, -(-len(data) // self.size)), []

        for n in range(self.count):
            if len(found) == need:
                break

            if not self.after(n) & 0x80000000:
                found.append(n)

        if len(found) < need:
            raise OSError("the memory card is full")

        for number, n in enumerate(found):
            self.write(self.first + n, data[number * self.size:(number + 1) * self.size].ljust(self.size, b"\0"))
            self.link(n, found[number + 1] | 0x80000000 if number + 1 < need else LAST)

        return found[0]

    # ---- folders
    def entries(self, n, count):
        table = self.data(n, count * 512)
        return [table[at:at + 512] for at in range(0, len(table), 512)]

    @staticmethod
    def about(entry):
        mode, _, length = struct.unpack_from("<HHI", entry)
        return mode, length, struct.unpack_from("<I", entry, 16)[0], entry[64:96].split(b"\0")[0].decode("latin-1")

    def top(self):
        return self.entries(self.root, struct.unpack_from("<I", self.read(self.first + self.root), 4)[0])

    def games(self):
        """{name of the save: {file: (bytes, date)}}"""
        found = {}

        for entry in self.top()[2:]:
            mode, count, where, name = self.about(entry)

            if not mode & 0x8000 or not mode & 0x20:
                continue

            files = found[name] = {}

            for inner in self.entries(where, count)[2:]:
                kind, length, at, file = self.about(inner)

                if kind & 0x8000 and kind & 0x20:
                    raise OSError(f"{name} has a folder in it")

                if kind & 0x8000:
                    files[file] = self.data(at, length), ps2_time(inner[24:32])

        return found

    def put(self, name, files):
        """files {name: (bytes, date)}: this save is made exactly these files. The entry of a file that was there keeps its kind and place."""
        if not files or any(not 0 < len(n.encode("latin-1", "replace")) < 32 or "/" in n or "?" in n.encode("latin-1", "replace").decode("latin-1") for n in [name, *files]):
            raise OSError("these files cannot be on a PS2 memory card")

        before, top = self.games(), self.top()
        place = next((i for i, e in enumerate(top) if i > 1 and self.about(e)[0] & 0x8000 and self.about(e)[3] == name), None)
        date, old, folder = ps2_date(max(when for _, when in files.values()) or 946684800), [], None

        if place is not None:
            _, count, where, _ = self.about(top[place])
            folder = top[place]
            old = self.entries(where, count)

            for inner in old[2:]:
                mode, length, at, _ = self.about(inner)

                if mode & 0x8000 and length:
                    self.free(at)

            self.free(where)
        else:
            place = next((i for i, e in enumerate(top) if i > 1 and not self.about(e)[0] & 0x8000), len(top))

        def entry(mode, length, where, called, like=None, when=date):
            made = bytearray(like or struct.pack("<HHI", mode, 0, length) + when + bytes(48) + called.encode("latin-1").ljust(32, b"\0") + bytes(416))
            struct.pack_into("<I", made, 4, length)
            struct.pack_into("<I", made, 16, where)
            made[24:32] = when
            return bytes(made)

        known = {self.about(e)[3]: e for e in old[2:] if self.about(e)[0] & 0x8000}
        rows = [entry(PS2_DIR, 0, 0, "."), entry(PS2_DIR, 0, 0, "..")] if len(old) < 2 else old[:2]
        first = bytearray(rows[0])
        struct.pack_into("<II", first, 16, self.root, place)
        rows[0] = bytes(first)

        for file in [n for n in known if n in files] + sorted(n for n in files if n not in known):
            data, when = files[file]
            rows.append(entry(PS2_FILE, len(data), self.store(data) if data else LAST, file, known.get(file), ps2_date(when) if when else date))

        mine = entry(PS2_DIR, len(rows), self.store(b"".join(rows)), name, folder)

        if place == len(top):                               # one more line in the list of the card
            top.append(mine)
            count = bytearray(top[0])
            struct.pack_into("<I", count, 4, len(top))
            top[0] = bytes(count)
            spots = self.chain(self.root)

            if len(top) * 512 > len(spots) * self.size:
                self.link(spots[-1], self.store(mine) | 0x80000000)

        else:
            top[place] = mine

        table = b"".join(top)

        for number, n in enumerate(self.chain(self.root)):
            if table[number * self.size:]:
                self.write(self.first + n, table[number * self.size:(number + 1) * self.size].ljust(self.size, b"\0"))

        now = Ps2Card(bytes(self.raw)).games()

        if {f: d for f, (d, _) in now.pop(name, {}).items()} != {f: d for f, (d, _) in files.items()} or now != {n: f for n, f in before.items() if n != name}:
            raise OSError("the memory card was not right after the change: it was left as it is")

    def free(self, n):
        for one in self.chain(n):
            self.link(one, FREE)

    def image(self):
        return bytes(self.raw)
