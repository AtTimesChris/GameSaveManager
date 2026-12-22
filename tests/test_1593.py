"""15.9.0 checks: find and fix moved games (moved.py, TODO 310). What and why (made-up games, launchers, NAS and Steam file only):
The user moves game folders between drives and launchers. Then the save folder in Games.json, a copy in keep in step or the program behind a
Steam shortcut is gone, and nothing says that the save is not backed up any more.
1-8   Looking: a folder that was used here and is gone is listed with its new place and what fits; a game that was never played here is not, an
      uninstalled one is named without an offer; other files, another game's folder and a whole AppData / launcher folder are never offered.
      Looking changes nothing.
9-17  --fix: Enter leaves everything as it is; an answer changes Games.json and StepGroups in one edit with one copy, and shows how the rest
      moved; the first backup afterwards is an ordinary one (no conflict, not empty, the old save in Versions); an older save asks twice.
18-22 Keep in step may not bring back an old save through a copy that returns: it asks. A copy that was played on simply goes to the others.
23-27 A whole emulator (Switch, a folder per game, a file per card), several folders of one game, a single file.
28-33 The Deck's own keys, a drive that is not connected, Steam shortcuts (listed, never changed), the limits (also with 1500 games that are
      gone), the hooks of docs/PATCH_moved.md.
34-44 What a second reader broke, each with its own made-up games: "Sync all" made the old folder again and the moved game was not seen any more;
      the folder of another game offered (Japanese names, the same Include, a second emulator, a link, a general folder name); more claimed than
      there was ("9 of 9 files" for one file, empty files, an old copy with one new settings file); a crash on a NAS that stops answering, on a
      strange port and on the key next to 1; games that were not found at all (a dot in the folder name, a save file without an ending)."""
import argparse, contextlib, io, json, os, re, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work).resolve(); d = w / "PC"; shutil.copytree(progdir, d); res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:600]}".encode("ascii", "backslashreplace").decode())
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep
home = w / "home"; (home / "Roaming").mkdir(parents=True); (home / "Local").mkdir()
os.environ.update(APPDATA=str(home / "Roaming"), LOCALAPPDATA=str(home / "Local"), USERPROFILE=str(home), HOME=str(home))

# ---- the patch, on this copy only
patch, misfits, blocks = Path(__file__).resolve().parent.parent / "docs" / "PATCH_moved.md", [], []
if patch.is_file():
    blocks = re.findall(r"^## (.+?)\n\nFile: `(.+?)`.*?\n\nOld:\n```python\n(.*?)\n```\nNew:\n```python\n(.*?)\n```", patch.read_text(encoding="utf-8"), re.S | re.M)
    for title, name, old, new in blocks:
        text = (d / name).read_text(encoding="utf-8")
        if new in text or all(line in text for line in new.split("\n") if line.strip() and line not in old.split("\n")): continue      # also when another line came in between later
        if text.count(old) != 1: misfits.append(title); continue
        (d / name).write_text(text.replace(old, new), encoding="utf-8")
    report("0 every block of the patch fits (or is in already)", len(blocks) == 6 and not misfits, (len(blocks), misfits))

fwd = lambda p: str(p).replace("\\", "/")
nas, local, disk = w / "nas", w / "local", w / "disk"; nas.mkdir(); local.mkdir(); disk.mkdir()
apps, quiver_dir = disk / "Games" / "Recomp2" / "Apps", disk / "Quiver Launcher"; ports = quiver_dir / "Ports"
(quiver_dir / "Saves").mkdir(parents=True); ports.mkdir()
DAY, NOW = 86400, time.time()
def put(folder, files, age=10):                             # made-up save files, so many days old
    for name, text in files.items():
        p = Path(folder) / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text); os.utime(p, (NOW - age * DAY, NOW - age * DAY))
rd = lambda p: {q.relative_to(p).as_posix(): q.read_text() for q in Path(p).rglob("*") if q.is_file()} if Path(p).exists() else {}
FIVE = {f"slot{n}.sav": f"save {n}" for n in range(1, 5)} | {"settings/keys.bin": "keys"}
A, B = "0100000000000A00", "0100000000000B00"
eden = disk / "Emulators" / "eden-0.0.3" / "user" / "nand" / "user" / "save" / "0000000000000000" / "0123456789ABCDEF0123456789ABCDEF"
emu = disk / "Emulators" / "N64"
games = [{"Name": "yRecomp_Banjo", "Source": str(apps / "Banjo" / "saves"), "Process": "Banjo"},
         {"Name": "yRecomp_Kirby", "Source": fwd(apps / "Kirby" / "saves")},                                      # written with /
         {"Name": "yRecomp_Zelda", "Source": str(apps / "Zelda" / "saves")},
         {"Name": "Never Played", "Source": str(apps / "Never" / "saves")},
         {"Name": "Only on the Deck", "Source": str(apps / "DeckOnly" / "saves")},
         {"Name": "Known by the NAS", "Source": str(apps / "Nassau" / "saves")},
         {"Name": "Uninstalled", "Source": str(apps / "Uninstalled" / "saves")},
         {"Name": "Golf", "Source": str(disk / "Old" / "Pack" / "Clubs" / "saves")},
         {"Name": "Tennis", "Source": str(disk / "New" / "Clubs" / "saves")},
         {"Name": "Stale", "Source": str(disk / "Old" / "Stale" / "data")},
         {"Name": "Other Files", "Source": str(disk / "Old" / "Novel" / "data")},
         {"Name": "Two Folders", "Locations": [{"Type": "Save Folder", "Source": str(disk / "Old" / "TwoSaves")}, {"Type": "Save State Folder", "Source": str(disk / "Old" / "TwoStates")}]},
         {"Name": "zEmu_Switch - Eden", "SwitchSource": str(eden)},
         {"Name": "Phones", "PerGameSource": str(disk / "Emulators" / "Phones" / "titles"), "PerGameLabel": "Phone"},
         {"Name": "Cards", "PerFileSource": str(disk / "Emulators" / "Duck" / "memcards"), "PerFileGlob": "*.mcd", "PerFileLabel": "Duck"},
         {"Name": "Fetched", "Source": str(apps / "Fetched" / "saves")},
         {"Name": "Fetched and gone", "Source": str(apps / "FetchedGone" / "saves")},
         {"Name": "Still Here", "Source": str(disk / "Still" / "saves")}]
