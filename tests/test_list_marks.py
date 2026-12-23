"""15.9.29 checks (TODO 128): marks behind the names in a list of games. What and why (made-up games and NAS in a temporary folder): a list said nothing about a save that was
played and not backed up, or a backup that never reached the NAS; you had to open each game. The marks come from this device's own files only.
1     In step: no mark. Played since the last backup: [NOT BACKED UP]. Backed up while the NAS was away: [NOT ON THE NAS]. Changed on both devices: [NEEDS YOU].
2     The mark goes when the backup is made and sent. 3 The same save written again (newer date, same content) and a game without any backup on record get none.
4     The NAS is not asked one question for a page, and a save folder that answers slowly holds the list up for less than a second and a half.
5     Gaming mode: the same marks, also behind a very long name, and every line fits into 88 columns."""
import argparse, contextlib, io, json, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh, next_second
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work).resolve(); nas = w / "nas"; nas.mkdir(); (w / "local").mkdir(); res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:700]}")
def check(name, test):
    try: report(name, *test())
    except Exception as error: report(name, False, f"{type(error).__name__}: {error}")
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep
fwd = lambda p: str(p).replace("\\", "/"); LONG = "Long " + "name " * 25 + "end"; NAMES = ["Same", "Played", "Waits", "Both", "Touched", "Never", LONG]
d = w / "PC"; d.mkdir(); [shutil.copy2(f, d) for f in Path(progdir).iterdir() if f.is_file() and f.name != "Games.json"]
(d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False, "DeviceName": "PC", "KeepInStep": False, "ConflictPolicy": "Ask", "BackupRoots": {"Windows": fwd(nas)}, "FallbackRoots": {"Windows": fwd(w / "local")}},
                                          "Games": [{"Name": n, "Source": fwd(w / "save" / n[:12])} for n in NAMES]}))
sm = load(d, "tmarks"); quiet(sm); sm.make_windows_shortcut = lambda *a: None; sm.prompt_choice = lambda *a: None; sm.ask = lambda *a: "0"; P = "Windows"
def hush(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()): r = f(*a, **k)
    return r, out.getvalue()
conf = lambda: sm.load_config(); game = lambda n: next(g for g in conf()["Games"] if g["Name"] == n)
def play(n, text, when=None):
    for f in ("a.sav", "b.sav"): p = w / "save" / n[:12] / f; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(f"{text} {f}"); os.utime(p, (when or time.time() + 30,) * 2)
def after(n): return hush(sm.post_game_backup, game(n), conf()["Settings"], P, "PC")[0]
def listed():
    c = conf(); sm.menu_needs(c, P, {}, {}); sm.look_at_marks(c, P); out = hush(sm.pick_game, "All games", c["Games"], {"flags": {}, "played": {}}, config=c, platform=P)[1]
    return {n: next(l for l in out.splitlines() if f"  {n}" in l).split(n)[1].strip() for n in NAMES}
old = time.time() - 5000
for n in NAMES: play(n, "one", old)
for n in NAMES:
    if n != "Never": after(n)
for n in ("Played", LONG): play(n, "two")
play("Touched", "one"); play("Never", "two"); play("Waits", "two"); real = sm.reachable; sm.reachable = lambda p, *a, **k: False if fwd(p).startswith(fwd(nas)) else Path(p).exists(); after("Waits"); sm.reachable = real
sm.note_conflict("PC", "Both", "changed on both devices")
WANT = {"Same": "", "Played": "[NOT BACKED UP]", "Waits": "[NOT ON THE NAS]", "Both": "[NEEDS YOU]", "Touched": "", "Never": "", LONG: "[NOT BACKED UP]"}
def t1(): a = listed(); return a == WANT, a
check("1 + 3 the marks of a list", t1)
def t2(): next_second(); r = after("Played"), after("Waits"); hush(sm.cmd_sync, argparse.Namespace(), conf(), P); quiet(sm); a = listed(); return a["Played"] == a["Waits"] == "", (r, a)
check("2 the mark goes with the backup", t2)
def t4():
    asked, real_open, scan = [], open, os.scandir
    def spy(f): return lambda p=".", *a, **k: (asked.append(str(p)) if fwd(p).startswith(fwd(nas)) else None, f(p, *a, **k))[1]
    c = conf(); sm.open = spy(open); os.scandir = spy(scan); ex = Path.exists; Path.exists = lambda self, *a, **k: (asked.append(str(self)) if fwd(self).startswith(fwd(nas)) else None, ex(self, *a, **k))[1]
    try: sm.look_at_marks(c, P); sm.look_at_page(c["Games"], c, P); page = set(sm.MENU_UNSAVED)
    finally: del sm.open; os.scandir = scan; Path.exists = ex
    slow = sm.get_save_set; sm.get_save_set = lambda g, *a, **k: (time.sleep(2) if g["Name"] == "Same" else None, slow(g, *a, **k))[1]; began = time.perf_counter()
    try: sm.look_at_page(c["Games"], c, P); late = set(sm.MENU_UNSAVED)
    finally: sm.get_save_set = slow
    took = time.perf_counter() - began; return not asked and page == late == {LONG} and took < 1.5, (asked[:3], page, late, round(took, 2))
check("4 the NAS is not asked, a slow folder does not hold the list up", t4)
def t5():
    seen = []; sm.note_conflict("PC", "Both", "changed on both devices")
    def choose(title, lines, *a, **k): seen.append((title, list(lines))); return next((n for n, l in enumerate(lines) if l.startswith(("GAMES", "ALL GAMES"))), None) if len(seen) < 4 and "BACK" != lines[0] and not any("[NOT" in l for l in lines) else None
    sm.big_choose = choose
    try: hush(sm.big_menu, conf(), P)
    except StopIteration: pass
    lines = next((l for _, l in seen if any("[NOT BACKED UP]" in x for x in l)), []); marked = [l for l in lines if "[" in l]
    return len(marked) == 2 and all(len(l) <= sm.GAMING_COLS - 10 for l in lines) and any("... [NOT BACKED UP]" in l for l in marked) and any(l == "Both [NEEDS YOU]" for l in marked), (marked, [(t, l[:4]) for t, l in seen][:4])
check("5 gaming mode", t5)
print("\n".join(res)); sys.stdout.flush()
