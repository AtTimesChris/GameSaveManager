"""15.9.0 checks. What and why (two made-up devices, PC and Deck, one made-up NAS): found by random days (tools/random_days), all in 15.8.1 too.
1-3   Both devices changed a save and the plain `backup` runs (the PC watcher and the Deck watcher use it): the save with the newer date went over
      the other one without a question. It must wait in NEEDS YOU, unless you chose AutoNewest or AlwaysLocal; the other save is never lost.
4-5   After a game: "both changed" was only in the log. It must wait in NEEDS YOU, and only when both really changed.
6     A backup straight to the NAS, then one through the local folder: the save in between went from the NAS without a version. It must be kept.
7     The local folder still has an older save than the one this device backed up straight to the NAS: a launch must not send the old one.
8     The usual case, played and backed up again and again: no second copy of the same save is made.
9-10  (15.9.1) A game with two save places, one of them missing on the device that sent the save: a fetch takes that place whole or not at all.
      File by file it put one old file into a newer save, a mix of two saves."""
import argparse, contextlib, io, json, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work); nas = w / "nas"; nas.mkdir(); res = []; D = {}
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:500]}")
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep
fwd = lambda p: str(p).replace("\\", "/")
tick = [0]
def stamp(author=None): tick[0] += 1; return time.strftime("%Y-%m-%d__%H-%M-%S", time.localtime(time.time() - 9000 + tick[0])) + "__" + (author or "x")
NAMES = ["Alpha", "Bravo", "Charlie", "Delta", "Echo", "Foxtrot", "Golf"]
for dev, plat in (("Deck", "SteamDeck"), ("PC", "Windows")):
    d = w / dev; shutil.copytree(progdir, d); (w / f"local{dev}").mkdir()
    (d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False, "DeviceName": dev, "KeepInStep": False, "BackupRoots": {plat: fwd(nas)}, "FallbackRoots": {plat: fwd(w / f"local{dev}")}},
        "Games": [dict({"Name": n, "Source": fwd(w / "savePC" / n), "SourceSteamDeck": fwd(w / "saveDeck" / n)}, **{"Bravo": {"ConflictPolicy": "AutoNewest"}, "Charlie": {"ConflictPolicy": "AlwaysLocal"}}.get(n, {})) for n in NAMES]}))
    sm = load(d, "t1596" + dev); quiet(sm); sm.make_stamp = stamp; sm.make_windows_shortcut = lambda *a: None; c = sm.load_config(); D[dev] = (sm, plat, c, c["Settings"], {g["Name"]: g for g in c["Games"]})
def hush(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out): return f(*a, **k)
clock = [time.time() - 100000]
def play(dev, game, text): p = w / f"save{dev}" / game / "slot.sav"; p.parent.mkdir(parents=True, exist_ok=True); clock[0] += 100; p.write_text(text); os.utime(p, (clock[0],) * 2)
def after(dev, g): s, plat, c, st, G = D[dev]; time.sleep(0.02); return hush(s.post_game_backup, G[g], st, plat, dev)
def direct(dev, g): s, plat, c, st, G = D[dev]; time.sleep(0.02); return hush(s.backup_game, G[g], st, plat, nas, dev, False, False)
def fetch(dev, g): s, plat, c, st, G = D[dev]; return hush(s.pre_launch_check, G[g], st, plat, dev)
one = lambda p: (p / "slot.sav").read_text() if (p / "slot.sav").is_file() else None
cur = lambda g: one(nas / g / "Current")
kept = lambda g: [one(v) for v in sorted((nas / g / "Versions").iterdir())] if (nas / g / "Versions").is_dir() else []
waits = lambda dev, g: g in D[dev][0].waiting_conflicts(dev)
def both(g, first, second):
    """One save on both; the Deck plays on and sends it, then the PC plays on (newer by date)."""
    play("PC", g, "start"); after("PC", g); fetch("Deck", g); play("Deck", g, first); after("Deck", g); play("PC", g, second)

