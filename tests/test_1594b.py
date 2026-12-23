"""15.9.4 checks: comparing saves with several slots (TODO 333, 334). What and why:
1-3   The comparison screen called a copy "Further" by its best slot alone. With slot 1 further here and slot 2 further there, choosing the "further"
      one loses slot 2. It must show the slots that differ and say that no copy is further in everything (Echoes, Minish Cap, Zelda, A Link to the Past).
4     Nothing is further in the other copy: the sentence is as it was, and a save with one slot has no extra lines.
5     A damaged file or a slot that cannot be read never breaks the screen.
6     The lines still fit: 84 columns, and at most 8 lines for what was read.
7-9   Why Echoes, Kirby, both Mario + Rabbids, Mario Kart 8 and Minish Cap go on asking: for each, two saves where the one that reads further has less
      of something. `settles` must name none, with the reason in words.
10-12 FURTHEST (one game): the chosen copy is a restore, so it asks whether the other devices get it too: no = it waits in NEEDS YOU, yes = it is
      sent; the copy of the NAS itself is no question."""
import argparse, contextlib, io, json, os, shutil, struct, sys, time, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work); nas = w / "nas"; nas.mkdir(); res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:700]}")
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep
fwd = lambda p: str(p).replace("\\", "/")
d = w / "PC"; shutil.copytree(progdir, d); (w / "local").mkdir()
NAMES = ["Alpha", "Bravo", "Charlie"]
(d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False, "DeviceName": "PC", "KeepInStep": False, "BackupRoots": {"Windows": fwd(nas)}, "FallbackRoots": {"Windows": fwd(w / "local")}},
    "Games": [{"Name": n, "Source": fwd(w / "save" / n)} for n in NAMES]}))
sm = load(d, "t1594b"); quiet(sm); sm.make_windows_shortcut = lambda *a: None; tick = [0]
def stamp(author=None): tick[0] += 1; return time.strftime("%Y-%m-%d__%H-%M-%S", time.localtime(time.time() - 9000 + tick[0])) + "__" + (author or "x")
sm.make_stamp = stamp; conf = sm.load_config(); st = conf["Settings"]; G = {g["Name"]: g for g in conf["Games"]}
sys.path.insert(0, str(d)); import saveread as r
count = [0]
def put(files):
    count[0] += 1; home = w / "r" / str(count[0]); found = {}
    for n, data in files.items(): p = home / n; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data); os.utime(p, (1_700_000_000 + count[0] * 100,) * 2); found[n] = p
    return found
GAME = {"echoes": {"Name": "Echoes", "SwitchTitleID": "01008CF01BAAC000"}, "kirby": {"Name": "Kirby", "SwitchTitleID": "01004D300C5AE000"}, "battle": {"Name": "Battle", "SwitchTitleID": "010067300059A000"},
        "sparks": {"Name": "Sparks", "SwitchTitleID": "0100317013770000"}, "kart": {"Name": "Kart", "SwitchTitleID": "0100152000022000"}, "cap": {"Name": "The Minish Cap"},
        "zelda": {"Name": "Some game"}, "lttp": {"Name": "A Link to the Past"}}
def screen(kind, a, b):
    lines = r.side_by_side(sm, put(a), put(b), ("Left", "Right"), GAME[kind]); at = next(n for n, l in enumerate(lines) if l.strip().startswith("=>")); return lines[:at], " ".join(" ".join(lines[at:]).split())
def settles(kind, a, b): return r.settles(sm, GAME[kind], put(a), put(b))
def echo(hearts, place=b"Field", when=5): b = bytearray(208); b[:4] = b"Sm\x01\0"; struct.pack_into("<I", b, 0x18, when); b[0x26] = hearts; b[0x30:0x30 + len(place)] = place; return bytes(b)
echoes = lambda *slots: {"save.meta": b"head" + b"".join(echo(*s) if isinstance(s, tuple) else echo(s) for s in slots)}
def cap(*hearts, rupees=0):
    b = bytearray(8192); b[:8] = b"AGBZELDA"
    for at, h in zip((0x80, 0x580, 0xa80), (*hearts, None, None)): b[at + 0xab] = 255 if h is None else h * 8
    b[0x80 + 0xc0] = rupees; return {"cap.sav": bytes(b)}
