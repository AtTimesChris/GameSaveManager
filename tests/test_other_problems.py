"""15.9.33 checks. What and why (made-up devices, saves and NAS in a temporary folder; nothing real is touched):
A half-made copy in another Switch emulator (TODO 343). Before a game starts, and after a backup, every emulator gets the newest save. When Steam's Exit game or a power cut stops that
after some files, the half-made copy has files as new as the real save; when its emulator stands first in Games.json it was taken as the save, sent to the NAS and copied over the whole one.
1     Cut off after the first file, both emulators read from Games.json as the program does: the whole save is still the one that counts, and the next look makes the other copy whole.
2     The same for a backup: the NAS gets the whole save, not a mixed one.
3     You played in the emulator with the half-made copy: that is newer work and counts.
4     An older version was put back by hand and the program was cut off before the other emulator got it: the version that you chose stays (the other copy has the newer date).
5     A copy that cannot be replaced (its file is open) keeps its note; when it can be replaced the note goes. Without trouble no note stays.
Each device shows the other's problems (TODO 349).
6     A save that could not be sent, one that waits for a choice, one that is only there and a watcher problem are in the Deck's list on the NAS, each once, with the time it began.
7     The PC reads it in the background and shows it in the main menu, in gaming mode's line, in Status and in the menu of the watcher's icon; nothing is counted as this device's problem.
8     When the Deck has put it right its list is empty and the PC shows nothing.
9     An unchanged list is not written again; a device without a list (an older version), a damaged list and a list of 60 days ago show nothing and stop nothing.
10    A NAS that does not answer: the start of the menu does not wait, and nothing is shown.
11    A backup that fails is remembered with its reason, and forgotten after the next good one.
Sync all (TODO 347).
12    A fetched save, and a linked program with newer work: Sync all says that this goes up at the next Sync, and the next one sends it. After an ordinary fetch it says nothing.
The list of games without a program name (TODO 350).
13    It names all of 14 games (it stopped at 12); an entry that is no game can be taken off it after a yes, stays in Games.json as it was, and is still backed up. Enter changes nothing.
14    Gaming mode: the first screen says how many problems the other device has, THE OTHER DEVICE shows them, and every line fits the window; without problems there is no such line.
Found by the attacker in the first form of this change, or before it:
15    The list reaches the NAS at the end of a real command, run as a program of its own (Python starts no threads at that moment, and the list was never sent).
16    A restore of an older version, or a fetch, that a power cut stops between two files, or right before the other emulator gets it: the next start finishes it with that save in both
      emulators. The half-filled folder had no longer the newest date, and the save that you replaced came back in both, without a question.
17    A linked program does not get a half-made copy, and all three are made whole after it.
18    A save with a date in the future (a clock that was ahead) and a copy that could not be replaced: what you play there now still counts as new.
19    The State folder cannot be written: the emulators are kept in step all the same.
20    The same with a Switch game whose linked program belongs to the emulator that is not the first one: since 16.0 that very Sync all sends the newer work itself (the entries of a linked game go
      together, instep.finish), so the sentence is not needed and not said."""
