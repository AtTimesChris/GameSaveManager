"""
16.0  The panel in the Deck's quick menu (the "..." button): a page of Decky Loader that shows the saves at a glance and has a few buttons.
    python savemanager.py panel --zip [folder]      make the file that Decky installs (default: Downloads)
Two halves. The page (INDEX_JS and MAIN_PY below) is installed once with that file. It only draws what the program tells it in FORMAT 1, and it
knows no games, problems or settings of its own: a new line, button or switch comes with an Upgrade of the program, never with a new file for Decky.
Written by hand, without build tools. It uses only what Decky 3.x and 4.x both have (Decky's own sources, read 2026-12-23).

What the page starts, always without a shell, as the user deck and never as root:
    panel --json [--page=KEY]        one line of JSON in format 1; it must be quick and change nothing. Asked for when the panel opens, after each action, every
                                     4 seconds while an action runs, else every 60 seconds. KEY: events, linked, problems, "copies GAME", or the key of a problem that
                                     has a choice ("choice GAME", "fetch GAME", "linked GAME"): only that last kind asks the NAS, for the other save lies there
    panel --do WORD WORD ...         an action: backup, sync, instep, solve KEY, choose KEY SIDE TOKEN. Its last line is one line of JSON: {"ok": true or false, "text": "2 saved, 1 waits for your choice"}
    panel --set=KEY --value=VALUE    a setting: "on" or "off", or one of the values of a choice. Its last line is the same

FORMAT 1 (one JSON object; only ever added to). The page passes over every key, kind of row and level that it does not know.
    {"format": 1, "version": "16.0", "device": "Deck", "title": "Ocarina of Time", "small": "Both devices changed this save",
     "back": "Back, decide later", "rows": [...], "buttons": [...], "switches": [...]}      or      {"format": 1, "error": "why it did not work"}
  title     drawn on a page. On the overview Decky itself shows "Game Save Manager" above ours, so there it is left out
  small     the grey line under the title (added to the design). On the overview: "Deck, version 16.0"
  back      the words on the Back button of a page (added). Without it: "Back". Every page but the overview gets the button, also when the answer is an error;
            the B button of the controller does the same
  rows      from top to bottom. A row without "kind" is an ordinary one:
      {"text": "Three Houses: not on the NAS yet", "small": "Press A to send it now", "level": "warn", "page": KEY, "do": [WORDS]}
            level   ok = green, warn = yellow, fail = red, dim = grey, anything else = white. Only "small" (no "text") = a grey line of explanation
            page    A opens that page: panel --json --page=KEY
            do      A starts that action (added), as a button does. "page" goes before "do"
      {"kind": "head", "text": "Needs you"}       a heading: a new part of the page starts here (added)
      {"kind": "cells", "cells": [{"text": "Saved", "level": "dim"}, "17:08", {"text": "18:31", "level": "ok"}]}
            one line of a table (added): the saves of this Deck and of the other devices beside each other, or the linked programs of a game. Lines that follow
            each other are one table with the same columns, as many as the longest line has: two devices, three, or programs. The line with the names on top is
            an ordinary line whose cells are "dim". "page" and "do" work here too
  buttons   {"text": "Use the save of the PC", "do": ["choose", KEY, "theirs", TOKEN], "small": "", "off": "why it cannot be pressed now"}
            "do": 1 to 8 short texts. Drawn above the rows on the overview and below them on a page
  switches  {"key": "DeckWatchFetch", "text": "Fetch newer saves by itself", "small": "", "on": true}
            with "values" it is a choice of several values instead of on / off (added):
            {"key": "DeckSelfUpdate", "text": "Update this Deck by itself", "value": "off",
             "values": [{"value": "off", "text": "Off"}, {"value": "0", "text": "At once"}, {"value": "1", "text": "After 1 day"}, ...]}
16.2, added: "progress": {"what": "Sync all", "text": "Checking for newer saves: 152 of 339", "part": 34} in any page while an action runs, whoever started it. The page asks main.py for it
every second (progress), pcpanel.py reads the file itself (sm.work_file). An answer with "sleep": true lets the Deck sleep. PLUGIN is the number of the file that Decky has (panel --json --plugin=2).
16.1: pcpanel.py draws the same pages in a window on the PC: whoever adds a line, button or switch here adds it for both. The answer of an action may hold "then": a page in this form
that is shown next (only on the PC: "is the game closed?").
"""
import argparse, contextlib, io, json, os, re, sys, textwrap, threading, time, zipfile
from datetime import datetime
from pathlib import Path

PLUGIN = 3                                                  # as LOADER in MAIN_PY: raise both only when that small part must be installed once more; everything else comes with the program (16.3)
NAME = "Game Save Manager"                                  # Decky takes the name of the zip as the name of the plugin when it looks for an older copy
FOLDER = "game-save-manager"                                # the one folder in the zip
AUTHOR = "Game Save Manager"

PLUGIN_JSON = {"name": NAME, "author": AUTHOR, "flags": [], "api_version": 1,      # no flag "root": main.py runs as the user deck
               "publish": {"tags": [], "description": "Your game saves at a glance", "image": ""}}

BACK_PY = r'''"""
Game Save Manager in Decky's quick menu: the half that starts the program. The source is deckpanel.py (BACK_PY); main.py loads it from the program that is installed now.
It takes only short texts from the page, never uses a shell and never runs as root.
"""
import asyncio, json, os, time
from pathlib import Path

import decky

HERE = Path(__file__).resolve().parent
PLUGIN = globals().get("LOADER", 2)                         # the number of the file that Decky has (main.py gives it): the program sees whether a newer one should be installed
LOOK_SECONDS = 20                                           # a look that takes longer is stopped: it only reads
CHOICE_SECONDS = 120                                        # 16.11: two saves beside each other: the one on the NAS has to be read
WORK_SECONDS = 1800                                         # after this the buttons work again; the work itself is never stopped


def short_texts(words):
    """Only a list of 1 to 8 short texts without control characters; the first one is a word, never an option."""
    return (isinstance(words, list) and 0 < len(words) <= 8 and all(isinstance(w, str) and 0 < len(w) <= 300 and min(w) >= " " for w in words)
            and not words[0].startswith("-"))


def clean_env():
    """Decky's own python must not leak into the system's: https://github.com/SteamDeckHomebrew/decky-loader/issues/756"""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("LD_", "PYTHON", "_PYI", "_MEI", "DECKY_"))}
    run = f"/run/user/{os.getuid()}"                        # systemctl --user needs these two; Decky is a system service and has neither
    env.update(PYTHONUTF8="1", XDG_RUNTIME_DIR=run, DBUS_SESSION_BUS_ADDRESS=f"unix:path={run}/bus")
    return env


def last_json(text):
    for line in reversed(text.splitlines()):
        if line.startswith("{"):
            try:
                found = json.loads(line)
            except ValueError:
                continue

            if isinstance(found, dict):
                return found

    return {"error": "Game Save Manager gave no answer. The panel needs version 16.0 or newer on this Deck."}


class Plugin:
    busy = ""                                               # the words on the button whose work runs now
    job = None

    def __init__(self):
        self.looks = {}

    async def _start(self, words, out, errors):
        if os.geteuid() == 0:
            raise RuntimeError("Decky started this panel as root. Nothing was done: files of root would block your own saves.")

        where = json.loads((HERE / "where.json").read_text(encoding="utf-8"))
        program = Path(where["program"])

        if not program.is_file():
            raise RuntimeError(f"Game Save Manager is not in {program.parent} any more. Make a new file for Decky there (panel --zip) and install it.")

        python = where["python"] if Path(where["python"]).is_file() else "python3"
        return await asyncio.create_subprocess_exec(python, str(program), "panel", *words, stdin=asyncio.subprocess.DEVNULL, stdout=out, stderr=errors,
                                                    env=clean_env(), cwd=str(program.parent), start_new_session=True)

    async def look(self, page=""):
        """What the page shows. A second question for the same page waits for the first answer: opening and closing the menu never piles up programs."""
        if page != "" and not short_texts([page]):
            return {"error": "This page cannot be opened.", "busy": self.busy}

        if page not in self.looks:
            self.looks[page] = asyncio.get_running_loop().create_task(self._look(page))

        found = await asyncio.shield(self.looks[page])
        return {**found, "busy": self.busy}

    async def _look(self, page):
        seconds = CHOICE_SECONDS if page.startswith(("choice ", "fetch ", "linked ")) else LOOK_SECONDS

        try:
            child = await self._start(["--json", f"--plugin={PLUGIN}"] + ([f"--page={page}"] if page else []), asyncio.subprocess.PIPE, asyncio.subprocess.DEVNULL)

            try:
                out, _ = await asyncio.wait_for(child.communicate(), seconds)
            except asyncio.TimeoutError:
                child.kill()
                await child.wait()
                return {"error": f"No answer in {seconds} seconds."}

            return last_json(out.decode("utf-8", "replace"))
        except Exception as error:
            return {"error": str(error)}
        finally:
            if self.looks.get(page) is asyncio.current_task():
                del self.looks[page]

    def _small(self, name, seconds):
        """A small file of the program's State folder, {} when it is not there or older than that."""
        try:
            path = Path(json.loads((HERE / "where.json").read_text(encoding="utf-8"))["program"]).parent / "State" / name

            if abs(time.time() - path.stat().st_mtime) > seconds:
                return {}

            found = json.loads(path.read_text(encoding="utf-8"))
            return found if isinstance(found, dict) else {}
        except (OSError, ValueError, KeyError):
            return {}

    async def progress(self):
        """How far the work is: {"what", "text", "part": percent}, or {}. Only a file is read, so the page may ask every second."""
        return self._small("panel-work.json", 60)

    async def _main(self):
        """What the watcher has to say in a few words ("is on the NAS. The Deck can sleep now."), each once, also while the quick menu is closed."""
        seen = self._small("panel-notice.json", 1e12).get("id")

        while True:
            await asyncio.sleep(3)
            new = self._small("panel-notice.json", 120)

            if new.get("id") and new["id"] != seen:
                seen = new["id"]
                await decky.emit("notice", {"ok": new.get("ok") is not False, "text": str(new.get("text") or "")[:300]})

    async def press(self, words, text=""):
        if not short_texts(words):
            return {"ok": False, "text": "This button does not work."}

        return self._work(["--do", *words], text or words[0])

    async def flip(self, key, value, text=""):
        if not short_texts([key]) or not short_texts([value]):
            return {"ok": False, "text": "This setting does not work."}

        return self._work([f"--set={key}", f"--value={value}"], text or key)

    def _work(self, words, text):
        if self.busy:
            return {"ok": False, "text": f"Still busy: {self.busy}"}

        self.busy = text if short_texts([text]) else words[0]
        self.job = asyncio.get_running_loop().create_task(self._run(words))
        return {"ok": True}

    async def _run(self, words):
        try:
            # Output to a FILE, never a pipe, and a session of its own: when Decky restarts, a broken pipe would end a backup halfway
            log = Path(decky.DECKY_PLUGIN_LOG_DIR) / "last-run.txt"
            log.parent.mkdir(parents=True, exist_ok=True)

            with open(log, "wb") as out:
                child = await self._start(words, out, asyncio.subprocess.STDOUT)

            try:
                await asyncio.wait_for(child.wait(), WORK_SECONDS)
                said = last_json(log.read_text(encoding="utf-8", errors="replace"))
            except asyncio.TimeoutError:
                said = {"ok": False, "text": f"Still at work after {WORK_SECONDS // 60} minutes. It goes on; look again later."}
        except Exception as error:
            said = {"ok": False, "text": str(error)}
        finally:
            self.busy = ""
            self.looks.clear()                              # a look that began before the end tells the old state: the next one asks anew

        text = said.get("text") or said.get("error")
        await decky.emit("done", {"ok": bool(said.get("ok")) and not said.get("error"), "text": str(text or "Done"), **({"sleep": True} if said.get("sleep") is True else {})})
'''

