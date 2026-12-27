"""15.9.1 checks of the menus and small faults (TODO 286, 292, 295, 301 and three faults). What and why (a made-up PC and Deck, a made-up NAS,
Steam and Quiver; no real save, Steam folder, NAS or Games.json):
1-7   Games.json written by another tool holds an accent as a code ("Pok\\u00e9mon"). The repair of pasted Windows paths doubled its backslash, and the
      save folder was gone. The code must stay; a pasted path must still be repaired, also one with a folder called u00ab1; a file that can be
      read as it is keeps every code. The copy from before is only made when something changed.
10-16 The shortcut "<game> - Original Save" in a backup folder was made once and opened the old place for ever after the save folder changed. It must
      be made again then, and only then (each one costs a second of PowerShell); one from before 15.9.1 that is right is left alone; one that
      could not be made is tried again. On Windows a real shortcut is made in the temporary folder and read back.
20-23 Every start asked the NAS about each backup folder, one by one. The listing must be read once, with the same games as result, also on a NAS
      whose games are in group folders, and a file that is no folder may not become a game.
30-41 NEEDS YOU says why: which device saved when, how long apart, and when the last common save was made. Only what files and records say: without
      a proof of the common save there is no date. Every question shows it; in gaming mode each screen fits 88 x 30 and the head of the
      comparison stays; a NAS that is off is waited for once.
50-58 The main menu has one line: "Everything OK", or how many things need you and which. It may not touch the NAS. A local backup that is only
      older than the NAS copy is not called waiting once a look at the NAS or a later save told so.
60-67 Q asks once when a backup made here is not on the NAS: send, back or leave. Never when nothing waits (then the NAS is not touched), never in
      gaming mode, never twice, and Enter only closes.
70-86 Games without a program name (Process): the watcher cannot see them. A name is proposed from the launch line, Steam, Quiver, the game's own
      folder, or what the watcher saw open while the save changed. Never a name of several games, never without a yes, all in one change of
      Games.json. The watcher itself only remembers, and only when exactly one unknown program fits."""
import argparse, contextlib, io, json, os, re, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from datetime import datetime
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work).resolve(); res = []; NS = argparse.Namespace
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:600]}")
def check(name, f):                                         # one that breaks is a FAIL, and the others go on
    try: ok, detail = f()
    except Exception as error: ok, detail = False, f"{error.__class__.__name__}: {error}"
    report(name, ok, detail)
fwd = lambda p: str(p).replace("\\", "/")
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep
home = w / "home"; home.mkdir()
for key, value in (("USERPROFILE", home), ("HOME", home), ("LOCALAPPDATA", home / "AppData/Local"), ("APPDATA", home / "AppData/Roaming")): os.environ[key] = str(value)
nas = w / "nas"; nas.mkdir(); D = {}
Y = datetime.now().year; at = lambda month, day, hour, minute, year=Y: datetime(year, month, day, hour, minute).timestamp()
NAMES = ["Alpha", "Bravo", "Charlie", "Delta", "Echo", "A Long Way Home - the complete and very special anniversary edition of the year"]
LONG = NAMES[-1]
for dev, plat in (("Deck", "SteamDeck"), ("PC", "Windows")):
    d = w / dev; shutil.copytree(progdir, d); (w / f"local{dev}").mkdir()
    (d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False, "DeviceName": dev, "KeepInStep": False, "QuiverFolder": fwd(w / "quiver"), "NasReachableSeconds": 5,
        "BackupRoots": {plat: fwd(nas)}, "FallbackRoots": {plat: fwd(w / f"local{dev}")}},
        "Games": [{"Name": n, "Source": fwd(w / "savePC" / n), "SourceSteamDeck": fwd(w / "saveDeck" / n), "Process": f"game{i}"} for i, n in enumerate(NAMES)]}))
    sm = load(d, "t1595" + dev); quiet(sm); sm.launched_by_steam = lambda: False; c = sm.load_config(); D[dev] = (sm, plat, c, c["Settings"], {g["Name"]: g for g in c["Games"]})
