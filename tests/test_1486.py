"""14.8.6 checks: a folder save goes to RomM as one zip (the same zip every time) and comes back unpacked, with the save
here backed up first; a zip that would write outside the save folder is refused; a link made before 14.8.6 stays a
single file; the automatic RomM sync (RommAutoSync) is off by default, sends a changed save, and a server that is down
only gives a log line; GKLE is The Return of the King; the NAS program folders can move into one _GameSaveManager
folder (only when every device runs 14.8.6) and back."""
import argparse, builtins, contextlib, hashlib, io, json, os, shutil, sys, threading, time, urllib.parse, zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {str(detail)[:420]}")
fwd = lambda p: str(p).replace(chr(92), "/")
nas = Path(work) / "nas"; nas.mkdir()
local = Path(work) / "local"; local.mkdir()
d = Path(work) / "PC"; shutil.copytree(progdir, d)
saves = Path(work) / "saves"
folder = saves / "FolderGame"; (folder / "sub").mkdir(parents=True)
(folder / "a.sav").write_bytes(b"alpha"); (folder / "b.sav").write_bytes(b"beta"); (folder / "sub" / "c.dat").write_bytes(b"gamma")
card = saves / "card_1.mcd"; card.write_bytes(b"card one")
games = [{"Name": "Folder Game", "Source": fwd(folder)}, {"Name": "DuckStation - Card_1", "Source": fwd(card)}]
st = {"BackupRoots": {"Windows": fwd(nas)}, "FallbackRoots": {"Windows": fwd(local)}, "DeviceNames": {"Windows": "PC"}, "SharedConfig": False}
(d / "Games.json").write_text(json.dumps({"Settings": st, "Games": games}, indent=4))
sm = load(d, "t1486"); quiet(sm)
assert str(sm.SCRIPT_DIR).startswith(str(Path(work)))
for game in games:                     # every path this test touches is inside the work folder
    assert os.path.abspath(game["Source"]).startswith(os.path.abspath(work))
sm.launched_by_steam = lambda: False
conf = lambda: sm.expand_games(sm.load_config(), "Windows")

def file_part(body, content_type):
    boundary = content_type.split("boundary=")[1].encode()
    part = body.split(b"--" + boundary)[1]
    return part.split(b"\r\n\r\n", 1)[1][:-2]

class Fake(BaseHTTPRequestHandler):
    token = "rmm_" + "d" * 64; saves = {}; content = {}; next_id = [1]; calls = []
    def log_message(self, *a): pass
    def send(self, code, body, raw=False):
        data = body if raw else json.dumps(body).encode(); self.send_response(code)
        self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
    def handle_any(self, method):
        url = urllib.parse.urlparse(self.path); q = {k: v[0] for k, v in urllib.parse.parse_qs(url.query).items()}
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        Fake.calls.append((method, url.path))
        if url.path == "/api/heartbeat": return self.send(200, {"SYSTEM": {"VERSION": "5.4.1"}})
        if self.headers.get("Authorization") != "Bearer " + Fake.token: return self.send(401, {"detail": "Not authenticated"})
        if url.path == "/api/saves" and method == "GET":
            return self.send(200, [v for v in Fake.saves.values() if str(v["rom_id"]) == q.get("rom_id") and v["slot"] == q.get("slot")])
        if url.path == "/api/saves" and method == "POST":
            sid = Fake.next_id[0]; Fake.next_id[0] += 1
            Fake.content[sid] = file_part(body, self.headers["Content-Type"])
            Fake.saves[sid] = {"id": sid, "rom_id": int(q["rom_id"]), "slot": q.get("slot"), "content_hash": q.get("content_hash"),
                               "updated_at": f"2026-12-09T00:00:{sid:02d}", "missing_from_fs": False}
            return self.send(200, Fake.saves[sid])
        if url.path.startswith("/api/saves/") and url.path.endswith("/content"):
            return self.send(200, Fake.content[int(url.path.split("/")[3])], raw=True)
        self.send(404, {"detail": "not here"})
    def do_GET(self): self.handle_any("GET")
    def do_POST(self): self.handle_any("POST")

def put_remote(rom_id, slot, content):
    sid = Fake.next_id[0]; Fake.next_id[0] += 1
    Fake.content[sid] = content
    Fake.saves[sid] = {"id": sid, "rom_id": rom_id, "slot": slot, "content_hash": hashlib.md5(content).hexdigest(),
                       "updated_at": f"2026-12-09T00:01:{sid:02d}", "missing_from_fs": False}

server = ThreadingHTTPServer(("127.0.0.1", 0), Fake); threading.Thread(target=server.serve_forever, daemon=True).start()
address = f"http://127.0.0.1:{server.server_address[1]}"
(d / "RomM.json").write_text(json.dumps({"address": address, "token": Fake.token, "base": {},
                                          "links": {"DuckStation - Card_1": {"rom_id": 7, "rom_name": "Card game"}}}))
