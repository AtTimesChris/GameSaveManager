"""16.0 checks: new games are found and proposed, and one yes adds them (newgames.py, the user's wish for version 16).
What and why (a made-up home folder, Steam (with the setting of 16.4 that also proposes what Steam Cloud keeps: test_16_4_links.py has the other way), Quiver library, catalogue, NAS and games in temporary folders; nothing real is touched): a game that nobody wrote into Games.json was never backed up,
and nothing said so. Now the places that are known already are looked at. A wrong folder would become a backup on the NAS, so what is proposed must be right, and nothing happens without a yes.
1     The PC: a Quiver port, a ready-made entry, what Steam Cloud lists for a game, and a game's "remote" folder are each found with the right folder, program and "certain". A game without a save is not.
2     The Deck: the folder of the PC's entry in the game's own Proton folder, by its Steam number and by its name; that of a Quiver port; a new game's own folder there, also below the studio's name and in Unreal's Saved.
3     The PC: a game that only the Deck has a folder of is found in your own user folder, and in Steam's userdata of the same account only.
4     Never proposed: games of your list (by name, number, almost the same name), a place inside or around another game's, an emulator's, a linked copy's; a game that you put away.
5     Never a save place: a whole home, AppData, Documents, Steam, Quiver or game folder, the NAS, the local backups, this program's folder; nor a name that would share a backup folder.
6     Not certain, and so not in "add all": two folders that fit, a part 2 of a game in your list, only settings in it, too many files.
7     A adds all certain ones in one change of Games.json (one copy kept, the # notes stay) and backs each up. A number adds only that one. Enter, B and a wrong number change nothing, byte for byte.
8     Never ask about it: noted for all devices, also when two devices note something at the same time; not proposed again.
9     The NAS has a save of that name already (other content): it is not replaced and the game waits for your choice, with every ConflictPolicy, also at Sync, Sync all, the next backup and a launch.
      "Mine" sends it then, the other one is in Versions. The very same save: nothing to choose.
10    The NAS is away at your yes: saved here; when it is back and has another save of that game, that one is not replaced; when it has none, it is sent.
11    A game of your list gets its folder on the Deck: the PC's folder and everything else in the entry stay. In the meantime added by hand: left alone.
12    The watcher: looks once a day and an hour after a new game was installed, not while a game is open, one notice for each certain game, ever; switched off = never. It adds nothing.
13    The look reads only the folders it says (every folder it opens is counted), stops at its limit, and asks neither the NAS nor the internet. The command --look leaves the NAS as it was.
14    The menus show the number from a small file; seen() is what the Deck's panel asks. A damaged file, or what is in the list by now, shows nothing.
15    Gaming mode: the line on the first screen, the list with marks, B = later; every screen fits 88 x 30, also with twenty long names; add and "never" with the controller only."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deck_lab import *
import re, socket
ME = "4711"; ENV = {k: os.environ.get(k) for k in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "OneDrive", "XDG_DATA_HOME")}
for k in ("GSM_NEW_GAMES", "SteamGameId", "SteamAppId", "SteamOverlayGameId", "OneDrive", "XDG_DATA_HOME"): os.environ.pop(k, None)
tree = lambda p: {q.relative_to(p).as_posix(): q.read_bytes() for q in sorted(p.rglob("*")) if q.is_file()} if p.is_dir() else {}
def rig(tag, plat="Windows", games=(), catalogue=(), **settings):
    """One made-up device: x.home, x.steam, x.quiver and the program with these games."""
    home = w / tag / "home"; os.environ.update(HOME=str(home), USERPROFILE=str(home), APPDATA=str(home / "AppData" / "Roaming"), LOCALAPPDATA=str(home / "AppData" / "Local"))
    for f in ("AppData/Roaming", "AppData/Local", "AppData/LocalLow", "Documents/My Games", "Saved Games"): (home / f).mkdir(parents=True)
    d, sm, pcwatch = device(tag, [dict(g) for g in games], plat, **{"QuiverFolder": fwd(home / "Quiver"), "DeckWatchFetch": False, "NewGamesSteamCloud": True, **settings})
    for m in ("newgames", "quiver", "moved", "steamsetup", "healthcheck", "findsaves", "instep", "sendwaiting"): sys.modules.pop(m, None)
    import newgames
    assert str(Path(newgames.__file__)).startswith(str(d))
    steam = home / ".local" / "share" / "Steam" if plat != "Windows" else home / "Steam"; sm.steam_root = lambda *a: steam
    if os.name != "nt": sm.portable_path = lambda p, _: str(p)               # %USERPROFILE% means nothing there
    (steam / "userdata" / ME / "config").mkdir(parents=True); (steam / "userdata" / ME / "config" / "shortcuts.vdf").write_bytes(b"\0shortcuts\0\x08\x08"); (steam / "steamapps").mkdir(); (steam / "config").mkdir()
    (steam / "config" / "loginusers.vdf").write_text('"users"\n{\n"%d"\n{\n"MostRecent" "1"\n"Timestamp" "5"\n}\n}\n' % (76561197960265728 + int(ME)))
    if catalogue: (d / "Games.catalogue.json").write_text(json.dumps({"Games": list(catalogue)}))
    x = argparse.Namespace(d=d, sm=sm, pcwatch=pcwatch, new=newgames, home=home, steam=steam, quiver=home / "Quiver", nas=w / tag / "nas", local=w / tag / "local", plat=plat, asked=[], dev="PC" if plat == "Windows" else "Deck")
    x.config = lambda: sm.expand_games(sm.load_config(), plat); x.raw = lambda: json.loads("\n".join(l for l in (d / "Games.json").read_text(encoding="utf-8").splitlines() if not l.startswith("#")))
    x.entry = lambda name: next((g for g in x.raw()["Games"] if g["Name"] == name), None)
    x.find = lambda: hush(newgames.find, sm, x.config(), plat)[0][0]
    def installed(number, name, program=None):
        folder = name.replace(":", ""); (steam / "steamapps" / f"appmanifest_{number}.acf").write_text(f'"AppState"\n{{\n"appid" "{number}"\n"name" "{name}"\n"installdir" "{folder}"\n}}\n'); at = steam / "steamapps" / "common" / folder; at.mkdir(parents=True)
        if program: (at / f"{program}.exe").write_text("x")
    def cloud(number, *files): at = steam / "userdata" / ME / str(number); at.mkdir(exist_ok=True); (at / "remotecache.vdf").write_text('"%s"\n{\n"ChangeNumber" "1"\n' % number + "".join('"%s"\n{\n"root" "%s"\n"persiststate" "0"\n}\n' % (n, r) for n, r in files) + "}\n")
    def port(name, saves, exe): at = x.quiver / "Ports" / "n64" / f"{name}-Port"; at.mkdir(parents=True); (at / "recomplauncher.json").write_text(json.dumps({"name": name, "saves": [saves], "start": {"program": [exe + ".exe"]}})); return at
    x.installed, x.cloud, x.port = installed, cloud, port; x.prefix = lambda number: steam / "steamapps" / "compatdata" / str(number) / "pfx" / "drive_c" / "users" / "steamuser"
    def answer(*answers):
        left = list(answers); sm.ask = lambda q="": x.asked.append(q) or (left.pop(0) if left else "")
        return hush(newgames.run, sm, x.config(), plat, argparse.Namespace(look=False, list=False))[1]
    x.answer = answer; return x
SEEN = lambda found: {p["name"]: (Path(p["path"]), p["program"], p["sure"]) for p in found}
def full(x):
    """The four sources on the PC."""
    x.port("Star Ship", "{install}/saves", "starship"); save(x.quiver / "Ports/n64/Star Ship-Port/saves/slot1.sav", "ship", 5000)
    save(x.home / "AppData/LocalLow/Team Plum/Hollow Plum/user1.dat", "plum", 4000)
    x.installed(501, "Cloud Runner", "runner"); save(x.home / "AppData/Roaming/CloudRunner/77/run.sl2", "run", 3000); save(x.home / "AppData/Roaming/CloudRunner/77/more/b.sl2", "run", 3000); x.cloud(501, ("CloudRunner/77/run.sl2", 4), ("CloudRunner/77/more/b.sl2", 4), ("CloudRunner/77/gone.sl2", 4))
    x.installed(502, "Remote Tales", "tales"); save(x.steam / "userdata" / ME / "502" / "remote" / "save.dat", "tales", 2000)
    x.installed(503, "Never Played", "never"); save(x.home / "AppData/Roaming/Something Else/save.dat", "not in any list", 1000)
PLUM = {"Name": "Hollow Plum", "Process": "hollow_plum", "Category": "Action"}
plum = lambda tag: dict(PLUM, Source=fwd(w / tag / "home/AppData/LocalLow/Team Plum/Hollow Plum"), SourceSteamDeck=fwd(w / tag / "home/plum"))
def t1():
    x = rig("one", catalogue=[plum("one"), {"Name": "Not Here", "Source": fwd(w / "one/home/nothing")}, {"Name": "Needs An Id", "Source": "{MySteamNumber}/x"}]); full(x); before = (x.d / "Games.json").read_bytes(); got = SEEN(x.find()); up = x.steam / "userdata" / ME
    want = {"yRecomp_Star Ship": (x.quiver / "Ports/n64/Star Ship-Port/saves", "starship", True), "Hollow Plum": (x.home / "AppData/LocalLow/Team Plum/Hollow Plum", "hollow_plum", True),
            "Cloud Runner": (x.home / "AppData/Roaming/CloudRunner/77", "runner", True), "Remote Tales": (up / "502" / "remote", "tales", True)}
    return got == want and (x.d / "Games.json").read_bytes() == before, got
check("1 the PC: four sources, each with its folder and program, and nothing else", t1)
def t2():
    x = rig("two", "SteamDeck", [{"Name": "By Number", "Source": "%USERPROFILE%\\Documents\\By Number\\Saves", "SteamAppID": 601}, {"Name": "By Its Name", "Source": "{Docs}/ByName"}, {"Name": "Data One", "Source": "%PROGRAMDATA%/Data One", "SteamAppID": "603"},
                                 {"Name": "Absent", "Source": "%APPDATA%/Absent", "SteamAppID": 604}, {"Name": "Other Disk", "Source": "D:/Games/Other", "SteamAppID": 605}, {"Name": "yRecomp_Boat", "Source": "C:/Ports/Boat/saves", "Process": "Boat"}, {"Name": "Has Both", "Source": "%APPDATA%/Both", "SourceSteamDeck": fwd(w / "two/home/both"), "SteamAppID": 606}],
            Variables={"Windows": {"Docs": "C:/Users/username/OneDrive/Documents"}})
    for n, name in ((601, "By Number"), (602, "By its Name"), (605, "Other Disk"), (606, "Has Both"), (611, "Studio Game"), (612, "Unreal Thing"), (613, "Only Settings")): x.installed(n, name, name.split()[0].lower() + "game")
    save(x.prefix(601) / "documents/By number/saves/a.sav", "a", 900); save(x.prefix(602) / "Documents/ByName/a.sav", "b", 900); save(x.prefix(603).parents[1] / "ProgramData/Data One/d.sav", "c", 900); save(x.prefix(606) / "AppData/Roaming/Both/a.sav", "c", 900)
    save(x.prefix(611) / "AppData/LocalLow/Big Studio/Studio Game/one.save", "d", 900); save(x.prefix(611) / "AppData/Local/Microsoft/x.dat", "no", 900)
    save(x.prefix(612) / "AppData/Local/Unreal/Saved/SaveGames/slot.sav", "e", 900); save(x.prefix(612) / "AppData/Local/Unreal/Saved/Logs/a.log", "e", 900); save(x.prefix(613) / "AppData/Local/OnlySettings/config.json", "{}", 900)
    x.port("Boat", "{install}/saves", "boat"); save(x.quiver / "Ports/n64/Boat-Port/saves/s1.sav", "b", 900)
    found = x.find(); got = SEEN(found); one = lambda n: next((p for p in found if p["name"] == n), {})
    want = {"yRecomp_Boat": x.quiver / "Ports/n64/Boat-Port/saves", "By Number": x.prefix(601) / "documents/By number/saves", "By Its Name": x.prefix(602) / "Documents/ByName", "Data One": x.prefix(603).parents[1] / "ProgramData/Data One", "Studio Game": x.prefix(611) / "AppData/LocalLow/Big Studio/Studio Game", "Unreal Thing": x.prefix(612) / "AppData/Local/Unreal/Saved/SaveGames"}
    return set(got) == set(want) and all(got[n][0].samefile(p) and got[n][2] for n, p in want.items()) and one("By Its Name")["fields"] == {"SteamAppID": 602} and one("By Number")["entry"] == "By Number" and one("Studio Game")["entry"] is None, got
check("2 the Deck: the PC's folder in the game's own Proton folder, and a new game's own one", t2)
def t3():
    pre = "/home/deck/.local/share/Steam/steamapps/compatdata/{}/pfx/drive_c/users/steamuser/"
    x = rig("three", games=[{"Name": "Deck One", "SourceSteamDeck": pre.format(701) + "AppData/Local/DeckOne"}, {"Name": "Deck Two", "SourceSteamDeck": f"/home/deck/.steam/steam/userdata/{ME}/702/remote"},
                            {"Name": "Somebody Else", "SourceSteamDeck": "/home/deck/.steam/steam/userdata/99/703/remote"}, {"Name": "Native", "SourceSteamDeck": "/home/deck/.config/native"}])
    save(x.home / "AppData/Local/DeckOne/a.sav", "a", 900); save(x.steam / "userdata" / ME / "702/remote/a.sav", "b", 900); save(x.steam / "userdata" / ME / "703/remote/a.sav", "c", 900); save(x.home / ".config/native/a.sav", "d", 900); got = SEEN(x.find())
    return got == {"Deck One": (x.home / "AppData/Local/DeckOne", "", True), "Deck Two": (x.steam / "userdata" / ME / "702/remote", "", True)}, got
check("3 the PC: a game that only the Deck has a folder of", t3)
def t4():
    h = w / "four" / "home"; entry = lambda name, path: {"Name": name, "Source": fwd(h / path)}
    cat = [entry("Inside Another", "AppData/Local/Alpha/deep"), entry("Around Another", "AppData/Roaming/Studio"), entry("Emulator Part", "Emu/cards/x"), entry("Linked Copy", "Linked/copy"), entry("ALPHA", "AppData/Local/Again"), entry("The Witcher 3 - Wild Hunt", "AppData/Local/W3")]
    x = rig("four", games=[entry("Alpha", "AppData/Local/Alpha"), entry("Beta", "AppData/Roaming/Studio/Beta"), {"Name": "Emus", "Platform": "Emulators", "PerGameSource": fwd(h / "Emu/cards"), "PerGameLabel": "PS9"}, dict(entry("Numbered", "n"), SteamAppID=801), entry("Witcher III", "w"), {"Name": "Put Away", "SourceSteamDeck": f"/x/userdata/{ME}/804/remote"}], catalogue=cat,
            KeepInStep=True, PutAway={"Put Away": "2026-12-01"}, StepGroups=[{"Name": "L", "Copies": [{"Name": "a", "Path": fwd(h / "Linked")}, {"Name": "b", "Path": fwd(h / "Linked b")}]}])
    for c in cat: save(Path(c["Source"]) / "a.sav", "x", 900)
    for n, name in ((801, "Another Title"), (802, "Alpha"), (803, "The Witcher 3: Wild Hunt"), (804, "Put Away")): x.installed(n, name); save(x.steam / "userdata" / ME / str(n) / "remote/a.sav", "x", 900)
    got = SEEN(x.find()); return got == {}, got
check("4 what is in the list, or in the place of something that is, is never proposed", t4)
def t5():
    h = w / "five" / "home"; bad = {"Home": h, "Local": h / "AppData/Local", "Low": h / "AppData/LocalLow", "Data": h / "AppData", "Docs": h / "Documents", "My": h / "Documents/My Games", "Saved": h / "Saved Games", "Quiv": h / "Quiver", "Steam": h / "Steam", "User": h / "Steam/userdata" / ME, "Above": w / "five", "Nas": w / "five/nas/Some", "Near": w / "five/local", "Prog": w / "five/prog/State", "Disk": Path(h.anchor)}
    x = rig("five", games=[{"Name": "Game- One", "Source": fwd(h / "g1")}], catalogue=[{"Name": f"Zz{n}", "Source": fwd(p)} for n, p in bad.items()] + [{"Name": "game_ one", "Source": fwd(h / "g2")}, {"Name": "GAME- ONE.", "Source": fwd(h / "g3")}]); x.quiver.mkdir()
    for n, p in bad.items():
        if n != "Disk": save(p / "a.sav", "x", 900)
    save(h / "g2/a.sav", "x", 900); save(h / "g3/a.sav", "x", 900); x.installed(901, "Whole Folder"); save(x.steam / "steamapps/common/Whole Folder/a.sav", "x", 900); x.cloud(901, ("a.sav", 1)); y = x.installed(902, "In Docs"); save(h / "Documents/a.sav", "x", 900); x.cloud(902, ("a.sav", 2))
    x.port("Bare", "{install}", "bare"); save(x.quiver / "Ports/n64/Bare-Port/a.sav", "x", 900); got = SEEN(x.find()); return got == {}, got
check("5 a whole folder of many programs, a backup folder or a shared name is refused", t5)
def t6():
    x = rig("six", "SteamDeck", [{"Name": "Hades", "SourceSteamDeck": fwd(w / "six/h")}]); x.new.LIMITS["files"] = 30
    for n, name in ((1, "Two Folders"), (2, "Hades II"), (3, "Options Only"), (4, "Too Many"), (5, "Fine One")): x.installed(1000 + n, name)
    save(x.prefix(1001) / "Documents/AAA/a.sav", "x", 900); save(x.prefix(1001) / "AppData/Local/BBB/b.sav", "x", 300); save(x.prefix(1002) / "Saved Games/Hades II/a.sav", "x", 900); save(x.steam / "userdata" / ME / "1003/remote/settings.dat", "x", 900); save(x.prefix(1005) / "Saved Games/Fine/a.sav", "x", 900)
    for n in range(40): save(x.prefix(1004) / f"Saved Games/Many/a{n}.sav", "x", 900)
    found = x.find(); got = {p["name"]: (p["sure"], p["doubt"]) for p in found}; sent = x.answer("a"); names = [g["Name"] for g in x.raw()["Games"]]
    return {n for n, (sure, _) in got.items() if not sure} == {"Two Folders", "Hades II", "Options Only", "Too Many"} and all(v[1] for n, v in got.items() if n != "Fine One") and got["Fine One"] == (True, "") and names == ["Hades", "Fine One"] and found[0]["name"] == "Fine One" and "not certain" in sent, (got, names)
check("6 what is not certain is said, and is no part of 'add all'", t6)
def t7():
    x = rig("seven", catalogue=[plum("seven")]); full(x); book = x.d / "Games.json"; book.write_text("# a note of mine\n" + book.read_text()); before = book.read_bytes(); baks = lambda: len(list((x.d / "Backups").rglob("Games.json.bak-*")))
    texts = [x.answer(a) for a in ("", "77", "m")]; same = book.read_bytes() == before and not tree(x.nas) and baks() == 0; first = x.asked[0]
    one = x.answer("2"); second = [g["Name"] for g in x.raw()["Games"]]; next_second(); got = x.answer("a"); names = [g["Name"] for g in x.raw()["Games"]]
    kept = {n: tree(x.sm.game_dir(x.nas, n) / "Current") for n in names}; steam = x.entry("Remote Tales")
    shown = all(t in texts[0].replace("\\", "/") for t in ("Team Plum/Hollow Plum", "CloudRunner/77", "userdata/%s/502/remote" % ME, "Star Ship-Port/saves", "last changed"))
    return same and shown and "Enter = later" in first and "all 4 certain" in first and len(second) == 1 and len(names) == 4 and baks() == 2 and book.read_text().startswith("# a note of mine") and all(kept.values()) and steam["SteamAppID"] == 502 and steam["Process"] == "tales" and x.entry("Hollow Plum")["Category"] == "Action" and x.entry("Hollow Plum")["SourceSteamDeck"] and x.new.seen(x.sm, x.config(), "Windows")["count"] == 0 and not x.sm.load_conflicts("PC"), (same, shown, first, second, names, baks(), {k: list(v) for k, v in kept.items()}, got[-300:])
check("7 one yes adds them all in one change and backs them up; anything else changes nothing", t7)
def t8():
    x = rig("eight", catalogue=[plum("eight")]); full(x); x.answer("n", "1 2"); no = x.raw()["Settings"].get("NotProposed", {}); left = {p["name"] for p in x.find()}; games = x.raw()["Games"]
    x.answer("n", ""); same = x.raw()["Settings"]["NotProposed"] == no; clash = []
    both = x.sm.merge3({"Settings": {}}, {"Settings": {"NotProposed": {"a b": "1"}}}, {"Settings": {"NotProposed": {"c": "2"}}}, [], clash)["Settings"]["NotProposed"]
    y = rig("eightb", catalogue=[plum("eightb")], NotProposed=no); full(y); there = {p["name"] for p in y.find()}
    return len(no) == 2 and len(left) == 2 and not games and same and both == {"a b": "1", "c": "2"} and not clash and there == left and x.new.name_key("The Witcher III") == x.new.name_key("Witcher 3") and x.new.name_key("\u30da\u30eb5") != x.new.name_key("5"), (no, left, both, clash, there)
check("8 'never ask about it' holds on every device", t8)
def shared(x, name, text, ago=90000, device="Deck"):
    """Another device's save of this game on the NAS."""
    at = x.sm.game_dir(x.nas, name); save(at / "Current" / "save.dat", text, ago); f = x.sm.list_files(at / "Current", [], []); when = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - ago))
    (at / "meta.json").write_text(json.dumps({"game": name, "last_device": device, "digest": x.sm.folder_digest(f), "last_backup": when, "newest_save_time": when}))
