"""14.8.1 checks: get the other device's save now, a session that was never backed up, the gaming-mode screens for
recent games and saves changed on both devices, and the RomM link against a stand-in server that follows RomM 5.4.1's
own description (pair, link, list, send, fetch with a backup first, both changed, refused token)."""
import argparse, builtins, contextlib, hashlib, io, json, os, shutil, sys, threading, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh, write, read
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {str(detail)[:420]}")
fwd = lambda p: str(p).replace(chr(92), "/")
nas = Path(work) / "nas"; nas.mkdir(); local = Path(work) / "local"; local.mkdir()
d = Path(work) / "PC"; shutil.copytree(progdir, d)
names = ["Same", "OtherNewer", "Both", "Mine", "Crashed"]
src = {n: Path(work) / "saves" / n for n in names}
for n in names: write(str(src[n]), "save.dat", n + "-1", 1000)
card = Path(work) / "cards" / "Castlevania (USA)_1.mcd"; card.parent.mkdir(); card.write_bytes(b"card-v1")
st = {"BackupRoots": {"Windows": fwd(nas)}, "FallbackRoots": {"Windows": fwd(local)}, "DeviceNames": {"Windows": "PC"},
      "WaitAfterGameExitSeconds": 0, "ShowProgressWindow": False, "SharedConfig": False, "NasPushSeconds": 20}
cfg = {"Settings": st, "Games": [{"Name": n, "Source": fwd(src[n])} for n in names]
       + [{"Name": "DuckStation - Castlevania (USA)_1", "Source": fwd(card)}, {"Name": "Folder Save", "Source": fwd(src["Same"].parent)}]}
(d / "Games.json").write_text(json.dumps(cfg, indent=4))
sm = load(d, "t1481"); quiet(sm)
assert str(sm.SCRIPT_DIR).startswith(str(Path(work)))
conf = lambda: sm.expand_games(sm.load_config(), "Windows")
game = lambda n: [g for g in conf()["Games"] if g["Name"] == n][0]
def out_of(fn, *a, **k):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        r = fn(*a, **k)
    return r, buf.getvalue()
for n in names:
    sm.backup_one_game(game(n), st, "Windows", Path(nas), "PC", False, quiet=True)
    s, det = sm.analyze_for_pull(game(n), st, "Windows", "PC", Path(nas))
    if det: sm.set_base("PC", n, det["remote_digest"])
def other_device_saves(n, text):
    cur = nas / n / "Current"; write(str(cur), "save.dat", text, 5000)
    meta = sm.read_meta(nas / n); meta["digest"] = sm.folder_digest(sm.list_files(cur, [], [])); meta["last_device"] = "Deck"
    meta["last_backup"] = "2099-01-01T00:00:00.000"; sm.write_json_atomic(nas / n / "meta.json", meta)
other_device_saves("OtherNewer", "OtherNewer-deck")
write(str(src["Both"]), "save.dat", "Both-pc", 3000); other_device_saves("Both", "Both-deck")
write(str(src["Mine"]), "save.dat", "Mine-2", 3000)
# ---- 1 get the other device's save now
text = sm.pull_now(game("Same"), conf(), "Windows")
report("1 same save: says so, nothing changed", "already has the same save" in text and read(str(src["Same"])) == "Same-1", text)
text = sm.pull_now(game("Mine"), conf(), "Windows")
report("1b this device is newer: nothing fetched", "newer one" in text and read(str(src["Mine"])) == "Mine-2", text)
text = sm.pull_now(game("OtherNewer"), conf(), "Windows")
kept = [p for p in (nas / "OtherNewer" / "Versions").iterdir() if "PreRestore" in p.name] if (nas / "OtherNewer" / "Versions").exists() else []
report("1c the other device's save is fetched and mine is kept in Versions", read(str(src["OtherNewer"])) == "OtherNewer-deck" and "Fetched the save from Deck" in text and kept, f"{text} {kept}")
text = sm.pull_now(game("Both"), conf(), "Windows")
report("1d both changed and nobody to ask: nothing is changed", "nothing was changed" in text and read(str(src["Both"])) == "Both-pc" and read(str(nas / "Both" / "Current")) == "Both-deck", text)
text = sm.pull_now(game("Both"), conf(), "Windows", lambda g, det: "mine")
report("1e both changed, keep mine: save untouched, base moved so the next sync sends it", read(str(src["Both"])) == "Both-pc"
       and sm.analyze_for_pull(game("Both"), st, "Windows", "PC", Path(nas))[0] == "local_ahead", text)
