"""15.4.0 checks: one table of game IDs for every system (gameids.py, GameIDs.json, the emulators' own lists); RomM matches by that
name (PS2, Switch, Switch 2, GameCube), by initials and never a .part file; the normal menus answered with the controller (read_question,
big_ask, big_type, FULL MENU, MORE TOOLS, SET UP); the last save changes (gaming mode, the watcher's icon)."""
import argparse, contextlib, io, json, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh, write
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:600]}")
w = Path(work); d = w / "PC"; shutil.copytree(progdir, d)
lists = w / "lists"; lists.mkdir()
(lists / "GameIndex.yaml").write_text('# PCSX2\nSLUS-20999:\n  name: "Made Up Racer"\n  region: "NTSC-U"\nSLUS-20998:\n  name: "It\'s \\"Two\\""\n  compat: 5\n', encoding="utf-8")
(lists / "wiitdb-en.txt").write_text("TITLES = x\nGQQE01 = Made Up Cube\nRQQE01 = A Wii Game\n", encoding="utf-8")
os.environ["GSM_SWITCH_GAMES"] = ""
os.environ["GSM_GAME_LISTS"] = os.pathsep.join(str(lists / n) for n in ("GameIndex.yaml", "wiitdb-en.txt"))
for k in ("SteamTenfoot", "SteamGamepadUI", "SteamGameId", "SteamAppId", "SteamOverlayGameId"): os.environ.pop(k, None)
nas, loc, saves = w / "nas", w / "local", w / "saves"
for p in (nas, loc): p.mkdir()
games = []
for name in ("Alpha", "Beta", "Gamma"):
    write(str(saves / name), "save.dat", name, 1700000000)
    games.append({"Name": name, "Source": str(saves / name), "Platform": "Made up"})
(d / "Games.json").write_text(json.dumps({"Settings": {"DeviceNames": {"Windows": "PC"}, "BackupRoots": {"Windows": str(nas)},
    "FallbackRoots": {"Windows": str(loc)}, "SharedConfig": False}, "Games": games}))
sm = load(d, "t1540"); quiet(sm); sys.path.insert(0, str(d))
for m in ("gameids", "romm", "pcwatch", "findsaves", "steamsetup"): sys.modules.pop(m, None)
import gameids, romm, pcwatch, steamsetup
assert str(sm.SCRIPT_DIR).startswith(str(w)) and gameids.__file__.startswith(str(d)) and romm.__file__.startswith(str(d))
conf = lambda: sm.expand_games(sm.load_config(), "Windows")
report("1 version 15.4.0 or newer; gameids.py is installed, GameIDs.json is shared and in the settings copy",
       sm.version_key(sm.__version__) >= sm.version_key("15.4.0") and "gameids.py" in sm.PROGRAM_FILES and "GameIDs.json" in sm.SHARED_FILES
       and "GameIDs.json" in sm.SETTINGS_FILES)

# ---------------------------------------------------------------- IDs
report("2a every form of an ID is understood, a name is not an ID", gameids.clean_id("slus_211.91") == ("disc", "SLUS-21191")
       and gameids.clean_id("BASLUS-21191") == ("disc", "SLUS-21191") and gameids.clean_id("gzle01") == ("gc", "GZLE")
       and gameids.clean_id("0100646009fbe000") == ("switch", "0100646009FBE000") and gameids.clean_id("Dead Cells") == (None, ""))
ps2, gc = {"Name": "PS2 - BASLUS-21191-C1"}, {"Name": "Dolphin GC USA - 01-GZLE-gczelda"}
sw = {"Name": "Switch - 0400C3F00006E000", "SwitchTitleID": "0400C3F00006E000"}
report("2b the user's games: PS2, GameCube and Switch 2 saves called by their code show a name", sm.also_known(ps2) == "Crash Tag Team Racing"
       and "Wind Waker" in sm.also_known(gc) and sm.also_known(sw) == "Mario Kart World"
       and "Devil May Cry 3" in sm.also_known({"Name": "PS2 - BASLUS-21361DMC3SE"}), (sm.also_known(ps2), sm.also_known(gc), sm.also_known(sw)))