def table(time_, life): b = bytearray(0x28 + 5 * 8); b[:4] = b"\4\3\2\1"; struct.pack_into("<I", b, 8, len(b)); struct.pack_into("<10I", b, 0x28, 1, 2, 0xA77921D7, 390, 0xE573F564, time_, 0xFBE01DA1, life, 7, 0xffffffff); return bytes(b)
zelda = lambda *slots: {f"slot_{n:02}/progress.sav": table(*s) if isinstance(s, tuple) else s for n, s in enumerate(slots)}
def lttp(*slots):
    b = bytearray(8192)
    for n, (crystals, hearts) in enumerate(slots):
        part = bytearray(0x500); part[0x3e5:0x3e7] = b"\xaa\x55"; part[0x37a] = crystals; part[0x36c] = hearts * 8; part[0x3d9:0x3dd] = b"NAME"
        b[n * 0x500:(n + 1) * 0x500] = b[n * 0x500 + 0xf00:(n + 1) * 0x500 + 0xf00] = part
    return {"game.srm": bytes(b)}

apart = "No copy is further in everything"
got = [screen(k, a, b) for k, a, b in (("echoes", echoes(11, 4), echoes(9, 7)), ("cap", cap(9, 4), cap(8, 6)), ("zelda", zelda((72000, 40), (3600, 12)), zelda((65000, 36), (9000, 16))), ("lttp", lttp((7, 9), (1, 4)), lttp((3, 8), (3, 6))))]
report("1 slot 1 further here, slot 2 further there: said so, in every game that shows its slots", all(apart in end and "is in LEFT" in end and "is further in RIGHT" in end for _, end in got), [end for _, end in got])
rows = [" | ".join(lines) for lines, _ in got]
report("2 both slots stand on the screen with what was read", all(low in text.lower() for text, low in zip(rows, ("slot 2", "slot 2", "slot_01", "slot 2"))) and "Hearts 7, Place Field" in rows[0] and "Hearts 6" in rows[1] and "2:30 h" in rows[2], rows)
lines, end = screen("zelda", zelda((72000, 40)), {"slot_01/progress.sav": table(3600, 12)})
report("3 a slot that only the other copy has", apart in end and "slot_01 is further in RIGHT" in end, (lines, end))
got = [screen("echoes", echoes(11, 7), echoes(9, 7)), screen("zelda", zelda((72000, 40)), zelda((65000, 40))), screen("zelda", zelda((72000, 40), (3600, 12)), zelda((65000, 40), (3601, 12)))]
report("4 nothing is further in the other copy (or only seconds): 'Further' as before; one slot = no extra line", all(end.startswith("=> Further: LEFT") for _, end in got) and not any("Slot" in l for l in got[1][0]) and any("Slot 1" in l for l in got[0][0]) and not any("Slot 2" in l for l in got[0][0]), got)
bad = [screen("zelda", zelda((72000, 40), b"\4\3\2\1" + b"junk" * 9), zelda((65000, 40), (3600, 12))), screen("echoes", {"save.meta": b"junk"}, echoes(9, 7)), screen("cap", {"cap.sav": b"\0" * 8192}, cap(8, 6)), screen("lttp", lttp((7, 9)), {"game.srm": b"\xff" * 8192})]
report("5 a slot or a file that cannot be read: said, never a crash", "cannot be read" in " ".join(bad[0][0]) and apart in bad[0][1] and all(end for _, end in bad), bad)
many = screen("echoes", echoes(*[(n + 5, b"A very long name of a place 0123456789") for n in range(9)]), echoes(*[(n + 6, b"Another very long name of a place 012") for n in range(9)])); facts = [l for l in many[0][2:] if not l.strip().startswith(("Newest", "Size", "Files"))]
report("6 many slots with long names: it still fits", len(facts) <= 8 and max(map(len, many[0])) <= 84, (len(facts), max(map(len, many[0]))))

