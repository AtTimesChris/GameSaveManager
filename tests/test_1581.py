"""15.8.1 checks. What and why (two made-up devices, PC and Deck, one made-up NAS and RomM; no real save is touched):
1-7   RomM: three Switch saves became a zip inside a zip, because a link of the old kind (one file) wrote the other device's whole zip as the
      save. The save itself must come out, also when it is wrapped several times; a zip that is the game's own format stays as it is; a wrapped
      save is never sent; an old link must stop fetching the same save at every sync.
8-14  A save that was rejected in NEEDS YOU stayed in the local backup folder and was newer by date, so Sync, the Deck's timer and the next
      launch sent it over the chosen one, and the other device took it. It may never come back, also when 15.8.0 left it there or the
      refresh fails; it must stay in Versions; honest offline work must still be sent.
15-18 "Keep this device's save" must send the save that was shown, not what the local backup folder happens to hold.
23-30 What two reviewers broke in the first form of these fixes: a NAS that goes away or changes during the refresh, one kept version, a failed
      refresh and an undo, "keep mine" sent by a launch, two emulators kept apart on purpose.
19-20 The health check names a wrapped save and a Windows path under a Deck key (both were found by hand on 2026-12-22)."""
import argparse, contextlib, hashlib, io, json, os, re, shutil, sys, time, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work); nas = w / "nas"; nas.mkdir(); res = []; D = {}
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:500]}")
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep
fwd = lambda p: str(p).replace("\\", "/")
tick = [0]
def stamp(author):                                          # each version its own second, without waiting for it
    tick[0] += 1; return time.strftime("%Y-%m-%d__%H-%M-%S", time.localtime(time.time() - 9000 + tick[0])) + "__" + author
NAMES = ["Alpha", "Bravo", "Charlie", "Delta", "Echo", "Foxtrot", "Golf", "Hotel", "India", "Juliet", "Kilo", "Lima", "Mike", "November", "Oscar", "Papa"]
for dev, plat in (("Deck", "SteamDeck"), ("PC", "Windows")):
    d = w / dev; shutil.copytree(progdir, d); (w / f"local{dev}").mkdir()
    (d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False, "DeviceName": dev, "KeepInStep": False, "BackupRoots": {plat: fwd(nas)},
        "FallbackRoots": {plat: fwd(w / f"local{dev}")}}, "Games": [{"Name": n, "Source": fwd(w / "savePC" / n), "SourceSteamDeck": fwd(w / "saveDeck" / n),
        "Exclude": ["skip.me"] if n == "Golf" and dev == "Deck" else []} for n in NAMES]}))
    sm = load(d, "t1581" + dev); quiet(sm); sm.make_stamp = stamp; c = sm.load_config(); D[dev] = (sm, plat, c, c["Settings"], {g["Name"]: g for g in c["Games"]})
# 16.0: a restore and a choice ask first whether a game is open (solving.something_runs). This Deck's list of programs is made up: only Steam's own screen runs
sys.path.insert(0, str(w / "Deck")); import pcwatch; pcwatch.proc_commands = lambda proc="/proc": [(5, ["/usr/bin/gamescope-wl", "--steam"])]
def hush(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out): r = f(*a, **k)
    return r, out.getvalue()
clock = [time.time() - 100000]
def save(dev, game, files):
    p = w / f"save{dev}" / game; shutil.rmtree(p, ignore_errors=True); clock[0] += 100
    for n, t in files.items(): (p / n).parent.mkdir(parents=True, exist_ok=True); (p / n).write_text(t); os.utime(p / n, (clock[0], clock[0]))
rd = lambda p: {q.relative_to(p).as_posix(): q.read_text() for q in p.rglob("*") if q.is_file()} if p.exists() else {}
live = lambda dev, g: rd(w / f"save{dev}" / g)
folder = lambda root, g: D["PC"][0].game_dir(root, g)
cur = lambda g: rd(folder(nas, g) / "Current")
local = lambda dev, g: folder(w / f"local{dev}", g)
kept = lambda root: [rd(v) for v in sorted((root / "Versions").iterdir())] if (root / "Versions").is_dir() else []
def later(dev, g, seconds=60):                              # instead of waiting: this local backup was made a minute later
    m = local(dev, g) / "meta.json"; data = json.loads(m.read_text()); at = sm_time(data["last_backup"]) + seconds
    data["last_backup"] = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(at)); m.write_text(json.dumps(data))
