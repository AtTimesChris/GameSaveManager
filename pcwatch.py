"""
15.1.0: the PC watcher. Notices when a game, emulator or recomp that was opened WITHOUT this program is closed, and then does
what 'launch' does after a game: keep in step, backup, NAS. While nothing is open it fetches newer saves from the NAS.

  python savemanager.py pcwatch            try it in this window (Ctrl+C ends it)
  python savemanager.py pcwatch --install  start it with Windows (a shortcut in your Startup folder) and now
  python savemanager.py pcwatch --remove   take that away and stop it
  python savemanager.py pcwatch --status
Windows starts it with 'pcwatch --auto' (pythonw, no window): that one only runs while the setting PcWatch is on.

It only compares names of running programs (every 5 seconds, from Windows itself). Backups run as a separate savemanager.py, so a
fault there cannot stop the watcher. It never asks: what needs a choice goes to NEEDS YOU, with a notice in the corner.
A game started through 'launch' is left to 'launch'. A game without a program name (Process) in Games.json cannot be seen: it is
not fetched either, because nobody could tell that it is open; Sync all does those. Design: docs/WATCHER_PLAN.md.
"""
import json, os, re, subprocess, sys, time
from datetime import datetime
from pathlib import Path

LOOK = 5                    # seconds between two looks
MINUTE = 60                 # settings, version, open programs whose save is quiet
QUIET = 10                  # a save that changed less than this many seconds ago is still being written
QUIET_OPEN = 300            # the program is still open: back up when its save rested this long
STILL_WRITING = 600         # a save that still looks fresh this long after its program closed has a wrong date: go on
FETCH = 1800                # newer saves from the NAS while nothing is open
LINK = "Game Save Manager watcher.lnk"


# ---------------------------------------------------------------- Windows
def running_programs():
    """({program names, small letters, without .exe}, {process numbers}) straight from Windows: no other program is started."""
    import ctypes
    from ctypes import wintypes

    class Entry(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                    ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
                    ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long), ("dwFlags", wintypes.DWORD),
                    ("szExeFile", ctypes.c_wchar * 260)]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    kernel.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    kernel.Process32FirstW.argtypes = kernel.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(Entry)]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    names, numbers = set(), set()
    snapshot = kernel.CreateToolhelp32Snapshot(2, 0)

    if snapshot in (None, wintypes.HANDLE(-1).value):
        raise OSError("Windows gave no list of programs")

    try:
        entry = Entry()
        entry.dwSize = ctypes.sizeof(Entry)
        more = kernel.Process32FirstW(snapshot, ctypes.byref(entry))

        while more:
            names.add(plain(entry.szExeFile))
            numbers.add(entry.th32ProcessID)
            more = kernel.Process32NextW(snapshot, ctypes.byref(entry))
    finally:
        kernel.CloseHandle(snapshot)

    return names, numbers


def only_one(folder):
    """Windows keeps this name while the watcher lives (also after a crash or a restart nothing is left over). None = one runs already."""
    import ctypes, hashlib
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.restype = wintypes.HANDLE
    kernel.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    name = "Local\\GameSaveManager-watcher-" + hashlib.sha256(str(folder).lower().encode("utf-8")).hexdigest()[:16]
    handle = kernel.CreateMutexW(None, False, name)

    if not handle or ctypes.get_last_error() == 183:        # ERROR_ALREADY_EXISTS
        return None

    return handle


def let_go(handle):
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle(handle)


def hidden(command, **more):
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags, **more)


def show_notice(title, text):
    """A notice in the corner. The text goes through the environment, so a game's name can never become a command."""
    script = ("Add-Type -AssemblyName System.Windows.Forms,System.Drawing; $n = New-Object System.Windows.Forms.NotifyIcon; "
              "$n.Icon = [System.Drawing.SystemIcons]::Warning; $n.Visible = $true; "
              "$n.ShowBalloonTip(10000, $env:GSM_TITLE, $env:GSM_TEXT, 'Warning'); Start-Sleep 11; $n.Dispose()")

    try:
        hidden(["powershell", "-NoProfile", "-NonInteractive", "-Command", script], timeout=40,
               env=dict(os.environ, GSM_TITLE=title[:60], GSM_TEXT=text[:200]))
    except Exception:
        pass


