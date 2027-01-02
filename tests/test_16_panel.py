"""16.0 checks: the panel in the Deck's quick menu, the half that Decky installs (deckpanel.py: plugin.json, package.json, main.py, dist/index.js, the zip).
What and why (made-up games and folders; no Decky, no Deck, no NAS): the page is installed once and must then draw whatever a later version of the program sends in format 1, and what it
starts must be a real, whole, harmless start of the program. The program's own answers (panel --json, --do, --set) are not made here: SAMPLES below are made-up ones.
1     The zip: one folder with the five files, named as Decky looks for it, no flag "root", "type": "module", the place of this program in it; a second time it replaces its own file
2     A file of that name that is not ours stays, and nothing is left behind; on the PC (platform Windows) nothing is made
3     The command as a real process, with a made-up device: panel --zip FOLDER makes the file and says how to install it; deckpanel.py is a program file
4     main.py with a stand-in for Decky's own module starts the program with exactly these words, without a shell, with what a program needs and without Decky's own LD_..., PYTHON... and _PYI...
5     An action writes to a file, never to a pipe; a second press while it runs is refused; "done" tells the end; a look that began before the end does not hide the new state
6     Only lists of 1 to 8 short texts are taken; never as root; words that a shell or the command line would read otherwise arrive as they are
7     No answer in time, an answer that is no JSON, a program that is gone: a sentence, never an exception; two looks at the same page are one program
8     The page (dist/index.js) in a real browser engine (Edge or Chrome, without a window, profile in the work folder, no network), with a small stand-in for React and Steam's parts: every word of
      the samples is on the page in its colour; a row opens its page and Back or B returns; buttons and settings send their words; it looks at once, after an action, every 4 s while busy, else
      every 60 s; unknown keys, kinds and levels, and values of the wrong type, are passed over. Without such a browser this one says "skipped"
By hand:  python -B -I tests/test_16_panel.py PROGRAM WORK FOLDER      also writes pictures of the samples to FOLDER, to be compared with the approved drawings by eye."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deck_lab import *
from panel_lab import *
import asyncio, types, zipfile

dim = lambda text: {"text": text, "level": "dim"}; ok = lambda text: {"text": text, "level": "ok"}; warn = lambda text: {"text": text, "level": "warn"}
head = lambda text: {"kind": "head", "text": text}; cells = lambda *c: {"kind": "cells", "cells": list(c)}
OVERVIEW = {"format": 1, "version": "16.0", "device": "Deck", "title": "Game Save Manager", "small": "Deck, version 16.0", "open": [], "rows": [
    head("Needs you"), {"text": "Ocarina of Time: two different saves", "small": "Press A to compare and choose", "level": "warn", "page": "choice Ocarina of Time"},
    {"text": "Three Houses: not on the NAS yet", "small": "Press A to send it now", "level": "warn", "do": ["solve", "send Three Houses"]},
    head("What happened"), {"text": "Metroid Prime 4", "small": "18:28, saved and on the NAS", "level": ""}, {"text": "Sonic 4 ep2", "small": "18:36, fetched from PC", "level": ""},
    {"text": "Ocarina of Time (Longshot)", "small": "18:40, copied to Ryujinx on this Deck", "level": ""},
    head("Linked games"), {"text": "All linked programs are in step", "small": "Press A to see them", "level": "ok", "page": "linked"},
    head("Now"), {"text": "Watcher is running", "small": "No game open", "level": "ok"}],
    "buttons": [{"do": ["backup"], "text": "Back up now"}, {"do": ["sync"], "text": "Sync all"}],
    "switches": [{"key": "DeckWatchFetch", "text": "Fetch newer saves by itself", "on": True}, {"key": "HolidayMode", "text": "Holiday mode on this Deck (no NAS)", "on": False},
                 {"key": "DeckSelfUpdate", "text": "Update this Deck by itself", "small": "How long a new version is out before the Deck takes it", "value": "off",
                  "values": [{"value": "off", "text": "Off"}, {"value": "0", "text": "At once"}, {"value": "1", "text": "After 1 day"}, {"value": "3", "text": "After 3 days"}, {"value": "7", "text": "After 7 days"}]}]}
CHOICE = {"format": 1, "version": "16.0", "device": "Deck", "title": "Ocarina of Time", "small": "Both devices changed this save", "back": "Back, decide later", "rows": [
    cells(dim(""), dim("This Deck"), dim("PC")), cells(dim("Saved"), "17:08", "18:31"), cells(dim("Slot 1: play time"), "6 h 10 m", ok("7 h 45 m")), cells(dim("Slot 1: hearts"), "8", ok("9.5")),
    cells(dim("Slot 2: play time"), "0 h 40 m", "0 h 40 m"), cells(dim("Slot 2: hearts"), "3", "3"),
    {"text": "Furthest: PC", "small": "Nothing in it is lower than on this Deck.", "level": "ok"}, {"small": "The save you do not choose is kept and can be put back."}],
    "buttons": [{"do": ["choose", "choice Ocarina of Time", "mine", "a1b2"], "text": "Use the save of this Deck"}, {"do": ["choose", "choice Ocarina of Time", "theirs", "a1b2"], "text": "Use the save of the PC"}], "switches": []}
LINKED = {"format": 1, "version": "16.0", "device": "Deck", "title": "Linked games", "small": "One save, shared by an emulator and a recomp", "back": "Back", "rows": [
    head("Ocarina of Time"), cells(dim("Program"), dim("Hearts"), dim("")), cells("Ryujinx (Deck)", "9.5", ok("in step")), cells("Longshot (Deck)", "9.5", ok("in step")), cells("Lichii (PC)", "9.5", ok("in step")),
    cells("Longshot (PC)", "9.5", ok("in step")), head("Echoes of Wisdom"), cells("Lichii (PC)", "6", ok("in step")), cells("ReTri (PC)", "6", ok("in step")),
    cells("Ryujinx (Deck)", "5", warn("fetched after you close the game"))], "buttons": [{"do": ["instep"], "text": "Bring in step now", "off": ""}]}
ERROR = {"format": 1, "error": "Games.json cannot be read (line 12)."}
THREE = dict(CHOICE, small="Three devices changed this save", rows=[cells(dim(""), dim("This Deck"), dim("PC"), dim("Phone")), cells(dim("Slot 1: play time"), "6 h 10 m", ok("7 h 45 m"), "2 h 05 m"), cells(dim("Slot 1: hearts"), "8", ok("9.5"), "4")])
LATER = {"format": 1, "news": {"a": 1}, "small": 7, "rows": [{"kind": "chart", "text": "NOT DRAWN"}, None, "NOT DRAWN", 5, [1], {"text": "Still here", "level": "purple", "badge": {"x": 1}, "small": 12}, {"text": {"no": "text"}, "small": ["x"]},
    {"kind": "cells", "cells": "NOT DRAWN"}, {"kind": "cells", "cells": [None, 3, {"text": {"a": 1}, "level": "constructor"}, "cell"]}, {"kind": "cells"}, {"kind": "head"}, {"kind": "head", "text": "After it"}, {"text": "Last row", "page": 9}],
    "buttons": [{"text": "NOT DRAWN"}, {"text": "NOT DRAWN", "do": "backup"}, {"text": "Later button", "do": ["new", "words"], "colour": "red"}, {"text": "Not now", "do": ["x"], "off": "A game is open"}, 4], "switches": {"not": "a list"}, "footer": [1, 2]}
SAMPLES = {"overview": OVERVIEW, "choice": CHOICE, "linked": LINKED, "error": ERROR, "three": THREE, "later": LATER}

d, sm, _ = device("panel", [])
import deckpanel
out = w / "made"; out.mkdir()
def t1():
    made = deckpanel.make_zip(sm, out); again = deckpanel.make_zip(sm, out); z = zipfile.ZipFile(made); names = z.namelist(); read = lambda n: z.read(f"{deckpanel.FOLDER}/{n}").decode()
    plugin, package, where = (json.loads(read(n)) for n in ("plugin.json", "package.json", "where.json")); compile(read("main.py"), "main.py", "exec"); compile(read("back.py"), "back.py", "exec"); text = read("main.py") + read("back.py") + read("dist/index.js"); z.close()
    return (made == again == out / f"{plugin['name']}.zip" and sorted(names) == sorted(f"{deckpanel.FOLDER}/{n}" for n in ("plugin.json", "package.json", "main.py", "back.py", "dist/index.js", "where.json")) and plugin["flags"] == []
            and plugin["author"] and plugin["api_version"] == 1 and package["type"] == "module" and package["version"] == sm.__version__ and where == {"python": sys.executable, "program": str(d / "savemanager.py")}
            and [p.name for p in out.iterdir()] == [made.name] and "\r" not in text), (names, plugin, package, where)
check("1 the zip is as Decky wants it", t1)
def t2():
    other = w / "other"; other.mkdir(); mine = other / "Game Save Manager.zip"; mine.write_text("holiday pictures"); said = ""
    try: deckpanel.make_zip(sm, other)
    except OSError as error: said = str(error)
    code, text = hush(deckpanel.run, sm, {}, "Windows", argparse.Namespace(zip=str(w / "pc"))); code2, text2 = hush(deckpanel.run, sm, {}, "SteamDeck", argparse.Namespace(zip=str(other)))
    return "another file" in said and mine.read_text() == "holiday pictures" and len(list(other.iterdir())) == 1 and code == 1 and "on the Deck" in text and not (w / "pc").exists() and code2 == 1 and "another file" in text2, (said, code, text, code2, text2)
check("2 another file of that name stays; nothing is made on the PC", t2)
def t3():
    env = dict(os.environ, HOME=str(w / "home"), USERPROFILE=str(w / "home")); (w / "home" / "Downloads").mkdir(parents=True, exist_ok=True)
    go = lambda *words: subprocess.run([sys.executable, "-B", "-I", str(d / "savemanager.py"), "--os", "SteamDeck", "panel", *words], capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL, env=env, encoding="utf-8", errors="replace")
    a, b = go("--zip", str(w / "cmd")), go("--zip")
    return a.returncode == b.returncode == 0 and (w / "cmd" / "Game Save Manager.zip").is_file() and (w / "home" / "Downloads" / "Game Save Manager.zip").is_file() and "Install Plugin from ZIP File" in a.stdout and "deckpanel.py" in sm.PROGRAM_FILES, (a.returncode, a.stdout[-300:], a.stderr[-300:], b.stdout[-200:])
check("3 the command panel --zip", t3)

# ---- main.py with a stand-in for Decky, and a stand-in for the program that writes down how it was started
PROGRAM = '''import json, os, sys, time
from pathlib import Path
here = Path(__file__).parent; words = sys.argv[1:]; plan = json.loads((here / "plan.json").read_text())
one = here / "starts" / f"{time.time_ns()}-{os.getpid()}"; one.parent.mkdir(exist_ok=True)      # 16.9: each start its own file: two at once broke a line of one file on Windows
with open(one.with_suffix(".new"), "w") as f: f.write(json.dumps({"words": words, "env": dict(os.environ), "cwd": os.getcwd(), "pipe": __import__("stat").S_ISFIFO(os.fstat(1).st_mode), "file": __import__("stat").S_ISREG(os.fstat(1).st_mode)}))
one.with_suffix(".new").rename(one.with_suffix(".json"))
while (here / "hold").exists() and "--json" not in words: time.sleep(0.02)
time.sleep(plan.get("wait", 0)); print("a line before"); print(plan.get("say", ""), flush=True)
'''
def backend(tag, say='{"format": 1, "rows": []}', wait=0, uid=1000):
    at = w / tag; at.mkdir(); (at / "savemanager.py").write_text(PROGRAM); files = deckpanel.plugin_files(argparse.Namespace(SCRIPT_DIR=at, __version__="16.0"))
    for name, text in files.items(): p = at / "plugin" / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text, encoding="utf-8")
    told = []
    async def emit(event, *a): told.append((event, *a))
    sys.modules["decky"] = types.SimpleNamespace(DECKY_PLUGIN_LOG_DIR=str(at / "logs"), emit=emit); os.getuid = lambda: 1000; os.geteuid = lambda: uid
    space = {"__file__": str(at / "plugin" / "back.py"), "__name__": "_"}; exec(compile((at / "plugin" / "back.py").read_text(encoding="utf-8"), "back.py", "exec"), space)      # 16.3: the half that works; main.py loads it (test_16_3_play.py)
    x = argparse.Namespace(at=at, told=told, space=space, plugin=space["Plugin"](), plan=lambda **k: (at / "plan.json").write_text(json.dumps(k)))
    x.plan(say=say, wait=wait); x.starts = lambda: [json.loads(one.read_text()) for one in sorted((at / "starts").glob("*.json"))]
    return x
real = {k: getattr(os, k, None) for k in ("getuid", "geteuid")}
async def ended(x):
    for _ in range(1500):
        if x.told: return x.told.pop(0)
        await asyncio.sleep(0.02)
    return "never"
async def until(test):
    for _ in range(1500):
        if test(): return True
        await asyncio.sleep(0.02)
    return False
def t4():
    x = backend("start"); bad = {"LD_LIBRARY_PATH": "/tmp/_MEI1", "LD_PRELOAD": "x", "PYTHONHOME": "/nowhere", "PYTHONPATH": "/nowhere", "_PYI_ARCHIVE_FILE": "x", "_MEIPASS2": "x", "DECKY_HOME": "x"}; os.environ.update(bad)
    try: answer = asyncio.run(x.plugin.look()); page = asyncio.run(x.plugin.look("choice Tale; & 'two'"))
    finally: [os.environ.pop(k) for k in bad]
    a, b = x.starts(); env = a["env"]
    return (answer == {"format": 1, "rows": [], "busy": ""} == page and a["words"] == ["panel", "--json", "--plugin=2"] and b["words"] == ["panel", "--json", "--plugin=2", "--page=choice Tale; & 'two'"] and not set(bad) & set(env) and env["XDG_RUNTIME_DIR"] == "/run/user/1000"
            and env["DBUS_SESSION_BUS_ADDRESS"] == "unix:path=/run/user/1000/bus" and env.get("PATH") and Path(a["cwd"]) == x.at), (answer, a["words"], b["words"], sorted(set(bad) & set(env)), a["cwd"])
check("4 a look: the right words, a clean environment", t4)
def t5():
    x = backend("work", json.dumps({"ok": True, "text": "2 saved, 1 waits for your choice"})); hold = x.at / "hold"; hold.write_text("")
    async def go():
        a = await x.plugin.press(["backup"], "Back up now"); b = await x.plugin.press(["sync"], "Sync all"); c = await x.plugin.flip("HolidayMode", "on"); await until(lambda: x.starts()); during = await x.plugin.look()
        x.plan(say='{"rows": ["old"]}', wait=1.5); slow = asyncio.ensure_future(x.plugin.look()); await until(lambda: len(x.starts()) == 3); hold.unlink(); done = await ended(x)
        x.plan(say='{"rows": ["new"]}'); fresh = await x.plugin.look(); await slow
        x.plan(say='{"ok": false, "text": "A game is open"}'); e = await x.plugin.flip("DeckSelfUpdate", "3", "Update this Deck by itself"); return a, b, c, during["busy"], done, fresh, e, await ended(x)
    a, b, c, busy, done, fresh, e, last = asyncio.run(go()); s = x.starts()
    return (a == e == {"ok": True} and b["ok"] is c["ok"] is False and "Back up now" in b["text"] and busy == "Back up now" and done == ("done", {"ok": True, "text": "2 saved, 1 waits for your choice"}) and fresh["rows"] == ["new"] and fresh["busy"] == ""
            and last == ("done", {"ok": False, "text": "A game is open"}) and s[0]["words"] == ["panel", "--do", "backup"] and s[0]["file"] and not s[0]["pipe"] and s[-1]["words"] == ["panel", "--set=DeckSelfUpdate", "--value=3"]
            and "A game is open" in (x.at / "logs" / "last-run.txt").read_text() and len(s) == 5), (a, b, c, busy, done, fresh, e, last, [q["words"] for q in s])
check("5 an action: to a file, one at a time, and the end is told", t5)
def t6():
    x = backend("words", '{"ok": true, "text": "fine"}'); odd = ["choose", "choice Pok\u00e9mon $(touch x) `y` \"q\" & | > z %PATH% *", "--side", "-t"]
    async def go():
        no = [await x.plugin.press(v) for v in ("backup", None, [], [1], ["backup", ""], ["--help"], ["a"] * 9, ["a" * 301], ["a\nb"], ["a", None], {"a": 1}, [["a"]])] + [await x.plugin.flip(*v) for v in ((None, "on"), ("K", True), ("K", ""), ("--zip", "on"))]
        looks = [await x.plugin.look(v) for v in (5, None, ["a"], "--do", "a\0b")]; before = len(x.starts()); await x.plugin.press(odd); await ended(x); return no, looks, before
    no, looks, before = asyncio.run(go()); r = backend("root", uid=0)
    async def root(): one = await r.plugin.look(); await r.plugin.press(["backup"]); return one, await ended(r)
    one, two = asyncio.run(root())
    return all(n["ok"] is False for n in no) and all("error" in q for q in looks) and before == 0 and x.starts()[-1]["words"] == ["panel", "--do", *odd] and "root" in one["error"] and two[1]["ok"] is False and "root" in two[1]["text"] and not r.starts(), (no, looks, before, x.starts(), one, two)
check("6 only short texts, no shell, never root", t6)
def t7():
    x = backend("slow", wait=60); x.space["LOOK_SECONDS"] = 1; began = time.time(); late = asyncio.run(x.plugin.look()); took = time.time() - began
    y = backend("dumb", "usage: savemanager.py\n{half"); none = asyncio.run(y.plugin.look())
    async def two(): return await asyncio.gather(y.plugin.look(), y.plugin.look(), y.plugin.look("p"))
    before = len(y.starts()); asyncio.run(two()); both = len(y.starts()) - before
    y.plan(say="[1, 2]"); array = asyncio.run(y.plugin.look()); (y.at / "savemanager.py").unlink(); gone = asyncio.run(y.plugin.look())
    async def act(): await y.plugin.press(["backup"]); return await ended(y)
    z = backend("long", '{"ok": true}', wait=2); z.space["WORK_SECONDS"] = 0.5
    async def long(): await z.plugin.press(["sync"]); return await ended(z)
    return "No answer in 1" in late["error"] and took < 20 and "gave no answer" in none["error"] and both == 2 and "gave no answer" in array["error"] and "is not in" in gone["error"] and "is not in" in asyncio.run(act())[1]["text"] and "Still at work" in asyncio.run(long())[1]["text"], (late, took, none, both, array, gone)
check("7 what goes wrong is a sentence", t7)
for k, v in real.items(): setattr(os, k, v) if v else delattr(os, k)

# ---- the page in a real browser engine (panel_lab.py)
SCENES = r'''
const GREEN = "rgb(139, 195, 74)", YELLOW = "rgb(255, 200, 44)", RED = "rgb(255, 107, 107)", GREY = "rgb(154, 164, 173)";
const test = async (name, f) => { try { const [good, detail] = await f(); results.push([name, !!good, JSON.stringify(detail)]); } catch (e) { results.push([name, false, String(e && e.stack || e)]); } };
const wordsOf = (v, key) => (typeof v === "string" ? (["text", "small", "title", "back", "error"].includes(key) || key === "cells" ? [v] : []) : Array.isArray(v) ? v.flatMap((x) => wordsOf(x, key)) : v && typeof v === "object" ? Object.entries(v).filter(([k]) => k !== "values").flatMap(([k, x]) => wordsOf(x, k)) : []).filter(Boolean);
const missing = (sample) => wordsOf(sample).filter((t) => !shown().includes(t.replace(/\s+/g, " ")));
const start = async (answers) => { unmount(); await settle(); Object.assign(state, { busy: "", answers, reply: { ok: true }, broken: null }); calls.length = toasts.length = timers.length = 0; mount(plugin.content); await settle(); };
const all = { "": S.overview, "choice Ocarina of Time": S.choice, linked: S.linked };
await test("the plugin as Decky takes it", async () => [plugin.name === "Game Save Manager" && plugin.content && plugin.icon && typeof plugin.onDismount === "function" && heardBy.done, Object.keys(plugin)]);
await test("the overview", async () => { unmount(); state.answers = all; mount(plugin.content); const first = shown(); await settle(); const gone = missing({ ...S.overview, title: "" }), text = shown();
  return [first.includes("Looking") && !gone.length && colourOf("Ocarina of Time: two different saves") === YELLOW && colourOf("Watcher is running") === GREEN && text.indexOf("Back up now") < text.indexOf("Needs you") && text.indexOf("Settings") > text.indexOf("No game open") && text.includes("Off") && !text.includes("Back,") && !text.includes("Looking") && find("toggle", "Fetch newer").p.checked && !find("toggle", "Holiday").p.checked, [first, gone, text, colourOf("Watcher is running")]]; });
await test("a row opens its page, Back and B return", async () => { await start(all); await click("field", "two different saves"); const page = shown(), gone = missing(S.choice), green = colourOf("9.5"), white = colourOf("6 h 10 m"), grey = colourOf("Slot 1: hearts"), asked = calls.filter((c) => c[0] === "look").map((c) => c[1]);
  const grid = [...host.querySelectorAll("div")].filter((e) => e.style.display === "grid"), columns = new Set(grid.map((e) => getComputedStyle(e).gridTemplateColumns));
  await click("button", "Back, decide later"); const over = shown(); await click("field", "All linked programs"); const linked = missing(S.linked); redraw(); let stopped = false; parts.find((q) => q.p.onCancelButton).p.onCancelButton({ stopPropagation: () => { stopped = true; } }); await settle(); const over2 = shown(); redraw();
  return [!gone.length && !linked.length && green === GREEN && grey === GREY && white !== GREEN && grid.length === 6 && columns.size === 1 && [...columns][0].split(" ").length === 3 && page.indexOf("Use the save of the PC") > page.indexOf("Furthest") && JSON.stringify(asked) === '["","choice Ocarina of Time"]' && over.includes("What happened") && over2.includes("What happened") && stopped && !parts.some((q) => q.p.onCancelButton), [gone, linked, green, white, grey, [...columns], asked, over2]]; });
await test("buttons and settings send their words", async () => { await start(all); const sent = () => calls.filter((c) => c[0] !== "look"); await click("button", "Sync all"); await click("field", "Three Houses"); find("toggle", "Holiday").p.onChange(true); await settle(); find("choice", "Update this Deck").p.onChange({ data: "3" }); await settle(); find("choice", "Update this Deck").p.onChange({ data: "off" }); await settle();
  const options = find("choice", "Update this Deck").p.rgOptions.map((o) => o.label).join(); await click("field", "two different saves"); await click("button", "Use the save of the PC");
  return [JSON.stringify(sent()) === JSON.stringify([["press", ["sync"], "Sync all"], ["press", ["solve", "send Three Houses"], "Three Houses: not on the NAS yet"], ["flip", "HolidayMode", "on", "Holiday mode on this Deck (no NAS)"], ["flip", "DeckSelfUpdate", "3", "Update this Deck by itself"], ["press", ["choose", "choice Ocarina of Time", "theirs", "a1b2"], "Use the save of the PC"]]) && options === "Off,At once,After 1 day,After 3 days,After 7 days", [sent(), options]]; });
await test("when it looks", async () => { await start(all); const looks = () => calls.filter((c) => c[0] === "look").length, a = [looks(), alive().map((t) => t.ms)]; await fire(); const b = [looks(), alive().map((t) => t.ms)]; state.busy = "Back up now"; await click("button", "Back up now"); const c = [looks(), alive().map((t) => t.ms)], busy = shown(), off = await click("button", "Sync all"), row = await click("field", "Three Houses"); await fire(); const d = [looks(), alive().map((t) => t.ms)];
  state.busy = ""; heardBy.done({ ok: true, text: "2 saved" }); await settle(); const e = [looks(), alive().map((t) => t.ms)], said = shown(), green = colourOf("2 saved"); unmount(); await settle(); const left = alive().length; heardBy.done({ ok: false, text: "not seen" }); await settle();
  return [JSON.stringify([a, b, c, d, e]) === "[[1,[60000]],[2,[60000]],[3,[4000]],[4,[4000]],[5,[60000]]]" && busy.includes("Busy: Back up now") && off === false && row === false && said.includes("2 saved") && !said.includes("Busy") && green === GREEN && left === 0 && looks() === 5 && toasts.map((t) => t.body).join() === "2 saved,not seen", [a, b, c, d, e, busy, off, row, said, left, toasts]]; });
await test("errors", async () => { await start({ "": S.error }); const one = [missing(S.error).length, colourOf(S.error.error), shown()]; await start(all); state.answers = { "": S.error }; await fire(); const kept = shown(); state.answers = all; await fire(); const well = shown(); await click("field", "two different saves"); state.answers = { ...all, "choice Ocarina of Time": S.error }; await fire(); const page = shown(); state.broken = new Error("no line to Decky"); await click("button", "Back"); const broken = shown();
  state.broken = null; await start({ "": null }); const none = shown(); await start(all); state.reply = { ok: false, text: "Still busy: Sync all" }; await click("button", "Back up now"); const no = shown();
  return [one[0] === 0 && one[1] === RED && kept.includes("cannot be read") && kept.includes("Metroid") && !well.includes("cannot be read") && page.includes("cannot be read") && !page.includes("Use the save") && page.includes("Back") && broken.includes("no line to Decky") && broken.includes("Metroid") && none.includes("gave no answer") && no.includes("Still busy: Sync all"), [one, kept, page, broken, none, no]]; });
await test("what a later version sends", async () => { await start({ "": S.later }); const text = shown(), off = await click("button", "Not now"); await click("button", "Later button"); const sent = calls.filter((c) => c[0] === "press"); await click("field", "Last row"); const page = shown();
  return [!text.includes("NOT DRAWN") && !text.includes("object") && ["Still here", "12", "7", "cell", "After it", "Last row", "Later button", "A game is open"].every((t) => text.includes(t)) && off === false && JSON.stringify(sent) === '[["press",["new","words"],"Later button"]]' && page.includes("Back"), [text, off, sent, page]]; });
await test("three devices beside each other", async () => { await start({ "": S.overview, "choice Ocarina of Time": S.three }); await click("field", "two different saves"); const grid = [...host.querySelectorAll("div")].filter((e) => e.style.display === "grid"); return [grid.length === 3 && grid.every((e) => getComputedStyle(e).gridTemplateColumns.split(" ").length === 4) && !missing(S.three).length, [missing(S.three), shown()]]; });
await test("a Steam part that is gone", async () => { for (const n of Object.keys(DFL)) DFL[n + "_"] = DFL[n], delete DFL[n]; try { await start(all); const gone = missing({ ...S.overview, title: "" }); return [!gone.length, gone]; } finally { for (const n of Object.keys(DFL)) DFL[n.slice(0, -1)] = DFL[n], delete DFL[n]; } });
await test("taken away by Decky", async () => { unmount(); plugin.onDismount(); return [!heardBy.done, Object.keys(heardBy)]; });
'''
def pictures(folder):
    folder.mkdir(parents=True, exist_ok=True); go = 'state.answers = { "": S.overview, "choice Ocarina of Time": S.%s, linked: S.linked }; mount(plugin.content); await settle();'; choose = ' await click("field", "two different saves");'
    for name, scene, wide, tall in (("1-overview", go % "choice", 420, 1010), ("2-choose", go % "choice" + choose, 420, 700), ("3-linked", go % "choice" + ' await click("field", "All linked programs");', 420, 720), ("4-error", 'state.answers = { "": S.error }; mount(plugin.content); await settle();', 420, 140),
                                    ("5-busy", 'state.busy = "Back up now"; ' + go % "choice", 420, 1040), ("6-choose-narrow", go % "choice" + choose, 300, 800), ("7-three-devices-narrow", go % "three" + choose, 300, 520), ("8-later-version", 'state.answers = { "": S.later }; mount(plugin.content); await settle();', 420, 480)):
        picture(folder, web, name, page_text(deckpanel.INDEX_JS, SAMPLES, scene, wide, True), wide, tall)
web = w / "web"; why = answers(web)
if why: report("8 the page in a browser engine", True, f"skipped: {why}")
else:
    found, end = tests_in(web, "tests", page_text(deckpanel.INDEX_JS, SAMPLES, SCENES))
    report("8 the page in a browser engine answers", len(found) == 10, (len(found), end if not found else found if len(found) < 10 else ""))
    for name, good, detail in found: report(f"8 {name}", good, detail.encode("ascii", "replace").decode())
if len(sys.argv) > 3 and browser(): pictures(Path(sys.argv[3]))
print("\n".join(res))
