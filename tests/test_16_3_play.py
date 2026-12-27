"""16.3 checks: the user's wishes after the test of 16.2. Made-up devices, games and NAS in a temporary folder; nothing real is touched.
What and why:
1   While a game is open, Sync all of the panel sends what waits and looks at nothing else on the NAS (it asked for each of 332 folders: 163 seconds); a save that waits is still sent
2   A game that saves all the time is backed up every 15 minutes while it is open; one that rests after five, as before; not while it is being written
3   Two programs of one game (a launcher and the game): one backup of each save, not two; a backup that failed is tried again and is not called saved, also not when the game closes
4   What was saved while a backup was made is backed up when the game closes
5   Versions: the newest N, and of the days before one each, the newest of the day, 30 days back; not a day that is there already, no safety copy, off with 0, less when they are large
6   Really through a backup: with VersionCount 3 the save of three days ago is still there, here and on the NAS
7   The small part in Decky (main.py): takes the half and the page of the program that is installed, a new one after an Upgrade, never while an action runs, and keeps the old one when the new one is damaged or the
    program is gone; a name that is not there gives a sentence
8   The page (index.js) in a real browser engine: the page of the program takes the place of the one in the file, a damaged one does not, and it is asked for each time it opens
9   panel --code as a real process: one line, both halves, and they are those of this version
10  An Upgrade by hand while a game is open: it is installed; while a backup runs: it waits, then says so, and changes nothing
11  The button on the Deck with a game open: allowed; with our menu or a sync: not. By itself (the setting) nothing is installed while something is open
12  The watcher and a launch have every part of the program loaded, so that a version installed meanwhile does not mix with them"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solve_lab import *
from panel_lab import *
import asyncio, threading, types, zipfile
from datetime import datetime, timedelta
sys.path.insert(0, str(progdir)); import deckpanel as dp, pcwatch as pw, selfupdate as su
def press(d, *do): return d.asks_here(lambda: hush(dp.do, d.sm, d.conf(), d.plat, list(do)))
def t1():
    l = L("one"); d = l.pc; put(d, "zero"); d.backup(T); d.syncall(); d.syncall(); so = mod("solving"); real = so.something_runs, d.sm.sync_game_folder; so.something_runs = lambda *a, **k: "longshot"; looked = []
    def sync(*a, **k): looked.append(a[0].name); return real[1](*a, **k)
    d.sm.sync_game_folder = sync
    try:
        a = press(d, "sync"); none = list(looked); conf = d.conf(); game = next(g for g in conf["Games"] if g["Name"] == T); put(d, "later"); fall = d.sm.get_roots(conf["Settings"], d.plat)[1]; hush(d.sm.backup_game, game, conf["Settings"], d.plat, fall, "PC", False, True); b = press(d, "sync")
    finally: so.something_runs, d.sm.sync_game_folder = real
    return a["ok"] and "longshot is open" in a["text"] and T not in none and looked == none + [T] and read(d.sm.game_dir(l.nas, T) / "Current")["a.sav"].startswith("later") and "1 sent" in b["text"], (a, none, looked, b)
check("1 quick while a game is open", t1)
def t2():
    d = L("two").pc; x = d.watcher; x.look(); did, save_at, good = [], {T: 0}, [True]; x.newest = lambda n=None, *a: save_at.get(n, 0); x.programs = {"talegame": {T}, "launcher": {T}}; x.games = {T: x.games.get(T) or {"Name": T}}; x.busy = lambda: False; x.command = lambda *w_: did.append(w_) or (0 if good[0] else 1); start = clock(); x.stamp = x.files_stamp()
    s = {"since": start, "ours": {}, "saved": 0}; x.open = {"talegame": s}; saves = lambda: sum(c[0] == "backup" for c in did); trace = []
    def minute(now): x.stamp = x.files_stamp(); x.changing = None; x.month = f"{datetime.now():%m}"; x.every_minute(now)
    for m in range(1, 41): save_at[T] = start + 60 * m - 20; minute(start + 60 * m); trace.append(saves())
    busy = saves(); save_at[T] = start + 60 * 41; minute(start + 60 * 41 + 3); written = saves(); rest = start + 60 * 41 + 305; minute(rest); rested = saves()
    x.open["launcher"] = {"since": start, "ours": {}, "saved": 0}; minute(rest + 60); twice = saves(); closed = x.open["launcher"]["saved"] >= save_at[T]
    good[0] = False; save_at[T] = rest + 100; minute(rest + 500); failed = saves(); minute(rest + 560); soon = saves(); not_saved = s["saved"] < save_at[T]; good[0] = True; minute(rest + 900); again = saves()
    return trace.index(1) + 1 in (15, 16) and busy == 2 and written == busy and rested == busy + 1 and twice == rested and closed and failed - rested in (1, 2) and soon == failed and not_saved and again > soon and s["saved"] >= save_at[T], (trace, busy, written, rested, twice, closed, failed, soon, not_saved, again)
check("2 and 3 backups while it is played", t2)
def t4():
    d = L("four").pc; x = d.watcher; x.look(); start = clock(); at = {T: start + 100}; x.newest = lambda n=None, *a: at.get(n, 0); x.programs = {"talegame": {T}}; x.games = {T: {"Name": T}}; x.busy = lambda: False
    def command(*w_): at[T] = start + 1010; return 0                    # the game saves while the backup is made
    x.command = command; s = {"since": start, "ours": {}, "saved": 0}; x.open = {"talegame": s}; x.stamp = x.files_stamp(); x.changing = None; x.every_minute(start + 1000); return s["saved"] == start + 1000 and at[T] > s["saved"], s
check("4 saved while a backup was made", t4)
def version(folder, days, hour=12, who="PC", size=10):
    when = (datetime.fromtimestamp(clock()) - timedelta(days=days)).replace(hour=hour, minute=0, second=0, microsecond=0); p = folder / f"{when:%Y-%m-%d__%H-%M-%S}__{who}"; p.mkdir(parents=True); (p / "a.sav").write_bytes(b"x" * size); return p.name
def t5():
    sm = L("five").pc.sm; got = {}
    def run(tag, days=30, keep=3, size=10):
        f = w / "versions" / tag; new = [version(f, 0, h, size=size) for h in (1, 2, 3, 4)]; old = [version(f, n, h, size=size) for n in (1, 2, 29, 40) for h in (9, 20)]; safe = version(f, 5, who="PC__PreRestore"); hush(sm.trim_versions, f, keep, 0, days); left = sorted(p.name for p in f.iterdir()); return new, old, safe, left
    new, old, safe, left = run("a"); off = run("off", 0)[3]; real = sm.DAILY_BYTES; sm.DAILY_BYTES = 25; big = run("big")[3]; sm.DAILY_BYTES = real; days = [sm.version_days(g, s) for g, s in (({}, {}), ({}, {"VersionDays": 0}), ({"VersionDays": 7}, {"VersionDays": 0}), ({}, {"VersionDays": "x"}))]
    return left == sorted(new[1:] + [old[1], old[3], old[5]]) and off == sorted(new[1:]) and len(big) == 5 and old[1] in big and old[3] in big and days == [30, 0, 7, 30] and any(i[2] == "VersionDays" for i in sm.SETTING_ITEMS), (left, off, big, days)
check("5 one version of each day", t5)
def t6():
    l = L("six", settings={"VersionCount": 3}); d = l.pc; put(d, "zero"); d.backup(T); versions_ = d.sm.game_dir(l.nas, T) / "Versions"; three = version(versions_, 3)
    for n in range(6): put(d, f"s{n}"); d.backup(T)
    names = sorted(p.name for p in versions_.iterdir()); return three in names and len(names) == 4, names
check("6 through a backup", t6)
def plugin(tag):
    at = w / tag; at.mkdir(); (at / "savemanager.py").write_text("import json, sys, pathlib; print(pathlib.Path(__file__).with_name('code.json').read_text())"); (at / "deckpanel.py").write_text("1")
    for name, text in dp.plugin_files(argparse.Namespace(SCRIPT_DIR=at, __version__="16.3")).items(): p = at / "plugin" / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text, encoding="utf-8")
    async def emit(*a): pass
    sys.modules["decky"] = types.SimpleNamespace(DECKY_PLUGIN_LOG_DIR=str(at / "logs"), emit=emit, logger=logging.getLogger("decky-test")); logging.getLogger("decky-test").setLevel(100); os.getuid = lambda: 1000; os.geteuid = lambda: 1000
    space = {"__file__": str(at / "plugin" / "main.py"), "__name__": "_"}; exec(compile((at / "plugin" / "main.py").read_text(encoding="utf-8"), "main.py", "exec"), space); return at, space
real_ids = {k: getattr(os, k, None) for k in ("getuid", "geteuid")}
BACK = "class Plugin:\n    busy = ''\n    async def look(self, page=''): return {'who': %r, 'number': LOADER}\n    async def _main(self): pass\ndef clean_env(): import os; return dict(os.environ)\n"
def t7():
    at, space = plugin("seven"); give = lambda who, back=None, page="PAGE": ((at / "code.json").write_text(json.dumps({"back": back or BACK % who, "page": page + who})), (at / "deckpanel.py").write_text("x" * (len(who) + 5)))
    async def go():
        x = space["Plugin"](); first = type(x.inner).__name__, hasattr(x.inner, "press"); give("one"); await x._main(); a = await x.call("look"); page = await x.code(""); same = await x.code(page["stamp"]); x.inner.busy = "Sync all"; give("second"); b = await x.code(page["stamp"]), await x.call("look"); x.inner.busy = ""; c = await x.code(page["stamp"]), await x.call("look")
        give("broken-one", "class Plugin(:"); e = await x.code(c[0]["stamp"]), await x.call("look"); no = await x.call("dance"), await x.call("_main"), await x.call("busy"); (at / "deckpanel.py").unlink(); (at / "savemanager.py").unlink(); f = await x.code(""), await x.call("look"); await x._unload(); return first, a, page, same, b, c, e, no, f
    try: first, a, page, same, b, c, e, no, f = asyncio.run(go())
    finally: sys.modules.pop("decky", None); [setattr(os, k, v) if v else delattr(os, k) for k, v in real_ids.items()]
    return first[1] and a == {"who": "one", "number": dp.PLUGIN} and page["page"] == "PAGEone" and same["page"] == "" and b[0]["page"] == "" and b[1]["who"] == "one" and c[0]["page"] == "PAGEsecond" and c[1]["who"] == "second" and e[0]["page"] in ("", "PAGEsecond") and e[1]["who"] == "second" and all("error" in n for n in no) and f[1]["who"] == "second", (first, a, page, same, b, c, e, no, f)
check("7 the small part in Decky takes what the program gives", t7)
SCENE = r'''
const test = async (name, f) => { try { const [good, detail] = await f(); results.push([name, !!good, JSON.stringify(detail)]); } catch (e) { results.push([name, false, String(e && e.stack || e)]); } };
const PAGE = 'const R = window.SP_REACT; return { Panel: () => R.createElement("div", null, "THE NEW PAGE"), done: (r) => { window.told = r; } };';
await test("damaged", async () => { state.answers = { "": S.o }; state.code = () => ({ stamp: "1", page: "return {{{" }); mount(plugin.content); await settle(); const a = shown(); unmount(); await settle(); state.code = () => ({ stamp: "2", page: "return { Panel: 5 };" }); mount(plugin.content); await settle(); const b = shown(); unmount(); await settle(); return [a.includes("Row") && b.includes("Row"), [a, b]]; });
await test("the program's page", async () => { const had = []; state.code = (have) => { had.push(have); return have === "3" ? { stamp: "3", page: "" } : { stamp: "3", page: PAGE }; }; mount(plugin.content); await settle(); const a = shown(); unmount(); await settle(); mount(plugin.content); await settle(); const b = shown(); heardBy.done({ ok: true, text: "x" }); heardBy.notice({ text: "y" }); return [a.includes("THE NEW PAGE") && !a.includes("Row") && b.includes("THE NEW PAGE") && had.join() === "2,3" && window.told.text === "x", [a, b, had]]; });
await test("the page of this version", async () => { unmount(); await settle(); state.code = () => ({ stamp: "4", page: S.page }); mount(plugin.content); await settle(); return [shown().includes("Row"), shown()]; });
'''
def t8():
    why = answers(w / "web")
    if why: return True, f"skipped: {why}"
    data = {"o": {"format": 1, "small": "Deck", "rows": [{"text": "Row"}], "buttons": [], "switches": []}, "page": dp.PAGE_JS}; found, end = tests_in(w / "web", "three", page_text(dp.INDEX_JS, data, SCENE)); return len(found) == 3 and all(x[1] for x in found), (found, end)
check("8 the page renews itself", t8)
def t9():
    l = L("nine"); code, data, text = program(l.deck, "panel", "--code"); return code == 0 and data["back"] == dp.BACK_PY and data["page"] == dp.PAGE_JS and data["version"] == l.deck.sm.__version__, (code, text[:300])
check("9 panel --code", t9)
def t10():
    l = L("ten"); d = l.pc; sm = d.sm; new = w / "package" / "GameSaveManager-v99.1"; new.mkdir(parents=True)
    for n in sm.PROGRAM_FILES:
        if (d.dir / n).is_file(): shutil.copy2(d.dir / n, new / n)
    text = (new / "savemanager.py").read_text(encoding="utf-8").replace(f'__version__ = "{sm.__version__}"', '__version__ = "99.1"', 1); (new / "savemanager.py").write_text(text, encoding="utf-8"); z = w / "GameSaveManager-v99.1.zip"
    with zipfile.ZipFile(z, "w") as f: [f.write(p, f"GameSaveManager-v99.1/{p.name}") for p in new.iterdir()]
    now = lambda: '__version__ = "99.1"' in (d.dir / "savemanager.py").read_text(encoding="utf-8"); args = lambda: argparse.Namespace(source=str(z), rollback=False, auto=False, check=False, yes=True); TURNS = sm.TURNS; real = sm.save_turn
    class Busy(real):
        def __enter__(self): return False if self.name == "backup" else super().__enter__()
    sm.save_turn = Busy; out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out): a = sm.cmd_upgrade(args(), d.conf(), d.plat)
    finally: sm.save_turn = real
    before = now(); so = mod("solving"); keep = so.something_runs; so.something_runs = lambda *a, **k: "longshot"
    try: b = hush(sm.cmd_upgrade, args(), d.conf(), d.plat)
    finally: so.something_runs = keep
    return a == 1 and not before and "a backup or sync is running" in out.getvalue() and b == 0 and now() and "backup" not in TURNS, (a, before, out.getvalue()[-300:], b, now())
check("10 an Upgrade while a game is open", t10)
def t11():
    l = L("eleven"); d = l.deck; sm = d.sm; c = d.conf(); lines = lambda *more: [(1, ["retroarch"]), (2, ["python3", "/x/savemanager.py", *more])]; see = lambda m, **k: su.at_work(sm, c, "SteamDeck", lambda: lines(*m), set(), **k)
    a = [see(m, playing=True) for m in (("pcwatch", "--auto"), ("launch", "Tale", "--", "x"), ("launchwatch", "5"), ("syncall",), ("menu",))]; b = see(("pcwatch", "--auto")); return a[:3] == [None] * 3 and all(a[3:]) and bool(b), (a, b)
check("11 the button while a game is open", t11)
def t12():
    l = L("twelve"); d = l.pc; code = f"import sys; sys.path.insert(0, {str(d.dir)!r}); import savemanager as sm; sm.load_parts(); print([n for n in sm.PROGRAM_FILES if n.endswith('.py') and n[:-3] not in sys.modules])"; r = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, timeout=60); text = (progdir / "savemanager.py").read_text(encoding="utf-8")
    return r.stdout.strip() == "['artwork.py']" and text.count("target=load_parts") == 2 and "sm.load_parts()" in (progdir / "pcwatch.py").read_text(encoding="utf-8"), (r.stdout, r.stderr[-300:])
check("12 every part is loaded", t12)
print("\n".join(res))