MAIN_PY = r'''"""
Game Save Manager in Decky's quick menu: the small part that stays (16.3). It asks the program for the rest (`panel --code`: back.py and the page), so a new version of the
program brings its own page and nothing has to be installed in Decky again. When the program gives none that works, the copies beside this file are used.
Never as root, never a shell. What it loads lies in the same folder as the program that it starts anyway.
"""
import asyncio, json, os, subprocess
from pathlib import Path

import decky

HERE = Path(__file__).resolve().parent
LOADER = 3                                                  # raised only when this small part itself must be installed again
CODE_SECONDS = 20


def program():
    return Path(json.loads((HERE / "where.json").read_text(encoding="utf-8"))["program"])


def stamp_of():
    """Changes with every new version: the date and size of the file with the page."""
    try:
        stat = (program().parent / "deckpanel.py").stat()
        return f"{stat.st_mtime_ns} {stat.st_size}"
    except (OSError, ValueError, KeyError):
        return ""


def made(source):
    """The class from this text, made as from a file beside this one. An error here means: not this one."""
    space = {"__name__": "game_save_manager_back", "__file__": str(HERE / "back.py"), "LOADER": LOADER}
    exec(compile(source, "back.py", "exec"), space)
    one = space["Plugin"]()
    return one, space


class Plugin:
    def __init__(self):
        self.inner, space = made((HERE / "back.py").read_text(encoding="utf-8"))
        self.clean = space["clean_env"]
        self.page, self.stamp, self.job, self.turn = "", None, None, asyncio.Lock()

    def _ask(self):
        """(back, page) of the program that is installed now, or None. Runs beside the loop."""
        where = json.loads((HERE / "where.json").read_text(encoding="utf-8"))
        python = where["python"] if Path(where["python"]).is_file() else "python3"
        run = subprocess.run([python, where["program"], "panel", "--code"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=CODE_SECONDS,
                             env=self.clean(), cwd=str(Path(where["program"]).parent))

        for line in reversed(run.stdout.decode("utf-8", "replace").splitlines()):
            if line.startswith("{"):
                found = json.loads(line)
                return (found["back"], found["page"]) if isinstance(found.get("back"), str) and isinstance(found.get("page"), str) else None

        return None

    async def code(self, have=""):
        """The page asks this each time it opens. {"stamp", "page"}: page only when it has another one. Looks at one date, unless a new version came; never while an action runs."""
        if os.geteuid() == 0:
            return {"stamp": "", "page": ""}

        async with self.turn:
            now = stamp_of()

            if now and now != self.stamp and not self.inner.busy:
                try:
                    found = await asyncio.get_running_loop().run_in_executor(None, self._ask)
                    inner, _ = made(found[0]) if found else (None, None)

                    if inner:
                        self.inner, self.page = inner, found[1]
                        self._listen()
                except Exception as error:                  # an older or damaged program: what is here goes on working
                    decky.logger.warning(f"The program's own page is not used: {error}")

                self.stamp = now                            # also when it failed: not again before the program changes

        mark = self.stamp if self.page else ""
        return {"stamp": mark, "page": self.page if mark and mark != have else ""}

    async def call(self, name, *args):
        """Everything else goes to the half that the program brought."""
        work = getattr(self.inner, name, None) if isinstance(name, str) and name.isidentifier() and not name.startswith("_") else None
        return await work(*args) if callable(work) else {"error": "This page is newer than the program behind it. Close the quick menu and open it again."}

    def _listen(self):
        if self.job:
            self.job.cancel()

        self.job = asyncio.get_running_loop().create_task(self.inner._main()) if hasattr(self.inner, "_main") else None

    async def _main(self):
        self._listen()
        await self.code()

    async def _unload(self):
        if self.job:
            self.job.cancel()
'''

