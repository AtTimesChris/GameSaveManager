"""15.9.16 checks: Backup all asked the NAS for each game's record and folder, one game after the other. Now they are asked several at a time before the first
game (look_ahead). What and why (made-up games and NAS in a temporary folder): the answers must be the same, also when the NAS changes in between.
1     Nothing to do: no question about a game's record is left at its turn, and all are asked by several threads.
2     The results and the order of the games on the screen are as without it (CheckThreads 1 and 6).
3     A changed save is backed up, with the old one in Versions, the others are left alone.
4     Between the look and a game's turn another device sends a newer save, and the save here changed too: that save is not lost, its record is not overwritten.
5     The same with a save here that did not change: the newer one on the NAS stays.
6     A backup whose folder is empty of its record, or that is not there at all, is made as before.
7     A backup that the daily check called damaged is still compared file by file and made right.
8     An error while looking ahead changes nothing: the game is looked at again at its turn."""
import argparse, contextlib, io, json, os, shutil, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work).resolve(); nas = w / "nas"; nas.mkdir(); res = []; D = {}
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:500]}")
def check(name, test):
    try: report(name, *test())
    except Exception as error: report(name, False, f"{type(error).__name__}: {error}")
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep
fwd = lambda p: str(p).replace("\\", "/"); NAMES = [f"Game {n:02}" for n in range(12)]
for dev, plat in (("PC", "Windows"), ("Deck", "SteamDeck")):
    d = w / dev; shutil.copytree(progdir, d); key = "Source" + ("" if plat == "Windows" else plat)
    (d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False, "DeviceName": dev, "KeepInStep": False, "BackupRoots": {plat: fwd(nas)}, "FallbackRoots": {}}, "Games": [{"Name": n, key: fwd(w / f"save{dev}" / n)} for n in NAMES]}))
    sm = load(d, "tahead" + dev); quiet(sm); sm.make_windows_shortcut = lambda *a: None; sm.nas_state = lambda *a, **k: ("fast", nas, "ok"); D[dev] = (sm, plat)
sm = D["PC"][0]; clock = [time.time() - 90000]
def play(dev, n, text):
    clock[0] += 100
    for f in ("a.sav", "sub/b.sav"): p = w / f"save{dev}" / n / f; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(f"{text} {f}"); os.utime(p, (clock[0],) * 2)
def word(p): words = {q.read_text().split()[0] for q in Path(p).rglob("*") if q.is_file() and q.name != "PINNED.txt"} if Path(p).exists() else set(); return words.pop() if len(words) == 1 else words
on_nas = lambda n: word(nas / n / "Current"); versions = lambda n: [word(v) for v in (nas / n / "Versions").iterdir()] if (nas / n / "Versions").is_dir() else []
def backup_all(dev="PC", game=None, **settings):
    s, plat = D[dev]; conf = s.load_config(); conf["Settings"].update(settings); seen = []; real = s.backup_game
    def one(g, *a, **k): x = real(g, *a, **k); seen.append((g["Name"], x)); return x
    s.backup_game = one
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()): s.cmd_backup(argparse.Namespace(game=game, skip=[], platform=None, dry_run=False, force_nas=True), conf, plat)
    finally: s.backup_game = real; quiet(s)
    return seen
for n in NAMES: play("PC", n, "one")
backup_all()
def meanwhile(name, what):
    """Runs `what` right before the turn of this game, after the look ahead."""
    real = sm.backup_one_game
    def turn(g, *a, **k):
        if g["Name"] == name: what()
        return real(g, *a, **k)
    sm.backup_one_game = turn
    try: return dict(backup_all())
    finally: sm.backup_one_game = real

def t1():
    asked, real, turn, main = [], sm.read_meta, [False], threading.get_ident()
    look = sm.look_ahead
    def ahead(*a): x = look(*a); turn[0] = True; return x
    sm.look_ahead = ahead; sm.read_meta = lambda f: (asked.append((turn[0], threading.get_ident())), real(f))[1]
    try: seen = backup_all()
    finally: sm.read_meta, sm.look_ahead = real, look
    return {r for _, r in seen} == {"unchanged"} and not any(late for late, _ in asked) and len(asked) == len(NAMES) and main not in {who for _, who in asked}, asked[:3]
check("1 nothing to do: every record is asked once, before the first game, several at a time", t1)
def t2(): a, b = backup_all(CheckThreads=1), backup_all(CheckThreads=6); return a == b and [n for n, _ in a] == NAMES, (a[:3], b[:3])
check("2 the same results in the same order", t2)
def t3(): play("PC", NAMES[3], "two"); seen = dict(backup_all()); return seen.pop(NAMES[3]) == "backed_up" and set(seen.values()) == {"unchanged"} and on_nas(NAMES[3]) == "two" and "one" in versions(NAMES[3]), (seen, versions(NAMES[3]))
check("3 only the changed save is backed up, the old one is a version", t3)
def deck(n): play("Deck", n, "deck"); s, plat = D["Deck"]; s.set_base("Deck", n, s.read_meta(nas / n)["digest"]); backup_all("Deck", n)
def t4():
    n = NAMES[5]; play("PC", n, "mine"); clock[0] += 500; seen = meanwhile(n, lambda: deck(n)); everywhere = [on_nas(n)] + versions(n)
    return on_nas(n) == "deck" and "mine" in everywhere and sm.read_meta(nas / n).get("last_device") == "Deck", (seen[n], everywhere, sm.read_meta(nas / n).get("last_device"))
check("4 a newer save of another device in between is not replaced, both saves are kept", t4)
def t5(): n = NAMES[6]; seen = meanwhile(n, lambda: deck(n)); return on_nas(n) == "deck" and sm.read_meta(nas / n).get("last_device") == "Deck", (seen[n], on_nas(n))
check("5 the same when the save here did not change", t5)
def t6():
    a, b = NAMES[7], NAMES[8]; (nas / a / "meta.json").unlink(); shutil.rmtree(nas / b); seen = dict(backup_all())
    return seen[b] == "backed_up" and on_nas(a) == on_nas(b) == "one" and sm.read_meta(nas / b).get("digest"), (seen[a], seen[b])
check("6 a backup without a record, or none at all, is made as before", t6)
def t7():
    n = NAMES[9]; (nas / n / "Current" / "a.sav").write_text("???"); note = sm.SCRIPT_DIR / "State" / "PC-checked.json"; note.write_text(json.dumps({n: {"when": "2026-12-23T01:00:00", "bad": "its files are not the ones that were backed up"}})); backup_all()
    return on_nas(n) == "one", on_nas(n)
check("7 a backup known as damaged is made right", t7)
def t8():
    real, calls = sm.read_meta, []
    def broken(f):
        if threading.current_thread() is not threading.main_thread(): calls.append(f); raise OSError("the NAS went away")
        return real(f)
    sm.read_meta = broken
    try: seen = backup_all()
    finally: sm.read_meta = real
    return len(calls) >= len(NAMES) and "failed" not in {r for _, r in seen} and seen[0][1] == "unchanged", seen
check("8 an error while looking ahead changes nothing", t8)
print("\n".join(res))
