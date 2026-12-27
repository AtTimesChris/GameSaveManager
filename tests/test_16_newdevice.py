"""16.0 checks: newdevice. A PC or Deck that is broken, has a new disk or was installed again gets its settings and saves back from the NAS.
What and why (made-up PC, Deck, three games and a NAS in a temporary folder; nothing real is used, installing is only noted down): TODO 135. Until now the program said "Games.json was not found" and the
rest was a list of things to do by hand in the right order; in the wrong order a game that was started anew stood against 40 hours.
1     The PC loses everything. An empty program folder and the NAS: afterwards all three saves are right, also the newer one of the Deck, the lists and IDs are here, and later saves go both ways. Nothing on
      the NAS is changed by it (each file with its date), and no new device name is there; also not after the ordinary commands that follow. A real process.
2     A game was started anew on the empty PC, with a newer date: that save stays, nothing is sent, it waits in NEEDS YOU, and the others are fetched. Also with ConflictPolicy AutoNewest and AlwaysLocal. Both
      answers do what they say; the one not chosen is in Versions. The same for a save that appears while the others are fetched (a linked program).
3     The NAS goes away in the middle: between two games, and in the middle of a file. It says so and stops; what is here is whole. Started again it goes on where it was.
4     A power cut at each step: started again it ends in the same state.
5     Each step has its question. Enter everywhere changes nothing. After the saves, Enter installs nothing; a yes does each once, and always after the saves.
6     It stops with one clear sentence, and with nothing written here or there: not the device from before, a kind of device that the NAS does not know, a damaged list, a NAS that cannot be written to, no NAS.
7     Without Games.json and without a keyboard: exit 1 and the text of before. In a window it offers itself; no = the same as before.
8     --check changes nothing anywhere, before and after.
9     Lists that lie in the program folder already are no reason for a question; the ones of the NAS win.
10    The logs of this month and the play time come along: the next copy of the logs to the NAS does not lose the old lines.
11    A game is open, or is started meanwhile: nothing is replaced, and it goes on later.
12    A save folder on a drive that is not here, a local folder on such a drive, a NAS under another name: said, and nothing is made on the wrong disk.
13    A new Deck: the same, with its service and timer.
14    The saves are still there (only the program was lost): nothing is copied, and they count as in step.
15    The menus: the last line of More tools but one (Linked games came after it) and the last of SET UP; with the controller only the list, and it fits.
16    The network folders of the Deck are found, also with a space in the name; a card or the own disk is none."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deck_lab import *
import re
home = w / "home"; (home / "Desktop").mkdir(parents=True); os.environ.update(APPDATA=str(home / "roaming"), LOCALAPPDATA=str(home / "local"), USERPROFILE=str(home), HOME=str(home)); (home / "roaming").mkdir(); (home / "local").mkdir()
NS, W, D = argparse.Namespace, "Windows", "SteamDeck"; NAMES = ["Eve", "Tale", "Card"]; OLD = {n: f"{n}: 40 hours" for n in NAMES}; count = [0]
def tree(*roots): return {str(p): (p.read_bytes(), p.stat().st_mtime_ns) for r in roots for p in sorted(r.rglob("*")) if p.is_file()}
class Programs(dict):                                       # loaded when a check needs it
    def __init__(self, x): self.x = x
    def __missing__(self, q): count[0] += 1; sm = self[q] = load(self.x.prog[q], f"tnew{count[0]}"); quiet(sm); sm.make_windows_shortcut = lambda *a: None; return sm
def world(tag, **settings):
    """The PC with three games and the Deck with the same ones, both in step with the NAS; the Deck then played Eve on. Made once, then copied with its dates."""
    first = tag == "first-world"; x = NS(at=w / tag, nas=w / tag / "nas"); x.home = {W: x.at / "pc", D: w / "elsewhere" / "deck" / tag / "d"}; x.live = {W: x.home[W] / "live", D: x.home[D] / "own" / "saves"}; x.prog = {q: x.home[q] / "prog" for q in (W, D)}; x.shared = x.nas / "_GameSaveManager" / "shared"
    x.sm = Programs(x); x.config = lambda q: x.sm[q].expand_games(x.sm[q].load_config(), q); x.me = {W: "PC", D: "Deck"}; x.right = dict(OLD, Eve="Eve: 41 hours, from the Deck")
    x.play = lambda q, n, text, ago=0: save(x.live[q] / n / "s.dat", text, ago); x.read = lambda q: {n: (x.live[q] / n / "s.dat").read_text() if (x.live[q] / n / "s.dat").is_file() else None for n in NAMES}
    x.after = lambda q, n: hush(lambda: x.sm[q].post_game_backup(next(g for g in x.config(q)["Games"] if g["Name"] == n), x.config(q)["Settings"], q, x.me[q]))[0]
    x.all = lambda q: hush(x.sm[q].cmd_syncall, NS(yes=True, only="", skip="", preview=False), x.config(q), q); x.there = lambda n: (x.nas / n / "Current" / "s.dat").read_text(); x.kept = lambda n: sorted(p.read_text() for p in (x.nas / n).glob("Versions/*/s.dat"))
    if not first:
        if not (w / "first-world").exists(): closed(world("first-world"))
        for new, old in ((x.at, w / "first-world"), (x.home[D].parent, w / "elsewhere" / "deck" / "first-world")):
            shutil.copytree(old, new)
            for p in new.rglob("*.json"):
                text, when = p.read_text(encoding="utf-8"), p.stat(); data = json.loads(text.replace("first-world", tag)); data["Settings"].update(settings) if p.name == "Games.json" else None
                if json.loads(text) != data: p.write_text(json.dumps(data), encoding="utf-8"); os.utime(p, ns=(when.st_atime_ns, when.st_mtime_ns))
        return x
    data = {"Settings": {"DeviceNames": {W: "PC", D: "Deck"}, "BackupRoots": {W: fwd(x.nas), D: fwd(x.nas)}, "FallbackRoots": {q: fwd(x.home[q] / "local") for q in (W, D)}, "KeepInStep": False, "SwitchUnify": False, "WaitAfterGameExitSeconds": 0, "QuiverFolder": fwd(w / "no quiver")},
            "Games": [{"Name": n, "Process": "no-such-" + n.lower(), "Source": fwd(x.live[W] / n), "SourceSteamDeck": fwd(x.live[D] / n)} for n in NAMES]}; (x.nas / "_GameSaveManager").mkdir(parents=True)
    for q in (W, D):
        shutil.copytree(progdir, x.prog[q]); (x.home[q] / "local").mkdir(); (x.prog[q] / "Games.json").write_text(json.dumps(data)); (x.prog[q] / "MyIDs.json").write_text(json.dumps({"SteamUserID": "123"})) if q == W else None
    for q in (W, D): hush(x.sm[q].share_settings, data["Settings"], q)
    for n in NAMES: x.play(W, n, OLD[n], 90000); x.after(W, n)
    x.all(D); time.sleep(1.1); x.play(D, "Eve", x.right["Eve"], 3000); x.after(D, "Eve"); assert x.read(D) == x.right and x.there("Eve") == x.right["Eve"], x.read(D)
    for q in (W, D): hush(x.sm[q].backup_settings_to_nas, data["Settings"], q); hush(x.sm[q].push_logs, data["Settings"], q)
    return x
def closed(x):
    for sm in x.sm.values():
        for logger in (sm.log, sm.flog, sm.plog):
            for handler in list(logger.handlers): handler.close(); logger.removeHandler(handler)
    x.sm.clear()
def lost(x, q=W):
    """That device is gone: program, settings, notes, saves and local backups. Then a program folder from the package, nothing else."""
    closed(x); shutil.rmtree(x.home[q]); shutil.copytree(progdir, x.prog[q]); x.before = tree(x.nas); return x
def untouched(x):
    """What is not as it was on the NAS. A device adds to its own log there at the end of every command: that is the ordinary work, but the old lines must be in it. So is its
    list of problems; a lock that a power cut left counts for two minutes."""
    now, own = tree(x.nas), str(x.nas / "_GameSaveManager" / "logs"); return [k for k in {*now, *x.before} if now.get(k) != x.before.get(k) and not (k.startswith(own) and k in now and x.before.get(k, (b"",))[0] in now[k][0]) and not k.endswith(("sharing.lock", "problems.json"))]
YES = {"right folder": "y", "take the place": "y", "Fetch your settings": "y", "Make the folder": "y", "Fetch the saves": "y"}
def wizard(x, answers=YES, q=W, places=None, check=False, nas=None, **patch):
    """The wizard in this process: answers by a part of the question, everything else Enter. What it would install is noted in x.did."""
    sm = x.sm[q]; x.asked, x.did = [], []; [sys.modules.pop(m, None) for m in ("newdevice", "pcwatch", "sendwaiting", "steamsetup", "healthcheck", "moved", "saveread", "instep")]; sys.path.insert(0, str(x.prog[q])); sys.modules["savemanager"] = sm; import newdevice, pcwatch, sendwaiting, steamsetup, healthcheck
    def ask(text=""): x.asked.append(text.strip()); hit = next((k for k in answers if k in text), None); got = answers.get(hit, ""); return got.pop(0) if isinstance(got, list) else got
    here = lambda: x.read(q); sm.ask = ask; newdevice.network_places = lambda p: [x.nas] if places is None else places; run_module = lambda name, c, p, a: x.did.append((name, here())) or 0
    sm.run_module = run_module; sm.cmd_desktopicon = lambda *a: x.did.append(("icon", here())) or 0; steamsetup.shortcut_files = lambda *a: [str(home / "userdata" / "1" / "config" / "shortcuts.vdf")]; steamsetup.in_gaming_mode = lambda p: False; steamsetup.run = lambda *a, **k: x.did.append(("steam", here())) or 0
    healthcheck.health = lambda *a: x.did.append(("health", here())) or 0; shutil.which = lambda name: "/usr/bin/" + name; pcwatch.running_programs = lambda: (set(), {1}); healthcheck.a_game_is_open = lambda *a: lambda: None
    for name, value in patch.items(): mod, _, leaf = name.partition("__"); setattr({"sm": sm, "nd": newdevice, "hc": healthcheck, "pw": pcwatch, "sw": sendwaiting}[mod], leaf, value)
    real = shutil.which
    try: code, x.said = hush(newdevice.run, sm, {"Settings": {}, "Games": []}, q, NS(nas=nas, check=check))
    finally: quiet(sm); sys.path.remove(str(x.prog[q]))
    return code
def process(x, *words, q=W, answers="", before="", env=None):
    """A real process, with its log, its end and everything around it. Steam's own files are left out of it, and whatever would install something stops the check."""
    code = f"import sys; sys.path.insert(0, {str(x.prog[q])!r}); import steamsetup, pcwatch, sendwaiting, newdevice, savemanager as sm; steamsetup.shortcut_files = lambda *a: []; steamsetup.run = pcwatch.run = sendwaiting.run = sm.cmd_desktopicon = lambda *a, **k: 1 / 0; newdevice.network_places = lambda p: []\n{before}\nsys.argv = ['savemanager.py', '--os', {q!r}, *{list(words)!r}]; sm.main()"
    return subprocess.run([sys.executable, "-B", "-c", code], input=answers, capture_output=True, text=True, timeout=100, cwd=str(x.prog[q]), encoding="utf-8", errors="replace", env=dict(os.environ, PYTHONIOENCODING="utf-8", **(env or {})))