def python_exe(windowless=False):
    folder, name = Path(sys.executable).parent, "pythonw.exe" if windowless else "python.exe"
    return str(folder / name) if (folder / name).is_file() else sys.executable


def plain(name):
    name = str(name).strip().lower()
    return name[:-4] if name.endswith(".exe") else name


# ---------------------------------------------------------------- the watcher
class Watcher:
    """Everything that touches the outside (program list, clock, other programs, notices) is handed in, so tests need none of it."""

    def __init__(self, sm, platform="Windows", running=running_programs, clock=time.time, command=None, notice=show_notice, auto=False):
        self.sm, self.platform, self.running, self.clock = sm, platform, running, clock
        self.command, self.notice = command or self.run_command, notice
        self.open, self.closed = {}, {}                     # program -> {"since", "ours", "saved"}; program -> that + "at"
        self.told, self.stamp, self.next_minute, self.next_fetch = {}, None, 0, 0
        self.last, self.auto, self.again, self.changing = "nothing yet", auto, False, None
        self.month, self.waiting = f"{datetime.now():%m}", set()
        self.load()

    # ---- settings
    def files_stamp(self):
        stamp = []

        for name in ("Games.json", "SwitchTitles.json", "savemanager.py", "pcwatch.py", "instep.py"):
            try:
                stamp.append((self.sm.SCRIPT_DIR / name).stat().st_mtime_ns)
            except OSError:
                stamp.append(0)

        return stamp

    def load(self):
        """Which program belongs to which games. Read again when Games.json changed."""
        sm, stamp = self.sm, self.files_stamp()
        config = sm.expand_games(sm.load_config(), self.platform)        # a half-saved file stops here: the old lists stay
        self.config, self.stamp = config, stamp[:2] + (self.stamp or stamp)[2:]
        self.settings = self.config.get("Settings", {})
        self.device = sm.get_device_name(self.settings, self.platform)
        self.games, self.programs, self.friends, self.paths, self.covers = {}, {}, {}, {}, {}

        for game in self.config["Games"]:
            if self.platform in game.get("SkipOn", []):
                continue

            paths = [sm.resolve_source(game, self.settings, self.platform)] + [Path(c["path"]) for c in game.get("SwitchCopies") or []]
            paths = [Path(p) for p in paths if p]

            if paths:
                self.games[game["Name"]], self.paths[game["Name"]] = game, paths

                for name in sm.process_names(game):
                    self.programs.setdefault(plain(name), set()).add(game["Name"])

        if self.settings.get("KeepInStep", True):
            import instep
            titles = {str(g.get("SwitchTitleID", "")).upper(): n for n, g in self.games.items() if g.get("SwitchTitleID")}

            for group in instep.groups(sm, self.settings, self.platform):
                programs = {plain(p) for c in group["copies"] for p in c["process"]}
                game = titles.get(group["title"]) if group["title"] else None
                inside = lambda a, b: a == b or a in b.parents or b in a.parents
                entries = {n for n, g in self.games.items() if not g.get("SwitchTitleID")
                           and any(inside(c["path"], p) for c in group["copies"] for p in self.paths[n][:1])}
                members = {game} if game else entries       # the shared Switch entry, else the entries with these folders

                for program in programs:
                    self.friends.setdefault(program, set()).update(programs)
                    self.programs.setdefault(program, set()).update(members)

                for name in entries:                        # 'launch' of a recomp's own entry looks after the Switch entry too
                    self.covers.setdefault(sm.safe_name(name), set()).update(members | {name})

                if game:
                    self.paths[game] = self.paths[game] + [c["path"] for c in group["copies"]]

    def reload(self):
        """load(), but a file that is being saved or has a mistake in it never stops the watcher."""
        try:
            self.load()
            self.broken = None
        except Exception as error:
            if getattr(self, "broken", None) != str(error):
                self.broken = str(error)
                self.problem("settings", f"Games.json could not be read, the games known before are still watched ({error}).")

    def launched(self, numbers):
        """{name in the lock file} of every 'launch' that is busy now (its process number is in use)."""
        start, found = f"{self.sm.safe_name(self.device)}-launch-", set()

        for lock in (self.sm.SCRIPT_DIR / "State").glob(start + "*.lock"):
            try:
                if int(lock.read_text(encoding="utf-8").strip()) in numbers:
                    found.add(lock.name[len(start):-5])
            except (OSError, ValueError):
                continue

        return found

    def owned_by_launch(self, program, launched):
        """The games of this program that 'launch' looks after itself."""
        mine, owned = self.programs.get(program, set()), set()

        for leaf in launched:
            group = self.sm.safe_name(self.sm.group_lock_name("x"))[:-1]

            if leaf.startswith(group) and leaf not in self.covers:          # 'launchgroup Switch' looks after every Switch game
                self.covers[leaf] = {g["Name"] for g in self.sm.group_games(self.config, self.platform, leaf[len(group):])}

            owned |= {n for n in mine if self.sm.safe_name(n) == leaf} | (self.covers.get(leaf, set()) & mine)

        return owned

    def newest(self, name):
        newest = 0

        for path in self.paths.get(name, ()):
            try:
                newest = max(newest, self.sm.newest_time(path) if path.exists() else 0)
            except OSError:
                continue

        return newest

    # ---- what it does
    def run_command(self, *words):
        """savemanager.py as a program of its own. Returns its exit code."""
        try:
            return hidden([python_exe(), str(self.sm.SCRIPT_DIR / "savemanager.py"), *words], cwd=str(self.sm.SCRIPT_DIR), timeout=1800).returncode
        except (subprocess.TimeoutExpired, OSError):
            return -1

    def log(self, text, problem=False):
        self.last = f"{datetime.now():%d-%m %H:%M} {text}"
        (self.sm.plog.warning if problem else self.sm.plog.info)("PCWATCH  %s", text)

    def problem(self, key, text):
        """In the log each time; a notice once a day for the same thing."""
        self.log("problem: " + text, True)
        today = f"{datetime.now():%Y-%m-%d}"

        if self.told.get(key) != today:
            self.told[key] = today
            self.notice("Game Save Manager", text)

    def needs_you(self):
        """A notice for each choice that is new since the last time."""
        try:
            waiting = set(self.sm.waiting_conflicts(self.device)) | set(self.sm.step_waiting(self.device))
        except Exception:
            return

        for name in sorted(waiting - self.waiting):
            self.problem("choice " + name, f"{name}: two different saves. Open Game Save Manager and press X to choose.")

        self.waiting = waiting

    def save(self, program, games, step):
        if step and self.command("instep", "--yes") not in (0, None):
            self.problem("instep", "Emulators and recomps could not be brought in step (see the log).")

        for name in games:
            if self.command("backup", name) in (0, None):
                waits = name in self.sm.waiting_conflicts(self.device)
                self.log(f"{program}: {name} {'waits for your choice (NEEDS YOU)' if waits else ('in step, ' if step else '') + 'backed up'}")
            else:
                self.problem("backup " + name, f"{name} could not be backed up (see the log).")

        self.needs_you()

    def changed(self, program, since):
        return sorted(n for n in self.programs.get(program, ()) if n in self.games and self.newest(n) > since)

    def after(self, program, session, names, now):
        """A watched program is gone. True = dealt with."""
        wait = float(self.settings.get("WaitAfterGameExitSeconds", 5))

        if now - session["at"] < wait or (self.friends.get(program, set()) - {program}) & (names & set(self.open)):
            return False                                    # its launcher or another program with the same save is still open

        if self.busy():
            return False                                    # a backup or sync by hand is running: after it

        if self.files_stamp()[:2] != self.stamp[:2]:
            self.reload()

        games = [n for n in self.changed(program, session["since"]) if n not in session["ours"]]
        step = program in self.friends

        if session["ours"] and not games:
            self.log(f"{program} closed: started through the program, nothing to do")
            return True

        if any(now - self.newest(n) < QUIET for n in games) and now - session["at"] < STILL_WRITING:
            return False                                    # still being written (a file dated in the future: not for ever)

        if not games and not step:
            return True

        self.log(f"{program} closed: {', '.join(games) or 'no save changed'}")
        self.save(program, [n for n in games if self.newest(n) > session["saved"]], step)
        return True

    def busy(self):
        """Is another Game Save Manager backing up or syncing? Its turn is never taken away."""
        with self.sm.save_turn("backup", say=False) as free:
            return not free

    def look(self):
        """One look. Returns False when the watcher should end or start again."""
        now = self.clock()

        if self.file("stop").exists():
            self.file("stop").unlink(missing_ok=True)
            return False

        names, numbers = self.running()
        launched = self.launched(numbers)

        for program in self.programs:
            if program in names and program not in self.open:
                back = self.closed.pop(program, None)       # opened again before we were done: one session
                self.open[program] = {"since": back["since"] if back else now - LOOK - 1,
                                      "ours": back["ours"] if back else set(), "saved": back["saved"] if back else 0}

        for program, session in list(self.open.items()):
            if program in names:
                session["ours"] |= self.owned_by_launch(program, launched) if launched else set()
            else:
                self.closed[program] = dict(self.open.pop(program), at=now)

        for program in list(self.closed):
            session = self.closed.get(program)

            if session is None:
                continue                                    # went together with a friend

            friends = [p for p in self.closed if p != program and p in self.friends.get(program, ())]
            together = [session] + [self.closed[p] for p in friends]        # a launcher and its game: one session
            session = {"since": min(t["since"] for t in together), "at": max(t["at"] for t in together),
                       "saved": max(t["saved"] for t in together), "ours": set().union(*(t["ours"] for t in together))}

            try:
                done = self.after(program, session, names, now)
            except Exception as error:                      # one game's problem: the others go on
                self.sm.plog.exception("PCWATCH  problem: %s", error)
                self.problem("after " + program, f"{program} closed, but its save could not be looked after (see the log).")
                done = True

            if done:
                for name in [program] + friends:
                    self.closed.pop(name, None)

        if now >= self.next_minute:
            self.next_minute = now + MINUTE
            return self.every_minute(now)

        return True

    def every_minute(self, now):
        sm, stamp = self.sm, self.files_stamp()

        if stamp[:2] != self.stamp[:2]:
            self.reload()

        if self.auto and not self.settings.get("PcWatch", False):
            self.log("switched off in the settings")
            return False

        if stamp[2:] != self.stamp[2:] or self.month != f"{datetime.now():%m}":
            # A new version, or a new month's log: start again. Not while a game is open (this session would be forgotten; its
            # backup runs the new version anyway), and not while Upgrade may still be copying files.
            if self.changing == stamp[2:] and not self.open and not self.closed:
                self.again = True
                return False

            self.changing = stamp[2:]

        for program, session in self.open.items():          # e.g. Lichii's window stays open after the game
            if not self.busy():
                ready = [n for n in self.changed(program, max(session["since"], session["saved"]))
                         if n not in session["ours"] and now - self.newest(n) > QUIET_OPEN]

                if ready:
                    self.log(f"{program} is still open, its save has rested: {', '.join(ready)}")
                    self.save(program, ready, False)
                    session["saved"] = now

        if not self.open and not self.closed and now >= self.next_fetch and not self.busy() and not self.launched(self.running()[1]):
            self.next_fetch = now + FETCH
            self.fetch()

        try:
            sm.write_json_atomic(self.file("json"), {"pid": os.getpid(), "version": sm.__version__, "last": self.last,
                                                     "beat": datetime.now().isoformat(timespec="seconds"), "open": sorted(self.open)})
        except OSError:
            pass

        return True

    def file(self, ending):
        return self.sm.SCRIPT_DIR / "State" / f"{self.sm.safe_name(self.device)}-pcwatch.{ending}"

    def fetch(self):
        """Nothing is open: newer saves of the other device. Only the safe ones; two changed saves go to NEEDS YOU."""
        sm = self.sm
        primary, _ = sm.get_roots(self.settings, self.platform)

        if sm.holiday_mode(self.settings, self.platform) or not primary or not sm.reachable(primary):
            return

        fetched = 0
        seen = set().union(*self.programs.values()) if self.programs else set()

        for name, game in self.games.items():
            if name not in seen:
                continue                                    # no program name known: it may be open right now

            try:
                meta = sm.read_meta(sm.game_dir(primary, name))

                if not meta.get("digest") or meta.get("last_device") in (None, self.device) or meta["digest"] == sm.get_base(self.device, name):
                    continue

                names, numbers = self.running()

                if names & set(self.programs) or self.launched(numbers):
                    self.log("a game was opened: fetching goes on later")
                    self.next_fetch = 0
                    return

                with sm.save_turn("backup", say=False) as free:
                    if not free:
                        self.next_fetch = 0                 # you are syncing: look again in a minute
                        return

                    text = sm.pull_now(sm.newest_switch_copy(game, self.platform), self.config, self.platform)

                if text.startswith("Fetched"):
                    fetched += 1
                    self.log(f"{name}: {text.split('.')[0]}")
                elif text.startswith("Both devices"):
                    sm.note_conflict(self.device, name, "changed on both devices")
            except Exception as error:
                self.log(f"problem: {name} could not be checked ({error})", True)

        if fetched:
            self.reload()

        self.needs_you()