PAGE_JS = r'''// Game Save Manager in Decky's quick menu: the page, the inside of a function (api) that the small part (index.js) calls. The description of format 1 is in deckpanel.py.
const NAME = "Game Save Manager";
const look = api.callable("look"), press = api.callable("press"), flip = api.callable("flip"), progress = api.callable("progress");
const R = window.SP_REACT, h = R.createElement;
const COLOUR = { ok: "#8bc34a", warn: "#ffc82c", fail: "#ff6b6b", dim: "#9aa4ad" };
const WORKING = 4000, RESTING = 60000, BAR = 1000;         // milliseconds between two looks, and between two looks at the bar

// Whatever Python sends, the page gets text and lists: a number is shown, anything else that is no text is left out
const say = (v) => (typeof v === "string" ? v : typeof v === "number" ? String(v) : "");
const list = (v) => (Array.isArray(v) ? v.filter((x) => x && typeof x === "object" && !Array.isArray(x)) : []);
const words = (v) => (Array.isArray(v) && v.length ? v.map(say) : null);
const colour = (level) => (Object.prototype.hasOwnProperty.call(COLOUR, level) ? { color: COLOUR[level] } : {});

// Steam's own parts. When Steam takes one away, a plain one still shows the words, and Backups never depend on this page
const Plain = (p) => h("div", { onClick: p.disabled ? undefined : p.onClick || p.onActivate, style: { padding: "6px 0", ...p.style } }, p.title, p.label, p.children, p.description);
const part = (name) => (window.DFL && window.DFL[name]) || Plain;

let heard = null;                                          // the open page listens here for the end of an action

function Panel() {
  const [pages, setPages] = R.useState([]);                // the pages above the overview, the last one is on screen
  const [seen, setSeen] = R.useState({});                  // the last answer for each page
  const [said, setSaid] = R.useState(null);                // the end of the last action
  const [work, setWork] = R.useState("");                  // what runs now
  const [far, setFar] = R.useState(null);                  // how far it is: { what, text, part }
  const [count, setCount] = R.useState(0);
  const sending = R.useRef(false);
  const page = pages.length ? pages[pages.length - 1] : "";
  const again = () => setCount((n) => n + 1);

  R.useEffect(() => {
    const mine = (result) => { setWork(""); setSaid(result); again(); };
    heard = mine;
    return () => { if (heard === mine) heard = null; };
  }, []);

  R.useEffect(() => {                                      // mounted only while the panel is on screen
    let on = true, timer;
    const go = async () => {
      let next;
      try { next = await look(page); } catch (error) { next = { error: String(error) }; }
      if (!on) return;
      if (!next || typeof next !== "object" || Array.isArray(next)) next = { error: "Game Save Manager gave no answer." };
      const runs = next.progress && typeof next.progress === "object" ? next.progress : null;
      setWork(say(next.busy) || (runs ? say(runs.what) : ""));      // also what the watcher's window or another program began
      setFar(runs);
      // The overview keeps its lines when one look fails. A page does not: its buttons may belong to a choice that is settled
      setSeen((old) => ({ ...old, [page]: next.error && !page && old[page] ? { ...old[page], error: next.error } : next }));
      timer = setTimeout(go, next.busy || runs ? WORKING : RESTING);
    };
    go();
    return () => { on = false; clearTimeout(timer); };
  }, [page, count]);

  R.useEffect(() => {                                      // the bar: only while something works
    if (!work) { setFar(null); return undefined; }
    let on = true, timer;
    const go = async () => {
      let next = null;
      try { next = await progress(); } catch (error) { /* an older half of this plugin: no bar */ }
      if (!on) return;
      if (next && typeof next === "object" && say(next.what)) setFar(next);
      timer = setTimeout(go, BAR);
    };
    timer = setTimeout(go, BAR);
    return () => { on = false; clearTimeout(timer); };
  }, [work]);

  const act = async (text, send) => {
    if (sending.current) return;
    sending.current = true;
    setSaid(null); setWork(text || "...");
    try {
      const answer = await send();
      if (answer && answer.ok === false) setSaid(answer);
    } catch (error) { setSaid({ ok: false, text: String(error) }); }
    sending.current = false;
    again();
  };
  const open = (key) => {
    setSaid(null);
    setSeen((old) => ({ ...old, [key]: null }));           // a page is always read anew
    setPages((old) => (old[old.length - 1] === key ? old : [...old, key]));
  };
  const back = () => { setSaid(null); setPages((old) => old.slice(0, -1)); };
  const pressed = (item) => {                              // what A does on a row, or nothing
    const key = say(item.page), todo = words(item.do);
    if (key) return () => open(key);
    if (todo && !work) return () => act(say(item.text) || todo[0], () => press(todo, say(item.text)));
    return undefined;
  };

  const line = (key, child) => h(part("PanelSectionRow"), { key }, child);
  const note = (key, text, level) => line(key, h("div", { style: { ...colour(level), fontSize: "13px", overflowWrap: "anywhere" } }, text));
  const bar = () => {
    const part = far && typeof far.part === "number" ? Math.max(0, Math.min(100, Math.round(far.part))) : 0;
    if (!far || (!part && !say(far.text))) return null;
    return line("bar", h("div", null,
      h("div", { style: { ...colour("dim"), fontSize: "13px", overflowWrap: "anywhere" } }, (part ? part + "%  " : "") + say(far.text)),
      h("div", { style: { height: "6px", marginTop: "4px", borderRadius: "3px", background: "#3d4954" } }, h("div", { style: { height: "6px", borderRadius: "3px", width: part + "%", background: "#1a9fff" } }))));
  };
  const heading = (text) => line("title", h("div", { style: { fontSize: "18px", fontWeight: 600, overflowWrap: "anywhere" } }, text));
  const button = (key, text, run, off, small) => line(key, h(part("ButtonItem"), { layout: "below", disabled: !!off, description: small || undefined, onClick: run }, text));

  const row = (key, r) => {
    const go = pressed(r), text = say(r.text), small = say(r.small);
    const label = text ? h("span", { style: { ...colour(r.level), overflowWrap: "anywhere" } }, text) : h("span", { style: { ...colour(r.level || "dim"), fontSize: "13px" } }, small);
    return line(key, h(part("Field"), { focusable: true, bottomSeparator: text ? "standard" : "none", label, description: text && small ? small : undefined, onActivate: go, onClick: go }));
  };
  const table = (key, lines) => {
    const cell = (c) => (c && typeof c === "object" ? c : { text: c });
    const rows = lines.map((r) => r.cells.map(cell));
    const wide = [];                                       // each column gets room by its longest text, the same in every line
    rows.forEach((cells) => cells.forEach((c, i) => { wide[i] = Math.max(wide[i] || 5, Math.min(say(c.text).length, 28)); }));
    const columns = wide.map((n) => "minmax(0," + n + "fr)").join(" ");
    return rows.map((cells, i) => line(key + "-" + i, h(part("Focusable"),       // a line that can be chosen: so the stick can scroll along a long table
      { onActivate: pressed(lines[i]) || (() => {}), style: { display: "grid", gridTemplateColumns: columns, columnGap: "8px", padding: "7px 4px", borderBottom: "1px solid rgba(255,255,255,0.1)", fontSize: "14px" } },
      cells.map((c, n) => h("span", { key: n, style: { ...colour(c.level), overflowWrap: "anywhere" } }, say(c.text))))));
  };
  const setting = (key, s) => {
    const name = say(s.key), text = say(s.text), common = { label: text, description: say(s.small) || undefined, disabled: !!work };
    if (!Array.isArray(s.values)) return line(key, h(part("ToggleField"), { ...common, checked: s.on === true, onChange: (v) => act(text, () => flip(name, v ? "on" : "off", text)) }));
    const choices = list(s.values).map((v) => ({ data: say(v.value), label: say(v.text) || say(v.value) }));
    return line(key, h(part("DropdownItem"), { ...common, layout: "below", menuLabel: text, rgOptions: choices, selectedOption: say(s.value),
      onChange: (v) => { if (v && v.data !== say(s.value)) act(text, () => flip(name, v.data, text)); } }));
  };

  const data = seen[page], has = data || {};
  const buttons = list(has.buttons).filter((b) => words(b.do)).map((b, i) =>
    button("b" + i, say(b.text), () => act(say(b.text), () => press(words(b.do), say(b.text))), !!work || b.off, say(b.off) || say(b.small)));
  const switches = list(has.switches).filter((s) => say(s.key)).map((s, i) => setting("s" + i, s));
  const parts = [{ title: "", lines: [] }];                // a heading starts a new part; lines with cells that follow each other are one table
  let open_table = null;
  list(has.rows).forEach((r, i) => {
    const last = parts[parts.length - 1];
    if (r.kind === "cells") {
      if (!Array.isArray(r.cells) || !r.cells.length) return;
      if (!open_table) { open_table = []; last.lines.push([i, open_table]); }
      open_table.push(r);
      return;
    }
    if (r.kind === "head") parts.push({ title: say(r.text), lines: [] });
    else if (!r.kind && (say(r.text) || say(r.small))) last.lines.push([i, r]);
    else return;                                           // a kind from a later version
    open_table = null;
  });
  const drawn = parts.map((p) => p.lines.map(([i, what]) => (Array.isArray(what) ? table("t" + i, what) : row("r" + i, what))));

  const title = page ? say(has.title) : "";
  const body = [
    h(part("PanelSection"), { key: "top" },
      title ? heading(title) : null,
      say(has.small) ? note("small", say(has.small), "dim") : null,
      !data ? note("wait", "Looking ...", "dim") : null,
      work ? note("work", "Busy: " + work, "warn") : null,
      work ? bar() : null,
      said && say(said.text) ? note("said", say(said.text), said.ok ? "ok" : "warn") : null,
      has.error ? note("error", say(has.error) || "It did not work.", "fail") : null,
      page ? null : buttons, drawn[0]),
    parts.slice(1).map((p, i) => h(part("PanelSection"), { key: "p" + i, title: p.title }, drawn[i + 1])),
    switches.length ? h(part("PanelSection"), { key: "settings", title: "Settings" }, switches) : null,
    page ? h(part("PanelSection"), { key: "end" }, buttons, button("back", say(has.back) || "Back", back)) : null,
  ];
  if (!page) return h("div", null, body);
  // B goes back one page; on the overview it stays Decky's own
  return h(part("Focusable"), { onCancelButton: (e) => { if (e && e.stopPropagation) e.stopPropagation(); back(); } }, body);
}

// "Sync all, then sleep": Steam's own call for the power button. Five seconds, so that the words can be read
function sleepNow() {
  const system = window.SteamClient && window.SteamClient.System;
  if (!system || typeof system.SuspendPC !== "function") { api.toaster.toast({ title: NAME, body: "Finished. Press the power button: this Steam cannot be asked to sleep." }); return; }
  setTimeout(() => { try { system.SuspendPC(); } catch (error) { api.toaster.toast({ title: NAME, body: "Finished, but Steam did not go to sleep: press the power button." }); } }, 5000);
}

return {
  Panel,
  done(result) {
    const r = result && typeof result === "object" ? result : { ok: true, text: say(result) };
    if (heard) heard(r);
    api.toaster.toast({ title: NAME, body: (say(r.text) || "Done") + (r.sleep === true ? " Going to sleep now." : "") });
    if (r.sleep === true) sleepNow();
  },
  notice(n) { if (n && say(n.text)) api.toaster.toast({ title: NAME, body: say(n.text) }); },
};
'''

INDEX_JS = r'''// Game Save Manager in Decky's quick menu: the small part that stays (16.3). Made by `savemanager.py panel --zip`; the source is deckpanel.py there.
const NAME = "Game Save Manager";
const init = window.__DECKY_SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED_deckyLoaderAPIInit;
if (!init) throw new Error("Decky's plugin interface was not found");
const decky = init.connect(1, NAME);
const R = window.SP_REACT, h = R.createElement;
const code = decky.callable("code"), call = decky.callable("call");
const api = { callable: (name) => (...args) => call(name, ...args), toaster: decky.toaster };

// The page that came with this file: used until the program has given its own, and when that one does not work
const bundled = (api) => {
/*PAGE*/
};
const works = (page) => page && typeof page.Panel === "function" && typeof page.done === "function";
let current = bundled(api), stamp = "", number = 0;

// Asked each time the quick menu opens. The answer is the page of the version that is installed now, or nothing when it is the one that is here already
async function renew() {
  try {
    const found = await code(stamp);
    if (!found || typeof found.page !== "string" || !found.page) return false;
    stamp = String(found.stamp);                           // also when it fails: the same one is not tried again
    const page = new Function("api", found.page)(api);
    if (!works(page)) return false;
    current = page; number += 1;
    return true;
  } catch (error) { console.error(NAME, error); return false; }
}

function Shell() {
  const [, setCount] = R.useState(0);
  R.useEffect(() => { let on = true; renew().then((other) => { if (on && other) setCount((n) => n + 1); }); return () => { on = false; }; }, []);
  return h(current.Panel, { key: "page" + number });
}

export default () => {
  const done = decky.addEventListener("done", (result) => current.done(result));
  const notice = decky.addEventListener("notice", (words) => { if (current.notice) current.notice(words); });
  return {
    name: NAME,
    content: h(Shell),
    icon: h("svg", { viewBox: "0 0 24 24", width: "1em", height: "1em", fill: "currentColor" }, h("path", { d: "M4 3h13l4 4v14H3V4zm3 2v5h9V5zm5 8a3 3 0 100 6 3 3 0 000-6z" })),
    onDismount() { decky.removeEventListener("done", done); decky.removeEventListener("notice", notice); },
  };
};
'''.replace("/*PAGE*/", PAGE_JS)