import argparse, contextlib, io, json, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh, next_second
from datetime import datetime, timedelta
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work).resolve(); nas = w / "nas"; (nas / "_GameSaveManager").mkdir(parents=True); res = []; D = {}
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:700]}")
def check(name, test):
    try: report(name, *test())
    except Exception as error: report(name, False, f"{type(error).__name__}: {error}")
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep
fwd = lambda p: str(p).replace("\\", "/"); LINK = "Linked"; NAMES = ["Alpha", "Bravo", "Charlie", LINK] + [f"Plain{i:02}" for i in range(11)]
IDS = [f"0100000000{i}0A000"[:16].ljust(16, "0") for i in range(1, 6)]
emu = lambda dev, which: w / f"emu{dev}" / which / "save"; live = lambda dev, n: w / f"save{dev}" / n; second = lambda dev: w / f"second{dev}" / "save"
for dev, plat in (("PC", "Windows"), ("Deck", "SteamDeck")):
    d = w / dev; shutil.copytree(progdir, d); (w / f"local{dev}").mkdir(); key = "" if plat == "Windows" else plat; second(dev).parent.mkdir(parents=True)
    for which in ("One", "Two"): emu(dev, which).mkdir(parents=True)
    games = [{"Name": n, "Source" + key: fwd(live(dev, n))} for n in NAMES] + [{"Name": which, "SwitchEmulator": which, "SwitchSource" + key: fwd(emu(dev, which)), "Process": which.lower()} for which in ("One", "Two")]
    groups = [{"Name": LINK, "Copies": [{"Name": "First", "Path" + key: fwd(live(dev, LINK)), "Process": ["fzfirst"]}, {"Name": "Second", "Path" + key: fwd(second(dev)), "Process": ["fzsecond"]}]}]
    conf = {"Settings": {"SharedConfig": False, "DeviceName": dev, "ConflictPolicy": "Ask", "BackupRoots": {plat: fwd(nas)}, "FallbackRoots": {plat: fwd(w / f"local{dev}")}, "StepGroups": groups}, "Games": games}
    (d / "Games.json").write_text(json.dumps(conf)); s = load(d, "toth" + dev); quiet(s); s.make_windows_shortcut = lambda *a: None; s.prompt_choice = lambda *a: None; s.ask = lambda *a: ""; s.launched_by_steam = lambda: False
    s.process_running_any = lambda names: False; s.SHARED["platform"] = plat; D[dev] = (s, plat)
sm, P = D["PC"]; deck, Q = D["Deck"]; clock = [time.time() - 90000]; sys.path.insert(0, str(w / "PC")); import instep, pcwatch
try: import otherdevices
except ImportError: otherdevices = None                     # 15.9.32: every check of it fails then
def hush(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()): r = f(*a, **k)
    return r, out.getvalue()
def play(folder, text, names=("a.sav", "b.sav", "c.sav")):
    clock[0] += 100
    for f in names: folder.mkdir(parents=True, exist_ok=True); (folder / f).write_text(f"{text} {f}"); os.utime(folder / f, (clock[0],) * 2)
word = lambda p: "/".join(sorted({q.read_text().split()[0] for q in Path(p).rglob("*.sav")})) if Path(p).exists() else None
conf = lambda dev="PC": D[dev][0].expand_games(D[dev][0].load_config(), D[dev][1]); game = lambda n, dev="PC": next(g for g in conf(dev)["Games"] if n in g["Name"])
def syncall(dev): s, p = D[dev]; next_second(); r = hush(s.cmd_syncall, argparse.Namespace(yes=True, only="", skip="", preview=False), conf(dev), p); quiet(s); return r
def after(dev, n): s, p = D[dev]; next_second(); return hush(s.post_game_backup, game(n, dev), conf(dev)["Settings"], p, dev)[0]
def sync_log(dev, f):
    """What the program says while f runs."""
    import logging
    s, said = D[dev][0], []; h = logging.Handler(); h.emit = lambda r: said.append(r.getMessage()); real = s.setup_logging
    def again(*a, **k): real(*a, **k); s.log.addHandler(h)
    s.setup_logging = again
    try: f()
    finally: s.setup_logging = real; s.log.removeHandler(h); quiet(s)
    return "\n".join(said)
class Cut(BaseException): pass
def cut_after(files, f):
    """f, stopped like a power cut when this many files were copied into the emulators' folders."""
    real, count = sm.copy_atomic, [0]
    def one(src, dst, *a, **k):
        if "emuPC" in str(dst):
            if count[0] >= files: raise Cut()
            count[0] += 1
        return real(src, dst, *a, **k)
    sm.copy_atomic = one
    try: hush(f); return False
    except Cut: return True
    finally:
        sm.copy_atomic = real
        getattr(sm, "let_go", lambda *a: None)("backup")
unify = lambda t, **k: sm.keep_copies_in_step(game(t), conf()["Settings"], P, "PC", nas, **k)
notes = lambda t: sorted(p.name for p in (w / "PC" / "State").glob("half-copy-*") if t in p.name)
def half(t, word_two="new"):
    """'old' in both emulators, then `word_two` is played in the second one, and the copying to the first stops after one file."""
    for which in ("One", "Two"): play(emu("PC", which) / t, "old")
    play(emu("PC", "Two") / t, word_two); return cut_after(1, lambda: unify(t))
