"""15.9.0 checks. What and why (two made-up devices, PC and Deck, one made-up NAS; no real save is touched). Each one failed on 15.8.1.
1-7   An upload or a first backup that is cut off (NAS gone, power cut) leaves half a save without a record. It counted as a real save, was
      fetched by the other device, or let the next backup replace the other device's save without asking. It must count for nothing, be made
      whole by the next backup or Sync, and a real backup from before version 14 (no record either) must still be adopted.
8     A file over 16 MB that the game writes during the copy: the record must describe what is in the backup, not the save of later.
9-13  Two programs that send the same game: each copy has a temporary name of its own, a launch waits only shortly for the other one and
      then goes on without sending, and no turn is held once the game runs.
14-17 What the sender of waiting backups says: refused is not "sent", "keep mine" waits and is sent at once, and a send that is stopped in
      the middle is noted, or it began again every quarter of an hour.
18-20 Two different saves found by plain Sync (also the Deck's timer) must wait in NEEDS YOU, also for a game never synced here, and only
      when the save itself differs; choosing must settle it.
21-24 Switch records from before 15.0 counted the emulator's own files: an untouched save looked changed ("both changed", once per game).
25-26 Games.json: a save place that the other device removed is named on the screen and in the log; the merge itself goes on.
27-31 A game with two save places, one of them not on this device (card out, no path): the copy it sends was called "cut off" and never
      fetched. The record names the place it does not count; nothing of that place is overwritten, removed or replaced by something older.
32-36 The same content is not stored in Versions again and again, but only when the copy that is there stays for a while; UNDO must still
      put back the right save, or none, never an older one.
37-38 The package: every program file must be there, and the .sh files must have Unix line endings.
39-43 After a restore one question: also for the other devices? Yes sends it whatever its date, no waits in NEEDS YOU, and with a
      controller B is no.
44-45 Switch 2 title IDs start with 04: a launch must know the game by its file name, and the comparison of one game must find its code.
46-58 What a reviewer broke in the first form of these fixes: a slow NAS that finishes its copy after the backup, progress in a place the
      other device lacks, a card that comes back with an old save, one game that ends the whole Sync all, a second save of the same device,
      a restore that is answered with no (or yes) and what happens to it later, and notes in NEEDS YOU that outlived their reason."""
import argparse, contextlib, hashlib, io, json, os, re, shutil, subprocess, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work); nas = w / "nas"; nas.mkdir(); res = []; D = {}
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:500]}")
def check(name, test):                                      # a check that crashes on an older version is a failed check, the others go on
    try: report(name, *test())
    except Exception as error: report(name, False, f"{type(error).__name__}: {error}")
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep
fwd = lambda p: str(p).replace("\\", "/")
tick = [0]
def stamp(author=None):                                     # each version its own second, without waiting for it
    tick[0] += 1; return time.strftime("%Y-%m-%d__%H-%M-%S", time.localtime(time.time() - 9000 + tick[0])) + "__" + (author or "x")
NAMES = ["Alpha", "Bravo", "Charlie", "Delta", "Echo", "Foxtrot", "Golf", "Hotel", "India", "Juliet", "Kilo", "Lima", "Mike", "November", "Oscar",
         "Papa", "Quebec", "Romeo", "Sierra", "Tango", "Uniform", "Victor", "Whiskey", "Xray", "Yankee", "Zulu"]
MORE = [f"Later {i}" for i in range(1, 12)]
SWITCH = ["Switch - Ape", "Switch - Bee", "Switch - Cat", "Switch - Dog", "Switch - Elk"]
for dev, plat in (("Deck", "SteamDeck"), ("PC", "Windows")):
    d = w / dev; shutil.copytree(progdir, d); (w / f"local{dev}").mkdir()
    (d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False, "DeviceName": dev, "KeepInStep": False, "BackupRoots": {plat: fwd(nas)},
        "FallbackRoots": {plat: fwd(w / f"local{dev}")}}, "Games": [{"Name": n, "Source": fwd(w / "savePC" / n), "SourceSteamDeck": fwd(w / "saveDeck" / n)}
        for n in NAMES + MORE + SWITCH] + [{"Name": n, "Locations": [{"Type": "Save", "Source": fwd(w / "savePC" / n / "A"), "SourceSteamDeck": fwd(w / "saveDeck" / n / "A")},
        {"Type": "State", "Source": fwd(w / "savePC" / n / "B"), "SourceSteamDeck": fwd(w / "saveDeck" / n / "B")}]} for n in ["Two places", "Two again"] + [f"Card {i}" for i in range(1, 9)]]}))
    sm = load(d, "t1590" + dev); quiet(sm); sm.make_stamp = stamp; sm.make_windows_shortcut = lambda *a: None; c = sm.load_config(); D[dev] = (sm, plat, c, c["Settings"], {g["Name"]: g for g in c["Games"]})
# 16.0: Restore, Undo and a choice ask first whether a game is open (solving.something_runs). This Deck's list of programs is made up: only Steam's own screen runs
sys.path.insert(0, str(w / "Deck")); import pcwatch; steam_only = lambda proc="/proc": [(5, ["/usr/bin/gamescope-wl", "--steam"])]; pcwatch.proc_commands = steam_only
def hush(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out): r = f(*a, **k)
    return r, out.getvalue()
clock = [time.time() - 100000]
def save(dev, game, files):
    p = w / f"save{dev}" / game; shutil.rmtree(p, ignore_errors=True); clock[0] += 100
    for n, t in files.items(): (p / n).parent.mkdir(parents=True, exist_ok=True); (p / n).write_text(t); os.utime(p / n, (clock[0], clock[0]))
rd = lambda p: {q.relative_to(p).as_posix(): q.read_text() for q in p.rglob("*") if q.is_file()} if p.exists() else {}
live = lambda dev, g: rd(w / f"save{dev}" / g)
folder = lambda root, g: D["PC"][0].game_dir(root, g)
cur = lambda g: rd(folder(nas, g) / "Current")
local = lambda dev, g: folder(w / f"local{dev}", g)
kept = lambda root: [rd(v) for v in sorted((root / "Versions").iterdir())] if (root / "Versions").is_dir() else []
meta = lambda root: json.loads((root / "meta.json").read_text()) if (root / "meta.json").exists() else {}
sm_time = lambda text: time.mktime(time.strptime(text[:19], "%Y-%m-%dT%H:%M:%S"))
def later(dev, g, seconds=60):                              # instead of waiting: this local backup was made a minute later
    data = meta(local(dev, g)); data["last_backup"] = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(sm_time(data["last_backup"]) + seconds))
    (local(dev, g) / "meta.json").write_text(json.dumps(data))
