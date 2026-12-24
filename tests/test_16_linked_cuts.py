"""16.0 checks: a linked game (an emulator and a recomp, each with an entry of its own) and a power cut. What and why (made-up game and devices in temporary folders, tests/linked_lab.py):
a step writes the newest save into the other program's folder, and after that each entry is backed up and sent. When the power goes in between, the other copy is half old and half new, or the other backup
is never made; the program then called the half copy "played" and asked, or nobody ever sent the second entry. Now a note is written before the first file (State/<device>-linked-<group>.todo).
1     A power cut at many moments of a backup after a play on the Deck (step, two backups, two uploads), and of a fetch with its step on the PC. After the next start everything is as if there had been none: all
      folders and both entries on the NAS hold the new save, and no question is asked. (The marker of an upload that was cut off after its record may stay until
      the next upload or Sync all: the copy is whole, and other devices take it.)
2     The power went in the middle of a step, and before the next one the save from before was put back in the program that was played: the half copy is made whole with that save (it was called "in step"; found by
      the random days, "twins late cuts")."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from linked_lab import *
def cut_at(sm, number):
    """The power goes at change number `number` of a file; nothing is written after that."""
    left = [number]; real = {}
    def over(owner, name):
        f = real[owner, name] = getattr(owner, name)
        def g(*a, **k):
            left[0] -= 1
            if left[0] < 0: raise Off()
            return f(*a, **k)
        setattr(owner, name, g)
    [over(*x) for x in ((shutil, "copy2"), (os, "replace"), (Path, "unlink"), (Path, "write_text"), (Path, "mkdir"), (shutil, "copytree"), (shutil, "rmtree"))]
    def back(): [setattr(o, n, f) for (o, n), f in real.items()]; [t[1].close() for t in sm.TURNS.values()]; sm.TURNS.clear(); return left[0] < 0
    return back
def t1():
    out, tried = [], 0
    for kind in ("play", "fetch"):
        for number in range(*((0, 90, 4) if kind == "play" else (1, 200, 7))):
            lab = Lab(f"cut{kind}{number}"); d = lab.deck if kind == "play" else lab.pc
            if kind == "play": d.play("port", "new"); job = lambda: d.command("backup", PORT)
            else: lab.deck.play("port", "new"); lab.deck.backup(PORT); job = lambda: hush(d.sm.pull_now, d.game(PORT), d.conf(), d.plat)
            CLOCK.offset += 5; back = cut_at(d.sm, number)
            try: job()
            except Off: pass
            finally: was = back()
            for p in lab.nas.rglob(".push-in-progress.json"): os.utime(p, (clock(),) * 2)      # one that was cut off before its text has the real date, not that of the made-up clock
            if not was: shutil.rmtree(lab.base, ignore_errors=True); break
            tried += 1; CLOCK.offset += 9000; hush(d.sm.finish_half_way, d.conf(), d.plat); d.w = None; asked = dict(d.waits()); lab.quiet_time(5000, 100); ok = lab.same("new", False) and not asked
            if not ok: out.append((kind, number, asked, lab.now()))
            shutil.rmtree(lab.base, ignore_errors=True)
    return not out and tried > 25, (tried, len(out), out[:3])
check("1 a power cut at any moment", t1)
def t2():
    out = []
    for number in range(2, 40, 2):
        lab = Lab(f"half{number}"); d = lab.deck; d.play("port", "new"); back = cut_at(d.sm, number); d.sm.TURNS.clear()
        try: hush(d.sm.step_now, d.conf()["Settings"], d.plat, "test")
        except Off: pass
        finally: was = back()
        half = read(d.emu); d.play("port", "zero"); hush(d.sm.step_now, d.conf()["Settings"], d.plat, "test"); out.append((read(d.emu) == state_of("zero") == read(d.port) and not d.waits(), number, half, read(d.emu), d.waits())); shutil.rmtree(lab.base, ignore_errors=True)
        if not was: break
    return all(o[0] for o in out) and any(o[2] not in (state_of("zero"), state_of("new")) for o in out), (len(out), [o for o in out if not o[0]][:3])
check("2 half a copy, and the old save is back in the other program", t2)
finish()
