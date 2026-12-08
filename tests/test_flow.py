"""Old-vs-new flow: the same two-device story run on a program copy. Prints one line per step."""
import argparse, json, os, shutil, sys
sys.path.insert(0, os.path.dirname(__file__))
from common import load, quiet, fresh, write, read
from pathlib import Path

progdir, work = sys.argv[1], sys.argv[2]
sm = load(progdir, "flow"); quiet(sm)
fresh(work); shutil.rmtree(sm.SCRIPT_DIR / "State", ignore_errors=True)
nas, pc, deck, deckfb = (f"{work}/{n}" for n in ("nas", "pc", "deck", "deck-sd"))
os.makedirs(nas); os.makedirs(deckfb)
S = {"PC": {"BackupRoots": {"Linux": nas}, "DeviceNames": {"Linux": "PC"}, "WaitAfterGameExitSeconds": 0},
     "Deck": {"BackupRoots": {"Linux": nas}, "FallbackRoots": {"Linux": deckfb}, "DeviceNames": {"Linux": "Deck"}}}
SRC = {"PC": pc, "Deck": deck}
def g(dev): return {"Name": "Game A", "SourceLinux": SRC[dev]}
def cfg(dev): return {"Settings": S[dev], "Games": [g(dev)]}
out = []
def step(label, value): out.append(f"{label:<58} {value}")
def nas_save(): return read(f"{nas}/Game A/Current")
def syncall(dev): return sm.cmd_syncall(argparse.Namespace(only="", skip="", yes=True), cfg(dev), "Linux")

write(pc, "save.dat", "v1", 1_000_000)
step("1 PC backup v1 (NAS direct)", sm.backup_game(g("PC"), S["PC"], "Linux", Path(nas), "PC", False))
step("2 PC backup again (no change)", sm.backup_game(g("PC"), S["PC"], "Linux", Path(nas), "PC", False))
step("3 Deck sync all (no local save)", (syncall("Deck"), read(deck)))
write(deck, "save.dat", "v2", 1_000_100)
step("4 Deck after-game backup (SD first, then NAS)", (sm.post_game_backup(g("Deck"), S["Deck"], "Linux", "Deck"), nas_save()))
step("5 PC sync all (Deck's v2 is newer)", (syncall("PC"), read(pc)))
write(pc, "save.dat", "v3", 1_000_200); write(deck, "save.dat", "v4", 1_000_300)
step("6 Deck after-game backup v4", (sm.post_game_backup(g("Deck"), S["Deck"], "Linux", "Deck")[0], nas_save()))
step("7 PC sync all --yes (both changed)", (syncall("PC"), read(pc), nas_save()))
step("8 PC backup v3 (Deck's v4 newer)", (sm.backup_game(g("PC"), S["PC"], "Linux", Path(nas), "PC", False), nas_save()))
off = dict(S["Deck"], BackupRoots={"Linux": f"{work}/nas-offline"})
write(deck, "save.dat", "v5", 1_000_400)
step("9 Deck backup v5 with the NAS offline", sm.post_game_backup(g("Deck"), off, "Linux", "Deck"))
step("10 Deck sync (NAS back)", (sm.cmd_sync(argparse.Namespace(), cfg("Deck"), "Linux"), nas_save()))
step("11 PC sync all --yes", (syncall("PC"), read(pc), nas_save()))
versions = sorted(p.name.split("__", 2)[-1] for p in Path(f"{nas}/Game A/Versions").iterdir())
step("12 NAS Versions (who wrote them)", versions)
meta = json.load(open(f"{nas}/Game A/meta.json"))
step("13 meta.json keys", sorted(meta))
step("14 State files", sorted(p.name for p in (sm.SCRIPT_DIR / "State").iterdir()))
step("15 leftover temp/marker files", sorted(str(p.relative_to(work)) for p in Path(work).rglob("*") if p.name.endswith((".tmp", ".part", ".partial")) or p.name == sm.PUSH_MARKER))
print("\n".join(out))