@contextlib.contextmanager
def swapped(thing, **new):                                  # e.g. a NAS that goes away in the middle
    old = {k: getattr(thing, k, None) for k in new}; [setattr(thing, k, v) for k, v in new.items()]
    try: yield
    finally: [setattr(thing, k, v) for k, v in old.items()]
def without_nas(dev):
    real = D[dev][0].reachable
    return swapped(D[dev][0], reachable=lambda p, *a, **k: False if Path(p) == nas or nas in Path(p).parents else real(p, *a, **k))
def played(dev, g, online=True):
    sm, plat, c, st, G = D[dev]
    with contextlib.nullcontext() if online else without_nas(dev): return hush(sm.post_game_backup, G[g], st, plat, dev)[0]
def syncall(dev): sm, plat, c, st, G = D[dev]; return hush(sm.cmd_syncall, argparse.Namespace(yes=True, only="", skip="", preview=False), sm.load_config(), plat)[1]
def sync(dev):
    sm, plat, c, st, G = D[dev]; said = []; real = sm.log.warning
    with swapped(sm.log, warning=lambda text, *a, **k: said.append(text % a if a else text)): hush(sm.cmd_sync, None, c, plat)
    return said
def settle(dev, g, pick):
    sm, plat, c, st, G = D[dev]; asked = []
    return hush(sm.settle_one, G[g], c, plat, lambda game, det: asked.append(1) or pick)[0], len(asked)
def analyzed(dev, g): sm, plat, c, st, G = D[dev]; return sm.analyze_for_pull(G[g], st, plat, dev, nas)[0]
def before_launch(dev, g): sm, plat, c, st, G = D[dev]; return hush(sm.pre_launch_check, G[g], st, plat, dev)[0]
class PowerCut(BaseException): pass                         # nothing of the program catches it: as if the plug was pulled
def cut_after(sm, count, problem, where="Current"):         # the copy of file number count + 1 breaks off
    real, done = shutil.copy2, []
    def copy(src, dst, *a, **k):
        if where in Path(dst).parts or any(part.startswith(where) for part in Path(dst).parts):
            if len(done) >= count:
                Path(dst).write_text(Path(src).read_text()[:3]); raise problem
            done.append(1)
        return real(src, dst, *a, **k)
    return swapped(sm.shutil, copy2=copy)
deck, plat, conf, st, games = D["Deck"]; pc = D["PC"][0]
nap = swapped(time, sleep=lambda s, real=time.sleep: real(min(s, 0.02))); nap.__enter__()       # the pauses between tries
def old_marker(g): p = folder(nas, g) / pc.PUSH_MARKER; os.utime(p, (time.time() - 9000,) * 2)

# ---------------------------------------------------------------- 314: a first upload that was cut off
WHOLE = {"a": "the first file", "b": "the second file", "c": "the third file"}
def first_upload_cut(g, problem, sender):
    save("Deck", g, WHOLE); played("Deck", g, False)
    with cut_after(deck, 1, problem):
        try: sender()
        except PowerCut: pass
def one():
    first_upload_cut("Alpha", PowerCut(), lambda: sync("Deck")); part = cur("Alpha"); fresh_one = analyzed("PC", "Alpha"); old_marker("Alpha")
    save("PC", "Alpha", {"a": "an old one"}); state = analyzed("PC", "Alpha"); before_launch("PC", "Alpha")
    return part != WHOLE and fresh_one == "busy" and state == "nocloud" and live("PC", "Alpha") == {"a": "an old one"} and "digest" not in meta(folder(nas, "Alpha")), (part, fresh_one, state, live("PC", "Alpha"))
check("1 a first upload that was cut off is not a save: the other device never fetches it", one)
def two():
    said = sync("Deck"); shutil.rmtree(w / "savePC" / "Alpha"); syncall("PC")
    return cur("Alpha") == WHOLE and live("PC", "Alpha") == WHOLE and not (folder(nas, "Alpha") / pc.PUSH_MARKER).exists() and not [l for l in said if "Alpha" in l], (cur("Alpha"), live("PC", "Alpha"), said)
check("2 the device that started it makes it whole at the next Sync, half files too; then it is fetched", two)
def three():
    first_upload_cut("Bravo", OSError("the share is gone"), lambda: sync("Deck")); part, state = cur("Bravo"), pc.current_digest(folder(nas, "Bravo"), "Bravo")
    how = hush(deck.push_to_nas, "Bravo", local("Deck", "Bravo"), folder(nas, "Bravo"), "Deck")[0]
    return part != WHOLE and state is None and how == "pushed" and cur("Bravo") == WHOLE, (part, state, how, cur("Bravo"))
check("3 the same when the NAS gave an error; a launch makes it whole too", three)
def four():
    first_upload_cut("Charlie", PowerCut(), lambda: sync("Deck")); part = cur("Charlie"); save("PC", "Charlie", {"a": "PC"}); wait = played("PC", "Charlie")[1]; left = cur("Charlie") == part
    old_marker("Charlie"); how = played("PC", "Charlie")[1]
    return wait == "busy" and left and how == "pushed" and cur("Charlie") == {"a": "PC"} and part in kept(folder(nas, "Charlie")), (wait, how, cur("Charlie"), kept(folder(nas, "Charlie")))
check("4 another device waits while it may still go on, then sends its own save whole; what was there goes to Versions", four)
def five():
    f = folder(nas, "Delta") / "Current"; f.mkdir(parents=True); (f / "a").write_text("from version 12"); state = analyzed("PC", "Delta")
    return state == "pull" and meta(f.parent).get("adopted_from_v12"), state
check("5 a backup from before version 14 has no record either and is still adopted", five)
# ---------------------------------------------------------------- 315: a first backup that stops halfway
def six():
    save("PC", "Echo", {"a": "PC", "b": "PC"}); played("PC", "Echo"); save("Deck", "Echo", {"a": "Deck", "b": "Deck"})
    with cut_after(deck, 0, PowerCut()):
        try: played("Deck", "Echo")
        except PowerCut: pass
    first = deck.get_base("Deck", "Echo"); hush(deck.cmd_sync, None, dict(conf, Games=[]), plat); base = deck.get_base("Deck", "Echo"); how = played("Deck", "Echo")
    return first is None and base is None and how[1] == "nas_changed" and cur("Echo") == {"a": "PC", "b": "PC"}, (first, base, how, cur("Echo"))
check("6 a first backup that stops halfway: the other device's save is not replaced without asking", six)
def seven():
    save("Deck", "Foxtrot", WHOLE)
    with cut_after(deck, 1, PowerCut()):
        try: played("Deck", "Foxtrot", False)
        except PowerCut: pass
    alone = hush(deck.cmd_sync, None, dict(conf, Games=[]), plat); there = cur("Foxtrot"); sync("Deck")
    return not there and cur("Foxtrot") == WHOLE and deck.read_meta(local("Deck", "Foxtrot")).get("last_backup"), (there, cur("Foxtrot"))
