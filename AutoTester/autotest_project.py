"""
Game Save Manager: the AutoTester's steps (see AutoTester/README.md and autotest_project_TEMPLATE.py).

SAFETY. Every step runs a COPY of the program in AutoTester/sandbox/program (savemanager.py works from its own folder, so the
copy has its own Games.json, State, Logs and Backups) with made-up games, made-up save folders, a made-up "NAS" and local
folder, all inside the sandbox. The home, AppData and temp folders are pointed into the sandbox too (findsaves, the Startup
folder, temporary files). Nothing reaches your saves, the NAS, Steam, the Deck, RomM or Windows' start; before every step
`prove()` checks that every path the copy uses is inside the sandbox, and the step stops if one is not.
`--live` is not supported: the steps would change real saves.

Off screen (OFFSCREEN_TEST.bat): commands of the copy run with their answers typed in; their output, the copy's program log and
the sandbox files are checked. Your screen, mouse and keyboard are not used.
On screen (ONSCREEN_TEST.bat): the menus in a real console window with real key presses and a picture; you judge the pictures.
"""
import json, os, shutil, subprocess, sys, time
from pathlib import Path

from autotest_core import step

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
BOX = HERE / "sandbox"
PROG = BOX / "program"
def program_files():
    """The program's own list (PROGRAM_FILES in savemanager.py), so a new program file is never left out of the sandbox."""
    import re
    text = (PROJECT / "savemanager.py").read_text(encoding="utf-8")
    names = re.findall(r'"([^"]+)"', re.search(r"PROGRAM_FILES\s*=\s*\[(.*?)\]", text, re.S).group(1))
    return [n for n in names if (PROJECT / n).is_file() and not n.endswith((".sh", "V14-GUIDE.txt")) or n == "GameSaveManager.sh"]


FILES = program_files()
TITLE = "0400486024DEC000"          # a real-looking Switch title id (the program knows it as Ocarina); the save itself is made up
FAKE = "gsmfakegame"
KIRBY = "01004D300C5AE000"          # a Switch title the sandbox only knows by number; its made-up ROM file names it                # a copy of Windows' ping.exe under this name: a "game" that runs a few seconds


def fwd(path):
    return str(path).replace("\\", "/")


def inside(path):
    try:
        Path(path).resolve().relative_to(BOX.resolve())
        return True
    except ValueError:
        return False


def put(folder, files, when=None):
    for name, text in files.items():
        f = Path(folder) / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
        if when:
            os.utime(f, (when, when))


# ---------------------------------------------------------------- the sandbox
def build():
    """A fresh sandbox: the program copy, made-up saves, NAS and local folders, and a Games.json that names only those."""
    if BOX.exists():
        shutil.rmtree(BOX)
    for sub in ("program", "saves", "nas", "local", "home/AppData/Roaming", "home/AppData/Local", "home/Documents", "temp", "bin"):
        (BOX / sub).mkdir(parents=True, exist_ok=True)
    for name in FILES:
        shutil.copy2(PROJECT / name, PROG / name)
    shutil.copy2(Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "PING.EXE", BOX / "bin" / f"{FAKE}.exe")
    s = BOX / "saves"
    old = time.time() - 3 * 86400
    put(s / "Alpha", {"slot1.sav": "alpha level 1", "options.cfg": "volume=5", "logs/run.log": "a log"}, old)
    put(s / "Beta", {"save.dat": "beta start"}, old)
    put(s / "Fake Game", {"slot.sav": "fake start"}, old)
    put(s / "lichii" / TITLE, {"slot0": "zelda in the emulator"}, old)        # a Switch save in an emulator ...
    put(s / "recomp" / "save", {"slot0": "zelda in the recomp, different"}, old)  # ... and its recomp, never in step before
    put(s / "lichii" / KIRBY, {"slot0": "kirby"}, old)                         # a Switch game known only by its number ...
    put(BOX / "roms", {f"Kirby and the Forgotten Land [{KIRBY}].xci": "rom"})  # ... and its ROM file, which names it
    q = BOX / "quiver"                                                         # a made-up Quiver Launcher with one played port
    put(q / "Ports" / "PS3" / "DeltaGame-DeltaPort", {"recomplauncher.json": json.dumps({"name": "Delta Port", "saves": ["{install}/save"],
        "start": {"program": ["delta.exe"]}}), "save/slot.sav": "delta", "delta.exe": ""})
    settings = {
        "BackupRoots": {"Windows": fwd(BOX / "nas")}, "FallbackRoots": {"Windows": fwd(BOX / "local")},
        "DeviceNames": {"Windows": "PC", "SteamDeck": "Deck"}, "SharedConfig": False, "RommAutoSync": False,
        "PcWatch": True, "PcWatchTray": False, "WaitAfterGameExitSeconds": 2, "KeepInStep": True, "SkipLaunchChecks": True,
        "StepGroups": [{"Name": "Zelda test", "SwitchTitle": TITLE, "Copies": [
            {"Name": "Lichii", "Path": fwd(s / "lichii" / TITLE), "Process": ["lichii"]},
            {"Name": "Recomp", "Path": fwd(s / "recomp" / "save"), "Process": ["zrecomp"]}]}]}
    games = [
        {"Name": "Alpha", "Source": fwd(s / "Alpha"), "Platform": "PC"},
        {"Name": "Beta", "Source": fwd(s / "Beta"), "Platform": "PC"},
        {"Name": "Fake Game", "Source": fwd(s / "Fake Game"), "Process": FAKE, "Platform": "PC"},
        {"Name": "zEmu_Switch - Lichii", "SwitchSource": fwd(s / "lichii"), "Process": "lichii", "Platform": "Emulator"},
        {"Name": "Zelda Recomp", "Source": fwd(s / "recomp"), "Platform": "Recomp"}]
    (PROG / "Games.json").write_text(json.dumps({"Settings": settings, "Games": games}, indent=4), encoding="utf-8")
    (PROG / "SwitchTitles.json").write_text("{}", encoding="utf-8")
    prove()


def prove():
    """Stops the step when anything the copy would use lies outside the sandbox."""
    data = json.loads((PROG / "Games.json").read_text(encoding="utf-8"))
    paths = [PROG]
    st = data["Settings"]
    paths += [v for k in ("BackupRoots", "FallbackRoots") for v in st.get(k, {}).values()]
    paths += [c["Path"] for g in st.get("StepGroups", []) for c in g["Copies"]]
    paths += [g[k] for g in data["Games"] for k in g if k.endswith("Source")]
    bad = [p for p in paths if not inside(p)]
    if bad or PROG.resolve() == PROJECT.resolve() or (PROG / "RomM.json").exists():
        raise RuntimeError(f"not inside the sandbox, nothing was run: {bad}")


