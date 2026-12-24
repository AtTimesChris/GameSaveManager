"""15.9.17 checks (TODO 288): 'doctor --fix'. What and why (made-up games and NAS in a temporary folder, Steam and the moved folders played by stand-ins):
the health check names what is wrong, and you had to know which command puts it right. Now each kind is offered with one question. It must only ask, call the
commands that did it before, and never do anything without a yes.
1     Nothing wrong: no question, "Nothing", code 0.
2     Enter (and any other answer than y) at every question: every kind is offered once and nothing at all is changed, here and on the NAS.
3     y: a session that was not backed up is backed up, and its note is gone.
4     y: a save that changed on two devices is shown and chosen; the other one stays in Versions.
5     y: a backup that is only here is sent.
6     y: a copy on the NAS with a file missing gets it back.
7     y: the moved folders and the Steam shortcuts are given to their own commands, which ask again themselves.
8     Afterwards nothing is offered any more. What is still there after a repair is not called done.
9     The NAS is away: what needs it is left out, and it is said; the rest is still offered.
10    An error in one of them does not stop the others (four of them ask about the sessions or are offered here: since 16.0 the last step, the list of problems, reads the sessions too).
11    'doctor' without --fix never asks; More tools has the line, at the end."""
import argparse, contextlib, io, json, os, shutil, sys, time, types
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work).resolve(); nas = w / "nas"; nas.mkdir(); res = []; D = {}
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:600]}")
def check(name, test):
    try: report(name, *test())
    except Exception as error: report(name, False, f"{type(error).__name__}: {error}")
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep
fwd = lambda p: str(p).replace("\\", "/"); NAMES = ["Session", "Both", "Waits", "Hole", "Fine"]
for dev, plat in (("PC", "Windows"), ("Deck", "SteamDeck")):
    d = w / dev; shutil.copytree(progdir, d); (w / f"local{dev}").mkdir(); key = "Source" + ("" if plat == "Windows" else plat)
    (d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False, "DeviceName": dev, "KeepInStep": False, "ConflictPolicy": "Ask", "BackupRoots": {plat: fwd(nas)}, "FallbackRoots": {plat: fwd(w / f"local{dev}")}},
                                             "Games": [{"Name": n, key: fwd(w / f"save{dev}" / n)} for n in NAMES]}))
    s = load(d, "tdoc" + dev); quiet(s); s.make_windows_shortcut = lambda *a: None; D[dev] = (s, plat)
sm, P = D["PC"]; sys.path.insert(0, str(w / "PC")); import healthcheck, moved, steamsetup
steamsetup.shortcut_files = lambda *a, **k: []; steamsetup.managed_scripts = lambda path: []
clock = [time.time() - 90000]; asked = []
def play(dev, n, text):
    clock[0] += 100
    for f in ("a.sav", "sub/b.sav"): p = w / f"save{dev}" / n / f; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(f"{text} {f}"); os.utime(p, (clock[0],) * 2)
def hush(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out): x = f(*a, **k)
    return x, out.getvalue()
def after(dev, n): s, p = D[dev]; g = next(x for x in s.load_config()["Games"] if x["Name"] == n); return hush(s.post_game_backup, g, s.load_config()["Settings"], p, dev)[0]
def syncall(dev): s, p = D[dev]; hush(s.cmd_syncall, argparse.Namespace(yes=True, only="", skip="", preview=False), s.load_config(), p); quiet(s)
def doctor(answer):
    """answer(question) -> what is typed; every question is noted."""
    asked.clear(); sm.ask = lambda q="": (asked.append(q.strip()), answer(q))[1]
    x = hush(healthcheck.fix, sm, sm.load_config(), P); quiet(sm); return x
def tree(*roots): return {str(p): p.read_bytes() for r in roots for p in sorted(Path(r).rglob("*")) if p.is_file() and "Logs" not in p.parts and p.suffix not in (".turn", ".pyc") and not p.name.endswith("sendwaiting.json")}
word = lambda p: {q.read_text().split()[0] for q in Path(p).rglob("*.sav")} if Path(p).exists() else set()
lock = sm.launch_lock_path("PC", "Session")
for n in NAMES: play("PC", n, "one"); after("PC", n)
syncall("Deck")
check("1 nothing wrong: no question", lambda: (lambda x: (x[0] == 0 and not asked and "Nothing." in x[1], x))(doctor(lambda q: "y")))
def wrong():
    """One of each kind: Session was closed without a backup, Both changed on two devices, Waits is only here, Hole lacks a file on the NAS."""
    play("PC", "Session", "played"); lock.parent.mkdir(exist_ok=True); lock.write_text("999999999")
    play("Deck", "Both", "deck"); after("Deck", "Both"); play("PC", "Both", "pc"); after("PC", "Both")
    time.sleep(1.2)                                         # Sync leaves a backup alone that was made within a second of the one on the NAS
    away = sm.reachable; sm.reachable = lambda p, *a: Path(p) != nas and nas not in Path(p).parents and away(p); play("PC", "Waits", "later"); after("PC", "Waits"); sm.reachable = away
    shutil.rmtree(sm.game_dir(nas, "Hole") / "Current"); (sm.game_dir(nas, "Hole") / "Current").mkdir()