check("7 a local backup that stopped halfway is not sent as a save; Sync makes it again from the save first", seven)
# ---------------------------------------------------------------- 316: a big file that changes during the copy
def eight():
    save("Deck", "Golf", {"big": "1" * 64}); real, once = shutil.copy2, []
    def copy(src, dst, *a, **k):                            # the game writes after the content was read, before the date is copied
        if not once and "Golf" in str(dst):
            once.append(1); data = Path(src).read_bytes(); Path(src).write_text("2" * 64); Path(dst).write_bytes(data); shutil.copystat(src, dst); return dst
        return real(src, dst, *a, **k)
    with swapped(deck, READ_BACK_BYTES=8), swapped(shutil, copy2=copy): played("Deck", "Golf", False)
    f = local("Deck", "Golf"); held = deck.folder_digest(deck.list_files(f / "Current", [], []))
    return bool(once) and meta(f)["digest"] == held and rd(f / "Current") == {"big": "2" * 64}, (rd(f / "Current"), meta(f)["digest"] == held)
check("8 a big file written during the copy: copied again, and the record fits the backup", eight)
# ---------------------------------------------------------------- 319: two programs at once
def nine():
    a, b, there = w / "t" / "one", w / "t" / "two", w / "t" / "to" / "save.dat"; a.parent.mkdir(); a.write_text("A" * 50); b.write_text("B" * 50); real, inside = shutil.copy2, []
    def copy(src, dst, *x, **k):
        real(src, dst, *x, **k)
        if not inside: inside.append(1); deck.copy_atomic(b, there); inside.append(there.read_text()[:1])
        return dst
    with swapped(shutil, copy2=copy): deck.copy_atomic(a, there)
    return there.read_text() == "A" * 50 and inside == [1, "B"] and [p.name for p in there.parent.iterdir()] == ["save.dat"], (inside, os.listdir(there.parent))
check("9 a second copy to the same name in the middle of the first: both whole, nothing left over", nine)
def ten():
    t = w / "t" / "to" / "other.dat"
    with cut_after(deck, 0, OSError("no"), "to"):
        try: deck.copy_atomic(w / "t" / "one", t)
        except OSError: pass
    half = t.with_name("other.dat.abc123.gsm-part"); half.write_text("x"); ours = deck.is_our_temp(half); listed = deck.list_files(t.parent, [], [])
    return [p.name for p in t.parent.glob("other.dat.*")] == [half.name] and ours and "other.dat.abc123.gsm-part" not in listed, os.listdir(t.parent)
check("10 a copy that fails takes its half file away; one left by a crash is known as ours and never part of a save", ten)
def launch(g, holder=None):
    """A real launch of a made-up game (a python line that looks whether the turn is free), after a backup that never reached the NAS."""
    look = w / f"look-{g}.txt"; code = (f"import sys,os;sys.path.insert(0,r'{w / 'Deck'}');import savemanager as s;s.SCRIPT_DIR=__import__('pathlib').Path(r'{w / 'Deck'}')\n"
        f"with s.save_turn('backup',say=False) as free: open(r'{look}','w').write(str(free))")
    ns = argparse.Namespace(game=g, command=[sys.executable, "-B", "-c", code], force_nas=False); begin = time.monotonic()
    with swapped(deck, start_launch_watcher=lambda *a: None, start_playing_marker=lambda *a: (lambda: None), LAUNCH_TURN_SECONDS=0.2, nas_state=lambda *a, **k: ("fast", nas, "ok")):
        hush(deck.cmd_launch, ns, dict(conf, Settings=dict(st, WaitAfterGameExitSeconds=0, ShowProgressWindow=False)), plat)
    return look.read_text() if look.exists() else "the game never ran", time.monotonic() - begin
def eleven():
    save("Deck", "Hotel", {"s": "waited"}); played("Deck", "Hotel", False); seen = []; real = deck.push_to_nas
    with swapped(deck, push_to_nas=lambda *a: seen.append("backup" in deck.TURNS) or real(*a)): free, took = launch("Hotel")
    return seen and all(seen) and free == "True" and cur("Hotel") == {"s": "waited"}, (seen, free, took)
check("11 a launch sends what waited in its own turn, and holds none while the game runs", eleven)
def twelve():
    save("Deck", "India", {"s": "waited"}); played("Deck", "India", False); order = []
    held = deck.save_turn.hold; open_file = open(w / "Deck" / "State" / "backup.turn", "a+b"); held(open_file); real = deck.push_to_nas; run = subprocess.run
    def game(*a, **k):                                      # the other program is ready as soon as the game runs
        order.append("game"); open_file.close(); return run(*a, **k)
    with swapped(deck, push_to_nas=lambda *a: order.append("push") or real(*a)), swapped(deck.subprocess, run=game): free, took = launch("India")
    return order[:1] == ["game"] and "push" in order and cur("India") == {"s": "waited"} and took < 30, (order, free, took)
check("12 another program is busy: the launch does not wait for it, the game starts, the save goes after the game", twelve)
def thirteen():
    turn = deck.save_turn("backup"); go, up = threading.Event(), threading.Event()
    def busy():
        with turn: up.set(); go.wait(5)
    t = threading.Thread(target=busy); t.start(); up.wait(5); deck.let_go("backup"); free = "backup" not in deck.TURNS
    with deck.save_turn("backup") as mine: go.set(); t.join(5); still = "backup" in deck.TURNS
    return free and mine and still and "backup" not in deck.TURNS, (free, mine, still)
check("13 checks that take too long give their turn back when the game starts, and do not take a later one away", thirteen)
# ---------------------------------------------------------------- 317: what the sender says
sys.modules["savemanager"] = deck; sys.path.insert(0, str(w / "Deck")); [sys.modules.pop(m, None) for m in ("sendwaiting", "pcwatch", "instep")]; import sendwaiting, pcwatch; pcwatch.proc_commands = steam_only
def two_saves(g, never=False):                              # both devices changed it; the Deck's backup is only on the Deck
    save("PC", g, {"s": "start"}); played("PC", g); save("Deck", g, {"s": "start"})
    if not never: syncall("Deck")
    save("PC", g, {"s": "PC progress"}); played("PC", g); save("Deck", g, {"s": "Deck progress"}); played("Deck", g, False); later("Deck", g)
def look(): return sendwaiting.look(deck, conf, plat, wait=lambda s: None)
def send(found): said = []; return hush(sendwaiting.send, deck, conf, plat, found, said.append)[0], " ".join(said)
def fourteen():
    two_saves("Juliet"); found = look(); code, said = send(found); again = look(); text = hush(sendwaiting.run, deck, conf, plat, argparse.Namespace(status=True))[1]
    return "Juliet" in found and code == 1 and "sent to the NAS" not in said and "Juliet" in said and "NEEDS YOU" in said and not again and "Juliet" in text, (found, code, said, again, text)
