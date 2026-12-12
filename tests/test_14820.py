"""14.8.20 checks: an older save on this device (the NAS copy is known here, another device wrote it) is asked about in
Sync all, NEEDS YOU, "get the other device's save" and before a game starts; never called "uploaded"; a game played on
top of it does not go over the shared copy; "keep mine" really goes up; an ordinary newer save still does."""
import argparse, contextlib, io, json, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:600]}")
fwd = lambda p: str(p).replace(chr(92), "/")
w = Path(work); nas, local, src = w / "nas", w / "local", w / "src"
for p in (nas, local, src): p.mkdir()
d = w / "PC"; shutil.copytree(progdir, d); (w / "o1").mkdir()
T, NAME = 1_700_000_000, "Alpha"
st = {"BackupRoots": {"Windows": fwd(nas)}, "FallbackRoots": {"Windows": fwd(local)}, "DeviceNames": {"Windows": "PC"}, "SharedConfig": False}
(d / "Games.json").write_text(json.dumps({"Settings": st, "Games": [{"Name": NAME, "Source": fwd(src)}]}, indent=4))
sm = load(d, "t14820"); quiet(sm)
assert str(sm.SCRIPT_DIR).startswith(str(w))
for p in (src, nas, local): assert os.path.abspath(p).startswith(os.path.abspath(work))
text = lambda p: Path(p).read_text()
game = lambda: next(g for g in sm.load_config()["Games"] if g["Name"] == NAME)
cur = lambda: text(sm.game_dir(nas, NAME) / "Current" / "save.bin")
live = lambda: text(src / "save.bin")
def put(folder, what, when):
    folder.mkdir(parents=True, exist_ok=True); (folder / "save.bin").write_text(what); os.utime(folder / "save.bin", (when, when))
def meta(folder, when, who): sm.write_json_atomic(folder / "meta.json", {"game": NAME, "last_device": who, "last_backup": when, "digest": sm.folder_digest(sm.list_files(folder / "Current", [], []))})
def stuck(nas_by="Deck", mtime=T + 90_000):
    """The Deck's Zelda: an old save here (even with a newer file date), the same in the local backup, a later one on the NAS, the base = the NAS copy."""
    for p in (nas, local): shutil.rmtree(p); p.mkdir()
    sm.note_conflict("PC", NAME, None)
    put(src, "empty save", mtime); lg, ng = sm.game_dir(local, NAME), sm.game_dir(nas, NAME)
    put(lg / "Current", "empty save", mtime); meta(lg, "2026-01-01T10:00:00", "PC")
    put(ng / "Current", "good save", T); meta(ng, "2026-01-02T10:00:00", nas_by); sm.set_base("PC", NAME, sm.read_meta(ng)["digest"])
def state(): return sm.analyze_for_pull(game(), sm.load_config()["Settings"], "Windows", "PC", nas)
def syncall(yes=True, answer=None):
    said = []
    sm.prompt_choice = lambda title, message, labels: (said.append(message), answer)[1]
    for level in ("info", "warning"):
        setattr(sm.log, level, (lambda f: lambda m, *a, **k: said.append(str(m) % a if a else str(m)))(level))
    with contextlib.redirect_stdout(io.StringIO()):
        code = sm.cmd_syncall(argparse.Namespace(only=None, skip=None, yes=yes, preview=False), sm.load_config(), "Windows")
    return code, "\n".join(said)

report("1 version 14.8.20 or newer", sm.version_key(sm.__version__) >= sm.version_key("14.8.20"), sm.__version__)
stuck(); s1 = state()
report("2a an older save here is a choice, not 'newer here'", s1[0] == "conflict" and s1[1].get("behind") is True, s1[0])
code, said = syncall()
report("2b Sync all without questions: nothing changed, not called uploaded, waits in NEEDS YOU",
       live() == "empty save" and cur() == "good save" and "is newer - uploaded" not in said and NAME in sm.waiting_conflicts("PC"), said[-700:])
picked = sm.settle_one(game(), sm.load_config(), "Windows", lambda g, det: "nas")
report("2c NEEDS YOU > the other device's save: fetched, settled", live() == "good save" and NAME not in sm.load_conflicts("PC") and state()[0] == "uptodate", picked)
kept = [p.read_text() for p in (sm.game_dir(nas, NAME) / "Versions").rglob("save.bin")] + [p.read_text() for p in (sm.game_dir(local, NAME) / "Versions").rglob("save.bin")]
report("2d the older save is kept in Versions", "empty save" in kept, kept)
stuck(); code, said = syncall(yes=False, answer=0)
report("3 Sync all with questions asks and fetches", "older than the NAS save" in said and live() == "good save" and not sm.waiting_conflicts("PC"), said[:300])
stuck(); r = sm.pull_now(game(), sm.load_config(), "Windows", lambda g, det: "nas")
report("4 GET THE OTHER DEVICE'S SAVE offers the choice", live() == "good save", r)
# 5 keep mine: goes up at the next backup and is used up
stuck(); sm.pull_now(game(), sm.load_config(), "Windows", lambda g, det: "mine"); first = state()[0]; code, said = syncall()
report("5 keep mine: the next Sync all uploads it, then the choice is used up", first == "local_ahead" and cur() == "empty save" and NAME not in sm.load_conflicts("PC"), (first, cur(), sm.load_conflicts("PC")))
stuck(); code, _ = syncall(yes=False, answer=1); syncall()
report("5b the same when chosen in Sync all", cur() == "empty save" and NAME not in sm.load_conflicts("PC"), (cur(), sm.load_conflicts("PC")))
# 6 noted, then played on top of the old save outside the program
stuck(); syncall(); put(src, "new game started", T + 200_000); conf = sm.load_config()
r = sm.post_game_backup(game(), conf["Settings"], "Windows", "PC")
report("6a a game played on top of the older save does not go over the shared copy", cur() == "good save" and NAME in sm.waiting_conflicts("PC"), r)
syncall(); report("6b nor with Sync all; the new play is kept locally", cur() == "good save" and text(sm.game_dir(local, NAME) / "Current" / "save.bin") == "new game started")
stuck(); r = sm.backup_game(game(), conf["Settings"], "Windows", nas, "PC", False)
report("6c a direct backup is refused too", r == "conflict" and cur() == "good save" and NAME in sm.waiting_conflicts("PC"), r)
# 7 before a game starts
stuck(); sm.prompt_choice = lambda *a: 0; sm.LAUNCH_GATE.update(busy=False, abandoned=False)
with contextlib.redirect_stdout(io.StringIO()): go = sm.pre_launch_check(game(), conf["Settings"], "Windows", "PC")
report("7 before the game starts: asked, the shared save is fetched", go is True and live() == "good save", live())
# 8 ordinary work is not disturbed
put(src, "played on", T + 300_000); one = state()[0]; r = sm.post_game_backup(game(), conf["Settings"], "Windows", "PC")
report("8a after a fetch, playing and backing up goes up as before", one == "local_ahead" and cur() == "played on" and r[1] == "pushed", (one, r))
stuck(nas_by="PC"); report("8b a NAS copy this device wrote itself raises no question", state()[0] == "local_ahead")
print("\n".join(res))