def environment():
    """Home, AppData and temp inside the sandbox for every program a step starts."""
    home = BOX / "home"
    os.environ.update(USERPROFILE=str(home), HOME=str(home), APPDATA=str(home / "AppData" / "Roaming"),
                      LOCALAPPDATA=str(home / "AppData" / "Local"), TEMP=str(BOX / "temp"), TMP=str(BOX / "temp"),
                      PYTHONIOENCODING="utf-8", NO_COLOR="1", GSM_SWITCH_GAMES=str(BOX / "roms"), GSM_NEW_GAMES="0")      # 16.0: a watcher here never asks the registry for the real Steam
    os.environ.pop("SteamGameId", None); os.environ.pop("SteamAppId", None)


# ---------------------------------------------------------------- the tester's hooks
def before_run(ctx):
    if ctx.live:
        raise SystemExit("--live is not supported for Game Save Manager: the steps would change real saves.")
    build()
    import atexit                                           # the full notes (what, why, expected, happened) after every run
    atexit.register(lambda: subprocess.run([sys.executable, "-B", "-I", str(PROJECT / "tools" / "test_notes.py")]))


def start(ctx):
    prove()
    environment()
    return ctx


# ---------------------------------------------------------------- helpers for the steps
def gsm(ctx, *words, keys="", timeout=180):
    """The sandbox copy: python savemanager.py <words>, answers typed in. -> (exit code, output)."""
    prove()
    return ctx.run_cli([sys.executable, "-B", str(PROG / "savemanager.py"), *words], keys=keys, timeout=timeout, cwd=PROG)


def plog():
    """The copy's program log (all months)."""
    return "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in sorted((PROG / "Logs").rglob("Program-*.log")))


def backups(game):
    """Version folders of a game in the made-up NAS."""
    folder = next((p for p in (BOX / "nas").rglob("meta.json") if p.parent.name == game or game in p.parent.name), None)
    return sorted((folder.parent / "Versions").iterdir()) if folder and (folder.parent / "Versions").is_dir() else []


def tail(out, n=3):
    lines = [l for l in out.strip().splitlines() if l.strip()]
    return " | ".join(lines[-n:])[:300]


def menu(ctx, keys, timeout=180):
    """The main menu of the copy with the keys typed in (always ends with q)."""
    return gsm(ctx, keys=keys + "\n0\nq\nq\n", timeout=timeout)


def save_text(name="Alpha", file="slot1.sav"):
    return (BOX / "saves" / name / file).read_text(encoding="utf-8")


def ensure_versions(ctx, game="Alpha", count=2):
    """At least `count` versions of a game in the made-up NAS (a changed save, then a backup)."""
    n = 0
    while len(backups(game)) < count and n < count + 2:
        put(BOX / "saves" / game, {"slot1.sav": f"{game.lower()} level {time.time():.0f}-{n}"})
        gsm(ctx, "backup", game); n += 1
    return len(backups(game))


def played():
    """Once per run: the made-up game played for 65 seconds through its launch option (play time is counted in minutes)."""
    mark = BOX / "temp" / "played-65s"
    if not mark.exists():
        subprocess.run([sys.executable, "-B", str(PROG / "savemanager.py"), "launch", "Fake Game", "--",
                        str(BOX / "bin" / f"{FAKE}.exe"), "-n", "66", "127.0.0.1"], cwd=str(PROG), capture_output=True, timeout=400)
        mark.write_text("done")


