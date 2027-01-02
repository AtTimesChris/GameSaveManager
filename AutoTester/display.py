"""
Which display the on-screen tester uses, and its windows kept inside it.

The tester takes the display nobody is watching something on: not the one with a player or a video (Plex, YouTube, VLC...) or with a window that fills it.
When more than one is free it takes the second display, so the main one stays yours. `--screen main`, `--screen second` or `--screen 2` decides it by hand.
A narrow display (upright, 1080 wide) shows everything smaller instead of folding it: the steps keep the window sizes they were written for (ROOM), and a picture
always has the whole window in it.
"""
import ctypes
import os
import re
from ctypes import wintypes

ROOM = (1560, 1000)   # what the steps' windows need, in the program's own pixels
VIDEO = re.compile(r"\b(plex|youtube|netflix|vlc|mpc-hc|mpc-be|mpv|kodi|twitch|prime video|disney\+?|iplayer|potplayer|jellyfin)\b", re.I)
NOBODY = {"nvidia overlay.exe", "explorer.exe", "textinputhost.exe", "applicationframehost.exe", "systemsettings.exe"}   # windows that fill a display without being watched


def displays():
    """[{"at": (x, y), "size": (w, h), "main": bool, "dpi": 1.0}] in the screen's own pixels, the main one first."""
    import win_input
    win_input.dpi_aware(); out = []
    kind = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)

    def each(monitor, _dc, r, _):
        x, y = wintypes.UINT(96), wintypes.UINT(96)
        try:
            ctypes.windll.shcore.GetDpiForMonitor(wintypes.HMONITOR(monitor), 0, ctypes.byref(x), ctypes.byref(y))
        except OSError:
            pass
        r = r.contents; out.append({"at": (r.left, r.top), "size": (r.right - r.left, r.bottom - r.top), "main": (r.left, r.top) == (0, 0), "dpi": x.value / 96}); return True
    ctypes.windll.user32.EnumDisplayMonitors(None, None, kind(each), 0)
    return sorted(out, key=lambda d: (not d["main"], d["at"]))


def _program(pid):
    k = ctypes.windll.kernel32; k.OpenProcess.restype = wintypes.HANDLE; h = k.OpenProcess(0x1000, False, pid)
    if not h:
        return ""
    name = ctypes.create_unicode_buffer(500); n = wintypes.DWORD(500); k.QueryFullProcessImageNameW(wintypes.HANDLE(h), 0, name, ctypes.byref(n)); k.CloseHandle(wintypes.HANDLE(h))
    return os.path.basename(name.value).casefold()


def open_windows():
    """[(title, program, (left, top, right, bottom))] of the windows that can be seen (not minimised, not hidden by Windows)."""
    import win_input
    user32, out = ctypes.windll.user32, []
    for hwnd, title in win_input.windows():
        hidden = wintypes.DWORD(); ctypes.windll.dwmapi.DwmGetWindowAttribute(wintypes.HWND(hwnd), 14, ctypes.byref(hidden), 4)
        if hidden.value or user32.IsIconic(hwnd):
            continue
        pid = wintypes.DWORD(); user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid)); out.append((title, _program(pid.value), win_input.window_rect(hwnd)))
    return out


def busy(display, windows):
    """2: a player or a video is on it, 1: a window fills it to the last pixel, 0: free."""
    (x, y), (w, h), worst = display["at"], display["size"], 0
    for title, program, (l, t, r, b) in windows:
        if program in NOBODY:
            continue
        on = max(0, min(r, x + w) - max(l, x)) * max(0, min(b, y + h) - max(t, y))
        if on * 2 <= max(1, (r - l) * (b - t)):   # most of the window is on another display
            continue
        if VIDEO.search(title) or VIDEO.search(program):
            worst = 2
        elif l <= x and t <= y and r >= x + w and b >= y + h:
            worst = max(worst, 1)
    return worst