check("14 a refused backup is not called sent; it waits for your choice and is not tried at every look", fourteen)
def fifteen():
    settle("Deck", "Juliet", "mine"); found = look(); text = hush(sendwaiting.run, deck, conf, plat, argparse.Namespace(status=True))[1]; code, said = send(found)
    return "Juliet" in found and "Only on this device: Juliet" in text and code == 0 and said.startswith("1 waiting") and cur("Juliet") == {"s": "Deck progress"} and {"s": "PC progress"} in kept(folder(nas, "Juliet")), (found, text, code, said, cur("Juliet"))
check("15 after 'keep mine' it is listed as waiting, sent at the next look, and the other save is in Versions", fifteen)
def sixteen():
    save("Deck", "Kilo", {"s": "big"}); played("Deck", "Kilo", False); later("Deck", "Kilo"); found = look()
    def stopped(*a): raise PowerCut()
    with swapped(deck, cmd_sync=stopped):
        try: send(found)
        except PowerCut: pass
    again = look(); sync("Deck")
    return "Kilo" in found and not again and cur("Kilo") == {"s": "big"}, (found, again)
check("16 a send that systemd stops in the middle does not start again at the next look", sixteen)
def seventeen():
    two_saves("Lima"); x = pcwatch.Watcher.__new__(pcwatch.Watcher); logs, problems = [], []
    x.sm, x.settings, x.platform, x.device, x.sent, x.hung = deck, st, plat, "Deck", {}, False
    x.log = lambda text, problem=False: logs.append(text); x.problem = lambda key, text: problems.append(text); x.needs_you = lambda: logs.append("asked"); x.command = lambda *a: hush(deck.cmd_sync, None, conf, plat)[0]
    x.send_waiting(nas); one, logs[:] = list(logs), []; x.send_waiting(nas); none = list(logs); settle("Deck", "Lima", "mine"); x.send_waiting(nas)
    return "asked" in one and not [l for l in one if "sent to the NAS" in l] and not none and not problems and [l for l in logs if "1 waiting backup(s) sent" in l] and cur("Lima") == {"s": "Deck progress"}, (one, none, logs, problems)
check("17 the watcher says the same: refused is not sent, a choice made since then is sent", seventeen)
# ---------------------------------------------------------------- 318: NEEDS YOU after plain Sync
def eighteen():
    two_saves("Mike"); sync("Deck"); waits = "Mike" in deck.waiting_conflicts("Deck"); said = settle("Deck", "Mike", "nas"); sync("Deck")
    return waits and said[1] == 1 and live("Deck", "Mike") == cur("Mike") == {"s": "PC progress"} and "Mike" not in deck.waiting_conflicts("Deck") and {"s": "Deck progress"} in kept(local("Deck", "Mike")) + kept(folder(nas, "Mike")), (waits, said, cur("Mike"))
check("18 two different saves found by plain Sync wait in NEEDS YOU, and choosing settles it", eighteen)
def nineteen():
    out = []
    for g, pick, want in (("November", "nas", "PC progress"), ("Oscar", "mine", "Deck progress")):
        two_saves(g, never=True); sync("Deck"); waits = g in deck.waiting_conflicts("Deck"); said = settle("Deck", g, pick); sync("Deck"); syncall("Deck")
        out.append((waits, said[1], live("Deck", g) == cur(g) == {"s": want}, g in deck.load_conflicts("Deck"), deck.get_base("Deck", g) == meta(folder(nas, g))["digest"]))
    return out == [(True, 1, True, False, True)] * 2, out
check("19 the same for a game that was never in step here (no base): both answers work", nineteen)
def twenty():
    two_saves("Papa", never=True); save("Deck", "Papa", {"s": "PC progress"}); said = sync("Deck")
    return "Papa" not in deck.load_conflicts("Deck") and not [l for l in said if "Papa" in l] and rd(local("Deck", "Papa") / "Current") == cur("Papa") == {"s": "PC progress"} and {"s": "Deck progress"} in kept(local("Deck", "Papa")), (said, deck.load_conflicts("Deck"))
check("20 the save here is the NAS's by now, only the local backup is another: nothing to choose, the backup follows", twenty)
# ---------------------------------------------------------------- 320: Switch records from before 15.0
def old_record(f):                                          # as a version before 15.0 wrote it: the emulator's own file is in the backup and counted
    (f / "Current" / "ExtraData0").write_text("emulator"); every = {p.relative_to(f / "Current").as_posix(): p for p in (f / "Current").rglob("*") if p.is_file()}
    m = meta(f); m["digest"] = deck.folder_digest(every); (f / "meta.json").write_text(json.dumps(m)); return m["digest"]
def from_before_15(g, here):                                # both in step with old records
    save("PC", g, {"s": "old"}); played("PC", g); save("Deck", g, {"s": "old", **here}); played("Deck", g, False)
    old_record(folder(nas, g)); base = old_record(local("Deck", g)); deck.set_base("Deck", g, base); pc.set_base("PC", g, base); shutil.rmtree(w / "localPC" / g, ignore_errors=True)
def twenty1():
    out = []
    for g, here in ((SWITCH[0], {"ExtraData0": "emulator"}), (SWITCH[1], {})):
        from_before_15(g, here); save("PC", g, {"s": "PC plays on"}); played("PC", g); out.append((analyzed("Deck", g), g in syncall("Deck") and g in deck.load_conflicts("Deck"), live("Deck", g).get("s")))
    return out == [("pull", False, "PC plays on")] * 2, out
check("21 a save nobody touched since then is not 'both changed': the other device's save is fetched", twenty1)
def twenty2():
    g = SWITCH[2]; from_before_15(g, {}); save("PC", g, {"s": "PC plays on"}); played("PC", g); save("Deck", g, {"s": "Deck plays on"}); state = analyzed("Deck", g)
    return state == "conflict", state
check("22 a save that really changed since then still asks", twenty2)
def twenty3():
    g = SWITCH[3]; from_before_15(g, {}); save("PC", g, {"s": "PC plays on"}); played("PC", g); sync("Deck"); hush(deck.backup_game, games[g], st, plat, w / "localDeck", "Deck", False, True)
    state = sync("Deck"); noted = g in deck.load_conflicts("Deck"); go = before_launch("Deck", g)
    return not noted and not [l for l in state if g in l] and go and live("Deck", g).get("s") == "PC plays on", (state, noted, live("Deck", g))
check("23 Sync and the check before a launch know it as well", twenty3)
def twenty4():
    g = SWITCH[4]; from_before_15(g, {}); deck.set_base("Deck", g, "something else"); hush(deck.backup_game, games[g], st, plat, w / "localDeck", "Deck", False, True)
    how = hush(deck.push_to_nas, g, local("Deck", g), folder(nas, g), "Deck")[0]
    return how == "same" and deck.get_base("Deck", g) == meta(folder(nas, g))["digest"], how
