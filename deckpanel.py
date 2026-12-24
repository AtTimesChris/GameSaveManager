"""
16.0  The panel in the Deck's quick menu (the "..." button): a page of Decky Loader that shows the saves at a glance and has a few buttons.
    python savemanager.py panel --zip [folder]      make the file that Decky installs (default: Downloads)
Two halves. The page (INDEX_JS and MAIN_PY below) is installed once with that file. It only draws what the program tells it in FORMAT 1, and it
knows no games, problems or settings of its own: a new line, button or switch comes with an Upgrade of the program, never with a new file for Decky.
Written by hand, without build tools. It uses only what Decky 3.x and 4.x both have (Decky's own sources, read 2026-12-23).

What the page starts, always without a shell, as the user deck and never as root:
    panel --json [--page=KEY]        one line of JSON in format 1; it must be quick and change nothing. Asked for when the panel opens, after each action, every
                                     4 seconds while an action runs, else every 60 seconds
    panel --do WORD WORD ...         an action. Its last line is one line of JSON: {"ok": true or false, "text": "2 saved, 1 waits for your choice"}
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
"""
import json, os, sys, zipfile
from pathlib import Path

NAME = "Game Save Manager"                                  # Decky takes the name of the zip as the name of the plugin when it looks for an older copy
FOLDER = "game-save-manager"                                # the one folder in the zip
AUTHOR = "Game Save Manager"

PLUGIN_JSON = {"name": NAME, "author": AUTHOR, "flags": [], "api_version": 1,      # no flag "root": main.py runs as the user deck
               "publish": {"tags": [], "description": "Your game saves at a glance", "image": ""}}

MAIN_PY = r'''"""
Game Save Manager in Decky's quick menu: the half that starts the program. Made by `savemanager.py panel --zip`; the source is deckpanel.py there.
It takes only short texts from the page, never uses a shell and never runs as root.
"""
import asyncio, json, os
from pathlib import Path

import decky

HERE = Path(__file__).resolve().parent
LOOK_SECONDS = 20                                           # a look that takes longer is stopped: it only reads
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
        try:
            child = await self._start(["--json"] + ([f"--page={page}"] if page else []), asyncio.subprocess.PIPE, asyncio.subprocess.DEVNULL)

            try:
                out, _ = await asyncio.wait_for(child.communicate(), LOOK_SECONDS)
            except asyncio.TimeoutError:
                child.kill()
                await child.wait()
                return {"error": f"No answer in {LOOK_SECONDS} seconds."}

            return last_json(out.decode("utf-8", "replace"))
        except Exception as error:
            return {"error": str(error)}
        finally:
            if self.looks.get(page) is asyncio.current_task():
                del self.looks[page]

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
        await decky.emit("done", {"ok": bool(said.get("ok")) and not said.get("error"), "text": str(text or "Done")})
'''

INDEX_JS = r'''// Game Save Manager in Decky's quick menu: the page. Made by `savemanager.py panel --zip`; the source and the description of format 1 are in deckpanel.py there.
const NAME = "Game Save Manager";
const init = window.__DECKY_SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED_deckyLoaderAPIInit;
if (!init) throw new Error("Decky's plugin interface was not found");
const api = init.connect(1, NAME);
const look = api.callable("look"), press = api.callable("press"), flip = api.callable("flip");
const R = window.SP_REACT, h = R.createElement;
const COLOUR = { ok: "#8bc34a", warn: "#ffc82c", fail: "#ff6b6b", dim: "#9aa4ad" };
const WORKING = 4000, RESTING = 60000;                     // milliseconds between two looks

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
      setWork(say(next.busy));
      // The overview keeps its lines when one look fails. A page does not: its buttons may belong to a choice that is settled
      setSeen((old) => ({ ...old, [page]: next.error && !page && old[page] ? { ...old[page], error: next.error } : next }));
      timer = setTimeout(go, next.busy ? WORKING : RESTING);
    };
    go();
    return () => { on = false; clearTimeout(timer); };
  }, [page, count]);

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

export default () => {
  const done = api.addEventListener("done", (result) => {
    const r = result && typeof result === "object" ? result : { ok: true, text: say(result) };
    if (heard) heard(r);
    api.toaster.toast({ title: NAME, body: say(r.text) || "Done" });
  });
  return {
    name: NAME,
    content: h(Panel),
    icon: h("svg", { viewBox: "0 0 24 24", width: "1em", height: "1em", fill: "currentColor" }, h("path", { d: "M4 3h13l4 4v14H3V4zm3 2v5h9V5zm5 8a3 3 0 100 6 3 3 0 000-6z" })),
    onDismount() { api.removeEventListener("done", done); },
  };
};
'''


def plugin_files(sm):
    """{name in the zip: text}. where.json says where the program is, so the page never has to search for it."""
    where = {"python": sys.executable, "program": str(Path(sm.SCRIPT_DIR) / "savemanager.py")}
    package = {"name": FOLDER, "version": sm.__version__, "type": "module"}      # "module": else Decky reads index.js in its old way
    as_text = lambda data: json.dumps(data, indent=2) + "\n"
    return {"plugin.json": as_text(PLUGIN_JSON), "package.json": as_text(package), "main.py": MAIN_PY, "dist/index.js": INDEX_JS, "where.json": as_text(where)}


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
    if getattr(args, "zip", None) is None:
        print("The panel for the Deck's quick menu. On the Deck: python3 savemanager.py panel --zip   makes the file that Decky installs.")
        return 1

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
          "A new file is only needed when this program moves to another folder, or when CHANGES says so.")
    return 0
