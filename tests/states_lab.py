"""What test_16_8_verdict.py and test_16_9_sender.py share: one save of the PC and its copy on the NAS, and every state that the two can be in (STATES). ask_about() puts a state in place. Nothing real is touched."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solve_lab import *

lab = L("states"); pc, deck = lab.pc, lab.deck; sm = pc.sm
put(pc, "zero"); pc.backup(T); deck.syncall()
PLACES = {"save": where(pc), "state": pc.dir / "State", "local": lab.base / "localPC", "nas": lab.nas}
KEPT, MARK = w / "kept", sm.PUSH_MARKER
there = lambda: sm.game_dir(lab.nas, T)
hours = lambda n: n * 3600

def keep(tag):
    for n, p in PLACES.items():
        shutil.rmtree(KEPT / tag / n, ignore_errors=True)
        if p.exists(): shutil.copytree(p, KEPT / tag / n)
def marks(): return {str(p): (p.stat().st_size, p.stat().st_mtime_ns) for q in PLACES.values() if q.exists() for p in q.rglob("*")}
def back(tag):
    for n, p in PLACES.items():
        shutil.rmtree(p, ignore_errors=True)
        if (KEPT / tag / n).exists(): shutil.copytree(KEPT / tag / n, p)
    pc.off = False; sm.LINKED_KNOWN.update(key=None); sm.LAUNCH_GATE.update(busy=False, abandoned=False)

# ---- the four saves that everything starts from
keep("same")
put(pc, "pc"); keep("ahead"); back("same")
put(deck, "deck"); deck.backup(T); keep("theirs")
put(pc, "pc"); keep("both")

def marker(device="Deck", age=60, **note):
    (there() / MARK).write_text(json.dumps(dict({"device": device, "started": "x"}, **note))); os.utime(there() / MARK, (clock() - age,) * 2)
def note(why, **more): hush(sm.note_conflict, "PC", T, why, **more)
def record(**change):
    f = there() / "meta.json"; d = dict(json.loads(f.read_text()), **change); f.write_text(json.dumps({k: v for k, v in d.items() if v is not None}))
def state_file(**change):
    f = sm.state_file("PC"); d = dict(json.loads(f.read_text()), **change); f.write_text(json.dumps({k: v for k, v in d.items() if v is not None}))
def dated(where_, seconds): [os.utime(p, (clock() + seconds,) * 2) for p in Path(where_).rglob("*") if p.is_file()]
def gone(): pc.off = True
def hold(rivals): return lambda: HELD.append(rivals)
def nas_clock(seconds): return lambda: (marker(age=-seconds + 60), CLOCKS.append(seconds))
def policy(name): return lambda: POLICY.append(name)
def own_backup():
    """The save here is exactly this device's last local backup, from before the one on the NAS (14.8.20)."""
    pc.off = True; pc.backup(T); pc.off = False; f = PLACES["local"] / T / "meta.json"; d = json.loads(f.read_text()); d["last_backup"] = FD.fromtimestamp(clock() - hours(50)).isoformat(); f.write_text(json.dumps(d))
def called_in_step(): state_file(**{T: sm.read_meta(there())["digest"]})
HELD, CLOCKS, POLICY = [], [], []
chosen_policy = sm.conflict_policy; sm.conflict_policy = lambda game, settings: POLICY[0] if POLICY else chosen_policy(game, settings)
age = sm.age_there
sm.age_there = lambda p: age(p) + (CLOCKS[0] if CLOCKS else 0)
known, held = sm.linked_known, sm.linked_hold
sm.linked_known = lambda d: ({T: "its programs wait"}, frozenset({T}), frozenset({T} if HELD[0] else ())) if HELD else known(d)

ALIVE, DEAD = os.getpid(), 999999; sm.pid_alive = lambda pid: pid == ALIVE      # the real one starts a program of Windows each time
MARKERS = {"another device's": lambda: marker(), "another device's, 3 hours old": lambda: marker(age=hours(3)),
           "mine, its program runs": lambda: marker("PC", pid=ALIVE), "mine, failed": lambda: marker("PC", failed=True), "mine, its program is gone": lambda: marker("PC", pid=DEAD),
           "mine, without a number": lambda: marker("PC"), "mine, 3 hours old": lambda: marker("PC", age=hours(3)),
           "another device's, the NAS clock 3 hours ahead": nas_clock(hours(3)), "another device's, the NAS clock 3 hours behind": nas_clock(-hours(3))}
