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
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel.CreateMutexW(None, False, name)

    if handle and ctypes.get_last_error() == 183:           # ERROR_ALREADY_EXISTS: Windows still gave a handle to it.
        kernel.CloseHandle(handle)                          # 15.1.3: kept open, it held the name alive, so no later try could win
        return None

    return handle or None


def lives(folder):
    """15.7.0: does a watcher of this folder hold its name right now? None = Windows could not say."""
    try:
        mine = only_one(folder)
    except Exception:
        return None

    if mine:
        let_go(mine)

    return not mine


def let_go(handle):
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
    except Exception:
        pass


class Tray:
    """15.1.2: the watcher's icon by the clock. Its own thread runs a hidden window for the icon's messages; the menu says how it
    is and stops it. The balloon of this icon also carries the notices (no PowerShell needed while it runs)."""
    ITEMS = {1: "Open Game Save Manager", 2: "Show the program log", 3: "Stop the watcher (it starts again with Windows)",
             4: "Stop, and do not start it with Windows"}

    def __init__(self, sm, device, icon_file=None):
        self.sm, self.device, self.icon_file = sm, device, icon_file
        self.stop, self.hwnd, self.tip, self.ready, self.added = False, None, "Game Save Manager watcher", None, False
        self.games = {}                                     # 15.4.0: name -> game, for the names of games called by their ID

    # ---- what a menu line does (tested without Windows)
    def choose(self, number):
        sm = self.sm

        if number == 1:
            subprocess.Popen([python_exe(), str(sm.SCRIPT_DIR / "savemanager.py")], cwd=str(sm.SCRIPT_DIR),
                             creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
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

    def menu_lines(self, last):
        """The watcher's state, the last save changes (15.4.0: which game, when, on which device), then what can be chosen."""
        return [(0, f"Watcher running - {last}"[:120])] + [(0, line) for line in self.recent()] + list(self.ITEMS.items())

    def recent(self, count=3):
        """Reads one small file on this PC (load_recent), so the menu opens at once even when the NAS is off."""
        try:
            lines = []

            for when, name, device in self.sm.load_recent(self.device)[:count]:
                shown = self.sm.shown_name(self.games.get(name) or {"Name": name})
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

            if number == 2 or number == 0 and (place == 0 or lines[place + 1][0] != 0):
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

    def __init__(self, sm, platform="Windows", running=running_programs, clock=time.time, command=None, notice=show_notice, auto=False):
        self.sm, self.platform, self.running, self.clock = sm, platform, running, clock
        self.command, self.notice = command or self.run_command, notice
        self.open, self.closed = {}, {}                     # program -> {"since", "ours", "saved"}; program -> that + "at"
        self.told, self.stamp, self.next_minute, self.next_fetch = {}, None, 0, 0
        self.last, self.auto, self.again, self.changing = "nothing yet", auto, False, None
        self.month, self.waiting = f"{datetime.now():%m}", set()
        self.history, self.refused, self.hung, self.sent = [], {}, False, {}                 # 15.7.0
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
        self.games, self.programs, self.friends, self.paths, self.covers, self.linked = {}, {}, {}, {}, {}, {}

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
                    self.linked.setdefault(program, []).extend(c["path"] for c in group["copies"])     # 15.1.1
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

    def newest(self, name, paths=None):
        newest = 0

        for path in self.paths.get(name, ()) if paths is None else paths:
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
        self.last = f"{datetime.now():%d-%m %H:%M} {text}"
        self.history = (self.history + [self.last])[-5:]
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
            self.hung = False

            if self.command("backup", name) in (0, None):
                waits = name in self.sm.waiting_conflicts(self.device)
                self.log(f"{program}: {name} {'waits for your choice (NEEDS YOU)' if waits else ('in step, ' if step else '') + 'backed up'}")
            elif self.hung:
                self.problem("backup " + name, f"{name}: the backup was stopped after 30 minutes. Does the NAS answer?")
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
        step = program in self.friends and self.newest(None, self.linked.get(program, ())) > session["since"]   # 15.1.1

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

        if self.auto and not watch_on(self.settings):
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
            sm.write_json_atomic(self.file("json"), {"pid": os.getpid(), "version": sm.__version__, "last": self.last, "history": self.history,
                                                     "beat": datetime.now().isoformat(timespec="seconds"), "open": sorted(self.open)})
        except OSError:
            pass

        return True

    def file(self, ending):
        return self.sm.SCRIPT_DIR / "State" / f"{self.sm.safe_name(self.device)}-pcwatch.{ending}"

    def waiting_here(self, primary):
        """{game: fingerprint} of the backups that are only on this PC and newer than the NAS copy. A save that waits for your choice is not one."""
        sm, found = self.sm, {}
        _, fallback = sm.get_roots(self.settings, self.platform)

        if not fallback or not sm.reachable(fallback):
            return found

        synced, asks = sm.read_state(self.device), sm.load_conflicts(self.device)

        for folder in sm.game_folders(fallback):
            mine = sm.read_meta(folder) if (folder / "Current").is_dir() else {}
            name = mine.get("game") or folder.name

            if mine.get("digest") and mine["digest"] != synced.get(name) and name not in asks and sm.local_backup_waiting(
                    folder, sm.game_dir(primary, folder.name)):
                found[name] = mine["digest"]

        return found

    def send_waiting(self, primary):
        """15.7.0: backups made while the NAS was away, or too big for the upload after a game, are sent by Sync. Each one is tried once."""
        waits = {n: d for n, d in self.waiting_here(primary).items() if self.sent.get(n) != d}

        if not waits:
            return

        self.sent.update(waits)
        self.log(f"{len(waits)} backup(s) are only on this PC, sending: {', '.join(sorted(waits)[:5])}")
        self.hung = False
        code, left = self.command("sync"), [n for n in self.waiting_here(primary) if n in waits]

        if left or code not in (0, None):
            self.problem("sync", f"Still only on this PC: {', '.join(left[:3]) or 'see the log'}. Open Game Save Manager: Status, or Sync all.")
        else:
            self.log(f"{len(waits)} waiting backup(s) sent to the NAS")

    def fetch(self):
        """Nothing is open: newer saves of the other device. Only the safe ones; two changed saves go to NEEDS YOU."""
        sm = self.sm
        primary, _ = sm.get_roots(self.settings, self.platform)

        if sm.holiday_mode(self.settings, self.platform) or not primary or not sm.reachable(primary):
            return

        self.send_waiting(primary)

        if not sm.load_recent(self.device):                 # 15.4.0: the first time: what the NAS knows (later saves are noted as they come)
            sm.recent_saves(self.config, self.platform)

        fetched = 0
        seen = set().union(*self.programs.values()) if self.programs else set()

        for name, game in self.games.items():
            if name not in seen:
                continue                                    # no program name known: it may be open right now

            try:
                meta = sm.read_meta(sm.game_dir(primary, name))

                if not meta.get("digest") or meta.get("last_device") in (None, self.device) or meta["digest"] == sm.get_base(self.device, name):
                    continue

                if self.refused.get(name) == meta["digest"]:
                    continue                                # 15.7.0: this same copy was refused before; a new one is tried again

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
                elif text.startswith("Could not fetch"):
                    self.refused[name] = meta["digest"]
                    self.problem("fetch " + name, f"{name}: the newer save on the NAS could not be fetched. More tools > Repair shows why.")
                elif text.startswith("Both devices"):
                    sm.note_conflict(self.device, name, "changed on both devices")
            except Exception as error:
                self.log(f"problem: {name} could not be checked ({error})", True)

        if fetched:
            self.reload()

        self.needs_you()


# ---------------------------------------------------------------- command
def watch_on(settings):
    """15.2.2: the setting PcWatch. A shortcut made by 15.1.x has no --auto and its device never wrote the setting: while that
    shortcut is there and the setting is missing, it counts as on (at the start AND in the check every minute)."""
    return bool(settings.get("PcWatch", startup_link().is_file()))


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

    if lives(sm.SCRIPT_DIR) is False and not sm.pid_alive(data.get("pid")):      # 15.7.0: after a power cut the sign stays behind
        return False, f"not running (it stopped without a word after {data['beat'].replace('T', ' ')})"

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
        try:                                                # 15.7.0
            did = json.loads((sm.SCRIPT_DIR / "State" / f"{sm.safe_name(device)}-pcwatch.json").read_text(encoding="utf-8")).get("history") or []
        except (OSError, ValueError, AttributeError):
            did = []

        print("  PC watcher: " + status(sm, device)[1] + "".join(f"\n    {line}" for line in did) + f"\n  Starts with Windows: {'yes' if startup_link().is_file() else 'no'}"
              + ("\n  Icon by the clock: click it to stop the watcher" if config.get("Settings", {}).get("PcWatchTray", True) else ""))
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

    # 15.2.1: started without a window (pythonw: Windows' start or a restart) counts as --auto; a shortcut made by 15.1.x has no
    # --auto and its device no PcWatch setting: while that shortcut is there and the setting was never written, it counts as on.
    auto = getattr(args, "auto", False) or Path(sys.executable).name.lower() == "pythonw.exe"

    if auto and not watch_on(config.get("Settings", {})):
        sm.plog.info("PCWATCH  not started: switched off in the settings")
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

    watcher = Watcher(sm, platform, auto=auto)
    watcher.file("stop").unlink(missing_ok=True)            # left by a --remove when none was running
    watcher.next_fetch = time.time() + 2 * MINUTE            # let Windows and the network come up first
    watcher.waiting = set(sm.waiting_conflicts(device)) | set(sm.step_waiting(device))
    watcher.log(f"started, {len(watcher.programs)} programs known")
    faults = 0
    tray = None

    if config.get("Settings", {}).get("PcWatchTray", True):     # 15.1.2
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
        print("The PC watcher runs in this window. Open and close a game, then read the PCWATCH lines in the program log.\nCtrl+C ends it.")

    while True:
        try:
            if tray and tray.stop:
                break

            if not watcher.look():
                break

            if tray:
                tray.games = watcher.games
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
                break

        time.sleep(LOOK)

    watcher.log("starts again (new version or month)" if watcher.again and auto else "stopped")
    watcher.file("json").unlink(missing_ok=True)            # the sign of life: Status says at once that it stopped
    if tray:
        tray.close()

    let_go(mine)                                            # before the next one starts, or that one would find this one

    if watcher.again and auto:
        start_hidden(sm)
    elif watcher.again:
        print("The program was updated (or a new month began): start the watcher again.")

    return 0