devices = lambda x: sorted(p.name for p in x.nas.glob("_GameSaveManager*/*/*") if p.is_dir() and p.parent.name in ("settings", "logs"))
def t1():
    x = lost(world("one")); names = devices(x); ran = process(x, "newdevice", "--nas", str(x.at), answers=f"{x.nas}\ny\ny\ny\ny\n"); same = tree(x.nas) == x.before; diff = [k for k in tree(x.nas) if tree(x.nas)[k] != x.before.get(k)]; got = x.read(W)
    status = process(x, "syncall", "--yes"); after = tree(x.nas / "Eve", x.nas / "Tale", x.nas / "Card") == {k: v for k, v in x.before.items() if any(k.startswith(str(x.nas / n) + os.sep) for n in NAMES)}; here = names == devices(x) == ["Deck", "Deck", "PC", "PC"]
    ids = json.loads((x.prog[W] / "MyIDs.json").read_text()); time.sleep(1.1); x.play(W, "Tale", "Tale: 42 hours, on the new PC"); sent = x.after(W, "Tale"); x.play(D, "Card", "Card: 43 hours, on the Deck"); x.after(D, "Card"); x.all(W); x.all(D); want = dict(x.right, Tale="Tale: 42 hours, on the new PC", Card="Card: 43 hours, on the Deck")
    return ran.returncode == 0 and same and got == x.right and after and here and ids["SteamUserID"] == "123" and x.read(W) == x.read(D) == want and not x.sm[W].waiting_conflicts("PC") and not x.sm[D].waiting_conflicts("Deck"), (ran.returncode, ran.stdout[-1500:], ran.stderr[-500:], diff, got, after, devices(x), status.stdout[-300:], x.read(W), x.read(D))