def fake_game(seconds=5):
    """The made-up game: a renamed ping.exe that runs `seconds`, with no window."""
    return subprocess.Popen([str(BOX / "bin" / f"{FAKE}.exe"), "-n", str(seconds + 1), "127.0.0.1"], stdout=subprocess.DEVNULL,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def watcher():
    """The copy's PC watcher, in the background, with no window and no icon (PcWatchTray is off in the sandbox)."""
    log = open(BOX / "temp" / "watcher-out.txt", "w", encoding="utf-8")
    return subprocess.Popen([sys.executable, "-B", str(PROG / "savemanager.py"), "pcwatch"], cwd=str(PROG), stdout=log,
                            stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def wait_for(text, seconds):
    end = time.time() + seconds
    while time.time() < end:
        if text in plog():
            return True
        time.sleep(1)
    return False


# ================================================================ off screen: commands and menus of the copy
@step("2.3", "status --problems: the exit code follows the number of problems", area="status", where="offscreen")
def status_problems(ctx):
    code, out = gsm(ctx, "status", "--problems")
    line = next((l for l in out.splitlines() if "Problems:" in l), "")
    try:
        n = int(line.split("Problems:")[1].split()[0])
    except (IndexError, ValueError):
        return "fail", f"No 'Problems: N' line. {tail(out)}", []
    ok = code == (1 if n else 0)
    return ("ok" if ok else "fail"), f"Problems: {n}, exit code {code} ({'as it should' if ok else 'expected ' + str(1 if n else 0)}).", []


@step("4.3", "Game menu 11: compare two versions", area="versions", where="offscreen")
def compare_versions(ctx):
    have = ensure_versions(ctx, "Alpha", 2)
    code, out = menu(ctx, "s\nAlpha\n11\n2 1\n\n")
    words = [w for w in ("Added", "Removed", "Changed", "The same") if w in out]
    ok = have >= 2 and len(words) >= 2
    return ("ok" if ok else "fail"), f"{have} versions; the comparison printed: {', '.join(words) or 'none of Added / Removed / Changed / The same'}.", []


@step("4.4", "Game menu 10: pin a version with a label, then unpin it", area="versions", where="offscreen")
def pin_version(ctx):
    ensure_versions(ctx, "Alpha", 2)
    code, out = menu(ctx, "s\nAlpha\n10\n1\ntest pin\n\n")
    _, listed = gsm(ctx, "pinned")
    pinned = "test pin" in listed
    code2, out2 = menu(ctx, "s\nAlpha\n10\n1\n\n")
    _, after = gsm(ctx, "pinned")
    unpinned = "test pin" not in after
    res = "ok" if pinned and unpinned else "partly" if pinned else "fail"
    return res, f"Pinned with its label: {'yes' if pinned else 'no'}; picked again: {'unpinned' if unpinned else 'still pinned'}. {tail(listed, 2)}", []


@step("4.5", "versions --extract copies one version into an empty folder, saves untouched", area="versions", where="offscreen")
def extract_version(ctx):
    ensure_versions(ctx, "Alpha", 2)
    before = save_text()
    dest = BOX / "temp" / "extract"
    shutil.rmtree(dest, ignore_errors=True)
    code, out = gsm(ctx, "versions", "Alpha", "--extract", "1", str(dest))
    files = [p for p in dest.rglob("*") if p.is_file()] if dest.exists() else []
    ok = code == 0 and files and save_text() == before and "not touched" in out
    return ("ok" if ok else "fail"), f"Exit {code}; {len(files)} file(s) copied out; the save {'unchanged' if save_text() == before else 'CHANGED'}. {tail(out, 2)}", []


@step("4.6", "Game menu 12: export the save to a zip", area="versions", where="offscreen")
def export_zip(ctx):
    exports = PROG / "Backups" / "Exports"
    before = set(exports.glob("*.zip")) if exports.exists() else set()
    code, out = menu(ctx, "s\nAlpha\n12\n\n")
    new = sorted(set(exports.glob("*.zip")) - before) if exports.exists() else []
    if not new:
        return "fail", f"No new zip in Backups\\Exports. {tail(out)}", []
    import zipfile
    names = zipfile.ZipFile(new[-1]).namelist()
    ok = any(n.endswith("slot1.sav") for n in names)
    return ("ok" if ok else "fail"), f"{new[-1].name}: {len(names)} file(s){', the save is in it' if ok else ', slot1.sav missing'}.", []


@step("4.7", "Game menu 4: Details", area="game menu", where="offscreen")
def details(ctx):
    code, out = menu(ctx, "s\nAlpha\n4\n\n")
    want = ["Play time here", "Status", "NAS", "local"]
    have = [w for w in want if w.lower() in out.lower()]
    return ("ok" if len(have) == len(want) else "partly" if have else "fail"), f"Shows: {', '.join(have) or 'none'} (wanted {', '.join(want)}).", []


@step("4.8", "Game menu 13: status Finished, then back to automatic", area="game menu", where="offscreen")
def play_status(ctx):
    menu(ctx, "s\nAlpha\n13\nF\n")
    code, out = menu(ctx, "s\nAlpha\n4\n\n")
    finished = "Finished" in out
    menu(ctx, "s\nAlpha\n13\nA\n")
    code, out2 = menu(ctx, "s\nAlpha\n4\n\n")
    back = "Status: Finished" not in out2
    return ("ok" if finished and back else "partly" if finished else "fail"), \
        f"After F Details says Finished: {'yes' if finished else 'no'}; after A it is automatic again: {'yes' if back else 'no'}.", []


@step("6.3", "Game menu 3 then 9: restore an older version, then undo it", area="restore", where="offscreen")
def restore_and_undo(ctx):
    ensure_versions(ctx, "Alpha", 2)
    put(BOX / "saves" / "Alpha", {"slot1.sav": "alpha before the restore"})
    gsm(ctx, "backup", "Alpha")
    now = save_text()
    menu(ctx, "s\nAlpha\n3\n2\nYES\n\n")
    restored = save_text()
    menu(ctx, "s\nAlpha\n9\ny\n\n")
    undone = save_text()
    ok = restored != now and undone == now
    return ("ok" if ok else "fail"), f"Save before: '{now}'; after restore: '{restored}'; after undo: '{undone}'.", []


@step("7.2", "playtime: a game played through its launch option is counted", area="launch", where="offscreen")
def playtime(ctx):
    played()
    code, out = gsm(ctx, "playtime")
    line = next((l for l in out.splitlines() if "Fake Game" in l), "")
    minutes = "PC 1 min" in line or "PC 2 min" in line
    playing = "Playing" in line
    res = "ok" if minutes and playing else "partly" if minutes else "fail"
    return res, f"After a 65-second game: '{line.strip()}' (minutes counted: {'yes' if minutes else 'no'}; 'Playing': {'yes' if playing else 'no'}).", []


@step("13f.5", "Keep in step: two different saves never in step before are NOT copied (NEEDS YOU)", area="keep in step", where="offscreen")
def instep_needs_you(ctx):
    a, b = (BOX / "saves" / "lichii" / TITLE / "slot0").read_text(), (BOX / "saves" / "recomp" / "save" / "slot0").read_text()
    code, out = gsm(ctx, "instep", "--yes")
    same = (BOX / "saves" / "lichii" / TITLE / "slot0").read_text() == a and (BOX / "saves" / "recomp" / "save" / "slot0").read_text() == b
    asks = "NEEDS YOU" in out
    return ("ok" if same and asks else "fail"), f"NEEDS YOU said: {'yes' if asks else 'no'}; both saves untouched: {'yes' if same else 'NO'}. {tail(out, 2)}", []


@step("13g.14", "PC watcher: a game started through its launch option is left to the launch", area="watcher", where="offscreen")
def watcher_leaves_launch(ctx):
    w = watcher()
    try:
        if not wait_for("PCWATCH  started", 30):
            return "fail", "The copy's watcher did not start.", []
        put(BOX / "saves" / "Fake Game", {"slot.sav": f"played {time.time():.0f}"})
        gsm(ctx, "launch", "Fake Game", "--", str(BOX / "bin" / f"{FAKE}.exe"), "-n", "8", "127.0.0.1", timeout=240)
        seen = wait_for(f"{FAKE} closed: started through the program, nothing to do", 40)
        twice = f"{FAKE}: Fake Game" in plog()
        return ("ok" if seen and not twice else "fail"), \
            f"Watcher log 'started through the program, nothing to do': {'yes' if seen else 'no'}; a second backup by the watcher: {'YES' if twice else 'no'}.", []
    finally:
        w.kill()


@step("13g.2", "PC watcher: a game opened outside the program is backed up when it closes", area="watcher", where="offscreen")
def watcher_backs_up(ctx):
    w = watcher()
    try:
        if not wait_for("PCWATCH  started", 30):
            return "fail", "The copy's watcher did not start.", []
        before = len(backups("Fake Game"))
        game = fake_game(6)
        time.sleep(2)
        put(BOX / "saves" / "Fake Game", {"slot.sav": f"played outside {time.time():.0f}"})
        game.wait(30)
        seen = wait_for(f"{FAKE}: Fake Game", 60)
        after = len(backups("Fake Game"))
        return ("ok" if seen else "fail"), f"Watcher: '{FAKE}: Fake Game ... backed up' in the log: {'yes' if seen else 'no'}; versions {before} -> {after}.", []
    finally:
        w.kill()


@step("13g.15", "Main menu L for a recomp's own entry: a TIP names the Switch entry", area="launch", where="offscreen")
def launch_tip(ctx):
    code, out = gsm(ctx, "launchoption", "Zelda Recomp")
    ok = "TIP" in out and f"Switch - {TITLE}" in out
    return ("ok" if ok else "fail"), (next((l for l in out.splitlines() if "TIP" in l), "No TIP line.")[:200]), []


@step("13g.16", "A Switch game called by its number is found by name (Ocarina)", area="search", where="offscreen")
def find_ocarina(ctx):
    code, out = gsm(ctx, "whereis", "ocarina")
    ok = f"Switch - {TITLE}" in out
    return ("ok" if ok else "fail"), f"whereis ocarina found 'Switch - {TITLE}': {'yes' if ok else 'no'}.", []


@step("16.1", "space: the games that take the most room, free space", area="checks", where="offscreen")
def space(ctx):
    ensure_versions(ctx, "Alpha", 2)
    code, out = gsm(ctx, "space")
    ok = code == 0 and "free" in out and "Alpha" in out and "versions" in out
    return ("ok" if ok else "fail"), tail(out, 3), []


@step("16.2", "testrules: files counted and left out, nothing changes", area="checks", where="offscreen")
def testrules(ctx):
    before = sorted(p.name for p in (BOX / "saves" / "Alpha").rglob("*"))
    code, out = gsm(ctx, "testrules", "Alpha")
    same = sorted(p.name for p in (BOX / "saves" / "Alpha").rglob("*")) == before
    ok = code == 0 and "Counted now" in out and "logs/run.log" in out and same
    return ("ok" if ok else "fail"), f"Counted / left out shown, the log file named as one to leave out, nothing changed: {'yes' if ok else 'no'}.", []


@step("16.3", "playtime <game>: total, per device, last sessions", area="launch", where="offscreen")
def playtime_game(ctx):
    played()
    code, out = gsm(ctx, "playtime", "Fake Game")
    lines = [l.strip() for l in out.splitlines() if l.strip()]
    total = any(l.startswith("Fake Game:") and "(PC " in l for l in lines)
    sessions = [l for l in lines if l[:4].isdigit() and " PC " in l and "min" in l]
    ok = code == 0 and total and sessions
    return ("ok" if ok else "fail"), f"Total with per-device line: {'yes' if total else 'no'}; sessions listed: {len(sessions)}. {tail(out, 2)}", []


@step("16.7", "folders: unused and empty backup folders listed, nothing changed", area="checks", where="offscreen")
def folders(ctx):
    (BOX / "nas" / "Old Removed Game" / "Current").mkdir(parents=True, exist_ok=True)
    code, out = gsm(ctx, "folders")
    ok = code == 0 and "Old Removed Game" in out and "Nothing was changed" in out and (BOX / "nas" / "Old Removed Game").exists()
    return ("ok" if ok else "fail"), f"A folder no game uses is listed and kept: {'yes' if ok else 'no'}.", []


@step("16.8", "log, then log --all --count 10", area="checks", where="offscreen")
def log_command(ctx):
    c1, out1 = gsm(ctx, "log")
    c2, out2 = gsm(ctx, "log", "--all", "--count", "10")
    lines = [l for l in out2.splitlines() if l.strip().startswith(("1", "2", "3"))]
    ok = c1 == 0 and c2 == 0 and len(lines) >= 5
    return ("ok" if ok else "fail"), f"log: exit {c1}; log --all --count 10: {len(lines)} log line(s) shown.", []


@step("16.14", "search: games, title lists and backup folders that hold a word", area="search", where="offscreen")
def search(ctx):
    code, out = gsm(ctx, "search", "alpha")
    ok = code == 0 and "Alpha" in out
    return ("ok" if ok else "fail"), tail(out, 3), []


@step("16.15", "pinned, then idle", area="checks", where="offscreen")
def pinned_idle(ctx):
    c1, out1 = gsm(ctx, "pinned")
    c2, out2 = gsm(ctx, "idle")
    ok = c1 == 0 and c2 == 0 and ("pinned" in out1.lower()) and ("no backup" in out2.lower())
    return ("ok" if ok else "fail"), f"pinned: {tail(out1, 1)} / idle: {tail(out2, 1)}", []


@step("16.17", "space --versions and playtime --days 7", area="checks", where="offscreen")
def space_versions(ctx):
    ensure_versions(ctx, "Alpha", 2)
    c1, out1 = gsm(ctx, "space", "--versions")
    c2, out2 = gsm(ctx, "playtime", "--days", "7")
    ok = c1 == 0 and c2 == 0 and "Alpha" in out1
    return ("ok" if ok else "fail"), f"space --versions: {tail(out1, 1)} / playtime --days 7: {tail(out2, 1)}", []


@step("16.20c", "whereis: this device's save, the NAS copy and who wrote it", area="search", where="offscreen")
def whereis(ctx):
    ensure_versions(ctx, "Alpha", 1)
    code, out = gsm(ctx, "whereis", "Alpha")
    ok = code == 0 and "versions by PC" in out and "Nothing was changed" in out
    return ("ok" if ok else "fail"), tail(out, 3), []


@step("13i.1", "A Switch game called by its number shows its name in brackets (from its ROM file)", area="15.3.0", where="offscreen")
def switch_name(ctx):
    code, out = gsm(ctx, "list")
    line = next((l for l in out.splitlines() if KIRBY in l), "")
    ok = "(Kirby and the Forgotten Land)" in line and f"Switch - {KIRBY}" in line
    return ("ok" if ok else "fail"), (line.strip()[:200] or f"No line with {KIRBY}."), []


@step("13i.3", "quiver: a played port that is not in Games.json is reported, nothing changed", area="15.3.0", where="offscreen")
def quiver_report(ctx):
    before = (PROG / "Games.json").read_text(encoding="utf-8")
    code, out = gsm(ctx, "quiver", "--folder", str(BOX / "quiver"))
    ok = code == 0 and "MISSING" in out and "Delta Port" in out and (PROG / "Games.json").read_text(encoding="utf-8") == before
    return ("ok" if ok else "fail"), f"MISSING Delta Port reported: {'yes' if 'MISSING' in out else 'no'}; Games.json unchanged: " \
        f"{'yes' if (PROG / 'Games.json').read_text(encoding='utf-8') == before else 'NO'}.", []


@step("13i.4", "quiver --fix: y adds the port with its save folder and program", area="15.3.0", where="offscreen")
def quiver_fix(ctx):
    code, out = gsm(ctx, "quiver", "--fix", "--folder", str(BOX / "quiver"), keys="y\n")
    games = {g["Name"]: g for g in json.loads((PROG / "Games.json").read_text(encoding="utf-8"))["Games"]}
    entry = games.get("yRecomp_Delta Port", {})
    ok = entry.get("Process") == "delta" and entry.get("Source", "").endswith("save")
    return ("ok" if ok else "fail"), f"Added: {json.dumps(entry)[:200] if entry else 'nothing'}.", []


@step("13k.6", "gameid: names a PS2 disc code, keeps a name of your own and shows it in the list", area="15.4.0", where="offscreen")
def game_names(ctx):
    _, known = gsm(ctx, "gameid", "SLUS-21361")
    _, saved = gsm(ctx, "gameid", TITLE, "My Ocarina")
    _, out = gsm(ctx, "gameid")
    ok = "Devil May Cry 3" in known and "Saved" in saved and (PROG / "GameIDs.json").is_file() and KIRBY in out
    return ("ok" if ok else "fail"), tail(known + saved, 2), []


# ================================================================ on screen: real console window, real keys, a picture
TEST_SCREEN = os.environ.get("GSM_TEST_SCREEN", "2560x1440")    # the monitor the test windows open on (the user's Gigabyte 1440p)


def two_copies(ctx):
    """Beta: an old save with 10 hours on the NAS, a newer one with 1 hour here."""
    put(BOX / "saves" / "Beta", {"save.dat": json.dumps({"totalPlayTime": 36000})}, time.time() - 9 * 86400); gsm(ctx, "backup", "Beta")
    put(BOX / "saves" / "Beta", {"save.dat": json.dumps({"totalPlayTime": 3600})})


@step("13m.1", "furthest: the further save is found although it is older", area="15.5.0", where="offscreen")
def furthest(ctx):
    two_copies(ctx)
    code, out = gsm(ctx, "furthest")
    line = next((l.strip() for l in out.splitlines() if l.strip().startswith("Beta")), "")
    same = save_text("Beta", "save.dat") == json.dumps({"totalPlayTime": 3600})
    ok = code == 0 and "FURTHER SOMEWHERE ELSE" in out and "10:00 h against 1:00 h" in line and same
    return ("ok" if ok else "fail"), f"{' '.join(line.split()) or tail(out)}; the save here unchanged: {'yes' if same else 'NO'}.", []


@step("13m.2", "Restore: both saves next to each other, then cancel", area="15.5.0", where="offscreen")
def restore_comparison(ctx):
    two_copies(ctx)
    code, out = gsm(ctx, "restore", "Beta", keys="1\n\n\n")
    same = save_text("Beta", "save.dat") == json.dumps({"totalPlayTime": 3600})
    seen = {"how far": "how far:" in out, "two columns": "YOUR SAVE HERE NOW" in out, "further": "<- further" in out, "newer": "<- newer" in out, "cancelled": "Cancelled" in out}
    ok = all(seen.values()) and same
    return ("ok" if ok else "fail"), f"Shown: {', '.join(k for k, v in seen.items() if v) or 'none'}; missing: {', '.join(k for k, v in seen.items() if not v) or 'nothing'}; save unchanged: {'yes' if same else 'NO'}.", []


def ps1_card(*saves):
    """A made-up PS1 memory card. saves: (code, title, bytes)"""
    card = bytearray(131072)
    card[:2], card[127] = b"MC", 0x0e

    for n, (code, title, data) in enumerate(saves, start=1):
        card[n * 128], card[n * 128 + 8:n * 128 + 10] = 0x51, b"\xff\xff"
        card[n * 128 + 10:n * 128 + 10 + len(code)] = code.encode()
        text = b"SC\x11\x01" + title.encode()
        card[n * 8192:n * 8192 + len(text)] = text
        card[n * 8192 + 200:n * 8192 + 200 + len(data)] = data

    return bytes(card)


@step("13n.1", "furthest on a memory card: further in one game, another game's difference is not hidden", area="15.6.0", where="offscreen")
def furthest_card(ctx):
    folder = BOX / "saves" / "Beta"
    save = lambda when, crash, age: (put(folder, {"save.dat": "x"}), (folder / "card.mcd").write_bytes(ps1_card(
        ("BASLUS-006620000000C", f"PE-03/{when}/DAY2", b""), ("BASCUS-9415400219970", "Crash Bandicoot 2", crash))),
        os.utime(folder / "card.mcd", (time.time() - age,) * 2))
    save("02:04:55", b"1", 9 * 86400)
    gsm(ctx, "backup", "Beta")
    save("01:36:01", b"1", 0)
    before = (folder / "card.mcd").read_bytes()
    line = lambda out: " ".join(next((l for l in out.splitlines() if l.strip().startswith("Beta")), "").split())
    one = line(gsm(ctx, "furthest")[1])
    same = (folder / "card.mcd").read_bytes() == before
    save("01:36:01", b"2", 0)
    out = gsm(ctx, "furthest")[1]                            # all games: only today's copies, not the versions other steps left
    two = line(out)
    unsure = "NOT SURE" in out and "further in another copy: Parasite Eve" in two
    ok = "02:04:55" in one and "probably" in one and same and unsure
    return ("ok" if ok else "fail"), f"Crash the same: {one or 'not listed'}. Crash different: {'not sure, ' if unsure else 'WRONG, '}{two or tail(out)}. The card unchanged: {'yes' if same else 'NO'}.", []


@step("13o.1", "Sync all: the summary starts with one line", area="15.7.0", where="offscreen")
def syncall_line(ctx):
    line = lambda out: next((l.split("In short:")[1].strip() for l in out.splitlines() if "In short:" in l), "")
    one, two = line(gsm(ctx, "syncall", "--yes")[1]), line(gsm(ctx, "syncall", "--yes")[1])
    return ("ok" if one and two and "sent" not in two else "fail"), f"First: '{one}' Second: '{two}'", []


@step("13o.3", "The watcher sends a backup that never reached the NAS", area="15.7.0", where="offscreen")
def watcher_sends_waiting(ctx):
    nas, away, text = BOX / "nas", BOX / "nas-away", f"made without the NAS {time.time():.0f}"
    gsm(ctx, "backup", "Alpha")
    put(BOX / "saves" / "Alpha", {"slot1.sav": text})
    nas.rename(away)
    try:
        gsm(ctx, "backup", "Alpha")
    finally:
        away.rename(nas)
    on_nas = lambda: (nas / "Alpha" / "Current" / "slot1.sav").read_text(encoding="utf-8") == text
    before = on_nas()
    look = ("import savemanager as sm, pcwatch; sm.start_program_log('PC', 'pcwatch'); "
            "w = pcwatch.Watcher(sm, running=lambda: (set(), set()), notice=lambda *a: None); w.fetch(); print('LAST ' + ' / '.join(w.history))")
    out = ctx.run_cli([sys.executable, "-B", "-c", look], keys="", timeout=120, cwd=PROG)[1]
    after = on_nas()
    said = next((l for l in out.splitlines() if l.startswith("LAST")), tail(out))
    return ("ok" if not before and after and "sent to the NAS" in said else "fail"), f"New save on the NAS before: {'yes' if before else 'no'}, after: {'yes' if after else 'NO'}. {said}", []


@step("13s.1", "Restore, then n: the save waits here and is not sent", area="15.9.0", where="offscreen")
def restore_stays_here(ctx):
    ensure_versions(ctx, "Alpha", 2)
    put(BOX / "saves" / "Alpha", {"slot1.sav": f"alpha shared {time.time():.0f}"})
    gsm(ctx, "backup", "Alpha")
    shared = save_text()
    code, out = gsm(ctx, "restore", "Alpha", keys="2\nYES\nn\n")
    here = save_text()
    gsm(ctx, "syncall", "--yes")
    on_nas = (BOX / "nas" / "Alpha" / "Current" / "slot1.sav").read_text(encoding="utf-8")
    asked, stays = "other devices" in out, save_text() == here != shared and on_nas == shared
    put(BOX / "saves" / "Alpha", {"slot1.sav": shared}); gsm(ctx, "syncall", "--yes")      # as it was, for the steps after this one
    return ("ok" if asked and stays else "fail"), f"Question asked: {'yes' if asked else 'NO'}. After Sync all: here '{here}', on the NAS '{on_nas}'. {tail(out, 2)}", []


@step("13t.2", "moved: a renamed save folder is found, moved --fix changes Games.json after your choice, then the backup is normal", area="15.9.0", where="offscreen")
def moved_game(ctx):
    old, new = BOX / "saves" / "Beta", BOX / "saves" / "Beta (new place)"
    gsm(ctx, "backup", "Beta")
    book = (PROG / "Games.json").read_text(encoding="utf-8")
    old.rename(new)
    try:
        looked = gsm(ctx, "moved")[1]
        unchanged = (PROG / "Games.json").read_text(encoding="utf-8") == book
        fixed = gsm(ctx, "moved", "--fix", keys="1\n\n\n\n")[1]
        entry = next(g for g in json.loads((PROG / "Games.json").read_text(encoding="utf-8"))["Games"] if g["Name"] == "Beta")
        put(new, {"save.dat": f"beta played at the new place {time.time():.0f}"})
        result = gsm(ctx, "backup", "Beta")[1]
    finally:
        new.rename(old)
        (PROG / "Games.json").write_text(book, encoding="utf-8")
    ok = "Beta (new place)" in looked and unchanged and entry["Source"].endswith("Beta (new place)") and "backed_up=1" in result
    return ("ok" if ok else "fail"), f"Found: {'yes' if 'Beta (new place)' in looked else 'NO'}; looking changed nothing: {'yes' if unchanged else 'NO'}; Games.json now: {entry['Source'][-40:]}; " \
        f"backup: {next((l for l in result.splitlines() if 'SUMMARY' in l), tail(result))}. {'' if ok else tail(fixed, 4)}", []


def zelda_table(hours, hearts):
    """A made-up progress.sav of Ocarina of Time (Switch 2): play time and hearts, laid out as in docs/SAVE_FORMATS.md."""
    import struct
    return b"\4\3\2\1" + bytes(4) + struct.pack("<I", 0x48) + bytes(0x28 - 12) + struct.pack("<8I", 1, 2, 0xE573F564, int(hours * 3600), 0xFBE01DA1, hearts * 4, 7, 0xFFFFFFFF)


@step("13t.3", "Furthest: both devices changed a Zelda save; the further one is used, although it is older", area="15.9.0", where="offscreen")
def furthest_settles(ctx):
    book = (PROG / "Games.json").read_text(encoding="utf-8")
    data = json.loads(book); save = BOX / "saves" / "Zelda Slots"
    data["Settings"]["ConflictPolicy"] = "Furthest"; data["Games"].append({"Name": "Zelda Slots", "Source": fwd(save), "Platform": "PC"})
    (PROG / "Games.json").write_text(json.dumps(data), encoding="utf-8")

    def write(hours, hearts, age):
        (save / "slot_00").mkdir(parents=True, exist_ok=True)
        (save / "slot_00" / "progress.sav").write_bytes(zelda_table(hours, hearts))
        os.utime(save / "slot_00" / "progress.sav", (time.time() - age,) * 2)

    other = ("import sys, json, shutil, savemanager as sm; from pathlib import Path; g = sm.game_dir(Path(sys.argv[1]), 'Zelda Slots'); "
             "shutil.copytree(sys.argv[2], g / 'Current', dirs_exist_ok=True); m = sm.read_meta(g); "
             "m.update(last_device='Deck', last_backup=sm.datetime.now().isoformat(timespec='milliseconds'), digest=sm.folder_digest(sm.list_files(g / 'Current', [], []))); "
             "sm.write_json_atomic(g / 'meta.json', m)")
    try:
        write(15, 5, 9000); gsm(ctx, "backup", "Zelda Slots")
        write(21, 9, 5000); ctx.run_cli([sys.executable, "-B", "-c", other, str(BOX / "nas"), str(save)], keys="", timeout=120, cwd=PROG)      # what the Deck sent
        write(18, 7, 60); mine = (save / "slot_00" / "progress.sav").read_bytes()
        out = gsm(ctx, "syncall", "--yes")[1]
        now = (save / "slot_00" / "progress.sav").read_bytes()
        kept = any(p.read_bytes() == mine for root in ("nas", "local") for p in (BOX / root).rglob("progress.sav") if "Versions" in p.parts)
    finally:
        (PROG / "Games.json").write_text(book, encoding="utf-8")
    line = next((" ".join(l.split()) for l in out.splitlines() if "is further and is used" in l or "Not certain which save is further" in l), tail(out))
    ok = now == zelda_table(21, 9) and kept and "is further and is used" in line
    return ("ok" if ok else "fail"), f"{line[-230:]} The save that was here is in Versions: {'yes' if kept else 'NO'}.", []


@step("13t.4", "Health check: a local backup that is only older than the NAS is not called waiting; one that waits is", area="15.9.0", where="offscreen")
def health_waits(ctx):
    nas, away = BOX / "nas", BOX / "nas-away"
    named = lambda out: next((" ".join((l + " " + n).split()) for l, n in zip(out.splitlines(), out.splitlines()[1:] + [""]) if "not on the NAS yet" in l), "")
    put(BOX / "saves" / "Alpha", {"slot1.sav": f"alpha local {time.time():.0f}"})
    nas.rename(away)
    try:
        gsm(ctx, "backup", "Alpha")                                  # only in the local folder
    finally:
        away.rename(nas)
    waits = named(gsm(ctx, "health")[1])
    put(BOX / "saves" / "Alpha", {"slot1.sav": f"alpha newest {time.time():.0f}"})
    gsm(ctx, "backup", "Alpha")                                      # straight to the NAS: the local folder keeps the older one
    after = named(gsm(ctx, "health")[1])
    ok = "Alpha" in waits and "Alpha" not in after
    return ("ok" if ok else "fail"), f"Backup made without the NAS: {waits or 'not named'}. After a newer backup on the NAS: {after or 'nothing waits'}.", []


# ---------------------------------------------------------------- on screen
def monitors():
    """[(left, top, width, height, primary)] of every monitor, in real pixels."""
    import ctypes
    from ctypes import wintypes

    class Info(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]

    user, found = ctypes.WinDLL("user32"), []

    def each(handle, dc, rect, data):
        info = Info(); info.cbSize = ctypes.sizeof(Info)
        user.GetMonitorInfoW(handle, ctypes.byref(info))
        r = info.rcWork
        found.append((r.left, r.top, r.right - r.left, r.bottom - r.top, bool(info.dwFlags & 1)))
        return True

    proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)(each)
    user.EnumDisplayMonitors(None, None, proc, 0)
    return found


def test_screen():
    """The monitor of TEST_SCREEN ("2560x1440"), else the biggest one that is not the main screen, else the main screen."""
    every = monitors()
    want = TEST_SCREEN.lower().split("x")
    for m in every:                       # the work area is a little lower than the screen (taskbar): match the width, height near
        if len(want) == 2 and str(m[2]) == want[0] and abs(m[3] - int(want[1])) <= 120:
            return m
    others = sorted((m for m in every if not m[4]), key=lambda m: m[2] * m[3], reverse=True)
    return others[0] if others else next((m for m in every if m[4]), (0, 0, 1300, 860, True))


def place(hwnd, width=1300, height=860):
    """On the test screen (the Gigabyte 1440p), big enough for the whole menu, in front."""
    import ctypes
    from ctypes import wintypes
    user = ctypes.WinDLL("user32")
    left, top, w, h, _ = test_screen()
    user.MoveWindow.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.BOOL]
    user.MoveWindow(hwnd, left + 40, top + 40, min(width, w - 80), min(height, h - 80), True)
    user.SetForegroundWindow.argtypes = [wintypes.HWND]
    user.SetForegroundWindow(hwnd)


