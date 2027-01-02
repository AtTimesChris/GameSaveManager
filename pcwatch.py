"""
15.1.0: the watcher (first for the PC, now also for the Deck). Notices when a game, emulator or recomp that was opened WITHOUT this program is closed, and then does
what 'launch' does after a game: keep in step, backup, NAS. While nothing is open it fetches newer saves from the NAS.

  python savemanager.py pcwatch            try it in this window (Ctrl+C ends it)
  python savemanager.py pcwatch --install  start it with Windows (a shortcut in your Startup folder) and now
  python savemanager.py pcwatch --remove   take that away and stop it
  python savemanager.py pcwatch --status
  python savemanager.py pcwatch --names    games without a program name: proposes one, asks about each (15.9.1)
Windows starts it with 'pcwatch --auto' (pythonw, no window): that one only runs while the setting PcWatch is on.

On the Deck the same commands use a service of your own user (systemd, no password; a SteamOS update keeps it). There the service itself
is the switch, not PcWatch, which all devices share. It does keep in step and the backup, and since 15.9.36 it fetches newer saves while
no game is open (something_open; setting DeckWatchFetch): launchwatch (after Steam's Exit game) and the timer of sendwaiting.py keep their own work. --status also lists the games that cannot be watched there.

It only compares names of running programs (every 5 seconds, from Windows itself, on the Deck from /proc). Backups run as a separate savemanager.py, so a
fault there cannot stop the watcher. It never asks: what needs a choice goes to NEEDS YOU, with a notice in the corner.
A game started through 'launch' is left to 'launch'. A game without a program name (Process) in Games.json cannot be seen: it is
not fetched either, because nobody could tell that it is open; Sync all does those (the Deck fetches it in gaming mode, where Steam starts everything). Design: docs/WATCHER_PLAN.md.
"""
import json, os, re, shutil, subprocess, sys, time
from datetime import datetime
from pathlib import Path

LOOK = 5                    # seconds between two looks
MINUTE = 60                 # settings, version, open programs whose save is quiet
QUIET = 10                  # a save that changed less than this many seconds ago is still being written
OPEN_MOST = 900             # 16.3: the program is still open and its save never rests: at the latest after this long
QUIET_OPEN = 300            # the program is still open: back up when its save rested this long
STILL_WRITING = 600         # a save that still looks fresh this long after its program closed has a wrong date: go on
WOKE = 60                   # 15.9.36: this long without a look: the Deck slept
WAKING = 600                # after that the network needs a while: the NAS is asked every minute for this long
SLOW = 5                    # seconds for one small file on the NAS: then it hangs
RETRY = 3600                # 15.9.35: a backup that failed is tried again after this long
UNSEEN = 600                # 15.9.35: the Deck: saves that changed while no known program was open
FETCH = 1800                # newer saves from the NAS while nothing is open
RINGS = 120                 # 16.0: many uploads on the other device, one after the other: a whole look at most this often
AWAY = 300                  # 16.0: the NAS does not answer: the other devices' bells are asked for again after this
CHECK_EVERY = 20 * 3600                                     # 15.9.10: a few backups on the NAS are read and compared once a day
LAUNCH_LIMIT = 1800         # a 'launch' that is still busy this long after its game closed is not waited for any more
LINK = "Game Save Manager watcher.lnk"
UNIT = "game-save-manager-watcher.service"      # the Deck. Not "...-watch-<number>": those are the helpers of 'launch'
AGAIN_CODE = 75             # "start me again" (new version or month): systemd's Restart=on-failure does it


def on_windows():
    """The system this runs on (the platform in Games.json can be another one in a test)."""
    return sys.platform.startswith("win")


def running_programs():
    """({program names, small letters, without .exe}, {process numbers}); no other program is started for it."""
    return windows_programs() if on_windows() else proc_programs()


# ---------------------------------------------------------------- the Deck / Linux
INTERPRETER = re.compile(r"(python|pypy)[\d.]*|bash|sh|dash|zsh|perl|ruby|node|mono|java|env|ld-linux.*")


def proc_commands(proc="/proc"):
    """[(process number, its command line as a list of words)]. Kernel threads and ended programs nobody cleared away have none: left out."""
    found = []

    for entry in os.scandir(proc):
        if not entry.name.isdigit():
            continue

        try:
            data = (Path(entry.path) / "cmdline").read_bytes()
        except PermissionError:
            found.append((int(entry.name), []))             # it runs, more we may not know
            continue
        except OSError:
            continue                                        # ended just now

        if data.strip(b"\0"):
            found.append((int(entry.name), [w for w in data.decode("utf-8", "replace").split("\0") if w]))

    return found


def command_names(words):
    """
    The names one command line stands for: the program itself, a Windows program anywhere on it (Proton), the script behind an
    interpreter. Never another word: a folder called 'eden' is not the program eden. The save manager's own command lines, and
    Steam's around them, name the game without being it: they give nothing.
    """
    if not words or any("savemanager.py" in w.lower() for w in words):
        return set()

    base = lambda word: plain(word.replace("\\", "/").rsplit("/", 1)[-1])
    names = {base(words[0])} | {base(w) for w in words[1:] if w.strip().lower().endswith(".exe")}

    if INTERPRETER.fullmatch(base(words[0])):
        for word in words[1:]:
            if word in ("-c", "-m"):
                break                                       # a line of code or a module, no script

            if not word.startswith("-"):
                names.add(base(word))
                break

    return names - {""}


# 15.9.35 (TODO 351): an emulator has another program name on each system and in each package: duckstation-qt-x64-ReleaseLTCG.exe on the PC,
# duckstation-qt, DuckStation-x64.AppImage or EmuDeck's duckstation.sh on the Deck. Games.json holds one of them, mostly the PC's.
EMULATORS = ("duckstation", "pcsx2", "rpcs3", "shadps4", "ppsspp", "dolphin", "citra", "azahar", "ryujinx", "ryubing", "eden", "suyu", "citron", "lichii", "yuzu", "sudachi", "torzu",
             "retroarch", "cemu", "xemu", "melonds", "mgba", "vita3k")
EMULATOR_NAME = re.compile(rf"({'|'.join(EMULATORS)})(?:[-_.]?(?:qt|sdl|emu|windows|x64|64|wx|launcher))*(?![a-z ])")


def emulator_of(name):
    """'duckstation' for each of its program names; None for a program that is no emulator."""
    found = EMULATOR_NAME.match(name)
    return {"ryubing": "ryujinx"}.get(found.group(1), found.group(1)) if found else None      # the same program under its newer name


def as_known(running, wanted):
    """
    The open programs on Linux, with the names that are watched: when any form of an emulator is open, each watched name of that emulator is.
    'dolphin' alone is the file manager of the Deck's desktop there, never the emulator (dolphin-emu).
    """
    running = set(running) - {"dolphin"}
    open_now = {emulator_of(name) for name in running} - {None}
    return running | {name for name in wanted if emulator_of(name) in open_now}


DESKTOP = ("plasmashell", "kwin_wayland", "kwin_x11", "gnome-shell")


def desktop_mode(commands):
    """
    Is this not gaming mode? There every game is started by Steam; on the desktop anything can start one, under a name that nobody knows. A gamescope on the
    desktop (Lutris and Heroic can use it for one game) is no gaming mode, and when it is not clear, it is the desktop. Without a desktop, Steam's
    own "-gamepadui" is as good a sign.
    """
    programs = {words[0].rsplit("/", 1)[-1] for _, words in commands if words} | {w.rsplit("/", 1)[-1] for _, words in commands for w in words[1:2]}
    return bool(programs & set(DESKTOP)) or not (any(name.startswith("gamescope") for name in programs) or any("-gamepadui" in words for _, words in commands))


def open_game(commands):
    """
    15.9.36: what is open on the Deck that may be a game, whoever knows it (None = nothing): a game that Steam started (its "reaper" stays until the last
    program of it has ended, also around our own launch and around this program in gaming mode), an emulator, a Windows program under Proton or Wine.
    """
    for _, words in commands:
        if any(w == "SteamLaunch" for w in words):
            return "a game (by Steam)"

        for name in command_names(words) - {"dolphin"}:
            if emulator_of(name):
                return name

        if words and not any("savemanager.py" in w.lower() for w in words):
            program = next((w for w in words if w.strip().lower().endswith(".exe")), None)

            if program and not re.search(r"(?i)[\\/]windows[\\/]", program):      # Wine's own services
                return re.split(r"[\\/]", program)[-1]

    return None


def proc_programs(proc="/proc"):
    """running_programs() for Linux. The numbers of the save manager's own programs are in it: launched() needs them."""
    commands = proc_commands(proc)

    if not commands:
        raise OSError("/proc gave no list of programs")     # never "everything was closed"

    return set().union(*(command_names(words) for _, words in commands)), {number for number, _ in commands}


def launch_helper(pid, proc="/proc"):
    """The Deck: does the helper of this 'launch' (launchwatch) still run? Then the backup is its work, also while it makes it."""
    if on_windows() and proc == "/proc":
        return False                                        # the PC has none

    return any(("launchwatch", str(pid)) in zip(words, words[1:]) for _, words in proc_commands(proc))


# ---------------------------------------------------------------- Windows
def windows_programs():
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


def windows_files():
    """15.9.1: the full paths of the open programs. One that Windows does not tell about (another user's, the system's) is left out."""
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    found = []

    for number in windows_programs()[1]:
        handle = kernel.OpenProcess(0x1000, False, number)  # PROCESS_QUERY_LIMITED_INFORMATION

        if handle:
            try:
                text, size = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)

                if kernel.QueryFullProcessImageNameW(handle, 0, text, ctypes.byref(size)):
                    found.append(text.value)
            finally:
                kernel.CloseHandle(handle)

    return found


def program_files(proc="/proc"):
    """15.9.1: the full paths of the open programs (on the Deck also a Windows program under Proton: Z: is the Deck's own disk)."""
    if on_windows() and proc == "/proc":
        return windows_files()

    found = []

    for _, words in proc_commands(proc):
        if any("savemanager.py" in w.lower() for w in words):
            continue

        found += [w for w in words[:1] if w.startswith("/")]
        found += [w[2:].replace("\\", "/") if w[1:2] == ":" else w for w in words if w.lower().endswith(".exe") and re.match(r"[zZ]:[\\/]|/", w)]

    return found


def only_one(folder):
    """The system keeps this name while the watcher lives (also after a crash or a restart nothing is left over). None = one runs already."""
    if not on_windows():
        import fcntl                                        # as save_turn does; programs started from here do not inherit the file
        (Path(folder) / "State").mkdir(parents=True, exist_ok=True)
        file = open(Path(folder) / "State" / "pcwatch.turn", "a+b")

        try:
            fcntl.flock(file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            return file
        except OSError:
            file.close()
            return None

    import ctypes, hashlib
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.restype = wintypes.HANDLE
    kernel.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    name = "Local\\GameSaveManager-watcher-" + hashlib.sha256(str(folder).lower().encode("utf-8")).hexdigest()[:16]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel.CreateMutexW(None, False, name)

    if handle and ctypes.get_last_error() == 183:           # ERROR_ALREADY_EXISTS: Windows still gave a handle to it.
        kernel.CloseHandle(handle)                          # 15.1.3: kept open, it held the name alive, so no later try could win
        return None

    return handle or None


def lives(folder):
    """15.7.0: does a watcher of this folder hold its name right now? None = the system could not say."""
    try:
        mine = only_one(folder)
    except Exception:
        return None

    if mine:
        let_go(mine)

    return not mine


def let_go(handle):
    if hasattr(handle, "close"):                            # Linux: closing the file gives the lock back
        handle.close()
        return

    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]

    if handle:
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
    except (OSError, ValueError, subprocess.SubprocessError):
        pass


FIRST_PROBLEM = 100                                         # 16.0: the lines that come and go in the icon's menu are numbered from here


def line_under(lines, place):
    """Does a line go under this one in the icon's menu? Under the first, between what it tells, the problems (16.0) and the fixed choices, and among those."""
    number, after = lines[place][0], lines[place + 1][0] if place + 1 < len(lines) else None
    return number in (2, 4) or number == 0 and (place == 0 or after != 0) or number >= FIRST_PROBLEM and after is not None and 0 < after < FIRST_PROBLEM


