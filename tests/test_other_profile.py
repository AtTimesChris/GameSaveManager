"""15.9.11 checks (TODO 60): a Switch emulator that saves into another user profile. What and why (made-up folders): after a reinstall the emulator makes a new
profile folder beside the old one; the old one was backed up for ever and nobody noticed that the new saves were in no backup.
1     Nothing is said when all is well, also with the other folders that lie there: all zeros, one without games, one with only old saves, a name that is none.
2     A profile with newer game saves is named, with how many games; saves older than the ones that are backed up do not count as new.
3     Also when the folder in Games.json has no saves at all, or is gone.
4     A profile that another entry uses is no stranger, and one that two entries lie beside is named once.
5     The health check says it with what to do; nothing is changed.
6     The watcher: said when the emulator closes and none of its saves changed, only for that emulator; gone from the list when it was put right."""
import argparse, contextlib, io, json, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work).resolve(); nas = w / "nas"; nas.mkdir(); res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:500]}")
def check(name, test):
    try: report(name, *test())
    except Exception as error: report(name, False, f"{type(error).__name__}: {error}")
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep; os.environ.setdefault("APPDATA", str(w)); fwd = lambda p: str(p).replace("\\", "/")
P = "Windows"; d = w / "PC"; shutil.copytree(progdir, d); A, B, C, SHIFT = "A" * 32, "B" * 32, "C" * 32, "D" * 16 + "0" * 16; T1, T2 = "0100000000000A00", "0400000000000B00"
eden, citron = w / "eden" / "save" / ("0" * 16), w / "citron" / "save" / ("0" * 16)
def put(folder, title, age): f = folder / title / "slot"; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(str(age)); os.utime(f, (time.time() - age * 86400,) * 2)
book = d / "Games.json"
def config(edens=A, citrons=C): book.write_text(json.dumps({"Settings": {"SharedConfig": False, "DeviceName": "PC", "KeepInStep": False, "PcWatch": True, "BackupRoots": {P: fwd(nas)}}, "Games": [
    {"Name": "zEmu_Eden", "SwitchSource": fwd(eden / edens), "Process": "eden.exe"}, {"Name": "zEmu_Citron", "SwitchSource": fwd(citron / citrons), "Process": "citron"}]}))
config(); put(eden / A, T1, 5); put(citron / C, T1, 5); put(eden / ("0" * 32), T1, 0); (eden / SHIFT).mkdir(); put(eden / B, T1, 30); (eden / "readme").mkdir()
sm = load(d, "tprof"); quiet(sm); sys.path.insert(0, str(d)); sys.modules["savemanager"] = sm; import healthcheck as h, pcwatch, switchunify as su
found = lambda **k: su.other_profiles(sm, sm.load_config(), P, **k)
def hush(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out): f(*a, **k)
    return " ".join(out.getvalue().split())
check("1 all is well: nothing is said", lambda: (found() == [], found()))
def two(): put(eden / B, T2, 1); got = found(); return len(got) == 1 and got[0]["entry"] == "zEmu_Eden" and got[0]["other"] == eden / B and got[0]["games"] == [T2], got
check("2 a profile with newer game saves is named", two)
def three(): config(edens="E" * 32); got = found(); config(); return [f["other"].name for f in got] == [A, B], got
check("3 also when the folder in Games.json is not there", three)
def four():
    data = json.loads(book.read_text()); data["Games"].append({"Name": "zEmu_Suyu", "SwitchSource": fwd(eden / A), "Process": "suyu"}); book.write_text(json.dumps(data)); once = found()
    data["Games"][-1]["SwitchSource"] = fwd(eden / B); book.write_text(json.dumps(data)); known = found(); config(); return len(once) == 1 and known == [], (once, known)
check("4 one that another entry uses is no stranger, and nothing is named twice", four)
def five():
    before = book.read_bytes(); text = hush(h.check_switch, sm, sm.expand_games(sm.load_config(), P), P); return "zEmu_Eden: the emulator saves into another user profile now (1 game(s)" in text and "Change SwitchSource" in text and book.read_bytes() == before, text
check("5 the health check says it, and what to do", five)
def six():
    now, names, said = [time.time()], set(), []; x = pcwatch.Watcher(sm, running=lambda: (set(names), {1}), clock=lambda: now[0], command=lambda *a: 0, notice=lambda *a: said.append(a[-1])); x.next_fetch = 10 ** 12
    def go(seconds):
        for _ in range(int(seconds / 5)): now[0] += 5; hush(x.look)
    names.add("citron"); go(20); names.clear(); go(60); other = list(said); names.add("eden"); go(20); f = eden / B / T2 / "slot"; f.write_text("played"); os.utime(f, (now[0],) * 2); names.clear(); go(60)
    kept = "profile zEmu_Eden" in x.troubles; config(edens=B); x.sm = sm; hush(x.check_some, now[0]); return other == [] and any("another user profile" in t for t in said) and kept and "profile zEmu_Eden" not in x.troubles, (other, said, kept, list(x.troubles))
check("6 the watcher says it when that emulator closes, and forgets it when it was put right", six)
print("\n".join(res))
