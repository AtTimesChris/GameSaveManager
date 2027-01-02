---
paths:
  - "deckpanel.py"
  - "pcpanel.py"
  - "editgame.py"
  - "findsaves.py"
  - "categories.py"
---

# Menus, gaming mode and the panels

For every change to a menu, a question, gaming mode, the Decky panel or the PC panel.

- Gaming mode (`big_menu`): every screen fits 88 x 30 (test_14816 draws them); tests pick lines by name, never by position.
- Games put away (`Settings.PutAway`, 15.9.30): `available_games` leaves them out; whatever follows a played game (launch, watcher, a group, `backup <name>`) must still take them (`away=True`).
- More tools are numbered in the order they are appended (differs per device): never group or test by fixed numbers.
- Edit a game (`editgame.py`, 15.9.6): `write` is the only way to Games.json there (old and new, notes, a yes); a new thing to change is one `edit_...` function and one line in
  `run`. Games that an emulator's entry makes (`Virtual`) have no entry of their own.
- `doctor --fix` (`healthcheck.fix`, 15.9.17): one look and one question for each kind, then the command that already did it; a new repair is one more pair in `steps`. It decides nothing about a save itself.
- Gaming mode runs the normal menus too (FULL MENU, MORE TOOLS, SET UP; 15.4.0): every question must go through `ask()` (a module that
  asks itself needs a hook like `findsaves.ASK`). `read_question` turns the printed choices into lines, so print them as ` 1  text` /
  ` Q  Quit` and name Enter in the prompt ("Enter = cancel"): B must never start anything. Comparison: `docs/GAMING_MODE.md`.
- `deckpanel.py`: the plugin's page knows no kinds; format 1 stands at the top of the file and is only added to, for a new page the user must install a new zip. `panel --json` writes nothing and does not ask the NAS (`ONLY_LOOK`).
- `pcpanel.py` (16.1): the same page in a window on the PC. It draws format 1 and loads nothing: looks and actions are programs of their own (`Work`), so whoever adds a line or button to `deckpanel.py`
  adds it for both (parity check 2 in `tests/test_16_1_pc_panel.py`). `lines_of` = what is drawn, tested without a window. A game without a program name is asked about on the PC (`is_it_closed`, "then").
- The window shows the last known page until the new one is there (16.10: `KEEPS`, `panel --json --pages`, `State/panel-seen.json`). Only a page that just tells something goes in `KEEPS`; a choice is never shown from before.
- A page with a choice (`choice`, `fetch`, `linked <name>`) may take `CHOICE_SECONDS`, any other `LOOK_SECONDS`, in both panels (16.11).
- How far an action of a panel is (16.2): `told_how_far` / `WORKS` in `deckpanel.py`, `tell_work` / `tell_count` in `savemanager.py`, one file `State/panel-work.json` that is there only while it works (older than a
  minute = nothing). A new long action gets its stages in `WORKS`. Since 16.3 the file in Decky is only a small part (`MAIN_PY`, `INDEX_JS`)
  that takes `BACK_PY` and `PAGE_JS` from the installed program (`panel --code`): change those two freely; raise `PLUGIN` and `LOADER` only when the small part itself changes.
- Menus (16.0): `MENU_FIRST` = the first screen, `other_letters` = V; `tools_menu(short=True)` only from T; `TOOLS_FIRST` by how a line begins; a new tool goes at the end and needs a heading in `TOOLS_SECTIONS`.
- Gaming mode draws each screen in one go over the last (`big_frame` / `big_paint`, never a wipe: Big Picture flickered); Windows
  controllers are read through XInput (`_xinput_reader`, ctypes), the Deck's through /dev/input/js*.