class Tray:
    """15.1.2: the watcher's icon by the clock. Its own thread runs a hidden window for the icon's messages; the menu says how it
    is and stops it. The balloon of this icon also carries the notices (no PowerShell needed while it runs)."""
    ITEMS = {1: "Open Game Save Manager", 2: "Show the program log", 3: "Stop the watcher (it starts again with Windows)",
             4: "Stop, and do not start it with Windows", 5: "What happened (list)", 6: "Show the panel (or click the icon)"}

    def __init__(self, sm, device, icon_file=None):
        self.sm, self.device, self.icon_file = sm, device, icon_file
        self.stop, self.hwnd, self.tip, self.ready, self.added = False, None, "Game Save Manager watcher", None, False
        self.games = {}                                     # 15.4.0: name -> game, for the names of games called by their ID
        self.others = []                                    # 15.9.33: the other devices' problems, as the watcher's last look at the NAS found them
        self.no_panel = False                               # 16.1: no window here (no tkinter): a click shows the menu
        self.problems, self.offered = [], []                # 16.0: this device's own (Watcher.to_solve), and the ones that stand in the menu that is open

    # ---- what a menu line does (tested without Windows)
    def choose(self, number):
        sm = self.sm

        if number in (1, 5):
            subprocess.Popen([python_exe(), str(sm.SCRIPT_DIR / "savemanager.py"), *(["events", "--wait"] if number == 5 else [])], cwd=str(sm.SCRIPT_DIR),
                             creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
        elif number == 6:
            self.show_panel()
        elif number >= FIRST_PROBLEM:                       # 16.0: in a window of its own: it asks which save, or says what was done
            entry = self.offered[number - FIRST_PROBLEM] if number - FIRST_PROBLEM < len(self.offered) else None

            if entry:
                subprocess.Popen([python_exe(), str(sm.SCRIPT_DIR / "savemanager.py"), "solve", entry["key"], "--wait"], cwd=str(sm.SCRIPT_DIR), creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
        elif number == 2:
            log = next((Path(h.baseFilename) for h in sm.plog.handlers if getattr(h, "baseFilename", None)), None)

            if log and log.is_file():
                os.startfile(str(log))
        elif number in (3, 4):
            if number == 4:
                startup_link().unlink(missing_ok=True)
                switch(sm, False)
                sm.plog.info("PCWATCH  removed from the Windows start (icon)")

            sm.plog.info("PCWATCH  stopped from its icon")
            self.stop = True

    def show_panel(self):
        """16.1: the window with the panel (pcpanel.py), a program of its own: a fault in it can never stop the watcher. False: it cannot be shown here."""
        if self.no_panel:
            return False

        try:
            import pcpanel
            child, said = pcpanel.start(self.sm)
        except Exception as error:
            child, said = None, str(error)

        if child is None:
            self.sm.plog.warning("PCWATCH  the panel cannot be shown: %s", said)
            self.no_panel = True
            return False

        def look():                                         # it ended at once with an error: from now on the click shows the menu again
            try:
                if child.wait(timeout=8) not in (0, None):
                    self.no_panel = True
                    self.sm.plog.warning("PCWATCH  the panel stopped at once: the icon shows its menu again")
            except subprocess.TimeoutExpired:
                pass

        import threading
        threading.Thread(target=look, daemon=True).start()
        return True

    def menu_lines(self, last):
        """The watcher's state, the last save changes (15.4.0: which game, when, on which device), the problems with a button (16.0), then what can always be chosen."""
        return ([(0, f"Watcher running - {last}"[:120])] + [(0, line) for line in self.recent() + [text[:120].replace("&", "&&") for text in self.others]] + self.to_solve() + list(self.ITEMS.items()))

    def to_solve(self, most=5):
        """16.0: "Choose: Zelda ..." and "Solve: ...", numbered from FIRST_PROBLEM. One that was settled since the watcher's last look is left out: two small files here say so."""
        try:
            waits = {f"choice {name}" for name in self.sm.waiting_conflicts(self.device)} | {f"linked {name}" for name in self.sm.step_waiting(self.device)} if self.problems else ()
            left = [entry for entry in self.problems if not entry["asks"] or entry["key"] in waits]
        except Exception:
            left = []

        self.offered = left[:most]
        lines = [(FIRST_PROBLEM + n, f"{'Choose' if entry['asks'] else 'Solve'}: {entry['text']}"[:120].replace("&", "&&")) for n, entry in enumerate(self.offered)]
        return lines + ([(0, f"    and {len(left) - most} more: open Game Save Manager")] if len(left) > most else [])

    def recent(self, count=3):
        """Reads one small file on this PC (load_recent), so the menu opens at once even when the NAS is off."""
        try:
            lines = []

            for when, name, device in self.sm.load_recent(self.device)[:count]:
                shown = self.sm.name_shown(name, self.games.values())
                lines.append(f"    {self.sm.short_stamp(when)}   {shown}   ({'this PC' if device == self.device else device})"[:120].replace("&", "&&"))

            return ["Last save changes:"] + lines if lines else []
        except Exception:
            return []

    # ---- Windows
    def start(self):
        import threading
        self.ready = threading.Event()
        threading.Thread(target=self.loop, name="tray", daemon=True).start()
        self.ready.wait(10)
        return bool(self.added)

    def api(self):
        import ctypes
        from ctypes import wintypes
        LRESULT = ctypes.c_ssize_t
        self.ct, self.wt = ctypes, wintypes
        self.WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)

        class WNDCLASS(ctypes.Structure):
            _fields_ = [("style", wintypes.UINT), ("lpfnWndProc", self.WNDPROC), ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                        ("hInstance", wintypes.HINSTANCE), ("hIcon", wintypes.HICON), ("hCursor", wintypes.HANDLE),
                        ("hbrBackground", wintypes.HBRUSH), ("lpszMenuName", wintypes.LPCWSTR), ("lpszClassName", wintypes.LPCWSTR)]

        class NOTIFY(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("hWnd", wintypes.HWND), ("uID", wintypes.UINT), ("uFlags", wintypes.UINT),
                        ("uCallbackMessage", wintypes.UINT), ("hIcon", wintypes.HICON), ("szTip", ctypes.c_wchar * 128),
                        ("dwState", wintypes.DWORD), ("dwStateMask", wintypes.DWORD), ("szInfo", ctypes.c_wchar * 256),
                        ("uTimeout", wintypes.UINT), ("szInfoTitle", ctypes.c_wchar * 64), ("dwInfoFlags", wintypes.DWORD),
                        ("guidItem", ctypes.c_byte * 16), ("hBalloonIcon", wintypes.HICON)]

        self.WNDCLASS, self.NOTIFY = WNDCLASS, NOTIFY
        u, k, s = ctypes.WinDLL("user32", use_last_error=True), ctypes.WinDLL("kernel32"), ctypes.WinDLL("shell32")
        self.u, self.s = u, s
        u.DefWindowProcW.restype, u.DefWindowProcW.argtypes = LRESULT, [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        u.CreateWindowExW.restype = wintypes.HWND
        u.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD, ctypes.c_int, ctypes.c_int,
                                      ctypes.c_int, ctypes.c_int, wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID]
        u.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASS)]
        u.LoadImageW.restype, u.LoadImageW.argtypes = wintypes.HANDLE, [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,
                                                                         ctypes.c_int, ctypes.c_int, wintypes.UINT]
        u.LoadIconW.restype, u.LoadIconW.argtypes = wintypes.HICON, [wintypes.HINSTANCE, wintypes.LPVOID]
        u.CreatePopupMenu.restype = wintypes.HMENU
        u.AppendMenuW.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_size_t, wintypes.LPCWSTR]
        u.TrackPopupMenu.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.HWND, wintypes.LPVOID]
        u.DestroyMenu.argtypes = [wintypes.HMENU]
        u.SetForegroundWindow.argtypes = [wintypes.HWND]
        u.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        u.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
        u.TranslateMessage.argtypes = u.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
        u.DestroyWindow.argtypes = [wintypes.HWND]
        u.RegisterWindowMessageW.argtypes = [wintypes.LPCWSTR]
        u.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
        s.Shell_NotifyIconW.argtypes = [wintypes.DWORD, ctypes.POINTER(NOTIFY)]
        k.GetModuleHandleW.restype, k.GetModuleHandleW.argtypes = wintypes.HMODULE, [wintypes.LPCWSTR]
        self.hinst = k.GetModuleHandleW(None)

    def data(self, flags):
        d = self.NOTIFY()
        d.cbSize, d.hWnd, d.uID, d.uFlags, d.uCallbackMessage, d.hIcon = self.ct.sizeof(self.NOTIFY), self.hwnd, 1, flags, 0x8001, self.icon
        d.szTip = self.tip[:127]
        return d

    def add(self):
        self.added = bool(self.s.Shell_NotifyIconW(0, self.ct.byref(self.data(1 | 2 | 4))))          # NIM_ADD: message, icon, tip

    def update(self, text):
        """New tooltip (only when it changed)."""
        text = ("GSM watcher: " + text)[:127]

        if text != self.tip and self.added:
            self.tip = text
            self.s.Shell_NotifyIconW(1, self.ct.byref(self.data(4)))

    def balloon(self, title, text):
        if not self.added:
            return show_notice(title, text)

        d = self.data(0x10)                                 # NIF_INFO
        d.szInfoTitle, d.szInfo, d.dwInfoFlags = title[:63], text[:255], 2      # NIIF_WARNING
        self.s.Shell_NotifyIconW(1, self.ct.byref(d))

    def show_menu(self):
        u, last = self.u, self.tip.replace("GSM watcher: ", "")
        menu = u.CreatePopupMenu()

        lines = self.menu_lines(last)

        for place, (number, text) in enumerate(lines):
            u.AppendMenuW(menu, 1 if number == 0 else 0, number, text)          # MF_GRAYED for the lines that only tell something

            if line_under(lines, place):
                u.AppendMenuW(menu, 0x800, 0, None)        # MF_SEPARATOR

        point = self.wt.POINT()
        u.GetCursorPos(self.ct.byref(point))
        u.SetForegroundWindow(self.hwnd)
        chosen = u.TrackPopupMenu(menu, 0x100 | 0x80 | 0x2, point.x, point.y, 0, self.hwnd, None)   # RETURNCMD, NONOTIFY, RIGHTBUTTON
        u.PostMessageW(self.hwnd, 0, 0, 0)
        u.DestroyMenu(menu)

        if chosen:
            try:
                self.choose(chosen)
            except Exception as error:
                self.sm.plog.warning("PCWATCH  icon menu: %s", error)

    def loop(self):
        try:
            self.api()
            u, again = self.u, self.u.RegisterWindowMessageW("TaskbarCreated")

            def proc(hwnd, message, wparam, lparam):
                if message == 0x8001 and (lparam & 0xFFFF) in (0x0202, 0x0205):    # left or right button up on the icon
                    if (lparam & 0xFFFF) == 0x0205 or not self.show_panel():      # 16.1: left = the panel
                        self.show_menu()

                    return 0

                if message == again:                        # Explorer started again: the icon must be added again
                    self.add()
                    return 0

                if message == 0x0002:                       # WM_DESTROY
                    u.PostQuitMessage(0)
                    return 0

                return u.DefWindowProcW(hwnd, message, wparam, lparam)

            self.proc = self.WNDPROC(proc)                  # kept, or Python frees the callback
            klass = self.WNDCLASS(lpfnWndProc=self.proc, hInstance=self.hinst, lpszClassName="GameSaveManagerWatcher")
            u.RegisterClassW(self.ct.byref(klass))
            self.hwnd = u.CreateWindowExW(0, "GameSaveManagerWatcher", "Game Save Manager watcher", 0, 0, 0, 0, 0, None, None, self.hinst, None)
            self.icon = None

            if self.icon_file and Path(self.icon_file).is_file():
                self.icon = u.LoadImageW(None, str(self.icon_file), 1, 16, 16, 0x10)    # IMAGE_ICON, LR_LOADFROMFILE

            self.icon = self.icon or u.LoadIconW(None, self.ct.c_void_p(32512))        # IDI_APPLICATION
            self.add()
        except Exception as error:
            self.sm.plog.warning("PCWATCH  no icon by the clock: %s", error)
            self.added = False
        finally:
            self.ready.set()

        if not self.added:
            return

        message = self.wt.MSG()

        while self.u.GetMessageW(self.ct.byref(message), None, 0, 0) > 0:
            self.u.TranslateMessage(self.ct.byref(message))
            self.u.DispatchMessageW(self.ct.byref(message))

    def close(self):
        if self.added:
            self.s.Shell_NotifyIconW(2, self.ct.byref(self.data(0)))           # NIM_DELETE
            self.added = False

        if self.hwnd:
            self.u.PostMessageW(self.hwnd, 0x0010, 0, 0)    # WM_CLOSE: the window ends its own loop


def python_exe(windowless=False):
    folder, name = Path(sys.executable).parent, "pythonw.exe" if windowless else "python.exe"
    return str(folder / name) if (folder / name).is_file() else sys.executable


def plain(name):
    name = str(name).strip().lower()
    return name[:-4] if name.endswith(".exe") else name


