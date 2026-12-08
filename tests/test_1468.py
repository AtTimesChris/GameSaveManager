"""14.6.8 checks: hash remembered but refreshed when a file changes; copies retried after a short drop."""
import os, shutil, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from common import load, quiet, fresh, write
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
sm = load(progdir, "t1468"); quiet(sm); fresh(work)
res = []
def report(name, ok, detail): res.append(f"{'PASS' if ok else 'FAIL'} {name}: {detail}")
f = Path(work) / "a.sav"; f.write_text("one")
h1 = sm.file_hash(f); reads = {"n": 0}
real_open = open
import builtins
def counting_open(path, mode="r", *a, **k):
    if str(path) == str(f) and "b" in mode: reads["n"] += 1
    return real_open(path, mode, *a, **k)
builtins.open = counting_open
h2 = sm.file_hash(f)
time.sleep(0.01); f.write_text("two")      # same size, new content and time
h3 = sm.file_hash(f)
builtins.open = real_open
report("unchanged file not read again; changed file re-hashed", h1 == h2 and h3 != h1 and reads["n"] == 1, f"reads={reads['n']}")
# copy retry
src = Path(work) / "s.dat"; src.write_text("data"); dst = Path(work) / "out" / "s.dat"
real = shutil.copy2; n = {"c": 0}
def flaky(a, b, **k):
    n["c"] += 1
    if n["c"] == 1: raise OSError("share dropped")
    return real(a, b, **k)
sm.shutil.copy2 = flaky
sm.copy_atomic(src, dst)
sm.shutil.copy2 = real
report("copy retried after one failure", dst.read_text() == "data" and n["c"] == 2, f"attempts={n['c']}")
print("\n".join(res))