def close(hwnd):
    """Closes the test window and the program in it (never left waiting at a prompt)."""
    import ctypes
    from ctypes import wintypes
    user = ctypes.WinDLL("user32")
    user.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user.PostMessageW(hwnd, 0x0010, 0, 0)                   # WM_CLOSE


def console_run(ctx, keys, name, settle=2500, command=""):
    import win_input
    hwnd = ctx.console(f'"{sys.executable}" -B "{PROG / "savemanager.py"}"{command}', "GSM AutoTester", cwd=PROG)
    try:
        place(hwnd)
        ctx.wait(3000)
        for k in keys:
            win_input.type_text(k); ctx.wait(800)
        ctx.wait(settle)
        return ctx.console_picture(hwnd, name)
    finally:
        close(hwnd)
        ctx.wait(1000)


@step("13c.6", "Desktop main menu: NEEDS YOU line, letters grouped (picture for you)", area="menus", where="onscreen")
def main_menu_picture(ctx):
    gsm(ctx, "instep", "--yes")                             # the made-up Zelda pair waits for a choice: the menu shows NEEDS YOU
    pic = console_run(ctx, [], "13c.6_main_menu")
    return "needs you", "Look at the picture: the NEEDS YOU line (the sandbox has one waiting choice) and the letter groups.", [pic]


