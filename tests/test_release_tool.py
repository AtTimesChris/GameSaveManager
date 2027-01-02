"""tools/release.py on a made-up program of a few lines: a failing test stops it before a package exists, a good one is built, an
existing package is not replaced, --install upgrades and compares every file, and each thing that goes wrong there stops it.
16.0: the suite runs once for a release, on the files out of the package (the user's yes, 2026-12-23). That is only right when what is installed is, byte for byte, what was tested: one
other byte in any file stops it (10 in the package, 11 while the tests ran, 12 after the installation, also in a .bat or .sh, which were passed over). Your NAS address in the two NAS scripts and other line endings are no difference (13).
2027-01-02: one line for each step (14): a good run stays under eight lines, a warning of Upgrade is always shown, and its other lines are in last_release.txt.
--again-installed brings the second run back (7, 8: these two asked for it before without a word)."""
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
PROGRAM_FILES = ["savemanager.py", "helper.py", "CHANGES.txt", "Start.bat", "NasMount.sh"]
REQUIRED_FILES = ["savemanager.py"]
import os, shutil, sys, tempfile, zipfile
if sys.argv[1:2] == ["upgrade"]: print("Changes: helper.py\\nWARNING: a made-up one")
if sys.argv[1:2] == ["upgrade"]:
    mode = open("mode.txt").read() if os.path.exists("mode.txt") else ""
    open("upgraded.txt", "a").write("x")
    if mode == "fail": sys.exit(1)
    if mode != "cancel":
        with zipfile.ZipFile(sys.argv[2]) as z:
            for n in z.namelist():
                n2 = os.path.basename(n); data = z.read(n)
                if n2 == mode: data = data.replace(b"o", b"0", 1)
                if n2.endswith(".sh"): data = data.replace(b"0.0.0.0", b"1.2.3.4")
                if n2.endswith(".bat"): data = data.replace(b"\\n", b"\\r\\n")
                open(n2, "wb").write(data)
'''
def program(folder, version, helper="GOOD = True\n"):
    (folder / "savemanager.py").write_text(PROGRAM % version); (folder / "helper.py").write_text(helper); (folder / "CHANGES.txt").write_text(f"{version}\n  NEW\n")
    (folder / "Start.bat").write_text(f"echo {version}\n", newline="\n"); (folder / "NasMount.sh").write_text(f'NAS_IP="0.0.0.0"\necho {version}\n', newline="\n")
# the made-up suite: fails when helper.py says so; counts its runs, and can fail only on the installed files
(new / "tests" / "run_all.py").write_text('import sys, pathlib\np = pathlib.Path(sys.argv[1])\nwith open(pathlib.Path(__file__).with_name("runs.txt"), "a") as f: f.write("x")\nq = pathlib.Path(__file__).with_name("spoil.txt")\nif q.exists(): (p / q.read_text()).write_text("GOOD = 1")\nbad = "BAD" in (p / "helper.py").read_text() or (p / "spoiled").exists()\n'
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
(live / "mode.txt").unlink(); (live / "spoiled").write_text("x"); c, t = run("--again", "--again-installed", "--install", str(live))
report("7 a test that fails on the installed files only: the end says so", c == 1 and "installed files did not all pass" in t, (c, t))
runs = new / "tests" / "runs.txt"; tested = lambda: len(runs.read_text()); (live / "spoiled").unlink(); program(live, "1.0"); runs.unlink(); c, t = run("--again", "--install", str(live)); one = tested(), "all 5 compared" in t
program(live, "1.0"); runs.unlink(); c2, t2 = run("--again", "--again-installed", "--install", str(live))
report("8 everything well: installed and compared after one run of the tests, with --again-installed two", c == c2 == 0 and '"2.0"' in (live / "savemanager.py").read_text() and "Installed and tested." in t and "Installed and tested." in t2 and one == (1, True) and tested() == 2, (c, t, one, c2, t2, tested()))
builder = root / "tools" / "build_package.py"; right = builder.read_text(encoding="utf-8")
builder.write_text(right.replace("            archive.write(pick(name), f\"{folder}/{name}\")", "            archive.writestr(f\"{folder}/{name}\", pick(name).read_bytes().replace(b'GOOD', b'G00D'))"), encoding="utf-8"); runs.unlink(); zipped.unlink(); c, t = run("--install", str(live))
report("10 one byte in the package is not the one it was made of: stopped before the tests", c == 1 and "not the ones it was made of: helper.py" in t and not zipped.exists() and not runs.exists(), (c, t)); builder.write_text(right, encoding="utf-8")
(new / "tests" / "spoil.txt").write_text("helper.py"); before = up(); c, t = run("--again", "--install", str(live)); report("11 the tested files changed while the tests ran: stopped, no package, nothing is installed", c == 1 and "not the tested ones any more: helper.py" in t and up() == before and not zipped.exists(), (c, t)); (new / "tests" / "spoil.txt").unlink()
out = {}
for name in ("helper.py", "Start.bat", "NasMount.sh", "CHANGES.txt"): (new / "CHANGES.txt").write_text("2.0\n  one more\n"); (live / "mode.txt").write_text(name); c, t = run("--again", "--install", str(live)); out[name] = c, f"Upgrade cancelled?): {name}." in t
report("12 one byte in any installed file is another: stopped", out.pop("helper.py") == (0, False) and all(v == (1, True) for v in out.values()), out); (live / "mode.txt").unlink()
c, t = run("--again", "--install", str(live)); full = (root / "last_release.txt").read_text(encoding="utf-8"); report("14 the output is short, a warning is shown, the rest is in the file", len(t.splitlines()) < 8 and "WARNING: a made-up one" in t and "Changes: helper.py" not in t and "Changes: helper.py" in full and "test_a.py" in full and "Built " in full, (t, full))
report("13 your NAS address and other line endings are no difference", c == 0 and b"1.2.3.4" in (live / "NasMount.sh").read_bytes() and b"\r\n" in (live / "Start.bat").read_bytes(), (c, t))
(new / "savemanager.py").write_text((PROGRAM % "2.0").replace('"NasMount.sh"]', '"NasMount.sh", "Games.json"]')); (new / "Games.json").write_text("{}")
c, t = run("--again"); report("9 a program list that names Games.json: nothing is built", c == 1 and "your own data" in t, (c, t))
print("\n".join(res))
