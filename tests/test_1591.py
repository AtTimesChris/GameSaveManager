"""15.9.0 checks, TODO 325: the furthest save settles a conflict by itself (ConflictPolicy "Furthest"). What and why:
The user asked for it: when both devices changed a save, take the one that is further instead of asking or taking the newest. The danger is a save
that looks further and hides a loss, so most checks here are about NOT deciding.
2     the setting has a fourth value, and it is the default since 15.9.2; without any setting a further save settles it, an unclear one is asked (43).
3-13  saveread.settles: it names a copy only when every slot was read by itself and none is lower, missing or different without being further. A
      further slot 1 must never hide a lost slot 2, a new game in an old slot, an unknown file or a save that cannot be read.
14-16 Readers that guess, see only the best or the sum of all slots, or only one small thing (Echoes: hearts), never decide; every reader stands in the one list with its reason; the
      screens still show what they showed.
17-32 Two made-up devices and one made-up NAS: Sync all, its preview and the check before a game. The further save wins although it is OLDER by date,
      the other save is in Versions before anything is replaced, screen and log say which one won and why. When it cannot decide it asks exactly
      as Ask does, with one line more. Ask, AutoNewest and AlwaysLocal work as before.
33-34 How long reading a 20 MB save takes, and that no file is read more than once for its progress and once for its fingerprint (before a game that
      one is known already): the start of a game must not get noticeably slower.
35-41 Found by attacking the above (each went wrong before): a further save that was cut off or wiped by a crash replaced a good one; a few seconds
      more were called further, "20:00 h against 20:00 h"; in A Link to the Past a new game (3 hearts, or another name) and a bow, sword or bottle
      that only the other save has were not seen; "against nothing" was said of what could not be read; a slot that this device's rules leave out
      disappeared from the NAS without a question.
Everything is made up; no real save, no real NAS."""
import argparse, contextlib, io, json, os, re, shutil, struct, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work).resolve(); nas = w / "nas"; nas.mkdir(); res = []; D = {}
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:600]}")
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep
for k in ("SteamTenfoot", "SteamGamepadUI", "SteamGameId", "SteamAppId", "SteamOverlayGameId"): os.environ.pop(k, None)
fwd = lambda p: str(p).replace("\\", "/")

master = w / "program"; shutil.copytree(progdir, master)

tick = [0]
def stamp(author): tick[0] += 1; return time.strftime("%Y-%m-%d__%H-%M-%S", time.localtime(time.time() - 9000 + tick[0])) + "__" + author
NAMES = ["Alpha", "Bravo", "Charlie", "Delta", "Echo", "Foxtrot", "Golf", "Hotel", "India", "Juliet", "Kilo", "Lima", "Mike", "November", "Oscar", "Papa", "Quebec", "Romeo", "Sierra", "Tango"]
for dev, plat in (("Deck", "SteamDeck"), ("PC", "Windows")):
    d = w / dev; shutil.copytree(master, d); (w / f"local{dev}").mkdir()
    (d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False, "DeviceName": dev, "KeepInStep": False, "ConflictPolicy": "Furthest", "BackupRoots": {plat: fwd(nas)},
        "FallbackRoots": {plat: fwd(w / f"local{dev}")}}, "Games": [{"Name": n, "Source": fwd(w / "savePC" / n), "SourceSteamDeck": fwd(w / "saveDeck" / n)} for n in NAMES]}))
    sm = load(d, "t1591" + dev); quiet(sm); sm.make_stamp = stamp; c = sm.load_config(); D[dev] = (sm, plat, c, c["Settings"], {g["Name"]: g for g in c["Games"]})
sm, plat, conf, st, G = D["Deck"]
for m in ("saveread", "gameids", "memcards"): sys.modules.pop(m, None)
sys.path.insert(0, str(w / "Deck")); sys.modules["savemanager"] = sm; import saveread as r, memcards
assert r.__file__.startswith(str(w)) and str(sm.SCRIPT_DIR).startswith(str(w))
item = next(i for i in sm.SETTING_ITEMS if i[2] == "ConflictPolicy")
report("2 Settings: Furthest after the three that were there, and it is the default (15.9.2)", item[3] == ("Ask", "AutoNewest", "AlwaysLocal", "Furthest") and sm.setting_default(item[4]) == "Furthest", item)

# ---------------------------------------------------------------- made-up saves, laid out as in docs/SAVE_FORMATS.md
H = 3600
def table(seconds, life=24, more=b""): b = bytearray(0x28 + 4 * 8); b[:4] = b"\4\3\2\1"; struct.pack_into("<I", b, 8, len(b)); struct.pack_into("<8I", b, 0x28, 1, 2, 0xE573F564, int(seconds), 0xFBE01DA1, life, 7, 0xffffffff); return bytes(b) + more
def zelda(*slots, **files): return {**{f"slot_{n:02}/progress.sav": s if isinstance(s, bytes) else table(*(s if isinstance(s, tuple) else (s,))) for n, s in enumerate(slots) if s is not None}, **{k.replace("__", "/").replace("_dot_", "."): v for k, v in files.items()}}
def dread(*slots): return {f"profile{n}/common.bmssv": b"xx" + b"PlayTime\0" + b"12345678" + struct.pack("<f", t) + b"ITEM_MAX_LIFE\0" + b"12345678" + struct.pack("<f", e) for n, (t, e) in enumerate(slots)}
def echo_line(hearts, place=b"Field", when=5): b = bytearray(208); b[:4] = b"Sm\x01\0"; struct.pack_into("<I", b, 0x18, when); b[0x26] = hearts; b[0x30:0x30 + len(place)] = place; return bytes(b)
def echoes(*slots): return {"save.meta": b"head" + b"".join(echo_line(*(s if isinstance(s, tuple) else (s,))) if s is not None else echo_line(0, b"", 0) for s in slots), **{f"slot{n:02}/data.bin": f"{s}".encode() for n, s in enumerate(slots) if s is not None}}
def lttp_part(crystals, pendants, health, story, item=0x340): b = bytearray(0x500); b[item] = 1; b[0x3e5:0x3e7] = b"\xaa\x55"; b[0x37a], b[0x374], b[0x36c], b[0x3c5] = crystals, pendants, health, story; return bytes(b)
def lttp(*slots, name="game.srm", mirror=True):
    b = bytearray(8192)
    for n, s in enumerate(slots):
        if s is not None: part = s if isinstance(s, bytes) else lttp_part(*s); b[n * 0x500:n * 0x500 + 0x500] = part; b[0xf00 + n * 0x500:0xf00 + n * 0x500 + 0x500] = part if mirror else bytes(0x500)
    return {name: bytes(b)}