def t1():
    t = IDS[0]; cut = half(t); mixed = word(emu("PC", "One") / t); chosen = game(t)["Source"], sm.newest_switch_copy(game(t), P)["Source"]; note = notes(t); hush(unify, t)
    return cut and mixed == "new/old" and all("Two" in c for c in chosen) and len(note) == 1 and (word(emu("PC", "One") / t), word(emu("PC", "Two") / t)) == ("new", "new") and not notes(t), (cut, mixed, chosen, note, word(emu("PC", "One") / t), word(emu("PC", "Two") / t))
check("1 a copy that was cut off is not the newest save, and is made whole", t1)
def t2():
    t = IDS[1]; cut = half(t); r = after("PC", t); there = word(sm.game_dir(nas, game(t)["Name"]) / "Current"); return cut and r[1] == "pushed" and there == "new" and word(emu("PC", "Two") / t) == "new", (cut, r, there)
check("2 the NAS gets the whole save", t2)
def t3():
    t = IDS[2]; cut = half(t); play(emu("PC", "One") / t, "played"); chosen = game(t)["Source"]; hush(unify, t); return cut and "One" in chosen and word(emu("PC", "Two") / t) == "played" and not notes(t), (cut, chosen, word(emu("PC", "Two") / t), notes(t))
check("3 played there since: that is the newest save", t3)
def t4():
    t = IDS[3]
    for which in ("One", "Two"): play(emu("PC", which) / t, "old")
    old = {p.name: (p.read_text(), p.stat().st_mtime) for p in (emu("PC", "One") / t).iterdir()}
    for which in ("One", "Two"): play(emu("PC", which) / t, "new")
    for n, (text, when) in old.items(): p = emu("PC", "One") / t / n; p.write_text(text); os.utime(p, (when,) * 2)      # "old" put back in the first one
    g = dict(game(t)); one, two = fwd(emu("PC", "One") / t), fwd(emu("PC", "Two") / t); g.update(Source=one, SwitchCopies=[{"path": two, "emulator": "Two"}])
    cut = cut_after(0, lambda: sm.keep_copies_in_step(g, conf()["Settings"], P, "PC", nas, restored=True)); chosen = game(t)["Source"]; hush(unify, t)
    return cut and "One" in chosen and (word(one), word(two)) == ("old", "old"), (cut, chosen, word(one), word(two))
check("4 a version that you put back stays when the copying was cut off", t4)
def t5():
    t = IDS[4]
    for which in ("One", "Two"): play(emu("PC", which) / t, "old")
    play(emu("PC", "Two") / t, "new"); real = sm.copy_atomic
    def refuse(src, dst, *a, **k):
        if "emuPC" in str(dst): raise PermissionError("in use")
        return real(src, dst, *a, **k)
    sm.copy_atomic = refuse
    try: hush(unify, t)
    finally: sm.copy_atomic = real
    first = notes(t); hush(unify, t); second_ = notes(t); play(emu("PC", "One") / t, "more"); hush(unify, t)
    return len(first) == 1 and not second_ and not notes(t) and word(emu("PC", "Two") / t) == "more", (first, second_, notes(t))
check("5 the note stays as long as the copy is not made, and no longer", t5)
# ---------------------------------------------------------------- the other device's problems
listed = lambda: json.loads((sm.nas_dir(nas, sm.NAS_SETTINGS) / "Deck" / "problems.json").read_text(encoding="utf-8"))
leave = lambda dev: hush(D[dev][0].push_logs, conf(dev)["Settings"], D[dev][1], conf(dev))
def look():
    otherdevices.SEEN["lists"] = []; thread = otherdevices.look_at_others(sm, conf(), P); thread.join(20) if thread else None; return otherdevices.lines()