def tales(tag, **settings): x = rig(tag, **settings); x.installed(502, "Remote Tales", "tales"); save(x.steam / "userdata" / ME / "502/remote/save.dat", "one hour, but newer", 100); x.on = lambda: (x.sm.game_dir(x.nas, "Remote Tales") / "Current" / "save.dat").read_text(); return x
def t9():
    out = {}
    for policy in (None, "Ask", "AutoNewest", "AlwaysLocal"):
        x = tales(f"nine{policy}", **({"ConflictPolicy": policy} if policy else {})); shared(x, "Remote Tales", "forty hours"); text = x.answer("a", "n"); game = lambda: next(g for g in x.config()["Games"]); waits = lambda: "Remote Tales" in x.sm.waiting_conflicts("PC")
        step = [(x.on(), waits())]; NS = argparse.Namespace; quietly = lambda: NS(yes=True, only="", skip="", preview=False); s = lambda: x.config()["Settings"]; x.sm.ask = lambda *a: ""; x.sm.prompt_choice = lambda *a: None
        for do in (lambda: x.sm.cmd_backup(NS(game="Remote Tales", skip=[], platform=None, dry_run=False, force_nas=False), x.config(), "Windows"), lambda: x.sm.cmd_sync(NS(), x.config(), "Windows"), lambda: x.sm.cmd_syncall(quietly(), x.config(), "Windows"),
                   lambda: x.sm.pre_launch_check(game(), s(), "Windows", "PC"), lambda: x.sm.post_game_backup(game(), s(), "Windows", "PC"), lambda: x.sm.cmd_syncall(quietly(), x.config(), "Windows")):
            x.sm.LAUNCH_GATE.update(busy=False, abandoned=False); hush(do); step.append((x.on(), waits()))
        live = (x.steam / "userdata" / ME / "502/remote/save.dat").read_text(); why = x.sm.conflict_why(game(), s(), "Windows", "PC"); hush(x.sm.settle_one, game(), x.config(), "Windows", lambda *a: "mine"); hush(x.sm.cmd_syncall, quietly(), x.config(), "Windows")
        out[policy] = (all(a == ("forty hours", True) for a in step), live == "one hour, but newer", "The NAS has another save already" in text, "You added this game here" in why, x.on() == "one hour, but newer", "forty hours" in str(tree(x.sm.game_dir(x.nas, "Remote Tales") / "Versions")), step, why)
    y = tales("ninesame"); shared(y, "Remote Tales", "one hour, but newer"); y.answer("a"); same = not y.sm.load_conflicts("PC") and not any("Choose now" in q for q in y.asked)
    return all(all(v[:6]) for v in out.values()) and same, (out, same)
