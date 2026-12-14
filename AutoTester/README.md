# AutoTester

Two programs that test a project and write the results into its own to-do and testing documents.

| Program | What it does | Your PC meanwhile |
|---|---|---|
| **OFFSCREEN_TEST.bat** (`offscreen_tester.py`, route 2) | Qt programs: builds their real windows in the tester, draws them without showing them, clicks and types through Qt, takes pictures. Console programs: runs their commands with the answers typed in and reads what they print. | Free: nothing on your screen, mouse or keyboard is used. |
| **ONSCREEN_TEST.bat** (`onscreen_tester.py`, route 1) | The same steps with the windows shown and the **real mouse and keyboard** (through Windows), real screen pictures. For what only the screen proves: real typing and focus, Tab, how it looks. Console programs open in their own console window and get real key presses. | **Leave it alone.** Hold **Esc** to stop it at once. |

Each step runs in a process of its own (a crash stops one step and is reported), saves pictures in `results\pictures`, and the
report is `results\report_offscreen.md` / `report_onscreen.md`. The report also lists the open to-do items that no step tests yet.

## Put it in a project

1. Copy this whole folder into the project as `AutoTester` (for example `D:\Program Files - Mine\Plex-Duplicate-Manager\AutoTester`).
2. The project needs its tests in `AutoTester\autotest_project.py`:
   - **SesshKeeper:** copy `examples\SesshKeeper\autotest_project.py` (31 steps, already proven).
   - **Other projects:** the steps are specific to each program, so they have to be written once. Ask Claude in that project:
     *"Write AutoTester/autotest_project.py from the open items in the to-do and testing documents (see the template)."*
     `autotest_project_TEMPLATE.py` shows how, for Qt programs and console programs.
   Ready-made prompts for each of the three projects are in `prompts\` (paste one into a Claude session opened in that project).
3. Double-click `OFFSCREEN_TEST.bat` (or `ONSCREEN_TEST.bat`). They use the project's `.venv` Python when it has one, else `python`.

Options: `--list` (the steps, and how many open items have no step) · `--only ID ID` · `--no-record` (report only) ·
`--live` (the project's real data instead of a copy).

## The documents it finds and marks

It looks for `TODO.md` / `ToDo.md`, `Implementations.md`, `IMPROVEMENTS.md`, `PLAN.md`, `TESTING_CHECKLIST.md`, `TESTING.md`
in the project folder and its `docs` folder. A step marks the line that ends with `%%t <id>%%` (an Obsidian comment, hidden when
read):

- `[~] 🤖 ✅` worked · `[~] 🤖 ~` partly · `[~] 🤖 ❌` did not · `[~] 🤖 ✍️` works, with a remark — Claude's own testing.
- The note says how: 🖥️ off screen or 🖥️ on screen, with the picture's name.
- **Your own marks always win and are never changed:** `[x]`, `[x] - ❌`, `[~] ~`, `[x] ✍️`.
- When the project has `tools\check_testing.py` with `--auto` (SesshKeeper, Plex Duplicate Manager), that is used, so the
  project's own rules apply; otherwise the marks are written here and kept in `docs\AUTO_RESULTS.json`.

## Data

By default the steps work on a **copy** (made in `AutoTester\sandbox`), because steps really do things (type, set options, add
events). `--live` uses the real data when you want that; the SesshKeeper steps would then type into Session 8 and change settings.

## What it cannot do

- Decide by itself what a new feature should do: the steps say what to check, and they are written from the documents.
- Judge what needs you ("are the suggestions useful?", "does it match the D&D Beyond sheet?"): those come back as *idea* or
  *needs you*, with pictures, for you to answer (SesshKeeper's `GUIDED_TEST.bat` shows them one at a time).
- Things outside the program: taskbar pins, desktop shortcuts, sleep, a NAS, other PCs.
- Run anything heavy unasked: steps that would transcribe or use the graphics card are not written.

Nothing to install: it uses Python's own `ctypes` for the mouse, keyboard and screen pictures, and the project's own Qt.