# ---------------------------------------------------------------- the watcher
class Watcher:
    """Everything that touches the outside (program list, clock, other programs, notices) is handed in, so tests need none of it."""

    def __init__(self, sm, platform="Windows", running=running_programs, clock=time.time, command=None, notice=show_notice, auto=False,
                 helper=launch_helper, files=program_files, commands=None):
        sys.path.insert(0, str(sm.SCRIPT_DIR)) if str(sm.SCRIPT_DIR) not in sys.path else None
        import playtime
        self.sm, self.platform, self.running, self.clock, self.helper, self.files, self.near = sm, platform, running, clock, helper, files, {}
        self.command, self.notice = command or self.run_command, notice
        self.commands = commands or (proc_commands if running is running_programs and not on_windows() else lambda: [])
        self.playing = None                                 # 15.9.36: what was open at the last look of every_minute
        self.desktop, self.tried = None, {}                 # 15.9.36: game -> (fingerprint, how often, when again) of a fetch that did not work
        self.looked_at, self.awake, self.cloud = None, 0 if platform == "Windows" else self.clock(), None          # 15.9.36: at its start the Wi-Fi may not be there yet either
        self.open, self.closed = {}, {}                     # program -> {"since", "ours", "saved"}; program -> that + "at"
        self.told, self.stamp, self.next_minute, self.next_fetch = {}, None, 0, 0
        self.last, self.auto, self.again, self.changing = "nothing yet", auto, False, None
        self.month, self.waiting = f"{datetime.now():%m}", set()
        self.history, self.refused, self.hung, self.sent = [], {}, False, {}                 # 15.7.0
        self.next_unseen, self.next_tell, self.born, self.looked, self.resting, self.later, self.telling = 0, 0, self.clock(), {}, {}, {}, None      # 15.9.35, see unseen
        self.handing = set()                                # 15.9.1: (name in the lock file, number) of the launches whose work waits here
        self.heard, self.bell_names, self.listening, self.next_listen = None, None, None, 0      # 16.0, see listen
        self.rang, self.rung, self.send_now, self.half_looks = False, 0, set(), 0
        self.next_update, self.update_text, self.update_looked, self.update_stuck = 0, "", False, False      # 16.0, see selfupdate.py
        self.kept_open = {}                                 # 16.3: game -> the time of its save that was backed up while its program was open
        self.update_chosen, self.newer = None, ""           # 16.2: the settings at the last look; the newest version on the NAS, "" = this one
        self.troubles, self.next_linked = {}, 0             # next_linked (16.0): see finish_steps
        self.next_games = self.clock() + QUIET_OPEN         # 16.0, see look_for_games: not in the first minutes after Windows or the Deck started
        self.load()
        self.troubles = read_problems(sm, self.device)
        self.born = self.first_day()
        self.others = []                                    # 15.9.33: the lines of other_devices, for the icon's menu
        self.can_solve, self.solve_stamp, self.next_solve = [], None, 0      # 16.0, see to_solve
        self.play = playtime.Counter(self)                  # 16.0: how long the programs are open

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
        self.games, self.programs, self.friends, self.paths, self.covers, self.linked = {}, {}, {}, {}, {}, {}
        self.named = set()                                  # 16.0: the entries whose own program is known by name, see fetch

        for game in self.config["Games"]:
            if self.platform in game.get("SkipOn", []):
                continue

            places = sm.get_save_set(game, self.settings, self.platform)      # 15.9.35: all save places of the game, it was only the first
            paths = [path for _, path in places.locations] if places else []
            paths += [Path(c["path"]) for c in game.get("SwitchCopies") or []]
            paths = [Path(p) for p in paths if p]

            if paths:
                self.games[game["Name"]], self.paths[game["Name"]] = game, paths

                for name in sm.process_names(game):
                    self.programs.setdefault(plain(name), set()).add(game["Name"])
                    self.named.add(game["Name"])

        if self.settings.get("KeepInStep", True):
            import instep
            titles = {str(g.get("SwitchTitleID", "")).upper(): n for n, g in self.games.items() if g.get("SwitchTitleID")}

            own = {n: sm.group_folders(g) or self.paths[n][:1] for n, g in self.games.items()}      # 16.7: a PS3 game has several folders, and the one around them is every game's

            for group in instep.with_entries(sm, instep.groups(sm, self.settings, self.platform), self.settings, self.platform):
                programs = {plain(p) for c in group["copies"] for p in c["process"]}
                game = titles.get(group["title"]) if group["title"] else None
                inside = lambda a, b: a == b or a in b.parents or b in a.parents
                entries = {n for n, g in self.games.items() if not g.get("SwitchTitleID")
                           and any(inside(c["path"], p) for c in group["copies"] for p in own[n])}
                along = {n for n, goes in group["entries"] if goes and n in self.games}      # 16.0
                members = {game} | along if game else entries       # the shared Switch entry and the recomp's own, else the entries with these folders
                self.named |= {n for n in entries | along for c in group["copies"] if c["process"] and any(inside(c["path"], p) for p in own[n])}

                for program in programs:
                    self.friends.setdefault(program, set()).update(programs)
                    self.linked.setdefault(program, []).extend(c.get("card") or c["path"] for c in group["copies"])     # 15.1.1; 16.7: a game on a memory card: the card
                    self.programs.setdefault(program, set()).update(members)

                for name in entries | along:                # 'launch' of a recomp's own entry looks after the Switch entry too, 16.0: and the reverse
                    self.covers.setdefault(sm.safe_name(name), set()).update(members | {name})

                # 15.9.25: also without a Switch title. A save made in the linked program was brought in step, and then "no save changed": no backup
                for name in members:
                    self.paths[name] = self.paths[name] + [c["path"] for c in group["copies"] if c["path"] not in self.paths[name]]

        holds = who_is_where(self.paths)                    # 15.9.1
        folders = {n: own_folders(n, self.paths[n][0], holds) for n in self.games if n not in self.named}      # 16.0: it was every game of a known program, also a recomp of which only the emulator has a name
        self.nameless = {n: found for n, found in folders.items() if found}

    def reload(self):
        """load(), but a file that is being saved or has a mistake in it never stops the watcher."""
        try:
            self.load()
            self.broken = None
            self.solved("settings")
        except Exception as error:
            if getattr(self, "broken", None) != str(error):
                self.broken = str(error)
                self.problem("settings", f"Games.json could not be read, the games known before are still watched ({error}).")

    def launch_file(self, leaf):
        return self.sm.state_path(f"launch-{leaf}.lock", self.device)

    @staticmethod
    def holder(lock):
        """The process number in a launch lock; None when there is no lock (any more)."""
        try:
            return int(lock.read_text(encoding="utf-8").strip())
        except (OSError, ValueError):
            return None

    def launched(self, numbers):
        """{name in the lock file} of every 'launch' that is busy now (its process number is in use)."""
        start = self.launch_file("").name[:-5]
        return {lock.name[len(start):-5] for lock in self.sm.state_files("launch-*.lock", self.device) if self.holder(lock) in numbers}

    def owned_by_launch(self, program, launched):
        """The games of this program that 'launch' looks after itself."""
        mine, owned = self.programs.get(program, set()), set()

        for leaf in launched:
            group = self.sm.safe_name(self.sm.group_lock_name("x"))[:-1]

            if leaf.startswith(group) and leaf not in self.covers:          # 'launchgroup Switch' looks after every Switch game
                self.covers[leaf] = {g["Name"] for g in self.sm.group_games(self.config, self.platform, leaf[len(group):])}

            owned |= {n for n in mine if self.sm.safe_name(n) == leaf} | (self.covers.get(leaf, set()) & mine)

        return owned

    def note_launch(self, program, session, launched, now, known=False):
        """session["ours"] = {game: {"leaf": its launch lock, "pid": its number, "seen": when it was last seen}}. known: only what is in it already."""
        for leaf in launched:
            pid = self.holder(self.launch_file(leaf))

            for name in self.owned_by_launch(program, {leaf}):
                if not known or name in session["ours"]:
                    session["ours"][name] = {"leaf": leaf, "pid": pid, "seen": now}

    def launches(self, session, numbers):
        """
        TODO 323. What became of the launches that looked after these games:
          done    {game}  it ended by itself, and the save did not change after that: backed up
          busy    {game}  it, or its helper on the Deck (launchwatch), is still at work
          killed  {game: (lock, number)}  its lock names a program that is gone (launch_was_killed): Steam's Exit game ended it with
                          the game, and nobody else makes the backup
        15.9.1: a launch that left its work here (handed_work) is busy until that is done.
        A game in none of them changed after its launch had ended (a launcher handed over to a second program): it is the watcher's.
        """
        done, busy, killed = set(), set(), {}

        for name, own in session["ours"].items():
            lock = self.launch_file(own["leaf"])
            number = self.holder(lock)

            if (own["leaf"], own["pid"]) in self.handing:
                busy.add(name)
            elif number is None or own.get("handed"):
                done |= {name} if self.newest(name) <= own["seen"] else set()
            elif number != own["pid"] or number in numbers or self.helper(number) or self.holder(lock) != number:
                busy.add(name)                              # also a new launch just now, or a helper that ended while we looked
            else:
                killed[name] = (lock, number)

        return done, busy, killed

    def newest(self, name, paths=None):
        newest = 0

        mine = self.paths.get(name, ()) if paths is None else paths
        base = self.games[name].get("PerGameBase") if paths is None and name in self.games else None      # 16.7: of a game with a folder for each save only its own ones, also a new one

        for path in [p for p in mine if str(p) != base] + self.sm.group_folders(self.games[name]) if base else mine:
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
        except subprocess.TimeoutExpired:
            self.hung = True                                # 15.7.0: said as what it is
            return -1
        except OSError:
            return -1

    def log(self, text, problem=False):
        self.last = f"{datetime.now():%d-%m %H:%M} {self.sm.named_ids(text, self.games.values()) if hasattr(self, 'games') else text}"      # 16.1: names, no numbers
        self.history = (self.history + [self.last])[-5:]
        (self.sm.plog.warning if problem else self.sm.plog.info)("PCWATCH  %s", text)

    def called(self, name):
        """The name as you know it: a Switch game that is called by its code gets its real one (the log keeps the name of its folder)."""
        return self.sm.name_shown(name, self.games.values())

    def reread(self):
        """
        16.0: the list of problems as it is on the disk: another program may have taken one off it (NEEDS YOU: forget_problem). The watcher read it once and wrote all of
        them back. A list that is there and cannot be read now takes nothing away.
        """
        self.troubles = read_problems(self.sm, self.device) or (self.troubles if problems_file(self.sm, self.device).exists() else {})

    def problem(self, key, text):
        """In the log each time; a notice once a day for the same thing."""
        self.log("problem: " + text, True)
        self.reread()

        if key.split()[0] in KEPT:                          # gaming mode may show no notice: Status and NEEDS YOU show it
            self.troubles[key] = {"text": text, "when": datetime.now().isoformat(timespec="seconds")}
            write_problems(self.sm, self.device, self.troubles)

        today = f"{datetime.now():%Y-%m-%d}"

        if self.told.get(key) != today:
            self.told[key] = today
            self.happened(key, text)
            self.notice("Game Save Manager", text)

    def happened(self, key, text):
        """16.0: a problem is an event too. A choice that waits is one already (note_conflict, instep.step_all), and a backup that failed mostly (otherdevices.note)."""
        kind, _, name = key.partition(" ")

        if kind == "backup":                                # the command may have been stopped before it could say so
            why = text.removeprefix(self.called(name)).strip(" :.")
            self.sm.note_event(self.device, "failed", name, "see the log" if why.startswith("could not be backed up") else why)
        elif kind != "choice":
            self.sm.note_event(self.device, "problem", name if name in self.games else "", text)

    def solved(self, key):
        self.reread()

        if self.troubles.pop(key, None):
            write_problems(self.sm, self.device, self.troubles)

    def needs_you(self):
        """A notice for each choice that is new since the last time."""
        try:
            waiting = set(self.sm.waiting_conflicts(self.device)) | set(self.sm.step_waiting(self.device))
        except Exception:
            return

        for name in sorted(waiting - self.waiting):
            less = self.sm.shrunk(self.device, name)        # 16.0
            self.problem("choice " + name, f"{self.called(name)}" + (f" {self.sm.holds_less(less)}. Not sent" if less else ": two different saves") + ". "
                         + ("Open Game Save Manager and choose under NEEDS YOU." if self.platform != "Windows" else "Click the icon by the clock to choose, or open Game Save Manager and press X."
                            if self.settings.get("PcWatchTray", True) else "Open Game Save Manager and press X to choose."))

        self.waiting = waiting

    def tell_panel(self, text, ok=True):
        """16.2: a short message in gaming mode, through the page in the quick menu (main.py there looks at this file). Only a word more: nothing depends on it."""
        if self.platform == "Windows" or self.settings.get("DeckNotices", True) is False:
            return

        try:
            self.sm.write_json_atomic(self.sm.state_path("panel-notice.json"), {"id": f"{time.time():.3f}", "ok": ok, "text": text}, ensure_ascii=False)
        except Exception:
            self.sm.passed_over("a message for the panel was not written")

    def save(self, program, games, step, *words):
        """Returns the games that are backed up now."""
        good, names = set(), ", ".join(map(self.called, list(games)[:3]))
        closed = bool(names) and program not in self.open   # 16.2: not while it is still played

        if closed:
            self.tell_panel(f"Saving {names}. Please wait a moment before you let the Deck sleep.")

        if step:
            if self.command("instep", "--yes") not in (0, None):
                self.problem("instep", "Emulators and recomps could not be brought in step (see the log).")
            else:
                self.solved("instep")

        for number, name in enumerate(games):
            if number:
                self.step_meanwhile()

            self.hung, newest = False, self.newest(name)

            if self.command("backup", *words, name) in (0, None):
                good.add(name)
                self.looked[name] = newest                  # 15.9.35: unseen has nothing to do for this save
                self.solved("backup " + name)
                waits = name in self.sm.waiting_conflicts(self.device)
                self.log(f"{program}: {name} {'waits for your choice (NEEDS YOU)' if waits else ('in step, ' if step else '') + 'backed up'}")
            elif self.hung:
                self.problem("backup " + name, f"{self.called(name)}: the backup was stopped after 30 minutes. Does the NAS answer?")
            else:
                self.problem("backup " + name, f"{self.called(name)} could not be backed up (see the log).")

        self.needs_you()
        self.not_there_yet(good)

        if closed:
            waits = [n for n in good if n in self.sm.waiting_conflicts(self.device)]

            try:
                import solving
                late = not all(solving.on_the_nas(self.sm, self.config, self.platform, n) for n in good)
            except Exception:
                late = True

            self.tell_panel(f"{names} could not be backed up. Look at the panel." if len(good) < len(set(games)) else f"{names}: saved, but it waits for your choice." if waits else
                            f"{names} is saved on this Deck. It goes to the NAS later, also after sleeping." if late else f"{names} is on the NAS. The Deck can sleep now.", len(good) == len(set(games)) and not waits)

        return good

    def step_meanwhile(self):
        """
        16.10: between two backups: was another linked program closed meanwhile? Its save is brought in step now. It waited until all backups of the first game were made
        (five minutes for PCSX2), and a linked program started in that time had the old save. Its backups follow at the next look, as always.
        """
        try:
            linked = {p: s for p, s in self.open.items() if p in self.friends}

            if not linked:
                return

            names, numbers = self.running()
            names = names if self.platform == "Windows" else as_known(names, self.programs)
            launched, fresh = self.launched(numbers), {}

            for program, session in linked.items():
                newest = 0 if program in names or self.owned_by_launch(program, launched) else self.newest(None, self.linked.get(program, ()))

                if newest > max(session["since"], session.get("stepped", 0)) and self.clock() - newest >= QUIET:
                    fresh[program] = newest

            if fresh and self.command("instep", "--yes") in (0, None):
                self.log(f"{', '.join(sorted(fresh))} closed meanwhile: its save was brought in step")

                for program, newest in fresh.items():
                    linked[program]["stepped"] = newest
        except Exception as error:                          # the ordinary step comes at the next look
            self.log(f"could not look for programs that closed meanwhile ({error})")

    def not_there_yet(self, names):
        """
        16.0: these saves were backed up a moment ago. One that only got to the local folder (a slow NAS, an upload that took too long) is sent in a minute; it
        waited for the next look at the NAS, up to half an hour. Reads only this device's files.
        """
        try:
            import sendwaiting
            late = set(names) & set(sendwaiting.here_only(self.sm, self.config, self.platform)) if names else set()

            if late:
                self.send_now |= late
                self.next_fetch = min(self.next_fetch, self.clock() + MINUTE)
        except Exception as error:
            self.log(f"could not look whether {', '.join(sorted(names)[:3])} is on the NAS ({error})")

    def changed(self, program, since):
        return sorted(n for n in self.programs.get(program, ()) if n in self.games and self.newest(n) > since)

    def after(self, program, session, names, now, numbers, parts):
        """A watched program is gone. True = dealt with. parts = {program: session} that this one was made of (a launcher and its game)."""
        wait = float(self.settings.get("WaitAfterGameExitSeconds", 5))

        if now - session["at"] < wait or (self.friends.get(program, set()) - {program}) & (names & set(self.open)):
            return False                                    # its launcher or another program with the same save is still open

        if self.busy():
            return False                                    # a backup or sync by hand is running: after it

        if self.files_stamp()[:2] != self.stamp[:2]:
            self.reload()

        done, busy, killed = self.launches(session, numbers)
        waits = bool(busy) and now - session["at"] < LAUNCH_LIMIT
        theirs = done | (busy if waits else set())
        games = [n for n in sorted(set().union(*(self.changed(p, session["since"]) for p in parts))) if n not in theirs]
        fresh = [n for n in games if self.newest(n) > session["saved"] or n in killed]
        step = program in self.friends and self.newest(None, self.linked.get(program, ())) > session["since"]   # 15.1.1

        if waits and not fresh:
            return False                                    # 'launch' is still saving: its end shows whether it got there

        if theirs and not games:
            self.log(f"{program} closed: started through the program, nothing to do")
            self.not_there_yet(theirs)
            return True

        if any(now - self.newest(n) < QUIET for n in games) and now - session["at"] < STILL_WRITING:
            return False                                    # still being written (a file dated in the future: not for ever)

        if not games and not step:
            self.other_profile(program, session)
            return True

        ended = " ('launch' was ended together with the game, so the backup is made here)" if set(fresh) & set(killed) else ""
        self.log(f"{program} closed: {', '.join(games) or 'no save changed'}{ended}")
        good = self.save(program, fresh, step)

        for lock, number in set(killed.values()):
            mine = {n for n in fresh if killed.get(n) == (lock, number)}

            if mine and mine <= good and self.holder(lock) == number:       # as launchwatch: else it stays listed as not saved
                self.sm.remove_lock(lock)

        for part in parts.values() if waits else ():                 # the rest is for when that 'launch' has ended
            part["saved"] = now
            part["ours"] = {n: own for n, own in part["ours"].items() if n not in killed}

        return not waits

    # ---- 15.9.1 (TODO 324): what 'launch' leaves here after the game (setting LaunchHandsOver, savemanager.hand_over)
    def notes_of_launch(self, ending):
        start = self.launch_file("").name[:-5]
        return [(note.name[len(start):-len(ending)], note) for note in sorted(self.sm.state_files(f"launch-*{ending}", self.device))]

    def handed_work(self, now, numbers):
        """
        Another name for the note is the answer that 'launch' waits for; then it ends. The work begins when it has ended, once: the lock file
        and the note go when it is done. Both are files, so after a restart or a power cut the next watcher (or the menu) finds them.
        """
        for leaf, note in self.notes_of_launch(".note"):
            try:
                os.replace(note, note.with_suffix(".taken"))
                # At the same moment as launch takes it back, Windows lets both succeed: then the note is gone, and it is launch's work.
                # The work here begins only when that launch has ended, with a note that is still there: never both, never nobody.
                if not note.with_suffix(".taken").exists():
                    continue

                self.log(f"{leaf} closed: its 'launch' may end, the backup is made here")
            except OSError:
                pass                                        # 'launch' took it back just now, or something has it open: the next look

        self.handing, did = set(), False

        for leaf, taken in self.notes_of_launch(".taken"):
            info = self.sm.read_note(taken)

            if not taken.with_suffix(".lock").exists():
                taken.unlink(missing_ok=True)               # done already: in the menu, or by the launch itself
                continue

            if info is None:
                continue                                    # not readable: its lock file says that the session was not saved

            own, name = (leaf, info["pid"]), info["game"]

            # A number is used again some day: a launch waits for seconds, never this long.
            if info["pid"] in numbers and now - info["at"] < LAUNCH_LIMIT or self.busy():
                self.handing.add(own)
                continue

            did = True

            try:
                self.do_handed(taken, info, name)
            except OSError as error:
                self.sm.plog.exception("PCWATCH  problem: %s", error)
                self.give_up(taken, name, "could not be backed up (see the log).")

            if taken.exists():
                self.handing.add(own)                       # it stopped halfway: the next look does it again

            for session in [*self.open.values(), *self.closed.values()]:
                for mine in session["ours"].values():
                    if (mine["leaf"], mine["pid"]) == own:
                        mine.update(handed=True, seen=self.clock())

        if did:
            self.needs_you()

    def do_handed(self, taken, info, name):
        if info.get("tries", 0) >= 3:
            return self.give_up(taken, name, "the backup after the game stopped halfway three times (see the log).")

        self.sm.write_json_atomic(taken, dict(info, tries=info.get("tries", 0) + 1))
        self.hung = False
        code = self.command("launchwatch", str(info["pid"]), "--handed")

        if self.hung or code not in (0, 3, None):
            self.problem("backup " + name, f"{self.called(name)}: the backup was stopped after 30 minutes. Does the NAS answer?" if self.hung else
                         f"{self.called(name)} could not be backed up (see the log).")
        elif not taken.exists():
            self.solved("backup " + name)
            waits = name in self.sm.waiting_conflicts(self.device)
            self.log(f"{name}: {'waits for your choice (NEEDS YOU)' if waits else 'has no save folder here, nothing to back up' if code == 3 else 'backed up'}"
                     " (handed over by 'launch')")
            self.not_there_yet({name})

    def give_up(self, taken, name, why):
        """The lock file stays: the next start of the program asks to back this session up."""
        taken.unlink(missing_ok=True)
        self.problem("backup " + name, f"{self.called(name)}: {why}")

    def busy(self):
        """Is another Game Save Manager backing up or syncing? Its turn is never taken away."""
        with self.sm.save_turn("backup", say=False) as free:
            return not free

    def look(self):
        """One look. Returns False when the watcher should end or start again."""
        try:
            return self.one_look()
        finally:
            self.looked_at = self.clock()                   # 15.9.36: its end: a long backup or fetch of its own is no sleep

    def one_look(self):
        now = self.clock()

        if self.file("stop").exists():
            self.file("stop").unlink(missing_ok=True)
            return False

        if self.looked_at is not None and now - self.looked_at > WOKE:
            self.awake, self.next_fetch, self.next_listen = now, 0, 0      # 15.9.36: it slept; what the PC sent meanwhile is fetched as soon as the NAS answers

        if self.looked_at is not None and self.looked_at - now > MINUTE:
            self.clock_put_back(now)

        names, numbers = self.running()
        started = []
        names = names if self.platform == "Windows" else as_known(names, self.programs)      # 15.9.35
        launched = self.launched(numbers)
        self.handed_work(now, numbers)                      # 15.9.1

        for program in self.programs:
            if program in names and program not in self.open:
                back = self.closed.pop(program, None)       # opened again before we were done: one session
                self.open[program] = {"since": back["since"] if back else now - LOOK - 1,
                                      "ours": back["ours"] if back else {}, "saved": back["saved"] if back else 0}

                if self.platform != "Windows" and not back and not launched:
                    started.append(program)

        if started:
            self.newer_there(started)

        for program, session in list(self.open.items()):
            if program in names:
                self.note_launch(program, session, launched, now)
            else:
                self.closed[program] = dict(self.open.pop(program), at=now)

                if emulator_of(program):
                    self.reload()                           # 15.9.35: a game played there for the first time has a new folder or memory card, which nobody knew

        self.play.look(now)                                 # 16.0

        for program in list(self.closed):
            session = self.closed.get(program)

            if session is None:
                continue                                    # went together with a friend

            self.note_launch(program, session, launched, now, known=True)
            friends = [p for p in self.closed if p != program and p in self.friends.get(program, ())]
            parts = {p: self.closed[p] for p in [program] + friends}        # a launcher and its game: one session, the games of both
            together = list(parts.values())
            ours = {}

            for name, own in (item for t in together for item in t["ours"].items()):
                if name not in ours or own["seen"] > ours[name]["seen"]:
                    ours[name] = own

            session = {"since": min(t["since"] for t in together), "at": max(t["at"] for t in together),
                       "saved": max(t["saved"] for t in together), "ours": ours}

            try:
                done = self.after(program, session, names, now, numbers, parts)
                self.solved("after " + program)
            except Exception as error:                      # one game's problem: the others go on
                self.sm.plog.exception("PCWATCH  problem: %s", error)
                self.problem("after " + program, f"{program} closed, but its save could not be looked after (see the log).")
                done = True

            if done:
                for name in [program] + friends:
                    self.closed.pop(name, None)

                self.play.done([program] + friends)         # 16.0: after the backup, which an error there never holds up

        if now >= self.next_minute:
            self.next_minute = now + MINUTE
            return self.every_minute(now, numbers)

        return True

    def clock_put_back(self, now):
        """16.0: the clock was ahead when this started, and the network put it right: what was to be done "at" a time of that clock was not done until then, hours or days."""
        for one in [name for name in vars(self) if name.startswith("next_")]:
            setattr(self, one, 0)

        self.awake, self.rung, self.born = now, 0, min(self.born, now)
        self.later, self.tried = {}, {name: (digest, times, 0) for name, (digest, times, _) in self.tried.items()}

        for session in [*self.open.values(), *self.closed.values()]:
            session.update(since=min(session["since"], now - LOOK - 1), saved=min(session["saved"], now - LOOK - 1), **({"at": now} if session.get("at", 0) > now else {}))

        self.log("the clock was put back")

    def every_minute(self, now, numbers=()):
        sm, stamp = self.sm, self.files_stamp()

        if stamp[:2] != self.stamp[:2]:
            self.reload()

        if self.auto and not watch_on(self.settings, self.platform) and not self.handing:
            self.log("switched off" + (" in the settings" if self.platform == "Windows" else ": its service is not enabled any more"))
            return False

        if stamp[2:] != self.stamp[2:] or self.month != f"{datetime.now():%m}":
            # A new version, or a new month's log: start again. Not while a game is open (this session would be forgotten; its
            # backup runs the new version anyway), and not while Upgrade may still be copying files.
            if self.changing == stamp[2:] and not self.open and not self.closed and not self.handing:
                self.again = True
                return False

            self.changing = stamp[2:]

        self.play.note(now)                                 # 16.0

        for program, session in self.open.items():          # e.g. Lichii's window stays open after the game
            if not self.busy():
                done, busy, _ = self.launches(session, numbers) if session["ours"] else (set(), set(), {})
                last = max(session["since"], session["saved"])
                new = [n for n in self.changed(program, last) if n not in done | busy]
                left = [n for n in new if self.kept_open.get(n) != self.newest(n)]      # 16.3: a launcher and its game are both watched: each save was backed up twice
                long = now - last >= OPEN_MOST              # 16.3: a game that saves all the time never rested, so it was backed up only when you closed it
                ready = [n for n in left if now - self.newest(n) > QUIET_OPEN or long and now - self.newest(n) > QUIET]

                if new and not left:
                    session["saved"] = now
                elif ready and now >= session.get("again", 0):
                    self.log(f"{program} is still open, its save {'has rested' if not long else 'goes on changing'}: {', '.join(ready)}")
                    before = {n: self.newest(n) for n in ready}
                    good = self.save(program, ready, False)
                    self.kept_open.update({n: before[n] for n in good})
                    session.update({"saved": now} if good >= set(left) else {} if good >= set(ready) else {"again": now + QUIET_OPEN})      # one that failed is not called saved

        try:
            self.learn()
        except Exception as error:                          # it only remembers something: never a reason to stop
            sm.plog.info("PCWATCH  could not look for the program of a game without a name (%s)", error)

        quiet = QUIET_OPEN

        if self.platform != "Windows":
            # 15.9.36: in gaming mode Steam starts everything. So when its last game has ended, nothing writes a save any more, whoever knows that game: no waiting
            commands = self.commands()
            playing = desktop_mode(commands) or open_game(commands)
            self.next_unseen = 0 if self.playing and not playing else self.next_unseen
            self.playing, quiet = playing, QUIET_OPEN if playing else QUIET

        if self.platform != "Windows" and now >= self.next_unseen and not self.closed and not self.handing and not self.busy():
            try:
                self.next_unseen = now + (MINUTE if self.unseen(now, numbers, quiet) else UNSEEN)
                self.solved("unseen")
            except Exception as error:
                self.next_unseen = now + UNSEEN
                self.problem("unseen", f"It could not look for saves that changed while no known game was open ({error}).")

        if now >= self.next_linked and not self.open and not self.closed and not self.handing and not self.busy():
            try:
                self.finish_steps(now)
            except Exception as error:
                self.next_linked = now + AWAY
                self.log(f"could not look after the linked games ({error})", True)

        if now >= self.next_tell and not self.open and not self.closed and not self.handing:
            # 15.9.35 (TODO 355): the log and the list of problems went to the NAS only at the end of a command, so when nothing was backed up nobody heard why
            self.next_tell = now + FETCH
            self.tell()

        if (self.next_listen <= now < self.next_fetch and not self.open and not self.closed and not self.handing and not self.playing
                and not self.busy() and self.may_fetch()):
            self.listen()                                   # 16.0

        if now >= self.next_fetch and self.may_fetch() and not self.open and not self.closed and not self.handing and not self.busy() and not self.something_open():
            self.next_fetch = now + FETCH
            rang, self.rang = self.rang, False
            self.rung = now if rang else self.rung

            answers = self.fetch()

            if answers is None:                             # 16.0: a NAS that is slow at the end of every look: it was asked every ten seconds, without end
                self.half_looks += 1
                self.next_fetch = now + min(FETCH, MINUTE * 2 ** min(self.half_looks - 1, 9))
            else:
                self.half_looks = 0

            if answers is False:
                self.heard = {}                             # 16.0: whatever rings when the NAS is back counts as news
                self.awake = now if rang else self.awake    # a save waits there: as after waking up

                if now - self.awake < WAKING:               # 15.9.36: just awake: the Wi-Fi is not there yet. 16.0: it mostly comes within seconds
                    self.next_fetch = now + (2 * LOOK if now - self.awake < 2 * MINUTE else MINUTE)
                    self.next_minute = min(self.next_minute, self.next_fetch)

            if self.platform == "Windows":
                self.check_some(now)

        if now >= self.next_games and not self.open and not self.closed and not self.handing and not self.playing and self.settings.get("FindNewGames", True):
            self.look_for_games(now)                        # 16.0

        if self.auto and self.platform != "Windows" and self.new_version(now):      # 16.0: the last thing of a round, for it can end the watcher
            self.again = True
            return False

        self.solved("watcher")                              # 16.0: this reads the list again, so what you took off it is not told on

        if self.platform == "Windows":                      # 16.0: the Deck has no icon
            try:
                self.to_solve(now)
            except Exception as error:                      # it only fills a menu
                self.next_solve = now + 10 * MINUTE
                sm.plog.info("PCWATCH  could not list the problems for the icon (%s)", error)

        try:
            sm.write_json_atomic(self.file("json"), {"pid": os.getpid(), "version": sm.__version__, "last": self.last, "history": self.history,
                                                     "takes": ["launch"],             # 15.9.1: takes_launches
                                                     "update": self.update_text, "newer": self.newer,      # 16.0: a new version that waits, for the panel
                                                     "problems": [f"{t['text']}" for t in self.troubles.values()],
                                                     "beat": datetime.now().isoformat(timespec="seconds"), "open": sorted(self.open)})
        except OSError:
            pass

        return True

    def new_version(self, now):
        """16.0: the Deck installs a new version by itself, when you switched that on (selfupdate.py). True: it is in place, start again."""
        try:
            sys.path.insert(0, str(self.sm.SCRIPT_DIR)) if str(self.sm.SCRIPT_DIR) not in sys.path else None
            import selfupdate
            return selfupdate.look(self, now)
        except Exception as error:                          # never a reason to stop watching
            if now >= self.next_update:
                self.next_update = now + FETCH
                self.log(f"could not look for a new version ({error})")

            return False

    def first_day(self):
        """15.9.35: since when a watcher looks here (its first start), so a restart forgets no game that was never backed up before."""
        note = self.sm.state_path("watch-since.json", self.device)

        try:
            return float(json.loads(note.read_text(encoding="utf-8"))["since"])
        except (OSError, ValueError, KeyError, TypeError):
            pass

        try:
            if self.platform != "Windows":
                self.sm.write_json_atomic(note, {"since": self.born})
        except OSError:
            pass

        return self.born

    def tell(self):
        """15.9.35 (TODO 355): the log and the list of problems go to the NAS, beside the watcher's own work: a NAS that hangs holds up nothing."""
        if self.telling and self.telling.is_alive():
            return

        import threading
        self.telling = threading.Thread(target=self.sm.push_logs, args=(self.settings, self.platform, self.config), daemon=True)
        self.telling.start()

    def not_backed_up(self, name, newest, fallback):
        """
        15.9.35: is this save another one than at its last backup or fetch here? By its content, or by its date when it is big. For a game that was
        never backed up or fetched here: did it change since a watcher looks here?
        """
        sm, game = self.sm, self.games[name]
        own, base = sm.read_meta(sm.game_dir(fallback, name)) if fallback else {}, sm.get_base(self.device, name)

        if not base and not own.get("digest"):
            return newest > self.born

        save = sm.get_save_set(sm.newest_switch_copy(game, self.platform), self.settings, self.platform)
        files = save.files(game.get("Include", []), list(self.settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))) if save else {}

        if not files:
            return False

        recent = next((when for when, n, _ in sm.load_recent(self.device) if n == name), None)
        known = max((t for t in (sm.backup_time(own), sm.backup_time({"last_backup": recent})) if t), default=0)

        if sum(path.stat().st_size for path in files.values()) > sm.MARK_READ_BYTES:
            return newest > known + sm.TIME_TOLERANCE_SECONDS      # the backup itself compares the content

        return sm.folder_digest(files) not in (own.get("digest"), base)

    def may_fetch(self):
        """
        The PC always did; the Deck since 15.9.36 (setting DeckWatchFetch), and only in gaming mode: Steam starts everything there, so something_open sees every
        game, also one that nobody knows. On the desktop the name in Games.json is mostly the PC's, and an open game would go unseen.
        """
        if self.platform == "Windows":
            return True

        if not self.settings.get("DeckWatchFetch", True):
            return False

        desktop = desktop_mode(self.commands())

        if desktop != self.desktop:
            self.desktop = desktop
            self.log("desktop mode: nothing is fetched by itself" if desktop else "gaming mode: newer saves are fetched while no game is open")

        return not desktop

    def something_open(self):
        """The name of a game or emulator that is open now, or None. Asked before a fetch, before each game of it, and right before files are replaced."""
        names, numbers = self.running()

        if self.launched(numbers):
            return "a game (by launch)"

        if self.platform == "Windows":
            return next(iter(names & set(self.programs)), None)

        return next(iter(as_known(names, self.programs) & set(self.programs)), None) or open_game(self.commands())

    def now_open(self):
        """something_open, asked in the middle of a fetch: when it cannot be answered (an unreadable list of programs), that counts as yes."""
        try:
            return self.something_open()
        except Exception as error:
            return f"something ({error})"

    def kept_by_steam(self, name):
        """The Deck: a save that Steam Cloud brings as well is left to Steam, or two programs replace the same files."""
        if self.platform == "Windows":
            return False

        if self.cloud is None or self.cloud[0] != f"{datetime.now():%Y-%m-%d}":
            import healthcheck
            self.cloud = (f"{datetime.now():%Y-%m-%d}", set(healthcheck.steam_cloud_games(self.sm, self.config, self.platform) or ()))

        return name in self.cloud[1]

    def listen(self):
        """
        16.0: has another device sent a save since the last time? Each one leaves a small file on the NAS at every upload (otherdevices.ring); another text in
        it starts the ordinary look for newer saves at the next look, which decides everything as before. The Deck looked at 18:30, the PC sent at 18:35,
        and the save was there after 19:00. Only while nothing is open, and beside the watcher's work, for the NAS may not answer.
        """
        if self.listening and self.listening.is_alive():
            return                                          # the NAS hangs: one question at a time

        def ask():
            sm = self.sm

            try:
                primary, _ = sm.get_roots(self.settings, self.platform)

                if sm.holiday_mode(self.settings, self.platform) or not primary:
                    return

                if not sm.reachable(primary):               # away from home: no pile of questions that hang
                    self.next_listen = self.clock() + AWAY
                    return

                if self.hear(primary) or self.send_now:
                    self.rang = True
                    self.next_fetch = min(self.next_fetch, max(self.clock(), self.rung + RINGS))
                    self.next_minute = min(self.next_minute, self.next_fetch)
            except Exception as error:
                self.next_listen = self.clock() + AWAY
                self.sm.plog.info("PCWATCH  could not ask whether another device sent a save (%s)", error)

        import threading
        self.listening = threading.Thread(target=ask, daemon=True)
        self.listening.start()

    def hear(self, primary):
        """
        Reads the bells of the other devices. True: one of them is another one than at the last time. The very first reading only remembers: a look at the NAS
        follows it (the one soon after the start). Each look reads them as well, before it asks for the games: what rings after that is news.
        """
        import otherdevices
        names = self.bell_names

        if names is None:
            names = self.bell_names = otherdevices.bell_names(self.sm, self.settings, self.platform, primary)

        found, before = otherdevices.bells(self.sm, self.settings, self.platform, primary, names), self.heard
        self.heard = {**(before or {}), **found}
        return before is not None and any(before.get(device) != text for device, text in found.items())

    def newer_there(self, programs):
        """
        15.9.36, the Deck: these programs were opened without launch. Has another device sent a newer save of one of their games that is not here yet? Then you
        are told at once: a watcher cannot hold a game back. Beside the watcher's work, for the NAS may not answer.
        """
        if getattr(self, "asking", None) and self.asking.is_alive():
            return                                          # the NAS hangs: one question at a time

        def ask():
            sm = self.sm

            try:
                primary, _ = sm.get_roots(self.settings, self.platform)

                if sm.holiday_mode(self.settings, self.platform) or not primary or not sm.reachable(primary):
                    return

                waits = set(sm.waiting_conflicts(self.device)) | set(sm.linked_known(self.device)[0])      # 16.0: nothing of these comes by itself before you choose
                newer = []

                for name in sorted(set().union(*(self.programs.get(p, set()) for p in programs)) - waits):
                    meta = self.newer_copy(primary, name)

                    if meta and self.has_it(name, meta["digest"]):
                        continue                            # 16.0: the same save, which this device has from somewhere else: nothing to close a game for

                    if meta and self.refused.get(name) != meta["digest"] and not self.kept_by_steam(name):
                        newer.append(name)

                if newer:
                    self.next_fetch = 0                     # as soon as the game is closed again
                    self.problem("newer " + newer[0], f"{', '.join(map(self.called, newer[:3]))}{' ...' if len(newer) > 3 else ''}: another device has a newer save on the NAS that is not here yet. "
                                 + ("Close the game without saving, wait two minutes and start it again" if self.may_fetch() else "Close the game without saving and use Sync all")
                                 + ", or play on and choose afterwards (NEEDS YOU).")
            except Exception as error:
                self.log(f"could not look for newer saves on the NAS ({error})")

        import threading
        self.asking = threading.Thread(target=ask, daemon=True)
        self.asking.start()

    def newer_copy(self, primary, name):
        """The record of this game on the NAS when another device made it and it is not the save that was last in step here; else None."""
        meta = self.sm.read_meta(self.sm.game_dir(primary, name))
        return None if not meta.get("digest") or meta.get("last_device") in (None, self.device) or meta["digest"] == self.sm.get_base(self.device, name) else meta

    def has_it(self, name, digest):
        """
        16.0: is the save here, or the backup of it, that very copy? A linked game goes to the NAS under two names: the PC sent the second one first, and the Deck, which had
        the same save, told you to close the game without saving. The base is not set from this thread; the look after the game does that.
        """
        sm, game = self.sm, self.games.get(name)
        _, fallback = sm.get_roots(self.settings, self.platform)
        own = sm.read_meta(sm.game_dir(fallback, name)) if fallback else {}

        if own.get("digest") == digest and not own.get("seeded"):
            return True

        return bool(game) and sm.save_digest(sm.newest_switch_copy(game, self.platform), self.settings, self.platform) == digest

    def finish_steps(self, now):
        """
        16.0: what the steps of the linked games left to do (instep.finish), when nothing is open: a step that had to wait, and the backup of the other entries. After a fetch
        those wait three minutes: mostly the other device sends them itself. On the Deck's desktop a program that nobody knows may be open: no save folder is written then.
        """
        import instep
        ready = instep.due(self.sm, self.device, now)
        desktop = self.platform != "Windows" and desktop_mode(self.commands())

        if desktop:
            ready = {name: note for name, note in ready.items() if note.get("stepped")}

        if not ready or self.something_open():
            return

        self.next_linked = now + AWAY
        primary, _ = self.sm.get_roots(self.settings, self.platform)

        if all(note.get("stepped") and note.get("fetched") for note in ready.values()) and (not primary or not self.sm.reachable(primary)):
            return                                          # only the other entries of what was fetched, and the NAS does not answer: not a line in the log every five minutes

        names = {name for note in ready.values() for name in note.get("entries") or ()}

        if self.command("instep", "--finish", *(["--only-the-save"] if desktop else [])) not in (0, None):
            self.log(f"the other entries of a linked game could not be looked after now: {', '.join(sorted(ready)[:3])}", True)
            return

        self.log(f"linked games looked after: {', '.join(sorted(ready)[:3])}")
        self.needs_you()
        self.not_there_yet(names & set(self.games))

    def unseen(self, now, numbers=(), quiet=QUIET_OPEN):
        """
        15.9.35 (TODO 351), the Deck: Steam starts games and emulators there whose program name is not in Games.json or is another one, and then a save was
        backed up by nobody, without a word. So every ten minutes: which saves are not backed up (not_backed_up), and have rested for five minutes (ten seconds
        in gaming mode when no game is open)? Only
        the save itself is backed up: a game that nobody knows may be open, so no emulator's copy is written. The same save is tried once when that
        went well, else again after an hour. Returns True when there is more to do.
        """
        for lock in self.sm.state_files("launch-*.lock", self.device):
            pid = self.holder(lock)

            if pid in numbers or (pid and self.helper(pid)):
                return False                                # launch, or its helper, is busy with a game: it, or the next look, does it

        if any(emulator_of(p) for p in self.open):
            self.reload()                                   # its new folders and memory cards

        mine = set().union(*(self.programs.get(p, set()) for p in self.open)) if self.open else set()       # of a program that is open and known
        mine |= self.sm.linked_pending(self.device)         # 16.0: nobody played these, a step put them here
        _, fallback = self.sm.get_roots(self.settings, self.platform)

        for name in list(self.games):
            newest = self.newest(name) if name not in mine else 0

            if not newest or self.looked.get(name) == newest or self.later.get(name, 0) > now:
                continue

            if self.resting.get(name, (0, 0))[0] != newest:
                self.resting[name] = (newest, now)          # also for a date in the future (a clock that was ahead): unchanged since this look

            if now - (newest if newest <= now else self.resting[name][1]) < quiet:
                continue

            if not self.not_backed_up(name, newest, fallback):
                self.looked[name] = newest
                continue

            self.log(f"{name}: its save changed while no known program was open")

            if name not in self.save("no known program", [name], False, "--only-the-save"):
                self.later[name] = now + RETRY

            return True

        return False

    def learn(self):
        """
        15.9.1 (TODO 286): the save of a game without a program name changed. Was exactly one program open that nobody knows and that is in the
        game's own folder? Then that is remembered for 'pcwatch --names', which asks you. Games.json is never written from here.
        """
        if not self.nameless:
            return

        unknown = [(plain(re.split(r"[\\/]", path)[-1]), key_of(path), path) for path in self.files()]
        unknown = [one for one in unknown if one[0] not in self.programs and can_be_the_game(one[0])]

        for name, folders in self.nameless.items():
            before = self.near.get(name)
            now = {program: path for program, key, path in unknown if any(key.startswith(folder + os.sep) for folder in map(key_of, folders))}

            if not now and not before:
                continue                                    # nothing near it is open: its files are not looked at

            newest = self.newest(name)

            if before and newest > before["newest"]:
                both = dict(before["open"], **now)

                if len(both) == 1 and next(iter(both)) not in remembered_programs(self.sm, self.device).get(name, {}):
                    program, path = next(iter(both.items()))
                    self.log(f"{name}: its save changed while {program} was open. Give it that name with: pcwatch --names")
                    remember_program(self.sm, self.device, name, program, path)

            if now:
                self.near[name] = {"open": now, "newest": newest}
            else:
                self.near.pop(name, None)

    def file(self, ending):
        return self.sm.state_path(f"pcwatch.{ending}", self.device)

    def waiting_here(self, primary):
        """{game: fingerprint} of the backups that are only on this PC and newer than the NAS copy. A save that waits for your choice is not one."""
        import sendwaiting                                  # 15.8.0: the Deck's timer uses the same check
        local = sendwaiting.not_synced(self.sm, self.settings, self.platform, self.device)
        found = sendwaiting.waiting(self.sm, self.settings, self.platform, self.device, primary, local)
        sendwaiting.note_old(self.sm, self.device, {n: digest for n, (_, digest) in local.items() if n not in found})      # 15.9.1: for the main menu
        return found

    def send_waiting(self, primary):
        """15.7.0: backups made while the NAS was away, or too big for the upload after a game, are sent by Sync. Each one is tried once."""
        import sendwaiting
        mine = sendwaiting.kept_mine(self.sm, self.device)  # 15.9.0: "keep mine" chosen after a refusal: tried again at once
        waits = {n: d for n, d in self.waiting_here(primary).items() if self.sent.get(n) != (d, n in mine)}

        if not waits:
            return

        self.sent.update({n: (d, n in mine) for n, d in waits.items()})
        self.log(f"{len(waits)} backup(s) are only on this device, sending: {', '.join(sorted(waits)[:5])}")
        self.hung = False
        code = self.command("sync", "--quick")              # 16.10: it compared all games, and nothing else was looked after for minutes
        left, asks = sendwaiting.not_sent(self.sm, self.settings, self.platform, self.device, primary, waits)

        if asks:                                            # 15.9.0: refused by Sync, was logged as sent
            self.log(f"not sent, waits for your choice (NEEDS YOU): {', '.join(asks[:5])}")
            self.needs_you()

        if left or code not in (0, None):
            self.problem("sync", f"Still only on this device: {', '.join(map(self.called, left[:3])) or 'see the log'}. Open Game Save Manager: Status, or Sync all.")
        elif len(waits) > len(asks):
            self.log(f"{len(waits) - len(asks)} waiting backup(s) sent to the NAS")

    def to_solve(self, now):
        """16.0: this device's problems that have a button, for the icon's menu. From files here, and only when one of them changed (or after ten minutes): it is asked every minute."""
        sm, stamp = self.sm, []

        for name in ("conflicts", "instep", "trouble", "pcwatch-problems", "recent", "sendwaiting"):
            try:
                stat = os.stat(sm.state_path(f"{name}.json", self.device))
                stamp.append((stat.st_mtime_ns, stat.st_size))
            except OSError:
                stamp.append(None)

        stamp.append(sorted(lock.name for lock in sm.state_files("launch-*.lock", self.device)))

        if stamp != self.solve_stamp or now >= self.next_solve:
            sys.path.insert(0, str(sm.SCRIPT_DIR)) if str(sm.SCRIPT_DIR) not in sys.path else None
            import solving
            self.can_solve = [entry for entry in solving.problems_here(sm, self.config, self.platform) if entry["button"]]
            self.solve_stamp, self.next_solve = stamp, now + 10 * MINUTE

    def other_devices(self, primary):
        """15.9.33: the other devices' open problems for the icon's menu, and this one's list for them."""
        try:
            sys.path.insert(0, str(self.sm.SCRIPT_DIR)) if str(self.sm.SCRIPT_DIR) not in sys.path else None
            import otherdevices
            otherdevices.send_list(self.sm, self.config, self.platform, primary)
            found = otherdevices.lines(otherdevices.read_others(self.sm, self.settings, self.platform, primary), most=3)
            self.others = ["Problems on another device:"] + [f"    {line}" for line in found] if found else []
        except Exception as error:
            self.log(f"could not look at the other devices' problems ({error})")

    def other_profile(self, program, session):
        """15.9.11 (TODO 60): an emulator closed and none of its saves changed. Did it save into another user profile, which nobody backs up?"""
        try:
            sys.path.insert(0, str(self.sm.SCRIPT_DIR))
            import switchunify

            for found in switchunify.other_profiles(self.sm, self.sm.load_config(), self.platform, program, session["since"]):
                self.problem("profile " + str(found["entry"]), switchunify.other_profile_text(self.sm, found) + ". The health check says what to do.")
        except (OSError, ValueError) as error:
            self.log(f"could not look for another profile of {program} ({error})")

    def check_some(self, now):
        """
        15.9.10 (TODO 19): once a day, right after a look at the NAS while nothing is open: a few backups there are read and compared with their
        records (healthcheck.verify_some, a program of its own, a minute and a half at most). A damaged one is told, and stays in Status until it is right.
        """
        sys.path.insert(0, str(self.sm.SCRIPT_DIR))
        import healthcheck
        note, (primary, _) = healthcheck.checked_file(self.sm, self.device), self.sm.get_roots(self.settings, self.platform)

        try:
            if now - note.stat().st_mtime < CHECK_EVERY:
                return
        except OSError:
            pass                                            # never done yet

        if self.open or not primary or self.sm.holiday_mode(self.settings, self.platform) or not self.sm.reachable(primary):
            return

        before = healthcheck.read_checked(self.sm, self.device)
        self.command("verify", "--some")
        profiles = [k for k in self.troubles if k.startswith("profile ")]

        if profiles:                                        # 15.9.11: put right in Games.json or in the emulator meanwhile?
            import switchunify
            still = {f"profile {found['entry']}" for found in switchunify.other_profiles(self.sm, self.sm.load_config(), self.platform)}

            for key in set(profiles) - still:
                self.solved(key)

        after = healthcheck.read_checked(self.sm, self.device)
        bad = {name: entry["bad"] for name, entry in after.items() if entry.get("bad")}

        for name, wrong in bad.items():
            if after[name].get("found") == before.get(name, {}).get("found"):
                continue                                    # 16.0: a note of another day, and nobody could look at that copy now (a game was opened): it is no news

            self.problem("damaged " + name, f"The backup of {self.called(name)} on the NAS is damaged: {wrong}. Sync all puts it right when this device still has that save; else restore an older version.")

        for key in [k for k in self.troubles if k.startswith("damaged ") and k[8:] not in bad]:
            self.solved(key)

        self.tried_out(healthcheck)

    def tried_out(self, healthcheck):
        """16.0: the backups that did not come back whole in a test folder (healthcheck.prove). The backup itself was read and is right, so nothing is sent again."""
        wrong = healthcheck.proof_summary(self.sm, self.device)[3] if self.settings.get("ProveRestores", True) else {}

        for name, why in wrong.items():
            self.problem("restore " + name, f"A test restore of {self.called(name)} on this device did not give the same files: {why}. The backup itself is right: restore it on the other device, or see the log.")

        for key in [k for k in self.troubles if k.startswith("restore ") and k[8:] not in wrong]:
            self.solved(key)

    def look_for_games(self, now):
        """
        16.0: games on this device that are not in Games.json yet (newgames.py, a program of its own, 20 seconds at most), once a day, or an hour after the last
        time when Steam or Quiver has a new game. One notice for each certain one, ever; a yes is given in the menu. Nothing is added from here.
        """
        try:
            sys.path.insert(0, str(self.sm.SCRIPT_DIR)) if str(self.sm.SCRIPT_DIR) not in sys.path else None
            import newgames, solving

            if not newgames.due(self.sm, self.device, now):
                self.next_games = now + QUIET_OPEN
                return

            if self.busy() or solving.something_runs(self.sm, self.config, self.platform, running=self.running, commands=self.commands):
                return                                      # asked again in a minute

            self.next_games = now + newgames.SOONER         # also when it fails

            if self.command("newgames", "--look") == 0:
                names = newgames.to_tell(self.sm, self.config, self.platform)

                if names:
                    self.log(f"games found on this device: {', '.join(names)}")
                    self.notice("Game Save Manager", f"Found on this device: {', '.join(names[:4])}{' ...' if len(names) > 4 else ''}. Open the program, N Add a game, to add them.")

                links = newgames.links_to_tell(self.sm, self.config, self.platform)

                if links:
                    self.log(f"games to link found: {', '.join(links)}")
                    self.notice("Game Save Manager", f"In an emulator and as a recomp: {', '.join(links[:3])}{' ...' if len(links) > 3 else ''}. Open the program, N Add a game, 5, to let both keep the same save.")
        except Exception as error:                          # it only proposes something: never a reason to stop
            self.next_games = now + RETRY
            self.sm.plog.info("PCWATCH  could not look for new games (%s)", error)

    def fetch(self):
        """Nothing is open: newer saves of the other device. Only the safe ones; two changed saves go to NEEDS YOU. False: the NAS did not answer, None: not any more at the end."""
        sm = self.sm
        primary, _ = sm.get_roots(self.settings, self.platform)

        if sm.holiday_mode(self.settings, self.platform):
            return True

        if not primary or not sm.reachable(primary):
            return False

        if self.platform == "Windows" or self.send_now or not self.timer_sends():      # 15.9.36: the Deck's timer does this work already, 16.0: but only every 15 minutes
            self.send_now = set()
            self.send_waiting(primary)

        self.bell_names, self.next_listen = None, 0         # 16.0: a device that is new on the NAS is heard from now on

        try:
            self.hear(primary)                              # what rang until now is brought by this look
        except Exception as error:
            sm.plog.info("PCWATCH  could not ask whether another device sent a save (%s)", error)

        self.other_devices(primary)

        if not sm.load_recent(self.device):                 # 15.4.0: the first time: what the NAS knows (later saves are noted as they come)
            sm.recent_saves(self.config, self.platform)

        fetched = 0
        seen = set().union(*self.programs.values()) if self.programs else set()
        slow = 0
        anything = self.platform == "Windows"               # there a game that nobody knows can be open; the Deck fetches in gaming mode only (may_fetch)

        for name, game in self.games.items():
            if anything and (name not in seen or name not in self.named):
                continue                                    # no program name known: it may be open right now. 16.0: also a recomp whose emulator is known

            try:
                asked = time.monotonic()
                meta = self.newer_copy(primary, name)

                slow += time.monotonic() - asked > SLOW

                if slow > 1:                                # once is a NAS whose disks were asleep
                    self.log("the NAS answers very slowly: looking for newer saves goes on later")
                    self.next_fetch = self.clock() + AWAY   # 16.0: a bell was heard perhaps: not after half an hour
                    return True                             # 15.9.36: 60 games of it would hold up the watcher for half an hour

                if not meta and "fetch " + name in self.troubles and sm.read_meta(sm.game_dir(primary, name)).get("digest"):
                    self.solved("fetch " + name)            # 16.0: Sync all fetched it, or this device sent its own

                if not meta or self.tried.get(name, ("", 0, 0))[0] == meta["digest"] and self.clock() < self.tried[name][2]:
                    continue

                if self.refused.get(name) == meta["digest"]:
                    continue                                # 15.7.0: this same copy was refused before; a new one is tried again

                if self.something_open():
                    self.log("a game was opened: fetching goes on later")
                    self.next_fetch = 0
                    return True

                if self.kept_by_steam(name):
                    self.refused[name] = meta["digest"]
                    self.log(f"{name}: a newer save is on the NAS, but Steam Cloud keeps this save too: left to Steam (Sync all fetches it)")
                    continue

                with sm.save_turn("backup", say=False) as free:
                    if not free:
                        self.next_fetch = 0                 # you are syncing: look again in a minute
                        return True

                    with sm.own_part("solving").watch_games(sm, self.config, self.platform, ask=self.now_open) as opened:
                        text = sm.pull_now(sm.newest_switch_copy(game, self.platform), self.config, self.platform)

                came = sm.did_what(text)               # 16.9: what happened, not how it is said

                if any(opened) and came != "fetched":      # 15.9.36: started while the save was on its way here: nothing was changed
                    self.log(f"{name}: {opened[-1]} was opened: the newer save is fetched later")
                    self.next_fetch = 0
                    return True

                if came in ("fetched", "both", "same"):
                    self.solved("fetch " + name)            # 16.0

                if came == "fetched":
                    fetched += 1
                    self.log(f"{name}: {text.split('.')[0]}")
                    late = self.now_open()                  # 16.0: started between the last question and this moment: it may have read the save from before

                    if late and name in self.programs.get(late, {name}):
                        self.problem("newer " + name, f"{self.called(name)}: a newer save was fetched at the moment that {late} was started. If the game shows your old save, "
                                     "close it without saving and start it again.")
                elif came == "failed":
                    folder = sm.game_dir(primary, name)
                    times = self.tried[name][1] + 1 if self.tried.get(name, ("",))[0] == meta["digest"] else 1
                    self.tried[name] = (meta["digest"], times, self.clock() + RETRY)

                    if not sm.reachable(primary):           # 15.9.36: the Wi-Fi went away; the copy was called bad until the watcher started again
                        self.tried[name] = (meta["digest"], times - 1, 0)
                        self.log(f"{name}: the NAS went away while its newer save was fetched, nothing was changed: again in a minute")
                        self.next_fetch = self.clock() + MINUTE
                        return True

                    if (sm.read_meta(folder).get("digest") == meta["digest"] and not (folder / sm.PUSH_MARKER).exists()
                            and not sm.nas_copy_complete(folder, sm.list_files(folder / "Current", [], []))):
                        self.refused[name] = meta["digest"]      # the copy itself is not whole: this one is not tried again

                    if name in self.refused and self.refused[name] == meta["digest"] or times > 1:
                        self.problem("fetch " + name, f"{self.called(name)}: the newer save on the NAS could not be fetched. More tools > Check the NAS copies shows why.")
                    else:
                        self.log(f"{name}: the newer save could not be fetched, nothing was changed: again in an hour")
                elif came == "both" and name in sm.linked_pending(self.device):
                    self.log(f"{name}: the other device is still sending the same game: looked at again in a few minutes")      # 16.0
                elif came == "both" and name not in sm.waiting_conflicts(self.device):      # 15.9.36: or a restore of yours lost its own reason
                    sm.note_conflict(self.device, name, "changed on both devices")
            except Exception as error:
                self.log(f"problem: {name} could not be checked ({error})", True)

        if fetched:
            self.reload()

        self.needs_you()
        return True if sm.reachable(primary) else None      # 16.0: gone in the middle, every record looked like "nothing there"

    def timer_sends(self):
        """Is the timer of sendwaiting.py switched on (the Deck)?"""
        try:
            import sendwaiting
            return bool(sendwaiting.timer_state()[0])
        except Exception:
            return False


