# Gaming mode against the normal menu, item by item (15.4.0)

The gaming-mode menu opens on the Deck in gaming mode, from Steam's Big Picture on Windows, and with `python savemanager.py bigmenu`.
**Direct** = a line of its own in gaming mode. **Full menu** = reached through FULL MENU (or MORE TOOLS / SET UP), where the normal
menu runs with the controller: its choices are lines, and only what needs text opens the on-screen keyboard.

## How the normal menus work with a controller

- Every typed question of the program goes through `ask()`. In gaming mode `big_ask` shows it as a screen: numbers and letters are
  lines, `[y/N]` is YES / NO, "Press Enter" is a page to read, "numbers ..." are lines to mark, text opens `big_type`.
- `read_question` makes the lines out of what was printed. What it does not understand can always be typed (TYPE IT ...).
- B never starts anything: it answers 0 / Q / cancel; where Enter would do something and there is no cancel, B leaves the action.
- A real keyboard works at the same time, also in the on-screen keyboard.

## Main menu

| Normal menu | Before 15.4.0 | 15.4.0 |
|---|---|---|
| Y Sync all | direct | direct |
| B Backup all now | direct | direct |
| E Restore a game | direct (in a game's own screen) | direct |
| X Choose (both changed) | direct (NEEDS YOU) | direct |
| S Search | **missing** | direct (GAMES > SEARCH BY NAME) |
| A All games, C Categories, H Hidden | direct | direct |
| P Pinned, F Favourites | direct (inside GAMES) | direct, also on the first screen |
| R Recent backups | a list to read only | direct (LATEST SAVE CHANGES: each line opens its game) |
| N Add a game | **missing** | direct (SET UP) |
| M My IDs | **missing** | direct (SET UP) |
| G Settings | switches and some numbers; names and folders **missing** | direct, every number and text too; only the settings that do something on this device (15.9.1: the list was longer than the screen), all of them in FULL MENU |
| O Steam setup | **missing** | full menu, but Steam must be closed for it: it says so and changes nothing. Do this one in desktop mode |
| L Steam launch line | **missing** | direct (SET UP) |
| I Desktop icon (Deck) | **missing** | direct (MORE TOOLS) |
| D Dashboard, K Health check, U Upgrade | direct (Upgrade: newest only) | direct; an older version: full menu |
| T More tools | about half of it | direct: MORE TOOLS, the whole list |
| ? Help, Z Again | **missing** | full menu |
| The lines about the other device's problems (15.9.33) | - | a sentence on the first screen, and THE OTHER DEVICE |

## One game

| Normal game menu | Before 15.4.0 | 15.4.0 |
|---|---|---|
| 1 Start monitoring | **missing** | direct (WATCH IT NOW; three quick B presses stop it before the game starts) |
| 2 Backup, 3 Restore, 4 Details, 9 Undo, 12 Export, 13 Status, 14 Other device's save | direct | direct |
| 15 Edit this game (15.9.6) | direct (EDIT) | direct (EDIT) |
| 5 Pin, 6 Favourite, 7 Hide | direct | direct |
| 8 Set category | **missing** | direct (choose one, or type a new one) |
| 10 Pin a version | direct, without a label | direct; with a label: full menu |
| 11 List versions, compare two | **missing** | direct |
| Link to a ROM in RomM | **missing** | direct |

## More tools

| Tool | Before 15.4.0 | 15.4.0 |
|---|---|---|
| Backup, restore, list, recent, status, share, sync local, preview, space, bundle, check the NAS copies, RomM preview / sync | direct | direct |
| RomM: link new games and sync | **missing** | direct (ROMM) |
| RomM: pair, links whose save is gone | **missing** | direct (ROMM) |
| Keep emulators and recomps in step | only a waiting choice | direct (CHECKS) |
| Mend the NAS copies, categories from Steam, Switch one save, launch option, editor schema, group the folders, pictures, Quiver, PC watcher | **missing** | direct (MORE TOOLS) |
| Put right what can be put right here (15.9.17) | - | direct (MORE TOOLS) |
| Game names by ID | new | direct (SET UP) |

## Still better on the desktop

- Steam setup and the Steam pictures: Steam has to close, and it is what shows the gaming-mode menu.
- Dragging a file or folder in (Upgrade from a path): a path can be typed, but that is slow with a controller.
- The PC watcher's start with Windows: `pcwatch --install` in a terminal.