check("24 the same save on both sides, one with an old record: nothing to choose", twenty4)
# ---------------------------------------------------------------- 326: a save place that disappears from Games.json
def shared(change_there=None, change_here=None, say=True):
    d = w / "PC" / "Games.json"; keep = d.read_text(); s = dict(D["PC"][3], SharedConfig=True); f = nas / "_GameSaveManager shared"
    both = {"Settings": {"DeviceName": "PC"}, "Games": [{"Name": "Longshot", "Source": "D:/x", "SwitchSourceSteamDeck": "/home/deck/x"}, {"Name": "Two", "Locations": [{"Type": "Card", "CardSource": "D:/c"}]}]}
    d.write_text(json.dumps(both)); shutil.rmtree(pc.SHARED_BASE, ignore_errors=True); shutil.rmtree(f, ignore_errors=True); hush(pc.share_settings, s, "Windows")
    for path, change in ((f / "Games.json", change_there), (d, change_here)):
        if change: data = json.loads(path.read_text()); change(data["Games"]); path.write_text(json.dumps(data))
    logged = []
    try:
        with swapped(pc.plog, warning=lambda text, *a, **k: logged.append(text % a if a else text)): out = hush(pc.share_settings, s, "Windows", False, not say)[1]
        return out, " ".join(logged), json.loads(d.read_text())["Games"], json.loads((f / "Games.json").read_text())["Games"]
    finally: d.write_text(keep)
def twenty5():
    def swap(g): g[0]["SwitchSource"] = g[0].pop("SwitchSourceSteamDeck")
    out, logged, here, there = shared(swap); quietly = shared(swap, say=False)
    return "Longshot: SwitchSourceSteamDeck" in out and "/home/deck/x" in out and "SwitchSourceSteamDeck" in logged and "SwitchSourceSteamDeck" not in here[0] and not quietly[0] and "Longshot" in quietly[1], (out, logged, here)
check("25 a save place removed by the other device is named, on the screen and in the log; the merge goes on", twenty5)
def twenty6():
    out, logged, here, there = shared(change_here=lambda g: g[1]["Locations"][0].pop("CardSource")); same = shared(lambda g: g[0].update(Source="D:/y")); gone = shared(lambda g: g.pop(0))
    return "Two: Locations > Card > CardSource" in out and "NAS" in out and "save place" not in same[0] + gone[0] and not same[1], (out, same[0], gone[0])
check("26 one inside Locations and one removed here too; a changed path or a removed game is no such message", twenty6)
# ---------------------------------------------------------------- 327: one of two places is missing
def places(dev, g, a=None, b=None): save(dev, g, {**({f"A/{k}": v for k, v in (a or {}).items()}), **({f"B/{k}": v for k, v in (b or {}).items()})})
def card_out(g): shutil.rmtree(w / "saveDeck" / g / "B")
def in_step(g): places("PC", g, {"s": "1"}, {"t": "1"}); played("PC", g); places("Deck", g, {"s": "1"}, {"t": "1"}); syncall("Deck"); played("Deck", g)
G2, G3 = "Two places", "Two again"
def twenty7():
    in_step(G2); places("Deck", G2, {"s": "2"}); played("Deck", G2); note = meta(folder(nas, G2)); state = analyzed("PC", G2); syncall("PC")
    return note.get("not_counted") == ["State"] and state == "pull" and live("PC", G2) == {"A/s": "2", "B/t": "1"} and cur(G2) == {"Save/s": "2", "State/t": "1"}, (note, state, live("PC", G2), cur(G2))
check("27 a copy sent while one place was missing is whole, and fetched; the missing place is noted", twenty7)
def twenty8():
    calm = analyzed("PC", G2); (w / "savePC" / G2 / "B" / "t").write_text("2, played on the PC"); played("PC", G2); one = cur(G2)
    (w / "saveDeck" / G2 / "A" / "s").write_text("3"); deck.set_base("Deck", G2, meta(folder(nas, G2))["digest"]); played("Deck", G2, False); later("Deck", G2, 3600); hush(deck.push_to_nas, G2, local("Deck", G2), folder(nas, G2), "Deck")
    return calm == "uptodate" and one.get("State/t") == "2, played on the PC" and cur(G2) == {"Save/s": "3", "State/t": "2, played on the PC"}, (calm, one, cur(G2))
check("28 the old files this device still has of the missing place never replace the newer ones on the NAS", twenty8)
def twenty9():
    (w / "savePC" / G2 / "B" / "t").write_text("3, newer than the NAS"); pc.note_conflict("PC", G2, "changed on both devices"); said = settle("PC", G2, "nas")
    return live("PC", G2) == {"A/s": "3", "B/t": "3, newer than the NAS"}, (said, live("PC", G2))
check("29 choosing that device's save takes its part only: the newer other place here stays", twenty9)
def thirty():
    in_step(G3); card_out(G3); (w / "saveDeck" / G3 / "A" / "s").write_text("2"); played("Deck", G3); f = folder(nas, G3); shutil.rmtree(f / "Current" / "State"); syncall("PC")
    kept_here = live("PC", G3) == {"A/s": "2", "B/t": "1"}; (f / "Current" / "Save" / "s").write_text("damaged"); return kept_here and not pc.nas_copy_complete(f, {}), live("PC", G3)
check("30 the missing place is not removed on the other device, and a copy that is really damaged is still refused", thirty)
def thirty1():
    f = w / "direct"; f.mkdir(exist_ok=True); g = games[G3]; places("Deck", G3, {"s": "5"}, {"t": "5"}); go = lambda: hush(deck.backup_one_game, g, st, plat, f, "Deck", False, True)[0]; go(); card_out(G3); (w / "saveDeck" / G3 / "A" / "s").write_text("6"); go()
    part = meta(deck.game_dir(f, G3)); (w / "saveDeck" / G3 / "B").mkdir(); (w / "saveDeck" / G3 / "B" / "t").write_text("5"); go(); full = meta(deck.game_dir(f, G3))
    return part.get("not_counted") == ["State"] and "not_counted" not in full and full["digest"] == deck.folder_digest(deck.list_files(deck.game_dir(f, G3) / "Current", [], [])), (part, full)
check("31 the place is back: the record counts it again", thirty1)
# ---------------------------------------------------------------- 321: the same content again and again
def restore(g, version, dev="Deck", c=None): return hush(D[dev][0].restore_version, D[dev][4][g], version, c or D[dev][2], D[dev][1])[0]
def thirty2():
    save("Deck", "Quebec", {"s": "good"}); played("Deck", "Quebec"); aside = w / "aside"; aside.mkdir(); (aside / "s").write_text("older"); good = w / "good"; good.mkdir(); (good / "s").write_text("good")
    for _ in range(4): restore("Quebec", aside); restore("Quebec", good)
    have = [json.dumps(v, sort_keys=True) for v in kept(folder(nas, "Quebec"))]; restore("Quebec", aside); hush(deck.undo_last_restore, games["Quebec"], conf, plat, lambda t: True)
    return len(have) == len(set(have)) and live("Deck", "Quebec") == {"s": "good"}, (have, live("Deck", "Quebec"))