sm_time = lambda text: time.mktime(time.strptime(text[:19], "%Y-%m-%dT%H:%M:%S"))
def played(dev, g, online=True):
    sm, plat, c, st, G = D[dev]; real = sm.reachable
    if not online: sm.reachable = lambda p, *a, **k: False if Path(p) == nas or nas in Path(p).parents else real(p, *a, **k)
    try: return hush(sm.post_game_backup, G[g], st, plat, dev)[0]
    finally: sm.reachable = real
def syncall(dev): sm, plat, c, st, G = D[dev]; return hush(sm.cmd_syncall, argparse.Namespace(yes=True, only="", skip="", preview=False), sm.load_config(), plat)[1]
def sync(dev):
    sm, plat, c, st, G = D[dev]; said = []; real = sm.log.warning
    sm.log.warning = lambda text, *a, **k: said.append(text % a if a else text)
    try: hush(sm.cmd_sync, None, c, plat)
    finally: sm.log.warning = real
    return said
def settle(dev, g, pick):
    sm, plat, c, st, G = D[dev]; asked = []
    return hush(sm.settle_one, G[g], c, plat, lambda game, det: asked.append(1) or pick)[0], len(asked)
def both_changed(g, how="nas"):
    save("PC", g, {"s": "start"}); played("PC", g); save("Deck", g, {"s": "start"}); syncall("Deck")
    save("PC", g, {"s": "PC progress"}); played("PC", g); save("Deck", g, {"s": "Deck rejected"}); played("Deck", g, False); later("Deck", g); syncall("Deck")

# ---------------------------------------------------------------- RomM
for name in ("romm", "gameids"): sys.modules.pop(name, None)
sys.path.insert(0, str(w / "Deck")); import romm; romm.save = lambda sm, data: None
deck, plat, conf, st, games = D["Deck"]
class Api:
    def __init__(self, content, name): self.content, self.name, self.sent = content, name, []
    def call(self, method, path, query=None, body=None, files=None, raw=False):
        if raw: return self.content
        if method == "POST": self.sent.append(files["saveFile"]); return {}
        return [{"id": 1, "rom_id": 1, "slot": romm.SLOT, "content_hash": romm.zip_fingerprint(self.content) or hashlib.md5(self.content).hexdigest(), "updated_at": "2026", **({"file_name": self.name} if self.name else {})}]
def zipped(name, data, times=1):
    for _ in range(times):
        p = w / "tmp" / name; p.parent.mkdir(exist_ok=True); p.write_bytes(data); data = romm.zip_bytes({name: p})
    return data
def fetch(g, api, base_is_mine=True, kind="file"):
    path = next(p for p in (w / "saveDeck" / g).iterdir()); mine = hashlib.md5(path.read_bytes()).hexdigest()
    data = {"links": {g: {"rom_id": 1, "kind": kind}}, "base": {g: mine} if base_is_mine else {}}
    what, text, det = romm.plan_one(deck, api, data, games[g], st, plat)
    done = hush(romm.do_download, deck, api, data, games[g], det, st, plat, "Deck")[0] if what == "download" else ""
    return what, done, data
