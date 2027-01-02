"""16.0 checks: a new version folder that Windows does not let us rename at once (the user's Sync all of 2026-12-23, 18:36: "FAILED to upload Switch - 0400486024DEC000", WinError 5; also at 18:33 on the NAS).
What and why (made-up game and NAS in a temporary folder; nothing real is touched): since 15.9.35 a version is copied under a .partial name and then renamed. An antivirus or indexer reads the new files at that
moment, and Windows refuses to rename a folder with an open file in it. On the user's D: this happened to 141 of 1313 renames, each over within 0.1 s; the program asked once and gave the game up.
1     The local backup: refused twice, then allowed: the save is backed up, the save from before is in Versions, nothing is left under a .partial name.
2     The same for a backup straight to the NAS, and for the sending of the local backup (keep_shared_version).
3     It stays refused: the backup fails and says so, Current still holds the old save whole, and no .partial folder stays behind.
4     A file really held open by another reader for a moment (Windows only: elsewhere such a rename is allowed)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deck_lab import *
import threading
G = "Eve"
def ready(tag):
    d, sm, _ = device(tag, [{"Name": G, **place(tag, G)}], "Windows"); save(w / tag / G / "slot_00" / "s.dat", "one", 90000); backed_up(sm, G, "Windows"); to_nas(sm, G, "Windows"); save(w / tag / G / "slot_00" / "s.dat", "two", 3000)
    return sm
def refuse(sm, times):
    """os.replace of a folder is refused so many times, as Windows does it."""
    real, left = os.replace, [times]
    def replace(a, b, **more):
        if Path(a).is_dir() and left[0] > 0: left[0] -= 1; raise PermissionError(13, "Access is denied", str(a))
        return real(a, b, **more)
    os.replace = replace
    return lambda: setattr(os, "replace", real)
def state(tag, root):
    at = next((w / tag / root).rglob(G)); return (at / "Current" / "slot_00" / "s.dat").read_text(), sorted(p.read_text() for p in at.glob("Versions/*/slot_00/s.dat")), [p.name for p in at.rglob("*.partial")]
def t1():
    sm = ready("one"); back = refuse(sm, 2)
    try: got = backed_up(sm, G, "Windows")
    finally: back()
    return state("one", "local") == ("two", ["one"], []), (got, state("one", "local"))
check("1 the local backup goes on when the rename is refused twice", t1)
def t2():
    sm = ready("two"); back = refuse(sm, 2)
    try: to_nas(sm, G, "Windows")
    finally: back()
    a = state("two", "nas"); at = next((w / "two" / "nas").rglob(G)); back = refuse(sm, 2)
    try: sm.keep_shared_version(at)
    finally: back()
    return a == ("two", ["one"], []) and state("two", "nas") == ("two", ["one", "two"], []), (a, state("two", "nas"))
check("2 straight to the NAS, and the copy that is about to be replaced there", t2)
def t3():
    sm = ready("three"); real, sm.time.sleep = time.sleep, lambda s: None; back = refuse(sm, 99); said = None
    try: backed_up(sm, G, "Windows")
    except PermissionError as error: said = error
    finally: back(); sm.time.sleep = real
    return said is not None and state("three", "local") == ("one", [], []), (said, state("three", "local"))
check("3 it stays refused: Current is whole, nothing half stays", t3)
def t4():
    if os.name != "nt": return True, "Windows only"
    sm = ready("four"); real, held = sm.copy_folder, []
    def copy_folder(a, b, *more, **words):
        r = real(a, b, *more, **words)
        if str(b).endswith(".partial"): f = open(Path(b) / "slot_00" / "s.dat", "rb"); held.append(1); threading.Timer(0.3, f.close).start()
        return r
    sm.copy_folder = copy_folder      # 16.10: it returns when the files are there; copytree only makes the folders now
    try: backed_up(sm, G, "Windows")
    finally: sm.copy_folder = real
    return held == [1] and state("four", "local") == ("two", ["one"], []), (held, state("four", "local"))
check("4 another program reads the new version for a moment", t4)
print("\n".join(res))