# ---------------------------------------------------------------- what the page shows: how it is now, from files of this device
# The panel opens over a running game and asks again every minute, so an answer writes nothing (sm.ONLY_LOOK), is quick, and asks the NAS nothing. One page is an exception, the two saves
# of a choice: the other one lies on the NAS. The Deck shows it only after you pressed A on that game.
SMALL_NAMES = {"Windows": "PC", "SteamDeck": "Deck"}
OVERVIEW_EVENTS, ALL_EVENTS, MOST_PROBLEMS, LINKS_SHOWN = 4, 30, 6, 8
STAMP = "%d/%m %H:%M"


def here_is(platform):
    return f"this {SMALL_NAMES.get(platform, 'device')}"


def local_config(sm, platform, plain):
    """Games.json (plain) with its virtual games, found without the NAS: a game of which only the NAS has a save is not in it."""
    settings = plain.get("Settings", {})
    config = sm.expand_games(dict(plain, Settings={key: value for key, value in settings.items() if key not in ("BackupRoots", "BackupRoot")}), platform)
    config["Settings"] = settings
    return config


def clock(when):
    """'18:28' of today, else '23/12 18:28'."""
    try:
        moment = when if isinstance(when, datetime) else datetime.fromtimestamp(when) if isinstance(when, (int, float)) else datetime.fromisoformat(str(when))
        return moment.strftime("%H:%M" if moment.date() == datetime.now().date() else STAMP)
    except (ValueError, OSError, OverflowError):
        return str(when)[:16]


def first_small(text):
    return text[:1].lower() + text[1:]


def head(text):
    return {"kind": "head", "text": text}


def clicked(words):
    """16.1: on the PC the same row is pressed with the mouse (pcpanel.py): "Press A to see them" is "Click to see them" there."""
    return words.replace("Press A", "Click").replace("press A", "click")


def line(*texts, level="", levels=()):
    """A line of a table; levels: one for each cell."""
    return {"kind": "cells", "cells": [{"text": text, "level": levels[n] if n < len(levels) else level} for n, text in enumerate(texts)]}


def work_now(sm):
    """16.2: what an action of a panel does right now: {"what", "text", "part"}, {} = nothing. Its file is touched every few seconds: an old one is what a power cut left."""
    try:
        path = sm.work_file()
        found = json.loads(path.read_text(encoding="utf-8")) if abs(time.time() - path.stat().st_mtime) < 60 else {}
        return found if isinstance(found, dict) and found.get("what") else {}
    except (OSError, ValueError):
        return {}


def programs_now(platform):
    """The command lines of what runs on the Deck; [] on the PC, and when there is no list (which counts as something open)."""
    import pcwatch

    try:
        return [] if platform == "Windows" else pcwatch.proc_commands()
    except OSError:
        return []


class Now:
    """What several parts of a page need, each asked once."""

    def __init__(self, sm, platform, plain, plugin=PLUGIN):
        import solving
        self.plugin = plugin                                # 16.2: the number of the file that Decky has; 0 = the one of 16.0
        self.sm, self.platform = sm, platform
        self.config = local_config(sm, platform, plain)
        self.settings, self.games = self.config.get("Settings", {}), self.config.get("Games", [])
        self.device = sm.get_device_name(self.settings, platform)
        self.programs = programs_now(platform)
        self.runs = solving.something_runs(sm, self.config, platform, commands=lambda: self.programs)      # "" = nothing is open
        self.holiday = sm.holiday_mode(self.settings, platform)

    def name(self, game):
        return self.sm.name_shown(game, self.games)

    def answer(self, title, small, rows, **more):
        rows = rows if self.platform != "Windows" else [dict(row, small=clicked(row["small"])) if row.get("small") else row for row in rows]
        return {"format": 1, "version": self.sm.__version__, "device": self.device, "title": title, "small": small, "open": [self.runs] if self.runs else [], "rows": rows,
                "buttons": [], "switches": [], **more}


def watcher_row(now):
    """Does the watcher run? On the Deck from the list of programs that is there already: asking for its lock, as pcwatch.status does, could keep one from starting in that moment."""
    import pcwatch
    script = os.path.realpath(now.sm.SCRIPT_DIR / "savemanager.py")
    ours = lambda words: "pcwatch" in words and "--auto" in words and any(word.endswith("savemanager.py") and os.path.realpath(word) == script for word in words)
    runs = any(ours(words) for _, words in now.programs) if now.programs else pcwatch.status(now.sm, now.device)[0]
    seen = "Something is open: " + now.runs.removeprefix("something (").removesuffix(")") if now.runs.startswith("something (") else f"Open now: {now.runs}. No save is replaced until you close it" if now.runs else "No game open"

    if runs:
        return {"text": "Watcher is running", "small": seen, "level": "ok"}

    off = now.platform != "Windows" and not pcwatch.service_on()
    return {"text": "Watcher is switched off" if off else "Watcher is not running", "small": f"{'More tools > Deck watcher switches it on' if off else 'Your saves are backed up only by launch, or by hand'}. {seen}", "level": "warn"}


def problem_rows(now, problems, most=MOST_PROBLEMS):
    """After a week without the NAS a hundred saves wait: that is one line and one button, which sends them all."""
    rows, waits = [], [one for one in problems if one["key"].startswith("send ") and one["button"]]

    if len(waits) > 2:
        first_of, problems = problems.index(waits[0]), [one for one in problems if one not in waits]
        names = ", ".join(one["name"] for one in waits[:3])
        problems.insert(first_of, dict(waits[0], text=f"{len(waits)} saves are not on the NAS yet", more=f"{names}{' ...' if len(waits) > 3 else ''}. "))

    for one in problems[:most]:
        said = one["text"].replace("its last backup is only on this device", "not on the NAS yet").removesuffix(", waits for your choice")      # the line below says the rest
        cut = re.fullmatch(r"(.+ (?:could not be backed up|was not sent)) \((.+)\)", said) if one["key"].startswith(("backup ", "send ")) else None      # 16.1: the reason in the small line
        said, why = (cut.group(1), f"{cut.group(2)[:1].upper()}{cut.group(2)[1:]}. ") if cut else (said, "")
        row = {"text": said, "level": "warn", "small": f"Press A to {first_small(one['button'])}" if one["button"] else one["do"]}

        if one["asks"] or one["button"] and one["key"].startswith("fetch "):      # a fetch can be a choice too, when both devices played: its page says which
            row["page"] = one["key"]
            row["small"] = "Press A to compare and choose" if one["asks"] else "Press A to look at it"
        elif one["button"]:
            row["do"], row["small"] = ["solve", one["key"]], one.get("more", "") + row["small"]

        row["small"] = why + row["small"]
        rows.append(row)

    return rows + [{"small": f"and {len(problems) - most} more: press A for all", "page": "problems"}] * (len(problems) > most)


def event_rows(now, events, whole=False):
    rows = []

    for event in events:
        device, game, said = event["parts"]
        said = said.removesuffix(" (NEEDS YOU)")            # that is at the top of the panel
        when = clock(event["when"]) + (f", {device}" if device else "")
        level = "warn" if whole and event["what"] in ("failed", "notsent", "conflict", "problem") else ""
        rows.append({"text": game, "small": f"{when}: {said}", "level": level} if game else {"text": said, "small": when, "level": level})

    return rows


def device_rows(now, lists):
    """The other devices, however many there are, as they last said it themselves."""
    import otherdevices
    rows = []

    for device, data in lists:
        problems, heard = otherdevices.lines([(device, data)]), f"As {device} told it, {clock(data.get('when'))}"
        rows += [{"text": text, "level": "warn"} for text in problems] + [{"small": f"{heard}. Solve it there"}] if problems else [{"text": f"{device}: no problems", "small": heard, "level": "ok"}]

    return rows


# ---------------------------------------------------------------- the linked games
def linked_games(now):
    """
    Every linked game (Settings.StepGroups) with its copies here and, as far as they told it, on the other devices: ([{"name", "shown", "state", "why", "copies": [{"program", "device",
    "here", "print", "newest", "facts"}], "last": the numbers of the copies that were saved last}], {folders of one emulator: [how many games, those that are not in step]}).
    state: ask | later | failed (this device's own, instep.STATES) | same | differ (between devices) | single (there is only one copy).
    """
    import instep
    import otherdevices
    sm, found, sets = now.sm, {}, {}

    if not now.settings.get("KeepInStep", True):
        return [], {}

    groups = [group for group in now.settings.get("StepGroups") or [] if isinstance(group, dict) and group.get("Name") and not group.get("Off")]
    names, mine = [str(group["Name"]) for group in groups], instep.read_linked(sm, now.device)
    copy = lambda one, device, here, facts: {"program": str(one.get("name") or "?"), "device": device, "here": here, "print": str(one.get("print") or ""),
                                             "newest": one.get("newest") if isinstance(one.get("newest"), (int, float)) else 0, "facts": [f for f in facts if isinstance(f, list) and len(f) == 2] if isinstance(facts, list) else []}

    for name, one in mine["games"].items():
        copies = [copy(c, now.device, True, mine["facts"].get(c.get("print"), [])) for c in one.get("copies") or ()]

        if one.get("set"):
            if one["set"] in names:
                known = sets.setdefault(one["set"], [0, []])
                known[0] += 1
                known[1] += [{"name": name, "shown": name, "state": one["state"], "why": one.get("why", ""), "copies": copies}] if one["state"] in ("ask", "later", "failed") else []
        elif name in names:
            found[name] = {"name": name, "shown": now.name(name), "state": one["state"], "why": one.get("why", ""), "copies": copies}

    for device, data in otherdevices.seen(sm, now.device):
        for name, copies in (data["linked"].items() if isinstance(data.get("linked"), dict) else ()):
            if name in names and isinstance(copies, list):
                one = found.setdefault(name, {"name": name, "shown": now.name(name), "state": "same", "why": "", "copies": []})
                one["copies"] += [copy(c, device, False, c.get("facts")) for c in copies if isinstance(c, dict)]

    games = [found[name] for name in dict.fromkeys(names) if name in found and any(c["print"] for c in found[name]["copies"])]

    return [side_by_side(one) for one in games], sets


