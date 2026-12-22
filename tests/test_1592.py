"""15.9.0 checks of the health check (healthcheck.py). What and why (one made-up PC, a made-up NAS, Deck and Steam; no real save, Steam folder or NAS):
1-9   On 2026-12-22 it said "7 game(s) saved locally are not on the NAS yet" while nothing waited: every difference counted, also a local backup
      that was only older than the NAS copy. Now the rule of the PC watcher and the Deck's timer decides (sendwaiting.py). A backup that Sync
      would send must still be named: played offline, gone from the NAS, or chosen with "keep mine". A save that waits for a choice is named
      as that. A NAS that goes away while looking means "not checked", never "not on the NAS". The dashboard says the same as the health check.
10-17 The check took about 50 seconds, mostly the NAS. Every NAS folder may be asked once, several at a time; nothing may be asked folder after
      folder; the parts stay in the same order on the screen, and an upload marker or an unreadable folder is still seen, also on a NAS whose
      games are in group folders. Verify looks for the backups the same way, only for the games you named, and still finds a changed copy.
13b-c, 18-19b  Found by an attack on this part: a NAS that does not answer for a second made games "not on the NAS yet"; "everything is on the NAS" was
      said while folders could not be read; folders Windows or the NAS keeps for itself were called backups; and a NAS that was put back to an older
      state was "everything is on the NAS" while the newest save was only here (Sync all then fetches the old one). A save the Deck made offline, with
      an old backup date, must not be called that.
20-32 TODO 32: games whose save Steam Cloud keeps too are named, as information. Only certain ones: installed, cloud on, the file that Steam lists
      is there and is backed up, the profile logged in last. Many games are one line. Nothing is changed. A Steam file that is cut off or
      damaged may cost a name, never the check.
40-50 TODO 180 / 183: PS1 cards per game on one device and the shared card on the other; one GameCube game under USA here and EUR there. Only by
      the names and records on the NAS: with a doubt nothing is said, and the line goes away when it is put right.
52-57 Found by the same attack: the time of a BACKUP decided which card a device uses, and one "Back up all" sends today's card and a shared card of
      2024 together, so the PC was said to use the shared card. Now the time the game saved it decides. A computer you no longer have, a record that
      is cut off, Versions that cannot be read and a card not saved for half a year may not lead to a warning either."""
import argparse, builtins, contextlib, hashlib, io, json, os, shutil, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work).resolve(); res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:600]}")
fwd = lambda p: str(p).replace("\\", "/")
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep
home = w / "home"; home.mkdir()                             # Steam Cloud's places are looked for in a made-up user folder
for key, value in (("USERPROFILE", home), ("HOME", home), ("LOCALAPPDATA", home / "AppData/Local"), ("APPDATA", home / "AppData/Roaming"), ("ProgramData", home / "ProgramData"),
                   ("XDG_DATA_HOME", home / ".local/share"), ("XDG_CONFIG_HOME", home / ".config")): os.environ[key] = str(value)
os.environ.pop("OneDrive", None)
nas, local, saves, d = w / "nas", w / "local", w / "saves", w / "PC"
nas.mkdir(); local.mkdir(); shutil.copytree(progdir, d)
NAMES = ["Direct", "Waits", "Gone", "Hollow", "Choice", "Mine", "Same"]
st = {"BackupRoots": {"Windows": fwd(nas)}, "FallbackRoots": {"Windows": fwd(local)}, "DeviceNames": {"Windows": "PC", "SteamDeck": "Deck"}, "SharedConfig": False, "KeepInStep": False}
def games_file(games): (d / "Games.json").write_text(json.dumps({"Settings": st, "Games": games}, indent=1))
games_file([{"Name": n, "Source": fwd(saves / n)} for n in NAMES])
sm = load(d, "t1592"); quiet(sm); sys.path.insert(0, str(d))
for m in ("healthcheck", "steamsetup", "sendwaiting", "gameids"): sys.modules.pop(m, None)
import healthcheck, steamsetup, sendwaiting
assert healthcheck.__file__.lower().startswith(str(w).lower()) and str(sm.SCRIPT_DIR).startswith(str(w)) and str(Path.home()) == str(home)
steam_files = []; steamsetup.shortcut_files = lambda s, p: [str(p) for p in steam_files]      # never the Steam of this computer
real_which = shutil.which; shutil.which = lambda name, *a, **k: None if name == "tailscale" else real_which(name, *a, **k)
conf = lambda plat="Windows": sm.expand_games(sm.load_config(), plat)
def out(f, *a):
    text = io.StringIO()
    with contextlib.redirect_stdout(text): r = f(*a)
    return r, text.getvalue()
