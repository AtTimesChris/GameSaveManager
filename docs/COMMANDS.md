# Commands — Game Save Manager 16.11

Made by `python -B -I tools/commands_doc.py` from each command's own `-h` (do not edit by hand).
Run any of them as `python savemanager.py <command> ...` (`python3` on the Deck); with no command the menu opens.

| Command | What it does |
|---|---|
| `list` | list games and their paths on this device |
| `backup` | back up all games, or one game |
| `restore` | restore a game from any device's backup |
| `sync` | copy local fallback backups to the NAS |
| `service` | game menu, or monitor one game (timed backups + backup on close) |
| `switch` | list Switch titles found on this device and name unknown ones |
| `categories` | give every game genres (Categories.json), fix 'Catagory' spellings |
| `switchunify` | one save per Switch game for all emulators (converts old whole-folder entries) |
| `pcwatch` | notice games that were opened outside this program, back them up when they close (PC and Deck) |
| `sendwaiting` | send backups that never reached the NAS; on the Deck also by itself, with a timer |
| `panel` | what the Deck's quick menu shows (Decky Loader), and the file that puts it there |
| `quiver` | Quiver Launcher's recomps and ports against Games.json: missing, no program, moved save folder |
| `moved` | save folders that are gone because a game or launcher was moved: where are they now? (changes nothing) |
| `newgames` | games with a save on this device that are not in your list yet: shows them, and adds the ones you choose |
| `edit` | change one game's entry: save folder, files, conflicts, versions, program names (asks before each change) |
| `instep` | keep emulators and recomps in step (Settings.StepGroups): do it now, choose what waits |
| `tools` | restore, sync, launch options and other tools |
| `launch` | check for a newer save, run the game, back up afterwards |
| `launchwatch` | used by launch itself on the Deck: backs up when Steam closed it with the game |
| `recent` | recently backed-up games |
| `events` | what happened: backups, fetches, choices, problems, newest first (changes nothing) |
| `share` | bring Games.json, MyIDs and title lists in step with the NAS now |
| `status` | one screen: NAS, waiting uploads, games played elsewhere (changes nothing) |
| `versions` | list every kept version of one game (NAS and local), newest first |
| `export` | the game's save files on this device in one zip (Backups/Exports) |
| `testrules` | which files of a game count, and which would with other Include / Exclude |
| `space` | which games take the most room in the backups |
| `romm` | RomM link: pair, status, link <game>, unlink <game>, list, sync (see romm.py) |
| `pullnow` | get the other device's save for one game now (yours is kept in Versions) |
| `layout` | group the backup folders (Emu/Switch/...); shows what would move unless --apply |
| `repair` | list NAS copies that do not hold what their record says (--fix mends the safe ones) |
| `gameid` | names for games called by their ID (Switch, PS2, PS1, GameCube): list them, look one up, give one a name |
| `furthest` | which copy of a save is furthest: all games (changes nothing), or one game and choose |
| `bigmenu` | the gaming-mode menu (controller / arrow keys); opens by itself in the Deck's gaming mode |
| `playtime` | time played per game, on all devices together (counted by the launch option and the watcher) |
| `search` | find a game by part of its name, a title ID or code (read only) |
| `devices` | every device, its version and its last backup (read only) |
| `pinned` | every pinned version of every game (read only) |
| `idle` | games with no backup for a long time (read only) |
| `drill` | restore drill: copy a NAS backup to a temporary folder and check it (changes nothing) |
| `whereis` | one game's save here, on the NAS and locally, who wrote each and when (read only) |
| `artwork` | the program's icon and Steam library pictures (Steam shortcut, desktop / Start menu) |
| `folders` | backup folders no game uses and empty Current folders (read only) |
| `log` | the last problem lines of this device's program log (--all for every line) |
| `schema` | write Games.schema.json (key suggestions in VS Code / Visual Studio) |
| `bundle` | write a support zip (version, logs, Games.json with names blanked) to Backups/Support |
| `desktopicon` | Steam Deck: make a double-click icon |
| `launchgroup` | launch a command with save sync for a whole group of games (e.g. Switch) |
| `addgame` | add a game to Games.json (catalogue, by playing, or by typing the folder) |
| `upgrade` | install a new version without touching your settings or Games.json |
| `syncall` | send waiting saves to the NAS, then fetch the newest save for every game |
| `newdevice` | a PC or Deck that was installed again or has a new disk: settings and saves back from the NAS, step by step |
| `settings` | change settings from a menu |
| `library` | name the games found in per-game emulator folders |
| `version` | show the version |
| `steamsetup` | put the launch options into your non-Steam shortcuts (closes and reopens Steam) |
| `health` | check Games.json, Tailscale, the NAS, space and permissions |
| `dashboard` | stale backups, pending uploads, storage |
| `verify` | check that backed-up files still match their fingerprint |
| `doctor` | the same as health: every check, and what to do about each problem (15.2.0) |
| `choose` | two different saves of one game: compare them and choose (without a name: which games wait for it) |
| `solve` | put one open problem of this device right (--list: which ones there are) |
| `ids` | find your own IDs (Steam, Rockstar, Ubisoft...) and save them in MyIDs.json |
| `launchoption` | print the Steam launch option line for a game |

