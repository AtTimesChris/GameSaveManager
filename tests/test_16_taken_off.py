"""16.0 checks: a line that you took off the list of the watcher's problems (NEEDS YOU: "taken off this list") stays away while the watcher runs.
What and why (made-up device in a temporary folder; nothing real is touched): the watcher read its problems once, at its start, and wrote all of them back at its next problem or solved
one. So a line that you had taken off came back, and a problem that another program had put right too.
1     Two problems; one is taken off by another program; then a third problem comes: the first one stays away, the others are there.
2     The same when the watcher solves another one instead.
3     The watcher's own file (State/<device>-pcwatch.json, for Status and the panel) names it no more after the next minute.
4     It happens again later: then it is on the list again.
5     The file cannot be read for a moment, or holds rubbish: the problems that the watcher knows are not lost.
6     No file at all, and State cannot be written: no error, the watcher goes on."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deck_lab import *
def rig(tag):
    d, sm, pcwatch = device(tag, [{"Name": "Tale", "Process": "tale", **place(tag, "live")}], "Windows", PcWatchTray=False); now = [time.time()]
    x = pcwatch.Watcher(sm, "Windows", running=lambda: (set(), {1}), clock=lambda: now[0], command=lambda *a: 0, notice=lambda *a: None, files=lambda: [])
    x.next_tell = x.next_fetch = 1e12; x.next_listen = 1e12; there = lambda: sorted(pcwatch.read_problems(sm, "PC")); return sm, pcwatch, x, now, there
def two(tag): e = rig(tag); hush(e[2].problem, "instep", "The first one."); hush(e[2].problem, "backup Tale", "The second one."); return e
def t1():
    sm, pcwatch, x, now, there = two("one"); a = there(); pcwatch.forget_problem(sm, "PC", "instep"); hush(x.problem, "after tale", "The third one."); return a == ["backup Tale", "instep"] and there() == ["after tale", "backup Tale"], (a, there())
check("1 taken off, then another problem", t1)
def t2():
    sm, pcwatch, x, now, there = two("two"); hush(x.problem, "after tale", "The third one."); pcwatch.forget_problem(sm, "PC", "instep"); hush(x.solved, "after tale"); return there() == ["backup Tale"], there()
check("2 taken off, then another one is solved", t2)
def t3():
    sm, pcwatch, x, now, there = two("three"); pcwatch.forget_problem(sm, "PC", "instep"); now[0] += 100; hush(x.look); said = json.loads(x.file("json").read_text(encoding="utf-8"))["problems"]; return said == ["The second one."], said
check("3 the watcher's own file does not name it either", t3)
def t4():
    sm, pcwatch, x, now, there = two("four"); pcwatch.forget_problem(sm, "PC", "instep"); hush(x.problem, "instep", "Again."); return there() == ["backup Tale", "instep"] and pcwatch.read_problems(sm, "PC")["instep"]["text"] == "Again.", there()
check("4 again a problem: again on the list", t4)
def t5():
    sm, pcwatch, x, now, there = two("five"); f = pcwatch.problems_file(sm, "PC"); f.write_text("{half", encoding="utf-8"); hush(x.problem, "after tale", "The third one."); return there() == ["after tale", "backup Tale", "instep"], there()
check("5 a file that cannot be read takes nothing away", t5)
def t6():
    sm, pcwatch, x, now, there = rig("six"); real = sm.write_json_atomic
    def refuse(*a, **k): raise PermissionError("State")
    sm.write_json_atomic = refuse
    try: hush(x.problem, "instep", "One."); hush(x.solved, "backup Tale"); now[0] += 100; went = hush(x.look)[0]
    finally: sm.write_json_atomic = real
    return went is True and there() == [], (went, there())
check("6 no list and no State folder to write in", t6)
print("\n".join(res))