def t6():
    for n in ("Alpha", "Bravo", "Charlie"): play(live("Deck", n), "one"); after("Deck", n)
    marker = w / "localDeck" / "Alpha" / deck.PUSH_MARKER; marker.write_text("x"); real = deck.renew_before_sending; deck.renew_before_sending = lambda *a: None
    try: hush(deck.cmd_sync, None, conf("Deck"), Q)
    finally: deck.renew_before_sending = real; quiet(deck)
    deck.note_conflict("Deck", "Bravo", "both devices changed it"); play(live("Deck", "Charlie"), "two"); next_second(); hush(deck.backup_game, game("Charlie", "Deck"), conf("Deck")["Settings"], Q, w / "localDeck", "Deck", False, True)
    pcwatch.write_problems(deck, "Deck", {"instep Linked": {"text": "Linked could not be copied", "when": "2026-12-01T10:00:00"}})
    leave("Deck"); found = [e["text"] for e in listed()["problems"]]; since = [e["since"] for e in listed()["problems"]]
    return len(found) == 4 and sum("Alpha was not sent (its last local backup stopped halfway" in t for t in found) == 1 and any("Bravo" in t and "choice" in t for t in found) and any("Charlie" in t and "only on that device" in t for t in found) \
        and "Linked could not be copied" in found[0] and all(since), (found, since)
check("6 the Deck's list holds each problem once", t6)
def t7():
    said = look(); menu = sm.menu_needs(conf(), P, {}, {}); short = sm.other_device_problems(short=True); status = hush(sm.cmd_status, argparse.Namespace(json=False), conf(), P)[1]; quiet(sm)
    tray = pcwatch.Tray(sm, "PC"); watcher = pcwatch.Watcher(sm, P, running=lambda: ({}, set()), command=lambda *a: 0, notice=lambda *a: None); watcher.other_devices(nas); tray.others = watcher.others; icon = [t for n, t in tray.menu_lines("x") if "Deck" in t]
    return len(said) == 4 and all(l.startswith("Deck: ") for l in said) and menu[0] in (" Everything OK on this device",) and sum("Deck: Alpha" in l for l in menu) == 1 and short == "Deck: 4 problems" and "Deck: Alpha was not sent" in status \
        and len(icon) == 4 and tray.menu_lines("x")[-3][0] == 4, (said, menu, short, icon, [l for l in status.split("\n") if "Deck" in l])
check("7 the PC shows them in the menus, Status and the icon", t7)
def t8():
    (w / "localDeck" / "Alpha" / deck.PUSH_MARKER).unlink(missing_ok=True); deck.note_conflict("Deck", "Bravo", None); pcwatch.write_problems(deck, "Deck", {}); syncall("Deck"); leave("Deck"); return listed()["problems"] == [] and look() == [] and sm.menu_needs(conf(), P, {}, {}) == [" Everything OK"], (listed(), look(), sm.menu_needs(conf(), P, {}, {}))
check("8 put right there: nothing is shown any more", t8)
def t9():
    f = sm.nas_dir(nas, sm.NAS_SETTINGS) / "Deck" / "problems.json"; before = f.stat().st_mtime_ns; leave("Deck"); same = f.stat().st_mtime_ns == before; said = []
    for text in (None, "{half", "[]", json.dumps({"problems": "x"}), json.dumps({"problems": [1, {"text": "old one", "since": "?"}], "when": (datetime.now() - timedelta(days=61)).isoformat()})):
        f.unlink(missing_ok=True) if text is None else f.write_text(text); said.append(look())
    f.write_text(json.dumps({"problems": [1, {"text": "a fresh one", "since": "?"}], "when": datetime.now().isoformat()})); one = look(); f.unlink(); (w / "Deck" / "State" / "Deck-problems-sent.json").unlink()
    return same and said == [[]] * 5 and one == ["Deck: a fresh one"], (same, said, one)
check("9 no needless writing; an unreadable or old list stops nothing", t9)
def t10():
    otherdevices.SEEN["lists"] = []; real = sm.reachable; sm.reachable = lambda *a: time.sleep(3) or False
    try: start = time.time(); thread = otherdevices.look_at_others(sm, conf_, P); took = time.time() - start; thread.join(10)
    finally: sm.reachable = real
    return took < 1 and otherdevices.lines() == [], (round(took, 2), otherdevices.lines())