wrong(); jobs, shortcuts, calls = [{"found": [1], "places": [{"path": "X:/old place"}]}], [("A game", "X:/other/savemanager.py")], []
class Search:
    def __init__(self, *a): self.jobs = jobs
    def start(self): pass
moved.Search = Search; moved.fix = lambda s, c, search: (calls.append("moved"), jobs.clear())
steamsetup.shortcut_files = lambda *a, **k: ["x"]; steamsetup.managed_scripts = lambda path: list(shortcuts)
steamsetup.run = lambda s, c, p, **k: (calls.append(("steam", k)), shortcuts.clear())
KINDS = ("Back them up", "Choose one", "Send them", "Copy the missing", "Look at them", "Point them")
def t2():
    before = tree(nas, w / "savePC", w / "localPC", w / "PC" / "State"); said = [doctor(lambda q, a=a: a)[0] for a in ("", "n", "yes please")]; now = tree(nas, w / "savePC", w / "localPC", w / "PC" / "State")
    return said == [1, 1, 1] and before == now and not calls and len(asked) == 6 and all(sum(k in q for q in asked) == 1 for k in KINDS), (said, asked, [k for k in set(before) | set(now) if before.get(k) != now.get(k)])
check("2 without a y every kind is offered once and nothing is changed", t2)
only = lambda word_: lambda q: "y" if word_ in q else ""
def t3(): doctor(only("Back them up")); return word(sm.game_dir(nas, "Session") / "Current") == {"played"} and not lock.exists(), (word(sm.game_dir(nas, "Session") / "Current"), lock.exists())
check("3 the session is backed up", t3)
def t4():
    doctor(lambda q: "y" if "Choose one" in q else "n" if "N = use" in q else ""); versions = [word(v) for r in (nas, w / "localPC") for v in (sm.game_dir(r, "Both") / "Versions").iterdir()]
    return word(w / "savePC" / "Both") == {"deck"} and {"pc"} in versions and "Both" not in sm.waiting_conflicts("PC"), (word(w / "savePC" / "Both"), versions)
check("4 the two saves are shown and one is chosen, the other is kept", t4)
def t5(): doctor(only("Send them")); return word(sm.game_dir(nas, "Waits") / "Current") == {"later"}, word(sm.game_dir(nas, "Waits") / "Current")
check("5 the waiting backup is sent", t5)
def t6(): doctor(only("Copy the missing")); return len(list((sm.game_dir(nas, "Hole") / "Current").rglob("*.sav"))) == 2, asked
check("6 the missing files are back on the NAS", t6)
def t7(): doctor(only("Look at them")); doctor(only("Point them")); return calls == ["moved", ("steam", {"relink": True})], calls
check("7 moved folders and shortcuts go to their own commands", t7)
def t8():
    code, text = doctor(lambda q: "y"); clean = code == 0 and not asked; shortcuts.append(("B game", "X:/z")); steamsetup.run = lambda *a, **k: None; code, text = doctor(lambda q: "y")
    return clean and code == 1 and "0 of 1 put right, 1 left" in text, (clean, code, text)
check("8 afterwards nothing is offered; what is still there is not called done", t8)
def t9():
    away = sm.reachable; sm.reachable = lambda p, *a: Path(p) != nas and nas not in Path(p).parents and away(p); (sm.game_dir(nas, "Hole") / "Current" / "a.sav").unlink()
    try: code, text = doctor(lambda q: "")
    finally: sm.reachable = away
    return "not reachable" in text and len(asked) == 1 and "Point them" in asked[0], (text, asked)
check("9 without the NAS only what does not need it", t9)
def t10():
    real = sm.unfinished_sessions; sm.unfinished_sessions = lambda *a: 1 / 0
    try: code, text = doctor(lambda q: "")
    finally: sm.unfinished_sessions = real
    return code == 1 and "could not be looked at" in text and "0 of 4 put right, 4 left" in text and any("Point them" in q for q in asked), (text, asked)
check("10 an error in one does not stop the others", t10)
def t11(): asked.clear(); sm.ask = lambda q="": asked.append(q) or ""; hush(healthcheck.health, sm, sm.load_config(), P); quiet(sm); labels = [l for l, _ in sm.tools_items(sm.load_config(), P)]; at = lambda start: [n for n, l in enumerate(labels) if l.startswith(start)]; return not asked and at("Put right") == [at("Games the watcher cannot see")[0] + 1], (asked, labels[-3:])      # 16.0: newer lines stand after it
check("11 the check alone never asks; More tools has the line after the older ones", t11)
print("\n".join(res))
