"""14.7.1: config_typos lists near-miss keys only. Optional 3rd argument: a real Games.json to read (read only)."""
import json, os, shutil, sys, io, contextlib, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {detail}")
d = Path(work) / "PC"; shutil.copytree(progdir, d)
nas = Path(work) / "nas"; nas.mkdir()
cfg = {"Settings": {"BackupRoots": {"Windows": str(nas)}, "VersionCont": 5, "holidaymode": True, "ProgressAfterSeconds": 3, "MyNote": "x"},
       "Games": [{"Name": "A", "Source": "C:/a", "SourceSteamdeck": "/a", "Proccess": "a.exe", "OGSource": "C:/old", "Processdmc1": "x",
                  "ProfileSource": "p", "SubSource": "s", "SaveStates": True, "PerFileSourceSteamDeck": "/x", "Catagory": "RPG"}]}
(d / "Games.json").write_text(json.dumps(cfg))
sm = load(d, "t1471t"); quiet(sm)
found = sm.config_typos(cfg)
text = " | ".join(found)
report("1 slips are listed", all(k in text for k in ('"VersionCont"', '"holidaymode"', '"SourceSteamdeck"', '"Proccess"')), text)
report("2 own extra keys and accepted spellings are not", len(found) == 4, text)
report("3 odd data does not crash", sm.config_typos({"Settings": [], "Games": ["x", 3]}) == [] and sm.config_typos({}) == [])
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    code = sm.cmd_status(argparse.Namespace(), sm.expand_games(sm.load_config(), "Windows"), "Windows")
report("4 status shows them and still ends normally", code == 0 and "look mistyped (the program ignores them) (4)" in buf.getvalue(), buf.getvalue()[-300:])
if len(sys.argv) > 3:
    raw = "\n".join(l for l in open(sys.argv[3], encoding="utf-8-sig").read().splitlines() if not l.lstrip().startswith("#"))
    real = sm.config_typos(json.loads(raw))
    res.append(f"INFO real Games.json: {len(real)} near-miss key(s): {real[:10]}")
print("\n".join(res))
# 5 free space in status
out = buf.getvalue()
print("PASS" if " free" in out.split("NAS folder:")[1].splitlines()[0] and "LOW" not in out else "FAIL", "5 status shows free space of the NAS folder", out.split("NAS folder:")[1].splitlines()[0][-40:])
sm.LOW_SPACE_BYTES = 10 ** 18
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    sm.cmd_status(argparse.Namespace(), sm.expand_games(sm.load_config(), "Windows"), "Windows")
print("PASS" if "** LOW" in buf.getvalue() else "FAIL", "5b low space is flagged")