report("2c a name from PCSX2's and Dolphin's own lists", sm.also_known({"Name": "PS2 - BASLUS-20999XX"}) == "Made Up Racer"
       and sm.also_known({"Name": "PS2 - BASLUS-20998"}) == 'It\'s "Two"' and sm.also_known({"Name": "Dolphin GC EUR - 01-GQQE-x"}) == "Made Up Cube")
report("2d no name: nothing shown; a game with a name of its own is left alone", sm.also_known({"Name": "PS2 - BASLUS-11111"}) == ""
       and sm.also_known({"Name": "Switch - Dead Cells", "SwitchTitleID": "0100646009FBE000"}) == "" and sm.also_known({"Name": "PS2 - BADATA-SYSTEM"}) == "")
gameids.keep_found(sm)
kept = json.loads((d / "GameIDs.json").read_text(encoding="utf-8"))
report("2e names found in the emulators' lists are kept for the other device", kept["Found"].get("SLUS-20999") == "Made Up Racer" and kept["Yours"] == {}, kept)
def out_of(fn, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out): code = fn(*a, **k)
    return code, out.getvalue()
code, out = out_of(sm.run_module, "gameids", conf(), "Windows", argparse.Namespace(id="BASLUS-11111", name="My Name"))
report("2f gameid <ID> \"<name>\": saved, shown, your name wins over every other", code == 0 and sm.also_known({"Name": "PS2 - BASLUS-11111"}) == "My Name"
       and json.loads((d / "GameIDs.json").read_text(encoding="utf-8"))["Yours"] == {"SLUS-11111": "My Name"}, out)
code, out = out_of(sm.run_module, "gameids", conf(), "Windows", argparse.Namespace(id="dead cells", name="x"))
report("2g something that is not an ID is refused", code == 1 and "not a game ID" in out)
(d / "GameIDs.json").write_text("{ broken", encoding="utf-8"); gameids.STATE["file"] = None
code, out = out_of(sm.run_module, "gameids", conf(), "Windows", argparse.Namespace(id="SLUS-11112", name="x"))
report("2h a GameIDs.json with a mistake in it is left alone", code == 1 and (d / "GameIDs.json").read_text(encoding="utf-8") == "{ broken", out)
(d / "GameIDs.json").unlink(); gameids.STATE["file"] = None

# ---------------------------------------------------------------- RomM
known = lambda g: romm.known_name(sm, g)
rom = lambda n, name, fs, slug="switch-2", tid=None: {"id": n, "name": name, "fs_name": fs, "title_id": tid, "platform_slug": slug}
s2 = [rom(1, "DKB ROM", "DKB ROM"), rom(2, "FEFW ROM.part1", "FEFW ROM.part1.rar"), rom(3, "FEFW ROM", "FEFW ROM"),
      rom(4, "Mario Kart World", "Mario Kart World Experimental Build.part1.rar"), rom(5, "Mario Kart World", "Mario Kart World Experimental Build")]
got, score, how = romm.suggest(sw, s2, known(sw))
report("3a Switch 2: Mario Kart World by its name, the game itself and not a .part1.rar; asked, not certain", got and got["id"] == 5 and how == "name", (got, how))
fe = {"Name": "Switch - 04007EF01F8AE000", "SwitchTitleID": "04007EF01F8AE000"}
got, score, how = romm.suggest(fe, s2, known(fe))
report("3b 'FEFW ROM' is found by the initials of Fire Emblem Fortune's Weave; asked, not certain", got and got["id"] == 3 and score < 1, (got, score, how))
report("3b2 no word in common is no match: Sonic Origins is not Ys Origin; a typing difference still is one", romm.title_score("Sonic Origins", "Ys Origin") < romm.GOOD_MATCH
       and romm.title_score("Fire Emblem Fortune's Weave", "Fire Emblem Fortunes Weave") >= romm.GOOD_MATCH and romm.title_score("Dragonquest", "Dragon Quest") >= romm.GOOD_MATCH)