# ---------------------------------------------------------------- problems that stay visible
KEPT = ("backup", "after", "instep", "settings", "watcher", "damaged", "profile", "fetch", "restore", "update")     # a choice that waits is in NEEDS YOU already


def problems_file(sm, device):
    return sm.state_path("pcwatch-problems.json", device)


def read_problems(sm, device):
    try:
        data = json.loads(problems_file(sm, device).read_text(encoding="utf-8"))
        return {k: v for k, v in data.items() if isinstance(v, dict) and v.get("text") and v.get("when")} if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def write_problems(sm, device, problems):
    try:
        if problems:
            sm.write_json_atomic(problems_file(sm, device), problems)
        else:
            problems_file(sm, device).unlink(missing_ok=True)
    except OSError:
        pass


def problems(sm, device):
    """{key: {"text", "when"}} for Status and NEEDS YOU: what the watcher could not do. A later backup of that game settles it."""
    found = read_problems(sm, device)

    if found:
        later = {(name, where): when for when, name, where in reversed(sm.load_recent(device))}
        found = {k: v for k, v in found.items() if not (k.startswith("backup ") and str(later.get((k[7:], device), "")) > v["when"])}

    return found


def forget_problem(sm, device, key):
    """You saw it (NEEDS YOU)."""
    write_problems(sm, device, {k: v for k, v in read_problems(sm, device).items() if k != key})


