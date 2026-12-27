"""16.2 checks: what the user's test of 16.1 found, and their wishes. Made-up devices, games and NAS in a temporary folder; nothing real is touched.
What and why:
1   GameSaveManager.sh without a keyboard behind it (Steam) ends when the program ends, also with an input that stays open: it waited for Enter, and Steam showed a blank screen (needs a real bash: Linux)
2   What is left of the window in gaming mode is found by its mark and asked to end, Steam itself is not (Linux)
3   The bar: Sync all as the panel starts it writes how far it is, the percent never goes back, the file is gone at the end, also after an error; outside an action nothing is written
4   A second press while another window's action runs changes nothing and says what works
5   The window on the PC shows a bar and moves it without drawing the page anew; opened again during an action it shows that action, refuses a second one, and says at its end what became of it
6   A file that is left from a power cut (old) counts as nothing
7   The Deck's page: the bar, the words of another program's work, "Sync all, then sleep" asks Steam to sleep only at the end, the watcher's message is shown (a real browser engine, else skipped)
8   main.py: progress reads the file, an old one is {}; a message is told once
9   The buttons: update and sleep only on the Deck, sleep only with the new file for Decky, a line says that a new file is ready for the old one; "Install version X now" when the watcher saw it
10  The update button: nothing newer, a game open, installed, does not start, not now: a sentence for each, and the real command is `upgrade --auto` with the package. Looks of the panel and the watcher are no "other window"
11  "At once" looks soon after it was switched on, not after half an hour; switched off, the watcher only looks and installs nothing
12  RomM: loose parts beside the whole file do not count, only parts are never linked; what is not certain is a line in the panel
13  After a game on the Deck a message says that it saves, then that the save is on the NAS, or not; not while the game is open, not on the PC, not when switched off"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solve_lab import *
from panel_lab import *
import asyncio, queue, threading, types
sys.path.insert(0, str(progdir)); import deckpanel as dp, pcpanel as pp, pcwatch as pw, romm as rm, selfupdate as su
LINUX = os.name != "nt"; skipped = lambda why: (True, f"skipped: {why}")
def page(d, key="", **k): return d.asks_here(lambda: hush(lambda: dp.look(d.sm, d.plat, key, **k)))
def words(data): return json.dumps(data)
def state(path): path.parent.mkdir(exist_ok=True); return path
def t1():
    text = (progdir / "GameSaveManager.sh").read_text(encoding="utf-8")
    if not LINUX: return "[ -t 0 ]" in text and "\r" not in text, "skipped here: the real script runs on Linux"
    at = w / "sh"; at.mkdir(); (at / "GameSaveManager.sh").write_text(text); (at / "savemanager.py").write_text("print('hello'); raise SystemExit(3)"); r, wr = os.pipe(); began = time.time()
    try: a = subprocess.run(["bash", str(at / "GameSaveManager.sh")], stdin=r, capture_output=True, text=True, timeout=20)
    except subprocess.TimeoutExpired: return False, "it waited"
    finally: os.close(wr); os.close(r)
    return a.returncode == 3 and "hello" in a.stdout and "Press" not in a.stdout + a.stderr, (a, time.time() - began)
check("1 the start script does not wait without a keyboard", t1)
def t2():
    sm = L("two").pc.sm
    if not LINUX: return skipped("/proc")
    token = f"t{os.getpid()}"; env = dict(os.environ, SAVEMANAGER_LEFT=token); one = subprocess.Popen(["sleep", "60"], env=env); (w / "steamthing").symlink_to(sys.executable); two = subprocess.Popen([str(w / "steamthing"), "-c", "import time; time.sleep(60)"], env=env); other = subprocess.Popen(["sleep", "60"]); time.sleep(1.0); lives = two.poll() is None
    try: names = sm.close_what_is_left(token); ended = one.wait(timeout=10); return sorted(names) == ["sleep", "steamthing"] and ended == -15 and lives and two.poll() is None and other.poll() is None, (names, ended, lives, two.poll())
    finally: [p.kill() for p in (one, two, other)]
check("2 what is left of the window", t2)
class Told:
    """Everything that is written about the work."""
    def __init__(self, sm): self.sm, self.all, self.real = sm, [], sm.write_json_atomic
    def __enter__(self):
        def write(path, data, **k):
            if Path(path).name == "panel-work.json": self.all.append(dict(data))
            return self.real(path, data, **k)
        self.sm.write_json_atomic = write; return self
    def __exit__(self, *_): self.sm.write_json_atomic = self.real
def act(d, *do): return d.asks_here(lambda: hush(dp.act, d.sm, d.conf(), d.plat, argparse.Namespace(set=None, value=None, do=list(do))))
def t3():
    l = L("three", start=True); d = l.pc; put(d, "zero"); sm = d.sm
    with Told(sm) as told:
        d.backup(T); d.syncall(); outside = len(told.all); act(d, "backup"); one = len(told.all); real_time = sm.time.time; act(d, "sync"); parts = [x["part"] for x in told.all[one:]]; texts = [x["text"] for x in told.all[one:]]
        gone = not sm.work_file().exists(); real = dp.sync_all; dp.sync_all = lambda *a: 1 / 0
        try: act(d, "sync")
        finally: dp.sync_all = real
    return outside == 0 and one > 1 and parts == sorted(parts) and parts[0] <= 2 and parts[-1] >= 85 and any("Checking for newer saves: " in t and " of " in t for t in texts) and gone and not sm.work_file().exists() and sm.WORK["what"] == "", (outside, one, parts, texts)
check("3 the bar", t3)
def t4():
    l = L("four"); d = l.pc; put(d, "zero"); d.backup(T); put(d, "one"); f = d.sm.work_file(); f.write_text(json.dumps({"what": "Sync all", "text": "x", "part": 5})); before = everything(l); out = io.StringIO()
    with contextlib.redirect_stdout(out): code = dp.act(d.sm, d.conf(), d.plat, argparse.Namespace(set=None, value=None, do=["backup"]))
    answer = json.loads(out.getvalue().splitlines()[-1]); shown = page(d)["progress"]
    return code == 1 and answer["result"] == "busy" and "Sync all" in answer["text"] and everything(l) == before and f.exists() and shown["part"] == 5, (code, answer, shown)
check("4 a second press from another window", t4)
def t5():
    at = w / "five"; (at / "State").mkdir(parents=True); f, log = at / "State" / "panel-work.json", at / "State" / "panel-last-run.txt"; k = pp.Work(at / "savemanager.py", lambda *a: 1 / 0); idle = k.read_far(), k.others
    f.write_text(json.dumps({"what": "Sync all", "text": "Checking: 3 of 9", "part": 33})); k.read_far(); seen = k.others, k.far["part"], k.act(["--do", "sync"], "Sync all"); f.unlink(); log.write_text('x\n{"ok": true, "text": "2 sent."}'); ended = k.read_far(), k.others, k.last_words()
    lines = pp.lines_of({"rows": [], "buttons": [{"do": ["sync"], "text": "Sync all"}]}, "", "Sync all", None, {"what": "Sync all", "text": "Checking", "part": 33.7}); odd = [pp.lines_of({}, "", "x", None, v) for v in (None, {"part": "z"}, {"part": 900, "text": 5})]
    plain = idle == (False, "") and seen == ("Sync all", 33, False) and ended == (True, "", {"ok": True, "text": "2 sent."}) and {"type": "bar", "text": "Checking", "part": 33} in lines and next(b for b in lines if b["type"] == "button")["off"] and odd[2][-2]["part"] == 100
    try: import tkinter; root = tkinter.Tk()
    except Exception as error: return plain, f"window skipped: {error}"
    root.withdraw(); k.look = lambda p: None; p = pp.Panel(root, k, None, (0, 0, 900, 900)); p.take("", {"rows": [{"text": "Row"}], "buttons": [{"do": ["sync"], "text": "Sync all"}]}); f.write_text(json.dumps({"what": "Sync all", "text": "Checking: 3 of 9", "part": 33})); k.read_far(); p.draw(); widgets = p.body.winfo_children(); a = p.bar_parts[0]["text"]
    f.write_text(json.dumps({"what": "Sync all", "text": "Checking: 6 of 9", "part": 66})); k.read_far(); p.draw(); b = p.bar_parts[0]["text"]; same = widgets == p.body.winfo_children(); f.unlink(); p.next_bar = 0; p.tick(); done = p.said; root.destroy()
    return plain and a == "33%  Checking: 3 of 9" and b == "66%  Checking: 6 of 9" and same and done == {"ok": True, "text": "2 sent."}, (idle, seen, ended, lines, a, b, same, done)
check("5 the bar in the window", t5)
def t6():
    l = L("six"); d = l.pc; f = state(d.sm.work_file()); f.write_text(json.dumps({"what": "Sync all", "part": 5})); os.utime(f, (time.time() - 300,) * 2); return "progress" not in page(d) and dp.work_now(d.sm) == {}, dp.work_now(d.sm)
check("6 an old file", t6)
SCENE = r'''
const test = async (name, f) => { try { const [good, detail] = await f(); results.push([name, !!good, JSON.stringify(detail)]); } catch (e) { results.push([name, false, String(e && e.stack || e)]); } };
await test("bar", async () => { state.answers = { "": { ...S.o, progress: { what: "Sync all", text: "Checking: 3 of 9", part: 33 } } }; state.far = { what: "Sync all", text: "Checking: 6 of 9", part: 66 }; mount(plugin.content); await settle(); const a = shown(), off = await click("button", "Back up now"); const t = timers.filter((x) => !x.off && x.ms === 1000).pop(); t.f(); await settle(); const b = shown();
  const wide = [...host.querySelectorAll("div")].some((e) => e.style.width === "66%"); return [a.includes("Busy: Sync all") && a.includes("33% Checking: 3 of 9") && off === false && b.includes("66% Checking: 6 of 9") && wide, [a, b, off, wide]]; });
await test("sleep", async () => { let slept = 0; window.SteamClient = { System: { SuspendPC: () => { slept += 1; } } }; heardBy.done({ ok: true, text: "2 sent.", sleep: true }); const early = slept; timers.filter((x) => x.ms === 5000).forEach((x) => x.f()); const n = slept; heardBy.done({ ok: true, text: "x" }); timers.filter((x) => x.ms === 5000).slice(1).forEach((x) => x.f()); delete window.SteamClient; heardBy.done({ ok: true, text: "y", sleep: true });
  return [early === 0 && n === 1 && slept === 1 && toasts.some((t) => t.body.includes("Going to sleep")) && toasts.some((t) => t.body.includes("Press the power button")), [early, n, slept, toasts]]; });
await test("message", async () => { heardBy.notice({ ok: true, text: "Tale is on the NAS. The Deck can sleep now." }); const n = toasts.length; heardBy.notice({}); heardBy.notice(null); return [toasts[n - 1].body.startsWith("Tale is on") && toasts.length === n, toasts]; });
'''
def t7():
    why = answers(w / "web")
    if why: return skipped(why)
    data = {"o": {"format": 1, "small": "Deck", "rows": [{"text": "Row"}], "buttons": [{"do": ["backup"], "text": "Back up now"}], "switches": []}}; found, end = tests_in(w / "web", "two", page_text(dp.INDEX_JS, data, SCENE)); return len(found) == 3 and all(x[1] for x in found), (found, end)
check("7 the Deck's page", t7)
def t8():
    at = w / "eight"; (at / "State").mkdir(parents=True); (at / "savemanager.py").write_text(""); (at / "plugin").mkdir()
    for name, text in dp.plugin_files(argparse.Namespace(SCRIPT_DIR=at, __version__="16.2")).items(): p = at / "plugin" / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text, encoding="utf-8")
    told = []; before = sys.modules.get("decky")
    async def emit(event, *a): told.append((event, *a))
    sys.modules["decky"] = types.SimpleNamespace(DECKY_PLUGIN_LOG_DIR=str(at / "logs"), emit=emit); space = {"__file__": str(at / "plugin" / "back.py"), "__name__": "_", "LOADER": dp.PLUGIN}; exec(compile((at / "plugin" / "back.py").read_text(encoding="utf-8"), "back.py", "exec"), space); x = space["Plugin"](); f = at / "State" / "panel-work.json"; n = at / "State" / "panel-notice.json"
    none = asyncio.run(x.progress()); f.write_text('{"what": "Sync all", "part": 7}'); now = asyncio.run(x.progress()); os.utime(f, (time.time() - 100,) * 2); old = asyncio.run(x.progress()); n.write_text('{"id": "1", "text": "old"}'); real = asyncio.sleep
    async def loop():
        async def quick(s): await real(0.01)
        asyncio.sleep = quick; job = asyncio.get_running_loop().create_task(x._main()); await real(0.2); n.write_text('{"id": "2", "ok": true, "text": "new"}'); await real(0.4); job.cancel()
    try: asyncio.run(loop())
    finally: asyncio.sleep = real; sys.modules.pop("decky") if before is None else sys.modules.update(decky=before)
    return none == {} and now["part"] == 7 and old == {} and told == [("notice", {"ok": True, "text": "new"})] and space["PLUGIN"] == dp.PLUGIN, (none, now, old, told)
check("8 main.py", t8)
def t9():
    l = L("nine"); d = l.deck; do = lambda x: [b["do"][0] for b in x["buttons"]]; new, old, pc = page(d), page(d, plugin=0), page(l.pc); f = d.sm.SCRIPT_DIR / "State" / f"{d.sm.safe_name(d.sm.get_device_name(d.conf()['Settings'], d.plat))}-pcwatch.json"; state(f).write_text(json.dumps({"newer": "99.1"})); known = page(d); f.write_text(json.dumps({"newer": d.sm.__version__})); same = page(d); keys_ = lambda x: [s["key"] for s in x["switches"]]
    return do(new) == ["backup", "sync", "syncsleep"] and "Press A to look for a new one" in words(new) and "A newer file" not in words(new) and do(old) == ["backup", "sync"] and "A newer file for this panel" in words(old) and do(pc) == ["backup", "sync"] and "look for a new one" not in words(pc) and "DeckNotices" in keys_(new) and "DeckNotices" not in keys_(old) + keys_(pc) \
        and do(known)[-1] == "update" and "Install version 99.1 now" in words(known) and "update" not in do(same), (do(new), do(old), do(pc), do(known), do(same), keys_(new))
check("9 which buttons are there", t9)
def t10():
    l = L("ten"); d = l.deck; sm = d.sm; c = d.conf(); so = mod("solving"); keep = sm.newer_on_nas, su.at_work, su.subprocess.run, sm.read_version, so.nas_or_why; runs, got = [], []; so.nas_or_why = lambda *a: ("x", None); code = [0]
    su.subprocess.run = lambda words_, **k: runs.append((words_, k["env"].get("GSM_PANEL_WORK"))) or argparse.Namespace(returncode=code[0]); sm.WORK["what"] = "Update"
    try:
        sm.newer_on_nas = lambda *a: None; got.append(su.by_button(sm, c, d.plat)); sm.newer_on_nas = lambda *a: ("99.1", Path("/nas/p.zip")); su.at_work = lambda *a, **k: "retroarch"; got.append(su.by_button(sm, c, d.plat)); none = len(runs); su.at_work = lambda *a, **k: None; sm.read_version = lambda p: "99.1"; got.append(su.by_button(sm, c, d.plat))
        for one in (su.STARTS_NOT, su.NOT_NOW, su.STUCK, 1, 77): code[0] = one; got.append(su.by_button(sm, c, d.plat))
    finally: sm.newer_on_nas, su.at_work, su.subprocess.run, sm.read_version, so.nas_or_why = keep; sm.WORK["what"] = ""
    lines = lambda *more: [(1, ["python3", "/x/savemanager.py", *more])]; busy = [su.at_work(sm, c, "SteamDeck", lambda m=m: lines(*m), set()) for m in (("panel", "--json", "--plugin=2"), ("pcwatch", "--auto"), ("syncall",), ("panel", "--do", "sync"))]; pc = dp.do(sm, c, "Windows", ["update"])
    return got[0]["ok"] and "newest" in got[0]["text"] and not got[1]["ok"] and "retroarch" in got[1]["text"] and none == 0 and got[2]["ok"] and runs[0][0][2:4] == ["upgrade", "--auto"] and runs[0][0][4].endswith("p.zip") and runs[0][1] == "Update" and not any(g["ok"] for g in got[3:]) and len({g["text"] for g in got[3:]}) == 4 and busy[:2] == [None, None] and all(busy[2:]) and not pc["ok"], (got, runs, busy, pc)
check("10 the update button", t10)
def t11():
    sm = L("eleven").deck.sm; keep = su.on_nas, su.install, su.at_work, su.proved, su.tell; did = []; su.on_nas = lambda *a: did.append("look") or ("99.1", "p", ""); su.install = lambda *a: did.append("install") or False; su.at_work = lambda *a: None; su.proved = su.tell = lambda *a: None
    x = argparse.Namespace(sm=sm, settings={}, update_looked=True, update_stuck=False, update_chosen=None, update_text="", newer="", next_update=0, awake=0, open={}, closed={}, handing=False, busy=lambda: False, now_open=lambda: None, solved=lambda k: None, config={}, platform="SteamDeck", commands=None, log=lambda t: None)
    try: su.look(x, 1000); a = (list(did), x.newer, x.next_update > 1000); su.look(x, 1060); b = len(did); x.settings = {"DeckSelfUpdate": True, "DeckSelfUpdateAfter": "At once"}; su.look(x, 1120); c = did[b:]; su.look(x, 1180); e = len(did)
    finally: su.on_nas, su.install, su.at_work, su.proved, su.tell = keep
    return a == (["look"], "99.1", True) and b == 1 and c == ["look", "install"] and e == 3, (a, b, c, e)
check("11 at once is soon", t11)
def t12():
    api = types.SimpleNamespace(call=lambda *a: []); real = rm.known_name; rm.known_name = lambda s, g: "Kart World"; game = {"Name": "Switch - 0400C3F00006E000"}; whole = {"id": 9, "name": "Kart World", "fs_name": "Kart World"}; parts = [{"id": n, "name": "Kart World", "fs_name": f"Kart World.part{n}.rar"} for n in (1, 2, 3)]; l = L("twelve"); d = l.pc
    try: a = [rm.sure_by_name(d.sm, api, {"links": {}}, game, r, rs) for r, rs in ((whole, [*parts, whole]), (parts[0], parts), (whole, [whole, dict(whole, id=10)]))]; best = rm.suggest(game, [*parts, whole], "Kart World")[0]["id"]
    finally: rm.known_name = real
    state(d.sm.SCRIPT_DIR / "State" / "romm-maybe.json").write_text(json.dumps({"games": ["Kart World"]})); row_ = "1 game could be linked" in words(page(d)); return a[0] == "" and "loose parts" in a[1] and "more than one" in a[2] and best == 9 and row_, (a, best, row_)
check("12 RomM and packed parts", t12)
def t13():
    l = L("thirteen"); d = l.deck; x = d.watcher; f = d.sm.SCRIPT_DIR / "State" / "panel-notice.json"; told = []; real = d.sm.write_json_atomic; so = mod("solving"); on_ = so.on_the_nas; there = [True]; so.on_the_nas = lambda *a: there[0]
    def write(path, data, **k): Path(path).name == f.name and told.append(data["text"]); return real(path, data, **k)
    d.sm.write_json_atomic = write; x.command = lambda *a: 0
    try: x.save("talegame", [T], False); a = list(told); told.clear(); there[0] = False; x.save("talegame", [T], False); b = list(told); told.clear(); x.open["talegame"] = {}; x.save("talegame", [T], False); x.open.clear(); x.settings = dict(x.settings, DeckNotices=False); x.save("talegame", [T], False); x.settings = dict(x.settings, DeckNotices=True); x.platform, was = "Windows", x.platform; x.save("talegame", [T], False); x.platform = was; c = list(told); x.command = lambda *a: 1; x.save("talegame", [T], False); e = told[-1]
    finally: d.sm.write_json_atomic = real; so.on_the_nas = on_
    return len(a) == 2 and a[0].startswith("Saving Tale") and a[1] == "Tale is on the NAS. The Deck can sleep now." and "goes to the NAS later" in b[1] and c == [] and "could not be backed up" in e, (a, b, c, e)
check("13 the message after a game", t13)
print("\n".join(res))