WAITS = {"both changed": lambda: note("changed on both devices"), "older than the NAS": lambda: note(sm.OLDER_THAN_SHARED), "restored here": lambda: note(sm.RESTORED_HERE),
         "much smaller": lambda: note(sm.SHRUNK, lost="it is small"), "from a new place": lambda: note(sm.NEW_PLACE), "laid out differently": lambda: note("laid out differently: x"),
         "never in step": lambda: note(sm.NEVER_IN_STEP), "you chose mine": lambda: hush(sm.keep_mine, "PC", T), "chosen, then changed there": lambda: note(sm.CHOSEN_BEFORE)}
def cut_off(device, age, **more): return lambda: (record(digest=None, last_device=None), marker(device, age, **more))
def empty(): shutil.rmtree(there() / "Current"); (there() / "Current").mkdir()
OTHERS = {
    "same: nothing else": ("same", []), "ahead: nothing else": ("ahead", []), "theirs: nothing else": ("theirs", []), "both: nothing else": ("both", []),
    "theirs: no save here": ("theirs", [lambda: shutil.rmtree(where(pc))]), "same: no save here": ("same", [lambda: shutil.rmtree(where(pc))]),
    "both: never in step, newer here": ("both", [lambda: state_file(**{T: None})]), "both: never in step, older here": ("both", [lambda: state_file(**{T: None}), lambda: dated(where(pc), -hours(30))]),
    "same: never in step": ("same", [lambda: state_file(**{T: None})]),
    "theirs: another save here, called in step": ("theirs", [called_in_step]), "theirs: the older save here, called in step": ("theirs", [own_backup, called_in_step]),
    **{f"both: {p}": ("both", [policy(p)]) for p in ("Ask", "AutoNewest", "AlwaysLocal")}, **{f"both: never in step, {n}, {p}": ("both", [lambda: state_file(**{T: None}), *more, policy(p)]) for p in ("Ask", "AutoNewest", "AlwaysLocal")
       for n, more in (("newer here", []), ("older here", [lambda: dated(where(pc), -hours(30))]))},
    "both: never in step, newer here, AutoNewest, and it waits": ("both", [lambda: state_file(**{T: None}), lambda: note(sm.NEVER_IN_STEP), policy("AutoNewest")]),
    "ahead: no folder on the NAS": ("ahead", [lambda: shutil.rmtree(there())]), "ahead: no Current on the NAS": ("ahead", [lambda: shutil.rmtree(there() / "Current")]),
    "same: an empty Current on the NAS": ("same", [empty]), "ahead: an empty Current on the NAS": ("ahead", [empty]), "theirs: an empty Current on the NAS": ("theirs", [empty]), "both: an empty Current on the NAS": ("both", [empty]),
    **{f"{s}: no record on the NAS": (s, [lambda: (there() / "meta.json").unlink()]) for s in ("same", "ahead", "theirs", "both")},
    **{f"{s}: first upload cut off, {n}": (s, [f]) for s in ("same", "ahead", "theirs", "both") for n, f in (("mine", cut_off("PC", 60, failed=True)), ("another's, now", cut_off("Deck", 60)), ("another's, 3 hours ago", cut_off("Deck", hours(3))))},
    **{f"{s}: first upload cut off, taken for a whole one": (s, [lambda: record(adopted_from_v12=True), lambda: marker(age=hours(3))]) for s in ("same", "ahead", "theirs", "both")},
    **{f"{s}: a linked game waits": (s, [hold(False)]) for s in ("same", "ahead", "theirs", "both")}, **{f"{s}: a linked game waits, one save is to be fetched": (s, [hold(True)]) for s in ("same", "ahead", "theirs", "both")},
    **{f"{s}: the NAS is away": (s, [gone]) for s in ("same", "both")},
}
STATES = {**OTHERS, **{f"{s}: marker {n}": (s, [f]) for s in ("same", "ahead", "theirs", "both") for n, f in MARKERS.items()}, **{f"{s}: waits, {n}": (s, [f]) for s in ("same", "ahead", "theirs", "both") for n, f in WAITS.items()},
          **{f"{s}: waits, {n}, and a marker mine, failed": (s, [WAITS[n], MARKERS["mine, failed"]]) for s in ("ahead", "theirs") for n in ("both changed", "older than the NAS", "restored here")}}