group = lambda name, *copies, **more: dict({"Name": name, "Copies": [{"Name": n, "Path": str(p), "Process": []} for n, p in copies]}, **more)
steps = [group("Banjo", ("Recomp", apps / "Banjo" / "saves"), ("Emulator", emu / "banjo")),
         group("Three", ("Recomp", apps / "Three" / "saves"), ("One", emu / "three1"), ("Two", emu / "three2")),
         group("Card", ("Recomp", apps / "Cardgame" / "file1.srm"), ("Emulator", emu / "card.srm")),
         group("Not Installed", ("Recomp", apps / "NotThere" / "saves"), ("Emulator", emu / "nothing"))]
settings = {"DeviceNames": {"Windows": "PC", "SteamDeck": "Deck"}, "SharedConfig": False, "QuiverFolder": str(quiver_dir), "BackupRoots": {"Windows": fwd(nas), "SteamDeck": fwd(nas)},
            "FallbackRoots": {"Windows": fwd(local)}, "StepGroups": steps, "SwitchUnify": False}
book = d / "Games.json"; book.write_text(json.dumps({"Settings": settings, "Games": games}, indent=4))
(d / "SwitchTitles.json").write_text(json.dumps({A: {"Name": "Alpha"}, B: {"Name": "Bravo"}}))
sm = load(d, "t1593"); quiet(sm); sys.path.insert(0, str(d))
sm.make_windows_shortcut = lambda *a: None                   # a second of PowerShell for every game
for m in ("moved", "instep", "quiver", "steamsetup", "healthcheck"): sys.modules.pop(m, None)
import moved, instep, steamsetup, healthcheck
assert moved.__file__.startswith(str(d)) and str(sm.SCRIPT_DIR).startswith(str(w))
vdf = w / "steam" / "userdata" / "12345" / "config" / "shortcuts.vdf"; vdf.parent.mkdir(parents=True)
steamsetup.shortcut_files = lambda sm, platform: [str(vdf)] if vdf.is_file() else []          # never the real Steam
P = "Windows"
def hush(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out): r = f(*a, **k)
    return r, out.getvalue()
def back_up(platform=P, device="PC"):
    conf = hush(sm.load_config)[0]; conf = sm.expand_games(conf, platform)
    return {g["Name"]: hush(sm.post_game_backup, g, conf["Settings"], platform, device)[0] for g in conf["Games"]}
def run(answers=None, platform=P, **more):
    """moved; with answers = moved --fix. answers: {part of the title or question: what to type}, everything else gets Enter."""
    asked = []
    def ask(prompt):
        shown = out.getvalue().split("\x00")[-1]; out.write("\x00"); title = (re.findall(r"^   (\S.*)", shown, re.M) or [""])[-1]; asked.append((shown, prompt))
        return next((a for part, a in (answers or {}).items() if part in (prompt if part.startswith("OLDER") else title)), "")
    out, real = io.StringIO(), sm.ask; sm.ask = ask
    try:
        with contextlib.redirect_stdout(out): code = moved.run(sm, sm.expand_games(sm.load_config(), platform), platform, argparse.Namespace(fix=answers is not None))
    finally: sm.ask = real
    return code, out.getvalue().replace("\x00", ""), asked
source = lambda name, key="Source": next(g for g in json.loads(book.read_text(encoding="utf-8"))["Games"] if g["Name"] == name).get(key)
copy_of = lambda name, copy: next(c["Path"] for g in json.loads(book.read_text(encoding="utf-8"))["Settings"]["StepGroups"] if g["Name"] == name for c in g["Copies"] if c["Name"] == copy)
def block(text, title):                                     # the lines about one game
    lines = text.split("\n"); at = next((n for n, l in enumerate(lines) if l.strip().startswith(title)), None)
    return "" if at is None else "\n".join(lines[at:next((n for n in range(at + 1, len(lines)) if not lines[n].strip() or re.match(r"\s{0,4}\S", lines[n]) and not re.match(r"\s*\d  ", lines[n])), len(lines))])