check("1 the PC loses everything and gets it all back; both devices go on", t1)
def t2():
    out = {}
    for k, policy in enumerate((None, "AutoNewest", "AlwaysLocal")):
        x = lost(world(f"two{k}", **({"ConflictPolicy": policy} if policy else {}))); x.play(W, "Tale", "a new game"); code = wizard(x); wait = x.sm[W].waiting_conflicts("PC"); out[policy] = (code, x.read(W) == dict(x.right, Tale="a new game"), list(wait), tree(x.nas) == x.before, "Tale" in x.said)
    y = lost(world("two3")); y.play(W, "Tale", "a new game"); wizard(y, dict(YES, **{"wait for your choice": "y", "N = use": "n"})); nas = y.read(W) == y.right, not y.sm[W].waiting_conflicts("PC"), y.kept("Tale")
    z = lost(world("two4")); z.play(W, "Tale", "a new game"); wizard(z, dict(YES, **{"wait for your choice": "y", "N = use": "m"})); quietly = z.there("Tale") == "a new game" and OLD["Tale"] in z.kept("Tale"); z.all(W); mine = z.there("Tale"), OLD["Tale"] in z.kept("Tale")
    v_ = lost(world("two5")); pull = v_.sm[W].pull_now
    def late(g, *a, **k): v_.play(W, "Card", "came meanwhile") if g["Name"] == "Card" else None; return pull(g, *a, **k)
    code = wizard(v_, sm__pull_now=late); came = code == 0 and v_.read(W) == dict(v_.right, Card="came meanwhile") and list(v_.sm[W].waiting_conflicts("PC")) == ["Card"] and tree(v_.nas) == v_.before and "could not be fetched" not in v_.said
    return came and all(v == (0, True, ["Tale"], True, True) for v in out.values()) and nas == (True, True, ["a new game"]) and quietly and mine == ("a new game", True), (out, nas, quietly, mine, y.said[-900:])