conf_ = conf(); check("10 a NAS that does not answer is not waited for", t10)
def t11():
    real = sm.backup_one_game; play(live("PC", "Alpha"), "x"); g, st = game("Alpha"), conf()["Settings"]
    def fail(*a, **k): raise PermissionError("the file is in use")
    sm.backup_one_game = fail
    try: hush(sm.backup_game, g, st, P, w / "localPC", "PC", False, True); raised = False
    except PermissionError: raised = True
    finally: sm.backup_one_game = real
    had = [e["text"] for e in otherdevices.own_problems(sm, conf(), P)]; after("PC", "Alpha"); return raised and any("Alpha could not be backed up (the file is in use)" in t for t in had) and not any("could not be" in e["text"] for e in otherdevices.own_problems(sm, conf(), P)), (raised, had, otherdevices.own_problems(sm, conf(), P))
check("11 a failed backup is remembered until a good one", t11)
def t12():
    said = lambda t: "It goes up at the next Sync all" in t; play(live("PC", LINK), "one"); sm.step_now(conf()["Settings"], P, "test"); after("PC", LINK); syncall("Deck"); play(live("PC", LINK), "two"); sm.step_now(conf()["Settings"], P, "test"); after("PC", LINK)
    plain = sync_log("Deck", lambda: syncall("Deck")); a = word(live("Deck", LINK)); play(live("PC", LINK), "three"); sm.step_now(conf()["Settings"], P, "test"); after("PC", LINK)
    real = deck.do_pull
    def pull(g, *r):                                        # played in the linked program, on the very save that is fetched now (random days `steps`, world 16095)
        if g["Name"] == LINK: play(second("Deck"), "newer"); state = instep.load_state(deck, "Deck"); state["groups"][LINK]["digest"] = instep.look(deck, {"path": live("PC", LINK)}, [])["digest"]; instep.save_state(deck, "Deck", state)
        return real(g, *r)
    deck.do_pull = pull
    try: linked = sync_log("Deck", lambda: syncall("Deck"))
    finally: deck.do_pull = real
    now = word(live("Deck", LINK)); there = word(nas / LINK / "Current"); syncall("Deck")
    return a == "two" and not said(plain) and said(linked) and LINK in linked and now == "newer" and there == "three" and word(nas / LINK / "Current") == "newer", (a, said(plain), said(linked), now, there, word(nas / LINK / "Current"))
check("12 newer work of a linked program after a fetch is told", t12)
def t13():
    for n in NAMES: play(live("PC", n), "x") if not live("PC", n).exists() else None
    pcwatch.name_ideas = lambda sm_, c, p, watcher, data, names: {n: {} for n in names}; before = (w / "PC" / "Games.json").read_bytes(); sm.ask = lambda *a: ""; _, out = hush(pcwatch.add_names, sm, conf(), P); same = (w / "PC" / "Games.json").read_bytes() == before
    number = next(line.split()[0] for line in out.split("\n") if "Plain07" in line); answers = iter([number, "y"]); sm.ask = lambda *a: next(answers, ""); c = conf(); _, said = hush(pcwatch.add_names, sm, c, P); sm.ask = lambda *a: ""
    left = pcwatch.not_watched(pcwatch.Watcher(sm, P)); raw = json.loads((w / "PC" / "Games.json").read_text(encoding="utf-8-sig")); r = after("PC", "Plain07")
    return all(n in out for n in NAMES if n != LINK) and len(NAMES) - 1 > 12 and same and "Plain07" not in left and "Plain08" in left and raw["Settings"]["NoProgram"] == ["Plain07"] and next(g for g in raw["Games"] if g["Name"] == "Plain07") == json.loads(before)["Games"][NAMES.index("Plain07")] and "Done: 1" in said and "Nothing was changed" not in said \
        and r[0] == "backed_up", (same, left, raw["Settings"].get("NoProgram"), said[-300:], r)
