"""15.9.31 checks (TODO 87): the list of versions says what is new in each. What and why (made-up saves in a temporary folder): "my slot 2 from Tuesday" could only be found by
comparing versions two by two.
1     Under each version stands what is new against the one before it: changed, new and gone files; the oldest one says so; the same content under a new date is "the same files".
2     Where the save can be read (The Minish Cap, made up), the slot that changed is named with what it held before.
3     Many changed files are shortened, every line fits into gaming mode's 83 columns, and the numbers for "compare" are as before.
4     Nothing is changed by looking; versions that answer too slowly hold the list up for no more than the time allowed, and it says so.
5     A version without files, and a save that its reader cannot read, do not stop the list."""
import argparse, contextlib, io, json, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work).resolve(); res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:900]}")
def check(name, test):
    try: report(name, *test())
    except Exception as error: report(name, False, f"{type(error).__name__}: {error}")
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep
fwd = lambda p: str(p).replace("\\", "/"); MINISH = "The Legend of Zelda: The Minish Cap"; NAMES = ["Plain", MINISH, "Many", "Odd"]
d = w / "PC"; d.mkdir(); [shutil.copy2(f, d) for f in Path(progdir).iterdir() if f.is_file() and f.name != "Games.json"]; (w / "nas").mkdir()
(d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False, "DeviceName": "PC", "BackupRoots": {"Windows": fwd(w / "nas")}}, "Games": [{"Name": n, "Source": fwd(w / "save" / n[:5])} for n in NAMES]}))
sm = load(d, "tversions"); quiet(sm); conf = sm.load_config(); game = lambda n: next(g for g in conf["Games"] if g["Name"] == n)
def version(n, day, files):
    folder = sm.game_dir(w / "nas", n) / "Versions" / f"2026-12-{day:02}__10-00-00__PC"; folder.mkdir(parents=True)
    for name, data in files.items(): p = folder / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data if isinstance(data, bytes) else data.encode()); os.utime(p, (1700000000 + day * 100,) * 2)
def versions(n):
    out = io.StringIO()
    with contextlib.redirect_stdout(out): code = sm.cmd_versions(argparse.Namespace(game=n), conf, "Windows")
    return out.getvalue().splitlines()
def below(n): lines = [l for l in versions(n) if not l.strip().startswith("how far:")]; return [" ".join(lines[i + 1].split()) for i, l in enumerate(lines) if l.strip()[:1].isdigit() and "2026-12-" in l]
def minish(*hearts):
    data = bytearray(8192); data[0x20:0x28] = b"AGBZELDA"
    for at, h in zip((0x80, 0x580, 0xa80), hearts): data[at + 0xab] = h * 8
    return bytes(data)
version("Plain", 1, {"a.sav": "1", "b.sav": "1", "old.sav": "1"}); version("Plain", 2, {"a.sav": "2", "b.sav": "1", "sub/c.sav": "1"}); version("Plain", 3, {"a.sav": "2", "b.sav": "1", "sub/c.sav": "1"})
version(MINISH, 1, {"zelda.sav": minish(3, 4)}); version(MINISH, 2, {"zelda.sav": minish(3, 6)}); version(MINISH, 3, {"zelda.sav": minish(3, 6, 3)})
version("Many", 1, {f"{'long' * 15}{k}.sav": "1" for k in range(9)}); version("Many", 2, {f"{'long' * 15}{k}.sav": "2" for k in range(9)})
version("Odd", 1, {"a.sav": "1"}); version("Odd", 2, {}); version("Odd", 3, {"a.sav": "3"})
content = lambda: {str(p): (p.read_bytes(), p.stat().st_mtime) for p in sorted((w / "nas").rglob("*")) if p.is_file()}
def t1(): a = below("Plain"); return a == ["the same files as the one before", "changed a.sav; new sub/c.sav; gone old.sav", "the oldest one kept"], a
check("1 files that changed, came and went", t1)
def t2(): a = below(MINISH); return len(a) == 3 and a[0].startswith("slot 3: ") and "(was empty)" in a[0] and a[1].startswith("slot 2: ") and "6" in a[1].split("(was")[0] and "4" in a[1].split("(was")[1] and "slot 1" not in "".join(a), a
check("2 the slot is named", t2)
def t3(): lines = versions("Many"); return any("6 more" in l for l in lines) and all(len(l) <= 83 for l in lines if "Compare two" not in l) and [l.split()[0] for l in lines if "file(s)" in l] == ["1", "2"], lines
check("3 many files, narrow lines", t3)
def t4():
    before = content(); versions("Plain"); same = before == content(); real, sm.CHANGES_SECONDS = sm.what_changed, 0.5      # 16.0: the files are listed once, before (collect_versions)
    sm.what_changed = lambda *a: (time.sleep(1.5), real(*a))[1]; began = time.perf_counter()
    try: a = below("Plain")
    finally: sm.what_changed = real
    took = time.perf_counter() - began; return same and took < 1.4 and a[-1] == "the oldest one kept" and all("in time" in x for x in a[:-1]), (same, round(took, 2), a)
check("4 only looks, and never waits long", t4)
def t5(): a = below("Odd"); sm.CHANGES_SECONDS = 6; b = below("Odd"); return b == ["new a.sav", "gone a.sav", "the oldest one kept"], b
check("5 a version without files", t5)
print("\n".join(res)); sys.stdout.flush()