# ---------------------------------------------------------------- played at the old places, backed up, kept in step
for name in ("Banjo", "Kirby", "Zelda", "Nassau", "Uninstalled"): put(apps / name / "saves", {k: f"{name} {v}" for k, v in FIVE.items()}); put(apps / name, {f"{name}.exe": "program"})
put(emu / "banjo", {k: f"Banjo {v}" for k, v in FIVE.items()})
for p in (apps / "Three" / "saves", emu / "three1", emu / "three2"): put(p, {"a.sav": "three, first", "b.sav": "three, second"})
for p in (apps / "Cardgame" / "file1.srm", emu / "card.srm"): put(p.parent, {p.name: "card " * 100})
put(emu / "nothing", {"x.sav": "only in the emulator"})
put(disk / "Old" / "Pack" / "Clubs" / "saves", {"score.dat": "golf"}); put(disk / "New" / "Clubs" / "saves", {"score.dat": "tennis"})
put(disk / "Old" / "Stale" / "data", {"s1.dat": "newer progress"}, 5); put(disk / "Old" / "Novel" / "data", {"story.sav": "x", "chapter.sav": "y"}); put(disk / "Still" / "saves", FIVE)
put(disk / "Old" / "TwoSaves", {"main.dat": "saves"}); put(disk / "Old" / "TwoStates", {"state.st0": "states"})
put(eden / A, {"main": "alpha", "user/x.dat": "1"}); put(eden / B, {"file.bin": "bravo"})
put(disk / "Emulators" / "Phones" / "titles", {"aaa/save.bin": "1", "bbb/save.bin": "2"}); put(disk / "Emulators" / "Duck" / "memcards", {"Parasite_1.mcd": "card 1", "Suikoden_1.mcd": "card 2"})
back_up(); conf = sm.load_config(); hush(instep.step_all, sm, conf["Settings"], P, "test")
state = json.loads(instep.state_file(sm, "PC").read_text()); assert state["groups"]["Three"]["digest"] and state["groups"]["Card"]["digest"], state
for entry in state["groups"].values(): entry["when"] = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(NOW - 4 * DAY))           # that was four days ago
instep.save_state(sm, "PC", state)
bases = json.loads(sm.state_file("PC").read_text()); bases.pop("Known by the NAS"); sm.state_file("PC").write_text(json.dumps(bases))      # a new installation: only the backups know it
shutil.rmtree(sm.game_dir(local, "Known by the NAS"))
deck_only = sm.game_dir(nas, "Only on the Deck"); put(deck_only / "Current", FIVE); (deck_only / "meta.json").write_text(json.dumps({"game": "Only on the Deck", "last_device": "Deck", "digest": "x", "last_backup": "2026-01-01T10:00:00"}))
for name in ("Fetched", "Fetched and gone"):                # fetched from the Deck and not backed up here since: only a line in State
    shutil.copytree(deck_only, sm.game_dir(nas, name)); sm.set_base("PC", name, "x")

# ---------------------------------------------------------------- the launcher moves
move = lambda a, b: (Path(b).parent.mkdir(parents=True, exist_ok=True), shutil.move(str(a), str(b)))
move(apps / "Banjo", ports / "N64" / "Banjo"); move(apps / "Kirby", ports / "N64" / "Kirby"); move(apps / "Zelda", ports / "GC" / "Zelda"); move(apps / "Nassau", ports / "N64" / "Nassau")
put(ports / "N64" / "Fetched" / "saves", FIVE); move(apps / "Three", ports / "N64" / "Three"); move(apps / "Cardgame", ports / "N64" / "Cardgame"); shutil.rmtree(apps / "Uninstalled")
put(ports / "N64" / "Banjo" / "saves", {"slot5.sav": "Banjo played on"}, 1)
shutil.rmtree(disk / "Old" / "Pack"); move(disk / "Old" / "Stale", disk / "New" / "Stale"); put(disk / "New" / "Stale" / "data", {"s1.dat": "old progress"}, 30)
shutil.rmtree(disk / "Old" / "Novel"); put(disk / "New" / "Novel" / "data", {"readme.html": "another thing", "engine.pak": "z"})
move(disk / "Old" / "TwoStates", disk / "New" / "Two" / "TwoStates"); move(disk / "Emulators" / "eden-0.0.3", disk / "Emulators" / "eden-0.0.4")
move(disk / "Emulators" / "Phones", disk / "New" / "Phones"); move(disk / "Emulators" / "Duck", disk / "New" / "Duck")
back_up(); before = book.read_text(encoding="utf-8"); states = {p.name: p.read_bytes() for p in (d / "State").iterdir() if p.suffix == ".json"}; saves = rd(disk)
report("1 the fault itself: after the move the game is not backed up, and its backup stays as it was", rd(sm.game_dir(nas, "yRecomp_Banjo") / "Current").get("slot5.sav") is None)
code, text, asked = run(); one = block(text, "yRecomp_Banjo")
report("2 the old place, the new one and what fits are shown", code == 0 and str(apps / "Banjo" / "saves") in one and str(ports / "N64" / "Banjo" / "saves") in one and "5 of 5 files" in one and time.strftime("%d/%m/%y", time.localtime(NOW - DAY)) in one, text)
report("2b one line for whoever uses the same folder: the game and its copy in keep in step", "also: Keep in step: Banjo (Recomp)" in one and text.count(str(apps / "Banjo" / "saves")) == 1, one)
assert "Only on the Deck" in json.loads(sm.state_file("PC").read_text())       # "Backup all" gave it a line in State, though it was never here
report("3 a game never played here is not listed, one the other device plays neither; they are only counted", all(x not in text for x in ("Never Played", "Only on the Deck", "Fetched and gone", "Not Installed")) and "4 other path(s) do not exist" in text, text)
report("4 no record in State, but a backup of this device on the NAS: it was here", str(ports / "N64" / "Nassau" / "saves") in block(text, "Known by the NAS"), text)
report("4b only a line in State (a save fetched from the Deck, or a shared copy that was only looked at): offered when there is a place that fits, else counted",
       str(ports / "N64" / "Fetched" / "saves") in block(text, "Fetched") and "Fetched and gone" not in text, text)
report("4c paths are shown as they are written on the disk", all(str(p) in text for p in (disk / "New" / "Duck" / "memcards", disk / "New" / "Stale" / "data")), text)
report("5 an uninstalled game is named, without an offer", "Uninstalled" in text.split("no new place was found")[-1] and "Uninstalled" not in text.split("no new place was found")[0], text)
report("6 the folder of another game is not offered, and it says whose it is", 'it is the folder of "Tennis"' in text and str(disk / "New" / "Clubs" / "saves") not in text.split("no new place was found")[0], text)
report("7 the same folder name with other files in it is not offered", "its files do not look like the last backup" in text and str(disk / "New" / "Novel" / "data") not in text.split("no new place was found")[0], text)
report("8 looking changes nothing: no Games.json, no State, no save, no question", book.read_text(encoding="utf-8") == before and {p.name: p.read_bytes() for p in (d / "State").iterdir() if p.suffix == ".json"} == states and rd(disk) == saves and not asked and "moved --fix" in text)
search = moved.Search(sm, sm.read_games_json()[0], sm.load_config()["Settings"], P); job = {"path": apps / "x", "places": [{"kind": "save", "name": "Whole", "label": "", "path": apps / "x", "entry": {}, "holder": {}}]}
report("8b never a whole AppData, home, launcher or drive folder, nor our own backups", all(search.refuse(job, p) for p in (home, home / "Roaming", home / "Local", quiver_dir, ports, ports / "N64", disk, Path(disk.anchor), local, sm.game_dir(nas, "Golf") / "Current", d)) and not search.refuse(job, ports / "N64" / "Banjo2"))

