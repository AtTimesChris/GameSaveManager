"""15.9.7 checks (TODO 213): fewer questions to the NAS. What and why (made-up games and NAS in a temporary folder):
1     Sync all with nothing to do asked the NAS 13 questions for each game and one more for each version it keeps: 11,163 for 300 games with 8 versions. Now two or
      three for each game, and the answers must stay the same. So everything that a skipped question could have noticed is made to happen:
2     a new version here, 3 a version that could not be copied the last time, 4 a backup that waits, 5 "keep this device's save", 6 a game folder that is gone from the
      NAS (also of a game that is no longer in Games.json), 7 a newer save of the other device, 8 an upload that stopped halfway, 9 a local backup that stopped halfway,
10    more versions than are kept: still trimmed.
11    list_files gives what it gave before (compared with a plain walk): folders in folders, our own temporary files and the emulators' records left out, Include and
      Exclude, one single file, a folder that is not there.
12    An error in the middle of a listing is an error, never a shorter list.
13    (15.9.8) A NAS with groups (Emu/Switch ...): finding a game's folder asked the NAS each time; now once a minute for all. A game that still lies in the root,
      because it was not moved into its group yet, must still be found there.
14    (15.9.8) The preview and Status look at several backups at a time and skip what is known to be in step: they must name the same waiting games.
15    (15.9.9) The logs go to the NAS at the end of every command: two questions for each of 200 files, 20 seconds each time. Now one listing. A log that
      changed, a new one and one that is gone from the NAS are sent; old ones and all others are left alone."""
import argparse, contextlib, io, json, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work).resolve(); nas, local = w / "nas", w / "local"; nas.mkdir(); local.mkdir(); res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:500]}")
def check(name, test):
    try: report(name, *test())
    except Exception as error: report(name, False, f"{type(error).__name__}: {error}")
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep
fwd = lambda p: str(p).replace("\\", "/"); NAMES = [f"Game {n:02}" for n in range(30)]; P = "Windows"
d = w / "PC"; shutil.copytree(progdir, d); book = d / "Games.json"
book.write_text(json.dumps({"Settings": {"SharedConfig": False, "DeviceName": "PC", "KeepInStep": False, "BackupRoots": {P: fwd(nas)}, "FallbackRoots": {P: fwd(local)}}, "Games": [{"Name": n, "Source": fwd(w / "s" / n)} for n in NAMES]}))
sm = load(d, "tfew"); quiet(sm); sm.make_windows_shortcut = lambda *a: None; tick = [0]
def stamp(author=None): tick[0] += 1; return time.strftime("%Y-%m-%d__%H-%M-%S", time.localtime(time.time() - 9000 + tick[0])) + "__" + (author or "x")
sm.make_stamp = stamp
def hush(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()): return f(*a, **k)
conf = lambda: sm.load_config(); G = lambda n: next(g for g in conf()["Games"] if g["Name"] == n); clock = [time.time() - 90000]
def play(n, text): clock[0] += 100; [((w / "s" / n / f).parent.mkdir(parents=True, exist_ok=True), (w / "s" / n / f).write_text(f"{text} {f}"), os.utime(w / "s" / n / f, (clock[0],) * 2)) for f in ("a.sav", "sub/b.sav")]
rd = lambda p: {q.relative_to(p).as_posix(): q.read_text() for q in sorted(p.rglob("*")) if q.is_file()} if p.exists() else {}
to_local = lambda n: hush(sm.backup_game, G(n), conf()["Settings"], P, local, "PC", False, True)
after = lambda n: hush(sm.post_game_backup, G(n), conf()["Settings"], P, "PC")
def syncall(): hush(sm.cmd_syncall, argparse.Namespace(yes=True, only="", skip="", preview=False), conf(), P); quiet(sm)
same = lambda n: rd(nas / n / "Current") == rd(w / "s" / n) != {}
versions = lambda root, n: sorted(p.name for p in (root / n / "Versions").iterdir()) if (root / n / "Versions").is_dir() else []
for n in NAMES:
    for day in "123": play(n, day); after(n)
syncall()
def one():
    asked, kept = [0], {n: getattr(os, n) for n in ("stat", "lstat", "scandir", "listdir", "mkdir")}; opened, root = io.open, os.path.normcase(str(nas))
    def counted(f): return lambda p=".", *a, **k: (asked.__setitem__(0, asked[0] + (isinstance(p, (str, os.PathLike)) and os.path.normcase(os.path.abspath(os.fspath(p))).startswith(root))), f(p, *a, **k))[1]
    import builtins
    for n, f in kept.items(): setattr(os, n, counted(f))
    io.open = builtins.open = counted(opened)
    try: syncall()
    finally: [setattr(os, n, f) for n, f in kept.items()]; io.open = builtins.open = opened
    return asked[0] < 4 * len(NAMES) + 60, f"{asked[0]} questions for {len(NAMES)} games"