check("32 restoring to and fro stores each save once in Versions, and UNDO still finds the right one", thirty2)
def thirty3():
    a, b = w / "saveDeck" / "Romeo", w / "saveDeck" / "Romeo other"; g = dict(games["Romeo"], SwitchCopies=[{"path": fwd(b), "emulator": "B"}]); save("Deck", "Romeo", {"s": "newest"}); counts = []
    for turn in range(5): b.mkdir(exist_ok=True); (b / "s").write_text("an old copy"); os.utime(b / "s", (1_700_000_000 + turn, ) * 2); hush(deck.keep_copies_in_step, g, st, plat, "Deck", nas); counts.append((b / "s").read_text())
    vs = kept(folder(nas, "Romeo")); return counts == ["newest"] * 5 and vs == [{"s": "an old copy"}], (counts, vs)
check("33 another emulator that brings the same old copy back each time: kept once", thirty3)
def thirty4():
    g = dict(games["Sierra"], VersionCount=4); v = folder(nas, "Sierra") / "Versions"
    for n, text in enumerate(["old", "x1", "x2", "x3"]): f = v / f"2026-12-2{n}__10-00-00__PC"; f.mkdir(parents=True); (f / "s").write_text(text)
    save("Deck", "Sierra", {"s": "old"}); aside = w / "aside"; hush(deck.restore_version, g, aside, conf, plat); same = [x for x in kept(folder(nas, "Sierra")) if x == {"s": "old"}]
    return len(same) == 2, kept(folder(nas, "Sierra"))
check("34 the same save, but in a version that is trimmed soon: stored again, so that it stays", thirty4)
def thirty5():
    one = deck.read_undo("Deck", "Quebec"); save("Deck", "Quebec", {"s": "good"}); restore("Quebec", w / "aside"); noted = deck.read_undo("Deck", "Quebec"); shutil.rmtree(noted[0]); said = hush(deck.undo_last_restore, games["Quebec"], conf, plat, lambda t: True)
    return noted and said[0] == 1 and live("Deck", "Quebec") == {"s": "older"}, (noted, said)
check("35 the version UNDO needs is gone: it says so and does not take an older one", thirty5)
def thirty6():
    save("Deck", "Tango", {"s": "mine"}); played("Deck", "Tango"); restore("Tango", w / "aside"); snap = deck.find_last_prerestore(games["Tango"], st, plat, "Deck"); (snap / "PINNED.txt").write_text("label"); save("Deck", "Tango", {"s": "mine"}); restore("Tango", w / "aside"); hush(deck.undo_last_restore, games["Tango"], conf, plat, lambda t: True)
    return live("Deck", "Tango") == {"s": "mine"} and (snap / "PINNED.txt").exists(), live("Deck", "Tango")
check("36 a pinned version serves too, stays pinned, and its label never gets into the save", thirty6)
# ---------------------------------------------------------------- 328: the package
def build(**change):
    r = w / "build"; shutil.rmtree(r, ignore_errors=True); (r / "tools").mkdir(parents=True); shutil.copy2(Path(__file__).resolve().parent.parent / "tools" / "build_package.py", r / "tools")
    for n, t in {"savemanager.py": '__version__ = "9.0"\nPROGRAM_FILES = ["savemanager.py", "Guide.txt", "Nas.sh", "CHANGES.txt"]\nREQUIRED_FILES = ["savemanager.py"]\n', "Guide.txt": "x", "Nas.sh": "#!/bin/sh\n", "CHANGES.txt": "9.0\n", **change}.items():
        if t is not None: (r / n).write_bytes(t.encode())
    run = subprocess.run([sys.executable, "-B", "-I", str(r / "tools" / "build_package.py")], capture_output=True, text=True, timeout=60); return run.returncode, run.stdout + run.stderr, (r / "GameSaveManager-v9.0.zip").exists()
def thirty7(): a, b = build(**{"Guide.txt": None}), build(); return a[0] == 1 and "Guide.txt" in a[1] and not a[2] and b[0] == 0 and b[2], (a, b)
check("37 a package without one of the program files is not built", thirty7)
def thirty8(): a = build(**{"Nas.sh": "#!/bin/sh\r\n"}); return a[0] == 1 and "Nas.sh" in a[1] and "line endings" in a[1] and not a[2], a
check("38 nor one with a .sh file that has Windows line endings", thirty8)
# ---------------------------------------------------------------- 329: the question after a restore
def ask_restore(g, answer, pick="first", online=True):      # restores the save "first" with the normal menu's questions
    asked = []
    def ask(prompt):
        asked.append(prompt)
        if "restore point" in prompt:
            root = nas if online else w / "localDeck"; points = deck.collect_restore_points(games[g], [("Main", nas), ("Local", w / "localDeck")] if online else [("Local", w / "localDeck")])
            return str(1 + next(n for n, p in enumerate(points) if rd(Path(p["path"])) == {"s": pick}))
        return "YES" if "Type YES" in prompt else answer if "other devices" in prompt else ""
    with swapped(deck, ask=ask), contextlib.nullcontext() if online else without_nas("Deck"): out = hush(deck.cmd_restore, argparse.Namespace(game=g), conf, plat)[1]
    return out, [p for p in asked if "other devices" in p]
def two_backups(g): save("Deck", g, {"s": "first"}); played("Deck", g); save("Deck", g, {"s": "second"}); played("Deck", g); save("PC", g, {"s": "second"}); syncall("PC"); save("PC", g, {"s": "third"}); played("PC", g); syncall("Deck")
def thirty9():
    two_backups("Uniform"); out, asked = ask_restore("Uniform", "y"); early = cur("Uniform"); sync("Deck"); syncall("Deck"); syncall("PC")
    return len(asked) == 1 and early == {"s": "third"} and cur("Uniform") == live("PC", "Uniform") == live("Deck", "Uniform") == {"s": "first"} and {"s": "third"} in kept(folder(nas, "Uniform")) and "Uniform" not in deck.load_conflicts("Deck"), (asked, cur("Uniform"), live("PC", "Uniform"))