def side_by_side(one):
    """The copies of one game that hold a save, on every device: which are the same, and which was saved last. Only equal or not, and a time: how far a save is, the facts say."""
    one["copies"] = [c for c in one["copies"] if c["print"]]
    prints, newest = {c["print"] for c in one["copies"]}, max(one["copies"], key=lambda c: c["newest"], default={"print": ""})
    one["last"] = [n for n, c in enumerate(one["copies"]) if c["print"] == newest["print"]]

    if one["state"] not in ("ask", "later", "failed"):
        one["state"] = "single" if len(one["copies"]) == 1 else "same" if len(prints) == 1 else "differ"

    facts = {c["print"]: c["facts"] for c in one["copies"] if c["facts"]}      # the same save has the same facts, whoever read it

    for c in one["copies"]:
        c["facts"] = c["facts"] or facts.get(c["print"], [])

    return one


def linked_row(games, sets):
    """The one line of the overview; None: there are no linked games."""
    every = games + [one for _, some in sets.values() for one in some]
    many = lambda state: sum(one["state"] == state for one in every)
    ask, later, failed, differ = (many(state) for state in ("ask", "later", "failed", "differ"))

    if not games and not sets:
        return None

    said = [f"{ask} need{'s' if ask == 1 else ''} your choice"] * bool(ask) + [f"{later} wait{'s' if later == 1 else ''} until a program is closed"] * bool(later) + [f"{failed} could not be copied"] * bool(failed)
    said += [f"{differ} not the same on every device yet"] * bool(differ)
    return {"text": f"Linked games: {', '.join(said)}" if said else "All linked programs are in step", "small": "Press A to see them", "level": "warn" if ask or later or failed else "" if differ else "ok", "page": "linked"}


def linked_rows(one):
    """One game as a table: its programs on every device, how far each save is, which are the same, and which was saved last."""
    copies, same = one["copies"], one["state"] in ("same", "single")
    labels = list(dict.fromkeys(label for c in copies for label, value in c["facts"] if len(str(value)) <= 10))[:2]
    rows = [head(one["shown"])]
    rows += [line("Program", *labels, "" if same else "Saved", level="dim")] if labels or not same else []
    page = {"page": f"copies {one['name']}"}

    for number, c in enumerate(copies):
        facts, last = {label: str(value) for label, value in c["facts"]}, number in one["last"]
        state = ("the only copy" if one["state"] == "single" else "in step") if same else clock(c["newest"]) if c["newest"] else "?"
        rows.append({**page, **line(f"{c['program']} ({c['device']})", *[facts.get(label, "-") for label in labels], state, levels=("",) * (1 + len(labels)) + ("dim" if one["state"] == "single" else "ok" if last else "warn",))})

    return rows + state_rows(one)


def short_row(one, system):
    """16.5: a game that needs nothing is one line: where it is, and how far. Its page has all the copies."""
    devices, facts = {}, next((c["facts"] for c in one["copies"] if c["facts"]), [])

    for c in one["copies"]:
        devices.setdefault(c["device"], []).append(c["program"])

    places = ", ".join(f"{', '.join(dict.fromkeys(programs))} ({device})" for device, programs in devices.items())
    far = ", ".join(f"{label} {value}" for label, value in facts if len(str(value)) <= 10 and not label.startswith("Memory card"))
    small = ". ".join([f"{system}: {places}" if system else places] + [far] * bool(far) + ["The only copy"] * (one["state"] == "single"))
    return {"text": one["shown"], "small": small, "level": "" if one["state"] == "single" else "ok", "page": f"copies {one['name']}"}


def state_rows(one):
    """What a game that is not in step waits for."""
    if one["state"] in ("same", "single"):
        return []

    newest = one["copies"][one["last"][0]]
    last = f"Saved last: {newest['program']} ({newest['device']}), {clock(newest['newest'])}."
    return [{"ask": {"text": "Two different saves on this device", "small": f"{last} Press A to compare and choose", "level": "warn", "page": f"linked {one['name']}"},
             "later": {"text": "Not in step yet", "small": f"{last} It is copied when nothing is open" + (f" (now: {one['why']})" if one["why"] and one["why"] != "not now" else ""), "level": "warn"},
             "failed": {"text": "It could not be copied", "small": f"{last} The log says why", "level": "warn"},
             "differ": {"text": "Not the same on every device yet", "small": f"{last} Sync all fetches or sends it"}}[one["state"]]]


def step_button(now):
    return {"do": ["instep"], "text": "Bring in step now", "off": f"{now.runs} is open: close it first" if now.runs and now.platform != "Windows" else ""}


TO_LINK = "To link: open Game Save Manager, ADD A GAME"


def links_row(now):
    """One line for the overview: games that are here in two programs which are not linked yet (newgames.links_seen)."""
    import newgames
    links = newgames.links_seen(now.sm, now.config, now.platform)
    return [{"text": links["text"], "small": "One save for its emulator and its recomp. Press A to see them", "page": "linked"}] if links["count"] else []


def links_rows(now):
    """The same on the page of the linked games: each opens its two saves. The yes needs the list with the folders, so it is given in the program."""
    import newgames
    names = newgames.links_seen(now.sm, now.config, now.platform)["names"]
    rows = [{"text": now.name(name), "small": "In an emulator and as a recomp. Press A to see both saves", "page": f"copies {name}"} for name in names[:LINKS_SHOWN]]
    return [head("Can be linked"), *rows, *[{"small": f"... and {len(names) - LINKS_SHOWN} more"}] * (len(names) > LINKS_SHOWN), {"small": f"{TO_LINK}."}] if names else []


def copies_here(now, found):
    """What instep.copies_of read a moment ago, as the pages show it."""
    return [{"program": c["name"], "device": now.device, "here": True, "print": c["print"], "newest": c["newest"], "facts": [["", c["facts"]]] if c["facts"] else []} for c in found["copies"]]


def copies_rows(one):
    rows = []

    for number, c in enumerate(one["copies"]):
        far = ", ".join(f"{label} {value}".strip() for label, value in c["facts"])
        rows.append({"text": f"{c['program']} ({c['device']})", "small": ". ".join([far] * bool(far) + [f"Saved {clock(c['newest'])}" if c["newest"] else "When it was saved is not known"]),
                     "level": "ok" if number in one["last"] else "warn"})

    return rows


def copies_page(now, name):
    """One linked game, or one that can be linked, as it is at this moment: the copies here are read now, those of the other devices are as they told them."""
    import instep, newgames
    one = next((one for one in linked_games(now)[0] if one["name"] == name), None)

    if one is None:                                         # not linked here: is it one that can be?
        found = instep.copies_of(now.sm, now.config, now.platform, name, facts=True)

        if not found["offered"]:
            return now.answer(now.name(name), "", [{"text": "This game is not linked on this device any more."}])

        one = side_by_side({"state": "", "copies": copies_here(now, found)})
        row = {"same": {"text": "The same save in both, not linked yet", "small": TO_LINK, "level": "ok"}, "single": {"text": "Only one of them has a save, not linked yet", "small": f"{TO_LINK}. The other one gets it"},
               "differ": {"text": "Two different saves, not linked yet", "small": f"{TO_LINK}. Both are kept, and you choose which one goes on", "level": "warn"}}[one["state"]] if one["copies"] else {"text": "No save yet"}
        return now.answer(now.name(name), "The copies on this device were read just now", [*copies_rows(one), row])

    entries, buttons = [], []

    if sum(c["here"] for c in one["copies"]) > 1:           # with one program here there is nothing to compare
        found = instep.copies_of(now.sm, now.config, now.platform, name, facts=True)
        one = side_by_side(dict(one, copies=copies_here(now, found) + [c for c in one["copies"] if not c["here"]], state={"different": "later"}.get(found["state"], found["state"]), why=found["why"]))
        entries, buttons = found["entries"], [step_button(now)] if one["state"] in ("later", "failed") else []

    rows = copies_rows(one)
    rows += [{"text": "All the same save", "level": "ok"}] if one["state"] == "same" else [{"text": "The only copy"}] if one["state"] == "single" else state_rows(one) if one["copies"] else [{"text": "No save yet"}]
    rows += [{"small": f"In your list as: {', '.join(now.name(entry) for entry in entries)}"}] if entries else []
    rows += [{"small": f"One more program here has this game. {TO_LINK}."}] if name in newgames.links_seen(now.sm, now.config, now.platform)["names"] else []
    return now.answer(one["shown"], "The copies on this device were read just now", rows, buttons=buttons)