## list

```text
usage: savemanager.py list [-h]

options:
  -h, --help  show this help message and exit
```

## backup

```text
usage: savemanager.py backup [-h] [--skip SKIP] [--platform PLATFORM]
                             [--dry-run] [--force-nas] [--only-the-save]
                             [game]

positional arguments:
  game                 game name (partial / fuzzy is fine)

options:
  -h, --help           show this help message and exit
  --skip SKIP          exact game name to skip (repeatable)
  --platform PLATFORM  only games whose Platform matches, e.g. Recomp
  --dry-run            show what would change, write nothing
  --force-nas          back up to the NAS even if it looks slow
  --only-the-save      used by the Deck's watcher: no emulator's copy and no
                       linked program is brought in step
```

## restore

```text
usage: savemanager.py restore [-h] [--version NAME] [--yes] [--also-others]
                              [--json]
                              [game]

positional arguments:
  game            game name (partial / fuzzy is fine; with --version the exact
                  name)

options:
  -h, --help      show this help message and exit
  --version NAME  put back this version (its folder name, as versions "<game>"
                  --json gives it) or nas; the save here is kept first
  --yes           with --version: without a question; not while the game is
                  open
  --also-others   with --yes: the next backup sends it to your other devices
                  too (without it, it waits in NEEDS YOU)
  --json          with --version: the last line is the result as one line of
                  JSON
```

## sync

```text
usage: savemanager.py sync [-h] [--quick]

options:
  -h, --help  show this help message and exit
  --quick     pass over the games that were in step at the last look, as Sync
              all does
```

## service

```text
usage: savemanager.py service [-h] [game]

positional arguments:
  game

options:
  -h, --help  show this help message and exit
```

## switch

```text
usage: savemanager.py switch [-h]

options:
  -h, --help  show this help message and exit
```

## categories

```text
usage: savemanager.py categories [-h] [--online] [--offline] [--overwrite]
                                 [--yes]

options:
  -h, --help   show this help message and exit
  --online     also ask Steam for genres of games no rule knows
  --offline    never use the internet
  --overwrite  also replace genres that are already there
  --yes        no questions
```

## switchunify

```text
usage: savemanager.py switchunify [-h] [--yes]

options:
  -h, --help  show this help message and exit
  --yes       no questions
```

## pcwatch

```text
usage: savemanager.py pcwatch [-h] [--install] [--remove] [--status] [--names]
                              [--auto]

options:
  -h, --help  show this help message and exit
  --install   start it with Windows / with the Deck, and now
  --remove    do not start it by itself any more, and stop it
  --status    is it running? On the Deck also: which games it cannot see
  --names     games without a program name (Process): proposes one, asks about
              each, then writes them
  --auto      how Windows (while the setting PcWatch is on) and the Deck's
              service start it: no window
```

## sendwaiting

```text
usage: savemanager.py sendwaiting [-h] [--install] [--remove] [--status]
                                  [--auto]

options:
  -h, --help  show this help message and exit
  --install   Deck: a timer looks every 15 minutes, and after waking up
  --remove    Deck: take the timer away
  --status    what waits, and is the timer on? Sends nothing
  --auto      how the timer starts it: ends at once when nothing waits
```

## panel