def tree(root): return {p.relative_to(root).as_posix(): hashlib.md5(p.read_bytes()).hexdigest() for p in sorted(root.rglob("*")) if p.is_file()}

# ---------------------------------------------------------------- 1 what waits
def save(name, text, age): f = saves / name / "s"; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(text); os.utime(f, (time.time() - age,) * 2)
game = lambda n: next(g for g in conf()["Games"] if g["Name"] == n)
def backup(n, root): return sm.backup_one_game(game(n), st, "Windows", root, "PC", False, root == local, quiet=True)
def dated(root, n, seconds):                                # instead of waiting: this backup was made then
    m = root / n / "meta.json"; data = json.loads(m.read_text()); data["last_backup"] = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() + seconds)); m.write_text(json.dumps(data))
for n in NAMES:
    save(n, "start", 9000); backup(n, local); backup(n, nas); dated(local, n, -5000); dated(nas, n, -5000)
save("Direct", "newer", 3000); backup("Direct", nas); dated(nas, "Direct", -3000)            # straight to the NAS: the local folder stays behind
for n in ("Waits", "Choice", "Mine"): save(n, "offline", 2000); backup(n, local); dated(local, n, -2000)
shutil.rmtree(nas / "Gone"); shutil.rmtree(nas / "Hollow" / "Current")
sm.note_conflict("PC", "Choice", "both changed (Deck and this device)"); sm.keep_mine("PC", "Mine"); dated(nas, "Mine", -1000)      # the NAS copy is newer, but you chose yours
got = out(healthcheck.pending_uploads, sm, conf(), "Windows")[0]
report("1 the save that went straight to the NAS is not called waiting", "Direct" not in got and "Same" not in got, got)
report("2 played offline, gone from the NAS, an empty NAS folder, chosen with keep mine: all named", got == ["Gone", "Hollow", "Mine", "Waits"], got)
rule = sendwaiting.waiting(sm, st, "Windows", "PC", nas)
report("3 all that the PC watcher and the Deck's timer would send is in it", rule and set(rule) <= set(got) and "Direct" not in rule, (rule, got))
text = out(healthcheck.check_pending, sm, conf(), "Windows")[1]
report("4 the health check gives the right number, and names the save that waits for you as that", "4 game(s) saved locally are not on the NAS yet" in text and "1 save(s) changed in two places and wait for your choice" in text
       and "Choice" in text.split("changed in two places")[1] and "Direct" not in text, text)
text = out(healthcheck.dashboard, sm, conf(), "Windows")[1].split("Uploads still waiting")[1].split("Most recent")[0]
report("5 the dashboard names the same games", [l.split("]  ")[1].split(" is saved")[0] for l in text.splitlines() if "is saved locally" in l] == got, text)
real = sm.reachable; asked = []; now = conf()
def leaves(path, *a, **k): asked.append(1) if Path(path) == nas else None; return real(path, *a, **k) and not (Path(path) == nas and len(asked) > 1)
sm.reachable = leaves
try: gone = out(healthcheck.pending_uploads, sm, now, "Windows")[0]
finally: sm.reachable = real
report("6 a NAS that goes away while looking: not checked, not 'waiting'", gone is None and len(asked) > 1, (gone, len(asked)))
out(sm.cmd_sync, argparse.Namespace(), conf(), "Windows")
left = out(healthcheck.pending_uploads, sm, conf(), "Windows")[0]
report("7 Sync sends exactly those: afterwards nothing is named", left == [], left)
text = out(healthcheck.check_pending, sm, conf(), "Windows")[1]
report("8 and it says that everything is on the NAS", "Everything saved locally is on the NAS" in text and "[WARN]" not in text, text)
report("9 the NAS still holds the newer save", (nas / "Direct" / "Current" / "s").read_text() == "newer")

