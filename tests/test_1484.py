"""14.8.4 checks: romm link --all suggests the right ROM per platform (names, GameCube codes, Switch title IDs), refuses
sequels and look-alike words, links after one question, and gives cards of one game their own RomM slots."""
import argparse, builtins, contextlib, io, json, os, shutil, sys, threading, urllib.parse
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
d = Path(work) / "PC"; shutil.copytree(progdir, d)
cards = Path(work) / "cards"; cards.mkdir()
files = {"DuckStation - Parasite Eve (USA) (Disc 1)_1": "Parasite Eve (USA) (Disc 1)_1.mcd", "DuckStation - Parasite Eve_2": "Parasite Eve_2.mcd",
         "DuckStation - Metal Gear Solid - VR Missions (USA)_1": "MGS VR_1.mcd", "DuckStation - SLUS-01235_1": "SLUS-01235_1.mcd",
         "DuckStation - Castlevania (USA)_1": "Castlevania_1.mcd", "Dolphin GC USA - 01-GALE-SuperSmashBros0110290334": "01-GALE-x.gci",
         "Dolphin GC USA - 01-GZLE-gczelda": "01-GZLE-a.gci", "Dolphin GC USA - 99-GZLE-gczelda": "99-GZLE-b.gci", "Dolphin GC USA - 69-GKLE-rotksave": "69-GKLE.gci",
         "Switch - Metroid Prime Remastered": "mpr.bin", "Far Cry 1": "farcry.sav"}
games = []
for name, f in files.items():
    (cards / f).write_bytes(name.encode()); games.append({"Name": name, "Source": fwd(cards / f)})
st = {"BackupRoots": {"Windows": fwd(nas)}, "DeviceNames": {"Windows": "PC"}, "SharedConfig": False}
(d / "Games.json").write_text(json.dumps({"Settings": st, "Games": games}, indent=4))
sm = load(d, "t1484"); quiet(sm)
assert str(sm.SCRIPT_DIR).startswith(str(Path(work)))
sm.launched_by_steam = lambda: False
conf = lambda: sm.expand_games(sm.load_config(), "Windows")
class Fake(BaseHTTPRequestHandler):
    token = "rmm_" + "c" * 64; saves = {}; next_id = [1]
    platforms = [{"id": 1, "slug": "psx", "rom_count": 5}, {"id": 2, "slug": "ngc", "rom_count": 3}, {"id": 3, "slug": "switch", "rom_count": 2}, {"id": 4, "slug": "n64", "rom_count": 1}]
    roms = [{"id": 10, "platform_id": 1, "platform_slug": "psx", "name": "Parasite Eve", "fs_name": "Parasite Eve (NTSC).PBP"},
            {"id": 11, "platform_id": 1, "platform_slug": "psx", "name": "Parasite Eve II", "fs_name": "Parasite Eve II (NTSC).PBP"},
            {"id": 12, "platform_id": 1, "platform_slug": "psx", "name": "Metal Gear Solid: VR Missions", "fs_name": "MGS VR (USA).chd"},
            {"id": 13, "platform_id": 1, "platform_slug": "psx", "name": "Metal Gear Solid", "fs_name": "Metal Gear Solid (USA).chd"},
            {"id": 14, "platform_id": 1, "platform_slug": "psx", "name": "Castlevania: Symphony of the Night", "fs_name": "Castlevania - SOTN (USA).chd"},
            {"id": 20, "platform_id": 2, "platform_slug": "ngc", "name": "Pokemon XD: Gale of Darkness", "fs_name": "POKEMON XD GALE OF DARKNESS.rvz"},
            {"id": 21, "platform_id": 2, "platform_slug": "ngc", "name": "Super Smash Bros. Melee", "fs_name": "Super Smash Bros Melee (USA).rvz"},
            {"id": 22, "platform_id": 2, "platform_slug": "ngc", "name": "The Legend of Zelda: The Wind Waker", "fs_name": "Zelda WW.rvz"},
            {"id": 30, "platform_id": 3, "platform_slug": "switch", "name": "Metroid Prime 4: Beyond", "fs_name": "MP4.nsp", "title_id": "010012101468C000"},
            {"id": 40, "platform_id": 4, "platform_slug": "n64", "name": "Far Cry 1", "fs_name": "farcry.z64"}]
    def log_message(self, *a): pass
    def send(self, code, body):
        data = json.dumps(body).encode(); self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
    def handle_any(self, method):
        url = urllib.parse.urlparse(self.path); q = {k: v[0] for k, v in urllib.parse.parse_qs(url.query).items()}
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if self.headers.get("Authorization") != "Bearer " + Fake.token: return self.send(401, {"detail": "Not authenticated"})
        if url.path == "/api/platforms": return self.send(200, Fake.platforms)
        if url.path == "/api/roms":
            items = [r for r in Fake.roms if not q.get("platform_ids") or str(r["platform_id"]) == q["platform_ids"]]
            return self.send(200, {"items": items[int(q.get("offset", 0)):int(q.get("offset", 0)) + int(q.get("limit", 50))], "total": len(items)})
        if url.path == "/api/saves" and method == "GET":
            return self.send(200, [v for v in Fake.saves.values() if str(v["rom_id"]) == q.get("rom_id") and v["slot"] == q.get("slot")])
        if url.path == "/api/saves" and method == "POST":
            sid = Fake.next_id[0]; Fake.next_id[0] += 1
            Fake.saves[sid] = {"id": sid, "rom_id": int(q["rom_id"]), "slot": q.get("slot"), "content_hash": q.get("content_hash"), "updated_at": "2026-12-09T00:00:00", "missing_from_fs": False}
            return self.send(200, Fake.saves[sid])
        self.send(404, {"detail": "not here"})
    def do_GET(self): self.handle_any("GET")
    def do_POST(self): self.handle_any("POST")
