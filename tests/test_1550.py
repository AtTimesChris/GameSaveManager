"""15.5.0 checks. What and why:
saveread.py - the furthest copy is read from inside the saves; it must never call a copy furthest on a date, a size or a mixed result,
never change anything while comparing, and keep the old save when a copy is chosen. The comparison screen must fit the gaming window and be
shown in restore, "changed on both devices" and keep in step. RomM - one question for all saves gives the same plan; "not there" is asked
again (or a save would be sent twice); the token never follows a redirect to another host. Backup that does not fit: not started."""
import argparse, contextlib, io, json, os, shutil, struct, sys, threading, types, urllib.error, zipfile, zlib
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh, write
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:700]}")
w = Path(work); d = w / "PC"; shutil.copytree(progdir, d)
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep
for k in ("SteamTenfoot", "SteamGamepadUI", "SteamGameId", "SteamAppId", "SteamOverlayGameId"): os.environ.pop(k, None)
nas, loc, saves = w / "nas", w / "local", w / "saves"
for p in (nas, loc): p.mkdir()
def timed(folder, seconds, when): write(str(folder), "save.json", json.dumps({"player": {"totalPlayTime": seconds}}), when)
games = []
for name in ("Alpha", "Beta", "Plain"):
    timed(saves / name, 3600, 1700000000); games.append({"Name": name, "Source": str(saves / name), "Platform": "x"})
(saves / "Plain" / "save.json").write_text("no progress here")
(d / "Games.json").write_text(json.dumps({"Settings": {"DeviceNames": {"Windows": "PC"}, "BackupRoots": {"Windows": str(nas)},
    "FallbackRoots": {"Windows": str(loc)}, "SharedConfig": False}, "Games": games}))
sm = load(d, "t1550"); quiet(sm); sys.path.insert(0, str(d)); sys.modules["savemanager"] = sm
for m in ("saveread", "romm", "instep", "gameids"): sys.modules.pop(m, None)
import saveread as r, romm, instep
assert str(sm.SCRIPT_DIR).startswith(str(w)) and r.__file__.startswith(str(d))
conf = lambda: sm.expand_games(sm.load_config(), "Windows")
def out_of(fn, *a, answers=(), **k):
    out, real, it = io.StringIO(), sm.ask, iter(answers)
    def ask(prompt): print(prompt); return next(it, "")
    sm.ask = ask
    try:
        with contextlib.redirect_stdout(out): code = fn(*a, **k)
    finally: sm.ask = real
    return code, out.getvalue()
back = lambda name: out_of(sm.cmd_backup, argparse.Namespace(game=name, skip=[], platform=None, dry_run=False, force_nas=False), conf(), "Windows")
report("1 version 15.5.0 or newer, saveread.py is installed", sm.version_key(sm.__version__) >= sm.version_key("15.5.0") and "saveread.py" in sm.PROGRAM_FILES)

# ---- readers, on made-up saves laid out as in docs/SAVE_FORMATS.md
def files(**named):
    folder = w / "r" / str(len(list((w / "r").glob("*"))) if (w / "r").exists() else 0); found = {}
    for name, data in named.items():
        name = name.replace("__", "/").replace("_DOT_", "."); p = folder / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data); found[name] = p
    return found
def slot(hearts, when=5): b = bytearray(208); b[:4] = b"Sm\x01\0"; struct.pack_into("<I", b, 0x18, when); b[0x26] = hearts; b[0x27] = 1; b[0x30:0x35] = b"Field"; return bytes(b)
z = r.read(files(save_DOT_meta=b"head" + slot(7) + slot(11) + slot(20, 0)), "01008CF01BAAC000")
report("2a Zelda Echoes: the slot with most hearts, an empty slot does not count", r.numbers(z) == {"Hearts": 11} and "Field" in r.short(z), z)
kirby = bytes([0x81]) + b"\xa4root" + bytes([0x82, 1]) + bytes([0xa0 + 17]) + b"ClearPercentCache" + bytes([4, 42])
report("2b Kirby: MessagePack", r.numbers(r.read(files(file0=kirby), "01004D300C5AE000")) == {"Percent": 42})
dread = b"xx" + b"PlayTime\0" + b"12345678" + struct.pack("<f", 7200) + b"ITEM_MAX_LIFE\0" + b"12345678" + struct.pack("<f", 299)
report("2c Metroid Dread", r.numbers(r.read(files(profile0__common_DOT_bmssv=dread), "010093801237C000")) == {"Play time": 7200.0, "Energy": 299.0})
sparks = b"\0\0\0\0" + zlib.compress(b"myMainQuestsCompletionRatio = 0.5, myPlayTime = { myMilliseconds = l3600000, }, mySideQuestsCompletionRatio = 0.1")
report("2d Sparks of Hope", r.short(r.read(files(user__SHK_Metadata_DOT_SAVE=sparks), "0100317013770000")) == "Play time 1:00 h, Main quests 50%, Side quests 10%")
gvas = b"GVAS" + b"\0" * 20 + b"TotalPlayTimeSeconds\0" + struct.pack("<I", 14) + b"FloatProperty\0" + struct.pack("<II", 4, 0) + b"\0" + struct.pack("<f", 5400) + b"\0" * 8
g = r.read(files(a_DOT_sav=gvas), "", "Some game"); report("2e an Unreal Engine save: play time by its name, only a guess", r.numbers(g) == {"Play time": 5400.0} and g["guess"], g)
report("2f names that are no play time are not used", not any(r.TIME_NAME.match(n) for n in ("TimesPlayed", "Level", "LastPlayTimeZone", "PlayTimeLimitOption")) and r.TIME_NAME.match("playtime0") and r.TIME_NAME.match("total_time_played"))
report("2g a damaged save never crashes: not readable", all(r.read(files(**{n: b"\xc1\xff\x00junk" * 40}), t, t) is None for n, t in (("file0", "01004D300C5AE000"), ("main", "0100A3D008C5C000"), ("save_DOT_meta", "01008CF01BAAC000"))))