check("39 yes: the restored save goes to the NAS and the other device, the one that was there to Versions", thirty9)
def forty():
    two_backups("Victor"); out, asked = ask_restore("Victor", ""); later("Deck", "Victor", 3600); sync("Deck"); syncall("Deck"); played("Deck", "Victor"); syncall("PC"); waits = "Victor" in deck.waiting_conflicts("Deck"); stay = cur("Victor") == live("PC", "Victor") == {"s": "third"} and live("Deck", "Victor") == {"s": "first"}
    said = settle("Deck", "Victor", "mine"); sync("Deck"); syncall("PC"); return len(asked) == 1 and "NEEDS YOU" in out and waits and stay and said[1] == 1 and live("PC", "Victor") == {"s": "first"}, (asked, waits, stay, said, cur("Victor"))
check("40 no: it is not sent by anything, waits in NEEDS YOU, and can still be chosen there", forty)
def forty1():
    two_backups("Whiskey"); save("Deck", "Whiskey", {"s": "something"}); out, asked = ask_restore("Whiskey", "y", "third"); return not asked and "that is on the NAS" in out and "next backup will see" not in out and "Whiskey" not in deck.load_conflicts("Deck"), (out[-300:], asked)
check("41 the save that is on the NAS was restored: nothing to ask, and nothing untrue is said", forty1)
def forty2():
    two_backups("Xray"); base = deck.get_base("Deck", "Xray"); out, asked = ask_restore("Xray", "y", "first", False) if {"s": "first"} in kept(local("Deck", "Xray")) else ("no such version", []); same = deck.get_base("Deck", "Xray") == base; sync("Deck")
    return len(asked) == 1 and same and cur("Xray") == {"s": "first"}, (out[-200:], asked, same, cur("Xray"))
check("42 the NAS is away: asked as well, what was last in step is not forgotten, and yes is carried out later", forty2)
def forty3():
    text = "Restore complete: 1 file(s) copied.\nThe NAS holds another save of this game. Your other devices use that one.\n"; prompt = "Use the save you restored on your other devices too? [y/N]: "
    q = deck.read_question(prompt, text); answers = [deck.big_ask(prompt, text, lambda k=iter(keys): next(k, "back"), "RESTORE") for keys in (["back"], ["select"], ["up", "select"])]
    return [o[1] for o in q["options"]] == ["YES", "NO"] and answers == ["n", "n", "y"], (q["options"], answers)
check("43 with a controller: YES and NO as lines, it stands on NO, and B is no", lambda: hush(forty3)[0])
# ---------------------------------------------------------------- 330: Switch 2 title IDs
def forty4():
    two = [{"Name": "One", "SwitchTitleID": "0100C1F0051B6000"}, {"Name": "Two", "SwitchTitleID": "0400486024DEC000"}]; ask = lambda text: (deck.detect_game_from_command(text, two) or {}).get("Name")
    got = [ask(["emu", "/roms/Game [0400486024dec000][v0].nsp"]), ask("/roms/Game [0100C1F0051B6000].nsp"), ask("x 1230400486024DEC000"), ask("Game [0500486024DEC000].nsp")]
    return got == ["Two", "One", None, None], got
check("44 a launch knows a Switch 2 game by the title ID in its file name", forty4)
def forty5():
    for n in ("Switch - 0400486024DEC000", "Old name [0400486024DEC000]"): f = nas / n / "Current"; f.mkdir(parents=True); (f / "s").write_text("x"); (f.parent / "meta.json").write_text(json.dumps({"game": n, "digest": "d", "last_device": "PC"}))
    c = dict(conf, Games=[{"Name": "Switch - 0400486024DEC000", "SwitchTitleID": "0400486024DEC000", "SourceSteamDeck": fwd(w / "saveDeck" / "none")}])
    out = hush(deck.cmd_whereis, argparse.Namespace(game="0400486024DEC000"), c, plat)[1]; return "Old name [0400486024DEC000]" in out, out
check("45 the look at one game finds another NAS folder with the same Switch 2 code", forty5)
# ---------------------------------------------------------------- found by the reviewer
def forty6():
    g = MORE[0]; save("PC", g, {"s": "PC"}); played("PC", g); save("Deck", g, {"s": "Deck"}); real, go, end = shutil.copytree, threading.Event(), threading.Event()
    def slow(src, dst, *a, **k): go.wait(10); r = real(src, dst, *a, **k); end.set(); return r
    with swapped(shutil, copytree=slow): hush(deck.seed_before_backup, games[g], dict(st, NasPushSeconds=0.02), plat, nas, w / "localDeck")
    hush(deck.backup_game, games[g], st, plat, w / "localDeck", "Deck", False, True); go.set(); end.wait(10); [x.join(10) for x in threading.enumerate() if x.daemon and x is not threading.current_thread()]
    m = meta(local("Deck", g)); return m.get("last_device") == "Deck" and "seeded" not in m and rd(local("Deck", g) / "Current") == {"s": "Deck"}, m
check("46 the NAS's copy arrives after the backup is made: it does not take the place of its record", forty6)
def edit(dev, g, place, name, text, when=None): p = w / f"save{dev}" / g / place / name; p.parent.mkdir(parents=True, exist_ok=True); clock[0] += 100; p.write_text(text); os.utime(p, (when or clock[0],) * 2)
def forty7():
    g = "Card 1"; in_step(g); card_out(g); edit("Deck", g, "A", "s", "2"); played("Deck", g); edit("PC", g, "B", "t", "PC progress"); syncall("PC"); said = settle("PC", g, "nas"); have = live("PC", g); syncall("PC"); one = cur(g); syncall("PC")
    return have == {"A/s": "2", "B/t": "PC progress"} and one == cur(g) == {"Save/s": "2", "State/t": "PC progress"} and g not in pc.load_conflicts("PC"), (said, have, one)
check("47 progress in the place the other device lacks is kept here, and sent", forty7)
def card_story(g, other=True):                              # the Deck's card is out; the PC may play in that place; the card comes back
    in_step(g); card_out(g); edit("Deck", g, "A", "s", "2"); played("Deck", g); syncall("PC")
    if other: edit("PC", g, "B", "t", "2, new"); edit("PC", g, "A", "s", "3"); played("PC", g); save("PC", MORE[1], {"s": g}); played("PC", MORE[1])
    said = syncall("Deck"); between = live("Deck", g); edit("Deck", g, "B", "t", "1", 1_700_000_000); edit("Deck", g, "A", "s", "4"); return said, between, played("Deck", g)
def forty8():
    g = "Card 2"; said, between, how = card_story(g); waits = deck.waiting_conflicts("Deck").get(g, {}).get("why", ""); syncall("Deck"); sync("Deck"); syncall("PC"); there, on_pc = cur(g)["State/t"], live("PC", g)["B/t"]
    s = settle("Deck", g, "nas"); return between == {"A/s": "3"} and how[1] == "nas_changed" and "missing here" in waits and there == on_pc == "2, new" and s[1] == 1 and live("Deck", g)["B/t"] == "2, new", (between, how, waits, there, on_pc, s, live("Deck", g))