save("Deck", "Alpha", {"user.dat": "old"}); what, done, data = fetch("Alpha", Api(zipped("user.dat", b"REAL"), "Alpha.zip"))
again = romm.plan_one(deck, Api(zipped("user.dat", b"REAL"), "Alpha.zip"), data, games["Alpha"], st, plat)[0]
report("1 old link, the other device sent a zip: the save itself is put in place", (what, live("Deck", "Alpha")) == ("download", {"user.dat": "REAL"}), (what, done, live("Deck", "Alpha")))
report("2 the link compares zips from then on: the next sync says 'same'", data["links"]["Alpha"]["kind"] == "zip" and again == "same", (data, again))
save("Deck", "Alpha", {"user.dat": "old"}); _, done, _ = fetch("Alpha", Api(zipped("user.dat", b"REAL", 3), "Alpha.zip"))
report("3 a save in RomM that was wrapped three times comes out as the save", live("Deck", "Alpha") == {"user.dat": "REAL"}, done)
save("Deck", "Alpha", {"user.dat": "old"}); _, done, _ = fetch("Alpha", Api(zipped("user.dat", b"REAL", 2), ""))
one = live("Deck", "Alpha"); save("Deck", "Alpha", {"user.dat": "old"}); _, refused, _ = fetch("Alpha", Api(zipped("other.dat", b"X"), ""))
report("4 RomM names no file: the content decides; a zip of other files is refused and the save stays", one == {"user.dat": "REAL"} and refused.startswith("NOT") and live("Deck", "Alpha") == {"user.dat": "old"}, (one, refused))
box = io.BytesIO()
with zipfile.ZipFile(box, "w", zipfile.ZIP_DEFLATED) as z: z.writestr("save.zip", "level 1"); z.writestr("info", "x")
native = box.getvalue(); alone = romm.unwrap(native, "save.zip")
box = io.BytesIO()
with zipfile.ZipFile(box, "w") as z: z.writestr("save.zip", "level 1")
report("5 a game whose own save is a zip is left alone", alone == (native, 0) and romm.unwrap(box.getvalue(), "save.zip")[1] == 0 and romm.unwrap(b"PK\x03\x04 broken", "a") == (b"PK\x03\x04 broken", 0))
p = w / "saveDeck" / "Alpha" / "user.dat"; p.write_bytes(zipped("user.dat", b"REAL", 2)); api = Api(b"", ""); data = {"links": {"Alpha": {"rom_id": 1}}, "base": {}}
said = romm.do_upload(deck, api, data, games["Alpha"], {"local": "x", "path": p, "payload": romm.save_payload(deck, games["Alpha"], st, plat, {"kind": "zip"})[0]})
report("6 a wrapped save is not sent, and it says what to do", said.startswith("NOT sent") and "Restore" in said and not api.sent and not data["base"], said)
save("Deck", "Alpha", {"card.mcd": "old card"}); what, done, data = fetch("Alpha", Api(b"new card", "card.mcd"))
report("7 a memory card (one file on both sides) works as before", live("Deck", "Alpha") == {"card.mcd": "new card"} and data["links"]["Alpha"]["kind"] == "file", (what, done))

# ---------------------------------------------------------------- the rejected save
both_changed("Bravo"); said = settle("Deck", "Bravo", "nas"); said_sync = sync("Deck")
report("8 the save you rejected is not sent by Sync", live("Deck", "Bravo") == cur("Bravo") == {"s": "PC progress"} and said[1] == 1, (said, cur("Bravo")))
report("9 it is still in Versions, and Sync warns about nothing", {"s": "Deck rejected"} in kept(local("Deck", "Bravo")) and not said_sync, (kept(local("Deck", "Bravo")), said_sync))
sys.modules["savemanager"] = deck; sys.modules.pop("sendwaiting", None); import sendwaiting
found = sendwaiting.waiting(deck, st, plat, "Deck", nas); step2 = deck.push_to_nas("Bravo", local("Deck", "Bravo"), folder(nas, "Bravo"), "Deck"); syncall("PC")
report("10 nothing waits for the Deck's timer, step 2 of a launch sends nothing, the PC keeps its save", "Bravo" not in found and step2 == "same" and live("PC", "Bravo") == {"s": "PC progress"}, (found, step2))
def as_1580_left_it(g):                                     # the choice was made, but the local backup still holds the rejected save
    both_changed(g); keep = w / "aside"; shutil.rmtree(keep, ignore_errors=True); shutil.copytree(local("Deck", g), keep)
    settle("Deck", g, "nas"); shutil.rmtree(local("Deck", g)); shutil.copytree(keep, local("Deck", g))