# ---- who is furthest
R = lambda **n: {"facts": [r.fact(k, v) for k, v in n.items()], "guess": False}
report("3a higher in everything: furthest", r.judge([R(Hearts=7, Time=5), R(Hearts=11, Time=5)])[0] == 1)
report("3b more time but fewer hearts: not sure", r.judge([R(Hearts=7, Time=9), R(Hearts=11, Time=5)])[0] is None)
report("3c the same progress, or one not readable: not sure", r.judge([R(Hearts=7), R(Hearts=7)])[0] is None and r.judge([R(Hearts=7), None])[0] is None)

# ---- compare: a real round with a NAS copy that is further although it is OLDER
timed(saves / "Alpha", 36000, 1600000000); back("Alpha"); timed(saves / "Alpha", 3600, 1700000000)
back("Beta"); back("Plain"); (saves / "Plain" / "save.json").write_text("something else"); os.utime(saves / "Plain" / "save.json", (1700009999, 1700009999))
stamp = lambda: sorted((str(p), p.stat().st_mtime_ns) for root in (nas, loc, saves) for p in root.rglob("*") if p.is_file())
before = stamp(); code, out = out_of(sm.run_module, "saveread", conf(), "Windows", argparse.Namespace(game=None))
report("4a all games: the older but further NAS copy is found, the unreadable one is named, nothing is changed", code == 0 and "FURTHER SOMEWHERE ELSE" in out
       and "play time 10:00 h against 1:00 h" in out and "Plain" in out.split("cannot be read")[1] and "Beta" not in out and stamp() == before, out)
code, out = out_of(sm.run_module, "saveread", conf(), "Windows", argparse.Namespace(game="Alpha"), answers=[""])
report("4b one game: marked FURTHEST; Enter changes nothing", "<== FURTHEST" in out and "Nothing was changed" in out and stamp() == before, out)
code, out = out_of(sm.run_module, "saveread", conf(), "Windows", argparse.Namespace(game="Alpha"), answers=["2", "n"])
report("4c choosing shows both next to each other and asks again; n changes nothing", "<- further" in out and "<- newer" in out and stamp() == before, out)
code, out = out_of(sm.run_module, "saveread", conf(), "Windows", argparse.Namespace(game="Alpha"), answers=["2", "y"])
kept = [p for p in nas.rglob("save.json") if "PreRestore" in str(p)] + [p for p in loc.rglob("save.json") if "PreRestore" in str(p)]
report("4d y: the further save is in place and the one from before is kept", "36000" in (saves / "Alpha" / "save.json").read_text() and kept and "3600}" in kept[0].read_text(), (out[-300:], kept))

other = {"Save0.sav": w / "x.sav"}; other["Save0.sav"].write_text("x"); mine = {"save.json": saves / "Beta" / "save.json"}
report("4e a copy without one file of this game is called out, never ranked", "another game" in r.odd(sm, mine, other) and r.odd(sm, mine, mine) == ""
       and "another game" in sm.compare_lines(games[0], mine, other, ("a", "b"))[-1])

# ---- the screen
one, two = {"save.json": saves / "Beta" / "save.json"}, {"save.json": saves / "Alpha" / "save.json"}
lines = sm.compare_lines(games[0], one, two, ("A very long name for the copy on the left side of it", "Right"))
report("5a fits 88 columns, is clear about the result", lines and max(map(len, lines)) <= 84 and "=> Probably further: RIGHT" in lines[-1], lines)
report("5b the same save is called the same", sm.compare_lines(games[0], one, one, ("a", "b"))[-1].strip() == "=> The same save.")
report("5c something broken never stops a choice", sm.compare_lines(games[0], {"x": w / "gone"}, one, ("a", "b")) == [])
timed(saves / "Beta", 7200, 1700005000); back("Beta")
code, out = out_of(sm.cmd_restore, argparse.Namespace(game="Beta"), conf(), "Windows", answers=["2", "", ""])
report("5d restore: how far each point is, both saves side by side, one line a file, and Enter cancels", "how far: Play time 1:00 h" in out and "YOUR SAVE HERE NOW" in out
       and "replace   save.json" in out and "Cancelled" in out and "7200" in (saves / "Beta" / "save.json").read_text(), out)