check("1 Sync all with nothing to do", one)
def two(): n = NAMES[0]; v = local / n / "Versions" / "2026-01-01__10-00-00__PC"; v.mkdir(parents=True); (v / "a.sav").write_text("old"); syncall(); return v.name in versions(nas, n), versions(nas, n)
check("2 a version that is new here is sent", two)
def three():
    n = NAMES[1]; v = local / n / "Versions" / "2026-01-02__10-00-00__PC"; v.mkdir(parents=True); (v / "a.sav").write_text("old"); real = shutil.copytree
    def broken(src, dst, *a, **k):
        if "nas" in Path(dst).parts: raise OSError("the NAS refuses")
        return real(src, dst, *a, **k)
    sm.shutil.copytree = broken
    try: syncall()
    finally: sm.shutil.copytree = real
    no = v.name in versions(nas, n); syncall(); return not no and v.name in versions(nas, n), (no, versions(nas, n))
check("3 a version that could not be copied is tried again", three)
def four(): n = NAMES[2]; play(n, "waits"); to_local(n); syncall(); return same(n), rd(nas / n / "Current")
check("4 a backup that waits is sent", four)
def other(n, text): c = nas / n / "Current"; [(c / f).write_text(f"{text} {f}") for f in ("a.sav", "sub/b.sav")]; m = sm.read_meta(nas / n); m.update(last_device="Deck", digest=sm.folder_digest(sm.list_files(c, [], [])), last_backup=sm.datetime.now().isoformat(timespec="milliseconds")); sm.write_json_atomic(nas / n / "meta.json", m)
def five(): n = NAMES[3]; other(n, "deck"); play(n, "mine"); to_local(n); syncall(); asks = n in sm.waiting_conflicts("PC"); hush(sm.settle_one, G(n), conf(), P, lambda *a: "mine"); syncall(); return asks and same(n) and any("deck a.sav" in rd(nas / n / "Versions" / v).values() for v in versions(nas, n)), (asks, rd(nas / n / "Current"))
check("5 'keep this device's save' is sent, the other one is in Versions", five)
def six():
    a, b = NAMES[4], NAMES[5]; text = json.loads(book.read_text()); text["Games"] = [g for g in text["Games"] if g["Name"] != b]; book.write_text(json.dumps(text))
    shutil.rmtree(nas / a); shutil.rmtree(nas / b); syncall(); return same(a) and rd(nas / b / "Current") == rd(local / b / "Current") != {}, (rd(nas / a), rd(nas / b))
check("6 a game folder that is gone from the NAS is sent again, also of a game that is no longer in the list", six)
def seven(): n = NAMES[6]; other(n, "deck"); syncall(); return rd(w / "s" / n) == {f: f"deck {f}" for f in ("a.sav", "sub/b.sav")}, rd(w / "s" / n)
check("7 a newer save of the other device is fetched", seven)
def eight():
    n = NAMES[7]; (nas / n / "Current" / "a.sav").write_text("half of another save"); m = nas / n / sm.PUSH_MARKER; m.write_text(json.dumps({"device": "Deck"})); os.utime(m, (time.time() - 9000,) * 2); syncall()
    return same(n) and not m.exists(), rd(nas / n / "Current")
check("8 an upload to it that stopped halfway: made whole", eight)
def nine(): n = NAMES[8]; play(n, "new"); to_local(n); (local / n / sm.PUSH_MARKER).write_text(json.dumps({"device": "PC"})); syncall(); return same(n), rd(nas / n / "Current")
check("9 a local backup that stopped halfway: made again and sent", nine)
def ten():
    n = NAMES[9]; [((nas / n / "Versions" / f"2026-02-{k:02}__10-00-00__PC").mkdir(parents=True), (nas / n / "Versions" / f"2026-02-{k:02}__10-00-00__PC" / "a").write_text(str(k))) for k in range(1, 7)]
    sm.push_versions(local / n, nas / n, 4); return len(versions(nas, n)) == 4, versions(nas, n)
check("10 more versions than are kept: trimmed", ten)
def eleven():
    r = w / "tree"; names = ["a.sav", "deep/er/b.sav", "deep/c.txt", "x.gsm-part", "deep/y.sav.ab12cd.gsm-part", *list(sm.EMULATOR_RECORDS)[:1], "empty folder/"]
    for n in names: (r / n).mkdir(parents=True) if n.endswith("/") else ((r / n).parent.mkdir(parents=True, exist_ok=True), (r / n).write_text(n))
    plain = {q.relative_to(r).as_posix(): q for q in r.rglob("*") if q.is_file() and not q.name.endswith(".gsm-part") and q.relative_to(r).as_posix() not in sm.EMULATOR_RECORDS}; one = r / "a.sav"
    return sm.list_files(r, [], []) == plain and set(sm.list_files(r, ["*.sav"], ["deep/er/*"])) == {"a.sav"} and sm.list_files(one, [], []) == {"a.sav": one} and sm.list_files(r / "nothing", [], []) == {}, (sm.list_files(r, [], []), plain)
