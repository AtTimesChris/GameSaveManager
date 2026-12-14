"""
Real mouse, keyboard and screen pictures on Windows, with nothing to install (ctypes only). Used by onscreen_tester.py.

Safety: before every action the Esc key is checked; holding Esc stops the test at once (Abort). Nothing here clicks
anywhere it was not told to; the test steps give the places.
"""
import ctypes
import time
from ctypes import wintypes

user32, gdi32, kernel32 = ctypes.windll.user32, ctypes.windll.gdi32, ctypes.windll.kernel32
INPUT_MOUSE, INPUT_KEYBOARD = 0, 1
KEYEVENTF_KEYUP, KEYEVENTF_UNICODE = 0x0002, 0x0004
MOUSE_DOWN = {"left": 0x0002, "right": 0x0008}
MOUSE_UP = {"left": 0x0004, "right": 0x0010}
VK = {"ctrl": 0x11, "shift": 0x10, "alt": 0x12, "win": 0x5B, "enter": 0x0D, "return": 0x0D, "tab": 0x09, "esc": 0x1B,
      "escape": 0x1B, "space": 0x20, "backspace": 0x08, "delete": 0x2E, "up": 0x26, "down": 0x28, "left": 0x25,
      "right": 0x27, "home": 0x24, "end": 0x23, "pageup": 0x21, "pagedown": 0x22, **{f"f{n}": 0x6F + n for n in range(1, 13)}}


class Abort(Exception):
    """The user held Esc: the on-screen test stops."""


class _MI(ctypes.Structure):
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]


class _KI(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
                ("dwExtraInfo", ctypes.c_size_t)]


class _U(ctypes.Union):
    _fields_ = [("mi", _MI), ("ki", _KI), ("pad", ctypes.c_byte * 32)]


class _INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("u", _U)]


def check_abort():
    if user32.GetAsyncKeyState(VK["esc"]) & 0x8000:
        raise Abort("Esc pressed: on-screen test stopped")


def _send(*inputs):
    arr = (_INPUT * len(inputs))(*inputs)
    user32.SendInput(len(inputs), arr, ctypes.sizeof(_INPUT))


def _mouse(flags):
    i = _INPUT(); i.type = INPUT_MOUSE; i.u.mi = _MI(0, 0, 0, flags, 0, 0); return i


def _key(vk=0, scan=0, flags=0):
    i = _INPUT(); i.type = INPUT_KEYBOARD; i.u.ki = _KI(vk, scan, flags, 0, 0); return i


def click(x, y, button="left", double=False, pause=0.08):
    """A real click at screen pixels (x, y)."""
    check_abort()
    user32.SetCursorPos(int(x), int(y)); time.sleep(pause)
    for _ in range(2 if double else 1):
        _send(_mouse(MOUSE_DOWN[button])); time.sleep(0.03); _send(_mouse(MOUSE_UP[button])); time.sleep(0.05)


def type_text(text, pause=0.02):
    """Real typing, any characters (sent as Unicode)."""
    for ch in text:
        check_abort()
        if ch == "\n":
            press("enter"); continue
        code = ord(ch)
        _send(_key(scan=code, flags=KEYEVENTF_UNICODE), _key(scan=code, flags=KEYEVENTF_UNICODE | KEYEVENTF_KEYUP))
        time.sleep(pause)


def press(combo, pause=0.06):
    """A real key or key combination: "tab", "shift+tab", "ctrl+z", "ctrl+shift+enter", "a"."""
    check_abort()
    names = [p.strip().lower() for p in combo.split("+")]
    vks = [VK[n] if n in VK else ord(n.upper()) for n in names]
    _send(*[_key(vk=v) for v in vks]); time.sleep(0.03)
    _send(*[_key(vk=v, flags=KEYEVENTF_KEYUP) for v in reversed(vks)]); time.sleep(pause)


def windows(title_part=""):
    """[(hwnd, title)] of visible top-level windows whose title holds title_part."""
    out = []
    proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def each(hwnd, _):
        if user32.IsWindowVisible(hwnd):
            n = user32.GetWindowTextLengthW(hwnd)
            buf = ctypes.create_unicode_buffer(n + 1); user32.GetWindowTextW(hwnd, buf, n + 1)
            if title_part.casefold() in buf.value.casefold() and buf.value:
                out.append((hwnd, buf.value))
        return True
    user32.EnumWindows(proc(each), 0)
    return out


def bring_to_front(hwnd):
    user32.ShowWindow(hwnd, 9)   # SW_RESTORE
    user32.SetForegroundWindow(hwnd); time.sleep(0.3)


def window_rect(hwnd):
    r = wintypes.RECT(); user32.GetWindowRect(hwnd, ctypes.byref(r))
    return r.left, r.top, r.right, r.bottom


def screenshot(rect, path):
    """The screen inside rect (left, top, right, bottom) saved as a .bmp (or .png when Pillow is there). -> the path."""
    left, top, right, bottom = rect
    w, h = max(1, right - left), max(1, bottom - top)
    try:
        from PIL import ImageGrab
        path = str(path).rsplit(".", 1)[0] + ".png"
        ImageGrab.grab(bbox=(left, top, right, bottom), all_screens=True).save(path)
        return path
    except Exception:
        pass
    path = str(path).rsplit(".", 1)[0] + ".bmp"
    screen = user32.GetDC(0); mem = gdi32.CreateCompatibleDC(screen); bmp = gdi32.CreateCompatibleBitmap(screen, w, h)
    gdi32.SelectObject(mem, bmp); gdi32.BitBlt(mem, 0, 0, w, h, screen, left, top, 0x00CC0020)

    class BIH(ctypes.Structure):
        _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD),
                    ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD), ("biSizeImage", wintypes.DWORD),
                    ("biXPelsPerMeter", wintypes.LONG), ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
                    ("biClrImportant", wintypes.DWORD)]
    bih = BIH(ctypes.sizeof(BIH), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
    data = ctypes.create_string_buffer(w * h * 4)
    gdi32.GetDIBits(mem, bmp, 0, h, data, ctypes.byref(bih), 0)
    gdi32.DeleteObject(bmp); gdi32.DeleteDC(mem); user32.ReleaseDC(0, screen)
    import struct
    bih_bytes = bytes(bih); size = 14 + len(bih_bytes) + len(data.raw)
    with open(path, "wb") as f:
        f.write(b"BM" + struct.pack("<IHHI", size, 0, 0, 14 + len(bih_bytes)) + bih_bytes + data.raw)
    return path


def dpi_aware():
    """Pixels as the screen has them (a Qt app is already like this; a console program needs it once)."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            user32.SetProcessDPIAware()
        except Exception:
            pass
