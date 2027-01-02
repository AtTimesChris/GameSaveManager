"""15.7.0 checks. What and why:
backup - the record (meta.json) must describe what is really in Current, also when the game saves while its backup runs (before: the
fingerprint was taken after the copying, so the new save was never copied and never missed); a copy that stays wrong must stop.
Switch records from before 15.0 (they counted ExtraData0 / 1) must not make a complete copy look cut off; a copy that IS cut off must
still be refused. Fetch / Restore leave no half file. A damaged record is named once. pcwatch.py - a refused fetch is told once and tried
again only for a new copy; a hanging backup is named; the last five things; stopped after a power cut. romm.py - no token in an error."""
import contextlib, io, json, logging, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work); d = w / "PC"; shutil.copytree(progdir, d); res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:500]}")
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep; os.environ.setdefault("APPDATA", str(w))
nas, home = w / "nas", w / "save"; nas.mkdir(); fwd = lambda p: str(p).replace("\\", "/")
names = ["Alpha", "Beta", "Gamma", "Delta", "Switch - Old"]
(d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False, "DeviceName": "PC", "KeepInStep": False, "BackupRoots": {"Windows": fwd(nas), "Linux": fwd(nas)}},
                                          "Games": [{"Name": n, "Source": fwd(home / n), "Process": n.lower().replace(" ", "")} for n in names]}))
sm = load(d, "t1570"); quiet(sm); sys.path.insert(0, str(d)); sys.modules["savemanager"] = sm
for m in ("pcwatch", "romm"): sys.modules.pop(m, None)
import pcwatch, romm
assert pcwatch.__file__.startswith(str(d))
said = []
class Ear(logging.Handler):
    def emit(self, record): said.append(record.getMessage())
sm.log.addHandler(Ear()); sm.time.sleep = lambda s: None
config = sm.load_config(); st = config["Settings"]; games = {g["Name"]: g for g in config["Games"]}
def put(folder, files, when=1_760_000_000):
    for n, text in files.items():
        p = Path(folder) / n; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(text.encode()); os.utime(p, (when, when))
def back(name):
    with contextlib.redirect_stdout(io.StringIO()): return sm.backup_one_game(games[name], st, "Windows", nas, "PC", False)
cur = lambda name: {k: p.read_bytes().decode() for k, p in sm.list_files(sm.game_dir(nas, name) / "Current", [], []).items()}
true = lambda name: sm.folder_digest(sm.list_files(sm.game_dir(nas, name) / "Current", [], [])) == sm.read_meta(sm.game_dir(nas, name))["digest"]
report("1 version 15.7.0 or newer", sm.version_key(sm.__version__) >= sm.version_key("15.7.0"))

# ---- the game saves during its backup
copy = sm.copy_atomic
def meddle(when, what):
    """runs `what` once, right after the copy of the file called `when`"""
    left = [1]
    def one(src, dst):
        copy(src, dst)
        if Path(src).name == when and left: left.pop(); what()
    sm.copy_atomic = one
put(home / "Alpha", {"a": "one", "b": "one"}); back("Alpha")
put(home / "Alpha", {"a": "two"}, 1_760_000_100); meddle("a", lambda: put(home / "Alpha", {"a": "three", "b": "three"}, 1_760_000_200)); r = back("Alpha"); sm.copy_atomic = copy
report("2a a file saved again during the backup, and one that had not changed before: both are in the backup", r == "backed_up" and cur("Alpha") == {"a": "three", "b": "three"} and true("Alpha"), (r, cur("Alpha")))
n = [0]
def restless(src, dst):
    copy(src, dst); n[0] += 1
    if Path(src).name == "a": put(home / "Alpha", {"a": f"again {n[0]:04}"}, 1_760_000_300 + n[0])
put(home / "Alpha", {"a": "start"}, 1_760_000_290); sm.copy_atomic = restless; r = back("Alpha"); sm.copy_atomic = copy
report("2b a game that never stops saving: said, and the record still fits what is in the backup", r == "backed_up" and true("Alpha") and any("still saving" in s for s in said) and cur("Alpha")["a"] != (home / "Alpha/a").read_text(), cur("Alpha"))
r = back("Alpha"); report("2c the next backup takes the rest", r == "backed_up" and cur("Alpha")["a"] == (home / "Alpha/a").read_text() and true("Alpha") and back("Alpha") == "unchanged")
def broken(src, dst):
    copy(src, dst)
    if Path(src).name == "a" and "Current" in str(dst): Path(dst).write_bytes(b"x" * Path(src).stat().st_size)