# ---------------------------------------------------------------- 10 how often the NAS is asked
MANY = 60
for i in range(MANY):
    f = nas / f"Many {i:02}"; (f / "Current").mkdir(parents=True); (f / "meta.json").write_text(json.dumps({"digest": "x", "last_backup": "2026-01-01T00:00:00", "last_device": "Deck"}))
old = nas / "Many 07" / sm.PUSH_MARKER; old.write_text("{}"); os.utime(old, (time.time() - 9000,) * 2)
(nas / "Many 08" / sm.PUSH_MARKER).write_text("{}"); (nas / "loose file.txt").write_text("x")
calls, main = [], threading.main_thread()
def counted(kind, real):
    def ask(path=".", *a, **k):
        if isinstance(path, (str, os.PathLike)) and str(path).startswith(str(nas)): calls.append((kind, str(path), threading.current_thread() is main))
        return real(path, *a, **k)
    return ask
def watch(f, *a):
    calls.clear(); keep = os.stat, os.scandir, os.listdir, builtins.open, io.open
    os.stat, os.scandir, os.listdir = counted("stat", os.stat), counted("scandir", os.scandir), counted("listdir", os.listdir); builtins.open = counted("open", builtins.open)
    try: return out(f, *a)[1]
    finally: os.stat, os.scandir, os.listdir, builtins.open, io.open = keep
text = watch(healthcheck.check_pending, sm, conf(), "Windows")
one_by_one = [c for c in calls if c[2] and "Many" in c[1]]; many = [c for c in calls if "Many" in c[1]]
report("10 nothing is asked folder after folder", not one_by_one, (len(one_by_one), one_by_one[:3]))
report("11 no more than two questions per NAS folder in this check, and no record of a game that does not wait", len(many) <= 2 * MANY + 2 and not [c for c in many if c[0] == "open"], len(many))
report("12 an old upload marker is still seen, a fresh one and a loose file are not", "1 upload(s) look stuck" in text and "Many 07" in text and "Many 08" not in text and "loose" not in text, text)
real_scan = os.scandir
def shut(path=".", *a, **k):
    if str(path).endswith("Many 09"): raise PermissionError("closed")
    return real_scan(path, *a, **k)
(local / "Many 09" / "Current").mkdir(parents=True); (local / "Many 09" / "meta.json").write_text(json.dumps({"digest": "y", "last_backup": "2026-05-01T00:00:00"})); os.scandir = shut
try: text = out(healthcheck.check_pending, sm, conf(), "Windows")[1]
finally: os.scandir = real_scan
report("13 a NAS folder that cannot be read is said to be that, not 'not on the NAS yet'", "1 backup folder(s) on the NAS could not be read" in text and "are not on the NAS yet" not in text and "Everything saved locally" not in text, text)
shutil.rmtree(local / "Many 09")
def away(path=".", *a, **k):
    if Path(str(path)).parent == nas and Path(str(path)).name in ("Same", "Direct"): raise FileNotFoundError(2, "The network path was not found")
    if Path(str(path)).name in ("System Volume Information", "$RECYCLE.BIN"): raise PermissionError(13, "closed")
    return real_scan(path, *a, **k)
now = conf(); os.scandir = away
try: text, dash = out(healthcheck.check_pending, sm, now, "Windows")[1], out(healthcheck.dashboard, sm, now, "Windows")[1]
finally: os.scandir = real_scan
report("13b a NAS that does not answer for a second: these folders are unknown, not 'not on the NAS yet', and not 'everything is there' (the dashboard too)", "2 backup folder(s) on the NAS could not be read" in text
       and "not on the NAS yet" not in text + dash and "Everything saved locally" not in text and "Nothing waiting, as far as could be seen" in dash, (text, dash.split("Uploads still")[-1][:200]))