both("Alpha", "deck went on", "pc went on"); got = direct("PC", "Alpha")
report("1 both changed, this one newer by date, plain backup: nothing is replaced, it waits for your choice", got == "conflict" and cur("Alpha") == "deck went on" and waits("PC", "Alpha") and "pc went on" in kept("Alpha"), (got, cur("Alpha"), kept("Alpha")))
both("Bravo", "deck went on", "pc went on"); got = direct("PC", "Bravo")
report("2 AutoNewest: the newer one goes on by itself, the other one is in Versions", got == "backed_up" and cur("Bravo") == "pc went on" and "deck went on" in kept("Bravo"), (got, kept("Bravo")))
both("Charlie", "deck went on", "pc went on"); got = direct("PC", "Charlie")
report("3 AlwaysLocal: this device's save goes on, the other one is in Versions", got == "backed_up" and cur("Charlie") == "pc went on" and "deck went on" in kept("Charlie"), (got, kept("Charlie")))
both("Delta", "deck went on", "pc went on"); got = after("PC", "Delta")
report("4 after a game, both changed: it waits in NEEDS YOU", got[1] == "nas_changed" and waits("PC", "Delta") and cur("Delta") == "deck went on", got)
play("PC", "Echo", "start"); after("PC", "Echo"); fetch("Deck", "Echo"); after("Deck", "Echo"); play("PC", "Echo", "pc went on"); after("PC", "Echo"); got = after("Deck", "Echo")
report("5 only the other device changed it: nothing waits", not waits("Deck", "Echo") and cur("Echo") == "pc went on", (got, D["Deck"][0].load_conflicts("Deck")))
play("PC", "Foxtrot", "one"); after("PC", "Foxtrot"); play("PC", "Foxtrot", "two"); direct("PC", "Foxtrot"); play("PC", "Foxtrot", "three"); got = after("PC", "Foxtrot")
report("6 the save that was only on the NAS is kept in Versions when the next one takes its place", cur("Foxtrot") == "three" and "two" in kept("Foxtrot"), (got, kept("Foxtrot")))
s, plat, c, st, G = D["PC"]; play("PC", "Foxtrot", "four"); direct("PC", "Foxtrot"); play("PC", "Foxtrot", "five")
got = hush(s.push_to_nas, "Foxtrot", w / "localPC" / "Foxtrot", nas / "Foxtrot", "PC")
report("7 the older local backup is not sent over this device's own newer one", got == "stale_local" and cur("Foxtrot") == "four", (got, cur("Foxtrot")))
for n in range(5): play("PC", "Golf", f"day {n}"); after("PC", "Golf")
report("8 five days of play: each older save once in Versions", sorted(kept("Golf")) == [f"day {n}" for n in range(4)] and cur("Golf") == "day 4", kept("Golf"))
s, plat, c, st, G = D["PC"]; there, here = w / "copy" / "Current", w / "here"
def place(root, files):
    shutil.rmtree(root, ignore_errors=True); out = {}
    for n, (text, when) in files.items(): p = root / n; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text); os.utime(p, (when,) * 2); out[n] = p
    return out
class Places:                                               # both places are here
    locations = []; missing = lambda self, game: []; exists = lambda self: True
def plan(state_here, state_there):
    copy = place(there, {"Save/a": ("new", 5000), **{f"State/{n}": (f"there {n}", state_there) for n in ("a", "b")}}); (there.parent / "meta.json").write_text(json.dumps({"digest": "x", "not_counted": ["State"]}))
    mine = place(here, {"Save/a": ("old", 1000), "State/a": ("here", state_here), "State/c": ("here", state_here)})
    return sorted((x["action"], x["file"]) for x in hush(s.describe_fetch, copy, mine, there, {"Name": "Two"}, Places(), st, plat))
got = plan(9000, 2000); report("9 the place here is newer: nothing of the old one comes in, not even a file that is missing here", got == [("REPLACE", "Save/a")], got)
got = plan(2000, 9000); report("10 the place in the copy is newer: it comes whole, and nothing of the old one stays between it", got == [("ADD", "State/b"), ("REMOVE", "State/c"), ("REPLACE", "Save/a"), ("REPLACE", "State/a")], got)
print("\n".join(res))