report("3c initials never match another game", romm.suggest({"Name": "Switch - 0100CC80140F8000", "SwitchTitleID": "0100CC80140F8000"}, s2, "TRIANGLE STRATEGY")[0] is None)
p = [rom(6, "Crash Tag Team Racing", "Crash Tag Team Racing (USA).chd", "ps2"), rom(7, "Devil May Cry 2", "Devil May Cry 2 (USA).chd", "ps2", "SLUS-20484")]
got, score, how = romm.suggest(ps2, p, known(ps2))
report("3d PS2: RomM has the game but not its code: found by name, you confirm it", got and got["id"] == 6 and score < 1 and "SLUS-21191" in how, (got, score, how))
dmc = {"Name": "PS2 - BASLUS-21361DMC3SE"}
got, score, how = romm.suggest(dmc, p, known(dmc))
report("3e PS2: not in RomM: not linked to Devil May Cry 2, and the reason names the game", got is None and "Devil May Cry 3" in how and "no ROM" in how, how)
got, _, how = romm.suggest({"Name": "Switch - 0100AAAAAAAAA000", "SwitchTitleID": "0100AAAAAAAAA000"}, s2, "")
report("3f an ID without a name says how to give it one", got is None and "gameid 0100AAAAAAAAA000" in how, how)
g = [rom(8, "Super Mario Sunshine", "Super Mario Sunshine (USA).rvz", "ngc", "GMSE01")]
got, score, _ = romm.suggest({"Name": "Dolphin GC EUR - 01-GMSP-x"}, g)
report("3g GameCube: the same title with another region's code is not certain", got and score < 1, score)
code, out = out_of(romm.print_missed, [("PS2 - BASLUS-21361DMC3SE", "Devil May Cry 3: no ROM"), ("DuckStation - shared_card_1", "x"), ("PS2 - BADATA-SYSTEM", "y"),
                                       ("Switch - 0100AAAAAAAAA000", "no name known for this ID.")])
report("3h the saves left over are told apart: not in RomM / no name / not one game", "1 save(s) not found in RomM" in out and "1 save(s) called by an ID" in out
       and "2 save(s) not the save of one game" in out, out)

# ---------------------------------------------------------------- typed questions as lines
q = sm.read_question
menu = ("\n====================================================\n Game Save Manager v15   PC (Windows)\n====================================================\n\nPinned\n------\n"
        "  1  Alpha\n  2  Beta\n\n----------------------------------------------------\n Every day : Y Sync all (send + get newest)   B Backup all now   E Restore a game\n"
        " Find      : S Search   A All games\n Checks    : D Dashboard   K Health check   U Upgrade   T More tools   Q Quit   ? Help\n (3 games on this device, 0 have no save path here)\n")
a = q("\nSelect (number or letter): ", menu)
report("4a main menu: games and letters are lines, B = Q, the title is the menu's", [k for k, _ in a["options"]] == ["y", "b", "e", "s", "a", "d", "k", "u", "t", "q", "?", "1", "2"]
       and a["back"] == "q" and a["title"].startswith("Game Save Manager") and not a["typing"] and "Pinned" not in " ".join(a["lines"]), a)
