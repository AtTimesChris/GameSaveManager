"""
A project's tests for the AutoTester. Copy this file to autotest_project.py (in the AutoTester folder inside the project)
and fill it in, or ask Claude: "write AutoTester/autotest_project.py from the open items in the to-do and testing documents".

Each step is tied to the document line it tests by an id: the line ends with  %%t <id>%%  (an Obsidian comment, hidden
when read). The testers then mark that line. Ids already used by tools/check_testing.py (docs/testing_checks.json) work too.

A step gets the object start(ctx) returned (or ctx itself when there is no start) and returns (result, note, [pictures]):
  result: "ok" (did what it says), "partly", "fail", "idea" (works, with a remark for the user), "needs you" (only the user
  can judge; nothing is marked).
What ctx gives (autotest_core.Ctx):
  ctx.root (the project folder), ctx.box (a sandbox folder for copies), ctx.live (--live: use the real data),
  ctx.onscreen (program 2: shown windows, real mouse and keyboard),
  Qt programs: ctx.qt_app(), ctx.click(widget), ctx.type(widget, text), ctx.key(widget, "ctrl+z"), ctx.picture(widget, name),
               ctx.wait(ms), ctx.next[title] = answer for a question box (QMessageBox / QInputDialog / QFileDialog), ctx.asked
  console programs: ctx.run_cli([...], keys="1\\nq\\n") -> (exit code, output)    (off screen)
                    hwnd = ctx.console("python savemanager.py", "Test window"); win_input.type_text("1\\n");
                    ctx.console_picture(hwnd, name)                                (on screen)
where="offscreen" / "onscreen" / "both" chooses which program runs a step.
"""
from pathlib import Path

from autotest_core import step

HERE = Path(__file__).resolve().parent


def before_run(ctx):
    """Optional, once per run: make the copy of the data the steps use (skip when ctx.live)."""


def start(ctx):
    """Optional, before every step (each step runs in its own process): start the program and return what the steps need.
    Qt example:
        qt = ctx.qt_app()
        import sys; sys.path.insert(0, str(ctx.root))
        from app.main_window import MainWindow          # the project's own window
        w = MainWindow(...); w.show(); ctx.wait(500)
        return {"ctx": ctx, "main": w}
    Console programs need nothing here: return ctx."""
    return ctx


def finish(ctx):
    """Optional, after every step."""


# ---------------------------------------------------------------- examples (delete them)
@step("demo-1", "A console program starts and leaves with Q", area="menu", where="offscreen")
def menu_quits(ctx):
    code, out = ctx.run_cli(["python", "savemanager.py"], keys="q\n", timeout=60)
    return ("ok" if code == 0 else "fail"), f"Exit code {code}; last line: {out.strip().splitlines()[-1:]!r}", []


@step("demo-2", "The same, on screen with real keys", area="menu", where="onscreen")
def menu_quits_on_screen(ctx):
    import win_input
    hwnd = ctx.console("python savemanager.py", "AutoTester menu")
    pic = ctx.console_picture(hwnd, "demo-2_menu")
    win_input.type_text("q\n"); ctx.wait(1500)
    return "idea", "The menu was shown and Q was pressed; look at the picture.", [pic]