@step("13c.7", "T More tools: the items under their headings (picture for you)", area="menus", where="onscreen")
def tools_picture(ctx):
    pic = console_run(ctx, ["t\n"], "13c.7_more_tools")
    return "needs you", "Look at the picture: the ten most used, then a letter for each heading: Every day, Restore and history, RomM, Checks and space, Setup.", [pic]


@step("13h.3", "Typing part of a name in a game list jumps to it (picture for you)", area="menus", where="onscreen")
def jump_picture(ctx):
    pic = console_run(ctx, ["a\n", "fak\n"], "13h.3_jump")
    return "needs you", "Look at the picture: the list should be at Fake Game.", [pic]


@step("13k.1", "Gaming mode: FULL MENU as lines to choose (picture for you)", area="gaming mode", where="onscreen")
def full_menu_picture(ctx):
    pic = console_run(ctx, ["w", "w", "a", "w", "w", "a"], "13k.1_full_menu", command=" bigmenu")
    return "needs you", "Look at the picture: the normal menu as lines (Sync all, Backup all now, Restore ...), nothing cut off.", [pic]


@step("13k.2", "Gaming mode: the on-screen keyboard (picture for you)", area="gaming mode", where="onscreen")
def keyboard_picture(ctx):
    gsm(ctx, "instep", "--yes")                             # a choice waits, so the line "Choose" is always there: Search is the fifth
    pic = console_run(ctx, ["w", "w", "a", "w", "w", "a", "s", "s", "s", "s", "a", "fake"], "13k.2_keyboard", command=" bigmenu")
    return "needs you", "Look at the picture: the letters in rows, [ ] around one of them, and 'fake' typed behind the >.", [pic]