as_1580_left_it("Charlie"); said = sync("Deck")
report("11 a rejected save that 15.8.0 left behind is not sent either", cur("Charlie") == {"s": "PC progress"} and rd(local("Deck", "Charlie") / "Current") == {"s": "PC progress"} and not said, (cur("Charlie"), said))
both_changed("Delta"); real = deck.backup_one_game; deck.backup_one_game = lambda *a, **k: "refused"
try: settle("Deck", "Delta", "nas")
finally: deck.backup_one_game = real
no_time = "last_backup" not in json.loads((local("Deck", "Delta") / "meta.json").read_text()); step2 = deck.push_to_nas("Delta", local("Deck", "Delta"), folder(nas, "Delta"), "Deck")
report("12 no room for the refresh: the old local backup is still never the newer one", no_time and step2 == "stale_local" and cur("Delta") == {"s": "PC progress"}, (no_time, step2))
save("Deck", "Bravo", {"s": "Deck plays on"}); played("Deck", "Bravo", False); later("Deck", "Bravo"); sync("Deck")
report("13 work done afterwards without the NAS is sent as before", cur("Bravo") == {"s": "Deck plays on"} and {"s": "PC progress"} in kept(folder(nas, "Bravo")), cur("Bravo"))
save("PC", "Golf", {"s": "1", "skip.me": "a"}); played("PC", "Golf"); save("Deck", "Golf", {"s": "0"}); played("Deck", "Golf", False)
save("PC", "Golf", {"s": "2", "skip.me": "b"}); played("PC", "Golf"); syncall("Deck"); settle("Deck", "Golf", "nas"); part = live("Deck", "Golf"); sync("Deck"); syncall("Deck"); again = played("Deck", "Golf")
report("14 a file this device leaves out is not lost on the NAS by the refresh, by Sync, Sync all or a backup without a change", part == {"s": "2"} and cur("Golf") == {"s": "2", "skip.me": "b"} and again[1] == "same" and "Golf" not in deck.waiting_conflicts("Deck"), (part, cur("Golf"), again))
save("Deck", "Golf", {"s": "3 Deck plays on"}); played("Deck", "Golf"); syncall("PC")
report("14b work done afterwards reaches the other device: the record fits the copy", live("PC", "Golf").get("s") == "3 Deck plays on" and {"s": "2", "skip.me": "b"} in kept(folder(nas, "Golf")) + kept(local("PC", "Golf")), (live("PC", "Golf"), cur("Golf")))

# ---------------------------------------------------------------- keep mine
both_changed("Echo"); save("Deck", "Echo", {"s": "Deck, the one shown"}); said = settle("Deck", "Echo", "mine"); sync("Deck")
report("15 'keep mine' sends the save that is here, not the older local backup", cur("Echo") == {"s": "Deck, the one shown"} and {"s": "PC progress"} in kept(folder(nas, "Echo")), (said, cur("Echo")))
report("16 after that the choice is used up: the check for another game's save counts again", "Echo" not in deck.load_conflicts("Deck"), deck.load_conflicts("Deck"))
save("PC", "Foxtrot", {"good.sav": "good"}); played("PC", "Foxtrot"); save("Deck", "Foxtrot", {"good.sav": "good"}); syncall("Deck"); save("Deck", "Foxtrot", {"other.dat": "another game"}); played("Deck", "Foxtrot", False); later("Deck", "Foxtrot")
save("Deck", "Foxtrot", {"good.sav": "good"}); deck.note_conflict("Deck", "Foxtrot", "laid out differently: looks like another game's save"); said = settle("Deck", "Foxtrot", "mine"); said_sync = sync("Deck"); syncall("PC")
report("17 two equal saves are not offered as a choice; the other game's save goes nowhere", said[1] == 0 and "Settled" in said[0] and "Foxtrot" not in deck.waiting_conflicts("Deck") and cur("Foxtrot") == live("PC", "Foxtrot") == {"good.sav": "good"}, (said, cur("Foxtrot")))
save("PC", "Hotel", {"s": "start"}); played("PC", "Hotel"); save("Deck", "Hotel", {"s": "Deck old"}); played("Deck", "Hotel", False); aside = w / "old"; shutil.copytree(local("Deck", "Hotel"), aside)
save("PC", "Hotel", {"s": "PC 1"}); played("PC", "Hotel"); save("Deck", "Hotel", {"s": "PC 1"}); syncall("Deck"); shutil.rmtree(local("Deck", "Hotel")); shutil.copytree(aside, local("Deck", "Hotel"))
save("PC", "Hotel", {"s": "PC 2"}); played("PC", "Hotel"); said = sync("Deck"); syncall("Deck")
report("18 no false 'both changed' for a save that did not change here (Xenoblade, 16-12)", not [l for l in said if "Hotel" in l] and live("Deck", "Hotel") == {"s": "PC 2"}, said)

