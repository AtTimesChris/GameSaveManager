"""The Deck's own parts on a real Linux (TODO 40): run by .github/workflows/tests.yml as the user `deck`, never on a real Deck or PC.
What and why: the other tests use a made-up /proc, a made-up systemd and Windows' file locks. Here everything is real: programs that start and
end, systemd services of the user, fcntl, signals. Expected: a game without the launch option is backed up once when it closes; one with it as
well, also when Steam ends launch and game together; a watcher that is killed comes back; only one runs; a waiting backup is sent when the NAS
is back; two programs at once never mix a save; --remove leaves nothing. The games are copies of the Python program under
another name, the NAS is a folder."""
import json, os, shutil, signal, subprocess, sys, time
from pathlib import Path

HOME = Path.home()
if sys.platform.startswith("win") or str(HOME) != "/home/deck" or not os.environ.get("GITHUB_ACTIONS", "") and not os.environ.get("DECK_REAL_TEST"):
    sys.exit("Only for the test machine: it makes and removes services and folders in /home/deck. (There: DECK_REAL_TEST=1)")

REPO, ROOT = Path(sys.argv[1]).resolve(), HOME / "Game Save Manager"          # a space in the name, as people have it
NAS, LOCAL, SAVES, APPS = HOME / "nas", HOME / "local", HOME / "saves", HOME / "apps"
UNITS = HOME / ".config" / "systemd" / "user"
failed = 0


def report(name, ok, detail=""):
    global failed
    failed += not ok
    print(f"{'PASS' if ok else 'FAIL'} {name}  {'' if ok else str(detail)[:1500]}", flush=True)


def gsm(*words, **more):
    done = subprocess.run([sys.executable, "-B", str(ROOT / "savemanager.py"), *words], capture_output=True, text=True, timeout=180,
                          stdin=subprocess.DEVNULL, **more)
    return done.returncode, done.stdout + done.stderr


def ctl(*words):
    done = subprocess.run(["systemctl", "--user", *words], capture_output=True, text=True)
    return done.stdout.strip() + done.stderr.strip()


def until(test, seconds=90):
    end = time.monotonic() + seconds

    while time.monotonic() < end:
        if test():
            return True
        time.sleep(1)

    return bool(test())


def save(game, text):
    file = SAVES / game / "slot.sav"
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text)


def stored(game):
    try:
        return (NAS / game / "Current" / "slot.sav").read_text()
    except OSError:
        return None


def versions(game):
    folder = NAS / game / "Versions"
    return sorted(p.name for p in folder.iterdir()) if folder.is_dir() else []


def logs():
    return "\n".join(f"== {p.name}\n" + "\n".join(p.read_text(errors="replace").splitlines()[-40:]) for p in sorted((ROOT / "Logs").rglob("*.log")))


for folder in (NAS, LOCAL, SAVES, APPS):
    folder.mkdir(exist_ok=True)

ROOT.mkdir(exist_ok=True)
for file in REPO.glob("*.py"):
    shutil.copy2(file, ROOT / file.name)
shutil.copy2(REPO / "CHANGES.txt", ROOT)
shutil.copy2(REPO / "examples" / "V14-GUIDE - Example.txt", ROOT / "V14-GUIDE.txt")

for app in ("watchgame", "launchgame", "killgame"):
    shutil.copy2(os.path.realpath("/usr/bin/python3"), APPS / app)      # Ubuntu's sleep only works under its own name
SLEEP = ["-c", "import sys, time; time.sleep(float(sys.argv[1]))"]
(APPS / "script game.py").write_text("import sys, time\ntime.sleep(float(sys.argv[1]))\n")

games = [{"Name": "Watch Game", "Process": "watchgame"}, {"Name": "Launch Game", "Process": "launchgame"}, {"Name": "Kill Game", "Process": "killgame"},
         {"Name": "Script Game", "Process": "script game.py"}, {"Name": "Busy Game", "Process": "busygame"}]
for game in games:
    game["SourceSteamDeck"] = str(SAVES / game["Name"])
    save(game["Name"], "one")
(ROOT / "Games.json").write_text(json.dumps({"Settings": {"DeviceNames": {"SteamDeck": "Deck"}, "SharedConfig": False, "WaitAfterGameExitSeconds": 2,
    "BackupRoots": {"SteamDeck": str(NAS)}, "FallbackRoots": {"SteamDeck": str(LOCAL)}}, "Games": games}, indent=1))

