"""14.6.6 checks: Holiday mode keeps everything local; different Include/Exclude rules between devices are listed."""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from common import load, quiet, fresh, write, read
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
sm = load(progdir, "t1466"); quiet(sm); fresh(work)
res = []
def report(name, ok, detail): res.append(f"{'PASS' if ok else 'FAIL'} {name}: {detail}")
nas, sd, deck = f"{work}/nas", f"{work}/sd", f"{work}/deck"; os.makedirs(nas); os.makedirs(sd)
st = {"BackupRoots": {"Linux": nas}, "FallbackRoots": {"Linux": sd}, "DeviceNames": {"Linux": "Deck"}, "HolidayMode": True}
g = {"Name": "H", "SourceLinux": deck}
write(deck, "save.dat", "trip", 1000)
r = sm.post_game_backup(g, st, "Linux", "Deck")
report("holiday mode: after-game backup goes to the SD card only", (Path(sd) / "H" / "Current" / "save.dat").exists() and not (Path(nas) / "H").exists(), f"{r}")
report("holiday mode: sync refuses with a clear message", sm.cmd_sync(argparse.Namespace(), {"Settings": st, "Games": [g]}, "Linux") == 1, "returns 1")
st2 = dict(st, HolidayMode={"SteamDeck": True})
report("holiday mode per device ({'SteamDeck': true}) leaves Linux/PC normal", sm.get_roots(st2, "Linux")[0] is not None and sm.get_roots(st2, "SteamDeck")[0] is None, "ok")
st3 = dict(st, HolidayMode=False)
r = sm.cmd_sync(argparse.Namespace(), {"Settings": st3, "Games": [g]}, "Linux")
report("back home: Sync sends the holiday save to the NAS", read(f"{nas}/H/Current") == "trip", f"rc={r}")
# rules differences
pc_cfg = {"Settings": {"BackupRoots": {"Linux": nas}, "DeviceNames": {"Linux": "PC"}, "GlobalExclude": ["*.log"]},
          "Games": [{"Name": "A", "Include": ["*.sav"]}, {"Name": "B"}, {"Name": "OnlyPC"}]}
deck_cfg = {"Settings": {"BackupRoots": {"Linux": nas}, "DeviceNames": {"Linux": "Deck"}, "GlobalExclude": ["*.log"]},
            "Games": [{"Name": "A", "Include": ["*.sav", "*.cfg"]}, {"Name": "B"}, {"Name": "OnlyDeck"}]}
sm.write_rules_to_nas(pc_cfg, "Linux")
diff = sm.rules_differences(deck_cfg, "Linux")
report("rules check lists only the game whose rules differ", diff == [("PC", "A")], f"{diff}")
print("\n".join(res))