check("9 a save that the NAS has already is not replaced by adding a game", t9)
def t10():
    out = {}
    for policy in ("Ask", "AutoNewest", "AlwaysLocal"):
        x = tales(f"ten{policy}", ConflictPolicy=policy); shared(x, "Remote Tales", "forty hours", 10); gone = x.nas.with_name("gone"); x.nas.rename(gone); text = x.answer("a"); here = tree(x.sm.game_dir(x.local, "Remote Tales") / "Current"); gone.rename(x.nas); x.sm.ask = lambda *a: ""
        hush(x.sm.cmd_sync, argparse.Namespace(), x.config(), "Windows"); hush(x.sm.cmd_syncall, argparse.Namespace(yes=True, only="", skip="", preview=False), x.config(), "Windows"); a = x.on() == "forty hours" and "Remote Tales" in x.sm.waiting_conflicts("PC")
        y = tales(f"tenb{policy}", ConflictPolicy=policy); gone = y.nas.with_name("gone"); y.nas.rename(gone); y.answer("a"); gone.rename(y.nas); hush(y.sm.cmd_sync, argparse.Namespace(), y.config(), "Windows"); out[policy] = (a, bool(here), "cannot be asked now" in text, y.on() == "one hour, but newer", not y.sm.waiting_conflicts("PC"), y.sm.load_conflicts("PC"))
    return all(all(v[:5]) for v in out.values()), out
