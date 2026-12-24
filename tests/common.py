"""Shared helpers: load a program copy from a folder and make synthetic saves. Everything stays under the work folder."""
import importlib.util, logging, os, shutil, sys, time
from pathlib import Path

if os.environ.get("GSM_TEST_FSYNC") != "1":                 # 16.0: no test proves that something is on the disk itself, and forcing it makes every small write slower
    os.fsync = lambda fd: None                              # (test_1520_safety.py asks for the real one: it counts the calls. A program that a test starts by itself has the real one too)

os.environ.setdefault("GSM_NEW_GAMES", "0")                 # 16.0: also a test that is started by itself never looks into the real Steam library (newgames.due)

def load(progdir, tag):
    spec = importlib.util.spec_from_file_location(f"sm_{tag}", Path(progdir) / "savemanager.py")
    sm = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = sm
    spec.loader.exec_module(sm)
    live = os.path.normcase(r"D:\Program Files - Mine\GameSaveManager")
    assert os.path.normcase(str(sm.SCRIPT_DIR)) != live, "refusing to run against the live folder"   # isolation check
    return sm

def quiet(sm):
    sm.setup_logging("Test", "T")
    for lg in (sm.log, sm.flog):
        lg.handlers = [h for h in lg.handlers if isinstance(h, logging.FileHandler)]

def fresh(work):
    # A test copies its program folder first: started by hand on the live folder it copied all backups and settings, into itself (2026-12-23)
    if len(sys.argv) > 1 and (Path(sys.argv[1]) / "Games.json").exists():
        sys.exit("Refusing: this program folder holds a real Games.json. Use tests/run_all.py, or a worktree or an unpacked package as the program folder.")
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)

def next_second(n=1):
    """
    16.0: waits until the clock shows n whole seconds later: versions are named by the whole second.
    Not for a plain Sync that must see a backup as newer: it wants more than one second between the two (sync_game_folder), so sleep(1.1) stays there.
    """
    until = int(time.time()) + n + 0.02

    while time.time() < until:
        time.sleep(max(0.001, until - time.time()))

def write(folder, name, text, mtime):
    os.makedirs(folder, exist_ok=True)
    p = os.path.join(folder, name)
    with open(p, "w") as f:
        f.write(text)
    os.utime(p, (mtime, mtime))

def read(folder, name="save.dat"):
    p = os.path.join(folder, name)
    return open(p).read() if os.path.exists(p) else None
