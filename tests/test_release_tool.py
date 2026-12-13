"""tools/release.py on a made-up program of a few lines: a failing test stops it before a package exists, a good one is built, an
existing package is not replaced, --install upgrades, compares and tests again, and each thing that goes wrong there stops it."""
import os, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:500]}")
here = Path(__file__).resolve().parent.parent / "tools"
w = Path(work).resolve(); root, new, live = w / "root", w / "root" / "Testing" / "2.0", w / "live"
for folder in (root / "tools", root / "tests", new / "tests", live): folder.mkdir(parents=True)
for name in ("release.py", "build_package.py"): shutil.copy2(here / name, root / "tools" / name)
PROGRAM = '''__version__ = "%s"
PROGRAM_FILES = ["savemanager.py", "helper.py", "CHANGES.txt"]
REQUIRED_FILES = ["savemanager.py"]
import os, shutil, sys, tempfile, zipfile
if sys.argv[1:2] == ["upgrade"]:
    mode = open("mode.txt").read() if os.path.exists("mode.txt") else ""
    open("upgraded.txt", "a").write("x")
    if mode == "fail": sys.exit(1)
    if mode != "cancel":
        with zipfile.ZipFile(sys.argv[2]) as z:
            for n in z.namelist(): open(os.path.basename(n), "wb").write(z.read(n))
'''
def program(folder, version, helper="GOOD = True\n"):
    (folder / "savemanager.py").write_text(PROGRAM % version); (folder / "helper.py").write_text(helper); (folder / "CHANGES.txt").write_text(f"{version}\n  NEW\n")
# the made-up suite: fails when helper.py says so; counts its runs, and can fail only on the installed files
(new / "tests" / "run_all.py").write_text('import sys, pathlib\np = pathlib.Path(sys.argv[1])\nbad = "BAD" in (p / "helper.py").read_text() or (p / "spoiled").exists()\n'
    'print("ok       test_a.py   pass 1  fail 0")\nprint("FAIL     test_b.py" if bad else "ok       test_b.py")\nprint(f"\\n{1 if bad else 2} passed, {int(bad)} failed")\nsys.exit(int(bad))\n')
program(root, "1.0"); program(live, "1.0"); program(new, "2.0", "BAD = True\n")
zipped = new / "GameSaveManager-v2.0.zip"
def run(*args):
    r = subprocess.run([sys.executable, "-B", "-I", str(root / "tools" / "release.py"), "--overlay", str(new), *args], capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
    return r.returncode, r.stdout + r.stderr
up = lambda: (live / "upgraded.txt").read_text() if (live / "upgraded.txt").exists() else ""
c, t = run("--install", str(live))
report("1 a failing test: stopped, no package, no upgrade", c == 1 and "STOPPED" in t and "test_b.py" in t and not zipped.exists() and up() == "", (c, t))
program(new, "2.0"); (new / "CHANGES.txt").write_text("1.9\n"); c, t = run()
report("2 a package that cannot be built stops it too", c == 1 and "could not be built" in t and not zipped.exists(), (c, t))
program(new, "2.0"); c, t = run()
report("3 all tests pass: the package is there, nothing is installed", c == 0 and zipped.is_file() and up() == "" and '"1.0"' in (live / "savemanager.py").read_text(), (c, t))
stamp = zipped.stat().st_mtime_ns; c, t = run()
report("4 a package that is there already is not replaced", c == 1 and "already" in t and zipped.stat().st_mtime_ns == stamp, (c, t))
(live / "mode.txt").write_text("cancel"); c, t = run("--again", "--install", str(live))
report("5 Upgrade cancelled: noticed, because the files are not the tested ones", c == 1 and "not the tested ones" in t, (c, t))
(live / "mode.txt").write_text("fail"); c, t = run("--again", "--install", str(live)); report("6 Upgrade with an error: stopped", c == 1 and "rollback" in t, (c, t))
(live / "mode.txt").unlink(); (live / "spoiled").write_text("x"); c, t = run("--again", "--install", str(live))
report("7 a test that fails on the installed files only: the end says so", c == 1 and "installed files did not all pass" in t, (c, t))
(live / "spoiled").unlink(); program(live, "1.0"); c, t = run("--again", "--install", str(live))
report("8 everything well: installed, compared and tested again", c == 0 and '"2.0"' in (live / "savemanager.py").read_text() and "Installed and tested." in t, (c, t))
(new / "savemanager.py").write_text((PROGRAM % "2.0").replace('"CHANGES.txt"]', '"CHANGES.txt", "Games.json"]')); (new / "Games.json").write_text("{}")
c, t = run("--again"); report("9 a program list that names Games.json: nothing is built", c == 1 and "your own data" in t, (c, t))
print("\n".join(res))