# ---------------------------------------------------------------- the health check
sys.modules.pop("healthcheck", None); import healthcheck
save("Deck", "India", {"a": "x"}); (w / "saveDeck" / "India" / "a").write_bytes(zipped("a", b"REAL", 2)); (w / "Deck" / "RomM.json").write_text(json.dumps({"links": {"India": {"rom_id": 1}, "Bravo": {"rom_id": 2}}}))
said = "\n".join(l for l in hush(healthcheck.check_damage, deck, conf, plat)[1].splitlines() if "Windows path" not in l and "The Deck cannot" not in l)
report("19 health names a save that is a zip of itself, and only that one", "India" in said and "Bravo" not in said and "Restore" in said, said)
wrong = dict(conf, Games=conf["Games"] + [{"Name": "Longshot", "Source": "D:\\x", "SwitchSourceSteamDeck": "D:\\x\\y"}, {"Name": "Fine", "Source": "D:\\x", "SourceSteamDeck": "/home/deck/x"}])
said = hush(healthcheck.check_damage, deck, wrong, plat)[1]
report("20 health names a Windows path under a Deck key", "Longshot" in said and "SwitchSourceSteamDeck" in said and "Fine" not in said, said)
both_changed("Juliet"); real = deck.backup_one_game; deck.backup_one_game = lambda *a, **k: "refused"; save("Deck", "Juliet", {"s": "Deck, the one shown"})
try: settle("Deck", "Juliet", "mine"); step2 = deck.push_to_nas("Juliet", local("Deck", "Juliet"), folder(nas, "Juliet"), "Deck"); sync("Deck")
finally: deck.backup_one_game = real
before = cur("Juliet"); sync("Deck")
report("21 'keep mine' without room for a new local backup: nothing wrong is sent, and the choice is carried out once there is room", step2 == "stale_local" and before == {"s": "PC progress"} and cur("Juliet") == {"s": "Deck, the one shown"}, (step2, before, cur("Juliet")))
# ---------------------------------------------------------------- found by the reviewers of 15.8.1, before it was installed
def fetching(g, meanwhile):                                 # something happens on the NAS after the files are in place, before the refresh
    save("PC", g, {"s": "start"}); played("PC", g); save("Deck", g, {"s": "start"}); syncall("Deck"); played("Deck", g); save("PC", g, {"s": "PC 1", "sub/b": "3"}); played("PC", g)
    real = deck.step_now; deck.step_now = lambda s, p, when="", *a, **k: (meanwhile() if "fetch" in when else None) and [] or []
    try: syncall("Deck")
    finally: deck.step_now = real
