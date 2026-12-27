# 16.1: the panel on the PC (TODO 362)

Asked by the user on 2026-12-27: "Should the pc watcher also act like the decky plugin with that interface on pc", and then to plan it as 16.1 "to have parity with the decky plugin".
**Built in 16.1 (2026-12-27).** One difference: a second start finds the open window with a Windows event, not a mutex. Line names below are those of 16.0. The user first tests 16.0 (TESTING 13zs); what they find in the Deck's panel counts for this one too.

## What it is
A left click on the icon by the clock opens a small window that shows and does the same as the panel in the Deck's quick menu. The right click keeps today's menu, with its numbers.

## How it looks
The same page as on the Deck: `docs/panel/overview.png`, `choose.png` and `linked.png` (made-up games). They are the drawing for this window; the differences are in the table.

- One column, 420 points wide, as high as its contents up to 80 % of the screen, then it scrolls (mouse wheel). It stands in the corner by the clock, on the screen where the icon is.
- Colours: page `#0e141b`, buttons and lists `#23303d` (lighter under the mouse), text `#e6e9ed`, grey `#9aa4ad`, ok `#8bc34a`, warn `#ffc82c`, fail `#ff6b6b`, switch on `#1a9fff`. The last five are those of the
  plugin (`COLOUR` in `INDEX_JS`). Font Segoe UI: title 16 bold, lines 12, small lines and headings 10. Sharp on a scaled screen (tell Windows that the program knows about DPI before the first window).
- From top to bottom: title "Game Save Manager" with a close button, the small line "PC, version 16.1", then buttons, rows and switches in the order of the data. On a page: Back at the top left, the title of the page, its
  rows, its buttons below. A row that can be pressed shows a hand and gets lighter; one that cannot stays flat. A thin line stands between the rows.
- Two saves side by side: a table with as many columns as the data has, the further value green, one button for each save below it, "Back, decide later" last.
- While something works: "Busy ..." and the name of the action at the top, the buttons grey. Afterwards one line with the result, and it looks again.
- Keyboard: Tab and the arrows go through what can be pressed, Enter presses, Esc goes back one page and closes on the first. Nothing can be done with the mouse only.

## Parity with the panel on the Deck

| Deck (16.0) | PC (16.1) |
|---|---|
| Opened from the quick menu | Left click on the icon; also `savemanager.py panel --window` and a line at the end of More tools (Windows only) |
| Back up now, Sync all | the same (`--do backup`, `--do sync`); with a game open only the sending half |
| Needs you, with a page or a button for each problem | the same |
| Two saves side by side, hearts and play time, the third answer "before" | the same |
| What happened; linked games; copies of a game; other devices; new games; games to link | the same |
| Watcher and what is open; last sync; a waiting version | the same |
| Switches: fetch by itself, holiday mode, look for new games, own update and its time | Holiday mode and look for new games are there; added: "Try out the backups once a month" (`ProveRestores`). The other two are for the Deck only |
| "Press A to ..." | "Click to ..." |
| (none) | One more button, last: "Open Game Save Manager", as number 1 of the icon's menu |

Rule: whoever adds a line, button or switch to `deckpanel.py` adds it for both. The window draws format 1 (top of `deckpanel.py`) and knows no kinds of its own; what it does not know it passes over.

## How it is built
1. **`deckpanel.py`, the contents.**
   - The words: "Press A" stands in ten rows. One helper gives "Press A" or "Click" by platform (`as_text` cuts at "Press A": change it with it). The Deck's texts stay letter for letter the same.
   - The texts of problems: the first real look on the PC (2026-12-27) showed the whole Windows error with its path in the title of a row. In `problem_rows` the title becomes "<game> could not be backed up" and the small line a
     plain reason ("Windows did not let a folder be renamed. Click to try again"); the full text stays in the log. The Deck gets this too, without a new zip.
   - `switches`: `ProveRestores` on the PC. `set_switch` takes only keys that are in `switches`, so nothing else is needed.
   - "Open Game Save Manager" is a button that the window adds itself: it is no action of `--do`.