# ================================================================ 16.11: the panel's own window, on a NAS that is as slow as a real one
SLOW_NAS = r'''"""Every question to the made-up NAS takes as long as one to the real one (measured 2027-01-02: 0.07 s). On this disk a slow page would never be noticed."""
import builtins, io, os, time
NAS, WAIT = os.environ.get("GSM_TEST_NAS", "").replace("/", os.sep).lower(), float(os.environ.get("GSM_TEST_WAIT", "0.07"))


def slow(real):
    def asked(path=".", *more, **named):
        if NAS and isinstance(path, (str, os.PathLike)) and str(path).replace("/", os.sep).lower().startswith(NAS):
            time.sleep(WAIT)
        return real(path, *more, **named)
    return asked


os.scandir, os.listdir, builtins.open, io.open = slow(os.scandir), slow(os.listdir), slow(builtins.open), slow(io.open)
'''
CARD_GAMES = 13                     # as many as the user's card held when its page did not open


def two_devices():
    """A folder card of PCSX2 with 13 games, kept in step with a second card, on the PC and on a made-up Deck; then both play Hero. Returns the PC's save and the Deck's."""
    deck, when = BOX / "deckprogram", time.time() - 5 * 86400
    shutil.copytree(PROG, deck, ignore=shutil.ignore_patterns("State", "Logs", "Backups"), dirs_exist_ok=True)
    fill = lambda card, n, text: put(card / f"BASLUS-{20000 + n}GAME", {"data0": text, **{f"part{i}": f"{n}-{i}" * 200 for i in range(6)}, "_pcsx2_index": "{$ROOT: {timeCreated: 1,timeModified: 1700000000}}"}, when)

    for prog, who, cards in ((PROG, "PC", BOX / "saves" / "cardsPC"), (deck, "Deck", BOX / "saves" / "cardsDeck")):
        for card in ("One.ps2", "Two.ps2"):
            for n in range(CARD_GAMES):
                fill(cards / card, n, f"game {n}")

        text = json.loads((PROG / "Games.json").read_text(encoding="utf-8")) if who == "PC" else json.loads((deck / "Games.json").read_text(encoding="utf-8"))
        text["Settings"]["DeviceNames"]["Windows"] = who
        text["Settings"]["FallbackRoots"] = {"Windows": fwd(BOX / f"local{who}")}
        (BOX / f"local{who}").mkdir(exist_ok=True)
        text["Settings"]["StepGroups"] = [{"Name": "PS2", "PerFolder": True, "Exclude": ["_pcsx2_*"], "Copies": [{"Name": c, "Path": fwd(cards / c), "Process": ["madeupcsx2"]} for c in ("One.ps2", "Two.ps2")]}]
        text["Games"] = [{"Name": "zEmu_PS2 - PCSX2", "Source": fwd(cards), "Process": "madeupcsx2", "Platform": "Emulators"}, {"Name": "Alpha", "Source": fwd(BOX / "saves" / f"Alpha{who}"), "Platform": "PC"}]
        put(BOX / "saves" / f"Alpha{who}", {"slot1.sav": "alpha"}, when)
        (prog / "Games.json").write_text(json.dumps(text, indent=4), encoding="utf-8")

    prove()
    return deck, lambda who, text: [put(BOX / "saves" / f"cards{who}" / card / "BASLUS-20003GAME", {"data0": text}) for card in ("One.ps2", "Two.ps2")]