a = q("\nSelect: ", "\n 1  Start monitoring\n 2  Backup now\n10  Pin / unpin a version\n 0  Back\n")
report("4b game menu: numbers, B = 0", [k for k, _ in a["options"]] == ["1", "2", "10", "0"] and a["back"] == "0", a)
a = q("Go ahead? [y/N]: ", "3 shortcut(s)\n  1  one\n")
report("4c [y/N]: YES / NO, stands on NO, B = no", a["options"] == [("y", "YES"), ("n", "NO")] and a["start"] == 1 and a["back"] == "n" and "  1  one" in a["lines"], a)
report("4d [Y/n]: stands on YES, B is still no", (q("Save? [Y/n]: ", "")["start"], q("Save? [Y/n]: ", "")["back"]) == (0, "n"))
report("4e Press Enter: a page to read", q("\nPress Enter to continue...", "Done")["read"] and q("Press Enter here when you have saved and closed the game... ", "x")["read"])
a = q("Type YES to restore: ", "Close the game")
report("4f Type YES: YES or NO, stands on NO, B = cancel", a["options"][0][0] == "YES" and a["start"] == 1 and a["back"] == "", a)
a = q("\nEnter = link all 6   numbers = leave those out (e.g. 3 7)   Q = cancel: ", "   1  Switch - A\n        ->  B   [Switch]   (name, 90% alike)\n   2  PS2 - C\n        ->  D\n")
report("4g RomM links: numbers to mark, Enter = link all, and B CANCELS (Enter would link)", a["many"] and a["back"] == "q" and ("", "link all 6") in a["options"]
       and "-> B" in dict(a["options"])["1"], a)
a = q("\nWhich shortcuts?  Enter = all   G = a group (Cracked, Recomp, an emulator ...)   S = one game   D = only the ones already set up   P = pick from the list: ", "")
report("4h Enter would start something and there is no cancel: B leaves the action", a["back"] is None and [k for k, _ in a["options"]] == ["g", "s", "d", "p", ""], a)
a = q("\nLeave any out? Type their numbers separated by commas (for example 2,5), or press Enter to keep all: ", "   1  Alpha   [x]\n        -> uses: Alpha\n")
report("4i numbers separated by commas: marked, B leaves", a["many"] and a["back"] is None, a)
a = q("New value for 'This device's name' (Enter = cancel): ", "")
report("4j a question for text opens the keyboard at once", a["direct"] and a["back"] == "", a)
a = q("Save folder (paste the full path): ", "  1  old list\n")
report("4k a list printed before a question for text is not offered as its answers", a["direct"] and not a["options"], a)
a = q("  N = use the save from Deck (yours goes to Versions)   M = keep mine   Enter = decide later: ", "Alpha")
report("4l N / M / Enter become three lines, B = decide later", [k for k, _ in a["options"]] == ["n", "m", ""] and a["back"] == "", a)
a = q("Select: ", "\nAll games   (page 1/2, 20 games)\n" + "-" * 52 + "\n  1  Alpha\n\n n next page    p previous page    0 back    or type part of a name to jump there\n")
report("4m a page of games: next, previous, back, and typing", [k for k, _ in a["options"]] == ["1", "n", "p", "0"] and a["back"] == "0" and a["typing"], a)
a = q("Choose (1, A, or type/drag a path, Enter = cancel): ", "\nInstalled: 1\n  1  Install 2 (newer)      N:/x.zip\n  A  Every version, one each (5) - to go back to an older one\n")
report("4n upgrade: 1, A, a typed path, B = cancel", [k for k, _ in a["options"]] == ["1", "a", ""] and a["typing"] and a["back"] == "", a)
a = q("Choose: ", "\n'X' looks like a Switch emulator. Which Games.json entry should it use?\n  1  Alpha\n  0  no, leave it alone      s  search Games.json by name\n")
report("4o '0 ... s search' on one line are two choices", [k for k, _ in a["options"]] == ["1", "0", "s"] and a["back"] == "0", a)
a = q("Choose restore point (0 = cancel): ", "\n  #  Device       Type         Newest save file\n  1  PC           Current      01/01/26\n  2  Deck         Version      01/01/26\n")
report("4p restore points, B = 0 (cancel)", [k for k, _ in a["options"]] == ["1", "2", "0"] and a["back"] == "0", a)
a = q("Which folder holds the SAVES? (number, Enter = 1, 0 = cancel): ", "Folders:\n  1  C:/x\n  2  C:/y\n")
report("4q Enter = 1 but 0 = cancel: B cancels", a["back"] == "0", a)
a = q("Press Enter to use it, or type U to use the folder ABOVE it (to include sub folders): ", "\nChosen folder: C:/x\n")
report("4r Enter to use it, U for the one above", [k for k, _ in a["options"]] == ["u", ""], a)