# ---------------------------------------------------------------- --fix
code, text, asked = run({})
report("9 Enter leaves everything as it is", len(asked) >= 8 and book.read_text(encoding="utf-8") == before and "Left as it is" in text and code == 0, text)
question = next((s, p) for s, p in asked if "yRecomp_Banjo" in s); read = sm.read_question(question[1], question[0].replace("  Left as it is.", ""))
report("10 the controller menu makes lines of it: the place with what fits, and Enter leaves", read["options"][0][0] == "1" and "5 of 5 files" in read["options"][0][1] and read["options"][-1] == ("", "leave it as it is") and read["back"] == "" and not read["typing"], read)
copies = lambda: len(list((d / "Backups" / "Games.json").glob("*"))); had = copies()
code, text, asked = run({"yRecomp_Banjo": "1", "yRecomp_Kirby": "1", "yRecomp_Zelda": "1"})
report("11 one answer changes the game and its copy in keep in step", source("yRecomp_Banjo") == copy_of("Banjo", "Recomp") == str(ports / "N64" / "Banjo" / "saves"), (source("yRecomp_Banjo"), copy_of("Banjo", "Recomp")))
report("12 all answers together are one edit with one copy from before", copies() == had + 1 and "4 path(s) changed" in text and "no backup was touched" in text, (had, copies(), text[-500:]))
kirby = next(s for s, p in asked if "yRecomp_Kirby" in s)
report("13 the first answer shows how the others moved", "moved like yRecomp_Banjo" in kirby, kirby)
report("14 a game that went to another folder of the launcher is found too; the path keeps its own way of writing", source("yRecomp_Zelda") == str(ports / "GC" / "Zelda" / "saves") and source("yRecomp_Kirby") == fwd(ports / "N64" / "Kirby" / "saves"), (source("yRecomp_Zelda"), source("yRecomp_Kirby")))
other = json.loads(before); now = json.loads(book.read_text(encoding="utf-8"))
report("14b nothing else in Games.json is different", [g["Name"] for g, h in zip(other["Games"], now["Games"]) if g != h] == ["yRecomp_Banjo", "yRecomp_Kirby", "yRecomp_Zelda"] and [g["Name"] for g, h in zip(other["Settings"]["StepGroups"], now["Settings"]["StepGroups"]) if g != h] == ["Banjo"])
game = sm.game_dir(nas, "yRecomp_Banjo"); old = rd(game / "Current"); versions = lambda: [rd(v) for v in (game / "Versions").iterdir()]; many = len(versions()); how = back_up()
report("15 the first backup is an ordinary one: backed up, the new file in it, the old save in Versions, no conflict",
       how["yRecomp_Banjo"][0] == "backed_up" and rd(game / "Current") == dict(old, **{"slot5.sav": "Banjo played on"}) and old in versions() and len(versions()) == many + 1 and not sm.load_conflicts("PC"), (how["yRecomp_Banjo"], versions(), sm.load_conflicts("PC")))
report("15b a game that only moved: nothing to back up", how["yRecomp_Zelda"][0] == "unchanged", how["yRecomp_Zelda"])
code, text, asked = run({"Stale": "1"}); first = source("Stale")
report("16 an older save is marked, asks a second time, and Enter leaves it", "OLDER than the last backup" in block(text, "Stale") and any("OLDER" in p for s, p in asked) and first == str(disk / "Old" / "Stale" / "data"), text)
run({"Stale": "1", "OLDER": "y"}); how = back_up(); stale = sm.game_dir(nas, "Stale")
report("17 with a yes it is used; the newer save stays in Versions", source("Stale") == str(disk / "New" / "Stale" / "data") and rd(stale / "Current") == {"s1.dat": "old progress"} and {"s1.dat": "newer progress"} in [rd(v) for v in (stale / "Versions").iterdir()], (source("Stale"), how["Stale"]))

# ---------------------------------------------------------------- keep in step
step = lambda: {g["name"]: (what, name) for g, what, name, _ in hush(instep.step_all, sm, sm.load_config()["Settings"], P, "test")[0]}
done = step()
report("18 a copy that was played on goes to the others", done["Banjo"] == ("copy", "Recomp") and rd(emu / "banjo")["slot5.sav"] == "Banjo played on", done)
for p in (emu / "three1", emu / "three2"): put(p, {"a.sav": "three, far ahead"}, 2)
step(); ahead = json.loads(instep.state_file(sm, "PC").read_text())["groups"]["Three"]
code, text, asked = run({"Keep in step: Three": "1", "Keep in step: Card": "1"})
report("19 a linked folder and a linked file are found by the files of the other copy", copy_of("Three", "Recomp") == str(ports / "N64" / "Three" / "saves") and copy_of("Card", "Recomp") == str(ports / "N64" / "Cardgame" / "file1.srm"), text)
kept = json.loads(instep.state_file(sm, "PC").read_text())["groups"]; done = step()
report("20 the others went on without it: it is not copied over them, keep in step asks", "digest" not in kept["Three"] and "Keep in step will ask you" in text and done["Three"][0] == "ask" and rd(emu / "three1")["a.sav"] == rd(emu / "three2")["a.sav"] == "three, far ahead", (done, rd(emu / "three1")))
report("21 a copy that is the same as before asks nothing", kept["Card"].get("digest") and done["Card"][0] == "same" and ", Card" not in text and "for: Card" not in text, (kept["Card"], done))
state = json.loads(instep.state_file(sm, "PC").read_text()); state["groups"]["Card"]["when"] = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(NOW - 4 * DAY)); instep.save_state(sm, "PC", state)
move(ports / "N64" / "Cardgame", ports / "SNES" / "Cardgame"); put(ports / "SNES" / "Cardgame", {"file1.srm": "bard " * 100}, 30); run({"Keep in step: Card": "1"}); done = step()
report("22 a copy older than the last time they were the same does not win by itself either", copy_of("Card", "Recomp") == str(ports / "SNES" / "Cardgame" / "file1.srm") and done["Card"][0] == "ask" and (emu / "card.srm").read_text().startswith("card"), done)

