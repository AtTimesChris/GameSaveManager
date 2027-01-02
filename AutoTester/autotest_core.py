"""
The shared part of the two testers (offscreen_tester.py and onscreen_tester.py).

Copy the whole AutoTester folder into a project (for example <project>\\AutoTester). It finds:
  - the project: the first folder above it that has docs\\, CLAUDE.md or .git;
  - the to-do and testing documents: TODO.md / ToDo.md, Implementations.md, IMPROVEMENTS.md, PLAN.md, TESTING_CHECKLIST.md,
    TESTING.md (in the project folder or its docs folder);
  - the project's tests: autotest_project.py beside this file (one per project; see autotest_project_TEMPLATE.py).

Results go into the project's documents as Claude-style marks, the same ones as check-testing:
  [~] 🤖 ✅ worked · [~] 🤖 ~ partly · [~] 🤖 ❌ did not · [~] 🤖 ✍️ works, with a remark for you
on lines that end with %%t <id>%% (your own marks [x] / [x] - ❌ / [~] ~ / [x] ✍️ always win and are never changed).
When the project has tools/check_testing.py with --auto, that is used instead, so its own rules apply.
The note says how it was tested: 🖥️ off screen (real windows drawn, never shown) or 🖥️ on screen (real mouse and keyboard).
"""
import importlib.util, json, os, re, subprocess, sys, time, traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOC_NAMES = ("TODO.md", "ToDo.md", "Todo.md", "Implementations.md", "IMPROVEMENTS.md", "PLAN.md", "TESTING_CHECKLIST.md", "TESTING.md")
AUTO_MARKS = {"ok": "[~] 🤖 ✅", "partly": "[~] 🤖 ~", "fail": "[~] 🤖 ❌", "idea": "[~] 🤖 ✍️"}
USER_MARK = re.compile(r"^\s*(?:[-*+]|\d+[.)]) \[[xX]\]")            # yours: [x], [x] - ❌, [x] ✍️
OPEN_LINE = re.compile(r"^\s*(?:[-*+]|\d+[.)]) \[[ ~]\]")             # not done yet: [ ], [~] ~, [~] 🤖 …
HEAD = re.compile(r"^(\s*(?:[-*+]|\d+[.)]) )\[[ xX~]\](?: - ❌| ✍️?| 🤖 (?:✅|❌|~|✍️?)| ~)? ?")
TAG = re.compile(r"%%t ([^%]+)%%\s*$")
STEPS = []


def obsidian_safe(line):
    """Obsidian reads a bare <word> as an HTML tag and hides it (and can break what follows): wrap each one in backticks.
    Text already inside backticks is left as it is."""
    parts = line.split("`")                                 # even parts are outside backticks (an odd count of ticks: left alone)

    if len(parts) % 2 == 0:
        return line

    for i in range(0, len(parts), 2):
        parts[i] = re.sub(r"<(?!!--)[^<>]*>", lambda m: f"`{m.group(0)}`", parts[i])

    return "`".join(parts)


def step(check_id, title, area="", where="both"):
    """A test step. where: "both", "offscreen" (Qt-level only) or "onscreen" (needs the real screen, mouse or keyboard).
    The function gets the project object from autotest_project.start(ctx) and returns (result, note, [pictures]);
    result: ok / partly / fail / idea (works, with a remark) / needs you."""
    def add(fn):
        STEPS.append({"id": str(check_id), "title": title, "area": area, "where": where, "fn": fn}); return fn
    return add


# ------------------------------------------------------------------ the project and its documents
def project_root(start=HERE):
    for folder in [start, *start.parents]:
        if folder != HERE and any((folder / n).exists() for n in ("docs", "CLAUDE.md", ".git")):
            return folder
    raise SystemExit("No project found above this folder: copy the AutoTester folder into a project.")


def documents(root):
    out = []
    for folder in (root, root / "docs"):
        for name in DOC_NAMES:
            p = folder / name
            if p.is_file() and p not in out:
                out.append(p)
    return out


