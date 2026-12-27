"""15.3.1 checks: RomM certain matches by what RomM really holds (a Switch title ID in the file name, a GameCube code kept as hex,
a PS2 / PS1 disc code); a Switch game called by its ID is matched by its bracket name; romm update (More tools: link new games,
then sync); gaming-mode screens are drawn in one go over the last (no wipe: the Big Picture flicker); Windows controllers
(XInput) give the menu's key names."""
import argparse, contextlib, io, json, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:400]}")
w = Path(work); d = w / "PC"; shutil.copytree(progdir, d)
os.environ["GSM_SWITCH_GAMES"] = ""
(d / "Games.json").write_text(json.dumps({"Settings": {"DeviceNames": {"Windows": "PC"}, "SharedConfig": False}, "Games": []}))
sm = load(d, "t1531"); quiet(sm); sys.path.insert(0, str(d))
sys.modules.pop("romm", None)
import romm
assert str(sm.SCRIPT_DIR).startswith(str(w)) and romm.__file__.startswith(str(d))

report("1 version 15.3.1 or newer", sm.version_key(sm.__version__) >= sm.version_key("15.3.1"), sm.__version__)

# ---- RomM: what RomM really holds (seen in the user's RomM 2026-12-14)
sw = [{"id": 1, "name": "Advance Wars 1+2: Re-Boot Camp", "fs_name": "Advance Wars 1 plus 2 Re-Boot Camp [0100300012F2A000][USA][v0].xci", "title_id": None, "platform_slug": "switch"},
      {"id": 2, "name": "DREDGE", "fs_name": "DREDGE [01008CD0172D6800][Update].nsp", "title_id": None, "platform_slug": "switch"},
      {"id": 3, "name": "Kirby and the Forgotten Land", "fs_name": "Kirby.xci", "title_id": None, "platform_slug": "switch"}]
rom, score, how = romm.suggest({"Name": "Switch - 0100300012F2A000", "SwitchTitleID": "0100300012F2A000"}, sw)
report("2a Switch: the title ID in brackets in RomM's file name is a certain match", rom and rom["id"] == 1 and score >= 1.0 and how != "name", (rom, how))
rom, score, how = romm.suggest({"Name": "Switch - 01008CD0172D6000", "SwitchTitleID": "01008CD0172D6000"}, sw)
report("2b Switch: an update's file (...800) names its game (...000)", rom and rom["id"] == 2 and how != "name", (rom, how))
rom, score, how = romm.suggest({"Name": "Switch - 01004D300C5AE000", "SwitchTitleID": "01004D300C5AE000"}, sw, "Kirby and the Forgotten Land")
report("2c Switch called by its ID: matched by its bracket name, as a NAME match (asked, never linked by itself)", rom and rom["id"] == 3 and how == "name", (rom, how))
rom, _, _ = romm.suggest({"Name": "Switch - 01004D300C5AE000", "SwitchTitleID": "01004D300C5AE000"}, sw)
report("2d without the bracket name the ID alone finds nothing by name", rom is None)
junk = [{"id": 20, "name": "Ocarina", "fs_name": "Ocarina [0400486024DEC000][v1].nup.metadata-f3f4", "title_id": None},
        {"id": 21, "name": "Ocarina", "fs_name": "Ocarina [0400486024DEC800][Update].nsp", "title_id": None},
        {"id": 22, "name": "Ocarina", "fs_name": "Ocarina [0400486024DEC000][v1].nup", "title_id": None}]
rom, _, _ = romm.suggest({"Name": "Switch - 0400486024DEC000", "SwitchTitleID": "0400486024DEC000"}, junk)
report("2e several ROMs with the ID: the game's own file, not a stray .metadata file or an update", rom and rom["id"] == 22, rom)

gc = [{"id": 5, "name": "The Legend of Zelda: Twilight Princess", "fs_name": "Zelda TP (USA).iso", "title_id": "475A3245", "platform_slug": "ngc"},
      {"id": 6, "name": "Animal Crossing", "fs_name": "Animal Crossing (USA).iso", "title_id": "47414645", "platform_slug": "ngc"}]
