"""15.9.6 checks (TODO 14): editgame.py, one game's entry changed from the menu. What and why (made-up games, saves and NAS in a temporary folder):
1-2   Looking, Enter and "n" change nothing in Games.json. The screen says what is set.
3     A new save folder is written only after a yes, and a copy of the file is kept; the next backup there is a normal one: no conflict, the old
      save goes to Versions. Paths under the user's own folders are written so that they fit another user name.
4-5   A drive, the home folder, AppData, the backup folders and a path that is not whole are refused; a folder that is not there, is empty, belongs to
      another game or holds other files is said before the yes.
6     A game with several save places: only the chosen one changes.
7-8   Include / Exclude say how many files are left and which go; a rule that leaves none is refused.
9     The conflict policy, and back to the setting (the key goes, it is not written as a value).
10    Fewer versions: it says how many the next backup deletes, before the yes.
11    Program names: one list instead of Process, ProcessDX12 ...; the menu's own copy of the game knows it at once.
12    A game that an emulator's entry makes has no entry: said, nothing changed.
13    It is in the game menu (15, the last) and in gaming mode; B there changes nothing; no line is wider than gaming mode shows."""
import argparse, contextlib, io, json, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh, next_second
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work).resolve(); nas, local, home = w / "nas", w / "local", w / "home"; [p.mkdir() for p in (nas, local, home)]; res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:600]}".encode("ascii", "backslashreplace").decode())
def check(name, test):
    try: report(name, *test())
    except Exception as error: report(name, False, f"{type(error).__name__}: {error}")
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep
(home / "AppData" / "Roaming" / "Beta").mkdir(parents=True); (home / "AppData" / "Local").mkdir()
os.environ.update(USERPROFILE=str(home), HOME=str(home), APPDATA=str(home / "AppData" / "Roaming"), LOCALAPPDATA=str(home / "AppData" / "Local"))
P = "Windows" if sys.platform.startswith("win") else "Linux"; KEY = "Source" if P == "Windows" else "SourceLinux"
d = w / "PC"; shutil.copytree(progdir, d); fwd = lambda p: str(p).replace("\\", "/")
def put(folder, files, age=1):
    for n, text in files.items(): f = Path(folder) / n; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(text); os.utime(f, (time.time() - age * 86400,) * 2)
T1 = "0100000000000A00"; put(w / "s" / "Alpha", {"a.sav": "one", "b.cfg": "x", "sub/c.sav": "one"}, 5); put(w / "s" / "Two" / "A", {"a": "1"}); put(w / "s" / "Two" / "B", {"b": "1"}); put(w / "emu" / T1, {"slot": "1"}); put(w / "s" / "Gamma", {"g": "1"})
games = [{"Name": "Alpha", KEY: fwd(w / "s" / "Alpha"), "Process": "alpha.exe", "ProcessDX12": ["alpha12"]}, {"Name": "Gamma", KEY: fwd(w / "s" / "Gamma"), "Process": "gamma"},
         {"Name": "Two", "Locations": [{"Type": "Save", KEY: fwd(w / "s" / "Two" / "A")}, {"Type": "State", KEY: fwd(w / "s" / "Two" / "B")}]}, {"Name": "zEmu_Switch", "Switch" + KEY: fwd(w / "emu")}]
book = d / "Games.json"; book.write_text(json.dumps({"Settings": {"SharedConfig": False, "DeviceNames": {P: "PC"}, "BackupRoots": {P: fwd(nas)}, "FallbackRoots": {P: fwd(local)}, "KeepInStep": False}, "Games": games}, indent=4))
sm = load(d, "tedit"); quiet(sm); sm.make_windows_shortcut = lambda *a: None; config = sm.expand_games(sm.load_config(), P); sys.path.insert(0, str(d)); sys.modules["savemanager"] = sm; import editgame
G = lambda name: next(g for g in config["Games"] if g["Name"] == name); raw = lambda name: next(g for g in json.loads(book.read_text(encoding="utf-8"))["Games"] if g["Name"] == name)
widest = [""]
def edit(game, *answers):
    """The edit screen with these answers typed in; after them Enter. -> what it said."""
    left, out = list(answers), io.StringIO(); sm.ask = lambda prompt="": (print(prompt), left.pop(0) if left else "")[1]
    with contextlib.redirect_stdout(out): editgame.run(sm, config, P, argparse.Namespace(entry=G(game)))
    text = out.getvalue(); widest[0] = max([widest[0]] + [l for l in text.splitlines() if str(w) not in l and fwd(w) not in l], key=len); assert not left, left; return text