other_device_saves("Both", "Both-deck-again")
text = sm.pull_now(game("Both"), conf(), "Windows", lambda g, det: "nas")
report("1f both changed, use the other device's: fetched", read(str(src["Both"])) == "Both-deck-again", text)
# ---- 2 a session that was never backed up
state_dir = d / "State"; state_dir.mkdir(exist_ok=True)
dead = state_dir / "PC-launch-Crashed.lock"; dead.write_text("999999")
alive = state_dir / "PC-launch-Same.lock"; alive.write_text(str(os.getpid()))
found = sm.unfinished_sessions("PC", conf()["Games"])
report("2 only the launch that is not running any more is listed", [(g["Name"], l.name) for g, l in found] == [("Crashed", dead.name)], found)
write(str(src["Crashed"]), "save.dat", "Crashed-unsaved", 4000)
result = sm.back_up_unfinished(game("Crashed"), dead, conf(), "Windows")
report("2b backing it up saves the session and clears the lock", read(str(nas / "Crashed" / "Current")) == "Crashed-unsaved" and not dead.exists() and alive.exists(), result)
alive.unlink()
# ---- 3 gaming-mode screens
builtins.input = lambda p="": (_ for _ in ()).throw(AssertionError("the gaming-mode menu asked for typing"))
os.environ["SteamGameId"] = "1"
try:
    sm.record_played("PC", "Mine"); sm.record_played("PC", "Same")
    other_device_saves("Same", "Same-from-deck")
    order = [g["Name"] for g in sorted(sm.available_games(conf()["Games"], st, "Windows"),
                                       key=lambda g: str(sm.load_menu_state("PC")["played"].get(g["Name"], "")), reverse=True) if g["Name"] in ("Mine", "Same")]
    steps = ["pick:RECENT GAMES", "pick:Same", "pick:GET THE OTHER", "select", "back", "back", "back"]
    _, text = out_of(sm.big_menu, conf(), "Windows", keys=steps)
    report("3 RECENT GAMES > a game > GET THE OTHER DEVICE'S SAVE fetches it", read(str(src["Same"])) == "Same-from-deck" and "RECENT GAMES" in text and "Fetched the save from Deck" in text, text[-500:])
    write(str(src["Mine"]), "save.dat", "Mine-3", 6000); other_device_saves("Mine", "Mine-deck")
    _, text = out_of(sm.big_menu, conf(), "Windows", keys=["pick:BACK UP AND", "pick:SAVES CHANGED", "pick:Mine", "pick:KEEP THIS", "select", "select", "back", "back"])
    report("3b SAVES CHANGED ON BOTH DEVICES > game > KEEP THIS DEVICE'S SAVE", read(str(src["Mine"])) == "Mine-3" and "CHANGED ON BOTH DEVICES (1)" in text
           and read(str(nas / "Mine" / "Current")) == "Mine-3" and sm.analyze_for_pull(game("Mine"), st, "Windows", "PC", Path(nas))[0] == "uptodate", text[-400:])      # 16.0: sent at once (it was "local_ahead" until the next backup)
    _, text = out_of(sm.big_menu, conf(), "Windows", keys=["pick:BACK UP AND", "pick:SAVES CHANGED", "select", "back", "back"])
    report("3c nothing changed on both: says so", "No save is changed on both devices" in text)
    dead.write_text("999999"); write(str(src["Crashed"]), "save.dat", "Crashed-again", 7000)
    _, text = out_of(sm.big_menu, conf(), "Windows", keys=["pick:NEEDS YOU", "pick:BACK UP CRASHED", "select", "back"])
    report("3d a session never backed up is a line in the menu and backing it up works", "ITS LAST SESSION WAS NOT SAVED".lower() in text.lower()
           and read(str(nas / "Crashed" / "Current")) == "Crashed-again" and not dead.exists(), text[-300:])
    _, text = out_of(sm.big_menu, conf(), "Windows", keys=["pick:CHECKS", "pick:STATUS", "select", "back", "pick:QUIT"])
    report("3e STATUS is in CHECKS and QUIT closes the menu", "NAS folder:" in text and text.rstrip().endswith("B / Esc: back") is True)
finally:
    os.environ.pop("SteamGameId", None)