def play_panel(ctx, route, name):
    """Plays a route in the panel of the sandbox, with the slow NAS. On screen: with the real mouse, in the corner of the test screen."""
    slow = BOX / "slow"
    put(slow, {"sitecustomize.py": SLOW_NAS})
    put(BOX / "temp", {f"{name}.json": json.dumps(route)})
    answer = BOX / "temp" / f"{name}-answer.json"
    answer.unlink(missing_ok=True)
    left, top, wide, high = free_screen() if ctx.onscreen else (0, 0, 0, 0)
    shutil.rmtree(BOX / "pictures", ignore_errors=True)
    (BOX / "temp" / f"{name}.json").write_text(json.dumps([*route, ["picture", str(ctx.pictures / f"panel_{name}.png")]]), encoding="utf-8")
    env = dict(os.environ, PYTHONPATH=str(slow), GSM_TEST_NAS=str(BOX / "nas"))
    done = subprocess.run([sys.executable, "-B", str(HERE / "panel_hands.py"), str(PROG), str(BOX / "temp" / f"{name}.json"), str(answer), *(["--real", *map(str, (left, top, wide, high))] if ctx.onscreen else [])],
                          cwd=PROG, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=400)
    got = json.loads(answer.read_text(encoding="utf-8")) if answer.is_file() else {"ok": False, "why": tail(done.stderr), "did": []}
    return dict(got, did=[one for one in got["did"] if not one["what"].startswith("picture")])      # the last one is the last of the route: the steps read its time