code, out = out_of(sm.choose_conflicts, {"Settings": {}, "Games": []}, "Windows", [])
real = sm.settle_one; sm.settle_one = lambda game, c, p, choose: choose(game, {"device": "Deck", "remote_files": two, "local_files": one}) or "later"
code, out = out_of(sm.choose_conflicts, conf(), "Windows", ["Beta"], answers=["m"]); sm.settle_one = real
report("5e changed on both devices: shown before the question", "N: FROM DECK" in out and "=> Probably further" in out and "mine" in out, out)
groups = instep.groups; instep.groups = lambda *a: [{"name": "Pair", "title": "", "exclude": [], "copies": [{"name": "Emu", "path": saves / "Alpha"}, {"name": "Recomp", "path": saves / "Beta"}]}]
report("5f keep in step: the copies next to each other", any("EMU" in l and "RECOMP" in l for l in instep.comparison(sm, {}, "Windows", "Pair"))); instep.groups = groups
report("5g gaming mode can answer the choice of a copy", [k for k, _ in sm.read_question("\nUse which copy on this device? Your save is kept first. (number, Enter = cancel): ",
       "\n  1  This device    <== FURTHEST\n       Hearts 11\n\n  2  NAS backup\n       Hearts 7\n")["options"]][:2] == ["1", "2"])

# ---- RomM
class Api:
    def __init__(self, rows): self.rows, self.asked, self.all_saves, self.changed = rows, [], None, set()
    def call(self, method, path, query=None, **k):
        self.asked.append(query); return self.rows if not query else [x for x in self.rows if x["rom_id"] == query["rom_id"] and x["slot"] == query["slot"]]
rows = [{"rom_id": i, "slot": romm.SLOT, "id": i * 10 + n, "updated_at": f"2026-01-0{n}"} for i in (1, 2, 3) for n in (1, 2)]
slow, quick = Api(rows), Api(rows); romm.read_all_saves(quick); n = len(quick.asked)
report("6a one question gives the same answer as one for each game", [romm.newest_remote(quick, i) for i in (1, 2, 3)] == [romm.newest_remote(slow, i) for i in (1, 2, 3)] and len(quick.asked) == n == 1)
romm.newest_remote(quick, 9); quick.changed.add(1); romm.newest_remote(quick, 1)
report("6b not in the list, or sent just now: asked again", len(quick.asked) == 3, quick.asked)
odd = Api({"items": []}); romm.read_all_saves(odd); report("6c another kind of answer: one by one as before", odd.all_saves is None)
seen = []
class Server(BaseHTTPRequestHandler):
    def do_GET(self):
        seen.append((self.headers.get("Host"), self.headers.get("Authorization")))
        if self.path == "/away": self.send_response(302); self.send_header("Location", f"http://localhost:{self.server.server_address[1]}/x"); self.end_headers()
        else: self.send_response(200); self.end_headers(); self.wfile.write(b"[]")
    def log_message(self, *a): pass
server = HTTPServer(("127.0.0.1", 0), Server); threading.Thread(target=server.serve_forever, daemon=True).start()
try: romm.Api(f"http://127.0.0.1:{server.server_address[1]}", "SECRET").call("GET", "/away"); said = ""
except romm.RommError as e: said = str(e)
server.shutdown()
report("6d a redirect to another host is refused, the token does not go there and is not in the message", len(seen) == 1 and "another address" in said and "SECRET" not in said, (seen, said))
b = io.BytesIO()
with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as a: a.writestr("x", b"0" * 5000)
limit, romm.ZIP_MAX_BYTES = romm.ZIP_MAX_BYTES, 1000
report("6e a zip that unpacks to far too much is refused", romm.zip_targets(b.getvalue(), types.SimpleNamespace(locations=[("", saves)]))[0] is None); romm.ZIP_MAX_BYTES = limit

# ---- room, bundle, package code
usage = shutil.disk_usage; timed(saves / "Beta", 9999, 1700007000); before = stamp()
sm.shutil.disk_usage = lambda p: types.SimpleNamespace(total=10, used=9, free=1000); back("Beta"); same = stamp() == before; sm.shutil.disk_usage = usage
report("7a a backup that does not fit is not started: nothing written", same); back("Beta")
report("7b with room it is made", any("9999" in p.read_text() for p in nas.rglob("save.json")))
(d / "Logs").mkdir(exist_ok=True); (d / "Logs" / "crash.log").write_text("http://my-nas.home:8080/x userdata/12345678/config " + "7656119" + "8000000001 " + "10.1" + ".2.3")
out_of(sm.cmd_bundle, argparse.Namespace(), conf(), "Windows"); text = zipfile.ZipFile(next((d / "Backups" / "Support").glob("*.zip"))).read("crash-log.txt").decode()
report("7c the support bundle: no server name, Steam id or address", not any(x in text for x in ("my-nas", "12345678", "7656119", "10.1" + ".2.3")), text)
p = w / "a.zip"; p.write_bytes(b"one"); c1 = sm.package_code(p); p.write_bytes(b"two"); report("7d the package code changes with the package", len(c1) == 14 and c1 != sm.package_code(p), c1)
print("\n".join(res))
