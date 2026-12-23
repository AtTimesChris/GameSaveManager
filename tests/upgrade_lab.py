"""What the test_safe_upgrade files share: a made-up version 99.0 with a new file that it needs at its start, a device with the tested version, and a process that is killed in the middle."""
import argparse, builtins, contextlib, io, json, os, shutil, subprocess, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
CUT = r'''
import argparse, builtins, os, shutil, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from common import load, quiet
d, what, last = Path(sys.argv[2]), sys.argv[3], int(sys.argv[4])
sm = load(d, "cut"); quiet(sm); count = [0]; replace, copy2 = os.replace, shutil.copy2
def here(dst): return Path(dst).parent.resolve() == d.resolve()
def cut_replace(a, b, **k):
    if here(b):
        count[0] += 1
        if count[0] == last: os._exit(9)
    return replace(a, b, **k)
def cut_copy(a, b, **k):
    if here(b):
        count[0] += 1
        if count[0] == last:
            data = Path(a).read_bytes(); Path(b).write_bytes(data[:len(data) // 2]); os._exit(9)
    return copy2(a, b, **k)
os.replace, shutil.copy2 = cut_replace, cut_copy
builtins.input = lambda p="": "y"
sys.exit(sm.cmd_upgrade(argparse.Namespace(source=None if what == "back" else what, rollback=what == "back"), sm.load_config(), "Windows"))
'''
progdir, work = Path(sys.argv[1]), sys.argv[2]
fresh(work); w = Path(work).resolve(); res = []; tests = os.path.dirname(os.path.abspath(__file__))
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:700]}")
def check(name, test):
    try: report(name, *test())
    except Exception as error: report(name, False, f"{type(error).__name__}: {error}")
(w / "cut.py").write_text(CUT, encoding="utf-8")
SETTINGS = 'NAS_IP="%s"\nSHARE="%s"\necho %s\n'
def device(name):
    d = w / name / "prog"; shutil.copytree(progdir, d); nas = w / name / "nas"; nas.mkdir()
    (d / "Games.json").write_text(json.dumps({"Settings": {"BackupRoots": {"Windows": str(nas)}}, "Games": []}))
    (d / "NasMount.sh").write_text(SETTINGS % ("1.2.3.4", "mine", "old"), newline="\n")
    return d, nas
def program(d): return {p.name: p.read_bytes() for p in d.iterdir() if p.is_file() and p.name not in ("Games.json",)}
main = (progdir / "savemanager.py").read_text(encoding="utf-8"); VERSION = main.split('__version__ = "', 1)[1].split('"', 1)[0]
listed = [n for n in main.split("PROGRAM_FILES = [", 1)[1].split("]", 1)[0].replace("\n", " ").replace('"', "").replace(" ", "").split(",") if n]
new = w / "make" / "v99"; new.mkdir(parents=True)
for n in listed:
    if (progdir / n).is_file(): (new / n).write_bytes((progdir / n).read_bytes() + (b"\n# 99.0\n" if n.endswith((".py", ".sh")) else b"\r\nrem 99.0\r\n"))
text = main.replace(f'__version__ = "{VERSION}"', '__version__ = "99.0"').replace('PROGRAM_FILES = ["savemanager.py",', 'PROGRAM_FILES = ["savemanager.py", "zz_new.py",', 1)
start = text.index('__version__ = "99.0"')
(new / "savemanager.py").write_text(text[:start] + "sys.path.insert(0, str(Path(__file__).resolve().parent))\nimport zz_new\nassert zz_new.READY\n" + text[start:], encoding="utf-8")
(new / "zz_new.py").write_text("# new in 99.0\n" + "# text\n" * 50 + "READY = True\n"); (new / "NasMount.sh").write_text(SETTINGS % ("0.0.0.0", "theirs", "new"), newline="\n")
def pack(folder, name):
    z = w / "make" / name
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as a:
        for p in sorted(folder.iterdir()): a.write(p, f"{z.stem}/{p.name}")
    return z
PACKAGE = pack(new, "GameSaveManager-v99.0.zip"); COUNT = len(list(new.iterdir()))
env = dict(os.environ, GSM_GAME_LISTS=os.pathsep, GSM_SWITCH_GAMES=os.pathsep)
def run(*words): return subprocess.run([sys.executable, "-B", "-I", *map(str, words)], capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL, env=env, encoding="utf-8", errors="replace")
def version(d):
    r = run(d / "savemanager.py", "version"); found = r.stdout.split("Game Save Manager ", 1)
    return found[1].split()[0] if r.returncode == 0 and len(found) == 2 else f"DOES NOT START ({(r.stderr.strip().splitlines() or ['?'])[-1][:120]})"
def whole(d, folder): return [p.name for p in folder.iterdir() if p.name != "NasMount.sh" and (not (d / p.name).is_file() or (d / p.name).read_bytes() != p.read_bytes())]
def cut_at(job):
    kind, at = job; d, nas = device(f"{kind}{at}")
    if kind == "back":
        r = run(w / "cut.py", tests, d, PACKAGE, 0)
        if version(d) != "99.0": return kind, at, r.returncode, f"not installed: {r.stderr[-200:]}", "", []
    r = run(w / "cut.py", tests, d, PACKAGE if kind == "up" else "back", at); v = version(d); left = whole(d, new) if v == "99.0" and kind == "up" else []
    again = run(w / "cut.py", tests, d, PACKAGE, 0) if kind == "up" and r.returncode == 9 else None
    return kind, at, r.returncode, v, (version(d), whole(d, new), again.returncode) if again else "", left
# every write in the program folder: at most two copies and one rename for each file
moments = sorted({1, 2, 3, COUNT // 2, COUNT, COUNT + 1, COUNT + 2, COUNT * 3 // 2, COUNT * 2 - 2, COUNT * 2 - 1, COUNT * 2, COUNT * 2 + 1, COUNT * 5 // 2, COUNT * 3 - 3, COUNT * 3 - 2, COUNT * 3 - 1, COUNT * 3})

def cuts(kind):
    with ThreadPoolExecutor(4) as pool: return list(pool.map(cut_at, [(kind, m) for m in moments]))
