"""16.8  One answer to "which save is newer" (docs/ARCHITECTURE_PLAN.md, part 1).
What is tested: every state that a save and its copy on the NAS can be in (the marker of an upload: mine, another device's, failed, old, by a NAS with another clock; the save last in step; a game never in
step from here; a choice that waits; a linked game; no record; no copy; no NAS), each asked about by everyone who decides something: analyze_for_pull (Sync all, the watcher), the check before a
game starts, the buttons, "get the other device's save" and the note of a conflict (Sync).
Why: until 16.7 the launch had its own copy of the rules, and the buttons a part of them: a repair of the one did not reach the other.
What should happen: all of them give the answer of the table (TABLE); a game that starts, or a button, only says it in its own way (SAYS).
With GSM_TABLE=<file> the answers and everything that each of them changed are written to that file, to compare two versions of the program."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solve_lab import *

lab = L("verdict"); pc, deck = lab.pc, lab.deck; sm = pc.sm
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

# ---- who decides, and how each of them says it
SAID = []
class Ear(logging.Handler):
    def emit(self, r): SAID.append(r.getMessage())
ear = Ear(); sm.log.addHandler(ear)
LAUNCH = (("waits for your choice (NEEDS YOU)", "conflict"), ("ConflictPolicy", "conflict"), ("still uploading", "busy"), ("No cloud backup", "nocloud"), ("first upload of this save was cut off", "unfinished"), ("already has the latest", "uptodate"), ("changes that are not backed up", "local_ahead"),
          ("device's save is newer - keeping", "local_ahead"), ("No local save found", "pull"), ("nothing changed here - pulling", "pull"), ("Nothing is fetched before that", "linked"), ("not reachable", "offline"))
PULL = (("is not reachable", "offline"), ("already has the same", "uptodate"), ("device's save is the newer one", "local_ahead"), ("There is no backup", "nocloud"), ("uploading this game right now", "busy"),
        ("Both devices changed", "conflict"), ("it waits for your choice", "conflict"), ("Left for later", "conflict"), ("its programs wait", "linked"), ("Fetched", "pull"), ("Could not fetch", "pull"), ("Settled", "uptodate"))
word = lambda table, text: next((v for k, v in table if k in text), "? " + text[:150])
def sync(): 
    state, details = sm.analyze_for_pull(pc.game(T), pc.conf()["Settings"], pc.plat, "PC", lab.nas); return state
def launch():
    asked = []; sm.prompt_choice = lambda *a: asked.append(a) or None
    try: go = hush(sm.pre_launch_check, pc.game(T), pc.conf()["Settings"], pc.plat, "PC")
    finally: sm.prompt_choice = lambda *a: None
    return "conflict" if asked else word(LAUNCH, " ".join(SAID)) if go and SAID else "silent" if go else "stopped"
def button():
    found, *_ = on(pc, mod("solving").look_at_game, "choice " + T, T)
    return {"choose": "conflict", "same": "uptodate", "gone": "nopath"}.get(found["state"]) or found.get("raw") or ("linked" if "its programs wait" in found["why"] else found["state"])
def fetch(): return word(PULL, hush(sm.pull_now, pc.game(T), pc.conf(), pc.plat))
def settle(): return word(PULL, hush(sm.settle_one, pc.game(T), pc.conf(), pc.plat, None))
def noted(): return hush(sm.conflict_state, pc.game(T), pc.conf()["Settings"], pc.plat, "PC", lab.nas)
ASKERS = {"sync": sync, "launch": launch, "button": button, "fetch": fetch, "settle": settle, "noted": noted}

def left():
    """What an asker changed: the save, the save last in step, what waits, what is on the NAS."""
    name = {sm.folder_digest(sm.list_files(KEPT / s / "save", [], [])): s for s in ("same", "ahead", "theirs")}; name[sm.read_meta(KEPT / "theirs" / "nas" / T).get("digest")] = "deck"
    base = sm.get_base("PC", T); entry = sm.load_conflicts("PC").get(T) or {}
    return {"save": has(pc), "base": name.get(base, base), "waits": entry.get("keep") or entry.get("why", ""), "nas": read(there() / "Current").get("a.sav", "-").split("|")[0], "marker": (there() / MARK).exists(), "own": read(PLACES["local"] / T / "Current").get("a.sav", "-").split("|")[0]}

def ask_all(tag):
    start, changes = STATES[tag]; back(start); HELD.clear(); CLOCKS.clear(); POLICY.clear(); CLOCK.offset += 5
    for change in changes: change()
    keep("now"); away = pc.off; answers = {}; before = marks()
    for who, ask in ASKERS.items():
        if marks() != before: back("now"); before = marks()      # only after one that changed something: putting everything back is most of the time of this test
        pc.off = away; sm.LAUNCH_GATE.update(busy=False, abandoned=False); SAID.clear()
        try: answer = ask()
        except Exception as error: answer = f"error {type(error).__name__}"
        answers[who] = {"says": answer, "left": left(), "touched": who in ("sync", "button") and marks() != before, "log": [re.sub(r"\d{4}-\d\d-\d\d[ T]\d\d:\d\d(:\d\d)?|PC-\w+|[0-9a-f]{12,}", "#", s).replace(str(lab.base), "") for s in SAID]}
    HELD.clear(); CLOCKS.clear(); POLICY.clear(); return answers
ALL = {tag: ask_all(tag) for tag in STATES}
if os.environ.get("GSM_TABLE"): Path(os.environ["GSM_TABLE"]).write_text(json.dumps(ALL, indent=1))

# ---- the table: what the one answer is. A state that is not named here: by what is different (same, ahead, theirs, both).
PLAIN = {"same": "uptodate", "ahead": "local_ahead", "theirs": "pull", "both": "conflict"}
RUNS = ("another device's", "mine, its program runs", "mine, without a number", "another device's, the NAS clock 3 hours ahead", "another device's, the NAS clock 3 hours behind")
ASKED = ("older than the NAS", "restored here", "much smaller", "from a new place")      # waits for a choice, whatever its date (waits_for_choice)
def table(tag):
    start, _, what = tag.partition(": ")
    if what in {f"marker {n}" for n in RUNS} or what == "first upload cut off, another's, now": return "busy"
    if what.startswith("first upload cut off") and not (start == "same" and what.endswith("whole one")) or what in ("no folder on the NAS", "no Current on the NAS"): return "nocloud"
    if what.startswith("a linked game waits"): return "pull" if start == "theirs" and what.endswith("fetched") else "linked"
    if what == "no save here": return "pull"
    if what == "another save here, called in step": return "local_ahead"
    if what == "the older save here, called in step": return "conflict"
    if what.startswith("never in step, newer here, A") and "Ask" not in what: return "local_ahead"      # the two policies that go by the date, or by this device
    if start == "ahead" and what.startswith("waits, ") and what[7:].partition(", and")[0] in ASKED: return "conflict"
    if start == "theirs" and what in ("waits, you chose mine", "waits, chosen, then changed there"): return "conflict"
    return PLAIN[start]
def says(who, tag, answer):
    """How each asker says that answer. Only these are their own; each has its reason."""
    start, _, what = tag.partition(": ")
    held = what.startswith("waits, ") and what[7:].partition(", and")[0] in (*ASKED, "laid out differently")
    if what == "the NAS is away": return None if who in ("sync", "noted") else "offline"      # those two are only called when the NAS answers
    if who == "launch":
        if answer == "nocloud" and "first upload" in what: return "unfinished"                # it says why the copy is not used
        if "empty Current" in what and answer in ("pull", "conflict"): return "silent"        # nothing to fetch and nothing to ask about
        if "linked game" in what: return "linked"                                             # nothing is replaced under a game that starts while a choice waits
    if who == "button" and "linked game" in what: return "linked"                             # nothing to choose here before that other choice
    if who in ("button", "settle") and held and answer in ("pull", "local_ahead"): return "conflict"      # you look at a save that waits: both are shown
    if who in ("button", "fetch", "settle") and answer == "local_ahead" and what.endswith("and it waits"): return "conflict"      # waits_by_date
    return answer
for who in ASKERS:
    bad = [f"{tag}: {ALL[tag][who]['says']}, not {says(who, tag, table(tag))}" for tag in STATES if says(who, tag, table(tag)) not in (None, ALL[tag][who]["says"])]
    report(f"1 {who}: the answer of the table in every state ({len(STATES)})", not bad, bad[:6])
bad = [f"{tag}: {who}" for tag in STATES for who in ("sync", "button") if ALL[tag][who]["touched"] and "no record" not in tag]      # a folder without a record gets one (from version 12)
report("2 whoever only looks changes no file", not bad, bad[:6])
bad = [f"{tag}: {who} {a['left']}" for tag in STATES for who, a in ALL[tag].items() if a["left"]["save"] != ("-" if "no save here" in tag else {"same": "zero", "theirs": "zero"}.get(STATES[tag][0], "pc")) and a["says"] != "pull" and "AutoNewest" not in tag]
report("3 the save here is replaced only where the answer is to fetch it (or by the policy AutoNewest)", not bad, bad[:6])

# ---- a note that cannot be written
class Full:
    """The file of the choices cannot be written (a full disk, a program that holds it)."""
    def __enter__(self): self.real = sm.write_json_atomic; sm.write_json_atomic = lambda p, *a, **k: (_ for _ in ()).throw(OSError("the disk is full")) if str(p).endswith("-conflicts.json") else self.real(p, *a, **k)
    def __exit__(self, *a): sm.write_json_atomic = self.real
def told_about():
    out = {}; back("both"); SAID.clear()
    with Full(): out["note"] = hush(sm.note_conflict, "PC", T, "changed on both devices")
    out["note said"] = any("could not be written" in s and "disk is full" in s for s in SAID); SAID.clear()
    with Full(): out["mine"] = hush(sm.keep_mine, "PC", T)
    out["mine said"] = any("your choice" in s and "choose again" in s for s in SAID)
    with Full(): out["text"] = hush(sm.pull_now, pc.game(T), pc.conf(), pc.plat, lambda g, d: "mine")
    out["save"] = has(pc); return out
r = told_about(); report("4 a note or a choice that cannot be written is told: in the log and in the answer, and no save is changed",
                        r["note"] is False and r["note said"] and r["mine"] is False and r["mine said"] and "could not be written down" in r["text"] and r["text"].startswith("Kept") and r["save"] == "pc", r)
back("both"); r = (hush(sm.note_conflict, "PC", T, None), hush(sm.note_conflict, "PC", T, "changed on both devices"), hush(sm.pull_now, pc.game(T), pc.conf(), pc.plat, lambda g, d: "mine"), sm.load_conflicts("PC")[T]["keep"])
report("5 written down: the same words as always", r == (True, True, "Kept this device's save. It is sent to the NAS at the next backup or Sync all.", "mine"), r)

# ---- the two switches
def switches():
    s, now, out = mod("solving"), lambda: (sm.game_opened(), sm.ONLY_THE_SAVE["on"]), []
    with s.watch_games(sm, pc.conf(), pc.plat, ask=lambda: "one"):
        out.append(now())
        try:
            with s.watch_games(sm, pc.conf(), pc.plat, ask=lambda: "two") as seen: s.only_the_save(sm); out.append(now()); raise OSError
        except OSError: out.append((seen, *now()))
    return out + [(sm.GAME_OPENED["ask"], sm.ONLY_THE_SAVE["on"])]
r = on(pc, lambda sm_, c, plat: switches()); report("6 one watch inside another: at its end, also by an error, the outer one goes on; nothing is left at the end", r == [("one", False), ("two", True), (["two"], "one", False), (None, False)], r)
finish()
