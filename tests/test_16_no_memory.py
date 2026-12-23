"""16.0 checks: a device without its notes asks (a new disk, State gone, or a game never in step from here), also when the save on the NAS has its own name.
What and why (made-up game, device "PC" and NAS in a temporary folder; nothing real is touched): the notes in State say which save was last in step. Without them only the dates were left, and that was
allowed when the save on the NAS came from "another device" only. A reinstalled PC has the name it had, so a game that was started anew before the first fetch went over its own 40 hours.
Each check starts with 40 hours on the NAS, written by PC; then State and the local backup are gone and a new, smaller, NEWER save is there. No reader knows the game.
1     A backup straight to the NAS, and the one after a game: the 40 hours stay, and the game waits in NEEDS YOU.
2     Sync and Sync all --yes: the same, also a second time.
3     The launch asks; no answer = nothing is sent after the game; "keep this device's save" = sent, and the 40 hours are in Versions; "use the cloud save" = the 40 hours are here.
4     Both answers in NEEDS YOU do what they say.
5     A save that was put back while the NAS was away and chosen for all devices ("keep mine", still without a note of the NAS) is sent.
6     ConflictPolicy AutoNewest and AlwaysLocal go on deciding by themselves.
7     No question when nothing is lost: the same save on both sides; the first backup of a game; ordinary days of a device that has its notes.
8     The same for a save of another device: after a launch without an answer it is not replaced either."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deck_lab import *
G = "Tale"; BIG, NEW = "40 hours", "a new game"
def rig(tag, author="PC", **settings):
    d, sm, _ = device(tag, [{"Name": G, **place(tag, G)}], "Windows", **settings); f = w / tag / G / "s.dat"; save(f, BIG, 90000); to_nas(sm, G, "Windows"); there = next((w / tag / "nas").rglob(G))
    old = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - 80000)); (there / "meta.json").write_text(json.dumps(dict(json.loads((there / "meta.json").read_text()), last_device=author, last_backup=old)))
    sm.wipe = lambda: (shutil.rmtree(d / "State"), shutil.rmtree(w / tag / "local"), (w / tag / "local").mkdir()); sm.wipe(); save(f, NEW, 60)
    def both(): return (there / "Current" / "s.dat").read_text(), f.read_text(), sorted({p.read_text() for p in there.glob("Versions/*/s.dat")})
    def waits(): return sm.waiting_conflicts("PC").get(G, {}).get("why", "")
    def config(): return sm.expand_games(sm.load_config(), "Windows")
    def after(): c = config(); return hush(sm.post_game_backup, c["Games"][0], c["Settings"], "Windows", "PC")[0]
    sm.say = []
    def syncall(): return hush(sm.cmd_syncall, argparse.Namespace(yes=True, only="", skip="", preview=False), config(), "Windows")
    def sync(): return hush(sm.cmd_sync, argparse.Namespace(), config(), "Windows")
    def before(answer):
        c = config(); sm.LAUNCH_GATE.update(busy=False, abandoned=False); sm.prompt_choice = lambda *a: sm.say.append(a) or answer
        return hush(sm.pre_launch_check, c["Games"][0], c["Settings"], "Windows", "PC")[0]
    def settle(pick): c = config(); return hush(sm.settle_one, c["Games"][0], c, "Windows", lambda *a: sm.say.append(a) or pick)[0]
    return argparse.Namespace(sm=sm, f=f, both=both, waits=waits, after=after, syncall=syncall, sync=sync, before=before, settle=settle, there=there, config=config)
stays = lambda x: x.both()[:2] == (BIG, NEW)
def t1():
    x = rig("one"); a = to_nas(x.sm, G, "Windows"); one = (a, stays(x), x.waits()); y = rig("oneb"); b = y.after()
    return one[0] == "conflict" and one[1] and bool(one[2]) and stays(y) and bool(y.waits()), (one, b, y.both(), y.waits())
check("1 a backup does not go over its own older save unasked", t1)
def t2():
    x = rig("two"); x.after(); x.sync(); a = stays(x), x.waits(); x.syncall(); b = stays(x), x.waits(); x.syncall(); y = rig("twob"); y.syncall(); y.syncall()
    return a[0] and bool(a[1]) and b[0] and bool(b[1]) and stays(x) and bool(x.waits()) and stays(y) and bool(y.waits()), (a, b, x.both(), y.both(), y.waits())
check("2 Sync and Sync all neither", t2)
def t3():
    x = rig("three"); go = x.before(None); asked = len(x.sm.say); x.after(); one = go is True and asked == 1 and stays(x) and bool(x.waits())
    y = rig("threeb"); y.before(1); y.after(); two = y.both() == (NEW, NEW, [BIG]) and not y.waits(); z = rig("threec"); z.before(0); z.after(); three = z.both()[:2] == (BIG, BIG) and not z.waits()
    return one and two and three, (go, asked, x.both(), x.waits(), y.both(), z.both(), x.sm.say[:1])
check("3 the launch asks", t3)
def t4():
    x = rig("four"); x.after(); a = x.settle("mine"); x.after(); one = x.both() == (NEW, NEW, [BIG]) and not x.sm.load_conflicts("PC"); y = rig("fourb"); y.after(); b = y.settle("nas"); y.after(); two = y.both()[:2] == (BIG, BIG) and not y.sm.load_conflicts("PC")
    return one and two and len(x.sm.say) == len(y.sm.say) == 1, (a, x.both(), b, y.both())
check("4 both answers in NEEDS YOU", t4)
def t5():
    said = []
    for tag, how in (("five", "after"), ("fiveb", "direct"), ("fivec", "syncall")):
        x = rig(tag); save(x.f, NEW, 200000); x.sm.keep_mine("PC", G)      # chosen, and older by its date
        to_nas(x.sm, G, "Windows") if how == "direct" else getattr(x, how)(); said.append((how, x.both()))
    return said[1][1][0] == NEW and all(BIG in b[2] or b[0] == BIG for _, b in said) and all(b[1] == NEW for _, b in said), said
check("5 a save you chose is sent", t5)
def t6():
    said = []
    for n, policy in enumerate(("AutoNewest", "AlwaysLocal")):
        x = rig(f"six{n}", ConflictPolicy=policy); to_nas(x.sm, G, "Windows"); y = rig(f"sixb{n}", ConflictPolicy=policy); y.after(); said += [(policy, x.both(), x.waits()), (policy, y.both(), y.waits())]
    return all(b == (NEW, NEW, [BIG]) and not why for _, b, why in said), said
check("6 the other policies decide as before", t6)
def t7():
    x = rig("seven"); save(x.f, BIG, 60); a = x.after(); y = rig("sevenb"); shutil.rmtree(y.there); b = y.after(); days = []
    for n in range(3): save(y.f, f"day {n}", 50 - n); y.before(None); days.append(y.after()[1]); y.syncall()
    return not x.waits() and not y.waits() and not x.sm.say and not y.sm.say and days == ["pushed"] * 3 and y.both()[0] == "day 2", (a, b, days, y.both(), y.waits())
check("7 no question on ordinary days", t7)
def t8():
    x = rig("eight", "Deck"); x.before(None); x.after(); a = x.both(), x.waits(); y = rig("eightb", "Deck"); y.after()
    return stays(x) and bool(x.waits()) and stays(y) and bool(y.waits()), (a, y.both(), y.waits())
check("8 the same for a save of another device", t8)
print("\n".join(res))
