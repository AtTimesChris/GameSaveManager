"""14.7.5 checks: syncall --preview names what would happen for each case and changes nothing."""
import io, json, os, shutil, sys, contextlib, argparse, builtins, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh, write, read
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {str(detail)[:400]}")
fwd = lambda p: str(p).replace(chr(92), "/")
nas = Path(work) / "nas"; nas.mkdir(); local = Path(work) / "local"; local.mkdir()
d = Path(work) / "PC"; shutil.copytree(progdir, d)
names = ["Same", "LocalNewer", "OtherNewer", "Both", "Never", "Busy"]
src = {n: Path(work) / "saves" / n for n in names}
for n in names: write(str(src[n]), "save.dat", n + "-1", 1000)
st = {"BackupRoots": {"Windows": fwd(nas)}, "FallbackRoots": {"Windows": fwd(local)}, "DeviceNames": {"Windows": "PC"}, "WaitAfterGameExitSeconds": 0}
cfg = {"Settings": st, "Games": [{"Name": n, "Source": fwd(src[n])} for n in names] + [{"Name": "NoPath", "SourceSteamDeck": "/x"}]}
(d / "Games.json").write_text(json.dumps(cfg, indent=4))
sm = load(d, "t1475"); quiet(sm)
assert str(sm.SCRIPT_DIR).startswith(str(Path(work)))
sm.launched_by_steam = lambda: False
conf = lambda: sm.expand_games(sm.load_config(), "Windows")
game = lambda n: [g for g in conf()["Games"] if g["Name"] == n][0]
for n in names:
    if n != "Never":
        sm.backup_one_game(game(n), st, "Windows", Path(nas), "PC", False, quiet=True)
        s, det = sm.analyze_for_pull(game(n), st, "Windows", "PC", Path(nas))
        if det: sm.set_base("PC", n, det["remote_digest"])
def other_device_saves(n, text):
    cur = nas / n / "Current"; write(str(cur), "save.dat", text, 5000)
    meta = sm.read_meta(nas / n); meta["digest"] = sm.folder_digest(sm.list_files(cur, [], [])); meta["last_device"] = "Deck"
    sm.write_json_atomic(nas / n / "meta.json", meta)
write(str(src["LocalNewer"]), "save.dat", "LocalNewer-2", 3000)
other_device_saves("OtherNewer", "OtherNewer-deck")
write(str(src["Both"]), "save.dat", "Both-pc", 3000); other_device_saves("Both", "Both-deck")
(nas / "Busy" / sm.PUSH_MARKER).write_text("x"); write(str(src["Busy"]), "save.dat", "Busy-2", 3000)
states = {n: sm.analyze_for_pull(game(n), st, "Windows", "PC", Path(nas))[0] for n in names}
report("0 the synthetic cases are what they should be", states == {"Same": "uptodate", "LocalNewer": "local_ahead", "OtherNewer": "pull",
       "Both": "conflict", "Never": "nocloud", "Busy": "busy"}, states)
def snapshot():
    out = []
    for root in (nas, local, Path(work) / "saves", d / "State", d / "Games.json"):
        for p in ([root] if root.is_file() else sorted(root.rglob("*")) if root.exists() else []):
            if p.is_file(): out.append((str(p), p.stat().st_size, p.read_bytes()))
    return out
before = snapshot()
builtins.input = lambda p="": (_ for _ in ()).throw(AssertionError("the preview asked a question"))
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    code = sm.cmd_syncall(argparse.Namespace(only="", skip="", yes=False, preview=True), conf(), "Windows")
text = buf.getvalue()
def block(title):
    lines = text.splitlines(); i = next((k for k, l in enumerate(lines) if title in l), None)
    out = []
    for l in (lines[i + 1:] if i is not None else []):
        if not l.startswith("     - "): break
        out.append(l)
    return " ".join(out)
report("1 preview lists upload / fetch / both / busy and the count that is the same", code == 0
       and "LocalNewer" in block("Would be uploaded") and "Never  (first backup)" in block("Would be uploaded")
       and "OtherNewer  (from Deck)" in block("Would be fetched") and "Both  (both changed: you are asked. Not certain which save is further: " in block("Changed on both")
       and "Busy" in block("Skipped for now") and "Already the same on both sides: 1" in text and "NoPath" not in text, text)
report("2 preview changed nothing (NAS, local folder, saves, State, Games.json) and asked nothing", snapshot() == before)
# 3 the real Sync all still does the work afterwards (functionality kept)
answers = iter(["s"] * 5); builtins.input = lambda p="": next(answers, "")
with contextlib.redirect_stdout(io.StringIO()):
    sm.cmd_syncall(argparse.Namespace(only="", skip="", yes=True), conf(), "Windows")
report("3 the real Sync all then uploads and fetches as before", read(str(nas / "LocalNewer" / "Current")) == "LocalNewer-2"
       and read(str(src["OtherNewer"])) == "OtherNewer-deck" and read(str(nas / "Never" / "Current")) == "Never-1"
       and read(str(src["Both"])) == "Both-pc", f'{read(str(nas / "LocalNewer" / "Current"))} {read(str(src["OtherNewer"]))} {read(str(src["Both"]))}')
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    sm.cmd_syncall(argparse.Namespace(only="", skip="", yes=False, preview=True), conf(), "Windows")
report("3b preview afterwards: only the game changed on both is left", "Would be uploaded" not in buf.getvalue() and "Would be fetched" not in buf.getvalue()
       and "Both" in buf.getvalue(), buf.getvalue())
# 4 Tools menu: the preview is the last item
answers = iter([""]); builtins.input = lambda p="": next(answers, "")
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    sm.tools_menu(conf(), "Windows")
menu = [l.strip() for l in buf.getvalue().splitlines() if l.strip()[:2].strip().isdigit()]
number_of = {l.split(None, 1)[1]: int(l.split(None, 1)[0]) for l in menu if l.split(None, 1)[0].isdigit()}   # 14.8.12: headings
key = lambda start: next((v for k, v in number_of.items() if k.startswith(start)), None)
report("4 Tools menu: preview numbered right after the 14.7.3 items", key("Games.json key") is not None
       and key("Sync all: preview") == key("Games.json key") + 1, number_of)
print("\n".join(res))