sys.path.insert(0, str(d)); import romm
def run_romm(action, answers=(), **kw):
    it = iter(answers); builtins.input = lambda p="": next(it)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = sm.run_module("romm", conf(), "Windows", argparse.Namespace(action=action, game=kw.get("game"), yes=kw.get("yes", False), all=kw.get("all", False)))
    return code, buf.getvalue()
data = lambda: json.loads((d / "RomM.json").read_text())
def set_link(name, link):
    x = data(); x["links"][name] = link; (d / "RomM.json").write_text(json.dumps(x))
try:
    cfg = conf(); settings = cfg["Settings"]; by = {g["Name"]: g for g in cfg["Games"]}
    # ---- 1 the payload: a folder save is a zip, a memory card stays a file
    payload, why = romm.save_payload(sm, by["Folder Game"], settings, "Windows")
    legacy, _ = romm.save_payload(sm, by["DuckStation - Card_1"], settings, "Windows", data()["links"]["DuckStation - Card_1"])
    report("1 a folder save is sent as a zip of its files; a link made before 14.8.6 stays one file", payload and payload["kind"] == "zip"
           and sorted(payload["files"]) == ["a.sav", "b.sav", "sub/c.dat"] and legacy["kind"] == "file", f"{payload} {why} {legacy}")
    one = romm.zip_bytes(payload["files"])
    os.utime(folder / "a.sav", (time.time() - 5000, time.time() - 5000))
    report("1b the same files make the same zip (dates on disk do not matter)", one == romm.zip_bytes(payload["files"]))
    # ---- 2 link it (by hand, as romm link does) and sync: it is sent as one zip
    set_link("Folder Game", {"rom_id": 9, "rom_name": "Folder ROM", "kind": "zip"})      # as romm link writes it in 14.8.6
    code, text = run_romm("list")
    report("2 list: the folder game would be sent", "send to RomM" in text and "Folder Game" in text, text)
    code, text = run_romm("sync", yes=True)
    sent = [s for s in Fake.saves.values() if s["rom_id"] == 9]
    names = sorted(zipfile.ZipFile(io.BytesIO(Fake.content[sent[-1]["id"]])).namelist()) if sent else []
    report("2b sync sends one zip with the three files; its fingerprint is the zip's MD5", sent and names == ["a.sav", "b.sav", "sub/c.dat"]
           and sent[-1]["content_hash"] == hashlib.md5(Fake.content[sent[-1]["id"]]).hexdigest() and "as one zip of 3 files" in text, f"{text} {names}")
    code, text = run_romm("list")
    report("2c afterwards both sides are in step", "in step" in text and "Folder Game" in text, text)
    # ---- 3 RomM has a newer zip (another device): it is fetched and unpacked; the save here goes to Versions first
    other = {"a.sav": saves / "o_a", "b.sav": saves / "o_b", "sub/c.dat": saves / "o_c", "sub/new.dat": saves / "o_n"}
    for key, p in other.items(): p.write_bytes(b"other " + key.encode())
    put_remote(9, "GameSaveManager", romm.zip_bytes(other))
    code, text = run_romm("sync", yes=True)
    versions = list((sm.game_dir(nas, "Folder Game") / "Versions").glob("*")) if (sm.game_dir(nas, "Folder Game") / "Versions").exists() else []
    report("3 a newer zip in RomM is fetched and unpacked into the save folder (4 files, a new one too)",
           (folder / "a.sav").read_bytes() == b"other a.sav" and (folder / "sub" / "new.dat").read_bytes() == b"other sub/new.dat"
           and "fetched from RomM" in text, text)
    report("3b the save that was here was backed up first (normal backup with Versions)", len(versions) >= 1, versions)
    report("3c no temporary .romm-part file is left", not list(folder.rglob("*.romm-part")))
    # ---- 4 a zip that would write outside the save folder is refused and writes nothing
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z: z.writestr("../evil.txt", "x"); z.writestr("a.sav", "evil")
    put_remote(9, "GameSaveManager", buffer.getvalue())
    before = (folder / "a.sav").read_bytes()
    code, text = run_romm("sync", yes=True)
    report("4 a zip with ../ in a name is refused; nothing is written", "NOT fetched" in text and not (saves / "evil.txt").exists()
           and (folder / "a.sav").read_bytes() == before, text)
    report("4b zip_targets refuses absolute names and drive letters too",
           romm.zip_targets(romm.zip_bytes({"C:/x.txt": card}), romm.save_payload(sm, by["Folder Game"], settings, "Windows",
                                                                                  {"kind": "zip"})[0]["save_set"])[0] is None)
    Fake.saves = {k: v for k, v in Fake.saves.items() if not (v["rom_id"] == 9 and k == max(Fake.saves))}   # drop the bad upload
    # ---- 5 the memory card (link from before 14.8.6) still goes as the file itself
    card_sent = [s for s in Fake.saves.values() if s["rom_id"] == 7]
    report("5 the single-file card was sent as the file (not a zip)", card_sent and Fake.content[card_sent[-1]["id"]] == b"card one")
    # ---- 6 the automatic sync
    report("6 RommAutoSync is off by default: nothing is called", sm.romm_auto_sync(settings, "Windows", cfg["Games"]) is None)
    (folder / "b.sav").write_bytes(b"changed after playing")
    calls = len(Fake.calls)
    summary = sm.romm_auto_sync(dict(settings, RommAutoSync=True), "Windows", [by["Folder Game"]], "after the game")
    latest = Fake.content[max(k for k, v in Fake.saves.items() if v["rom_id"] == 9)]
    report("6b on: a save changed here is sent without a question", summary and "1 sent" in summary
           and zipfile.ZipFile(io.BytesIO(latest)).read("b.sav") == b"changed after playing", summary)
    report("6c a game that is not linked is left out (no call to RomM)",
           sm.romm_auto_sync(dict(settings, RommAutoSync=True), "Windows", [{"Name": "Not linked"}]) is None)
    x = data(); good = x["address"]; x["address"] = "http://127.0.0.1:9"; (d / "RomM.json").write_text(json.dumps(x))
    started = time.time()
    down = sm.romm_auto_sync(dict(settings, RommAutoSync=True), "Windows", [by["Folder Game"]], "before the game")
    report("6d RomM not reachable: a log line, no error, quickly", down == "RomM not reachable" and time.time() - started < 15, down)
    x["address"] = good; (d / "RomM.json").write_text(json.dumps(x))
    keys = [item[2] for item in sm.SETTING_ITEMS]
    report("6e the setting is appended after SharedConfig (later items may follow)", keys.index("RommAutoSync") == keys.index("SharedConfig") + 1)
    # ---- 6f a save synced before and deleted here since (cards tidied by hand) is never fetched back by itself
    card.unlink()
    code, text = run_romm("list")
    report("6f list: a card deleted here since the last sync shows GONE HERE", "GONE HERE" in text and "DuckStation - Card_1" in text, text)
    code, text = run_romm("sync", yes=True)
    report("6g sync --yes leaves it gone", not card.exists() and "left as it is" in text, text)
    gone = sm.romm_auto_sync(dict(settings, RommAutoSync=True), "Windows", [by["DuckStation - Card_1"]], "after Sync all")
    report("6h the automatic sync leaves it gone too (log only)", not card.exists() and "1 gone here" in (gone or ""), gone)
    code, text = run_romm("sync", answers=["y", "f"])
    report("6i romm sync, F: RomM's copy is fetched on request", card.exists() and card.read_bytes() == b"card one", text)
    # ---- 7 GameCube code GKLE
    report("7 GKLE is The Lord of the Rings: The Return of the King", "Return of the King" in romm.GAMECUBE_CODES.get("GKLE", ""))