# ---------------------------------------------------------------- whole emulators, several folders
code, text, asked = run(); lines = {n: block(text, n) for n in ("zEmu_Switch - Eden", "Phones", "Cards", "Two Folders")}
report("23 a Switch emulator with a new version number in its folder: its games are compared one by one", "2 of 2 games look like their last backup" in lines["zEmu_Switch - Eden"] and "eden-0.0.4" in lines["zEmu_Switch - Eden"], lines["zEmu_Switch - Eden"])
report("24 a folder per game and a file per card", "2 of 2 games" in lines["Phones"] and "2 of 2 games" in lines["Cards"], (lines["Phones"], lines["Cards"]))
put(disk / "New" / "Phones" / "titles", {"aaa/save.bin": "0"}, 40); put(disk / "New" / "Two" / "TwoStates", {"state.st0": "an old one"}, 40); older = run()[1]
report("24b older saves in it are marked: one game of an emulator, one folder of several", "1 of them OLDER than the last backup" in block(older, "Phones") and "OLDER than the last backup (" in block(older, "Two Folders"), older)
put(disk / "New" / "Phones" / "titles", {"aaa/save.bin": "1"}); put(disk / "New" / "Two" / "TwoStates", {"state.st0": "states"})
report("25 one of the two folders of a game: only that one, compared with its part of the backup", lines["Two Folders"].strip().startswith("Two Folders (Save State Folder)") and "1 of 1 files" in lines["Two Folders"] and text.count("Two Folders (") == 1, lines["Two Folders"])
run({"zEmu_Switch - Eden": "1", "Phones": "1", "Cards": "1", "Two Folders": "1", "Known by the NAS": "1", "Fetched": "1"}); how = back_up()
report("26 after the answers every one of them is backed up again, without a conflict", {how.get(n, ("-",))[0] for n in ("Switch - Alpha", "Switch - Bravo", "Phone - aaa", "Duck - Parasite_1", "Two Folders", "Known by the NAS")} == {"unchanged"} and not sm.load_conflicts("PC"), how)
code, text, asked = run()
report("27 only what has no new place is left", " may be somewhere else" not in text and "no new place was found: 3" in text and "(asks" not in text, text)

# ---------------------------------------------------------------- the Deck, a drive that is away, Steam, limits
data = json.loads(book.read_text(encoding="utf-8")); deck_old, deck_new = disk / "deck" / "sd1" / "Ship", disk / "deck" / "sd2" / "Ship"
data["Games"] += [{"Name": "Ship", "Source": str(disk / "nowhere"), "SourceSteamDeck": fwd(deck_old / "Save")}]; book.write_text(json.dumps(data, indent=4))
put(deck_old / "Save", FIVE); back_up("SteamDeck", "Deck"); move(deck_old, deck_new); put(deck_new / "Save", {"slot1.sav": "played on the Deck"}, 1)
code, text, asked = run({"Ship": "1"}, platform="SteamDeck"); how = back_up("SteamDeck", "Deck")
report("28 on the Deck its own key is changed and backed up, the PC's stays", source("Ship", "SourceSteamDeck") == fwd(deck_new / "Save") and source("Ship") == str(disk / "nowhere") and how["Ship"][0] == "backed_up" and "Golf" not in text, (source("Ship", "SourceSteamDeck"), how.get("Ship"), text))
report("28b the Deck's memory card is a drive of its own", moved.drive_of("/run/media/nocard/Emulation/saves", "SteamDeck") == Path("/run/media/nocard") and moved.drive_of("/home/deck/x", "SteamDeck") == Path("/") if not sys.platform.startswith("win") else moved.drive_of(disk, "Windows") == Path(disk.anchor))
real = sm.reachable; sm.reachable = lambda p, *a: False if Path(p) == Path(disk.anchor) else real(p, *a)
try: code, text, asked = run({})
finally: sm.reachable = real
report("29 a drive that is not connected is no moved game: said in one line, nothing offered", "is not connected now" in text and "no new place was found" not in text and "other path(s)" not in text and not asked and "Cards" in text, text)
entry = lambda name, exe, options="": (0, "0", [(1, "AppName", name), (1, "Exe", exe), (1, "StartDir", ""), (1, "LaunchOptions", options)])
script = str(d / "savemanager.py")
vdf.write_bytes(steamsetup.dump_vdf([(0, "shortcuts", [entry("Banjo Direct", f'"{apps / "Banjo" / "Banjo.exe"}"'), entry("Zelda Managed", '"python.exe"', f'"{script}" launch "yRecomp_Zelda" -- "{apps / "Zelda" / "Zelda.exe"}" -full'),
    entry("Fine", f'"{ports / "N64" / "Kirby" / "Kirby.exe"}"'), entry("Lost Program", f'"{apps / "Uninstalled" / "Uninstalled.exe"}"')])])); raw, was = vdf.read_bytes(), book.read_text(encoding="utf-8")