# ---- every question in the program: B never answers one where Enter does something
import re
risky = []
for f in ("savemanager", "findsaves", "gameinfo", "healthcheck", "instep", "quiver", "romm", "steamsetup", "switchunify", "categories", "artwork", "gameids"):
    for m in re.finditer(r"ask\(f?\"((?:[^\"\\]|\\.)*)\"", (d / f"{f}.py").read_text(encoding="utf-8", errors="replace")):
        text = m.group(1).replace("\\n", "\n")
        try: a = q(text, "")
        except Exception as error: risky.append((f, text, repr(error))); continue
        if re.search(r"Enter = (all|1|link|the oldest)", text) and a["back"] == "" : risky.append((f, text))
report("5 no question of the program where B would start something", not risky, risky)

# ---------------------------------------------------------------- keyboard
def typed(*keys):
    it = iter(keys)
    return out_of(sm.big_type, "T", "Name:", lambda: next(it, "back"))[0]
report("6a the on-screen keyboard: letters, shift, space, delete, done", typed("pick:SHIFT", "pick:a", "pick:SHIFT", "pick:b", "pick:SPACE", "pick:c", "pick:d", "pick:DELETE", "pick:DONE") == "Ab c")
report("6b moving: down, right, A", typed("right", "down", "select", "pick:DONE") == "s", typed("right", "down", "select", "pick:DONE"))
report("6c B deletes, and cancels when nothing is typed", typed("char:x", "back", "back") is None and typed("char:x", "char:y", "erase", "enter") == "x")
report("6d a real keyboard while it is open: letters, Enter, Backspace, Esc", sm.typed_key("q") == "char:q" and sm.typed_key("\r") == "enter" and sm.typed_key("\x08") == "erase" and sm.typed_key("\x1b") == "escape")
report("6e afterwards keys are menu moves again", not sm.BIG_STATE.get("typing"))

# ---------------------------------------------------------------- gaming mode
os.environ["SteamGameId"] = "1"                              # started by Steam, as in Big Picture: ask() gave "" there before
big = lambda *keys: out_of(sm.big_menu, conf(), "Windows", keys=list(keys))
code, out = big("pick:MORE  >", "pick:FULL MENU", "pick:Everything else", "pick:All games", "pick:Beta", "pick:Backup now", "select", "pick:Back", "back", "back", "back")
report("7a FULL MENU: all games > Beta > backup, only with choices", (nas / "Beta").is_dir() or (loc / "Beta").is_dir(), out[-900:])
report("7b after it nothing is left switched on", not sm.BIG_STATE.get("ask") and not sm.BIG_STATE.get("pressed") and sm.launched_by_steam() and sm.ask("x") == "")
code, out = big("pick:MORE  >", "pick:FULL MENU", "pick:Search", "type:gam", "pick:Set category", "type:My shelf", "back", "back", "back", "back")
state = sm.load_menu_state("PC")
report("7c FULL MENU: search and category with the keyboard", "My shelf" in json.dumps(state["categories"]), state["categories"])
code, out = big("pick:MORE  >", "pick:MORE TOOLS", "pick:RESTORE AND HISTORY", "pick:Recently", "select", "back", "back", "back", "back")
report("7d MORE TOOLS: the same list as T, by heading", "Beta" in out and "by PC" in out, out[-600:])
code, out = big("pick:LATEST SAVE CHANGES", "pick:Beta", "back", "back", "back")
report("7e LATEST SAVE CHANGES: game, time and device, opens the game", "Beta   (by PC)" in out and "BACK UP NOW" in out, out[-600:])
sm.set_flag("PC", games[0], "Favourite", True)
code, out = big("pick:FAVOURITES AND PINNED", "back", "back")
report("7f FAVOURITES AND PINNED on the first screen", "Alpha" in out.split("FAVOURITES AND PINNED", 1)[1], out[-400:])
code, out = big("pick:GAMES  >", "pick:SEARCH", "type:alph", "back", "back", "back")
report("7g GAMES > SEARCH BY NAME", "SEARCH: ALPH" in out and "Alpha" in out)
code, out = big("pick:SETTINGS", "pick:This device's name", "type:Desk", "select", "back", "back")
report("7h a text setting is typed in gaming mode, for this device only", json.loads((d / "Games.json").read_text())["Settings"]["DeviceNames"] == {"Windows": "Desk"}, out[-300:])
code, out = big("pick:SETTINGS", "pick:Versions to keep", "pick:ANOTHER", "type:77", "select", "back", "back")
report("7i another number for a number setting", json.loads((d / "Games.json").read_text())["Settings"].get("VersionCount") == 77, out[-300:])
code, out = big("pick:SETTINGS", "pick:Versions to keep", "pick:ANOTHER", "type:abc", "select", "back", "back")
report("7j a wrong number changes nothing", json.loads((d / "Games.json").read_text())["Settings"].get("VersionCount") == 77 and "not changed" in out)
code, out = big("pick:MORE  >", "pick:SET UP", "pick:GAME NAMES BY ID", "select", "back", "back", "back")
report("7k SET UP > game names by ID", "called by its ID" in out, out[-300:])
before = (d / "Games.json").read_text()
code, out = big("pick:MORE  >", "pick:SET UP", "pick:ADD A GAME", "pick:I know the save folder", "type:Delta", "type:" + str(saves / "Alpha"), "type:", "back", "back", "back", "back", "back", "back")
report("7l SET UP > ADD A GAME by typing: name, folder, program", '"Delta"' in (d / "Games.json").read_text(), out[-700:])