def free_screen():
    """The display that nobody is watching something on (display.py, from SesshKeeper's tester); GSM_TEST_SCREEN decides it by hand. Without the taskbar."""
    if os.environ.get("GSM_TEST_SCREEN"):
        return test_screen()[:4]

    import display
    found = display.choose()
    return (*found["at"], found["size"][0], found["size"][1] - 60)


def log_since(mark):
    """What the program itself wrote down since then: (its lines about the panel and the choice, its errors). The step says what should be there, the log says what was done."""
    lines = plog()[mark:].splitlines()
    return [" ".join(line.split()[2:]) for line in lines if " PANEL " in line or " CHOOSE " in line], [line for line in lines if " ERROR " in line or "Traceback" in line]


def shown(ctx, name):
    return [one.name for one in sorted(ctx.pictures.glob(f"panel_{name}.*"))] if ctx.onscreen else []      # .bmp without Pillow


def other_program(ctx, prog, *words):
    return ctx.run_cli([sys.executable, "-B", str(prog / "savemanager.py"), *words], timeout=180, cwd=prog)


@step("13zzd.1", "Panel: the choice between two PS2 saves opens, on a slow NAS", area="panel")
def panel_choice_opens(ctx):
    deck, play = two_devices()
    gsm(ctx, "syncall", "--yes"); other_program(ctx, deck, "syncall", "--yes"); gsm(ctx, "syncall", "--yes")
    play("Deck", "played on the Deck"); other_program(ctx, deck, "syncall", "--yes")
    play("PC", "played on the PC"); gsm(ctx, "syncall", "--yes")
    got = play_panel(ctx, [["wait", "two different saves", 30], ["press", "two different saves"], ["wait", "Use the save of", 60]], "choice")
    took = got["did"][-1]["seconds"] if got["ok"] else 0
    ok = got["ok"] and took <= 20 and sum("Use the save of" in w for w in got["did"][-1]["page"]) == 2
    return ("ok" if ok else "fail"), f"The page with both buttons was there after {took} s (at most 20)." if got["ok"] else got["why"], shown(ctx, "choice")


@step("13zzd.2", "Panel: the Deck's PS2 save is chosen, and it is there", area="panel")
def panel_choice_made(ctx):
    here = lambda: [(BOX / "saves" / "cardsPC" / card / "BASLUS-20003GAME" / "data0").read_text(encoding="utf-8") for card in ("One.ps2", "Two.ps2")]
    was, mark = here(), len(plog())
    got = play_panel(ctx, [["wait", "two different saves", 30], ["press", "two different saves"], ["wait", "Use the save of the Deck", 60], ["press", "Use the save of the Deck"],
                           ["wait", ["is on this device now", "Nothing was changed"], 120], ["back"], ["wait", "Needs", 20], ["gone", "PCSX2: two different saves", 30]], "chosen")
    did, errors = log_since(mark)
    ok = got["ok"] and was == ["played on the PC"] * 2 and here() == ["played on the Deck"] * 2 and any("theirs: fetched" in line for line in did) and not errors
    return ("ok" if ok else "fail"), f"The cards held {was}, now {here()}. {got['why'] or 'The line is gone from the panel.'} The log: {' | '.join(did + errors)[:400]}", shown(ctx, "chosen")


@step("13zzd.3", "Panel: Sync all sends a new save, on a slow NAS", area="panel")
def panel_sync_all(ctx):
    if not (BOX / "deckprogram").is_dir():
        two_devices()

    gsm(ctx, "syncall", "--yes")
    text, mark = f"new {time.time():.0f}", len(plog())
    put(BOX / "saves" / "AlphaPC", {"slot1.sav": text})
    got = play_panel(ctx, [["wait", "Sync all", 30], ["press", "Sync all"], ["wait", ["1 sent", "up to date", "waiting for your choice"], 180]], "sync")
    there = any(p.read_text(encoding="utf-8") == text for p in (BOX / "nas").rglob("Current/slot1.sav"))
    took = got["did"][-1]["seconds"] if got["ok"] else 0
    errors = log_since(mark)[1]
    return ("ok" if got["ok"] and there and took <= 60 and not errors else "fail"), f"Done after {took} s (at most 60); the save is on the NAS: {'yes' if there else 'NO'}. {got['why']}{' | '.join(errors)[:300]}", shown(ctx, "sync")


@step("13zze.1", "Panel: two saves of a game with 600 files, on a slow NAS", area="panel")
def panel_large_save(ctx):
    """16.12: most of them say nothing about how far it is, and the list next to the backup says so."""
    deck = BOX / "deckprogram" if (BOX / "deckprogram").is_dir() else two_devices()[0]

    def play(who, text, when):
        put(BOX / "saves" / f"Alpha{who}", {**{f"album{i % 6}/{i:03}.jpg": f"picture {i} " * 40 for i in range(600)}, "slot1.sav": text}, when)

    now = time.time() - 9000
    play("PC", "one", now); gsm(ctx, "syncall", "--yes")
    noted = next((BOX / "nas").rglob("Alpha/save-files.json"))
    noted.unlink(); [note.unlink() for note in (PROG / "State").rglob("*files-noted.json")]; gsm(ctx, "syncall", "--yes")      # as a backup from before 16.12
    late = noted.is_file()
    play("Deck", "one", now); other_program(ctx, deck, "syncall", "--yes")
    play("Deck", "two, on the Deck", now + 3000); other_program(ctx, deck, "backup", "Alpha"); other_program(ctx, deck, "syncall", "--yes"); play("PC", "two, here", now + 6000); gsm(ctx, "syncall", "--yes")
    got = play_panel(ctx, [["wait", "Alpha: two different saves", 30], ["press", "Alpha: two different saves"], ["wait", "Use the save of", 60]], "large")
    took = got["did"][-1]["seconds"] if got["ok"] else 0
    return ("ok" if got["ok"] and took <= 10 and late else "fail"), f"The page with both buttons was there after {took} s (at most 10). Sync all made the missing list: {'yes' if late else 'NO'}." if got["ok"] else got["why"], shown(ctx, "large")