def open_items(root):
    """[(document, line number, text, [ids])] for every checkbox line not marked done by the user."""
    items = []
    for doc in documents(root):
        for n, line in enumerate(doc.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if OPEN_LINE.match(line):
                m = TAG.search(line)
                items.append((doc, n, HEAD.sub("", line[:m.start()] if m else line).strip(), m.group(1).split() if m else []))
    return items


def load_project():
    path = HERE / "autotest_project.py"
    if not path.is_file():
        raise SystemExit("No autotest_project.py here: copy autotest_project_TEMPLATE.py to autotest_project.py and fill it in "
                         "(or ask Claude to write it from the project's documents).")
    sys.path.insert(0, str(HERE))
    spec = importlib.util.spec_from_file_location("autotest_project", path)
    mod = importlib.util.module_from_spec(spec); sys.modules["autotest_project"] = mod; spec.loader.exec_module(mod)
    return mod


# ------------------------------------------------------------------ what a step gets
class Ctx:
    """Everything a step may use. onscreen: windows shown and the real mouse / keyboard; else drawn off the screen."""
    def __init__(self, root, onscreen, live):
        self.root, self.onscreen, self.live = root, onscreen, live
        self.box = HERE / "sandbox"; self.pictures = HERE / "results" / "pictures"
        self.pictures.mkdir(parents=True, exist_ok=True)
        self.qt = None; self.asked = []; self.next = {}

    # ---- Qt programs
    def qt_app(self):
        """The QApplication, set up for the mode. Off screen: every window is drawn but never shown on the screen."""
        os.environ.pop("QT_QPA_PLATFORM", None)
        from PySide6.QtCore import QObject, QEvent, Qt
        from PySide6.QtWidgets import QApplication
        self.qt = QApplication.instance() or QApplication([])
        if not self.onscreen:
            class Hide(QObject):
                def eventFilter(self, obj, ev):
                    if ev.type() == QEvent.Polish and obj.isWidgetType() and obj.isWindow():
                        obj.setAttribute(Qt.WA_DontShowOnScreen, True)
                    return False
            self._hide = Hide(); self.qt.installEventFilter(self._hide)
        self._answer_boxes()
        return self.qt

    def _answer_boxes(self):
        """Question boxes are answered by the step (ctx.next[title] = answer), else with their safe default (No / Cancel)."""
        from PySide6.QtWidgets import QMessageBox, QInputDialog, QFileDialog
        def box(kind):
            def f(parent, title, text, *a, **k):
                self.asked.append(f"{kind}: {title}: {str(text)[:160]}")
                if title in self.next:
                    return self.next.pop(title)
                buttons = [x for x in a if isinstance(x, QMessageBox.StandardButton)]
                return buttons[-1] if len(buttons) >= 2 else (QMessageBox.No if kind == "question" else QMessageBox.Ok)
            return staticmethod(f)
        for kind in ("question", "information", "warning", "critical"):
            setattr(QMessageBox, kind, box(kind))
        def give(kind, default):
            def f(parent, title, *a, **k):
                self.asked.append(f"{kind}: {title}")
                if title in self.next:
                    want = self.next.pop(title)
                    return want(*a) if callable(want) else want
                return default
            return staticmethod(f)
        QInputDialog.getInt = give("getInt", (0, False)); QInputDialog.getText = give("getText", ("", False))
        QInputDialog.getItem = give("getItem", ("", False)); QInputDialog.getDouble = give("getDouble", (0.0, False))
        QFileDialog.getExistingDirectory = give("folder", ""); QFileDialog.getSaveFileName = give("save", ("", ""))
        QFileDialog.getOpenFileName = give("open", ("", ""))

    def wait(self, ms=200):
        if self.qt is not None:
            from PySide6.QtTest import QTest
            QTest.qWait(ms)
        else:
            time.sleep(ms / 1000)

    def _screen_rect(self, widget):
        dpr = widget.screen().devicePixelRatio() if widget.screen() else 1.0
        top_left = widget.mapToGlobal(widget.rect().topLeft())
        return (int(top_left.x() * dpr), int(top_left.y() * dpr),
                int((top_left.x() + widget.width()) * dpr), int((top_left.y() + widget.height()) * dpr))

    def picture(self, widget, name):
        """A picture of a window or widget. On screen: what the screen really shows there."""
        self.wait(450)   # Windows animates tick boxes for a moment
        path = self.pictures / f"{name}.png"
        if self.onscreen:
            import win_input
            widget.window().raise_(); widget.window().activateWindow(); self.wait(300)
            return Path(win_input.screenshot(self._screen_rect(widget), path)).name
        widget.grab().save(str(path))
        return path.name

    def click(self, widget, button="left", double=False):
        """Click a widget: through Windows with the real mouse on screen, through Qt off screen."""
        if self.onscreen:
            import win_input
            widget.window().raise_(); widget.window().activateWindow(); self.wait(200)
            l, t, r, b = self._screen_rect(widget)
            win_input.click((l + r) / 2, (t + b) / 2, button, double); self.wait(200)
        else:
            from PySide6.QtCore import Qt
            from PySide6.QtTest import QTest
            (QTest.mouseDClick if double else QTest.mouseClick)(widget, Qt.RightButton if button == "right" else Qt.LeftButton)
            self.wait(100)

    def type(self, widget, text):
        """Type into a widget (it is clicked first on screen, so it really has the keyboard)."""
        if self.onscreen:
            import win_input
            self.click(widget); win_input.type_text(text); self.wait(200)
        else:
            from PySide6.QtTest import QTest
            widget.setFocus(); QTest.keyClicks(widget, text); self.wait(100)

    def key(self, widget, combo):
        """Press keys: "tab", "shift+tab", "ctrl+z", "ctrl+shift+enter"."""
        if self.onscreen:
            import win_input
            win_input.press(combo); self.wait(200)
        else:
            from PySide6.QtCore import Qt
            from PySide6.QtTest import QTest
            parts = combo.lower().split("+")
            mods = Qt.KeyboardModifier.NoModifier
            for m, q in (("ctrl", Qt.ControlModifier), ("shift", Qt.ShiftModifier), ("alt", Qt.AltModifier)):
                if m in parts:
                    mods |= q
            name = parts[-1]
            keys = {"tab": Qt.Key_Backtab if "shift" in parts else Qt.Key_Tab, "enter": Qt.Key_Return, "return": Qt.Key_Return,
                    "esc": Qt.Key_Escape, "space": Qt.Key_Space, "up": Qt.Key_Up, "down": Qt.Key_Down, "delete": Qt.Key_Delete,
                    "backspace": Qt.Key_Backspace, **{f"f{n}": getattr(Qt, f"Key_F{n}") for n in range(1, 13)}}
            QTest.keyClick(widget, keys.get(name) or getattr(Qt, f"Key_{name.upper()}"), mods); self.wait(100)

    # ---- console programs
    def run_cli(self, args, keys="", timeout=120, cwd=None):
        """Off screen: run the program with typed answers sent in; -> (exit code, everything it printed)."""
        done = subprocess.run(args, input=keys, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=timeout, cwd=str(cwd or self.root))
        return done.returncode, (done.stdout or "") + (done.stderr or "")

    def console(self, command, title, cwd=None):
        """On screen: open the program in its own console window (titled `title`) and bring it to the front. -> hwnd."""
        import win_input
        win_input.dpi_aware()
        subprocess.Popen(f'start "{title}" cmd /k "title {title} && {command}"', shell=True, cwd=str(cwd or self.root))
        for _ in range(50):
            found = win_input.windows(title)
            if found:
                win_input.bring_to_front(found[0][0]); time.sleep(0.8); return found[0][0]
            time.sleep(0.2)
        raise RuntimeError(f"the console window '{title}' did not open")

    def console_picture(self, hwnd, name):
        import win_input
        return Path(win_input.screenshot(win_input.window_rect(hwnd), self.pictures / f"{name}.png")).name


# ------------------------------------------------------------------ running
def run_child(step_id, onscreen, live):
    """One step, in this process: prints one line AUTOTEST_RESULT {json}."""
    project = load_project()
    root = project_root()
    st = next(s for s in STEPS if s["id"] == step_id)
    ctx = Ctx(root, onscreen, live)
    started = time.perf_counter()
    try:
        if hasattr(project, "prepare"):
            project.prepare(ctx)
        p = project.start(ctx) if hasattr(project, "start") else ctx
        result, note, pictures = st["fn"](p)
    except Exception as exc:
        name = type(exc).__name__
        result = "needs you" if name == "Abort" else "fail"
        note = ("Stopped: you pressed Esc." if name == "Abort" else f"The step itself failed: {name}: {exc} | "
                + " ".join(traceback.format_exc().splitlines()[-4:]))
        pictures = []
    out = {"id": step_id, "title": st["title"], "area": st["area"], "result": result, "note": note, "pictures": pictures,
           "asked": ctx.asked, "seconds": round(time.perf_counter() - started, 1), "mode": "on screen" if onscreen else "off screen",
           "when": time.strftime("%Y-%m-%d %H:%M:%S"), "live": live}
    print("AUTOTEST_RESULT " + json.dumps(out, ensure_ascii=False), flush=True)
    if hasattr(project, "finish"):
        try:
            project.finish(ctx)
        except Exception:
            pass


def run_all(script, onscreen, only=None, record=True, live=False):
    project = load_project()
    root = project_root()
    mode = "onscreen" if onscreen else "offscreen"
    wanted = [s for s in STEPS if (not only or s["id"] in only)
              and (s["where"] == "both" or s["where"] == mode)]
    if hasattr(project, "before_run"):
        project.before_run(Ctx(root, onscreen, live))
    results = []
    for s in wanted:
        done = subprocess.run([sys.executable, "-X", "faulthandler", str(script), "--child", s["id"]] + (["--live"] if live else []),
                              capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=str(HERE))
        line = next((l for l in done.stdout.splitlines() if l.startswith("AUTOTEST_RESULT ")), None)
        r = json.loads(line[16:]) if line else {
            "id": s["id"], "title": s["title"], "area": s["area"], "result": "fail", "pictures": [], "asked": [], "seconds": 0,
            "mode": "on screen" if onscreen else "off screen", "when": time.strftime("%Y-%m-%d %H:%M:%S"), "live": live,
            "note": f"The program stopped during this step (exit code {done.returncode}). " +
                    " | ".join([l for l in (done.stderr or "").splitlines() if "File " in l or "Error" in l][-4:])}
        results.append(r)
        print(f"{r['id']:8} {r['result']:10} {r['title']}" + ("" if r["result"] == "ok" else f"\n         {r['note'][:600]}"), flush=True)      # what went wrong, without opening the report
        if r["note"].startswith("Stopped: you pressed Esc"):
            break
    merged = save_results(results, mode)
    report(root, merged, mode)
    if record:
        record_results(root, [r for r in results if r["result"] in AUTO_MARKS])
    return results


def save_results(results, mode):
    path = HERE / "results" / f"{mode}_results.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []
    ids = {r["id"] for r in results}
    merged = [r for r in old if r["id"] not in ids] + results
    order = {s["id"]: n for n, s in enumerate(STEPS)}
    merged.sort(key=lambda r: order.get(r["id"], 999))
    path.write_text(json.dumps(merged, indent=1, ensure_ascii=False), encoding="utf-8")
    return merged


def report(root, results, mode):
    covered = {s["id"] for s in STEPS}
    items = open_items(root)
    untested = [i for i in items if not set(i[3]) & covered]
    lines = [f"# AutoTester report: {root.name} ({'on screen, real mouse and keyboard' if mode == 'onscreen' else 'off screen'})", "",
             f"{time.strftime('%Y-%m-%d %H:%M')}. Claude's own testing, not yours: your own marks always win.", "",
             "ok = did what it says · partly = some of it · fail = did not · idea = works, with a remark for you · needs you = only you can judge", ""]
    for r in results:
        lines += [f"## {r['id']} {r['title']} — {r['result']}", "", r["note"], ""] + [f"![[{p}]]" for p in r["pictures"]]
        if r.get("asked"):
            lines += ["", "Questions the program asked (answered by the test): " + " / ".join(r["asked"])[:500]]
        lines += [f"_({r.get('mode', '')}, {r['seconds']} s, {r.get('when', '')})_", ""]
    lines += [f"## Open items with no test yet ({len(untested)})", "",
              "Lines in the to-do and testing documents that are not done and that no step in autotest_project.py covers "
              "(a step covers a line that ends with %%t <its id>%%)."]
    for doc, n, text, ids in untested[:200]:
        lines.append(f"- {doc.name}:{n} {('[' + ' '.join(ids) + '] ') if ids else ''}{text[:140]}")
    (HERE / "results" / f"report_{mode}.md").write_text("\n".join(obsidian_safe(x) for x in lines) + "\n", encoding="utf-8")
    print(f"Report: {HERE / 'results' / f'report_{mode}.md'}  ({len(untested)} open items have no test yet)")


def record_results(root, results):
    """The results as Claude's own marks in the project's documents."""
    checker = root / "tools" / "check_testing.py"
    if checker.is_file() and "--auto" in checker.read_text(encoding="utf-8", errors="replace"):
        for r in results:
            words = f"🖥️ {r.get('mode', '')} ({', '.join(r['pictures']) or 'no picture'}): {r['note'].splitlines()[0][:160]}"
            subprocess.run([sys.executable, str(checker), "--auto", r["id"], r["result"], words], cwd=str(root),
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        print(f"Recorded {len(results)} result(s) through tools/check_testing.py --auto")
        return
    path = root / "docs" / "AUTO_RESULTS.json"   # no checker with --auto: the marks are written here
    autos = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    for r in results:
        autos[r["id"]] = {"result": r["result"], "when": r.get("when", ""), "note": f"🖥️ {r.get('mode', '')}: {r['note'][:300]}"}
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(autos, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    changed = 0
    for doc in documents(root):
        text = doc.read_text(encoding="utf-8", errors="replace"); out = []
        for line in text.split("\n"):
            m = TAG.search(line)
            if m and not USER_MARK.match(line):
                ids = m.group(1).split(); got = [autos[i]["result"] for i in ids if i in autos]
                if got:
                    worst = "fail" if "fail" in got else "partly" if ("partly" in got or len(got) < len(ids)) else \
                            "idea" if "idea" in got else "ok"
                    new = HEAD.sub(lambda h: h.group(1) + AUTO_MARKS[worst] + " ", line, count=1)
                    changed += new != line; line = new
            out.append(line)
        if "\n".join(out) != text:
            doc.write_text("\n".join(out), encoding="utf-8")
    print(f"Recorded {len(results)} result(s) in docs/AUTO_RESULTS.json; {changed} line(s) re-marked")


def main(script, onscreen):
    import argparse
    p = argparse.ArgumentParser(description=(sys.modules["__main__"].__doc__ or ""), formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--only", nargs="+", help="run these step ids only")
    p.add_argument("--list", action="store_true", help="list the steps and the open items with no test")
    p.add_argument("--no-record", action="store_true", help="do not write the marks into the documents")
    p.add_argument("--live", action="store_true", help="use the project's real data instead of a copy (the steps may change it)")
    p.add_argument("--child", help=argparse.SUPPRESS)
    a = p.parse_args()
    if a.child:
        load_project(); run_child(a.child, onscreen, a.live); return
    if a.list:
        load_project(); root = project_root()
        for s in STEPS:
            print(f"{s['id']:8} {s['where']:9} {s['title']}")
        items = open_items(root); covered = {s["id"] for s in STEPS}
        print(f"\n{len(items)} open item(s) in {', '.join(d.name for d in documents(root))}; "
              f"{sum(1 for i in items if set(i[3]) & covered)} covered by a step.")
        return
    run_all(script, onscreen, set(a.only) if a.only else None, not a.no_record, a.live)
