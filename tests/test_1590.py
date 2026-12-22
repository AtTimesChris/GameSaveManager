"""15.9.0 checks. What and why (two made-up devices, PC and Deck, one made-up NAS; no real save is touched). Each one failed on 15.8.1.
1-7   An upload or a first backup that is cut off (NAS gone, power cut) leaves half a save without a record. It counted as a real save, was
      fetched by the other device, or let the next backup replace the other device's save without asking. It must count for nothing, be made
      whole by the next backup or Sync, and a real backup from before version 14 (no record either) must still be adopted.
8     A file over 16 MB that the game writes during the copy: the record must describe what is in the backup, not the save of later.
9-13  Two programs that send the same game: each copy has a temporary name of its own, a launch waits only shortly for the other one and
      then goes on without sending, and no turn is held once the game runs."""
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
SWITCH = ["Switch - Ape", "Switch - Bee", "Switch - Cat", "Switch - Dog", "Switch - Elk"]
for dev, plat in (("Deck", "SteamDeck"), ("PC", "Windows")):
    d = w / dev; shutil.copytree(progdir, d); (w / f"local{dev}").mkdir()
    (d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False, "DeviceName": dev, "KeepInStep": False, "BackupRoots": {plat: fwd(nas)},
        "FallbackRoots": {plat: fwd(w / f"local{dev}")}}, "Games": [{"Name": n, "Source": fwd(w / "savePC" / n), "SourceSteamDeck": fwd(w / "saveDeck" / n)}
        for n in NAMES + SWITCH] + [{"Name": n, "Locations": [{"Type": "Save", "Source": fwd(w / "savePC" / n / "A"), "SourceSteamDeck": fwd(w / "saveDeck" / n / "A")},
        {"Type": "State", "Source": fwd(w / "savePC" / n / "B"), "SourceSteamDeck": fwd(w / "saveDeck" / n / "B")}]} for n in ("Two places", "Two again")]}))
    sm = load(d, "t1590" + dev); quiet(sm); sm.make_stamp = stamp; c = sm.load_config(); D[dev] = (sm, plat, c, c["Settings"], {g["Name"]: g for g in c["Games"]})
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
print("\n".join(res))
