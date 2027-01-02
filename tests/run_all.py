"""
Runs every test_*.py here against a temporary copy of the program (never the program folder itself).
    python -B -I tests/run_all.py [program folder]      (default: the folder above this one)
    --only watcher,upgrade      only the test files whose name holds one of these words, for work on one thing (16.0). Before a release: always the whole suite
Each test gets a fresh copy of the program files only (no Games.json, State, Logs or Backups) and its own work
folder in a temporary directory. Prints only the files with a failure and one line with the totals (2027-01-02); everything else, with the whole text of every
test, one line per test file and the slowest files (for SLOW), goes to tests/last_run.txt (or --log FILE). Ends with code 1 if any check failed.
"""
import argparse, os, re, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
# 16.0: the longest first, in the order of the times that a run prints at its end, so that none of them runs on alone when the others are done
SLOW = ("test_16_self_update_cuts", "test_16_linked_cuts", "test_safe_upgrade", "test_1510_more", "test_16_self_update_real", "test_16_linked_more",
        "test_16_smaller", "test_16_choose", "test_16_linked_found", "test_16_8_verdict", "test_16_9_sender", "test_deck_first", "test_16_newdevice", "test_1594", "test_16_self_update",
        "test_16_bell", "test_16_linked", "test_1590", "test_16_linking_chain", "test_other_problems", "test_16_timeline", "test_16_panel_facts",
        "test_16_solve", "test_1481", "test_deck_fetch", "test_safe_upgrade_cuts", "test_safe_upgrade_back", "test_changed_layout",
        "test_locked_files", "test_16_old_screens", "test_new_place", "test_16_playtime", "test_1591", "test_16_newgames", "test_16_linking",
        "test_16_joined", "test_16_events", "test_16_proof", "test_fixes", "test_same_moment", "test_1581", "test_deck_more", "test_1592",
        "test_fewer_questions", "test_16_no_memory", "test_1595", "test_linked_copies", "test_1570", "test_1593", "test_put_away", "test_1520",
        "test_half_way", "test_16_known_here", "test_share_moment", "test_deck_upgrade", "test_verify_some", "test_nas_gone", "test_16_panel",
        "test_1593b")
options = argparse.ArgumentParser(description="Runs the tests on a temporary copy of the program.")
options.add_argument("program", nargs="?", help="the program folder (default: the folder above this one)")
options.add_argument("--only", metavar="WORD,WORD", help="only the test files whose name holds one of these words")
options.add_argument("--log", metavar="FILE", default=HERE / "last_run.txt", help="where the full text goes (default: last_run.txt beside this file)")
options = options.parse_args()
PROGRAM = Path(options.program).resolve() if options.program else HERE.parent
NOT_IN_GIT = ("V14-GUIDE.txt", "NasMount.sh", "NasAutoMount.sh")      # local only: not on GitHub and not in a worktree

def program_files():
    """The program's own list (15.9.34): a new program file is never forgotten here."""
    text = (PROGRAM / "savemanager.py").read_text(encoding="utf-8")
    return [n for n in re.findall(r'"([^"]+)"', re.search(r"^PROGRAM_FILES\s*=\s*\[(.*?)\]", text, re.S | re.M).group(1)) if n not in NOT_IN_GIT]

def test_files():
    """Every test file, the slow ones first and in the order of SLOW: a long one that starts late runs on alone at the end."""
    return sorted(HERE.glob("test_*.py"), key=lambda p: (SLOW.index(p.stem) if p.stem in SLOW else len(SLOW), p.name))

def main():
    began = time.monotonic()
    tests = every = test_files()

    if options.only is not None:                            # 16.0
        words = [word.strip() for word in options.only.split(",") if word.strip()]
        unknown = [word for word in words if not any(word in p.stem for p in every)]

        if unknown or not words:                            # a typing mistake must not look like tests that passed
            print(f"FAIL     --only: no test file has this in its name: {', '.join(unknown) or '(no word given)'}")
            return 1

        tests = [p for p in every if any(word in p.stem for word in words)]

    # A list of nothing, not "": Windows drops an empty variable when it starts a program, so the tests never got it (15.4.0)
    os.environ["GSM_SWITCH_GAMES"] = os.pathsep                     # 15.3.0: the tests never read the real ROM folders
    os.environ["GSM_GAME_LISTS"] = os.pathsep                       # 15.4.0: nor the emulators' own game lists
    os.environ["GSM_NEW_GAMES"] = "0"                               # 16.0: nor Steam's real library (newgames.due; test_16_newgames.py switches it on for its own)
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
    bad_files, times, lines, texts = [], [], [], []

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

    for test, out, run_code, seconds in pool.map(run_one, tests):
        times.append((seconds, test.stem))
        passed = len(re.findall(r"^PASS", out, re.M))
        failed = len(re.findall(r"^FAIL", out, re.M))
        crashed = "Traceback" in out or run_code != 0           # 14.8.3: a syntax error prints no Traceback
        total_pass += passed
        total_fail += failed + int(crashed)
        state = "CRASHED" if crashed else ("FAIL" if failed else "ok")
        lines.append(f"{state:<8} {test.name:<26} pass {passed:>3}  fail {failed:>2}  {seconds:>5.1f} s")
        texts.append(f"\n===== {test.name}\n{out.rstrip()}")

        if failed or crashed:
            bad_files.append(test.name)
            print(lines[-1])
            told = [line for line in out.splitlines() if line.startswith("FAIL") or "Error" in line] or out.splitlines()[-3:]      # a crash without a name: its last lines
            print("\n".join(f"           {line[:200 if sys.stdout.isatty() else 600]}" for line in told[:12]) + (f"\n           ... and {len(told) - 12} more lines" if len(told) > 12 else ""))

    shutil.rmtree(temp, ignore_errors=True)                 # before the time is told: it takes some seconds of it
    lines.append("\nSlowest: " + ", ".join(f"{name} {seconds:.1f} s" for seconds, name in sorted(times, reverse=True)[:5]))
    total = f"{total_pass} passed, {total_fail} failed" + (f" ({', '.join(bad_files)})" if bad_files else "") + f"; {len(tests)} of {len(every)} test files, {time.monotonic() - began:.1f} s"

    try:
        Path(options.log).write_text("\n".join(lines + [total] + texts) + "\n", encoding="utf-8")
        total += f"; full text: {options.log}"
    except OSError as error:
        total += f"; the full text could not be written ({error})"

    print(total)                                            # tools/release.py reads its first words
    return 1 if total_fail else 0

if __name__ == "__main__":
    sys.exit(main())
