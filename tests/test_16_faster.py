"""16.0 checks: waits in the program itself. What and why (made-up settings, games and NAS in a temporary folder; nothing real is touched): the user's logs show that every backup and every Sync all copied all
settings and State files to the NAS again (7 to 31 s, also when nothing had changed), that a refused rename waited 0.5 s where 0.1 s is enough, and that Status read each record on the NAS twice.
1     Settings to the NAS: nothing changed = no copy at all, and the folder there holds what is here (without the two notes about what was sent, and what is only remembered to be quick).
2     One State file changed: that one is copied, also when only its time is another; a file that changes while it is copied goes again the next time.
3     A file that is gone on the NAS is copied again. One that fails stops no other, is said in the log and is tried again. Another NAS folder on the same day gets everything.
4     The next day gets a complete folder of its own, and only the newest 14 days are kept.
5     A rename that is refused once is tried again within 0.3 s; one that stays refused still gets at least 7 s of patience, and then the error.
6     Status: each record on the NAS is read once at most.
7     Status says the same as before: waiting backups, a game that is played elsewhere, unfinished uploads, games without a backup. Also for a folder that cannot be listed, a damaged record, a loose file, and
      a NAS with groups where a game lies in the root, in its group or in both."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deck_lab import *
import datetime as dt
def content(folder): return {p.relative_to(folder).as_posix(): p.read_text() for p in folder.rglob("*") if p.is_file()}
def settings_lab(tag):
    d, sm, _ = device(tag, [], "Windows"); shutil.rmtree(d / "State", ignore_errors=True); (d / "State").mkdir(); st = sm.load_config()["Settings"]; copies, real, bad = [], sm.copy_atomic, set()
    for n in range(20): save(d / "State" / f"PC-{n:02}.json", f"state {n}", 5000 + n)
    save(d / "MyIDs.json", "{}", 9000)
    def copy(src, dst):
        copies.append(Path(src).name)
        if Path(src).name in bad: raise OSError(5, "the NAS refuses", str(dst))
        return real(src, dst)
    sm.copy_atomic = copy
    def send(): copies.clear(); there = sm.backup_settings_to_nas(st, "Windows"); return there, sorted(copies)
    return d, sm, st, send, bad
def here(d): return {k: v for k, v in content(d).items() if (k in ("Games.json", "MyIDs.json") or k.startswith("State/") and k.count("/") == 1) and k.endswith(".json") and not k.endswith(("-sent.json", "-progress.json"))}
def t1():
    d, sm, st, send, _ = settings_lab("set1"); there, first = send(); save(d / "State" / "PC-logs-sent.json", "x", 100); save(d / "State" / "PC-progress.json", "x", 100); again, second = send()
    return len(first) == 22 and there == again and second == [] and content(there) == here(d) and len(here(d)) == 22, (len(first), second, sorted(set(content(there)) ^ set(here(d))))
check("1 settings to the NAS: nothing changed, nothing copied", t1)
def t2():
    d, sm, st, send, _ = settings_lab("set2"); send(); one = d / "State" / "PC-05.json"; save(one, "another", 50); a = send()[1]; save(one, "another", 40); there, b = send()
    real = sm.copy_atomic
    def late(src, dst): real(src, dst); save(one, "changed meanwhile", 5)
    save(one, "before", 30); sm.copy_atomic = late; send(); sm.copy_atomic = real; c = send()[1]
    return a == b == c == ["PC-05.json"] and content(there) == here(d), (a, b, c)
check("2 only the file that changed is copied", t2)
def t3():
    d, sm, st, send, bad = settings_lab("set3"); there = send()[0]; (there / "State" / "PC-03.json").unlink(); (there / "MyIDs.json").unlink(); gone = send()[1]
    for n in ("Games.json", "State/PC-07.json", "State/PC-19.json"): save(d / n, "{ }", 20)
    bad.add("Games.json"); said = send()[0]; others = {k for k, v in here(d).items() if content(there).get(k) != v}; bad.clear(); after = send()
    st["BackupRoots"]["Windows"] = fwd(w / "set3" / "nas2"); (w / "set3" / "nas2").mkdir(); new = send()
    return gone == ["MyIDs.json", "PC-03.json"] and said is None and others == {"Games.json"} and after == (there, ["Games.json"]) and len(new[1]) == 22 and content(new[0]) == here(d), (gone, said, others, after, len(new[1]))
check("3 gone there, a copy that fails, another NAS", t3)
def t4():
    d, sm, st, send, _ = settings_lab("set4"); real, day = sm.datetime, [1]
    class Clock(dt.datetime):
        @classmethod
        def now(cls, tz=None): return cls(2027, 1, day[0], 12)
    sm.datetime = Clock
    try: did = [(day.__setitem__(0, n), send())[1] for n in range(1, 18)]
    finally: sm.datetime = real
    days = sorted(p.name for p in did[0][0].parent.iterdir() if p.is_dir())
    return days == [f"2027-01-{n:02}" for n in range(4, 18)] and all(len(c) == 22 for _, c in did) and content(did[-1][0]) == here(d), (days, [len(c) for _, c in did])
check("4 a new day: everything, the newest 14 days stay", t4)
def t5():
    d, sm, _ = device("rename", [], "Windows"); a, b = w / "rename" / "a", w / "rename" / "b"; a.write_text("new"); b.write_text("old"); real, sleep, left, waits = os.replace, time.sleep, [1], []
    def replace(x, y, **more):
        if left[0] > 0: left[0] -= 1; raise PermissionError(13, "Access is denied", str(x))
        return real(x, y, **more)
    os.replace, time.sleep, said = replace, waits.append, None
    try:
        sm.replace_retry(a, b); once = sum(waits), b.read_text(); waits.clear(); a.write_text("newer"); left[0] = 99
        try: sm.replace_retry(a, b)
        except PermissionError as error: said = error
    finally: os.replace, time.sleep = real, sleep
    return 0 < once[0] < 0.3 and once[1] == "new" and said is not None and 7 <= sum(waits) <= 8 and left[0] == 93 and b.read_text() == "new", (once, waits, said, left)
check("5 a refused rename: soon again, and as patient as before", t5)

NAMES = [f"Game {n:02}" for n in range(30)]; d, sm, _ = device("status", [{"Name": n, **place("status/saves", n)} for n in NAMES + ["Never sent"]], "Windows"); nas, local = w / "status" / "nas", w / "status" / "local"
def record(folder, digest, when): folder.mkdir(parents=True, exist_ok=True); (folder / "meta.json").write_text(json.dumps({"last_backup": when, "digest": digest, "last_device": "PC"}))
OLD, NEW = "2026-12-01T10:00:00", "2026-12-02T10:00:00"
for n in NAMES: record(nas / n, n, OLD); record(local / n, n, OLD)
for n in NAMES[3:5]: record(local / n, "newer here", NEW)                       # these wait
record(local / NAMES[5], "older here", "2026-11-01T10:00:00")                   # out of date, does not wait
def playing(folder, device): (folder / ".playing.json").write_text(json.dumps({"device": device, "started": "10:00"}))
playing(nas / NAMES[6], "Deck"); playing(nas / NAMES[7], "PC"); playing(nas / NAMES[8], "Deck"); os.utime(nas / NAMES[8] / ".playing.json", (time.time() - 4000,) * 2)      # 7: this device itself, 8: long ago
for n in (NAMES[9], NAMES[10]): (nas / n / sm.PUSH_MARKER).write_text("{}")
playing(nas / NAMES[10], "Deck"); record(local / NAMES[10], "newer here", NEW)   # the folder that cannot be listed
(nas / NAMES[11] / "meta.json").write_text("{ half"); shutil.rmtree(nas / NAMES[12]); (nas / NAMES[13] / "meta.json").unlink(); (nas / "loose file.txt").write_text("x"); (nas / "empty folder").mkdir()
(nas / "_own").mkdir(); (nas / "_own" / sm.PUSH_MARKER).write_text("{}"); save(w / "status" / "saves" / "Never sent" / "s.dat", "x", 100)
sm.layout_file(nas).parent.mkdir(parents=True, exist_ok=True); sm.layout_file(nas).write_text(json.dumps({"groups": [["Game 2", "Emu/Two"]]}))
for n in NAMES[21:]: shutil.copytree(nas / n, nas / "Emu" / "Two" / n)
for n in NAMES[22:]: shutil.rmtree(nas / n)
record(nas / NAMES[21], "an old copy in the root", "2026-10-01T10:00:00"); record(local / NAMES[25], "newer here", NEW); (nas / "Emu" / "Two" / NAMES[26] / sm.PUSH_MARKER).write_text("{}")
seen = {}
def look():
    asked, facts, real_open, real_list = [], {}, open, os.scandir
    def counted(path, *a, **k):
        if str(path).startswith(str(nas)) and Path(path).name == "meta.json": asked.append(str(path))
        return real_open(path, *a, **k)
    def scandir(path="."):
        if Path(path).name == NAMES[10] and str(path).startswith(str(nas)): raise PermissionError(13, "Access is denied", str(path))
        return real_list(path)
    sm.open, os.scandir = counted, scandir
    try: text = hush(sm.status_screen, argparse.Namespace(problems=False), sm.load_config(), "Windows", facts)[1]
    finally: del sm.open; os.scandir = real_list
    seen.update(asked=asked, facts=facts, text=text)
def t6(): look(); twice = sorted({Path(p).parent.name for p in seen["asked"] if seen["asked"].count(p) > 1}); return not twice and len(seen["asked"]) >= 28, (len(seen["asked"]), twice)
check("6 Status reads each record on the NAS once at most", t6)
def t7():
    f, text = seen["facts"], seen["text"]; block = text[text.index("  Local backups waiting"):text.index("  Tip: run 'sync'")]; lines = lambda names: "".join(f"     - {n}\n" for n in names)
    waits, stopped = [NAMES[n] for n in (3, 4, 10, 11, 12, 13, 25)], [NAMES[n] for n in (9, 10, 26)]; there = [f"{NAMES[n]} (on Deck since 10:00)" for n in (6, 10)]
    right = f"  Local backups waiting to upload (7):\n{lines(waits)}  Being played on another device now (2):\n{lines(there)}  Unfinished uploads (an upload stopped part way) (3):\n{lines(stopped)}"
    return block == right and f["never_backed_up"] == ["Never sent"] and (f["waiting_uploads"], f["played_elsewhere"], f["unfinished_uploads"]) == (waits, there, stopped), (block, f["never_backed_up"])
check("7 Status says the same as before", t7)
print("\n".join(res))