def choose(want="", all_displays=None, windows=None):
    """-> the display to test on, with "number" (from 1, the main one is 1), "why" and "scale"."""
    all_displays = displays() if all_displays is None else all_displays; windows = open_windows() if windows is None else windows
    n = {"main": 1, "second": 2}.get(want, int(want) if str(want).isdigit() else 0)
    if n:
        if n > len(all_displays):
            raise SystemExit(f"There is no display {n}: this PC has {len(all_displays)}.")
        why = "you chose it"
    else:
        use = [busy(d, windows) for d in all_displays]; free = min(use)
        n = 1 + max(i for i, u in enumerate(use) if u == free)   # the last of the free ones: not the main one when there is a choice
        why = "the only display" if len(use) == 1 else "a video or player is on the other one" if max(use) == 2 and free < 2 else "a window fills the other one" if max(use) > free else "not the main one"
    d = all_displays[n - 1]; w, h = d["size"][0] / d["dpi"], d["size"][1] / d["dpi"]
    scale = round(max(0.5, min(1.0, (w - 16) / ROOM[0], (h - 90) / ROOM[1])), 3)
    grown = (d["at"][0], d["at"][1], d["at"][0] + d["size"][0] / scale, d["at"][1] + d["size"][1] / scale)   # so large Qt then thinks it is
    if any(o is not d and grown[0] < o["at"][0] + o["size"][0] and o["at"][0] < grown[2] and grown[1] < o["at"][1] + o["size"][1] and o["at"][1] < grown[3] for o in all_displays):
        scale = 1.0   # it would lie over the next display, and windows would land there: then not smaller
    return {**d, "number": n, "why": why, "scale": scale, "all": len(all_displays)}


def for_steps(display):
    """What a step's own process must know (its environment)."""
    return {"AUTOTEST_SCREEN": f"{display['at'][0]},{display['at'][1]}", 
            **({"QT_SCALE_FACTOR": repr(display["scale"]), "QT_SCREEN_SCALE_FACTORS": ";".join("1" if i == display["number"] else repr(1 / display["scale"]) for i in range(1, display["all"] + 1))}
               if display["scale"] < 1 else {})}   # everything smaller and the others as much larger again: a factor under 1 for one display alone does nothing in Qt


# ---------------------------------------------------------------- in a step (Qt)
def screen():
    """The QScreen the test uses."""
    from PySide6.QtGui import QGuiApplication
    at = tuple(int(n) for n in os.environ.get("AUTOTEST_SCREEN", "0,0").split(","))
    return next((s for s in QGuiApplication.screens() if (s.geometry().x(), s.geometry().y()) == at), QGuiApplication.primaryScreen())


def real(widget, pos):
    """A place in a widget -> the display's own pixels. Qt counts them from the display's corner, not from the corner of the main one."""
    s = widget.screen(); g = widget.mapToGlobal(pos); o, d = s.geometry().topLeft(), s.devicePixelRatio()
    return o.x() + (g.x() - o.x()) * d, o.y() + (g.y() - o.y()) * d


def put(w):
    """A window wholly on the test's display: moved when it sticks out, made smaller only when the display has no room for it."""
    room = screen().availableGeometry(); f, g = w.frameGeometry(), w.geometry(); edge_w, edge_h = max(f.width() - g.width(), 0), max(f.height() - g.height(), 0) or 31
    if g.width() + edge_w > room.width() or g.height() + edge_h > room.height():
        w.resize(min(g.width(), room.width() - edge_w), min(g.height(), room.height() - edge_h)); g = w.geometry()
    wide, high = g.width() + edge_w, g.height() + edge_h; x, y = f.x(), f.y()
    if not room.contains(f):
        if not room.intersects(f) or w.screen() is not screen():   # from another display: in the middle
            x, y = room.x() + (room.width() - wide) // 2, room.y() + (room.height() - high) // 3
        x, y = max(room.x(), min(x, room.x() + room.width() - wide)), max(room.y(), min(y, room.y() + room.height() - high))
        if (x, y) != (f.x(), f.y()):
            w.move(x, y)


def keeper():
    """An event filter for the program: every window it opens comes on the test's display, before it is seen."""
    from PySide6.QtCore import QEvent, QObject, Qt, QTimer

    class Keep(QObject):
        def eventFilter(self, obj, ev):
            if ev.type() in (QEvent.Polish, QEvent.Show, QEvent.Resize) and obj.isWidgetType() and obj.isWindow() and obj.windowType() in (Qt.Window, Qt.Dialog, Qt.Sheet) \
                    and not obj.windowState() & (Qt.WindowMaximized | Qt.WindowFullScreen | Qt.WindowMinimized):
                if ev.type() == QEvent.Polish:
                    put(obj)
                else:
                    QTimer.singleShot(0, obj, lambda: obj.isVisible() and put(obj))
            return False
    return Keep()