check("2 a game that was started anew before the first fetch waits for the user's choice", t2)
def t3():
    x = lost(world("three")); sm, away = x.sm[W], x.at / "away"; pull, whole = sm.pull_now, sm.copy_whole; n = []
    def once(*a, **k): got = pull(*a, **k); n.append(1); x.nas.rename(away) if len(n) == 1 else None; return got
    code = wizard(x, sm__pull_now=once); gone = x.read(W); text = x.said; away.rename(x.nas); sm.pull_now = pull; fetched = []; again = wizard(x, sm__pull_now=lambda g, *a, **k: fetched.append(g["Name"]) or pull(g, *a, **k)); first = [k for k, v in gone.items() if v]
    y = lost(world("threeb")); sm = y.sm[W]; copies = []
    def half(a, b):
        copies.append(a)
        if len(copies) == 2: Path(b).write_text("ha"); y.nas.rename(y.at / "away"); raise OSError(64, "The network name is no longer available")
        return whole(a, b)
    code2 = wizard(y, sm__copy_whole=half); part = y.read(W); left = [p.name for p in (y.home[W]).rglob("*.gsm-part")]; (y.at / "away").rename(y.nas); sm.copy_whole = whole; again2 = wizard(y)
    return (code, code2, again, again2) == (1, 1, 0, 0) and "The NAS went away" in text and first and all(gone[k] == x.right[k] for k in first) and len(first) == 1 and sorted(fetched + first) == sorted(NAMES) and x.read(W) == y.read(W) == x.right and tree(x.nas) == x.before and all(v in (None, y.right[k]) for k, v in part.items()) and not left and tree(y.nas) == y.before, (code, code2, again, again2, text[-400:], gone, fetched, part, left)