check("48 a card that comes back with an old save never goes over the newer one unasked", forty8)
def forty9():
    g = "Card 3"; card_story(g); s = settle("Deck", g, "mine"); sync("Deck"); one = cur(g); g2 = "Card 4"; how = card_story(g2, other=False)[2]
    return s[1] == 1 and one == {"Save/s": "4", "State/t": "1"} and {"Save/s": "3", "State/t": "2, new"} in kept(folder(nas, g)) and how[1] == "pushed" and cur(g2) == {"Save/s": "4", "State/t": "1"}, (s, one, how, cur(g2))
check("49 keeping the card's save works; and when nobody else played there, there is no question at all", forty9)
def fifty():
    a, b = MORE[2], MORE[3]
    for g in (a, b): save("PC", g, {"s": "1"}); played("PC", g); save("Deck", g, {"s": "1"})
    syncall("Deck")
    for g in (a, b): save("PC", g, {"s": "2"}); played("PC", g)
    real = deck.put_in_place                                # 15.9.5: was copy_atomic
    def broken(copy, target):
        if a in str(target) and "saveDeck" in str(target): raise OSError("the card is gone")
        return real(copy, target)
    with swapped(deck, put_in_place=broken): syncall("Deck")
    one = live("Deck", a), live("Deck", b); syncall("Deck"); return one == ({"s": "1"}, {"s": "2"}) and live("Deck", a) == {"s": "2"}, (one, live("Deck", a))
check("50 a fetch that fails does not end Sync all: the next game is fetched, this one the next time", fifty)
def fifty1():
    g = "Card 5"; in_step(g); card_out(g); got = []
    for n in "234": edit("Deck", g, "A", "s", n); played("Deck", g); syncall("PC"); got.append((live("PC", g), g in pc.load_conflicts("PC")))
    return got == [({"A/s": n, "B/t": "1"}, False) for n in "234"], got
check("51 every next save of a device that lacks one place is fetched, not only the first", fifty1)
def fifty2():
    g = MORE[4]; two_backups(g); ask_restore(g, ""); auto = dict(st, ConflictPolicy="AutoNewest"); go = hush(deck.pre_launch_check, games[g], auto, plat, "Deck")[0]; one = live("Deck", g)
    real = deck.load_config
    with swapped(deck, load_config=lambda: dict(real(), Settings=dict(real()["Settings"], ConflictPolicy="AutoNewest"))): syncall("Deck")
    return go and one == live("Deck", g) == {"s": "first"} and cur(g) == {"s": "third"} and g in deck.waiting_conflicts("Deck"), (one, live("Deck", g), cur(g))
check("52 a restore answered with no is not undone by the policy AutoNewest", fifty2)
def fifty3():
    g = MORE[5]; two_backups(g); ask_restore(g, ""); hush(deck.undo_last_restore, games[g], conf, plat, lambda t: True); gone = g not in deck.load_conflicts("Deck"); before_launch("Deck", g); save("Deck", g, {"s": "fourth"}); how = played("Deck", g)
    return gone and how[1] == "pushed" and cur(g) == {"s": "fourth"}, (gone, how, cur(g))
check("53 no, then UNDO, then play: the new save is sent", fifty3)
def fifty4():
    g = MORE[6]; two_saves(g, never=True); sync("Deck"); noted = g in deck.waiting_conflicts("Deck")
    with swapped(deck, prompt_choice=lambda *a: 1): before_launch("Deck", g)      # 16.0: the launch asks here as well (never in step), and this device's save is chosen
    played("Deck", g); later("Deck", g); hush(deck.push_to_nas, g, local("Deck", g), folder(nas, g), "Deck"); sent = cur(g); left = g in deck.load_conflicts("Deck")
    save("Deck", g, {"s": "offline"}); played("Deck", g, False); later("Deck", g, 3600); return noted and sent == {"s": "Deck progress"} and not left and g in look(), (noted, sent, left)
check("54 a conflict that is over is forgotten, and the sender sees the next backup", fifty4)
def fifty5():
    g = MORE[7]; save("Deck", g, {"s": "first"}); played("Deck", g); save("PC", g, {"s": "first"}); syncall("PC"); save("Deck", g, {"s": "unsent"}); played("Deck", g, False); out, asked = ask_restore(g, "y", "first", False)
    if not asked: deck.keep_mine("Deck", g)
    save("PC", g, {"s": "third"}); played("PC", g); state = analyzed("Deck", g); sync("Deck"); there = cur(g); waits = g in deck.waiting_conflicts("Deck"); s = settle("Deck", g, "mine"); sync("Deck")
    return state == "conflict" and live("Deck", g) == {"s": "first"} and there == {"s": "third"} and waits and s[1] == 1 and cur(g) == {"s": "first"} and {"s": "third"} in kept(folder(nas, g)), (state, there, waits, s, cur(g))
check("55 yes while the NAS was away, and another save came meanwhile: asked again, never replaced", fifty5)
def fifty6():
    g = MORE[8]; save("PC", g, {"s": "1"}); played("PC", g); save("Deck", g, {"s": "1"}); syncall("Deck"); m = pc.mark_busy(folder(nas, g), "PC"); save("Deck", g, {"s": "2"}); how = played("Deck", g)[1]; later("Deck", g); said = sync("Deck"); one = cur(g); m.unlink(); sync("Deck")
    return how == "busy" and one == {"s": "1"} and [l for l in said if g in l and "uploading" in l] and cur(g) == {"s": "2"}, (how, one, said)
check("56 another device is sending this game right now: this one waits instead of writing through it", fifty6)
def fifty7():
    g = MORE[9]; other = w / "saveDeck" / (g + " other"); two_saves(g); real = dict(games[g], SwitchCopies=[{"path": fwd(other), "emulator": "B"}]); held = dict(conf, Settings=dict(st, SwitchUnify=False), Games=[real])
    other.mkdir(); (other / "s").write_text("Deck progress"); os.utime(other / "s", (clock[0] + 500,) * 2); save("Deck", g, {"s": "PC progress"}); os.utime(other / "s", (clock[0] + 500,) * 2); hush(deck.cmd_sync, None, held, plat); waits = g in deck.waiting_conflicts("Deck"); asked = []
    said = hush(deck.settle_one, real, held, plat, lambda a, b: asked.append(1))[0]; hush(deck.cmd_sync, None, held, plat); return waits and len(asked) == 1 and cur(g) == {"s": "PC progress"}, (waits, asked, said, cur(g))
check("57 two emulators kept apart: the choice shows the one that was backed up, and nothing is sent without it", fifty7)
def fifty8():
    g = "Card 6"; in_step(g); shutil.rmtree(w / "saveDeck" / g); syncall("Deck"); one = live("Deck", g); return one == {"A/s": "1", "B/t": "1"}, one
check("58 a game that was removed here as a whole still comes back with both places", fifty8)
print("\n".join(res))