for name in ("System Volume Information", "$RECYCLE.BIN"): (nas / name).mkdir()
os.scandir = lambda path=".", *a, **k: real_scan(path, *a, **k) if Path(str(path)).name in ("Same", "Direct") else away(path, *a, **k)
try: text = out(healthcheck.check_pending, sm, now, "Windows")[1]
finally: os.scandir = real_scan
for name in ("System Volume Information", "$RECYCLE.BIN"): (nas / name).rmdir()
report("13c folders that Windows or the NAS keeps for itself are not called backups", "could not be read" not in text and "Everything saved locally is on the NAS" in text, text)
text = watch(healthcheck.health, sm, conf(), "Windows")
listed = [c for c in calls if "Many" in c[1]]
heads = [a for a, b in zip(text.splitlines(), text.splitlines()[1:]) if b and set(b) == {"-"}]
known = ["Games.json", "Settings", "Tailscale and the NAS", "Uploads and markers", "Steam shortcuts", "Switch and categories", "PC watcher and RomM", "The program"]
report("14 the whole health check: one question per NAS folder, the parts in the same order, no crash", len(listed) == MANY and [h for h in heads if h in known] == known and "crashed" not in text, (len(listed), heads, [l for l in text.splitlines() if "crash" in l]))
sm.ask = lambda prompt: "many 1"; f = nas / "Many 11"; (f / "Current" / "s").write_text("x")
(f / "meta.json").write_text(json.dumps({"digest": sm.folder_digest(sm.list_files(f / "Current", [], []))}))
text = watch(healthcheck.verify, sm, conf(), "Windows"); looked = [c for c in calls if c[1].endswith("Current") and c[0] == "stat" and Path(c[1]).parent.parent == nas]
report("15 Verify: only the games you named, and the search is not one after another", "Checking 10 backup(s)" in text and not [c for c in looked if "Many 1" not in c[1]] and len([c for c in looked if not c[2]]) == 10, (looked[:4], text))
report("16 and it still finds the copies that do not match, and only those", text.count("files differ from the fingerprint") == 9 and "Many 11:" not in text, text)
layout = sm.layout_file(nas); layout.parent.mkdir(parents=True, exist_ok=True); layout.write_text(json.dumps({"groups": [["Many ", "Emu/Many"], ["Wai", "Emu/W"]]})); sm._LAYOUT_CACHE.clear()
for f in [f for f in nas.iterdir() if f.name.startswith(("Many ", "Waits"))]:
    target = sm.game_dir(nas, "x").parent / ("Emu/Many" if f.name.startswith("Many") else "Emu/W"); target.mkdir(parents=True, exist_ok=True); shutil.move(str(f), str(target / f.name))
text = watch(healthcheck.health, sm, conf(), "Windows"); listed = [c for c in calls if "Many " in c[1]]
report("17 a NAS with group folders: the marker in one is seen, nothing is called waiting, one question per folder", "Everything saved locally is on the NAS" in text and "Many 07" in text and "Many 08" not in text
       and len([c for c in listed if c[0] == "scandir"]) == MANY and not [c for c in listed if c[2]], (len(listed), text))
layout.unlink(); sm._LAYOUT_CACHE.clear(); shutil.rmtree(nas / "Emu")
out(sm.cmd_sync, argparse.Namespace(), conf(), "Windows"); shutil.copytree(nas / "Same", w / "snapshot"); save("Same", "newest", 500); backup("Same", local); backup("Same", nas); shutil.rmtree(nas / "Same"); shutil.copytree(w / "snapshot", nas / "Same")
text = out(healthcheck.check_pending, sm, conf(), "Windows")[1]
report("18 the NAS was put back to an older state: said, and not 'everything is on the NAS'", "1 save(s) on the NAS are older than what this device had sent before" in text and "Same." in text and "Everything saved" not in text, text)
out(sm.cmd_syncall, argparse.Namespace(yes=True, only="Same", skip="", preview=False), conf(), "Windows")
kept = [(p / "s").read_text() for root in (nas, local) for p in (root / "Same" / "Versions").glob("*PreRestore*")]
report("19 what it says is so: Sync all fetches the older save and keeps the one here as a Pre-restore copy", (saves / "Same" / "s").read_text() == "start" and "newest" in kept, kept)
m = nas / "Direct" / "meta.json"; whole = m.read_text(); mine = json.loads(whole); ago = lambda seconds: time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - seconds))
m.write_text(json.dumps(dict(mine, digest="deck", last_device="Deck", last_backup=ago(90000), newest_save_time=ago(5)))); text = out(healthcheck.check_pending, sm, conf(), "Windows")[1]; m.write_text(whole)
report("19b a newer save that the Deck made offline (an old backup date) is not called older", "older than" not in text and "Everything saved locally is on the NAS" in text, text)

