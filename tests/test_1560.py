"""15.6.0 checks. What and why:
memcards.py - a PS1, PS2 or GameCube card is read game by game, in every form the emulators use, so that the furthest copy can be found for
cards too. It must never call a card furthest when another game on it differs and cannot be read, never take a date for a play time, and
never change a card. saveread.py - Ocarina of Time (Switch 2) / Tears of the Kingdom; Zelda Echoes' opening (20 hearts) is the start, not the
end. romm.py - RomM.json (the token) can only be opened by your own account, and you can still open and write it yourself."""
import contextlib, hashlib, io, json, os, struct, subprocess, sys, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work); d = w / "PC"; shutil.copytree(progdir, d); res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:500]}")
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep
(d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False}, "Games": []}))
sm = load(d, "t1560"); quiet(sm); sys.path.insert(0, str(d)); sys.modules["savemanager"] = sm
for m in ("saveread", "romm", "gameids", "memcards"): sys.modules.pop(m, None)
import saveread as r, romm, memcards as m
assert m.__file__.startswith(str(d))
report("1 version 15.6.0 or newer, memcards.py is installed", sm.version_key(sm.__version__) >= sm.version_key("15.6.0") and "memcards.py" in sm.PROGRAM_FILES)

count = 0
def files(named):
    global count
    count += 1; found = {}
    for name, data in named.items():
        p = w / "r" / str(count) / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data); found[name] = p
    return found
def ps1(*saves):
    """saves: (code, title, bytes, blocks)"""
    card = bytearray(131072); card[:2] = b"MC"; card[127] = 0x0e; at = 1
    for n in range(1, 16): card[n * 128] = 0xa0
    for code, title, data, blocks in saves:
        for i in range(blocks):
            e = (at + i) * 128; card[e] = 0x51 if i == 0 else 0x52
            struct.pack_into("<H", card, e + 8, at + i if i < blocks - 1 else 0xffff)
        card[at * 128 + 10:at * 128 + 10 + len(code)] = code.encode(); b = at * 8192; card[b:b + 2] = b"SC"
        t = title.encode("cp932"); card[b + 4:b + 4 + len(t)] = t; card[b + 200:b + 200 + len(data)] = data; at += blocks
    return bytes(card)