finally:
    server.shutdown()
# ---- 8 one _GameSaveManager folder on the NAS
for old in sm.NAS_PROGRAM_SUBS:
    (nas / old).mkdir(exist_ok=True)
(nas / sm.NAS_UPDATES / "GameSaveManager-v14.8.5.zip").write_bytes(b"x")
report("8 before the move the old folder names are used", sm.nas_dir(nas, sm.NAS_SETTINGS) == nas / sm.NAS_SETTINGS
       and len(sm.program_folder_moves(nas)) == 3)
deck = nas / sm.NAS_SETTINGS / "Deck"; deck.mkdir()
(deck / "version.json").write_text(json.dumps({"version": "14.8.4", "platform": "SteamDeck"}))
two = json.loads((d / "Games.json").read_text()); two["Settings"]["DeviceNames"]["SteamDeck"] = "Deck"
(d / "Games.json").write_text(json.dumps(two))
def layout(**kw):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = sm.cmd_layout(argparse.Namespace(apply=kw.get("apply", False), undo=kw.get("undo", False), no_other_device=kw.get("alone", False)),
                             conf(), "Windows")
    return code, buf.getvalue()
code, text = layout(apply=True)
report("8b the Deck on 14.8.4: the program folders are not moved", (nas / sm.NAS_SETTINGS).is_dir() and not (nas / "_GameSaveManager").exists()
       and "must run 14.8.6" in text, text)
(deck / "version.json").write_text(json.dumps({"version": "14.8.6", "platform": "SteamDeck"}))
code, text = layout(apply=True)
report("8c every device on 14.8.6: the three folders move into _GameSaveManager/ (renames, contents kept)",
       all((nas / "_GameSaveManager" / s).is_dir() for s in ("settings", "shared", "updates")) and not (nas / sm.NAS_SETTINGS).exists()
       and (nas / "_GameSaveManager" / "updates" / "GameSaveManager-v14.8.5.zip").is_file(), text)
report("8d the program now uses the new places", sm.nas_dir(nas, sm.NAS_UPDATES) == nas / "_GameSaveManager" / "updates"
       and sm.nas_update_folders(sm.load_config(), "Windows") == (nas / "_GameSaveManager" / "updates",)
       and sm.other_device_versions(sm.load_config().get("Settings", {}), "Windows", nas)[0][1] == "14.8.6")
code, text = layout(undo=True)
report("8e layout --undo puts them back under the old names", all((nas / old).is_dir() for old in sm.NAS_PROGRAM_SUBS)
       and not (nas / "_GameSaveManager").exists(), text)
print("\n".join(res))