# ---------------------------------------------------------------- 20 Steam Cloud
cloud = getattr(healthcheck, "check_steam_cloud", None); said = lambda plat="Windows": out(cloud, sm, conf(plat), plat)[1] if cloud else ""
report("20 without Steam nothing is said about its cloud", cloud and said() == "" and "Steam Cloud" not in text, said())
steam, lib2 = w / "Steam", w / "Games drive"; base = 76561197960265728; me = steam / "userdata" / "222"
def vdf(data, deep=0): return "".join(f'{chr(9) * deep}"{k}"' + (f"\n{chr(9) * deep}{{\n{vdf(v, deep + 1)}{chr(9) * deep}}}\n" if isinstance(v, dict) else f'\t\t"{v}"\n') for k, v in data.items())
def put(path, data): path.parent.mkdir(parents=True, exist_ok=True); path.write_text(vdf(data) if isinstance(data, dict) else data, encoding="utf-8")
for account in ("111", "222"): put(steam / "userdata" / account / "config" / "shortcuts.vdf", "x"); steam_files.append(steam / "userdata" / account / "config" / "shortcuts.vdf")
put(steam / "config" / "loginusers.vdf", {"users": {str(base + 111): {"MostRecent": "0", "Timestamp": "9"}, str(base + 222): {"MostRecent": "1", "Timestamp": "4"}}})
put(steam / "steamapps" / "libraryfolders.vdf", {"libraryfolders": {"0": {"path": str(steam).replace("\\", "\\\\")}, "1": {"path": str(lib2).replace("\\", "\\\\")}}})
low, docs = home / "AppData/LocalLow", home / "Documents"; rows = []
def steam_game(appid, name, source, listed, where=steam, installed=True, account=me, **more):
    """listed: {name in Steam's list: (root number, the file on this device or None, extra)}"""
    if installed: put(where / "steamapps" / f"appmanifest_{appid}.acf", {"AppState": {"appid": appid, "name": name, "installdir": name}})
    put(account / appid / "remotecache.vdf", {appid: {"ChangeNumber": "5", "ostype": "16", **{n: {"root": str(r), "size": "4", "syncstate": "1", "persiststate": "0", **extra} for n, (r, _, extra) in listed.items()}}})
    for _, file, _ in listed.values():
        if file: put(file, "save")
    rows.append({"Name": name, "Source": fwd(source), **more})
steam_game("10", "Low", low / "Studio/Low", {"Studio/Low/user1.dat": (12, low / "Studio/Low/user1.dat", {})})
steam_game("20", "In Game Folder", lib2 / "steamapps/common/In Game Folder/saves", {"saves\\slot 1.sav": (1, lib2 / "steamapps/common/In Game Folder/saves/slot 1.sav", {})}, where=lib2)
steam_game("30", "Remote", me / "30" / "remote", {"auto.sav": (0, me / "30/remote/auto.sav", {})})
steam_game("31", "Remote Part", me / "31" / "remote" / "win64", {"win64/save.dat": (0, me / "31/remote/win64/save.dat", {})})
steam_game("40", "Switched Off", low / "Off", {"Off/a": (12, low / "Off/a", {})})
steam_game("41", "Switched Off Here", low / "OffHere", {"OffHere/a": (12, low / "OffHere/a", {})})
steam_game("50", "Not Installed", low / "Gone", {"Gone/a": (12, low / "Gone/a", {})}, installed=False)
steam_game("60", "Other Profile", low / "Other", {"Other/a": (12, low / "Other/a", {})}, account=steam / "userdata" / "111")
steam_game("70", "Only Settings", low / "Set", {"Set/config.ini": (12, low / "Set/config.ini", {})}, Exclude=["*.ini"])
steam_game("80", "File Not There", low / "Empty", {"Empty/a": (12, None, {})}); put(low / "Empty" / "b", "x")
steam_game("90", "Let Go", low / "LetGo", {"LetGo/a": (12, low / "LetGo/a", {"persiststate": "2"})})
steam_game("100", "Two Places", docs / "Two", {"Two/a": (2, docs / "Two/a", {})}); put(home / "OneDrive/Documents/Two/a", "x")
steam_game("110", "Unknown Number", low / "Unknown", {"Unknown/a": (77, low / "Unknown/a", {})})
steam_game("120", "Lo", low / "Studio/Lo", {}); put(low / "Studio/Lo/x", "x")          # the name of another game's folder starts the same
rows.append({"Name": "Not From Steam", "Source": fwd(low / "Own")}); put(low / "Own/a", "x"); put(me / "130" / "remotecache.vdf", '"130"\n{\n "half a fi')
put(me / "7/remote/sharedconfig.vdf", {"UserRoamingConfigStore": {"Software": {"Valve": {"Steam": {"Apps": {"40": {"cloudenabled": "0"}, "10": {"tags": {"0": "x"}}}}}}}})
put(me / "config/localconfig.vdf", {"UserLocalConfigStore": {"Software": {"Valve": {"Steam": {"apps": {"41": {"CloudEnabled": "0"}}}}}}})
games_file(rows); before = tree(steam) | tree(home); text = said(); lines = text.splitlines()
named = [l for l in lines if "Low" in l]
report("21 AppData, the game's folder in a second Steam library, and the remote folder: named", "4 game(s) have a save that Steam Cloud keeps as well" in text and named and named[0].strip() == "Low, In Game Folder, Remote, Remote Part", text)
for number, name in (("22", "Switched Off"), ("23", "Not Installed"), ("24", "Other Profile"), ("25", "Only Settings"), ("26", "File Not There"), ("26b", "Let Go"), ("26c", "Two Places"), ("26d", "Unknown Number"), ("26e", "Not From Steam")):
    report(f"{number} not certain or not so: '{name}' is not named", cloud and name not in text, text)