```text
usage: savemanager.py panel [-h] [--zip [FOLDER]] [--window] [--json]
                            [--page KEY] [--do ...] [--set KEY]
                            [--value VALUE]

options:
  -h, --help      show this help message and exit
  --zip [FOLDER]  make "Game Save Manager.zip" there (default: Downloads)
  --window        the panel in a window by the clock (Windows): the same as a
                  click on the watcher's icon
  --json          what the panel shows, as one line of JSON (changes nothing)
  --page KEY      this page instead of the overview: linked, events, or the
                  key of a problem (solve --list)
  --do ...        a button of the panel: backup, sync, instep, solve KEY,
                  choose KEY SIDE TOKEN
  --set KEY       a setting of the panel, with --value
  --value VALUE   with --set: on, off or one of the values
```

## quiver

```text
usage: savemanager.py quiver [-h] [--fix] [--folder FOLDER]

options:
  -h, --help       show this help message and exit
  --fix            ask about each change (add a game, set its program, use the
                   new save folder)
  --folder FOLDER  the Quiver Launcher folder (else the setting QuiverFolder,
                   else found by itself)
```

## moved

```text
usage: savemanager.py moved [-h] [--fix]

options:
  -h, --help  show this help message and exit
  --fix       ask about each one, then change Games.json (a copy is kept)
```

## newgames

```text
usage: savemanager.py newgames [-h] [--list] [--cloud] [--split] [--look]

options:
  -h, --help  show this help message and exit
  --list      only show them, ask nothing
  --cloud     also the games whose save Steam Cloud keeps already
  --split     a backup for each game of 3DS and RetroArch, in place of one for
              the whole emulator (shows it and asks)
  --look      used by the watcher: only remember what is found, for the menus
```

## edit

```text
usage: savemanager.py edit [-h] [game]

positional arguments:
  game        game name (partial / fuzzy is fine)

options:
  -h, --help  show this help message and exit
```

## instep

```text
usage: savemanager.py instep [-h] [--preview] [--yes] [--link]

options:
  -h, --help  show this help message and exit
  --preview   only show what would be copied
  --yes       no questions (what needs a choice stays waiting)
  --link      games that are here in an emulator and as a recomp and are not
              linked: shows them and asks
```

## tools

```text
usage: savemanager.py tools [-h]

options:
  -h, --help  show this help message and exit
```

## launch

```text
usage: savemanager.py launch [-h] [--force-nas] game ...

positional arguments:
  game         game name as in Games.json
  command      -- then the game's command

options:
  -h, --help   show this help message and exit
  --force-nas  wait for the NAS backup however long it takes
```

## launchwatch

```text
usage: savemanager.py launchwatch [-h] [--handed] pid

positional arguments:
  pid

options:
  -h, --help  show this help message and exit
  --handed    used by the PC watcher: what a launch that has ended left to it
              (setting LaunchHandsOver)
```

## recent

```text
usage: savemanager.py recent [-h] [--count COUNT]

options:
  -h, --help     show this help message and exit
  --count COUNT
```

## events

```text
usage: savemanager.py events [-h] [--count COUNT] [--json]

options:
  -h, --help     show this help message and exit
  --count COUNT
  --json         as one line of JSON, for the Deck's quick menu
```

## share

```text
usage: savemanager.py share [-h]

options:
  -h, --help  show this help message and exit
```

## status

```text
usage: savemanager.py status [-h] [--problems] [--json]

options:
  -h, --help  show this help message and exit
  --problems  also print a count and exit with code 1 when anything needs you
  --json      the same facts as one JSON object, for scripts (15.2.0)
```

## versions

```text
usage: savemanager.py versions [-h] [--compare OLD NEW]
                               [--extract VERSION FOLDER] [--json]
                               game

positional arguments:
  game

options:
  -h, --help            show this help message and exit
  --compare OLD NEW     what changed between two versions (numbers from the
                        list)
  --extract VERSION FOLDER
                        copy one version into a new or empty folder
  --json                the versions, the save here and the one on the NAS as
                        one line of JSON (the exact name of the game)
```

## export

```text
usage: savemanager.py export [-h] [--to TO] game

positional arguments:
  game

options:
  -h, --help  show this help message and exit
  --to TO     zip file to write (default Backups/Exports/<game>-<date>.zip)
```

## testrules

```text
usage: savemanager.py testrules [-h] [--include [INCLUDE ...]]
                                [--exclude [EXCLUDE ...]]
                                game

positional arguments:
  game

options:
  -h, --help            show this help message and exit
  --include [INCLUDE ...]
                        patterns to try instead of the game's Include
  --exclude [EXCLUDE ...]
                        patterns to try instead of the game's Exclude
```

