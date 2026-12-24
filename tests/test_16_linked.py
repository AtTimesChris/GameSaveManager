"""16.0 checks: every entry of a linked game goes together. What and why (made-up game and devices in temporary folders, tests/linked_lab.py; nothing real is touched):
A Switch game that is played in an emulator and in a recomp has two entries, each with a backup of its own on the NAS. Keep in step brought the newest save into both folders of a device, but only the entry
that was played or fetched went to the NAS. On 2026-12-23 the Deck's save of Ocarina reached the PC in both programs, and the emulator's entry on the NAS stayed the one of the night before. The user's rule:
after a play both backups go; before one is opened both copies on that device are brought up to date. After each of these: every folder and both entries on the NAS hold the new save, their records fit,
nothing waits, no note is left, and the save from before is kept.
1     The whole chain, in all four directions: played in the recomp / in the emulator, on the Deck / on the PC. The watcher of each device does it all; a minute after the game
      was closed both entries are on the NAS already.
2     The same with only the recomp on the Deck (the real Ocarina: its emulator does not run there).
3     The PC is off: both entries are on the NAS before it comes back; then one look brings everything.
4     Afterwards ten quiet looks on both devices: no upload, no new version, no save file written. Nothing goes round.
5     The emulator on the Deck is Ryujinx, which the linked game in Games.json does not name: while it is open its save is not touched, and after it was closed the recomp has its save.
6     Both programs of a device were played apart: nothing of the game is sent or fetched there; one question; the choice goes everywhere, and what was not chosen is kept.
7     While that question waits, the other device plays on and sends: its save does not come in unasked, and the choice is still asked.
8     The two programs are not linked on the Deck and hold two different saves; both go to the NAS. The PC gets both, asks, and does not copy one over the other (it did, and the Deck then lost one of them
      without a question).
9     The same device goes on playing one of them after your choice on the PC: no question again.
10    (in test_16_linked_cuts.py: a power cut at any moment)
11    The step could not be made because a program was open (a plain backup): it is made afterwards, with the backups of both entries.
12    One Sync all is enough: it sends the other entry too, also when that one was looked at before.
13    launchwatch (Steam's Exit game) and launch send both entries after the emulator was played."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from linked_lab import *
WAYS = (("Deck", "port", "alphagame"), ("Deck", "emu", "ryujinx"), ("PC", "port", "alphagame"), ("PC", "emu", "lichii"))
def go(lab, dev, where, program, text="new", **k): d = getattr(lab, "pc" if dev == "PC" else "deck"); d.session(program, where, text, **k); return d
def t1(deck_emu=True, ways=WAYS, tag="one"):
    out = []
    for n, (dev, where, program) in enumerate(ways):
        lab = Lab(f"{tag}{n}", deck_emu); start = lab.same("zero"); lab.quiet_time(60); go(lab, dev, where, program); at_once = [lab.there(GAME), lab.there(PORT)] == ["new", "new"] or not deck_emu and dev == "Deck"; lab.quiet_time(900); out.append((start, at_once, lab.same("new"), lab.kept("zero"), dev, where, lab.now()))
    return all(all(o[:4]) for o in out), [o for o in out if not all(o[:4])]
check("1 the whole chain in all four directions", t1)
check("2 with only the recomp on the Deck", lambda: t1(False, [x for x in WAYS if x[:2] != ("Deck", "emu")], "two"))
def t3():
    out = []
    for n, (dev, where, program) in enumerate(WAYS[:2]):
        lab = Lab(f"three{n}"); lab.deck.looks(60); go(lab, dev, where, program); lab.deck.looks(120); nas = [lab.there(GAME), lab.there(PORT)]; lab.pc.looks(120); out.append((nas == ["new", "new"], lab.pc.both() == ["new", "new"], lab.now())); lab.quiet_time(600); out.append((lab.same("new"), lab.now()))
    return all(x is True for o in out for x in o[:-1]), out
check("3 the PC is off meanwhile", t3)
def t4():
    lab = Lab("four"); go(lab, *WAYS[1]); lab.quiet_time(900); was = lab.same("new"); files = lambda: {str(p): (p.stat().st_mtime_ns, p.stat().st_size) for p in lab.base.rglob("*") if p.is_file() and "prog" not in p.relative_to(lab.base).parts[0]}
    lab.pc.looks(1830, 30); lab.deck.looks(1830, 30)        # the look that tells the others the newest events (State/<device>-events.jsonl): once, in problems.json
    before = files(); did = len(lab.pc.did), len(lab.deck.did); [(lab.pc.looks(1830, 30), lab.deck.looks(1830, 30)) for _ in range(5)]; return was and files() == before and did == (len(lab.pc.did), len(lab.deck.did)), (lab.now(), lab.pc.did[did[0]:], lab.deck.did[did[1]:], {p[-60:] for p, _ in {*files().items()} ^ {*before.items()}})
check("4 nothing goes round", t4)
def t5():
    lab = Lab("five"); d = lab.deck; d.names.add("ryujinx"); d.play("port", "new"); d.backup(PORT); during = d.both(); d.names.clear(); d.looks(600); after = d.both(); lab.quiet_time(900); return during == ["zero", "new"] and after == ["new", "new"] and lab.same("new"), (during, after, lab.now())
check("5 an emulator that Games.json does not name", t5)
def choose(d, copy): return hush(d.instep.choose, d.sm, d.conf()["Settings"], d.plat, "Alpha", copy)
def apart(tag, dev="deck", look=600):
    """Both programs of a device were played while the game was not brought in step in between."""
    lab = Lab(tag); lab.quiet_time(60); d = getattr(lab, dev); d.names |= {"alphagame", "ryujinx", "lichii"}; d.looks(20); d.play("port", "R"); d.play("emu", "E"); d.looks(20); d.names.clear(); d.looks(look); return lab, d
def t6():
    out = []
    for dev in ("deck", "pc"):
        lab, d = apart("six" + dev, dev); d.syncall(); lab.quiet_time(600); one = lab.now(); ok = one["nas"] == ["zero", "zero"] and d.both() == ["E", "R"] and list(d.waits()) == ["Alpha"]
        said = choose(d, "Recomp"); lab.quiet_time(900); out.append((ok, lab.same("R"), lab.kept("E"), said, one, lab.now()))
    return all(all(o[:3]) for o in out), out
check("6 both programs were played apart: one question first", t6)
def t7():
    lab, d = apart("seven"); go(lab, "PC", "emu", "lichii", "P"); lab.quiet_time(1200); mid = lab.now(); d.syncall(); ok = mid["Deck"] == ["E", "R"] == d.both() and "Alpha" in d.waits() and mid["PC"] == ["P", "P"] == mid["nas"]
    choose(d, "Emulator"); d.looks(900); asks = d.waits(); mine = d.both(); game = next((d.game(n) for n in asks if n in (GAME, PORT)), None); r = hush(d.sm.settle_one, game, d.conf(), d.plat, lambda *a: "mine") if game else None; left = d.waits(); lab.quiet_time(2400)
    return ok and mine == ["E", "E"] and set(asks) <= {GAME, PORT} and asks and not left and lab.same("E") and lab.kept("P") and lab.kept("R"), (mid, asks, r, left, lab.now())
check("7 the other device plays on while the question waits; then one choice for both entries", t7)
def rivals(tag):
    lab = Lab(tag, link=False); lab.quiet_time(60); d = lab.deck; d.session("alphagame", "port", "R"); d.session("ryujinx", "emu", "E"); return lab, d
def t8():
    lab, d = rivals("eight"); lab.pc.looks(1200); mid = lab.now(); lab.quiet_time(1200); asks = lab.pc.waits(); end = lab.now(); return list(asks) == ["Alpha"] and end["Deck"] == ["E", "R"] == end["nas"] == end["PC"], (mid, end)
check("8 two saves of a device where the game is not linked: asked, not copied", t8)
def t9():
    lab, d = rivals("nine"); lab.quiet_time(1200); choose(lab.pc, "Recomp"); lab.quiet_time(1800); one = lab.now(); d.session("alphagame", "port", "R2"); lab.quiet_time(1200); two = lab.now()
    return one["Deck"] == ["R", "R"] == one["nas"] and two["Deck"] == ["R2", "R2"] and lab.same("R2") and lab.kept("E"), (one, two)
check("9 after your choice there the same device plays on: no question again", t9)
def t11():
    lab = Lab("eleven"); d = lab.pc; d.names.add("alphalauncher"); d.play("emu", "new"); d.backup(GAME); during = d.both(); d.names.clear(); d.looks(600); return during == ["new", "zero"] and d.both() == ["new", "new"] and [lab.there(GAME), lab.there(PORT)] == ["new", "new"] and not d.notes(), (during, lab.now())
check("11 a step that had to wait", t11)
def t12():
    out = []
    for where, name in (("port", PORT), ("emu", GAME)):
        lab = Lab("twelve" + where); d = lab.deck; d.play(where, "new"); hush(d.sm.post_game_backup, d.game(name), d.conf()["Settings"], d.plat, d.name); lab.pc.syncall(); out.append((lab.pc.both(), [lab.there(GAME), lab.there(PORT)], lab.pc.notes()))
    return all(o == (["new"] * 2, ["new"] * 2, []) for o in out), out
check("12 one Sync all", t12)
def t13():
    lab = Lab("thirteen"); d = lab.deck; d.play("emu", "new"); info = {"game": GAME, "device": "Deck", "pid": 1, "started": FD.now().isoformat(), "ended": FD.now().isoformat()}; hush(d.sm.cmd_launchwatch, ns(info=info, handed=False), d.conf(), d.plat); one = d.both(), [lab.there(GAME), lab.there(PORT)]
    d.play("emu", "more"); c = d.conf(); (d.dir / "Logs").mkdir(exist_ok=True); d.sm.close_progress = d.sm.open_progress = d.sm.show_status = lambda *a, **k: None; hush(d.sm.after_launch, d.game(GAME, c), c["Games"], c["Settings"], d.plat, "Deck", False, FD.now(), FD.now(), d.dir / "Logs" / "x.log"); two = d.both(), [lab.there(GAME), lab.there(PORT)]
    return one == (["new"] * 2,) * 2 and two == (["more"] * 2,) * 2, (one, two)
check("13 after a launch, also one that Steam ended", t13)
finish()
