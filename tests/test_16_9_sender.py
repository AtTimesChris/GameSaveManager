"""16.9  One sender of a local backup, one rule for a failure, and what happened beside the sentence (docs/ARCHITECTURE_PLAN.md, part 2).
What is tested, and why: until 16.8 there were two senders (after a game, and Sync) with their own copies of the rules; one left the marker of a failed upload, the other took it away, and what the
failed one left on the NAS (files of two saves) went into Versions as if it were a save.
1     Every state of states_lab.py and a few of the local backup: the sender after a game and Sync do the same with the NAS, and say so in their own words.
2     The answers that the two gave differently before, one by one.
3     An upload that fails at any file: the marker stays and says "failed", the other device fetches nothing, both real saves are kept, and the next send needs no time and no question.
4     What the failed upload left is never an ordinary version, whoever replaces it: the sender after a game, Sync, a backup straight to the NAS, the other device three hours later.
5     A failure that is no error but Ctrl+C leaves the same marker.
6     Older versions that cannot be sent are no failure of the save, and are noted, so that Sync looks at them again.
7     A fetch and a choice say in one word what happened (did_what), and that word is the right one for the sentence.
8     Whether a marker is old is asked by the clock of the NAS: grouping the folders, repair and doctor.
9     A backup straight to the NAS that was cut off before its record was written: that save is nowhere else. Sync, which makes the copy right again from the local backup, keeps it as NotWhole first
      (found by random days 659: it was gone).
What should happen: no difference, no mix among the ordinary versions. With GSM_TABLE=<file> the answers of 1 are written to that file, to compare two versions of the program."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from states_lab import *
local = PLACES["local"] / T
# ---- the local backup of this device holds its save, as after a game
for tag in ("same", "ahead", "theirs", "both"): back(tag); pc.off = True; pc.backup(T); pc.off = False; keep(tag)
def mine(**change):
    f = local / "meta.json"; d = dict(json.loads(f.read_text()), **change); f.write_text(json.dumps({k: v for k, v in d.items() if v is not None}))
def older(hours_=50): return lambda: mine(last_backup=FD.fromtimestamp(clock() - hours(hours_)).isoformat())
def straight():
    """A save of this device that went straight to the NAS after the local backup was made."""
    record(last_backup=FD.fromtimestamp(clock() + 30).isoformat(), last_device="PC")
def kept_here(): shutil.copytree(there() / "Current", local / "Versions" / "2020-01-01_10-00-00__Deck")
def bad_on_nas(): (pc.dir / "State" / "PC-checked.json").write_text(json.dumps({T: {"when": "x", "bad": "files gone"}})); next((there() / "Current").glob("a.sav")).unlink()
def half(device="PC", **more): return lambda: ((there() / "Current" / "a.sav").write_text("half"), marker(device, **more))
ALL_FOUR = ("same", "ahead", "theirs", "both")
def put_back():
    """Somebody put the NAS back to an older state: an older save of this device, with its own record."""
    for f in (there() / "Current").rglob("*.sav"): f.write_text(f.read_text().replace(f.read_text().split("|")[0], "older"))
    record(digest=sm.folder_digest(sm.list_files(there() / "Current", [], [])), last_device="PC", last_backup="2020-01-01T10:00:00")
MORE = {**{f"{s}: {n}": (s, f) for s in ALL_FOUR for n, f in {
    "the local backup stopped halfway": [lambda: (local / MARK).write_text("{}")], "the local record is fetched history": [lambda: mine(seeded=True)], "no record here": [lambda: (local / "meta.json").unlink()],
    "no time in the local record": [lambda: mine(last_backup=None)], "the local backup is older": [older()], "the newer one went straight to the NAS": [straight], "the NAS save is in Versions here": [kept_here],
    "the local one is a part of the NAS copy": [lambda: mine(part_of=sm.read_meta(there())["digest"])], "a place is not counted here": [lambda: mine(not_counted=["x"])], "called in step": [called_in_step], "never in step": [lambda: state_file(**{T: None})],
    "never in step, chosen": [lambda: state_file(**{T: None}), WAITS["you chose mine"]], "never in step, written here": [lambda: state_file(**{T: None}), lambda: record(last_device="PC")], "chosen, and older": [WAITS["you chose mine"], older()],
    "chosen and called in step": [called_in_step, WAITS["you chose mine"]], "the copy there is damaged": [bad_on_nas],
    "the NAS was put back to an older save": [put_back], "the NAS was put back, chosen": [put_back, WAITS["you chose mine"]], "a half upload of mine, failed": [half(failed=True)], "a half upload of another, now": [half("Deck")], "a half upload of another, 3 hours ago": [half("Deck", age=hours(3))]}.items()}}
SENT = {**STATES, **MORE}
args = lambda: (pc.game(T), pc.conf()["Settings"])
def push(): g, s = args(); return hush(sm.push_game, g, s, local, there(), "PC")
def push_only(): g, s = args(); return hush(sm.push_to_nas, T, local, there(), "PC", False, g, s)
def sync(): g, s = args(); return hush(sm.sync_game_folder, local, lab.nas, "PC", g, s)[0]
WAYS = {"push": push, "push only": push_only, "sync": sync}
def content(folder): return read(folder).get("a.sav", "-").split("|")[0] if folder.is_dir() else "no folder"
def left():
    digests = {sm.read_meta(KEPT / s / k / T).get("digest"): n for s, k, n in (("same", "nas", "zero"), ("ahead", "local", "pc"), ("theirs", "nas", "deck"))}
    entry = sm.load_conflicts("PC").get(T) or {}; base = sm.get_base("PC", T); meta = sm.read_meta(there()); v = there() / "Versions"
    return {"nas": content(there() / "Current"), "record": [digests.get(meta.get("digest"), meta.get("digest")), meta.get("last_device")], "base": digests.get(base, base), "waits": entry.get("keep") or entry.get("why", ""),
            "marker": (there() / MARK).is_file() and (lambda m: [m.get("device"), m.get("failed", False)])(json.loads((there() / MARK).read_text())), "versions": sorted([re.sub(r"^[\d_-]+__", "", p.name), content(p)] for p in v.iterdir()) if v.is_dir() else []}
def ask_all(tag):
    start, changes = SENT[tag]; back(start); HELD.clear(); CLOCKS.clear(); POLICY.clear(); CLOCK.offset += 5
    for change in changes: change()
    keep("now"); answers = {}; before = marks()
    for who, ask in WAYS.items():
        if marks() != before: back("now"); before = marks()
        try: answer = ask()
        except Exception as error: answer = f"error {type(error).__name__}"
        answers[who] = {"says": answer, "left": left()}
    return answers
ALL = {tag: ask_all(tag) for tag in SENT if "NAS is away" not in tag}
if os.environ.get("GSM_TABLE"): Path(os.environ["GSM_TABLE"]).write_text(json.dumps(ALL, indent=1))
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {'' if ok else str(detail)[:900]}")
def check(name, f):
    try: ok, detail = f()
    except Exception as error: import traceback; ok, detail = False, f"{type(error).__name__}: {error} {traceback.format_exc()[-500:]}".replace("\n", " / ")
    report(name, ok, detail)

# ---- 1 and 2
WORDS = {"nas_changed": ("nas_newer", "conflict", "stale_local", "same")}      # Sync says more about a save that is not sent; "same": the fetched history, which is the save on the NAS
ONLY_SYNC = "no record"                                     # a folder of version 12 is given its record by Sync only: that reads all of it
def t1():
    bad = [(tag, a["push"], a["sync"]) for tag, a in ALL.items() if ONLY_SYNC not in tag and (a["push"]["left"] != a["sync"]["left"] and not (a["push"]["left"] | {"versions": 0} == a["sync"]["left"] | {"versions": 0} and "Versions here" in tag)
           or a["sync"]["says"] not in WORDS.get(a["push"]["says"], (a["push"]["says"],)))]
    return len(ALL) > 200 and not bad, bad[:3]
check("1 both senders do the same in every state", t1)
def t2():
    says = lambda tag: (ALL[tag]["push"]["says"], ALL[tag]["sync"]["says"]); there_ = lambda tag: ALL[tag]["sync"]["left"]["nas"]
    want = {"both: first upload cut off, taken for a whole one": ("pushed", "pushed"), "ahead: no time in the local record": ("stale_local", "stale_local"), "ahead: the local one is a part of the NAS copy": ("same", "same"),
            "ahead: never in step, chosen": ("pushed", "pushed"), "both: the newer one went straight to the NAS": ("stale_local", "stale_local"), "ahead: no record on the NAS": ("needs_sync", "pushed"), "same: no record on the NAS": ("needs_sync", "same"),
            "theirs: nothing else": ("nas_changed", "nas_newer"), "both: nothing else": ("nas_changed", "conflict"), "ahead: nothing else": ("pushed", "pushed"), "same: nothing else": ("same", "same"), "ahead: marker another device's": ("busy", "busy"),
            "ahead: a linked game waits": ("linked", "linked"), "ahead: the local backup stopped halfway": ("unfinished", "unfinished"), "ahead: waits, much smaller": ("nas_changed", "conflict"), "same: the local record is fetched history": ("nas_changed", "same"),
            "same: the NAS was put back to an older save": ("nas_changed", "nas_newer"), "ahead: the NAS was put back to an older save": ("pushed", "pushed"), "same: the NAS was put back, chosen": ("pushed", "pushed")}
    bad = {tag: says(tag) for tag, words in want.items() if says(tag) != words}; part = there_("ahead: the local one is a part of the NAS copy"); back_ = there_("same: the NAS was put back to an older save")
    kept_ = ALL["ahead: the NAS was put back to an older save"]["sync"]["left"]["versions"]; return not bad and part == "zero" and back_ == "older" and ["PC", "older"] in kept_, (bad, part, back_, kept_)
check("2 the answers that were different are one", t2)

# ---- 3 to 5: an upload that fails. The saves have two files, so a failure at the second leaves a mix
class Fails:
    """The copying to this folder fails at the given file (1, 2, ...)."""
    def __init__(self, at, error=OSError): self.at, self.n, self.error = at, 0, error
    def __enter__(self):
        self.real = sm.copy_atomic
        def copy(src, dst, *a, **k):
            if str(dst).startswith(str(there())):
                self.n += 1
                if self.n == self.at: raise self.error("the NAS refuses")
            return self.real(src, dst, *a, **k)
        sm.copy_atomic = copy; return self
    def __exit__(self, *a): sm.copy_atomic = self.real
def whole(folder): return len({text.split("|")[0] for name, text in read(folder).items() if name.endswith(".sav")}) == 1
def kept(): return {re.sub(r"^[\d_-]+__", "", p.name) + ("" if whole(p) else " MIX"): content(p) for p in (there() / "Versions").iterdir()}
def broken(way, at, error=OSError):
    back("ahead"); CLOCK.offset += 5; raised = False
    with Fails(at, error):
        try: WAYS[way]()
        except error: raised = True
    return raised
def t3():
    out = {}
    for way in ("push", "sync"):
        for at in (1, 2, 3):
            raised = broken(way, at); note = json.loads((there() / MARK).read_text()); other = deck.sm.analyze_for_pull(deck.game(T), deck.conf()["Settings"], deck.plat, "Deck", lab.nas)[0]
            mine_ = sm.analyze_for_pull(pc.game(T), pc.conf()["Settings"], pc.plat, "PC", lab.nas)[0]; old = [c for n, c in kept().items() if "MIX" not in n]; saves = (has(pc), content(local / "Current"), old); CLOCK.offset += 5
            again = WAYS[way](); ok = raised and note["device"] == "PC" and note.get("failed") is True and other in ("busy", "uptodate") and mine_ == "local_ahead" and saves == ("pc", "pc", ["zero"])
            ok = ok and again == "pushed" and read(there() / "Current")["sub/b.sav"] == "pc|b" and whole(there() / "Current") and not (there() / MARK).exists() and not any("MIX" in n and "NotWhole" not in n for n in kept())
            out[way, at] = ok or (raised, note, other, mine_, saves, again, kept())
    return all(v is True for v in out.values()), out
check("3 a failed upload: its marker says so, nothing is lost, the next one makes it whole", t3)
def t4():
    out = {}
    def direct(): return pc.backup(T)
    def deck_later():
        os.utime(there() / MARK, (clock() - hours(3),) * 2); deck.sm.set_base("Deck", T, sm.read_meta(there())["digest"]); put(deck, "deck two"); return deck.backup(T)
    for who, send in (("after a game", push), ("Sync", sync), ("straight", direct), ("the other device", deck_later)):
        raised = broken("push", 2); mix = not whole(there() / "Current"); CLOCK.offset += 5; said = send(); names = kept()
        out[who] = raised and mix and whole(there() / "Current") and sum("MIX" in n for n in names) == 1 and all("NotWhole" in n for n in names if "MIX" in n) and "zero" in [c for n, c in names.items() if "MIX" not in n] or (raised, mix, said, names)
    sm.pid_alive = lambda pid: pid == ALIVE; return all(v is True for v in out.values()), out
check("4 what it left is never an ordinary version", t4)
def t5():
    raised = broken("push", 2, KeyboardInterrupt); note = json.loads((there() / MARK).read_text()); return raised and note.get("failed") is True, (raised, note)
check("5 the same after Ctrl+C", t5)
def t6():
    back("ahead"); real = sm.push_versions; sm.VERSIONS_FAILED.clear()
    def refuse(*a, **k): raise OSError("no room")
    sm.push_versions = refuse
    try: said = sync()
    finally: sm.push_versions = real
    noted = T in sm.VERSIONS_FAILED; sm.VERSIONS_FAILED.clear(); return said == "pushed" and content(there() / "Current") == "pc" and not (there() / MARK).exists() and noted, (said, noted)
check("6 older versions that cannot be sent are noted, the save is there", t6)

# ---- 7
DID = (("is not reachable", "offline"), ("Settled", "same"), ("already has the same", "same"), ("device's save is the newer one", "newer_here"), ("There is no backup", "nothing"), ("uploading this game right now", "busy"), ("Both devices changed", "both"),
       ("it waits for your choice", "waits"), ("Left for later", "later"), ("its programs wait", "linked"), ("Fetched", "fetched"), ("Could not fetch", "failed"), ("no save path", "nopath"), ("Kept this device's save", "kept"), ("changed", "changed"), ("Done", "restored"), ("Nothing was changed", "failed"), ("not whole", "failed"))
def t7():
    bad, seen = [], set(); wanted = ["same: nothing else", "ahead: nothing else", "theirs: nothing else", "both: nothing else", "theirs: an empty Current on the NAS", "ahead: no folder on the NAS", "theirs: marker another device's", "both: a linked game waits", "same: the NAS is away",
                                     "theirs: waits, restored here", "both: never in step, newer here", "same: waits, restored here", "both: waits, restored here"]
    for tag in wanted:
        for how, ask in {"fetch": lambda g, c, p: sm.pull_now(g, c, p), "settle": lambda g, c, p: sm.settle_one(g, c, p, None), "only": lambda g, c, p: sm.pull_now(g, c, p, None, only_choice=True), **{pick: (lambda pick: lambda g, c, p: sm.settle_one(g, c, p, lambda *a: pick))(pick) for pick in ("mine", "nas")}}.items():
            start, changes = SENT[tag]; back(start); HELD.clear(); CLOCKS.clear(); POLICY.clear(); CLOCK.offset += 5; [change() for change in changes]
            said = hush(ask, pc.game(T), pc.conf(), pc.plat); word_, should = sm.did_what(said), next((v for k, v in DID if k in said), "?"); seen.add(word_)
            if not word_ or word_ != should: bad.append((tag, how, word_, should, str(said)[:80]))
    HELD.clear(); pc.off = False; missing = {"fetched", "restored", "kept", "same", "newer_here", "both", "changed", "busy", "linked", "offline", "nothing", "later"} - seen
    return not bad and not missing and sm.did_what("Fetched by hand") == "", (bad[:6], missing)
check("7 every answer says in one word what happened", t7)

# ---- 8
def t8():
    out = {}
    for name, ahead, age_, want in (("the NAS 3 hours ahead, just begun", hours(3), 60, False), ("the NAS 3 hours behind, 3 hours old", -hours(3), hours(3), True), ("one clock, just begun", 0, 60, False), ("one clock, 3 hours old", 0, hours(3), True)):
        back("same"); marker(age=age_ - ahead); CLOCKS[:] = [ahead]; old = sm.old_marker(there() / MARK); root = lab.base / "roots"; shutil.rmtree(root, ignore_errors=True); shutil.copytree(there(), root / "Emu - Tale")
        os.utime(root / "Emu - Tale" / MARK, (clock() - age_ + ahead,) * 2); why = sm.layout_moves(root, [("Emu - ", "Emu")])[0][2]; CLOCKS.clear(); real = sm.clock_there; sm.clock_there = lambda folder: clock() + ahead
        import healthcheck
        said = io.StringIO()
        try:
            with contextlib.redirect_stdout(said): healthcheck.check_pending(sm, pc.conf(), pc.plat)
        finally: sm.clock_there = real
        out[name] = (old, why == "", "look stuck" in said.getvalue()) == (want,) * 3 or (old, why, said.getvalue()[-200:])
    return all(v is True for v in out.values()) and not sm.old_marker(there() / "no such marker"), out
check("8 an old marker by the clock of the NAS", t8)
def t9():
    back("same"); CLOCK.offset += 5; put(pc, "only here"); CLOCK.offset += 5; real = sm.write_json_atomic
    def write(path, *a, **k):
        if Path(path) == there() / "meta.json": raise KeyboardInterrupt
        return real(path, *a, **k)
    sm.write_json_atomic = write
    try: pc.backup(T)
    except KeyboardInterrupt: pass
    finally: sm.write_json_atomic = real
    was = content(there() / "Current"); put(pc, "played on"); CLOCK.offset += 5; said = sync(); return was == "only here" and "only here" in kept().values() and whole(there() / "Current"), (was, said, kept())
check("9 a save whose record was never written is kept", t9)
print("\n".join(res))