rom, score, how = romm.suggest({"Name": "Dolphin GC USA - 01-GZ2E-gczelda2"}, gc)
report("3a GameCube: RomM's hex title ID ('475A3245' = GZ2E) is a certain match", rom and rom["id"] == 5 and score >= 1.0 and "GZ2E" in how, (rom, how))
report("3b gc_code_of reads hex and plain codes", romm.gc_code_of({"title_id": "47414645"}) == "GAFE" and romm.gc_code_of({"title_id": "GZLE01"}) == "GZLE")

ps2 = [{"id": 7, "name": "Dragon Quest VIII", "fs_name": "Dragon Quest VIII (USA).chd", "title_id": "SLUS-21207", "platform_slug": "ps2"},
       {"id": 8, "name": "Ratchet & Clank", "fs_name": "Ratchet & Clank (USA).chd", "title_id": "SCUS-97199", "platform_slug": "ps2"}]
for card, want in (("PS2 - BASLUS-21207dq8_0", 7), ("PS2 - BASLUS-21207dq8_1", 7), ("PS2 - BASCUS-97199RATCHET", 8)):
    rom, score, how = romm.suggest({"Name": card}, ps2)
    report(f"4 PS2 card '{card}': its disc code is a certain match", rom and rom["id"] == want and score >= 1.0 and "disc code" in how, (rom, how))
rom, score, how = romm.suggest({"Name": "PS2 - BADATA-SYSTEM"}, ps2)
report("4d PS2 system data (no disc code) is not linked", rom is None, how)
rom, score, how = romm.suggest({"Name": "PS2 - BASLUS-20216"}, ps2)
report("4e PS2 disc code with no ROM in RomM: not linked, says why", rom is None and "no ROM" in how, how)
psx = [{"id": 9, "name": "Some Game", "fs_name": "Some Game (USA).chd", "title_id": "SLUS-01235", "platform_slug": "psx"}]
rom, score, how = romm.suggest({"Name": "DuckStation - SLUS-01235_1"}, psx)
report("4f PS1 card named by a disc code: certain match", rom and rom["id"] == 9 and score >= 1.0, (rom, how))
rom, score, how = romm.suggest({"Name": "DuckStation - shared_card_1"}, psx)
report("4g a shared PS1 card is still never linked", rom is None, how)

# ---- sure_links with these (the two PS2 cards of one game each keep their own slot)
class FakeApi:
    def call(self, method, path, query=None, body=None, files=None, raw=False):
        if path == "/api/platforms":
            return [{"id": 1, "slug": "switch"}, {"id": 2, "slug": "ngc"}, {"id": 3, "slug": "ps2"}, {"id": 4, "slug": "psx"}]
        if path == "/api/roms":
            every = {1: sw, 2: gc, 3: ps2, 4: psx}[query["platform_ids"]]
            return {"items": every}
        if path == "/api/saves": return [{"id": 1}]      # 16.1: a match by name alone is linked only when RomM has no save of it
        raise AssertionError(path)
data = {"links": {}, "base": {}}
saved = []
romm.save = lambda sm_, data_: saved.append(dict(data_["links"]))
romm.save_payload = lambda sm_, game, settings, platform, link=None: ({"kind": "zip", "stem": sm.safe_name(game["Name"])}, None)
sm.available_games = lambda games_, settings, platform: games_
games = [{"Name": "Switch - 0100300012F2A000", "SwitchTitleID": "0100300012F2A000"}, {"Name": "Dolphin GC USA - 01-GZ2E-gczelda2"},
         {"Name": "PS2 - BASLUS-21207dq8_0"}, {"Name": "PS2 - BASLUS-21207dq8_1"},
         {"Name": "Switch - 01004D300C5AE000", "SwitchTitleID": "01004D300C5AE000"}]