gone = w / "gone"; fetching("Kilo", lambda: folder(nas, "Kilo").rename(gone)); held = rd(local("Deck", "Kilo") / "Current"); gone.rename(folder(nas, "Kilo")); sync("Deck")
report("23 the NAS goes away during the refresh: the local backup is not emptied", held == live("Deck", "Kilo") == cur("Kilo") == {"s": "PC 1", "sub/b": "3"}, (held, cur("Kilo")))
try: deck.mirror_folder(w / "not there", local("Deck", "Kilo") / "Current"); refused = False
except OSError: refused = True
report("24 a folder that is not there never counts as an empty one", refused and rd(local("Deck", "Kilo") / "Current") == held)
fetching("Lima", lambda: (save("PC", "Lima", {"s": "PC 2 newest"}), played("PC", "Lima"))); save("Deck", "Lima", {"s": "Deck plays on from PC 1"}); sync("Deck"); syncall("Deck")
report("25 the other device uploads during the refresh: its newer save is not replaced, you are asked", cur("Lima") == {"s": "PC 2 newest"} and "Lima" in deck.waiting_conflicts("Deck"), (cur("Lima"), deck.waiting_conflicts("Deck")))
one = dict(games["Mike"], VersionCount=1); alone = dict(st, BackupRoots={plat: fwd(w / "no nas")})
for text in ("v1", "v2"): save("Deck", "Mike", {"s": text}); hush(deck.backup_one_game, one, st, plat, w / "localDeck", "Deck", False, True)
v1 = next(v for v in (local("Deck", "Mike") / "Versions").iterdir()); aside = w / "v1"; shutil.copytree(v1, aside); save("Deck", "Mike", {"s": "v3 not backed up"})
said = hush(deck.restore_version, one, aside, dict(conf, Settings=alone), plat)[0]; versions = kept(local("Deck", "Mike")); snap = deck.find_last_prerestore(one, alone, plat, "Deck")
report("26 keeping one version: a restore does not throw away the snapshot it has just made", live("Deck", "Mike") == {"s": "v1"} and {"s": "v3 not backed up"} in versions and snap is not None, (said, versions))
both_changed("November"); real = deck.backup_one_game; deck.backup_one_game = lambda *a, **k: "refused"
try: settle("Deck", "November", "nas")
finally: deck.backup_one_game = real
asking, deck.ask = deck.ask, lambda prompt: "y"          # 15.9.3: an undo asks whether the other devices get this save too
hush(deck.undo_last_restore, games["November"], conf, plat, lambda text: True); deck.ask = asking; later("Deck", "November"); sync("Deck")
report("27 a refresh that failed, then an undo: the work that waited is sent after all", live("Deck", "November") == cur("November") == {"s": "Deck rejected"}, (live("Deck", "November"), cur("November")))
both_changed("Oscar"); settle("Deck", "Oscar", "mine"); later("Deck", "Oscar"); how = played("Deck", "Oscar")[1]
report("28 'keep mine' sent by the backup after a game: the other device's save is in Versions, as promised", how == "pushed" and cur("Oscar") == {"s": "Deck rejected"} and {"s": "PC progress"} in kept(folder(nas, "Oscar")) and not list((folder(nas, "Oscar") / "Versions").glob("*.partial")), (how, kept(folder(nas, "Oscar"))))
deck.keep_mine("Deck", "Oscar"); sync("Deck")
report("29 both copies are the same: a 'keep mine' from before is used up", "Oscar" not in deck.load_conflicts("Deck"), deck.load_conflicts("Deck"))
other = w / "saveDeck" / "Papa other emulator"; switch = dict(games["Papa"], SwitchCopies=[{"path": fwd(other), "emulator": "B"}]); held_conf = dict(conf, Games=[switch])
save("PC", "Papa", {"s": "start"}); played("PC", "Papa"); save("Deck", "Papa", {"s": "start"}); syncall("Deck"); save("Deck", "Papa", {"s": "A, played offline"}); played("Deck", "Papa", False); later("Deck", "Papa")
other.mkdir(); (other / "s").write_text("B, kept apart"); os.utime(other / "s", (clock[0] + 500, clock[0] + 500)); hush(deck.cmd_sync, None, held_conf, plat)
report("30 two emulators kept apart on purpose: the backup that waits is sent, not the other emulator's save", cur("Papa") == {"s": "A, played offline"}, cur("Papa"))
out = hush(healthcheck.health, deck, dict(conf, Games=[]), plat)[1]
report("22 the whole health check runs with the new check in it", "crashed" not in out and "HEALTH CHECK" in out, [l for l in out.splitlines() if "crash" in l])
print("\n".join(res))
