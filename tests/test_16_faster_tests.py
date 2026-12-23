"""16.0 checks: the test suite itself, made faster without losing a check (tests/run_all.py and tests/common.py).
What and why (a made-up suite and a made-up program folder in a temporary folder; nothing real is touched): a faster suite is only worth something when it still says "failed" when something is wrong.
1     run_all.py --only one,two runs the files whose name holds one of the words, and nothing else; the program folder can still be named before it.
2     A word that fits no file ends with code 1 and names the word, also beside a word that does fit: never "0 failed".
3     A check that fails in a chosen file still gives code 1.
4     The whole suite says which files took longest and how long it took in all; the last line stays "N passed, M failed", which tools/release.py reads.
5     Every name in the list of slow files is a test that exists, once, and the suite starts them in that order.
6     next_second: the clock shows another whole second afterwards (versions are named by it), and it waits no longer than needed.
7     The tests write without forcing the disk (os.fsync); with GSM_TEST_FSYNC=1 the real one is used, as test_1520_safety.py does."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deck_lab import *
import importlib.util, re
import common
HERE = Path(__file__).resolve().parent; t, p = w / "suite" / "tests", w / "suite" / "prog"
t.mkdir(parents=True); shutil.copytree(progdir, p); shutil.copy2(HERE / "run_all.py", t)
for name, text in (("alpha", "PASS 1"), ("beta_one", "PASS 1\\nPASS 2"), ("gamma", "FAIL 1 broken")): (t / f"test_{name}.py").write_text(f'print("{text}")\n')
def suite(*words):
    r = subprocess.run([sys.executable, "-B", "-I", str(t / "run_all.py"), *map(str, words)], capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
    return r.returncode, r.stdout + r.stderr, re.findall(r"^\w+ +(test_\w+\.py) ", r.stdout, re.M)
last = lambda text: text.strip().splitlines()[-1]
def t1():
    a, b, c = suite("--only", "alpha,beta", p), suite(p, "--only", "beta"), suite("--only", "alpha", p)
    return a[0] == b[0] == c[0] == 0 and a[2] == ["test_alpha.py", "test_beta_one.py"] and b[2] == ["test_beta_one.py"] and c[2] == ["test_alpha.py"] and last(a[1]) == "3 passed, 0 failed", (a, b, c)
def t2():
    runs = [suite(p, "--only", words) for words in ("nothing", "alpha,nothing", ",")]
    return all(r[0] == 1 and not r[2] and " 0 failed" not in r[1] and "no test file" in r[1] for r in runs) and all("nothing" in r[1] for r in runs[:2]), runs
def t3(): r = suite(p, "--only", "gamma"); return r[0] == 1 and "FAIL 1 broken" in r[1] and last(r[1]).startswith("0 passed, 1 failed"), r
def t4():
    r = suite(p); return r[0] == 1 and len(r[2]) == 3 and re.search(r"^Slowest: test_\w+ \d+\.\d s, .*", r[1], re.M) and re.search(r"^All together: \d+\.\d s", r[1], re.M) and last(r[1]) == "3 passed, 1 failed (test_gamma.py)", r
def t5():
    spec = importlib.util.spec_from_file_location("gsm_run_all", HERE / "run_all.py"); real, sys.argv = sys.argv, ["run_all.py"]
    try: m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    finally: sys.argv = real
    files = [f.stem for f in m.test_files()]; gone = [n for n in m.SLOW if n not in files]
    return not gone and len(set(m.SLOW)) == len(m.SLOW) and files[:len(m.SLOW)] == list(m.SLOW) and sorted(files) == sorted(f.stem for f in HERE.glob("test_*.py")), (gone, files[:20])
def t6():
    """On a made-up clock, whose sleep wakes up a little early now and then."""
    class Clock:
        def __init__(self, now): self.now, self.naps = now, 0
        def time(self): return self.now
        def sleep(self, s): self.naps += 1; self.now += s * 0.7 if self.naps == 1 else s
    seen, real = [], common.time
    for n, now in ((1, 1000.0), (1, 1000.05), (1, 1000.5), (1, 1000.999), (2, 1000.5)):
        common.time = Clock(now)
        try: common.next_second(n); seen.append((n, now, common.time.now))
        finally: common.time = real
    return all(int(now) + n <= after < int(now) + n + 0.05 for n, now, after in seen), seen
def t7():
    ask = "import sys, os; real = os.fsync; sys.path.insert(0, sys.argv[1]); import common; print(os.fsync is real)"
    def real(**more): return subprocess.run([sys.executable, "-B", "-I", "-c", ask, str(HERE)], capture_output=True, text=True, timeout=60, env={**{k: v for k, v in os.environ.items() if k != "GSM_TEST_FSYNC"}, **more}).stdout.strip()
    a, b = real(), real(GSM_TEST_FSYNC="1"); return (a, b) == ("False", "True"), (a, b)
check("1 --only runs the chosen files", t1)
check("2 a word that fits no file is an error", t2)
check("3 a failure in a chosen file is a failure", t3)
check("4 the slowest files and the whole time, and the last line as before", t4)
check("5 the list of slow files is right, and they start first", t5)
check("6 next_second gives another second and waits no longer", t6)
check("7 no forced writes in the tests, unless asked for", t7)
print("\n".join(res))