2. **`pcpanel.py`, the window** (new, at the end of `PROGRAM_FILES`). `tkinter` belongs to Python on Windows (8.6 on this PC), so nothing is installed. Rows and buttons are drawn with plain Frames and Labels: the ready-made ttk
   look cannot have these colours everywhere.
   - `class Panel`: `draw(data)` for format 1, `open(page)`, `back()`, `press(words)`, `flip(key, value)`. A pure function `lines_of(data)` turns the JSON into what is drawn, so that nearly everything is tested without a window.
   - It never loads games itself. A look = `panel --json --page=KEY`, an action = `panel --do ...`, a setting = `panel --set=KEY --value=V`: the program as a process of its own, `NO_WINDOW`, in a thread; the answer comes through a
     queue that the window reads with `after`. So the window never hangs, not even when the NAS does. The same limits as `MAIN_PY`: a look 20 s, 1 to 8 short texts, never a shell, one action at a time, a look that began before an
     action ended is thrown away; output of an action to a file, so that closing the window never stops a backup.
   - Looks: when it opens, after each action, every 4 s while one runs, else every 60 s, and none while it is closed.
   - One window for each program folder (a mutex like `only_one` in `pcwatch.py`): a second click brings it to the front. It closes with Esc and the close button, not when it loses the focus (one compares with a game beside it).
   - The process ends when the window closes: the watcher stays as small as now, and a fault in the window can never stop the watcher.
3. **`pcwatch.py`, the icon.** `Tray.loop` calls `show_menu` for the left and the right button (0x0202, 0x0205). The left one starts `panel --window` with `pythonw`; when that is not possible (no `tkinter`, the start fails) it shows
   the menu as today. New item 6 "Show the panel", so that it can be found; the numbers 1 to 5 and those from 100 stay. The notices keep naming the icon.
4. **A program that nobody can see.** On the PC a game without a program name in Games.json cannot be seen as open. The text screens ask "is it closed?" (`solving.really_closed`, `SAID_CLOSED`). The window needs the same: first look
   what `panel --do choose` answers there now; when it would replace without asking, the answer becomes "asks" with a page "Is <game> closed?" and two buttons, and only the yes goes on. This is the one place where a save is at stake.

## What stays as it is
Every menu, number, command and setting. The window adds no new way to a save: all goes through `solving.py` and `deckpanel.do`. It opens only by a click, never by itself and never over a game.

## Tests (`tests/test_16_1_pc_panel.py`)
1. `lines_of` with the samples of `tests/test_16_panel.py` and the real output of `tests/panel_lab.py`: every row, button, table and switch is there; unknown kinds, keys and wrong types are passed over.
2. Parity: the overview, linked, events, problems and choice pages of the same made-up set on the Deck and on the PC hold the same rows but for the words of the table above. This check fails when somebody adds a thing on one side only.
3. No row of a problem holds a path or "WinError"; the log does.
4. Two presses: one action. An old token: "changed", nothing replaced. Closing the window during an action: it ends all the same.
5. A NAS that hangs: the window answers, the look ends after 20 s.
6. The icon: left = panel, right = menu, no `tkinter` = menu; numbers 1 to 5 and 100 and up as before.
7. Item 4 above: a game without a program name is asked about, and "no" changes nothing.
8. A real window drawn on Windows (skipped where there is no screen), its picture beside `docs/panel/*.png`. On GitHub's Linux only 1 to 5 and 7.
Then the whole suite once, random days with `press` (it uses the same actions), and one walk with the keyboard only.

## Order and size
One worker, one version: 1 (contents) → 2 (window) → 3 (icon) → 4 → tests → pictures to the user before the installation → package. New code: one file of about 400 lines and small changes in two others. What the user's test of 16.0 finds
is repaired first, in the same version. The user wants the next main chat on Opus 5.6, medium, with ultracode, and sparing with tokens: here that means no parallel builders (one file, one window) and at most one reader at the end who
attacks point 4, "Two presses" and "Closing". The tests are scripts of the PC and cost nearly nothing.

## The user's test (goes to TESTING with the version)
1. Left click on the icon: the panel is there within about two seconds, by the clock, and is sharp. Right click: the old menu.
2. The same lines as on the Deck at the same moment, but for the Deck's own switches.
3. Two different saves: compare and choose in the window. Both devices have that save.
4. Back up now and Sync all, also with a game open: then it only sends.
5. Close the window during Sync all: What happened shows that it was finished.
6. Everything once with the keyboard only.