# ---------------------------------------------------------------- command
def watch_on(settings, platform="Windows"):
    """15.2.2: the setting PcWatch. A shortcut made by 15.1.x has no --auto and its device never wrote the setting: while that
    shortcut is there and the setting is missing, it counts as on (at the start AND in the check every minute).
    The Deck: the enabled service is the switch. PcWatch is shared by all devices, so it says nothing about this one."""
    if platform != "Windows":
        return service_on()

    if "PcWatch" in settings:
        return bool(settings["PcWatch"])

    try:
        return startup_link().is_file()
    except KeyError:                                        # no APPDATA
        return False


def startup_link():
    return Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / LINK


def start_hidden(sm):
    flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    subprocess.Popen([python_exe(True), str(sm.SCRIPT_DIR / "savemanager.py"), "pcwatch", "--auto"], cwd=str(sm.SCRIPT_DIR), creationflags=flags,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)


def status(sm, device):
    """(does it run, text)"""
    try:
        data = json.loads(sm.state_path("pcwatch.json", device).read_text(encoding="utf-8"))
        age = (datetime.now() - datetime.fromisoformat(data["beat"])).total_seconds()
    except (OSError, ValueError, KeyError):
        return False, "not running (More tools > PC watcher, or: pcwatch --install)" if on_windows() else "not running (switch it on: pcwatch --install)"

    held = lives(sm.SCRIPT_DIR)

    # The Deck: the lock alone says it; after a night asleep the last sign is hours old while the watcher is fine.
    if age > 4 * MINUTE + 1800 * bool(data.get("open")) and (on_windows() or not held):
        return False, f"not running (last sign {data['beat'].replace('T', ' ')})"

    if held is False and (not on_windows() or not sm.pid_alive(data.get("pid"))):      # 15.7.0: after a power cut the sign stays behind
        return False, f"not running (it stopped without a word after {data['beat'].replace('T', ' ')})"

    return True, f"running (v{data.get('version')}), last: {data.get('last')}"