# ---- every new screen fits the Deck's window
shots = []
class Screen:
    def write(self, text): shots.append(text); return len(text)
    def flush(self): pass
    def isatty(self): return True
real_size, real_out = sm.big_screen_size, sys.stdout
sm.big_screen_size = lambda: (sm.GAMING_COLS, sm.GAMING_ROWS)
sys.stdout = Screen()
try:
    sm.big_menu(conf(), "Windows", keys=["pick:MORE  >", "pick:FULL MENU", "pick:More tools", "down", "back", "back", "pick:MORE TOOLS", "pick:SETUP", "back", "back", "back", "pick:GAMES  >", "pick:SEARCH", "down", "back",
                                         "back", "pick:GAMES  >", "pick:ALL GAMES", "pick:Alpha", "back", "back", "back", "pick:MORE  >", "pick:SET UP", "back", "back", "back"])
    it = iter(["back"])
    sm.big_ask("Go ahead with this question that is rather long, longer than a line of the window is wide, so it is wrapped? [y/N]: ", "\n".join(f"line {n} " + "x" * 120 for n in range(60)), lambda: next(it), "L")
finally:
    sys.stdout, sm.big_screen_size = real_out, real_size
frames = [sm.big_plain(t) for t in shots if t.startswith("\x1b[?25l\x1b[H")]
tall = [(len(f.rstrip("\n").splitlines()), f.splitlines()[1]) for f in frames if len(f.rstrip("\n").splitlines()) > sm.GAMING_ROWS - 1]
wide = [l for f in frames for l in f.splitlines() if len(l) > sm.GAMING_COLS]
flashed = [t for t in shots if not t.startswith("\x1b[?25l\x1b[H") and "Every day" in t]
report("7m a normal menu's own text never reaches the screen before it is drawn as lines (no flicker)", not flashed, flashed[:1])
hold = sm._BigHold(Screen(), "SLOW"); hold.WAIT = 0.05; real_size2, sm.big_screen_size = sm.big_screen_size, lambda: (88, 30); shots.clear()
import time
hold.hold(); hold.write("working on it\n"); early = list(shots); time.sleep(0.4); hold.write("more\n"); hold.drop(); sm.big_screen_size = real_size2
report("7n work that takes longer is shown", early == [] and "working on it" in "".join(shots) and "more" in "".join(shots) and hold.fresh() == "working on it\nmore\n", shots)
report("8 every new screen fits 88 x 30", len(frames) > 15 and not tall and not wide, (len(frames), tall[:4], wide[:3]))