check("3 the NAS goes away in the middle, and it goes on where it was", t3)
def t4():
    only = "sm.ask = lambda q='': 'y' if any(t in q for t in " + repr(list(YES)) + ") else ''\n"; x = world("four"); cuts = ["bring_records 1", "_save_local 1", "_save_local 2", "share_settings 1", "pull_now 1", "put_in_place 2", "after_put 2", "pull_now 3"]; bad = {}
    for cut in cuts:
        lost(x); name, n = cut.split(); target = "newdevice" if name == "bring_records" else "sm"
        early = "" if name in ("put_in_place", "after_put") else "r = real(*a, **k); "
        kill = f"import os; real = {target}.{name}; seen = []\ndef cut(*a, **k):\n    seen.append(1)\n    if len(seen) == {n}:\n        {early}os._exit(9)\n    return real(*a, **k)\n{target}.{name} = cut"
        one = process(x, "newdevice", "--nas", str(x.nas), before=only + kill); lock = x.shared / "sharing.lock"; os.utime(lock, (time.time() - 200,) * 2) if lock.exists() else None; two = process(x, "newdevice", "--nas", str(x.nas), before=only)
        rest = [str(p) for p in (x.home[W]).rglob("*") if p.name.endswith(".gsm-part") or "halfway" in p.name]; state = {n: x.sm[W].get_base("PC", n) == x.sm[W].read_meta(x.nas / n)["digest"] for n in NAMES}
        ok = one.returncode == 9 and two.returncode == 0 and x.read(W) == x.right and all(state.values()) and (x.prog[W] / "MyIDs.json").is_file() and not untouched(x) and not rest
        lock.unlink(missing_ok=True)
        if not ok: bad[cut] = (one.returncode, two.returncode, x.read(W), state, rest,  untouched(x))
        x.before = tree(x.nas)
    return not bad, bad
check("4 cut off at any step, it ends in the same state", t4)
def t5():
    x = lost(world("five")); code = wizard(x, {}); nothing = code == 1 and not (x.prog[W] / "Games.json").exists() and x.read(W) == dict.fromkeys(NAMES) and tree(x.nas) == x.before; asked = len(x.asked); code = wizard(x); installed = list(x.did); every = all(q.endswith("[y/N]:") or "N = use" in q for q in x.asked if "Type or drag" not in q); names = " ".join(x.asked)
    no = wizard(x, {}); nothing2 = no == 0 and not x.did; y = lost(world("fiveb")); got = wizard(y, {"": "y"}); order = [n for n, _ in y.did]; saves = all(seen == y.right for _, seen in y.did)
    return nothing and asked <= 2 and code == 0 and installed == [] and every and all(t in names for t in ("Start the watcher with Windows", "launch options", "icon", "health check")) and nothing2 and got == 0 and order == ["pcwatch", "steam", "icon", "health"] and saves, (nothing, asked, code, installed, every, names, nothing2, got, order, saves)
check("5 a question for each step, Enter changes nothing, installing comes after the saves", t5)
def t6():
    x = lost(world("six")); shared = x.shared / "Games.json"; whole = shared.read_bytes(); out = {}
    def stops(key, words_, answers=YES, **more):
        before = tree(x.nas); code = wizard(x, answers, **more); out[key] = (code, words_ in x.said, not (x.prog[W] / "Games.json").exists() and not (x.prog[W] / "MyIDs.json").exists(), tree(x.nas) == before, not (x.home[W] / "local").exists())
    stops("another one", "nothing was changed", dict(YES, **{"take the place": "n"})); stops("no NAS", "It stops here", places=[]); stops("wrong folder", "no settings of Game Save Manager there", dict(YES, **{"Type or drag": [str(home), ""]}), places=[]); stops("cannot write", "not written to", sm__nas_writable=lambda p: False)
    x.sm[W].nas_writable = lambda p: True
    for key, text in (("no JSON", "{ half"), ("no games", '{"Settings": {}}'), ("a list", "[]")): shared.write_text(text); stops(key, "damaged")
    data = json.loads(whole); data["Settings"]["DeviceNames"].pop(W); shared.write_text(json.dumps(data)); stops("unknown kind", "know no device of this kind"); shared.write_bytes(whole)
    return all(v == (1, True, True, True, True) for v in out.values()), out
check("6 it stops with a clear sentence and with nothing written", t6)
def t7():
    x = lost(world("seven")); a = process(x, "status"); b = process(x); tty = "sm.sys.stdin.isatty = lambda: True" ; fake = "class T:\n    def __getattr__(s, n): return getattr(sys.__stdin__, n)\n    def isatty(s): return True\n    def __iter__(s): return iter(sys.__stdin__)\nsys.stdin = T()"
    c = process(x, before=fake, answers="n\n"); d_ = process(x, before=fake + f"\nnewdevice.network_places = lambda p: [newdevice.Path({str(x.nas)!r})]", answers="y\n" * 6 + "\n" * 9)
    old = "Put Games.json in the same folder as savemanager.py and try again."; return all(r.returncode == 1 and old in r.stdout for r in (a, b, c)) and "There are no settings here yet" not in a.stdout + b.stdout and "There are no settings here yet" in c.stdout and d_.returncode == 0 and x.read(W) == x.right and tree(x.nas) == x.before, [(r.returncode, r.stdout[-400:], r.stderr[-300:]) for r in (a, b, c, d_)]
