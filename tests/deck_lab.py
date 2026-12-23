"""What test_deck_first.py and test_deck_more.py share: made-up devices with a local folder and a NAS, a watcher with a clock of its own, a backup, a launch."""
import argparse, ast, contextlib, io, json, logging, os, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh, next_second
from pathlib import Path
progdir, work = Path(sys.argv[1]), sys.argv[2]
fresh(work); w = Path(work).resolve(); res = []; P = "Windows" if os.name == "nt" else "Linux"
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:700]}")
def check(name, test):
    try: report(name, *test())
    except Exception as error: report(name, False, f"{type(error).__name__}: {error}")
fwd = lambda p: str(p).replace("\\", "/")
def device(tag, games, plat="SteamDeck", **settings):
    d = w / tag / "prog"; shutil.copytree(progdir, d); (w / tag / "nas" / "_GameSaveManager").mkdir(parents=True); (w / tag / "local").mkdir()
    keys = {q: fwd(w / tag / "nas") for q in {plat, P}}; near = {q: fwd(w / tag / "local") for q in {plat, P}}
    (d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False, "KeepInStep": False, "SwitchUnify": False, "DeviceNames": {"Windows": "PC" if plat == "Windows" else "Deck", "SteamDeck": "Deck", "Linux": "Deck"},
                                              "BackupRoots": keys, "FallbackRoots": near, "WaitAfterGameExitSeconds": 0, **settings}, "Games": games}))
    sm = load(d, "t35" + tag); quiet(sm); sm.make_windows_shortcut = lambda *a: None; sys.modules.pop("pcwatch", None); sys.path.insert(0, str(d)); import pcwatch
    return d, sm, pcwatch
def place(tag, name): return {q: fwd(w / tag / name) for q in ("Source", "SourceSteamDeck", "SourceLinux")}
def save(path, text, ago): path.parent.mkdir(parents=True, exist_ok=True); path.write_text(text); t = time.time() - ago; os.utime(path, (t, t))
def hush(f, *a):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out): r = f(*a)
    return r, out.getvalue()

ONLY = ("backup", "--only-the-save")
CARD = {"Name": "PS1 card", "Process": "duckstation-qt-x64-ReleaseLTCG"}
def deck(tag, games, names, **more):      # without the fetch, which has a file of its own (test_deck_fetch.py)
    d, sm, pcwatch = device(tag, games, **{"DeckWatchFetch": False, **more}); now, did = [time.time()], []
    def command(*words): did.append(words); return 0
    x = pcwatch.Watcher(sm, "SteamDeck", running=lambda: (set(names), {1}), clock=lambda: now[0], command=command, notice=lambda *a: None, helper=lambda *a: False, files=lambda: [])
    x.next_tell = 1e12
    def go(seconds, step=5):
        for _ in range(int(seconds // step)):
            now[0] += step; x.look()
            if getattr(x, "telling", None): x.telling.join()
    return d, sm, x, now, did, go
def backed_up(sm, name, plat="SteamDeck"):
    config = sm.expand_games(sm.load_config(), plat); game = next(g for g in config["Games"] if g["Name"] == name); _, local = sm.get_roots(config["Settings"], plat)
    return hush(sm.backup_one_game, game, config["Settings"], plat, local, "Deck" if plat != "Windows" else "PC", False, True)[0]
def to_nas(sm, name, plat="SteamDeck"):
    config = sm.expand_games(sm.load_config(), plat); game = next(g for g in config["Games"] if g["Name"] == name); primary, _ = sm.get_roots(config["Settings"], plat)
    return hush(sm.backup_game, game, config["Settings"], plat, primary, "PC" if plat == "Windows" else "Deck", False)[0]
def launch(d, name, code):
    env = dict(os.environ, HOME=str(w / "home"), USERPROFILE=str(w / "home")); (w / "home").mkdir(exist_ok=True)
    return subprocess.run([sys.executable, "-B", "-I", str(d / "savemanager.py"), "launch", name, "--", sys.executable, "-c", code], capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL, env=env, encoding="utf-8", errors="replace")