code, text, asked = run({}); steam = text.split("Steam shortcuts whose program is gone")[-1]
report("30 Steam shortcuts are listed with the new place of the program, also behind our launch line", "program is gone: 3" in text and str(ports / "N64" / "Banjo" / "Banjo.exe") in steam and str(ports / "GC" / "Zelda" / "Zelda.exe") in steam and steam.count("LAUNCH OPTIONS, after the --") == 1 and "No new place found for: Lost Program" in steam and "Fine" not in steam, steam)
report("30b they are not changed, and it says what to do", vdf.read_bytes() == raw and book.read_text(encoding="utf-8") == was and "Properties" in steam and "savemanager.py steamsetup" in steam and not asked)
move(ports / "GC" / "Zelda", ports / "Wii" / "Zelda"); real = dict(moved.LIMITS); moved.LIMITS["folders"] = 1; code, text, asked = run(); moved.LIMITS.update(real)
report("31 the search has a limit, and says when it was reached", "The search stopped at its limit (1 folders)" in text and "yRecomp_Zelda" in text, text)
began = time.monotonic(); code, text, asked = run()
report("31b without the limit it is found, well within its time", str(ports / "Wii" / "Zelda" / "saves") in block(text, "yRecomp_Zelda") and time.monotonic() - began < moved.LIMITS["seconds"], text)
real = dict(moved.LIMITS); moved.LIMITS["seconds"] = 0; code, text, asked = run(); moved.LIMITS.update(real)
report("31c out of time: it says so, and claims nothing about what it did not look at", "stopped at its limit" in text and "may be somewhere else" not in text and not any(x in text for x in ("there is no backup", "do not look like")), text)
many = [{"Name": f"Many {n}", "Source": str(disk / "Gone" / f"Folder {n}" / "saves")} for n in range(1500)]; menu = sm.load_menu_state("PC")
menu["played"].update({g["Name"]: "2026-01-01T10:00:00" for g in many}); sm.save_menu_state("PC", menu); began = time.monotonic()
big = moved.Search(sm, {"Games": many}, sm.load_config()["Settings"], P); big.start(); took = time.monotonic() - began
report("31d 1500 games that are gone: still inside the limit; a start with the launch option counts as used here", took < moved.LIMITS["seconds"] and len(big.jobs) >= 1500 and not big.limit.hit, (round(took, 1), len(big.jobs), big.limit.hit))