# ---- 4 RomM: a stand-in server that answers as RomM 5.4.1 describes
class Fake(BaseHTTPRequestHandler):
    saves = {}; next_id = [1]; token = "rmm_" + "a" * 64; calls = []
    roms = [{"id": 7, "name": "Castlevania: Symphony of the Night", "fs_name": "Castlevania - SOTN (USA).chd", "platform_display_name": "PlayStation"},
            {"id": 9, "name": "Castlevania Chronicles", "fs_name": "Castlevania Chronicles (USA).chd", "platform_display_name": "PlayStation"}]
    def log_message(self, *a): pass
    def send(self, code, body, raw=False):
        data = body if raw else json.dumps(body).encode()
        self.send_response(code); self.send_header("Content-Type", "application/octet-stream" if raw else "application/json")
        self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
    def handle_any(self, method):
        url = urllib.parse.urlparse(self.path); q = {k: v[0] for k, v in urllib.parse.parse_qs(url.query).items()}
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        Fake.calls.append((method, url.path))
        if url.path == "/api/heartbeat": return self.send(200, {"SYSTEM": {"VERSION": "5.4.1"}})
        if url.path == "/api/client-tokens/exchange":
            return self.send(200, {"id": 1, "name": "PC", "scopes": ["roms.read", "assets.read", "assets.write"], "raw_token": Fake.token}) if json.loads(body).get("code") == "7PR2-3TF6" else self.send(404, {"detail": "Invalid or expired code"})
        if self.headers.get("Authorization") != "Bearer " + Fake.token: return self.send(401, {"detail": "Not authenticated"})
        if url.path == "/api/platforms": return self.send(200, [{"id": 1, "slug": "psx", "rom_count": 2}])
        if url.path == "/api/roms": return self.send(200, {"items": [r for r in Fake.roms if q.get("search_term", "").lower() in r["name"].lower()], "total": 2})
        if url.path == "/api/saves" and method == "GET":
            return self.send(200, [dict(v, content=None) for v in Fake.saves.values() if str(v["rom_id"]) == q.get("rom_id") and v["slot"] == q.get("slot")])
        if url.path == "/api/saves" and method == "POST":
            name = body.split(b'filename="')[1].split(b'"')[0].decode(); content = body.split(b"\r\n\r\n", 1)[1].rsplit(b"\r\n--", 1)[0]
            old = next((k for k, v in Fake.saves.items() if str(v["rom_id"]) == q["rom_id"] and v["slot"] == q.get("slot")), None)
            sid = old or Fake.next_id[0]; Fake.next_id[0] += 0 if old else 1
            Fake.saves[sid] = {"id": sid, "rom_id": int(q["rom_id"]), "slot": q.get("slot"), "file_name": name, "content_hash": q.get("content_hash"),
                               "updated_at": f"2026-12-09T00:00:{len(Fake.calls):02d}", "missing_from_fs": False, "content": content}
            return self.send(200, dict(Fake.saves[sid], content=None))
        if url.path.startswith("/api/saves/") and url.path.endswith("/content"):
            return self.send(200, Fake.saves[int(url.path.split("/")[3])]["content"], raw=True)
        self.send(404, {"detail": "not here"})
    def do_GET(self): self.handle_any("GET")
    def do_POST(self): self.handle_any("POST")
server = ThreadingHTTPServer(("127.0.0.1", 0), Fake); threading.Thread(target=server.serve_forever, daemon=True).start()
address = f"http://127.0.0.1:{server.server_address[1]}"
sys.path.insert(0, str(d)); import romm
def run_romm(action, game_name=None, answers=(), yes=False):
    it = iter(answers); builtins.input = lambda p="": next(it)
    return out_of(sm.run_module, "romm", conf(), "Windows", argparse.Namespace(action=action, game=game_name, yes=yes))