def linked_page(now):
    import linking, otherdevices
    games, sets = linked_games(now)
    order = {"ask": 0, "failed": 1, "later": 2, "differ": 3}
    rows = [row for one in sorted((g for g in games if g["state"] in order), key=lambda one: order[one["state"]]) for row in linked_rows(one)]
    rows += links_rows(now)
    groups = {str(g["Name"]): g for g in now.settings.get("StepGroups") or [] if isinstance(g, dict) and g.get("Name")}
    calm = sorted((g for g in games if g["state"] not in order), key=lambda one: one["shown"].lower())
    rows += [head("In step"), *[short_row(one, linking.system_of(groups[one["name"]])) for one in calm]] if calm else []

    if sets:
        rows.append(head("Every game of an emulator"))

    for name, (number, wrong) in sorted(sets.items()):
        rows.append({"text": f"{name}: {number - len(wrong)} of {number} games in step" if wrong else f"{name}: {number} game{'' if number == 1 else 's'} in step", "level": "warn" if wrong else "ok"})
        rows += [{"text": one["shown"], "small": "Press A to compare and choose" if one["state"] == "ask" else one["why"], "level": "warn", **({"page": f"linked {one['name']}"} if one["state"] == "ask" else {})} for one in wrong]

    told = [f"{device} told it {clock(data.get('when'))}" for device, data in otherdevices.seen(now.sm, now.device) if data.get("linked")]
    rows += [{"small": f"This device: as it was at the last look. {'. '.join(told)}." if told else "As it was at the last look."}] if rows else []
    here = any(sum(c["here"] for c in one["copies"]) > 1 for one in games) or bool(sets)
    rows += [{"small": "Press A on a game to read its copies now."}] if games else []
    small = "One save, shared by an emulator and a recomp" if rows else "Keep in step is switched off (setting KeepInStep)." if not now.settings.get("KeepInStep", True) else "No linked games are known yet."
    return now.answer("Linked games", small, rows, buttons=[step_button(now)] if here else [])


# ---------------------------------------------------------------- the pages
def switches(now):
    """The settings of the panel: [{"key", "text", "on"} or {"key", "text", "value", "values"}]."""
    get, found = now.settings.get, []

    if now.platform != "Windows":
        found.append({"key": "DeckWatchFetch", "text": "Fetch newer saves by itself", "on": get("DeckWatchFetch", True) is not False})
        found += [{"key": "DeckNotices", "text": "Say when a save is on the NAS", "small": "After a game: the Deck can sleep then", "on": get("DeckNotices", True) is not False}] * (now.plugin >= 2)

    found.append({"key": "HolidayMode", "text": f"Holiday mode on {here_is(now.platform)} (no NAS)", "on": now.holiday})
    found.append({"key": "FindNewGames", "text": "Look for new games now and then", "on": get("FindNewGames", True) is not False})

    if now.platform == "Windows":                          # 16.1: only the watcher of the PC does this
        found.append({"key": "ProveRestores", "text": "Try out the backups once a month", "small": "In a test folder; your saves are not touched", "on": get("ProveRestores", True) is not False})
    else:
        import selfupdate

        for one in selfupdate.controls(now.settings):
            found.append({"key": one["key"], "text": one["text"], "value": one["value"], "values": [{"value": choice, "text": choice} for choice in one["choices"]]} if "choices" in one else one)

    return found


def overview(now):
    import newgames
    import otherdevices
    import sendwaiting
    import solving
    sm, settings = now.sm, now.settings
    late = sendwaiting.here_only(sm, now.config, now.platform)
    problems, lists = solving.problems_here(sm, now.config, now.platform, late), otherdevices.seen(sm, now.device)
    rows = [head("Needs you"), *problem_rows(now, problems)] if problems else []
    events = sm.what_happened(now.config, now.platform, OVERVIEW_EVENTS + 1, late)
    rows += [head("What happened"), *event_rows(now, events[:OVERVIEW_EVENTS])] if events else []
    rows += [{"small": "Press A for the whole list", "page": "events"}] if len(events) > OVERVIEW_EVENTS else []
    linked = linked_row(*linked_games(now))
    rows += [head("Linked games"), linked] if linked else []
    rows += [head("Other devices"), *device_rows(now, lists)] if lists else []
    new = newgames.seen(sm, now.config, now.platform)
    new = [{"text": new["text"], "small": "Open Game Save Manager to look at them: ADD A GAME"}] * bool(new["count"]) + links_row(now)
    rows += [head("New games"), *new] if new else []
    unsure = otherdevices.read_json(sm.state_path("romm-maybe.json"))      # 16.2: it stood only in the log
    parts = unsure.get("parts") or []                       # 16.7: nothing here can link these: what to do in RomM is said instead
    maybe = [name for name in unsure.get("games") or [] if name not in parts]
    rows += [head("RomM"), {"text": f"{len(maybe)} game{'' if len(maybe) == 1 else 's'} could be linked, but it is not certain", "small": f"{', '.join(map(str, maybe[:3]))}{' ...' if len(maybe) > 3 else ''}. More tools > RomM asks you"}] if maybe else []
    rows += [head("RomM")] * (bool(parts) and not maybe) + [{"text": f"{', '.join(map(str, parts[:3]))}: RomM has this game only in loose parts", "small": "Put its .part1.rar, .part2.rar ... in one folder there and scan again; then it is linked by itself"}] * bool(parts)
    rows += [head("Now"), watcher_row(now)]
    rows += [{"text": "Holiday mode is on", "small": f"Backups stay on {here_is(now.platform)}, nothing is fetched", "level": "warn"}] if now.holiday else []
    watcher = otherdevices.read_json(sm.state_path("pcwatch.json", now.device))
    update, newer, deck = watcher.get("update"), str(watcher.get("newer") or ""), now.platform != "Windows"
    newer = newer if newer and sm.version_key(newer) > sm.version_key(sm.__version__) else ""
    rows += [{"text": "A new version", "small": str(update)}] if update else []
    rows += [{"text": f"Version {sm.__version__}", "small": "Press A to look for a new one", "do": ["update"]}] if deck and not newer and not now.holiday else []
    rows += [{"text": "A newer file for this panel is ready", "small": "The last one to install: from then on this page renews itself with the program. Open Game Save Manager, More tools, Panel for the Deck's quick menu; then install it in Decky once more",
              "level": "warn"}] if deck and now.plugin < PLUGIN else []
    synced = otherdevices.read_trouble(sm, now.device).get("synced")
    rows += [{"small": f"Last sync without a problem: {clock(synced)}"}] if synced else []
    buttons = [{"do": ["backup"], "text": "Back up now"}, {"do": ["sync"], "text": "Sync all", "off": "Holiday mode is on: the NAS is not used" if now.holiday else ""}]
    buttons += [{"do": ["syncsleep"], "text": "Sync all, then sleep", "off": buttons[1]["off"]}] if deck and now.plugin >= 2 else []      # 16.2
    buttons += [{"do": ["update"], "text": f"Install version {newer} now"}] if deck and newer else []
    return now.answer(NAME, f"{now.device}, version {sm.__version__}", rows, buttons=buttons, switches=switches(now))


def events_page(now):
    events = now.sm.what_happened(now.config, now.platform, ALL_EVENTS)
    return now.answer("What happened", "Newest first", event_rows(now, events, whole=True) or [{"small": "Nothing yet: this list begins with version 16.0."}])


def problems_page(now):
    import solving
    return now.answer("Needs you", f"Open problems of {here_is(now.platform)}, oldest first", problem_rows(now, solving.problems_here(now.sm, now.config, now.platform), most=99) or [{"text": "Nothing", "level": "ok"}])


def choice_page(now, key):
    """The two saves (or the copies of a linked game) beside each other, and a button for each. The token in the button stands for exactly these saves."""
    import saveread
    import solving
    sm, kind, name = now.sm, *key.partition(" ")[::2]

    if kind != "linked" and not any(game["Name"] == name for game in now.games):      # on the NAS only: it is found there
        now.config = sm.expand_games(sm.load_config(), now.platform)

    found = solving.look(sm, now.config, now.platform, key)
    title = found["name"] or now.name(name)

    if found["state"] != "choose":
        fetch = [{"do": ["solve", key], "text": "Fetch it now", "off": f"{now.runs} is open: close it first" if now.runs else ""}] if kind == "fetch" and found["state"] == "other" else []
        return now.answer(title, "", [{"text": "Another device has a newer save", "small": "The save that is here now is kept in Versions"}] if fetch else [{"text": found["why"]}], buttons=fetch)

    rows = saveread.compare_cells(sm, found["compare"]) if found["compare"] else [{"small": "The two saves cannot be shown beside each other."}]
    rows.append({"small": "The save you do not choose is kept and can be put back."})
    why = "Both devices changed this save" if found["why"].startswith("Both changed since the last sync") else found["why"]      # when, says the table
    return now.answer(title, why, rows, back="Back, decide later",
                      buttons=[{"do": ["choose", key, one["id"], found["token"]], "text": one["button"], "off": one["off"]} for one in found["sides"]])


PAGES = {"": overview, "events": events_page, "linked": linked_page, "problems": problems_page}


def page_of(sm, platform, page, plain, plugin=PLUGIN):
    now = Now(sm, platform, plain, plugin)

    if page in PAGES:
        return PAGES[page](now)

    if page.startswith("copies ") and page != "copies ":
        return copies_page(now, page.partition(" ")[2])

    if page.partition(" ")[0] in ("choice", "linked", "fetch") and page.partition(" ")[2]:
        return choice_page(now, page)

    return {"format": 1, "error": "This page is not known here. Game Save Manager on this Deck may be older than the panel."}


def with_pages(sm, platform, plain, plugin=PLUGIN):
    """16.10: the overview and, in "pages", every page that only reads: for the window of the PC, which has them at the first click. They share what takes long."""
    now = Now(sm, platform, plain, plugin)
    return {**PAGES[""](now), "pages": {key: made(now) for key, made in PAGES.items() if key}}