def backup(name): return sm.backup_game(G(name), config["Settings"], P, nas, "PC", False, False)
before = book.read_bytes()
def one(): t = edit("Alpha"); return all(x in t for x in ("Save folder on this device", "every file", "the setting", "alpha.exe, alpha12")) and book.read_bytes() == before, t
check("1 the screen says what is set, Enter leaves", one)
def two(): new = w / "new2"; put(new, {"a.sav": "2"}); edit("Alpha", "1", ""); edit("Alpha", "1", str(new), "n"); edit("Alpha", "2", "*.sav", ""); edit("Alpha", "4", "", "5", "x"); return book.read_bytes() == before, ""
check("2 Enter, n and something else at any question change nothing", two)
def three():
    backup("Alpha"); new = home / "AppData" / "Roaming" / "Alpha New"; put(new, {"a.sav": "played on", "b.cfg": "x", "sub/c.sav": "played on"}, 0); copies = len(list((d / "Backups" / "Games.json").glob("*"))) if (d / "Backups" / "Games.json").is_dir() else 0
    t = edit("Alpha", "1", f'"{new}"', "y"); wrote = raw("Alpha")[KEY]; got = backup("Alpha"); versions = [(p / "a.sav").read_text() for p in (nas / "Alpha" / "Versions").iterdir()]
    return "3 file(s) in it count" in t and (wrote.startswith("%APPDATA%") or P != "Windows") and got == "backed_up" and versions == ["one"] and (nas / "Alpha" / "Current" / "a.sav").read_text() == "played on" \
        and not sm.waiting_conflicts("PC") and len(list((d / "Backups" / "Games.json").glob("*"))) == copies + 1, (wrote, got, versions, t)
check("3 a new folder: written after a yes with a copy kept, and the next backup is a normal one", three)
def four():
    now = book.read_bytes(); said = [edit("Alpha", "1", str(p)) for p in (Path(w.anchor), home, home / "AppData" / "Roaming", home / "AppData", nas, nas / "Alpha", local, d / "State", "saves/here")]
    return all("Not possible" in t for t in said) and book.read_bytes() == now, [t.splitlines()[-9][:90] if "Not possible" not in t else "ok" for t in said]
check("4 a drive, home, AppData, a backup folder and half a path are refused", four)
def five():
    (w / "empty").mkdir(); put(w / "other", {"zzz.bin": "?"}); said = [" ".join(edit("Alpha", "1", str(p), "n").split()) for p in (w / "nowhere", w / "empty", w / "s" / "Gamma", w / "s", w / "other")]
    return "not there" in said[0] and "no files in it" in said[1] and "uses this place too: Gamma" in said[2] and "Gamma" in said[3] and "really the same game" in said[4], said
check("5 not there, empty, another game's folder, other files: said before the yes", five)
def six(): put(w / "newB", {"b": "2"}); edit("Two", "1", "2", str(w / "newB"), "y"); a, b = raw("Two")["Locations"]; return a[KEY] == fwd(w / "s" / "Two" / "A") and sm.same_path_key(b[KEY]) == sm.same_path_key(w / "newB") and G("Two")["Locations"][1] == b, (a, b)
check("6 one of two save places", six)
def seven(): t = edit("Alpha", "3", "*.cfg", "y"); return "3 now, 2 then" in t and "No longer backed up: b.cfg" in t and raw("Alpha")["Exclude"] == ["*.cfg"] == G("Alpha")["Exclude"], t
check("7 Exclude: how many are left and which go", seven)
def eight(): now = book.read_bytes(); t = edit("Alpha", "2", "*.nothing"); same = book.read_bytes() == now; edit("Alpha", "3", "-", "y"); return "no file would be left" in t and same and "Exclude" not in raw("Alpha"), t
check("8 a rule that leaves no file is refused; - takes the rule away", eight)
def nine(): edit("Alpha", "4", "3", "y"); one = raw("Alpha").get("ConflictPolicy"); edit("Alpha", "4", "1", "y"); return one == "Ask" and "ConflictPolicy" not in raw("Alpha"), one
check("9 the conflict policy, and back to the setting", nine)
def ten():
    for n in range(4): put(raw_folder(), {"a.sav": f"day {n}"}, 0); backup("Alpha"); next_second()
    there = len(list((nas / "Alpha" / "Versions").iterdir())); t = edit("Alpha", "5", "2", "y"); return f"DELETES the {there - 2} oldest" in " ".join(t.split()) and raw("Alpha")["VersionCount"] == 2 and len(list((nas / "Alpha" / "Versions").iterdir())) == there, t
raw_folder = lambda: Path(sm.expand_path(raw("Alpha")[KEY], config["Settings"], P))
check("10 fewer versions: what the next backup deletes is said first, and nothing goes by the change itself", ten)
def eleven(): t = edit("Alpha", "6", "C:/x/New Game.exe, gamma", "y"); e = raw("Alpha"); return e["Process"] == ["New Game.exe", "gamma"] and "ProcessDX12" not in e and "Another game has this name too: Gamma" in t and sm.process_names(G("Alpha")) == e["Process"], (e, t)
check("11 program names: one list, known at once, another game with that name is said", eleven)
def twelve(): now = book.read_bytes(); name = next(g["Name"] for g in config["Games"] if g.get("Virtual")); t = edit(name); return "no entry of its own" in t and book.read_bytes() == now, t
check("12 a game of an emulator's entry", twelve)
def thirteen():
    text = (d / "savemanager.py").read_text(encoding="utf-8"); menu = text[text.index("def game_menu("):text.index("def monitor_game(")]; return "15  Edit this game" in menu and menu.index("14  Get") < menu.index("15  Edit") < menu.index(" 0  Back") and "EDIT: SAVE FOLDER" in text and len(widest[0]) <= 88, widest
check("13 the last line of the game menu, in gaming mode too, and narrow enough for it", thirteen)
print("\n".join(res))