# ---------------------------------------------------------------- command
def startup_link():
    return Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / LINK


def start_hidden(sm):
    flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    subprocess.Popen([python_exe(True), str(sm.SCRIPT_DIR / "savemanager.py"), "pcwatch", "--auto"], cwd=str(sm.SCRIPT_DIR), creationflags=flags,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)


def status(sm, device):
    """(does it run, text)"""
    try:
        data = json.loads((sm.SCRIPT_DIR / "State" / f"{sm.safe_name(device)}-pcwatch.json").read_text(encoding="utf-8"))
        age = (datetime.now() - datetime.fromisoformat(data["beat"])).total_seconds()
    except (OSError, ValueError, KeyError):
        return False, "not running (More tools > PC watcher, or: pcwatch --install)"

    if age > 4 * MINUTE + 1800 * bool(data.get("open")):
        return False, f"not running (last sign {data['beat'].replace('T', ' ')})"

    return True, f"running (v{data.get('version')}), last: {data.get('last')}"


def install(sm):
    link, quote = startup_link(), lambda p: str(p).replace("'", "''")
    script = (f"$s = (New-Object -ComObject WScript.Shell).CreateShortcut('{quote(link)}'); $s.TargetPath = '{quote(python_exe(True))}'; "
              f"$s.Arguments = '\"{quote(sm.SCRIPT_DIR / 'savemanager.py')}\" pcwatch --auto'; $s.WorkingDirectory = '{quote(sm.SCRIPT_DIR)}'; "
              "$s.Description = 'Game Save Manager: notices games that are closed'; $s.Save()")
    hidden(["powershell", "-NoProfile", "-NonInteractive", "-Command", script], timeout=60)
    return link.is_file()