check("7 started without Games.json", t7)
def t8():
    x = lost(world("eight")); own = lambda: {k: v for k, v in tree(x.home[W]).items() if os.sep + "Logs" + os.sep not in k and "__pycache__" not in k}; before = own(); a = process(x, "newdevice", "--check", "--nas", str(x.nas)); one = own() == before and tree(x.nas) == x.before; wizard(x); x.before = tree(x.nas); before = own(); b = process(x, "newdevice", "--check"); now = own(); two = now == before, tree(x.nas) == x.before
    return a.returncode == b.returncode == 0 and one and two == (True, True) and "[to do]  The NAS" in a.stdout and "[done]   Your saves" in b.stdout and "Nothing was changed" in b.stdout, (a.stdout[-900:], b.stdout[-1500:], one, two, [k for k in now if now[k] != before.get(k)])
check("8 --check changes nothing", t8)
def t9():
    x = lost(world("nine")); shared = x.shared; (shared / "SwitchTitles.json").write_text(json.dumps({"0100": "The user's own name"})); (shared / "Categories.json").write_text(json.dumps({"Eve": ["Puzzle"]})); (x.prog[W] / "SwitchTitles.json").write_text(json.dumps({"0100": "A name", "0200": "Another"})); (x.prog[W] / "Categories.json").write_text("{}")
    x.before = tree(x.nas); code = wizard(x); got = [json.loads((x.prog[W] / f).read_text()) for f in ("SwitchTitles.json", "Categories.json")]; return code == 0 and got == [{"0100": "The user's own name"}, {"Eve": ["Puzzle"]}] and not any("keep" in q for q in x.asked) and tree(x.nas) == x.before, (code, got, x.asked)
check("9 lists of the package give no question, the NAS has the right ones", t9)
def t10():
    x = world("ten"); log = f"Program-{time.strftime('%Y-%m')}.log"; there = x.nas / "_GameSaveManager" / "logs" / "PC"; there.mkdir(parents=True, exist_ok=True); (there / log).write_text("the old line\n"); day = max(p for p in x.nas.glob("_GameSaveManager*/settings/PC/*") if p.is_dir()); (day / "State").mkdir(exist_ok=True); (day / "State" / "PC-playtime.json").write_text(json.dumps({"Eve": {"seconds": 9}}))
    (there / "Program-2020-01.log").write_text("long ago"); os.utime(there / "Program-2020-01.log", (1.6e9, 1.6e9)); lost(x); ran = process(x, "newdevice", "--nas", str(x.nas), answers="y\n" * 4); same = tree(x.nas) == x.before; process(x, "status"); text = (there / log).read_text(encoding="utf-8", errors="replace")
    return ran.returncode == 0 and same and "the old line" in text and "NEWDEV" in text and x.sm[W].load_playtime("PC") == {"Eve": {"seconds": 9}} and not (x.prog[W] / "Logs" / "PC" / "Program-2020-01.log").exists() and (there / "Program-2020-01.log").exists(), (ran.stdout[-300:], ran.stderr[-300:], same, text[-600:])
check("10 the logs of this month and the play time come along", t10)
def t11():
    x = lost(world("eleven")); code = wizard(x, hc__a_game_is_open=lambda *a: lambda: "eve"); one = code == 1 and x.read(W) == dict.fromkeys(NAMES) and "eve is open" in x.said; asked = []
    y = lost(world("elevenb")); code = wizard(y, hc__a_game_is_open=lambda *a: lambda: asked.append(1) or ("tale" if len(asked) >= 5 else None)); part = y.read(W); two = code == 1 and "tale was started" in y.said and sum(v is not None for v in part.values()) == 1 and all(v in (None, y.right[k]) for k, v in part.items()) and y.sm[W].GAME_OPENED["ask"] is None; again = wizard(y); return one and two and again == 0 and y.read(W) == y.right, (one, two, part, x.said[-300:], y.said[-500:], len(asked))