old = sm.read_meta(sm.game_dir(nas, "Alpha")); put(home / "Alpha", {"a": "good save"}, 1_760_009_000); sm.copy_atomic = broken
try: back("Alpha"); stopped = ""
except OSError as error: stopped = str(error)
sm.copy_atomic = copy
report("2d a copy that stays wrong: stops, the record is not replaced", "is not the same as the save" in stopped and sm.read_meta(sm.game_dir(nas, "Alpha")) == old, stopped)
report("2e and the next good backup mends it", back("Alpha") == "backed_up" and cur("Alpha")["a"] == "good save" and true("Alpha"))
sm.READ_BACK_BYTES = 4; put(home / "Beta", {"big": "0123456789"}); r = back("Beta"); sm.READ_BACK_BYTES = 16 * 1024 * 1024
report("2f a file too big to read again is checked by size and date", r == "backed_up" and true("Beta"))

# ---- a Switch record of before 15.0
G = "Switch - Old"; shared = sm.game_dir(nas, G); save = {"save.bin": "the save"}
def deck(files, spoil=False):
    shutil.rmtree(shared, ignore_errors=True); put(shared / "Current", dict(files, ExtraData0="e", ExtraData1="e"), 1_760_000_500)
    every = {p.name: p for p in (shared / "Current").iterdir()}
    sm.write_json_atomic(shared / "meta.json", {"game": G, "last_device": "Deck", "last_backup": "2026-12-11T11:23:45.535", "digest": sm.folder_digest(every)})
    if spoil: (shared / "Current" / "save.bin").write_text("half")
state = lambda: sm.analyze_for_pull(games[G], st, "Windows", "PC", nas)
def now():
    with contextlib.redirect_stdout(io.StringIO()): return sm.pull_now(games[G], config, "Windows")
deck(save); put(home / G, save); sm.set_base("PC", G, "something else")
report("3a the same save on both sides is seen as the same", state()[0] == "uptodate" and "already has" in now())
report("3b a backup brings the record up to date and keeps who wrote it", back(G) == "unchanged" and true(G) and sm.read_meta(shared)["last_device"] == "Deck" and sm.get_base("PC", G) == sm.read_meta(shared)["digest"])
deck({"save.bin": "newer on the Deck"}); mine = sm.folder_digest(sm.list_files(home / G, [], [])); sm.set_base("PC", G, mine); text = now()
report("3c a newer one is fetched (it was refused before)", text.startswith("Fetched") and (home / G / "save.bin").read_text() == "newer on the Deck" and not (home / G / "ExtraData0").exists(), text)
report("3d after that both are the same", state()[0] == "uptodate")
put(home / G, {"save.bin": "played on"}, 1_760_100_000); r = back(G); report("3e a save made here afterwards goes up", r == "backed_up" and cur(G) == {"save.bin": "played on"} and true(G), r)
deck({"save.bin": "newest on the Deck"}, spoil=True); sm.set_base("PC", G, sm.folder_digest(sm.list_files(home / G, [], []))); text = now()
report("3f a copy that really is cut off is still refused", text.startswith("Could not fetch") and (home / G / "save.bin").read_text() == "played on", text)

# ---- fetch: no half file
put(home / "Gamma", {"s": "mine"}); real = shutil.copy2
def drop(src, dst, **k):
    if str(src).startswith(str(nas)) and Path(src).name == "s" and str(home) in str(dst): Path(dst).write_text("ha"); raise OSError("the NAS is gone")
    return real(src, dst, **k)
back("Gamma"); put(sm.game_dir(nas, "Gamma") / "Current", {"s": "theirs"}, 1_760_000_900); shutil.copy2 = drop
try:
    with contextlib.redirect_stdout(io.StringIO()): sm.restore_version(games["Gamma"], sm.game_dir(nas, "Gamma") / "Current", config, "Windows")
except OSError: pass
shutil.copy2 = real; report("4 the NAS drops out during a restore: the save here is still whole", (home / "Gamma" / "s").read_text() == "mine", (home / "Gamma" / "s").read_text())

# ---- records
bad = nas / "Bad"; put(bad, {"meta.json": '{"game": "Ba'}); said.clear(); a = [sm.read_meta(bad), sm.read_meta(bad)]
report("5a a damaged record is named, once", a == [{}, {}] and len([s for s in said if "DAMAGED RECORD" in s]) == 1, said)
report("5b no record at all is nothing special", sm.read_meta(nas / "None") == {} and len(said) == 1)
short = getattr(sm, "syncall_in_short", lambda *a: ""); report("6 Sync all in one line", "nothing to do" in short([], [], [], [], []) and short(["a"], ["b", "c"], [], ["d"], []) == "In short: 1 sent, 2 fetched, 1 NEED YOUR CHOICE.")