check("10 the NAS is away at your yes", t10)
def t11():
    entry = {"Name": "By Number", "Source": "%USERPROFILE%\\Documents\\By Number", "SteamAppID": 601, "Process": "mine", "Exclude": ["*.log"], "Favourite": True}
    x = rig("eleven", "SteamDeck", [entry]); x.installed(601, "By Number", "other"); save(x.prefix(601) / "Documents/By Number/a.sav", "a", 900); found = x.find(); x.answer("1"); got = x.entry("By Number"); path = got.pop("SourceSteamDeck", "")
    change = x.new.change_for(x.sm, found, "SteamDeck"); data = {"Games": [dict(entry, SourceSteamDeck="/by/hand")], "Settings": {}}; hand = change(data); fresh = dict(found[0], entry=None); twice = x.new.change_for(x.sm, [fresh], "SteamDeck")(data)
    return got == entry and Path(path).samefile(x.prefix(601) / "Documents/By Number") and hand is False and twice is False and data["Games"][0]["SourceSteamDeck"] == "/by/hand" and len(data["Games"]) == 1 and tree(x.sm.game_dir(x.nas, "By Number") / "Current") == {"a.sav": b"a"}, (got, path, hand, twice)
check("11 a game of your list gets its folder here, and nothing else of it changes", t11)
def t12():
    x = tales("twelve"); names, did, told, now = set(), [], [], [time.time()]; g = json.loads((x.d / "Games.json").read_text()); g["Games"] = [{"Name": "Old", "Process": "oldgame", **place("twelve", "old")}]; (x.d / "Games.json").write_text(json.dumps(g)); save(w / "twelve/old/a.sav", "x", 90000)
    def command(*words):
        did.append((words, now[0]))
        if words == ("newgames", "--look"):
            hush(x.new.run, x.sm, x.config(), "Windows", argparse.Namespace(look=True, list=False)); f = x.new.notes_file(x.sm, "PC"); n = json.loads(f.read_text()); n["when"] = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(now[0])); f.write_text(json.dumps(n))
        return 0
    v = x.pcwatch.Watcher(x.sm, "Windows", running=lambda: (set(names), set()), clock=lambda: now[0], command=command, notice=lambda a, b: told.append(b), helper=lambda *a: False, files=lambda: []); v.next_fetch = v.next_tell = 1e12
    looks = lambda: [t for c, t in did if c == ("newgames", "--look")]
    def go(minutes, step=1):
        for _ in range(minutes // step): now[0] += 60 * step; v.looked_at = now[0]; hush(v.look)
    before = (x.d / "Games.json").read_bytes(); names.add("oldgame"); go(30); a = len(looks()); names.clear(); go(20); b = len(looks()); go(6 * 60, 10); c = len(looks()); one = list(told)
    x.installed(505, "Brand New"); save(x.steam / "userdata" / ME / "505/remote/save.dat", "new", 10); go(20); e = len(looks()); two = list(told); go(26 * 60, 10); f = len(looks()); three = list(told)
    v.settings["FindNewGames"] = False; go(48 * 60, 10); off = len(looks())
    return (a, b, c, e, f, off) == (0, 1, 1, 2, 3, 3) and len(one) == 1 and "Remote Tales" in one[0] and len(two) == 2 and "Brand New" in two[1] and "Remote Tales" not in two[1] and three == two and (x.d / "Games.json").read_bytes() == before, (a, b, c, e, f, off, told)
check("12 the watcher looks once a day and after a new game, and tells each one once", t12)
def t13():
    x = rig("thirteen", catalogue=[plum("thirteen")]); full(x); opened, asked = [], []; config = x.config(); real, net, reach = os.scandir, socket.socket.connect, x.sm.reachable
    def scan(p="."): opened.append(os.path.normcase(os.path.abspath(p))); return real(p)
    def no(*a, **k): asked.append(a); raise OSError("no internet here")
    os.scandir, socket.socket.connect, x.sm.reachable = scan, no, lambda *a, **k: asked.append(a) or False; config["Settings"]["BackupRoots"] = {"Windows": fwd(x.nas)}
    try: found = hush(x.new.find, x.sm, config, "Windows")[0][0]; x.new.LIMITS["folders"] = 3; few, look = hush(x.new.find, x.sm, config, "Windows")[0]; x.new.LIMITS.update(folders=4000, seconds=-1); none, late = hush(x.new.find, x.sm, config, "Windows")[0]
    finally: os.scandir, socket.socket.connect, x.sm.reachable = real, net, reach
    x.new.LIMITS["seconds"] = 20; roots = [os.path.normcase(str(p)) for p in (x.quiver, x.steam, x.home / "AppData/LocalLow/Team Plum/Hollow Plum", x.home / "AppData/Roaming/CloudRunner/77")]; out = [p for p in opened if not any(p == r or p.startswith(r + os.sep) for r in roots)]
    # The program itself, as the Deck: on Windows it would ask the registry for Steam and read the real one of this PC
    y = rig("thirteenb", "SteamDeck"); y.installed(611, "Studio Game"); save(y.prefix(611) / "Saved Games/Studio Game/one.save", "d", 900); book, before = (y.d / "Games.json").read_bytes(), tree(y.nas)
    ran = lambda *words: subprocess.run([sys.executable, "-B", "-I", str(y.d / "savemanager.py"), "--os", "SteamDeck", *words], capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace")
    quiet_run = ran("newgames", "--look"); nas = tree(y.nas) == before; note = [p["name"] for p in y.new.read_notes(y.sm, "Deck").get("found", [])]; listed = ran("newgames", "--list")
    return len(found) == 4 and not out and not asked and look.cut == "3 folders" and late.cut and not none and quiet_run.returncode == 0 and not quiet_run.stdout.strip() and nas and note == ["Studio Game"] and listed.returncode == 0 and "Studio Game" in listed.stdout and "Nothing was changed" in listed.stdout and (y.d / "Games.json").read_bytes() == book, (len(found), out[:4], asked[:2], look.cut, late.cut, quiet_run.returncode, quiet_run.stdout[-300:], quiet_run.stderr[-300:], nas, note, listed.stdout[-300:])
check("13 it opens only the folders it says, stops at its limit, and asks no NAS and no internet", t13)
def t14():
    x = rig("fourteen", catalogue=[plum("fourteen")]); full(x); sm = x.sm; none = x.new.seen(sm, x.config(), "Windows"); hush(x.new.run, sm, x.config(), "Windows", argparse.Namespace(look=True, list=False)); got = x.new.seen(sm, x.config(), "Windows"); sm.ask = lambda *a: "q"
    menu = hush(sm.service_menu, x.config(), "Windows")[1]; sm.ask = lambda *a: "0"; adding = hush(sm.add_game_menu, x.config(), "Windows")[1]; tools = [l for l, _ in sm.tools_items(x.config(), "Windows")]
    off = x.config(); off["Settings"]["FindNewGames"] = False; by_now = x.config(); by_now["Games"].append({"Name": "hollow plum", "Source": "x"}); left = x.new.seen(sm, by_now, "Windows"); f = x.new.notes_file(sm, "PC"); f.write_text('{"found": [1, {"name": 3}], "when": 5'); broken = x.new.seen(sm, x.config(), "Windows"); f.write_text('{"found": [1, {"name": 3}]}'); odd = x.new.seen(sm, x.config(), "Windows")
    return none["count"] == broken["count"] == odd["count"] == 0 and none["text"] == "" and got["count"] == got["sure"] == 4 and got["text"].startswith("4 new games found: ") and got["text"].endswith(" ...") and got["when"] and "N Add a game (4 new games found)\n" in menu and " 5  New games found on this device (4 new games found)" in adding and [tools[n - len([t for t in tools if t.startswith("Panel in a window")])].startswith(s) for n, s in ((-4, "New games found"), (-3, "Set up this device"), (-2, "Linked games"), (-1, "Versions of one game"))] == [True] * 4 \
        and x.new.seen(sm, off, "Windows")["count"] == 0 and left["count"] == 3 and any(i[2] == "FindNewGames" for i in sm.SETTING_ITEMS) and {"FindNewGames", "NotProposed"} <= set(sm.KNOWN_SETTING_KEYS), (none, got, left, broken, odd, tools[-1], adding[-300:])
check("14 the menus, and what the panel can ask", t14)
def screens(x, *keys):
    sm, seen, asked, real = x.sm, [], [], (x.sm.big_choose, x.sm.big_screen_size, x.sm.big_paint); sm.big_screen_size = lambda: (sm.GAMING_COLS, sm.GAMING_ROWS)
    def choose(title, lines, *more, **words): asked.append((title, list(lines))); return real[0](title, lines, *more, **words)
    sm.big_choose, sm.big_paint = choose, lambda text: seen.append((*(asked[-1] if asked else ("", [])), text)); sm.BIG_STATE["places"] = {}
    try: hush(lambda: sm.big_menu(x.config(), x.plat, keys=list(keys)))
    finally: sm.big_choose, sm.big_screen_size, sm.big_paint = real
    return seen, [(t, len(s.rstrip("\n").splitlines()), max(map(len, s.splitlines()))) for t, _, s in seen if len(s.rstrip("\n").splitlines()) > sm.GAMING_ROWS - 1 or max(map(len, s.splitlines())) > sm.GAMING_COLS or "more below" in s or "more above" in s]
def t15():
    x = rig("fifteen", "SteamDeck"); real_ask = x.sm.ask; long = "A Very Long Name Of A Game That Goes On And On, Part Number %02d of the Longest Series"
    for n in range(20): x.installed(2000 + n, long % n if n > 1 else ("Short One", "Little: A Two")[n]); save(x.prefix(2000 + n) / "Saved Games" / f"Folder {n}" / "a.sav", "x", 900 + n)
    first = screens(x, "back")[0][0][1]; hush(x.new.run, x.sm, x.config(), "SteamDeck", argparse.Namespace(look=True, list=False)); book = (x.d / "Games.json").read_bytes()
    seen, bad = screens(x, "pick:ADD A GAME", "back", "back", "back"); top = seen[0][1]; page = next(s for s in seen if any(l.startswith("GO ON") for l in s[1])); same = (x.d / "Games.json").read_bytes() == book
    _, bad2 = screens(x, "pick:ADD A GAME", "pick:Little: A Two", "pick:GO ON", "select", "back", "back", "back", "back"); one = [g["Name"] for g in x.raw()["Games"]]
    _, bad3 = screens(x, "pick:ADD A GAME", "pick:Never ask", "pick:Short One", "pick:GO ON", "back", "back", "back"); never = x.raw()["Settings"].get("NotProposed", {}); still = [g["Name"] for g in x.raw()["Games"]]
    _, bad4 = screens(x, "pick:ADD A GAME", "pick:Show the other", "pick:Add all", "select", "back", "back", "back", "back"); more = len(x.raw()["Games"]); deep, bad5 = screens(x, "pick:MORE  >", "pick:SET UP", "pick:NEW GAMES", "back", "back", "back", "back", "back")
    return not any("NEW GAMES" in l for l in first) and "ADD A GAME  (20 NEW GAMES FOUND)" in top and not (bad + bad2 + bad3 + bad4 + bad5) and same and any("Little: A Two" in l and "[ ]" in l for l in page[1]) and len(page[1]) == 10 and re.search(r"- Short One: .+Saved Games.Folder 0\s", page[2]) and one == still == ["Little: A Two"] and list(never) == ["short one"] and more == 7 and any("GO ON" in l for _, ls, _ in deep for l in ls), (bad, bad2, bad3, bad4, bad5, one, never, still, more, same, len(page[1]), page[1][7:], top)
check("15 gaming mode: found, added and refused with the controller only", t15)
for k, v in ENV.items(): os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
print("\n".join(res))