## space

```text
usage: savemanager.py space [-h] [--local] [--top TOP] [--versions]

options:
  -h, --help  show this help message and exit
  --local     the local backup folder instead of the NAS
  --top TOP
  --versions  also list the biggest single versions
```

## romm

```text
usage: savemanager.py romm [-h] [--yes] [--all] [--gone] [action] [game]

positional arguments:
  action      pair | status | link | unlink | list | sync | update (link new
              games, then sync)
  game        game name for link / unlink, or a filter for list / sync

options:
  -h, --help  show this help message and exit
  --yes       sync without asking; a save changed on both sides is only listed
  --all       with link: suggest a ROM for every game that can be linked,
              confirm in one go
  --gone      with unlink: unlink every GONE HERE save at once (asks first)
```

## pullnow

```text
usage: savemanager.py pullnow [-h] game

positional arguments:
  game

options:
  -h, --help  show this help message and exit
```

## layout

```text
usage: savemanager.py layout [-h] [--apply] [--undo] [--no-other-device]

options:
  -h, --help         show this help message and exit
  --apply            move the folders (every device must run 14.8.0 or newer)
  --undo             move them back into the root
  --no-other-device  with --apply: no other device uses this backup folder
```

## repair

```text
usage: savemanager.py repair [-h] [--fix] [--deep]

options:
  -h, --help  show this help message and exit
  --fix       copy the missing files in again where the record matches this
              device's save
  --deep      read and check every NAS copy, not only empty ones and old
              markers (slow)
```

## gameid

```text
usage: savemanager.py gameid [-h] [id] [name]

positional arguments:
  id          e.g. 0100646009FBE000, SLUS-21191, GZLE
  name        the name to give it

options:
  -h, --help  show this help message and exit
```

## furthest

```text
usage: savemanager.py furthest [-h] [--look] [game]

positional arguments:
  game

options:
  -h, --help  show this help message and exit
  --look      only show, do not ask
```

## bigmenu

```text
usage: savemanager.py bigmenu [-h]

options:
  -h, --help  show this help message and exit
```

## playtime

```text
usage: savemanager.py playtime [-h] [--days DAYS] [game]

positional arguments:
  game

options:
  -h, --help   show this help message and exit
  --days DAYS  only the last N days (7 = a week, 30 = a month)
```

## search

```text
usage: savemanager.py search [-h] text

positional arguments:
  text

options:
  -h, --help  show this help message and exit
```

## devices

```text
usage: savemanager.py devices [-h]

options:
  -h, --help  show this help message and exit
```

## pinned

```text
usage: savemanager.py pinned [-h]

options:
  -h, --help  show this help message and exit
```

## idle

```text
usage: savemanager.py idle [-h] [--days DAYS]

options:
  -h, --help   show this help message and exit
  --days DAYS
```

## drill

```text
usage: savemanager.py drill [-h] [--count COUNT] [game]

positional arguments:
  game

options:
  -h, --help     show this help message and exit
  --count COUNT  how many random games
```

## whereis

```text
usage: savemanager.py whereis [-h] game

positional arguments:
  game

options:
  -h, --help  show this help message and exit
```

## artwork

```text
usage: savemanager.py artwork [-h] [--what {all,steam,desktop,remove-others}]
                              [--all-users] [--yes]

options:
  -h, --help            show this help message and exit
  --what {all,steam,desktop,remove-others}
                        remove-others: take the shortcut out of every Steam
                        profile but yours
  --all-users           every Steam profile on this computer, not only yours
  --yes                 do not ask
```

## folders

```text
usage: savemanager.py folders [-h]

options:
  -h, --help  show this help message and exit
```

## log

```text
usage: savemanager.py log [-h] [--all] [--count COUNT]

options:
  -h, --help     show this help message and exit
  --all          every line, not only problems
  --count COUNT
```

## schema

```text
usage: savemanager.py schema [-h]

options:
  -h, --help  show this help message and exit
```

## bundle

```text
usage: savemanager.py bundle [-h]

options:
  -h, --help  show this help message and exit
```

## desktopicon

```text
usage: savemanager.py desktopicon [-h]

options:
  -h, --help  show this help message and exit
```

## launchgroup