def look(sm, platform, page="", plugin=PLUGIN, pages=False):
    """The answer for one page. Whatever goes wrong is said in it."""
    ids = sm.game_ids()
    before = ids.STATE["lists"]

    if not Path(sm.CONFIG_PATH).exists():
        return {"format": 1, "error": "There are no settings here yet (Games.json)."}

    try:
        sm.ONLY_LOOK["on"] = True
        ids.STATE["lists"] = before or {}                   # the emulators' own lists of names are long: what was found in them before is in GameIDs.json

        try:
            plain = sm.load_config()
        except (OSError, ValueError) as error:
            return {"format": 1, "error": f"Games.json cannot be read now: {error}"}

        work = work_now(sm)
        return {**(with_pages(sm, platform, plain, plugin) if pages and not page else page_of(sm, platform, page, plain, plugin)), **({"progress": work} if work else {})}
    except Exception as error:
        return {"format": 1, "error": f"That did not work: {error.__class__.__name__}: {error}"}
    finally:
        sm.ONLY_LOOK["on"], ids.STATE["lists"] = False, before


def show(sm, platform, page="", plugin=PLUGIN, pages=False):
    """panel --json: one line of JSON, only ASCII: whatever the pipe can carry. What the work prints is kept back."""
    with contextlib.redirect_stdout(io.StringIO()):
        found = json.dumps(look(sm, platform, page, plugin, pages))

    print(found, flush=True)
    return 0


def as_text(data, width=84):
    """A page for a window or gaming mode (88 x 30): the same lines, without the buttons."""
    text, table = [], []
    wrap = lambda words, first, next_: textwrap.wrap(words, width, initial_indent=first, subsequent_indent=next_)

    def end_table():
        if table:
            wide = [max(len(row[n]) if n < len(row) else 0 for row in table) for n in range(max(map(len, table)))]
            text.extend(("    " + "   ".join(cell[:34].ljust(min(size, 34)) for cell, size in zip(row, wide))).rstrip()[:width] for row in table)
            table.clear()

    for row in [{"text": data["title"], "small": data["small"]}] + data["rows"] if not data.get("error") else [{"text": data["error"]}]:
        if row.get("kind") == "cells":
            table.append([cell["text"] if isinstance(cell, dict) else cell for cell in row["cells"]])
            continue

        end_table()
        small = str(row.get("small") or "")
        sign = next((sign for sign in ("Press A", "Click") if sign in small), "")
        small = small.partition(sign)[0] + ("Choose in NEEDS YOU, or with X in the menu." if row.get("page", "").partition(" ")[0] != "copies" and row.get("page", "").partition(" ")[2] else "") if sign else small
        text += ["", *wrap(row["text"], "  ", "  ")] if row.get("kind") == "head" else wrap(str(row.get("text") or ""), "  ", "    ") + wrap(small, "    " if row.get("text") else "  ", "    ")

    end_table()
    return text


# ---------------------------------------------------------------- the buttons
def saved_text(sm, config, done):
    """'2 saved and on the NAS, 1 waits for your choice'. done: {what became of it: [games]}"""
    names = lambda some: ", ".join(sm.name_shown(name, config["Games"]) for name in some[:3]) + (" ..." if len(some) > 3 else "")
    said = [f"{len(done['sent'])} saved and on the NAS"] * bool(done["sent"]) + [f"{len(done['here'])} saved, not on the NAS yet"] * bool(done["here"])
    said += [f"{len(done['asks'])} saved, but it waits for your choice ({names(done['asks'])})"] * bool(done["asks"])
    said += [f"{len(done['failed'])} could not be backed up ({names(done['failed'])}): the log says why"] * bool(done["failed"])
    return ", ".join(said) + "." if said else "Nothing to do: no save changed since its last backup."


def back_up_now(sm, config, platform):
    """Every game whose save changed since its last backup, as the watcher does it. While something is open no other emulator's copy and no linked program is written."""
    import pcwatch
    import solving
    watcher = pcwatch.Watcher(sm, platform)
    _, fallback = sm.get_roots(watcher.settings, platform)
    done = {"sent": [], "here": [], "asks": [], "failed": []}

    with solving.watch_games(sm, config, platform):
        if platform != "Windows" and pcwatch.desktop_mode(programs_now(platform)):      # there a game can be open that nobody knows
            solving.only_the_save(sm)

        for number, name in enumerate(watcher.games, start=1):
            sm.tell_count("Looking at your games", number, len(watcher.games))      # 16.2

            try:
                newest = watcher.newest(name)

                if not newest or not watcher.not_backed_up(name, newest, fallback):      # also what a linked game's backup did a moment ago
                    continue

                good = solving.back_up(sm, watcher.config, platform, name)
            except Exception:
                sm.plog.exception("PANEL    %s could not be backed up", name)
                good = False

            waits = name in sm.waiting_conflicts(watcher.device) or sm.linked_hold(watcher.device, name)
            done["asks" if waits else "failed" if not good else "sent" if solving.on_the_nas(sm, watcher.config, platform, name) else "here"].append(name)

    never = sum(1 for name in watcher.games if not sm.get_base(watcher.device, name) and not (fallback and sm.read_meta(sm.game_dir(fallback, name))) and watcher.newest(name))
    text = saved_text(sm, watcher.config, done) + (f" {never} game{' was' if never == 1 else 's were'} never backed up here: More tools > Backup all games." if never else "")
    return solving.told(not done["failed"], "failed" if done["failed"] else "done", text, bool(done["sent"]) and not done["here"] and not done["asks"])


def sync_all(sm, config, platform):
    """Sync all, without questions. While something is open, or on the desktop where nobody can tell, only the sending half: nothing here may be replaced then."""
    import pcwatch
    import solving
    _, why = solving.nas_or_why(sm, config.get("Settings", {}), platform)

    if why:
        return why

    runs = solving.something_runs(sm, config, platform)
    desk = platform != "Windows" and not runs and pcwatch.desktop_mode(programs_now(platform))
    sm.LAST_SYNC.update(conflicts=[], short="", held=0, sent=0)

    with solving.watch_games(sm, config, platform) as opened:
        if runs or desk:
            solving.only_the_save(sm)
            sm.WORK["stages"] = {"Sending local backups": (2, 98)}      # 16.3: the only half

            with solving.watch_games(sm, config, platform, ask=lambda: runs or "the desktop, where an open game cannot be seen"):
                code = sm.cmd_sync(argparse.Namespace(quick=True, alone=True), config, platform)      # it looked at each of 332 folders on the NAS: 163 instead of 8 seconds
        else:
            code = sm.cmd_syncall(argparse.Namespace(yes=True, only="", skip="", preview=False), config, platform)

    if runs or desk:
        sent = sm.LAST_SYNC["sent"]
        text = (f"{sent} sent to the NAS. " if sent else "Nothing waited to be sent. ") + (f"{runs} is open, so nothing was fetched: that comes when you close it." if runs else
                                                                                          "Nothing was fetched: on the desktop it cannot be seen whether a game is open.")
    else:
        text = sm.LAST_SYNC["short"].removeprefix("In short: ").replace("NEED YOUR CHOICE", "waiting for your choice")
        text = text[:1].upper() + text[1:] + (f" {sm.LAST_SYNC['held']} wait for the choice of their linked game." if sm.LAST_SYNC["held"] else "")
        text += f" {next(filter(None, opened))} was opened meanwhile: what is left follows when you close it." if any(opened) else ""

        if code and any(opened):                            # that is why, not a fault
            return solving.told(False, "open", text.strip())

    return solving.told(not code, "failed" if code else "done", text.strip() + (" Not everything worked: the log says why." if code else ""))


def bring_in_step(sm, config, platform):
    import solving
    return solving.work_instep(sm, config, platform, {}, None)


def sync_then_sleep(sm, config, platform):
    """16.2: the page in Decky puts the Deck to sleep when this is over ("sleep"), also when something did not work: it was put down, and what is left waits in the list."""
    return dict(sync_all(sm, config, platform), sleep=True)


# 16.2: the words of a button while it works, and how the bar is shared out: {how the label of sm.Progress begins: (from, to) in percent}
SYNC_STAGES = {"Sending local backups": (2, 20), "Checking for newer saves": (20, 50), "Uploading and fetching": (50, 87)}
WORKS = {"backup": ("Back up now", {"Looking at your games": (2, 98)}), "sync": ("Sync all", SYNC_STAGES), "syncsleep": ("Sync all, then sleep", SYNC_STAGES), "update": ("Update", {}), "instep": ("Bring in step now", {})}


@contextlib.contextmanager
def told_how_far(sm, word):
    """Around an action: its file is there from the beginning to the end, and touched every five seconds, for a step can take minutes."""
    what, stages = WORKS.get(word, ("One moment", {}))
    sm.WORK.update(what=what, part=0, stages=stages, told=0.0)
    sm.tell_work("Starting", 1 if stages else 0)
    over = threading.Event()

    def alive():
        while not over.wait(5):
            try:
                os.utime(sm.work_file())
            except OSError:
                pass

    threading.Thread(target=alive, daemon=True).start()

    try:
        yield
    finally:
        over.set()
        sm.WORK.update(what="", part=0, stages={})

        try:
            sm.work_file().unlink(missing_ok=True)
        except OSError:
            pass


CLOSED = "closed"                                           # 16.1: the last word of a button that you press after "is it closed?"


def cannot_be_seen(sm, config, platform, game):
    """16.1, the PC: has this game, or an entry that is linked with it, no program name? Then nobody can tell whether it is open."""
    return platform == "Windows" and any(not sm.process_names(one) for one in [game, *sm.linked_entries(game, config.get("Settings", {}), platform)])