def scarlet(hour, minute, blocks=40, room=64, other=b"x"):
    out = bytearray()
    def step(s): s ^= (s << 2) & 0xffffffff; s ^= s >> 15; return s ^ ((s << 13) & 0xffffffff)
    for n in range(blocks + 1):
        key, data = (0xEDAFF794, struct.pack("<HHI", hour, minute, 0)) if n == blocks // 2 else (0x1000193 * (n + 7) & 0xffffffff, other * room)
        seed, stream = key, []
        for _ in range(bin(key).count("1")): seed = step(seed)
        while len(stream) < 5 + (len(data) if key == 0xEDAFF794 else 0): stream += [seed >> i & 255 for i in (0, 8, 16, 24)]; seed = step(seed)
        plain = bytes([4]) + struct.pack("<I", len(data)) + data
        out += struct.pack("<I", key) + bytes(a ^ b for a, b in zip(plain, stream)) + plain[len(stream):]
    pad = (r.SV_PAD * (len(out) // len(r.SV_PAD) + 1))[:len(out)]
    return {"main": (int.from_bytes(out, "little") ^ int.from_bytes(pad, "little")).to_bytes(len(out), "little") + bytes(32)}
count = [0]
def put(named):
    count[0] += 1; found = {}
    for name, data in named.items(): p = w / "r" / str(count[0]) / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data); found[name] = p
    return found
GAME = {"zelda": {"Name": "Ocarina"}, "dread": {"Name": "Dread", "SwitchTitleID": "010093801237C000"}, "echoes": {"Name": "Echoes", "SwitchTitleID": "01008CF01BAAC000"},
        "lttp": {"Name": "A Link to the Past"}, "scarlet": {"Name": "Scarlet", "SwitchTitleID": "0100A3D008C5C000"}}
def both(kind, one, two):                                   # asked in both directions: the answer must turn round with the sides
    game = GAME.get(kind, {"Name": kind}); one, two = put(one), put(two); a, b = r.settles(sm, game, one, two), r.settles(sm, game, two, one)
    turned = {"mine": "nas", "nas": "mine", None: None}[a[0]] == b[0]
    plain = r.judge([r.read_game(sm, game, x) for x in (one, two)])[0]        # what the best or the sum of all slots says (15.8.1)
    return a[0] if turned else f"NOT TURNED {a} {b}", a[1], plain

# ---------------------------------------------------------------- settles: when it may decide
got = [both(k, a, b) for k, a, b in (("zelda", zelda(76200), zelda((64920, 24))), ("dread", dread((9000, 299)), dread((7200, 199))),
       ("lttp", lttp((3, 7, 80, 3)), lttp((1, 7, 72, 3))), ("scarlet", scarlet(30, 5), scarlet(28, 50)))]
report("3 one slot, further here: this device's save, and from the other side the NAS one; the reason names both numbers", [g[0] for g in got] == ["mine"] * 4 and got[0][1] == "Play time 21:10 h against 18:02 h"
       and got[2][1] == "Crystals 2 against 1, Hearts 10 against 9" and got[3][1] == "Play time 30:05 h against 28:50 h", got)
got = [both("zelda", zelda(20 * H, 5 * H), zelda(18 * H, 5 * H)), both("dread", dread((9000, 199), (5000, 99)), dread((7200, 199), (5000, 99))), both("lttp", lttp((3, 7, 80, 3), None, (1, 1, 24, 2)), lttp((1, 7, 72, 3), None, (1, 1, 24, 2)))]
report("4 the other slots are the same: decided, and it says which slot", [g[0] for g in got] == ["mine"] * 3 and got[0][1] == "Slot_00: play time 20:00 h against 18:00 h" and got[2][1].startswith("Slot 1: crystals 2 against 1"), got)
got = [both("zelda", zelda(20 * H, 5 * H), zelda(20 * H)), both("zelda", zelda(20 * H, 5 * H), zelda(18 * H)), both("lttp", lttp((3, 7, 80, 3), (1, 1, 24, 2)), lttp((3, 7, 80, 3))), both("dread", dread((9000, 199), (50, 99)), dread((7200, 199)))]
report("5 a slot that only the further save has is no reason to ask", [g[0] for g in got] == ["mine"] * 4 and "only there" in got[0][1], got)

# ---------------------------------------------------------------- settles: when it may not
pairs = [("zelda", zelda(30 * H, 5 * H), zelda(28 * H, 6 * H)), ("dread", dread((9000, 199), (3600, 99)), dread((7200, 199), (5000, 99))), ("lttp", lttp((3, 7, 80, 3), (1, 1, 24, 2)), lttp((1, 7, 72, 3), (1, 1, 32, 2)))]
got = [both(*p) for p in pairs]
report("6 a further slot 1 never hides a lost slot 2 - the best of all slots says 'further' in all of them", [g[0] for g in got] == [None] * 3 and all(g[2] == 0 for g in got) and got[0][1] == "slot_00 is further on this device, slot_01 on the NAS", got)
got = [both("zelda", zelda(30 * H), zelda(28 * H, 6 * H)), both("dread", dread((9000, 199)), dread((7200, 199), (5000, 99))), both("lttp", lttp((3, 7, 80, 3)), lttp((1, 7, 72, 3), (1, 1, 32, 2)))]
report("7 a slot that only the other save has", [g[0] for g in got] == [None] * 3 and all(g[2] == 0 for g in got) and "slot_01 on the NAS" in got[0][1], got)
more = lambda s, extra: {**s, **extra}
got = [both("zelda", zelda(20 * H), zelda(table(20 * H, 24, b"else"))), both("zelda", zelda(20 * H, 5 * H), zelda(18 * H, table(5 * H, 24, b"else"))), both("scarlet", scarlet(30, 5), scarlet(30, 5, other=b"y")),
       both("lttp", lttp((3, 7, 80, 3)), lttp((3, 7, 80, 3, 0x342))), both("lttp", lttp((3, 7, 80, 3)), lttp((5, 7, 80, 3)))]
report("8 the same numbers but another content, in the whole save or in one slot beside a further one", [g[0] for g in got] == [None] * 5 and got[1][2] == 0, got)
got = [both("zelda", zelda(20 * H, 30), zelda(18 * H, 5 * H)), both("zelda", zelda(30 * H), zelda(H / 2)), both("dread", dread((90000, 899)), dread((1200, 99))), both("lttp", lttp((3, 7, 80, 3)), lttp((0, 0, 24, 0))), both("scarlet", scarlet(30, 5), scarlet(0, 40))]
report("9 a new game started in an old slot, on the further or on the other device", [g[0] for g in got] == [None] * 5 and "a new game may have been started on the NAS" in got[1][1] and all(g[2] == 0 for g in got), got)
got = [both("zelda", zelda(20 * H, (18 * H, 40)), zelda(20 * H, (17 * H, 44))), both("lttp", lttp((6, 7, 80, 3)), lttp((1, 7, 72, 3))), both("lttp", lttp((3, 7, 80, 3)), lttp((1, 7, 72, 3, 0x342))), both("dread", dread((9000, 199)), dread((7200, 299)))]
report("10 more of one thing and less of another in one slot; more crystals but one of them missing, or without the hookshot the other one has", [g[0] for g in got] == [None] * 4 and got[2][2] == 0 and got[1][2] == 0, got)
a, b = zelda(20 * H), zelda(18 * H); note = {"extra.sav": b"1"}
got = [both("zelda", a, more(b, note)), both("zelda", more(a, note), more(b, {"extra.sav": b"2"})), both("zelda", more(a, note), b), both("zelda", more(a, note), more(b, note)), both("zelda", more(a, {"option.sav": b"1"}), more(b, {"option.sav": b"22"})), both("zelda", a, more(b, {"slot_01/other.sav": b"1"})),
       both("scarlet", more(scarlet(30, 5), {"backup": b"1"}), more(scarlet(28, 5), {"backup": b"2"})), both("dread", dread((9000, 299)), more(dread((7200, 199)), {"system.bmssv": b"1"})),
       both("zelda", a, more(b, {"slot_00/second.sav": b"1"})), both("zelda", {"progress.sav": table(20 * H), "b.sav": b"1"}, {"progress.sav": table(18 * H), "b.sav": b"2"}), both("scarlet", scarlet(30, 5), more(scarlet(28, 5), {"backup": b"2"}))]
report("11 a file the reader does not know: only the other save has it (also in the folder of a slot), or it differs - asked; the same, only in the further one, the game's options or its own older copy - no reason to ask",
       [g[0] for g in got] == [None, None, "mine", "mine", "mine", None, "mine", None, None, None, "mine"] and "extra.sav is only on the NAS" in got[0][1] and "extra.sav is not the same" in got[1][1], got)
def torn(crystals): s = bytearray(lttp((crystals, 7, 72, 3))["game.srm"]); s[0xf00:0x1400] = lttp_part(crystals, 7, 160, 3); return {"game.srm": bytes(s)}
cut = table(18 * H)[:-9]; damaged = bytes(range(1, 251)) * 5 + bytes(30)
got = [both("zelda", zelda(20 * H, 5 * H), zelda(18 * H, b"junk" * 30)), both("zelda", zelda(20 * H, 5 * H), zelda(18 * H, cut)), both("dread", dread((9000, 199), (5000, 99)), more(dread((7200, 199)), {"profile1/common.bmssv": b"nothing"})),
       both("lttp", lttp((3, 7, 80, 3)), lttp((1, 7, 72, 3), damaged, mirror=False)), both("lttp", lttp((3, 7, 80, 3)), torn(1)), both("lttp", torn(3), torn(1))]
report("12 one slot that cannot be read, was cut off, or is not the same in the two copies the game keeps, stops it", [g[0] for g in got] == [None] * 6 and all("cannot be read" in g[1] for g in got) and got[0][2] == 0, got)
same_bad = [both("zelda", zelda(20 * H, b"junk" * 30), zelda(18 * H, b"junk" * 30)), both("lttp", lttp((3, 7, 80, 3), (1, 1, 24, 2)), lttp((1, 7, 72, 3), (1, 1, 24, 2), mirror=False))]
gone = put(a); [p.unlink() for p in gone.values()]; before = sorted((str(p), p.stat().st_mtime_ns, p.stat().st_size) for p in (w / "r").rglob("*") if p.is_file())
got = [r.settles(sm, GAME["zelda"], put(a), {"Save0.dat": put({"x": b"1"})["x"]}), r.settles(sm, GAME["zelda"], put(a), {}), r.settles(sm, GAME["zelda"], put(a), gone), r.settles(sm, GAME["zelda"], put({"a": b"1"}), put({"a": b"2"})), r.settles(sm, GAME["lttp"], put(lttp((3, 7, 80, 3), name="a.srm")), put(lttp((1, 7, 72, 3), name="b2.srm")))]
report("13 another game's save, no save, a file that went away, a game nobody can read, another file name: asked, never a crash; the same bytes in both are no question; reading changes nothing",
       [g[0] for g in got] == [None] * 5 and all(g[1] for g in got) and "another game" in got[0][1] and [g[0] for g in same_bad] == ["mine", "mine"]
       and before == sorted((str(p), p.stat().st_mtime_ns, p.stat().st_size) for p in (w / "r").rglob("*") if p.is_file() and str(p) in {x[0] for x in before}), (got, same_bad))

# ---------------------------------------------------------------- readers that never decide
known = {reader for _, reader, _ in r.READERS} | {reader for reader, _ in r.FAMILIES} | {memcards.facts}; guessing = {reader for _, reader, guess in r.READERS if guess} | {reader for reader, guess in r.FAMILIES if guess} | {memcards.facts}
report("14 every reader stands in the one list with its reason, and none that guesses may decide", set(r.SETTLES) == known and all(why for _, _, why in r.SETTLES.values()) and not any(r.SETTLES[g][0] for g in guessing)
       and {f.__name__ for f, (slots, _, _) in r.SETTLES.items() if slots} == {"read_zelda_table", "read_dread", "read_scarlet", "read_lttp"}, [f.__name__ for f in known ^ set(r.SETTLES)])
def card(text): b = bytearray(131072); b[:2] = b"MC"; b[127] = 0x0e; b[128] = 0x51; b[136:138] = b"\xff\xff"; b[138:150] = b"BASLUS-00067"; b[8192:8194] = b"SC"; b[8196:8196 + len(text)] = text; return bytes(b)
kirby = lambda n: {"file0": bytes([0x81]) + b"\xa4root" + bytes([0x82, 1]) + bytes([0xa0 + 17]) + b"ClearPercentCache" + bytes([4, n])}
timed = lambda t: {"save.json": json.dumps({"totalPlayTime": t}).encode()}
def cups(n): b = bytearray(0x800); b[0x710:0x710 + n] = b"\3" * n; return {"userdata.dat": bytes(b)}
def blood(t): return {"userdata0000": struct.pack("<QII", 0, t, 0)}
def cap(n): b = bytearray(8192); b[:8] = b"AGBZELDA"; b[0x80 + 0xab] = n * 8; b[0x580 + 0xab] = b[0xa80 + 0xab] = 255; return {"cap.sav": bytes(b)}
GAME.update(kirby={"Name": "Kirby", "SwitchTitleID": "01004D300C5AE000"}, rabbids={"Name": "Rabbids", "SwitchTitleID": "010067300059A000"}, kart={"Name": "Kart", "SwitchTitleID": "0100152000022000"}, blood={"Name": "Bloodborne"}, cap={"Name": "The Minish Cap"})
got = [both(k, x, y) for k, x, y in (("Guess", timed(76000), timed(65000)), ("Card", {"a.mcd": card(b"CASTLEVANIA 37%")}, {"a.mcd": card(b"CASTLEVANIA 30%")}), ("kirby", kirby(42), kirby(40)), ("kart", cups(9), cups(8)), ("blood", blood(9000000), blood(8000000)), ("cap", cap(9), cap(8)),
       ("echoes", echoes(11, 4), echoes(9, 4)), ("rabbids", {"a.SAVE": b'"myMaxChapterCompletedCount": 4'}, {"a.SAVE": b'"myMaxChapterCompletedCount": 3'}))]
mixed = both("zelda", zelda(20 * H), {"slot_00/progress.sav": b"junk" * 30, "slot_00/note.json": b'{"playTime": 60000}'})
report("15b read exactly on one side and guessed on the other: asked, and the reason is the right one", mixed[0] is None and "not of the same kind" in mixed[1], mixed)
report("15 a guess, a memory card, readers that see only the best or the sum, and Echoes (only hearts are read): asked, though the comparison screen names one", [g[0] for g in got] == [None] * 8 and all(g[2] == 0 for g in got), got)
look = lambda kind, named: r.short(r.read_game(sm, GAME[kind], put(named)))
got = [look("zelda", zelda((5 * H, 40), (20 * H, 28), b"junk", option_dot_sav=b"1")), look("dread", dread((5000, 499), (9000, 299))), look("echoes", echoes((20, b"OP_Dungeon"), 11, None, 7)), look("lttp", lttp((1, 7, 160, 3), (3, 1, 72, 3))), look("scarlet", scarlet(30, 5))]
report("16 what the screens show is unchanged: the best slot", got == ["Play time 20:00 h, Hearts 7", "Play time 2:30 h, Energy 299", "Hearts 11, Place Field", "Crystals 2, Pendants 1, Hearts 9", "Play time 30:05 h"], got)

# ---------------------------------------------------------------- two devices
# 16.0: a restore and a choice ask first whether a game is open (solving.something_runs). This Deck's list of programs is made up: only Steam's own screen runs
sys.path.insert(0, str(w / "Deck")); import pcwatch; pcwatch.proc_commands = lambda proc="/proc": [(5, ["/usr/bin/gamescope-wl", "--steam"])]
def hush(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out): got = f(*a, **k)
    return got, out.getvalue()
clock = [time.time() - 100000]
def save(dev, game, files, when=None):
    p = w / f"save{dev}" / game; shutil.rmtree(p, ignore_errors=True); clock[0] += 100
    for n, data in files.items(): (p / n).parent.mkdir(parents=True, exist_ok=True); (p / n).write_bytes(data); os.utime(p / n, (when or clock[0],) * 2)
rd = lambda p: {q.relative_to(p).as_posix(): q.read_bytes() for q in p.rglob("*") if q.is_file() and q.name != "PINNED.txt"} if p.exists() else {}
live = lambda dev, g: rd(w / f"save{dev}" / g)
folder = lambda root, g: sm.game_dir(root, g)
cur = lambda g: rd(folder(nas, g) / "Current")
kept = lambda root, g: [rd(v) for v in sorted((folder(root, g) / "Versions").iterdir())] if (folder(root, g) / "Versions").is_dir() else []
def played(dev, g): s, plat, c, st, G = D[dev]; return hush(s.post_game_backup, G[g], st, plat, dev)[0]
def conflict(g, pc, deck, base=None, newer="PC"):
    """Both devices had `base`, then both changed it. newer: whose files have the newer date."""
    base = base or zelda(15 * H); save("PC", g, base); played("PC", g); save("Deck", g, base); hush(D["Deck"][0].pre_launch_check, G[g], st, plat, "Deck")
    first, second = clock[0] + 5000, clock[0] + 9000; clock[0] += 10000
    save("PC", g, pc, second if newer == "PC" else first); played("PC", g); save("Deck", g, deck, second if newer == "Deck" else first)
asked, answer = [], [None]
def choice(title, message, labels): asked.append((message, labels)); return answer[0]
for one in D.values(): one[0].prompt_choice = choice
real_steam = sm.launched_by_steam; sm.launched_by_steam = lambda: False
def policy(value, game=None):
    data = json.loads((w / "Deck" / "Games.json").read_text()); (data["Settings"] if game is None else next(g for g in data["Games"] if g["Name"] == game))["ConflictPolicy"] = value
    (w / "Deck" / "Games.json").write_text(json.dumps(data)); c = sm.load_config(); D["Deck"] = (sm, plat, c, c["Settings"], {g["Name"]: g for g in c["Games"]}); G.clear(); G.update(D["Deck"][4]); st.clear(); st.update(c["Settings"])
def logged(dev):                                            # {log file: how long it is}: names go by the second, two runs may share one
    return {f: f.stat().st_size for f in (w / dev / "Logs").rglob("*.log")}
def since(dev, before, kind): return "\n".join(f.read_bytes()[before.get(f, 0):].decode("utf-8", "replace") for f in sorted((w / dev / "Logs").rglob(kind)) if f.stat().st_size > before.get(f, 0))
def syncall(only, yes=True, says=None, preview=False, dev="Deck"):
    asked.clear(); answer[0] = says; s, p, c, _, _ = D[dev]; before = logged(dev)
    out = hush(s.cmd_syncall, argparse.Namespace(yes=yes, only=only, skip="", preview=preview), s.load_config(), p)[1]; quiet(s)
    return out, since(dev, before, "*SyncAll*") if not preview else ""
def launch(g, says=None, **gate):
    asked.clear(); answer[0] = says; sm.setup_logging("Launch", "Deck"); before = logged("Deck"); sm.LAUNCH_GATE.update(dict({"busy": False, "abandoned": False}, **gate)); got = hush(sm.pre_launch_check, G[g], st, plat, "Deck")[0]
    text = since("Deck", before, "*Launch*"); quiet(sm); return got, text
def turn(g): out, log = syncall(g); return out + log

pc, deck = zelda(76200), zelda(64920); conflict("Alpha", pc, deck, newer="Deck"); out, log = syncall("Alpha")
report("17 Sync all: the save on the NAS is further, although the one here is NEWER by date: fetched, nothing asked", live("Deck", "Alpha") == cur("Alpha") == pc and not asked, (live("Deck", "Alpha").keys(), out[-300:]))
report("18 the save that was here is in Versions", deck in kept(nas, "Alpha") + kept(w / "localDeck", "Alpha"), "")
line = "The save from PC is further and is used: Play time 21:10 h against 18:02 h. The other one is kept in Versions."
report("19 screen and log say which one won and why", line in out and line in log, out[-500:])
conflict("Bravo", deck, pc, newer="PC")
order, real = [], sm.mirror_folder                          # 15.9.19: sent in the same Sync all; before, only at the next backup
def mirror(src, dst, *a, **k): order.append((str(nas) in str(dst), deck in kept(nas, "Bravo"))); return real(src, dst, *a, **k)
sm.mirror_folder = mirror
try: out, log = syncall("Bravo")
finally: sm.mirror_folder = real
report("20 this device is further, although the NAS copy is newer: kept here and sent, nothing asked", live("Deck", "Bravo") == pc == cur("Bravo") and not asked and "The save of this device is further and is used: Play time 21:10 h against 18:02 h" in out, out[-500:])
result = played("Deck", "Bravo")
turn_pc = syncall("Bravo", dev="PC")[0]
report("21 the next backup has nothing to do; the PC's save was in Versions BEFORE the shared copy was replaced; the PC gets the further one", cur("Bravo") == live("PC", "Bravo") == pc and deck in kept(nas, "Bravo") and (True, True) in order and (True, False) not in order, (result, order))
conflict("Charlie", deck, pc, newer="PC"); hush(sm.backup_game, G["Charlie"], st, plat, w / "localDeck", "Deck", False, True); syncall("Charlie"); hush(sm.cmd_sync, None, D["Deck"][2], plat); quiet(sm); fallback = st["FallbackRoots"]
conflict("Delta", deck, pc, newer="PC"); syncall("Delta"); hush(sm.backup_game, G["Delta"], st, plat, nas, "Deck", False, False)
report("22 the same when 'Sync' or a direct backup sends it", cur("Charlie") == pc == cur("Delta") and deck in kept(nas, "Charlie") and deck in kept(nas, "Delta"), (cur("Charlie") == pc, cur("Delta") == pc))

a, b = zelda(30 * H, 5 * H), zelda(28 * H, 6 * H); conflict("Echo", a, b, base=zelda(20 * H, 4 * H)); preview = syncall("Echo", preview=True)[0]; out, log = syncall("Echo")
why = "Not certain which save is further: slot_01 is further on this device, slot_00 on the NAS."
report("23 not sure, with --yes: both saves stay as they are, it is listed for you, and one line says why", live("Deck", "Echo") == b and cur("Echo") == a and why in out and why in log and "NEEDS YOUR DECISION" in out and "Echo" in sm.waiting_conflicts("Deck") and not asked, out[-700:])
out, _ = syncall("Echo", yes=False, says=2); question = asked[0] if asked else ("", [])
policy("Ask"); syncall("Echo", yes=False, says=2); plain = asked[0]; policy("Furthest")
report("24 not sure: asked once, exactly the question of Ask with that one line more", question[0].replace("\n" + why, "") == plain[0] and why in question[0] and question[1] == plain[1] and "Furthest" not in plain[0], (question, plain))
out, _ = syncall("Echo", yes=False, says=0)
report("25 ... and your answer is done as before: the NAS save here, yours in Versions", live("Deck", "Echo") == a and b in kept(nas, "Echo") + kept(w / "localDeck", "Echo") and len(asked) == 1)
conflict("Foxtrot", pc, deck, newer="Deck"); conflict("Golf", deck, pc, newer="PC"); state = lambda: sorted((str(p), p.stat().st_mtime_ns) for t in ("nas", "localDeck", "saveDeck", "savePC") for p in (w / t).rglob("*") if p.is_file())
before = state(); out = syncall("Foxtrot, Golf", preview=True)[0]
report("26 the preview says what would happen and why, for all three answers, and changes nothing", "Foxtrot  (both changed: The save from PC is further" in out and "Golf  (both changed: The save of this device is further" in out and "you are asked. " + why in preview and state() == before and not asked, (out, preview))

# ---------------------------------------------------------------- the check before a game
got, log = launch("Foxtrot")
report("27 launch: the further save is put in place, no question, the old one is in Versions, the log says why", got is True and not asked and live("Deck", "Foxtrot") == pc and deck in kept(nas, "Foxtrot") + kept(w / "localDeck", "Foxtrot") and line in log, log[-600:])
got, log = launch("Golf"); done = live("Deck", "Golf") == pc and cur("Golf") == deck and not asked; played("Deck", "Golf")
report("28 launch: this device is further: kept, no question, and after the game the other one is in Versions", got is True and done and cur("Golf") == pc and deck in kept(nas, "Golf") and "The save of this device is further" in log, log[-600:])
conflict("Hotel", a, b, base=zelda(20 * H, 4 * H)); got, log = launch("Hotel", says=2)
report("29 launch, not sure: asked as before with the one line, and Cancel cancels", got is False and len(asked) == 1 and why in asked[0][0] and asked[0][1][2] == "Cancel launch" and why in log and live("Deck", "Hotel") == b and cur("Hotel") == a, asked)
conflict("India", pc, deck, newer="Deck"); before = state(); launch("India", abandoned=True); same = state() == before
conflict("Papa", deck, pc); before = state(); based = sm.get_base("Deck", "Papa"); late = launch("Papa", abandoned=True)[1]; same = same and state() == before and sm.get_base("Deck", "Papa") == based and "Papa" not in sm.load_conflicts("Deck") and "already started" in late and "is used" not in late
real, sm.apply_restore = sm.apply_restore, lambda *x, **k: None
try: launch("India"); same = same and live("Deck", "India") == deck
finally: sm.apply_restore = real
meta = folder(nas, "India") / "meta.json"; whole = meta.read_text(); meta.write_text(json.dumps(dict(json.loads(whole), digest="0" * 64))); launch("India", says=None); torn = asked[0][0] if asked else ""; meta.write_text(whole)
report("30 the game started already (whichever is further), no safety copy possible, or the NAS copy was cut off: nothing is replaced or recorded", same and live("Deck", "India") == deck and cur("India") == pc and "does not match its record" in torn, (same, torn))
conflict("Juliet", deck, pc); set_older = sm.note_conflict("Deck", "Juliet", sm.OLDER_THAN_SHARED); sm.set_base("Deck", "Juliet", json.loads((folder(nas, "Juliet") / "meta.json").read_text())["digest"]); launch("Juliet"); first = asked[0][0] if asked else ""
conflict("Kilo", pc, deck); sm.note_conflict("Deck", "Kilo", sm.OLDER_THAN_SHARED); sm.set_base("Deck", "Kilo", json.loads((folder(nas, "Kilo") / "meta.json").read_text())["digest"]); launch("Kilo")
report("31 an older save that did not change here never wins by being further (somebody went back on purpose); the NAS copy may", "the older one" in first and live("Deck", "Juliet") == pc and cur("Juliet") == deck and not asked and live("Deck", "Kilo") == pc, first)

policy("AutoNewest"); conflict("Lima", deck, pc, newer="PC"); out = turn("Lima"); one = live("Deck", "Lima") == deck and "Furthest" not in out and "further" not in out
policy("AlwaysLocal"); conflict("Mike", pc, deck, newer="PC"); out = turn("Mike"); two = live("Deck", "Mike") == deck and "further" not in out
policy("Ask"); conflict("November", pc, deck, newer="PC"); out = turn("November"); three = live("Deck", "November") == deck and cur("November") == pc and "further" not in out
policy("Furthest", "Oscar"); conflict("Oscar", pc, deck, newer="Deck"); turn("Oscar")
report("32 AutoNewest goes by the date, AlwaysLocal keeps, Ask waits, as before; and Furthest for one game alone works", (one, two, three, live("Deck", "Oscar") == pc) == (True,) * 4, (one, two, three))

# ---------------------------------------------------------------- found by attacking it
rest = bytes(range(1, 251)) * 800; full, less = table(20 * H, 24, rest), table(18 * H, 24, rest)
got = [both("zelda", zelda(full[:60000]), zelda(less)), both("zelda", zelda(full[:60000] + bytes(len(full) - 60000)), zelda(less)), both("lttp", {"game.srm": lttp((3, 7, 80, 3))["game.srm"][:0x500]}, lttp((1, 7, 72, 3))),
       both("dread", more(dread((9000, 299)), {"profile0/samus.bmssv": b""}), more(dread((7200, 199)), {"profile0/samus.bmssv": rest})), both("dread", more(dread((9000, 299)), {"profile0/samus.bmssv": bytes(900)}), more(dread((7200, 199)), {"profile0/samus.bmssv": rest[:900]}))]
fine = [both("zelda", zelda(full), zelda(less[:60000])), both("dread", more(dread((9000, 299)), {"profile0/samus.bmssv": rest[:900]}), more(dread((7200, 199)), {"profile0/samus.bmssv": rest}))]
report("35 further, but cut off or wiped by a crash while the game saved: asked; the other way round, or another file that is only smaller: decided", [g[0] for g in got] == [None] * 5 and all("may be damaged" in g[1] for g in got) and [g[0] for g in fine] == ["mine"] * 2, (got, fine))
got = [both("zelda", zelda(20 * H + 50), zelda(20 * H + 10)), both("dread", dread((9001, 99)), dread((9000, 99))), both("zelda", zelda(20 * H + 50, 6 * H), zelda(20 * H + 10, 5 * H))]
report("36 a few seconds more is not further: never '20:00 h against 20:00 h'", [g[0] for g in got] == [None] * 3 and all("reads the same" in g[1] for g in got), got)
part = lambda at, value, base=(1, 7, 72, 3): lttp_part(*base)[:at] + value + lttp_part(*base)[at + len(value):]
got = [both("lttp", lttp((0, 7, 48, 2)), lttp((0, 0, 24, 0))), both("lttp", lttp(part(0x3d9, b"A\0B\0", (3, 7, 80, 3))), lttp(part(0x3d9, b"C\0D\0")))]
report("37 A Link to the Past has no play time: a slot with the 3 hearts of a new game, or with another player's name, is asked about", [g[0] for g in got] == [None] * 2 and "a new game may have been started" in got[0][1] and "name" in got[1][1], got)
got = [both("lttp", lttp((3, 7, 80, 3, 0x343)), lttp((1, 7, 72, 3)))] + [both("lttp", lttp((3, 7, 80, 3)), lttp(part(at, value))) for at, value in ((0x341, b"\2"), (0x344, b"\2"), (0x34c, b"\3"), (0x359, b"\4"), (0x35a, b"\3"), (0x35d, b"\2"), (0x37b, b"\1"))] + [both("lttp", lttp((3, 7, 72, 3)), lttp(part(0x36b, b"\3")))]
used = [both("lttp", lttp(part(0x340, b"\1", (3, 7, 80, 3))), lttp(part(0x340, b"\2"))), both("lttp", lttp((3, 7, 80, 3)), lttp(part(0x36b, b"\3"))), both("lttp", lttp(part(0x35c, b"\2", (3, 7, 80, 3))), lttp(part(0x35c, b"\6")))]
report("38 ... and so is a bow, boomerang, powder, flute, sword, shield, bottle, magic or piece of heart that only the other save has; arrows shot, a bottle emptied or pieces that became a heart are no loss", [g[0] for g in got] == [None] * 9 and [g[0] for g in used] == ["mine"] * 3, (got, used))
got = [both("dread", dread((9000, 99)), dread((7200, 6000))), both("zelda", zelda(20 * H), zelda((18 * H, 200)))]
report("39 what cannot be read in the other save is said so, never 'against nothing'", [g[0] for g in got] == [None] * 2 and all("cannot be read on" in g[1] for g in got), got)
policy("Furthest"); conflict("Alpha", zelda(full[:60000]), zelda(less), newer="PC"); launch("Alpha")
report("40 launch: a cut-off save from the NAS never replaces the good one here, though it is further; you are asked", live("Deck", "Alpha") == zelda(less) and len(asked) == 1 and "may be damaged" in asked[0][0], asked)
conflict("Bravo", zelda(18 * H, 9 * H), zelda(20 * H), newer="PC"); G["Bravo"]["Exclude"] = ["slot_01/*"]; launch("Bravo"); first = asked[0][0] if asked else ""; played("Deck", "Bravo")
conflict("Quebec", zelda(20 * H, 9 * H), zelda(18 * H), newer="PC"); G["Quebec"]["Exclude"] = ["slot_01/*"]; launch("Quebec")
report("41 a slot that this device's Exclude rules leave out stays on the NAS until you choose; the further save from the NAS still comes", "slot_01/progress.sav is only on the NAS" in first and cur("Bravo") == zelda(18 * H, 9 * H) and not asked and live("Deck", "Quebec") == zelda(20 * H), (first, sorted(cur("Bravo")), asked))

# ---------------------------------------------------------------- how long it takes
def big(hour):                                              # six slots of 3.4 MB, the whole file one table: the worst case
    b = bytearray(3400000); b[:4] = b"\4\3\2\1"; struct.pack_into("<I", b, 8, len(b)); b[0x28:] = os.urandom(8) * ((len(b) - 0x28) // 8); struct.pack_into("<4I", b, 0x28, 0xE573F564, hour * H, 0xFBE01DA1, 40); return bytes(b)
same = [big(5 + n) for n in range(5)]; one, two = put(zelda(*same, big(30))), put(zelda(*same, big(28)))
def clocked(kind, one, two): sm._HASH_CACHE.clear(); begin = time.perf_counter(); got = r.settles(sm, GAME[kind], one, two); return got, time.perf_counter() - begin
got, seconds = clocked("zelda", one, two); size = sum(p.stat().st_size for p in one.values()) / 1e6
report("33 a save of 20 MB, both copies read whole: well under the time a start may cost", got[0] == "mine" and seconds < 3, f"{size:.0f} MB twice: {seconds:.2f} s")
opened, listen, every = [], [False], sorted(str(p) for s in (one, two) for p in s.values())      # every open of the program counts, not one way to read
sys.addaudithook(lambda event, args: opened.append(str(args[0])) if listen[0] and event == "open" and str(args[0]) in every else None)
def opens(): opened.clear(); listen[0] = True; got = r.settles(sm, GAME["zelda"], one, two); listen[0] = False; return got[0], sorted(opened)
known = opens(); sm._HASH_CACHE.clear(); cold = opens()
report("33b the fingerprints are known (before a game they are): every file is read once; not known: twice; nothing of it is kept in memory afterwards", known == ("mine", every) and cold == ("mine", sorted(every * 2)) and r.READ_ONCE is None, (len(known[1]), len(cold[1]), len(every)))
one, two = put(scarlet(30, 5, 6000, 700)), put(scarlet(28, 5, 6000, 700)); got, seconds = clocked("scarlet", one, two)
report("34 the slowest reader (Pokemon Scarlet, 4 MB in 6000 scrambled parts)", got[0] == "mine" and seconds < 3, f"{one['main'].stat().st_size / 1e6:.1f} MB twice: {seconds:.2f} s")
# ---------------------------------------------------------------- a save that was put back on purpose (joined with TODO 329)
conflict("Romeo", pc, deck, newer="PC"); sm.note_conflict("Deck", "Romeo", sm.RESTORED_HERE); out, _ = syncall("Romeo"); shown = syncall("Romeo", preview=True)[0]; got, log = launch("Romeo")
report("42 you restored an older save here and it waits for your choice: the further one on the NAS never takes its place by itself", got is True and live("Deck", "Romeo") == deck and cur("Romeo") == pc
       and "is further and is used" not in out + shown + log and "Romeo" in sm.waiting_conflicts("Deck"), (out[-300:], shown[-300:], log[-300:]))
# ---------------------------------------------------------------- the default (15.9.2)
data = json.loads((w / "Deck" / "Games.json").read_text()); data["Settings"].pop("ConflictPolicy"); (w / "Deck" / "Games.json").write_text(json.dumps(data)); c = sm.load_config(); D["Deck"] = (sm, plat, c, c["Settings"], {g["Name"]: g for g in c["Games"]}); G.clear(); G.update(D["Deck"][4]); st.clear(); st.update(c["Settings"])
conflict("Sierra", pc, deck, newer="Deck"); out, _ = syncall("Sierra"); one = live("Deck", "Sierra") == pc and deck in kept(nas, "Sierra") + kept(w / "localDeck", "Sierra") and not asked
conflict("Tango", a, b, base=zelda(20 * H, 4 * H)); syncall("Tango", yes=False, says=2); two = len(asked) == 1 and live("Deck", "Tango") == b and cur("Tango") == a
report("43 nothing set: a further save settles it by itself, one that is not certain is asked", "ConflictPolicy" not in st and one and two, (one, two, out[-300:]))
print("\n".join(res))