def takes_launches(sm, device):
    """15.9.1: does a watcher run that understands the note of 'launch' (handed_work)? One from before 15.9.1 does not say that it does."""
    try:
        data = json.loads(sm.state_path("pcwatch.json", device).read_text(encoding="utf-8"))
        return ("launch" in data.get("takes", ()) and not sm.state_path("pcwatch.stop", device).exists() and status(sm, device)[0]
                and lives(sm.SCRIPT_DIR) is not False)
    except (OSError, ValueError, AttributeError, TypeError):
        return False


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


# ---------------------------------------------------------------- the Deck's service
def service_on():
    """Is the service enabled? (`systemctl --user enable` makes this link; no program is started to ask)"""
    import sendwaiting
    return os.path.lexists(sendwaiting.unit_folder() / "default.target.wants" / UNIT)


def service_text(python, script):
    from sendwaiting import quoted
    return ("[Unit]\nDescription=Game Save Manager: back up games that are closed\nStartLimitIntervalSec=600\nStartLimitBurst=5\n\n"
            f"[Service]\nType=simple\nExecStart={quoted(python)} {quoted(script)} pcwatch --auto\n"
            # It ends with AGAIN_CODE after an Upgrade, and with 0 when it should stay away.
            "Restart=on-failure\nRestartSec=10\n"
            # When the Deck is switched off the watcher is told first, and a backup that runs gets half a minute.
            "KillMode=mixed\nTimeoutStopSec=30\nNice=10\nIOSchedulingClass=idle\n\n[Install]\nWantedBy=default.target\n")