server = ThreadingHTTPServer(("127.0.0.1", 0), Fake); threading.Thread(target=server.serve_forever, daemon=True).start()
(d / "RomM.json").write_text(json.dumps({"address": f"http://127.0.0.1:{server.server_address[1]}", "token": Fake.token,
                                          "links": {"DuckStation - Castlevania (USA)_1": {"rom_id": 14, "rom_name": "Castlevania"}}, "base": {}}))
sys.path.insert(0, str(d)); import romm
def run_romm(action, answers=(), **kw):
    it = iter(answers); builtins.input = lambda p="": next(it)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = sm.run_module("romm", conf(), "Windows", argparse.Namespace(action=action, game=kw.get("game"), yes=kw.get("yes", False), all=kw.get("all", False)))
    return code, buf.getvalue()
links = lambda: json.loads((d / "RomM.json").read_text())["links"]
try:
    # ---- 1 matching rules
    report("1 a sequel or remake is not the same game", romm.title_score("Parasite Eve", "Parasite Eve II") < romm.GOOD_MATCH
           and romm.title_score("Metroid Prime Remastered", "Metroid Prime 4: Beyond") < romm.GOOD_MATCH and romm.title_score("Parasite Eve", "Parasite Eve") == 1.0
           and romm.title_score("Metal Gear Solid - VR Missions", "Metal Gear Solid: VR Missions") == 1.0)
    # ---- 2 Q cancels
    code, text = run_romm("link", ["q"], all=True)
    report("2 the list is shown and Q links nothing", code == 1 and list(links()) == ["DuckStation - Castlevania (USA)_1"] and "Suggested links" in text, text)
    # ---- 3 what is offered
    report("3 offers: Parasite Eve (not II), VR Missions, Melee by its code (not Pokemon XD Gale), both Wind Waker saves",
           "->  Parasite Eve   [" in text and "Parasite Eve II" not in text and "Metal Gear Solid: VR Missions" in text
           and "game code GALE = Super Smash Bros. Melee" in text and "Gale of Darkness" not in text and text.count("The Legend of Zelda: The Wind Waker") >= 2, text)
    report("3b not offered (listed to link by hand): disc-code card, unknown code, Metroid Prime Remastered; PC games left out quietly",
           "SLUS-01235_1  (the card is named by a disc code" in text and "GKLE = The Lord of the Rings: The Return of the King: no matching ROM" in text and "Switch - Metroid Prime Remastered  (no ROM" in text
           and "Far Cry" not in text and "Castlevania" not in text, text)
    offered = [l for l in text.splitlines() if l.strip()[:3].strip().isdigit()]
    leave = next(i for i, l in enumerate(offered, start=1) if "99-GZLE" in l)
    # ---- 4 link all but one
    code, text = run_romm("link", [" ".join(str(n) for n in range(1, len(offered) + 1) if n != leave)], all=True)   # 15.4.1: numbers = link these
    got = links()
    report("4 Enter / numbers: everything else is linked, the left-out one is not", code == 0 and len(got) == 1 + len(offered) - 1 and "Dolphin GC USA - 99-GZLE-gczelda" not in got
           and got["DuckStation - Parasite Eve_2"]["rom_id"] == 10 and got["Dolphin GC USA - 01-GALE-SuperSmashBros0110290334"]["rom_id"] == 21, got)
    report("4b two cards of one game get their own slots; a game alone keeps the plain slot; the older link is unchanged",
           got["DuckStation - Parasite Eve (USA) (Disc 1)_1"]["slot"] == "GameSaveManager - Parasite Eve (USA) (Disc 1)_1"
           and got["DuckStation - Parasite Eve_2"]["slot"] == "GameSaveManager - Parasite Eve_2" and "slot" not in got["DuckStation - Metal Gear Solid - VR Missions (USA)_1"]
           and "slot" not in got["DuckStation - Castlevania (USA)_1"], got)
    code, text = run_romm("link", ["1"], game="99-GZLE")
    report("4c linking the second Wind Waker save by hand gives it its own slot too", links()["Dolphin GC USA - 99-GZLE-gczelda"].get("slot") == "GameSaveManager - 99-GZLE-b", links().get("Dolphin GC USA - 99-GZLE-gczelda"))
    code, text = run_romm("link", [], all=True)
    report("4d run again: only what is still unlinked is offered", "Parasite Eve" not in text and ("Suggested links" not in text or "SLUS" in text), text)
    # ---- 5 sync sends each card to its own slot
    code, text = run_romm("sync", yes=True)
    slots = sorted((s["rom_id"], s["slot"]) for s in Fake.saves.values())
    report("5 sync: the two Parasite Eve cards are two saves in RomM, not one overwriting the other",
           (10, "GameSaveManager - Parasite Eve (USA) (Disc 1)_1") in slots and (10, "GameSaveManager - Parasite Eve_2") in slots and (14, "GameSaveManager") in slots, slots)
    code, text = run_romm("sync", yes=True)
    report("5b afterwards everything is in step (each card finds its own save)", "in step" in text and "send to RomM" not in text, text)
finally:
    server.shutdown()
print("\n".join(res))