check("13 the whole list, and an entry that is no game", t13)
def t14():
    f = sm.nas_dir(nas, sm.NAS_SETTINGS) / "Deck" / "problems.json"; long = "Switch - The Legend of Zelda: Echoes of Wisdom (a very long name for a game) was not sent (its last local backup stopped halfway)"
    f.write_text(json.dumps({"problems": [{"text": long, "since": "2026-12-01T10:00:00"}, {"text": "Bravo waits", "since": ""}], "when": datetime.now().isoformat()})); look(); sm.big_screen_size = lambda: (88, 30)
    _, out = hush(sm.big_menu, conf(), P, keys=["pick:THE OTHER DEVICE", "back", "back"]); otherdevices.SEEN["lists"] = []; _, none = hush(sm.big_menu, conf(), P, keys=["back"])
    import re; out, none = (re.sub(r"\x1b\[[?0-9;]*[A-Za-z]", "", x.replace("\x1b[H", "\n")) for x in (out, none)); flat = " ".join(out.split()); wide = [line for line in out.split("\n") if len(line) > 88]
    return "Deck: 2 problems: see THE OTHER DEVICE." in flat and "Echoes of Wisdom" in out and "Bravo waits" in out and "stopped halfway)" in flat and not wide and "THE OTHER DEVICE" not in none and "GAMES  >" in none, (wide[:2], out[-1500:])
check("14 gaming mode says it and shows it", t14)
def t15():
    import subprocess
    f = sm.nas_dir(nas, sm.NAS_SETTINGS) / "PC" / "problems.json"; f.unlink(missing_ok=True); (w / "PC" / "State" / "PC-problems-sent.json").unlink(missing_ok=True); sm.note_conflict("PC", "Bravo", "both devices changed it")
    p = subprocess.run([sys.executable, "-B", str(w / "PC" / "savemanager.py"), "--os", P, "status"], cwd=w / "PC", capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=90, encoding="utf-8", errors="replace"); sm.note_conflict("PC", "Bravo", None)
    return p.returncode == 0 and f.is_file() and "Bravo" in f.read_text(encoding="utf-8"), (p.returncode, f.is_file(), p.stderr[-300:])
check("15 a real command sends the list", t15)
now = time.time(); DAY = 86400; both = lambda t: (word(emu("PC", "One") / t), word(emu("PC", "Two") / t))
def dated(folder, text, when, step=0):
    shutil.rmtree(folder, ignore_errors=True); folder.mkdir(parents=True)
    for i, n in enumerate(("a.sav", "b.sav", "c.sav")): (folder / n).write_text(f"{text} {n}"); os.utime(folder / n, (when - i * step,) * 2)
def put(t, by_hand, at):
    """An older save is put in place; the power goes after `at` files (9 = after the last one)."""
    for which in ("One", "Two"): dated(emu("PC", which) / t, "march", now - 2 * DAY, DAY / 4)
    after("PC", t); g = game(t); st = conf()["Settings"]; ss = sm.get_save_set(g, st, P); old = w / "older" / t; dated(old, "january", now - 30 * DAY); files, dest = sm.list_files(old, [], []), ss.files([], [])
    real, tree, end, count = sm.put_in_place, sm.shutil.rmtree, sm.after_put, [0]
    def one(a, b):
        if count[0] >= at: raise Cut()
        count[0] += 1; return real(a, b)
    def stop(*a, **k): raise Cut()
    sm.put_in_place = one; sm.after_put = stop; sm.shutil.rmtree = lambda p, *a, **k: None if "gsm-" in str(p) else tree(p, *a, **k)      # a power cut runs no "finally"
    try: hush(sm.apply_restore, g, st, P, "PC", ss, files, dest, sm.describe_restore(files, dest), True, by_hand=by_hand); cut = False
    except Cut: cut = True
    finally: sm.put_in_place, sm.shutil.rmtree, sm.after_put = real, tree, end; sm.let_go("backup")
    done = hush(sm.finish_half_way, conf(), P)[0]; quiet(sm); return cut and len(done) == 1 and both(t) == ("january", "january") and not list((w / "PC" / "State").glob("*-halfway-*")), (cut, done, both(t))
def t16():
    cases = [put(f"010000000060{i}000", by_hand, at) for i, (by_hand, at) in enumerate(((True, 1), (True, 2), (False, 1), (True, 9)))]; return all(ok for ok, _ in cases), cases
check("16 a restore that was cut off ends with the save that you chose", t16)
def linked(t, dev="PC"):
    """The second emulator and a recomp are linked."""
    book = w / dev / "Games.json"; data = json.loads(book.read_text(encoding="utf-8-sig")); key = "" if dev == "PC" else "SteamDeck"; place = w / f"recomp{dev}" / t / "save"; place.parent.mkdir(parents=True, exist_ok=True)
    data["Settings"]["StepGroups"].append({"Name": f"Link {t}", "SwitchTitle": t, "Copies": [{"Name": "Emu", "Path" + key: fwd(emu(dev, "Two") / t), "Process": ["fze"]}, {"Name": "Recomp", "Path" + key: fwd(place), "Process": ["fzr"]}]}); book.write_text(json.dumps(data), encoding="utf-8"); return place