def install_service(sm, stop):
    import sendwaiting
    unit = sendwaiting.unit_folder() / UNIT

    if lives(sm.SCRIPT_DIR) and sendwaiting.systemctl("is-active", UNIT)[0]:
        print("A watcher runs in another window. End that one first (Ctrl+C), then try again.")
        return 1

    try:
        unit.parent.mkdir(parents=True, exist_ok=True)

        with open(unit, "w", encoding="utf-8", newline="\n") as file:
            file.write(service_text(sys.executable or "/usr/bin/python3", sm.SCRIPT_DIR / "savemanager.py"))

        stop.unlink(missing_ok=True)
    except OSError as error:
        print(f"The service could not be written: {error}")
        return 1

    sendwaiting.systemctl("reset-failed", UNIT)             # after too many faults systemd would refuse the start

    for words in (("daemon-reload",), ("enable", UNIT), ("start", UNIT)):
        code, text = sendwaiting.systemctl(*words)

        if code:
            print(f"systemd did not take it ({' '.join(words)}): {text}\nTake it away with: pcwatch --remove")
            return 1

    sm.plog.info("PCWATCH  starts with the Deck from now on")
    print("Done: the watcher runs now and starts with the Deck, in gaming mode and on the desktop. A game that is closed is backed up,\n"
          "also when it was started without the launch option. A newer save from the PC is fetched while no game is open;\n"
          "only the launch option also looks right before a game starts.\n"
          "Which games it cannot see: pcwatch --status. Take it away with: pcwatch --remove")
    return 0


def remove_service(sm, stop):
    """The .stop file first: the watcher ends after the backup it is making. systemd would cut that off."""
    import sendwaiting
    stop.parent.mkdir(parents=True, exist_ok=True)
    stop.write_text("stop", encoding="utf-8")
    runs = lives(sm.SCRIPT_DIR) is not False                # not sure counts as yes
    code, text = sendwaiting.systemctl("disable", *([] if runs else ["--now"]), UNIT)

    if code and service_on():
        print(f"systemd did not take it away: {text}")
        return 1

    (sendwaiting.unit_folder() / UNIT).unlink(missing_ok=True)
    sendwaiting.systemctl("daemon-reload")
    sm.plog.info("PCWATCH  removed from the Deck's start")
    print("Done: it does not start with the Deck any more" + (", and the running one ends within a few seconds (after its backup, if it is making one)."
                                                               if runs else "."))
    return 0


# ---------------------------------------------------------------- games without a program name (15.9.1, TODO 286)
SEVERAL = {"retroarch", "steam", "steamwebhelper", "reaper", "explorer", "cmd", "conhost", "powershell", "pwsh", "wscript", "cscript", "rundll32", "py",
           "pythonw", "javaw", "dotnet", "electron", "wine", "wine64", "wineserver", "proton", "umu-run", "flatpak", "gamescope", "gamemoderun", "mangohud",
           "chrome", "msedge", "firefox", "quiver", "quiver launcher", "epicgameslauncher", "galaxyclient", "playnite.desktopapp",
           "playnite.fullscreenapp", "upc", "ubisoftconnect", "eadesktop", "origin", "battle.net", "heroic", "lutris", "bottles", "dosbox", "scummvm",
           "xenia", "xenia_canary", "vita3k", "project64", "snes9x", "snes9x-x64", "emuhawk", "lime3ds", "sudachi", "torzu"}      # emulators steamsetup does not know
HELPERS = re.compile(r"unins|protected_game|crash|setup|install|redist|launcher|updat|patcher|config|prereq|touchup|anticheat|battleye|helper|reporter|overlay|webview", re.I)
NO_PROGRAM = (".bat", ".cmd", ".vbs", ".ps1", ".lnk", ".url", ".desktop", ".appimage")      # what runs then has another name
GENERAL = {"program files", "program files (x86)", "programdata", "users", "public", "documents", "my games", "saved games", "appdata", "local", "locallow",
           "roaming", "steam", "steamapps", "common", "userdata", "games", "epic games", "gog games", "emulation", "ports", "roms", "downloads", "desktop",
           "onedrive", "home", "deck", ".local", "share", ".config", ".var", "compatdata", "pfx", "drive_c", "steamuser", "mnt", "media", "run", "gse saves"}


def key_of(path):
    return os.path.normcase(os.path.normpath(str(path)))


def can_be_the_game(program):
    """Not one that belongs to several games (an emulator, python, Steam, a launcher), and no uninstaller or other helper."""
    import steamsetup
    emulator = any(re.match(rf"{re.escape(name)}(?![a-z])", program) for name in steamsetup.EMULATORS)
    return bool(program) and not (emulator or program in SEVERAL or INTERPRETER.fullmatch(program) or HELPERS.search(program) or program.endswith(NO_PROGRAM))


def who_is_where(paths):
    """{folder: names of the games that have a save in it, however deep} from {game: [its save folders]}."""
    holds = {}

    for name, mine in paths.items():
        for path in mine:
            for folder in (path, *path.parents):
                holds.setdefault(key_of(folder), set()).add(name)

    return holds


def own_folders(name, save, holds, most=6):
    """The folders that can only be this game's, the nearest first: its save folder and those above it, until a general one or one with
    another game's save in it."""
    save, found = Path(save), []

    for folder in ([] if save.is_file() else [save]) + list(save.parents):
        if len(found) == most or folder == folder.parent or folder.name.lower() in GENERAL or folder == Path.home() or holds.get(key_of(folder), set()) - {name}:
            break

        found.append(folder)

    return found


def programs_below(folder, room, deep=3):
    """([.exe files of a game's folder], was everything looked at?): at most three folders deep and room["folders"] folders."""
    found, todo = [], [(str(folder), 0)]

    while todo:
        if room["folders"] <= 0 or time.monotonic() > room["until"]:
            return found, False

        here, level = todo.pop(0)
        room["folders"] -= 1

        try:
            with os.scandir(here) as entries:
                for entry in entries:
                    if entry.name.lower().endswith(".exe"):
                        found.append(entry.path)
                    elif level < deep and entry.is_dir(follow_symlinks=False):
                        todo.append((entry.path, level + 1))
        except OSError:
            continue

    return found, True


def called_like(program, *names):
    """Is this program called like the game or its folder? 'witcher3' for 'The Witcher 3 - Wild Hunt'."""
    letters = lambda text: re.sub(r"[^a-z0-9]", "", str(text).lower())
    mine = letters(re.sub(r"[-_ ]?(win64|win32|wingdk|x64|x86|64|32)?[-_ ]?(shipping)?$", "", program)) or letters(program)
    return any(len(mine) > 2 and mine in other or len(other) > 3 and other in mine for other in map(letters, names))


def program_of(name, folders, until):
    """The one .exe in the game's own folder that can be the game, as (program, path), or None: the only one, else the only one that fits."""
    room = {"folders": 300, "until": until}

    for folder in folders:
        files, everything = programs_below(folder, room)
        good = {}

        for file in files:
            program = plain(Path(file).name)

            if can_be_the_game(program):
                good.setdefault(program, file)

        if not good:
            continue

        shipping = {p: f for p, f in good.items() if p.endswith("-shipping")}            # Unreal: Name.exe only starts this one

        if len(good) > 1 or not everything:
            good = shipping if len(shipping) == 1 else {p: f for p, f in good.items() if called_like(p, name, folder.name)}

        return next(iter(good.items())) if len(good) == 1 else None

    return None


def command_program(steam, exe, options=()):
    """(program, path) of a command that starts a game, or None for an emulator, a script or a launcher."""
    words = [str(exe).strip().strip('"'), *options]

    if steam.classify(words[0], " ".join(options))["kind"] == "emulator":
        return None

    last = len(words) - 1 - words[::-1].index("--") if "--" in words[:-1] else -1           # the Deck: reaper ... -- wrapper -- the game
    path = next((w for w in words if w.lower().endswith(".exe")), words[last + 1])
    program = plain(re.split(r"[\\/]", path)[-1])
    return (program, path) if can_be_the_game(program) else None


def started_with(sm, platform, names):
    """[(game, program, path, how we know)] from Logs/launch-calls.log (what 'launch' was told to start here) and the Steam shortcuts."""
    import ast, steamsetup
    by_name, calls, found = {n.lower(): n for n in names}, {}, []

    try:
        with open(sm.SCRIPT_DIR / "Logs" / "launch-calls.log", "rb") as file:
            file.seek(0, 2)
            file.seek(max(0, file.tell() - 500_000))
            lines = file.read().decode("utf-8", "replace").splitlines()
    except OSError:
        lines = []

    for line in lines:
        try:
            words = ast.literal_eval(line[line.index("["):])
            end = words.index("--", words.index("launch"))
            calls[words[end - 1].lower()] = words[end + 1:]         # the last start counts
        except (ValueError, SyntaxError, AttributeError, IndexError):
            continue

    for game, words in calls.items():
        one = command_program(steamsetup, words[0], words[1:]) if game in by_name and words else None
        found += [(by_name[game], *one, "it was started with")] if one else []

    tokens = {n: steamsetup.name_tokens(n) for n in names}

    for file in steamsetup.current_profile_files(steamsetup.shortcut_files(sm, platform)):
        try:
            _, shortcuts = steamsetup.field(steamsetup.parse_vdf(Path(file).read_bytes()), "shortcuts")
        except (OSError, ValueError, IndexError):
            continue

        for kind, _, fields in (shortcuts[2] if shortcuts else []):
            if kind != 0x00:
                continue

            title, exe, options = (steamsetup.get_text(fields, key) for key in ("AppName", "Exe", "LaunchOptions"))
            line = steamsetup.NAME_RE.search(options) if "savemanager.py" in options else None
            same = [by_name.get(line.group(2).lower())] if line else [n for n in names if steamsetup.similarity(steamsetup.name_tokens(title), tokens[n]) >= 1]
            before = steamsetup.strip_manager(exe, options) or (exe, options)
            one = command_program(steamsetup, before[0], [before[1]] if before[1] else []) if len(same) == 1 and same[0] else None
            found += [(same[0], *one, "your Steam shortcut starts")] if one else []

    return found


def quiver_programs(sm, config, platform, data):
    """[(game, program, path, how we know)] of the ports in the Quiver library whose entry in Games.json has no program."""
    import quiver
    root = quiver.quiver_folder(config.get("Settings", {}), platform, data.get("Games", []))      # 16.0: also on the Deck's card
    results = quiver.check(sm, {"Settings": config.get("Settings", {}), "Games": data.get("Games", [])}, platform, root) if root else []
    return [(entry, plain(port["exe"]), str(port["install"] / port["exe"]), "Quiver starts") for kind, port, entry, _, _ in results
            if kind == "program" and can_be_the_game(plain(port["exe"]))]


def names_file(sm, device):
    return sm.state_path("pcwatch-names.json", device)