try:
    code, text = gsm("version")
    report("1 the program starts here", code == 0 and "Game Save Manager" in text, text)
    code, text = gsm("backup")
    report("2 the first backup of every game", all(stored(g["Name"]) == "one" for g in games), text)

    # ---- the watcher as a real service
    code, text = gsm("pcwatch", "--install")
    unit = next(iter(UNITS.glob("*watcher.service")), None)
    report("3 pcwatch --install: systemd took it and it runs", code == 0 and unit is not None and until(lambda: ctl("is-active", unit.name) == "active", 20),
           text + ctl("status", "--no-pager", unit.name if unit else "none"))
    report("4 pcwatch --status says that it runs", until(lambda: "running" in gsm("pcwatch", "--status")[1].lower(), 30), gsm("pcwatch", "--status")[1])
    time.sleep(6)

    game = subprocess.Popen([str(APPS / "watchgame"), *SLEEP, "9"])
    time.sleep(7); save("Watch Game", "two"); game.wait()
    report("5 a game without the launch option is backed up when it closes", until(lambda: stored("Watch Game") == "two"), logs())
    game = subprocess.Popen([sys.executable, str(APPS / "script game.py"), "9"])
    time.sleep(7); save("Script Game", "two"); game.wait()
    report("6 also a game that is a script", until(lambda: stored("Script Game") == "two"), logs())
    time.sleep(8)
    report("7 each of them once", len(versions("Watch Game")) == 1 and len(versions("Script Game")) == 1, (versions("Watch Game"), versions("Script Game")))

    # ---- launch, and the watcher beside it
    env = dict(os.environ, SteamAppId="123")
    line = lambda name, app: [sys.executable, "-B", str(ROOT / "savemanager.py"), "launch", name, "--", str(APPS / app), *SLEEP]
    run = subprocess.Popen(line("Launch Game", "launchgame") + ["12"], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, stdin=subprocess.DEVNULL)
    time.sleep(9); save("Launch Game", "two"); text = run.communicate(timeout=120)[0]
    time.sleep(12)
    report("8 a game with the launch option: backed up, and only once", stored("Launch Game") == "two" and len(versions("Launch Game")) == 1,
           (versions("Launch Game"), text, logs()))

    run = subprocess.Popen(line("Kill Game", "killgame") + ["60"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, start_new_session=True)
    time.sleep(10); save("Kill Game", "two"); os.killpg(run.pid, signal.SIGKILL); run.wait()
    subprocess.run(["pkill", "-x", "killgame"])
    report("9 Steam's Exit game ends launch and the game together: still backed up", until(lambda: stored("Kill Game") == "two", 120), logs())
    time.sleep(12)
    report("10 and only once", len(versions("Kill Game")) == 1, (versions("Kill Game"), logs()))

    # ---- one watcher, and it comes back
    first = ctl("show", "-p", "MainPID", "--value", unit.name)
    done = subprocess.run([sys.executable, "-B", str(ROOT / "savemanager.py"), "pcwatch"], capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)      # it gives the first one 30 s to end
    report("11 a second watcher does not start", ctl("show", "-p", "MainPID", "--value", unit.name) == first, done.stdout + done.stderr)
    os.kill(int(first), signal.SIGKILL)
    report("12 a watcher that was killed is started again", until(lambda: ctl("show", "-p", "MainPID", "--value", unit.name) not in ("0", first, "")
                                                                 and ctl("is-active", unit.name) == "active", 90), ctl("status", "--no-pager", unit.name))
    time.sleep(8)
    game = subprocess.Popen([str(APPS / "watchgame"), *SLEEP, "9"]); time.sleep(7); save("Watch Game", "three"); game.wait()
    report("13 and does its work", until(lambda: stored("Watch Game") == "three"), logs())

    # ---- the NAS is away, then back
    code, text = gsm("sendwaiting", "--install")
    timer = next(iter(UNITS.glob("*.timer")), None)
    report("14 sendwaiting --install: the timer is on", code == 0 and timer is not None and ctl("is-active", timer.name) == "active", text)
    NAS.rename(HOME / "nas-away"); save("Busy Game", "two"); gsm("backup", "Busy Game")
    here = (LOCAL / "Busy Game" / "Current" / "slot.sav")
    kept = here.is_file() and here.read_text() == "two"
    (HOME / "nas-away").rename(NAS)
    ctl("start", timer.name.replace(".timer", ".service"))
    report("15 a backup made without the NAS is sent by the timer's service when it is back", kept and until(lambda: stored("Busy Game") == "two", 60),
           (kept, stored("Busy Game"), ctl("status", "--no-pager", timer.name.replace(".timer", ".service")), logs()))

    # ---- six programs at once
    save("Busy Game", "three" * 1000)
    many = [subprocess.Popen([sys.executable, "-B", str(ROOT / "savemanager.py"), *w], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, stdin=subprocess.DEVNULL)
            for w in (["backup", "Busy Game"], ["backup"], ["sync"], ["backup", "Busy Game"], ["sync"], ["backup"])]
    texts = [p.communicate(timeout=300)[0] for p in many]
    left = [str(p) for p in NAS.rglob("*") if p.name.endswith((".gsm-part", ".partial", ".part", ".tmp"))]
    report("16 six programs at once: the save is whole, nothing half is left", stored("Busy Game") == "three" * 1000 and not left and not any("Traceback" in t for t in texts),
           (left, [t[-300:] for t in texts]))
    code, text = gsm("health")
    report("17 the health check runs through and says nothing about a crash", "Result:" in text and "Traceback" not in text, text)

    # ---- away again
    one, two = gsm("pcwatch", "--remove"), gsm("sendwaiting", "--remove")
    report("18 --remove: both are gone", not list(UNITS.glob("*.service")) + list(UNITS.glob("*.timer")) and until(lambda: ctl("is-active", unit.name) != "active", 30), (one, two, ctl("list-units", "--no-pager")))
    report("19 no crash was written down", not (ROOT / "Logs" / "crash.log").is_file(), logs())
except Exception as error:
    report("the test ran to its end", False, repr(error) + "\n" + logs())

print(f"\n{failed} failed", flush=True)

sys.exit(1 if failed else 0)