check("11 a game that is open or started stops it, nothing is replaced", t11)
def t12():
    x = world("twelve"); shared = x.shared / "Games.json"; data = json.loads(shared.read_text()); gone = "Q:/none/Card" if os.name == "nt" else "/run/media/none/Card"; data["Games"][2]["Source"] = gone; data["Settings"]["FallbackRoots"][W] = "Q:/none/local" if os.name == "nt" else "/none/local"; lost(x); shared.write_text(json.dumps(data)); x.before = tree(x.nas)
    if os.name == "nt": code = wizard(x); drive = code == 0 and "their drive is not here: Card" in x.said and "is not there. Connect it" in x.said and "Your saves" in x.said.split("Left for later")[1] and {k: v for k, v in x.read(W).items() if k != "Card"} == {k: v for k, v in x.right.items() if k != "Card"} and tree(x.nas) == x.before
    else: drive = True                                      # Windows' paths: the drive of a made-up path is the disk itself elsewhere
    y = lost(world("twelveb")); other = y.at / "other"; y.nas.rename(other); y.nas, was = other, y.nas; code = wizard(y); return drive and code == 1 and f"your settings say {was}" in y.said and "Connect the NAS there" in y.said and y.read(W) == dict.fromkeys(NAMES) and not was.exists(), (drive, getattr(x, "said", "")[-900:], code, y.said[-500:])
check("12 a drive that is not here, a NAS under another name", t12)
def t13():
    x = lost(world("thirteen"), D); units = home / "units"; code = wizard(x, dict(YES, **{"Start the watcher": "y", "Send waiting": "y"}), q=D, pw__service_on=lambda: False, sw__timer_state=lambda: (False, "off")); did = [(n, seen == x.right) for n, seen in x.did]; same = tree(x.nas) == x.before; time.sleep(1.1); x.play(D, "Eve", "Eve: 50 hours"); x.after(D, "Eve"); x.all(W)
    return code == 0 and did == [("pcwatch", True), ("sendwaiting", True)] and x.read(D) == dict(x.right, Eve="Eve: 50 hours") == x.read(W) and same and "a service of your own user" in " ".join(x.asked) and devices(x) == ["Deck", "Deck", "PC", "PC"], (code, did, x.said[-900:], x.read(W))
check("13 a new Deck", t13)
def t14():
    x = world("fourteen"); x.all(W); keep = x.at / "keep"; x.live[W].rename(keep); lost(x); keep.rename(x.live[W]); live = tree(x.live[W]); code = wizard(x); base = all(x.sm[W].get_base("PC", n) for n in NAMES); return code == 0 and tree(x.live[W]) == live and base and not x.sm[W].waiting_conflicts("PC") and "3 here already" in x.said and tree(x.nas) == x.before, (code, base, x.said[-900:])
check("14 only the program was lost", t14)
def t15():
    x = world("fifteen"); sm = x.sm[W]; last, deck_ = [next(l for l, _ in sm.tools_items(x.config(W), p) if l.startswith("Set up")) for p in (W, D)]; sm.BIG_STATE["ask"] = lambda p="": x.asked.append(p) or ""
    try: code = wizard(x, {"": "y"})
    finally: sm.BIG_STATE.pop("ask")
    lines = x.said.splitlines(); source = (x.prog[W] / "savemanager.py").read_text(encoding="utf-8"); pad = [l for l in source.splitlines() if '"THIS DEVICE' in l]
    return last == deck_ and last.startswith("Set up this device") and code == 0 and not x.asked and not x.did and "desktop mode" in x.said and max(len(l) for l in re.findall(r'"(THIS DEVICE[^"]*)"', source)) < 80 and len(pad) == 1 and "check=True" in pad[0] and "newdevice.py" in sm.PROGRAM_FILES and len(lines) < 30, (last, code, x.asked, x.did, x.said)
check("15 the menus", t15)
def t16():
    m = w / "mounts"; m.write_text("/dev/nvme0n1p8 /home ext4 rw 0 0\n//nas/Games /home/deck/my\\040nas cifs rw 0 0\n//nas/b /run/media/b nfs4 rw 0 0\n/dev/mmcblk0 /run/media/card ext4 rw 0 0\nbroken\n"); sys.path.insert(0, str(progdir)); sys.modules.pop("newdevice", None); import newdevice
    got = [p.as_posix() for p in newdevice.network_places("SteamDeck", str(m))]; return got == ["/home/deck/my nas", "/run/media/b"] and newdevice.network_places("SteamDeck", str(w / "none")) == [], got
check("16 the network folders of the Deck", t16)
print("\n".join(res))