def switch(sm, on):
    """The setting PcWatch in Games.json (with the usual dated copy first). True when it is now what was asked."""
    def change(data):
        if bool(data.setdefault("Settings", {}).get("PcWatch", False)) == on:
            return False

        data["Settings"]["PcWatch"] = on

    sm.edit_games_json(change)
    return bool(sm.load_config().get("Settings", {}).get("PcWatch", False)) == on


def run(sm, config, platform, args):
    if platform != "Windows":
        print("The watcher is for the PC. On the Deck every game goes through the launch option.")
        return 1

    device = sm.get_device_name(config.get("Settings", {}), platform)

    if getattr(args, "status", False):
        print("  PC watcher: " + status(sm, device)[1] + f"\n  Starts with Windows: {'yes' if startup_link().is_file() else 'no'}")
        return 0

    if getattr(args, "install", False):
        if not switch(sm, True):
            print("The setting PcWatch could not be switched on, so nothing was changed.")
            return 1

        if not install(sm):
            print("The shortcut in the Startup folder could not be made.")
            return 1

        (sm.SCRIPT_DIR / "State" / f"{sm.safe_name(device)}-pcwatch.stop").unlink(missing_ok=True)
        start_hidden(sm)
        sm.plog.info("PCWATCH  starts with Windows from now on")
        print(f"Done: the watcher starts with Windows and is started now.\n  {startup_link()}\nTake it away with: pcwatch --remove")
        return 0

    if getattr(args, "remove", False):
        startup_link().unlink(missing_ok=True)
        (sm.SCRIPT_DIR / "State" / f"{sm.safe_name(device)}-pcwatch.stop").write_text("stop", encoding="utf-8")
        switch(sm, False)
        sm.plog.info("PCWATCH  removed from the Windows start")
        print("Done: it does not start with Windows any more, and a running one ends within a few seconds.")
        return 0

    auto = getattr(args, "auto", False)

    if auto and not config.get("Settings", {}).get("PcWatch", False):
        sm.plog.info("PCWATCH  not started: switched off in the settings")
        return 0

    mine = None

    for _ in range(6):                                      # the one before may just be ending (a new version)
        mine = only_one(sm.SCRIPT_DIR)

        if mine:
            break

        time.sleep(1)

    if not mine:
        print("The watcher runs already.")
        return 0

    for name in ("stdout", "stderr"):                       # pythonw has none
        if getattr(sys, name) is None:
            setattr(sys, name, open(os.devnull, "w", encoding="utf-8"))

    watcher = Watcher(sm, platform, auto=auto)
    watcher.file("stop").unlink(missing_ok=True)            # left by a --remove when none was running
    watcher.next_fetch = time.time() + 2 * MINUTE            # let Windows and the network come up first
    watcher.waiting = set(sm.waiting_conflicts(device)) | set(sm.step_waiting(device))
    watcher.log(f"started, {len(watcher.programs)} programs known")
    faults = 0

    if not auto:
        print("The PC watcher runs in this window. Open and close a game, then read the PCWATCH lines in the program log.\nCtrl+C ends it.")

    while True:
        try:
            if not watcher.look():
                break

            faults = 0
            time.sleep(LOOK)
            continue
        except KeyboardInterrupt:
            break
        except Exception as error:
            faults += 1
            sm.plog.exception("PCWATCH  problem: %s", error)

            if faults >= 10:
                watcher.problem("watcher", "The watcher had to stop (see the log).")
                break

        time.sleep(LOOK)

    watcher.log("starts again (new version or month)" if watcher.again and auto else "stopped")
    watcher.file("json").unlink(missing_ok=True)            # the sign of life: Status says at once that it stopped
    let_go(mine)                                            # before the next one starts, or that one would find this one

    if watcher.again and auto:
        start_hidden(sm)
    elif watcher.again:
        print("The program was updated (or a new month began): start the watcher again.")

    return 0