links = []                                                  # what make_windows_shortcut was asked for; a real one only in check 15
def fake_link(link, target):
    links.append((Path(link).name, str(target))); text = str(target).encode("utf-16-le"); Path(link).write_bytes(b"L\0" + (len(text) // 2).to_bytes(2, "little") + text)
real_link = D["PC"][0].make_windows_shortcut
for dev in D: D[dev][0].make_windows_shortcut = fake_link
def hush(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out): r = f(*a, **k)
    return r, out.getvalue()
sm, P, conf, st, G = D["PC"]; pc = sm.SCRIPT_DIR; sys.path.insert(0, str(pc)); book = pc / "Games.json"
for m in ("sendwaiting", "pcwatch", "instep", "quiver", "steamsetup", "saveread", "gameids"): sys.modules.pop(m, None)
import sendwaiting, pcwatch, instep, steamsetup
assert all(str(Path(m.__file__).resolve()).startswith(str(w)) for m in (sendwaiting, pcwatch, instep, steamsetup)) and str(pc).startswith(str(w)) and str(Path.home()) == str(home)
steam_files = []; steamsetup.shortcut_files = lambda s, p: [str(p) for p in steam_files]; steamsetup.current_profile_files = lambda paths, all_users=False: paths      # never this computer's Steam

# ---------------------------------------------------------------- 1-7 an accent written as a code
first = book.read_bytes(); B = chr(92)
def books(*paths, broken=False):
    """Games.json with these texts as save folders, exactly as they stand here; what load_config makes of them; the copies made."""
    shutil.rmtree(pc / "Backups" / "Games.json", ignore_errors=True)
    text = '{\n "Settings": {},\n "Games": [\n' + ",\n".join('  {\n   "Name": "G%d",\n   "Source": "%s"\n  }' % (n, p) for n, p in enumerate(paths)) + "\n ]\n}\n"
    book.write_bytes(text.encode()); before = book.read_bytes()
    games, said = hush(sm.load_config)
    return [g["Source"] for g in games["Games"]], book.read_bytes() == before, len(list((pc / "Backups" / "Games.json").glob("*"))) if (pc / "Backups" / "Games.json").is_dir() else 0
tool = r"C:\\Games\\Pok\u00e9mon\\saves"; folder = "C:\\Games\\Pok\u00e9mon\\saves"
check("1 a path another tool wrote with a code for the accent stays as it is", lambda: (lambda r: (r == ([folder], True, 0), r))(books(tool)))
check("2 the same when only the accent has a backslash, behind %APPDATA% and on a network folder",
      lambda: (lambda r: (r == (["%APPDATA%/Pok\u00e9mon", "\\\\nas\\Pok\u00e9mon"], True, 0), r))(books(r"%APPDATA%/Pok\u00e9mon", r"\\\\nas\\Pok\u00e9mon")))
check("3 next to a pasted path: that one is repaired, the accent stays", lambda: (lambda r: (r == ([folder, "D:\\Other\\Saves"], False, 1), r))(books(tool, r"D:\Other\Saves")))
check("4 a pasted folder called u00ab1 in a file that cannot be read: it is a folder", lambda: (lambda r: (r == (["C:\\u00ab1\\saves"], False, 1), r))(books(r"C:\u00ab1\saves")))
check("5 a file that can be read as it is keeps its codes, also where a pasted folder is possible", lambda: (lambda r: (r[1:] == (True, 0), r))(books(r"C:\u00ab1", tool)))
check("6 a pasted folder called temp or new is still repaired in a file that can be read (14.7.2)", lambda: (lambda r: (r == (["C:\\temp\\new"], False, 1), r))(books(r"C:\temp\new")))
check("7 a folder typed behind a tool's path: only that backslash is doubled", lambda: (lambda r: (r == ([folder + "\\Slot"], False, 1), r))(books(tool + r"\Slot")))
book.write_bytes(first)

# ---------------------------------------------------------------- 10-16 the shortcut to the save folder
spot = w / "helpers"; one, two = w / "savePC" / "old place", w / "savePC" / "old place 2"
for p in (one, two): p.mkdir(parents=True)
def helpers(source): links.clear(); sm.ensure_helpers({"Name": "Zeta"}, spot, "", str(source), "Windows"); return [Path(t).name for _, t in links]
lnk = spot / "Zeta - Original Save.lnk"
report("10 the shortcut is made, and not again while the save folder is the same", helpers(one) == ["old place"] and helpers(one) == [] and lnk.exists(), links)
report("11 another save folder in Games.json: it is made again for that one, once", helpers(two) == ["old place 2"] and helpers(two) == [], links)
def twelve():
    (pc / "State" / "shortcuts.json").unlink(missing_ok=True); right = helpers(two); wrong = helpers(one); return (right == [] and wrong == ["old place"], (right, wrong))
check("12 one from before 15.9.1 (no note): right = left alone, wrong = made again", twelve)
def thirteen():
    sm.make_windows_shortcut = lambda *a: links.append(("", str(a[1]))) or False; a, b = helpers(two), helpers(two); sm.make_windows_shortcut = fake_link; c = helpers(two)
    return a == b == c == ["old place 2"] and helpers(two) == [], (a, b, c)
check("13 when Windows could not make it, the next backup tries again", thirteen)
note = pc / "State" / "shortcuts.json"
report("14 the note is on this device only, nothing about it is in the backup folder", note.is_file() and not [p.name for p in spot.iterdir() if p.suffix == ".json"], [p.name for p in spot.iterdir()])
if sys.platform.startswith("win"):
    def fifteen():
        sm.make_windows_shortcut = lambda *a: links.append(("", str(a[1]))) or real_link(*a); lnk.unlink(); note.unlink(); a = helpers(one); note.unlink(); b = helpers(one); c = helpers(two); note.unlink(); e = helpers(two)
        return (a, b, c, e) == (["old place"], [], ["old place 2"], []), (a, b, c, e)
    check("15 a real Windows shortcut: what it opens is read from it, 'old place' is not 'old place 2'", fifteen); sm.make_windows_shortcut = fake_link
def deck_files():
    place = w / "helpersDeck"; out = []
    for source in (one, two, two): sm.ensure_helpers({"Name": "Zeta"}, place, "", str(source), "SteamDeck"); out.append((place / "Zeta - Original Save.desktop").read_text(encoding="utf-8"))
    return f"URL={one.as_uri()}\n" in out[0] and f"URL={two.as_uri()}\n" in out[1] and out[1] == out[2] and (place / "Backup Zeta.sh").is_file() and (place / "Restore Zeta.sh").is_file(), out[1]
check("16 the Deck's shortcut follows the save folder too", deck_files)

# ---------------------------------------------------------------- 20-23 loading the games
looks = {"nas": 0, "on": False}; real_stat = os.stat
def under(path):
    try: return os.path.normcase(os.path.abspath(os.fspath(path))).startswith(os.path.normcase(str(nas)))
    except (TypeError, ValueError): return False
def counted(path, *a, **k):
    if looks["on"] and under(path): looks["nas"] += 1
    return real_stat(path, *a, **k)
os.stat = counted
def heard(event, args):                                     # opening a file and listing a folder
    if looks["on"] and event in ("open", "os.scandir", "os.listdir") and args and isinstance(args[0], (str, os.PathLike)) and under(args[0]): looks["nas"] += 1
sys.addaudithook(heard)
def nas_looks(f, *a, **k):
    looks.update(nas=0, on=True)
    try: r = hush(f, *a, **k)
    finally: looks["on"] = False
    return r, looks["nas"]
cards = w / "cards"; cards.mkdir(); (cards / "Here.mcd").write_text("x")
def many():
    data = json.loads(first); data["Games"] = [{"Name": "Cards", "PerFileSource": fwd(cards), "PerFileGlob": "*.mcd", "PerFileLabel": "Duck"}]
    return sorted(g["Name"] for g in sm.expand_games(data, "Windows")["Games"])
for n in range(60): (nas / f"Duck - Card {n:02d}").mkdir(); (nas / f"Other {n}").mkdir()
(nas / "Duck - Not a folder").write_text("x"); want = sorted(["Duck - Here"] + [f"Duck - Card {n:02d}" for n in range(60)])
(got, _), asked = nas_looks(many)
report("20 the cards that are only on the NAS are listed as before", got == want, len(got))
report("21 with 120 folders there the NAS is asked a few times, not once per folder", asked < 15, asked)
for n in range(60): (nas / "Emu").mkdir(exist_ok=True); shutil.move(str(nas / f"Duck - Card {n:02d}"), str(nas / "Emu" / f"Duck - Card {n:02d}"))
(nas / sm.LAYOUT_FILE).write_text(json.dumps({"groups": [["Duck - ", "Emu"]]})); sm._LAYOUT_CACHE.clear(); (got, _), asked = nas_looks(many)
report("22 a NAS with group folders: the same games, still a few questions", got == want and asked < 20, (len(got), asked))
def plain_games(): return len(sm.expand_games(json.loads(first), "Windows")["Games"])
check("23 without such an entry the backup folders are not listed for it at all", lambda: (lambda r: (r[0][0] == len(NAMES) and r[1] < 10, r))(nas_looks(plain_games)))
for p in list(nas.iterdir()): shutil.rmtree(p) if p.is_dir() else p.unlink()
sm._LAYOUT_CACHE.clear()

# ---------------------------------------------------------------- 30-41 why a save waits
def save(dev, game, text, when):
    p = w / f"save{dev}" / game; shutil.rmtree(p, ignore_errors=True); p.mkdir(parents=True); (p / "slot").write_text(text); os.utime(p / "slot", (when, when))
def played(dev, game, online=True):
    s, plat, _, sett, games = D[dev]; real = s.reachable
    if not online: s.reachable = lambda p, *a, **k: False if Path(p) == nas or nas in Path(p).parents else real(p, *a, **k)
    try: return hush(s.post_game_backup, games[game], sett, plat, dev)[0]
    finally: s.reachable = real
def syncall(dev): s, plat, *_ = D[dev]; return hush(s.cmd_syncall, NS(yes=True, only="", skip="", preview=False), s.load_config(), plat)[1]
def both_changed(game):
    save("PC", game, "start", at(1, 14, 10, 12)); played("PC", game); syncall("Deck")
    save("Deck", game, "deck", at(1, 21, 9, 14)); played("Deck", game); save("PC", game, "pc", at(1, 20, 18, 2)); played("PC", game, False)
for g in ("Alpha", LONG): both_changed(g)
syncall("PC"); waiting = sm.waiting_conflicts("PC")
report("30 (the made-up conflict is there)", {"Alpha", LONG} <= set(waiting), waiting)
def answering(*answers):
    answers, asked = list(answers), []
    sm.ask = lambda prompt="": asked.append(prompt) or (answers.pop(0) if answers else "")
    return asked
flat = lambda text: " ".join(text.split())
WHY = "Both changed since the last common save (14 Jan 10:12): PC (this device) 20 Jan 18:02, Deck 21 Jan 09:14, 15 hours later."
def x_menu(): answering(""); return flat(hush(sm.choose_conflicts, sm.load_config(), P, ["Alpha"])[1])
check("31 the question of X says who saved when, how long apart, and since when they differ", lambda: (lambda t: (WHY in t, t))(x_menu()))
def menu14(): answering("14", "", "", "0"); return flat(hush(sm.game_menu, G["Alpha"], sm.load_config(), P)[1])
def x_width(): answering(""); rows = hush(sm.choose_conflicts, sm.load_config(), P, ["Alpha", LONG])[1].splitlines(); rows = rows[next(n for n, l in enumerate(rows) if "Both changed since" in l):][:3]; return max(map(len, rows)) <= 83 and "hours later" in " ".join(rows), rows
check("31b no line of the reason is wider than gaming mode's FULL MENU shows", x_width)
check("32 so does 'Get the other device's save now' in the game menu", lambda: (lambda t: (WHY in t, t[-500:]))(menu14()))
def launch(): seen = []; sm.prompt_choice = lambda title, message, labels: seen.append(message); hush(sm.pre_launch_check, G["Alpha"], st, P, "PC"); return flat(" ".join(seen))
def all_games(): seen = []; sm.prompt_choice = lambda title, message, labels: seen.append(message); hush(sm.cmd_syncall, NS(yes=False, only="Alpha", skip="", preview=False), sm.load_config(), P); return flat(" ".join(seen))
real_prompt = sm.prompt_choice
check("33 the question before a game starts too", lambda: (lambda t: (WHY in t, t))(launch())); check("34 and the one of Sync all", lambda: (lambda t: (WHY in t, t))(all_games())); sm.prompt_choice = real_prompt
def with_notes():
    f = sm.playtime_file("PC"); f.write_text(json.dumps({"Alpha": {"seconds": 1, "count": 3, "sessions": [["%d-01-10T10:00:00" % Y, 600], ["%d-01-16T10:00:00" % Y, 3600], ["%d-01-20T17:00:00" % Y, 3600]]}}))
    text = sm.conflict_why(G["Alpha"], st, P, "PC", None, nas); f.unlink(); return "Played here 2 times since then, 2 h 00 min." in text, text
check("35 the play time notes: only what was played since the common save", with_notes)
def no_proof():
    keep = sm.game_dir(w / "localPC", "Alpha"); shutil.move(str(keep / "Versions"), str(w / "aside")); sm.COMMON_SAVES.clear()
    text = sm.conflict_why(G["Alpha"], st, P, "PC", None, nas); shutil.move(str(w / "aside"), str(keep / "Versions")); sm.COMMON_SAVES.clear()
    return "last sync (its date is not on record)" in text and "14 Jan" not in text and "21 Jan 09:14" in text, text
check("36 no copy that proves the common save: no date is given for it", no_proof)
def no_base():
    data = sm.read_state("PC"); f = sm.state_file("PC"); f.write_text(json.dumps({k: v for k, v in data.items() if k != "Alpha"}))
    text = sm.conflict_why(G["Alpha"], st, P, "PC", None, None); f.write_text(json.dumps(data)); return text.startswith("No save they had in common is on record: PC (this device) 20 Jan 18:02.") and "Deck" not in text, text
check("37 never the same, and no answer of the NAS: only what is known here is said", no_base)
def reasons():
    out = {}; before = sm.load_conflicts("PC")["Alpha"]["why"]
    for why in (sm.OLDER_THAN_SHARED, sm.RESTORED_HERE, sm.PLACE_CAME_BACK, sm.CHOSEN_BEFORE, "laid out differently: looks like another game's save", "laid out differently: laid out differently (a is a file on one side)"):
        data = sm.load_conflicts("PC"); data["Alpha"]["why"] = why; sm.write_json_atomic(sm.conflicts_file("PC"), data); out[why] = sm.conflict_why(G["Alpha"], st, P, "PC", None, nas)
    data["Alpha"]["why"] = before; sm.write_json_atomic(sm.conflicts_file("PC"), data); t = list(out.values())
    return "older one than the shared" in t[0] and "put back here" in t[1] and "missing here for a while" in t[2] and "after you chose" in t[3] and "14 Jan" not in t[3] and "save here looks like another game's save:" in t[4] \
        and "save here is laid out differently (a is" in t[5] and all("20 Jan 18:02" in x and "Both changed" not in x for x in t) and "last common save is from 14 Jan 10:12" in t[0], t
check("38 a save that waits for another reason says that reason", reasons)
report("38b the words for dates and time between", hasattr(sm, "day_text") and sm.day_text(at(3, 5, 7, 8, 2020)) == "5 Mar 2020 07:08" and [sm.apart_text(s) for s in (30, 60, 3000, 5400, -7200, 86400 * 3)]
       == ["less than a minute", "1 minute", "50 minutes", "2 hours", "2 hours", "3 days"])
def screens(keys, away=False):
    real, size, tries = sm.reachable, sm.big_screen_size, []
    def reach(p, *a, **k): tries.append(str(p)) if Path(p) == nas else None; return False if away and Path(p) == nas else real(p, *a, **k)
    sm.reachable, sm.big_screen_size = reach, lambda: (sm.GAMING_COLS, sm.GAMING_ROWS)
    try: text = hush(sm.big_menu, sm.load_config(), P, keys)[1]
    finally: sm.reachable, sm.big_screen_size = real, size
    return [re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", part).rstrip().splitlines() for part in re.split(r"\x1b\[2J\x1b\[3J\x1b\[H|\x1b\[\?25l\x1b\[H", text)[1:]], tries
def gaming():
    seen, _ = screens(["pick:NEEDS YOU", "pick:WHY DO THESE", "back", "pick:CHOOSE: Alpha", "pick:DECIDE", "back", "pick:CHOOSE: A Long", "pick:DECIDE", "back", "back", "back"])
    flat_all = [flat(" ".join(s)) for s in seen]; first_list = next(s for s in seen if any("CHOOSE: Alpha" in l for l in s))
    fits = all(len(s) <= sm.GAMING_ROWS - 1 and all(len(l) <= sm.GAMING_COLS for l in s) for s in seen)
    return fits and any("CHOOSE: Alpha (PC 20 Jan 18:02, Deck 21 Jan 09:14)" in flat(l) for l in first_list) and any("CHOOSE: A Long Way Home" in l and l.rstrip().endswith("Deck 21 Jan 09:14)") for l in first_list) \
        and any("WHY DO THESE WAIT" in t and WHY in t and LONG in t for t in flat_all) and sum("CHANGED ON BOTH DEVICES" in t and WHY in t and "FROM DECK" in t and "Newest file" in t for t in flat_all) >= 2, (fits, first_list)
check("39 gaming mode: the list has both dates (a long name gives way), a page and the question say why, every screen fits 88 x 30", gaming)
def tall():
    real = sm.compare_lines; sm.compare_lines = lambda *a: ["  HEAD left   right", "  ----"] + [f"  fact {n}" for n in range(13)] + ["  => the end"]
    try: seen, _ = screens(["pick:NEEDS YOU", "pick:CHOOSE: Alpha", "pick:DECIDE", "back", "back", "back"])
    finally: sm.compare_lines = real
    page = next(s for s in seen if any("DECIDE LATER" in l for l in s)); text = flat(" ".join(page)); return "HEAD" in text and "=> the end" in text and WHY in text and len(page) <= sm.GAMING_ROWS - 1, page
check("40 a long comparison: its head, its end and the reason are all on the screen", tall)
def off():
    seen, tries = screens(["pick:NEEDS YOU", "pick:WHY DO THESE", "back", "back", "back"], away=True); first_list = next(s for s in seen if any("CHOOSE: Alpha" in l for l in s))
    return any("CHOOSE: Alpha (PC 20 Jan 18:02)" in flat(l) for l in first_list) and len([1 for t in tries]) <= 3, (first_list, tries)
check("41 the NAS is off: the date of this device is there, and NEEDS YOU waits for the NAS once", off)
def linked():
    entry = {"why": "played in more than one of them since they were the same", "copies": {"Eden": {"newest": "%d-01-20T18:02:00" % Y, "files": 1}, "Ryujinx": {"newest": "%d-01-21T09:14:00" % Y, "files": 1}}}
    instep.save_state(sm, "PC", {"groups": {"Zelda": {"digest": "x", "when": "%d-01-14T10:12:00" % Y}}, "waiting": {"Zelda": entry, "The Longest Zelda Game of Them All": entry}}); text = instep.reason(sm, "PC", "Zelda", entry)
    seen, _ = screens(["pick:NEEDS YOU", "back", "back"]); instep.state_file(sm, "PC").unlink()
    return text == "Played in more than one of them since they were the same (last the same on 14 Jan 10:12): Eden 20 Jan 18:02, Ryujinx 21 Jan 09:14, 15 hours apart." and any(
        "CHOOSE: Zelda (emulator or recomp) (Eden 20 Jan 18:02, Ryujinx 21 Jan 09:14)" in flat(l) for s in seen for l in s) and any("CHOOSE: The Longest" in l and l.endswith("(Eden 20 Jan 18:02, Ryujinx 21 Jan 09:14)") for s in seen for l in s), (text, seen[2:3])
check("42 linked emulators and recomps: the same, with the names of the programs", linked)

# ---------------------------------------------------------------- 50-58 one line on the main menu
def line(config=None): c = config or sm.load_config(); return sm.menu_needs(c, P, {**sm.waiting_conflicts("PC"), **sm.step_waiting("PC")}, sm.watcher_problems("PC"))
def fifty(): r = line(); return r[0].startswith(" NEEDS YOU: 2 things - 2 saves to choose (X)") and "not on the NAS" not in r[0] and len(r) == 2 and "Alpha" in r[1], r
check("50 two saves to choose: the number, what they are and their names; the same backups are not called waiting as well", fifty)
for g in ("Alpha", LONG): sm.note_conflict("PC", g, None); hush(sm.do_pull, G[g], st, P, "PC", sm.analyze_for_pull(G[g], st, P, "PC", nas)[1])
def set_time(root, game, text):                             # when that backup was made: two steps of this test may fall in one second, and Sync calls those equally old
    m = sm.game_dir(root, game) / "meta.json"; data = json.loads(m.read_text(encoding="utf-8")); old = data["last_backup"]; data["last_backup"] = text; m.write_text(json.dumps(data)); return old
LOCAL = w / "localPC"
check("51 nothing to do: Everything OK", lambda: (lambda r: (r == [" Everything OK"], r))(line()))
save("PC", "Bravo", "one", at(2, 1, 10, 0)); played("PC", "Bravo"); set_time(nas, "Bravo", "2026-01-01T10:00:00"); save("PC", "Bravo", "two", at(2, 2, 10, 0)); played("PC", "Bravo", False)
check("52 a backup made while the NAS was away is named, without touching the NAS", lambda: (lambda r: (r[0][0][0] == " NEEDS YOU: 1 thing - 1 backup not on the NAS yet (Y)" and "Bravo" in r[0][0][1] and r[1] == 0, r))(nas_looks(line)))
def older(game):                                            # sent straight to the NAS: the local folder stays behind, as before 15.8.1
    save("PC", game, "one", at(2, 1, 10, 0)); played("PC", game); set_time(LOCAL, game, "2025-01-01T10:00:00")
    save("PC", game, "two", at(2, 2, 10, 0)); hush(sm.backup_game, G[game], st, P, nas, "PC", False)
def fiftythree():
    older("Charlie"); a = line(); sm.recent_file("PC").unlink(); b = line(); hush(sm.cmd_sync, None, sm.load_config(), P); c = line()
    return "Charlie" not in " ".join(a) and "Charlie" in " ".join(b) and c == [" Everything OK"], (a, b, c)
check("53 a local backup that is only older: not named when a later save is known here; else until a Sync looked at the NAS", fiftythree)
def tie():
    save("PC", "Charlie", "three", at(2, 3, 10, 0)); played("PC", "Charlie", False); made = set_time(nas, "Charlie", "2026-01-01T10:00:00.100"); real = set_time(LOCAL, "Charlie", "2026-01-01T10:00:00.900")
    hush(sm.cmd_sync, None, sm.load_config(), P); sm.recent_file("PC").unlink(); a = line(); kept = sendwaiting.read_notes(sm, "PC").get("Charlie"); set_time(LOCAL, "Charlie", real); hush(sm.cmd_sync, None, sm.load_config(), P); b = line()
    return "Charlie" in " ".join(a) and not kept and b == [" Everything OK"] and (sm.game_dir(nas, "Charlie") / "Current" / "slot").read_text() == "three", (a, kept, b)
check("53b a backup from the same second as the NAS copy is left alone by Sync: it stays named, and is never noted as an old one", tie)
def fiftyfour():
    older("Delta"); sm.recent_file("PC").unlink(); a = line(); x = pcwatch.Watcher(sm, P, running=lambda: ({"none"}, set()), notice=lambda *n: None); found = x.waiting_here(nas); return "Delta" in " ".join(a) and not found and line() == [" Everything OK"], (a, found, line())
check("54 the watcher's look at the NAS settles it too", fiftyfour)
def fiftyfive():
    lock = pc / "State" / "PC-launch-Echo.lock"; lock.write_text("999999"); real = sm.pid_alive; sm.pid_alive = lambda pid: False; pcwatch.write_problems(sm, "PC", {"instep": {"text": "Something went wrong.", "when": "2026-01-02T03:04:05"}})
    sm.NEWER_PROGRAM["version"] = "99.1.0"; a = line(); real_version = sm.read_version; sm.read_version = lambda p: "99.1.0"; b = line()
    sm.read_version = real_version; sm.pid_alive = real; lock.unlink(); pcwatch.write_problems(sm, "PC", {}); sm.NEWER_PROGRAM["version"] = None
    return a[0] == " NEEDS YOU: 3 things - 1 last session not backed up, 1 watcher problem (X), version 99.1.0 is on the NAS (U installs it)" and any("Echo" in l for l in a) and any("Something went wrong" in l for l in a) and "start the program again" in b[0], (a, b)
check("55 a session that was not saved, a problem of the watcher and an upgrade are counted and named", fiftyfive)
set_time(nas, "Bravo", "2026-01-01T10:00:00"); save("PC", "Bravo", "three", at(2, 3, 10, 0)); played("PC", "Bravo", False)
def holiday(): c = sm.load_config(); c["Settings"]["HolidayMode"] = True; r = line(c); return r == [" Everything OK"], r
check("56 Holiday mode: backups stay here on purpose, so they are not a problem", holiday)
def shown():
    answering("q"); sm.LEAVING["asked"] = True; text = hush(sm.service_menu, sm.load_config(), P)[1]; sm.LEAVING["asked"] = False; rows = text.splitlines(); title = next(n for n, l in enumerate(rows) if "Game Save Manager v" in l)
    said = next(n for n, l in enumerate(rows) if l.startswith(" NEEDS YOU: 1 thing")); between = rows[said + 1:next(n for n, l in enumerate(rows) if l.startswith(" Every day"))]      # 16.0: right above the letters (the user, 2026-12-27)
    return rows[title + 1].startswith("====") and rows[said - 1] == "" and said > title + 2 and all(l.startswith(("   - ", "----")) or not l.strip() for l in between) and text.count("Bravo") <= 3 and text.count("NEEDS YOU") == 1, rows[title:said + 6]
check("57 it stands right above the letters, once", shown)
def parsed():
    data = {"A Plague Tale": {"why": "x"}}; lines = sm.menu_needs(sm.load_config(), P, data, {"k": {"text": "A Plague Tale could not be backed up.", "when": "2026-01-02T03:04:05"}})
    q = sm.read_question("\nSelect (number or letter): ", "\n====\n Game Save Manager v1\n====\n" + "\n".join(lines) + "\n\nPinned\n------\n  1  Some Game\n"); return [k for k, _ in q["options"]] == ["1"] and any("A Plague Tale" in l for l in q["lines"]), q
check("58 gaming mode's FULL MENU reads these lines as text, not as something to choose", parsed)

# ---------------------------------------------------------------- 60-67 Q
def leave(*answers, asked_before=False, away=False):
    sm.LEAVING["asked"] = asked_before; asked = answering(*answers); real = sm.reachable
    if away: sm.reachable = lambda p, *a, **k: False if Path(p) == nas else real(p, *a, **k)
    try: (code, text), touched = nas_looks(sm.service_menu, sm.load_config(), P)
    finally: sm.reachable = real
    return [q for q in asked if "S = send now" in q], len([q for q in asked if "Select" in q]), text, touched, code
on_nas = lambda g: (sm.game_dir(nas, g) / "Current" / "slot").read_text()
check("60 Q with a backup that waits: Enter closes and sends nothing", lambda: (lambda r: (len(r[0]) == 1 and r[1] == 1 and "Bravo" in r[2] and on_nas("Bravo") != "three" and r[4] == 0, r))(leave("q", "")))
check("61 B goes back to the menu, and the next Q does not ask again", lambda: (lambda r: (len(r[0]) == 1 and r[1] == 2, r))(leave("q", "b", "q")))
check("62 never twice in one run", lambda: (lambda r: (not r[0] and r[1] == 1, r))(leave("q", asked_before=True)))
check("63 the NAS does not answer: it closes without a question", lambda: (lambda r: (not r[0] and r[1] == 1, r))(leave("q", away=True)))
def pad(): sm.BIG_STATE["ask"] = lambda prompt: "q"; r = leave("q"); sm.BIG_STATE["ask"] = None; return not r[0], r
check("64 never in gaming mode, where B is Q", pad)
check("65 S sends it, then closes", lambda: (lambda r: (len(r[0]) == 1 and on_nas("Bravo") == "three" and r[1] == 1 and "sent to the NAS" in r[2] and line() == [" Everything OK"], r))(leave("q", "s")))
check("66 nothing waits: no question, and the NAS is not touched", lambda: (lambda r: (not r[0] and r[3] == 0, r[:2] + r[3:]))(leave("q")))
def stale():
    older("Echo"); sm.recent_file("PC").unlink(); r = leave("q"); return not r[0] and r[1] == 1 and line() == [" Everything OK"], (r, line())
check("67 only an older local backup: one look at the NAS, no question, and it is not looked at again", stale)

# ---------------------------------------------------------------- 70-86 games without a program name
sm.ask = lambda prompt="": ""
lib = w / "Games"; put = lambda *files: [(lib / f).parent.mkdir(parents=True, exist_ok=True) or (lib / f).write_text("x") for f in files]
put("Only One/save/s", "Only One/OnlyOne.exe", "Only One/unins000.exe", "Only One/UnityCrashHandler64.exe", "Only One/redist/vcredist_x64.exe",
    "Two Fit/data/save/s", "Two Fit/twofit.exe", "Two Fit/tools/mapeditor.exe", "Nobody Knows/save/s", "Nobody Knows/aaa.exe", "Nobody Knows/bbb.exe",
    "Big Engine/BE/Saved/s", "Big Engine/Big Engine.exe", "Big Engine/BE/Binaries/Win64/BE-Win64-Shipping.exe", "Emu Game/save/s", "Emu Game/retroarch.exe",
    "Shared A/save/s", "Shared A/engine.exe", "Shared B/save/s", "Shared B/engine.exe", "Taken/save/s", "Taken/knowngame.exe", "Known/save/s", "Known/knowngame.exe",
    "Too Deep/save/s", "Too Deep/a/b/c/d/deep.exe", "Collection/One/save/s", "Collection/Two/save/s", "Collection/other.exe", "Learned/save/s", "Learned/x.exe", "Learned/y.exe",
    "Steam Game/save/s", "Call Game/save/s", "Steam Emu/save/s", "Launcher Only/save/s", "Launcher Only/GameLauncher.exe")
stray = home / "AppData/Roaming/Stray/save/s"; stray.parent.mkdir(parents=True); stray.write_text("x"); (home / "AppData/Roaming/other.exe").write_text("x")
port = w / "quiver" / "Ports" / "Switch" / "PortGame"; (port / "save").mkdir(parents=True); (port / "save" / "s").write_text("x"); (port / "PortGame.exe").write_text("x"); (port / "extra.exe").write_text("x")
(port / "recomplauncher.json").write_text(json.dumps({"name": "Port Game", "start": {"program": ["PortGame.exe"]}, "saves": ["{install}/save"]}))
where = {"Two Fit": "data/save", "Big Engine": "BE/Saved", "Coll One": None, "Coll Two": None}
titles = ["Only One", "Two Fit", "Nobody Knows", "Big Engine", "Emu Game", "Shared A", "Shared B", "Taken", "Too Deep", "Learned", "Steam Game", "Call Game", "Steam Emu", "Launcher Only"]
entries = [{"Name": n, "Source": fwd(lib / n / where.get(n, "save"))} for n in titles] + [{"Name": "Known", "Source": fwd(lib / "Known/save"), "Process": "KnownGame"},
    {"Name": "Coll One", "Source": fwd(lib / "Collection/One/save")}, {"Name": "Coll Two", "Source": fwd(lib / "Collection/Two/save")}, {"Name": "Stray", "Source": fwd(stray.parent)},
    {"Name": "Port", "Source": fwd(port / "save")}, {"Name": "Not Here", "Source": fwd(lib / "nowhere")}]
data = json.loads(first); data["Games"] = entries; book.write_text(json.dumps(data))
vdf = w / "shortcuts.vdf"; short = lambda n, title, exe, options="": (0x00, str(n), [(0x01, "AppName", title), (0x01, "Exe", f'"{exe}"'), (0x01, "LaunchOptions", options)])
vdf.write_bytes(steamsetup.dump_vdf([(0x00, "shortcuts", [short(0, "Whatever it is called", "C:/Python/python.exe", '"C:/GSM/savemanager.py" launch "Steam Game" -- "D:/Far/Away/steamgame.exe" -windowed'),
    short(1, "Steam Emu", "D:/Emulation/eden.exe", '-g "D:/Roms/Switch/x.nsp"'), short(2, "launcher only", "D:/Far/Real.exe")])])); steam_files.append(vdf)
(pc / "Logs").mkdir(exist_ok=True); (pc / "Logs" / "launch-calls.log").write_text("01-01-2026 10:00:00  ['savemanager.py', 'launch', 'Call Game', '--', 'D:/Old/oldname.exe']\nrubbish [\n"
    "02-01-2026 10:00:00  ['savemanager.py', 'launch', '--force-nas', 'Call Game', '--', 'D:/New/CallGame.exe', '-x']\n03-01-2026 10:00:00  ['savemanager.py', 'launch', 'Not In The Book', '--', 'D:/z.exe']\n")
def ideas(): x = pcwatch.Watcher(sm, P); raw = sm.read_games_json()[0]; return {n: list(v) for n, v in pcwatch.name_ideas(sm, sm.expand_games(sm.load_config(), P), P, x, raw, [n for n in pcwatch.not_watched(x)]).items()}
found = {}
try: found = ideas()
except Exception as error: report("70 the proposals can be made", False, repr(error))
is_ = lambda n, *want: found.get(n) == list(want)
report("70 the only program in the game's own folder; uninstaller, crash handler and redist do not count", is_("Only One", "onlyone"), found.get("Only One"))
report("71 more programs: the one that is called like the game; none is, then nothing", is_("Two Fit", "twofit") and is_("Nobody Knows"), (found.get("Two Fit"), found.get("Nobody Knows")))
report("72 Unreal: the program that runs, not the small one that starts it", is_("Big Engine", "be-win64-shipping"), found.get("Big Engine"))
report("73 never a name of several games: an emulator, one that another game has, one for two games", all(is_(n) for n in ("Emu Game", "Taken", "Shared A", "Shared B", "Steam Emu")), {n: found.get(n) for n in ("Emu Game", "Taken", "Shared A", "Shared B", "Steam Emu")})
no, yes = "retroarch dolphin dolphin-emu python python3.11 pythonw java javaw steam explorer eden pcsx2-qt xenia_canary unins000 vc_redist.x64".split(), "witcher3 hollow_knight steamworld eldenring javelin".split()
report("73b the names that belong to several games, whatever proposes them", not any(map(pcwatch.can_be_the_game, no)) and all(map(pcwatch.can_be_the_game, yes)), [n for n in no if pcwatch.can_be_the_game(n)] + [n for n in yes if not pcwatch.can_be_the_game(n)])
report("74 the search stays in the game's own folder and not too deep: no shared folder, no AppData", all(is_(n) for n in ("Too Deep", "Coll One", "Coll Two", "Stray")), {n: found.get(n) for n in ("Too Deep", "Coll One", "Coll Two", "Stray")})
report("75 Steam: the program behind the launch line, or the shortcut with the same name; a launcher beside the save is no proposal", is_("Steam Game", "steamgame") and is_("Launcher Only", "real"), (found.get("Steam Game"), found.get("Launcher Only")))
report("76 the launch line that was used last", is_("Call Game", "callgame"), found.get("Call Game"))
report("77 the port in the Quiver library", is_("Port", "portgame"), found.get("Port")); report("77b a game that is not here is not asked about", "Not Here" not in found and "Known" not in found, sorted(found))

def names(*answers, config=None):
    asked = answering(*answers); shutil.rmtree(pc / "Backups" / "Games.json", ignore_errors=True); before = book.read_bytes(); c = config if config is not None else sm.expand_games(sm.load_config(), P)
    code, text = hush(pcwatch.run, sm, c, P, NS(names=True)); copies = list((pc / "Backups" / "Games.json").glob("*")) if (pc / "Backups" / "Games.json").is_dir() else []
    return {g["Name"]: g["Process"] for g in json.loads(book.read_text(encoding="utf-8"))["Games"] if g.get("Process")}, len(copies), asked, text, book.read_bytes() == before, c
check("78 Enter at every question: nothing is written, no copy is made", lambda: (lambda r: (r[4] and r[1] == 0 and len(r[2]) == 8 and "no game" in r[2][-1] and "Nothing was changed" in r[3], r[:3] + (r[3][-300:],)))(names()))
check("79 a yes to a game and no to the last question: nothing is written", lambda: (lambda r: (r[4] and r[1] == 0 and "[y/N]" in r[2][-2] and "no game" in r[2][-1], r[:3]))(names("1", "1", "0", "")))
def writes():                                               # asked from A to Z: Big Engine, Call Game, Launcher Only, Only One
    got = names("1", "", "", "1", "0", "y"); wrote = {n: p for n, p in got[0].items() if n != "Known"}; games = {g["Name"]: g.get("Process") for g in got[5]["Games"]}
    return len(wrote) == 2 and got[1] == 1 and wrote.get("Only One") == "OnlyOne" and "Two Fit" not in wrote and wrote.get("Big Engine") == "BE-Win64-Shipping" and games["Only One"] == "OnlyOne", (wrote, got[1], got[2])
check("80 yes: all answers in one change with one copy from before, written as on the disk, and the menu knows them", writes)
check("81 a game that has a name is not asked about again", lambda: (lambda r: (len(r[2]) == 6 and "Only One" not in r[3], r[2]))(names()))
def said(): text = names()[3]; q = sm.read_question("\nIs this its program? Its number = yes, Enter = leave it: ", "\nCall Game   (game 1 of 5 with a proposal)\n\n 1  CallGame   (it was started with D:/New/CallGame.exe)\n 0  stop asking\n")
said_ = lambda: (lambda text, q: ("No program found for" in text and "Nobody Knows" in text and [k for k, _ in q["options"]] == ["1", "0", ""] and q["back"] == "" and not q["typing"], (text[-400:], q)))(names()[3],
    sm.read_question("\nIs this its program? Its number = yes, Enter = leave it: ", "\nCall Game   (game 1 of 5 with a proposal)\n\n 1  CallGame   (it was started with D:/New/CallGame.exe)\n 0  stop asking\n"))
check("82 what could not be found is named; with a controller the proposals are lines, and B leaves the game as it is", said_)

# what the watcher remembers
class Clock: now = 1_900_000_000.0
near, notices = [], []; x = None
def minute(*programs, saved=None):
    near[:] = [str(p) for p in programs]
    if saved: Clock.now += 1; os.utime(lib / saved, (Clock.now, Clock.now))
    Clock.now += 61; hush(x.look); return pcwatch.remembered_programs(sm, "PC")
def learned():
    global x
    x = pcwatch.Watcher(sm, P, running=lambda: ({"none"}, set()), clock=lambda: Clock.now, notice=lambda t, m: notices.append(m), files=lambda: list(near)); x.next_fetch = float("inf"); before = book.read_bytes()
    s, a, b = "Learned/save/s", lib / "Learned/x.exe", lib / "Learned/y.exe"
    one = minute(a), minute(a, w / "elsewhere/z.exe", lib / "Known/knowngame.exe", saved=s)                            # open, then the save changed
    two = minute(); three = minute(saved="Nobody Knows/save/s"); four = minute(lib / "Nobody Knows/aaa.exe", lib / "Nobody Knows/bbb.exe"), minute(lib / "Nobody Knows/aaa.exe", lib / "Nobody Knows/bbb.exe", saved="Nobody Knows/save/s")
    five = minute(lib / "Too Deep/a/deep.exe"), minute(saved="Too Deep/save/s")                                       # it saved while it closed
    ok = one[0] == {} and set(one[1]) == {"Learned"} and list(one[1]["Learned"]) == ["x"] and two == three == four[1] == one[1] and list(five[1].get("Too Deep", {})) == ["deep"] and book.read_bytes() == before and not notices
    return ok, (one, four[1], five[1], notices)
check("83 the watcher remembers the one unknown program in the game's folder that was open while its save changed; two, or one elsewhere, say nothing; Games.json stays", learned)
check("84 what it remembered is proposed", lambda: (lambda f: (f["Learned"] == ["x"] and f["Too Deep"] == ["deep"], (f["Learned"], f["Too Deep"])))(ideas()))
def second(): minute(lib / "Learned/y.exe"); minute(lib / "Learned/y.exe", saved="Learned/save/s"); r = ideas()["Learned"]; return r == [] and len(pcwatch.remembered_programs(sm, "PC")["Learned"]) == 2, r
check("85 later another program fits as well: then nothing is proposed", second)
def lines(): text = hush(pcwatch.show_status, sm, sm.load_config(), P, "PC")[1]; labels = [l for l, _ in sm.tools_items(sm.load_config(), P)]; deck = [l for l, _ in D["Deck"][0].tools_items(D["Deck"][2], "SteamDeck")]; return "pcwatch --names" in text and "Known" not in text and all(any(a.startswith("Find moved") and b.startswith("Games the watcher cannot see") for a, b in zip(l, l[1:])) for l in (labels, deck)), (text, labels[-1])
check("86 pcwatch --status says how many and what to do; its line in More tools keeps its place on both devices", lines)
def deck_paths():
    proc = w / "proc"
    for n, words in ((1, ["/usr/bin/python3", "/x/proton", "run", "Z:\\home\\deck\\Games\\Foo\\foo.exe"]), (2, ["/opt/bar/bar.x86_64", "-w"]), (3, ["/usr/bin/python3", "/gsm/savemanager.py", "launch", "Foo", "--", "/a/b.exe"])):
        (proc / str(n)).mkdir(parents=True); (proc / str(n) / "cmdline").write_bytes(b"\0".join(t.encode() for t in words) + b"\0")
    r = pcwatch.program_files(proc); return "/home/deck/Games/Foo/foo.exe" in r and "/opt/bar/bar.x86_64" in r and "/a/b.exe" not in r, r
check("87 the Deck: where an open program is, also a Windows program under Proton", deck_paths)
if sys.platform.startswith("win"): check("88 Windows: this Python is in the list of open programs, with its folder", lambda: (lambda r: (any(os.path.normcase(p).endswith(os.path.normcase(os.sep + Path(sys.executable).name)) for p in r), len(r)))(pcwatch.program_files()))
print("\n".join(res))
