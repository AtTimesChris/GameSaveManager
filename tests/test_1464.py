"""(14.7.3: the copy now fails for good - the 14.6.8 retry recovers a single failure) 14.6.4 checks: NAS copy verified before pulling, settings copied to the NAS, newer version on the NAS noticed."""
import os, shutil, sys, zipfile
sys.path.insert(0, os.path.dirname(__file__))
from common import load, quiet, fresh, write, read
from pathlib import Path

progdir, work = sys.argv[1], sys.argv[2]
sm = load(progdir, "t1464"); quiet(sm); fresh(work)
res = []
def report(name, ok, detail): res.append(f"{'PASS' if ok else 'FAIL'} {name}: {detail}")
shutil.rmtree(sm.SCRIPT_DIR / "State", ignore_errors=True)
nas, pc, deck = f"{work}/nas", f"{work}/pc", f"{work}/deck"; os.makedirs(nas)
st = {"BackupRoots": {"Linux": nas}, "DeviceNames": {"Linux": "Deck"}}
g = lambda src: {"Name": "G", "SourceLinux": src}
write(pc, "a.sav", "A1", 1000); write(pc, "b.sav", "B1", 1000)
sm.backup_one_game(g(pc), st, "Linux", Path(nas), "PC", False, quiet=True)
s, d = sm.analyze_for_pull(g(deck), st, "Linux", "Deck", Path(nas))
report("normal pull still works", s == "pull" and sm.do_pull(g(deck), st, "Linux", "Deck", d) and read(deck, "a.sav") == "A1", s)
# PC writes new files but the upload is cut off after one file; marker then removed by hand (worst case)
write(pc, "a.sav", "A2", 2000); write(pc, "b.sav", "B2", 2000)
real = shutil.copy2; n = {"c": 0}
def flaky(src, dst, **kw):
    if str(dst).endswith((".part", ".gsm-part")) and "Current" in str(dst):
        n["c"] += 1
        if n["c"] >= 2 and "b.sav" in str(src): raise OSError("dropped")
    return real(src, dst, **kw)
sm.shutil.copy2 = flaky
try: sm.backup_one_game(g(pc), st, "Linux", Path(nas), "PC", False, quiet=True)
except OSError: pass
sm.shutil.copy2 = real
(Path(nas) / "G" / sm.PUSH_MARKER).unlink(missing_ok=True)
# make the NAS record look newer than the Deck's base so a pull is wanted: write meta digest of the full new save
meta = sm.read_meta(Path(nas) / "G"); meta["digest"] = sm.folder_digest(sm.list_files(pc, [], [])); sm.write_json_atomic(Path(nas) / "G" / "meta.json", meta)
s, d = sm.analyze_for_pull(g(deck), st, "Linux", "Deck", Path(nas))
ok = sm.do_pull(g(deck), st, "Linux", "Deck", d) if s == "pull" else None
report("mixed NAS copy is not pulled", s == "pull" and ok is False and read(deck, "a.sav") == "A1" and read(deck, "b.sav") == "B1",
       f"state={s}, pulled={ok}, deck now {read(deck, 'a.sav')}/{read(deck, 'b.sav')}")
# settings to NAS
(sm.SCRIPT_DIR / "Games.json").write_text('{"Settings": {}, "Games": []}') if not (sm.SCRIPT_DIR / "Games.json").exists() else None
target = sm.backup_settings_to_nas(st, "Linux")
copied = sorted(str(p.relative_to(target)) for p in target.rglob("*") if p.is_file()) if target else []
report("settings copied to the NAS", target is not None and "Games.json" in copied and any(c.startswith("State") for c in copied), f"{target and target.relative_to(nas)}: {copied}")
# newer version on the NAS
up = Path(nas) / sm.NAS_UPDATES; up.mkdir()
for ver in ("99.6.2", "99.6.10", "99.6.5"):       # 14.7.3: always newer than the program
    with zipfile.ZipFile(up / f"GameSaveManager-v{ver}.zip", "w") as z:
        z.writestr(f"GameSaveManager-v{ver}/savemanager.py", f'__version__ = "{ver}"\n')
found = sm.newer_on_nas({"Settings": st}, "Linux")
report("newest newer version found (99.6.10 > 99.6.5, numbers not text)", found and found[0] == "99.6.10", f"{found}")
print("\n".join(res))
