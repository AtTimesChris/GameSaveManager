"""14.8.21 checks: the save folder of a Switch game comes from Ryujinx's own list (imkvdb.arc), not from the newest file
date or a copied-in ExtraData0; without a readable list it works as before; when the folder changes, nothing goes over
the shared copy until you chose; asked about once."""
import argparse, contextlib, io, json, os, shutil, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:500]}")
fwd = lambda p: str(p).replace(chr(92), "/")
w = Path(work); nas, local = w / "nas", w / "local"; nas.mkdir(); local.mkdir()
d = w / "PC"; shutil.copytree(progdir, d)
A, B, C = "0100AAAAAAAAA000", "0100BBBBBBBBB000", "0100CCCCCCCCC000"
ryu = w / "ryu" / "bis" / "user" / "save"; T = 1_700_000_000
def folder(number, title, text, when, kind=1, name="save.bin"):
    f = ryu / f"{number:016x}"; (f / "0").mkdir(parents=True, exist_ok=True)
    (f / "ExtraData0").write_bytes(int(title, 16).to_bytes(8, "little") + bytes(24) + bytes([kind]) + bytes(40)); os.utime(f / "ExtraData0", (when, when))
    (f / "0" / name).write_text(text); os.utime(f / "0" / name, (when, when)); return f / "0"
index = w / "ryu" / "bis" / "system" / "save" / "8000000000000000" / "0" / "imkvdb.arc"; index.parent.mkdir(parents=True)
def own_list(*rows):
    raw = b"IMKV" + bytes(4) + struct.pack("<I", len(rows))
    for number, title, kind in rows:
        raw += b"IMEN" + struct.pack("<II", 64, 64) + int(title, 16).to_bytes(8, "little") + bytes(24) + bytes([kind]) + bytes(31) + number.to_bytes(8, "little") + bytes(56)
    index.write_bytes(raw)
used, leftover = folder(0x5a, A, "played in 2024", T), folder(6, A, "empty, but a newer date", T + 5000)
wrong = folder(3, B, "really game C", T + 9000); right_b = folder(7, B, "game B", T)          # 3 was copied in by hand
st = {"BackupRoots": {"Windows": fwd(nas)}, "FallbackRoots": {"Windows": fwd(local)}, "DeviceNames": {"Windows": "PC"}, "SharedConfig": False}
(d / "Games.json").write_text(json.dumps({"Settings": st, "Games": [{"Name": "zEmu_Switch - Ryujinx", "SwitchRyujinxSource": fwd(ryu)}]}, indent=4))
(d / "SwitchTitles.json").write_text("{}")
sm = load(d, "t14821"); quiet(sm)
assert str(sm.SCRIPT_DIR).startswith(str(w))
for p in (ryu, nas, local): assert os.path.abspath(p).startswith(os.path.abspath(work))
conf = lambda: sm.expand_games(sm.load_config(), "Windows")
game = lambda title: next(g for g in conf()["Games"] if g["Name"] == "Switch - " + title)
number = lambda title: Path(game(title)["Source"]).parent.name[-2:]
NAME = "Switch - " + A; book = d / "State" / "PC-ryujinx-folders.json"

report("1 version 14.8.21 or newer", sm.version_key(sm.__version__) >= sm.version_key("14.8.21"), sm.__version__)
index.write_bytes(b"IMKV" + bytes(4) + struct.pack("<I", 3) + b"rubbish")
report("2a a list that cannot be read: as before (the newest date)", sm.ryujinx_index(ryu) is None and number(A) == "06" and number(B) == "03")
index.unlink(); report("2b no list: as before, nothing asked", number(A) == "06" and not sm.waiting_conflicts("PC"))
# the shared copy, as another device left it; this device backed up folder 06 until now
sm.backup_game(game(A), st, "Windows", nas, "PC", False); cur = sm.game_dir(nas, NAME) / "Current" / "save.bin"
book.unlink()                                                          # an installation from before 14.8.21
own_list((0x5a, A, 1), (3, C, 1), (7, B, 1), (9, A, 2))
report("3a the folder Ryujinx uses wins over the newer date", number(A) == "5a", number(A))
report("3b and over an ExtraData0 that was copied in", number(B) == "07" and number(C) == "03", (number(B), number(C)))
report("3c the change is remembered and waits for your choice, once", NAME in sm.waiting_conflicts("PC") and "Switch - " + B in sm.waiting_conflicts("PC")
       and "Switch - " + C not in sm.waiting_conflicts("PC") and json.loads(book.read_text())[str(ryu)][A].startswith("000000000000005a"), sm.waiting_conflicts("PC"))
other = next(g for g in conf()["Games"] if g.get("SwitchOtherSaves")); ss = sm.get_save_set(other, st, "Windows").files([], other["Exclude"])
report("3d the folder Ryujinx does not use is still backed up under other saves", any(k.startswith("0000000000000006/") for k in ss) and not any("5a/" in k for k in ss), sorted(ss)[:4])
(used / "save.bin").write_text("an older game, a new date"); os.utime(used / "save.bin", (T + 99_999, T + 99_999))
one = sm.backup_game(game(A), st, "Windows", nas, "PC", False); two = sm.post_game_backup(game(A), st, "Windows", "PC")
with contextlib.redirect_stdout(io.StringIO()):
    sm.cmd_syncall(argparse.Namespace(only=None, skip=None, yes=True, preview=False), conf(), "Windows")
report("4 nothing goes over the shared copy before you chose (backup, after a game, Sync all)", cur.read_text() == "empty, but a newer date" and NAME in sm.waiting_conflicts("PC"), (one, two))
r = sm.settle_one(game(A), conf(), "Windows", lambda g, det: "mine"); sm.post_game_backup(game(A), st, "Windows", "PC")
report("5 'keep mine' sends it, the replaced one is kept in Versions", cur.read_text() == "an older game, a new date" and NAME not in sm.load_conflicts("PC"), (r, cur.read_text(), sm.load_conflicts("PC")))
conf(); report("6 not asked again", NAME not in sm.waiting_conflicts("PC"))
print("\n".join(res))