check("11 list_files gives what it gave before", eleven)
def twelve():
    r, real = w / "tree", os.scandir
    def gone(p="."):
        if str(p).endswith("er"): raise OSError(22, "The specified network name is no longer available", str(p), 64)
        return real(p)
    os.scandir = gone
    try: got = sm.list_files(r, [], [])
    except OSError: got = "an error"
    finally: os.scandir = real
    return got == "an error", got
check("12 an error in the middle of a listing is never a shorter list", twelve)
def thirteen():
    layout = sm.layout_file(nas); layout.parent.mkdir(parents=True, exist_ok=True); layout.write_text(json.dumps({"groups": [["Game 2", "Grp/Two"]]})); sm._LAYOUT_CACHE.clear(); sm._ROOT_CACHE.clear()
    loose = sm.game_dir(nas, "Game 21"); (nas / "Grp" / "Two").mkdir(parents=True); shutil.move(str(nas / "Game 22"), str(nas / "Grp" / "Two" / "Game 22")); sm._LAYOUT_CACHE.clear(); sm._ROOT_CACHE.clear()
    asked, real = [0], os.stat
    def counted(p, *a, **k): asked[0] += "Game 22" in str(p); return real(p, *a, **k)
    os.stat = counted
    try: moved = [sm.game_dir(nas, "Game 22") for _ in range(20)][-1]; new = sm.game_dir(nas, "Game 29 is new")
    finally: os.stat = real
    return loose == nas / "Game 21" and moved == nas / "Grp" / "Two" / "Game 22" and new == nas / "Grp" / "Two" / "Game 29 is new" and asked[0] == 0 and sm.game_dir(nas, "Game 11") == nas / "Game 11", (loose, moved, new, asked)
check("13 a NAS with groups: found without a question for each game, also one that still lies in the root", thirteen)
def fourteen():
    for n in ("Game 12", "Game 23"): play(n, "waits here"); to_local(n)
    out = io.StringIO()
    with contextlib.redirect_stdout(out): sm.cmd_syncall(argparse.Namespace(yes=True, only="", skip="", preview=True), conf(), P); sm.cmd_status(argparse.Namespace(json=False, problems=False), conf(), P)
    text = out.getvalue(); first = text.split("Step 1")[1].split("Would be")[0]; status = text.split("waiting to upload")[1][:200]
    return all(n in first and n in status for n in ("Game 12", "Game 23")) and "(2)" in first, (first, status)
check("14 the preview and Status name the backups that wait", fourteen)
def fifteen():
    logs = d / "Logs" / "Other"; logs.mkdir(parents=True, exist_ok=True); (nas / "_GameSaveManager").mkdir(exist_ok=True); st = dict(conf()["Settings"], DeviceName="Other"); there = nas / "_GameSaveManager" / "logs" / "Other"; note = d / "State" / "Other-logs-sent.json"
    for k in range(60): (logs / f"Run-{k:02}.log").write_text(f"line {k}")
    os.utime(logs / "Run-59.log", (time.time() - 90 * 86400,) * 2); first = sm.push_logs(st, P); asked, kept = [0], {n: getattr(os, n) for n in ("stat", "scandir", "listdir")}; root = os.path.normcase(str(there))
    def counted(f): return lambda p=".", *a, **k: (asked.__setitem__(0, asked[0] + os.path.normcase(str(p)).startswith(root)), f(p, *a, **k))[1]
    for n, f in kept.items(): setattr(os, n, counted(f))
    try: second = sm.push_logs(st, P)
    finally: [setattr(os, n, f) for n, f in kept.items()]
    (logs / "Run-01.log").write_text("line 1 and more"); (logs / "New.log").write_text("new"); (there / "Run-02.log").unlink(); third = sm.push_logs(st, P); note.unlink(); fourth = sm.push_logs(st, P)      # no note yet, as after the update: what is there is not sent again
    return fourth == 0 and first == 59 and second == 0 and asked[0] <= 2 and third == 3 and rd(there) == {f.name: f.read_text() for f in logs.iterdir() if f.name != "Run-59.log"}, (first, second, asked, third, fourth, len(rd(there)))
check("15 the logs at the end of every command: one question, and what changed is still sent", fifteen)
print("\n".join(res))
