"""15.4.1 checks. What and why:
steam_appid.txt - Steam writes it into this folder and then takes the program for another app ("Stop" -> "Start"): it must go at every
start, and nothing else may. RomM zips - RomM 5.4.1 fingerprints a zip by its contents: a save in step must be "same", a changed one
"upload" / "download", never a refused download or a false conflict. Link question - the numbers typed are the ones linked.
Names - the 16 IDs the user looked up. The .bat - from Steam in the classic console."""
import argparse, contextlib, hashlib, io, json, os, shutil, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh, write
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:600]}")
w = Path(work); d = w / "PC"; shutil.copytree(progdir, d)
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep
saves = w / "saves"; (w / "nas").mkdir(); (w / "local").mkdir()
(saves / "Folder" / "sub").mkdir(parents=True)
for name in ("a.sav", "sub/b.sav"): write(str(saves / "Folder"), name, "one " + name, 1700000000)
(d / "Games.json").write_text(json.dumps({"Settings": {"DeviceNames": {"Windows": "PC"}, "BackupRoots": {"Windows": str(w / "nas")},
    "FallbackRoots": {"Windows": str(w / "local")}, "SharedConfig": False}, "Games": [{"Name": "Folder", "Source": str(saves / "Folder"), "Platform": "x"}]}))
sm = load(d, "t1541"); quiet(sm); sys.path.insert(0, str(d))
for m in ("gameids", "romm"): sys.modules.pop(m, None)
import gameids, romm
assert str(sm.SCRIPT_DIR).startswith(str(w)) and romm.__file__.startswith(str(d))
report("1 version 15.4.1 or newer", sm.version_key(sm.__version__) >= sm.version_key("15.4.1"), sm.__version__)

f = d / "steam_appid.txt"
f.write_bytes(b"260499059\n\0"); said = sm.clear_steam_appid()
report("2 Steam's file (a number, a line end, a zero byte) is removed and the log line names the number", not f.exists() and "260499059" in said, said)
report("2b no file: nothing happens", sm.clear_steam_appid() == "")
f.write_bytes(b"my own notes"); said = sm.clear_steam_appid()
report("2c a file with anything but a number is left alone", f.exists() and said == "", said)
f.unlink(); other = saves / "steam_appid.txt"; other.write_bytes(b"480"); sm.clear_steam_appid()
report("2d a steam_appid.txt in another folder is never touched", other.read_bytes() == b"480")

f.write_bytes(b"-1886984589\n\0"); said = sm.clear_steam_appid()
report("2e a negative number (what Steam writes after a right start) is removed too", not f.exists() and "-1886984589" in said, said)
f.write_bytes(b"12-34"); sm.clear_steam_appid(); report("2f 12-34 is no number: left alone", f.exists()); f.unlink()

class Api:
    def __init__(self): self.saves, self.content, self.sent = [], {}, []
    def put(self, content, hashed):
        n = len(self.content) + 1; self.content[n] = content
        self.saves = [{"id": n, "content_hash": hashed, "updated_at": f"2026-12-{n:02}"}]
    def call(self, method, path, query=None, body=None, files=None, raw=False):
        if method == "GET" and path == "/api/saves": return self.saves
        if method == "GET": return self.content[int(path.split("/")[3])]
        self.sent.append(query); self.put(files["saveFile"][1], romm.zip_fingerprint(files["saveFile"][1]))      # as RomM 5.4.1 does
api, md5 = Api(), lambda b: hashlib.md5(b).hexdigest()
conf = sm.expand_games(sm.load_config(), "Windows"); game = conf["Games"][0]; settings = conf["Settings"]
data = {"address": "", "token": "", "links": {"Folder": {"rom_id": 1, "kind": "zip"}}, "base": {}}
romm.save = lambda *a: None
plan = lambda: romm.plan_one(sm, api, data, game, settings, "Windows")
by_hand = md5("\n".join(f"{n}:{md5(('one ' + n).encode())}" for n in ("a.sav", "sub/b.sav")).encode())
what, _, det = plan(); romm.do_upload(sm, api, data, game, det)
report("3 the fingerprint RomM gives a zip is worked out the same way", api.saves[0]["content_hash"] == by_hand and by_hand != det["local"], (by_hand, api.saves))
report("3b sent, nothing changed since: in step (15.4.0 said 'changed in RomM')", what == "upload" and plan()[0] == "same", plan()[:2])
(saves / "Folder" / "a.sav").write_text("two"); what = plan()
report("3c played here since: it is sent (15.4.0 said 'changed on both sides')", what[0] == "upload", what[:2])
romm.do_upload(sm, api, data, game, what[2])
files = {"a.sav": w / "x1", "sub/b.sav": w / "x2"}
for p in files.values(): p.write_text("from the Deck")
z = romm.zip_bytes(files); api.put(z, romm.zip_fingerprint(z)); what = plan()
report("3d a newer one in RomM: fetched, not refused, and then in step", what[0] == "download"
       and romm.do_download(sm, api, data, game, what[2], settings, "Windows", "PC").startswith("fetched")
       and (saves / "Folder" / "a.sav").read_text() == "from the Deck" and plan()[0] == "same", plan()[:2])
(saves / "Folder" / "a.sav").write_text("three"); files["a.sav"].write_text("four"); z = romm.zip_bytes(files); api.put(z, romm.zip_fingerprint(z))
report("3e changed on both sides is still a conflict", plan()[0] == "conflict", plan()[:2])
(saves / "Folder" / "a.sav").write_text("from the Deck"); api.put(z, "0" * 32); what = plan()
report("3f a damaged file is still refused and nothing is written", romm.do_download(sm, api, data, game, what[2], settings, "Windows", "PC").startswith("NOT")
       and (saves / "Folder" / "a.sav").read_text() == "from the Deck", what[:2])
api.put(z, md5(z)); report("3g a RomM that gives the plain MD5 still works", plan()[0] == "download", plan()[:2])
report("3h something that is no zip has no such fingerprint", romm.zip_fingerprint(b"card") is None)

q = sm.read_question("\nEnter = link all 3   numbers = link only these (e.g. 1 3)   Q = cancel: ", "   1  Switch - A\n        ->  B\n   2  PS2 - C\n        ->  D\n")
report("4 the new link question works with the controller: mark numbers, B cancels", q["many"] and q["back"] == "q" and ("", "link all 3") in q["options"], q)
report("5 the 16 names the user found", gameids.NAMES["010059B017F9E000"] == "30XX" and gameids.NAMES["0100E21011446000"].endswith("Wings of Ruin")
       and all(gameids.clean_id(k)[0] for k in gameids.NAMES), len(gameids.NAMES))
bat = (d / "GameSaveManager.bat").read_bytes()
report("6 the .bat: CRLF, the classic console when Steam starts it, unchanged otherwise", b"\n" not in bat.replace(b"\r\n", b"")
       and b"if defined SteamTenfoot goto big" in bat and bat.count(b"conhost.exe python savemanager.py") == 2 and b"\r\npython savemanager.py\r\npause\r\n" in bat)
print("\n".join(res))
