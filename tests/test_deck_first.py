"""15.9.35 checks: what the user's first test on the real Deck showed (made-up games, emulators, /proc and NAS in a temporary folder; nothing real is touched).
Windows that open by themselves (TODO 356). The PC watcher has no window, so Windows gives each command-line program that it starts one of its own for a moment.
1     Every program file is read: each command that only answers is started with the "no window" flag; the others are on a list here with the reason.
2     The three ways the watcher itself took (the shortcut in a backup folder, is this number / this program still running) really pass the flag.
Games that the watcher does not see (TODO 351). Parasite Eve in DuckStation was backed up by nobody: Games.json holds the name of the PC's program.
3     The Deck's names of the emulators (their own program, an AppImage, EmuDeck's script) count as the name in Games.json; other programs with a name like it do not, nor does the
      file manager "dolphin" of the desktop.
4     A card changes in DuckStation started by EmuDeck's script: backed up when it closes, as on the PC.
5     A save changes while no known program is open: backed up once it has rested for five minutes, once for each change. Not during those five minutes, and not while launch is busy.
6     A game that was never backed up here: only when its save changed since the watcher started; an old one waits for you. A save as in its backup is left alone.
7     The PC's watcher does not do 5 (its games are seen, or Sync all does them).
8     The watcher sends the log and the problems every half hour while no game is open, also when it had nothing to back up; not while one is open.
launch with the entry of an emulator (TODO 352).
9     launch "zEmu_PS1 - Duckstation" (a real command, an entry whose name is also the beginning of another entry's): the newer card on the NAS is fetched before the game starts, and
      the card that changed is backed up afterwards. The other entry is not taken for it.
10    The same with a Switch emulator's entry: every Switch game belongs to it; the watcher knows that this launch owns them. An unknown name still starts the game.
A backup that was cut off (TODO 353, 354).
11    What it left becomes "..__NotWhole" in Versions, the next backup is whole, the old save is there whole. 16.0: this save is compared with
      that whole one (never with the half), and it holds much less: it waits for a choice, with the whole one as the save from before. Until then there was only no warning.
12    Restore calls it NOT WHOLE, "furthest" does not look at it, and the thinning of old versions never keeps it instead of that day's whole one.
13    A backup after a good one is called and warned about as before.
Checks 14 to 21 are in test_deck_more.py (a file of its own, so that both run side by side)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deck_lab import *
# ---- 1, 2 windows
# (file, function): why this one needs no flag
OWN = {("savemanager.py", "prompt_choice"): "a question on the Deck",
       ("savemanager.py", "notify"): "Linux", ("savemanager.py", "start_launch_watcher"): "Linux", ("savemanager.py", "__init__"): "the progress window itself", ("savemanager.py", "cmd_launch"): "the game",
       ("savemanager.py", "launch_owned"): "the game", ("savemanager.py", "window_until_left"): "Konsole, on the Deck", ("savemanager.py", "cmd_launchgroup"): "the game", ("savemanager.py", "launchgroup_owned"): "the game", ("savemanager.py", "open_terminal"): "the Deck's terminal",
       ("findsaves.py", "copy_to_clipboard"): "Linux", ("sendwaiting.py", "systemctl"): "Linux", ("steamsetup.py", "close_steam"): "Steam itself", ("steamsetup.py", "start_steam"): "Steam itself"}
def t1():
    listed = [n for n in (progdir / "savemanager.py").read_text(encoding="utf-8").split("PROGRAM_FILES = [", 1)[1].split("]", 1)[0].replace('"', "").replace("\n", " ").replace(" ", "").split(",") if n.endswith(".py")]
    bad, seen = [], 0
    for n in listed:
        text = (progdir / n).read_text(encoding="utf-8"); tree = ast.parse(text)
        for f in ast.walk(tree):
            if not isinstance(f, (ast.FunctionDef,)): continue
            for c in ast.walk(f):
                if isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute) and isinstance(c.func.value, ast.Name) and c.func.value.id == "subprocess" and c.func.attr in ("run", "Popen", "call", "check_output", "check_call"):
                    seen += 1; said = ast.get_source_segment(text, c)
                    if not any(k.arg == "creationflags" for k in c.keywords) and (n, f.name) not in OWN and not any(q in said for q in ('"pgrep"', "systemctl", "launchwatch", "xdg-", '"--user"', "zenity", "kdialog", "terminal", "start_new_session")): bad.append((n, f.name, c.lineno, said[:70]))
    return not bad and seen > 20, bad or seen
check("1 no command opens a window of its own", t1)
def t2():
    d, sm, pcwatch = device("two", [], "Windows"); flags = []; sm2 = load(d, "t35two2"); real = subprocess.run, subprocess.Popen
    class Done: returncode, stdout, stderr = 0, "", ""
    def run(*a, **k): flags.append((a[0][0], k.get("creationflags", 0))); return Done
    plat = sys.platform
    try: subprocess.run = run; sys.platform = "win32"; sm2.make_windows_shortcut(w / "a.lnk", w); sm2.pid_alive(4); sm2.process_running("steam")
    finally: subprocess.run = real[0]; sys.platform = plat
    want = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return len(flags) == 3 and all(f == want for _, f in flags), flags
check("2 the watcher's own ways pass the flag", t2)

# ---- 3 to 8 the watcher on the Deck
def t3():
    d, sm, pcwatch = device("three", []); wanted = {"duckstation-qt-x64-releaseltcg", "pcsx2-qt", "ppssppwindows64", "ryujinx", "dolphin", "citra-qt", "eden", "hades2"}; said = {}
    for words, hope in ((["/tmp/.mount_Duck/usr/bin/duckstation-qt"], {"duckstation-qt-x64-releaseltcg"}), (["/home/deck/Applications/DuckStation-x64.AppImage", "x"], {"duckstation-qt-x64-releaseltcg"}),
                        (["/bin/bash", "/home/deck/Emulation/tools/launchers/duckstation.sh", "rom"], {"duckstation-qt-x64-releaseltcg"}), (["/app/bin/PPSSPPSDL"], {"ppssppwindows64"}), (["pcsx2-Qt.AppImage"], {"pcsx2-qt"}),
                        (["/usr/bin/dolphin", "/home/deck"], set()), (["dolphin-emu", "-b"], {"dolphin"}), (["/x/Ryujinx.sh"], {"ryujinx"}), (["/usr/bin/edenring"], set()), (["/x/citron.AppImage"], set()),
                        (["Z:\\games\\Hades2.exe"], {"hades2"}), (["/bin/cat", "/x/duckstation"], set())):
        got = pcwatch.as_known(pcwatch.command_names(words), wanted) & wanted
        if got != hope: said[words[0]] = got
    return not said, said
check("3 the Deck's names of the emulators", t3)
def t4():
    names = set(); d, sm, x, now, did, go = deck("four", [{**CARD, **place("four", "card")}], names); save(w / "four" / "card" / "a.mcd", "old", 9000); go(10); names.add("duckstation.sh"); go(20)
    f = w / "four" / "card" / "a.mcd"; f.write_text("new"); os.utime(f, (now[0], now[0])); go(20); names.clear(); go(60)
    return ("backup", "PS1 card") in did, did
check("4 DuckStation started by EmuDeck's script", t4)
def t5():
    d, sm, x, now, did, go = deck("five", [{"Name": "Eve", **place("five", "eve")}, {"Name": "Wrong", "Process": "other", **place("five", "wrong")}], set())
    for n in ("eve", "wrong"): save(w / "five" / n / "s.dat", "old " + n, 9000)
    said = [backed_up(sm, "Eve"), backed_up(sm, "Wrong")]; go(700); first = list(did); f = w / "five" / "eve" / "s.dat"; f.write_text("played"); os.utime(f, (now[0], now[0])); changed = now[0]
    x.next_unseen = 0; go(200); early = list(did); lock = x.launch_file("Eve"); lock.parent.mkdir(exist_ok=True); lock.write_text("1"); go(1300, 20); busy = list(did); lock.unlink(); go(700, 20); done = list(did); go(3000, 30)
    f = w / "five" / "wrong" / "s.dat"; f.write_text("played too"); os.utime(f, (now[0], now[0])); go(1300, 20)
    return said == ["backed_up"] * 2 and not first and not early and not busy and done == [ONLY + ("Eve",)] and did == [ONLY + ("Eve",), ONLY + ("Wrong",)], (said, first, early, busy, done, did)
check("5 a save that changed while no known program was open", t5)
def t6():
    d, sm, x, now, did, go = deck("six", [{"Name": n, **place("six", n)} for n in ("Old", "New", "Same")], set())
    save(w / "six" / "Old" / "s", "a", 90000); save(w / "six" / "Same" / "s", "a", 90000); said = backed_up(sm, "Same"); os.utime(w / "six" / "Same" / "s", (now[0] + 5, now[0] + 5)); go(30)
    f = w / "six" / "New" / "s"; f.parent.mkdir(); f.write_text("n"); os.utime(f, (now[0], now[0])); go(1300, 20)
    return did == [ONLY + ("New",)], (said, did)
check("6 a game that was never backed up here", t6)
def t7():
    d, sm, pcwatch = device("seven", [{"Name": "Eve", **place("seven", "eve")}], "Windows"); save(w / "seven" / "eve" / "s", "old", 9000); backed_up(sm, "Eve", "Windows"); now, did = [time.time()], []
    x = pcwatch.Watcher(sm, "Windows", running=lambda: (set(), {1}), clock=lambda: now[0], command=lambda *a: did.append(a) or 0, notice=lambda *a: None, files=lambda: []); x.next_fetch = x.next_tell = 1e12
    f = w / "seven" / "eve" / "s"; f.write_text("new"); os.utime(f, (now[0], now[0]))
    for _ in range(80): now[0] += 20; x.look()
    return not did and hasattr(x, "unseen"), did
check("7 the PC leaves that to Sync all", t7)
def t8():
    names = set(); d, sm, x, now, did, go = deck("eight", [{**CARD, **place("eight", "card")}], names); sent = []; sm.push_logs = lambda *a: sent.append((now[0], a[2] is not None)); x.next_tell = 0; start = now[0]
    go(4000, 20); quiet_ = len(sent); names.add("duckstation-qt"); go(4000, 20); open_ = len(sent); names.clear(); go(200, 20)
    return quiet_ == 3 and open_ == 3 and len(sent) == 4 and all(s[1] for s in sent), [(round(s[0] - start), s[1]) for s in sent]
check("8 the log goes to the NAS by itself", t8)

# ---- 9, 10 launch with an emulator's entry
def t9():
    cards, states = w / "nine" / "cards", w / "nine" / "states"; per = {"PerFileSource" + q: fwd(cards) for q in ("", "SteamDeck", "Linux")}
    d, sm, pcwatch = device("nine", [{"Name": "zEmu_PS1 - Duckstation", "Platform": "Emulators", "PerFileGlob": "*.mcd", "PerFileLabel": "DuckStation", "Process": "duckstation-qt", **per},
                                     {"Name": "zEmu_PS1 - Duckstation_SaveStates", "Platform": "Emulators", **place("nine", "states")}], P)
    save(cards / "Eve_1.mcd", "eve 1", 9000); save(cards / "Spyro_1.mcd", "spyro 1", 9000); save(states / "s.sav", "state", 9000); r0 = launch(d, "DuckStation - Eve_1", "pass"); launch(d, "DuckStation - Spyro_1", "pass"); nas = w / "nine" / "nas"
    eve = next(nas.rglob("DuckStation - Eve_1")); meta = json.loads((eve / "meta.json").read_text()); card = next((eve / "Current").rglob("*.mcd")); card.write_text("eve 2 from the other device"); t = time.time() - 60; os.utime(card, (t, t))
    meta.update(digest=sm.folder_digest({card.relative_to(eve / "Current").as_posix(): card}), last_device="Other", last_backup=time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t)), newest_save_time=time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t))); (eve / "meta.json").write_text(json.dumps(meta))
    r = launch(d, "zEmu_PS1 - Duckstation", f"import pathlib; p = pathlib.Path({str(cards)!r}); print('SAW', (p / 'Eve_1.mcd').read_text()); (p / 'Spyro_1.mcd').write_text('spyro 2')")
    spyro = next((next(nas.rglob("DuckStation - Spyro_1")) / "Current").rglob("*.mcd")).read_text(); said = r.stdout + r.stderr
    return r.returncode == 0 and "SAW eve 2 from the other device" in said and spyro == "spyro 2" and "without save sync" not in said and not list(nas.rglob("*SaveStates*")), (spyro, said[-600:])
check("9 launch with the name of an emulator's entry", t9)
def t10():
    base = w / "ten" / "eden" / "nand"; ids = ("0100000000010000", "0100C1F0051B6000")
    for i in ids: save(base / i / "s.bin", "a", 9000)
    d, sm, pcwatch = device("ten", [{"Name": "zEmu_Switch - Eden", "Platform": "Emulators", "Process": "eden", **{"SwitchSource" + q: fwd(base) for q in ("", "SteamDeck", "Linux")}}], P)
    config = sm.expand_games(sm.load_config(), P); games = [g["Name"] for g in config["Games"] if g.get("SwitchTitleID")]; mine = [g["Name"] for g in sm.group_games(config, P, "zEmu_Switch - Eden")]
    x = pcwatch.Watcher(sm, P, running=lambda: (set(), {1}), command=lambda *a: 0, notice=lambda *a: None); owned = x.owned_by_launch("eden", {sm.safe_name(sm.group_lock_name("zEmu_Switch - Eden"))})
    r = launch(d, "zEmu_Switch - Eden", f"import pathlib; (pathlib.Path({str(base)!r}) / '{ids[1]}' / 's.bin').write_text('played')"); there = [p.read_text() for p in (w / "ten" / "nas").rglob("s.bin") if "Current" in p.parts]
    other = launch(d, "no such game at all", "print('STARTED')")
    return len(games) == 2 and sorted(mine) == sorted(games) and owned == set(games) and "played" in there and "STARTED" in other.stdout and "without save sync" in other.stdout + other.stderr, (games, mine, owned, there, (r.stdout + r.stderr)[-300:], (other.stdout + other.stderr)[-200:])
check("10 launch with a Switch emulator's entry", t10)

# ---- 11 to 13 a backup that was cut off
def halfway(tag):
    d, sm, pcwatch = device(tag, [{"Name": "Echo", **place(tag, "echo")}]); live = w / tag / "echo"; said = []
    class Ear(logging.Handler):
        def emit(self, record): said.append(record.getMessage())
    sm.log.addHandler(Ear()); 
    for k in range(4): save(live / f"slot{k}", "A" * 40000, 9000)
    save(live / "zold.bin", "A" * 90000, 9000)
    backed_up(sm, "Echo"); shutil.rmtree(live); [save(live / f"slot{k}" / "main", "B" * 9000, 5000) for k in range(4)]; real, count = sm.copy_atomic, [0]
    def cut(a, b):
        if "Current" in Path(b).parts:
            count[0] += 1
            if count[0] == 2: raise OSError("cut off")
        return real(a, b)
    sm.copy_atomic = cut
    try: backed_up(sm, "Echo")
    except OSError: pass
    sm.copy_atomic = real; said.clear(); next_second(); r = backed_up(sm, "Echo"); folder = next((w / tag / "local").rglob("Echo")); versions = sorted(p.name for p in (folder / "Versions").iterdir())
    return sm, live, folder, versions, said, r
def t11():
    sm, live, folder, versions, said, r = halfway("eleven"); half = [v for v in versions if v.endswith("__NotWhole")]; whole = [v for v in versions if v not in half]; rd = lambda p: {q.relative_to(p).as_posix(): q.read_text() for q in p.rglob("*") if q.is_file() and q.name != "PINNED.txt"}
    old = rd(folder / "Versions" / whole[0]) if whole else {}
    return r == "backed_up" and len(half) == 1 and len(whole) == 1 and len(old) == 5 and set(old.values()) == {"A" * 40000, "A" * 90000} and {k: v for k, v in rd(folder / "Current").items() if k.endswith("main")} == {f"slot{k}/main": "B" * 9000 for k in range(4)} and sm.shrunk("Deck", "Echo").get("kept") == whole[0], (r, versions, [s for s in said if "smaller" in s])
check("11 what a cut-off backup left is marked", t11)
def t12():
    sm, live, folder, versions, said, r = halfway("twelve"); config = sm.load_config(); game = config["Games"][0]; roots = [("Local", w / "twelve" / "local")]; points = str(sm.collect_restore_points(game, roots)); import saveread
    half = folder / "Versions" / "2026-01-05__20-00-00__Deck__NotWhole"; whole = folder / "Versions" / "2026-01-05__10-00-00__Deck"
    for v in (half, whole): (v / "x").mkdir(parents=True); (v / "x" / "s").write_text("x")
    sm.trim_versions(folder / "Versions", 50, 30); source = Path(saveread.__file__).read_text(encoding="utf-8")
    return "NOT WHOLE" in points and whole.exists() and half.exists() and sm.version_device(half.name) == "Deck" and "is_not_whole(version)" in source, (points[:300], whole.exists(), half.exists())
check("12 Restore, furthest and thinning", t12)
def t13():
    d, sm, pcwatch = device("thirteen", [{"Name": "Echo", **place("thirteen", "echo")}]); live = w / "thirteen" / "echo"; said = []
    class Ear(logging.Handler):
        def emit(self, record): said.append(record.getMessage())
    sm.log.addHandler(Ear()); save(live / "s", "A" * 200000, 9000); backed_up(sm, "Echo"); save(live / "s", "B" * 100, 5000); backed_up(sm, "Echo"); versions = [p.name for p in next((w / "thirteen" / "local").rglob("Echo/Versions")).iterdir()]
    return len(versions) == 1 and not versions[0].endswith("NotWhole") and any("much smaller" in s for s in said), (versions, said[-5:])
check("13 after a good backup nothing changed", t13)
print("\n".join(res))