report("27 information with what you can do, not a warning; nothing is changed", "[info]" in text and "[WARN]" not in text and "[FAIL]" not in text and "not an error" in text and "switch Steam Cloud off" in text and tree(steam) | tree(home) == before, text)
for i in range(30): steam_game(str(900 + i), f"Extra {i:02}", low / f"Extra{i:02}", {f"Extra{i:02}/a": (12, low / f"Extra{i:02}/a", {})})
games_file(rows); text = said()
report("28 many games: a number and the first names, not a line for each", "34 game(s)" in text and len(text.strip().splitlines()) <= 7 and "Remote Part, Extra 00, Extra 01 ..." in text and "Extra 02" not in text, text)
broken = []
for path in (me / "10/remotecache.vdf", me / "7/remote/sharedconfig.vdf", me / "config/localconfig.vdf", steam / "steamapps/libraryfolders.vdf", steam / "steamapps/appmanifest_10.acf", steam / "config/loginusers.vdf"):
    whole = path.read_text(encoding="utf-8"); key = whole.split('"')[1]
    for bad in ("", whole[:len(whole) // 3], whole[:-4], "{" + whole, whole.replace('"12"', '"\u00b2"'), f'"{key}" "x"', f'"{key}" {{ {{ "path" "x" }} "0" {{ "path" {{ }} }} }}'):
        path.write_text(bad, encoding="utf-8")
        try: cloud and out(cloud, sm, {"Settings": st, "Games": rows}, "Windows")
        except Exception as error: broken.append((path.name, bad[:40], repr(error)))
    path.write_text(whole, encoding="utf-8")
report("32 a Steam file that is empty, cut off or damaged does not stop the check", cloud and not broken and said() == text, broken[:3])
put(me / "7/remote/sharedconfig.vdf", {"UserRoamingConfigStore": {"Software": {"Valve": {"Steam": {"CloudEnabled": "0"}}}}}); text = said()
report("29 Steam Cloud switched off for everything: no game is named", cloud and "game(s) have a save" not in text and "No save was found that Steam Cloud keeps as well" in text, text)
(me / "7/remote/sharedconfig.vdf").unlink(); pfx = steam / "steamapps/compatdata/20/pfx/drive_c/users/steamuser"; put(steam / "steamapps/appmanifest_20.acf", {"AppState": {"installdir": "P"}})
put(me / "20" / "remotecache.vdf", {"20": {"Studio/P/a.sav": {"root": "4"}}}); put(pfx / "AppData/Roaming/Studio/P/a.sav", "x"); native = home / ".local/share/native"
put(steam / "steamapps/appmanifest_21.acf", {"AppState": {"installdir": "N"}}); put(me / "21" / "remotecache.vdf", {"21": {"native/a.sav": {"root": "15"}}}); put(native / "a.sav", "x")
games_file([{"Name": "Proton", "SourceSteamDeck": fwd(pfx / "AppData/Roaming/Studio/P")}, {"Name": "Native", "SourceSteamDeck": fwd(native)}, {"Name": "Windows Only", "Source": fwd(low / "Studio/Low")}]); text = said("SteamDeck")
report("30 on the Deck: a Windows game in its own prefix and a Linux game", "2 game(s)" in text and "Proton, Native" in text and "Windows Only" not in text, text)
put(steam / "config" / "loginusers.vdf", {"users": {str(base + 333): {"MostRecent": "1", "Timestamp": "4"}}}); text = said("SteamDeck")
report("31 a profile without a folder is logged in: no other profile is looked at", cloud and text == "", text)
steam_files.clear()

# ---------------------------------------------------------------- 40 memory cards
cards = getattr(healthcheck, "check_cards", None); look = lambda: out(cards, sm, conf(), "Windows")[1] if cards else ""
games_file([{"Name": "Plain", "Source": fwd(saves / "Same")}])
report("40 no PS1 or GameCube entries: nothing is said", cards and look() == "", look())
folder = lambda place, end="": fwd(w / "emu" / place / end)
ENTRIES = [{"Name": "PS1 cards", "PerFileSource": folder("duck"), "PerFileSourceSteamDeck": "/deck/duck", "PerFileGlob": "*.mcd", "PerFileLabel": "DuckStation"},
           {"Name": "GC USA", "PerFileSource": folder("GC/USA/Card A"), "PerFileSourceSteamDeck": "/deck/dolphin-emu/GC/USA/Card A", "PerFileGlob": "*.gci", "PerFileLabel": "Dolphin GC USA"},
           {"Name": "GC EUR", "PerFileSourceSteamDeck": "/deck/cards", "PerFileGlob": "*.gci", "PerFileLabel": "Dolphin GC EUR"}]
games_file(ENTRIES)
def copy_of(name, device, day, versions=(), saved=None):    # what a device's backup leaves on the NAS; versions: (who, day it was replaced)
    f = nas / name; shutil.rmtree(f, ignore_errors=True); (f / "Current").mkdir(parents=True)
    (f / "meta.json").write_text(json.dumps({"digest": name, "game": name, "last_device": device, "last_backup": f"2026-{day}T10:00:00", "newest_save_time": saved or f"2026-{day}T09:00:00"}))
    for who, when in versions: (f / "Versions" / f"2026-{when}__10-00-00__{who}").mkdir(parents=True)
own, shared, usa, eur = "DuckStation - Crash_1", "DuckStation - shared_card_1", "Dolphin GC USA - 01-GZLE-gczelda", "Dolphin GC EUR - 01-GZLP-gczelda"
copy_of(own, "PC", "11-20"); copy_of("DuckStation - Tekken_1", "PC", "10-01"); copy_of(usa, "PC", "11-01")
text = look(); report("41 one kind only: no difference seen", "no difference seen" in text and "[WARN]" not in text, text)
copy_of(shared, "Deck", "12-01"); text = look()
report("42 the PC a card per game, the Deck the shared card: said with both dates and what to do", "PS1 memory card 1: a card per game on PC (last save 20/11/26), the shared card on Deck (last save 01/12/26)" in text and "Settings, Memory Cards" in text and "[WARN]" in text, text)
copy_of("DuckStation - Tekken_1", "Deck", "12-05"); text = look()
report("43 the Deck has changed to a card per game: the line is gone", cards and "[WARN]" not in text, text)
copy_of("DuckStation - Tekken_1", "PC", "12-10", [("Deck", "12-10")]); text = look()
report("44 the PC replaced a card of the Deck's after that: not certain, so nothing is said", cards and "[WARN]" not in text, text)
copy_of("DuckStation - Tekken_1", "PC", "10-01"); copy_of(shared, "PC", "09-01", [("PC", "08-01")]); text = look()
report("45 a shared card this PC used long ago: nothing is said", cards and "[WARN]" not in text, text)
shutil.rmtree(nas / shared); copy_of("DuckStation - shared_card_2", "Deck", "12-01"); text = look()
report("46 the other card slot is not compared with this one", cards and "[WARN]" not in text, text)
copy_of(eur, "Deck", "12-02"); text = look()
report("47 one GameCube game under USA on the PC and EUR on the Deck: its name and both regions", "1 GameCube game(s)" in text and "(Deck: EUR, PC: USA)" in text and "Wind Waker" in text, text)
copy_of(eur, "PC", "12-02"); text = look()
report("48 one device with both versions of the game is no difference between devices", cards and "[WARN]" not in text, text)
games_file([dict(ENTRIES[1], PerFileSourceSteamDeck="/deck/dolphin-emu/GC/EUR/Card A")]); text = look()
report("49 one entry with the USA folder here and the EUR folder on the Deck", "another region on the other device" in text and "GC USA (Windows: USA, Steam Deck: EUR)" in text, text)
games_file(ENTRIES); sm.reachable = lambda p, *a, **k: Path(p) != nas and real(p, *a, **k)
try: text = look()
finally: sm.reachable = real
report("50 without the NAS: said, no guess", "could not be compared" in text and "[WARN]" not in text and "[ OK ]" not in text, text)
for name in (own, shared, "DuckStation - shared_card_2", "DuckStation - Tekken_1"): shutil.rmtree(nas / name, ignore_errors=True)
duck = w / "emu" / "duck"; duck.mkdir(parents=True)
for name, age in (("Crash_1", 60), ("shared_card_1", 700 * 86400)): (duck / f"{name}.mcd").write_text(name); os.utime(duck / f"{name}.mcd", (time.time() - age,) * 2)
games_file(ENTRIES); copy_of("DuckStation - Tekken_1", "Deck", "12-01")
for g in conf()["Games"]: out(sm.backup_one_game, g, st, "Windows", nas, "PC", False, False) if "Crash" in g["Name"] or "shared" in g["Name"] else None
text = look(); report("52 the PC's first 'Back up all' sends today's card and a shared card of 2024 together: no difference", (nas / shared / "Current").is_dir() and "[WARN]" not in text and "no difference seen" in text, text)
copy_of(own, "PC", "12-10"); copy_of(shared, "Old laptop", "01-05"); text = look()
report("53 a computer you no longer have is no other device", cards and "[WARN]" not in text and "Old laptop" not in text, text)
copy_of(own, "PC", "12-10", [("Deck", "12-10")]); shutil.rmtree(nas / "DuckStation - Tekken_1"); copy_of(shared, "Deck", "12-01"); real_scan = os.scandir; plain = look()
def closed(path=".", *a, **k):
    if Path(str(path)).name == "Versions": raise PermissionError(13, "closed")
    return real_scan(path, *a, **k)
os.scandir = closed
try: text = look()
finally: os.scandir = real_scan
report("54 Versions that cannot be read: not certain, so no warning and no 'no difference'", cards and "[WARN]" not in plain + text and "Not every memory card could be compared" in text and "[ OK ]" not in text, (plain, text))
copy_of(own, "PC", "12-10"); copy_of("DuckStation - Tekken_1", "Deck", "12-12"); (nas / "DuckStation - Tekken_1" / "meta.json").write_text('{"game": "Duck'); text = look()
report("55 the record of the Deck's newest card is cut off: the same", cards and "[WARN]" not in text and "Not every memory card could be compared" in text and "[ OK ]" not in text, text)
shutil.rmtree(nas / "DuckStation - Tekken_1"); (nas / "DuckStation - Tekken_1").mkdir(); text = look()
report("56 an empty folder is no backup: the real difference is still said", "a card per game on PC (last save 10/12/26), the shared card on Deck (last save 01/12/26)" in text, text)
copy_of(own, "Deck", "12-12", [("Deck", "12-11"), ("Deck", "12-10")]); copy_of(shared, "PC", "12-01", saved="2024-02-01T09:00:00"); text = look()
report("57 both use a card per game, the PC's versions of it are thinned out, its shared card is of 2024: not certain, so nothing is said", cards and "[WARN]" not in text, text)
report("51 the check only looked: no file of names was written", not (d / "GameIDs.json").exists())
print("\n".join(res))