# ---- the watcher
notes, clock = [], [1_800_000_000.0]
x = pcwatch.Watcher(sm, "Windows", running=lambda: ({"none"}, set()), clock=lambda: clock[0], notice=lambda t, m: notes.append(m))
tries, pull = [], sm.pull_now
def counted(game, *a, **k): tries.append(game["Name"]); return pull(game, *a, **k)
sm.pull_now = counted
with contextlib.redirect_stdout(io.StringIO()): x.fetch(); x.fetch()
report("7a a copy that cannot be fetched: tried once, one notice", tries.count(G) == 1 and len([n for n in notes if G in n and "could not be fetched" in n]) == 1, (tries, notes))
deck({"save.bin": "good again"})
with contextlib.redirect_stdout(io.StringIO()): x.fetch()
report("7b a new copy on the NAS is tried again, and fetched", tries.count(G) == 2 and (home / G / "save.bin").read_text() == "good again", tries); sm.pull_now = pull
# ---- backups that never reached the NAS
local = w / "local"; x.settings["FallbackRoots"] = config["Settings"]["FallbackRoots"] = {"Windows": fwd(local), "Linux": fwd(local)}
def only_here(name, text, when):
    put(home / name, {"s": text}, 1_760_200_000)
    with contextlib.redirect_stdout(io.StringIO()): sm.backup_one_game(games[name], st, "Windows", local, "PC", False, True)
    m = sm.game_dir(local, name) / "meta.json"; data = json.loads(m.read_text()); data["last_backup"] = when; m.write_text(json.dumps(data))
only_here("Delta", "made without the NAS", "2031-01-01T10:00:00"); only_here("Gamma", "waits for a choice", "2031-01-01T10:00:00"); sm.note_conflict("PC", "Gamma", "changed on both devices")
asked = []
def sync(*words):
    asked.append(words)
    with contextlib.redirect_stdout(io.StringIO()): return sm.cmd_sync(None, config, "Windows") if works else 0
notes.clear(); x.command, works = sync, False; x.send_waiting(nas); x.send_waiting(nas)
report("7h a backup that cannot be sent: tried once, one notice, a save that needs a choice is not counted", asked == [("sync", "--quick")] and len(notes) == 1 and "Delta" in notes[0] and "Gamma" not in notes[0], (asked, notes))
only_here("Delta", "made later, also without", "2031-01-02T10:00:00"); works = True; notes.clear(); x.send_waiting(nas); x.send_waiting(nas)
report("7i the next one is sent, checked as Sync does it", len(asked) == 2 and cur("Delta") == {"s": "made later, also without"} and true("Delta") and not notes and x.waiting_here(nas) == {}, (asked, notes))
real = pcwatch.hidden; x.command = x.run_command
def hang(*a, **k): raise pcwatch.subprocess.TimeoutExpired("x", 1800)
pcwatch.hidden = hang; notes.clear(); x.save("p", ["Beta"], False); pcwatch.hidden = real
report("7c a backup that hangs is named as that", [n for n in notes if "Beta" in n] == ["Beta: the backup was stopped after 30 minutes. Does the NAS answer?"], notes)
for i in range(8): x.log(f"thing {i}")
x.next_fetch = 10**12; x.every_minute(clock[0]); data = json.loads(x.file("json").read_text()); report("7d the last five things are kept", [h[-7:] for h in data["history"]] == [f"thing {i}" for i in range(3, 8)], data["history"])
out = io.StringIO()
with contextlib.redirect_stdout(out): pcwatch.run(sm, config, "Windows", type("A", (), {"status": True})())
report("7e pcwatch --status shows them", out.getvalue().count("thing ") >= 5, out.getvalue())
if sys.platform.startswith("win"):
    data["pid"] = 999_999_999; x.file("json").write_text(json.dumps(data)); report("7f after a power cut: not running, at once", pcwatch.status(sm, "PC")[0] is False, pcwatch.status(sm, "PC"))
    hold = pcwatch.only_one(sm.SCRIPT_DIR); report("7g a watcher that holds its name runs", bool(hold) and pcwatch.status(sm, "PC")[0] is True); pcwatch.let_go(hold)

# ---- the token
for n, token in enumerate(("secret-token-1570\n", "secret-token-1570")):
    try: romm.Api("http://127.0.0.1:9", token, timeout=2).call("GET", "/api/x"); text = "no error"
    except romm.RommError as error: text = str(error)
    report(f"8{'ab'[n]} the token is not in the error message", "not reachable" in text and "secret-token" not in text, text)

# ---- a notice: a game's name is text, never a command
seen = {}; pcwatch.hidden = lambda command, **k: seen.update(command=command, env=k.get("env") or {}); evil = "Game'; $(calc) `whoami` \"x"
pcwatch.show_notice("t", evil); pcwatch.hidden = real
report("9 the name goes through the environment, not through the command", evil not in " ".join(seen["command"]) and "calc" not in " ".join(seen["command"]) and seen["env"]["GSM_TEXT"] == evil)
print("\n".join(res))
