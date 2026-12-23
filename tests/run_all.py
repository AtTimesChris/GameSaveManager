"""
Runs every test_*.py here against a temporary copy of the program (never the program folder itself).
    python -B -I tests/run_all.py [program folder]      (default: the folder above this one)
Each test gets a fresh copy of the program files only (no Games.json, State, Logs or Backups) and its own work
folder in a temporary directory. Prints one line per test file and ends with code 1 if any check failed.
"""
import os, re, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
SLOW = ("test_safe_upgrade", "test_deck_more", "test_deck_first", "test_safe_upgrade_cuts", "test_safe_upgrade_back", "test_1590", "test_1510_more", "test_1594", "test_1591", "test_1581", "test_1481", "test_fixes", "test_1488")      # first, so that they do not run alone at the end
PROGRAM = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE.parent
NOT_IN_GIT = ("V14-GUIDE.txt", "NasMount.sh", "NasAutoMount.sh")      # local only: not on GitHub and not in a worktree

def program_files():
    """The program's own list (15.9.34): a new program file is never forgotten here."""
    text = (PROGRAM / "savemanager.py").read_text(encoding="utf-8")
    return [n for n in re.findall(r'"([^"]+)"', re.search(r"^PROGRAM_FILES\s*=\s*\[(.*?)\]", text, re.S | re.M).group(1)) if n not in NOT_IN_GIT]

def main():
    # A list of nothing, not "": Windows drops an empty variable when it starts a program, so the tests never got it (15.4.0)
    os.environ["GSM_SWITCH_GAMES"] = os.pathsep                     # 15.3.0: the tests never read the real ROM folders
    os.environ["GSM_GAME_LISTS"] = os.pathsep                       # 15.4.0: nor the emulators' own game lists
    files = program_files()
    missing = [name for name in files if not (PROGRAM / name).is_file()]

    if missing:                                             # 15.9.34: it was passed over, and most tests do not notice
        print(f"FAIL     program files missing in {PROGRAM}: {', '.join(missing)}\n\n0 passed, {len(missing)} failed")
        return 1

    temp = Path(tempfile.mkdtemp(prefix="gsm-tests-")).resolve()      # GitHub's Windows gives a short name (RUNNER~1)
    master = temp / "program"
    master.mkdir()

    for name in files:
        shutil.copy2(PROGRAM / name, master / name)

    for name in ("V14-GUIDE.txt", "examples/V14-GUIDE - Example.txt"):
        if (PROGRAM / name).is_file():
            shutil.copy2(PROGRAM / name, master / "V14-GUIDE.txt")
            break

    total_pass = total_fail = 0
    bad_files = []

    def run_one(test):                                      # 15.5.0: four at a time; each has its own copy and work folder
        begin = time.monotonic()
        copy = temp / f"p_{test.stem}"
        shutil.copytree(master, copy)
        try:
            run = subprocess.run([sys.executable, "-B", "-I", str(test), str(copy), str(temp / f"w_{test.stem}")],
                                 capture_output=True, text=True, timeout=600, stdin=subprocess.DEVNULL)
            out = run.stdout + run.stderr
            run_code = run.returncode
        except subprocess.TimeoutExpired:
            out = "Traceback: timed out"
            run_code = 1
        return test, out, run_code, time.monotonic() - begin

    pool = ThreadPoolExecutor(max(1, int(os.environ.get("GSM_TEST_JOBS") or 4)))      # 15.9.3: GSM_TEST_JOBS=8 on a PC with many cores

    for test, out, run_code, seconds in pool.map(run_one, sorted(HERE.glob("test_*.py"), key=lambda p: (p.stem not in SLOW, p.name))):
        passed = len(re.findall(r"^PASS", out, re.M))
        failed = len(re.findall(r"^FAIL", out, re.M))
        crashed = "Traceback" in out or run_code != 0           # 14.8.3: a syntax error prints no Traceback
        total_pass += passed
        total_fail += failed + int(crashed)
        state = "CRASHED" if crashed else ("FAIL" if failed else "ok")
        print(f"{state:<8} {test.name:<26} pass {passed:>3}  fail {failed:>2}  {seconds:>5.1f} s")

        if failed or crashed:
            bad_files.append(test.name)
            for line in out.splitlines():
                if line.startswith("FAIL") or "Error" in line:
                    print(f"           {line[:200 if sys.stdout.isatty() else 900]}")

    print(f"\n{total_pass} passed, {total_fail} failed" + (f" ({', '.join(bad_files)})" if bad_files else ""))
    shutil.rmtree(temp, ignore_errors=True)
    return 1 if total_fail else 0

if __name__ == "__main__":
    sys.exit(main())