step = lambda dev="PC": hush(D[dev][0].step_now, conf(dev)["Settings"], D[dev][1], "test")
def t17():
    t = "0100000000701000"; place = linked(t)
    for which in ("One", "Two"): dated(emu("PC", which) / t, "old", now - 5 * DAY)
    step(); a = word(place); dated(emu("PC", "One") / t, "new", now - DAY); cut = cut_after(1, lambda: unify(t)); mixed = both(t); step(); b = word(place); hush(unify, t); step(); return a == "old" and cut and mixed == ("new", "new/old") and b == "old" and both(t) + (word(place),) == ("new",) * 3, (a, cut, mixed, b, both(t), word(place))
check("17 a linked program gets no half-made copy", t17)
def t18():
    t = "0100000000801000"
    for which in ("One", "Two"): dated(emu("PC", which) / t, "ahead", now + 300 * DAY)
    after("PC", t); dated(emu("PC", "One") / t, "restored", now - 30 * DAY); g = dict(game(t)); g.update(Source=fwd(emu("PC", "One") / t), SwitchCopies=[{"path": fwd(emu("PC", "Two") / t), "emulator": "Two"}]); real = sm.copy_atomic
    def refuse(src, dst, *a, **k):
        if "emuPC" in str(dst): raise PermissionError("in use")
        return real(src, dst, *a, **k)
    sm.copy_atomic = refuse
    try: hush(sm.keep_copies_in_step, g, conf()["Settings"], P, "PC", nas, restored=True)
    finally: sm.copy_atomic = real
    first = "One" in game(t)["Source"]; dated(emu("PC", "Two") / t, "played", now); chosen = game(t)["Source"]; hush(unify, t); return first and "Two" in chosen and both(t) == ("played", "played"), (first, chosen, both(t))
check("18 a clock that was ahead does not hide what you play now", t18)
def t19():
    t = "0100000000901000"; dated(emu("PC", "One") / t, "old", now - DAY); dated(emu("PC", "Two") / t, "new", now - 50); real = sm.write_json_atomic
    def refuse(path, *a, **k):
        if "half-copy" in str(path): raise PermissionError("State")
        return real(path, *a, **k)
    sm.write_json_atomic = refuse
    try: hush(unify, t)
    finally: sm.write_json_atomic = real
    return both(t) == ("new", "new"), both(t)
check("19 a State folder that cannot be written stops nothing", t19)
def t20():
    t = "0100000000A01000"; [linked(t, d) for d in D]
    for d in D: dated(emu(d, "Two") / t, "one", now - 5000); step(d)
    after("PC", t); syncall("Deck"); step("Deck"); next_second(); dated(emu("PC", "Two") / t, "two", now - 3000); step(); after("PC", t); plain = sync_log("Deck", lambda: syncall("Deck")); a = word(emu("Deck", "Two") / t)
    next_second(); dated(emu("PC", "Two") / t, "three", now - 2000); step(); after("PC", t); real = deck.do_pull
    def pull(g, *r):
        if t in g["Name"]: dated(w / "recompDeck" / t / "save", "newer", now - 1000); state = instep.load_state(deck, "Deck"); state["groups"][f"Link {t}"]["digest"] = instep.look(deck, {"path": emu("PC", "Two") / t}, [])["digest"]; instep.save_state(deck, "Deck", state)
        return real(g, *r)
    deck.do_pull = pull
    try: said = sync_log("Deck", lambda: syncall("Deck"))
    finally: deck.do_pull = real
    here = lambda s: any("linked program here" in l and t in l for l in s.split("\n")); there = word(sm.game_dir(nas, game(t)["Name"]) / "Current"); return a == "two" and not here(plain) and not here(said) and there == "newer", (a, here(plain), here(said), there)
check("20 newer work in the program of a Switch game: this Sync all sends it", t20)
print("\n".join(res))