def is_it_closed(sm, config, platform, words):
    """
    16.1: the answer to a button that puts another save in place of one whose game cannot be seen: not done, but a page ("then") that asks, with the same button and one word more.
    None: nothing to ask. The text screens and the Deck are not concerned: the Deck sees every game.
    """
    import solving
    key = words[1] if len(words) > 1 else ""
    kind, _, name = key.partition(" ")

    if platform != "Windows" or words[0] == "choose" and words[2:3] == ["mine"] and kind != "linked" or words[0] == "solve" and kind != "fetch":
        return None

    if kind == "linked":
        import instep
        group = next((g for g in instep.groups(sm, config.get("Settings", {}), platform) if g["name"] == name), None)
        game = solving.entry_of(config, group) if group else None
        blind = cannot_be_seen(sm, config, platform, game) if game else bool(group) and any(not copy["process"] for copy in group["copies"])
    else:
        game = solving.game_named(config, platform, sm, name)
        blind = bool(game) and cannot_be_seen(sm, config, platform, game)

    if not blind:
        return None

    shown = sm.name_shown(name, config.get("Games", []))
    page = {"format": 1, "version": sm.__version__, "title": f"Is {shown} closed?", "small": "Its program is not known here, so it cannot be seen whether it is open",
            "rows": [{"text": "An open game could write its old save again.", "level": "warn"}, {"small": "Edit a game (or More tools, Games the watcher cannot see) gives it a program name: then nobody has to ask."}],
            "buttons": [{"do": [*words, CLOSED], "text": "Yes, it is closed: go on"}], "switches": [], "back": "No, change nothing"}
    return dict(solving.told(False, "closed?", f"Nothing was changed yet: is {shown} closed?"), then=page)


def do(sm, config, platform, words):
    """panel --do: one button. The two of the overview and "instep" wait for another Game Save Manager that is busy, for some seconds; solve and choose do that themselves."""
    import solving
    sure = platform == "Windows" and len(words or ()) in (3, 5) and words[0] in ("solve", "choose") and words[-1] == CLOSED      # 16.1
    words = words[:-1] if sure else words
    word, rest = (words or [""])[0], words[1:]

    if not sure and (word, len(rest)) in (("solve", 1), ("choose", 3)):
        asks = is_it_closed(sm, config, platform, words)

        if asks:
            return asks

    if word == "solve" and len(rest) == 1:
        return solving.solve(sm, config, platform, rest[0])

    if word == "choose" and len(rest) == 3:
        return solving.choose(sm, config, platform, *rest)

    if word == "update" and not rest and platform != "Windows":      # 16.2: it takes the turn itself, in a program of its own
        import selfupdate
        return selfupdate.by_button(sm, config, platform)

    work = {"backup": back_up_now, "sync": sync_all, "instep": bring_in_step, **({"syncsleep": sync_then_sleep} if platform != "Windows" else {})}.get(word) if not rest else None

    if not work:
        return solving.told(False, "failed", "This button is not known here. Nothing was changed.")

    with sm.save_turn("backup", solving.WAIT, say=False) as mine:
        return work(sm, config, platform) if mine else solving.told(False, "busy", solving.BUSY)


def set_switch(sm, platform, key, value):
    """panel --set KEY --value VALUE: (done, what to say). Only what the panel shows can be set."""
    import selfupdate
    deck = platform != "Windows"

    if deck and key in (selfupdate.SWITCH, selfupdate.AFTER):
        return selfupdate.set_control(sm, key, value)

    said = {"DeckWatchFetch": ("Newer saves are fetched while no game is open.", "Newer saves are not fetched by themselves any more: Sync all does it."),
            "HolidayMode": (f"Holiday mode is on: backups stay on {here_is(platform)}.", "Holiday mode is off: what waits goes to the NAS, or press Sync all."),
            "FindNewGames": ("New games are looked for now and then.", "New games are not looked for any more."),
            "DeckNotices": ("After a game a message says when its save is on the NAS.", "No message after a game any more."),
            "ProveRestores": ("Every backup is tried out once a month, in a test folder.", "Backups are not tried out any more.")}

    if key not in said or key in ("DeckWatchFetch", "DeckNotices") and not deck or key == "ProveRestores" and deck or value not in ("on", "off"):
        return False, f"Not changed: {key} cannot be {value!r} here."

    on = value == "on"

    def change(data):
        settings = data.setdefault("Settings", {})

        if key == "HolidayMode" and isinstance(settings.get(key), dict):      # each kind of device has its own there
            settings[key][platform] = on
        else:
            settings[key] = on

    try:
        sm.edit_games_json(change)
    except (OSError, ValueError) as error:
        return False, f"Not changed: Games.json could not be written ({error})."

    sm.plog.info("PANEL    %s switched %s", key, value)
    return True, said[key][0 if on else 1]


def first(sm, platform, args):
    """
    savemanager.py calls this before it loads anything. --json: answers and ends. --do and --set: comes back when Games.json can be read, for they go on as an ordinary command (with the
    log, and with what a power cut left half done put right first); else the answer says why not.
    """
    if args.code:                                           # 16.3: for the small part in Decky: its other half and the page, of this version
        print(json.dumps({"version": sm.__version__, "back": BACK_PY, "page": PAGE_JS}), flush=True)
        os._exit(0)

    if args.json:
        code = show(sm, platform, args.page, args.plugin, args.pages)
        os._exit(code)                                      # at once: a question that still hangs at the NAS holds up nothing

    try:
        sm.load_config()
    except Exception as error:
        print(json.dumps({"ok": False, "result": "failed", "sent": False, "text": f"Nothing was done: Games.json cannot be read ({error})."}), flush=True)
        os._exit(1)


def act(sm, config, platform, args):
    """--do and --set: whatever the work prints, the last line is the answer."""
    try:
        if args.set:
            good, text = set_switch(sm, platform, args.set, str(args.value or "").strip())
            result = {"ok": good, "result": "done" if good else "failed", "sent": False, "text": text}
        else:
            sm.plog.info("PANEL    pressed: %s", " ".join(args.do))
            runs = work_now(sm)                             # 16.2: pressed in another window, or before this one was opened again

            if runs:
                import solving
                result = solving.told(False, "busy", f"Still busy: {runs['what']}. Nothing new was started.")
            else:
                with told_how_far(sm, (args.do or [""])[0]):
                    result = do(sm, config, platform, args.do)
    except Exception as error:
        sm.plog.exception("PANEL    stopped with an error")
        result = {"ok": False, "result": "failed", "sent": False, "text": f"That stopped with an error: {error}. The log says more."}

    print("\n" + json.dumps(result), flush=True)
    return 0 if result["ok"] else 1


# ---------------------------------------------------------------- the file for Decky
def plugin_files(sm):
    """{name in the zip: text}. where.json says where the program is, so the page never has to search for it."""
    where = {"python": sys.executable, "program": str(Path(sm.SCRIPT_DIR) / "savemanager.py")}
    package = {"name": FOLDER, "version": sm.__version__, "type": "module"}      # "module": else Decky reads index.js in its old way
    as_text = lambda data: json.dumps(data, indent=2) + "\n"
    return {"plugin.json": as_text(PLUGIN_JSON), "package.json": as_text(package), "main.py": MAIN_PY, "back.py": BACK_PY, "dist/index.js": INDEX_JS, "where.json": as_text(where)}


def is_ours(path):
    try:
        with zipfile.ZipFile(path) as z:
            return json.loads(z.read(f"{FOLDER}/plugin.json"))["name"] == NAME
    except Exception:                                       # a damaged zip raises more than BadZipFile
        return False


def make_zip(sm, folder=None):
    """Writes "Game Save Manager.zip" and returns its path. A file of that name that is not ours is never replaced."""
    if not folder:
        folder = Path.home() / "Downloads"
        folder = folder if folder.is_dir() else Path.home()

    target = Path(folder).expanduser() / f"{NAME}.zip"
    target.parent.mkdir(parents=True, exist_ok=True)

    if target.exists() and not is_ours(target):
        raise OSError(f"{target} is another file; move it first or name another folder")

    part = target.with_name(target.name + sm.COPY_TEMP)

    try:
        with zipfile.ZipFile(part, "w", zipfile.ZIP_DEFLATED) as z:
            for name, text in plugin_files(sm).items():
                entry = zipfile.ZipInfo(f"{FOLDER}/{name}", sm.datetime.now().timetuple()[:6])
                entry.compress_type, entry.external_attr = zipfile.ZIP_DEFLATED, 0o100644 << 16
                z.writestr(entry, text.encode("utf-8"))

        os.replace(part, target)
    finally:
        part.unlink(missing_ok=True)

    return target


def run(sm, config, platform, args):
    if getattr(args, "do", None) is not None or getattr(args, "set", None):
        return act(sm, config, platform, args)

    if getattr(args, "zip", None) is None:                  # as text: More tools, gaming mode, or the command without --json
        print("\n" + "\n".join(as_text(look(sm, platform, getattr(args, "page", "")))))
        return 0

    if platform == "Windows":
        print("Make this file on the Deck: it holds the place of the program there. Nothing was made.")
        return 1

    try:
        made = make_zip(sm, args.zip)
    except OSError as error:
        print(f"The file for Decky could not be made: {error}")
        return 1

    sm.plog.info("PANEL    the file for Decky was made: %s", made)
    print(f"Made: {made}\n\n"
          "Install it once, in gaming mode (Decky Loader must be on this Deck):\n"
          "  1. Press the ... button, choose Decky (the plug), then its cog.\n"
          "  2. General: switch Developer mode on.\n"
          f"  3. Developer: Install Plugin from ZIP File, Browse, choose \"{made.name}\", Install.\n"
          "A new file is only needed when this program moves to another folder: the page itself comes with each new version of the program.")
    return 0