sm.BIG_STATE["places"] = {}
text1 = "\n" + "=" * 20 + "\n Menu\n" + "=" * 20 + "\n  1  One\n  2  Two\n  3  Three\n  0  Back\n"
it = iter(["down", "select"]); first = out_of(sm.big_ask, "Select: ", text1, lambda: next(it), "L")[0]
it = iter(["select"]); again = out_of(sm.big_ask, "Select: ", text1.replace("  1  One", "  1  New\n  2  One").replace("  2  Two", "  4  Two"), lambda: next(it), "L")[0]
report("8b a menu that comes back stands on the line you chose, also when its list changed", (first, again) == ("2", "4"), (first, again))

# ---- a question that Enter would carry out, left with B
def act():
    sm.ask("Which one? (Enter = 1): "); hit.append("went on")
hit = []
real_items = sm.tools_items
sm.tools_items = lambda c, p: [("Backup all games", act)]
code, out = big("pick:MORE  >", "pick:MORE TOOLS", "pick:EVERY DAY", "pick:Backup all", "back", "select", "back", "back", "back", "back")
sm.tools_items = real_items
report("9 B there leaves the action: nothing is done", hit == [] and "nothing more was done" in out, (hit, out[-400:]))
os.environ.pop("SteamGameId")

# ---------------------------------------------------------------- Steam is not closed under Big Picture
os.environ["SteamTenfoot"] = "1"
report("10 Windows Big Picture counts as gaming mode, so Steam is never closed from there", steamsetup.in_gaming_mode("Windows"))
os.environ.pop("SteamTenfoot")
report("10b on the desktop it is not", not steamsetup.in_gaming_mode("Windows"))

# ---------------------------------------------------------------- the last save changes and the watcher's icon
sm.recent_file("PC").unlink(missing_ok=True)
tray = pcwatch.Tray(sm, "PC")
report("11a nothing known yet: the icon menu is as before, with two lines more at its end (16.0: What happened, 16.1: the panel)", [n for n, _ in tray.menu_lines("x")] == [0, 1, 2, 3, 4, 5, 6])
for n, (name, by, when) in enumerate((("Alpha", "PC", "2026-12-15T10:00:00"), ("Beta", "SteamDeck", "2026-12-15T11:20:00"), ("Tom & Jerry", "PC", "2026-12-14T09:00:00"), ("Old", "PC", "2026-12-01T09:00:00"))):
    sm.note_recent("PC", name, by, when)
sm.note_recent("PC", "Beta", "PC", "2026-12-01T00:00:00")   # an older record never replaces a newer one
lines = [t for n, t in tray.menu_lines("x") if n == 0]
report("11b the icon menu: the last three saves, newest first, when and on which device", len(lines) == 5 and "15/12 11:20" in lines[2] and "Beta" in lines[2] and "SteamDeck" in lines[2]
       and "Alpha" in lines[3] and "this PC" in lines[3] and "Tom && Jerry" in lines[4], lines)
tray.games = {"PS2 - BASLUS-21191-C1": ps2}
sm.note_recent("PC", ps2["Name"], "PC", "2026-12-15T12:00:00")
report("11c a game called by its code is shown by its name", "Crash Tag Team Racing" in tray.recent()[1], tray.recent())
sm.recent_file("PC").write_text("{ broken", encoding="utf-8")
report("11d a damaged record never stops the menu", tray.recent() == [])
write(str(saves / "Gamma"), "save.dat", "changed", 1700009999)
out_of(sm.cmd_backup, argparse.Namespace(game="Gamma", skip=[], platform=None, dry_run=False, force_nas=False), conf(), "Windows")
report("11e a backup is noted by itself", sm.load_recent("Desk") and sm.load_recent("Desk")[0][1] == "Gamma", sm.load_recent("Desk"))
print("\n".join(res))