```text
usage: savemanager.py launchgroup [-h] group ...

positional arguments:
  group       category or platform name, e.g. Switch
  command     -- then the command

options:
  -h, --help  show this help message and exit
```

## addgame

```text
usage: savemanager.py addgame [-h]

options:
  -h, --help  show this help message and exit
```

## upgrade

```text
usage: savemanager.py upgrade [-h] [--rollback] [--check] [--auto] [source]

positional arguments:
  source      new .zip or folder

options:
  -h, --help  show this help message and exit
  --rollback  restore the files from before the last upgrade
  --check     show what would change, install nothing
  --auto      used by the Deck's watcher (setting DeckSelfUpdate): no
              question, only while nothing is open, and back again when the
              new version does not start
```

## syncall

```text
usage: savemanager.py syncall [-h] [--only ONLY] [--skip SKIP] [--yes]
                              [--preview]

options:
  -h, --help   show this help message and exit
  --only ONLY  only games containing these names, e.g. "elden, dark souls"
  --skip SKIP  leave these games out
  --yes        do not ask about conflicts (they are listed instead)
  --preview    only list what would be uploaded, fetched or asked; change
               nothing
```

## newdevice

```text
usage: savemanager.py newdevice [-h] [--nas PATH] [--check]

options:
  -h, --help  show this help message and exit
  --nas PATH  the folder with the backups on the NAS, when it is not found by
              itself
  --check     only the list of what is done and what is left, nothing is
              changed
```

## settings

```text
usage: savemanager.py settings [-h]

options:
  -h, --help  show this help message and exit
```

## library

```text
usage: savemanager.py library [-h]

options:
  -h, --help  show this help message and exit
```

## version

```text
usage: savemanager.py version [-h]

options:
  -h, --help  show this help message and exit
```

## steamsetup

```text
usage: savemanager.py steamsetup [-h] [--yes] [--only ONLY] [--skip SKIP]
                                 [--all-users] [--group GROUP] [--undo]
                                 [--reset] [--relink]

options:
  -h, --help     show this help message and exit
  --yes          do not ask for confirmation
  --only ONLY    only these shortcuts/games, e.g. "duskfade, blue dragon"
  --skip SKIP    leave these out
  --all-users    every Steam profile on this computer, not only the one logged
                 in last
  --group GROUP  only one group: a Platform ("Cracked", "Recomp",
                 "Emulators"), an emulator ("Ryujinx", "DuckStation") or a
                 category
  --undo         put back the shortcuts file from before the last setup
  --reset        remove the manager's launch lines from every shortcut (keeps
                 everything else)
  --relink       point every manager launch line at THIS copy of the program
                 (after moving it)
```

## health

```text
usage: savemanager.py health [-h] [--fix]

options:
  -h, --help  show this help message and exit
  --fix       after the checks: put right what the program can, one question
              for each kind
```

## dashboard

```text
usage: savemanager.py dashboard [-h]

options:
  -h, --help  show this help message and exit
```

## verify

```text
usage: savemanager.py verify [-h] [--some]

options:
  -h, --help  show this help message and exit
  --some      only a few, the ones not looked at for the longest time (the PC
              watcher does this once a day)
```

## doctor

```text
usage: savemanager.py doctor [-h] [--fix]

options:
  -h, --help  show this help message and exit
  --fix       after the checks: put right what the program can, one question
              for each kind
```

## choose

```text
usage: savemanager.py choose [-h] [--token TOKEN] [--json] [game] [side]

positional arguments:
  game           the game's exact name
  side           with --token: "mine", "theirs", "before", or the name of a
                 linked program

options:
  -h, --help     show this help message and exit
  --token TOKEN  from choose <game> --json: it stands for the saves that were
                 shown; when they are others by now, nothing is done
  --json         the last line printed is one line of JSON (for the Deck's
                 panel); nothing is asked
```

## solve

```text
usage: savemanager.py solve [-h] [--list] [--json] [key]

positional arguments:
  key         the problem as --list names it, for example "send Dead Cells"

options:
  -h, --help  show this help message and exit
  --list      every open problem of this device, only looks
  --json      the last line printed is one line of JSON (for the Deck's
              panel); nothing is asked
```

## ids

```text
usage: savemanager.py ids [-h]

options:
  -h, --help  show this help message and exit
```

## launchoption

```text
usage: savemanager.py launchoption [-h] [game]

positional arguments:
  game

options:
  -h, --help  show this help message and exit
```