G = "DuckStation - Castlevania (USA)_1"
md5 = lambda b: hashlib.md5(b).hexdigest()
try:
    code, text = run_romm("status")
    report("4 not set up: says how to start", code == 1 and "romm pair" in text)
    code, text = run_romm("pair", answers=[address, "AAAA-0000"])
    report("4b a wrong pairing code is refused and nothing is stored", code == 1 and not (d / "RomM.json").exists() and "404" in text, text)
    code, text = run_romm("pair", answers=[address, "7pr23tf6"])
    stored = json.loads((d / "RomM.json").read_text())
    report("4c pairing stores the token on this device and never prints it", code == 0 and stored["token"] == Fake.token and Fake.token not in text and "Paired" in text, text)
    code, text = run_romm("status")
    report("4d status: version, token accepted, ROM count", code == 0 and "RomM 5.4.1" in text and "Token accepted" in text and "2 ROM(s)" in text, text)
    code, text = run_romm("link", "Folder Save", answers=[""])
    report("4e a save made of several files can be linked since 14.8.6 (it goes as a zip): the ROM search is offered", code == 1 and "cannot be linked" not in text and "ROM" in text, text)
    report("4f2 pairing code forms: as RomM shows it, then without the dash", romm.pairing_code_forms("7pr2 3tf6") == ["7PR2-3TF6", "7PR23TF6"] and romm.pairing_code_forms("") == [] and romm.pairing_code_forms("12345678") == ["1234-5678", "12345678"])
    report("4f the search words come from the game name", romm.search_name(G) == "Castlevania" and romm.search_name("DuckStation - Parasite Eve (USA) (Disc 1)_2") == "Parasite Eve")
    code, text = run_romm("link", G, answers=["1"])
    report("4g link: the ROMs found are listed and the choice is stored", code == 0 and json.loads((d / "RomM.json").read_text())["links"][G]["rom_id"] == 7 and "Castlevania Chronicles" in text, text)
    before = len(Fake.saves)
    code, text = run_romm("list")
    report("4h list: would send, and changes nothing", "send to RomM" in text and len(Fake.saves) == before and "Nothing was changed" in text, text)
    code, text = run_romm("sync", answers=["n"])
    report("4i sync asks first; no = nothing sent", len(Fake.saves) == 0 and "Nothing was changed" in text)
    code, text = run_romm("sync", answers=["y"])
    sent = list(Fake.saves.values())
    report("4j sync sends the save with its fingerprint and its file name", len(sent) == 1 and sent[0]["content"] == b"card-v1" and sent[0]["content_hash"] == md5(b"card-v1")
           and sent[0]["file_name"] == card.name and sent[0]["slot"] == "GameSaveManager" and sent[0]["rom_id"] == 7, text)
    code, text = run_romm("sync", yes=True)
    report("4k in step afterwards", "in step" in text and len(Fake.saves) == 1, text)
    card.write_bytes(b"card-v2-from-this-device")
    code, text = run_romm("sync", yes=True)
    report("4l changed here: sent, the one RomM save is replaced", list(Fake.saves.values())[0]["content"] == b"card-v2-from-this-device" and len(Fake.saves) == 1, text)
    sid = next(iter(Fake.saves)); Fake.saves[sid].update(content=b"card-v3-from-romm", content_hash=md5(b"card-v3-from-romm"), updated_at="2026-12-10T00:00:00")
    code, text = run_romm("list")
    report("4m changed in RomM: list says fetch, the save here is untouched", "fetch from RomM" in text and card.read_bytes() == b"card-v2-from-this-device", text)
    code, text = run_romm("sync", yes=True)
    backups = [p.read_bytes() for p in (nas / sm.safe_name(G)).rglob("*.mcd")] + [p.read_bytes() for p in (local / sm.safe_name(G)).rglob("*.mcd")]
    report("4n fetch: the save here is backed up first, then replaced, then backed up again", card.read_bytes() == b"card-v3-from-romm"
           and b"card-v2-from-this-device" in backups and read(str(nas / sm.safe_name(G) / "Current"), card.name) is not None
           and (nas / sm.safe_name(G) / "Current" / card.name).read_bytes() == b"card-v3-from-romm", f"{text} {len(backups)}")
    card.write_bytes(b"card-v4-here"); Fake.saves[sid].update(content=b"card-v4-romm", content_hash=md5(b"card-v4-romm"))
    code, text = run_romm("sync", yes=True)
    report("4o both changed with --yes: listed, both sides keep their save", "BOTH CHANGED" in text and card.read_bytes() == b"card-v4-here" and Fake.saves[sid]["content"] == b"card-v4-romm", text)
    code, text = run_romm("sync", answers=["y", "r"])
    report("4p both changed, R: RomM's is taken and mine is in the backups", card.read_bytes() == b"card-v4-romm"
           and b"card-v4-here" in [p.read_bytes() for p in (nas / sm.safe_name(G)).rglob("*.mcd")], text)
    Fake.saves[sid].update(content=b"tampered", content_hash=md5(b"something else"))
    code, text = run_romm("sync", yes=True)
    report("4q a file that does not match its fingerprint is not taken", card.read_bytes() == b"card-v4-romm" and "does not match its fingerprint" in text, text)
    Fake.saves[sid].update(content=b"card-v4-romm", content_hash=md5(b"card-v4-romm"))
    Fake.token = "rmm_" + "b" * 64
    code, text = run_romm("sync", yes=True)
    report("4r a refused token says so and changes nothing", code == 1 and "refused the token" in text and card.read_bytes() == b"card-v4-romm", text)
    Fake.token = "rmm_" + "a" * 64
    server.shutdown()
    code, text = run_romm("list")
    report("4s server away: says it is not reachable, no crash", code == 1 and "not reachable" in text, text)
    code, text = run_romm("unlink", G)
    report("4t unlink removes only the link", code == 0 and G not in json.loads((d / "RomM.json").read_text())["links"] and len(Fake.saves) == 1)
    report("4u RomM.json is not among the shared or backed-up settings files", "RomM.json" not in sm.SHARED_FILES and "RomM.json" not in sm.SETTINGS_FILES and "romm.py" in sm.PROGRAM_FILES)
finally:
    try: server.shutdown()
    except Exception: pass
print("\n".join(res))