sm.also_known = lambda game: "Kirby and the Forgotten Land" if "01004D300C5AE000" in game["Name"] else ""
linked, maybe = romm.sure_links(sm, FakeApi(), data, games, {}, "Windows")
report("5a Sync all links the certain ones by itself: Switch file-name ID, GameCube hex code, both PS2 cards",
       sorted(linked) == sorted(g["Name"] for g in games[:4]), linked)
report("5b two cards of one game each keep their own RomM slot", data["links"]["PS2 - BASLUS-21207dq8_1"].get("slot") not in (None, romm.SLOT), data["links"]["PS2 - BASLUS-21207dq8_1"])
report("5c the ID-named Switch game matched by its bracket name waits for you (counted, not linked)", maybe == 1 and "Switch - 01004D300C5AE000" not in data["links"], maybe)

# ---- romm update (More tools)
calls = []
romm.load = lambda sm_: {"address": "http://x", "token": "t", "links": {}, "base": {}}
romm.Api = lambda *a, **k: FakeApi()
romm.sure_links = lambda *a: (calls.append("sure") or ([], 2))
romm.link_all = lambda *a, **k: calls.append("link_all") or 0
out = io.StringIO()
with contextlib.redirect_stdout(out):
    code = romm.run(sm, {"Settings": {}, "Games": games}, "Windows", argparse.Namespace(action="update", game=None, yes=False, all=False, gone=False))
report("6a romm update: certain links, then the name matches to choose, then the sync", calls == ["sure", "link_all"] and "Nothing is linked yet" in out.getvalue(), (calls, out.getvalue()[-300:]))
src = (d / "savemanager.py").read_text(encoding="utf-8")
report("6b More tools has 'RomM: link new games and sync every linked save' (action update), after the 15.3.0 items",
       'RomM: link new games and sync every linked save' in src and src.index("RomM: link new games") > src.index("Quiver recomps: check Games.json"))

# ---- gaming-mode screen in one go
writes = []
class Screen:
    def write(self, text): writes.append(text); return len(text)
    def flush(self): pass
    def isatty(self): return True
real_size, real_out = sm.big_screen_size, sys.stdout
sm.big_screen_size = lambda: (88, 30)
sys.stdout = Screen()
try:
    keys = iter(["down", "down", "select"])
    picked = sm.big_choose("TITLE", ["ONE", "TWO", "THREE"], lambda: next(keys))
finally:
    sys.stdout, sm.big_screen_size = real_out, real_size
screens = [t for t in writes if "TITLE" in t]
report("7a every screen is ONE write (3 screens for 2 moves and a choice) and the choice is still right", picked == 2 and len(screens) == 3, (picked, len(screens), len(writes)))
report("7b no wipe of the whole screen: each screen starts at the top and blanks only what is left of the old one",
       all("\x1b[2J" not in t for t in writes) and all(t.startswith("\x1b[?25l\x1b[H") and "\x1b[J" in t for t in screens), [t[:20] for t in writes][:4])
report("7c the third screen points at THREE", ">>>  THREE" in screens[-1])
out = io.StringIO()
with contextlib.redirect_stdout(out):
    keys = iter(["select"])
    sm.big_choose("TITLE", ["ONE"], lambda: next(keys))
report("7d not a screen (a log, a test): printed as before, no screen codes", "\x1b" not in out.getvalue() and "ONE" in out.getvalue())

# ---- XInput
report("8a controller: D-pad and A / B", sm.xinput_names(0x0001 | 0x1000, 0, 0) == {"up", "select"} and sm.xinput_names(0x2000, 0, 0) == {"back"})
report("8b controller: the left stick moves too, a small push does nothing", sm.xinput_names(0, 0, -30000) == {"down"} and sm.xinput_names(0, -30000, 0) == {"left"} and sm.xinput_names(0, 5000, 5000) == set())
import queue, threading
q, stop = queue.Queue(), threading.Event()
stop.set()
sm._pad_reader(q, stop)
report("8c the controller reader returns quietly when told to stop (no controller, no error)", q.empty())
print("\n".join(res))