def ps2(games, ecc=True):
    """A small card: 1 page = 1 cluster of 512 bytes. games: {folder: {file: bytes}}"""
    total, first = 2048, 20; data = {}; fat = {}; free = [1]
    def put(raw):
        raw = raw or b"\0"; need = [free[0] + i for i in range((len(raw) + 511) // 512)]; free[0] += len(need)
        for i, c in enumerate(need): data[c] = raw[i * 512:i * 512 + 512].ljust(512, b"\0"); fat[c] = 0x80000000 | need[i + 1] if i + 1 < len(need) else 0xffffffff
        return need[0]
    def entry(name, mode, length, where): e = bytearray(512); struct.pack_into("<HHI", e, 0, mode, 0, length); struct.pack_into("<I", e, 16, where); e[64:64 + len(name)] = name.encode(); return bytes(e)
    top = []
    for folder, inside in games.items():
        table = [entry(".", 0x8427, 0, 0), entry("..", 0x8427, 0, 0)] + [entry(n, 0x8497, len(b), put(b)) for n, b in inside.items()]
        top.append(entry(folder, 0x8427, len(table), put(b"".join(table))))
    root = put(b"".join([entry(".", 0x8427, len(top) + 2, 0), entry("..", 0x8427, 0, 0)] + top))
    pages = [bytes(512)] * total; head = bytearray(512); head[:28] = b"Sony PS2 Memory Card Format "; struct.pack_into("<HH", head, 0x28, 512, 1)
    struct.pack_into("<IIII", head, 0x30, total, first, 900, root); struct.pack_into("<I", head, 0x50, 1); pages[0] = bytes(head)
    pages[1] = struct.pack("<128I", *range(2, 10), *[0] * 120)
    for n in range(8): pages[2 + n] = struct.pack("<128I", *(fat.get(n * 128 + i, 0x7fffffff) for i in range(128)))
    for c, b in data.items(): pages[first + c] = b
    raw = b"".join(p + (b"\xee" * 16 if ecc else b"") for p in pages)
    return raw
def icon(one, two=""): b = bytearray(964); b[:4] = b"PS2D"; a = one.encode("cp932"); struct.pack_into("<H", b, 6, len(a)); t = a + two.encode("cp932"); b[0xc0:0xc0 + len(t)] = t; return bytes(b)
def gci(code, one, two, data, blocks=3):
    b = bytearray(64 + blocks * 8192); b[:6] = code.encode(); b[8:12] = b"save"; struct.pack_into(">H", b, 0x38, blocks); struct.pack_into(">I", b, 0x3c, 0)
    b[64:64 + len(one)] = one.encode(); b[96:96 + len(two)] = two.encode()
    for at, x in data.items(): b[64 + at:64 + at + len(x)] = x
    return bytes(b)
def gcraw(*saves):
    b = bytearray(b"\xff" * 0x80000); b[0x22:0x24] = struct.pack(">H", 4); b[0x6000:0xa000] = bytes(0x4000); at = 5
    struct.pack_into(">h", b, 0x2000 + 0x1ffa, 1); struct.pack_into(">h", b, 0x4000 + 0x1ffa, 2)          # the second list is the newer one
    struct.pack_into(">h", b, 0x6004, 1); struct.pack_into(">h", b, 0x8004, 2)
    for n, one in enumerate(saves):
        blocks = (len(one) - 64) // 8192; e = bytearray(one[:64]); struct.pack_into(">H", e, 0x36, at); b[0x4000 + n * 64:0x4000 + n * 64 + 64] = e
        chain = [at + i * 2 for i in range(blocks)]                                                      # not next to each other
        for i, c in enumerate(chain):
            b[c * 8192:c * 8192 + 8192] = one[64 + i * 8192:64 + i * 8192 + 8192]; struct.pack_into(">H", b, 0x8000 + c * 2, chain[i + 1] if i + 1 < blocks else 0xffff)
        at = chain[-1] + 1
    return bytes(b)
look = lambda f: r.read(f, "", "x"); num = lambda x: {k.split("[")[-1].strip("]"): v for k, v in r.numbers(x).items()}

# ---- PS1
MGS = ("BESLES-01370G042p@PA", "ＭＧＳ　［ＮＭ］　０４：２０　Ｃｏｍｍ", b"a", 1)
one = ps1(("BESLES-01370G030q@KA", "MGS [NM] 03:01 Cmnder", b"b", 1), MGS, ("BASLUS-00067DRAX00", "CASTLEVANIA-1 CHRIS 37%", b"c", 1), ("BASLUS-00292GENSOU00", "SUIKODEN  LV12", b"d", 2), ("BASCUS-9415400219970", "Crash Bandicoot 2", b"e", 1))
x = look(files({"a.mcd": one}))
report("2a PS1: the play time (also in wide letters), percent and level in the save's name; the best of two saves; a game without any is 0", num(x) == {"Memory card": 1, "SLES-01370": 15600, "SLUS-00067": 37, "SLUS-00292": 12, "SCUS-94154": 0} and x["guess"], num(x))
report("2b PS1: the same card as .vmp, .gme and RetroArch .srm reads the same", all(num(look(files({n: h + one}))) == num(x) for n, h in (("a.vmp", b"\0PMV".ljust(128, b"\0")), ("a.gme", b"123-456-STD".ljust(3904, b"\0")), ("a.srm", b""))))
report("2c an empty card says empty and is never further", num(look(files({"a.mcd": ps1()}))) == {"Memory card": 0} and r.judge([look(files({"a.mcd": ps1()})), x])[0] == 1)
report("2d another file of that size is no card", m.facts(files({"a.srm": b"MC" + bytes(131070), "b.mcd": bytes(131072)})) is None)
report("2e Crash Bash writes % before the number: the highest counts", m.progress("PS1", "", "CRASH BASH %000 %012 %003", b"")[0] == 12)
report("2f a date with a clock time is no play time; 'Level' in a word is no level", m.progress("PS2", "", "Saved 12/10/2026 21:30", b"") is None and m.progress("PS2", "", "DATA 2026.10.12 10:30", b"") is None and m.progress("PS2", "", "SLV3 X", b"") is None)
report("2g Parasite Eve's own way of writing it", m.progress("PS1", "", "PE-03/01:25:16/DAY1 Sewer", b"")[0] == 5116)

# ---- PS2
dq = {"icon.sys": icon("DQ8 [02]", "  1:12Hero Lv07"), "BASLUS-21207dq8_1": b"q" * 1300, "a.ico": b"i" * 700}; gow = {"icon.sys": icon("God Of War"), "data0.bin": b"g" * 3000}
console = {"BADATA-SYSTEM": {"icon.sys": icon("Your System", "Configuration"), "history": b"1"}}
want = {"Memory card": 1, "SLUS-21207": 4320, "SCUS-97399": 0}; cards = {"BASLUS-21207dq8_1": dq, "BASCUS-97399GodOfWar": gow, **console}
y = [look(files({"Mcd001.ps2": ps2(cards)})), look(files({"Mcd001.ps2": ps2(cards, ecc=False)})), look(files({f"C.ps2/{g}/{n}": b for g, i in cards.items() for n, b in i.items()}))]
report("3a PS2: a card file with and without error check, and a folder card, read the same; the console's settings are no game", all(num(i) == want for i in y), [num(i) for i in y])
report("3b PS2: the saves inside are the same in all three forms (chains of clusters are followed)", len({str(sorted((k, v[0], sorted(v[1])) for k, v in i["unread"].items())) for i in y}) == 1)
report("3c one game's own folder (the per-game backups)", list(num(look(files(dq))).values()) == [1, 4320])
report("3d a damaged card: cannot be read, no crash", look(files({"M.ps2": b"Sony PS2 Memory Card Format".ljust(0x100000, b"\xff")})) is None)

# ---- GameCube
ww = lambda life: gci("GZLE01", "Zelda: The Wind Waker", "10/27 Save Data", {0x2008: struct.pack(">HH", life, 3), 0x2778: struct.pack(">H", 12), 0x2ee8: struct.pack(">H", 12)})
fe = gci("GFEE01", "Fire Emblem", "7/11/26 20:48", {9000: b"f"}); tp = gci("GZ2E01", "Zelda: Twilight Princess", "9/27", {0x4008: struct.pack(">H", 28)}, 4)
x = look(files({"USA/a.gci": ww(40), "USA/b.gci": fe, "USA/c.gci": tp}))
report("4a GameCube: hearts in two Zelda games; a date and clock time are no progress", num(x) == {"Memory card": 1, "GZLE01": 10.0, "GFEE01": 0, "GZ2E01": 5.6}, num(x))
z = look(files({"MemoryCardA.USA.raw": gcraw(ww(40), fe, tp)}))
report("4b a whole card (.raw): the newer list, blocks that are not next to each other; same result", num(z) == num(x) and z["unread"] == x["unread"], num(z))

# ---- which one is furthest
card = lambda *s: look(files({"a.mcd": ps1(*s)})); pe = lambda t, b=b"": ("BASLUS-006620000000C", f"PE-03/{t}/DAY2", b, 1); crash = lambda b: ("BASCUS-9415400219970", "Crash Bandicoot 2", b, 1)
report("5a more play time in one game, all others the same: further", r.judge([card(pe("01:36:01"), crash(b"1")), card(pe("02:04:55"), crash(b"1"))])[0] == 1)
best, why = r.judge([card(pe("01:36:01"), crash(b"1")), card(pe("02:04:55"), crash(b"2"))])
report("5b another game on the card differs and cannot be read: not sure, and it says which", best is None and "SCUS-94154" in why, why)
report("5c the same save twice on a card, or one more save of that game, is no difference that matters", r.judge([card(pe("01:00:00"), crash(b"1"), crash(b"2")), card(pe("00:50:00"), crash(b"1"))])[0] == 0)
report("5d a game that is missing: the card that has it is further; both miss one: not sure", r.judge([card(pe("01:00:00")), card(pe("01:00:00"), crash(b"1"))])[0] == 1 and r.judge([card(pe("01:00:00")), card(crash(b"1"))])[0] is None)
sot = lambda b: ("BASLUS-00067DRAX00", "CASTLEVANIA-1 CHRIS 3%", b, 1)
report("5e the same percent but another save: not called the same or further", r.judge([card(sot(b"1"), pe("02:00:00")), card(sot(b"2"), pe("01:00:00"))])[0] is None)
report("5i a game that only one card has is said in words", r.judge([card(pe("01:00:00")), card(pe("01:00:00"), crash(b"1"))])[1] == "SCUS-94154 is only there")
rows = r.by_game([card(pe("01:36:01"), crash(b"1")), card(pe("02:04:55"))]); report("5f game by game: which copy is furthest in each", sorted((a, b) for a, b, _ in rows) == [("SCUS-94154", [0]), ("SLUS-00662", [1])], rows)
f, g = files({"a.mcd": ps1(pe("01:36:01"), crash(b"1"))}), files({"a.mcd": ps1(pe("02:04:55"), crash(b"1"))}); os.utime(f["a.mcd"], (1700000000, 1700000000)); before = [hashlib.sha256(p.read_bytes()).hexdigest() for p in (*f.values(), *g.values())]
m.NAME = lambda c: ""; lines = r.side_by_side(sm, f, g, ("The old version", "Your save here now"), {"Name": "x"}); text = "\n".join(lines)
report("5g the comparison screen: names the game, marks the further one, 'probably', fits 82 columns", "02:04:55" in text and "<- further" in text and "Probably further: YOUR SAVE" in text and max(map(len, lines)) <= 84, [max(map(len, lines)), lines[-2:]])
report("5h comparing changed nothing", before == [hashlib.sha256(p.read_bytes()).hexdigest() for p in (*f.values(), *g.values())])

# ---- Zelda
def table(time, life): b = bytearray(0x28 + 5 * 8); b[:4] = b"\4\3\2\1"; struct.pack_into("<I", b, 8, len(b)); struct.pack_into("<10I", b, 0x28, 1, 2, 0xA77921D7, 390, 0xE573F564, time, 0xFBE01DA1, life, 7, 0xffffffff); return bytes(b)
x = look(files({"slot_00/progress.sav": table(44893, 24), "slot_01/progress.sav": table(49353, 28), "option.sav": b"\4\3\2\1"}))
report("6a Ocarina of Time (Switch 2): the slot with most play time, its hearts, and no guess", r.numbers(x) == {"Play time": 49353, "Hearts": 7.0} and not x["guess"], r.short(x))
report("6b a progress.sav of another game is not read", look(files({"a/progress.sav": b"hello" * 50, "b/progress.sav": b"\4\3\2\1" + b"\xff" * 99})) is None)
def slot(hearts, place): b = bytearray(208); b[:4] = b"Sm\x01\0"; b[0x18] = 5; b[0x26] = hearts; b[0x30:0x30 + len(place)] = place; return bytes(b)
echo = lambda *s: r.read(files({"save.meta": b"".join(s)}), "01008CF01BAAC000")
opening, later = echo(slot(20, b"OP_Dungeon")), echo(slot(20, b"OP_Dungeon"), slot(11, b"S_Dungeon109"))
report("6c Echoes: 20 hearts in the opening is the start; the save with 11 is further", r.numbers(opening) == {"Hearts": 0} and r.numbers(later) == {"Hearts": 11} and r.judge([opening, later])[0] == 1 and "only the opening" in r.short(opening), r.short(opening))

# ---- an older backup with files that the game leaves out since then
home, shelf = w / "gc", w / "gcnas"; (home / "USA").mkdir(parents=True); (home / "USA" / "a.gci").write_bytes(fe); store = sm.game_dir(shelf, "GC entry") / "Current" / "USA"; (store / "Card A").mkdir(parents=True)
(store / "a.gci").write_bytes(fe); (store / "Card A" / "b.gci").write_bytes(ww(40)); made = lambda skip: r.gather(sm, {"Name": "GC entry", "Source": str(home), "Exclude": skip}, {}, "Windows", [("NAS", shelf)])
report("6d what an entry leaves out now does not make its old backup look further", len(made([])) == 2 and len(made(["USA/Card A/*"])) == 1, [len(made([])), len(made(["USA/Card A/*"]))])

# ---- the token
path = d / "RomM.json"; romm.save(sm, {"url": "a", "token": "secret", "links": {"x": 1}}); romm.save(sm, {"url": "a", "token": "secret", "links": {"x": 2}}); old = list((d / "Backups" / "RomM").glob("*.bak-*"))
report("7a RomM.json and its old copy can still be read and written by you", json.loads(path.read_text())["links"] == {"x": 2} and len(old) == 1 and "secret" in old[0].read_text())
if sys.platform.startswith("win"):
    rights = lambda p: subprocess.run(["icacls", str(p)], capture_output=True, text=True, errors="replace").stdout.replace(str(p), "")
    # GitHub's user is an administrator, and Windows adds that group by itself
    who = [[l for l in rights(p).splitlines() if ":(" in l and not (os.environ.get("GITHUB_ACTIONS") and "\\Administrators:" in l)] for p in (path, old[0])]; mine = os.environ["USERNAME"].lower()
    report("7b only your account and Windows itself have rights, also after a second save and on the old copy", all(len(l) == 2 and sum(mine in x.lower() for x in l) == 1 for l in who), who)
    keep = os.environ["USERNAME"]; p = d / "t.txt"; p.write_text("x"); n = len([l for l in rights(p).splitlines() if ":(" in l]); os.environ["USERNAME"] = "nobody-here-1560"; romm.only_yours(p); os.environ["USERNAME"] = keep
    report("7c an account name Windows does not know: the rights stay as they were, the file stays readable", p.read_text() == "x" and len([l for l in rights(p).splitlines() if ":(" in l]) == n)
print("\n".join(res))