def remembered_programs(sm, device):
    """{game: {program: {"path", "when"}}}: what the watcher saw open while the save of a game without a name changed."""
    try:
        data = json.loads(names_file(sm, device).read_text(encoding="utf-8"))
        return {game: dict(seen) for game, seen in data.items()}
    except (OSError, ValueError, AttributeError, TypeError):
        return {}


def remember_program(sm, device, game, program, path):
    known = remembered_programs(sm, device)
    known.setdefault(game, {})[program] = {"path": str(path), "when": datetime.now().isoformat(timespec="seconds")}

    try:
        sm.write_json_atomic(names_file(sm, device), known, ensure_ascii=False)
    except OSError:
        pass


def name_ideas(sm, config, platform, watcher, data, names):
    """{game: {program: (path, how we know)}}: every program that may be a game's, from what is known here; no drive is searched."""
    found, wanted, device = {n: {} for n in names}, set(names), watcher.device
    several = set(watcher.programs) | {plain(p) for g in data.get("Games", []) for p in sm.process_names(g)}
    ideas = []

    for source in (lambda: started_with(sm, platform, names), lambda: quiver_programs(sm, config, platform, data),
                   lambda: [(game, *next((p, one.get("path", ""), "it was open while the save changed:") for p, one in seen.items()))
                            for game, seen in remembered_programs(sm, device).items() if len(seen) == 1]):
        try:
            ideas += source()
        except Exception as error:
            sm.plog.info("PCWATCH  names: a source could not be read (%s: %s)", error.__class__.__name__, error)

    until = time.monotonic() + 15                           # for all games together

    for name in names:
        one = program_of(name, watcher.nameless.get(name, []), until)
        ideas += [(name, *one, "the program in its folder:")] if one else []

    for game, program, path, how in ideas:
        if game in wanted and program not in several:
            found[game].setdefault(program, (path, how))

    count = {}

    for programs in found.values():
        for program in programs:
            count[program] = count.get(program, 0) + 1

    return {game: {p: v for p, v in programs.items() if count[p] == 1} for game, programs in found.items()}      # one name for two games says nothing


def shown_program(program, path):
    """As it is written on the disk, without .exe."""
    name = re.split(r"[\\/]", str(path))[-1]
    return (name[:-4] if name.lower().endswith(".exe") else name) if plain(name) == program else program


def add_names(sm, config, platform):
    """pcwatch --names and the line in More tools: proposes a program for each game without one, and writes your answers in one change."""
    data = sm.read_games_json()[0]
    watcher = Watcher(sm, platform)
    missing, written = not_watched(watcher), {str(g.get("Name")) for g in data.get("Games", []) if isinstance(g, dict)}
    names = [n for n in missing if n in written]

    if not missing:
        print("Every game with a save on this device has a program name: the watcher sees them all.")
        return 0

    print(f"\n{len(missing)} game(s) with a save on this device have no program name (Process in Games.json), so the watcher does not see them close.\n"
          "Looking for their programs ...")
    ideas = name_ideas(sm, config, platform, watcher, data, names)
    known, picks = [n for n in names if ideas[n]], {}

    for number, name in enumerate(known, start=1):
        options = list(ideas[name].items())
        print(f"\n{name}   (game {number} of {len(known)} with a proposal)\n")

        for place, (program, (path, how)) in enumerate(options, start=1):
            print(f" {place}  {shown_program(program, path)}   ({how} {path})")

        print(" 0  stop asking")
        answer = sm.ask("\nIs this its program? Its number = yes, Enter = leave it: ").strip()

        if answer == "0":
            break

        if answer.isdecimal() and 1 <= int(answer) <= len(options):
            program, (path, _) = options[int(answer) - 1]
            picks[name] = shown_program(program, path)

    done = write_names(sm, config, platform, picks) if picks else []
    left = [n for n in missing if n not in done]

    if left:
        print(f"\nNo program found for, or none chosen: {len(left)}\n")
        print("\n".join(f" {number:>3}  {sm.shown_name({'Name': name})}" for number, name in enumerate(left, start=1)))      # 15.9.33: all of them (it stopped at 12)
        print("\nPlay one while the watcher runs: when its program is in the game's own folder it is remembered and proposed here. Or write it in Games.json "
              "yourself:  \"Process\": \"name\"")
        done = leave_out(sm, config, platform, left) or done

    if not done:
        print("\nNothing was changed.")

    return 0


def no_games(settings):
    """15.9.33 (TODO 350): the entries that you called no game (Settings.NoProgram, shared by all devices): notes, a folder with mods. Only backed up, never asked about."""
    listed = settings.get("NoProgram")
    return {str(name) for name in listed} if isinstance(listed, list) else set()


def leave_out(sm, config, platform, names):
    """Which of these are no games? They stay backed up as they are and are not in this list any more. Writes one setting after your yes."""
    answer = sm.ask("\nIs one of these no game (notes, a folder with mods)? Its number, more with a space between them, takes it off this list; Enter = no: ").split()
    chosen = [names[int(word) - 1] for word in answer if word.isdecimal() and 1 <= int(word) <= len(names)]

    if not chosen or sm.ask(f"Never ask for a program for {', '.join(chosen)}? Backups go on as before. [y/N]: ").strip().lower() != "y":
        return []

    def change(data):
        listed = data.setdefault("Settings", {}).get("NoProgram")
        listed = listed if isinstance(listed, list) else []
        data["Settings"]["NoProgram"] = listed + [n for n in chosen if n not in listed]

    if not sm.edit_games_json(change):
        return []

    config.setdefault("Settings", {})["NoProgram"] = sorted(no_games(config.get("Settings", {})) | set(chosen))
    sm.plog.info("PCWATCH  no games, so no program name wanted: %s", ", ".join(chosen))
    print(f"Done: {len(chosen)} off this list. Back in it: take the name out of NoProgram in Games.json (Settings).")
    return chosen


def write_names(sm, config, platform, picks):
    """The programs you said yes to, in one change of Games.json. Returns the games that have one now."""
    print("\n" + "\n".join(f"  {name}: {program}" for name, program in picks.items()))

    if sm.ask(f"\nWrite {'this name' if len(picks) == 1 else f'these {len(picks)} names'} to Games.json? [y/N]: ").strip().lower() != "y":
        return []

    done = []

    def change(data):
        done.clear()

        for game in data["Games"]:
            name = game.get("Name")

            if name in picks and name not in done and not sm.process_names(game):
                game["Process"] = picks[name]
                done.append(name)

        return None if done else False

    copy = sm.edit_games_json(change)

    if not copy:
        return []

    sm.plog.info("PCWATCH  program names written: %s", ", ".join(f"{name} = {picks[name]}" for name in done))
    print(f"Done: {len(done)} game(s) (copy from before: {copy}). A watcher that runs reads them within a minute.")
    fresh = sm.expand_games(sm.load_config(), platform)     # the menu goes on with them
    config.clear()
    config.update(fresh)
    return done


def not_watched(watcher):
    """Games with a save on this device and no program name (Process): nobody can see them close."""
    return sorted(n for n in watcher.games if n not in watcher.named and n not in no_games(watcher.settings) and any(p.exists() for p in watcher.paths[n]))


def show_status(sm, config, platform, device):
    """Only reads."""
    settings = config.get("Settings", {})

    try:                                                    # 15.7.0
        did = json.loads(sm.state_path("pcwatch.json", device).read_text(encoding="utf-8")).get("history") or []
    except (OSError, ValueError, AttributeError):
        did = []

    windows = platform == "Windows"
    lines = [f"  {'PC' if windows else 'Deck'} watcher: " + status(sm, device)[1]] + [f"    {line}" for line in did]
    lines += [f"  Starts with {'Windows' if windows else 'the Deck'}: {'yes' if (startup_link().is_file() if windows else service_on()) else 'no'}"]

    if not windows:                                         # 16.0
        import selfupdate
        lines += selfupdate.status_lines(sm, settings, device)

    lines += ["  Icon by the clock: click it to stop the watcher"] if windows and settings.get("PcWatchTray", True) else []
    lines += [f"  Not solved yet: {t['text']}  ({t['when'].replace('T', ' ')})" for t in problems(sm, device).values()]

    try:
        names = not_watched(Watcher(sm, platform))
    except (OSError, ValueError) as error:                  # Games.json is being saved, or has a mistake in it
        print("\n".join(lines + [f"  Which games it cannot see is not known now ({error})."]))
        return

    if windows and names:                                   # 15.9.1
        lines += [f"  Not seen, no program name (Process) in Games.json: {len(names)} game(s). Fill them in: pcwatch --names"]

    if not windows:
        lines += [f"  Cannot be watched here, no program name (Process) in Games.json: {len(names)}"] if names else ["  Every game with a save here has a program name."]
        lines += [f"    {sm.shown_name(watched)}" for watched in ({"Name": n} for n in names)]
        lines += ["  Their saves are backed up some minutes after they changed (looked at every ten minutes). Newer saves from the PC are fetched",
                  "  for them in gaming mode only (on the desktop nobody could tell that they are open). With a program name both are better: pcwatch --names"] if names else []

    print("\n".join(lines))


def run_linux_command(sm, config, platform, args, device, stop):
    """--status / --install / --remove on the Deck, and the line in More tools (ask). None = none of these."""
    menu = getattr(args, "ask", False)

    if getattr(args, "status", False) or menu:
        show_status(sm, config, platform, device)

        if not menu or not shutil.which("systemctl"):
            return 0

        on = service_on()

        if sm.ask(f"{'Switch the watcher off' if on else 'Watch for closed games from now on'}? [y/N]: ").strip().lower() != "y":
            return 0

        return remove_service(sm, stop) if on else install_service(sm, stop)

    if getattr(args, "install", False) or getattr(args, "remove", False):
        if not shutil.which("systemctl"):
            print("This system has no systemd, so nothing can start the watcher by itself.")
            return 1

        return install_service(sm, stop) if getattr(args, "install", False) else remove_service(sm, stop)

    return None


def run(sm, config, platform, args):
    device = sm.get_device_name(config.get("Settings", {}), platform)
    windows = platform == "Windows"

    if getattr(args, "names", False):                       # 15.9.1
        return add_names(sm, config, platform)

    if not windows:
        code = run_linux_command(sm, config, platform, args, device, sm.state_path("pcwatch.stop", device))

        if code is not None:
            return code

    if getattr(args, "status", False):
        show_status(sm, config, platform, device)
        return 0

    if getattr(args, "install", False):
        if not switch(sm, True):
            print("The setting PcWatch could not be switched on, so nothing was changed.")
            return 1

        if not install(sm):
            print("The shortcut in the Startup folder could not be made.")
            return 1

        sm.state_path("pcwatch.stop", device).unlink(missing_ok=True)
        start_hidden(sm)
        sm.plog.info("PCWATCH  starts with Windows from now on")
        print(f"Done: the watcher starts with Windows and is started now.\n  {startup_link()}\nTake it away with: pcwatch --remove")
        return 0

    if getattr(args, "remove", False):
        startup_link().unlink(missing_ok=True)
        sm.state_path("pcwatch.stop", device).write_text("stop", encoding="utf-8")
        switch(sm, False)
        sm.plog.info("PCWATCH  removed from the Windows start")
        print("Done: it does not start with Windows any more, and a running one ends within a few seconds.")
        return 0

    # 15.2.1: started without a window (pythonw: Windows' start or a restart) counts as --auto; a shortcut made by 15.1.x has no
    # --auto and its device no PcWatch setting: while that shortcut is there and the setting was never written, it counts as on.
    auto = getattr(args, "auto", False) or Path(sys.executable).name.lower() == "pythonw.exe"

    if auto and not watch_on(config.get("Settings", {}), platform):
        sm.plog.info("PCWATCH  not started: switched off" + (" in the settings" if windows else ", its service is not enabled"))
        return 0

    mine = None

    for _ in range(30):                                     # the one before may just be ending (a new version)
        mine = only_one(sm.SCRIPT_DIR)

        if mine:
            break

        time.sleep(1)

    if not mine:
        print("The watcher runs already.")
        sm.plog.info("PCWATCH  another watcher runs already: this one ends")
        return 0

    for name in ("stdout", "stderr"):                       # pythonw has none
        if getattr(sys, name) is None:
            setattr(sys, name, open(os.devnull, "w", encoding="utf-8"))

    watcher = Watcher(sm, platform, auto=auto, notice=show_notice if windows else sm.notify)
    watcher.file("stop").unlink(missing_ok=True)            # left by a --remove when none was running
    watcher.next_fetch = time.time() + 2 * MINUTE            # let Windows and the network come up first
    watcher.waiting = set(sm.waiting_conflicts(device)) | set(sm.step_waiting(device))
    watcher.log(f"started, {len(watcher.programs)} programs known")
    faults = 0
    tray, told, code = None, [], 0

    if not on_windows():                                    # the Deck goes off: end after the backup that runs, not in it
        import signal
        signal.signal(signal.SIGTERM, lambda *_: told.append(1))

    if windows and config.get("Settings", {}).get("PcWatchTray", True):     # 15.1.2
        try:
            import artwork
            icon = artwork.unpack(sm).get("ico")
        except Exception:
            icon = None

        tray = Tray(sm, device, icon)

        if tray.start():
            watcher.notice = tray.balloon
        else:
            tray = None

    if not auto:
        print(f"The {'PC' if windows else 'Deck'} watcher runs in this window. Open and close a game, then read the PCWATCH lines in the program log.\nCtrl+C ends it.")

    sm.load_parts()                                         # 16.3: a version that is installed while a game is open must not mix with this one

    while True:
        try:
            if told or tray and tray.stop:
                break

            if not watcher.look():
                break

            if tray:
                tray.games, tray.others, tray.problems = watcher.games, watcher.others, watcher.can_solve
                tray.update(watcher.last[6:] if watcher.last[:2].isdigit() else watcher.last)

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
                code = 0 if windows else 1                  # the Deck: systemd tries again, at most five times in ten minutes
                break

        time.sleep(LOOK)

    watcher.log("starts again (new version or month)" if watcher.again and auto else "stopped")
    watcher.file("json").unlink(missing_ok=True)            # the sign of life: Status says at once that it stopped
    if tray:
        tray.close()

    let_go(mine)                                            # before the next one starts, or that one would find this one

    if watcher.again and auto and not windows:
        return AGAIN_CODE                                   # systemd starts it again; a program started from here would end with this one

    if watcher.again and auto:
        start_hidden(sm)
    elif watcher.again:
        print("The program was updated (or a new month began): start the watcher again.")

    return code