# ---------------------------------------------------------------- the hooks
labels = lambda p: [x[0] for x in sm.tools_items(sm.load_config(), p)]
if patch.is_file() or "moved.py" in sm.PROGRAM_FILES:
    report("32 a program file, a command and a line in More tools on both devices, after the older ones", "moved.py" in sm.PROGRAM_FILES and all(any(x.startswith("Find moved games") for x in labels(p)) and labels(p).index(next(x for x in labels(p) if x.startswith("Find moved"))) > labels(p).index(next(x for x in labels(p) if x.startswith("Furthest save of one"))) for p in ("Windows", "SteamDeck")), labels(P)[-3:])
    helped = subprocess.run([sys.executable, "-B", "-I", script, "moved", "-h"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    report("32b the command is there", helped.returncode == 0 and "--fix" in helped.stdout, helped.stdout + helped.stderr)
    out = hush(healthcheck.check_games, sm, sm.expand_games(sm.load_config(), P), P)[1]
    report("33 the health check says where to go", "Find moved games" in out, out)

# ---------------------------------------------------------------- what a second reader broke: small worlds of their own
lab, base_settings = disk / "Lab", dict(settings, StepGroups=[]); vdf.unlink()
def small(entries, steps=(), **more):                       # new games, the same program, NAS and State; "Around" makes <New> a place it knows
    book.write_text(json.dumps({"Settings": dict(base_settings, StepGroups=list(steps), **more), "Games": entries + [{"Name": "Around", "Source": str(lab / "New" / "Around" / "saves")}]}, indent=4, ensure_ascii=False), encoding="utf-8")
    shutil.rmtree(lab, ignore_errors=True); put(lab / "New" / "Around" / "saves", {"around.bin": "1"}); return lab / "Old", lab / "New"
def offered(text): return text.split("no new place was found")[0].split("Steam shortcuts")[0]
sync_all = lambda: hush(sm.cmd_syncall, argparse.Namespace(only="", skip="", yes=True, preview=False), sm.expand_games(sm.load_config(), P), P)

old, new = small([{"Name": "Yoshi", "Source": str(lab / "Old" / "Yoshi" / "saves")}, {"Name": "New Here", "Source": str(lab / "Old" / "NewHere" / "saves")}])
put(old / "Yoshi" / "saves", FIVE); back_up(); move(old / "Yoshi", new / "Yoshi"); put(new / "Yoshi" / "saves", {"slot1.sav": "Yoshi played on"}, 1)
other = sm.game_dir(nas, "New Here"); put(other / "Current", FIVE); (other / "meta.json").write_text(json.dumps({"last_device": "Deck", "digest": sm.folder_digest(sm.list_files(other / "Current", [], [])), "last_backup": "2026-01-01T10:00:00"}))
sync_all(); code, text, asked = run(); one = block(text, "Yoshi")
report("34 Sync all put the save in the old folder again: the moved game is still seen, and it says why the folder is there", (old / "Yoshi" / "saves").is_dir() and str(new / "Yoshi" / "saves") in one and "made the folder again" in one, text)
report("34b a game that is fetched here for the first time is not one of them", (old / "NewHere" / "saves").is_dir() and "New Here" not in text and "NewHere" not in rd(d / "State").get("PC-madeagain.json", ""), text)
run({"Yoshi": "1"}); how = back_up(); game = sm.game_dir(nas, "Yoshi")
report("34c after the answer the first backup is an ordinary one", how["Yoshi"][0] == "backed_up" and rd(game / "Current")["slot1.sav"] == "Yoshi played on" and FIVE in [rd(v) for v in (game / "Versions").iterdir()] and "Yoshi" not in sm.load_conflicts("PC"), how)
sm.write_json_atomic(d / "State" / "PC-madeagain.json", {str(Path(disk.anchor)): "2026-01-01T10:00:00"}); text = run()[1]
report("34d a note that names a whole drive (it was not connected) means nothing", "made the folder again" not in text and "is still there" in text, text)

old, new = small([{"Name": "ゼルダ", "Source": str(lab / "Old" / "One" / "Clubs" / "saves")}, {"Name": "カービィ", "Source": str(lab / "New" / "Clubs" / "saves")}, {"Name": "Ys Ⅰ", "Source": str(lab / "Old" / "Two" / "Ys" / "data")}, {"Name": "Ys Ⅱ", "Source": str(lab / "New" / "Ys" / "data")},
                  {"Name": "Hockey", "Source": str(lab / "Old" / "Three" / "Rink" / "saves"), "Include": ["*.sav"]}, {"Name": "Skating", "Source": str(lab / "New" / "Rink" / "saves"), "Include": ["*.sav"]},
                  {"Name": "Links", "Source": str(lab / "Old" / "Four" / "Course" / "saves")}, {"Name": "Rechts", "Source": str(lab / "Real" / "Rechts" / "saves")},
                  {"Name": "zEmu_Switch - One", "SwitchSource": str(lab / "Old" / "one" / "nand" / "0123456789ABCDEF0123456789ABCDEF")}, {"Name": "zEmu_Switch - Two", "SwitchSource": str(lab / "New" / "two" / "nand" / "0123456789ABCDEF0123456789ABCDEF")}])
for p in (old / "One" / "Clubs" / "saves", new / "Clubs" / "saves", old / "Two" / "Ys" / "data", new / "Ys" / "data", old / "Three" / "Rink" / "saves", new / "Rink" / "saves", old / "Four" / "Course" / "saves", lab / "Real" / "Rechts" / "saves"): put(p, {"save.sav": str(p)})
for p in ("Old/one", "New/two"): put(lab / p / "nand" / "0123456789ABCDEF0123456789ABCDEF" / "0100000000000C00", {"main": "charlie"})
back_up(); shutil.rmtree(old)
if sys.platform.startswith("win"): import _winapi; _winapi.CreateJunction(str(lab / "Real" / "Rechts"), str(new / "Course"))
else: os.symlink(lab / "Real" / "Rechts", new / "Course")
code, text, asked = run()
report("35 never the folder of another game: names without a-z, a number in one sign, the same Include, a link to it, a second emulator",
       "now?" not in text and all(f'it is the folder of "{n}"' in text for n in ("カービィ", "Ys Ⅱ", "Skating", "Rechts", "zEmu_Switch - Two")), text)
report("35b two games that share a folder with an Include of their own may have it", not search.refuse({"path": old, "places": [{"kind": "save", "name": "A", "label": "", "path": old, "entry": {"Include": ["a*"]}, "holder": {}}]}, new / "Around" / "saves"))

old, new = small([{"Name": n, "Source": str(lab / "Old" / n / "saves")} for n in ("Nine", "Empty", "Settings")] + [{"Name": "Lines", "Source": str(lab / "Old" / "Lines" / "Content" / "saves")}, {"Name": "Sub", "Source": str(lab / "Old" / "Sub" / "saves")}])
nine = {f"slot{n}.sav": f"nine {n}" for n in range(1, 10)}; put(old / "Nine" / "saves", nine); put(old / "Empty" / "saves", FIVE); put(old / "Settings" / "saves", FIVE); put(old / "Lines" / "Content" / "saves", {"save.dat": "lines"}); put(old / "Sub" / "saves", FIVE); back_up(); shutil.rmtree(old)
put(new / "Nine" / "saves", {"slot1.sav": "a new game"}, 1); put(new / "Empty" / "saves", {k: "" for k in FIVE}, 1); put(new / "Settings" / "saves", {k: "far behind" for k in FIVE}, 90); put(new / "Settings" / "saves", {"settings/keys.bin": "new keys"}, 1)
put(new / "Another" / "Content" / "saves", {"save.dat": "another game"}); put(new / "Sub" / "savedata", FIVE)
code, text, asked = run({"Settings": "1"})
report("36 one file is not nine: what is there is counted, not what looks like it", "1 of 9 files" in block(text, "Nine"), block(text, "Nine"))
report("37 a folder with only empty files is no save", str(new / "Empty" / "saves") not in offered(text), text)
report("38 an old copy with one new settings file is still an older save, and asks twice", "4 of them OLDER" in block(text, "Settings") and any("OLDER" in p for s, p in asked) and source("Settings") == str(old / "Settings" / "saves"), text)
report("39 a general folder name (Content) does not lead to another game, and a folder is not called empty that was not looked into",
       str(new / "Another") not in offered(text) and "without a save" not in text and f"there is a folder {new / 'Sub'}, but no saves in it" in text, text)

old, new = small([{"Name": "From the Deck", "Source": str(lab / "Old" / "Fdeck" / "saves")}], FallbackRoots={}); put(old / "Fdeck" / "saves", FIVE, 20); back_up(); game = sm.game_dir(nas, "From the Deck"); put(game / "Current", {k: "the Deck, far ahead" for k in FIVE}, 5)
stamp = lambda days: time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(NOW - days * DAY)); sm.write_json_atomic(game / "meta.json", dict(sm.read_meta(game), last_device="Deck", digest=sm.folder_digest(sm.list_files(game / "Current", [], [])), newest_save_time=stamp(5), last_backup=stamp(0)))
sync_all(); here = rd(old / "Fdeck" / "saves").get("slot1.sav"); shutil.rmtree(old); put(new / "Fdeck" / "saves", {k: "a very old copy" for k in FIVE}, 60); code, text, asked = run({"From the Deck": "1"}); back_up()
report("40 a save that was fetched from the other device is not replaced by an older copy without the second question", here == "the Deck, far ahead" and "OLDER than the last backup" in text and rd(game / "Current")["slot1.sav"] == here, (here, text))

old, new = small([], [group("Lace", ("Recomp", lab / "Old" / "Lace" / "saves"), ("Emulator", lab / "New" / "LaceEmu"))]); put(old / "Lace" / "saves", FIVE); put(new / "LaceEmu", FIVE); step()
shutil.rmtree(old); put(new / "Lace" / "saves", {k: "far behind" for k in FIVE}, 90); put(new / "Lace" / "saves", {"settings/keys.bin": "new keys"}, -0.01); code, text, asked = run({"Keep in step: Lace": "1"}); done = step()
report("41 keep in step: an old copy with one new settings file does not go over the save of the emulator, it asks", copy_of("Lace", "Recomp") == str(new / "Lace" / "saves") and done["Lace"][0] == "ask" and rd(new / "LaceEmu") == FIVE, (done, rd(new / "LaceEmu")))

old, new = small([{"Name": "Drops", "Source": str(lab / "Old" / "Drops" / "saves")}], FallbackRoots={}); put(old / "Drops" / "saves", FIVE); back_up(); move(old / "Drops", new / "Drops"); lost = str(sm.game_dir(nas, "Drops") / "Current").lower(); stat, scandir = os.stat, os.scandir
def dead(real): return lambda p=".", *a, **k: (_ for _ in ()).throw(OSError(22, "The specified network name is no longer available", str(p), 64)) if isinstance(p, (str, os.PathLike)) and str(p).lower().startswith(lost) else real(p, *a, **k)
try: os.stat = dead(stat); text = run()[1]
except OSError as problem: text = f"stopped: {problem}"
finally: os.stat = stat
report("42 the NAS stops answering half way: no crash, and it does not say that every folder is still there", "The NAS is not reachable" in text and "is still there" not in text, text)
try: os.scandir = dead(scandir); text = run()[1]
finally: os.scandir = scandir
report("42b a backup that cannot be read is not called a backup that looks different", "its backup could not be read" in text and "do not look like" not in text and "there is no backup" not in text, text)
real = dict(moved.LIMITS); moved.LIMITS["files"] = 3; text = run()[1]; moved.LIMITS.update(real)
report("42c nor one with too many files to compare", "too many to compare" in text and "do not look like" not in text and "there is no backup" not in text, text)

old, new = small([{"Name": "Dr Mario", "Source": str(lab / "Old" / "Apps" / "Dr.Mario")}, {"Name": "One File", "Source": str(lab / "Old" / "OneFile" / "save")}, {"Name": "Both Keys", "Source": str(lab / "Old" / "Both" / "saves"), "Locations": [{"Type": "Save Folder", "Source": str(lab / "Old" / "Both" / "saves")}]},
                  {"Name": "Parts", "Locations": [{"Type": "Save", "Source": str(lab / "New" / "Parts" / "s"), "SourceSteamDeck": str(w / "deck" / "s")}, {"Type": "States", "Source": str(lab / "Old" / "Parts" / "t"), "SourceSteamDeck": str(w / "deck" / "t")}]}])
put(old / "Apps" / "Dr.Mario", FIVE); put(old / "OneFile", {"save": "one file"}); put(old / "Both" / "saves", FIVE); put(new / "Parts" / "s", {"p.sav": "1"}); back_up(); put(w / "deck" / "s", {"p.sav": "2"}, 1); put(w / "deck" / "t", {"p.st": "1"}); back_up("SteamDeck", "Deck")
move(old / "Apps" / "Dr.Mario", new / "Dr.Mario"); move(old / "OneFile", new / "OneFile"); move(old / "Both", new / "Both")
before = book.read_text(encoding="utf-8")
try: code, text, asked = run({"Both Keys": "²"})
except Exception as problem: text = f"stopped: {problem}"
report("43 the key next to 1 on a Belgian keyboard is no answer, and no crash", "Left as it is" in text and book.read_text(encoding="utf-8") == before, text)
report("43b a folder that only the other device ever had is not listed", "Parts" not in text, text)
try: code, text, asked = run({"Dr Mario": "1", "One File": "1", "Both Keys": "1"})
except Exception as problem: text = f"stopped: {problem}"
report("43c a folder with a dot in its name and a save file without an ending are found", source("Dr Mario") == str(new / "Dr.Mario") and source("One File") == str(new / "OneFile" / "save"), text)
report("43d a game with Source and Locations: the one that is used is changed", source("Both Keys", "Locations")[0]["Source"] == str(new / "Both" / "saves"), (source("Both Keys"), source("Both Keys", "Locations")))
old, new = small([{"Name": "Strange Port", "Source": str(lab / "Old" / "Strange" / "saves")}]); put(old / "Strange" / "saves", FIVE); back_up(); shutil.rmtree(old); put(ports / "N64" / "Strange-Port", {"recomplauncher.json": '{"name": "Strange Port", "start": "run.exe"}'})
try: text = run()[1]
except Exception as problem: text = f"stopped: {type(problem).__name__} {problem}"
report("43e a port with a strange list of its own does not stop the search", "Strange Port" in text.split("no new place was found")[-1] and "stopped:" not in text, text)
shutil.rmtree(ports / "N64" / "Strange-Port"); put(new / "Other" / "tools", {"game.exe": "x"}); put(new / "Around" / "tools", {"game.exe": "x"}); vdf.write_bytes(steamsetup.dump_vdf([(0, "shortcuts", [entry("Gone Game", f'"{old / "GoneGame" / "tools" / "game.exe"}"')])])); text = run()[1]
report("44 Steam: a program with a general name in another game's folder is a question, not a fact", "game.exe" in text and "is that the same game?" in text.split("Steam shortcuts")[-1], text)
print("\n".join(res))