def msgpack(*percents): return {"file0": bytes([0x90 + len(percents)]) + b"".join(bytes([0x81]) + bytes([0xa0 + 17]) + b"ClearPercentCache" + bytes([p]) for p in percents)}
battle = lambda *files: {f"{n}.SAVE": b'"myMaxChapterCompletedCount": %d, "coins": %d' % (chapters, coins) for n, (chapters, coins) in enumerate(files)}
sparks = lambda *times: {"SHK_Metadata.SAVE": b"\0\0\0\0" + zlib.compress(b", ".join(b"myPlayTime = { myMilliseconds = l%d }" % (t * 1000) for t in times))}
def kart(cups, coins): b = bytearray(0x800); b[0x710:0x710 + cups] = b"\3" * cups; b[0x20] = coins; return {"userdata.dat": bytes(b)}
pairs = {"echoes": (echoes(11, 4), echoes(9, 7)), "kirby": (msgpack(42, 5), msgpack(40, 30)), "battle": (battle((9, 1), (2, 1)), battle((8, 1), (7, 1))), "sparks": (sparks(72000, 3600), sparks(65000, 50000)), "kart": (kart(9, 1), kart(8, 99)), "cap": (cap(9, rupees=1), cap(8, rupees=99))}
got = {k: (settles(k, a, b), settles(k, b, a)) for k, (a, b) in pairs.items()}
report("7 the one that reads further has less of something else: none is chosen", all(x[0] is None and y[0] is None for x, y in got.values()), got)
reads = {k: r.judge([r.read_game(sm, GAME[k], put(x)) for x in pair])[0] for k, pair in pairs.items()}
report("8 ... although the reader alone would have named it", set(reads.values()) == {0}, reads)
report("9 each says why in words of its own", len({x[1] for x, _ in got.values()}) == 6 and all(len(x[1]) > 40 for x, _ in got.values()), [x[1] for x, _ in got.values()])

def hush(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out): value = f(*a, **k)
    return value, out.getvalue()
clock = [time.time() - 100000]
def played(g, t):
    p = w / "save" / g; shutil.rmtree(p, ignore_errors=True); clock[0] += 100
    for n, data in zelda((t, 40)).items(): (p / n).parent.mkdir(parents=True); (p / n).write_bytes(data); os.utime(p / n, (clock[0],) * 2)
    time.sleep(0.02); return hush(sm.post_game_backup, G[g], st, "Windows", "PC")[0]
hour = lambda folder: (r.numbers(r.read(sm.list_files(folder, [], []))) or {}).get("Play time", 0) // 3600
now = lambda g: (hour(w / "save" / g), hour(sm.game_dir(nas, g) / "Current"))
def furthest(g, hours_, answer):
    asked = []
    def ask(prompt):
        asked.append(prompt)
        if "which copy" in prompt.lower():
            roots = [("NAS", nas), ("Local", w / "local")]; copies = r.gather(sm, G[g], st, "Windows", roots, versions=True)
            return str(1 + next(n for n, c in enumerate(copies) if r.numbers(r.read(c["files"]))["Play time"] == hours_ * 3600))
        return answer if "other devices" in prompt else "y"
    real, sm.ask = sm.ask, ask
    try: out = hush(r.run, sm, conf, "Windows", argparse.Namespace(game=g, look=False))[1]
    finally: sm.ask = real
    return out, [p for p in asked if "other devices" in p]
st["HoldSmallerSave"] = False      # 16.0: such a save is held now (test_16_smaller.py); here the shared copy has to be the 5 hours, as before
def three(g): [played(g, h * 3600) for h in (20, 21, 5)]                     # 5 hours: a new game over the old one
three("Alpha"); out, asked = furthest("Alpha", 21, "n"); held = "Alpha" in sm.waiting_conflicts("PC"); how = hush(sm.post_game_backup, G["Alpha"], st, "Windows", "PC")[0]
report("10 FURTHEST, no: it stays here and waits in NEEDS YOU", len(asked) == 1 and held and now("Alpha") == (21, 5), (asked, held, how, now("Alpha"), out[-300:]))
three("Bravo"); out, asked = furthest("Bravo", 21, "y"); how = hush(sm.post_game_backup, G["Bravo"], st, "Windows", "PC")[0]
report("11 FURTHEST, yes: the next backup sends it", len(asked) == 1 and now("Bravo") == (21, 21) and "Bravo" not in sm.waiting_conflicts("PC"), (asked, how, now("Bravo"), out[-300:]))
three("Charlie"); p = next((w / "save" / "Charlie").rglob("progress.sav")); p.write_bytes(table(3600, 12)); out, asked = furthest("Charlie", 5, "n")
report("12 the copy of the NAS itself: no question, nothing waits", asked == [] and now("Charlie") == (5, 5) and "Charlie" not in sm.waiting_conflicts("PC") and "that is on the NAS" in out, (asked, now("Charlie"), out[-300:]))
print("\n".join(res))
