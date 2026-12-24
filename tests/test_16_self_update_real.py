"""16.0 checks: `upgrade --auto`, the installation that the Deck's watcher asks for, really done: a process of its own, on a made-up Deck, NAS and version 99.0 in temporary folders.
What and why: nobody sees what goes wrong, so either the whole new version is there and works, or the old one is there as it was, and never a third thing.
1     The whole chain: the watcher finds 99.0, the installation runs, every file is 99.0, your settings are kept, the old version is kept, no question was asked; the new version starts, and its
      first round makes the update count.
2     Nothing to do: the same or an older version, no package named, on the PC: code 1, no file changed.
3     A 99.0 that is in order as files but stops at its start; one that names another version; one that hangs: found out in a copy. No program file is touched and nothing is kept as "old version".
4     A 99.0 that starts in the copy and not in its place: the version from before is back, whole.
5     The same, and the old one cannot be put back (a full disk): code 5. The watcher in memory is the only thing that still works: it goes on, says so, and puts the old version back when it can.
6     A 99.0 whose watcher stops each time it is started: the third start puts the old version back and asks to be started again (code 75); the old version then runs, says it once, and does not take 99.0 again.
7     A game or a menu was opened after the watcher's question: code 4, no file changed, nothing kept. Without a list of programs (the real one of this PC) the same.
8     A damaged package; the NAS gone while the package is read, or after it was checked: code 1, no file changed, nothing kept, and later it works. A NAS that hangs: after ten minutes "not now",
      for the watcher sees no game close meanwhile.
9     Two at the same moment: one installs, the other changes nothing; the kept version is the old one.
10    A backup is running: code 4.
11    A slow start (the time runs out) in its place does not send a good version back.
12    Upgrade by hand asks as before, also with the setting on, and installs what the watcher leaves alone."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from update_lab import *
def same(d, before): now = files(d); return [n for n in set(before) | set(now) if before.get(n) != now.get(n)]
def t1():
    d, nas = deck("one"); out = []
    def install(*words): r = auto(d, words[2]); out.append((r.returncode, r.stdout[-300:] + r.stderr[-300:], "ASKED" in r.stdout)); return r.returncode
    old = files(d); x = watcher(d, "one", install); done = x.go(420); a = version(d), whole(d, new), state(d, "trial").get("version"), state(d, "skipped"), (d / "NasMount.sh").read_text(); k = kept(d); back = [n for n in old if (d / "Backups" / "Program versions" / k[0] / n).read_bytes() != old[n]] if k else "none"
    s = begin(d); starts = state(d, "trial").get("starts"); y = watcher(d, "oneb"); y.go(60); last = state(d, "trial"), y.notices, [h for h in y.history if "works" in h]; again = begin(d).returncode
    return done is False and out[0][0] == 0 and not out[0][2] and a[:4] == ("99.0", [], "99.0", {}) and '"1.2.3.4"' in a[4] and "echo new" in a[4] and back == [] and s.returncode == 0 and starts == 1 and last[0] == {} and len(last[1]) == len(last[2]) == 1 and again == 0 and version(d) == "99.0", (done, out, a, k, back, s.returncode, s.stdout[-200:] + s.stderr[-300:], starts, last, again)
def t2():
    d, nas = deck("two"); old = files(d); name = package(f"{VERSION}-same"); out = [auto(d, z).returncode for z in (name, package("15.0-older"))]; r = run(d / "savemanager.py", "--os", "SteamDeck", "upgrade", "--auto"), run(d / "savemanager.py", "--os", "Windows", "upgrade", "--auto", PACKAGE)
    return out == [1, 1] and [q.returncode for q in r] == [1, 1] and "for the Deck's watcher" in r[1].stdout and not same(d, old) and not kept(d), (out, [(q.returncode, q.stdout[-200:], q.stderr[-200:]) for q in r], same(d, old))
def t3():
    out = {}; at = 'start = "x"'
    for tag, do in (("stops", lambda s: s.replace("\ndef main():\n", "\ndef main():\n    raise RuntimeError('not on this Python')\n", 1)), ("other", lambda s: s.replace('print("Game Save Manager", __version__)', 'print("Game Save Manager", "98.9")', 1)), ("hangs", lambda s: s.replace("\ndef main():\n", "\ndef main():\n    time.sleep(40)\n", 1))):
        z = package("99.0-" + tag, savemanager=do); d, nas = deck("three" + tag, z); old = files(d); r = auto(d, z, "quick" if tag == "hangs" else "free"); out[tag] = r.returncode, same(d, old), kept(d), state(d, "trial"), state(d, "skipped").get("version"), state(d, "skipped").get("why"), r.stdout[-200:]
    return all(v[1:4] == ([], [], {}) for v in out.values()) and [v[0] for v in out.values()] == [3, 3, 1] and [v[4] for v in out.values()] == ["99.0", "99.0", None] and "not on this Python" in out["stops"][5], out
BAD_HERE = lambda s: s.replace("\ndef main():\n", "\ndef main():\n    if (SCRIPT_DIR / 'Backups' / 'Program versions').exists(): sys.exit('only here')\n", 1)
def t4():
    z = package("99.0-here", savemanager=BAD_HERE); d, nas = deck("four", z); old = files(d); r = auto(d, z); first = r.returncode, same(d, old), version(d), state(d, "trial"), state(d, "skipped"), (d / "zz_new.py").exists(); s = begin(d)
    return first[0] == 3 and [n for n in first[1] if n != "zz_new.py"] == [] and first[2] == VERSION and first[3] == {} and first[4].get("failed") and "only here" in first[4]["why"] and s.returncode == 0 and "UPGRADE" not in s.stdout, (first, r.stdout[-300:], s.returncode, s.stderr[-200:])
def t5():
    z = package("99.0-stuck", savemanager=BAD_HERE); d, nas = deck("five", z); old = files(d); x = watcher(d, "five", lambda *words: auto(d, words[2], "stuck").returncode); go = x.go(420); bad = version(d); said = problems(d); note = state(d, "trial").get("version"); real, x.sm.roll_back = x.sm.roll_back, lambda *a: 1; more = x.go(HOUR); still = version(d); x.sm.roll_back = real
    with contextlib.redirect_stdout(io.StringIO()): end = x.go(HOUR)      # the files changed again, so in the end it starts again, as the old version
    return go and more and len(x.asked()) == 1 and bad.startswith("DOES NOT") and still == bad and "could not be put back yet" in said.get("update", "") and note == "99.0" and version(d) == VERSION and same(d, old) in ([], ["zz_new.py"]) and state(d, "trial") == {} and "It went back to" in problems(d)["update"], (go, more, end, bad, still, x.asked(), said, note, same(d, old), problems(d))
def t6():
    z = package("99.0-watcher", pcwatch=lambda s: s.replace("\ndef run(sm, config, platform, args):\n", "\ndef run(sm, config, platform, args):\n    if getattr(args, 'auto', False): raise RuntimeError('no watcher')\n", 1)); d, nas = deck("six", z); old = files(d); r = auto(d, z); made = r.returncode, version(d)
    codes = [begin(d).returncode for _ in range(3)]; after = version(d), [n for n in same(d, old) if n != "zz_new.py"], state(d, "trial"), state(d, "skipped").get("version"); fourth = begin(d).returncode; x = watcher(d, "six"); x.go(2 * HOUR); y = watcher(d, "sixb"); y.go(HOUR)
    return made == (0, "99.0") and codes == [1, 1, 75] and after == (VERSION, [], {}, "99.0") and fourth == 0 and not x.asked() and not y.asked() and "99.0 does not work" in problems(d).get("update", "") and len(x.notices) == 1 and not y.notices, (made, codes, after, fourth, x.asked(), problems(d), x.notices, y.notices)
def t7():
    out = {}
    for how in ("game", "menu"): d, nas = deck("seven" + how); old = files(d); r = auto(d, PACKAGE, how); out[how] = r.returncode, same(d, old), kept(d), state(d, "trial"), (d / "State" / "upgrade-halfway.txt").exists(), "is open" in r.stdout
    d, nas = deck("sevenreal"); old = files(d); r = run(d / "savemanager.py", "--os", "SteamDeck", "upgrade", "--auto", PACKAGE); real = r.returncode, same(d, old), kept(d), version(d)
    return all(v == (4, [], [], {}, False, True) for v in out.values()) and (real == (4, [], [], VERSION) or os.name != "nt" and real[0] == 0 and real[3] == "99.0"), (out, real, r.stdout[-300:], r.stderr[-300:])
def t8():
    out = {}; raw = bytearray(PACKAGE.read_bytes()); i = raw.index(b"healthcheck.py") + 3000; raw[i:i + 200] = bytes(200); z = w / "make" / "damaged" / PACKAGE.name; z.parent.mkdir(); z.write_bytes(raw)
    for tag, zipped, how in (("damaged", z, "free"), ("gone", PACKAGE, "gone"), ("leaves", PACKAGE, "leaves"), ("hangs", PACKAGE, "hangs")):
        d, nas = deck("eight" + tag, zipped); old = files(d); source = offered(nas); r = auto(d, source, how); out[tag] = r.returncode, same(d, old), kept(d), state(d, "trial"), state(d, "skipped"), (d / "State" / "upgrade-halfway.txt").exists()
        if tag == "leaves": source.parent.with_name("away").rename(source.parent)
        later = auto(d, PACKAGE); out[tag] += (later.returncode, version(d), whole(d, new))
    return all(v == (4 if tag == "hangs" else 1, [], [], {}, {}, False, 0, "99.0", []) for tag, v in out.items()), out
def t9():
    d, nas = deck("nine"); old = files(d)
    with ThreadPoolExecutor(2) as pool: codes = sorted(r.returncode for r in pool.map(lambda _: auto(d, PACKAGE, "untried"), range(2)))
    k = kept(d); right = [n for n in old if (d / "Backups" / "Program versions" / k[0] / n).read_bytes() != old[n]]
    return codes == [0, 4] and version(d) == "99.0" and not whole(d, new) and len(k) == 1 and not right, (codes, version(d), k, right)
def t10():
    d, nas = deck("ten"); old = files(d); sm = load(d, "tten"); (d / "State").mkdir(exist_ok=True); held = open(d / "State" / "backup.turn", "a+b"); sm.save_turn.hold(held)
    try: r = auto(d, PACKAGE, "untried")
    finally: held.close()
    return r.returncode == 4 and not same(d, old) and not kept(d) and state(d, "trial") == {}, (r.returncode, r.stdout[-200:], same(d, old), kept(d))
def t11():
    z = package("99.0-slow", savemanager=lambda s: s.replace("\ndef main():\n", "\ndef main():\n    if (SCRIPT_DIR / 'Backups' / 'Program versions').exists(): time.sleep(30)\n", 1)); d, nas = deck("eleven", z); r = auto(d, z, "quick")
    return r.returncode == 0 and sm_version(d) == "99.0" and state(d, "trial").get("version") == "99.0" and state(d, "skipped") == {}, (r.returncode, r.stdout[-300:], r.stderr[-200:])
def sm_version(d): return (d / "savemanager.py").read_text(encoding="utf-8").split('__version__ = "', 1)[1].split('"', 1)[0]
def t12():
    d, nas = deck("twelve"); sm = load(d, "ttwelve"); quiet(sm); sm.skip_version("99.0", "x", failed=True); asked = []; builtins_input, answers = builtins.input, ["n", "y"]
    def ask(p=""): asked.append(p); return answers.pop(0)
    builtins.input = ask
    try:
        with contextlib.redirect_stdout(io.StringIO()): first = sm.cmd_upgrade(argparse.Namespace(source=str(PACKAGE), rollback=False), sm.load_config(), "SteamDeck"); a = version(d); second = sm.cmd_upgrade(argparse.Namespace(source=str(PACKAGE), rollback=False), sm.load_config(), "SteamDeck")
    finally: builtins.input = builtins_input
    return (first, a, second, version(d)) == (1, VERSION, 0, "99.0") and len(asked) == 2 and all("Install it?" in q for q in asked) and state(d, "skipped") == state(d, "trial") == {}, (first, a, second, version(d), asked, state(d, "skipped"))
TITLES = {1: "the whole chain", 2: "nothing to do", 3: "a version that does not start is found out in a copy", 4: "one that does not start in its place goes back", 5: "it cannot be put back", 6: "one whose watcher does not live goes back at the third start",
          7: "something was opened in the middle", 8: "a damaged package, the NAS gone", 9: "two at the same moment", 10: "a backup is running", 11: "slow is not broken", 12: "Upgrade by hand is as before"}
quick = {n: globals()[f"t{n}"] for n in TITLES}
for n in (1, 5, 6, 12): check(f"{n} {TITLES[n]}", quick.pop(n))      # these load the program in this process
def one(item):
    try: return item[1]()
    except Exception as error: return False, f"{type(error).__name__}: {error}"
with ThreadPoolExecutor(3) as pool:
    for n, (ok, detail) in zip(quick, pool.map(one, quick.items())): report(f"{n} {TITLES[n]}", ok, detail)
print("\n".join(res))
