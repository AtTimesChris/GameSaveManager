#!/usr/bin/env python3
"""
Game Save Manager v14 (Python)
=========================================
Runs on Windows 11 and Steam Deck (desktop mode or gaming mode).

New in this version
  - ONE shared Current per game (the newest save from any device) + Versions that record
    which device wrote them. meta.json says who wrote Current last. A per-device
    "last synced" memory (State/<device>.json) tells a safe pull from a real conflict.
  - Per game folder: Original-save shortcut + Backup / Restore launchers (per device).
  - launch command: pull a newer save before the game, back up after it (Steam launch option).
  - Restore command (interactive): pick any device's Current/Version, see size + dates,
    get a safety "Pre-restore" snapshot before anything is replaced.
  - Local fallback folder (e.g. the Deck's microSD) when the NAS isn't reachable,
    plus a "sync" command to copy it to the NAS later.
  - Path variables ({Docs} etc.) and %ENV% / ~ expansion in Games.json paths.
  - Run it with no arguments for a simple menu (works when double-clicked).
  - Include / Exclude wildcard filters per game (file names, extensions, folders).

Examples
  python savemanager.py                      (menu)
  python savemanager.py list
  python savemanager.py backup --dry-run
  python savemanager.py backup "elden ring"
  python savemanager.py backup --skip "Dragon Age 1 Mods"
  python savemanager.py restore "crysis 3"
  python savemanager.py sync

PowerShell cheat sheet used in the comments below:
  Join-Path a b          ->  Path(a) / b
  Test-Path $p           ->  p.exists()
  Get-ChildItem -Recurse ->  p.rglob("*")
  $x = @()               ->  x = []
  $h = @{}               ->  h = {}
  foreach ($a in $list)  ->  for a in list:
  "$name text"           ->  f"{name} text"
"""

import argparse    # reads the command line (like param() in PowerShell)
import contextlib  # 16.0: work that must be undone at its end, whatever happens
import difflib     # built-in fuzzy matching (replaces your Levenshtein code)
import fnmatch     # wildcard matching like *sav*
import glob        # finds files by a pattern
import hashlib     # file hashes (like Get-FileHash)
import io          # 15.3.1: a gaming-mode screen is drawn in memory first
import json        # reads Games.json
import logging     # writes the log files
import os          # environment variables like %USERPROFILE%
import re          # regular expressions (-match in PowerShell)
import shutil      # copying and deleting folders (the robocopy part)
import socket      # gives us this computer's name
import stat        # tells a folder from a file
import subprocess  # starts the game and the pop-up dialogs
import sys         # tells us which operating system we are on
import threading   # lets us give up on a NAS that does not answer
import time        # pauses (like Start-Sleep)
import textwrap    # breaks a long line at the width of the window
from datetime import datetime, timedelta
from pathlib import Path   # Path objects: folders and files that work on both OSes

__version__ = "16.12"
DEFAULT_VERSION_COUNT = 100

SCRIPT_DIR = Path(__file__).resolve().parent

# 16.9 (TODO 308): every file that the program writes in State, by its name there, and what it is for. "<device>-" in front = one for each device (State can be a copied folder).
# A path is made with state_path, a search with state_files, nowhere else; tests/test_rules.py reads this list.
STATE_FILES = {
    "<device>.json": "the save that was last in step with the NAS, for each game (the base)",
    "<device>-conflicts.json": "saves that wait for your choice (NEEDS YOU)", "<device>-smaller.json": "how much smaller a save may be: what you accepted",
    "<device>-halfway-<game>.json": "a fetch or restore between its first and its last file (a power cut)", "<device>-madeagain.json": "save folders that a fetch made anew",
    "<device>-undo.json": "the last restore, for Undo", "<device>-files-noted.json": "for which save the list of its files is on the NAS", "<device>-versions-sent.json": "games whose versions are all on the NAS", "<device>-checked.json": "the daily check of the backups",
    "<device>-proof.json": "the monthly proof that a backup can be restored", "<device>-recent.json": "the last save changes", "<device>-events.jsonl": "what happened here, for the other device",
    "<device>-launch-<game>.lock": "a game that launch runs now", "<device>-launch-<game>.note": "what launch leaves to the watcher", "<device>-launch-<game>.taken": "the watcher has taken it",
    "launch-watch-<number>.json": "the helper that waits for the end of a game",
    "<device>-instep.json": "Keep in step: the saves that were last the same", "<device>-linked-<group>.todo": "a linked game whose entries still have to go to the NAS", "<device>-linked.json": "links found here",
    "<device>-newgames.json": "new games: what was looked at, and no to", "<device>-trouble.json": "what went wrong here and is not solved", "<device>-problems-sent.json": "what the other devices were told of it",
    "<device>-others.json": "what the other devices told", "<device>-sendwaiting.json": "the timer that sends waiting backups",
    "<device>-pcwatch.json": "the watcher: that it runs, and what it did last", "<device>-pcwatch.stop": "asks the watcher to stop", "<device>-pcwatch.<anything>": "the watcher's other notes",
    "<device>-pcwatch-problems.json": "problems that stay until they are solved", "<device>-pcwatch-names.json": "program names that were proposed", "<device>-watch-since.json": "since when the watcher looks at saves of unknown programs",
    "<device>-playing.now": "the game that is played now, for the play time", "<device>-playtime.json": "play time", "<device>-playtime.sent": "what was sent of it", "<device>-playtime.others": "play time of the other devices",
    "<device>-menu.json": "favourites and the last game", "<device>-progress.cache": "how far a save is, as it was read", "<device>-ryujinx-folders.json": "which folder Ryujinx used for which game",
    "<device>-logs-sent.json": "logs that are on the NAS", "<device>-settings-sent.json": "settings that are on the NAS", "shared-base": "a folder: the shared settings as they were last in step",
    "panel-work.json": "how far an action of a panel is", "panel-notice.json": "a message of the watcher for the panel", "panel-last-run.txt": "what the last action of the PC's panel said", "panel-seen.json": "the last pages of the PC's panel, shown while it looks anew",
    "gaming-screen.json": "the page of gaming mode that was open", "gaming-left.txt": "that gaming mode was left", "romm-auto.json": "the last automatic RomM sync", "romm-maybe.json": "RomM games that are not certain",
    "shortcuts.json": "shortcuts that were made", "switch-names.json": "names of Switch games", "half-copy-<title>.json": "a copy between two emulators that stopped halfway", "crash-seen.txt": "the last crash that was told",
    "last-seen-version.txt": "the version whose news was shown", "upgrade-<what>.json": "an update that is tried or passed over", "upgrade-halfway.txt": "an Upgrade between its first and its last file", "<turn>.turn": "whose turn it is: one program at a time"}


def state_path(leaf, device=None):
    """16.9: a file in State by the last part of its name (see STATE_FILES); device: this device's own one."""
    return SCRIPT_DIR / "State" / (leaf if device is None else f"{safe_name(device)}-{leaf}")


def state_files(pattern, device=None):
    """16.9: the files in State that fit a pattern (a * for the part that differs); device: only its own ones."""
    return (SCRIPT_DIR / "State").glob(pattern if device is None else f"{glob_name(safe_name(device))}-{pattern}")


class Said(str):
    """
    16.9: a sentence for the user that also says, in one word (did), what happened: whoever acts on the answer of a fetch, choice or restore reads that word, never the sentence.
      fetched, restored (the save here was replaced), kept (this device's save was chosen), same (nothing to choose: one save), newer_here, both, waits (not without your choice),
      changed (no choice any more: nothing was done), busy, linked, offline, nothing, nopath, later, failed
    """
    def __new__(cls, did, text):
        sentence = super().__new__(cls, text)
        sentence.did = did
        return sentence


def did_what(answer):
    """The word of a Said; "" for anything else."""
    return getattr(answer, "did", "")


CONFIG_PATH = SCRIPT_DIR / "Games.json"

# Everything the program keeps "just in case" lives under Backups/
BACKUP_DIR = SCRIPT_DIR / "Backups"
BACKUP_GAMES = BACKUP_DIR / "Games.json"           # copies made when Games.json is edited
BACKUP_STEAM = BACKUP_DIR / "Steam shortcuts"      # copies of shortcuts.vdf
BACKUP_UPGRADES = BACKUP_DIR / "Program versions"  # old program files from before an upgrade
BACKUP_PACKAGES = BACKUP_DIR / "Packages"          # the upgrade .zip files you used
KEEP_GAMES_BACKUPS = 20                            # how many Games.json copies to keep

# exFAT / SD cards only store times to the nearest 2 seconds, so differences
# smaller than this count as "same time".
TIME_TOLERANCE_SECONDS = 2

# What a backup does to each file (shown in logs and in Save Information.txt).
R_NEW = "Copy to backup (new file)"
R_SAME = "Update backup (same time)"
R_NEWER = "Update backup (game save is newer)"
R_OLDER = "Update backup (backup was newer!)"
R_REMOVE = "Remove from backup (deleted in game save)"

log = logging.getLogger("savemanager")

# What the NAS upload is doing right now (so a slow upload can say where it was when we stopped waiting).
UPLOAD = {"stage": "not started"}

# Detail lines that go to the log FILE only (not the screen). Used by restore,
# which prints its own tidy tables.
flog = logging.getLogger("savemanager.filelog")
flog.propagate = False

# The PROGRAM log: one file per device per month (Logs/<device>/Program-YYYY-MM.log). It records every start and
# end, every answer typed, which run log each job wrote, every on-screen line that reports a problem, and the full
# details of any error. The run logs (Backup-..., Sync-...) still hold the per-file detail.
plog = logging.getLogger("savemanager.program")
plog.propagate = False
plog.addHandler(logging.NullHandler())      # until the log file is open: never print log lines on the screen
PROBLEM_WORDS = re.compile(
    r"\b(error|errors|failed|fails|missing|could not|couldn't|cannot|can't|not reachable|not found|refused|"
    r"conflict|warning|crash|crashed|denied|timed out|too slow|traceback|exception)\b", re.IGNORECASE)


PASSED_OVER = set()


def passed_over(what):
    """16.9: in an `except` that goes on without the thing that failed: one line in the program log for each text in a run. It was hidden, so nobody ever knew."""
    if what not in PASSED_OVER:
        PASSED_OVER.add(what)
        kind, error, _ = sys.exc_info()
        plog.info("PASSED   %s (%s: %s)", what, getattr(kind, "__name__", "?"), str(error)[:200])


# ----------------------------------------------------------------------
# Platform, config and paths
# ----------------------------------------------------------------------
def detect_platform():
    """Returns 'Windows', 'SteamDeck' or 'Linux'."""
    if sys.platform.startswith("win"):
        return "Windows"

    if Path("/home/deck").exists():
        return "SteamDeck"

    return "Linux"


_PASTED_PATH_START = re.compile(r'^(?:[A-Za-z]:[\\/]|%[^%"]+%|\\\\)')
_PASTED_TOKEN = re.compile(r'"((?:[^"\\]|\\.)*)"(\s*:)?')
_PASTED_VALUE_LINE = re.compile(r'^(\s*(?:"[^"]*"\s*:\s*)?")(.*)("\s*,?\s*)$')


_BACKSLASHES = re.compile(r"\\\\|\\u[0-9A-Fa-f]{4}|\\")      # in a JSON file: a doubled one, a letter written as a code (15.9.1), a single one


def _fix_pasted_path(value, valid=False):
    """
    A path as pasted from Explorer (single backslashes) -> what JSON needs (double). Correct values come back unchanged.
    15.9.1: other tools write an accent as a code ("Pok\\u00e9mon"), and that is right as it is. Only when nothing in a path was doubled and it has
    more single ones, it was pasted and is a folder called u00e9...: then the file cannot be read as it is. valid = it can: codes stay.
    """
    if "\\" not in value or not _PASTED_PATH_START.match(value):
        return value

    found = _BACKSLASHES.findall(value[2:] if value.startswith("\\\\") else value)
    code = any(len(part) == 6 for part in found)

    if "\\" not in found or (code and valid):
        return value

    if value.startswith("\\\\") and not value.startswith("\\\\\\\\"):
        return value.replace("\\", "\\\\")       # a pasted network path (\\nas\share): every one is single

    keep = code and "\\\\" in found
    return _BACKSLASHES.sub(lambda m: m[0] if m[0] == "\\\\" or (keep and len(m[0]) == 6) else "\\" + m[0], value)


def _is_json(text):
    """Can this text of Games.json be read as it is? (whole lines starting with # are notes)"""
    try:
        json.loads("\n".join(line for line in text.lstrip("\ufeff").splitlines() if not line.lstrip().startswith("#")))
        return True
    except ValueError:
        return False


def repair_pasted_paths(path=None):
    """
    14.7.2: a Windows path pasted into Games.json with single backslashes (which JSON does not accept, or reads
    as a tab / new line in a folder called temp or new) is rewritten with double ones. Only lines that hold one
    text value starting like a path (drive letter, %VARIABLE% or a network name) are touched; the rest of the
    file stays byte for byte the same, and a dated copy is kept first. Nothing is saved unless the result is valid JSON. Returns the number of lines fixed.
    """
    path = Path(path or CONFIG_PATH)

    try:
        text = path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return 0

    if "\\" not in text:
        return 0

    lines = text.splitlines(keepends=True)
    fixed = []
    valid = bool(re.search(r"\\u[0-9A-Fa-f]{4}", text)) and _is_json(text)                      # 15.9.1: only looked at when it matters

    for number, line in enumerate(lines):
        body = line.rstrip("\r\n")

        if "\\" not in body or body.lstrip().startswith("#"):
            continue

        match = _PASTED_VALUE_LINE.match(body)

        if match and match.group(1).lstrip().startswith('"Name"'):
            continue

        if match and '"' not in match.group(2):
            new_body = match.group(1) + _fix_pasted_path(match.group(2), valid) + match.group(3)
        else:
            # 14.7.3: several values on one line, e.g.  "Locations": ["C:\a", "D:\b"]  (keys are left alone)
            new_body = _PASTED_TOKEN.sub(
                lambda m: m.group(0) if m.group(2) else '"' + _fix_pasted_path(m.group(1), valid) + '"', body)

        if new_body != body:
            lines[number] = new_body + line[len(body):]
            fixed.append(number + 1)

    if not fixed:
        return 0

    new_text = "".join(lines)

    if not _is_json(new_text):
        return 0                       # something else is wrong too: leave the file exactly as it is

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    BACKUP_GAMES.mkdir(parents=True, exist_ok=True)
    backup = BACKUP_GAMES / f"{path.name}.bak-{stamp}-pasted-paths"
    shutil.copy2(path, backup)
    temp = path.with_name(path.name + ".tmp")
    temp.write_bytes(new_text.encode("utf-8"))
    os.replace(temp, path)
    shown = ", ".join(str(n) for n in fixed[:10]) + (" ..." if len(fixed) > 10 else "")
    print(f"{path.name}: pasted Windows path(s) fixed on {len(fixed)} line(s) (single \\ made double): line {shown}. "
          f"Copy from before: {backup}")
    plog.info("CONFIG   %s: %d pasted path(s) fixed on line %s (copy: %s)", path.name, len(fixed), shown, backup)
    return len(fixed)


TURNS = {}                                                  # 15.1.0: name -> [how deep, open file] of the turns this program holds


class save_turn:
    """
    15.1.0: two programs of this folder (the PC watcher, the menu, a launch) never do the same kind of work at once:
        with save_turn("backup", 600) as mine:
    waits until the other one is finished. mine is False when it took longer than that (the other one keeps its turn).
    Windows / Linux hold the lock on State/<name>.turn and let go of it when the program ends, also after a crash, so
    nothing is left over and nothing has to be broken open. When locking is impossible everything works as before.
    """
    def __init__(self, name, wait=0, say=True):
        self.name, self.wait, self.say, self.mine = name, wait, say, False

    @staticmethod
    def hold(file):
        if sys.platform.startswith("win"):
            import msvcrt
            file.seek(0)
            msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)

    def __enter__(self):
        if self.name in TURNS:                              # Sync all calls Sync: the same turn
            self.held = TURNS[self.name]
            self.held[0] += 1
            self.mine = True
            return True

        try:
            state_path("").mkdir(parents=True, exist_ok=True)
            file = open(state_path(f"{self.name}.turn"), "a+b")
        except OSError:
            return True

        end, told = time.monotonic() + self.wait, False

        while True:
            try:
                self.hold(file)
                self.held = TURNS[self.name] = [1, file]
                self.mine = True
                return True
            except OSError:
                if time.monotonic() >= end:
                    file.close()
                    return False

                if self.say and not told:
                    told = True
                    log.info("Another Game Save Manager is busy with this right now (the PC watcher?) - waiting for it ...")

                time.sleep(0.5)

    def __exit__(self, *problem):
        if self.mine:
            self.held[0] -= 1

            if self.held[0] == 0 and TURNS.get(self.name) is self.held:      # 15.9.0: not one that let_go already gave back
                TURNS.pop(self.name)[1].close()             # closing gives the lock back

        return False


def let_go(name):
    """15.9.0: gives a turn back at once, also when a thread that is still busy took it: a game starts now, and none is held then."""
    held = TURNS.pop(name, None)

    if held:
        held[1].close()


# ---- 16.2: how far an action of a panel is. One small file that the window on the PC and the page on the Deck read while it is there; nothing depends on it ----
WORK = {"what": "", "part": 0, "stages": {}, "told": 0.0}      # what: the button; stages: {how the label of a Progress begins: (from, to) in percent}


def work_file():
    return state_path("panel-work.json")


def tell_work(text, part=None):
    """The words under the bar and the percent, which never goes back. Also from a program that an action started (GSM_PANEL_WORK holds the words of the button)."""
    what = WORK["what"] or os.environ.get("GSM_PANEL_WORK", "")

    if not what:
        return

    WORK["part"] = max(WORK["part"], min(100, int(part))) if part is not None else WORK["part"]
    WORK["told"] = time.time()

    try:
        write_json_atomic(work_file(), {"what": what, "text": str(text)[:200], "part": WORK["part"]}, ensure_ascii=False)
    except Exception:
        passed_over("how far this is could not be written for the panel")


def tell_count(label, count, total):
    """Each step of a Progress whose label is a stage of this action; at most twice a second."""
    if WORK["what"] and total and (time.time() - WORK["told"] >= 0.5 or count >= total):
        stage = next((WORK["stages"][start] for start in WORK["stages"] if label.startswith(start)), None)

        if stage:
            tell_work(f"{label}: {min(count, total)} of {total}", stage[0] + (stage[1] - stage[0]) * min(count, total) / total)


def in_turn(work):
    """15.1.0: a backup or sync waits for one that another program is making, at most 10 minutes; then it goes on as before."""
    import functools

    @functools.wraps(work)
    def waits(*args, **more):
        if args and (getattr(args[0], "preview", False) or getattr(args[0], "dry_run", False)):
            return work(*args, **more)                      # changes nothing: no turn, not even its file

        with save_turn("backup", 600) as mine:
            if not mine:
                log.warning("The other one is still busy after 10 minutes - carrying on anyway.")

            return work(*args, **more)

    return waits


ONLY_LOOK = {"on": False}                                   # 16.0: the Deck's panel asks over a running game: nothing is written, not even a note, and nothing slow is looked for


def load_config():
    try:
        ONLY_LOOK["on"] or repair_pasted_paths()          # 14.7.2
    except Exception:
        passed_over("Games.json was not looked at for pasted paths")

    # utf-8-sig quietly removes the invisible "BOM" mark that
    # PowerShell's Set-Content -Encoding UTF8 puts at the start of files.
    with open(CONFIG_PATH, "r", encoding="utf-8-sig") as f:
        text = f.read()

    # JSON has no comments, so whole lines starting with # are ignored (handy for notes).
    text = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
    return json.loads(text)


def get_device_name(settings, platform):
    """Settings.DeviceNames = { "Windows": "PC", "SteamDeck": "Deck" }"""
    names = settings.get("DeviceNames", {})

    return names.get(platform) or settings.get("DeviceName") or socket.gethostname()


MYIDS_FILE = SCRIPT_DIR / "MyIDs.json"
_MYIDS_CACHE = {}


def load_my_ids():
    """MyIDs.json: your own IDs (Steam user ID, Rockstar profile ...). Values still starting YOUR_ are ignored."""
    if "data" not in _MYIDS_CACHE:
        try:
            with open(MYIDS_FILE, "r", encoding="utf-8-sig") as f:
                data = json.load(f)
        except (OSError, ValueError):
            data = {}

        _MYIDS_CACHE["data"] = {k: str(v).strip() for k, v in data.items()
                                if not k.startswith("_") and str(v).strip() and not str(v).startswith("YOUR_")}

    return _MYIDS_CACHE["data"]


def expand_path(text, settings, platform):
    """
    JSON can't hold variables, so Python does it:
      {Docs}        -> replaced from Settings.Variables.<platform>.Docs
      %USERPROFILE% -> Windows environment variable
      ~             -> home folder
    """
    variables = dict(settings.get("Variables", {}).get(platform, {}))
    variables.update(load_my_ids())

    # Repeat a few times so a variable may use another variable.
    for _ in range(3):
        for name, value in variables.items():
            text = text.replace("{" + name + "}", value)

    return os.path.expandvars(os.path.expanduser(text))


def get_roots(settings, platform):
    """Returns (primary backup folder, fallback folder). Either may be None."""
    primary = None
    fallback = None
    roots = settings.get("BackupRoots", {})

    if roots.get(platform):
        primary = Path(expand_path(roots[platform], settings, platform))
    elif platform == "Windows" and settings.get("BackupRoot"):
        primary = Path(expand_path(settings["BackupRoot"], settings, platform))

    if holiday_mode(settings, platform):
        primary = None             # Holiday mode: local backups only, no waiting for a NAS that is far away

    fallbacks = settings.get("FallbackRoots", {})

    if fallbacks.get(platform):
        fallback = Path(expand_path(fallbacks[platform], settings, platform))

    return primary, fallback


STEP_TIMES = []                                             # 15.2.0 (TODO 187): (step, seconds) of this start, for --timing


class timed:
    """with timed("Shared settings"): ... adds how long it took to STEP_TIMES."""
    def __init__(self, label):
        self.label = label

    def __enter__(self):
        self.start = time.perf_counter()

    def __exit__(self, *problem):
        STEP_TIMES.append((self.label, time.perf_counter() - self.start))
        return False


def show_step_times():
    total = sum(s for _, s in STEP_TIMES)
    print("\nHow long the start took (--timing):")

    for label, seconds in STEP_TIMES:
        print(f"  {seconds:7.2f} s  {label}")

    print(f"  {total:7.2f} s  together")
    plog.info("TIMING   %s", ", ".join(f"{label} {seconds:.2f} s" for label, seconds in STEP_TIMES))


SAFE = {"on": False}                                        # 15.2.0 (TODO 172): --safe, this run only


def holiday_mode(settings, platform):
    """Settings.HolidayMode: true (every device) or { "SteamDeck": true } (one device). Default off. Always on with --safe."""
    if SAFE["on"]:
        return True

    value = settings.get("HolidayMode", False)

    if isinstance(value, dict):
        value = value.get(platform, False)

    return value is True or str(value).lower() in ("true", "on", "yes", "1")


REACH_TIMEOUT = {"seconds": 5.0}


ASKED = {}                                                  # 16.0: {path: the thread that still waits for its answer}


def glob_name(name):
    """16.0: a name inside a glob pattern: a device called 'Deck [oled]' was read as a pattern, and its own notes and locks were never found."""
    return glob.escape(str(name))


def reachable(path, timeout=None):
    """
    path.exists() that gives up after a few seconds. A NAS mount whose network went
    away can make a normal exists() hang for minutes; this reports 'not reachable' instead.
    16.0: while such a question still hangs, the same one is not asked again: a watcher left hundreds of threads that wait. The answer is no then, after the same few seconds at most.
    """
    result, hangs = [], ASKED.get(str(path))
    timeout = timeout if timeout is not None else REACH_TIMEOUT["seconds"]

    def check():
        try:
            result.append(Path(path).exists())
        except OSError:
            result.append(False)

    if hangs is not None and hangs.is_alive():
        hangs.join(timeout)

        if hangs.is_alive():
            return False

    thread = threading.Thread(target=check, daemon=True)
    thread.start()
    thread.join(timeout)

    if thread.is_alive():
        ASKED[str(path)] = thread
    else:
        ASKED.pop(str(path), None)

    return bool(result and result[0])


def probe_nas(root, timeout=10.0):
    """
    Tiny speed test: writes and deletes a 128 KB file in the backup folder.
    Returns (delay in seconds for one small operation, KB per second) or None if it
    did not finish in time.
    """
    result = {}

    def work():
        try:
            probe = Path(root) / f".speedtest-{os.getpid()}.tmp"
            data = os.urandom(128 * 1024)
            start = time.time()
            os.stat(root)
            delay = time.time() - start
            start = time.time()

            with open(probe, "wb") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())

            write_time = max(time.time() - start, 0.0001)
            probe.unlink()
            result["value"] = (delay, 128 / write_time)
        except OSError:
            pass

    thread = threading.Thread(target=work, daemon=True)
    thread.start()
    thread.join(timeout)

    return result.get("value")


def clock_skew(root, timeout=5.0):
    """Seconds this device's clock is ahead (+) or behind (-) the NAS, measured with a tiny file; None if unknown."""
    box = {}

    def work():
        probe = Path(root) / f".clock-{os.getpid()}.tmp"

        try:
            before = time.time()
            probe.write_bytes(b"x")
            after = time.time()
            box["skew"] = (before + after) / 2 - probe.stat().st_mtime
        except OSError:
            pass
        finally:
            try:
                probe.unlink()
            except OSError:
                pass

    thread = threading.Thread(target=work, daemon=True)
    thread.start()
    thread.join(timeout)
    return box.get("skew")


def warn_if_clock_off(root):
    """Logs a warning when this device's clock is more than 2 minutes off the NAS (dates still matter in conflicts)."""
    skew = clock_skew(root)

    if skew is not None and abs(skew) > 120:
        log.warning("This device's clock is %d minute(s) %s the NAS. Check the date/time settings: save dates "
                    "are compared in conflicts.", round(abs(skew) / 60), "ahead of" if skew > 0 else "behind")

    return skew


def nas_state(settings, platform, total_bytes=0, file_count=1):
    """
    Is the NAS usable RIGHT NOW? Returns (state, folder, text):
      'fast'  - go ahead          'slow' - reachable but too slow for this backup
      'down'  - not reachable
    A backup is 'slow' when the estimated time is above Settings.SlowNasSeconds (default 20).
    """
    primary, fallback = get_roots(settings, platform)

    if not primary or not reachable(primary):
        return "down", None, "NAS not reachable"

    probe = probe_nas(primary)

    if probe is None:
        return "slow", primary, "NAS did not finish a tiny speed test"

    delay, kbps = probe
    estimate = total_bytes / (kbps * 1024) + delay * max(file_count, 1) * 6
    limit = float(settings.get("SlowNasSeconds", 20))
    text = f"NAS check: {kbps:.0f} KB/s, delay {delay * 1000:.0f} ms, estimated {estimate:.0f}s (limit {limit:.0f}s)"

    return ("fast" if estimate <= limit else "slow"), primary, text


def run_with_timeout(func, seconds):
    """Runs func() but stops waiting after 'seconds'. Returns (finished, value)."""
    box = {}

    def work():
        try:
            box["value"] = func()
        except Exception as error:
            box["error"] = error

    thread = threading.Thread(target=work, daemon=True)
    thread.start()
    thread.join(seconds)

    if thread.is_alive():
        return False, None

    if "error" in box:
        raise box["error"]

    return True, box.get("value")


def choose_backup_root(settings, platform):
    """
    Returns (folder, using_fallback). Uses the main folder (NAS) when it is
    reachable, otherwise the local fallback. Never creates the main folder:
    if the NAS isn't mounted that would quietly fill the local disk instead.
    """
    primary, fallback = get_roots(settings, platform)

    if primary and reachable(primary):
        return primary, False

    if fallback:
        # Allowed to create the fallback folder only if its parent exists
        # (so an unplugged microSD doesn't get "created" on the internal disk).
        if not reachable(fallback) and reachable(fallback.parent):
            fallback.mkdir()

        if reachable(fallback):
            return fallback, True

    return None, False


def location_path(location, platform):
    """
    One entry of a game's "Locations" list. The path key is any key ending in Source
    (MemoryCardSource, SaveStateSource, Source) for Windows, or ending in SourceSteamDeck
    for the Deck (MemoryCardSourceSteamDeck ...).
    """
    suffix = "" if platform == "Windows" else platform

    for key, value in location.items():
        if isinstance(value, str) and key.endswith("Source" + suffix):
            return value

    return None


def location_label(location, number):
    """The folder of one location in the backup."""
    return safe_name(str(location.get("Type") or location.get("Name") or f"Location {number}"))


def save_locations(game, settings, platform):
    """[(label, path)] for this device. Normal games: one unlabelled path. 'Locations' games: one per location."""
    locations = game.get("Locations")

    if isinstance(locations, list) and locations:
        found = []

        for number, location in enumerate(locations, start=1):
            value = location_path(location, platform)

            if value:
                found.append((location_label(location, number), expand_path(value, settings, platform)))

        return found

    source = resolve_source(game, settings, platform)
    return [("", source)] if source else []


class SaveSet:
    """
    All the save folders of one game on this device. With several locations the backup keeps
    each one in its own sub folder named after its Type (e.g. 'Save Folder/', 'Save State Folder/').
    """

    def __init__(self, locations):
        self.locations = [(label, Path(path)) for label, path in locations]
        self.labelled = any(label for label, _ in self.locations)

    def exists(self):
        return any(path.exists() for _, path in self.locations)

    def folders(self):
        return [path for _, path in self.locations if path.is_dir()]

    def describe(self):
        if not self.labelled:
            return str(self.locations[0][1])

        return "; ".join(f"{label}: {path}" for label, path in self.locations)

    def files(self, include, exclude):
        result = {}

        for label, path in self.locations:
            if not path.exists():
                continue

            for relative, file_path in list_files(path, include, exclude).items():
                result[f"{label}/{relative}" if label else relative] = file_path

        return result

    def missing(self, game):
        """15.9.0: the places of this game that are not on this device now (a card that is out, or no path for it): a backup made
        here does not count them, and what the backup folder holds of them came from another device or another day."""
        if not self.labelled:
            return []

        present = {label for label, path in self.locations if path.exists()}
        return [label for number, place in enumerate(game.get("Locations") or [], start=1)
                for label in [location_label(place, number)] if label not in present]

    def owns(self, key):
        """Backup files that belong to a location which exists right now (others are left alone)."""
        if not self.labelled:
            return True

        present = {label for label, path in self.locations if path.exists()}
        return key.split("/", 1)[0] in present

    def target(self, key):
        """Where a file from the backup goes on this device (None if its location has no path here)."""
        if not self.labelled:
            base = self.locations[0][1]
            looks_like_file = base.is_file() or (not base.exists() and base.suffix != "")
            return base if looks_like_file else base / key

        label, _, rest = key.partition("/")

        for name, path in self.locations:
            if name == label:
                return path / rest

        return None


def in_its_places(game, files):
    """
    15.9.15: of the files in a backup ({name: path}) the ones that belong to it. A game with several save places has a folder for each in its
    backup; files of an older layout may lie beside those folders. No backup counts them and no place takes them, but the copy then looked
    "cut off" and was refused by Restore and by a fetch. When all files lie loose it is a copy of that older layout: left as it is.
    """
    return ({name: path for name, path in files.items() if "/" in name} or files) if (game or {}).get("Locations") else files


def get_save_set(game, settings, platform):
    locations = save_locations(game, settings, platform)
    return SaveSet(locations) if locations else None


def resolve_source(game, settings, platform):
    """
    Windows   -> "Source"
    SteamDeck -> "SourceSteamDeck"
    Linux     -> "SourceLinux"
    Returns None when the game has no path for this device (it is skipped).
    """
    if isinstance(game.get("Locations"), list) and game["Locations"]:
        found = save_locations(game, settings, platform)
        return found[0][1] if found else None

    if platform == "Windows":
        key = "Source"
    else:
        key = "Source" + platform

    value = game.get(key)

    if value:
        return expand_path(value, settings, platform)

    return None


def safe_name(name):
    cleaned = re.sub(r'[\\/:*?"<>|]', "_", name)
    return cleaned.strip().rstrip(".")


# ----------------------------------------------------------------------
# Small helpers
# ----------------------------------------------------------------------
def clear_steam_appid(folder=None):
    """
    15.4.1: Steam writes steam_appid.txt into the start folder of its shortcut to this program, with the shortcut's number cut short.
    At the next start Steam reads that file, takes this program for another app, and in Big Picture "Stop" turns back into "Start"
    while the menu runs. So it is removed at every start (the user's yes, 2026-12-15), only from this program's own folder and only
    when it holds nothing but a number. Returns a line for the log, or "".
    """
    path = Path(folder or SCRIPT_DIR) / "steam_appid.txt"

    try:
        if not path.is_file() or path.stat().st_size > 32:
            return ""

        number = path.read_bytes().strip(b"\0\r\n\t ")

        if not re.fullmatch(rb"-?\d{1,20}", number):          # 15.4.3: after a right start Steam writes it as a negative number
            return ""

        path.unlink()
        return f"steam_appid.txt ({number.decode()}) removed: Steam would take this program for another app at its next start"
    except OSError as error:
        return f"steam_appid.txt could not be removed ({error}); in Big Picture 'Stop' may turn back into 'Start'"


def launched_by_steam():
    """True when Steam started this program (a game launch). Nobody can answer a text prompt then."""
    if BIG_STATE.get("ask"):                                # 15.4.0: gaming mode answers with the controller
        return False

    return any(name in os.environ for name in ("SteamGameId", "SteamAppId", "SteamOverlayGameId"))


def ask(prompt):
    """input() that doesn't crash or hang if there is no keyboard (EOF, or started by Steam)."""
    if BIG_STATE.get("ask"):                                # 15.4.0: the gaming-mode menu shows the question as a screen of lines
        answer = BIG_STATE["ask"](prompt)
    elif launched_by_steam():
        return ""
    else:
        try:
            answer = input(prompt)
        except EOFError:
            return ""

    secret = any(word in str(prompt).lower() for word in ("code", "token", "password", "key"))     # 14.8.10
    plog.info("ANSWER   %s -> %r", " ".join(str(prompt).split())[-90:], "(hidden)" if secret and answer else answer)
    return answer


def human_size(num):
    for unit in ("B", "KB", "MB", "GB"):
        if num < 1024 or unit == "GB":
            if unit == "B":
                return f"{int(num)} B"

            return f"{num:.1f} {unit}"

        num /= 1024


def format_time(timestamp):
    if timestamp is None:
        return "-"

    return datetime.fromtimestamp(timestamp).strftime("%d/%m/%y %H:%M")


def make_stamp(suffix=None):
    now = datetime.now()
    stamp = now.strftime("%Y-%m-%d__%H-%M-%S")

    if suffix:
        return f"{stamp}__{suffix}"

    return f"{stamp}__{now.microsecond // 1000:03d}"


def setup_logging(label, device_name):
    """One log file per run in Logs/<device>/ so devices never share a log."""
    logs_folder = SCRIPT_DIR / "Logs" / safe_name(device_name)
    logs_folder.mkdir(parents=True, exist_ok=True)

    stamp = datetime.now().strftime("%d-%m-%Y__%H-%M-%S")
    log_file = logs_folder / f"{safe_name(label)}-{stamp}.log"

    log.setLevel(logging.INFO)
    flog.setLevel(logging.INFO)
    log.handlers.clear()
    flog.handlers.clear()

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s - %(message)s", "%d-%m-%Y %H:%M:%S")
    )
    log.addHandler(file_handler)
    flog.addHandler(file_handler)

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(logging.Formatter("%(message)s"))
    log.addHandler(console_handler)

    plog.info("RUN LOG  %s", log_file)
    return log_file


# 15.2.3: a printed line that is itself a log line (the 'log' command, or a problem shown again at the start) is already in a
# log: it is not copied again, or each 'log' would nest it one SCREEN deeper.
LOG_LINE = re.compile(r"\d{2}-\d{2}-\d{4} \d{2}:\d{2}:\d{2}\s")


class _ProgramLogTee:
    """
    Stands in for the screen (stdout / stderr). Everything still appears on screen exactly as before; a finished
    line that reports a problem ("failed", "missing", "error" ...) is ALSO written to the program log.
    """

    paused = False                     # 14.7.1: True while "What's new" is printed (its text is not a problem report)

    def __init__(self, stream):
        self._stream = stream
        self._buffer = ""

    def write(self, text):
        written = self._stream.write(text)

        try:
            self._buffer += text

            while "\n" in self._buffer:
                line, self._buffer = self._buffer.split("\n", 1)
                line = line.strip()

                if "\r" in line:                          # 14.7.6: only what came after the last redraw of a progress line
                    line = line.rsplit("\r", 1)[-1].strip()

                if line and not _ProgramLogTee.paused and PROBLEM_WORDS.search(line) and not LOG_LINE.match(line):
                    plog.warning("SCREEN   %s", line[:500])
        except Exception:
            pass                       # the log must never break the screen

        return written

    def flush(self):
        self._stream.flush()

    def __getattr__(self, name):       # isatty, encoding, fileno ... behave like the real screen
        return getattr(self._stream, name)


def start_program_log(device_name, command):
    """Opens this month's program log for this device and records the start. Never stops the program."""
    try:
        folder = SCRIPT_DIR / "Logs" / safe_name(device_name)
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"Program-{datetime.now():%Y-%m}.log"

        handler = logging.FileHandler(path, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s  %(levelname)-7s %(message)s", "%d-%m-%Y %H:%M:%S"))
        plog.handlers.clear()
        plog.addHandler(handler)
        plog.setLevel(logging.INFO)

        if not isinstance(sys.stdout, _ProgramLogTee) and sys.stdout is not None:
            sys.stdout = _ProgramLogTee(sys.stdout)

        if not isinstance(sys.stderr, _ProgramLogTee) and sys.stderr is not None:
            sys.stderr = _ProgramLogTee(sys.stderr)

        plog.info("%-8s v%s  %s  pid %s  command: %s  args: %s", "WATCHER" if command == "launchwatch" else "START", __version__, device_name, os.getpid(), command, " ".join(sys.argv[1:]))
        steam = {k: os.environ[k] for k in ("SteamTenfoot", "SteamGamepadUI", "SteamDeck", "SteamAppId", "SteamGameId") if k in os.environ}

        if steam:                                           # 15.3.0: how Steam started it (Big Picture or not)
            plog.info("STEAMENV %s", " ".join(f"{k}={v}" for k, v in steam.items()))
        return path
    except Exception:
        return None


def program_log_path():
    """Where the program log is being written (for messages), or 'Logs' if it is not open."""
    for handler in plog.handlers:
        if isinstance(handler, logging.FileHandler):
            return handler.baseFilename

    return str(SCRIPT_DIR / "Logs")


# ----------------------------------------------------------------------
# Progress line for slow steps (terminal only)
# ----------------------------------------------------------------------
PROGRESS_AFTER = {"seconds": 2.0}          # Settings.ProgressAfterSeconds
SPINNER = "|/-\\"


class _ClearingStream:
    """Stands in for stdout / stderr while a progress line is up: wipes the line before anything else is written."""

    def __init__(self, progress, stream):
        self._progress = progress
        self._stream = stream

    def write(self, text):
        self._progress._before_output(text)
        return self._stream.write(text)

    def __getattr__(self, name):
        return getattr(self._stream, name)


class Progress:
    """
    One updating line such as   ...  Checking 120 game(s)  45/120  Hollow Knight  (6s)
    for steps that can take a while. Nothing shows for the first few seconds (Settings.ProgressAfterSeconds,
    default 2), so quick steps look exactly as before. Only in a terminal: under Steam, in the pop-up
    windows and in the log files nothing changes.
        with Progress("Checking games", total=len(games)) as bar:
            for game in games:
                bar.step(game["Name"])
    Anything printed or logged while it runs clears the line first, so output never gets mixed up, and
    while a question waits for an answer the line stays hidden. A Progress started inside another one
    borrows the same line and gives it back when it ends.
    """
    _active = None

    def __init__(self, label, total=None, delay=None):
        self.label = label
        self.total = total
        self.count = 0
        self.detail = ""
        self.delay = PROGRESS_AFTER["seconds"] if delay is None else max(0.0, float(delay))
        self._lock = threading.RLock()
        self._shown = 0                # characters of the progress line on screen
        self._line_open = False        # something wrote half a line (a question is waiting)
        self._stop = threading.Event()
        self._thread = None
        self._saved = None
        self._outer = None
        self._started = time.time()

    def __enter__(self):
        return self.start()

    def __exit__(self, *exc):
        self.finish()
        return False

    # ---- what callers use ----
    def step(self, detail=""):
        """One more item done (or started): count + 1 and show its name."""
        target = self._outer_target()
        target.count += 1
        target.detail = str(detail)
        tell_count(self.label, target.count, target.total)      # 16.2: the panels

    def set(self, count=None, detail=None, total=None):
        target = self._outer_target()

        if count is not None:
            target.count = count

        if detail is not None:
            target.detail = str(detail)

        if total is not None:
            target.total = total

    # ---- start / stop ----
    def start(self):
        self._started = time.time()

        if Progress._active is not None:            # nested: borrow the outer line
            self._outer = Progress._active
            outer = self._outer
            self._saved = (outer.label, outer.total, outer.count, outer.detail)
            outer.label, outer.total, outer.count, outer.detail = self.label, self.total, 0, ""
            return self

        try:
            interactive = bool(sys.stdout is not None and sys.stdout.isatty())
        except (AttributeError, ValueError, OSError):
            interactive = False

        if not interactive or launched_by_steam():
            return self

        Progress._active = self
        out, err = sys.stdout, sys.stderr
        self._real = out
        proxies = {id(out): _ClearingStream(self, out)}

        if err is not None:
            proxies[id(err)] = _ClearingStream(self, err)

        handlers = []

        for logger in (log, flog, logging.getLogger()):
            for handler in logger.handlers:
                if type(handler) is logging.StreamHandler and id(handler.stream) in proxies:
                    handlers.append((handler, handler.setStream(proxies[id(handler.stream)])))

        self._saved = (out, err, handlers)
        sys.stdout = proxies[id(out)]

        if err is not None:
            sys.stderr = proxies[id(err)]

        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        return self

    def finish(self):
        if self._outer is not None:                 # nested: give the line back
            outer = self._outer
            outer.label, outer.total, outer.count, outer.detail = self._saved
            self._outer = None
            return

        if self._thread is None:
            return

        self._stop.set()
        self._thread.join(2)
        self._thread = None

        with self._lock:
            self._wipe()
            out, err, handlers = self._saved
            sys.stdout = out

            if err is not None:
                sys.stderr = err

            for handler, stream in handlers:
                try:
                    handler.setStream(stream)
                except (ValueError, OSError):
                    pass

        Progress._active = None

    # ---- drawing ----
    def _outer_target(self):
        return self._outer if self._outer is not None else self

    def _run(self):
        turn = 0

        while not self._stop.wait(0.25):
            if time.time() - self._started < self.delay:
                continue

            turn += 1

            with self._lock:
                if not self._line_open:
                    self._draw(turn)

    def _draw(self, turn):
        seconds = int(time.time() - self._started)
        count = f"  {self.count}/{self.total}" if self.total else (f"  {self.count}" if self.count else "")
        text = f"  {SPINNER[turn % len(SPINNER)]}  {self.label}{count}"

        if self.detail:
            text += f"  {self.detail}"

        tail = f"  ({seconds}s)"

        try:
            width = shutil.get_terminal_size((80, 20)).columns - 1
        except (OSError, ValueError):
            width = 79

        if len(text) + len(tail) > width:
            text = text[:max(10, width - len(tail) - 3)] + "..."

        text += tail

        try:
            self._real.write("\r" + text + " " * max(0, self._shown - len(text)))
            self._real.flush()
            self._shown = len(text)
        except (OSError, ValueError, UnicodeError):
            self._shown = 0

    def _wipe(self):
        if self._shown:
            try:
                self._real.write("\r" + " " * self._shown + "\r")
                self._real.flush()
            except (OSError, ValueError):
                pass

            self._shown = 0

    def _before_output(self, text):
        with self._lock:
            self._wipe()

            if text:
                self._line_open = not text.endswith("\n")


# ----------------------------------------------------------------------
# Listing and comparing files
# ----------------------------------------------------------------------
class SeenFile(type(Path())):
    """16.12: a file of a save of which something is known already, only to look at, never to decide what is replaced: seen = its size and date, sha = its fingerprint (file_hash asks
    nothing then), told = is called with `called` when the file is opened. What is not known is asked as always. Only for the time of one look."""
    seen, sha, told, called = None, "", None, ""

    def stat(self, **how):
        return self.seen or super().stat(**how)

    def __fspath__(self):                                   # everything that opens a file asks this
        if self.told:
            self.told(self.called)

        return str(self)


def seen_file(path, **known):
    one = SeenFile(path)
    vars(one).update(known)
    return one


_HASH_CACHE = {}                      # (path, size, modified time, change time) -> sha256, for this run only
_HASH_CACHE_LIMIT = 50000


def file_hash(path):
    """
    SHA-256 of a file. Remembered for the rest of this run while the file's size and times stay the same, so one
    backup no longer reads the same file up to three times (fingerprint, compare, fingerprint again).
    """
    if getattr(path, "sha", ""):                            # 16.12: SeenFile
        return path.sha

    try:
        info = os.stat(path)
        key = (str(path), info.st_size, info.st_mtime_ns, getattr(info, "st_ctime_ns", 0))
    except OSError:
        key = None

    if key is not None and key in _HASH_CACHE:
        return _HASH_CACHE[key]

    sha = hashlib.sha256()

    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            sha.update(chunk)

    digest = sha.hexdigest()

    if key is not None:
        if len(_HASH_CACHE) >= _HASH_CACHE_LIMIT:
            _HASH_CACHE.clear()

        _HASH_CACHE[key] = digest

    return digest


SLOW_ANSWER, ANSWERS_AT_ONCE = 0.01, 16            # 16.11: seconds for one question from which a place counts as slow (a NAS); how many questions then go at the same time
NAS_DOORS = threading.BoundedSemaphore(32)          # all games that are looked at together never ask more than this at the same moment


def several_at_a_time(work, things):
    """
    16.11: [work(thing) for thing in things], in that order. Each question to a NAS is mostly waiting (a folder or a small file about 0.07 s), so when the first four were slow, the rest goes
    several at a time; on a disk of this device nothing changes. work only reads and never calls this itself. The first error is raised.
    """
    things, done, began = list(things), [], time.perf_counter()

    for number, thing in enumerate(things):
        if number >= 4 and len(things) - number >= 4 and time.perf_counter() - began > SLOW_ANSWER * number:
            break

        done.append(work(thing))
    else:
        return done

    from concurrent.futures import ThreadPoolExecutor

    def one(thing):
        with NAS_DOORS:
            return work(thing)

    with ThreadPoolExecutor(max_workers=ANSWERS_AT_ONCE) as pool:
        return done + list(pool.map(one, things[len(done):]))


def files_differ(file_a, file_b):
    """Different size = different (fast). Same size = compare hashes."""
    if file_a.stat().st_size != file_b.stat().st_size:
        return True

    return file_hash(file_a) != file_hash(file_b)


def is_wanted(relative, include, exclude):
    """
    Include / Exclude wildcard lists from Games.json. Matched against the path
    INSIDE the save folder, lower case, "/" separators. * matches across folders.
      "*.sav"        every .sav file at any depth
      "*shader*"     anything with 'shader' in its path
      "profiles/*"   everything under a top level 'Profiles' folder
      "*/profile.xml" a file called profile.xml in any sub folder
      "re:..."       16.6, Exclude only: a regular expression for the whole path (a * goes through folders, so "only at the top" cannot be said with it)
    """
    text = relative.lower()

    for pattern in exclude:
        if re.fullmatch(pattern[3:], text, re.I) if pattern.startswith("re:") else fnmatch.fnmatch(text, pattern.lower()):
            return False

    if include:
        return any(fnmatch.fnmatch(text, p.lower()) for p in include)

    return True


# 14.8.19: a yuzu-type emulator may keep its own record in the title folder itself. It is not part of the save: never
# backed up, compared, copied to another emulator or deleted. (Inside a deeper folder it is an ordinary file.)
EMULATOR_RECORDS = {"ExtraData0", "ExtraData1", "ExtraData_"}


def list_files(root, include, exclude):
    """
    { "relative/path": Path } for every file under root, at every folder depth.
    If root is a single file, that one file is returned.
    15.9.7: one question for a folder (os.scandir gives the kind with the name), not one more for each file. A folder without permission is left
    out as before; any other error is raised, also with Python 3.14, where rglob() gave a shorter list without a word.
    """
    root = Path(root)
    files = {}

    if root.is_file():
        files[root.name] = root
        return files

    if not root.exists():
        return files

    def entries_of(place):
        try:
            with os.scandir(place[1]) as listing:
                return list(listing)
        except PermissionError:
            return []

    level, inside = [("", root)], {}

    while level:                                            # 16.11: all folders of one depth together: a whole emulator has more than a hundred
        inside.update(zip((above for above, _ in level), several_at_a_time(entries_of, level)))
        level = [(f"{above}{entry.name}/", entry.path) for above, _ in level for entry in inside[above] if entry.is_dir(follow_symlinks=False)]

    folders = [("", root)]

    while folders:
        above, folder = folders.pop()

        for entry in inside[above]:
            relative = above + entry.name

            if entry.is_dir(follow_symlinks=False):
                folders.append((relative + "/", entry.path))
            elif relative in EMULATOR_RECORDS or entry.name.endswith(COPY_TEMP):    # 15.2.0: half a copy left by a crash
                continue
            elif is_wanted(relative, include, exclude) and entry.is_file():
                files[relative] = root / relative

    return files


def compare(source_files, backup_files):
    """Which files differ, and which side is newer. Content decides IF, time decides WHICH."""
    differences = []
    several_at_a_time(lambda name: files_differ(source_files[name], backup_files[name]), [name for name in source_files if name in backup_files])      # 16.12: remembered by file_hash

    for relative, src in sorted(source_files.items()):
        bak = backup_files.get(relative)
        src_time = src.stat().st_mtime

        if bak is None:
            differences.append({"file": relative, "result": R_NEW,
                                "source_time": src_time, "backup_time": None})
            continue

        if not files_differ(src, bak):
            continue

        bak_time = bak.stat().st_mtime

        if abs(src_time - bak_time) <= TIME_TOLERANCE_SECONDS:
            result = R_SAME
        elif src_time > bak_time:
            result = R_NEWER
        else:
            result = R_OLDER

        differences.append({"file": relative, "result": result,
                            "source_time": src_time, "backup_time": bak_time})

    for relative, bak in sorted(backup_files.items()):
        if relative not in source_files:
            differences.append({"file": relative, "result": R_REMOVE,
                                "source_time": None, "backup_time": bak.stat().st_mtime})

    return differences


def remove_empty_folders(root):
    """
    Removes folders left empty. 14.7.6: Windows sometimes refuses for a moment (Explorer or a virus scanner has the
    folder open). That used to stop the whole backup half way, before its record was written; an empty folder left
    behind is harmless, so it is tried twice and then left for the next backup.
    """
    for folder in sorted(root.rglob("*"), key=lambda p: len(p.parts), reverse=True):
        try:
            if not (folder.is_dir() and not any(folder.iterdir())):
                continue
        except OSError:
            continue

        for attempt in (1, 2):
            try:
                folder.rmdir()
                break
            except OSError as error:
                if attempt == 1:
                    time.sleep(0.3)
                else:
                    log.info("  (empty folder left for next time: %s - %s)", folder, error)


def writable(path):
    """15.9.27: a save file can be read-only; its copy was then refused, so the game had no backup at all. True = it was read-only and is not any more."""
    try:
        mode = os.stat(path).st_mode

        if mode & 0o200:
            return False

        os.chmod(path, mode | 0o200)
        return True
    except OSError:
        return False


RENAME_PAUSES = (0.1, 0.3, 0.9, 2.2, 4.0)       # 16.0: was 0.5, 1, 1.5, 2, 2.5: together the same 7.5 s, but most refusals are over within 0.1 s


def replace_retry(src, dst, tries=6):
    """
    os.replace that tries again for a few seconds. On a NAS share (or with an antivirus / indexer watching the folder)
    Windows can refuse a rename for a moment because the freshly written files are still "in use"
    (PermissionError, WinError 5 or 32). The same rename a moment later works.
    """
    for attempt in range(tries):
        try:
            os.replace(src, dst)
            return
        except OSError:
            freed = os.name == "nt" and writable(dst)       # 15.9.27: Windows does not replace a read-only file

            if attempt == tries - 1:                        # in every case: a share may ignore the change of that mark
                raise

            if not (freed and attempt == 0):
                time.sleep(RENAME_PAUSES[min(attempt, len(RENAME_PAUSES) - 1)])


def rename_version(temp, target):
    """
    16.0: a version that was just copied gets its real name. Windows refuses that for a moment while an antivirus or indexer still reads the new files
    (one time in ten on the user's disk, over within 0.1 s); the game was then not backed up at all. When it stays refused the copy goes: Current is untouched.
    """
    try:
        replace_retry(temp, target)
    except OSError:
        shutil.rmtree(temp, ignore_errors=True)
        raise


def unlink_retry(path, must=True, tries=6):
    """
    15.9.22: removes a file that may be read at this moment by the other device (Windows refuses it then, a moment later it works). must=False: a file that
    still cannot go is said in the log and stays: the end of an upload that is complete is no error, and the next one removes its marker.
    """
    for attempt in range(tries):
        try:
            Path(path).unlink(missing_ok=True)
            return True
        except PermissionError as error:
            freed = os.name == "nt" and writable(path)      # 15.9.27

            if attempt == tries - 1:
                if must:
                    raise

                log.warning("%s could not be removed now (%s) - it is removed by the next upload.", path, error)
                return False

            if not (freed and attempt == 0):
                time.sleep(0.2 * (attempt + 1))


COPY_TEMP = ".gsm-part"     # 15.2.0: was ".part", which games use themselves (Zelda's slot00.part), so a leftover could not be told apart


def copy_whole(src, temp):
    """The first half of copy_atomic: the file under a temporary name, whole and on the disk."""
    for attempt in range(3):                     # a Deck on Wi-Fi can drop the share for a moment: try again twice
        try:
            shutil.copy2(src, temp)
            writable(temp)

            with open(temp, "r+b") as f:         # 15.2.0: on the disk before the rename
                os.fsync(f.fileno())

            return
        except FileNotFoundError:
            raise                                # the source is gone: retrying cannot help
        except OSError:
            if attempt == 2:
                raise

            time.sleep(1 + attempt)


def copy_atomic(src, dst):
    """Copies to a temporary name then renames, so an interrupted copy never leaves a half-written save."""
    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    # 15.9.0: a name of its own for each copy: two programs (or devices) that send the same game wrote through each other's file
    temp = dst.with_name(f"{dst.name}.{os.urandom(3).hex()}{COPY_TEMP}")

    try:
        copy_whole(src, temp)
        replace_retry(temp, dst)
    except BaseException:
        try:
            temp.unlink(missing_ok=True)         # the next try has another name and would not write over this one
        except OSError:
            pass

        raise


def write_json_atomic(path, data, **dump_options):
    """Writes JSON as write_text_atomic does."""
    write_text_atomic(path, json.dumps(data, indent=4, **dump_options))


def write_text_atomic(path, text):
    """
    Writes a text to a temporary file, then renames it over the real one. A crash, a closed window or a sleeping Deck
    leaves the OLD file, never half a file (the same idea edit_games_json uses for Games.json).
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f"{path.name}.{os.getpid()}-{threading.get_ident()}.tmp")   # unique: two threads never share it

    try:
        with open(temp, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())          # really on the disk / NAS before the rename

        replace_retry(temp, path)         # rename with retries (NAS / antivirus friendly)
    finally:
        if temp.exists():
            try:
                temp.unlink()             # only left behind if something failed
            except OSError:
                pass


def quick_same(file_a, file_b):
    """Same size and same modified time (copy2 keeps modified times). Reads no file contents."""
    stat_a = file_a.stat()
    stat_b = file_b.stat()

    return stat_a.st_size == stat_b.st_size and abs(stat_a.st_mtime - stat_b.st_mtime) <= 0.002


def folders_above(name):
    """"a/b/c.sav" -> ["a", "a/b"]"""
    parts = name.split("/")
    return ["/".join(parts[:i]) for i in range(1, len(parts))]


def remove_first(root, gone, written, look=False):
    """
    15.9.32: of the backup files that go (gone), the ones that must go BEFORE the new ones (written) are put in place, because they stand where one of those comes: a file whose
    name is a folder now, the files of a folder whose name is a file now, and a name of which only the capitals changed (one file to Windows and to a NAS). They were removed
    after the copying: that stopped the backup halfway ("is a directory"), or it was the new file that went. Only ever called when the old content was kept. Returns their names.
    look=True: only the names, nothing is removed.
    """
    folders = {folder for name in written for folder in folders_above(name)}
    taken = {name.lower() for name in folders | set(written)}
    first = {name for name in gone if name.lower() in taken or any(f.lower() in taken and f not in folders for f in folders_above(name))}

    if look:
        return first

    for name in first:
        unlink_retry(Path(root) / name)

    if first:
        remove_empty_folders(Path(root))

    return first


def right_capitals(root, new):
    """
    15.9.32: after new files were put in place. A folder that stayed because something was in it or it was open keeps its old capitals on Windows and on a NAS, and the new files
    went into it: the names there did not fit the record, and the other device refused that copy for ever. It gets the capitals of the save; an error when that is refused too.
    """
    listed = {}

    for folder in sorted({folder for name in new for folder in folders_above(name)}, key=lambda name: name.count("/")):
        place = Path(root) / folder

        if str(place.parent) not in listed:                 # one look at each folder
            names = os.listdir(place.parent)
            listed[str(place.parent)] = set(names), {name.lower(): name for name in names}

        names, low = listed[str(place.parent)]

        if place.name not in names and place.name.lower() in low:
            os.rename(place.with_name(low[place.name.lower()]), place)


def mirror_folder(src_dir, dst_dir, leave=()):
    """
    Makes dst_dir identical to src_dir (like robocopy /MIR). Used by sync and the NAS push.
    Files are compared by size + modified time, so nothing is read over a slow network.
    leave (15.9.0): folders directly in it that are not touched on either side (places of a game that this device does not have).
    """
    copied = 0
    removed = 0

    if not Path(src_dir).is_dir():                          # 15.8.1: a NAS that went away is not an empty folder: nothing is removed
        raise FileNotFoundError(f"{src_dir} is not there")

    UPLOAD["stage"] = "reading the file list on both sides"
    src_files = not_in(list_files(src_dir, [], []), leave)
    dst_files = not_in(list_files(dst_dir, [], []), leave)
    todo = []

    for relative, src in src_files.items():
        dst = dst_files.get(relative)

        if dst is None or not quick_same(src, dst):
            todo.append((relative, src))

    gone = [relative for relative in dst_files if relative not in src_files]
    first, ready = remove_first(dst_dir, gone, src_files, look=True), {}      # 15.9.32

    try:
        if first:                                           # then all new files are there before anything goes: one that cannot be read now changes nothing
            for number, (relative, src) in enumerate(todo, start=1):
                UPLOAD["stage"] = f"copying file {number} of {len(todo)}: {relative}"
                ready[relative] = Path(dst_dir) / f"{os.urandom(6).hex()}{COPY_TEMP}"
                copy_whole(src, ready[relative])

            removed += len(remove_first(dst_dir, gone, src_files))

        for number, (relative, src) in enumerate(todo, start=1):
            UPLOAD["stage"] = f"copying file {number} of {len(todo)}: {relative}"
            target = Path(dst_dir) / relative

            if relative not in dst_files:                   # an empty folder of that name, left by a copy that was cut off, is on no list
                make_room(target, dst_dir)

            if relative in ready:
                target.parent.mkdir(parents=True, exist_ok=True)
                replace_retry(ready[relative], target)
            else:
                copy_atomic(src, target)

            copied += 1
    finally:
        for temp in ready.values():
            try:
                temp.unlink(missing_ok=True)
            except OSError:
                pass

    right_capitals(dst_dir, [relative for relative, _ in todo if relative not in dst_files])
    UPLOAD["stage"] = "removing files that no longer exist"

    for relative, dst in dst_files.items():
        if relative not in src_files and relative not in first:
            unlink_retry(dst)
            removed += 1

    if Path(dst_dir).exists():
        remove_empty_folders(Path(dst_dir))

    return copied, removed


# ----------------------------------------------------------------------
# Versions
# ----------------------------------------------------------------------
def version_time(folder):
    """Understands new yyyy-mm-dd names, your v12 dd-mm-yyyy names, else folder time."""
    for pattern in ("%Y-%m-%d__%H-%M-%S", "%d-%m-%Y__%H-%M-%S"):
        try:
            return datetime.strptime(folder.name[:20], pattern).timestamp()
        except ValueError:
            continue

    return folder.stat().st_mtime


PIN_FILE = "PINNED.txt"          # inside a version folder: never delete this version (the file holds your label)


def is_pinned(folder):
    return (Path(folder) / PIN_FILE).is_file()


def kept_already(versions, files, game, settings):
    """
    15.9.0: a version that holds exactly these files and stays for a while yet, or None. The safety copies of the emulators and of each
    restore were stored again and again with the same content, and pushed real older saves out. Only a version in the newer half of what is
    kept, and well inside the days before thinning, counts: a copy that would be trimmed soon is no safety.
    """
    keep = int(game.get("VersionCount") or settings.get("VersionCount", DEFAULT_VERSION_COUNT))
    since = time.time() - (int(settings.get("VersionThinAfterDays", 30)) or 30) * 86400 / 2

    try:
        folders = [p for p in Path(versions).iterdir() if p.is_dir() and not p.name.endswith(".partial")]
        folders.sort(key=version_time, reverse=True)

        for folder in folders[:min(10, keep // 2)]:
            if version_time(folder) >= since and same_files(files, {k: v for k, v in list_files(folder, [], []).items() if k != PIN_FILE}):
                return folder
    except OSError:
        pass

    return None


def same_files(one, two):
    """The same names with the same content. A big save (over 4 MB) is not read again: size and date of each file."""
    if not one or set(one) != set(two):
        return False

    sizes = {name: path.stat().st_size for name, path in one.items()}

    if any(two[name].stat().st_size != size for name, size in sizes.items()):
        return False

    if sum(sizes.values()) > 4 * 1024 * 1024:
        return all(quick_same(path, two[name]) for name, path in one.items())

    return folder_digest(one) == folder_digest(two)         # 16.12: several files at a time


def is_safety_snapshot(folder):
    """Pre-restore and Unify snapshots: the copies that let you undo something. Never thinned to one per day."""
    return "__PreRestore" in folder.name or "__Unify-" in folder.name or "__BeforeLink-" in folder.name      # 16.0: linking.py


HALF_VERSION = "NotWhole"      # 15.9.35: <date>__<device>__NotWhole: what a backup or upload (16.9) that was cut off left, files of two moments. Kept, but never as an ordinary version


def is_not_whole(folder):
    return Path(folder).name.endswith("__" + HALF_VERSION)


DAILY_BYTES = 1024 ** 3                                     # 16.3: the versions of earlier days together may take this much for one game


def one_a_day(old, newest, days):
    """
    16.3: which of the versions beyond the newest N stay: the newest whole one of each of the last `days` days. Fifteen versions were one evening of play, and the save of last week was
    gone. Not for a day that has one among the newest N, and only as many as fit in DAILY_BYTES (a whole emulator can be large; one of them is measured, not all).
    """
    since, seen, kept = time.time() - days * 86400, {datetime.fromtimestamp(version_time(p)).date() for p in newest}, []

    for folder in old if days > 0 else ():
        moment = version_time(folder)
        day = datetime.fromtimestamp(moment).date()

        if moment >= since and day not in seen and not is_safety_snapshot(folder) and not is_not_whole(folder):
            seen.add(day)
            kept.append(folder)

    if kept:
        try:
            size = sum(path.stat().st_size for path in kept[0].rglob("*") if path.is_file())
            kept = kept[:DAILY_BYTES // max(size, 1)]
        except OSError:
            pass                                            # not known: nothing is removed for that

    return kept


def version_days(game, settings):
    """The setting VersionDays, of the game or for all: one version of each of the last N days besides the newest ones (0 = off)."""
    try:
        return max(0, int((game or {}).get("VersionDays", settings.get("VersionDays", 30))))
    except (TypeError, ValueError):
        return 30


def trim_versions(versions, keep, thin_after_days=0, days=0):
    """
    Keeps the newest 'keep' versions, and since 16.3 one of each of the last 'days' days before them (one_a_day). Versions older than 'thin_after_days' days are thinned to the
    newest one per calendar day (0 = no thinning), so history stays long without piling up.
    Pinned versions (PINNED.txt inside) are never deleted and do not count towards 'keep';
    Pre-restore / Unify safety snapshots are kept by thinning (only 'keep' can remove them).
    """
    folders = [p for p in versions.iterdir() if p.is_dir() and not p.name.endswith(".partial") and not is_pinned(p)]
    folders.sort(key=version_time, reverse=True)

    daily = one_a_day(folders[keep:], folders[:keep], days)

    for old in [folder for folder in folders[keep:] if folder not in daily]:
        shutil.rmtree(old)
        log.info("Removed old version: %s", old.name)

    if thin_after_days > 0:
        cutoff = time.time() - thin_after_days * 86400
        days = set()

        for folder in folders[:keep]:
            moment = version_time(folder)

            if moment >= cutoff:
                continue

            day = datetime.fromtimestamp(moment).date()

            if is_safety_snapshot(folder) or is_not_whole(folder):      # a half one never takes the place of that day's whole one
                continue

            if day in days:
                shutil.rmtree(folder)
                log.info("Thinned old version: %s", folder.name)
            else:
                days.add(day)


# ----------------------------------------------------------------------
# Backing up one game
# ----------------------------------------------------------------------
def folder_digest(files):
    """
    One fingerprint for a whole save: file names + file contents (not dates).
    files = { "relative/path": Path }.  Two saves with the same digest are identical.
    """
    return digest_of(dict(zip(files, several_at_a_time(file_hash, files.values()))))


def digest_of(hashes):
    """The same fingerprint from { "relative/path": sha256 of the file }."""
    sha = hashlib.sha256()

    for relative in sorted(hashes):
        sha.update(relative.encode("utf-8"))
        sha.update(b"\0")
        sha.update(hashes[relative].encode("ascii"))
        sha.update(b"\n")

    return sha.hexdigest()


READ_BACK_BYTES = 16 * 1024 * 1024   # a copy up to this size is read again after a backup; a bigger one: size and date


def same_copy(source, target):
    """15.7.0: is this copy what the save holds now?"""
    one, two = source.stat(), target.stat()

    if one.st_size != two.st_size:
        return False

    if one.st_size > READ_BACK_BYTES:
        return abs(one.st_mtime - two.st_mtime) <= TIME_TOLERANCE_SECONDS

    return file_hash(source) == file_hash(target)


def check_copies(name, source_files, current, before, copied):
    """
    15.7.0, after a backup copied its files: does Current hold the save? The fingerprint used to be taken from the save AFTER the
    copying, so a game that saved in between got a record of a save that was never copied, and later backups said "no changes".
    A file that changed meanwhile is copied again (3 times). Returns { file: sha256 of what Current really holds }; a copy that
    stays wrong while the save does not change is a disk or NAS fault and raises OSError.
    """
    held = {relative: digest for relative, digest in before.items() if relative not in copied}
    todo, steady = list(copied), {}

    for attempt in range(4):
        wrong = []

        for relative in todo:
            source, target = source_files[relative], current / relative
            start = file_hash(source) if attempt else before[relative]

            if attempt:
                copy_atomic(source, target)

            now = file_hash(source)
            steady[relative] = start == now                 # the save itself did not change while it was copied

            # 15.9.0: of a big file only size and date are compared; when the save changed during the copy these fit a copy of its old content
            if same_copy(source, target) and (steady[relative] or target.stat().st_size <= READ_BACK_BYTES):
                held[relative] = now
            else:
                wrong.append(relative)

        todo = wrong + [r for r in source_files if r not in wrong and file_hash(source_files[r]) != held.get(r)]

        if not todo:
            return held

        if attempt < 3:
            time.sleep(1)

    for relative in todo:
        held[relative] = file_hash(current / relative)

        if relative in wrong and steady[relative]:
            raise OSError(f"the copy of {relative} is not the same as the save, also after copying it again")

    log.warning("%s was still saving during the backup (%s): the next backup takes the rest.", name, ", ".join(todo[:3]))
    return held


DAMAGED_RECORDS = set()              # said once per run


def read_meta(game_folder):
    """meta.json in the game's backup folder: who wrote Current last, when, and its digest."""
    path = Path(game_folder) / "meta.json"

    for attempt in range(3):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)

            if isinstance(data, dict):
                return data

            raise ValueError("not a record")
        except PermissionError:                             # 15.7.0: the other device is just putting a new one in its place
            if attempt < 2:
                time.sleep(0.2)
        except OSError:
            return {}
        except ValueError as error:                         # 15.7.0: a damaged record was taken for "no record" without a word
            if str(path) not in DAMAGED_RECORDS:
                DAMAGED_RECORDS.add(str(path))
                log.warning("DAMAGED RECORD: %s cannot be read (%s). The saves next to it are not touched; the next backup of this "
                            "game writes a new record.", path, error)

            return {}

    return {}


def record_digest(game_folder, digest):
    """
    15.7.0: the fingerprint `digest` of a backup, as this version would make it. Versions before 15.0 counted the emulator's own
    files of a Switch save (ExtraData0 / 1); now they are left out, so a complete copy looked "cut off" and was refused for ever.
    Only when the copy really holds what the record says; otherwise `digest` comes back as it is. Reads only.
    """
    return old_fingerprint(Path(game_folder) / "Current", digest) or digest


def old_fingerprint(folder, digest):
    """The fingerprint of today of the save in this folder, when `digest` is the one a version before 15.0 gave it; else None."""
    try:
        if not digest or not any((folder / name).is_file() for name in EMULATOR_RECORDS):
            return None

        everything = {p.relative_to(folder).as_posix(): p for p in folder.rglob("*")
                      if p.is_file() and not p.name.endswith(COPY_TEMP) and p.name != PIN_FILE}
        return folder_digest(list_files(folder, [], [])) if folder_digest(everything) == digest else None
    except OSError:
        return None


def same_as_base(base, digest, backups, save_folders=()):
    """
    15.9.0: is this still the save that was last in step (the base)? A base from before 15.0 counted the emulator's own files, so a
    save nobody touched looked changed, and with a new save of the other device each such game said "both changed" once. The old
    fingerprint is made again from the places that may still hold that save: the save folder, the backups and their newest versions.
    """
    if not base or not digest or base == digest:
        return bool(base) and base == digest

    def places():
        yield from map(Path, save_folders)

        for folder in backups:
            yield Path(folder) / "Current"

        for folder in backups:
            try:
                yield from sorted((v for v in (Path(folder) / "Versions").iterdir() if v.is_dir() and not v.name.endswith(".partial")),
                                  key=version_time, reverse=True)[:10]
            except OSError:
                continue

    return any(old_fingerprint(place, base) == digest for place in places())


# What THIS device last synced with the NAS, per game. It lets us tell
# "the other device changed it" (safe to pull) from "both changed it" (conflict).
# Stored next to the script in State/<device>.json - never inside the shared folder.
def state_file(device_name):
    return state_path(f"{safe_name(device_name)}.json")


def read_state(device_name):
    try:
        with open(state_file(device_name), "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def get_base(device_name, game_name):
    return read_state(device_name).get(game_name)


def set_base(device_name, game_name, digest):
    data = read_state(device_name)
    data[game_name] = digest
    write_json_atomic(state_file(device_name), data)


def write_if_changed(path, text, newline=None):
    try:
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                if f.read().replace("\r\n", "\n") == text:
                    return

        with open(path, "w", encoding="utf-8", newline=newline) as f:
            f.write(text)
    except OSError as error:
        log.warning("Could not write %s: %s", path.name, error)


# 15.9.35: the PC watcher has no window of its own, so Windows opened one for each program it starts. Every command that only answers gets this (0 on Linux).
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def make_windows_shortcut(link_path, target):
    """Python has no built-in .lnk maker, so ask PowerShell's WScript.Shell (like v12 did)."""
    icon = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "shell32.dll") + ",3"
    script = (
        "$s = (New-Object -ComObject WScript.Shell).CreateShortcut('{link}'); "
        "$s.TargetPath = '{target}'; $s.WorkingDirectory = '{target}'; "
        "$s.IconLocation = '{icon}'; $s.Description = 'Open original save folder'; $s.Save()"
    ).format(link=str(link_path).replace("'", "''"),
             target=str(target).replace("'", "''"),
             icon=icon.replace("'", "''"))

    return subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
                          capture_output=True, timeout=20, creationflags=NO_WINDOW).returncode == 0


def shortcut_opens(link, folder):
    """15.9.1: does this shortcut open this folder? Read from the file itself: Windows writes the start folder in it as [length][text]."""
    try:
        text = str(folder).encode("utf-16-le")
        return ((len(text) // 2).to_bytes(2, "little") + text).lower() in Path(link).read_bytes().lower()
    except (OSError, OverflowError):
        return False


def keep_shortcut(link, folder):
    """
    15.9.1: makes the shortcut to the save folder when it is missing or was made for another folder. It was made only when missing, so after
    a move in Games.json it went on opening the old place. State/shortcuts.json (on this device) says for which folder it was made;
    without a note there (made before 15.9.1) the shortcut itself says it.
    """
    note = state_path("shortcuts.json")

    try:
        known = json.loads(note.read_text(encoding="utf-8"))
        known = known if isinstance(known, dict) else {}
    except (OSError, ValueError):
        known = {}

    if link.exists() and (known.get(str(link)) == str(folder) or str(link) not in known and shortcut_opens(link, folder)):
        return

    if make_windows_shortcut(link, folder) is not False and link.exists():                   # else it is tried again at the next backup
        write_json_atomic(note, dict(known, **{str(link): str(folder)}), ensure_ascii=False)


def helper_target(settings, platform, backup_root, game_name, device_name):
    """
    Where this device's shortcut + launcher files go. If a local fallback folder
    exists they go there (each device only sees its own); otherwise into the shared
    game folder with the device name in the file names.
    """
    primary, fallback = get_roots(settings, platform)

    if fallback and reachable(fallback):
        return game_dir(fallback, game_name), ""

    return game_dir(backup_root, game_name), safe_name(device_name)


def ensure_helpers(game, game_folder, tag, source, platform):
    """
    Puts these in the game's backup folder (named per device, because the
    NAS folder is shared and each device has its own script location):
      - a shortcut to the original save folder
      - 'Backup <game>' and 'Restore <game>' launchers for that game only
    """
    try:
        game_folder.mkdir(parents=True, exist_ok=True)
        name = game["Name"]
        label = safe_name(name)
        suffix = f" ({tag})" if tag else ""
        script = Path(__file__).resolve()
        python = sys.executable
        folder_to_open = Path(source)

        if folder_to_open.is_file():
            folder_to_open = folder_to_open.parent

        for action, title in (("backup", "Backup"), ("restore", "Restore")):
            if platform == "Windows":
                text = f'@echo off\n"{python}" "{script}" {action} "{name.replace("%", "%%")}"\npause\n'
                write_if_changed(game_folder / f"{title} {label}{suffix}.bat", text, "\r\n")
            else:
                path = game_folder / f"{title} {label}{suffix}.sh"
                text = (f'#!/bin/bash\n"{python}" "{script}" {action} "{name}"\n'
                        'echo\nread -r -p "Press Enter to close..."\n')
                write_if_changed(path, text)

                try:
                    path.chmod(0o755)
                except OSError:
                    pass

        if platform == "Windows":
            keep_shortcut(game_folder / f"{label} - Original Save{suffix}.lnk", folder_to_open)
        else:
            text = (f"[Desktop Entry]\nType=Link\nName={label} - Original Save\n"
                    f"URL={folder_to_open.as_uri()}\nIcon=folder\n")
            write_if_changed(game_folder / f"{label} - Original Save{suffix}.desktop", text)
    except Exception as error:
        log.warning("Could not create the shortcut / launcher files: %s", error)


ONLY_THE_SAVE = {"on": False}       # 15.9.35: 'backup --only-the-save': an emulator may be open that nobody knows, so no copy of an emulator is written. Set in solving.py only


def backup_game(game, settings, platform, backup_root, device_name, dry_run, is_fallback=False, quiet=False, ahead=None):
    """Backs up one game (backup_one_game), then brings the other emulators' copies of a Switch game in step."""
    game = newest_switch_copy(game, platform)

    try:
        result = backup_one_game(game, settings, platform, backup_root, device_name, dry_run, is_fallback, quiet, ahead=ahead)
    except Exception as error:
        note_trouble(device_name, "backup", {} if dry_run else {game["Name"]: error}, {game["Name"]})      # 15.9.33: the other device shows it

        if not dry_run and not is_fallback:
            give_up_upload(game_dir(backup_root, game["Name"]) / PUSH_MARKER, device_name)      # 16.1

        raise

    if not dry_run and result in ("backed_up", "unchanged"):
        note_trouble(device_name, "backup", {}, {game["Name"]})

    if result == "backed_up" and not dry_run:
        note_recent(device_name, game["Name"], device_name)                                 # 15.4.0

    if not dry_run and result in ("backed_up", "unchanged") and game.get("SwitchCopies") and not ONLY_THE_SAVE["on"]:
        try:
            if keep_copies_in_step(game, settings, platform, device_name, backup_root) and settings.get("StepGroups"):
                step_later(settings, platform, [game])      # 16.0: played in an emulator that the linked game does not name: only now its save can go to the recomp (finish_linked)
        except Exception:
            log.exception("%s: could not bring the other emulators' copies in step", game["Name"])

    return result


def note_trouble(device_name, kind, why, only=None, went=None):
    """15.9.33: what went wrong here, for the other device's menu (otherdevices.note). Never fails. went (16.0): the games that a Sync sent, or found on the NAS."""
    try:
        sys.path.insert(0, str(SCRIPT_DIR)) if str(SCRIPT_DIR) not in sys.path else None
        import otherdevices
        otherdevices.note(sys.modules[__name__], device_name, kind, why, only, went)
    except Exception:
        plog.debug("a problem was not noted", exc_info=True)


def tell_others(nas_game, device_name, game_name, digest):
    """
    16.0: this device's save is on the NAS now: the other devices' watchers hear it within a minute (otherdevices.ring). Always the last thing of an upload: the
    marker is gone and the base is set, so whoever hears it finds a complete copy, and a bell that hangs or fails changes nothing. Never fails.
    """
    try:
        sys.path.insert(0, str(SCRIPT_DIR)) if str(SCRIPT_DIR) not in sys.path else None
        import otherdevices
        otherdevices.ring(sys.modules[__name__], Path(nas_game), device_name, game_name, digest)
    except Exception:
        plog.debug("the other devices were not told of an upload", exc_info=True)


def conflicts_file(device_name):
    """14.8.12: State/<device>-conflicts.json - the saves waiting for your choice on this device."""
    return state_path("conflicts.json", device_name)


def load_conflicts(device_name):
    try:
        with open(conflicts_file(device_name), "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def loosen(before, after=None, known=None):
    """
    16.0: a hold is over (hold_smaller): the version it kept is an ordinary one again, unless it has a label of yours by now. known: the fingerprints of the save on the NAS and
    of the one that you chose; when it is none of them (played on without the NAS, then lost), it is nowhere else and stays pinned. None = nothing was given up.
    """
    pinned = before.get("pinned") if isinstance(before, dict) else None

    if pinned and pinned != (after or {}).get("pinned"):
        try:
            if (Path(pinned) / PIN_FILE).read_text(encoding="utf-8").strip() == KEPT_BIG:
                if known is None or folder_digest({name: path for name, path in list_files(Path(pinned), [], []).items() if name != PIN_FILE}) in known:
                    (Path(pinned) / PIN_FILE).unlink()
                else:
                    (Path(pinned) / PIN_FILE).write_text(ONLY_HERE, encoding="utf-8")
        except OSError:
            pass


def shrunk(device_name, name):
    """16.0: the note of a save that waits because it holds much less than before, else {}."""
    entry = waiting_conflicts(device_name).get(name)
    return entry if isinstance(entry, dict) and SHRUNK in str(entry.get("why", "")) else {}


def holds_less(entry):
    """16.0: 'holds much less than before (slot 2 is gone)'. A save that has grown again (saveread.AGAIN) is told as that."""
    lost = str(entry.get("lost") or "")
    return lost.removeprefix("it ") if lost.startswith("it was much smaller for a while") else "holds much less than before" + (f" ({lost})" if lost else "")


def accepted_file(device_name):
    return state_path("smaller.json", device_name)


def smaller_accepted(device_name, name, sizes, add=False):
    """
    16.0: a game whose save is big for a while and small again (150 KB in a mission, 60 KB after it) was asked about after every mission. When you kept the smaller one twice, of
    about the same size and after one of about the same size, the third time is the same thing: not asked. add: you kept it just now. Never raises.
    """
    try:
        data = json.loads(accepted_file(device_name).read_text(encoding="utf-8"))
        data = data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        data = {}

    try:
        before, now = sizes

        if add:
            data[name] = [*(data.get(name) or []), {"sizes": [before, now], "when": datetime.now().isoformat(timespec="seconds")}][-10:]
            write_json_atomic(accepted_file(device_name), data)

        near = lambda one, other: abs(one - other) <= max(one, other) * 0.3
        return sum(near(one["sizes"][0], before) and near(one["sizes"][1], now) for one in data.get(name) or []) >= 2
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return False


def note_conflict(device_name, name, why=None, back=False, **more):
    """14.8.12: remembers (why = text) or forgets (why = None) that a game's save needs your choice. Never raises. more (16.0): lost, sizes, kept, pinned (hold_smaller).
    back (16.0): it waits no longer because the save from before is back, or this one was sent with its versions: see loosen.
    False (16.8) = the note could not be written, and the log says so: nobody was told."""
    try:
        data = load_conflicts(device_name)

        if why is None and name not in data:
            return True

        before = data[name] if isinstance(data.get(name), dict) else {}

        if why is None:
            data.pop(name, None)
        else:
            if SHRUNK in str(before.get("why", "")):
                if SHRUNK in why:
                    more = {**{key: before[key] for key in ("lost", "sizes", "kept", "pinned") if key in before}, **more}
                elif RESTORED_HERE not in why:
                    return True                             # 16.0: it waits already, and only this reason knows the save from before

            if "both" in why and before.get("keep") == "mine":
                why = CHOSEN_BEFORE                         # 15.9.0: or the save you chose would count as untouched and be replaced
            elif "both" in why and any(reason in str(before.get("why", "")) for reason in (RESTORED_HERE, PLACE_CAME_BACK, CHOSEN_BEFORE)):
                return True                                 # 15.9.36: never_by_date goes by these: a newer save elsewhere does not make it an ordinary conflict

            data[name] = {"why": why, "when": datetime.now().isoformat(timespec="seconds"), **{key: value for key, value in more.items() if value is not None}}

        write_json_atomic(conflicts_file(device_name), data)
        loosen(before, data.get(name), None if back else {get_base(device_name, name)})

        if why is not None and (not before or before.get("keep") == "mine"):      # 16.0: it did not wait yet
            note_event(device_name, "conflict", name, holds_less(data[name]) if SHRUNK in why else "")
    except Exception as error:
        log.warning("%s: the note %s could not be written (%s). No save was changed by that; it is looked at again at the next Sync all.", name,
                    "that it waits for your choice" if why is not None else "that nothing waits for your choice any more", error)
        return False

    return True


def make_room(target, root):
    """
    14.8.12: before a file is written at `target` (inside `root`): a folder of the same name, or a file where one of
    its parent folders must go, is removed - the save is laid out differently now. Only ever called after the old
    content was kept (Versions before a backup, the Pre-restore snapshot before a restore).
    """
    target, root = Path(target), Path(root)

    if target.is_dir() and not target.is_symlink():
        for path in target.rglob("*") if os.name == "nt" else ():      # 15.9.32: Windows does not remove a read-only file, and half the folder was gone by then
            writable(path)

        shutil.rmtree(target)

    for parent in reversed(target.parents):
        if parent != root and root in parent.parents and parent.is_file():
            parent.unlink()


def waiting_conflicts(device_name):
    """14.8.12: the remembered conflicts that still need a choice (not the ones where you already chose 'keep mine')."""
    return {n: e for n, e in load_conflicts(device_name).items() if not (isinstance(e, dict) and e.get("keep") == "mine")}


NOT_NOTED = "could not be written down"                     # 16.8


def keep_mine(device_name, name, chosen=None):
    """14.8.12: you chose this device's save: the next backup replaces the shared copy, whatever its layout. chosen (16.0): the fingerprint of that save (hold_smaller).
    False (16.8) = the choice could not be written down: it was forgotten, and nobody was told. Never raises."""
    try:
        data = load_conflicts(device_name)
        before = data.get(name)
        data[name] = {"why": "you chose this device's save", "keep": "mine",
                      "when": datetime.now().isoformat(timespec="seconds"), **({"chosen": chosen} if chosen else {})}
        write_json_atomic(conflicts_file(device_name), data)
        loosen(before, None, {get_base(device_name, name), chosen})

        if isinstance(before, dict) and SHRUNK in str(before.get("why", "")) and before.get("sizes"):
            smaller_accepted(device_name, name, before["sizes"], add=True)
    except Exception as error:
        log.warning("%s: your choice (this device's save) %s (%s). No save was changed. When the game still waits in NEEDS YOU, choose again.", name, NOT_NOTED, error)
        return False

    return True


def renew_local_backup(game, settings, platform, device_name, shared_meta=None, newer=False, look=False):
    """
    15.8.1: a fetch, a restore or a choice put another save in place, but the local backup folder still held the one from before. That one
    was the newer of the two by date, so Sync, the watchers and the next launch sent it to the NAS, over the save you chose. Now the local
    backup follows the save (what it held goes into its Versions). Only when there is one already: without it nothing can be sent.
    shared_meta: the record of the NAS copy that was just put in place. When this device could take only a part of it (a folder it does not
    have, a file it leaves out), the local backup is noted as that part: the same save, never newer work.
    newer (15.9.0): something here was kept because it is not part of that copy: this is newer work, to be sent.
    look (16.0): this save was played, nobody put it here: does it suddenly hold much less (hold_smaller)?
    Never stops what called it. Returns True when the local backup is right.
    """
    _, fallback = get_roots(settings, platform)

    if not fallback or not reachable(fallback):
        return True

    folder = game_dir(fallback, game["Name"])

    if not (folder / "Current").is_dir():
        return True

    try:                                                    # nothing is trimmed: the Pre-restore snapshot was made a moment ago
        done = backup_one_game(game, settings, platform, fallback, device_name, False, True, quiet=True, trim=False, by_itself=look) in ("backed_up", "unchanged")
        meta = read_meta(folder)
        whole = (shared_meta or {}).get("digest")

        if done and newer:
            fresh = dict(meta, last_backup=datetime.now().isoformat(timespec="milliseconds"))
            fresh.pop("part_of", None)
            write_json_atomic(folder / "meta.json", fresh)
        elif done and whole and whole != meta.get("digest"):
            write_json_atomic(folder / "meta.json", dict(meta, part_of=whole, last_backup=shared_meta.get("last_backup") or meta.get("last_backup"),
                                                         **({"of_fetch": True} if shared_meta.get("last_device") != device_name else {})))
        elif done and whole and shared_meta.get("last_device") != device_name and not meta.get("of_fetch"):      # 15.9.23: see from_new_place
            write_json_atomic(folder / "meta.json", dict(meta, of_fetch=True))
        elif done and not meta.get("last_backup"):          # an earlier refresh failed and took the time away
            write_json_atomic(folder / "meta.json", dict(meta, last_backup=datetime.now().isoformat(timespec="milliseconds")))
    except Exception:
        log.exception("%s: the local backup could not be brought up to date", game["Name"])
        done = False

    if not done:
        try:                                                # without a time it is never taken for the newer one
            write_json_atomic(folder / "meta.json", {k: v for k, v in read_meta(folder).items() if k != "last_backup"})
        except OSError:
            log.warning("%s: its local backup is from before this and could not be marked. Make a backup of this game before the next Sync.",
                        game["Name"])

    return done


def holds_part(name, settings, platform, local_digest, shared_digest):
    """15.8.1: is the save here the part of this NAS copy that this device can hold, and unchanged since it was fetched?"""
    _, fallback = get_roots(settings, platform)

    if not fallback or not local_digest or not shared_digest:
        return False

    own = read_meta(game_dir(fallback, name))
    return own.get("part_of") == shared_digest and own.get("digest") == local_digest


def renew_before_sending(game, settings, platform, device_name):
    """
    15.8.1: before a local backup goes to the NAS: is it still this device's save? Not when
      - the save here is the one last in step with the NAS: the local backup is then a save that was replaced (versions before 15.8.1 left it), or
      - you chose "keep this device's save": that is the save here, not what the local backup happens to hold, or
      - the NAS copy came from another device and was fetched here: the save here counts, played on or not.
    Then the local backup is made again from the save. Without a save here nothing is done, and neither when one of the emulators of a Switch
    game still holds exactly the backup (their copies may be kept apart on purpose: SwitchUnifyHold).
    """
    primary, fallback = get_roots(settings, platform)
    name = game["Name"]
    kept = read_meta(game_dir(fallback, name)).get("digest")
    base = get_base(device_name, name)

    if (game_dir(fallback, name) / PUSH_MARKER).exists():   # 15.9.0: a backup that stopped halfway: neither the old save nor the new one
        log.info("%s: the last local backup stopped halfway - made again before anything is sent.", name)
        renew_local_backup(newest_switch_copy(game, platform), settings, platform, device_name, look=True)
        return

    if not kept or kept == base:
        return

    def digest_of_save(one):
        save_set = get_save_set(one, settings, platform)
        files = save_set.files(game.get("Include", []), list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))) if save_set else {}
        return folder_digest(files) if files else None

    key = "Source" + ("" if platform == "Windows" else platform)
    newest = newest_switch_copy(game, platform)
    here = digest_of_save(newest)

    if here in (None, kept) or any(digest_of_save(dict(game, **{key: str(copy["path"])})) == kept for copy in
                                   [{"path": game.get(key, "")}] * bool(game.get("SwitchCopies")) + list(game.get("SwitchCopies") or [])):
        return

    chosen = (load_conflicts(device_name).get(name) or {}).get("keep") == "mine"
    shared = read_meta(game_dir(primary, name))
    fetched = shared.get("digest") == base and shared.get("last_device") != device_name

    if here == base or chosen or fetched:
        plog.info("RENEWED  %s: the local backup was not the save that is here now", name)
        before = log.level

        if here == base:                                    # 16.1: the NAS has this save already: one line, not every file again as if it were sent a second time
            log.info("    the NAS has this save already; the second backup, on this device, is brought up to date")
            REFRESHED.append(name)
            log.setLevel(logging.WARNING)
        else:
            log.info("%s: the local backup is not the save that is here now - made again before anything is sent.", name)

        try:
            renew_local_backup(newest, settings, platform, device_name, look=here != base)      # 16.0: chosen: is it the save you chose, or one that lost everything since (hold_smaller)?
        finally:
            log.setLevel(before)


def keep_this_save(game, settings, platform, device_name):
    """15.8.1: keep_mine, and the local backup becomes the save you were shown: Sync sends the local backup, not the save. False (16.8): see keep_mine."""
    noted = keep_mine(device_name, game["Name"], save_digest(game, settings, platform))

    if noted:
        note_event(device_name, "chosen", game["Name"], by=device_name)      # 16.0

    renew_local_backup(game, settings, platform, device_name)
    return noted


def kept_text(noted, then):
    """16.8: what you hear after "keep this device's save"; then: what happens next. Not "kept" as if all were well when the choice could not be written down."""
    return Said("kept", f"Kept this device's save. {then}" if noted else f"Kept this device's save, but your choice {NOT_NOTED} (the log says why). When the game still waits in NEEDS YOU, choose again.")


def how_far_line(total, text):
    """15.9.32: a long copying says how far it is, a line every 10 seconds (the progress line of a terminal is not there in gaming mode and under Steam). Call it once for each file."""
    seen = {"files": 0, "said": time.time()}

    def one_more():
        seen["files"] += 1
        UPLOAD["stage"] = f"{text}: {seen['files']} of {total} file(s)"

        if time.time() - seen["said"] >= 10 and seen["files"] < total:
            seen["said"] = time.time()
            log.info("    %s: %d of %d file(s)", text, seen["files"], total)

    return one_more


BIG_FILE, AT_ONCE = 1024 * 1024, 4                          # 16.10: from this size Windows copies a file itself; so many files at the same time
FEW_FILES = 8                                               # fewer than this: one after the other


def copy_by_windows(source, target):
    """
    16.10: Windows copies the file itself (the same bytes and date as shutil.copy2). When both are on the same NAS, the NAS does it alone: 16 MB took 0.3 to 0.6 seconds,
    3.3 when this PC read and wrote every byte. False: not possible here, nothing is left of it.
    """
    try:
        import ctypes
        from ctypes import wintypes
        call = ctypes.WinDLL("kernel32", use_last_error=True).CopyFileExW
        call.argtypes, call.restype = [wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD], wintypes.BOOL
        return bool(call(os.fspath(source), os.fspath(target), None, None, None, 0)) and os.path.getsize(target) == os.path.getsize(source)
    except (AttributeError, OSError, ValueError):
        return False


def copy_files(pairs, tell=None):
    """
    16.10: copies [(file, its new place)] into folders that are there already, for a version or a snapshot, which counts only when it is whole. Many small files go four at a
    time: each one is mostly waiting for the NAS. tell: called after each file. The first error stops what has not begun, and is raised when nothing is being written any more.
    """
    def one(pair):
        if not (os.name == "nt" and os.path.getsize(pair[0]) >= BIG_FILE and copy_by_windows(*pair)):
            shutil.copy2(*pair)

    if len(pairs) >= FEW_FILES:
        from concurrent.futures import ThreadPoolExecutor, as_completed

        with ThreadPoolExecutor(max_workers=AT_ONCE) as pool:
            try:
                work = [pool.submit(one, pair) for pair in pairs]

                for done in as_completed(work):
                    done.result()

                    if tell:
                        tell()
            except BaseException:
                pool.shutdown(wait=True, cancel_futures=True)
                raise

        return

    for pair in pairs:
        one(pair)

        if tell:
            tell()


def copy_folder(source, target, tell=None):
    """16.10: shutil.copytree for a version: first all folders, then the files with copy_files."""
    pairs = []
    shutil.copytree(source, target, copy_function=lambda file, place, **_: pairs.append((file, place)))
    copy_files(pairs, tell)


def keep_shared_version(nas_game, tell=None, whole=True):
    """The NAS copy that is about to be replaced goes into Versions, named by who wrote it. Renamed when it is whole (15.8.1). tell: called after each file.
    whole=False (16.9): it holds files of two saves, or a damaged one (half_there): kept under a name that says so."""
    author = safe_name(read_meta(nas_game).get("last_device") or "unknown") + ("" if whole else f"__{HALF_VERSION}")
    stamp = make_stamp(author)

    while (nas_game / "Versions" / stamp).exists():
        time.sleep(1)
        stamp = make_stamp(author)

    temp = nas_game / "Versions" / "replaced-copy.partial"
    shutil.rmtree(temp, ignore_errors=True)
    copy_folder(nas_game / "Current", temp, tell)
    replace_retry(temp, nas_game / "Versions" / stamp)      # 16.0: see rename_version


OLDER_THAN_SHARED = "older than the shared copy"
RESTORED_HERE = "restored here, and not chosen for the other devices yet"      # 15.9.0
NEW_PLACE = "from another folder than the last backup, and not newer work on that one"      # 15.9.23
SHRUNK = "much smaller than the last backup"                # 16.0: see hold_smaller. Never a "changed" or "both" in it
KEPT_BIG = "The save from before one that holds much less. Kept until you choose (NEEDS YOU)."
ONLY_HERE = "The save from before one that holds much less. You chose another one; this one was never on the NAS."
PLACE_CAME_BACK = "different in a place that was missing here for a while"
ADDED_HERE = f"of a game added here, and the NAS had a save of it already; {RESTORED_HERE}"      # 16.0 (newgames.py): held everywhere as RESTORED_HERE is
CHOSEN_BEFORE = "changed on another device after you chose this device's save"
NEVER_IN_STEP = "never in step with the NAS from here"       # 15.9.1: see nas_is_further


def waits_for_choice(why):
    """Is this the reason of a save that is not sent before you choose, whatever its date?"""
    return any(reason in str(why) for reason in (OLDER_THAN_SHARED, RESTORED_HERE, PLACE_CAME_BACK, NEW_PLACE, SHRUNK))


def conflict_policy(game, settings):
    """What happens when both devices changed a save. 15.9.2: Furthest unless you chose something else (the user's wish, 2026-12-23); it asks
    whenever it cannot read both saves exactly, so for most games it is the same as Ask."""
    return game.get("ConflictPolicy") or settings.get("ConflictPolicy") or "Furthest"


def never_by_date(device_name, name):
    """15.9.0: a restore you kept here, a "keep mine", or a place that came back (16.0: or a save that holds much less): ConflictPolicy AutoNewest must not decide these."""
    entry = load_conflicts(device_name).get(name) or {}
    return entry.get("keep") == "mine" or any(reason in str(entry.get("why", "")) for reason in (RESTORED_HERE, PLACE_CAME_BACK, CHOSEN_BEFORE, SHRUNK))


def upload_settled(device_name, name, pushed, nas_game):
    """
    15.9.0: this device's backup is the shared copy now, so a remembered "changed on both devices" is over; it stayed, and the sender then
    skipped the next backup. When it only turned out to be the same ("same"), a save that waits for your choice goes on waiting.
    """
    entry = load_conflicts(device_name).get(name) or {}

    if entry and (pushed or entry.get("keep") == "mine" or any(text in str(entry.get("why", "")) for text in ("changed", NEVER_IN_STEP, SHRUNK))):
        note_conflict(device_name, name, None, back=True)

        if SHRUNK in str(entry.get("why", "")):
            loosen_copies(nas_game, device_name)            # 16.0


def place_in(place, described):
    """16.9: is this folder one of the places that SaveSet.describe names, or above one? "Tale" is not in "Tale 2": as a piece of text it was, and a save of the new place went over the fetched one unasked."""
    return re.search(re.escape(same_path_key(place)) + r"(?=$|;|[\\/])", same_path_key(described)) is not None


def from_new_place(game, settings, platform, device_name, save_set, files):
    """
    15.9.23: the save folder of this game is another one than at the last backup here (a moved game, Edit, Games.json by hand), and the save in it does not go on
    from that backup: an older save of an old place was sent over the newer one that had been fetched in the meantime. True when one of these is certain:
      - the folder of the last backup was made anew by a fetch, and that backup is of a fetched save: the save that moved is the one from before it
      - the old folder still holds the save that was fetched last (15.9.27)
      - this very save is in Versions here: it was backed up and replaced since
      - its newest file is older than the save of the last backup
      - the last save in step is another device's, and no note says how it came here (15.9.27, after an upgrade from 15.6.0): fetched into the old place, then
    An ordinary move, also when you played on in the new place, is none of them. The emulators of a Switch game take turns: never asked.
    """
    _, fallback = get_roots(settings, platform)

    if not files or not fallback or game.get("SwitchCopies") or game.get("SwitchTitleID") or not reachable(fallback):
        return False

    name, folder = game["Name"], game_dir(fallback, game["Name"])
    own, digest = read_meta(folder), folder_digest(files)

    base, here = get_base(device_name, name), same_path_key(save_set.describe())

    if own.get("source") and same_path_key(own["source"]) == here or digest in (own.get("digest"), base):
        return False

    if (load_conflicts(device_name).get(name) or {}).get("keep") == "mine":
        return False

    try:
        if own.get("source") and own.get("last_device") == device_name and not own.get("of_fetch"):      # 15.9.27: an older version fetched without any note of it
            primary, _ = get_roots(settings, platform)
            shared = read_meta(game_dir(primary, name)) if primary and reachable(primary) else {}

            if shared.get("digest") and shared["digest"] == get_base(device_name, name) and shared.get("last_device") != device_name:
                return True

        sys.path.insert(0, str(SCRIPT_DIR))
        import moved
        made = moved.made_again(sys.modules[__name__], device_name)

        # 15.9.27: the old folder is still there with the save that was fetched last: what is in the new one did not come from that
        for place in [own["source"]] if own.get("of_fetch") else made if not own.get("source") else []:
            if base and not place_in(place, here) and Path(place).is_dir() and any(
                    folder_digest(list_files(folder, [], [])) == base for folder in [Path(place), *(p for p in sorted(Path(place).glob("*")) + sorted(Path(place).glob("*/*")) if p.is_dir())][:30]):
                return True

        if not own.get("source"):
            return False

        made = [place for place in made if place_in(place, own["source"])]

        if made and own.get("of_fetch"):
            return True

        if any(same_files(files, {k: v for k, v in list_files(old, [], []).items() if k != PIN_FILE})
               for old in ((folder / "Versions").iterdir() if (folder / "Versions").is_dir() else ()) if old.is_dir() and not old.name.endswith(".partial")):
            return True

        before = backup_time({"last_backup": own.get("newest_save_time")})
        return bool(before and max(p.stat().st_mtime for p in files.values()) < before - TIME_TOLERANCE_SECONDS)
    except Exception:
        log.debug("%s: the new place could not be compared", name, exc_info=True)
        return False


def behind_shared(game_name, device_name, local_digest, remote_meta, fallback):
    """
    14.8.20: the NAS copy is the one this device knows about (the base), and yet the save here is an OLDER one: another
    device wrote the NAS copy, and the save here is still exactly this device's last local backup from before that. It
    looked like "changed here" and was never asked about, and never uploaded either (push_to_nas: stale_local).
    """
    entry = load_conflicts(device_name).get(game_name) or {}

    if entry.get("keep") == "mine":
        return False

    if waits_for_choice(entry.get("why", "")):
        return True

    if not fallback or not local_digest or remote_meta.get("last_device") in (None, device_name):
        return False

    own = read_meta(game_dir(Path(fallback), game_name))
    own_time, remote_time = backup_time(own), backup_time(remote_meta)
    return bool(own.get("digest") == local_digest and own_time and remote_time and own_time <= remote_time)


def from_before(game, settings, platform, device_name, shared):
    """
    16.0, for a save that waits because it holds much less: the version of the one from before on this device ({"name", "path", "files", "newest"}), when that is not the save
    on the NAS (shared: its fingerprint): you played on without the NAS, so "use the NAS copy" gives an older one. None: there is none, or it is on the NAS.
    """
    entry, (_, fallback) = shrunk(device_name, game["Name"]), get_roots(settings, platform)
    folder = game_dir(fallback, game["Name"]) / "Versions" / entry["kept"] if entry.get("kept") and fallback else None

    try:
        files = {name: path for name, path in list_files(folder, [], []).items() if name != PIN_FILE} if folder else {}
        return ({"name": folder.name, "path": folder, "files": files, "newest": max(path.stat().st_mtime for path in files.values())}
                if files and folder_digest(files) != shared else None)
    except OSError:
        return None


def before_line(details):
    """16.0: the third answer of a choice ("" = there is none): the save from before this one is only on this device."""
    before = details.get("before")
    return f"the save from before, only on this device ({format_time(before['newest'])}, {human_size(sum(p.stat().st_size for p in before['files'].values()))})" if before else ""


def held_details(game, settings, platform, device_name, primary):
    """16.0: the two sides (and the save from before) of a save that is not sent before you choose, whatever its date (settle_one; solving.py looks without choosing). Only reads."""
    folder = game_dir(Path(primary), game["Name"])
    meta = read_meta(folder)
    save_set = get_save_set(game, settings, platform)
    exclude = list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))
    local = save_set.files(game.get("Include", []), exclude) if save_set else {}
    remote = list_files(folder / "Current", [], [])
    newest = lambda files: max((p.stat().st_mtime for p in files.values()), default=None)
    return {"device": meta.get("last_device", "the other device"), "local_newest": newest(local), "local_files": local,
            "remote_newest": newest(remote), "remote_files": remote, "game_folder": folder,
            "before": from_before(game, settings, platform, device_name, meta.get("digest"))}, meta


def held_for_choice(why):
    """16.0: is this the reason of a choice that settle_one makes itself (held_details)? Any other goes through pull_now."""
    return "laid out" in str(why) or waits_for_choice(why)


def same_as_shared(details, meta):
    """16.0: are the two sides of held_details one save?"""
    local, remote = details["local_files"], details["remote_files"]
    return bool(local and remote and meta.get("digest") in (folder_digest(local), record_digest(details["game_folder"], folder_digest(local))))


def settle_one(game, config, platform, choose, only_choice=False):
    """
    14.8.12: one remembered conflict. A save laid out differently is settled here (use the shared copy = restore it,
    your save kept first; keep mine = sent at the next backup); any other goes through pull_now.
    only_choice (16.0): see pull_now.
    """
    settings = config.get("Settings", {})
    device_name = get_device_name(settings, platform)

    if game["Name"] in linked_known(device_name)[1]:
        step_now(settings, platform, "before a choice")     # 16.0: played in its other program a moment ago: that is the save to choose about, and it was replaced without being shown

    name, game = game["Name"], newest_switch_copy(game, platform)      # 16.0: as pull_now: a menu that was open for a while still named the other emulator's save
    entry = load_conflicts(device_name).get(name) or {}

    if not held_for_choice(entry.get("why", "")):
        return pull_now(game, config, platform, choose, only_choice)

    primary, _ = get_roots(settings, platform)

    if not primary or not reachable(primary):
        return Said("offline", "The NAS is not reachable.")

    if linked_hold(device_name, name):                      # 16.0: its programs here first
        return Said("linked", f"Nothing was changed: {linked_hold(device_name, name)}.")

    details, meta = held_details(game, settings, platform, device_name, primary)
    folder = details["game_folder"]

    if same_as_shared(details, meta):
        renew_local_backup(game, settings, platform, device_name, meta)      # 15.8.1: two equal saves were shown to choose from
        set_base(device_name, name, meta["digest"])
        note_conflict(device_name, name, None)
        return Said("same", "Settled: this device already has the same save as the NAS.")

    pick = choose(game, details) if choose else None

    if pick == "before" and details["before"]:              # 16.0: put back, and then it is this device's save that you chose
        result = restore_version(game, details["before"]["path"], config, platform)

        if did_what(result) != "restored":
            return result

        pick, game = "mine", newest_switch_copy(game, platform)

    if pick == "mine":
        if meta.get("digest"):
            set_base(device_name, name, meta["digest"])     # 15.9.0: chosen against this copy; a newer one from there is asked again

        noted = keep_this_save(game, settings, platform, device_name)
        loosen_copies(folder, device_name)                  # 16.0
        settle_linked(game, "mine", settings, platform, device_name)      # 16.0
        return kept_text(noted, "It replaces the shared copy at the next backup (the shared one stays in Versions).")

    if pick == "nas":
        result = restore_version(game, folder / "Current", config, platform)

        if did_what(result) == "restored":
            loosen_copies(folder, device_name)
            set_base(device_name, name, meta.get("digest"))
            note_conflict(device_name, name, None)
            note_event(device_name, "chosen", name, by=meta.get("last_device") or "another device")      # 16.0
            settle_linked(game, "nas", settings, platform, device_name)      # 16.0

        return result

    return Said("later", "Left for later.")


def layout_clash(source_files, backup_files):
    """
    14.8.12: names that are a file on one side and a folder on the other (e.g. 'slot00' a file here, a folder in the
    backup): the two saves are laid out differently (another game version, or another title?). [] when none.
    """
    def folders(names):
        found = set()
        for name in names:
            parts = name.split("/")
            found.update("/".join(parts[:i]) for i in range(1, len(parts)))
        return found

    return sorted((set(source_files) & folders(backup_files)) | (set(backup_files) & folders(source_files)))


def another_games_save(game_name, files, known):
    """
    14.8.19: for a Switch game: do these files have not one name in common with the save that is known? Numbers do
    not count (slot1 = slot2). Folders of a Switch emulator are easily mixed up by a copy made by hand; then one
    game's save sits in another game's folder.
    """
    if not game_name.startswith("Switch - ") or "other saves" in game_name:
        return False

    shape = lambda names: {re.sub(r"\d+", "#", name.split("/")[0]).lower() for name in names}
    return bool(files) and bool(known) and not shape(files) & shape(known)


def wrong_save(game_name, device_name, files, known, other_wrote_it=True):
    """Why these files must not become the shared save without asking ("" when they may, or you chose 'keep mine')."""
    if not files or not known or (load_conflicts(device_name).get(game_name) or {}).get("keep") == "mine":
        return ""

    known_why = str((load_conflicts(device_name).get(game_name) or {}).get("why", ""))

    if NEW_PLACE in known_why:
        return f"is {NEW_PLACE}"                            # 15.9.23

    if SHRUNK in known_why:
        return f"is {SHRUNK}"                               # 16.0

    if ADDED_HERE in known_why:
        return f"is {ADDED_HERE}"                           # 16.0

    if RESTORED_HERE in known_why:
        return f"was {RESTORED_HERE}"                       # 15.9.0

    if PLACE_CAME_BACK in known_why:
        return f"is {PLACE_CAME_BACK}"

    if OLDER_THAN_SHARED in known_why:
        return f"is {OLDER_THAN_SHARED}, or was started from an older one, and waits for your choice"      # 14.8.20

    if another_games_save(game_name, files, known):
        return "looks like another game's save"

    clash = layout_clash(files, known) if other_wrote_it else []
    return f"laid out differently ({', '.join(clash[:3])} is a file on one side and a folder on the other)" if clash else ""


def stop_wrong_upload(game_name, device_name, local_game, nas_game):
    """
    14.8.19: the same check for a local backup on its way to the NAS (14.8.12 had it for a direct backup only). True =
    not uploaded: kept in Versions as a ConflictCopy instead, and remembered for NEEDS YOU.
    """
    files, known = list_files(Path(local_game) / "Current", [], []), list_files(Path(nas_game) / "Current", [], [])
    why = wrong_save(game_name, device_name, files, known, read_meta(nas_game).get("last_device") != device_name)

    if not why:
        return False

    log.warning("CONFLICT: %s: this device's save %s. The shared copy was not changed.", game_name, why)
    keep_conflict_copy(Path(nas_game), files, device_name, why)
    note_conflict(device_name, game_name, "laid out differently: " + why)
    return True


def keep_conflict_copy(game_folder, source_files, device_name, why):
    """
    14.8.12: keeps this device's save on the NAS for safe keeping when it cannot become the shared copy (both
    changed, or laid out differently): Versions/<date>__<device>__ConflictCopy, pinned with a label, so it is never
    trimmed. The same save is kept once. Returns the folder, or None.
    """
    try:
        digest = folder_digest(source_files)
        versions = game_folder / "Versions"
        tag = f"fingerprint {digest[:16]}"

        for old in versions.glob(f"*__{glob_name(safe_name(device_name))}__ConflictCopy") if versions.is_dir() else []:
            try:
                if tag in (old / PIN_FILE).read_text(encoding="utf-8"):
                    return old                              # this exact save is already kept
            except OSError:
                continue

        target = versions / make_stamp(f"{safe_name(device_name)}__ConflictCopy")
        temp = target.with_name(target.name + ".partial")

        for relative, path in source_files.items():
            copy_atomic(path, temp / relative)

        (temp / PIN_FILE).write_text(f"Conflict copy from {device_name} ({why}), {tag}", encoding="utf-8")
        replace_retry(temp, target)

        if SHRUNK in why:                                   # 16.0: a new one at every play until you choose: only the newest stays pinned, this device has all of them in its Versions
            loosen_copies(game_folder, device_name, target)

        log.warning("This device's save was kept on the NAS for safe keeping: %s", target)
        log.warning("Compare it with the shared copy (game menu 11 / Restore) and choose which one both devices use.")
        return target
    except Exception as error:
        log.warning("Could not keep a copy of this device's save on the NAS (%s)", error)
        return None


def loosen_copies(game_folder, device_name, but=None):
    """16.0: the copies of a save that waited because it held much less are ordinary versions from now on, trimmed like all others (but: not this one). Never fails."""
    try:
        for old in (game_folder / "Versions").glob(f"*__{glob_name(safe_name(device_name))}__ConflictCopy"):
            if old != but and is_pinned(old) and SHRUNK in (old / PIN_FILE).read_text(encoding="utf-8", errors="replace"):
                (old / PIN_FILE).unlink()
    except OSError as error:
        plog.info("CONFLICT %s: an old conflict copy is still pinned (%s)", game_folder.name, error)


def look_ahead(games, backup_root, settings):
    """
    15.9.16: {game: its record} of the backups that are there, asked several at a time before a Backup all goes through the games one by one.
    Only for the quick answer "this save is the one in the backup"; for anything else the backup is looked at again at its turn.
    """
    def one(game):
        try:
            folder = game_dir(backup_root, game["Name"])
            record = read_meta(folder)
            return record if record.get("digest") and not record.get("seeded") and reachable(folder / "Current") else None
        except Exception:
            return None

    return {game["Name"]: record for game, record in zip(games, at_once(one, games, settings)) if record}


def hold_smaller(game, settings, platform, device_name, save_set, source_files, backup_files, is_fallback, meta, mixed):
    """
    16.0, before a backup replaces the last one: does the save suddenly hold much less (saveread.lost: a slot that is gone, 40 hours that became one, a file
    full of zeroes)? Then it is backed up here as always, but not sent before you choose (SHRUNK). (what is lost, is the save from before still to be
    pinned?, {"sizes": ...}), or ("", False, None): nothing to compare with, or ("", False, {}): compared, and nothing is lost. A save that waits already is compared with the
    one from before (kept), and the note goes when all of it is back. mixed: the backup is half of two saves; backup_files is the whole one from before that then.
    """
    name = game["Name"]
    entry = load_conflicts(device_name).get(name) or {}
    why, base, held = str(entry.get("why", "")), get_base(device_name, name), bool(shrunk(device_name, name))
    primary, fallback = get_roots(settings, platform)

    if entry.get("keep") == "mine":                         # you chose the save that was here then, not one that lost everything since
        if not entry.get("chosen") or entry["chosen"] == folder_digest(source_files):
            return "", False, None

        if not is_fallback:                                 # what is on the NAS is the save that you did not want; the chosen one, or what was played on it, is the local backup
            backup_files = list_files(game_dir(fallback, name) / "Current", [], []) if fallback else {}

    if folder_digest(source_files) == base or not game.get("HoldSmallerSave", settings.get("HoldSmallerSave", True)) or conflict_policy(game, settings) == "AlwaysLocal":
        if held:                                            # the save of the NAS itself, or you do not want to be asked
            note_conflict(device_name, name, None)

        return "", False, {}

    if not held and (waits_for_choice(why) or why == CHOSEN_BEFORE or NEVER_IN_STEP in why or not backup_files or not (primary or holiday_mode(settings, platform))
                     or meta.get("seeded") and base != meta.get("digest")):      # seeded: the save of the NAS, and this device never had it
        return "", False, None

    include, exclude = game.get("Include", []), list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))
    inside = lambda key: key.partition("/")[2] if save_set.labelled else key
    todays = lambda files: {k: v for k, v in files.items() if k != PIN_FILE and save_set.owns(k) and is_wanted(inside(k), include, exclude)}      # a new Exclude is no loss
    kept = game_dir(fallback, name) / "Versions" / entry["kept"] if held and entry.get("kept") and fallback else None
    first = held and not entry.get("kept")                  # it was stopped on its way straight to the NAS: nothing is kept here yet

    if kept and kept.is_dir():
        old = todays(list_files(kept, [], []))
    elif held and (mixed or is_fallback and not first):
        old = {}                                            # nothing to compare with: it goes on waiting
    else:
        old = todays(backup_files)

    more = {}

    try:
        sys.path.insert(0, str(SCRIPT_DIR)) if str(SCRIPT_DIR) not in sys.path else None
        import saveread
        gone = saveread.lost(sys.modules[__name__], game, as_here(old, source_files), source_files, held, more) if old else ""      # 16.12
    except Exception as error:
        plog.info("COMPARE  %s: not compared with the last backup (%s)", name, error.__class__.__name__)
        gone, old = "", {}

    if gone and not held and more.get("sizes") and smaller_accepted(device_name, name, more["sizes"]):
        log.info("%s: this save is much smaller than the last one (%s), as twice before when you kept it: sent without asking.", name, gone)
        gone, more = "", {}

    if held and not gone and old and not (first and is_fallback):      # first: the local backup may be older than the one it was compared with
        log.info("%s: what was missing is back in this save: it waits no longer.", name)
        note_conflict(device_name, name, None, back=True)

        if primary and reachable(primary):
            loosen_copies(game_dir(primary, name), device_name)

        return "", False, {}

    return (gone or entry.get("lost") or "it was smaller") if held or gone else "", bool(gone and is_fallback and (first or not held)), more if old else None


def holds_less_there(game_name, device_name, local_game, nas_game, nas_digest, game=None, settings=None):
    """
    16.0, the last look before this device's local backup replaces the copy on the NAS: hold_smaller compared it with the local backup from before, and that is not always the
    save that is replaced here: that one went straight to the NAS, was fetched and never backed up here, or was cut off; and an older version of the program never compared. So
    unless the record says that it was compared with this very copy ("against"), or put here on purpose ("meant"), the two are compared now. Notes it (SHRUNK), and
    stop_wrong_upload does the rest. A save that waits and has no version kept here is released here as well, when all of it is back.
    """
    entry, own, settings = load_conflicts(device_name).get(game_name) or {}, read_meta(local_game), settings or {}
    game, held = game or {"Name": game_name}, bool(shrunk(device_name, game_name))

    if held and entry.get("kept") or not held and (own.get("meant") or own.get("against") == nas_digest or waits_for_choice(entry.get("why", "")) or entry.get("keep") == "mine"):
        return

    if not game.get("HoldSmallerSave", settings.get("HoldSmallerSave", True)) or conflict_policy(game, settings) == "AlwaysLocal":
        return

    include, exclude = game.get("Include", []), list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))
    leave, more = [*(own.get("not_counted") or ()), *(read_meta(nas_game).get("not_counted") or ())], {}
    old, new = (not_in(list_files(folder / "Current", include, exclude), leave) for folder in (nas_game, local_game))

    try:
        sys.path.insert(0, str(SCRIPT_DIR)) if str(SCRIPT_DIR) not in sys.path else None
        import saveread
        gone = saveread.lost(sys.modules[__name__], game, old, new, held, more) if old and new else entry.get("lost", "")
    except Exception as error:
        plog.info("COMPARE  %s: not compared with the NAS copy (%s)", game_name, error.__class__.__name__)
        return

    if held and not gone:
        log.info("%s: what was missing is back in this save: it waits no longer.", game_name)
        note_conflict(device_name, game_name, None)
        loosen_copies(nas_game, device_name)
    elif gone and not (not held and more.get("sizes") and smaller_accepted(device_name, game_name, more["sizes"])):
        log.warning("WARNING: %s: this save is %s (%s). It is not sent before you choose: NEEDS YOU.", game_name, SHRUNK, gone)
        note_conflict(device_name, game_name, SHRUNK, lost=gone, **more)


def whole_version(versions):
    """16.0: the newest version that is a whole save of its own ({name: path}, its folder), when the backup itself was cut off; ({}, None) = none."""
    try:
        for folder in sorted((p for p in versions.iterdir() if p.is_dir() and not p.name.endswith(".partial")), key=version_time, reverse=True):
            if not is_not_whole(folder) and not is_safety_snapshot(folder) and not folder.name.endswith("__ConflictCopy"):
                return {name: path for name, path in list_files(folder, [], []).items() if name != PIN_FILE}, folder
    except OSError:
        pass

    return {}, None


def pin_the_big_one(device_name, name, version, lost_text, more):
    """16.0: the save from before the one that holds much less: it may be the only good copy, so no trimming takes it before you choose (loosen)."""
    try:
        (version / PIN_FILE).write_text(KEPT_BIG, encoding="utf-8")
    except OSError as error:
        log.warning("%s: the version %s could not be pinned (%s)", name, version.name, error)

    note_conflict(device_name, name, SHRUNK, **{"lost": lost_text, "kept": version.name, "pinned": str(version), "sizes": None, **(more or {})})


def backup_one_game(game, settings, platform, backup_root, device_name, dry_run, is_fallback=False, quiet=False, trim=True, ahead=None, by_itself=True):
    """
    by_itself (16.0): False = a save that was put here on purpose (a fetch, a restore, a choice): it may be smaller, nobody is asked (hold_smaller).
    ahead (15.9.16): the record of this backup, read a moment ago (look_ahead).
    Layout:  <backup root>/<Game>/Current          the newest save (shared by all devices)
                                  /Versions/...    older saves (named by when + who wrote them)
                                  /meta.json       who wrote Current last, when, digest
    Returns: backed_up, unchanged, skipped, missing, refused, conflict, dry_run.
    """
    name = game["Name"]
    save_set = get_save_set(game, settings, platform)

    if not quiet:
        log.info("")
        log.info("=" * 45)
        log.info("%s", said_name(name, [game]))
        log.info("=" * 45)

    if not save_set:
        if not quiet:
            log.info("SKIPPED: no save path set for %s", platform)

        return "skipped"

    source = save_set.describe()
    first_path = str(save_set.locations[0][1])

    if not save_set.exists():
        if game.get("Virtual"):
            if not quiet:
                log.info("Not on this device yet (no save folder here).")
        elif "YOUR_" in source:
            log.warning("This game's path still has a YOUR_... placeholder: %s", source)
            log.warning("Run  python savemanager.py ids  (menu M) to fill in your IDs.")
        else:
            log.warning("SOURCE MISSING: %s", source)

        return "missing"

    include = game.get("Include", [])
    exclude = list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))

    game_folder = game_dir(backup_root, name)
    current = game_folder / "Current"
    versions = game_folder / "Versions"

    log.info("Reading the game save folder...")
    source_files = save_set.files(include, exclude)
    ahead = ahead if ahead and source_files and folder_digest(source_files) == ahead["digest"] else None
    waits_for = linked_hold(device_name, name) if not is_fallback and not dry_run else ""      # 16.0

    if waits_for:
        local = get_roots(settings, platform)[1]
        log.warning("%s: %s. Not sent to the NAS now%s.", name, waits_for, ", saved in the local folder" if local and reachable(local) else "")
        return backup_one_game(game, settings, platform, local, device_name, dry_run, True, quiet, trim, by_itself=by_itself) if local and reachable(local) else "conflict"

    if not is_fallback and not dry_run:
        follow_line(game, settings, platform, device_name)  # 16.0: before anything is called "changed on both devices"

    meta = ahead or read_meta(game_folder)

    # Fast path: if this save's fingerprint matches the one recorded in meta.json,
    # nothing changed - and nothing has to be read from the (maybe slow) backup folder.
    halfway = is_fallback and (game_folder / PUSH_MARKER).exists()      # 15.9.0: the last backup to this folder did not finish

    cut_off = halfway or (not is_fallback and (game_folder / PUSH_MARKER).exists())      # 15.9.35: straight to the NAS as well; 16.9: also what another device left

    damaged = not is_fallback and known_damaged(device_name, game_folder.name)      # 15.9.12: then the files themselves are compared

    if damaged:
        _HASH_CACHE.clear()                                 # really read them: a fingerprint is remembered by size and date

    if source_files and meta.get("digest") and (ahead or reachable(current)) and not halfway and not damaged:
        if folder_digest(source_files) == meta["digest"]:
            if not quiet:
                log.info("No changes detected (checked by fingerprint)")

            if not dry_run:
                if not is_fallback and shrunk(device_name, name):      # 16.0: the save is the shared one again
                    note_conflict(device_name, name, None)

                if is_fallback and meta.get("source") and meta["source"] != source:      # 15.9.23: the same save in a new place: noted, see from_new_place
                    meta["source"] = source
                    write_json_atomic(game_folder / "meta.json", meta)

                if meta.pop("seeded", None):                # 15.9.0: by now it is this device's save as well
                    write_json_atomic(game_folder / "meta.json", meta)

                if is_fallback and not by_itself and not meta.get("meant"):      # 16.0: backed up already, and chosen now
                    meta["meant"] = True
                    write_json_atomic(game_folder / "meta.json", meta)

                if not is_fallback:
                    set_base(device_name, name, meta["digest"])
                    note_files_late(game, game_folder, source_files, meta["digest"], device_name)      # 16.12

                ensure_helpers(game, *helper_target(settings, platform, backup_root, name, device_name), first_path, platform)

            return "unchanged"

    log.info("Reading the backup folder (slow on a slow connection)...")

    if not dry_run:
        try:
            if remove_leftovers(game_folder):
                log.info("Removed temporary files left by an interrupted copy.")
        except OSError:
            pass

    if ahead:                                               # not the quick answer after all: everything from now on goes by the record of this moment
        meta = read_meta(game_folder)

    backup_files = {k: v for k, v in list_files(current, [], []).items() if save_set.owns(k)}

    if not source_files and backup_files:
        # Safety net: never wipe a backup because the source looks empty.
        log.warning("REFUSED: original save folder has no (wanted) files but the backup does.")
        log.warning("Check the path / Include / Exclude: %s", source)
        return "refused"

    if not source_files:
        log.info("Nothing to back up (no files found)")
        return "unchanged"

    before = {relative: file_hash(path) for relative, path in source_files.items()}         # 15.7.0, see check_copies
    history = place_history(name, game_folder, device_name, save_set.missing(game)) if save_set.labelled else {}      # 15.9.0
    differences = compare(source_files, backup_files)

    if not differences:
        log.info("No changes detected")

        if not dry_run:
            digest = folder_digest(source_files)

            if not is_fallback and shrunk(device_name, name):      # 16.0
                note_conflict(device_name, name, None)

            if damaged and digest == meta.get("digest"):    # 15.9.12: right again (or it could not be read when it was checked)
                damage_repaired(device_name, game_folder.name)

            # 15.9.0: it stopped between the last file and its record; or a place that was missing is back and holds what the backup has
            # 15.9.5: on the NAS as well. It was called in step here, but without its record the other device never took it
            new = False                                     # 16.0: a shared copy that nobody could take until now

            if halfway or not is_fallback and stopped_here(game_folder, device_name, meta) or meta.get("seeded") or (meta.get("not_counted") and meta.get("digest") != digest and nas_copy_complete(game_folder, {})):
                write_json_atomic(game_folder / "meta.json", dict(backup_record(name, device_name, platform, source, source_files, digest, save_set.missing(game)),
                                                                  **history, **linked_mark(game, settings, platform)))
                unlink_retry(game_folder / PUSH_MARKER, must=False)
                new = not is_fallback
            elif meta.get("digest") not in (None, digest) and record_digest(game_folder, meta["digest"]) == digest:
                write_json_atomic(game_folder / "meta.json", dict(meta, digest=digest))     # 15.7.0: the same save, today's fingerprint
                log.info("The record of this backup was brought up to date (the save is the same).")

            if not is_fallback:
                set_base(device_name, name, digest)

            if new:
                tell_others(game_folder, device_name, name, digest)

            ensure_helpers(game, *helper_target(settings, platform, backup_root, name, device_name), first_path, platform)

        return "unchanged"

    log.info("Changes detected: %d file(s)", len(differences))

    try:                                                    # 15.5.0: a backup that does not fit is not started (a half one helps nobody)
        needed, free = sum(p.stat().st_size for p in source_files.values()), shutil.disk_usage(backup_root).free
    except OSError:
        needed, free = 0, 1

    if needed and needed + BACKUP_SPARE_BYTES > free:
        log.error("NOT ENOUGH ROOM for the backup of %s: %s needed, %s free on %s. Nothing was changed there.", name, human_size(needed),
                  human_size(free), backup_root)
        return "refused"
    log.info("  Game save (this device): %s", source)
    log.info("  Backup (Current)       : %s", current)

    for diff in differences:
        log.info("  %-42s %s  (game save %s | backup %s)", diff["result"], diff["file"],
                 format_time(diff["source_time"]), format_time(diff["backup_time"]))

    # Cloud-style safety: if ANOTHER device saved newer since we last synced,
    # do not overwrite it with an older local save.
    last_device = meta.get("last_device")

    base = get_base(device_name, name)

    waits = load_conflicts(device_name).get(name) or {}
    # 16.0: this device's own name on it is no proof either when nothing here remembers that save (a new disk, State gone)
    forgot = (not is_fallback and backup_files and base is None and last_device == device_name and waits.get("keep") != "mine"
              and (conflict_policy(game, settings) == "AutoNewest" or bool(never_met(game, settings, source_files, backup_files))))

    if (not is_fallback and backup_files and meta.get("digest")
            and base != meta["digest"] and (last_device != device_name or forgot)):
        remote_newest = max(p.stat().st_mtime for p in backup_files.values())
        local_newest = max(p.stat().st_mtime for p in source_files.values())
        # This device's save is exactly what it last synced: the backup's difference is the other device's work
        # (or a restore it chose), whatever the file dates say.
        fallback = get_roots(settings, platform)[1]
        unchanged_here = same_as_base(base, folder_digest(source_files), [game_folder] + ([game_dir(fallback, name)] if fallback else []),
                                      save_set.folders())

        if unchanged_here:
            log.warning("CONFLICT: %s changed this save since this device last synced, and nothing changed here.",
                        last_device or "another device")
            log.warning("Not uploading this device's older copy. Start the game with the launch option, or use Sync all, to fetch it.")
            return "conflict"

        # 15.9.0: a newer date is no answer when both played (the watchers use this command): it waits for your choice, as after Sync all
        # 15.9.35: nor when this device never had the other one's save (a game started here for the first time: an empty save would replace 40 hours). Sync
        # refuses that as well. Not when you chose this device's save
        chosen = base is None and waits.get("keep") == "mine"
        both = not chosen and conflict_policy(game, settings) not in ("AutoNewest", "AlwaysLocal")
        further = nas_is_further(game, settings, source_files, backup_files) if both and base is None else ""      # the better reason, when the saves can be read

        if both or remote_newest > local_newest + TIME_TOLERANCE_SECONDS:
            log.warning("CONFLICT: %s wrote another%s save to the NAS (%s) and has no note of it any more (the save here: %s)." if forgot else
                        "CONFLICT: %s saved a%s version (%s) than this device (%s)." if remote_newest > local_newest + TIME_TOLERANCE_SECONDS else
                        "CONFLICT: %s changed this save as well%s (%s; this device: %s).", last_device or "another device",
                        " NEWER" if remote_newest > local_newest + TIME_TOLERANCE_SECONDS else "", format_time(remote_newest), format_time(local_newest))
            log.warning("Not overwriting it. Start the game with the launch option, or use Restore, to choose.")

            if not dry_run:                                 # 14.8.12: still kept on the NAS, under its own name
                keep_conflict_copy(game_folder, source_files, device_name, "newer, but less far" if further else "both changed")
                note_conflict(device_name, name, further or (NEVER_IN_STEP if forgot else f"both changed ({last_device or 'another device'} and this device)"))

            return "conflict"

    if (not is_fallback and backup_files and base is None and (meta.get("digest") or not (game_folder / PUSH_MARKER).exists())
            and (load_conflicts(device_name).get(name) or {}).get("keep") != "mine"):
        further = nas_is_further(game, settings, source_files, backup_files)      # 15.9.1: newer by date only

        if further:
            log.warning("CONFLICT: %s: %s. The shared copy was not changed: choose in NEEDS YOU / Sync all.", name, further)

            if not dry_run:
                keep_conflict_copy(game_folder, source_files, device_name, "newer, but less far")

                if name not in waiting_conflicts(device_name):
                    note_conflict(device_name, name, further)

            return "conflict"

    if not dry_run and from_new_place(game, settings, platform, device_name, save_set, source_files):      # 15.9.23: noted before the last backup is replaced
        log.warning("%s: the save folder is another one than at the last backup, and the save in it is not newer work on that one. It waits for your choice (NEEDS YOU).", name)
        note_conflict(device_name, name, NEW_PLACE)

    # 15.9.35: files of two moments? A backup that was cut off before it changed anything left the whole old save
    mixed = bool(backup_files) and cut_off and folder_digest(backup_files) != meta.get("digest")
    from_before, whole = whole_version(versions) if mixed else (backup_files, None)      # 16.0: half of two saves says nothing, the whole one from before it does
    less, to_pin, more = ("", False, None) if dry_run or not by_itself else hold_smaller(      # 16.0
        game, settings, platform, device_name, save_set, source_files, {k: v for k, v in from_before.items() if save_set.owns(k)}, is_fallback, meta, mixed)

    if less:
        log.warning("WARNING: %s: this save is %s (%s). It is not sent before you choose: NEEDS YOU. The one from before is kept.", name, SHRUNK, less)

        if not to_pin and (not is_fallback or less != shrunk(device_name, name).get("lost")):      # also what it is by now: it can have grown again
            note_conflict(device_name, name, SHRUNK, **{"lost": less, "sizes": None, **(more or {})})

    why = "" if is_fallback else wrong_save(name, device_name, source_files, backup_files, last_device != device_name)

    if not why and not is_fallback and not damaged and backup_files and base and base == meta.get("digest") and behind_shared(
            name, device_name, folder_digest(source_files), meta, get_roots(settings, platform)[1]):
        why = f"is {OLDER_THAN_SHARED}"                     # 14.8.20

    if why:                                                 # 14.8.12: e.g. slot00 a file here, a folder in the backup
        log.warning("CONFLICT: this save %s." if SHRUNK in why else "CONFLICT: this save is laid out differently from the backup or is not this game's: it %s.", why)
        log.warning("The shared copy was not changed. Compare both (game menu 11 / Restore) and choose.")

        if not dry_run:
            keep_conflict_copy(game_folder, source_files, device_name, why)
            note_conflict(device_name, name, "laid out differently: " + why)

        return "conflict"

    if dry_run:
        log.info("DRY RUN - nothing written")
        return "dry_run"

    if not is_fallback:                                     # 15.9.22: the other device may be sending this very game: then it is saved here, and sent later
        marker = claim_upload(game_folder, device_name, meta.get("digest"))
        local = get_roots(settings, platform)[1]

        if marker is None:
            if not local or not reachable(local):
                log.warning("Another device is sending this game to the NAS right now. Nothing was changed there: back it up again in a moment.")
                return "refused"

            log.warning("Another device is sending this game to the NAS right now: saved in the local folder, and sent at the next backup or Sync.")
            return backup_one_game(game, settings, platform, local, device_name, dry_run, True, quiet, trim, by_itself=by_itself)

    current.mkdir(parents=True, exist_ok=True)
    versions.mkdir(parents=True, exist_ok=True)

    # Tell other devices "an upload is in progress" (the same marker push_to_nas uses). It is removed only after
    # meta.json is written, so an interrupted backup stays flagged and the other device does not pull a mixed save.
    # 15.9.0: the local folder too: a backup that stopped halfway there is never sent (push_to_nas, Sync).
    marker = mark_busy(game_folder, device_name) if is_fallback else marker

    if backup_files and not mixed and not less:        # a mix says nothing about the size of the save
        old_size = sum(p.stat().st_size for p in backup_files.values())
        new_size = sum(p.stat().st_size for p in source_files.values())

        if old_size >= 64 * 1024 and new_size < old_size / 2:
            log.warning("WARNING: this save is much smaller than the last backup (%s now, %s before). If the game lost "
                        "progress, the previous save is in Versions (Restore, menu E).", human_size(new_size),
                        human_size(old_size))
        elif new_size >= 50 * 1024 * 1024 and new_size > old_size * 10:     # 14.8.8
            log.warning("WARNING: this save is suddenly much bigger than the last backup (%s now, %s before). Screenshots, "
                        "logs or a crash dump in the save folder? See  testrules \"%s\"  for files to leave out.",
                        human_size(new_size), human_size(old_size), name)

    # 1. Snapshot the old Current into Versions, named by who wrote it.
    if backup_files:
        author = safe_name(last_device) if last_device else "unknown"
        author += f"__{HALF_VERSION}" if mixed else ""      # the save from before that backup is a version of its own already
        stamp = make_stamp(author)

        while (versions / stamp).exists() or (versions / (stamp + ".partial")).exists():      # .partial: cut off this very second
            time.sleep(1)
            stamp = make_stamp(author)

        copy_folder(current, versions / (stamp + ".partial"))      # 15.9.35: a version is there whole or not at all
        rename_version(versions / (stamp + ".partial"), versions / stamp)
        log.info("Version snapshot created: %s", stamp)

        if to_pin:                                          # 16.0: noted before the last backup is replaced
            pin_the_big_one(device_name, name, whole or versions / stamp, less, more)

        if mixed:
            log.info("The last backup here was cut off. It is made again now; what it left is kept, marked as not whole.")

        if last_device and last_device != device_name:
            log.warning("This replaced a save written by %s (kept in Versions).", last_device)
    else:
        log.info("Initial backup - no previous Current backup exists")

    # 2. Update Current to match the original (the "/MIR" part).
    first = remove_first(current, [d["file"] for d in differences if d["result"] == R_REMOVE], source_files)      # 15.9.32

    for number, diff in enumerate(differences, start=1):
        relative = diff["file"]
        target = current / relative

        if len(differences) > 4:
            log.info("  copying %d of %d: %s", number, len(differences), relative)

        if diff["result"] == R_REMOVE and relative in first:
            pass                                            # what is there now is the new file, or a folder of that name
        elif diff["result"] == R_REMOVE:
            try:
                target.unlink()
            except (FileNotFoundError, NotADirectoryError):
                pass                                        # 14.8.12: already gone with a folder that became a file
        else:
            make_room(target, current)                      # 14.8.12: the old layout is in Versions already
            copy_atomic(source_files[relative], target)    # temp name then rename (copy2 keeps modified time)

    remove_empty_folders(current)
    right_capitals(current, [d["file"] for d in differences if d["result"] == R_NEW])      # 15.9.32
    held = check_copies(name, source_files, current, before, [d["file"] for d in differences if d["result"] != R_REMOVE])

    # 3. meta.json + Save Information.txt
    digest = digest_of(held)
    history = dict(history, of_fetch=True) if is_fallback and digest == get_base(device_name, name) else history      # 15.9.23: in step already, so it was fetched

    if not by_itself:                                       # 16.0, for holds_less_there: put here on purpose, or compared with the save that is on the NAS (also one after the other)
        history = dict(history, meant=True)
    elif is_fallback and more is not None and not less and not mixed:
        compared = meta.get("digest") if meta.get("digest") == base else meta.get("against")
        history = dict(history, against=compared) if compared else history

    note_files(game, game_folder, source_files, held, digest)      # 16.12: before the record
    write_json_atomic(game_folder / "meta.json", dict(backup_record(name, device_name, platform, source, source_files, digest, save_set.missing(game)),
                                                      **history, **linked_mark(game, settings, platform)))
    unlink_retry(marker, must=False)                       # the backup is complete: other devices may use it

    if damaged:
        damage_repaired(device_name, game_folder.name)

    if not is_fallback:
        set_base(device_name, name, digest)
        note_conflict(device_name, name, None)              # 14.8.12: settled
        tell_others(game_folder, device_name, name, digest)      # 16.0

    write_info(game, source, current, differences, game_folder, device_name)
    ensure_helpers(game, *helper_target(settings, platform, backup_root, name, device_name), first_path, platform)

    # 4. Trim old versions.
    if trim:
        trim_versions(versions, int(game.get("VersionCount") or settings.get("VersionCount", DEFAULT_VERSION_COUNT)),
                      int(settings.get("VersionThinAfterDays", 30)), version_days(game, settings))

    log.info("Backup complete - files updated")
    return "backed_up"


# ---------------------------------------------------------------- 16.12: what is in a large backup, next to its record
FILES_NOTE = "save-files.json"      # in the game's backup folder: {"format", "digest" (of meta.json then), "files": {name: [fingerprint, size]}, "progress": the files that say how far the game is, or None}
NOTE_FROM = 8, 4 * 1024 * 1024      # a save with so many files or so many bytes gets one; a smaller one is read as quickly as the note


def note_files(game, game_folder, files, hashes, digest):
    """
    Writes FILES_NOTE after a backup. It is a file of its own and not a part of meta.json: every look reads the records of all games, and a note that comes late must never put an old
    record over a new one. It counts only while it fits the record (files_noted), so an older program, or a stop between the two, does no harm. True = written. Never an error.
    """
    try:
        sizes = {name: path.stat().st_size for name, path in files.items()}

        if len(sizes) < NOTE_FROM[0] and sum(sizes.values()) < NOTE_FROM[1] or digest_of(hashes) != digest or set(hashes) != set(sizes):
            return False

        try:
            progress = own_part("saveread").opened(sys.modules[__name__], game, files)
        except Exception as error:
            plog.info("FILES    %s: not known which files say how far it is (%s)", game["Name"], error.__class__.__name__)
            progress = None

        write_json_atomic(Path(game_folder) / FILES_NOTE, {"format": 1, "digest": digest, "progress": progress, "files": {name: [hashes[name], sizes[name]] for name in sorted(hashes)}})
        return True
    except OSError as error:
        plog.info("FILES    %s: the list of its files was not written (%s)", game["Name"], error)
        return False


def note_files_late(game, game_folder, files, digest, device_name):
    """A backup on the NAS from before 16.12, or from a device that is not there yet: once for each save, known by a note here, so that nothing is asked."""
    done, place = {}, state_path("files-noted.json", device_name)

    try:
        done = json.loads(place.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass

    done = done if isinstance(done, dict) else {}

    if done.get(game["Name"]) != digest and note_files(game, game_folder, files, {name: file_hash(path) for name, path in files.items()}, digest):
        write_json_atomic(place, dict(done, **{game["Name"]: digest}), ensure_ascii=False)


def files_noted(game_folder, meta):
    """({name: (fingerprint, size)}, the files that say how far the game is or None) of the save in Current, without reading it; ({}, None) = not known. Only to show something: whatever
    replaces a save reads the files themselves (nas_copy_complete, and the token of solving.choose)."""
    try:
        note = json.loads((Path(game_folder) / FILES_NOTE).read_text(encoding="utf-8"))
        files = {name: (str(sha), int(size)) for name, (sha, size) in note["files"].items()}

        if note["format"] == 1 and meta.get("digest") == note["digest"] == digest_of({name: sha for name, (sha, _) in files.items()}) and not (Path(game_folder) / PUSH_MARKER).exists():
            return files, None if note.get("progress") is None else set(note["progress"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass

    return {}, None


def as_here(files, here):
    """16.12: the same save, but a file that is the same on this device is read here and not from the NAS. For two saves whose fingerprints are known by now (file_hash)."""
    return {name: here[name] if name in here and not files_differ(here[name], path) else path for name, path in files.items()}


def not_in(files, folders):
    """These files without the ones in these top folders."""
    return {name: path for name, path in files.items() if "/" not in name or name.split("/", 1)[0] not in folders} if folders else files


def place_history(name, game_folder, device_name, missing):
    """
    15.9.0, before a backup changes Current: what the new record must remember about the places of a game with more than one:
      gone      the missing ones that were here before (see places_gone)
      returned  {place: fingerprint} of the ones that are back: what was known of them when they went. If the NAS has something else by
                now, another device played there meanwhile, and the place that came back must not go over it unasked (place_came_back).
    """
    before, current = read_meta(game_folder), Path(game_folder) / "Current"

    if before.get("seeded") or before.get("last_device") != device_name:
        return {}

    gone = places_known(before, current, missing)
    returned = dict(before.get("returned") or {}) if before.get("digest") != get_base(device_name, name) else {}

    for label in before.get("not_counted") or ():
        if label not in missing:
            returned[label] = place_digest(current, label)

    return {key: value for key, value in (("gone", gone), ("returned", returned)) if value}


def place_digest(current, label):
    return folder_digest(list_files(Path(current) / label, [], []))


def place_came_back(game_name, device_name, local_game, nas_game):
    """15.9.0: True = not sent: a place that was missing here holds something else than the NAS got meanwhile. Remembered for NEEDS YOU."""
    returned = read_meta(local_game).get("returned")

    if not returned or (load_conflicts(device_name).get(game_name) or {}).get("keep") == "mine":
        return False

    other = [label for label, was in returned.items() if (nas_game / "Current" / label).is_dir() and
             place_digest(nas_game / "Current", label) not in (was, place_digest(local_game / "Current", label))]

    if not other:
        return False

    log.warning("CONFLICT: %s: %s was not here for a while, and the shared copy got another one meanwhile. Not sent: choose in NEEDS YOU.",
                game_name, ", ".join(other))
    note_conflict(device_name, game_name, PLACE_CAME_BACK)
    return True


def backup_record(name, device_name, platform, source, source_files, digest, not_counted):
    """What goes into meta.json next to Current. not_counted (15.9.0): the folders in Current that the fingerprint leaves out, because
    this device does not have that place of the save. Versions before 15.9.0 do not know it and go on calling such a copy "cut off"."""
    newest = max(p.stat().st_mtime for p in source_files.values())
    return {
        **({"not_counted": not_counted} if not_counted else {}),
        "game": name,
        "last_device": device_name,
        "platform": platform,
        "source": source,
        "last_backup": datetime.now().isoformat(timespec="milliseconds"),
        "newest_save_time": datetime.fromtimestamp(newest).isoformat(timespec="milliseconds"),
        "file_count": len(source_files),
        "digest": digest,
    }


def write_info(game, source, current, differences, game_folder, device_name):
    lines = ["=" * 40, f"Game : {game['Name']}", "=" * 40, "",
             f"Original Save Location (on {device_name}): {source}",
             f"Backup Location: {current}",
             f"Last Successful Backup: {datetime.now()}",
             f"Backed up by: {device_name}", "",
             "=" * 40, f"Changes During {game['Name']} Backup", "=" * 40,
             f"{'File':<45} {'Game save':<15} {'Backup':<15} What happened"]

    for diff in differences:
        lines.append(f"{diff['file']:<45} {format_time(diff['source_time']):<15} "
                     f"{format_time(diff['backup_time']):<15} {diff['result']}")

    lines.append("")
    lines.append("Restore: use the 'Restore' launcher in this folder, or  python savemanager.py restore")

    with open(game_folder / "Save Information.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


# ----------------------------------------------------------------------
# Finding / choosing games
# ----------------------------------------------------------------------
SWITCH_ID = re.compile(r"(?<![0-9A-Fa-f])(0[14][0-9A-Fa-f]{14})(?![0-9A-Fa-f])")
_SWITCH_NAMES = None


def switch_game_folders():
    """15.3.0: the game folders the Switch emulators of this device list (their qt-config.ini, Paths\\gamedirs).
    GSM_SWITCH_GAMES (folders split by the path separator) replaces them; empty = none (the tests)."""
    if os.environ.get("GSM_SWITCH_GAMES") is not None:
        return [Path(p) for p in os.environ["GSM_SWITCH_GAMES"].split(os.pathsep) if p]

    homes = [Path(os.environ["APPDATA"])] if os.environ.get("APPDATA") else []
    homes += [Path.home() / ".config", Path.home() / ".local" / "share"]
    folders = []

    for home in homes:
        for ini in list(home.glob("*/config/qt-config.ini")) + list(home.glob("*/qt-config.ini")):
            try:
                text = ini.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue

            for match in re.finditer(r"^Paths\\gamedirs\\\d+\\path=(.+)$", text, re.M):
                path = Path(match.group(1).strip())

                if path.is_absolute() and path not in folders and path.is_dir():
                    folders.append(path)

    return folders


def rom_title(text):
    """'Kirby and the Forgotten Land [01004D300C5AE000].xci' -> 'Kirby and the Forgotten Land'."""
    name = re.split(r"[\[\(]", str(text), maxsplit=1)[0]
    name = re.sub(r"\.(nsp|xci|nsz|xcz|nup|nca|zip|rar|7z)$", "", name, flags=re.I)
    name = re.sub(r"\b(ver\s*[\d.]+|v\d+(\.\d+)*)\b", "", name, flags=re.I)
    return re.sub(r"\s+", " ", name).strip(" -_.")


def switch_names():
    """15.3.0: {title ID: name} read from the ROM files' names in the emulators' game folders (an update's file names its game too).
    Kept a day in State/switch-names.json; only shown and searched, never used as a folder name."""
    global _SWITCH_NAMES

    if _SWITCH_NAMES is not None:
        return _SWITCH_NAMES

    cache = state_path("switch-names.json")

    try:
        data = json.loads(cache.read_text(encoding="utf-8"))

        if time.time() - float(data.get("made", 0)) < 86400 or ONLY_LOOK["on"]:
            _SWITCH_NAMES = data.get("names", {})
            return _SWITCH_NAMES
    except (OSError, ValueError):
        pass

    if ONLY_LOOK["on"]:
        return {}

    names, updates, started = {}, {}, time.time()

    for folder in switch_game_folders():
        depth = len(folder.parts)

        for here, dirs, files in os.walk(folder):
            if len(Path(here).parts) - depth >= 3 or time.time() - started > 10:
                dirs[:] = []

            for entry in files + dirs:
                for match in SWITCH_ID.finditer(entry):
                    title_id, title = match.group(1).upper(), rom_title(entry)

                    if title and title_id.endswith("800"):
                        updates.setdefault(title_id[:-3] + "000", title)
                    elif title:
                        names.setdefault(title_id, title)

    for title_id, title in updates.items():
        names.setdefault(title_id, title)

    _SWITCH_NAMES = names

    try:
        write_json_atomic(cache, {"made": time.time(), "names": names})
    except Exception:
        passed_over("the names of Switch games were not kept")

    return names


def game_ids():
    """15.4.0: gameids.py (which game an ID is, every system in one place)."""
    if str(SCRIPT_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPT_DIR))

    import gameids
    return gameids


def also_known(game):
    """The name of a game that is still called by its ID, or "". Only shown and searched: renaming the game itself would leave its
    backups (and the other device) behind. 15.3.0: from the ROM files too; 15.4.0: PS2, PS1 and GameCube saves too (gameids.py)."""
    try:
        ids = game_ids()
        system, code = ids.id_of(game)

        if not code:
            return ""

        return ids.name_of(sys.modules[__name__], code)[0] or (switch_names().get(code, "") if system == "switch" else "")
    except Exception:
        return ""


def shown_name(game):
    """15.4.0: 'Dead Cells' for 'Switch - 0100646009FBE000', else the game's own name (short lists: the watcher's icon)."""
    return also_known(game) or game["Name"]


def name_shown(name, games=()):
    """15.9.36 (TODO 361): shown_name for a name alone, as the lists of waiting saves hold it. games: the entries (a PS2 or GameCube code needs its entry)."""
    return shown_name(next((g for g in games if g.get("Name") == name), None) or {"Name": name, "SwitchTitleID": name[9:] if re.fullmatch(r"Switch - 0[14]00[0-9A-F]{12}", name) else ""})


def said_name(name, games=()):
    """16.1: 'Zelda Ocarina of Time (Switch 2)  [Switch - 0400486024DEC000]' where Sync all and a backup name a game: the name you know first, then its folder's."""
    shown = name_shown(name, games)
    return name if shown == name else f"{shown}  [{name}]"


def named_ids(text, games=()):
    """16.1: a sentence in which Switch games are called by their number, with their names instead (the watcher's icon and its status; the log keeps the numbers)."""
    return re.sub(r"Switch - 0[14]00[0-9A-F]{12}", lambda found: name_shown(found.group(0), games), str(text))


def find_games(games, query):
    """Exact name, then 'contains', then spelling-tolerant (per word), then whole-name."""
    wanted = query.strip().lower()

    exact = [g for g in games if g["Name"].lower() == wanted]

    if exact:
        return exact[:1]

    contains = [g for g in games if wanted in f"{g['Name']} {also_known(g)}".lower()]

    if contains:
        return contains

    results = []

    for game in games:
        for word in re.findall(r"[a-z0-9]+", f"{game['Name']} {also_known(game)}".lower()):
            if difflib.SequenceMatcher(None, wanted, word).ratio() >= 0.7:
                results.append(game)
                break

    if results:
        return results

    names = [g["Name"].lower() for g in games]
    close = difflib.get_close_matches(wanted, names, n=5, cutoff=0.5)

    return [g for g in games if g["Name"].lower() in close]


def choose_game(games, query=None):
    """Asks for a (partial) name and lets you pick if several match. Returns a game or None."""
    if not query:
        query = ask("Game name (or part of it): ")

    if not query.strip():
        return None

    matches = find_games(games, query)

    if not matches:
        print(f"No game matched: {query}")
        return None

    if len(matches) == 1:
        return matches[0]

    print()

    for number, game in enumerate(matches, start=1):
        print(f"  {number}. {game['Name']}" + (f"   ({also_known(game)})" if also_known(game) else ""))

    print("  0. Cancel")
    choice = ask("Select: ").strip()

    if choice.isdigit() and 1 <= int(choice) <= len(matches):
        return matches[int(choice) - 1]

    return None


# ----------------------------------------------------------------------
# Restore
# ----------------------------------------------------------------------
def look_at_files(folder):
    """16.0: ({relative name: Path} of the save files, their size, how many, the date of the newest, pinned?) of a backup or version, with one question for each folder: the listing
    has size and date with it. The program's own note of a pinned version is no save file. Raises OSError when it cannot be read."""
    files, size, count, newest, pinned, folders = {}, 0, 0, None, False, [("", Path(folder))]

    while folders:
        above, here = folders.pop()

        try:
            with os.scandir(here) as listing:
                entries = list(listing)
        except PermissionError:
            continue

        for entry in entries:
            relative = above + entry.name

            if entry.is_dir(follow_symlinks=False):
                folders.append((relative + "/", entry.path))
            elif relative == PIN_FILE:
                pinned = True
            elif entry.is_file():
                stat = entry.stat()
                size, count, newest = size + stat.st_size, count + 1, max(newest or 0, stat.st_mtime)

                if relative not in EMULATOR_RECORDS and not entry.name.endswith(COPY_TEMP):      # as list_files does
                    files[relative] = Path(folder) / relative

    return files, size, count, newest, pinned


def read_last_backup(device_folder):
    try:
        with open(device_folder / "meta.json", "r", encoding="utf-8") as f:
            return datetime.fromisoformat(json.load(f)["last_backup"]).timestamp()
    except (OSError, KeyError, ValueError):
        return None


def add_point(points, where, device, kind, name, path, taken):
    key = (device, kind, name)

    if key in points:
        return

    try:
        files, size, count, newest, _ = look_at_files(path)     # 16.0: the note of a pinned version is no save: it made that one look newer
    except OSError:
        return

    if count == 0:
        return

    points[key] = {"device": device, "kind": kind, "name": name, "path": path,
                   "where": where, "count": count, "size": size, "near": path, "found": files, "files": count, "newest": newest,
                   "saved": newest, "taken": taken}


def version_device(name):
    """Who wrote a version? New names look like 2026-10-18__14-56-58__PC[__PreRestore]."""
    parts = name.split("__")

    if len(parts) >= 3 and not parts[2].isdigit() and parts[2] != "PreRestore":
        return parts[2]

    return None


def add_device_points(points, where, default_device, folder, device_from_meta=False):
    """Adds <folder>/Current and every <folder>/Versions/* as restore points."""
    current = folder / "Current"

    if current.exists():
        device = default_device

        if device_from_meta:
            device = read_meta(folder).get("last_device") or default_device

        add_point(points, where, device, "Current", "Current", current, read_last_backup(folder))

    versions = folder / "Versions"

    if versions.exists():
        for version in versions.iterdir():
            if not version.is_dir() or version.name.endswith(".partial"):
                continue

            kind = "Pre-restore" if "PreRestore" in version.name else "NOT WHOLE" if is_not_whole(version) else "Version"
            device = version_device(version.name) or default_device
            add_point(points, where, device, kind, version.name, version, version_time(version))


def collect_restore_points(game, roots):
    """Every Current / Version, in every reachable backup folder."""
    points = {}

    for where, root in roots:
        game_folder = game_dir(root, game["Name"])

        if not game_folder.exists():
            continue

        # Current layout (same as your v12 layout): <Game>/Current + <Game>/Versions
        add_device_points(points, where, "v12 backup", game_folder, device_from_meta=True)

        # Short-lived test layout: <Game>/<Device>/Current
        for sub in sorted(game_folder.iterdir()):
            if sub.is_dir() and sub.name not in ("Current", "Versions") and (sub / "Current").exists():
                add_device_points(points, where, f"{sub.name} (old layout)", sub)

    found = list(points.values())
    found.sort(key=lambda p: p["saved"] or 0, reverse=True)
    return found


def compare_lines(game, left, right, titles, about=None):
    """15.5.0: two copies of a save next to each other (saveread.side_by_side), as lines. [] when that cannot be done: it only helps
    you choose and never stops a restore or a choice."""
    try:
        import saveread
        return saveread.side_by_side(sys.modules[__name__], left, right, titles, game, about=about)
    except Exception as error:
        plog.info("COMPARE  %s: not shown (%s: %s)", game.get("Name"), error.__class__.__name__, error)
        return []


def compare_short(game, left, right, titles, seconds, kept=None):
    """16.0: the comparison in at most six lines for a question that pops up (saveread.compare_short), with an empty line behind it, or "": it could not be
    read, or not within `seconds`. The question never waits longer for it."""
    try:
        sys.path.insert(0, str(SCRIPT_DIR))
        import saveread
        done, lines = run_with_timeout(lambda: saveread.compare_short(sys.modules[__name__], game, left, right, titles, kept=kept), seconds)
    except Exception as error:
        plog.info("COMPARE  %s: not shown (%s: %s)", game.get("Name"), error.__class__.__name__, error)
        return ""

    lines = [re.sub("[<>&]", " ", line) for line in lines or []]      # the pop-up of the Deck can take these for formatting
    return "\n".join(lines) + "\n\n" if done and lines else ""


def about_shared(game_folder):
    """16.0: who made the save in this backup folder and when, as saveread.compare_data wants it (about)."""
    meta = read_meta(Path(game_folder))
    return {"device": meta.get("last_device"), "saved": backup_time({"last_backup": meta.get("newest_save_time")}), "backed_up": backup_time(meta)}


def furthest_side(game, local_files, remote_files, game_folder, device, behind=False, keep=None):
    """
    15.9.0, ConflictPolicy Furthest: ("mine" | "nas" | None, a sentence for the screen and the log). None = ask, as the policy Ask does.
    Only reads (saveread.settles). behind: the save here did not change, it is an older one; then only the NAS copy can be the further one,
    because a further save here means that somebody went back on purpose. keep (16.0): a dict that gets what was read, for compare_short.
    """
    try:
        sys.path.insert(0, str(SCRIPT_DIR))
        import saveread

        if nas_copy_complete(game_folder, remote_files):
            with own_part("solving").reading_room() as room:      # 16.11: a memory card that is a folder has a hundred small files, each read more than once
                near = as_here(remote_files, local_files)   # 16.12: their fingerprints are known since nas_copy_complete
                apart = {n: p for n, p in near.items() if p is remote_files[n]}
                near.update(own_part("solving").nearby(sys.modules[__name__], apart, room) if any(n.endswith("icon.sys") for n in remote_files) else {})
                side, why = saveread.settles(sys.modules[__name__], game, local_files, near, keep)

            unseen = sorted(set(list_files(Path(game_folder) / "Current", [], [])) - set(remote_files)) if side == "mine" else []

            if unseen:                                      # the next backup would take it off the NAS, and then off the other device
                side, why = None, f"{unseen[0]} is only on the NAS: the Include / Exclude rules of this device leave it out"
        else:
            side, why = None, "the copy on the NAS does not match its record"
    except Exception as error:
        side, why = None, f"the saves could not be compared ({error.__class__.__name__})"

    if behind and side == "mine":
        side, why = None, f"this device's save is the older one, and yet it is further ({why})"

    if side is None:
        return None, f"Not certain which save is further: {why}."

    return side, f"{'The save from ' + str(device) if side == 'nas' else 'The save of this device'} is further and is used: {why}. The other one is kept in Versions."


def nas_is_further(game, settings, local_files, remote_files):
    """
    15.9.1: this device never had this game in step with the NAS, and its save is newer by date. That made it the shared one, also a save of
    1 hour on a new device over one of 21 hours (which went into Versions). Returns why the one on the NAS may not be replaced before you
    choose, or "": nothing in it is further, or it cannot be read (then the date decides, as before). Only reads.
    Not with ConflictPolicy AutoNewest (the newest wins) and AlwaysLocal.
    """
    if conflict_policy(game, settings) in ("AutoNewest", "AlwaysLocal"):
        return ""

    try:
        import saveread
        further = saveread.further_there(sys.modules[__name__], game, local_files, remote_files)
    except Exception as error:
        plog.info("COMPARE  %s: progress not read (%s)", game.get("Name"), error.__class__.__name__)
        return ""

    return f"{NEVER_IN_STEP}, and the save on the NAS is {further}" if further else ""


def never_met(game, settings, local_files, remote_files):
    """
    16.0: this device has no note of a save it had in common with the NAS (a game that was never in step from here, a new disk, State gone), and the two
    differ: why it waits for your choice, or "" when ConflictPolicy AutoNewest or AlwaysLocal decides, or when the save here can be read and is further in
    everything. A newer date alone is no answer: a game that was started anew before the first fetch went over 40 hours, also over this device's own.
    """
    if conflict_policy(game, settings) in ("AutoNewest", "AlwaysLocal"):
        return ""

    try:
        import saveread
        why = nas_is_further(game, settings, local_files, remote_files)
        return why or ("" if saveread.further_here(sys.modules[__name__], game, local_files, remote_files) else NEVER_IN_STEP)
    except Exception as error:
        plog.info("COMPARE  %s: progress not read (%s)", game.get("Name"), error.__class__.__name__)
        return NEVER_IN_STEP


def push_game(game, settings, local_game, nas_game, device_name):
    """
    15.9.1: push_to_nas, but the first upload of a device (or of one that lost its State folder, whose own save is on the NAS) never goes over
    a save that is further: that waits in NEEDS YOU.
    """
    name, shared, by_date = game["Name"], read_meta(nas_game), False

    if (get_base(device_name, name) is None and shared.get("digest") not in (None, read_meta(local_game).get("digest"))
            and not (nas_game / PUSH_MARKER).exists() and (load_conflicts(device_name).get(name) or {}).get("keep") != "mine"):
        both = list_files(local_game / "Current", [], []), list_files(nas_game / "Current", [], [])
        why = nas_is_further(game, settings, *both)
        by_date = not why and shared.get("last_device") == device_name and not never_met(game, settings, *both)      # 16.0

        if why:
            log.warning("CONFLICT: %s: %s. Not uploaded: choose in NEEDS YOU / Sync all.", name, why)

            if name not in waiting_conflicts(device_name):
                note_conflict(device_name, name, why)

            return "nas_changed"

    return push_to_nas(name, local_game, nas_game, device_name, by_date, game, settings)


def note_refused(game, settings, platform, device_name, primary, status):
    """15.9.0: both changed was only in the log. 16.0: also for a group, and for a save that was never in step from here (never_met)."""
    name = game["Name"]

    if status != "nas_changed" or name in waiting_conflicts(device_name):
        return

    try:
        state, details = analyze_for_pull(game, settings, platform, device_name, primary)

        if state == "conflict":
            note_conflict(device_name, name, details.get("further") or "changed on both devices")
    except Exception:
        log.exception("%s: could not compare the save with the NAS copy", name)


READING = "Reading the versions ..."                        # 16.0: many versions on a slow NAS take seconds, and nothing was on the screen meanwhile


def how_far(game, points, settings, device_name):
    """15.5.0: {number of the restore point: 'Hearts 11, Place ...'} for what can be read within a few seconds. 16.0: a version that was read before is not read again (progress_of)."""
    try:
        saveread = own_part("saveread")
        return {number: text for number, kept in progress_of(game, points, settings, device_name).items() for text in [saveread.far_text(sys.modules[__name__], kept)] if text}
    except Exception as error:
        plog.info("COMPARE  %s: progress not read (%s)", game.get("Name"), error.__class__.__name__)
        return {}


def print_points(points, far=None):
    print()
    print(f"{'#':>3}  {'Device':<12} {'Type':<12} {'Newest save file':<17} {'Backed up':<17} {'Files':>5} {'Size':>9}  Where")

    for number, p in enumerate(points, start=1):
        print(f"{number:>3}  {p['device']:<12} {p['kind']:<12} {format_time(p['saved']):<17} "
              f"{format_time(p['taken']):<17} {p['count']:>5} {human_size(p['size']):>9}  {p['where']}")

        if far and number - 1 in far:                       # 15.5.0: what the save itself says
            print(f"       how far: {far[number - 1]}")


def describe_restore(restore_files, dest_files):
    changes = []

    for relative, rp in sorted(restore_files.items()):
        dp = dest_files.get(relative)
        r_stat = rp.stat()

        if dp is None:
            changes.append({"action": "ADD", "file": relative, "restore": r_stat,
                            "current": None, "note": ""})
            continue

        if not files_differ(rp, dp):
            continue

        d_stat = dp.stat()
        gap = r_stat.st_mtime - d_stat.st_mtime

        if abs(gap) <= TIME_TOLERANCE_SECONDS:
            note = "same time"
        elif gap > 0:
            note = "backup is NEWER"
        else:
            note = "game save is NEWER"

        changes.append({"action": "REPLACE", "file": relative, "restore": r_stat,
                        "current": d_stat, "note": note})

    for relative, dp in sorted(dest_files.items()):
        if relative not in restore_files:
            changes.append({"action": "REMOVE", "file": relative, "restore": None,
                            "current": dp.stat(), "note": ""})

    return changes


BACKUP_SPARE_BYTES = 20 * 1024 * 1024      # 15.5.0: and after a backup
RESTORE_SPARE_BYTES = 50 * 1024 * 1024     # 14.8.8: room left over after a restore


FETCH_FOLDER = "gsm-fetch-"      # 15.9.5: <this><6 signs>.gsm-part next to a save folder: a fetch or restore on its way


def fetch_folder(home):
    """A new empty folder for the files on their way to this save place: beside it (the same drive, so that they can be renamed into place)."""
    beside = Path(home).parent

    while not beside.is_dir() and beside.parent != beside:
        beside = beside.parent

    for base in (beside, Path(home), state_path("")):
        try:
            if base.is_dir():
                for old in base.glob(FETCH_FOLDER + "*" + COPY_TEMP):      # one that a power cut left behind
                    if re.fullmatch(re.escape(FETCH_FOLDER) + "[0-9a-f]{6}" + re.escape(COPY_TEMP), old.name) and time.time() - old.stat().st_mtime > 86400:
                        shutil.rmtree(old, ignore_errors=True)

                folder = base / f"{FETCH_FOLDER}{os.urandom(3).hex()}{COPY_TEMP}"
                folder.mkdir()
                return folder
        except OSError:                                     # not allowed to write there
            continue

    raise OSError(f"no room for the files on their way to {home}")


def bring_here(wanted, save_set):
    """
    15.9.5: [(file, where it goes, its copy here)] of a fetch or restore, all of it on this device before anything of the game changes. File by
    file straight from the NAS left a part of the new save between the old one when the NAS went away. Raises OSError with nothing changed.
    """
    folders, ready, pairs = {}, [], []

    try:
        for number, (name, source, target) in enumerate(wanted):
            home = next((base for _, base in save_set.locations if base == target or base in target.parents), target)

            if home not in folders:
                folders[home] = fetch_folder(home)

            copy = folders[home] / f"{number}{COPY_TEMP}"
            pairs.append((source, copy))
            ready.append((name, target, copy))

        several_at_a_time(lambda pair: copy_whole(*pair), pairs)      # 16.12
    except BaseException:
        for folder in folders.values():
            shutil.rmtree(folder, ignore_errors=True)

        raise

    return ready, list(folders.values())


def put_in_place(copy, target):
    """The second half: a rename. A save folder that is a drive or a link of its own needs one more copy."""
    target.parent.mkdir(parents=True, exist_ok=True)
    locked = target.is_file() and not target.stat().st_mode & 0o200      # 15.9.27: read-only here: the new one is read-only again

    try:
        replace_retry(copy, target)
    except OSError:
        copy_atomic(copy, target)

    if locked:
        try:
            os.chmod(target, target.stat().st_mode & ~0o222)
        except OSError:
            pass


GAME_OPENED = {"ask": None}      # 15.9.36: the watcher's own question "was a game started just now?", asked right before the files of a save are replaced. Set by solving.watch_games only


def game_opened():
    """What was started just now, or None. Only while the watcher fetches (it sets the question); one that cannot be answered counts as yes."""
    try:
        return GAME_OPENED["ask"]() if GAME_OPENED["ask"] else None
    except Exception as error:
        return f"something ({error})"


def held_open(paths):
    """
    15.9.27: the first of these files that another program holds open, or None. Windows refuses to rename such a file (also to its own name, which changes
    nothing); a fetch or restore then stopped between two files and left half of each save. Elsewhere an open file can be replaced.
    """
    if os.name != "nt":
        return None

    for path in paths:
        for attempt in range(3):
            try:
                os.rename(path, path)
                break
            except PermissionError:
                if attempt == 2:
                    return path

                time.sleep(0.5)
            except OSError:
                break                                       # not there: nothing to replace

    return None


def put_back(new_files, new_folders, kept, old_files):
    """
    15.9.27: a fetch or restore that failed between two files (no power cut) is undone from the safety copy, so the save is not half of each. new_files and
    new_folders: what was not there before; they go again (a folder only when it is empty). kept is None when there was no save here: then that is all.
    True when the save is the one from before.
    """
    try:
        for target in new_files:
            if file_stamp(target):                          # 15.9.32: not one that is still the old folder, or below what is still the old file
                unlink_retry(target)

        for folder in sorted(new_folders, key=lambda p: len(p.parts), reverse=True):
            try:
                folder.rmdir()
            except OSError:
                pass                                        # not made, or something else is in it

        for name, path in old_files.items():
            if not path.is_file() or not same_copy(kept / name, path):
                copy_atomic(kept / name, path.resolve() if path.is_symlink() else path)

        return True
    except OSError as error:
        log.warning("The save from before could not be put back (%s). %s", error, f"It is whole in {kept}." if kept else "There was none: a part of the new one is here.")
        return False


def file_stamp(path):
    """[size, time] of a file, None when it is not there (a folder of that name is no file: 15.9.32)."""
    try:
        seen = Path(path).stat()
        return None if stat.S_ISDIR(seen.st_mode) else [seen.st_size, seen.st_mtime]
    except (FileNotFoundError, NotADirectoryError):
        return None


def same_stamp(one, other):
    return one == other or bool(one and other) and one[0] == other[0] and abs(one[1] - other[1]) <= TIME_TOLERANCE_SECONDS


def note_half_way(device_name, name, ready, removes, by_hand, shared_meta, newer, source=None):
    """
    15.9.18 (TODO 337): written when all files of a fetch or restore are on this device and before the first is put in place. A power cut between two of
    them left a save that is part old, part new. With this note the next start finishes it (finish_half_way).
    """
    note = state_path(f"halfway-{safe_name(name)}.json", device_name)
    places = [[str(copy), str(target.resolve() if target.is_symlink() else target)] for _, target, copy in ready]
    write_json_atomic(note, {"game": name, "when": datetime.now().isoformat(timespec="seconds"), "by_hand": by_hand, "shared": shared_meta, "newer": newer, "source": source,
                             "files": [[copy, target, file_stamp(target), file_stamp(copy)] for copy, target in places],
                             "remove": [[str(path), file_stamp(path)] for path in removes]}, ensure_ascii=False)
    return note


def room_in_save(save_set, target):
    """14.8.12: a folder that must become a file, or the reverse, before a file is put in place in a save."""
    home = next((base for _, base in save_set.locations if base == target or base in target.parents), None)

    if home is not None:
        make_room(target, home)


def capitals_in_save(save_set, targets):
    """15.9.32: right_capitals for files just put in place in a save: with the old capitals of a folder this device sent its save back under a name that the Deck's game does not open."""
    for _, base in save_set.locations:
        try:
            right_capitals(base, [target.relative_to(base).as_posix() for target in targets if base in target.parents])
        except OSError as error:
            log.info("  (a folder keeps its old capitals: %s)", error)


def left_out_in_the_way(target_of, names, counted):
    """
    15.9.32: files in a save that the Include / Exclude rules leave out (not in counted: {name: path}), but that go when these names are put in place: they lie in a folder that
    becomes a file, or are a file where a folder comes. They were in no snapshot and were gone for good. target_of(name): its place. Returns {name: path}.
    """
    found, known = {}, set(counted.values())

    for name in names:
        target = target_of(name)

        if target is None:
            continue

        if target.is_dir():
            found.update({f"{name}/{inner}": path for inner, path in list_files(target, [], []).items()})

        found.update({folder: place for folder, place in zip(reversed(folders_above(name)), target.parents) if place.is_file()})

    return {name: path for name, path in found.items() if path not in known}


def what_goes(old, written, all_of_them):
    """
    15.9.32: which old files of a save ({name: path}, the ones that are not in the new save) go when the new ones (written: paths) are put in place. All of them, or (you said no
    to "also delete") only those that stand in the way: a file whose name is a folder now, the files of a folder whose name is a file now, the same name in other capitals (two
    files to the Deck, and a NAS can hold only one of them). But to Windows that last one is the new file: it was removed as "the old one" and the save lacked it. Ask before
    anything is put in place.
    """
    files, folders = set(written), {folder for path in written for folder in path.parents}
    capitals = {str(path).lower(): path for path in written}

    def is_the_new_one(path):
        try:
            return str(path).lower() in capitals and os.path.samefile(path, capitals[str(path).lower()])
        except OSError:
            return False                                    # not there yet: two files to this disk

    return {name: path for name, path in old.items() if (all_of_them or path in folders or files & set(path.parents) or str(path).lower() in capitals) and not is_the_new_one(path)}


def with_source_at(game, targets, platform):
    """15.9.33: a Switch game with the emulator as its Source in which these files lie. Half filled, it was not the newest any more, and the save that you replaced came back."""
    key = "Source" + ("" if platform == "Windows" else platform)

    for copy in (game or {}).get("SwitchCopies") or []:
        if any(Path(str(copy["path"])) in Path(target).parents for target in targets):
            others = [{"path": game.get(key, ""), "emulator": game.get("SwitchSourceEmulator") or "emulator"}] + [c for c in game["SwitchCopies"] if c is not copy]
            return dict(game, **{key: str(copy["path"])}, SwitchSourceEmulator=copy.get("emulator"), SwitchCopies=others)

    return game


def in_this_save(save_set, targets):
    """16.9: does one of these files lie in the save of this game as its entry names it now? (A file that is a link was noted by the place where it really is.)"""
    homes = [Path(base) for _, base in save_set.locations]
    return any(base == target or base in target.parents for target in targets for base in homes) or not {path.resolve() for path in save_set.files([], []).values()}.isdisjoint(targets)


def noted_as_fetched(folder, shared, source, device_name):
    """16.9: the local backup in this folder is a save that another device made and that was fetched to this place (source): from_new_place must know it, or the save in the new place goes over it unasked."""
    own = read_meta(folder)

    if shared and shared.get("digest") and shared.get("last_device") != device_name and shared["digest"] in (own.get("digest"), own.get("part_of")):
        write_json_atomic(folder / "meta.json", dict(own, of_fetch=True, **({"source": source} if source else {})))


def finish_half_way(config, platform):
    """
    15.9.18: a fetch or restore that a power cut stopped between two files is finished: all its files are on this device already. Only when nothing
    else happened since: each file is still the old one or already the new one. If you played meanwhile it is left as it is, and Sync all asks as it did.
    Returns the names of the games that are whole again. Never raises, reads one folder of this device when there is nothing to do.
    """
    settings, done = config.get("Settings", {}), []
    device_name = get_device_name(settings, platform)

    try:
        notes = sorted(state_files("halfway-*.json", device_name))
    except OSError:
        return done

    for note in notes:
        with save_turn("backup", say=False) as free:        # held by the program that is putting these files in place right now
            if not free:
                continue

            try:
                info = json.loads(note.read_text(encoding="utf-8"))
                name, files, removes = info["game"], info["files"], info["remove"]
                folders = {Path(copy).parent for copy, _, _, _ in files}
                game = next((g for g in config.get("Games", []) if g["Name"] == name), None)
                here = [(Path(copy), Path(target), old, new, file_stamp(target)) for copy, target, old, new in files]
                game = with_source_at(game, [target for _, target, _, _, _ in here], platform)      # 15.9.33: the emulator that was being written, not the newest one
                save_set = get_save_set(game, settings, platform) if game else None
                known = {Path(path) for path, _ in removes}     # 15.9.32: a new file in a folder that would have to go: you played after the cut
                whole = save_set is not None and all(known.issuperset(list_files(target, [], []).values()) for _, target, _, _, _ in here if target.is_dir()) and all(
                    same_stamp(now, new) and now is not None or (same_stamp(now, old) or target.is_dir()) and same_stamp(file_stamp(copy), new) for copy, target, old, new, now in here) and all(
                    file_stamp(path) is None or same_stamp(file_stamp(path), old) for path, old in removes)

                if whole:
                    for copy, target, _, new, now in here:
                        if copy.exists():
                            room_in_save(save_set, target)      # 15.9.32
                            put_in_place(copy, target)

                    for path, _ in removes:
                        if file_stamp(path):                # not gone with its folder, nor a folder itself by now
                            unlink_retry(path)

                    capitals_in_save(save_set, [target for _, target, _, _, _ in here])

                    for folder in save_set.folders():
                        remove_empty_folders(folder)

                if not whole:                               # 15.9.33: else it goes after after_put: a second cut there left the other emulator's save as the newest
                    note.unlink()

                for folder in folders:                      # only a folder of our own name goes
                    if re.fullmatch(re.escape(FETCH_FOLDER) + "[0-9a-f]{6}" + re.escape(COPY_TEMP), folder.name):
                        shutil.rmtree(folder, ignore_errors=True)

                if not whole:
                    plog.warning("HALFWAY  %s: a fetch or restore was cut off at %s, and its files changed since: left as they are", name, info.get("when"))
                    continue

                if not in_this_save(save_set, [target for _, target, _, _, _ in here]):
                    fallback = get_roots(settings, platform)[1]

                    if fallback:
                        noted_as_fetched(game_dir(fallback, name), info.get("shared"), info.get("source"), device_name)

                    note.unlink(missing_ok=True)            # 16.9: the game has another save folder since: the save there did not come from that fetch. It was noted as a part of the NAS copy, and never sent
                    plog.warning("HALFWAY  %s: finished in the folder of then; the save folder of this game is another one now", name)
                    continue

                after_put(game, settings, platform, device_name, save_set, info.get("shared"), info.get("newer"), info.get("by_hand"))
                note.unlink(missing_ok=True)

                if info.get("by_hand"):                     # the question after a restore was never asked: no answer = no
                    note_restored(game, settings, platform, device_name)

                plog.info("HALFWAY  %s: the fetch or restore that was cut off at %s is finished", name, info.get("when"))
                done.append(name)
            except (OSError, ValueError, KeyError, TypeError) as error:
                plog.warning("HALFWAY  %s could not be finished now: %s", note.name, error)

    return done


NEWER_THAN_FETCHED = set()                                  # 15.9.33 (TODO 347): games where a linked program's newer work took the place of the fetched save; Sync all says so


def after_put(game, settings, platform, device_name, save_set, shared_meta, newer, by_hand, active_root=None):
    """The end of a fetch or restore: the other emulators, the linked programs and the local backup follow the save that is here now."""
    if game.get("SwitchCopies"):
        try:
            keep_copies_in_step(game, settings, platform, device_name, active_root, restored=True)
        except Exception:
            log.exception("%s: could not bring the other emulators' copies in step", game["Name"])

    placed = folder_digest(save_set.files([], [])) if step_groups_of(settings, platform, game) else None
    own = [Path(base) for _, base in save_set.locations] + [Path(str(c["path"])) for c in game.get("SwitchCopies") or []] if by_hand else []
    stepped = step_now(settings, platform, "after a fetch or restore", restored=own, game=game, rivals=(shared_meta or {}).get("rivals") or ())          # 15.0.0

    # 15.9.14: a linked program had newer work and that is the save here now: to be sent, not "a part of the shared copy" (it never went up)
    if placed and any(what == "copy" for _, what, _, _ in stepped) and folder_digest(save_set.files([], [])) != placed:
        newer = True
        NEWER_THAN_FETCHED.add(game["Name"])
    elif placed and game.get("SwitchCopies") and stepped_switch_games(stepped, [game]):       # 15.9.33: it went into the other emulator's folder
        now = get_save_set(newest_switch_copy(game, platform), settings, platform)

        if now and folder_digest(now.files([], [])) != placed:
            NEWER_THAN_FETCHED.add(game["Name"])

    renew_local_backup(game, settings, platform, device_name, shared_meta, newer)      # 15.8.1

    if by_hand:
        note_event(device_name, "restored", game["Name"])   # 16.0


@in_turn                                                    # 15.2.0: never at the same time as the PC watcher's backup
def apply_restore(game, settings, platform, device_name, save_set,
                  restore_files, dest_files, changes, remove_extra, by_hand=False, seen=None):
    """
    Takes a "Pre-restore" safety snapshot of the current save, then copies the
    restore point over it. Returns the number of files copied, or None if it
    stopped for safety.
    seen (16.0): upload_state of the copy on the NAS from before it was looked at and called whole (nas_copy_complete). Another whole save that came there since then
    has other files: half of it was put in place and called complete.
    """
    if not restore_files:                                   # 15.9.5: an empty copy (or a NAS that is gone) never empties a save
        log.warning("%s: the copy to put in place has no files, or cannot be read now. Nothing of your save here was changed.", game["Name"])
        return None

    places = [str(target) for target in map(save_set.target, restore_files) if target is not None]
    one = save_set.locations[0][1]

    # 15.9.32: a memory card that is a folder there and one file here, or the reverse: all files went into that one, or the card into the folder, and it said "complete"
    if not save_set.labelled and (len(set(places)) < len(places) or one.suffix and one.is_dir() and set(restore_files) == {one.name} and dest_files and one.name not in dest_files):
        log.warning("%s: one of the two saves is a single file and the other a folder of files (%s). Nothing of your save here was changed. Let the game or emulator make the "
                    "same kind of save here first, then try again.", game["Name"], one.name)
        return None

    removes = [c for c in changes if c["action"] == "REMOVE"]
    active_root, _ = choose_backup_root(settings, platform)
    primary, _ = get_roots(settings, platform)
    shared = game_dir(primary, game["Name"]) if primary else None      # 15.8.1: is it the NAS copy itself that is put in place?
    shared_meta = read_meta(shared) if shared and any(shared / "Current" in Path(p).parents for p in restore_files.values()) else None

    if shared_meta and not by_hand and step_groups_of(settings, platform, game):      # 16.0: asked now, for afterwards the NAS may be gone; it goes into the note for a power cut
        import instep
        shared_meta = dict(shared_meta, rivals=instep.rivals_of(sys.modules[__name__], game, settings, platform, primary, shared_meta))

    # 15.9.0: describe_fetch left something here as it is, because the shared copy does not count it
    newer = bool(shared_meta and shared_meta.get("not_counted")) and any(
        c["action"] != "ADD" for c in describe_restore(restore_files, dest_files) if c not in changes)

    left_out = left_out_in_the_way(save_set.target, [c["file"] for c in changes if c["action"] in ("ADD", "REPLACE")], dest_files)      # 15.9.32: kept as well
    dest_files = dict(dest_files, **left_out)

    try:                                                    # 14.8.8: refuse a restore that would not fit
        copies = [c["file"] for c in changes if c["action"] in ("ADD", "REPLACE")]
        needed = sum(restore_files[f].stat().st_size for f in copies)
        first = next((save_set.target(f) for f in copies if save_set.target(f) is not None), None)

        if first is not None and needed:
            probe = Path(first)

            while not probe.exists() and probe.parent != probe:
                probe = probe.parent

            free = shutil.disk_usage(probe).free

            if needed + RESTORE_SPARE_BYTES > free:
                print(f"Not enough room to restore: {human_size(needed)} needed, {human_size(free)} free on {probe}. "
                      f"Nothing was changed. Free some space and try again.")
                return None
    except (OSError, KeyError, ValueError, TypeError):
        pass

    known = kept_already(game_dir(active_root, game["Name"]) / "Versions", dest_files, game, settings) if dest_files and active_root else None

    if known:                                               # 15.9.0: UNDO finds it through this note
        note_undo(device_name, game["Name"], known)
        print(f"The save from before is kept already: {known}")
        flog.info("Pre-restore snapshot: the same save is in %s", known)
    elif dest_files and active_root:
        snap = (game_dir(active_root, game["Name"]) / "Versions"
                / make_stamp(safe_name(device_name) + "__PreRestore"))

        while snap.exists():                 # two restores in the same second must not share (and overwrite) a snapshot
            time.sleep(1)
            snap = snap.with_name(make_stamp(safe_name(device_name) + "__PreRestore"))

        for folder in dict.fromkeys((snap / relative).parent for relative in dest_files):
            folder.mkdir(parents=True, exist_ok=True)

        copy_files([(path, snap / relative) for relative, path in dest_files.items()])      # 16.10
        note_undo(device_name, game["Name"], None)
        print(f"Pre-restore snapshot saved: {snap}")
        flog.info("Pre-restore snapshot: %s", snap)
    elif dest_files:
        print("No writable backup folder for the pre-restore snapshot - stopping to be safe.")
        return None

    kept = known or (snap if dest_files else None)          # 15.9.27
    copied, wanted = 0, []
    gone = [next(p for p in [*reversed(path.parents), path] if not p.exists()) for _, path in save_set.locations if not path.exists()]      # 15.9.0

    for change in changes:
        if change["action"] in ("ADD", "REPLACE"):
            target = save_set.target(change["file"])

            if target is None:
                flog.info("SKIPPED (no folder for this on this device): %s", change["file"])
            else:
                wanted.append((change["file"], restore_files[change["file"]], target))

    before = (seen or upload_state(shared)) if shared_meta else None  # 15.9.22: a copy that another device is writing to now is no save

    if before and being_uploaded(shared, device_name):
        log.warning("%s: another device is sending this game to the NAS right now. Nothing of your save here was changed: try again in a moment.", game["Name"])
        return None

    try:                                                    # 15.9.5: first all of it to this device, then in place
        ready, on_the_way = bring_here(wanted, save_set)

        try:
            now = upload_state(shared) if before else None
        except OSError:                                     # the NAS went away just now: nobody can say that it is whole
            now = "gone"

        if now != before:
            for folder in on_the_way:
                shutil.rmtree(folder, ignore_errors=True)

            log.warning("%s: the copy on the NAS changed while it was read. Nothing of your save here was changed: the next Sync all fetches the new one.", game["Name"])
            return None
    except OSError as error:
        log.warning("%s: not every file could be read (%s). Nothing of your save here was changed.", game["Name"], error)
        return None

    goes = what_goes(dict({c["file"]: dest_files[c["file"]] for c in removes}, **left_out), [target for _, target, _ in ready], remove_extra)      # 15.9.32
    busy = held_open([target for _, target, _ in ready if target.is_file()] + list(goes.values()))      # 15.9.27

    started = None if busy else game_opened()

    if busy or started:
        for folder in on_the_way:
            shutil.rmtree(folder, ignore_errors=True)

        if started:
            log.warning("%s: %s was started. Nothing of your save here was changed%s", game["Name"], started, "." if by_hand else "; the newer save is fetched later.")
        else:
            log.warning("%s: %s is open in another program (the game or its emulator?). Nothing of your save here was changed: close it and try again.", game["Name"], busy)

        return None

    halfway = None
    new_files = [target for _, target, _ in ready if target.is_dir() or not os.path.lexists(target)]      # 15.9.32: a folder of that name is not that file
    new_folders = {folder for target in new_files for folder in target.parents if not folder.is_dir()}

    try:
        try:
            halfway = note_half_way(device_name, game["Name"], ready, list(goes.values()), by_hand, shared_meta, newer, save_set.describe())      # 15.9.18
        except OSError as error:
            log.warning("%s: no note could be written for a power cut (%s).", game["Name"], error)

        for name, target, copy in ready:
            room_in_save(save_set, target)
            put_in_place(copy, target.resolve() if target.is_symlink() else target)
            copied += 1
            flog.info("COPIED %s -> %s", restore_files[name], target)
    except Exception:                                       # not a power cut: said to you, and the save from before is in Versions
        put_back(new_files, new_folders, kept, dest_files)  # 15.9.27
        if halfway:
            halfway.unlink(missing_ok=True)

        raise
    finally:
        for folder in on_the_way:
            shutil.rmtree(folder, ignore_errors=True)

    if gone and copied and get_base(device_name, game["Name"]):      # 15.9.0: it was here before, so was the game moved? "moved" still asks
        try:
            note = state_path("madeagain.json", device_name)
            known = json.loads(note.read_text(encoding="utf-8")) if note.exists() else {}
            known.update({str(folder): datetime.now().isoformat(timespec="seconds") for folder in gone if folder.exists()})
            write_json_atomic(note, known, ensure_ascii=False)
        except (OSError, ValueError, AttributeError):
            plog.debug("the note of a folder made again was not written", exc_info=True)

    for name, path in goes.items():
        if file_stamp(path):                                # 14.8.12: not gone with a folder that became a file; 15.9.32: nor a folder itself by now
            unlink_retry(path)

        flog.info("REMOVED %s", name)

    capitals_in_save(save_set, [target for _, target, _ in ready])

    if remove_extra:
        for folder in group_folders(game) or save_set.folders():      # 16.7: not the empty folders of the other games beside it
            remove_empty_folders(folder)

            if game.get("PerGameBase") and folder.is_dir() and not any(folder.iterdir()):
                folder.rmdir()

    after_put(game, settings, platform, device_name, save_set, shared_meta, newer, by_hand, active_root)

    if halfway:                                             # 15.9.33: after the other emulators have it too
        halfway.unlink(missing_ok=True)

    return copied


def pin_version_menu(game, config, platform):
    """Game menu 10: mark one version 'never delete' with a label (e.g. 'before the final boss'), or unpin it."""
    settings = config.get("Settings", {})
    folders = []

    for root in get_roots(settings, platform):
        versions = game_dir(root, game["Name"]) / "Versions" if root else None

        if versions and reachable(versions):
            folders = sorted((f for f in versions.iterdir() if f.is_dir() and not f.name.endswith(".partial")),
                             key=version_time, reverse=True)[:25]
            break

    if not folders:
        print("No versions of this game yet.")
        return 1

    print()

    for number, folder in enumerate(folders, start=1):
        label = (folder / PIN_FILE).read_text(encoding="utf-8").strip() if is_pinned(folder) else ""
        print(f" {number:>2}  {folder.name}{'   [PINNED: ' + label + ']' if is_pinned(folder) else ''}")

    pick = ask("\nPin / unpin which version? (number, Enter = cancel): ").strip()

    if not (pick.isdigit() and 1 <= int(pick) <= len(folders)):
        return 1

    folder = folders[int(pick) - 1]

    if is_pinned(folder):
        (folder / PIN_FILE).unlink()
        print(f"Unpinned {folder.name} (normal version limits apply again).")
        return 0

    label = ask("Label (e.g. before the final boss): ").strip() or "pinned"
    write_if_changed(folder / PIN_FILE, label + "\n")
    print(f"Pinned {folder.name}: it is never deleted by the version limits.")
    return 0


def undo_file(device_name):
    return state_path("undo.json", device_name)


def read_undo(device_name, name):
    """15.9.0: (version folder, when) that the last restore of this game noted instead of storing the same save again, or None."""
    try:
        entry = json.loads(undo_file(device_name).read_text(encoding="utf-8"))[name]
        return Path(entry["folder"]), datetime.fromisoformat(entry["when"]).timestamp()
    except (OSError, ValueError, KeyError, TypeError):
        return None


def note_undo(device_name, name, folder):
    try:
        data = json.loads(undo_file(device_name).read_text(encoding="utf-8"))
        data = data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        data = {}

    if folder is None and name not in data:
        return

    data.pop(name, None)

    if folder is not None:
        data[name] = {"folder": str(folder), "when": datetime.now().isoformat(timespec="seconds")}

    write_json_atomic(undo_file(device_name), data)


def find_last_prerestore(game, settings, platform, device_name):
    """The save this device had before its last restore: the newest '<date>__<this device>__PreRestore' snapshot of a game (NAS first,
    then local), or the version that held the same save already (read_undo); None when there is none, or it is gone."""
    tag = f"__{safe_name(device_name)}__PreRestore"
    best = None
    noted = read_undo(device_name, game["Name"])

    for root in get_roots(settings, platform):
        versions = game_dir(root, game["Name"]) / "Versions" if root else None

        if not versions or not reachable(versions):
            continue

        for folder in versions.iterdir():
            if folder.is_dir() and folder.name.endswith(tag) and (best is None or version_time(folder) > version_time(best)):
                best = folder

    if noted and (best is None or version_time(best) <= noted[1]):
        return noted[0] if noted[0].is_dir() else None      # gone: an older snapshot would be the wrong save

    return best


def undo_last_restore(game, config, platform, confirm=None):
    """
    Puts back the save this device had before its last restore or pull (the Pre-restore snapshot).
    The save it replaces gets its own Pre-restore snapshot first, so an undo can itself be undone.
    """
    settings = config.get("Settings", {})
    device_name = get_device_name(settings, platform)
    save_set = get_save_set(game, settings, platform)

    if not save_set:
        print("This game has no save path on this device.")
        return 1

    snapshot = find_last_prerestore(game, settings, platform, device_name)

    if snapshot is None:
        print("No earlier restore or pull of this game on this device - nothing to undo.")
        return 1

    include = game.get("Include", [])
    exclude = list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))
    restore_files = {k: v for k, v in list_files(snapshot, [], []).items() if k != PIN_FILE}
    current_files = save_set.files(include, exclude)
    changes = describe_restore(restore_files, current_files)

    if not changes:                                         # 15.9.3: or it would ask what to do with a save that did not change
        print("Your save is the one from before the last restore already. Nothing to do.")
        return 0

    noted = read_undo(device_name, game["Name"])
    when = format_time(noted[1] if noted and noted[0] == snapshot else version_time(snapshot))
    print(f"\nUndo: put back the save {game['Name']} had on {device_name} before {when}.")
    print(f"  {len(restore_files)} file(s) from {snapshot.name}; your current save is kept as a new Pre-restore snapshot.")

    if not (confirm("PUT BACK THE SAVE FROM BEFORE " + str(when) + "?") if confirm else
            ask("Go ahead? [y/N]: ").strip().lower() == "y"):
        print("Nothing changed.")
        return 1

    solving = own_part("solving")

    with solving.replacing(sys.modules[__name__], config, platform, game, solving.typed(sys.modules[__name__])) as why:      # 16.0: not while the game is open
        copied = print(why) if why else apply_restore(game, settings, platform, device_name, save_set, restore_files, current_files, changes, True, by_hand=True)

    if copied is None:
        return 1

    if RESTORED_HERE in str((load_conflicts(device_name).get(game["Name"]) or {}).get("why", "")):
        note_conflict(device_name, game["Name"], None)      # 15.9.0: that restore is undone, nothing of it waits any more

    print(f"Done: {copied} file(s) put back.")
    choose_after_restore(game, settings, platform, device_name)     # 15.9.3: this save too may be another one than the NAS holds
    return 0


def cmd_restore(args, config, platform):
    settings = config.get("Settings", {})
    device_name = get_device_name(settings, platform)
    log_file = setup_logging("Restore", device_name)

    if any(getattr(args, word, None) for word in ("version", "yes", "also_others", "json")):      # 16.0
        return restore_named(args, config, platform)

    game = choose_game(config["Games"], args.game)

    if game is None:
        return 1

    save_set = get_save_set(game, settings, platform)

    if not save_set:
        print(f"{game['Name']} has no save path for {platform} in Games.json.")
        return 1

    source = save_set.describe()
    primary, fallback = get_roots(settings, platform)
    roots = []

    if primary and reachable(primary):
        roots.append(("Main", primary))

    if fallback and reachable(fallback):
        roots.append(("Local", fallback))

    if not roots:
        print("No backup folder is reachable (NAS not connected and no local fallback).")
        return 1

    print(f"\n{READING}", flush=True)
    points = collect_restore_points(game, roots)

    if not points:
        print(f"No backups found for {game['Name']}.")
        return 1

    print()
    print(f"Restore: {game['Name']}")
    print(f"Original save location on this device: {source}")
    print_points(points, how_far(game, points, settings, device_name))
    print()
    choice = ask("Choose restore point (0 = cancel): ").strip()

    if not (choice.isdigit() and 1 <= int(choice) <= len(points)):
        print("Cancelled.")
        return 1

    point = points[int(choice) - 1]
    include = game.get("Include", [])
    exclude = list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))

    # 15.9.32: without the program's own note of a pinned version: it went into the save folder, and over a save that is one file
    seen = upload_state(Path(point["path"]).parent) if Path(point["path"]).name == "Current" else None      # 16.0
    restore_files = in_its_places(game, {k: v for k, v in list_files(point["path"], include, exclude).items() if k != PIN_FILE})
    dest_files = save_set.files(include, exclude)
    if Path(point["path"]).name == "Current" and not nas_copy_complete(Path(point["path"]).parent, restore_files):      # 15.9.5
        print("\n" + NOT_WHOLE)
        return 1

    changes = describe_restore(restore_files, dest_files)

    flog.info("Restore of %s from %s / %s / %s", game["Name"], point["device"], point["kind"], point["name"])

    if not changes:
        print("\nThe backup you picked is identical to the game save on this device. Nothing to do.")
        return 0

    print()

    for line in compare_lines(game, restore_files, dest_files, (f"Backup from {point['device']}", "Your save here now")):      # 15.5.0
        print(line)

    print("\n  What a restore does to your save (backup -> this device):")

    shown = 0

    for change in changes:
        flog.info("%s %s", change["action"], change["file"])

        if shown >= 20:
            continue

        shown += 1                                          # 15.5.0: one line for each file (the rest is in the log)
        label = {"ADD": "add", "REPLACE": "replace", "REMOVE": "only here"}[change["action"]]
        name = change["file"] if len(change["file"]) <= 38 else "..." + change["file"][-35:]
        sizes = [f"{format_time(side.st_mtime)}" if side else "-" for side in (change["restore"], change["current"])]
        print(f"    {label:<10}{name:<39}{sizes[0]} -> {sizes[1]}" + ("  <- yours is NEWER" if change["note"] == "game save is NEWER" else ""))

    if len(changes) > shown:
        print(f"\n...and {len(changes) - shown} more (full list in the log: {log_file})")

    adds = sum(1 for c in changes if c["action"] == "ADD")
    replaces = sum(1 for c in changes if c["action"] == "REPLACE")
    removes = [c for c in changes if c["action"] == "REMOVE"]
    older = sum(1 for c in changes if c["note"] == "game save is NEWER")

    print()
    print(f"Summary: {adds} file(s) to copy in, {replaces} to replace, {len(removes)} only in the game save")

    if older:
        print(f"WARNING: {older} file(s) in your game save are NEWER than the backup you picked.")

    remove_extra = False
    solving = own_part("solving")

    with solving.replacing(sys.modules[__name__], config, platform, game, solving.typed(sys.modules[__name__])) as why:      # 16.0: not while the game is open
        if why:
            print(f"\n{why}")
            return 1

        if removes:
            answer = ask(f"Also delete the {len(removes)} file(s) from the game save that are not in that backup? [y/N]: ")
            remove_extra = answer.strip().lower() == "y"

        print("\nClose the game before restoring.")

        if ask("Type YES to restore: ").strip() != "YES":
            print("Cancelled.")
            return 1

        copied = apply_restore(game, settings, platform, device_name, save_set,
                               restore_files, dest_files, changes, remove_extra, by_hand=True, seen=seen)

    if copied is None:
        return 1

    print(f"\nRestore complete: {copied} file(s) copied"
          + (f", {len(removes)} removed" if remove_extra else "") + ".")
    choose_after_restore(game, settings, platform, device_name)
    return 0


def note_restored(game, settings, platform, device_name):
    """
    A save that was put back by hand waits for your choice. 16.0: and when you had chosen "keep mine" for the other entry of this linked game, that was another save than the one
    it holds now: that choice is over, or the save you put back went to your other devices under the other name.
    """
    note_conflict(device_name, game["Name"], RESTORED_HERE)

    for other in linked_entries(game, settings, platform):
        if (load_conflicts(device_name).get(other["Name"]) or {}).get("keep") == "mine":
            note_conflict(device_name, other["Name"], None)


def newer_under_other_name(game, primary, settings, platform, device_name):
    """16.0: the other entry of this linked game whose copy on the NAS is another save than the one here, and was sent later than the copy of this entry; else None."""
    sent = lambda one: backup_time(read_meta(game_dir(primary, one["Name"]))) or 0

    for other in linked_entries(game, settings, platform):
        if sent(other) > sent(game) and analyze_for_pull(other, settings, platform, device_name, primary, gate=False)[0] not in ("uptodate", "nocloud", "nopath"):
            return other

    return None


def choose_after_restore(game, settings, platform, device_name, others=True, answer=None):
    """
    15.9.0: a restored save is this device's save now, but is it meant for the other devices too? It was left open: the next backup sent
    it or called it "older than the shared copy", depending on the dates. Asked once; without a yes it waits in NEEDS YOU.
    others (16.0): False = this is the other entry of the game that was restored. answer (16.0): True / False = answered before (restore --version), None = ask.
    """
    name = game["Name"]
    primary, _ = get_roots(settings, platform)

    if not primary and not holiday_mode(settings, platform):
        print("The save it replaced is kept in Versions.")
        return

    if primary and reachable(primary):
        try:
            state, details = analyze_for_pull(game, settings, platform, device_name, primary, gate=False)
        except OSError:
            state, details = "unknown", {}

        if state == "uptodate":
            set_base(device_name, name, details["remote_digest"])
            note_conflict(device_name, name, None)
            settle_linked(game, "nas", settings, platform, device_name)      # 16.0
            newer = newer_under_other_name(game, primary, settings, platform, device_name) if others else None

            if newer:                                       # 16.0: a newer save of the same game is on the NAS under its other name: this one would replace it
                return choose_after_restore(newer, settings, platform, device_name, others=False, answer=answer)

            print("This is the save that is on the NAS: your other devices have or get the same one.")
            return

        if state == "nocloud":
            print("The NAS has no save of this game yet: the next backup or Sync all sends this one.")
            return

        if details.get("remote_digest"):                    # you know this shared copy; a newer one that comes later is asked about
            set_base(device_name, name, details["remote_digest"])

        print("The NAS holds another save of this game. Your other devices use that one.")
    else:
        print("The NAS cannot be asked now, so your other devices know nothing of this restore yet.")

    note_restored(game, settings, platform, device_name)    # 15.9.3: first, so that leaving at the question is a no as well

    if ask("Use the save you restored on your other devices too? [y/N]: ").strip().lower() == "y" if answer is None else answer:
        noted = keep_this_save(game, settings, platform, device_name)
        settle_linked(game, "mine", settings, platform, device_name)      # 16.0: also as the save of its other entry
        print("Noted: the next backup or Sync all sends it to the NAS (the save that is there now goes to Versions). If another device\n"
              "saves before that, you are asked again." if noted else f"Your choice {NOT_NOTED} (the log says why): the save waits in NEEDS YOU, choose again there.")
    else:
        print("It stays on this device only and is not sent: it waits for your choice in NEEDS YOU / Sync all.")


# ----------------------------------------------------------------------
# Commands: list / backup / sync
# ----------------------------------------------------------------------
def cmd_list(args, config, platform):
    settings = config.get("Settings", {})

    for number, game in enumerate(config["Games"], start=1):
        source = resolve_source(game, settings, platform)
        where = source if source else "(no path for this device)"
        known = also_known(game)                            # 15.3.0
        print(f"{number:>3}. {game['Name']}{f'  ({known})' if known else ''}  [{game.get('Platform', '')}]  {where}")

    return 0


@in_turn
def cmd_backup(args, config, platform):
    settings = config.get("Settings", {})
    games = config["Games"]
    device_name = get_device_name(settings, platform)

    if not args.game:
        warn_low_space(settings, platform)                  # 14.7.2

    if args.game:
        selected = find_games(games, args.game)

        if not selected:
            print(f"No game matched: {args.game}")
            return 1

        if len(selected) > 1:
            print(f"'{args.game}' matches several games, be more specific:")

            for game in selected:
                print(f"  - {game['Name']}")

            return 1
    else:
        gone = put_away(config.get("Settings", {}), platform)      # 15.9.30
        selected = [g for g in games if g["Name"] not in gone]

        if len(selected) < len(games):
            print(f"{len(games) - len(selected)} game(s) that you put away are left out (main menu V, then H, shows them).")

    skip_names = {s.lower() for s in args.skip}
    final = []
    excluded = []

    for game in selected:
        if game["Name"].lower() in skip_names or platform in game.get("SkipOn", []):
            excluded.append(game["Name"])
            continue

        if args.platform and game.get("Platform", "").lower() != args.platform.lower():
            continue

        final.append(game)

    label = "Backup-" + (args.game if args.game else "AllGames")
    log_file = setup_logging(label, device_name)

    backup_root, using_fallback = choose_backup_root(settings, platform)

    if backup_root is not None and not using_fallback and not args.force_nas:
        log.info("Checking how fast the NAS is...")
        state, _, text = nas_state(settings, platform, 0, max(len(final), 1))
        log.info(text)
        fallback_root = get_roots(settings, platform)[1]

        if state != "fast" and fallback_root and reachable(fallback_root):
            log.warning("NAS is too slow right now - backing up to the LOCAL folder instead.")
            log.warning("Run Sync later (or launch the game) to copy it to the NAS. Use --force-nas to insist.")
            backup_root, using_fallback = fallback_root, True

    if backup_root is None:
        log.error("No usable backup folder for %s.", platform)
        log.error("Main folder not found (is the NAS mounted?) and no FallbackRoots entry works.")
        return 1

    names = [g["Name"] for g in games]

    for dup in sorted({n for n in names if names.count(n) > 1}):
        log.warning("Games.json has more than one entry called '%s'", dup)

    log.info("Device: %s (%s)", device_name, platform)
    log.info("Backup folder: %s", backup_root)

    if using_fallback:
        log.warning("Saving to the LOCAL backup folder (the NAS is unreachable or too slow). Run 'sync' when it is back.")

    log.info("Games to process: %d", len(final))

    for name in excluded:
        log.info("Excluded (SkipOn / --skip): %s", name)

    own_part("solving").only_the_save(sys.modules[__name__], bool(getattr(args, "only_the_save", False)))

    if not getattr(args, "dry_run", False) and not ONLY_THE_SAVE["on"]:
        stepped = stepped_switch_games(step_now(settings, platform, "before a backup"), games)      # 15.0.0
        final += [g for g in stepped if g not in final]
    elif ONLY_THE_SAVE["on"]:                               # 16.0: its linked program gets the save when nothing is open
        step_later(settings, platform, final)

    counts = {}
    failed = []
    done_games = []                                         # 14.8.9: for the automatic RomM sync
    ahead = look_ahead(final, backup_root, settings) if len(final) > 1 and backup_root else {}      # 15.9.16

    with Progress("Backing up", total=len(final)) as bar:
        for game in final:
            bar.step(game["Name"])

            try:
                result = backup_game(game, settings, platform, backup_root, device_name, args.dry_run, using_fallback, ahead=ahead.get(game["Name"]))
            except Exception:
                log.exception("FAILED: %s", game["Name"])
                failed.append(game["Name"])
                result = "failed"

            counts[result] = counts.get(result, 0) + 1

            if result in ("backed_up", "unchanged"):
                done_games.append(game)

    if not getattr(args, "dry_run", False):                 # 16.0: the other entries of a linked game
        for name in finish_linked(config, platform, {g["Name"] for g in final}, step=not ONLY_THE_SAVE["on"]):
            log.info("Backed up as well (the same game in another program): %s", name)

    log.info("")
    log.info("=" * 45)
    log.info("SUMMARY: %s", ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))

    if failed:
        log.info("Failed games: %s", ", ".join(failed))

    if counts.get("conflict"):
        less = sum(1 for game in final if shrunk(device_name, game["Name"]))                # 16.0: that is no save of another device

        if counts["conflict"] > less:
            log.info("%d game(s) have a NEWER save from another device and were NOT overwritten (see CONFLICT lines).", counts["conflict"] - less)

        if less:
            log.info("%d game(s) have a save here that holds much less than before: NOT sent, you choose (NEEDS YOU).", less)

    log.info("Log file: %s", log_file)

    if not getattr(args, "dry_run", False):
        backup_settings_to_nas(settings, platform)
        romm_summary = romm_auto_sync(settings, platform, done_games, "after a backup")     # 14.8.9

        if romm_summary:
            log.info("RomM: %s", romm_summary)

    return 1 if failed else 0


def current_digest(game_folder, game_name):
    """
    Digest of a game's Current backup. Folders made by v12 have no meta.json, so it is
    worked out once and written down (marked adopted_from_v12) so the next run is quick.
    """
    meta = read_meta(game_folder)

    if meta.get("digest"):
        return meta["digest"]

    if (game_folder / PUSH_MARKER).exists():     # 15.9.0: not from v12: a first upload that did not finish
        return None

    files = list_files(game_folder / "Current", [], [])

    if not files:
        return None

    digest = folder_digest(files)
    meta.setdefault("game", game_name)
    meta["digest"] = digest
    meta["adopted_from_v12"] = True

    try:
        write_json_atomic(game_folder / "meta.json", meta)
    except OSError:
        pass

    return digest


PUSH_MARKER = ".push-in-progress.json"


def clock_there(folder):
    """What time it is by the clock of the place where this folder is: the date of a new file in it. Not allowed to write there: this device's clock is all there is."""
    look = Path(folder) / f"clock-{os.urandom(3).hex()}{COPY_TEMP}"

    try:
        try:
            with open(look, "x"):
                pass

            return look.stat().st_mtime
        finally:
            look.unlink(missing_ok=True)
    except OSError:
        return time.time()


def age_there(path):
    """
    15.9.27: how many seconds ago a file was written, by the clock of the place where it is. A NAS dates its files with its own clock: on a device whose clock is
    hours ahead the marker of an upload that had just begun was "older than 2 hours", and both devices sent the game at once. A new file beside it tells
    that clock. Raises OSError when the file is not there.
    """
    seen = Path(path).stat().st_mtime
    return clock_there(Path(path).parent) - seen


def old_marker(marker):
    """16.9: is there a marker of an upload, older than two hours by the clock of the NAS? Nothing works there any more. For whoever looks over all games (layout, repair; the doctor asks clock_there once for all of them)."""
    try:
        return age_there(marker) >= 7200
    except OSError:
        return False                                        # none there, or gone while we looked


def unfinished_upload(nas_game, device_name):
    """
    15.9.0: the first upload of a game that never got its record: Current may hold half a save, so it counts for nothing.
    "busy" = another device may still be at it (its marker is younger than 2 hours); "mine" / "theirs" = it was cut off; "" = no such thing.
    """
    marker = nas_game / PUSH_MARKER

    try:
        record = read_meta(nas_game)                        # 15.9.27: 15.6.0 on the other device wrote a record for such a half upload ("adopted")

        if record.get("digest") and not record.get("adopted_from_v12") or not marker.exists():
            return ""

        age = age_there(marker)
    except OSError:
        return "busy"                            # it went away while we looked: finished just now, or the NAS is gone

    try:
        author = json.loads(marker.read_text(encoding="utf-8")).get("device")
    except (OSError, ValueError, AttributeError):
        author = None

    return "mine" if author == device_name else "busy" if age < 7200 else "theirs"


def being_uploaded(nas_game, device_name):
    """15.9.0: is another device sending this game right now (its marker, younger than 2 hours)? Two at once left the one that began first
    replaced without a word."""
    marker = nas_game / PUSH_MARKER

    try:
        age = age_there(marker)
        return age < 7200 and json.loads(marker.read_text(encoding="utf-8")).get("device") != device_name
    except ValueError:
        return age < 60                                     # 15.9.22: made a moment ago, its text is still on the way
    except (OSError, AttributeError):
        return False


def left_behind(marker, device_name):
    """
    16.1: is this the marker of an upload of THIS device that ended without finishing (it failed, or its program is gone)? It counted as "busy" for two hours: Sync all passed
    the game over without a word, and the save that you had just played stayed here. A marker without a number (of an older version) or of a program that runs is no leftover.
    """
    try:
        note = json.loads(Path(marker).read_text(encoding="utf-8"))
        return note.get("device") == device_name and (bool(note.get("failed")) or "pid" in note and not pid_alive(note["pid"]))
    except (OSError, ValueError, AttributeError):
        return False


def upload_runs(marker, device_name):
    """
    16.8: does this marker on the NAS say that an upload is going on now? By the clock of the NAS, at most two hours, and never an upload of this device that ended without
    finishing. The one place for whoever fetches, asks or compares; whoever writes asks unfinished_upload and being_uploaded.
    """
    try:
        return age_there(marker) < 7200 and not left_behind(marker, device_name)
    except FileNotFoundError:
        return False


def give_up_upload(marker, device_name):
    """16.1: a backup stopped with an error: its marker stays (Current may hold two saves), but this device knows that nothing works there any more."""
    try:
        if own_marker(Path(marker).parent, device_name):
            Path(marker).write_text(json.dumps({"device": device_name, "started": datetime.now().isoformat(timespec="seconds"), "failed": True}), encoding="utf-8")
    except OSError:
        pass                                                # the NAS is gone: then its program's number says it later


def claim_upload(nas_game, device_name, known):
    """
    15.9.22: the marker of an upload, made so that only one device can have it: both looked, saw no marker, and began at the same moment; a version of two
    saves was the result. known = the fingerprint of the copy on the NAS that was decided about. None = not now: another device is sending this game,
    or has sent a save since we looked. Nothing was changed then.
    """
    marker = nas_game / PUSH_MARKER
    nas_game.mkdir(parents=True, exist_ok=True)

    try:
        with open(marker, "x", encoding="utf-8"):           # only one of the two can make it
            made = True
    except FileExistsError:                                 # a leftover (ours, or older than 2 hours) is taken over
        made = False

        if being_uploaded(nas_game, device_name) or read_meta(nas_game).get("digest") != known:
            return None

    mark_busy(nas_game, device_name)

    if made and read_meta(nas_game).get("digest") != known:
        unlink_retry(marker, must=False)
        return None

    return marker


def upload_state(nas_game):
    """15.9.22: what tells that a copy on the NAS was not written to between two looks: its fingerprint and the marker of an upload."""
    return read_meta(nas_game).get("digest"), file_stamp(nas_game / PUSH_MARKER)


def own_marker(nas_game, device_name):
    """15.9.35: is the marker of an upload by this device there? (With the turn "backup" ours, none runs: it was cut off.)"""
    try:
        return json.loads((nas_game / PUSH_MARKER).read_text(encoding="utf-8")).get("device") == device_name
    except (OSError, ValueError, AttributeError):
        return False


def half_there(nas_game):
    """
    16.9: did an upload, of whichever device, stop halfway in this copy on the NAS? Its marker is still there, and the files are not the save of the record. Such a copy went
    into Versions as if it were a save. To be asked before claim_upload, which makes the marker ours. Without a marker nothing is read.
    """
    return (nas_game / PUSH_MARKER).exists() and not nas_copy_complete(nas_game, {})


def stopped_here(nas_game, device_name, meta):
    """15.9.5: did an upload of this device stop between the last file and the record? (Its marker is still there; the turn "backup" is ours, so none runs.)"""
    if own_marker(nas_game, device_name):
        return True

    return not meta.get("digest") and unfinished_upload(nas_game, device_name) != "busy"


def replace_unfinished(local_game, nas_game, whose):
    """15.9.0: this device's whole backup takes the place of an upload that was cut off. What another device left there goes to Versions."""
    if whose == "theirs" and list_files(nas_game / "Current", [], []):
        keep_shared_version(nas_game, whole=False)

    mirror_folder(local_game / "Current", nas_game / "Current")


def backup_time(meta):
    """When a backup was made (seconds), or None for old v12 folders that have no record of it."""
    try:
        return datetime.fromisoformat(meta["last_backup"]).timestamp() if meta.get("last_backup") else None
    except (ValueError, KeyError):
        return None


VERSIONS_FAILED = set()      # 15.9.7: the games of which a version could not be sent in this run


def versions_here(local_game):
    """15.9.7: how many versions this device's backup folder holds and which is the last one, as one text (only a look at this device)."""
    try:
        names = [name for name in os.listdir(local_game / "Versions") if not name.endswith(".partial")]
        return f"{len(names)} {max(names, default='')}"
    except FileNotFoundError:
        return "0 "
    except OSError:
        return "?"


def sent_file(device_name):
    return state_path("versions-sent.json", device_name)


def read_sent(device_name):
    """15.9.7: {game folder: versions_here() when all of them were on the NAS the last time}."""
    try:
        data = json.loads(sent_file(device_name).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def in_step_already(local_game, there, synced, sent, chosen):
    """
    15.9.7, only for Sync all, whose second step looks at every game on the NAS anyway: is there nothing in this local backup that could wait for
    the NAS? Its save is the one that was last in step, its versions were all sent, and the game has its folder there. Asks the NAS nothing.
    """
    own = read_meta(local_game)
    return bool(own.get("digest") and synced.get(own.get("game") or local_game.name) == own["digest"] and local_game.name in there and not own.get("seeded")
                and (own.get("game") or local_game.name) not in chosen and sent.get(local_game.name) == versions_here(local_game) != "?"
                and not (local_game / PUSH_MARKER).exists())


def push_versions(local_game, nas_game, keep=DEFAULT_VERSION_COUNT, days=30):
    """
    Copies version folders the NAS does not have yet (newest first), each one whole or not at
    all (copied under a .partial name, then renamed). Lower priority than the save itself.
    """
    local_versions = local_game / "Versions"
    VERSIONS_FAILED.discard(local_game.name)

    if not local_versions.exists():
        return 0

    folders = [f for f in local_versions.iterdir() if f.is_dir() and not f.name.endswith(".partial")]

    if not folders:
        return 0

    nas_versions = nas_game / "Versions"

    try:                                                    # 15.9.7: one listing, not a question for each version
        there = set(os.listdir(nas_versions))
    except FileNotFoundError:
        nas_versions.mkdir(parents=True, exist_ok=True)
        there = set()

    for leftover in (name for name in there if name.endswith(".partial")):
        shutil.rmtree(nas_versions / leftover, ignore_errors=True)

    folders.sort(key=version_time, reverse=True)
    copied = 0

    failures = 0

    for folder in folders[:keep]:
        target = nas_versions / folder.name

        if folder.name in there:
            continue

        temp = nas_versions / (folder.name + ".partial")

        try:
            copy_folder(folder, temp)
            replace_retry(temp, target)
            copied += 1
        except OSError as error:
            shutil.rmtree(temp, ignore_errors=True)
            failures += 1
            VERSIONS_FAILED.add(local_game.name)
            log.warning("Could not copy the version %s to the NAS (%s). It will be tried again next time.", folder.name, error)

            if failures >= 2:                       # the share keeps refusing: stop here, the save itself is already safe
                break

    if copied or len(there) > keep:                         # 15.9.7: nothing came and there are not too many: nothing to trim
        try:
            trim_versions(nas_versions, keep, days=days)
        except OSError as error:
            log.warning("Could not trim the old versions on the NAS (%s).", error)

    return copied


def push_to_nas(game_name, local_game, nas_game, device_name, by_date=False, game=None, settings=None, whole_list=False):
    """
    The one sender of a local backup (16.9; sync_game_folder only puts its answer into the words of Sync). Copies what changed from this device's local backup to the NAS:
    files are renamed into place, meta.json is written last, and a marker file tells other devices to wait.
    Returns pushed, same, nas_changed (another save is there, or this one waits for your choice), stale_local, busy, unfinished, linked or needs_sync.
    One rule for a failure: the marker stays, because the copy may hold files of two saves, and says "failed": nobody fetches it, and this device sends again at once.
    by_date (16.0): this device has no note of the save that was last in step, and yet its own name on the NAS copy is enough (never_met says why not).
    game, settings (16.0): for holds_less_there.
    whole_list (16.9): this is Sync, which has the time: a folder of v12 is given a record, and the older versions are sent as well.
    """
    try:
        return send_backup(game_name, local_game, nas_game, device_name, by_date, game, settings, whole_list)
    except BaseException:                                   # also Ctrl+C in the menu: its program lives on, and the marker would say "busy" for two hours
        give_up_upload(nas_game / PUSH_MARKER, device_name)
        raise


def send_backup(game_name, local_game, nas_game, device_name, by_date, game, settings, whole_list):
    """push_to_nas without its rule for a failure: never called by anyone else."""
    UPLOAD["stage"] = "checking the NAS copy"

    if (local_game / PUSH_MARKER).exists():
        return "unfinished"          # 15.9.0: the local backup itself stopped halfway: the next one makes it whole

    if linked_hold(device_name, game_name):
        return "linked"              # 16.0: its programs here, or its other entry, wait for your choice

    own = read_meta(local_game)

    if own.get("seeded"):
        return "nas_changed"         # 15.9.0: still the NAS's own save, fetched for the history: this device's save is not in it yet

    local_digest = current_digest(local_game, game_name) if whole_list else own.get("digest")

    if not local_digest:
        return "needs_sync"

    base = get_base(device_name, game_name)
    hollow = read_meta(nas_game).get("digest")              # 15.9.22: before the next question: a record without files, when Current is not there
    has_nas = (nas_game / "Current").exists()
    nas_meta = read_meta(nas_game) if has_nas else {}
    nas_digest = nas_meta.get("digest")
    cut_off = unfinished_upload(nas_game, device_name)      # 15.9.0

    if cut_off == "busy" or being_uploaded(nas_game, device_name) and nas_digest != local_digest:
        return "busy"

    if nas_digest == local_digest:
        make_whole(local_game, nas_game, device_name)
        repair_damaged(local_game, nas_game, device_name)       # 15.9.12
        set_base(device_name, game_name, local_digest)
        upload_settled(device_name, game_name, False, nas_game)
        send_versions(local_game, nas_game) if whole_list else None
        return "same"

    if cut_off:
        has_nas, nas_digest = False, None      # nothing there that counts, whatever its record says: this backup makes it whole
    elif has_nas and not nas_digest:
        nas_digest = current_digest(nas_game, game_name) if whole_list else None      # an old v12 folder: Sync adopts it once

        if not nas_digest:
            return "nas_changed" if whole_list else "needs_sync"

        nas_meta = read_meta(nas_game)

        if nas_digest == local_digest:
            set_base(device_name, game_name, local_digest)
            upload_settled(device_name, game_name, False, nas_game)
            send_versions(local_game, nas_game)
            return "same"

    chosen = (load_conflicts(device_name).get(game_name) or {}).get("keep") == "mine"      # 14.8.20

    if nas_digest and own.get("part_of") == nas_digest:
        return "same"                # 15.8.1: the part of the NAS copy that this device can hold, unchanged

    if nas_digest and nas_digest != base and record_digest(nas_game, nas_digest) == local_digest:
        set_base(device_name, game_name, nas_digest)        # 15.9.0: the same save, its record is from before 15.0
        return "same"

    if nas_digest and nas_digest != base and (nas_meta.get("last_device") != device_name or base is None and not chosen and not by_date):
        return "nas_changed"         # another device saved since we last synced - launch / restore decides. 16.0: or nobody here knows that save

    if nas_digest and nas_digest != base and not chosen and (same_as_base(base, local_digest, [local_game, nas_game]) or base and own.get("part_of") == base):
        return "nas_changed"         # nothing new here since the last sync, so the NAS counts, also when it was put back to an older save of this device (16.9: here as in Sync)

    if has_nas:
        local_time, nas_time = backup_time(read_meta(local_game)), backup_time(nas_meta)

        # The NAS still holding exactly what this device synced last means the local copy is simply newer work - unless that save was FETCHED from another device
        # (14.8.19): then the local backup may still be the one from before the fetch, and went back over the fetched save at the next game start.
        # 15.9.0: nor when this device's own newer save went straight to the NAS (one clock wrote both times): the local folder is behind it.
        last, fetched = nas_digest == base, nas_digest == base and nas_meta.get("last_device") != device_name
        # 16.9: two backups of one second: after a game the one just made is the later one; Sync cannot know it and leaves them alone (it stays named as waiting).
        older = nas_time is not None and local_time is not None and (local_time < nas_time if last and not fetched and not whole_list
                                                                     else local_time <= nas_time + (0 if fetched and not whole_list else 1))

        if local_time is None or older and not (chosen and last):
            return "stale_local"     # the local copy is OLDER than what is on the NAS, or nobody knows how old (16.9: here as in Sync): never pushed over it

        if not chosen:                                      # 16.0: a save that lost almost everything
            holds_less_there(game_name, device_name, local_game, nas_game, nas_digest, game, settings)

        if place_came_back(game_name, device_name, local_game, nas_game) or stop_wrong_upload(game_name, device_name, local_game, nas_game):
            return "nas_changed"

    UPLOAD["stage"] = "writing the in-progress marker"
    half = has_nas and half_there(nas_game)                 # 16.9
    marker = claim_upload(nas_game, device_name, nas_digest if has_nas and nas_meta.get("digest") else hollow)      # 15.9.22

    if marker is None:
        return "busy"

    if has_nas and (half or chosen and nas_meta.get("last_device") != device_name or not held_here(local_game, nas_game)):
        # 15.8.1: "the one you do not pick is kept in Versions"; 15.9.0: also this device's own save when it was backed up straight to the NAS
        UPLOAD["stage"] = "keeping the save that is there"
        keep_shared_version(nas_game, whole=not half)

    if cut_off:
        replace_unfinished(local_game, nas_game, cut_off)
    else:
        mirror_folder(local_game / "Current", nas_game / "Current", own.get("not_counted") if has_nas else ())

    for extra in (FILES_NOTE, "Save Information.txt", "meta.json"):          # meta.json last
        if (local_game / extra).exists():
            UPLOAD["stage"] = f"writing {extra}"
            copy_atomic(local_game / extra, nas_game / extra)

    UPLOAD["stage"] = "finishing"
    unlink_retry(marker, must=False)
    set_base(device_name, game_name, local_digest)
    upload_settled(device_name, game_name, True, nas_game)
    send_versions(local_game, nas_game) if whole_list else None      # older versions last: a problem here must not undo the save
    tell_others(nas_game, device_name, game_name, local_digest)      # 16.0
    return "pushed"


def send_versions(local_game, nas_game):
    """16.9: push_versions after a save that is on the NAS: a problem with an old version is no failure of the save. It is noted, or Sync all would never look at them again."""
    try:
        push_versions(local_game, nas_game)
    except OSError as error:
        VERSIONS_FAILED.add(local_game.name)
        log.warning("The older versions were not copied to the NAS (%s). They follow next time.", error)


def checked_notes(device_name):
    """15.9.12: what the daily check of the backups noted (healthcheck.verify_some): {game folder on the NAS: {"when", "bad"}}."""
    try:
        data = json.loads(state_path("checked.json", device_name).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def known_damaged(device_name, folder_name):
    """
    Was this shared copy found damaged (files gone or changed)? Its record still fits the save, so every comparison by record said "no changes", and
    nobody ever put it right: three games had an empty folder on the NAS for two months.
    """
    entry = checked_notes(device_name).get(folder_name)
    return bool(isinstance(entry, dict) and entry.get("bad"))


def damage_repaired(device_name, folder_name):
    notes = checked_notes(device_name)

    if isinstance(notes.get(folder_name), dict) and notes[folder_name].get("bad"):
        notes[folder_name]["bad"] = ""
        write_json_atomic(state_path("checked.json", device_name), notes, ensure_ascii=False)
        log.info("%s: the damaged backup on the NAS was made right again.", folder_name)

        try:                                                # 16.1: its line in NEEDS YOU stayed until the next daily check
            sys.path.insert(0, str(SCRIPT_DIR)) if str(SCRIPT_DIR) not in sys.path else None
            import pcwatch
            pcwatch.forget_problem(sys.modules[__name__], device_name, f"damaged {folder_name}")
        except Exception:
            plog.debug("the note of a damaged backup was not taken away", exc_info=True)


def repair_damaged(local_game, nas_game, device_name):
    """15.9.12: a damaged shared copy gets the files of its record back, when this device's own backup is that very save. What is there goes to Versions."""
    if not known_damaged(device_name, nas_game.name) or (nas_game / PUSH_MARKER).exists():
        return

    own, record = read_meta(local_game).get("digest"), read_meta(nas_game).get("digest")

    if not own or own != record or folder_digest(list_files(local_game / "Current", [], [])) != own or read_meta(local_game).get("not_counted"):
        return

    marker = claim_upload(nas_game, device_name, record)    # 15.9.27: the other device may just begin to send its save

    if marker is None:
        return

    files, there = list_files(local_game / "Current", [], []), list_files(nas_game / "Current", [], [])
    log.warning("%s: the backup on the NAS was found damaged. It is made right now from the backup on this device: %d file(s), %s. This can take minutes.",
                nas_game.name, len(files), human_size(sum(path.stat().st_size for path in files.values())))      # 15.9.32: it took 11.5 minutes without a word

    if there:
        log.info("    First what is there now goes to Versions: %d file(s).", len(there))
        keep_shared_version(nas_game, how_far_line(len(there), "to Versions"), whole=False)

    remove_first(nas_game / "Current", [name for name in there if name not in files], files)
    copied = how_far_line(len(files), "made right")

    for name, path in files.items():                        # each file: a damaged one may have the size and date of the right one
        if name not in there:
            make_room(nas_game / "Current" / name, nas_game / "Current")

        copy_atomic(path, nas_game / "Current" / name)
        copied()

    mirror_folder(local_game / "Current", nas_game / "Current")                 # and nothing else in it
    unlink_retry(marker, must=False)
    damage_repaired(device_name, nas_game.name)


def make_whole(local_game, nas_game, device_name):
    """
    15.9.5: the record on the NAS is of the save in this device's own backup, but an upload of another save to it stopped halfway: its files are
    a mix, and nobody repaired it ("the same" went by the record). The files of the record are put back; the other save is on its own device.
    """
    marker = nas_game / PUSH_MARKER

    if not marker.exists() or being_uploaded(nas_game, device_name) or read_meta(local_game).get("not_counted") or (local_game / PUSH_MARKER).exists():
        return

    if not read_meta(nas_game).get("digest") or read_meta(nas_game)["digest"] != read_meta(local_game).get("digest"):
        return                                              # this device's backup is not the save of that record

    half = half_there(nas_game)

    if claim_upload(nas_game, device_name, read_meta(local_game)["digest"]) is None:      # 15.9.27
        return

    log.warning("%s: an upload to the NAS copy had stopped halfway - it is made whole again.", nas_game.name)

    if half and list_files(nas_game / "Current", [], []):   # 16.9: only the record may have been missing, and then it is a whole save that is nowhere else
        keep_shared_version(nas_game, whole=False)

    mirror_folder(local_game / "Current", nas_game / "Current")
    unlink_retry(marker, must=False)


def held_here(local_game, nas_game):
    """15.9.0: does this device's own backup folder have the save that is on the NAS now? By name, size and date (a copy keeps both)."""
    there = list_files(nas_game / "Current", [], [])

    try:
        for folder in (p for p in (local_game / "Versions").iterdir() if p.is_dir() and not p.name.endswith(".partial")):
            mine = {name: path for name, path in list_files(folder, [], []).items() if name != PIN_FILE}

            if set(mine) == set(there) and all(quick_same(path, there[name]) for name, path in mine.items()):
                return True
    except OSError:
        pass

    return not there


def mark_busy(nas_game, device_name):
    """Tells other devices 'an upload to this game is in progress' (they skip their cloud check while the marker is fresh)."""
    nas_game.mkdir(parents=True, exist_ok=True)
    marker = nas_game / PUSH_MARKER

    with open(marker, "w", encoding="utf-8") as f:
        json.dump({"device": device_name, "started": datetime.now().isoformat(timespec="seconds"), "pid": os.getpid()}, f)

    return marker


def sync_game_folder(local_game, primary, device_name, game=None, settings=None):
    """
    One game of Sync: push_to_nas sends this device's local backup when that is safe; here its answer is only put into the words that Sync counts by.
    Returns (status, game name); status is pushed, same, nas_newer, stale_local, busy, unfinished, linked or conflict.
    """
    nas_game = game_dir(primary, local_game.name)
    own = read_meta(local_game)
    game_name = own.get("game") or local_game.name
    status = push_to_nas(game_name, local_game, nas_game, device_name, False, game, settings, whole_list=True)

    if status == "needs_sync":
        return "stale_local", game_name          # no files and no record here: nothing to send

    if status != "nas_changed":
        return status, game_name

    nas_digest, base = read_meta(nas_game).get("digest"), get_base(device_name, game_name)

    if own.get("seeded"):                        # 15.9.0: the NAS's save from before this device's first backup, which did not finish
        return "same" if own.get("digest") == nas_digest else "nas_newer", game_name

    if nas_digest and nas_digest == base:
        return "conflict", game_name             # this save waits: a place that came back, or not this game's save

    if (load_conflicts(device_name).get(game_name) or {}).get("keep") != "mine" and (
            same_as_base(base, read_meta(local_game).get("digest"), [local_game, nas_game]) or base and own.get("part_of") == base):
        return "nas_newer", game_name

    return "conflict" if backup_time(own) is not None else "stale_local", game_name      # without a time: an old v12 folder, nothing to decide


def conflict_state(game, settings, platform, device_name, primary):
    """
    15.9.0: Sync (also the Deck's timer and the watcher) found two different backups. It only said so in its log; now the game waits in
    NEEDS YOU, unless the save itself is the NAS's by now ("uptodate": then only the local backup was behind, and it is made again).
    """
    if game is None:
        return None                                         # not in Games.json any more: there is no save here to choose

    name, game = game["Name"], newest_switch_copy(game, platform)

    try:
        state, details = analyze_for_pull(game, settings, platform, device_name, primary)
    except Exception:
        log.exception("%s: could not compare the save with the NAS copy", name)
        return None

    if state == "uptodate" and not game.get("SwitchCopies"):      # emulators kept apart: the backup may be the other one's save
        set_base(device_name, name, details["remote_digest"])
        renew_local_backup(game, settings, platform, device_name, read_meta(details["game_folder"]))
        note_conflict(device_name, name, None)
        return state

    if state not in ("nopath", "nocloud", "busy", "linked") and name not in waiting_conflicts(device_name):
        note_conflict(device_name, name, details.get("further") or "changed on both devices")

    return "conflict" if state == "uptodate" else state


@in_turn
def cmd_sync(args, config, platform):
    """
    Pushes backups made while the NAS was unreachable or slow (the local fallback) to the NAS.
      - game not on the NAS yet            -> copied
      - NAS unchanged since we last synced -> NAS Current replaced by ours
      - NAS has a newer save               -> left alone (launch / restore will pull it)
      - both changed                       -> left alone and listed, nothing is lost
    """
    settings = config.get("Settings", {})
    device_name = get_device_name(settings, platform)
    setup_logging("Sync", device_name)
    primary, fallback = get_roots(settings, platform)

    if holiday_mode(settings, platform):
        log.error("Holiday mode is on - backups stay local. Switch it off in Settings (G) when you are home, then Sync.")
        return 1

    if not primary or not fallback:
        log.error("Sync needs both BackupRoots and FallbackRoots set for %s.", platform)
        return 1

    if not reachable(primary):
        log.error("Main backup folder not reachable: %s", primary)
        return 1

    if not reachable(fallback):
        log.info("No local fallback folder yet - nothing to sync.")
        return 0

    log.info("Comparing LOCAL backups (%s)", fallback)
    log.info("        with NAS backups   (%s)", primary)
    log.info("(Your original game save folders are not touched by sync.)")
    log.info("")
    pushed, pushed_names = 0, []
    REFRESHED.clear()                                       # 16.1
    nas_newer = []
    conflicts = []
    failed = []
    not_now = []
    reasons, went = {}, set()                               # went (16.0): on the NAS now
    stale = 0
    known_there = set()                                     # 15.9.1: games of which the NAS has this save or a newer one
    folders = [f for f in game_folders(fallback) if (f / "Current").exists()]
    by_folder = {game_dir(fallback, g["Name"]).name: g for g in config.get("Games", [])}
    sent, in_step = read_sent(device_name), 0               # 15.9.7
    quick = getattr(args, "quick", False)                   # Sync all: its second step looks at every game on the NAS
    only = getattr(args, "only", None)                      # 16.10: {games}: a button that sends these; it compared every game first (3 minutes for one)
    folders = folders if only is None else [f for f in folders if (read_meta(f).get("game") or f.name) in only]
    there = {f.name for f in game_folders(primary)} if quick else set()
    synced, chosen = (read_state(device_name), {n for n, e in load_conflicts(device_name).items() if e.get("keep") == "mine"}) if quick else ({}, set())
    later = linked_pending(device_name)                     # 16.0

    with Progress("Sending local backups to the NAS", total=len(folders)) as bar:
        for number, local_game in enumerate(folders, start=1):
            if quick and in_step_already(local_game, there, synced, sent, chosen):
                in_step += 1
                went.add(by_folder.get(local_game.name, {}).get("Name"))
                bar.step(local_game.name)
                continue

            called = said_name(by_folder.get(local_game.name, {}).get("Name") or local_game.name, config.get("Games", []))      # 16.1
            log.info("[%d/%d] %s", number, len(folders), called)
            bar.step(local_game.name)

            if by_folder.get(local_game.name, {}).get("Name") in later:      # 16.0: fetched under its other name a moment ago; the other device is sending this one
                log.info("    the same game was fetched a moment ago in another program: this one follows in a few minutes")
                continue

            try:
                if local_game.name in by_folder:
                    renew_before_sending(by_folder[local_game.name], settings, platform, device_name)      # 15.8.1
                    follow_line(by_folder[local_game.name], settings, platform, device_name)      # 16.0

                status, game_name = sync_game_folder(local_game, primary, device_name, by_folder.get(local_game.name), settings)
            except Exception as error:                      # push_to_nas has noted that nothing works at it any more
                log.exception("FAILED: %s (the other games are still being synced)", called)
                failed.append(local_game.name)
                reasons[by_folder.get(local_game.name, {}).get("Name") or local_game.name] = error      # 15.9.33
                continue

            if status in ("same", "pushed"):
                went.add(game_name)

            if status in ("same", "pushed") and local_game.name not in VERSIONS_FAILED:
                sent[local_game.name] = versions_here(local_game)

            # an older local backup, but not one made in the same second as the NAS's: that one is still only here
            if status in ("same", "nas_newer") or status == "stale_local" and not local_backup_waiting(local_game, game_dir(primary, local_game.name)):
                known_there.add(game_name)

            if status == "pushed":
                log.info("    local backup copied to the NAS")
                pushed += 1
                pushed_names.append(game_name)
            elif status == "nas_newer":
                nas_newer.append(game_name)
            elif status == "stale_local":
                stale += 1
            elif status == "linked":                        # 16.0
                not_now.append((game_name, linked_hold(device_name, game_name) or "the same game waits for your choice first"))
            elif status in ("busy", "unfinished"):
                not_now.append((game_name, "another device is uploading this game right now" if status == "busy" else
                                "its last local backup stopped halfway. Back the game up again"))
            elif status == "conflict":
                state = conflict_state(by_folder.get(local_game.name), settings, platform, device_name, primary)      # 15.9.0

                if state == "uptodate":
                    log.info("    the save here is the one on the NAS: the local backup was brought up to date")
                elif state == "busy":
                    not_now.append((game_name, "another device is uploading this game right now"))
                else:
                    conflicts.append(game_name)

    try:                                                    # 15.9.7: what Sync all need not ask about the next time
        write_json_atomic(sent_file(device_name), sent, ensure_ascii=False)
    except OSError:
        plog.debug("sync: the versions that were sent were not noted", exc_info=True)

    if in_step:
        log.info("Nothing waits in the local backups of %d other game(s).", in_step)

    try:                                                    # 15.9.1: or the main menu would call them "not on the NAS yet"
        sys.path.insert(0, str(SCRIPT_DIR))
        import sendwaiting
        differ = sendwaiting.not_synced(sys.modules[__name__], settings, platform, device_name)
        sendwaiting.note_old(sys.modules[__name__], device_name, {n: digest for n, (_, digest) in differ.items() if n in known_there})
    except Exception:
        plog.debug("sync: what waits was not noted", exc_info=True)

    LAST_SYNC["sent"] = pushed                              # 16.0
    LAST_SYNC["names"] = pushed_names                       # 16.1
    note_trouble(device_name, "send", {**reasons, **{name: why.partition(".")[0] for name, why in not_now if why.startswith("its last")}}, went=went)      # 15.9.33: "busy" passes by itself
    log.info("")
    log.info("Sync finished: %d game(s) pushed to the NAS", pushed)

    if stale:
        log.info("%d old local backup(s) were OLDER than the NAS copies and were left alone.", stale)

    for game_name in nas_newer:
        log.info("NAS already has a newer save (will be pulled when you launch / restore): %s", said_name(game_name, config.get("Games", [])))

    for game_name, why in not_now:                          # 15.9.0
        log.warning("Not sent now: %s (%s)", said_name(game_name, config.get("Games", [])), why)

    for game_name in conflicts:
        log.warning("CONFLICT - both changed, left alone: %s  (choose in NEEDS YOU, or use Restore and pick the one you want)", said_name(game_name, config.get("Games", [])))

    if not quick or getattr(args, "alone", False):          # 16.0: Sync all does it at its own end. alone (16.3): the panel, while a game is open: only this half, but as quick
        finish_linked(config, platform, ())

    if failed:
        log.warning("COULD NOT SYNC (see the log above, they are tried again next time): %s", "; ".join(failed))

    return 1 if failed else 0


# ----------------------------------------------------------------------
# Launch wrapper (cloud-save style): check before the game, back up after
# ----------------------------------------------------------------------
def prompt_choice(title, message, labels):
    """
    Asks the user to pick one of the labels. Returns the index, or None if
    there was no way to ask. Uses the terminal if there is one, otherwise a
    pop-up (kdialog / zenity on the Deck, a Windows message box on the PC).
    """
    if BIG_STATE.get("ask") or (sys.stdin is not None and sys.stdin.isatty() and not launched_by_steam()):
        print()
        print(message)
        print()

        for number, label in enumerate(labels, start=1):
            print(f"  {number}. {label}")

        while True:
            answer = ask("Select: ").strip()

            if answer.isdigit() and 1 <= int(answer) <= len(labels):
                return int(answer) - 1

            if answer == "":
                return None

    if shutil.which("kdialog"):
        command = ["kdialog", "--title", title, "--yes-label", labels[0], "--no-label", labels[1]]

        if len(labels) > 2:
            command += ["--cancel-label", labels[2], "--yesnocancel", message]
        else:
            command += ["--yesno", message]

        try:
            return {0: 0, 1: 1, 2: 2}.get(subprocess.run(command, timeout=120).returncode)
        except subprocess.TimeoutExpired:
            return None

    if shutil.which("zenity"):
        command = ["zenity", "--question", "--title", title, "--text", message,
                   "--ok-label", labels[0], "--cancel-label", labels[1], "--width", "500"]

        try:
            return 0 if subprocess.run(command, timeout=120).returncode == 0 else 1
        except subprocess.TimeoutExpired:
            return None

    try:
        import tkinter
        from tkinter import messagebox

        root = tkinter.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        text = message + "\n\nYes = " + labels[0] + "\nNo = " + labels[1]

        if len(labels) > 2:
            text += "\nCancel = " + labels[2]

        answer = messagebox.askyesnocancel(title, text)
        root.destroy()

        if answer is True:
            return 0

        if answer is False:
            return 1

        return 2 if len(labels) > 2 else 1
    except Exception:
        return None


def unchanged_since_sync(game, settings, platform, device_name, save_set, digest, shared_folder_of_game):
    """
    Is the save here still the one that was last in step? 15.9.0: also with a base from before 15.0, and when this device holds more or
    less than that copy counted (part_of). Not after "keep mine": you chose this save, so another one that came since is asked about.
    """
    name, fallback = game["Name"], get_roots(settings, platform)[1]
    base = get_base(device_name, name)

    entry = load_conflicts(device_name).get(name) or {}

    if entry.get("keep") == "mine" or entry.get("why") == CHOSEN_BEFORE:
        return False

    return holds_part(name, settings, platform, digest, base) or same_as_base(
        base, digest, [shared_folder_of_game] + ([game_dir(fallback, name)] if fallback else []), save_set.folders()) or only_left_out(game, settings, platform, shared_folder_of_game)


def only_left_out(game, settings, platform, nas_game):
    """16.0: a linked game: does this save differ from the NAS copy only in files that belong to one program (instep.only_left_out)? Never raises."""
    try:
        if not any(isinstance(group, dict) and group.get("Exclude") for group in settings.get("StepGroups") or ()) or not settings.get("KeepInStep", True):
            return False

        import instep
        return instep.only_left_out(sys.modules[__name__], game, settings, platform, nas_game)
    except Exception as error:
        plog.warning("INSTEP   %s: could not look at the files of one program only (%s)", game.get("Name"), error)
        return False


def describe_side(count, size, newest):
    return f"newest file {format_time(newest)}, {count} file(s), {human_size(size)}"


def pre_launch_check(game, settings, platform, device_name, called=None):
    """
    Cloud-save style check before the game starts. Returns True to carry on
    launching, False to cancel the launch.
      - Other device saved since we last synced, and we did not change anything -> pull it
      - We changed it, other device did not                                      -> keep ours
      - BOTH changed (or no history yet and theirs is newer)                      -> ask
    called (16.0): the name of the game that is started, when this is its other entry (the same game in another program): the question names that one.
    ConflictPolicy (per game or in Settings): Furthest (default since 15.9.2: furthest_side, else it asks), Ask, AutoNewest, AlwaysLocal.
    """
    save_set = get_save_set(game, settings, platform)

    if not save_set:
        return True

    name = game["Name"]
    root, using_fallback = choose_backup_root(settings, platform)

    if root is None or using_fallback:
        log.warning("Main backup folder (NAS) not reachable - skipping the cloud check.")
        return True

    if linked_hold(device_name, name):                      # 16.0
        log.warning("%s: %s. Nothing is fetched before that.", name, linked_hold(device_name, name))
        return True

    state, details = verdict(game, settings, platform, device_name, root)      # 16.8: the launch had its own copy of these rules, and repairs of the one did not reach it

    if state == "nopath":
        return True

    if state == "linked":                                   # a step was made meanwhile
        log.warning("%s: %s. Nothing is fetched before that.", name, details["why"])
        return True

    if state == "nocloud":
        if details.get("unfinished"):                       # 15.9.0
            log.warning("The first upload of this save was cut off - the cloud copy is not used. The next backup makes it whole.")
        else:
            log.info("No cloud backup of this game yet.")

        return True

    if state == "busy":
        log.warning("Another device is still uploading this save - skipping the cloud check this time.")
        return True

    game_folder, current = details["game_folder"], details["current"]
    remote_digest, remote_device, local_files = details["remote_digest"], details["device"], details["local_files"]

    if state == "uptodate":
        log.info("This device already has the latest save.")
        set_base(device_name, name, remote_digest)
        note_conflict(device_name, name, None)              # 15.9.0: as Sync all does: nothing left to choose
        return True

    if state == "local_ahead" and "remote_files" not in details:
        log.info("This device has changes that are not backed up yet - they will be backed up after the game.")
        return True

    chosen = False                                          # 16.0: by you, or by the policy
    remote_files, behind, further = details["remote_files"], details["behind"], details.get("further", "")

    if not remote_files:                                    # a record without files: nothing to fetch and nothing to ask about
        return True

    remote_newest, local_newest = details["remote_newest"], details["local_newest"]
    local_size = sum(p.stat().st_size for p in local_files.values())

    if state == "pull":
        use_remote = True
        log.info("%s saved a newer version and nothing changed here - pulling it." if local_files else "No local save found - pulling the save from %s.", remote_device)
    else:
        both_changed = get_base(device_name, name) is not None

        if state == "local_ahead":
            log.info("No sync history yet, and this device's save is newer - keeping it.")
            set_base(device_name, name, remote_digest)

            if conflict_policy(game, settings) == "AutoNewest" and not never_by_date(device_name, name):
                keep_this_save(game, settings, platform, device_name)      # 16.0: chosen by that policy, as below: hold_smaller does not ask about it

            return True

        policy = conflict_policy(game, settings)

        if policy == "AlwaysLocal":
            log.info("ConflictPolicy AlwaysLocal - keeping this device's save.")
            set_base(device_name, name, remote_digest)
            return True

        if policy in ("AutoNewest", "Furthest") and never_by_date(device_name, name):
            log.warning("%s waits for your choice (NEEDS YOU) - keeping this device's save, whatever its date.", name)
            return True

        was_read = {}
        side, said = (furthest_side(game, local_files, remote_files, game_folder, remote_device, behind, was_read)       # 15.9.0
                      if policy == "Furthest" else (None, ""))

        if policy == "AutoNewest":
            use_remote = remote_newest > local_newest
            log.info("ConflictPolicy AutoNewest - %s.", "using the cloud save" if use_remote else "keeping this device's save")
        elif side:
            if not enter_point_of_no_return():
                log.warning("The game has already started - nothing was changed (further: %s).", "the cloud save" if side == "nas" else "this device's save")
                return True

            use_remote, chosen = side == "nas", True
            show_status(f"{called or name}: {said}")
        else:
            less = shrunk(device_name, name)                # 16.0
            why = (f"The save on this device {holds_less(less)}." if less else
                   "The save on this device is newer, but it was " + further + "." if further else
                   "The save on this device is older than the cloud save." if behind else
                   "Both devices changed this save since they last synced."
                   if both_changed else "A newer save was found in the cloud.")

            if said:
                log.info("%s: %s", name, said)
                why += f"\n{said}"

            # 16.0: what was read already, or a look of two seconds; never a second look at the NAS
            short = compare_short(game, local_files, remote_files, ("this device", str(remote_device)), 2, was_read) if was_read or not (said or further) else ""
            message = (f"{called or name}\n\n{why}\n\n{short}"
                       f"This device ({device_name}):\n  {describe_side(len(local_files), local_size, local_newest)}\n\n"
                       f"Cloud save from {remote_device} (backed up {format_time(read_last_backup(game_folder))}):\n"
                       f"  {describe_side(len(remote_files), sum(p.stat().st_size for p in remote_files.values()), remote_newest)}\n\n"
                       f"Whichever you do not pick is kept in Versions.")
            labels = [f"Use the cloud save ({remote_device})", "Keep this device's save", "Cancel launch"]

            if not enter_point_of_no_return():
                log.warning("The game has already started - not asking about the cloud save now (nothing was changed).")
                return True

            message += "\n\n" + conflict_why(game, settings, platform, device_name,                                      # 15.9.1: the game waits by now
                                             {"local_newest": local_newest, "game_folder": game_folder, "behind": behind})
            choice = prompt_choice(f"Save conflict - {called or name}", message, labels)

            if choice == 2:
                log.info("Launch cancelled by the user.")
                return False

            if choice is None:
                log.warning("Could not ask which save to use - keeping this device's save for now.")

                if further and name not in waiting_conflicts(device_name):      # 15.9.1: it is not sent before you choose
                    note_conflict(device_name, name, further)

                return True

            use_remote, chosen = choice == 0, True

    if not use_remote:
        log.info("Keeping this device's save (the cloud copy stays in Versions after the next backup).")
        set_base(device_name, name, remote_digest)
        keep_this_save(game, settings, platform, device_name)       # 14.8.20: or an unchanged save would never go up
        settle_linked(game, "mine", settings, platform, device_name)      # 16.0: one question, also for its other entry
        return True

    seen = upload_state(game_folder)                        # 16.0

    if not nas_copy_complete(game_folder, remote_files):
        log.warning("The cloud copy does not match its record (an upload may have been cut off) - keeping this "
                    "device's save. The next backup from %s repairs the cloud copy.", remote_device)
        return True

    if not enter_point_of_no_return():
        log.warning("The game has already started - not copying the cloud save in now (nothing was changed).")
        return True

    changes = describe_fetch(remote_files, local_files, current, game, save_set, settings, platform)
    copied = apply_restore(game, settings, platform, device_name, save_set,
                           remote_files, local_files, changes, True, seen=seen)

    if copied is None:
        log.warning("The cloud save was not put in place - keeping this device's save.")
    else:
        log.info("Pulled %d file(s) from %s.", copied, remote_device)
        set_base(device_name, name, remote_digest)
        note_conflict(device_name, name, None)              # 14.8.20: settled
        note_event(device_name, "fetched", name, by=remote_device or "another device")      # 16.0

        if chosen:
            note_event(device_name, "chosen", name, by=remote_device or "another device")
            settle_linked(game, "nas", settings, platform, device_name)      # 16.0

    return True


# Before the game starts (cmd_launch): once the check is asking you, or copying a save into place, the game waits for
# it to finish. If the time limit already started the game, the check must not ask or copy any more.
LAUNCH_TURN_SECONDS = 10                                    # 15.9.0: this long a launch waits for another program's backup or sync
LAUNCH_GATE = {"busy": False, "abandoned": False}
LAUNCH_GATE_LOCK = threading.Lock()


def enter_point_of_no_return():
    """Called just before asking you or copying a save in. False = the game already started, so do nothing."""
    with LAUNCH_GATE_LOCK:
        if LAUNCH_GATE["abandoned"]:
            return False

        LAUNCH_GATE["busy"] = True
        return True


def leave_point_of_no_return():
    with LAUNCH_GATE_LOCK:
        LAUNCH_GATE["busy"] = False


def pid_alive(pid):
    """Is the program with this process number still running? (Windows and Linux)"""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False

    if pid <= 0:
        return False

    if sys.platform.startswith("win"):
        result = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True, creationflags=NO_WINDOW)
        return str(pid) in result.stdout

    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def launch_lock_path(device_name, game_name):
    return state_path(f"launch-{safe_name(game_name)}.lock", device_name)


def remove_lock(lock):
    """15.9.5: a virus scanner may hold such a small file for a moment; left behind, the session was listed as not saved."""
    for attempt in range(10):
        try:
            lock.unlink(missing_ok=True)
            return
        except PermissionError:
            if attempt == 9:
                raise

            time.sleep(0.1)


def claim_launch(device_name, game_name):
    """
    One 'launch' per game per device: returns the lock file when this launch owns the game, or None when another
    launch of the same game is still running here (then this one starts the game without its own save sync, so two
    wrappers never back up or pull the same save at once).
    """
    lock = launch_lock_path(device_name, game_name)

    try:
        if lock.exists() and pid_alive(lock.read_text(encoding="utf-8").strip()):
            return None

        lock.parent.mkdir(parents=True, exist_ok=True)
        lock.write_text(str(os.getpid()), encoding="utf-8")
        return lock
    except OSError:
        return lock                  # cannot tell: behave as before


PLAYING_MARKER = ".playing.json"
PLAYING_FRESH_SECONDS = 300              # a heartbeat older than 5 minutes means that device stopped (or crashed)


def playing_elsewhere(game_folder, device_name):
    """(device, started) when ANOTHER device says it is playing this game right now, else None."""
    marker = Path(game_folder) / PLAYING_MARKER

    try:
        if age_there(marker) > PLAYING_FRESH_SECONDS:
            return None

        with open(marker, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None

    if data.get("device") == device_name:
        return None

    return data.get("device") or "another device", data.get("started") or "?"


def start_playing_marker(game_folder, device_name):
    """
    Writes '<game>/.playing.json' on the NAS and refreshes it every minute while the game runs, so the other device
    can warn before starting the same game. Returns a stop function. Never stops the game if the NAS is gone.
    """
    marker = Path(game_folder) / PLAYING_MARKER
    stop = threading.Event()
    started = datetime.now().isoformat(timespec="seconds")

    def beat():
        try:
            write_json_atomic(marker, {"device": device_name, "started": started,
                                       "heartbeat": datetime.now().isoformat(timespec="seconds")})
        except OSError:
            pass

    def loop():
        while not stop.wait(60):
            beat()

    if not reachable(Path(game_folder).parent) or playing_elsewhere(game_folder, device_name):
        return lambda: None              # NAS gone, or the other device's marker is fresh: leave its marker alone

    beat()
    threading.Thread(target=loop, daemon=True).start()

    def finish():
        stop.set()
        clear_playing_marker(game_folder, device_name)

    return finish


def clear_playing_marker(game_folder, device_name):
    """Removes this device's own '.playing.json' (never another device's)."""
    marker = Path(game_folder) / PLAYING_MARKER

    try:
        with open(marker, "r", encoding="utf-8") as f:
            mine = json.load(f).get("device") == device_name

        if mine:
            marker.unlink()
    except (OSError, ValueError):
        pass


# ---------------------------------------------------------------- the watcher (14.8.17)
# Closing a game with Steam's "Exit game" in gaming mode ends everything Steam started, this program included, so the
# backup after the game never ran. 'launch' therefore starts a second, tiny copy of this program outside Steam's
# reach. It only waits. When 'launch' ended by itself there is nothing to do; when it was killed (its lock file is
# still there) the watcher waits until the game is gone and does what 'launch' would have done.
def process_stamp(pid, proc="/proc"):
    """When this process started, as text (Linux), so a later process with the same number is not taken for it."""
    try:
        fields = (Path(proc) / str(pid) / "stat").read_text(encoding="utf-8", errors="replace").rsplit(")", 1)[1].split()
        return "" if fields[0] == "Z" else fields[19]
    except (OSError, IndexError):
        return ""


def game_needle(command):
    """The part of a game's command line to recognise the game by: the rom, else the program. None when unsure."""
    words = [str(word) for word in command]

    while "--" in words:                                    # only what comes after Steam's own wrappers
        words = words[words.index("--") + 1:]

    files = [word for word in words if "/" in word and Path(word).is_file()]
    return files[-1] if files and not files[-1].startswith(("/usr/", "/bin/")) else None


def game_still_running(needle, proc="/proc"):
    """Linux: does any process still have this rom / program on its command line?"""
    if not needle:
        return False

    wanted = needle.encode("utf-8", "surrogateescape")

    for folder in Path(proc).glob("[0-9]*"):
        try:
            if wanted in (folder / "cmdline").read_bytes():
                return True
        except OSError:
            continue

    return False


def watch_file(pid):
    return state_path(f"launch-watch-{int(pid)}.json")


def start_launch_watcher(game_name, command, device_name, group=None):
    """
    Starts the watcher for this launch; True when it runs. Always on the Deck / Linux (14.8.18: 14.8.17 looked for
    Steam's variables first, but Steam gives those to the game only); SAVEMANAGER_WATCH=1 / 0 forces it. systemd-run hands it to the system, so Steam does not see it
    as part of the game; without systemd-run it gets a session of its own. Never stops the game from starting.
    """
    forced = os.environ.get("SAVEMANAGER_WATCH")

    if forced == "0" or (forced != "1" and sys.platform.startswith("win")):
        log.info("No watcher for this launch (%s).", "switched off" if forced == "0" else "this helper is only for the Deck; the PC watcher is something else")
        return False

    try:
        pid = os.getpid()

        for old in state_files("launch-watch-*.json"):
            if time.time() - old.stat().st_mtime > 7 * 86400:
                old.unlink(missing_ok=True)

        write_json_atomic(watch_file(pid), {"pid": pid, "stamp": process_stamp(pid), "game": game_name, "device": device_name, "group": group,
                                            "needle": game_needle(command), "started": datetime.now().isoformat(timespec="seconds"), "clocks": play_clocks()})
        watcher = [sys.executable, str(Path(__file__).resolve()), "launchwatch", str(pid)]
        env = {k: v for k, v in os.environ.items() if not k.startswith(("Steam", "STEAM", "SAVEMANAGER"))
               and k not in ("LD_LIBRARY_PATH", "LD_PRELOAD")}
        quiet = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
        system = None if sys.platform.startswith("win") else shutil.which("systemd-run")

        if system:
            try:
                done = subprocess.run([system, "--user", "--collect", "--quiet", "--unit", f"game-save-manager-watch-{pid}"] + watcher,
                                      timeout=5, **quiet)

                if done.returncode == 0:
                    log.info("Watcher started: the save is backed up even when Steam closes this program with the game.")
                    return True
            except (OSError, subprocess.TimeoutExpired):
                pass

        subprocess.Popen(watcher, start_new_session=True, **quiet)
        log.info("Watcher started (own session): the save is backed up even when Steam closes this program with the game.")
        return True
    except Exception:
        log.exception("Could not start the watcher (carrying on)")
        return False


def launch_was_killed(info):
    """The launch is over but its lock file still names it: it never got to its own backup."""
    try:
        lock = launch_lock_path(info["device"], info["game"])
        return lock.read_text(encoding="utf-8").strip() == str(info["pid"])
    except OSError:
        return False


def watch_launch(pid, pause=2.0, proc="/proc"):
    """
    Waits until the launch with this process number is over, then - if it was killed - until its game is gone too.
    Returns its notes when the backup is still to do (with "ended"), else None. Loads no settings and no games: it
    must not slow the game down.
    """
    try:
        with open(watch_file(pid), "r", encoding="utf-8") as f:
            info = json.load(f)
    except (OSError, ValueError):
        return None

    while pid_alive(pid) and (not info.get("stamp") or process_stamp(pid, proc) == info["stamp"]):
        time.sleep(pause)

    while launch_was_killed(info) and game_still_running(info.get("needle"), proc):
        time.sleep(pause)

    watch_file(pid).unlink(missing_ok=True)

    if not launch_was_killed(info):                         # it ended by itself, or the game was started again
        return None

    info["ended"], info["clocks_ended"] = datetime.now().isoformat(timespec="seconds"), play_clocks()
    return info


def watched_group(info, config, platform):
    """15.2.0: the same for a 'launchgroup' that was killed: every changed game of the group is backed up."""
    settings, device_name = config.get("Settings", {}), info["device"]
    setup_logging("LaunchGroup-" + info["group"] + "-after", device_name)
    log.info("The group %s was closed together with the save manager (Steam's Exit game) - backing it up now.", info["group"])
    counts = {"failed": 1}

    try:
        time.sleep(int(settings.get("WaitAfterGameExitSeconds", 5)))
        counts = count_results(finish_group(group_games(config, platform, info["group"]), config, platform, device_name, info["group"]))
    except Exception:
        log.exception("Backup after the group FAILED")

    if launch_was_killed(info):                             # not when the group was started again meanwhile
        launch_lock_path(device_name, info["game"]).unlink(missing_ok=True)

    text = ", ".join(f"{k}={v}" for k, v in sorted(counts.items())) or "no games"
    plog.info("WATCHED  %s: %s", info["game"], text)
    notify(info["group"], f"Backed up after closing: {text}")
    return 1 if counts.get("failed") else 0


def cmd_launchwatch(args, config, platform):
    """Used by 'launch' itself (see above): the backup after a game whose launch was killed with it."""
    if getattr(args, "handed", False):
        return handed_to_watcher(args.pid, config, platform)      # 15.9.1: the PC

    info = getattr(args, "info", None)

    if not info:
        return 0                                            # nothing to do; the logs still go to the NAS

    if info.get("group"):
        return watched_group(info, config, platform)

    settings = config.get("Settings", {})
    name, device_name = info["game"], info["device"]
    game = next((g for g in config["Games"] if g["Name"] == name), None)
    result, nas_status = "failed", "not attempted"
    setup_logging("Launch-" + name + "-after", device_name)
    log.info("%s was closed together with the save manager (Steam's Exit game) - backing it up now.", name)

    if game is None:
        plog.warning("WATCHED  %s: not in Games.json any more", name)
        return 1

    try:
        time.sleep(int(settings.get("WaitAfterGameExitSeconds", 5)))
        stepped = stepped_switch_games(step_now(settings, platform, "after the game"), config["Games"])      # 15.0.0
        result, nas_status = post_game_backup(game, settings, platform, device_name)

        for other in stepped:
            if other["Name"] != name:
                post_game_backup(newest_switch_copy(other, platform), settings, platform, device_name)

        linked_after_game(game, config, platform, device_name)      # 16.0
    except Exception:
        log.exception("Backup after the game FAILED")

    if launch_was_killed(info):                             # not when the game was started again meanwhile
        primary, _ = get_roots(settings, platform)

        if primary and reachable(primary):
            clear_playing_marker(game_dir(primary, name), device_name)

        if result not in ("failed", "missing"):             # else it stays listed as a session that was not saved
            launch_lock_path(device_name, name).unlink(missing_ok=True)

    record_play(device_name, name, info.get("clocks"), info.get("clocks_ended"), datetime.fromisoformat(info["started"]), datetime.fromisoformat(info["ended"]))
    plog.info("WATCHED  %s: %s, NAS %s", name, result, nas_status)

    if result in ("backed_up", "unchanged"):
        romm_auto_sync(settings, platform, [game], "after the game")

    notify(name, {"backed_up": "Save backed up.", "unchanged": "Save already up to date.",
                  "conflict": "Changed on both devices: open Game Save Manager > NEEDS YOU."}.get(result, f"Backup: {result}")
           + (held_notice(device_name, name) or f" NAS: {nas_status}"))
    return 0 if result in ("backed_up", "unchanged") else 1


def process_running(name):
    """Windows only: is a program with this name still running? (like v12's Get-Process)"""
    if not sys.platform.startswith("win"):
        return False

    exe = name if name.lower().endswith(".exe") else name + ".exe"
    result = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {exe}", "/NH"],
                            capture_output=True, text=True, creationflags=NO_WINDOW)
    output = result.stdout.strip().lower()

    return output != "" and "no tasks are running" not in output


def direct_backup(game, settings, platform, device_name, force):
    """
    Backs up straight to the NAS (used with --force-nas / ForceNAS, or when there is no local
    folder). Falls back to local when the NAS is unreachable or too slow, unless forced.
    """
    primary, fallback = get_roots(settings, platform)
    save_set = get_save_set(game, settings, platform)
    include = game.get("Include", [])
    exclude = list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))
    files = save_set.files(include, exclude) if save_set and save_set.exists() else {}
    total = sum(p.stat().st_size for p in files.values())
    local_ok = bool(fallback and reachable(fallback))

    if force:
        state, nas_root, text = ("fast" if primary and reachable(primary) else "down"), primary, "Forced NAS backup (no speed limit)"
    else:
        state, nas_root, text = nas_state(settings, platform, total, len(files))

    log.info(text)

    if state == "fast":
        timeout = float(settings.get("BackupTimeoutSeconds", 600 if force else 90))
        finished, result = run_with_timeout(
            lambda: backup_game(game, settings, platform, nas_root, device_name, False, False), timeout)

        if finished:
            return result, "NAS direct"

        log.warning("The backup to the NAS did not finish within %d seconds.", timeout)
        state = "slow"

    if local_ok:
        reason = "not reachable" if state == "down" else "too slow right now"
        log.warning("NAS %s - saving to the local backup folder instead.", reason)
        fallback.mkdir(parents=True, exist_ok=True)
        return backup_game(game, settings, platform, fallback, device_name, False, True), "pending (NAS " + reason + ")"

    log.error("NAS %s and there is no local backup folder - save NOT backed up.", state)
    return "failed", "none"


PROGRESS = {"window": None}


class ProgressWindow:
    """A small 'working on it' window (zenity) so you can see that a backup is running after the game closes."""

    def __init__(self, text):
        self.process = None

        if shutil.which("zenity"):
            try:
                self.process = subprocess.Popen(
                    ["zenity", "--progress", "--pulsate", "--no-cancel", "--auto-close", "--width=420",
                     "--title", "Game Save Manager", "--text", text],
                    stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, text=True)
            except OSError:
                self.process = None

    def update(self, text):
        if self.process and self.process.poll() is None:
            try:
                self.process.stdin.write("# " + text.replace("\n", " ") + "\n")
                self.process.stdin.flush()
            except (OSError, ValueError):
                pass

    def close(self):
        if self.process and self.process.poll() is None:
            try:
                self.process.stdin.write("100\n")
                self.process.stdin.flush()
                self.process.stdin.close()
            except (OSError, ValueError):
                pass

            try:
                self.process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.process.kill()


def open_progress(settings, text):
    """Opens the window when Settings.ShowProgressWindow allows it (default: on, except on Windows)."""
    wanted = settings.get("ShowProgressWindow", not sys.platform.startswith("win"))
    PROGRESS["window"] = ProgressWindow(text) if wanted else None


def show_status(text):
    """Writes a status line to the log and, if open, to the progress window."""
    log.info(text)

    if PROGRESS["window"]:
        PROGRESS["window"].update(text)


def close_progress():
    if PROGRESS["window"]:
        PROGRESS["window"].close()
        PROGRESS["window"] = None


def seed_local_from_nas(game, settings, platform, local_game, nas_game, gate=None):
    """
    First local backup of a game on this device while the NAS already holds a DIFFERENT save of it: copy the NAS's
    Current down first, so the new save turns it into a proper Version. Without this the upload would replace the
    NAS copy and nothing anywhere would remember the older save. Does nothing in every other case.
    """
    if (local_game / "Current").exists() or not (nas_game / "Current").exists():
        return False

    nas_meta = read_meta(nas_game)

    if not nas_meta.get("digest"):               # an old v12 folder: Sync adopts those
        return False

    save_set = get_save_set(game, settings, platform)

    if save_set and save_set.exists():
        include = game.get("Include", [])
        exclude = list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))
        files = save_set.files(include, exclude)

        if files and folder_digest(files) == nas_meta["digest"]:
            return False                         # the NAS already has exactly this save

    local_game.mkdir(parents=True, exist_ok=True)
    temp = local_game / "Current.seed"
    shutil.rmtree(temp, ignore_errors=True)
    copy_folder(nas_game / "Current", temp)
    # 15.9.0: "seeded" = not this device's save. A first backup that stopped halfway left this record behind, Sync took it for "the same
    # save on both sides", and the next backup then replaced the other device's save without asking. The record goes first: without a
    # Current it says nothing.
    # gate: when the backup stopped waiting for this copy it goes on by itself, and nothing may be put in its place any more.
    gate = gate or {"lock": threading.Lock(), "late": False}

    with gate["lock"]:
        if gate["late"] or (local_game / "Current").exists():
            shutil.rmtree(temp, ignore_errors=True)
            return False

        write_json_atomic(local_game / "meta.json", dict(nas_meta, seeded=True))
        replace_retry(temp, local_game / "Current")  # renaming a folder works because the target does not exist

    log.info("Fetched the NAS's current save first, so it is kept as a version when this one replaces it.")
    return True


def seed_before_backup(game, settings, platform, primary, fallback):
    """Runs seed_local_from_nas with a time limit and never lets a problem stop the backup."""
    if not (primary and fallback and reachable(primary)):
        return

    gate = {"lock": threading.Lock(), "late": False}

    try:
        run_with_timeout(lambda: seed_local_from_nas(game, settings, platform, game_dir(fallback, game["Name"]),
                                                     game_dir(primary, game["Name"]), gate),
                         float(settings.get("NasPushSeconds", 25)) * 2)
    except Exception:
        log.exception("Could not fetch the NAS copy first (continuing without it)")

    with gate["lock"]:
        gate["late"] = True


@in_turn                                                    # 15.2.0
def post_game_backup(game, settings, platform, device_name, force_nas=False):
    """
    After the game closes: save to the LOCAL folder first (fast, so the save is safe at once),
    then copy what changed to the NAS, waiting at most Settings.NasPushSeconds (default 25).
    If the upload is not done in time we stop waiting; the next launch with a good connection
    (or Sync) finishes it. Returns (result, NAS status text).
    """
    primary, fallback = get_roots(settings, platform)
    force = force_nas or bool(game.get("ForceNAS"))

    if force or not (fallback and reachable(fallback)):
        return direct_backup(game, settings, platform, device_name, force)

    show_status(f"Saving {game['Name']} ...")
    seed_before_backup(game, settings, platform, primary, fallback)
    result = backup_game(game, settings, platform, fallback, device_name, False, True)

    if not primary or not reachable(primary):
        log.warning("NAS not reachable - the save is backed up locally and will be copied to the NAS later.")
        return result, "pending (NAS not reachable)"

    follow_line(game, settings, platform, device_name)      # 16.0
    budget = float(settings.get("NasPushSeconds", 25))
    show_status(f"Saved. Uploading to the NAS (up to {budget:.0f} seconds) ...")
    name = game["Name"]
    finished, status = run_with_timeout(
        lambda: push_game(game, settings, game_dir(fallback, name), game_dir(primary, name), device_name), budget)

    if not finished:
        stage = UPLOAD["stage"]
        log.warning("The upload is taking longer than %d seconds - stopped waiting (it was: %s).", budget, stage)
        log.warning("The save is safe locally. It is copied to the NAS at the next launch with a good connection, or by Sync.")
        return result, f"pending (upload too slow - was {stage})"

    log.info("NAS: %s", status)

    if status == "stale_local":                             # 14.8.20: the save here is an older one: say so and ask
        log.warning("%s: the save here is %s - not uploaded. Choose in NEEDS YOU / Sync all.", name, OLDER_THAN_SHARED)
        note_conflict(device_name, name, OLDER_THAN_SHARED)

    note_refused(game, settings, platform, device_name, primary, status)

    if status in ("pushed", "same"):
        keep = int(game.get("VersionCount") or settings.get("VersionCount", DEFAULT_VERSION_COUNT))
        v_budget = float(settings.get("NasVersionSeconds", 10))
        done, _ = run_with_timeout(
            lambda: push_versions(game_dir(fallback, name), game_dir(primary, name), keep, version_days(game, settings)), v_budget)

        if not done:
            log.info("Older versions are still copying to the NAS - they will finish later. The latest save is already there.")

    return result, status


def held_notice(device_name, name):
    """16.0: for the notice after a game: "" or why this backup is not sent."""
    less = shrunk(device_name, name)
    return (f" It {holds_less(less)}: not sent, it waits for your choice (NEEDS YOU)." if less else
            " Not sent: this game waits for your choice (NEEDS YOU)." if linked_hold(device_name, name) else "")


def notify(title, message):
    """Best-effort desktop pop-up (may not show in gaming mode)."""
    try:
        if shutil.which("notify-send"):
            subprocess.run(["notify-send", title, message], timeout=5)
        elif shutil.which("kdialog"):
            subprocess.run(["kdialog", "--title", title, "--passivepopup", message, "5"], timeout=10)
    except (OSError, subprocess.SubprocessError):
        pass


def detect_game_from_command(command_or_text, games):
    """
    Emulator shortcuts launch ONE rom, and the rom's file name usually contains its Switch title ID
    (...[0100C1F0051B6000].nsp). Returns the matching 'Switch - <game>' entry, or None.
    """
    text = " ".join(command_or_text) if isinstance(command_or_text, (list, tuple)) else str(command_or_text)

    for match in SWITCH_ID.finditer(text):                  # 15.9.0: Switch 2 too (04...)
        title_id = match.group(1).upper()

        for game in games:
            if str(game.get("SwitchTitleID", "")).upper() == title_id:
                return game

    return None


def cmd_launch(args, config, platform):
    """
    python savemanager.py launch [--force-nas] "Game Name" -- <the game's command>
    A problem in the backup logic never stops the game from starting. In gaming mode the
    Steam button stays on Stop until this has finished, then returns to Play.
    """
    settings = config.get("Settings", {})
    device_name = get_device_name(settings, platform)
    command = list(args.command)

    if command and command[0] == "--":
        command = command[1:]

    if not command:
        print("Nothing to launch. Usage: launch \"Game Name\" -- <command>")
        return 1

    log_file = setup_logging("Launch-" + args.game, device_name)
    matches = find_games(config["Games"], args.game) if args.game.lower() != "auto" else []
    game = matches[0] if len(matches) == 1 else None
    detected = detect_game_from_command(command, config["Games"])

    # An emulator shortcut that names a whole-folder entry (or "auto") is switched to the per-game entry
    # when the rom's title ID is in the command line.
    if detected is not None and (game is None or (game.get("Platform") == "Emulators" and not game.get("Virtual")
                                                  and "switch" in game["Name"].lower())):
        log.info("Detected the Switch game from the rom name: %s", detected["Name"])
        game = detected

    # 15.9.35: the entry of an emulator, which stands for many games: all of them are looked after, as launchgroup does. Also when its name is
    # part of another entry's name ("zEmu_PS1 - Duckstation" and "..._SaveStates"): that one was taken, and the memory cards were left out.
    if detected is None and (game is None or game["Name"].lower() != args.game.strip().lower()):
        several = entry_games(config, platform, args.game)

        if several:
            log.info("'%s' stands for %d game(s) here: all of them are looked after.", args.game, len(several))
            return cmd_launchgroup(argparse.Namespace(**{**vars(args), "group": args.game}), config, platform)

    # Windows games often expect to start in their own folder.
    cwd = None

    if sys.platform.startswith("win") and Path(command[0]).is_file():
        cwd = Path(command[0]).parent

    if game is None:
        log.error("Game '%s' not found (or matched several) in Games.json - launching without save sync.", args.game)
        return subprocess.run(command, cwd=cwd).returncode

    game = newest_switch_copy(game, platform)
    name = game["Name"]
    launch_lock = claim_launch(device_name, name)

    if launch_lock is None:
        log.warning("%s is already running through another launch on this device - starting it without a second "
                    "save sync (the first launch backs it up).", name)
        return subprocess.run(command, cwd=cwd).returncode

    try:
        return launch_owned(game, command, cwd, args, settings, platform, device_name, log_file, config["Games"])
    finally:
        try:
            if not getattr(args, "handed", False):          # 15.9.1: the PC watcher clears it when the backup is made
                remove_lock(launch_lock)
        except OSError:
            pass


# 15.9.1 (TODO 324): Steam shows a game as running until 'launch' ends, and that was after the backup and the upload. With the setting
# LaunchHandsOver launch leaves a note next to its lock file, and ends as soon as the PC watcher has taken it. One file decides who does
# the work: the watcher gives the note another name (.note -> .taken), launch takes it back by deleting it. Only one of the two can
# succeed, so it is never both and never nobody. The watcher begins when launch has ended, and only while the lock file still names that
# launch. The lock file stays until the work is done: when the PC is switched off now, unfinished_sessions still lists the game.
HANDOVER_SECONDS = 12                                       # the watcher looks every 5 seconds
LEFT_TO_DO = ["keep in step", "backup, with the copies of the emulators", "RomM after the game", "playing now marker", "last-run.txt"]


def handed_note(lock, taken=False):
    return Path(lock).with_suffix(".taken" if taken else ".note")


def read_note(path):
    """The note a launch left, or None when it cannot be read."""
    try:
        note = json.loads(Path(path).read_text(encoding="utf-8"))
        return note if all(note.get(key) for key in ("pid", "game", "started", "closed", "at")) else None
    except (OSError, ValueError, AttributeError):
        return None


def take_back(lock):
    """Launch does the work itself after all. False = too late, the watcher has the note (then launch must not do it)."""
    for _ in range(20):
        try:
            handed_note(lock).unlink()
            return True
        except FileNotFoundError:
            held = read_note(handed_note(lock, True))

            if held or not handed_note(lock, True).exists():
                return (held or {}).get("pid") != os.getpid()

            time.sleep(0.25)                                # 15.9.3: the watcher has it, but it cannot be read this moment: both did the work
        except OSError:                                     # something (a virus scanner) has it open for a moment
            time.sleep(0.25)

    return True                                             # taken after this, the watcher waits for this launch and then finds no lock file


def hand_over(game, args, settings, platform, device_name, started, closed):
    """
    True (and args.handed) = the PC watcher does what is left after the game. False = launch does it, as always: the setting is off, not
    the PC, no watcher or one from before 15.9.1, no answer in time, or anything that goes wrong here. Play time is not in the note:
    launch has counted it already (a small file here), so it can never be counted twice.
    """
    args.handed = False

    if platform != "Windows" or not settings.get("LaunchHandsOver", False):
        return False

    if not BACKUP_LOCK.acquire(blocking=False):             # ending now would cut it off
        log.info("A timed backup is still busy, so this launch finishes the work itself.")
        return False

    lock, left = launch_lock_path(device_name, game["Name"]), False

    try:
        sys.path.insert(0, str(SCRIPT_DIR))
        import pcwatch

        if not pcwatch.takes_launches(sys.modules[__name__], device_name):
            log.info("LaunchHandsOver: no PC watcher (15.9.1 or newer) is running, so this launch makes the backup itself.")
        elif lock.read_text(encoding="utf-8").strip() == str(os.getpid()):
            log.info("Handing the backup over to the PC watcher ...")
            left = True
            write_json_atomic(handed_note(lock), {
                "lock": lock.name, "pid": os.getpid(), "game": game["Name"], "device": device_name, "force_nas": bool(args.force_nas),
                "started": started.isoformat(timespec="seconds"), "closed": closed.isoformat(timespec="seconds"), "at": time.time(),
                "version": __version__, "left": LEFT_TO_DO})
            until = time.monotonic() + HANDOVER_SECONDS

            while time.monotonic() < until and handed_note(lock).exists():
                time.sleep(0.2)
    except Exception:
        log.exception("Could not hand the backup over")
    finally:                                                # also when this window is closed while it waits
        if left:
            args.handed = not take_back(lock)

        if not args.handed:
            BACKUP_LOCK.release()                           # else it stays taken: this program ends now

    if args.handed:
        log.info("The PC watcher makes the backup: this launch ends now.")
        plog.info("LAUNCH   %s: closed, the PC watcher makes the backup", game["Name"])
    elif left:
        log.info("The PC watcher did not answer within %d seconds, so this launch makes the backup itself.", HANDOVER_SECONDS)

    return args.handed


def finish_handed(lock, config, platform):
    """
    What a launch left to do after its game: by the PC watcher (launchwatch --handed), or by the menu when that one does not run. Returns
    (result, NAS status), or None when there is no such note or it was done already. Cut off halfway it is simply done again.
    """
    if not any(handed_note(lock, taken).is_file() for taken in (True, False)):
        return None

    with save_turn("handed", 600):
        note = next((n for n in (handed_note(lock, True), handed_note(lock)) if n.is_file()), None)
        info = read_note(note) if note else None

        if not info:
            return None

        def still_its_own():
            """Not when the game was started again meanwhile: then lock file and marker belong to that launch."""
            try:
                return lock.read_text(encoding="utf-8").strip() == str(info["pid"])
            except OSError:
                return False

        settings, name, device_name = config.get("Settings", {}), info["game"], info["device"]
        game = next((g for g in config["Games"] if g["Name"] == name), None)
        result, nas_status = "failed", "not attempted"

        if not lock.exists():                               # settled in the menu, or by the launch itself
            note.unlink(missing_ok=True)
            return None

        if game is None:
            plog.warning("HANDED   %s: not in Games.json any more", name)
        else:
            log_file = setup_logging("Launch-" + name + "-after", device_name)
            log.info("%s was closed at %s. Its launch has ended; what comes after the game is done here.", name, info["closed"].replace("T", " "))

            if still_its_own():
                result, nas_status = after_launch(newest_switch_copy(game, platform), config["Games"], settings, platform, device_name, info.get("force_nas"),
                                                  datetime.fromisoformat(info["started"]), datetime.fromisoformat(info["closed"]), log_file)
            else:
                log.info("The game was started again: only the backup is made, the rest is for that launch.")

                try:
                    result, nas_status = post_game_backup(game, settings, platform, device_name, info.get("force_nas"))
                except Exception:
                    log.exception("Backup after the game FAILED")

        if still_its_own():
            primary, _ = get_roots(settings, platform)

            if game and primary and reachable(primary):     # launch took it away when the game ended; again when the NAS was gone then
                clear_playing_marker(game_dir(primary, name), device_name)

            if result != "failed":                          # else it stays listed as a session that was not saved
                remove_lock(lock)

        if (read_note(note) or {}).get("pid") == info["pid"]:
            note.unlink(missing_ok=True)

        plog.info("HANDED   %s: %s, NAS %s", name, result, nas_status)
        return result, nas_status


def handed_to_watcher(pid, config, platform):
    """'launchwatch <number> --handed', started by the PC watcher: 0 = done, 1 = it failed, 3 = there was no save folder."""
    for note in state_files("launch-*.taken", get_device_name(config.get("Settings", {}), platform)):
        if (read_note(note) or {}).get("pid") == pid:
            done = finish_handed(note.with_suffix(".lock"), config, platform)
            return {"failed": 1, "refused": 1, "missing": 3}.get(done[0], 0) if done else 0

    return 0


def with_the_watcher(lock):
    """Did the PC watcher get this session, and does it still run? Then it makes the backup, and there is nothing to ask."""
    if not any(read_note(handed_note(lock, taken)) for taken in (True, False)):
        return False

    try:
        sys.path.insert(0, str(SCRIPT_DIR))
        import pcwatch
        return bool(pcwatch.lives(SCRIPT_DIR))
    except Exception:
        return False


def checks_in_time(work, settings):
    """
    work(), what happens before a game starts, for at most PreLaunchMaxSeconds; then the game starts anyway (15.9.35: also for launchgroup).
    Returns False when the launch was cancelled. An error of work() is raised here.
    """
    limit = float(settings.get("PreLaunchMaxSeconds", 120))
    box = {}

    def checks():
        try:
            box["proceed"] = work()
        except Exception as error:
            box["error"] = error
        finally:
            leave_point_of_no_return()

    with LAUNCH_GATE_LOCK:
        LAUNCH_GATE.update(busy=False, abandoned=False)

    worker = threading.Thread(target=checks, daemon=True)
    worker.start()
    worker.join(limit)

    # Never start the game half-way through a question or a save copy: wait for that to finish.
    if worker.is_alive() and LAUNCH_GATE["busy"]:
        log.info("Waiting for your answer / the save copy to finish before starting the game ...")

    while worker.is_alive() and LAUNCH_GATE["busy"]:
        worker.join(1)

    with LAUNCH_GATE_LOCK:
        timed_out = worker.is_alive() and not LAUNCH_GATE["busy"]

        if timed_out:
            LAUNCH_GATE["abandoned"] = True    # too late now: the check must not ask or copy later

    if timed_out:
        let_go("backup")                           # 15.9.0: no turn is held while a game runs
        log.warning("The checks before the game took more than %d seconds - starting the game anyway.", limit)
    elif worker.is_alive():
        worker.join()                          # it started asking at the very last moment: let it finish

    if "error" in box:
        raise box["error"]

    return box.get("proceed") is not False


def check_linked_first(others, called, primary, settings, platform, device_name):
    """
    16.0: before a game starts: has another device a newer save of it under its other entry (played there in the recomp, started here in the emulator)? It is fetched, or asked about, and
    brought into the program that starts now. Reads one small record for each other entry. Returns False when you cancel the launch.
    """
    for other in others:
        meta = read_meta(game_dir(primary, other["Name"]))

        if meta.get("digest") and meta.get("last_device") != device_name and meta["digest"] != get_base(device_name, other["Name"]):
            log.info("%s: %s has another save of this game, in another program (%s).", called, meta.get("last_device") or "another device", other["Name"])

            if pre_launch_check(other, settings, platform, device_name, called) is False:
                return False

            leave_point_of_no_return()                      # the time limit counts again for the rest

    return True


def tell_linked_choice(game, results, settings, platform, device_name):
    """16.0: the programs of this game hold two different saves. The game starts with the save that its own program has, and you hear it."""
    mine = {group["name"] for group in step_groups_of(settings, platform, game)}
    asks = [group["name"] for group, what, _, _ in results if what == "ask" and group["name"] in mine]

    if asks:
        log.warning("%s: its programs on this device hold two different saves. It starts with the save of the program you open; choose afterwards (NEEDS YOU).", game["Name"])
        show_status(f"{game['Name']}: two different saves in its programs, choose in NEEDS YOU")
        notify(shown_name(game), "The programs of this game hold two different saves. It starts with its own; choose in Game Save Manager > NEEDS YOU.")


def launch_owned(game, command, cwd, args, settings, platform, device_name, log_file, games=()):
    """The rest of cmd_launch, run while this launch owns the game (see claim_launch)."""
    name = game["Name"]
    started = datetime.now()
    record_played(device_name, name)
    log.info("Launching %s on %s", name, device_name)

    def before_the_game():
        """Everything that happens before the game starts. Returns False to cancel the launch."""
        log.info("Step 1/3: checking the NAS ...")
        state, root, text = nas_state(settings, platform)
        log.info(text)

        if state != "fast":
            log.warning("NAS %s - skipping the cloud check before launch.", "not reachable" if state == "down" else "too slow")
            return True

        primary, fallback = get_roots(settings, platform)
        local_game = game_dir(fallback, name) if fallback else None
        warn_if_clock_off(primary)

        # A save that was only backed up locally last time goes to the NAS first.
        if local_game and reachable(fallback) and (local_game / "Current").exists():
            log.info("Step 2/3: sending the save that was waiting for the NAS ...")
            budget = float(settings.get("NasPushSeconds", 25))

            with save_turn("backup", LAUNCH_TURN_SECONDS) as mine:       # 15.9.0: never while the watcher or Sync sends the same game
                if mine:
                    try:
                        renew_before_sending(game, settings, platform, device_name)       # 15.8.1
                        follow_line(game, settings, platform, device_name)      # 16.0
                    except Exception:
                        log.exception("Could not compare the local backup with the save")

                    finished, status = run_with_timeout(
                        lambda: push_game(game, settings, local_game, game_dir(primary, name), device_name), budget)
                    log.info("Pending local backup: %s", status if finished else "still uploading - skipped for now")
                else:
                    log.info("Another Game Save Manager is busy: the save that was waiting goes with that one, or after the game.")

        others = linked_entries(game, settings, platform)   # 16.0: the same game in another program here

        if game.get("PlayingWarning", settings.get("PlayingWarning", True)):
            other = next(filter(None, (playing_elsewhere(game_dir(primary, one["Name"]), device_name) for one in [game, *others])), None)      # 16.0: played there in its other program

            if other:
                log.warning("%s says it is playing %s right now (since %s).", other[0], name, other[1])

                if enter_point_of_no_return():
                    choice = prompt_choice(f"Playing on {other[0]} - {name}",
                                           f"{name}\n\n{other[0]} is playing this game right now (since {other[1]}).\n"
                                           f"Playing on both at once makes two different saves (a conflict).",
                                           ["Start here anyway", "Cancel launch"])

                    if choice == 1:
                        return False

        log.info("Step 3/3: looking for a newer save from another device ...")

        if not check_linked_first(others, name, primary, settings, platform, device_name):      # 16.0
            return False

        if pre_launch_check(newest_switch_copy(game, platform) if others else game, settings, platform, device_name) is False:
            return False

        romm_auto_sync(settings, platform, [game], "before the game")       # 14.8.6: off unless RommAutoSync is on
        return True

    skip_checks = bool(game.get("SkipLaunchChecks") or settings.get("SkipLaunchChecks"))

    if skip_checks:
        log.info("Launch checks are switched off (SkipLaunchChecks) - starting the game.")
    else:
        try:
            if not checks_in_time(before_the_game, settings):
                log.info("Launch cancelled by the user.")
                return 1
        except Exception:
            log.exception("Pre-launch check failed - launching anyway")

    if not skip_checks:
        stepped = step_now(settings, platform, "before the game")      # 15.0.0

        if any(what == "copy" for _, what, _, _ in stepped):
            game = newest_switch_copy(game, platform)

        tell_linked_choice(game, stepped, settings, platform, device_name)      # 16.0

    if game.get("SwitchCopies"):
        try:
            keep_copies_in_step(game, settings, platform, device_name)       # the emulator you start has the newest save
        except Exception:
            log.exception("Could not bring the emulators' copies in step - starting anyway")

    stop_timer = start_timer_backups(game, settings, platform, device_name)
    stop_playing = lambda: None
    primary_root, _ = get_roots(settings, platform)

    if primary_root and game.get("PlayingWarning", settings.get("PlayingWarning", True)):
        try:
            stop_playing = start_playing_marker(game_dir(primary_root, name), device_name)
        except Exception:
            log.exception("Could not write the 'playing now' marker (carrying on)")

    # 15.1.0: the linked programs (a recomp behind its own launcher). One that is open already, like an emulator window you
    # left open, is not what this launch starts: waiting for it could take hours.
    linked = [p for group in step_groups_of(settings, platform, game) for c in group["copies"] for p in c["process"]] if platform == "Windows" else []
    linked = [p for p in dict.fromkeys(linked) if not process_running_any([p])]
    start_launch_watcher(name, command, device_name)        # 14.8.17: Steam's Exit game ends this program too
    threading.Thread(target=load_parts, daemon=True).start()      # 16.3: beside the game, so that nothing waits for it
    play_started, clocks = datetime.now(), play_clocks()    # 14.7.6: play time

    try:
        exit_code = subprocess.run(command, cwd=cwd).returncode
    finally:
        stop_playing()

    if stop_timer is not None:
        stop_timer.set()

    closed, clocks_ended = datetime.now(), play_clocks()
    log.info("Game command finished (exit code %s)", exit_code)

    # Some launchers hand over to another program and exit straight away.
    names = process_names(game)
    names += [p for p in linked if p not in names]          # 15.1.0

    if names and sys.platform.startswith("win"):
        time.sleep(10)

        while process_running_any(names):
            time.sleep(5)

        waited = datetime.now()               # a launcher that handed over: the game ended now, not when it returned
        closed_for_playtime = closed if waited - closed < timedelta(seconds=14) else waited
        clocks_ended = clocks_ended if closed_for_playtime is closed else play_clocks()
    else:
        closed_for_playtime = closed

    if (seconds := record_play(device_name, name, clocks, clocks_ended, play_started, closed_for_playtime)):
        log.info("Play time: %s this session", human_duration(seconds))

    if not hand_over(game, args, settings, platform, device_name, started, closed):      # 15.9.1
        after_launch(game, games, settings, platform, device_name, args.force_nas, started, closed, log_file)

    return exit_code


def after_launch(game, games, settings, platform, device_name, force_nas, started, closed, log_file):
    """What launch does after the game: keep in step, backup, RomM, last-run.txt. 15.9.1: also done for it by the PC watcher (finish_handed)."""
    name = game["Name"]
    open_progress(settings, f"Saving {name} ...")
    time.sleep(int(settings.get("WaitAfterGameExitSeconds", 5)))
    result, nas_status = "failed", "not attempted"

    try:
        got_lock = BACKUP_LOCK.acquire(timeout=600)      # let a timed backup that is mid-way finish first

        if not got_lock:
            log.warning("A timed backup is still busy after 10 minutes - backing up anyway.")

        try:
            stepped = stepped_switch_games(step_now(settings, platform, "after the game"), games)          # 15.0.0
            result, nas_status = post_game_backup(game, settings, platform, device_name, force_nas)

            for other in stepped:                           # a recomp was played: its Switch game goes to the NAS too
                if other["Name"] != name:
                    post_game_backup(newest_switch_copy(other, platform), settings, platform, device_name, force_nas)

            linked_after_game(game, {"Settings": settings, "Games": games}, platform, device_name, force_nas)      # 16.0: and the reverse
        finally:
            if got_lock:                                  # only give back a lock we actually took
                BACKUP_LOCK.release()

        notes = {"backed_up": "Save backed up.", "unchanged": "Save already up to date.",
                 "conflict": "CONFLICT - newer save from another device, not overwritten.",
                 "missing": "Save folder not found.", "refused": "Backup refused (see log).",
                 "failed": "Backup failed (see log)."}
        notify(name, notes.get(result, str(result)) + (held_notice(device_name, name) or " NAS: " + str(nas_status)))
    except Exception:
        log.exception("Post-game backup FAILED")

    if result in ("backed_up", "unchanged"):
        romm_auto_sync(settings, platform, [game], "after the game")        # 14.8.6: off unless RommAutoSync is on

    show_status("Done.")
    close_progress()
    finished = datetime.now()

    # A tiny summary you can read (or share) instead of the whole log.
    try:
        summary = [f"Game: {name}", f"Device: {device_name}",
                   f"Started: {started:%d-%m-%Y %H:%M:%S}", f"Game closed: {closed:%H:%M:%S}",
                   f"Backup finished: {finished:%H:%M:%S}  ({(finished - closed).seconds} seconds after the game closed)",
                   f"Local/direct backup result: {result}", f"NAS: {nas_status}", f"Full log: {log_file}"]

        with open(log_file.parent / "last-run.txt", "w", encoding="utf-8") as f:
            f.write("\n".join(summary) + "\n")
    except OSError:
        pass

    return result, nas_status


def group_games(config, platform, group):
    """Games on this device whose category (or platform) equals the group name, e.g. 'Switch'."""
    settings = config.get("Settings", {})
    state = load_menu_state(get_device_name(settings, platform))
    wanted = group.strip().lower()
    result = []

    for game in available_games(config["Games"], settings, platform, away=True):      # 15.9.30: it may have been played
        names = [c.lower() for c in game_categories(game, state)] + [str(game.get("Platform", "")).lower()]

        if wanted in names:
            result.append(game)

    return result or entry_games(config, platform, group)


def entry_games(config, platform, name):
    """
    15.9.35 (TODO 352): the games that one entry of Games.json stands for (an emulator: every Switch game, every PS1 card), by the name of that entry. They
    replace it when Games.json is read, so 'launch "zEmu_Switch - Ryujinx"' found nothing. [] = no such entry. name may be the form for a file name.
    """
    wanted = safe_name(str(name).strip()).lower() if str(name).strip(" .") else ""

    if not wanted:
        return []

    switch = any(safe_name(str(base.get("Name", ""))).lower() == wanted for base in config.get("_SwitchBases", []))
    return [game for game in available_games(config["Games"], config.get("Settings", {}), platform, away=True)
            if (switch and game.get("Virtual") and game.get("SwitchTitleID")) or safe_name(str(game.get("EntryName", ""))).lower() == wanted]


@in_turn                                                    # 15.9.0: as post_game_backup
def backup_group(games, settings, platform, device_name):
    """Backs up every game in the group locally (quietly), then uploads what changed within the time limit."""
    primary, fallback = get_roots(settings, platform)
    results = {}

    if not (fallback and reachable(fallback)):
        root, using_fallback = choose_backup_root(settings, platform)

        if root is None:
            log.error("No backup folder available - nothing backed up.")
            return results

        for game in games:
            results[game["Name"]] = backup_game(game, settings, platform, root, device_name, False, using_fallback, True)

        return results

    for game in games:
        try:
            seed_before_backup(game, settings, platform, primary, fallback)
            results[game["Name"]] = backup_game(game, settings, platform, fallback, device_name, False, True, True)
        except Exception:
            log.exception("FAILED: %s", game["Name"])
            results[game["Name"]] = "failed"

    if primary and reachable(primary):
        deadline = time.time() + float(settings.get("NasPushSeconds", 25))
        ordered = sorted(games, key=lambda g: results.get(g["Name"]) != "backed_up")

        for game in ordered:
            name = game["Name"]
            remaining = deadline - time.time()

            if remaining <= 0:
                log.warning("Out of upload time - the rest is copied to the NAS next time.")
                break

            if not (game_dir(fallback, name) / "Current").exists():
                continue

            follow_line(game, settings, platform, device_name)      # 16.0
            finished, status = run_with_timeout(
                lambda: push_game(game, settings, game_dir(fallback, name), game_dir(primary, name), device_name), remaining)

            if not finished:
                log.warning("Upload still running for %s - stopped waiting.", name)
                break

            if status == "pushed":
                log.info("NAS updated: %s", name)

            note_refused(newest_switch_copy(game, platform), settings, platform, device_name, primary, status)

    return results


def group_lock_name(group):
    return f"Group - {group}"


def finish_group(games, config, platform, device_name, group=None):
    """15.2.0: after a group's program closed: keep in step, then every game of the group that changed (and the linked ones)."""
    settings = config.get("Settings", {})

    if group:
        try:                                                # 15.9.35: a memory card or a Switch game that was new in this session
            fresh = expand_games(load_config(), platform)
            known = {g["Name"] for g in games}
            games = games + [g for g in group_games(fresh, platform, group) if g["Name"] not in known]
        except Exception:
            log.exception("Could not look for new games of the group")

    stepped = stepped_switch_games(step_now(settings, platform, "after the group"), config["Games"])
    names = {g["Name"] for g in games}
    results = backup_group(games + [g for g in stepped if g["Name"] not in names], settings, platform, device_name)
    finish_linked(config, platform, names)                  # 16.0
    return results


def cmd_launchgroup(args, config, platform):
    """
    python savemanager.py launchgroup Switch -- <command>
    One launcher for a whole group of games (every Switch title for a generic emulator shortcut):
    checks each game for a newer save first, backs them all up every BackupIntervalMinutes while the
    emulator runs, and once more when it closes. Only changed games do any work.
    """
    settings = config.get("Settings", {})
    device_name = get_device_name(settings, platform)
    command = list(args.command)

    if command and command[0] == "--":
        command = command[1:]

    if not command:
        print('Nothing to launch. Usage: launchgroup Switch -- <command>')
        return 1

    log_file = setup_logging("LaunchGroup-" + args.group, device_name)
    games = group_games(config, platform, args.group)
    cwd = Path(command[0]).parent if sys.platform.startswith("win") and Path(command[0]).is_file() else None
    started = datetime.now()
    log.info("Group '%s' on %s: %d game(s) on this device", args.group, device_name, len(games))

    if not games:
        log.warning("No games in that group here - launching without save sync.")
        return subprocess.run(command, cwd=cwd).returncode

    lock = claim_launch(device_name, group_lock_name(args.group))        # 15.2.0: like 'launch'

    if lock is None:
        log.warning("The group %s is already running through another launch on this device - starting it without a second "
                    "save sync (the first one backs it up).", args.group)
        return subprocess.run(command, cwd=cwd).returncode

    try:
        return launchgroup_owned(args, config, platform, games, command, cwd, device_name, log_file, started)
    finally:
        try:
            remove_lock(lock)
        except OSError:
            pass


def launchgroup_owned(args, config, platform, games, command, cwd, device_name, log_file, started):
    """The rest of cmd_launchgroup, run while this launch owns the group."""
    settings = config.get("Settings", {})

    def before_the_group():
        state, root, text = nas_state(settings, platform)
        log.info(text)

        if state == "fast":
            deadline = time.time() + float(settings.get("GroupCheckSeconds", 20))
            checked = 0

            for game in games:
                if time.time() > deadline:
                    log.warning("Check time used up - %d of %d games checked.", checked, len(games))
                    break

                if game.get("SkipLaunchChecks"):
                    continue

                if pre_launch_check(newest_switch_copy(game, platform), settings, platform, device_name) is False:
                    return False

                if not check_linked_first([g for g in linked_entries(game, settings, platform) if g["Name"] not in {one["Name"] for one in games}], game["Name"],
                                          root, settings, platform, device_name):      # 16.0
                    return False

                checked += 1
        else:
            log.warning("NAS %s - skipping the cloud check before launch.", "not reachable" if state == "down" else "too slow")

        return True

    try:
        if settings.get("SkipLaunchChecks"):                # 15.9.35: as launch does
            log.info("Launch checks are switched off (SkipLaunchChecks) - starting the game.")
        elif not checks_in_time(before_the_group, settings):
            log.info("Launch cancelled by the user.")
            return 1
    except Exception:
        log.exception("Pre-launch check failed - launching anyway")

    step_now(settings, platform, "before the group")        # 15.2.0
    in_step = 0

    for game in games:
        if game.get("SwitchCopies"):
            try:
                in_step += keep_copies_in_step(game, settings, platform, device_name)
            except Exception:
                log.exception("%s: could not bring the emulators' copies in step", game["Name"])

    if in_step:
        log.info("Brought %d emulator cop%s up to the newest save.", in_step, "y" if in_step == 1 else "ies")

    minutes = float(settings.get("BackupIntervalMinutes", 0) or 0)
    stop = threading.Event()

    if minutes > 0:
        def loop():
            while not stop.wait(minutes * 60):
                try:
                    with BACKUP_LOCK:
                        log.info("Timed group backup...")
                        results = backup_group(games, settings, platform, device_name)
                        log.info("Timed group backup: %s", ", ".join(f"{k}={v}" for k, v in sorted(count_results(results).items())))
                except Exception:
                    log.exception("Timed group backup failed")

        threading.Thread(target=loop, daemon=True).start()

    start_launch_watcher(group_lock_name(args.group), command, device_name, group=args.group)       # 15.2.0
    threading.Thread(target=load_parts, daemon=True).start()      # 16.3
    exit_code = subprocess.run(command, cwd=cwd).returncode
    stop.set()
    closed = datetime.now()
    log.info("Command finished (exit code %s)", exit_code)
    time.sleep(int(settings.get("WaitAfterGameExitSeconds", 5)))
    summary = {}

    try:
        got_lock = BACKUP_LOCK.acquire(timeout=600)      # let a timed backup that is mid-way finish first

        if not got_lock:
            log.warning("A timed backup is still busy after 10 minutes - backing up anyway.")

        try:
            summary = count_results(finish_group(games, config, platform, device_name, args.group))
        finally:
            if got_lock:                                  # only give back a lock we actually took
                BACKUP_LOCK.release()

        log.info("Final group backup: %s", ", ".join(f"{k}={v}" for k, v in sorted(summary.items())))
    except Exception:
        log.exception("Final group backup FAILED")

    try:
        lines = [f"Group: {args.group}", f"Device: {device_name}", f"Started: {started:%d-%m-%Y %H:%M:%S}",
                 f"Closed: {closed:%H:%M:%S}", f"Backup finished: {datetime.now():%H:%M:%S}",
                 "Results: " + ", ".join(f"{k}={v}" for k, v in sorted(summary.items())), f"Full log: {log_file}"]

        with open(log_file.parent / "last-run.txt", "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    except OSError:
        pass

    return exit_code


def count_results(results):
    counts = {}

    for value in results.values():
        counts[value] = counts.get(value, 0) + 1

    return counts


STEAM_ID64_BASE = 76561197960265728


def steam_root(settings, platform):
    """Where Steam is installed (registry first, then Settings.Variables.SteamRoot, then the default)."""
    if sys.platform.startswith("win"):
        try:
            import winreg

            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
                path = Path(winreg.QueryValueEx(key, "SteamPath")[0])

            if path.exists():
                return path
        except (ImportError, OSError, TypeError):
            pass

    value = settings.get("Variables", {}).get(platform, {}).get("SteamRoot", "C:/Program Files (x86)/Steam")
    return Path(expand_path(value, settings, platform))


def child_dirs(path, pattern=None):
    try:
        return sorted(d.name for d in Path(path).iterdir()
                      if d.is_dir() and (pattern is None or re.fullmatch(pattern, d.name)))
    except OSError:
        return []


def cmd_ids(args, config, platform):
    """
    Finds your own IDs on this PC (Steam user ID, Rockstar profile, Ubisoft ID ...) and writes them
    into MyIDs.json, so every {placeholder} in Games.json is filled in one go.
    """
    settings = config.get("Settings", {})

    if platform != "Windows":
        print("Run this on the Windows PC (the IDs are found in Windows folders). The Deck gets its paths from findsaves.")
        return 0

    env = lambda name: Path(os.environ[name]) if os.environ.get(name) else None
    profile = env("USERPROFILE") or Path.home()
    appdata = env("APPDATA") or profile / "AppData" / "Roaming"
    local = env("LOCALAPPDATA") or profile / "AppData" / "Local"
    docs_options = [profile / "Documents", profile / "OneDrive" / "Documents"]
    program_files = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"))
    steam = steam_root(settings, platform)

    try:
        with open(MYIDS_FILE, "r", encoding="utf-8-sig") as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}

    def docs_children(*parts):
        found = []

        for docs in docs_options:
            found += child_dirs(docs.joinpath(*parts))

        return found

    def rockstar(chosen):
        names = []

        for docs in docs_options:
            for game in child_dirs(docs / "Rockstar Games"):
                names += child_dirs(docs / "Rockstar Games" / game / "Profiles", r"[0-9A-Fa-f]{8}")

        return sorted(set(names))

    steps = [
        ("SteamUserID", "Steam user ID (the number folder inside Steam's userdata)",
         lambda c: [n for n in child_dirs(steam / "userdata", r"\d+") if n != "0"]),
        ("SteamID64", "Steam ID64 (worked out from the Steam user ID)",
         lambda c: [str(int(c["SteamUserID"]) + STEAM_ID64_BASE)] if c.get("SteamUserID") else []),
        ("RockstarProfile", "Rockstar profile folder", rockstar),
        ("UbisoftID", "Ubisoft user ID",
         lambda c: child_dirs(program_files / "Ubisoft" / "Ubisoft Game Launcher" / "savegames", r"[0-9A-Fa-f-]{36}")),
        ("DarkSouls2ID", "Dark Souls II save ID", lambda c: child_dirs(appdata / "DarkSoulsII", r"[0-9A-Fa-f]{16}")),
        ("MegaMan2ID", "Mega Man Legacy Collection 2 ID", lambda c: child_dirs(appdata / "MegaMan2")),
        ("WarframeID", "Warframe ID", lambda c: child_dirs(local / "Warframe", r"[0-9A-Fa-f]{32}")),
        ("HaloMCCID", "Halo MCC ID",
         lambda c: child_dirs(steam / "userdata" / c.get("SteamUserID", "0") / "976730" / "remote", r"\d+")),
        ("RaymanProfile", "Rayman Legends profile folder", lambda c: docs_children("Rayman Legends")),
    ]

    print()
    print("Looking for your IDs on this PC. Press Enter to skip any game you do not have.")
    chosen = {}
    report = []

    for name, label, finder in steps:
        candidates = finder(chosen)
        current = str(data.get(name, ""))
        value = None

        if len(candidates) == 1:
            value, how = candidates[0], "found"
        elif len(candidates) > 1:
            print()
            print(f"{label}: more than one found")

            for number, candidate in enumerate(candidates, start=1):
                print(f"  {number}  {candidate}")

            pick = ask("Which is yours? (number, Enter = skip): ").strip()

            if pick.isdigit() and 1 <= int(pick) <= len(candidates):
                value, how = candidates[int(pick) - 1], "picked"
        else:
            if current and not current.startswith("YOUR_"):
                value, how = current, "kept"
            else:
                typed = ask(f"{label}: not found. Type it (Enter = skip): ").strip()

                if typed:
                    value, how = typed, "typed"

        if value:
            chosen[name] = value
            data[name] = value
            report.append((name, value, how))
        else:
            data.setdefault(name, "YOUR_" + name.upper())
            report.append((name, "-", "not set"))

    data.setdefault("_note", "Your own IDs. Filled in by: python savemanager.py ids. Lines still starting YOUR_ are ignored.")

    with open(MYIDS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

    _MYIDS_CACHE.clear()
    print()
    print("Result (saved in MyIDs.json):")

    for name, value, how in report:
        print(f"  {name:<16} {value:<40} {how}")

    print()
    print("Games that use an ID marked 'not set' will say so when you back up. Run this again any time.")
    return 0


# ----------------------------------------------------------------------
# Adding games (edits Games.json safely)
# ----------------------------------------------------------------------
CATALOGUE_FILE = SCRIPT_DIR / "Games.catalogue.json"


def source_key(platform):
    """Which Games.json key holds the save folder for this device."""
    return "Source" if platform == "Windows" else "Source" + platform


def read_games_json():
    try:
        repair_pasted_paths()          # 14.7.2
    except Exception:
        passed_over("Games.json was not looked at for pasted paths")

    with open(CONFIG_PATH, "r", encoding="utf-8-sig") as f:
        text = f.read()

    had_notes = any(line.lstrip().startswith("#") for line in text.splitlines())
    clean = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
    return json.loads(clean), had_notes


_JSON_PART = re.compile(r'\s+|("(?:[^"\\]|\\.)*")|([{}\[\],:])|([^\s{}\[\],:"]+)')


def json_places(text):
    """[(place, line)] of a JSON text in reading order: where each value begins, and where each list or group ends. An entry with a Name is known by it, not by its number."""
    data, out, stack, line, key = json.loads(text), [], [], 0, None

    def begin(value):
        nonlocal key
        where = ()

        if stack:
            parent = stack[-1]
            last = key

            if isinstance(parent["data"], list):
                item = parent["data"][parent["n"]]
                last = ("Name", item["Name"]) if isinstance(item, dict) and isinstance(item.get("Name"), str) else ("value", item) if not isinstance(item, (dict, list)) else ("number", parent["n"])
                parent["n"] += 1
                value = item
            else:
                value = parent["data"][key]

            again = parent["seen"][last] = parent["seen"].get(last, 0) + 1
            where = (*parent["where"], (last, again))

        out.append((("begin", where), key_line if stack and isinstance(stack[-1]["data"], dict) else line))
        key = None
        return where, value

    key_line = 0

    for part in _JSON_PART.finditer(text):
        string, sign, plain = part.groups()

        if string and stack and isinstance(stack[-1]["data"], dict) and key is None:
            key, key_line = json.loads(string), line
        elif string or plain:
            begin(None)
        elif sign in ("{", "["):
            where, value = begin(data)
            stack.append({"data": value if stack else data, "where": where, "n": 0, "seen": {}})
        elif sign in ("}", "]"):
            out.append((("end", stack.pop()["where"]), line))

        line += part.group().count("\n")

    return out


def with_notes(old_text, new_text):
    """
    15.9.28: the # note lines of old_text put into new_text, each before the entry or setting that it stood before. When that one is gone, before what
    came after it; a note after everything stays at the end. The notes themselves are not changed. new_text as it is when anything is unclear.
    """
    old_lines, new_lines = old_text.lstrip("\ufeff").splitlines(), new_text.splitlines()
    is_note = lambda line: line.lstrip().startswith("#")

    if not any(map(is_note, old_lines)):
        return new_text

    try:
        before = json_places("\n".join("" if is_note(line) else line for line in old_lines))
        lines = {}

        for place, line in json_places(new_text):
            lines.setdefault(place, line)

        put = {}

        for number, text in enumerate(old_lines):
            if is_note(text):
                goes = next((lines[place] for place, line in before if line > number and place in lines), len(new_lines))
                put.setdefault(goes, []).append(text)

        result = "\n".join(line for number in range(len(new_lines) + 1) for line in (*put.get(number, []), *new_lines[number:number + 1])) + ("\n" if new_text.endswith("\n") else "")
        same = json.loads("\n".join(line for line in result.splitlines() if not is_note(line))) == json.loads(new_text)
        return result if same else new_text
    except Exception:                                       # the notes are never worth a change that is not saved
        plog.exception("NOTES    the # lines of Games.json could not be put back")
        return new_text


def edit_games_json(change):
    """
    Safely changes Games.json: change(data) edits the data and returns False to cancel.
    A dated copy (Games.json.bak-...) is kept first (the newest 20 are kept in Backups/Games.json).
    Returns the backup path, or None if nothing was written.
    15.2.0: two programs never change it at once (save_turn "settings"): the second one reads the file after the first one's change.
    """
    with save_turn("settings", 60):
        return _edit_games_json(change)


def _edit_games_json(change):
    data, _ = read_games_json()

    if change(data) is False:
        return None

    text = with_notes(CONFIG_PATH.read_text(encoding="utf-8-sig"), json.dumps(data, indent=4, ensure_ascii=False))      # 15.9.28: they were removed, after a question

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    BACKUP_GAMES.mkdir(parents=True, exist_ok=True)
    backup = BACKUP_GAMES / f"Games.json.bak-{stamp}"
    shutil.copy2(CONFIG_PATH, backup)

    for old in sorted(BACKUP_GAMES.glob("Games.json.bak-*"))[:-KEEP_GAMES_BACKUPS]:
        old.unlink()

    temp = CONFIG_PATH.with_name("Games.json.tmp")

    with open(temp, "w", encoding="utf-8") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())                                # 15.2.0: on the disk before the rename (a power cut left it empty)

    os.replace(temp, CONFIG_PATH)

    if SHARED["platform"]:                      # 14.7.0: the other device sees the change straight away
        share_settings(data.get("Settings", {}), SHARED["platform"], interactive=False, quiet=True)

    return backup


def find_raw_game(data, name):
    for game in data["Games"]:
        if str(game.get("Name", "")).lower() == name.lower():
            return game

    return None


def set_game_field(name, key, value):
    """Sets one field of an existing game. Returns the backup path, or None if the game was not found."""
    def change(data):
        game = find_raw_game(data, name)

        if game is None:
            return False

        game[key] = value

    return edit_games_json(change)


def portable_path(path, platform):
    """Writes this PC's own folders as %USERPROFILE% / %APPDATA% / %LOCALAPPDATA% so the entry is tidy and portable."""
    text = str(path)

    if platform != "Windows":
        return text

    for variable in ("LOCALAPPDATA", "APPDATA", "USERPROFILE"):
        value = os.environ.get(variable)

        if value and text.lower().startswith(value.lower()):
            return f"%{variable}%" + text[len(value):]

    return text


def reload_config(config, platform):
    fresh = expand_switch(load_config(), platform)
    config.clear()
    config.update(fresh)


def unresolved_variables(entry, settings, platform):
    """{Names} in an entry that have no real value yet (they need MyIDs.json / Settings.Variables)."""
    variables = dict(settings.get("Variables", {}).get(platform, {}))
    variables.update(load_my_ids())
    missing = set()

    def check(text, depth=0):
        for name in re.findall(r"\{(\w+)\}", text):
            value = variables.get(name)

            if value is None or str(value).startswith("YOUR_"):
                missing.add(name)
            elif depth < 4:
                check(str(value), depth + 1)

    def walk(value):
        if isinstance(value, str):
            check(value)
        elif isinstance(value, dict):
            for item in value.values():
                walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)

    walk(entry)
    return sorted(missing)


def after_adding(entry, config, platform):
    """Reload, then tell her if the new game still needs one of her IDs."""
    reload_config(config, platform)
    needed = unresolved_variables(entry, config.get("Settings", {}), platform)

    if needed:
        print()
        print("This game's path needs: " + ", ".join(needed))

        if platform == "Windows" and ask("Find those IDs on this PC now? [Y/n]: ").strip().lower() != "n":
            cmd_ids(argparse.Namespace(), config, platform)
            reload_config(config, platform)


def add_from_catalogue(config, platform):
    if not CATALOGUE_FILE.exists():
        print("Games.catalogue.json was not found next to the program.")
        return

    with open(CATALOGUE_FILE, "r", encoding="utf-8-sig") as f:
        catalogue = json.load(f)["Games"]

    have = {g["Name"].lower() for g in config["Games"]}
    available = [g for g in catalogue if g["Name"].lower() not in have]

    if not available:
        print("Everything in the catalogue is already in your Games.json.")
        return

    print(f"{len(available)} games in the catalogue are not in your Games.json yet.")
    entry = choose_game(available)

    if entry is None:
        return

    print(f"\nAdd '{entry['Name']}'?  Save folder (Windows): {entry.get('Source') or '(see entry)'}")

    if ask("[Y/n]: ").strip().lower() == "n":
        return

    backup = edit_games_json(lambda data: data["Games"].append(entry) or True)

    if backup:
        print(f"Added. (A copy of the old file is kept as {backup.name}.)")
        after_adding(entry, config, platform)


def add_typed_game(config, platform):
    name = ask("Game name (how it will be listed): ").strip()

    if not name:
        return

    path = ask("Save folder (paste the full path): ").strip().strip('"')

    if not path:
        return

    if not Path(expand_path(path, config.get("Settings", {}), platform)).exists():
        if ask("That folder does not exist (yet). Add it anyway? [y/N]: ").strip().lower() != "y":
            return

    process = ask("Program name of the game, e.g. Duskfade-Win64-Shipping (Enter = skip): ").strip()
    key = source_key(platform)
    value = portable_path(path, platform)
    entry = {"Name": name, key: value}

    def change(data):
        game = find_raw_game(data, name)

        if game is not None:
            game[key] = value

            if process:
                game.setdefault("Process", process)
        else:
            if process:
                entry["Process"] = process

            data["Games"].append(entry)

    backup = edit_games_json(change)

    if backup:
        print(f"Saved '{name}' ({key}). A copy of the old file is kept as {backup.name}.")
        after_adding(entry, config, platform)


def new_games(config, platform):
    """16.0: " (2 new games found)" for the menus, or "": what the last look found (newgames.py). Reads one small file of this device."""
    try:
        sys.path.insert(0, str(SCRIPT_DIR)) if str(SCRIPT_DIR) not in sys.path else None
        import newgames
        return newgames.how_many(sys.modules[__name__], config, platform)
    except Exception:
        return ""


def find_new_games(config, platform):
    return run_module("newgames", config, platform, argparse.Namespace(look=False, list=False, cloud=False))


def add_game_menu(config, platform):
    while True:
        print()
        print("=" * 52)
        print(" Add a game")
        print("=" * 52)
        print(" 1  Pick from the catalogue (ready-made entries)")
        print(" 2  A NEW game: find its save folder by playing it")
        print(" 3  I know the save folder - type it")
        print(" 4  Look it up on the internet (Steam genres + PCGamingWiki save folder)")
        print(f" 5  New games found on this device{new_games(config, platform)}")      # 16.0
        print(" 0  Back")
        choice = ask("\nSelect: ").strip()

        if choice in ("0", ""):
            return

        if choice == "1":
            add_from_catalogue(config, platform)
        elif choice == "2":
            sys.path.insert(0, str(SCRIPT_DIR))

            try:
                import findsaves
            except Exception as error:
                print(f"Could not load findsaves.py from the same folder ({error}).")
                continue

            findsaves.ASK = ask if BIG_STATE.get("ask") else None                            # 15.4.0: with the controller

            try:
                findsaves.add_game_wizard()
            finally:
                findsaves.ASK = None

            reload_config(config, platform)
        elif choice == "3":
            add_typed_game(config, platform)
        elif choice == "4":
            sys.path.insert(0, str(SCRIPT_DIR))

            try:
                import gameinfo
            except Exception as error:
                print(f"Could not load gameinfo.py from the same folder ({error}).")
                continue

            gameinfo.lookup_flow(sys.modules[__name__], config, platform)
        elif choice == "5":
            find_new_games(config, platform)


SETTING_ITEMS = [
    # (title, section or None, key, kind, help)
    ("Timed backups every N minutes (0 = off)", None, "BackupIntervalMinutes", "float", "while a game runs; default 0"),
    ("Versions to keep per game", None, "VersionCount", "int", "newest N are kept (default 100)"),
    ("Thin versions older than N days to one per day (0 = off)", None, "VersionThinAfterDays", "int", "default 30"),
    ("Seconds to wait for the NAS upload after a game", None, "NasPushSeconds", "float", "default 25"),
    ("NAS counts as slow above N seconds estimated", None, "SlowNasSeconds", "float", "default 20"),
    ("Seconds to wait for the NAS to answer", None, "NasReachableSeconds", "float", "default 5 (automount: 8)"),
    ("When both devices changed a save", None, "ConflictPolicy", ("Ask", "AutoNewest", "AlwaysLocal", "Furthest"), "default Furthest: the save that is further; not certain = you are asked"),
    ("Seconds to wait after a game closes", None, "WaitAfterGameExitSeconds", "int", "default 5"),
    ("Show the 'saving...' window (Deck)", None, "ShowProgressWindow", "bool", "default on"),
    ("Days without a backup before the dashboard warns", None, "StaleBackupDays", "int", "default 14"),
    ("This device's name", "DeviceNames", None, "text", "shown in versions and logs"),
    ("NAS backup folder on this device", "BackupRoots", None, "text", "e.g. N:/ or /home/deck/nas"),
    ("Local backup folder on this device", "FallbackRoots", None, "text", "used when the NAS is unreachable"),
    ("Show a progress line after N seconds (slow steps)", None, "ProgressAfterSeconds", "float", "default 2"),
    ("Delete this device's logs older than N days (0 = keep all)", None, "KeepLogDays", "int", "default 0"),
    ("Warn if the other device is playing the same game", None, "PlayingWarning", "bool", "default on"),
    ("Holiday mode: local backups only, no NAS (all devices)", None, "HolidayMode", "bool", "default off; Sync when home"),
    ("Share Games.json, MyIDs and title lists through the NAS", None, "SharedConfig", "bool", "default on; this device only"),
    ("Sync linked saves with RomM by itself", None, "RommAutoSync", "bool", "default off; after Sync all, before and after a Steam launch"),
    ("Gaming mode text size (0 = as big as the menu allows)", None, "GamingTextSize", "int", "default 0; Konsole font points"),
    ("Keep emulators and recomps in step (StepGroups)", None, "KeepInStep", "bool", "default on"),
    ("PC watcher: notice games opened outside this program", None, "PcWatch", "bool", "default off; pcwatch --install switches it on"),
    ("PC watcher: an icon by the clock (status, stop)", None, "PcWatchTray", "bool", "default on"),
    ("PC: launch ends with the game, the watcher backs up", None, "LaunchHandsOver", "bool", "default off; does nothing on the Deck for now"),      # 15.9.1
    ("Deck: the watcher fetches newer saves while no game is open", None, "DeckWatchFetch", "bool", "default on; it works only while the Deck's watcher is on"),      # 15.9.36
    ("Hold a save that is suddenly much smaller, and ask", None, "HoldSmallerSave", "bool", "default on"),      # 16.0
    ("PC: try out the backups, each in a test folder once a month", None, "ProveRestores", "bool", "default on; never touches your saves"),      # 16.0
    ("Deck: install a new version from the NAS by itself", None, "DeckSelfUpdate", "bool", "default off; while nothing is open, and only while the Deck's watcher is on"),      # 16.0
    ("Deck: how long a new version must be out before that", None, "DeckSelfUpdateAfter", ("At once", "1 day", "3 days", "7 days"), "default 1 day; counted from when the PC runs it"),
    ("Look for new games now and then (the watcher)", None, "FindNewGames", "bool", "default on; it only proposes them"),      # 16.0
    ("Besides these, one version of each of the last N days (0 = off)", None, "VersionDays", "int", "default 30; at most 1 GB for each game"),      # 16.3
    ("Propose games that Steam Cloud keeps too", None, "NewGamesSteamCloud", "bool", "default off; new games whose save Steam looks after are left out"),      # 16.4
]
# 16.0: by key, never by number. FIRST: under "Most used" in the settings menu. RARE: gaming mode's SETTINGS > RARELY NEEDED, so that its first
# list keeps room. A setting in neither is under "The rest" and in gaming mode's first list.
SETTINGS_FIRST = ("ConflictPolicy", "VersionCount", "BackupIntervalMinutes", "HolidayMode", "KeepInStep", "RommAutoSync", "PlayingWarning", "PcWatch",
                  "DeckWatchFetch", "GamingTextSize")
SETTINGS_RARE = ("VersionThinAfterDays", "NewGamesSteamCloud", "NasPushSeconds", "SlowNasSeconds", "NasReachableSeconds", "WaitAfterGameExitSeconds", "ProgressAfterSeconds",
                 "StaleBackupDays", "KeepLogDays", "BackupRoots", "FallbackRoots")


def setting_key(item):
    """The key of a line of SETTING_ITEMS in Games.json: its own, or the section with a value for each device."""
    return item[2] or item[1]


def cmd_settings(args, config, platform):
    """Change common settings without editing Games.json by hand (a backup copy is made first). 16.0: two pages that fit the window; every number works on both."""
    rest = False

    while True:
        data, _ = read_games_json()
        settings = data.setdefault("Settings", {})
        print()
        print("=" * 60)
        print(" Settings  (this device: " + platform + ")")
        print("=" * 60)

        numbered = list(enumerate(SETTING_ITEMS, start=1))  # 16.0: the most used first; the numbers stay the same
        first = sorted((n for n in numbered if setting_key(n[1]) in SETTINGS_FIRST), key=lambda n: SETTINGS_FIRST.index(setting_key(n[1])))

        others = [n for n in numbered if n not in first]
        value_of = lambda section, key: settings.get(section, {}).get(platform, "-") if section else settings.get(key, "(default)")

        def short_value(section, key, note):
            """For the page without the notes: the default itself, and on / off."""
            value = value_of(section, key)
            plain = setting_default(note) if value == "(default)" else value
            return ("on" if plain is True else "off" if plain is False else str(plain)) + ("  (default)" if value == "(default)" and plain is not None else "")

        print(' The rest' if rest else '\n Most used')             # 16.4: no empty line there, or the last settings scroll it out of a window of 30 lines

        for number, (title, section, key, kind, note) in others if rest else first:
            print(f" {number:>2}  {title}: {short_value(section, key, note)}" if rest else f" {number:>2}  {title}\n       now: {value_of(section, key)}    ({note})")

        print("" if rest else f"\n  R  The rest   ({len(others)} settings)")
        print("  0  Back")
        pick = ask("\nChange which one? ").strip().lower()

        if pick == "r":
            rest = True
            continue

        if pick in ("0", ""):
            if not rest:
                return 0

            rest = False
            continue

        if not (pick.isdigit() and 1 <= int(pick) <= len(SETTING_ITEMS)):
            continue

        title, section, key, kind, note = SETTING_ITEMS[int(pick) - 1]
        print(f"\n{title}\n   now: {value_of(section, key)}    ({note})\n")

        if isinstance(kind, tuple):
            for number, option in enumerate(kind, start=1):
                print(f"  {number}  {option}")

            choice = ask("Choose: ").strip()

            if not (choice.isdigit() and 1 <= int(choice) <= len(kind)):
                continue

            value = kind[int(choice) - 1]
        else:
            text = ask(f"New value for '{title}' (Enter = cancel): ").strip()

            if not text:
                continue

            try:
                if kind == "int":
                    value = int(text)
                elif kind == "float":
                    value = float(text)
                    value = int(value) if value == int(value) else value
                elif kind == "bool":
                    value = text.lower() in ("y", "yes", "true", "on", "1")
                else:
                    value = text.strip('"')
            except ValueError:
                print("That is not a valid number.")
                continue

            if kind in ("int", "float") and value < 0:
                print("Use 0 or more.")
                continue

        def change(d):
            target = d.setdefault("Settings", {})

            if section:
                target.setdefault(section, {})[platform] = value
            else:
                target[key] = value

        backup = edit_games_json(change)

        if backup:
            print(f"Saved. (Old file kept as {backup.name}.) Restart the program for it to take effect.")


PROGRAM_FILES = ["savemanager.py", "findsaves.py", "gameinfo.py", "steamsetup.py", "healthcheck.py", "V14-GUIDE.txt",
                 "categories.py", "switchunify.py",
                 "NasMount.sh", "NasAutoMount.sh", "GameSaveManager.sh", "GameSaveManager.bat",
                 "CHANGES.txt", "romm.py", "artwork.py", "instep.py", "pcwatch.py", "quiver.py", "moved.py", "editgame.py", "gameids.py", "saveread.py", "memcards.py", "sendwaiting.py", "otherdevices.py",
                 "solving.py", "deckpanel.py", "newgames.py", "newdevice.py", "selfupdate.py", "playtime.py", "linking.py", "pcpanel.py"]
REQUIRED_FILES = ["savemanager.py", "findsaves.py", "gameinfo.py", "steamsetup.py", "healthcheck.py",
                  "categories.py", "switchunify.py", "gameids.py"]     # Upgrade warns when a package is missing one of these
MERGE_FILES = ["Categories.json", "SwitchTitles.json", "EmulatorTitles.json"]     # new entries added, yours kept
REPLACE_FILES = ["Games.catalogue.json"]
UPGRADE_BACKUPS = BACKUP_UPGRADES


def package_code(path):
    """15.5.0: a short code of a package. The NAS copy of an upgrade is only the real one when both devices show the same code."""
    try:
        text = file_sha(path).upper()
        return "-".join(text[i:i + 4] for i in (0, 4, 8))
    except OSError:
        return "?"


def file_sha(path):
    sha = hashlib.sha256()

    with open(path, "rb") as f:
        for part in iter(lambda: f.read(1024 * 1024), b""):
            sha.update(part)

    return sha.hexdigest()


def cmd_version(args, config, platform):
    print("Game Save Manager", __version__)
    package = BACKUP_DIR / "Packages" / f"GameSaveManager-v{__version__}.zip"

    if package.is_file():                                   # 15.5.0
        print(f"Package code: {package_code(package)}   (Upgrade shows the same code on your other device when its package is this one)")

    return 0


def package_program_files(new_dir):
    """
    14.8.2: the program files a package brings - this version's list plus the list inside the package's own
    savemanager.py, so a file that is new in that version (romm.py in 14.8.1) is installed by an older installer's
    successor too. Only plain file names that really are in the package are taken.
    """
    names = list(PROGRAM_FILES)

    try:
        text = (Path(new_dir) / "savemanager.py").read_text(encoding="utf-8", errors="replace")
        found = re.search(r"^PROGRAM_FILES\s*=\s*\[(.*?)\]", text, re.S | re.M)

        for name in re.findall(r'"([^"]+)"', found.group(1)) if found else []:
            if name not in names and re.fullmatch(r"[\w .()-]+", name) and (Path(new_dir) / name).is_file():
                names.append(name)
    except OSError:
        pass

    return names


def restore_missing_program_files():
    """
    14.8.2: a program file that this version needs but that is not next to the program (it was new in this version
    and the installer of the version before did not know it) is taken from this version's own package, which Upgrade
    keeps in Backups/Packages. Nothing else is ever written. Returns the names restored.
    """
    import zipfile

    missing = [name for name in PROGRAM_FILES if name.endswith(".py") and not (SCRIPT_DIR / name).exists()]

    if not missing:
        return []

    restored = []

    try:
        packages = sorted(BACKUP_PACKAGES.glob("*.zip"), key=lambda p: p.stat().st_mtime, reverse=True)
    except OSError:
        return []

    for package in packages:
        try:
            with zipfile.ZipFile(package) as archive:
                inside = {Path(n).name: n for n in archive.namelist() if not n.endswith("/")}

                if "savemanager.py" not in inside:
                    continue

                found = re.search(r'__version__\s*=\s*"([^"]+)"', archive.read(inside["savemanager.py"]).decode("utf-8", "ignore"))

                if not found or found.group(1) != __version__:
                    continue

                for name in missing:
                    if name in inside and name not in restored:
                        data = archive.read(inside[name])
                        compile(data.decode("utf-8-sig"), name, "exec")
                        temp = SCRIPT_DIR / f"{name}.{os.urandom(3).hex()}{COPY_TEMP}"      # 15.9.34: whole or not at all

                        try:
                            with open(temp, "wb") as f:
                                f.write(data)
                                f.flush()
                                os.fsync(f.fileno())

                            replace_retry(temp, SCRIPT_DIR / name)
                        finally:
                            temp.unlink(missing_ok=True)

                        restored.append(name)
        except Exception:                                   # 15.9.34: a damaged package raises zlib.error, EOFError and others too
            passed_over("a package could not be read")
            continue

        if len(restored) == len(missing):
            break

    if restored:
        plog.info("UPGRADE  restored from this version's package: %s", ", ".join(restored))

    return restored


def read_version(path):
    try:
        match = re.search(r'__version__\s*=\s*"([^"]+)"', Path(path).read_text(encoding="utf-8"))
        return match.group(1) if match else "unknown"
    except OSError:
        return "unknown"


NAS_UPDATES = "_GameSaveManager updates"        # on the NAS: packages one device installed, for the other device
# 14.8.6: the three program folders on the NAS can live together in one <NAS>/_GameSaveManager/ (settings, shared,
# updates). 'layout --apply' moves them once every device runs 14.8.6 or newer; until then the old names are used.
NAS_PROGRAM_DIR = "_GameSaveManager"
NAS_PROGRAM_SUBS = {"_GameSaveManager settings": "settings", "_GameSaveManager shared": "shared", "_GameSaveManager updates": "updates"}
PROGRAM_DIR_MIN_VERSION = "14.8.6"


def nas_dir(primary, old_name):
    """
    Where one of the program's NAS folders is: <NAS>/_GameSaveManager/<settings|shared|updates> once moved there,
    otherwise <NAS>/<old name>. Decided per folder, so a half-finished move never hides a folder.
    """
    primary = Path(primary)
    new = primary / NAS_PROGRAM_DIR / NAS_PROGRAM_SUBS[old_name]

    try:
        if new.is_dir():
            return new

        if (primary / old_name).is_dir():
            return primary / old_name

        if (primary / NAS_PROGRAM_DIR).is_dir():
            return new
    except OSError:
        pass

    return primary / old_name


def program_folder_moves(primary):
    """[(from, to)] for the program folders on the NAS that are still under their old names (read only)."""
    moves = []

    for old, sub in NAS_PROGRAM_SUBS.items():
        source, target = Path(primary) / old, Path(primary) / NAS_PROGRAM_DIR / sub

        try:
            if source.is_dir() and not target.exists():
                moves.append((source, target))
        except OSError:
            pass

    return moves


def devices_behind(settings, platform, primary, device_name, minimum):
    """The other devices this Games.json names that have not reported `minimum` or newer on the NAS, as text."""
    seen = {name: version for name, version, _ in other_device_versions(settings, platform, primary)} if primary and reachable(primary) else {}
    expected = [str(n) for n in settings.get("DeviceNames", {}).values() if str(n) != device_name]
    return [f"{n} ({seen.get(safe_name(n), 'has not reported a version yet')})" for n in expected
            if version_key(seen.get(safe_name(n), "0")) < version_key(minimum)]


def step_now(settings, platform, when="", restored=(), game=None, rivals=()):
    """
    15.0.0: brings the emulators and recomps of Settings.StepGroups in step (instep.py). Returns the results, [] when there
    is nothing to do. Whatever goes wrong is only logged: it never stops a game, a backup or a sync.
    restored (15.9.14): the folders of a save that you restored by hand: that one goes to the linked programs, whatever they hold.
    game (16.0): the one that was just fetched or restored: when it cannot be done now, it is noted for later; rivals: see instep.rivals_of.
    """
    device_name = get_device_name(settings, platform)

    if not settings.get("StepGroups") or not settings.get("KeepInStep", True):
        try:
            sys.path.insert(0, str(SCRIPT_DIR)) if str(SCRIPT_DIR) not in sys.path else None
            import instep
            instep.forget_choices(sys.modules[__name__], device_name)      # 16.0: or they held up their games for ever
        except Exception:
            plog.debug("the choices of keep in step were not forgotten", exc_info=True)

        return []

    if game_opened():                                       # 15.9.36
        log.warning("Keep in step waits: something was started just now.")
        step_later(settings, platform, [game] if game else [], rivals, came=True)
        return []

    try:
        sys.path.insert(0, str(SCRIPT_DIR))
        import instep

        with save_turn("instep", 60) as mine:               # 15.1.0: the PC watcher may be at it
            if not mine:
                log.warning("Keep in step skipped: another Game Save Manager is still doing it.")
                step_later(settings, platform, [game] if game else [], rivals, came=True)
                return []

            return instep.step_all(sys.modules[__name__], settings, platform, when, restored=restored, fetched=game["Name"] if game else None, rivals=rivals)
    except Exception as error:
        log.warning("Keep in step skipped (%s)", error)
        step_later(settings, platform, [game] if game else [], rivals, came=True)
        return []


def step_later(settings, platform, games, rivals=(), came=False):
    """16.0: the save of these games was not brought into their linked programs now: noted, and done when nothing is open (finish_linked). Never raises. came: fetched or restored, not played."""
    try:
        import instep
        sm = sys.modules[__name__]

        for game in games:
            for group in instep.with_entries(sm, step_groups_of(settings, platform, game), settings, platform):
                instep.left_for_later(sm, get_device_name(settings, platform), group, "not now", group["name"] in rivals, instep.came_digest(sm, group, game["Name"]) if came else None)
    except Exception:
        plog.warning("INSTEP   what is left for later could not be noted", exc_info=True)


def finish_linked(config, platform, played=None, step=True):
    """16.0: what the steps of the linked games left to do (instep.finish). played: names of games that were just played or backed up here; None = all of it now. Never raises."""
    settings = config.get("Settings", {})

    try:
        if not any(state_files("linked-*.todo", get_device_name(settings, platform))):
            return []

        sys.path.insert(0, str(SCRIPT_DIR)) if str(SCRIPT_DIR) not in sys.path else None
        import instep
        return instep.finish(sys.modules[__name__], config, platform, played, step)
    except Exception:
        log.exception("The other entries of a linked game could not be backed up now")
        return []


def note_linked_facts(config, platform):
    """16.0: how far the copies of the linked games are, for the page that shows them (instep.note_facts): a few at a time. Never raises."""
    try:
        settings = config.get("Settings", {})

        if settings.get("StepGroups") and settings.get("KeepInStep", True):
            sys.path.insert(0, str(SCRIPT_DIR)) if str(SCRIPT_DIR) not in sys.path else None
            import instep
            instep.note_facts(sys.modules[__name__], settings, platform)
    except Exception:
        plog.debug("the facts of the linked games were not noted", exc_info=True)


def linked_after_game(game, config, platform, device_name, force_nas=False):
    """16.0: a game was played and backed up: its other entries follow, also one that was only backed up here the last time (the NAS was away), or not at all. Never raises."""
    finish_linked(config, platform, {game["Name"]})
    settings = config.get("Settings", {})

    for other in linked_entries(game, settings, platform):
        try:
            if save_digest(other, settings, platform) not in (None, get_base(device_name, other["Name"])) and not linked_hold(device_name, other["Name"]):
                post_game_backup(other, settings, platform, device_name, force_nas)
        except Exception:
            log.exception("%s: the other entry of this game could not be sent", other["Name"])


def linked_entries(game, settings, platform):
    """16.0: the other entries of the same linked game on this device (the emulator's Switch title, the recomp), as they are now; [] = none."""
    try:
        if not step_groups_of(settings, platform, game):
            return []

        import instep
        return instep.linked_entries(sys.modules[__name__], game, settings, platform)
    except Exception as error:
        log.warning("Could not read the linked games (%s)", error)
        return []


LINKED_KNOWN = {"key": None, "found": ({}, frozenset(), frozenset())}     # 16.0: what linked_known read last, and from which files


def linked_known(device_name):
    """
    16.0: ({entry: why nothing of it goes now}, the names of all linked entries, those that may still be fetched) of this device. Two small files, read again only when they
    changed.
    """
    key = [device_name]

    for path in (state_path("instep.json", device_name), conflicts_file(device_name)):
        try:
            stat = os.stat(path)
            key.append((stat.st_mtime_ns, stat.st_size, stat.st_ino))
        except OSError:
            key.append(None)

    if key[1] is None:
        return {}, frozenset(), frozenset()

    known = LINKED_KNOWN["key"], LINKED_KNOWN["found"]      # Sync all asks from several threads

    if known[0] == key:
        return known[1]

    sys.path.insert(0, str(SCRIPT_DIR)) if str(SCRIPT_DIR) not in sys.path else None
    import instep
    sm, state = sys.modules[__name__], instep.load_state(sys.modules[__name__], device_name)
    found = (instep.holds(sm, device_name), frozenset(n for names in (state.get("entries") or {}).values() for n in names),
             frozenset(n for entry in (state.get("waiting") or {}).values() if entry.get("rivals") for n in entry.get("entries") or ()))
    LINKED_KNOWN.update(key=None)
    LINKED_KNOWN.update(found=found)
    LINKED_KNOWN.update(key=key)
    return found


def linked_hold(device_name, name):
    """
    16.0: why nothing of this game is sent or fetched by itself now ("" = it may): its copies on this device wait for your choice, or its other entry does. The one place for
    this: every way to and from the NAS asks here.
    """
    try:
        return linked_known(device_name)[0].get(name, "")
    except Exception:
        plog.warning("INSTEP   could not look whether %s waits for a choice", name, exc_info=True)
        return ""


def linked_pending(device_name):
    """16.0: the entries that a step changed after a fetch, a moment ago (instep.pending): the device that sent the one mostly sends the other itself."""
    try:
        if not any(state_files("linked-*.todo", device_name)):
            return set()

        sys.path.insert(0, str(SCRIPT_DIR)) if str(SCRIPT_DIR) not in sys.path else None
        import instep
        return instep.pending(sys.modules[__name__], device_name)
    except Exception:
        return set()


def follow_line(game, settings, platform, device_name, shared=None):
    """16.0: the NAS copy of this entry is only an earlier save of the same linked game (instep.line_goes_on): then it counts as in step, and this device's save may follow it."""
    try:
        if not settings.get("StepGroups") or not settings.get("KeepInStep", True):
            return False

        if game["Name"] not in linked_known(device_name)[1]:
            return False                                    # not linked: the NAS is not asked

        import instep
        primary, _ = get_roots(settings, platform)
        shared = read_meta(game_dir(primary, game["Name"])) if shared is None else shared

        if not instep.line_goes_on(sys.modules[__name__], game, settings, platform, shared):
            return False

        log.info("%s: the copy on the NAS is an earlier save of this same game (sent by %s): this device's save goes on from it.", game["Name"], shared.get("last_device"))
        set_base(device_name, game["Name"], shared["digest"])
        note_conflict(device_name, game["Name"], None)
        return True
    except Exception as error:
        plog.warning("INSTEP   %s: could not compare with the earlier saves (%s)", game.get("Name"), error)
        return False


def settle_linked(game, side, settings, platform, device_name):
    """16.0: you chose "mine" or "nas" for this entry: the other entries of the same linked game follow when they hold the same saves (instep.settle_with). Never raises."""
    try:
        if settings.get("StepGroups") and settings.get("KeepInStep", True):
            import instep
            instep.settle_with(sys.modules[__name__], game, side, settings, platform, device_name)
    except Exception:
        log.exception("%s: your choice could not be used for its other entry", game["Name"])


def save_digest(game, settings, platform):
    """16.0: the fingerprint of the save here, as a backup of it would have it; None = no save."""
    save_set = get_save_set(game, settings, platform)
    files = save_set.files(game.get("Include", []), list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))) if save_set else {}
    return folder_digest(files) if files else None


def linked_mark(game, settings, platform):
    """16.0, for the record of a backup: {"linked": true} when this game is in more than one program here and they were not played apart (instep.in_one_line)."""
    try:
        if not step_groups_of(settings, platform, game):
            return {}

        import instep
        return {"linked": True} if instep.in_one_line(sys.modules[__name__], game, settings, platform) else {}
    except Exception as error:
        plog.warning("INSTEP   %s: could not compare its linked programs (%s)", game.get("Name"), error)
        return {}


def log_what_waited():
    """15.0.0: lines that were found before the program log was open."""
    while LOG_LATER:
        plog.info("%s", LOG_LATER.pop(0))


def step_waiting(device_name):
    """15.0.0: {game: why} of the linked saves that need your choice."""
    try:
        sys.path.insert(0, str(SCRIPT_DIR))
        import instep
        return instep.waiting(sys.modules[__name__], device_name)
    except Exception:
        return {}


def watcher_problems(device_name):
    """{key: {"text", "when"}} of the watcher (PC and Deck) that are not solved yet. Reads one small file here."""
    try:
        sys.path.insert(0, str(SCRIPT_DIR))
        import pcwatch
        return pcwatch.problems(sys.modules[__name__], device_name)
    except Exception:
        return {}


def step_groups_of(settings, platform, game):
    """15.1.0: the StepGroups a game belongs to on this device (by its Switch title, or because its save folder is in one)."""
    if not settings.get("StepGroups") or not settings.get("KeepInStep", True):
        return []

    try:
        sys.path.insert(0, str(SCRIPT_DIR))
        import instep
        title = str(game.get("SwitchTitleID", "")).upper()
        source = resolve_source(game, settings, platform)
        sources = group_folders(game) or ([Path(source)] if source else [])      # 16.7: only the folders of this game, not the whole folder that they lie in
        inside = lambda path: any(path == source or source in path.parents or path in source.parents for source in sources)
        return [g for g in instep.groups(sys.modules[__name__], settings, platform)
                if (title and g["title"] == title) or (not title and any(inside(c["path"]) for c in g["copies"]))]
    except Exception as error:
        log.warning("Could not read the linked games (%s)", error)
        return []


def step_switch_game(settings, platform, game, games):
    """The Switch game behind an entry that only names a recomp's folder, or None."""
    titles = {g["title"] for g in step_groups_of(settings, platform, game) if g["title"]} if not game.get("SwitchTitleID") else set()
    return next((g for g in games if str(g.get("SwitchTitleID", "")).upper() in titles), None) if titles else None


def stepped_switch_games(results, games):
    """The Switch games whose save was just brought here from a recomp (they have their own backup)."""
    titles = {group["title"] for group, what, _, _ in results if what == "copy" and group["title"]}
    return [g for g in games if str(g.get("SwitchTitleID", "")).upper() in titles]


def romm_auto_sync(settings, platform, games, when=""):
    """
    14.8.6: with 'RommAutoSync' on and this device paired with RomM (RomM.json), syncs the linked games among
    `games` without asking (romm.auto_sync). Anything that goes wrong is only logged: it never stops a launch or a sync.
    """
    if SAFE["on"] or not settings.get("RommAutoSync", False) or not (SCRIPT_DIR / "RomM.json").is_file():
        return None

    try:
        sys.path.insert(0, str(SCRIPT_DIR))
        import romm
        result = romm.auto_sync(sys.modules[__name__], settings, platform, games, when)

        if result is not None:                              # 14.8.7: shown by Status
            try:
                write_json_atomic(romm_auto_file(), {"when": datetime.now().isoformat(timespec="seconds"),
                                                     "at": when, "result": result})
            except Exception:
                passed_over("the result of the RomM sync was not written down")

        return result
    except Exception as error:
        log.warning("RomM auto sync skipped (%s)", error)
        return None


def nas_update_folders(config, platform):
    """The NAS folder where installed packages are shared between devices, as a tuple (empty if unreachable)."""
    try:
        primary, _ = get_roots(config.get("Settings", {}), platform)
    except Exception:
        return ()

    if primary and reachable(primary):
        return (nas_dir(primary, NAS_UPDATES),)

    return ()


def version_key(text):
    """'14.6.10' -> (14, 6, 10) so versions compare as numbers, not text."""
    return tuple(int(part) for part in re.findall(r"\d+", str(text))[:4])


def show_whats_new(lines=25):
    """
    First start after an Upgrade: prints the top of CHANGES.txt once, then remembers the version in
    State/last-seen-version.txt so it is not shown again. Never stops the program if anything goes wrong.
    """
    try:
        seen_file = state_path("last-seen-version.txt")
        seen = seen_file.read_text(encoding="utf-8").strip() if seen_file.exists() else ""

        if seen == __version__:
            return

        changes = SCRIPT_DIR / "CHANGES.txt"

        if seen and changes.exists():
            everything = changes.read_text(encoding="utf-8", errors="replace").splitlines()
            text, started = [], False

            for line in everything:                         # 14.7.2: every version newer than the one you had
                header = re.match(r"^(\d+\.\d+(?:\.\d+)*)\b", line)

                if header:
                    if version_key(header.group(1)) <= version_key(seen):
                        break

                    started = True

                if started:
                    text.append(line)

            while text and not text[-1].strip():
                text.pop()

            if len(text) > 60:
                text = text[:60] + ["  ... (more in CHANGES.txt)"]

            if not text:
                text = everything[:lines]
            _ProgramLogTee.paused = True       # words like "missing" in the change list are not problems to log

            try:
                print(f"\n=== What's new in {__version__} (you had {seen}) ===")
                print("\n".join(text))
                print("=== (full list in CHANGES.txt) ===")
            finally:
                _ProgramLogTee.paused = False

        seen_file.parent.mkdir(parents=True, exist_ok=True)
        seen_file.write_text(__version__, encoding="utf-8")
    except Exception:
        passed_over("what is new could not be shown")


def newer_on_nas(config, platform):
    """(version, zip path) of the newest package on the NAS that is newer than this program, else None."""
    import zipfile

    best = None

    for folder in nas_update_folders(config, platform):
        for zip_path in folder.glob("*.zip") if folder.is_dir() else []:
            named = re.match(r"GameSaveManager-v(\d+(?:\.\d+)+)\.zip$", zip_path.name)

            if named and version_key(named.group(1)) <= version_key(__version__):
                continue               # 14.7.6: its name says it is not newer, so it is not opened (faster start)

            try:
                with zipfile.ZipFile(zip_path) as archive:
                    name = next((n for n in archive.namelist() if n.endswith("savemanager.py")), None)

                    if not name:
                        continue

                    found = re.search(r'__version__\s*=\s*"([^"]+)"', archive.read(name).decode("utf-8", "ignore"))
            except Exception:                               # 15.9.34: see restore_missing_program_files
                passed_over("a package could not be read")
                continue

            if found and version_key(found.group(1)) > version_key(__version__):
                if best is None or version_key(found.group(1)) > version_key(best[0]):
                    best = (found.group(1), zip_path)

    return best


def package_versions(config, platform, with_older=True):
    """
    14.8.5: every upgrade package that can be found, ONE per version: [(version or None, path)], newest first.
    Looked for in the program folder, Downloads, Backups/Packages and the NAS updates folder (and its 'older' sub
    folder). When a version is in several places the copy on this device is used. A package without savemanager.py
    (only some files) is listed with version None at the end.
    """
    import zipfile

    local = [SCRIPT_DIR, Path.home() / "Downloads", BACKUP_PACKAGES]
    nas = list(nas_update_folders(config, platform))
    folders = local + nas + ([folder / "older" for folder in nas] if with_older else [])
    best, partial = {}, []

    for rank, folder in enumerate(folders):
        try:
            zips = sorted(folder.glob("*.zip")) if folder.is_dir() else []
        except OSError:
            continue

        for zip_path in zips:
            try:
                with zipfile.ZipFile(zip_path) as archive:
                    names = archive.namelist()

                    if not any(n.endswith(name) for n in names for name in PROGRAM_FILES):
                        continue

                    main = next((n for n in names if n.endswith("savemanager.py")), None)
                    found = re.search(r'__version__\s*=\s*"([^"]+)"', archive.read(main).decode("utf-8", "ignore")) if main else None
            except Exception:                               # 15.9.34: see restore_missing_program_files
                passed_over("a package could not be read")
                continue

            if not found:
                partial.append((None, zip_path))
                continue

            version = found.group(1)

            if version not in best or rank < best[version][0]:     # a copy on this device wins over the NAS
                best[version] = (rank, zip_path)

    ordered = sorted(best.items(), key=lambda item: version_key(item[0]), reverse=True)
    return [(version, path) for version, (_, path) in ordered] + partial


def tidy_nas_updates(folder, keep=3):
    """14.8.5: the NAS updates folder keeps the newest few packages; older ones move to its 'older' sub folder."""
    try:
        named = []

        for zip_path in folder.glob("GameSaveManager-v*.zip"):
            match = re.match(r"GameSaveManager-v(\d+(?:\.\d+)+)\.zip$", zip_path.name)

            if match:
                named.append((version_key(match.group(1)), zip_path))

        named.sort(reverse=True)

        for _, zip_path in named[keep:]:
            (folder / "older").mkdir(exist_ok=True)

            if not (folder / "older" / zip_path.name).exists():
                os.replace(zip_path, folder / "older" / zip_path.name)
    except OSError:
        pass


def share_package_on_nas(source, config, platform):
    """After installing from a zip, put a copy on the NAS so the other device's 'upgrade' lists it."""
    for folder in nas_update_folders(config, platform):
        try:
            folder.mkdir(exist_ok=True)
            target = folder / source.name

            if not target.exists():
                copy_atomic(source, target)

            print(f"A copy is on the NAS for your other device: {target}")
            print("  (on that device: Upgrade, menu U, lists it)")
            tidy_nas_updates(folder)                        # 14.8.5
        except OSError as error:
            print(f"(Could not put a copy on the NAS: {error})")


def source_problem(path):
    """15.9.34: why this .py file cannot start here ("" = it can). The bytes themselves are compiled, as Python does at a start."""
    try:
        data = Path(path).read_bytes()

        if not data.strip():
            return "it is empty"

        compile(data, Path(path).name, "exec")
        return ""
    except (SyntaxError, ValueError, OSError) as error:
        return str(error)


class HalfInstalled(OSError):
    """15.9.34: some program files are new and could not be put back."""


def put_program_files(files):
    """
    15.9.34: {name: file to take it from} into the program folder, all of them or none. Everything is written beside the old files first (a full disk
    or a damaged file stops here, with nothing changed), then only renamed, savemanager.py last: after a power cut the program that starts is a whole
    one. When a file cannot be replaced, the ones before it are put back and the error goes on to the caller.
    """
    order = sorted(files, key=lambda name: name == "savemanager.py")
    new, old, begun = {}, {}, []

    for name in order:                                      # what a power cut left behind in an earlier Upgrade
        for left in SCRIPT_DIR.glob(f"{name}.??????{COPY_TEMP}"):
            try:
                made = left.stat()

                if time.time() - max(made.st_mtime, made.st_ctime) > LEFTOVER_AGE_SECONDS:      # the date alone is that of the file it was copied from
                    left.unlink()
            except OSError:
                pass

    try:
        for name in order:
            new[name] = SCRIPT_DIR / f"{name}.{os.urandom(3).hex()}{COPY_TEMP}"
            copy_whole(files[name], new[name])

            if new[name].read_bytes() != Path(files[name]).read_bytes():
                raise OSError(f"{name} was not written correctly")

            if name.endswith(".sh"):
                try:
                    new[name].chmod(0o755)
                except OSError:
                    pass

        for name in order:
            if (SCRIPT_DIR / name).exists():
                old[name] = SCRIPT_DIR / f"{name}.{os.urandom(3).hex()}{COPY_TEMP}"
                copy_whole(SCRIPT_DIR / name, old[name])

        for name in order:
            begun.append(name)

            try:
                replace_retry(new[name], SCRIPT_DIR / name)
            except PermissionError as error:
                raise OSError(f"{name} is open in another program or may not be changed: close it there and try again") from error
    except BaseException as error:
        stuck = []

        for name in reversed(begun):
            try:
                if name in old:
                    replace_retry(old[name], SCRIPT_DIR / name)
                else:
                    (SCRIPT_DIR / name).unlink(missing_ok=True)      # it was not there before
            except OSError:
                if new[name].exists():                      # this one was never replaced
                    continue

                stuck.append(name)

        if stuck:
            raise HalfInstalled(f"{error}; not put back: {', '.join(stuck)}") from error

        raise
    finally:
        for temp in [*new.values(), *old.values()]:
            try:
                temp.unlink(missing_ok=True)
            except OSError:
                pass


def not_installed(error):
    """15.9.34: what the user reads when put_program_files stopped."""
    plog.info("UPGRADE  stopped: %s", error)

    if isinstance(error, HalfInstalled):
        print(f"STOPPED HALFWAY: {error}\nClose other windows of this program and run Upgrade again, or: upgrade --rollback")
    else:
        print(f"Not installed: {error}\nEverything is as it was.")

    return 1


def halfway_note():
    """15.9.34: names the kept version while program files are being replaced; it stays when that was cut off."""
    return state_path("upgrade-halfway.txt")


def kept_before_cut():
    """
    The kept version from before an Upgrade that was cut off (None = there was none). The program folder may hold files of two versions then, and to keep
    those as "the old version" would make --rollback put the mix back. savemanager.py is replaced last: when it has another version now, all was done.
    """
    try:
        folder = UPGRADE_BACKUPS / halfway_note().read_text(encoding="utf-8").strip()
    except (OSError, ValueError):
        return None

    main = folder / "savemanager.py"
    return folder if folder != UPGRADE_BACKUPS and main.is_file() and read_version(main) == __version__ else None


class NotNow(OSError):
    """16.0: the Deck's own update (selfupdate.py) stops, because something is open just now. No failure: it comes back later."""


def upgrade_note(name):
    """
    16.0: State/upgrade-<name>.json, {} = there is none.
    skipped  {"version", "why", "failed"}: up to this version the Deck's watcher installs nothing by itself (you went back from it, or it did not start)
    trial    {"version", "kept", "starts"}: a version that the watcher is installing or has installed; it counts when its own watcher has looked round once
    """
    try:
        data = json.loads(state_path(f"upgrade-{name}.json").read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def write_upgrade_note(name, **data):
    """Without data the note goes."""
    path = state_path(f"upgrade-{name}.json")

    if data:
        write_json_atomic(path, dict(data, when=datetime.now().isoformat(timespec="seconds")))
    else:
        path.unlink(missing_ok=True)


def skip_version(version, why="", failed=False):
    """16.0: the Deck's watcher does not install this version by itself any more ("" = that is over). A newer one it does."""
    try:
        write_upgrade_note("skipped", **({"version": version, "why": why, "failed": failed} if version else {}))
    except OSError as error:
        plog.info("UPGRADE  could not note that %s is left alone (%s)", version, error)


def skipped_version():
    return str(upgrade_note("skipped").get("version") or "")


def mend_own_update():
    """
    16.0: at the start of the Deck's watcher, before any other program file is loaded. True = other files are in place now: start again.
    An update that the watcher made was cut off while the files were replaced (some new, some old): the old version is put back whole, and the watcher tries
    again later. Or it was done, but the new version's watcher has started twice and never got through one round: back to the version from before it.
    What you installed by hand is left as it is: the next Upgrade or --rollback puts that right, as before.
    """
    if not upgrade_note("trial"):
        return False

    try:
        with save_turn("upgrade", 0, say=False) as mine:
            trial, cut = upgrade_note("trial"), kept_before_cut()

            if not mine or not trial:
                return False                                # it is being installed at this moment

            if cut and cut.name == trial.get("kept"):       # else it was an Upgrade by hand
                if roll_back(cut) == 0:
                    write_upgrade_note("trial")
                    LOG_LATER.append(f"UPGRADE  the update to {trial.get('version')} was cut off: {__version__} was put back whole")

                return False                                # savemanager.py is replaced last: this one is of that version

            if trial.get("version") != __version__:         # it never came that far, or is gone again
                write_upgrade_note("trial")
                return False

            starts = trial.get("starts") if isinstance(trial.get("starts"), int) else 0

            if starts < 2:
                write_upgrade_note("trial", **dict(trial, starts=starts + 1))
                return False

            if roll_back(UPGRADE_BACKUPS / str(trial.get("kept"))) != 0:
                return False

            skip_version(__version__, "its watcher stopped each time it was started", failed=True)
            write_upgrade_note("trial")
            return True
    except Exception as error:                              # never a reason not to start
        LOG_LATER.append(f"UPGRADE  could not look after the update that was cut off ({error})")
        return False


def roll_back(first=None):
    """
    upgrade --rollback: the newest kept version that is whole (after an Upgrade that was cut off: the one from before it).
    first (16.0): this kept version before all others.
    """
    try:
        folders = sorted((f for f in UPGRADE_BACKUPS.glob("*") if f.is_dir()), key=lambda f: f.stat().st_mtime, reverse=True)
    except OSError:
        folders = []

    if not folders:
        print("No upgrade backups found.")
        return 1

    before_cut = first or kept_before_cut()
    folders.sort(key=lambda f: f != before_cut)             # a sort keeps the order of the others

    for folder in folders:
        # your title lists only grow: the present ones stay, with what was added since (15.9.34)
        files = {item.name: item for item in folder.iterdir() if item.is_file() and not item.name.endswith(COPY_TEMP)
                 and not (item.name in MERGE_FILES and (SCRIPT_DIR / item.name).exists())}
        # 15.9.34: savemanager.py is kept last, so without it the copy was cut off (and that Upgrade had not replaced anything yet)
        problem = "" if "savemanager.py" in files else "savemanager.py is not in it"

        for name in sorted(files):
            if not problem and name.endswith(".py") and source_problem(files[name]):
                problem = f"{name} is damaged: {source_problem(files[name])}"

        if problem:
            print(f"{folder.name} cannot be put back ({problem}).")
            continue

        print(f"Putting back version {read_version(files['savemanager.py'])} (from {folder.name}) over {__version__} ...")   # 14.7.3

        with save_turn("upgrade", 60) as mine:
            if not mine:
                print("Another window is installing a version right now. Nothing was changed.")
                return 1

            try:
                put_program_files(files)
                halfway_note().unlink(missing_ok=True)
            except OSError as error:
                return not_installed(error)

        plog.info("UPGRADE  rolled back from %s to %s", __version__, folder.name)

        if version_key(read_version(files["savemanager.py"])) < version_key(__version__):
            skip_version(__version__, "you went back from it")      # 16.0

        print(f"Rolled back to the files saved in {folder.name}. Restart the program.")
        return 0

    print("No kept version can be put back; nothing was changed. Upgrade can install any version whose package is still there.")
    return 1


def keep_package(source):
    """15.9.34: the package goes into Backups/Packages before anything is installed, so a start with a missing file can repair itself from it."""
    import zipfile

    BACKUP_PACKAGES.mkdir(parents=True, exist_ok=True)
    kept = BACKUP_PACKAGES / source.name

    if kept.exists():
        try:
            with zipfile.ZipFile(kept) as archive:
                if archive.testzip() is None:
                    return
        except Exception:
            passed_over("the kept package is not whole: it is made again")

    copy_atomic(source, kept)


def merged_file(name, new_dir, ready):
    """One of MERGE_FILES with the package's new entries added to yours, written into ready: (that file or None, line for the user or None)."""
    try:
        new_data = json.loads((new_dir / name).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None, None

    try:
        mine = json.loads((SCRIPT_DIR / name).read_text(encoding="utf-8-sig")) if (SCRIPT_DIR / name).exists() else {}
    except (OSError, ValueError):
        return None, f"{name} (yours cannot be read: left as it is)"      # 15.9.34: it was replaced

    if not isinstance(new_data, dict) or not isinstance(mine, dict):
        return None, None

    added = 0

    for key, value in new_data.items():
        if key not in mine:
            mine[key] = value
            added += 1
        elif isinstance(value, dict) and isinstance(mine[key], dict):
            for sub, subvalue in value.items():
                if sub not in mine[key]:
                    mine[key][sub] = subvalue
                    added += 1

    if added or not (SCRIPT_DIR / name).exists():
        try:
            data = json.dumps(mine, indent=4, ensure_ascii=False).encode("utf-8")
        except ValueError:                                  # half a sign (an emoji cut in two) in a name
            return None, f"{name} (cannot be written: left as it is)"

        (ready / name).write_bytes(data)

    return (ready / name if (ready / name).exists() else None), f"{name} (+{added} new)"


def with_my_settings(name, new_dir, ready):
    """NasMount.sh / NasAutoMount.sh hold YOUR settings at the top (NAS address, share, mount folder): the package's file with them, in ready."""
    old_text = (SCRIPT_DIR / name).read_text(encoding="utf-8", errors="surrogateescape")      # a note of yours in other letters stops nothing
    new_text = (new_dir / name).read_text(encoding="utf-8", errors="surrogateescape")

    for variable in ("NAS_IP", "SHARE", "SUBPATH", "MOUNT_DIR", "CRED_FILE"):
        found = re.search(rf'^{variable}="([^"]*)"', old_text, re.M)

        if found:
            new_text = re.sub(rf'^({variable}=")[^"]*(")', lambda m, v=found.group(1): m.group(1) + v + m.group(2),
                              new_text, count=1, flags=re.M)

    with open(ready / name, "w", encoding="utf-8", errors="surrogateescape", newline="\n") as f:
        f.write(new_text)

    return ready / name


def cmd_upgrade(args, config, platform):
    """
    python savemanager.py upgrade <new zip or folder>     (or just 'upgrade' and type/drag the path)
    Installs a new version over this one WITHOUT touching Games.json, MyIDs.json, State or Logs.
    The old program files are copied to Upgrade-backups/<date>/ first:  upgrade --rollback  restores them.
    """
    import tempfile
    import zipfile

    if args.rollback:
        return roll_back()

    source, own = args.source, None

    if getattr(args, "auto", False):                        # 16.0: the Deck's watcher asked for it. Loaded now: later the file on the disk is the new version's
        if not source or platform == "Windows":
            print("--auto is for the Deck's watcher, with the package to install.")
            return 1

        sys.path.insert(0, str(SCRIPT_DIR))
        import selfupdate
        own = selfupdate.Update(sys.modules[__name__], config, platform)

    if not source:
        # 14.8.5: one line for the newest version; every version (once each) only when asked for
        found = package_versions(config, platform)
        versions = [(v, p) for v, p in found if v]
        newest = versions[0] if versions else None
        newer = newest if newest and version_key(newest[0]) > version_key(__version__) else None

        if found:
            print(f"\nInstalled: {__version__}")

            if newer:
                print(f"  1  Install {newer[0]} (newer)      {newer[1]}")
            else:
                print(f"  You have the newest version that was found ({newest[0] if newest else __version__}).")

            print(f"  A  Every version, one each ({len(found)}) - to go back to an older one")
            pick = ask(f"Choose ({'1, ' if newer else ''}A, or type/drag a path, Enter = cancel): ").strip().strip('"')

            if pick == "1" and newer:
                source = str(newer[1])
            elif pick.lower() == "a":
                print()

                for number, (version, path) in enumerate(found, start=1):
                    if version is None:
                        tag = "only some files"
                    elif version == __version__:
                        tag = "installed now"
                    elif version_key(version) > version_key(__version__):
                        tag = "newer"
                    else:
                        tag = "older - installs it in place of this one (yours is kept for upgrade --rollback)"

                    print(f"  {number:>3}  {version or '?':<10} {tag:<20}  {path}")

                pick = ask("Which one? (number, or type/drag a path, Enter = cancel): ").strip().strip('"')
                source = str(found[int(pick) - 1][1]) if pick.isdigit() and 1 <= int(pick) <= len(found) else pick
            else:
                source = pick
        else:
            source = ask("Path of the new version (a .zip or a folder - you can drag it in): ").strip().strip('"')

    if not source:
        return 1

    # a bare name like v14.1.zip is looked for here, then in this program's folder, then in Downloads
    for base in (Path.cwd(), SCRIPT_DIR, Path.home() / "Downloads", BACKUP_PACKAGES):
        if (base / source).exists():
            source = str(base / source)
            break

    if not Path(source).exists():
        print(f"Could not find {source}")
        return 1

    source = Path(source)

    if source.is_file():                                    # 15.5.0: to compare with the device that made the package
        print(f"Package code: {package_code(source)}   (on the PC that made it:  python savemanager.py version  shows the same code)")

    work = Path(tempfile.mkdtemp(prefix="gsm-upgrade-"))
    import atexit
    atexit.register(shutil.rmtree, work, True)              # 14.8.10: was left in the temp folder after every upgrade

    if source.is_file() and source.suffix.lower() == ".zip":
        try:
            with zipfile.ZipFile(source) as archive:
                broken = archive.testzip()                  # 14.7.1: a half-copied package is refused

                if broken is None:
                    archive.extractall(work)
        except Exception as error:                          # 15.9.34: also zlib.error, EOFError ...
            broken = str(error) or type(error).__name__

        if broken is not None:
            print(f"That package is damaged ({broken}). Nothing was installed.")
            return 1

        root = work
    else:
        root = source

    candidates = [root] + [d for d in root.iterdir() if d.is_dir()] if root.is_dir() else []
    # a package may hold only the files that changed, so ANY program file makes it a package
    new_dir = next((d for d in candidates if any((d / name).exists() for name in PROGRAM_FILES)), None)

    if new_dir is None:
        print("None of the program files were found in that package.")
        return 1

    old_version = __version__
    new_version = read_version(new_dir / "savemanager.py") if (new_dir / "savemanager.py").exists() else f"{old_version} (only some files)"
    print(f"\nInstalled version: {old_version}\nNew version:       {new_version}")

    if new_dir.resolve() == SCRIPT_DIR.resolve():
        print("That is this same folder - nothing to do.")
        return 0

    for name in package_program_files(new_dir):             # 14.7.1: never install a program file that cannot start (15.9.34: nor one that only the new version knows)
        problem = source_problem(new_dir / name) if name.endswith(".py") and (new_dir / name).exists() else ""

        if problem:
            print(f"{name} in that package is damaged ({problem}). Nothing was installed.")
            return 1

    if version_key(new_version) < version_key(old_version):
        print(f"Note: that package is OLDER than the installed version ({new_version} < {old_version}).")

    try:                                                    # 14.7.2: say what will change before asking
        differs, same, added = [], [], []

        for name in package_program_files(new_dir) + REPLACE_FILES:
            if not (new_dir / name).exists():
                continue

            if not (SCRIPT_DIR / name).exists():
                added.append(name)
            elif (new_dir / name).read_bytes() != (SCRIPT_DIR / name).read_bytes():
                differs.append(name)
            else:
                same.append(name)

        print(f"Changes: {', '.join(differs) or 'none'}" + (f"   New: {', '.join(added)}" if added else "")
              + f"   ({len(same)} file(s) the same as installed)")
    except OSError:
        pass

    if getattr(args, "check", False):                       # 14.8.8: look only
        print("Check only (--check): nothing was installed.")
        return 0

    if own:                                                 # 16.0: no question; it is tried in a copy instead
        code = own.tried(new_dir, new_version, package_program_files(new_dir))

        if code:
            return code
    elif not getattr(args, "yes", False) and ask("Install it? Your Games.json, MyIDs.json, logs and settings are not touched. [y/N]: ").strip().lower() != "y":
        return 1

    # 15.9.34: everything is made ready first, then the package and the old version are kept, and only then a program file is touched
    turn, backups = save_turn("upgrade", 0 if own else 60), save_turn("backup", 60)

    if not turn.__enter__():
        print("Another window is installing a version right now. Nothing was changed.")
        return selfupdate.NOT_NOW if own else 1

    if own and read_version(SCRIPT_DIR / "savemanager.py") != old_version:      # 16.0: another one did it a moment ago: the files here are not the old version any more
        turn.__exit__()
        print("Another version was installed a moment ago. Nothing was changed.")
        return selfupdate.NOT_NOW

    before_cut = kept_before_cut()
    backup = before_cut or UPGRADE_BACKUPS / f"v{old_version}_{datetime.now():%Y%m%d-%H%M%S}"
    first_time = not backup.exists()
    is_package = source.is_file() and source.suffix.lower() == ".zip"
    names = [name for name in package_program_files(new_dir) + REPLACE_FILES if (new_dir / name).exists()]
    installing = False

    try:
        ready = Path(tempfile.mkdtemp(prefix="gsm-upgrade-"))
        atexit.register(shutil.rmtree, ready, True)
        files = {name: new_dir / name for name in names}
        merged = []

        for name in ("NasMount.sh", "NasAutoMount.sh"):
            if name in files and (SCRIPT_DIR / name).exists():
                files[name] = with_my_settings(name, new_dir, ready)

        for name in MERGE_FILES:
            made, line = merged_file(name, new_dir, ready) if (new_dir / name).exists() else (None, None)
            files.update({name: made} if made else {})
            merged += [line] if line else []

        if is_package:
            keep_package(source)

        backup.mkdir(parents=True, exist_ok=True)

        # savemanager.py last: a kept version that has it is a whole one (roll_back)
        for name in sorted(dict.fromkeys(PROGRAM_FILES + names + MERGE_FILES + REPLACE_FILES), key=lambda n: n == "savemanager.py"):
            if not before_cut and (SCRIPT_DIR / name).exists():
                copy_atomic(SCRIPT_DIR / name, backup / name)

        if own:
            own.begin(new_version, backup)                  # 16.0: raises NotNow when something is open by now
        elif not backups.__enter__():                       # 16.3: a game may be open, a backup may not run: it loads its parts while it works
            raise OSError("a backup or sync is running right now: try again in a moment")

        installing = True
        write_text_atomic(halfway_note(), backup.name)
        put_program_files(files)
        halfway_note().unlink(missing_ok=True)
    except BaseException as error:
        if first_time and not isinstance(error, HalfInstalled):
            shutil.rmtree(backup, ignore_errors=True)       # only what was made a moment ago: --rollback must not find this version itself
            halfway_note().unlink(missing_ok=True)

        if not isinstance(error, (OSError, ValueError)):    # Ctrl+C
            raise

        if isinstance(error, NotNow):
            print(f"Not now: {error}. Nothing was changed.")
            return selfupdate.NOT_NOW

        if installing:
            return not_installed(error)

        print(f"The new version could not be made ready ({error}). Nothing was installed.")
        return 1
    finally:
        if own:
            own.end()

        backups.__exit__()
        turn.__exit__()

    if own:
        code = own.counts(backup, new_version)              # 16.0: does it start in its place as well? Else the old one is back now

        if code:
            return code

    copied = names

    # keep the package you installed from, out of the main folder; the other device is offered it only now that it is installed here
    if is_package:
        share_package_on_nas(source, config, platform)

        if source.parent.resolve() == SCRIPT_DIR.resolve():
            source.unlink()                       # it was lying in the main folder: the copy is enough

        print(f"The package is kept in Backups/Packages/{source.name}")

    # older packages lying in the program folder are no longer needed there
    for leftover in list(SCRIPT_DIR.glob("GameSaveManager*.zip")):
        if not (BACKUP_PACKAGES / leftover.name).exists():
            shutil.move(str(leftover), str(BACKUP_PACKAGES / leftover.name))
        else:
            leftover.unlink()

    print(f"\nUpdated: {', '.join(copied) or '-'}")
    print(f"Merged:  {', '.join(merged) or '-'}")
    plog.info("UPGRADE  %s -> %s  updated: %s", old_version, new_version, ", ".join(copied) or "-")

    if version_key(new_version) < version_key(old_version):         # 16.0
        skip_version(old_version, "you installed an older one")
    elif version_key(new_version) >= version_key(skipped_version()):
        skip_version("")

    still_missing = [name for name in REQUIRED_FILES if not (SCRIPT_DIR / name).exists()]

    if still_missing:
        print(f"WARNING: still missing next to the program: {', '.join(still_missing)}. "
              f"Some menu items will not work until a package that has them is installed.")
    print(f"The old version {old_version} is kept in  Backups/Program versions/{backup.name}  (undo with: upgrade --rollback)")
    print("Restart the program to use the new version.")
    return 0


def name_filter(text):
    """'Elden Ring, Duskfade' -> ['elden ring', 'duskfade'] (empty -> [])."""
    return [part.strip().lower() for part in str(text or "").split(",") if part.strip()]


def matches_filter(game, names):
    return any(n in game["Name"].lower() for n in names)


def analyze_for_pull(game, settings, platform, device_name, root, gate=True):
    """
    Decides what to do about this game WITHOUT changing anything. Returns (state, details):
      uptodate / local_ahead / pull / conflict / nocloud / nopath / busy / linked (16.0: linked_hold; not with gate=False, for whoever settles exactly that)
    16.8: the one answer to "which side changed since both were the same", for Sync all, the watcher, a game that starts and the buttons (tests/test_16_8_verdict.py has every
    state). Which save is further when both changed is another question (furthest_side). nocloud with "unfinished" in details: a first upload that was cut off.
    """
    save_set = get_save_set(game, settings, platform)

    if not save_set:
        return "nopath", {}

    name = game["Name"]

    if gate and linked_hold(device_name, name):
        # The other device played both programs apart, and one of the two saves is not here yet: fetched where nothing was played, so that the question shows the real two
        if name in linked_known(device_name)[2]:
            state, details = analyze_for_pull(game, settings, platform, device_name, root, gate=False)

            if state == "pull":
                return state, details

        return "linked", {"why": linked_hold(device_name, name)}

    game_folder = game_dir(root, name)
    current = game_folder / "Current"

    try:                                                    # 15.9.7: one look at the folder instead of a question for each of the two
        with os.scandir(game_folder) as listing:
            there = {entry.name: entry for entry in listing}
    except FileNotFoundError:
        return "nocloud", {}

    if "Current" not in there:
        return "nocloud", {}

    if PUSH_MARKER in there and upload_runs(game_folder / PUSH_MARKER, device_name):
        return "busy", {}

    include = game.get("Include", [])
    exclude = list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))
    local_files = save_set.files(include, exclude)
    local_digest = folder_digest(local_files) if local_files else None
    meta = read_meta(game_folder)
    remote_digest = meta.get("digest") or current_digest(game_folder, name)

    if not remote_digest:
        return "nocloud", {"unfinished": PUSH_MARKER in there}

    base = get_base(device_name, name)
    details = {"save_set": save_set, "local_files": local_files, "remote_digest": remote_digest,
               "device": meta.get("last_device") or "another device", "stopped": PUSH_MARKER in there,
               "game_folder": game_folder, "current": current, "include": include, "exclude": exclude}

    if local_digest == remote_digest or (local_digest and record_digest(game_folder, remote_digest) == local_digest):       # 15.7.0
        return "uptodate", details

    if holds_part(name, settings, platform, local_digest, remote_digest):       # 15.8.1
        return "uptodate", details

    if details["stopped"] and meta.get("adopted_from_v12"):                     # 16.8: as the launch and the senders (unfinished_upload): half a save counts for nothing
        return "nocloud", {"unfinished": True}

    details["behind"] = bool(local_files) and base == remote_digest and (behind_shared(      # 14.8.20
        name, device_name, local_digest, read_meta(game_folder), get_roots(settings, platform)[1]) or
        from_new_place(game, settings, platform, device_name, save_set, local_files))      # 15.9.23

    if local_files and base == remote_digest and not details["behind"]:
        return "local_ahead", details

    remote_files = in_its_places(game, list_files(current, include, exclude))
    details["remote_files"] = remote_files
    details["remote_newest"] = max((p.stat().st_mtime for p in remote_files.values()), default=0)
    details["local_newest"] = max((p.stat().st_mtime for p in local_files.values()), default=None)

    if not local_files:
        return "pull", details

    if details["behind"]:
        return "conflict", details

    if unchanged_since_sync(game, settings, platform, device_name, save_set, local_digest, game_folder):
        # Nothing changed HERE since we last synced, so the NAS copy is the other device's newer work (or a restore
        # it chose on purpose), whatever the file dates say. Safe: apply_restore keeps a Pre-restore snapshot first.
        return "pull", details

    if base is None and details["remote_newest"] <= details["local_newest"] + TIME_TOLERANCE_SECONDS:
        details["further"] = never_met(game, settings, local_files, remote_files)      # 15.9.1, 16.0
        return "conflict" if details["further"] else "local_ahead", details

    return "conflict", details


def verdict(game, settings, platform, device_name, root):
    """
    16.8: analyze_for_pull for whoever acts on the answer. "Changed on both devices" may only be an earlier save of the same linked game: that is noted (follow_line), and the
    answer made again.
    """
    state, details = analyze_for_pull(game, settings, platform, device_name, root)

    if state == "conflict" and follow_line(game, settings, platform, device_name):      # 16.0
        state, details = analyze_for_pull(game, settings, platform, device_name, root)

    return state, details


def waits_by_date(device_name, name, state, details):
    """15.9.0: a save that waits for your choice and is newer only by its date (never in step from here) is a choice for whoever shows the two: Sync refused it."""
    return "conflict" if state == "local_ahead" and details.get("remote_files") and name in waiting_conflicts(device_name) else state


def nas_copy_complete(game_folder, remote_files):
    """
    True when the backup's Current really holds what its meta.json says (the digest matches), so it is safe to copy
    into a game save. False means an upload was cut off or the files were changed by hand: do not pull it.
    Old folders without a digest are trusted as before.
    """
    meta = read_meta(game_folder)
    expected, leave = meta.get("digest"), meta.get("not_counted") or ()      # 15.9.0: a place the writing device does not have

    if meta.get("adopted_from_v12") and (Path(game_folder) / PUSH_MARKER).exists():
        return False                                        # 15.9.27: a first upload that was cut off, taken for a whole one by 15.6.0

    if not expected:
        # A backup from before version 14 has no record. 15.9.5: a NAS that went away just now has none either, and then "nothing is in the copy"
        # emptied the save here. So: the folder must still answer, and hold what was seen in it (os.scandir hides no error).
        try:
            with os.scandir(Path(game_folder) / "Current"):
                pass

            return (not (Path(game_folder) / PUSH_MARKER).exists()                         # 15.9.0: a first upload that was cut off
                    and set(list_files(Path(game_folder) / "Current", [], [])) >= set(remote_files) and bool(remote_files))
        except OSError:
            return False

    if remote_files and folder_digest(not_in(remote_files, leave)) == expected:
        return True

    everything = list_files(Path(game_folder) / "Current", [], [])     # the writing device may use other Include rules

    if not everything:
        return False

    found = folder_digest(not_in(everything, leave))
    return found == expected or found == record_digest(game_folder, expected)              # 15.7.0


def describe_fetch(restore_files, local_files, current, game, save_set, settings, platform):
    """
    15.9.0: describe_restore for a shared copy (`current` = its Current folder). A place the writing device does not have is not part of
    the save it sent: what is here of it stays, unless the one in the copy is newer. 15.9.1: the whole place or nothing of it; file by file
    one old file came into a newer save. And a place that is gone from this device for now (a card that is out) is not made anew: the old
    one would come back over it.
    """
    changes, leave = describe_restore(restore_files, local_files), read_meta(Path(current).parent).get("not_counted") or ()
    newest = lambda files, place: max((p.stat().st_mtime for name, p in files.items() if name.startswith(place + "/")), default=0)
    stays = [place for place in leave if newest(local_files, place) and newest(local_files, place) + TIME_TOLERANCE_SECONDS >= newest(restore_files, place)]
    kept = lambda c: stays and not not_in({c["file"]: 0}, stays)
    out = places_gone(game, save_set, settings, platform)

    if out:
        log.warning("%s: %s is not here now (a card that is out?): that part is not fetched.", game["Name"], ", ".join(out))

    return [c for c in changes if not kept(c) and not (out and not not_in({c["file"]: 0}, out))]


def places_gone(game, save_set, settings, platform):
    """15.9.0: the missing places of a game that were here before, or whose drive is not there. None when no place is here at all: then
    the game is new on this device, or was removed, and everything is put back as always."""
    missing = [label for label in save_set.missing(game) if any(label == known for known, _ in save_set.locations)]

    if not missing or not save_set.exists():
        return []

    fallback = get_roots(settings, platform)[1]
    own = game_dir(fallback, game["Name"]) if fallback else None
    record = read_meta(own) if own else {}
    known = places_known(record, own / "Current", missing) if own else []
    return [label for label, path in save_set.locations if label in missing and (label in known or not path.parent.exists())]


def places_known(record, current, missing):
    """Which of these missing places did this device have at an earlier backup? (`gone` in its record keeps it.)"""
    if not record or record.get("seeded"):
        return []

    return [label for label in missing if label in (record.get("gone") or ()) or
            label not in (record.get("not_counted") or ()) and (current / label).is_dir()]


def do_pull(game, settings, platform, device_name, details):
    """Fetches the shared copy. True = it is here. False = nothing here was changed (or it stopped, with the save from before in Versions)."""
    try:
        return fetch_shared(game, settings, platform, device_name, details)
    except OSError as error:                                # 15.9.5: also while the two are compared: it ended the whole Sync all
        log.warning("%s: the NAS stopped answering (%s). Nothing of your save here was changed.", game["Name"], error)
        return False


def fetch_shared(game, settings, platform, device_name, details):
    seen = upload_state(details["game_folder"])             # 16.0

    if not nas_copy_complete(details["game_folder"], details["remote_files"]):
        log.warning("%s: the NAS copy does not match its record (an upload may have been cut off) - not fetching it. "
                    "Your save is unchanged; the next backup from the other device repairs the NAS copy.", game["Name"])
        return False

    changes = describe_fetch(details["remote_files"], details["local_files"], details["current"], game, details["save_set"], settings, platform)

    try:
        copied = apply_restore(game, settings, platform, device_name, details["save_set"],
                               details["remote_files"], details["local_files"], changes, True, seen=seen)
    except OSError as error:                                # 15.9.0: it ended the whole Sync all. Here: a drive of this device
        log.warning("%s: the fetch stopped (%s). The save from before is in Versions (Undo the last restore).", game["Name"], error)
        return False

    if copied is None:
        return False

    set_base(device_name, game["Name"], details["remote_digest"])
    note_recent(device_name, game["Name"], details.get("device") or "another device",      # 15.4.0
                read_meta(details["game_folder"]).get("last_backup"))
    return True


def analyze_many(games, settings, platform, device_name, root, label):
    """
    14.7.6: analyze_for_pull (which only reads) for every game, several at a time, because most of the wait is the
    NAS answering. Returns {name: (state, details)}; a game whose check failed is left out so the caller checks it
    again on its own. Settings.CheckThreads: how many at once (default 6, 1 = one after the other as before).
    """
    from concurrent.futures import ThreadPoolExecutor

    try:
        workers = max(1, min(int(settings.get("CheckThreads", 6)), 16))
    except (TypeError, ValueError):
        workers = 6

    def one(game):
        try:
            return game["Name"], analyze_for_pull(game, settings, platform, device_name, root)
        except Exception:
            return game["Name"], None

    results = {}

    with Progress(label, total=len(games)) as bar:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            for name, result in pool.map(one, games):
                bar.step(name)

                if result is not None:
                    results[name] = result

    return results


# ----------------------------------------------------------------------
# 14.8.0  Grouped backup folders: <root>/Emu/Switch/Switch - Metroid Dread instead of everything in one folder
# ----------------------------------------------------------------------
# A backup root (the NAS folder, the local folder) is grouped when it holds LAYOUT_FILE. That file lists
# [name prefix, sub folder] pairs. A game whose name starts with a prefix lives in <root>/<sub folder>/<game>;
# every other game stays directly in the root, as before. A game that has not been moved yet is still found in
# the root, so a half-finished move, or a device that has only moved the NAS, never loses sight of a backup.
# Versions before 14.8.0 do not know any of this: every device must run 14.8.0 or newer before a root is grouped.
LAYOUT_FILE = "_GameSaveManager layout.json"
LAYOUT_FILE_NEW = "layout.json"           # 14.8.9: inside the _GameSaveManager program folder (NAS root stays tidy)


def layout_file(root):
    """
    14.8.9: where a backup root keeps its layout file: _GameSaveManager/layout.json if it is there, else the old
    root file if it is there, else the new place when the root has a _GameSaveManager folder (the NAS), else the old.
    """
    new, old = Path(root) / NAS_PROGRAM_DIR / LAYOUT_FILE_NEW, Path(root) / LAYOUT_FILE

    if new.is_file():
        return new

    if old.is_file():
        return old

    return new if (Path(root) / NAS_PROGRAM_DIR).is_dir() else old
LAYOUT_MIN_VERSION = "14.8.0"
_LAYOUT_CACHE = {}                     # str(root) -> (when read, groups)


def forget_layout(root):
    """16.6: whoever writes a layout file: the next question reads it again."""
    _LAYOUT_CACHE.pop(str(root), None)
    _ROOT_CACHE.pop(str(root), None)


_ROOT_CACHE = {}                       # 15.9.8: str(root) -> (when read, names in it, when the groups were read)
LAYOUT_CACHE_SECONDS = 60              # a root grouped by the other device is noticed within a minute


def backup_groups(root):
    """[(prefix, sub folder)] for a grouped root (longest prefix first), [] for a root that is not grouped."""
    key = str(root)
    cached = _LAYOUT_CACHE.get(key)

    if cached and time.time() - cached[0] < LAYOUT_CACHE_SECONDS:
        return cached[1]

    groups = []

    try:
        with open(layout_file(root), "r", encoding="utf-8") as f:
            data = json.load(f)

        for pair in data.get("groups", []):
            if isinstance(pair, list) and len(pair) == 2 and all(isinstance(x, str) and x.strip() for x in pair):
                sub = "/".join(safe_name(part) for part in pair[1].replace("\\", "/").split("/") if part.strip())

                if sub and not sub.startswith(("_", ".")):
                    groups.append((pair[0], sub))

        groups.sort(key=lambda pair: len(pair[0]), reverse=True)
    except (OSError, ValueError, AttributeError):
        groups = []

    _LAYOUT_CACHE[key] = (time.time(), groups)
    return groups


def group_for(root, leaf):
    """The sub folder a game folder belongs in on this root, or None."""
    for prefix, sub in backup_groups(root):
        if leaf.startswith(prefix):
            return sub

    return None


def game_dir(root, game_name):
    """
    Where a game's backups are under a backup root. Not grouped: <root>/<game>, exactly as before 14.8.0.
    Grouped: <root>/<sub folder>/<game>, unless the game is still in the root because it has not been moved yet.
    """
    root = Path(root)
    leaf = safe_name(game_name)
    sub = group_for(root, leaf)

    if not sub:
        return root / leaf

    nested = root / sub / leaf
    loose = names_in_root(root)

    if loose is not None and leaf not in loose:             # 15.9.8: this was a question to the NAS for every game, several times over
        return nested

    try:
        if not nested.exists() and (root / leaf).exists():
            return root / leaf
    except OSError:
        pass

    return nested


def names_in_root(root):
    """15.9.8: what lies directly in a grouped root (the games that were not moved into their group yet are there), read once a minute like the
    groups themselves; None when it cannot be read."""
    key = str(root)
    cached = _ROOT_CACHE.get(key)

    if cached and time.time() - cached[0] < LAYOUT_CACHE_SECONDS and _LAYOUT_CACHE.get(key, (0,))[0] <= cached[2]:
        return cached[1]

    try:
        names = set(os.listdir(root))
    except OSError:
        return None

    _ROOT_CACHE[key] = (time.time(), names, _LAYOUT_CACHE.get(key, (0,))[0])
    return names


def game_folders(root):
    """
    Everything a walk through a backup root used to see: the entries directly in the root, and for a grouped root
    the entries inside its group folders instead of the group folders themselves. Sorted by name.
    """
    root = Path(root)
    subs = sorted({sub for _, sub in backup_groups(root)})
    tops = {sub.split("/")[0] for sub in subs}
    found = [entry for entry in root.iterdir() if entry.name not in tops]

    for sub in subs:
        try:
            found += list((root / sub).iterdir())
        except OSError:
            continue

    return sorted(found, key=lambda entry: entry.name.lower())


def game_folder_names(root):
    """
    15.9.1: the names of the folders in game_folders(root). The listing itself says what is a folder; asking is_dir() for each one was a
    question to the NAS per game, at every start of the program.
    """
    root, names = Path(root), set()
    subs = {sub for _, sub in backup_groups(root)}
    tops = {sub.split("/")[0] for sub in subs}

    with os.scandir(root) as entries:
        names.update(entry.name for entry in entries if entry.name not in tops and entry.is_dir())

    for sub in subs:
        try:
            with os.scandir(root / sub) as entries:
                names.update(entry.name for entry in entries if entry.is_dir())
        except OSError:
            continue

    return names


def default_groups(config):
    """
    The grouping offered for this Games.json: Switch titles, each per-card / per-folder emulator and the old
    whole-emulator entries go under Emu/. Normal games stay in the root.
    """
    groups = {}

    for game in config.get("Games", []):
        name = str(game.get("Name", ""))

        if name.startswith("zEmu_"):
            groups["zEmu_"] = "Emu/Whole emulators"
        elif name.startswith("Switch - "):
            groups["Switch - "] = "Emu/Switch"
        elif game.get("Virtual") and " - " in name:
            label = name.split(" - ", 1)[0]
            groups[label + " - "] = "Emu/" + safe_name(label)

    return sorted(([prefix, sub] for prefix, sub in groups.items()), key=lambda pair: (-len(pair[0]), pair[0]))


def layout_moves(root, groups):
    """[(from, to, why not or '')] for the game folders in the root that belong in a group folder."""
    root = Path(root)
    ordered = sorted(((p, s) for p, s in groups), key=lambda pair: len(pair[0]), reverse=True)
    tops = {sub.split("/")[0] for _, sub in ordered}
    moves = []

    for entry in sorted(root.iterdir(), key=lambda e: e.name.lower()):
        if not entry.is_dir() or entry.name.startswith(("_", ".")) or entry.name in tops:
            continue

        sub = next((s for p, s in ordered if entry.name.startswith(p)), None)

        if not sub:
            continue

        target = root / sub / entry.name
        why = ""

        try:
            marker, playing = entry / PUSH_MARKER, entry / ".playing.json"

            if target.exists():
                why = "a folder with this name is already in the group folder (look at both)"
            elif marker.exists() and not old_marker(marker):
                why = "an upload is in progress"
            elif playing.exists() and age_there(playing) < 600:
                why = "being played right now"
        except OSError as error:
            why = str(error)

        moves.append((entry, target, why))

    return moves


def cmd_layout(args, config, platform):
    """
    14.8.0  'layout': group the backup folders (Emu/Switch/..., Emu/DuckStation/...) so the backup root is not one
    long list. Without --apply it only shows what would move. --apply moves the folders (a rename each, nothing is
    copied or deleted) on the NAS and in this device's local folder; --undo moves them back.
    Every device must run 14.8.0 or newer first: an older version would not find the moved backups.
    """
    settings = config.get("Settings", {})
    device_name = get_device_name(settings, platform)
    primary, fallback = get_roots(settings, platform)
    roots = [(label, Path(root)) for label, root in (("NAS", primary), ("Local", fallback)) if root and reachable(root)]

    if not roots:
        print("No backup folder is reachable.")
        return 1

    if getattr(args, "undo", False):
        for label, root in roots:
            for old, sub in NAS_PROGRAM_SUBS.items():          # 14.8.6: the program folders go back to their old names
                try:
                    if (root / NAS_PROGRAM_DIR / sub).is_dir() and not (root / old).exists():
                        os.rename(root / NAS_PROGRAM_DIR / sub, root / old)
                        print(f"  {label}: {NAS_PROGRAM_DIR}/{sub} -> {old}")
                except OSError as error:
                    print(f"  {label}: {NAS_PROGRAM_DIR}/{sub} could not be moved back ({error})")

            try:
                (root / NAS_PROGRAM_DIR).rmdir()
            except OSError:
                pass

            back = failed = 0

            for sub in sorted({sub for _, sub in backup_groups(root)}):
                for entry in sorted((root / sub).iterdir()) if (root / sub).is_dir() else []:
                    try:
                        if (root / entry.name).exists():
                            failed += 1
                            print(f"  {label}: {entry.name} is also in the root - left in {sub}")
                        else:
                            os.rename(entry, root / entry.name)
                            back += 1
                    except OSError as error:
                        failed += 1
                        print(f"  {label}: {entry.name} could not be moved back ({error})")

            for sub in sorted({s for _, s in backup_groups(root)}, key=len, reverse=True):
                for folder in (root / sub, (root / sub).parent):
                    try:
                        if folder != root:
                            folder.rmdir()
                    except OSError:
                        pass

            if not failed:
                layout_file(root).unlink(missing_ok=True)

            _LAYOUT_CACHE.pop(str(root), None)
            plog.info("LAYOUT   %s: %d folder(s) moved back to the root, %d left", root, back, failed)
            print(f"  {label} ({root}): {back} folder(s) moved back" + (f", {failed} left where they are (the grouping stays on)" if failed else "; not grouped any more"))

        return 0

    plan = []

    for label, root in roots:
        groups = backup_groups(root) or [tuple(pair) for pair in default_groups(config)]
        plan.append((label, root, groups, layout_moves(root, groups)))

    apply = getattr(args, "apply", False)
    print()

    for label, root, groups, moves in plan:
        ready = [m for m in moves if not m[2]]
        entries = len([e for e in root.iterdir() if e.is_dir() and not e.name.startswith(("_", "."))])
        print(f"  {label} ({root}): {entries} folders in the root now; {len(ready)} would move, {entries - len(ready)} stay"
              + ("   [already grouped]" if backup_groups(root) else ""))
        counts = {}

        for source, target, why in moves:
            counts[target.parent.relative_to(root).as_posix()] = counts.get(target.parent.relative_to(root).as_posix(), 0) + (0 if why else 1)

            if why:
                print(f"     not moved: {source.name} ({why})")

        for sub in sorted(counts):
            print(f"     {counts[sub]:>4}  ->  {sub}/")

    nas_root = next((root for label, root in roots if label == "NAS"), None)
    program_moves = program_folder_moves(nas_root) if nas_root else []

    if program_moves:
        print(f"  NAS program folders: {len(program_moves)} would move into {NAS_PROGRAM_DIR}/ ("
              + ", ".join(f"{s.name} -> {t.parent.name}/{t.name}" for s, t in program_moves)
              + f"); needs every device on {PROGRAM_DIR_MIN_VERSION} or newer")

    if not apply:
        print("\n  Nothing was changed. To do it:  layout --apply   (after every device runs "
              f"{LAYOUT_MIN_VERSION} or newer).  To go back later:  layout --undo")
        return 0

    # every other device this Games.json names must have reported a new enough version on the NAS
    alone = getattr(args, "no_other_device", False)

    if not alone:
        behind = devices_behind(settings, platform, primary, device_name, LAYOUT_MIN_VERSION)

        if behind:
            print(f"\n  Not done: {', '.join(behind)} must run {LAYOUT_MIN_VERSION} or newer first (upgrade it and start its menu once "
                  f"while the NAS is reachable). An older version would not find the moved backups and would upload them "
                  f"again as new. If no other device uses this backup folder:  layout --apply --no-other-device")
            return 1

    for label, root, groups, moves in plan:
        if not backup_groups(root):
            write_json_atomic(layout_file(root), {"version": 1, "groups": [list(pair) for pair in groups],
                                                    "applied": datetime.now().isoformat(timespec="seconds"), "by": device_name,
                                                    "needs": LAYOUT_MIN_VERSION}, ensure_ascii=False)
            _LAYOUT_CACHE.pop(str(root), None)

        moved = failed = 0

        with Progress(f"Moving folders ({label})", total=len(moves)) as bar:
            for source, target, why in moves:
                bar.step(source.name)

                if why:
                    continue

                try:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    os.rename(source, target)
                    moved += 1
                except OSError as error:
                    failed += 1
                    print(f"  {label}: {source.name} could not be moved ({error}) - it stays where it is and is still used")

        plog.info("LAYOUT   %s grouped by %s: %d folder(s) moved, %d not", root, device_name, moved, failed + len([m for m in moves if m[2]]))
        print(f"  {label}: {moved} folder(s) moved." + (f" {failed} could not be moved (still used where they are)." if failed else ""))

    if program_moves:
        behind = [] if alone else devices_behind(settings, platform, primary, device_name, PROGRAM_DIR_MIN_VERSION)

        if behind:
            print(f"  NAS program folders not moved yet: {', '.join(behind)} must run {PROGRAM_DIR_MIN_VERSION} or newer "
                  f"first (an older version would make the old folders again). Run  layout --apply  again after that.")
        else:
            for source, target in program_moves:
                try:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    os.rename(source, target)
                    plog.info("LAYOUT   %s -> %s", source, target)
                    print(f"  NAS: {source.name} -> {NAS_PROGRAM_DIR}/{target.name}")
                except OSError as error:
                    print(f"  NAS: {source.name} could not be moved ({error}) - it stays where it is and is still used")

    print("  Done. The other device moves its own local folder the same way:  layout --apply")
    return 0


def at_once(ask_nas, items, settings):
    """15.9.8: [ask_nas(item) ...] in the same order, several at a time (Settings.CheckThreads, default 6): most of it is waiting for the NAS."""
    items = list(items)
    threads = max(1, min(16, int(settings.get("CheckThreads", 6) or 1)))

    if threads == 1 or len(items) < 2:
        return [ask_nas(item) for item in items]

    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=threads) as pool:
        return list(pool.map(ask_nas, items))


def local_backup_waiting(local_folder, nas_folder, remote=None):
    """
    14.7.7: True when a local backup still has to go to the NAS. Decided by the save's fingerprint, as Sync does:
    the same fingerprint on both sides is the same save, whatever the dates say. (Status used to compare the dates
    and kept listing games whose NAS copy was identical but had been written earlier.)
    remote (16.0): the record on the NAS, when the caller has read it already.
    """
    local = read_meta(local_folder)

    if not local.get("last_backup") and not local.get("digest"):
        return False

    if remote is None:
        remote = read_meta(nas_folder)

    if local.get("digest") and remote.get("digest") and local["digest"] == remote["digest"]:
        return False                   # the same save on both sides

    # 14.8.0: a different save only waits when the local one is the newer of the two (an older local backup is
    # simply out of date, e.g. after a newer save was fetched from the other device)
    return (local.get("last_backup") or "") > (remote.get("last_backup") or "")


def _listing(files):
    """{relative name: size} - enough to see that a copy is not what it should be, without reading the files."""
    found = {}

    for relative, path in files.items():
        try:
            found[relative] = path.stat().st_size
        except OSError:
            found[relative] = -1

    return found


def find_repairs(config, platform, deep=False):
    """
    14.7.7: NAS copies that do not hold what their own record says, and upload markers left behind. Reads only.
    Returns a list of dicts: game, kind, text, and for the ones that can be mended safely what to copy.
      refill  - the record's fingerprint equals the save on this device, but files are missing or different in the
                NAS Current folder: the same save can simply be copied in again (nothing is decided, the record
                already says this is the content).
      marker  - an "upload in progress" marker older than 2 hours on a copy that is complete.
      ask     - the NAS copy is damaged and this device does not have that save: you have to choose (Restore).
    Without deep, a copy this device cannot vouch for is only examined when its Current folder is empty or it
    carries an old marker (reading every file of every copy is what verify / --deep is for).
    """
    from concurrent.futures import ThreadPoolExecutor

    settings = config.get("Settings", {})
    primary, _ = get_roots(settings, platform)

    if not primary or not reachable(primary):
        return None

    games = available_games(config["Games"], settings, platform)

    def one(game):
        try:
            name = game["Name"]
            folder = game_dir(Path(primary), name)
            meta = read_meta(folder)
            digest = meta.get("digest")
            marker = folder / PUSH_MARKER
            stale_marker = old_marker(marker)

            if not digest or (marker.exists() and not stale_marker):
                return None

            save_set = get_save_set(game, settings, platform)
            include = game.get("Include", [])
            exclude = list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))
            local_files = save_set.files(include, exclude) if save_set and save_set.exists() else {}
            nas_files = in_its_places(game, list_files(folder / "Current", include, exclude))

            if local_files and folder_digest(local_files) == digest:
                wrong = sorted(k for k in local_files if _listing(local_files)[k] != _listing(nas_files).get(k))

                if wrong:                                   # 14.8.0: extra files on the NAS alone are not a missing save
                    return {"game": name, "kind": "refill", "folder": folder, "files": local_files, "wrong": wrong,
                            "text": f"{name}: {len(wrong)} of {len(local_files)} file(s) missing or different in the NAS copy "
                                    f"(its record matches the save on this device)"}

                if stale_marker:
                    return {"game": name, "kind": "marker", "folder": folder,
                            "text": f"{name}: an old 'upload in progress' marker on a complete copy"}

                return None

            if not nas_files or stale_marker or deep:      # deep: every copy is read and checked (slow on a big NAS)
                if nas_copy_complete(folder, nas_files):
                    if stale_marker:
                        return {"game": name, "kind": "marker", "folder": folder,
                                "text": f"{name}: an old 'upload in progress' marker on a complete copy"}

                    return None

                return {"game": name, "kind": "ask", "folder": folder,
                        "text": f"{name}: the NAS copy does not hold what its record says, and the save on this device is "
                                f"{'different' if local_files else 'not there'} - restore a version (game menu 3) or back up from "
                                f"the device that has the right save"}
        except Exception as error:
            return {"game": game.get("Name", "?"), "kind": "error", "text": f"{game.get('Name', '?')}: could not be checked ({error})"}

        return None

    found = []

    with Progress("Checking the NAS copies against their records", total=len(games)) as bar:
        with ThreadPoolExecutor(max_workers=6) as pool:
            for game, result in zip(games, pool.map(one, games)):
                bar.step(game["Name"])

                if result:
                    found.append(result)

    return found


def cmd_repair(args, config, platform):
    """
    14.7.7  'repair [--fix]': lists NAS copies that do not hold what their record says and old upload markers.
    Without --fix nothing is changed. With --fix: a copy whose record matches the save on this device gets its
    missing files copied in again and is then checked against the record; a marker is removed only from a copy that
    passed the same check. Anything that needs a choice is only listed.
    """
    found = find_repairs(config, platform, deep=getattr(args, "deep", False))

    if found is None:
        print("The NAS is not reachable, so nothing was checked.")
        return 1

    if not found:
        print("Every NAS copy looked at holds what its record says. Nothing to repair.")
        return 0

    fix = getattr(args, "fix", False)
    mended = 0
    print()

    for item in found:
        print(f"  {item['text']}")

        if not fix or item["kind"] not in ("refill", "marker"):
            continue

        try:
            folder = item["folder"]

            if item["kind"] == "refill":
                for relative in item["wrong"]:
                    copy_atomic(item["files"][relative], folder / "Current" / relative)

            if nas_copy_complete(folder, in_its_places(next((g for g in config["Games"] if g["Name"] == item["game"]), None), list_files(folder / "Current", [], []))):
                marker = folder / PUSH_MARKER

                if old_marker(marker):
                    marker.unlink()

                mended += 1
                plog.info("REPAIR   %s: %s - mended, the copy now matches its record", item["game"], item["kind"])
                print("     -> mended: the NAS copy now matches its record")
            else:
                print("     -> still does not match its record: left as it is")
        except OSError as error:
            print(f"     -> could not be mended ({error})")

    can = len([i for i in found if i["kind"] in ("refill", "marker")])
    needs_you = len([i for i in found if i["kind"] == "ask"])

    if fix:
        print(f"\n  Mended {mended} of {can}. {needs_you} need your choice (listed above)." if (can or needs_you) else "")
    else:
        print(f"\n  {can} can be mended safely with:  repair --fix   (or Tools).  {needs_you} need your choice. Nothing was changed.")

    return 0


def syncall_in_short(uploaded, pulled, later, conflicts, failed):
    """15.7.0: what Sync all did, in one line."""
    parts = [f"{len(names)} {text}" for names, text in ((uploaded, "sent"), (pulled, "fetched"), (later, "still to be uploaded"),
                                                       (conflicts, "NEED YOUR CHOICE"), (failed, "with a problem")) if names]
    return "In short: " + (", ".join(parts) if parts else "nothing to do, everything is the same on both sides") + "."


def syncall_preview(args, config, platform, primary, fallback):
    """
    14.7.5  'syncall --preview': what Sync all would do for every game, without copying, asking or recording
    anything (it uses the same check, analyze_for_pull, which only reads).
    """
    settings = config.get("Settings", {})
    device_name = get_device_name(settings, platform)
    only = name_filter(getattr(args, "only", ""))
    skip = name_filter(getattr(args, "skip", ""))
    games = [g for g in available_games(config["Games"], settings, platform)
             if (not only or matches_filter(g, only)) and not matches_filter(g, skip)]
    waiting = []

    if fallback and reachable(fallback):
        there, synced, sent = {f.name for f in game_folders(primary)}, read_state(device_name), read_sent(device_name)
        chosen = {n for n, e in load_conflicts(device_name).items() if e.get("keep") == "mine"}
        folders = [f for f in game_folders(fallback) if f.is_dir() and (f / "Current").exists() and read_meta(f).get("last_backup")
                   and not in_step_already(f, there, synced, sent, chosen)]      # 15.9.8: as Sync all itself; the others several at a time
        waiting = [f.name for f, waits_ in zip(folders, at_once(lambda f: local_backup_waiting(f, game_dir(primary, f.name)), folders, settings)) if waits_]

    held = {safe_name(game["Name"]): game["Name"] for game in games if linked_hold(device_name, game["Name"])}      # 16.0: neither sent nor fetched before the choice
    waiting = [name for name in waiting if name not in held]
    upload, fetch, ask_you, same, busy, failed = [], [], [], 0, [], []
    quick = analyze_many(games, settings, platform, device_name, primary, "Looking at every game (nothing is changed)")

    if True:
        for game in games:
            name = game["Name"]

            try:
                state, details = quick[name] if name in quick else analyze_for_pull(game, settings, platform, device_name, primary)
            except Exception as error:
                failed.append(f"{name} ({error})")
                continue

            if state in ("local_ahead", "nocloud"):
                save_set = get_save_set(game, settings, platform)
                exclude = list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))

                if save_set and save_set.exists() and save_set.files(game.get("Include", []), exclude):
                    upload.append(name + ("  (first backup)" if state == "nocloud" else ""))
            elif state == "uptodate":
                same += 1
            elif state == "busy":
                busy.append(name)
            elif state == "linked":                         # 16.0
                held[safe_name(name)] = name
            elif state == "pull":
                fetch.append(f"{name}  (from {details.get('device', 'another device')})")
            elif state == "conflict":
                policy = conflict_policy(game, settings)
                what = {"AlwaysLocal": "this device's save is kept", "AutoNewest": "the newer one is taken"}.get(policy, "you are asked")

                if policy in ("AutoNewest", "Furthest") and never_by_date(device_name, name):
                    what = "you are asked"                  # 15.9.0: a save that was put back on purpose
                elif policy == "Furthest":                  # 15.9.0
                    side, said = furthest_side(game, details["local_files"], details["remote_files"], details["game_folder"],
                                               details["device"], details.get("behind"))
                    what = said if side else f"you are asked. {said}"

                ask_you.append(f"{name}  ({details.get('further') or ('older save here' if details.get('behind') else 'both changed')}: {what})")

    print()
    print(f"  Sync all preview on {device_name}: {len(games)} game(s) looked at, nothing was changed")

    for title, items in (("Step 1 - local backups that would be sent to the NAS", waiting),
                         ("Would be uploaded (this device's save is newer)", upload),
                         ("Would be fetched (the other device's save is newer; yours is kept in Versions first)", fetch),
                         ("Changed on both devices", ask_you),
                         ("Two different saves on this device: not sent and not fetched before you choose (NEEDS YOU)", sorted(held.values())),
                         ("Skipped for now (an upload is in progress)", busy),
                         ("Could not be checked", failed)):
        if items:
            print(f"  {title} ({len(items)}):")

            for item in items[:40]:
                print(f"     - {item}")

            if len(items) > 40:
                print(f"     ... and {len(items) - 40} more")

    print(f"  Already the same on both sides: {same}")

    if not (waiting or upload or fetch or ask_you or held):
        print("  Nothing to do.")

    return 0


REFRESHED = []                                              # 16.1: games whose second backup, on this device, was only brought up to date by the last Sync
LAST_SYNC = {"conflicts": [], "short": "", "held": 0, "sent": 0, "names": []}      # 16.0: short: what Sync all did in one line; held: wait for the choice of a linked game; sent: by Sync


def choose_conflicts(config, platform, names=None, choose=None):
    """
    14.8.12: goes through the saves changed on both devices (the remembered list, or `names`) one by one: use the
    other device's save (yours goes to Versions), keep yours (sent at once, 16.0), or decide later. Through solving.choice_on_screen.
    `choose(game, details)` returns "nas" / "mine" / None; the default asks with typed letters.
    """
    settings = config.get("Settings", {})
    device_name = get_device_name(settings, platform)
    names = list(names if names is not None else sorted(waiting_conflicts(device_name)))
    by_name = {g["Name"]: g for g in config.get("Games", [])}

    def ask_letters(game, details):
        print("\n  " + conflict_text(game, details, device_name))
        print("\n" + "\n".join(compare_lines(game, details.get("remote_files", {}), details.get("local_files", {}),      # 15.5.0
                                             (f"N: from {details.get('device')}", "M: mine, this device"))
                               + why_lines(conflict_why(game, settings, platform, device_name, details))) + "\n")        # 15.9.1
        third = before_line(details)                        # 16.0
        print(f"  S = {third}\n" if third else "", end="")
        pick = ask(f"  N = use the save from {details.get('device')} (yours goes to Versions)   M = keep mine   "
                   f"{'S = the save from before   ' if third else ''}Enter = later: ").strip().lower()
        return {"n": "nas", "m": "mine", "s": "before" if third else None}.get(pick)

    if not names:
        print("No save is waiting for your choice.")
        return 0

    for name in names:
        game = by_name.get(name)

        if game is None:
            note_conflict(device_name, name, None)          # the game is not on this device any more
            continue

        solving = own_part("solving")                       # 16.0: never under an open game, and a save that is kept is sent at once
        print(f"\n{shown_name(game)}: {solving.choice_on_screen(sys.modules[__name__], game, config, platform, choose or ask_letters, solving.typed(sys.modules[__name__]))}")

    return 0      # 14.8.12: the games the last Sync all left for you to choose


@in_turn
def cmd_syncall(args, config, platform):
    """
    Sync everything: (1) send saves that were waiting for the NAS, (2) go through every game on this device
    and fetch the newest save from the NAS when another device saved later. Safe cases are done by
    themselves; if BOTH devices changed a save you are asked (or, with --yes, it is left alone and listed).
      python savemanager.py syncall [--only "a, b"] [--skip "a, b"] [--yes]
    """
    settings = config.get("Settings", {})
    device_name = get_device_name(settings, platform)
    setup_logging("SyncAll", device_name)
    primary, fallback = get_roots(settings, platform)

    if not primary or not reachable(primary):
        log.error("The NAS is not reachable - nothing to fetch.")
        return 1

    warn_low_space(settings, platform)                      # 14.7.2
    LAST_SYNC["names"] = []                                 # 16.1
    REFRESHED.clear()

    if getattr(args, "preview", False):                     # 14.7.5: say what would happen, do nothing
        return syncall_preview(args, config, platform, primary, fallback)

    if not nas_writable(primary):                           # 14.8.8: once, instead of failing game by game
        log.error("The NAS answers but cannot be written to (read-only or full?) - nothing was synced.")
        log.error("On the Deck: mount the share again (NasAutoMount / NasMount.sh), then run Sync all again.")
        return 1

    if fallback and reachable(fallback) and any((f / "Current").exists() for f in game_folders(fallback)):
        log.info("Step 1: sending saves that were waiting for the NAS ...")
        cmd_sync(argparse.Namespace(quick=True), config, platform)
        setup_logging("SyncAll", device_name)

    if any(what == "copy" for _, what, _, _ in step_now(settings, platform, "before Sync all")):      # 15.0.0
        config["Games"] = [newest_switch_copy(g, platform) for g in config["Games"]]

    only = name_filter(getattr(args, "only", ""))
    skip = name_filter(getattr(args, "skip", ""))
    games = [g for g in available_games(config["Games"], settings, platform)
             if (not only or matches_filter(g, only)) and not matches_filter(g, skip)]
    log.info("")
    log.info("Step 2: checking %d game(s) for a newer save from another device ...", len(games))
    interactive = not getattr(args, "yes", False) and not launched_by_steam()
    results, busy = {"uptodate": 0, "nolocal": 0, "busy": 0}, []
    called = lambda name: said_name(name, config.get("Games", []))      # 16.1
    some = lambda names: ", ".join(map(called, names))
    uploaded = []
    later, behind = [], []                                 # 14.8.20
    further = {}                                            # 15.9.1
    pulled = []
    conflicts = []
    kept, sent = [], set()
    failed, held = [], {}                                   # held (16.0): {game: why it waits for another choice}

    def keep_and_send(game, details):
        """15.9.19: this device's save was chosen: sent now (it waited for the next Sync, and until then the other device had the old one)."""
        name = game["Name"]
        set_base(device_name, name, details["remote_digest"])
        keep_this_save(game, settings, platform, device_name)
        settle_linked(game, "mine", settings, platform, device_name)      # 16.0
        kept.append(name)

        if send_kept(game, settings, platform, device_name):
            sent.add(name)

        log.info("[%d/%d] %s: this device's save is kept%s", number, len(games), called(name),
                 " and sent; the one that was on the NAS is in Versions" if name in sent else ", still to be sent")

    def take_theirs(game, details):
        name = game["Name"]

        if not do_pull(game, settings, platform, device_name, details):
            return False

        log.info("[%d/%d] %s: NAS save used (yours kept in Versions)", number, len(games), name)
        pulled.append(name)
        note_event(device_name, "chosen", name, by=details.get("device") or "another device")      # 16.0
        settle_linked(game, "nas", settings, platform, device_name)      # 16.0
        return True

    NEWER_THAN_FETCHED.clear()
    first_step = [name for name in LAST_SYNC["names"] if name]      # 16.1: what the first step sent was missing in the summary

    # 14.7.6: every game is checked first, several at a time. A game that needs anything done is then checked again
    # on its own right before it is done, exactly as before, so nothing is ever decided on an old answer.
    quick = analyze_many(games, settings, platform, device_name, primary, "Checking for newer saves")

    with Progress("Uploading and fetching", total=len(games)) as bar:
        for number, game in enumerate(games, start=1):
            name = game["Name"]
            bar.step(name)

            try:
                state, details = quick.get(name, (None, None))

                if state not in ("uptodate", "busy", "nopath"):
                    state, details = verdict(game, settings, platform, device_name, primary)
            except Exception:
                log.exception("FAILED: %s", called(name))
                failed.append(name)
                continue

            if state == "linked":                           # 16.0
                held[name] = details["why"]
                log.warning("[%d/%d] %s: %s", number, len(games), called(name), details["why"])
                continue

            if state == "conflict" and name in linked_pending(device_name):      # 16.0: its other entry was fetched in this very run: looked at again at the end
                continue

            if state in ("local_ahead", "nocloud"):
                save_set = get_save_set(game, settings, platform)
                include = game.get("Include", [])
                exclude = list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))

                if not (save_set and save_set.exists() and save_set.files(include, exclude)):
                    results["nolocal"] += 1
                    continue

                try:
                    result, nas_status = post_game_backup(game, settings, platform, device_name)

                    if nas_status in ("stale_local", "nas_changed") or result == "conflict":      # 14.8.20: refused
                        log.warning("[%d/%d] %s: NOT uploaded, the shared copy was left alone (%s) - needs your choice",
                                    number, len(games), called(name), nas_status)
                        conflicts.append(name)
                    elif nas_status.startswith("pending") or nas_status in ("busy", "unfinished", "needs_sync", "linked"):      # 15.9.0: was "uploaded"
                        log.warning("[%d/%d] %s: saved here, still to be uploaded (%s)", number, len(games), called(name), nas_status)
                        later.append(name)
                    elif nas_status == "same" and result == "unchanged":      # 16.1: it was called "uploaded" at every Sync all (an old record on the NAS), and nothing was sent
                        log.info("[%d/%d] %s: the backup is up to date, nothing was sent", number, len(games), called(name))
                        results["uptodate"] += 1
                    else:
                        log.info("[%d/%d] %s: this device's save is newer - uploaded (%s)", number, len(games), called(name), nas_status)
                        uploaded.append(name)
                except Exception:
                    log.exception("FAILED to upload %s", called(name))
                    failed.append(name)

                continue

            if state in ("uptodate", "busy"):
                results[state] += 1

                if state == "busy":                         # 16.1: nobody was told that this game was passed over
                    busy.append(name)
                    log.warning("[%d/%d] %s: not looked at, an upload of this game is still marked as running on the NAS", number, len(games), called(name))

                if state == "uptodate" and game.get("SwitchCopies"):      # 15.9.14: after "keep mine" another emulator kept its old save
                    try:
                        keep_copies_in_step(game, settings, platform, device_name)
                    except Exception:
                        log.exception("%s: could not bring the other emulators' copies in step", name)

                if state == "uptodate" and details:
                    if details.get("stopped") and fallback:     # 15.9.7: an upload of another save to it stopped halfway
                        make_whole(game_dir(fallback, name), details["game_folder"], device_name)

                    if known_damaged(device_name, details["game_folder"].name):      # 15.9.12: a backup compares the files then
                        backup_game(game, settings, platform, primary, device_name, False, False)

                    set_base(device_name, name, details["remote_digest"])
                    note_conflict(device_name, name, None)      # 14.8.12
                    note_files_late(game, details["game_folder"], details["local_files"], details["remote_digest"], device_name)      # 16.12

                continue

            if state == "nopath":
                continue

            if state == "pull":
                ok = do_pull(game, settings, platform, device_name, details)
                log.info("[%d/%d] %s: %s", number, len(games), called(name), f"newer save fetched from {details['device']}" if ok else "could not fetch")
                (pulled if ok else failed).append(name)
                continue

            # a real conflict: both devices changed it, or the save here is an older one (14.8.20)
            if details.get("behind"):
                behind.append(name)

            if details.get("further"):                      # 15.9.1: never in step here, and the one on the NAS is further
                further[name] = details["further"]
                log.warning("[%d/%d] %s: %s", number, len(games), called(name), details["further"])

            policy = conflict_policy(game, settings)

            if policy == "AlwaysLocal" and ADDED_HERE not in str((load_conflicts(device_name).get(name) or {}).get("why", "")):      # 16.0: that one is asked
                keep_and_send(game, details)
                continue

            by_itself = not never_by_date(device_name, name)
            side, said, was_read = None, "", {}

            if policy == "Furthest" and by_itself:          # 15.9.0
                side, said = furthest_side(game, details["local_files"], details["remote_files"], details["game_folder"],
                                           details["device"], details.get("behind"), was_read)
                log.info("[%d/%d] %s: %s", number, len(games), called(name), said)
                said = f"\n{said}"

            if policy == "AutoNewest" and by_itself:
                use_remote = details["remote_newest"] > (details["local_newest"] or 0)
            elif side:
                use_remote = side == "nas"
            elif interactive:
                because = conflict_why(game, settings, platform, device_name, details)          # 15.9.1
                less = shrunk(device_name, name)            # 16.0
                changed = (f"The save on this device {holds_less(less)}." if less else
                           f"The save on this device is newer, but it was {details['further']}." if details.get("further") else      # 15.9.1
                           "The save on this device is older than the NAS save." if details.get("behind") else "Both devices changed this save.")
                short = compare_short(game, details["local_files"], details["remote_files"], ("this device", str(details["device"])), 10, was_read) if was_read or not said else ""      # 16.0
                message = (f"{name}\n\n{changed}{said}\n\n{short}"
                           f"This device ({device_name}):\n  newest file {format_time(details['local_newest'])}, "
                           f"{len(details['local_files'])} file(s)\n\n"
                           f"{details['device']} (on the NAS):\n  newest file {format_time(details['remote_newest'])}, "
                           f"{len(details['remote_files'])} file(s)\n\n{because}{chr(10) * 2 if because else ''}"
                           f"The one you do not pick is kept in Versions.")
                choice = prompt_choice(f"Save conflict - {name}", message,
                                       [f"Use the NAS save ({details['device']})", "Keep this device's save", "Skip for now"])

                if choice == 0:
                    solving = own_part("solving")

                    with solving.replacing(sys.modules[__name__], config, platform, game, solving.typed(sys.modules[__name__])) as why:      # 16.0: not while the game is open
                        ok = not why and take_theirs(game, details)

                    if not ok:
                        log.warning("[%d/%d] %s: %s", number, len(games), called(name), why or "could not fetch")
                        (conflicts if why else failed).append(name)

                    continue
                elif choice == 1:
                    keep_and_send(game, details)
                    continue
                else:
                    conflicts.append(name)
                    continue
            else:
                conflicts.append(name)
                continue

            if use_remote:
                if not take_theirs(game, details):
                    log.info("[%d/%d] %s: could not fetch", number, len(games), name)
                    failed.append(name)
            else:
                keep_and_send(game, details)

    linked = [name for name in finish_linked(config, platform) if name not in uploaded]      # 16.0: the other entries of what was fetched, also one that was passed already
    known = read_state(device_name)
    linked = [name for name in linked if fallback and known.get(name) == read_meta(game_dir(fallback, name)).get("digest")]
    uploaded += linked
    pulled = [name for name in pulled if name not in linked]
    log.info("")
    log.info("=" * 45)
    log.info("Sync all finished")
    uploaded = [name for name in first_step if name not in uploaded and name not in sent] + uploaded      # 16.1
    LAST_SYNC["short"] = syncall_in_short(uploaded + sorted(sent), pulled, later + [n for n in kept if n not in sent], conflicts, failed)
    LAST_SYNC["held"] = len(held)
    log.info("  %s", LAST_SYNC["short"])                    # 15.7.0
    log.info("  Already up to date : %d", results["uptodate"])
    log.info("  Uploaded (newer here / not on the NAS yet): %d", len(uploaded))

    for name in uploaded[:12]:
        log.info("      ^ %s", called(name))

    if REFRESHED:                                           # 16.1
        log.info("  Second backup on this device brought up to date (the NAS had these saves already): %d (%s)", len(REFRESHED), some(REFRESHED[:5]))

    if busy:
        log.warning("  Not looked at, an upload is still marked as running on the NAS (run Sync all again in a while): %d (%s)", len(busy), some(busy[:5]))

    if later:
        log.warning("  Saved here, uploaded later: %d (%s)", len(later), some(later[:5]))

    log.info("  Fetched newer saves: %d", len(pulled))

    for name in pulled:
        log.info("      + %s", called(name))

    newer_here = [name for name in pulled if name in NEWER_THAN_FETCHED]

    if newer_here:                                          # 15.9.33 (TODO 347): Sync all said "fetched", and the other device did not get this one
        log.warning("  A linked program here had newer work than the save that was fetched: %s. It goes up at the next Sync all.", ", ".join(newer_here))

    if kept:
        log.info("  Kept this device's save in a conflict: %d (%s)", len(kept), some(kept[:5]))

        if len(sent) < len(kept):
            log.warning("  Of these still to be sent: %s", some([n for n in kept if n not in sent][:5]))

    if held:                                                # 16.0
        log.warning("  Not sent and not fetched, the same game waits for a choice first (NEEDS YOU): %s", some(held))

    if conflicts:
        log.warning("  NEEDS YOUR DECISION (two different saves): %s", "; ".join(map(called, conflicts)))
        log.warning("  Run  syncall  without --yes, or use Restore (menu E) for each.")

    if failed:
        log.warning("  Problems: %s", some(failed))

    backup_settings_to_nas(settings, platform)

    try:
        write_rules_to_nas(config, platform)
        differ = rules_differences(config, platform)

        if differ:
            log.warning("  These games use DIFFERENT Include/Exclude rules on another device, so their saves can never")
            log.warning("  match (endless conflicts). Make the rules the same in both Games.json files:")

            for device, name in differ[:20]:
                log.warning("      %s  (on %s)", name, device)
    except Exception as error:
        log.warning("Could not compare the file rules with the other device (%s).", error)

    remembered = waiting_conflicts(device_name)

    for name in conflicts:                                  # 14.8.12: shown at the top of the menus until settled
        if name not in remembered:                          # 14.8.20: a backup may have noted the exact reason already
            note_conflict(device_name, name, OLDER_THAN_SHARED if name in behind else further.get(name) or "changed on both devices")

    for name in uploaded + pulled:
        note_conflict(device_name, name, None)

    LAST_SYNC["conflicts"] = list(conflicts)
    tell_work("Settings and RomM", 88)                      # 16.2
    romm_auto_sync(settings, platform, config.get("Games", []), "after Sync all")      # 14.8.6: off unless RommAutoSync is on
    return 1 if failed else 0


def cmd_launchoption(args, config, platform):
    """Prints what to put into Steam for a game."""
    game = choose_game(config["Games"], args.game)

    if game is None:
        return 1

    script = Path(__file__).resolve()
    print()
    shared = step_switch_game(config.get("Settings", {}), platform, game, config["Games"])

    if shared:                                              # 15.1.0
        print(f"TIP: for this game choose  {shared['Name']}  instead: that entry is shared with your other device and checks its save too.")
        print()

    if platform == "Windows":
        print("On Windows Steam often does NOT expand %command% for non-Steam shortcuts,")
        print("so make Steam start Python and hand it the game's real .exe instead:")
        print()
        print("  Target:          " + f'"{sys.executable}"')
        print("  Launch Options:  " + f'"{script}" launch "{game["Name"]}" -- "FULL PATH TO THE GAME .EXE"')
        print()
        print("Use the shortcut's OLD Target as the .exe path. Check Logs\\launch-calls.log afterwards.")
    else:
        print("Paste this into the game's Steam Launch Options:")
        print()
        print(f'"{sys.executable}" "{script}" launch "{game["Name"]}" -- %command%')
        print()
        print("To make this game always wait for the NAS (slow or not), use  launch --force-nas  instead,")
        print("or add  \"ForceNAS\": true  to the game in Games.json.")
        print()
        if game.get("Virtual"):
            print("One launcher for ALL Switch games (for a generic emulator shortcut):")
            print(f'  "{sys.executable}" "{script}" launchgroup Switch -- %command%')
            print()

        print("If the shortcut ALREADY has launch options (EmuDeck ones, for example), put the")
        print("line above at the very START and keep the old options AFTER %command%, like:")
        print(f'  "{sys.executable}" "{script}" launch "{game["Name"]}" -- %command% <old options here>')

    return 0


# ----------------------------------------------------------------------
# Menu (what you get when you double-click / run with no arguments)
# ----------------------------------------------------------------------
LOW_SPACE_BYTES = 2 * 1024 ** 3            # Status warns when a backup folder has less free space than this


KNOWN_GAME_KEYS = [
    "Name", "Source", "Process", "Platform", "Category", "Catagory", "Include", "Exclude", "Locations", "Hidden",
    "Favourite", "Pinned", "LastBackup", "BackupCount", "PlayCount", "Launcher", "SteamAppID", "SteamSetup", "SkipOn",
    "ConflictPolicy", "VersionCount", "BackupIntervalMinutes", "ForceNAS", "PlayingWarning", "SkipLaunchChecks",
    "PerFileSource", "PerFileGlob", "PerFileLabel", "PerGameSource", "PerGameFilter", "PerGameFolder", "PerGameLabel",
    "PerGameInner", "PerGameGroup", "PerFileDeep", "InsteadOf", "SwitchSource", "SwitchRyujinxSource", "SwitchEmulator", "SwitchEmulators", "SwitchNameSuffix", "SwitchOtherSaves",
    "SwitchTitleID", "HoldSmallerSave"]
KNOWN_SETTING_KEYS = [
    "BackupRoot", "BackupTimeoutSeconds", "GlobalExclude", "GroupCheckSeconds", "NasVersionSeconds", "PreLaunchMaxSeconds",
    "SkipLaunchChecks", "SteamSetupDefaults", "SteamSetupRenameDiscs", "SteamSetupSkip", "SwitchRyujinxAutoLink",
    "SwitchRyujinxOtherSaves", "SwitchUnify", "SwitchUnifyHold", "KeepInStep", "StepGroups", "PutAway", "NoProgram", "PcWatch", "PcWatchTray", "DeckWatchFetch", "HoldSmallerSave", "ProveRestores", "DeckSelfUpdate", "DeckSelfUpdateAfter", "QuiverFolder", "Variables", "DeviceName", "NasReachableSeconds", "CheckThreads",
    "FindNewGames", "NewGamesSteamCloud", "NotProposed", "DeckNotices"]
KEY_SUFFIXES = ("SteamDeck", "Linux", "Windows")


def config_typos(data):
    """
    14.7.1: keys in Games.json that look like a slip of a key the program reads ("Catagory" is accepted already;
    "SourceSteamdeck", "Proccess", "VersionCont" are not and would be ignored silently). Only near misses are
    listed - your own extra keys (notes, alternative paths) are left alone. Returns text lines; reads only.
    """
    import difflib

    def near(key, known):
        if key in known:
            return None

        lower = {name.lower(): name for name in known}

        if key.lower() in lower:
            return lower[key.lower()]                      # only the letter case differs

        if len(key) < 6:
            return None

        close = difflib.get_close_matches(key, known, n=1, cutoff=0.9)
        return close[0] if close else None

    game_keys = set(KNOWN_GAME_KEYS)
    game_keys.update(name + suffix for name in KNOWN_GAME_KEYS for suffix in KEY_SUFFIXES
                     if name.endswith("Source") or name == "Process")
    setting_keys = set(KNOWN_SETTING_KEYS) | {item[2] or item[1] for item in SETTING_ITEMS}
    found = []

    try:
        for key in data.get("Settings", {}):
            match = near(key, setting_keys)

            if match:
                found.append(f'Settings: "{key}" - did you mean "{match}"?')

        for game in data.get("Games", []):
            if not isinstance(game, dict):
                continue

            for key in game:
                match = near(key, game_keys)

                if match:
                    found.append(f'{game.get("Name", "(no name)")}: "{key}" - did you mean "{match}"?')
    except (AttributeError, TypeError):
        pass

    return found


def config_notes(data):
    """
    14.7.2: other things in Games.json worth a look (read only): two games with one name, a path that still holds
    a YOUR_ placeholder or a tab / line break (a pasted path), a path that is not text, and old keys left beside
    the ones that replaced them (they are not used any more). Returns text lines.
    """
    found = []

    try:
        games = [game for game in data.get("Games", []) if isinstance(game, dict)]
        seen = {}

        for game in games:
            name = str(game.get("Name", ""))
            seen.setdefault(name.lower(), []).append(name)

        for names in seen.values():
            if len(names) > 1:
                found.append(f'"{names[0]}" is in the list {len(names)} times (only one can be used)')

        for game in games:
            name = game.get("Name", "(no name)")

            for key, value in game.items():
                if not (key.endswith("Source") or "Source" in key and key.endswith(KEY_SUFFIXES)):
                    continue

                if not isinstance(value, str):
                    found.append(f'{name}: "{key}" is not text')
                elif "YOUR_" in value:
                    found.append(f'{name}: "{key}" still holds a YOUR_ placeholder')
                elif any(ord(char) < 32 for char in value):
                    found.append(f'{name}: "{key}" holds a tab or line break (a pasted path? use \\\\ or /)')

            new_keys = [key for key in game if key.startswith(("SwitchSource", "SwitchRyujinxSource", "PerFileSource",
                                                               "PerGameSource"))]
            old_keys = [key for key in game if key == "Source" or key in ("Source" + suffix for suffix in KEY_SUFFIXES)]

            if new_keys and old_keys:
                found.append(f'{name}: {", ".join(old_keys)} left beside {new_keys[0]} (not used any more)')

            if "Catagory" in game and "Category" in game:
                found.append(f'{name}: has both "Category" and the old spelling "Catagory"')
    except (AttributeError, TypeError):
        pass

    return found


def _path_key(path):
    """14.8.7: a path in one spelling for comparing (case and slashes as this system sees them, no trailing slash)."""
    return os.path.normcase(os.path.abspath(str(path))).rstrip("\\/")


def overlapping_saves(games, settings, platform):
    """
    14.8.7: pairs of games whose save locations on this device are the same, or one inside the other (each would back
    up the other's files). Games that pick their files with Include / Exclude, single-file saves, per-card / per-title
    games and whole-emulator copies (zEmu_) are left out: sharing a folder is how those are meant to work. Read only.
    """
    paths = []

    for game in games:
        if not isinstance(game, dict) or game.get("Include") or game.get("Exclude") or game.get("Virtual"):
            continue                                        # per-card / per-title games sit inside their emulator's folder

        if str(game.get("Name", "")).startswith("zEmu_"):  # whole-emulator copies overlap on purpose
            continue

        try:
            for _, path in save_locations(game, settings, platform):
                if path and not Path(path).is_file():
                    paths.append((_path_key(path), str(path), game.get("Name", "?")))
        except Exception:
            passed_over("the save places of a game could not be read")
            continue

    found, seen = [], set()
    paths.sort()

    for i, (key_a, shown_a, name_a) in enumerate(paths):
        for key_b, shown_b, name_b in paths[i + 1:]:
            if not (key_b == key_a or key_b.startswith(key_a + os.sep)):
                if not key_b.startswith(key_a):
                    break                                   # sorted: nothing later can be inside key_a
                continue

            if name_a == name_b or (name_a, name_b) in seen:
                continue

            seen.add((name_a, name_b))
            found.append(f'"{name_a}" and "{name_b}" use the same folder ({shown_a})' if key_a == key_b else
                         f'"{name_b}" is inside the save folder of "{name_a}" ({shown_a})')

    return found


def has_any_file(path):
    """14.8.7: True when the path is a file, or a folder with at least one file somewhere inside."""
    try:
        path = Path(path)

        if path.is_file():
            return True

        for _, _, files in os.walk(path):
            if files:
                return True
    except (OSError, ValueError):
        pass

    return False


def never_backed_up(games, settings, platform, backed_up_names, roots):
    """
    14.8.7: games with save files on this device but no backup in any of `roots` (folder names in `backed_up_names`
    are the ones with a backup record). Read only. Returns game names.
    """
    found = []

    for game in games:
        if not isinstance(game, dict) or not game.get("Name"):
            continue

        try:
            if any(game_dir(Path(root), game["Name"]).name in backed_up_names for root in roots):
                continue

            locations = save_locations(game, settings, platform)

            if not any(has_any_file(path) for _, path in locations):
                continue

            include = game.get("Include", [])                # the files a backup would really take
            exclude = list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))

            if SaveSet(locations).files(include, exclude):
                found.append(game["Name"])
        except Exception:
            passed_over("the save of a game could not be looked at")
            continue

    return found


SLOW_NAS_MS = 500


def nas_writable(primary):
    """14.8.8: True when a small test file can be written to the NAS folder and removed again (False: read-only / full)."""
    test = Path(primary) / f".gsm-write-test-{os.getpid()}"

    try:
        with open(test, "wb") as f:
            f.write(b"ok")
        test.unlink()
        return True
    except OSError:
        try:
            test.unlink()
        except OSError:
            pass
        return False


LOG_PUSH_DAYS = 31


def push_logs(settings, platform, config=None):
    """
    14.8.9: copies this device's logs of the last month to <NAS>/_GameSaveManager/logs/<device>/ so they can be read
    from another device (only when the NAS has the _GameSaveManager folder; never in Holiday mode). Only files that
    changed since the last copy are sent. Never stops anything. Returns the number of files copied.
    15.9.9: this runs at the end of every command, also of "launch". It asked the NAS twice about each of 200 files (20 seconds on the user's
    PC); now one listing, and State/<device>-logs-sent.json knows which of them are there as they are here.
    config (15.9.33): this device's list of open problems goes along (otherdevices.py).
    """
    try:
        if config:
            note_linked_facts(config, platform)             # 16.0: also without the NAS

        if holiday_mode(settings, platform):
            return 0

        primary, _ = get_roots(settings, platform)

        if not primary or not reachable(primary) or not (Path(primary) / NAS_PROGRAM_DIR).is_dir():
            return 0

        if config:
            try:
                sys.path.insert(0, str(SCRIPT_DIR))
                import otherdevices
                otherdevices.send_list(sys.modules[__name__], config, platform, primary)
            except Exception:
                plog.debug("the problems of this device were not sent", exc_info=True)

            try:
                play_time().send(sys.modules[__name__], config, platform, primary)      # 16.0
            except Exception:
                plog.debug("the play time of this device was not sent", exc_info=True)

        device = safe_name(get_device_name(settings, platform))
        source = SCRIPT_DIR / "Logs" / device
        target = Path(primary) / NAS_PROGRAM_DIR / "logs" / device
        cutoff = time.time() - LOG_PUSH_DAYS * 86400
        files = [f for f in source.glob("*") if f.is_file()] if source.is_dir() else []
        files += [f for f in (SCRIPT_DIR / "Logs" / "crash.log", SCRIPT_DIR / "Logs" / "launch-calls.log") if f.is_file()]
        copied, note, now = 0, state_path("logs-sent.json", device), {}

        try:
            sent = json.loads(note.read_text(encoding="utf-8"))
            sent = sent if isinstance(sent, dict) else {}
        except (OSError, ValueError):
            sent = {}

        try:
            with os.scandir(target) as listing:             # no note yet: the dates there decide once, as before (Windows gives them with the names)
                there = {entry.name: 0 if sent else entry.stat().st_mtime for entry in listing}
        except FileNotFoundError:
            target.mkdir(parents=True, exist_ok=True)
            there = {}

        first = not sent

        for path in files:
            try:
                stat = path.stat()
                state = f"{stat.st_mtime_ns} {stat.st_size}"

                if first and there.get(path.name, 0) >= stat.st_mtime:
                    sent[path.name] = state

                if stat.st_mtime < cutoff:
                    continue

                if path.name not in there or sent.get(path.name) != state:
                    shutil.copy2(path, target / path.name)
                    copied += 1

                now[path.name] = state
            except OSError:
                continue

        if now != sent:
            write_json_atomic(note, now, ensure_ascii=False)

        return copied
    except Exception:
        return 0


def crash_hint():
    """14.8.8: once after a crash, at the next start of the menu: where the details are and how to send them."""
    try:
        crash = SCRIPT_DIR / "Logs" / "crash.log"
        seen = state_path("crash-seen.txt")

        if not crash.is_file():
            return False

        when = crash.stat().st_mtime
        before = float(seen.read_text(encoding="utf-8").strip() or 0) if seen.is_file() else 0.0

        if when <= before:
            return False

        print("The program stopped with an error last time (details in Logs/crash.log).")
        print("To send it to Claude: Tools > Support bundle, or  python savemanager.py bundle")
        seen.parent.mkdir(parents=True, exist_ok=True)
        seen.write_text(str(when), encoding="utf-8")
        return True
    except (OSError, ValueError):
        return False


def nas_answer_ms(primary):
    """14.8.7: milliseconds to list the NAS folder and read one small record (None if it cannot be read)."""
    try:
        start = time.monotonic()
        names = os.listdir(primary)

        for name in names[:1]:
            os.stat(os.path.join(primary, name))

        return int((time.monotonic() - start) * 1000)
    except (OSError, ValueError, TypeError):
        return None


def romm_auto_file():
    """14.8.7: where the last automatic RomM sync is recorded (this device only)."""
    return state_path("romm-auto.json")


def warn_low_space(settings, platform, check_reachable=True):
    """14.7.2: before Backup all / Sync all, says so when a backup folder has under 2 GB free. Never stops anything."""
    try:
        for label, root in zip(("NAS folder", "Local backup folder"), get_roots(settings, platform)):
            if not root or (check_reachable and not reachable(root)):
                continue

            free = shutil.disk_usage(root).free

            if free < LOW_SPACE_BYTES:
                print(f"WARNING: only {human_size(free)} free on the {label} ({root}). Backups may fail.")
    except (OSError, ValueError):
        pass


def collect_versions(game, settings, platform):
    """
    14.7.3: [(name, row)] newest first; row = where (NAS / local), size, files, pin, path (NAS copy first).
    16.0: one listing of the versions and one of each, several at a time; also newest (the date of its newest file: when it was played), found (its files) and near: the copy to read
    and to put back, the one on this device when it is there. Two that have the same name and are not the same save (made in the same second) are two rows.
    """
    rows = {}

    def look(version):
        try:
            return look_at_files(version)
        except OSError:
            return {}, 0, 0, None, False

    for label, root in zip(("NAS", "local"), get_roots(settings, platform)):
        if not root or not reachable(root):
            continue

        try:
            with os.scandir(game_dir(Path(root), game["Name"]) / "Versions") as listing:
                folders = [Path(entry.path) for entry in listing if entry.is_dir() and not entry.name.endswith((".partial", ".part", ".tmp"))]
        except OSError:
            continue

        for version, (files, size, count, newest, pin) in zip(folders, at_once(look, folders, settings)):
            name, row = version.name, rows.get(version.name)
            other = row and None not in (row["newest"], newest) and ((row["size"], row["files"]) != (size, count) or abs(row["newest"] - newest) > TIME_TOLERANCE_SECONDS)

            if row is None or other:
                rows[f"{name} ({label})" if other else name] = {"where": [label], "size": size, "files": count, "pin": pin, "path": version, "near": version, "newest": newest, "found": files}
                continue

            row["where"].append(label)
            row["pin"] = row["pin"] or pin

            if newest is not None:                          # the one here; the one on the NAS may not be readable now
                row.update(near=version, found=files, size=size, files=count, newest=newest)

    def when(name):                                         # 14.7.4: old day-month-year names sort by their real date
        try:
            return version_time(rows[name]["path"])
        except OSError:
            return 0

    return [(name, rows[name]) for name in sorted(rows, key=lambda name: (when(name), name), reverse=True)]


def _pick_version(versions, text):
    """A version by its number in the list (1 = newest) or by its folder name."""
    text = str(text).strip()

    if text.isdigit() and 1 <= int(text) <= len(versions):
        return versions[int(text) - 1]

    return next(((n, r) for n, r in versions if n == text), None)


CHANGES_SECONDS = 6                                         # the list of versions waits no longer than this for what changed in them


def what_changed(game, old, new):
    """
    15.9.31 (TODO 87): what is new in a version against the one before it, in one text: slots where the save can be read, and files. Size and date first (a
    copy keeps both), so hardly anything is read. Reads only.
    """
    names = lambda files: files[:3] + [f"{len(files) - 3} more"] if len(files) > 4 else files
    brief = lambda files: [f if len(f) <= 30 else "..." + f[-27:] for f in files]
    old, new = ({k: v for k, v in files.items() if k != PIN_FILE} for files in (old, new))
    changed = [k for k in sorted(set(old) & set(new)) if not quick_same(old[k], new[k]) and not same_copy(old[k], new[k])]
    added, gone = sorted(set(new) - set(old)), sorted(set(old) - set(new))

    if not (changed or added or gone):
        return "the same files as the one before"

    try:
        sys.path.insert(0, str(SCRIPT_DIR))
        import saveread
        slots = saveread.slots_changed(sys.modules[__name__], game, old, new)
    except Exception:                                       # it only helps you to find a version
        slots = []

    parts = [", ".join(names(slots))] if slots else []
    parts += [f"{word} {', '.join(names(brief(files)))}" for word, files in (("changed", changed), ("new", added), ("gone", gone)) if files]
    return "; ".join(parts)


def version_changes(game, versions, settings, seconds=None):
    """15.9.31: {folder name: what_changed against the next older one} for a list of collect_versions. What is not known in time is not in it."""
    from concurrent.futures import ThreadPoolExecutor, wait
    pairs = [(name, row["found"], older["found"]) for (name, row), (_, older) in zip(versions, versions[1:])]
    pool, asked = ThreadPoolExecutor(max_workers=max(1, min(16, int(settings.get("CheckThreads", 6) or 1)))), {}
    look = lambda new, old: what_changed(game, old, new)      # 16.0: listed already (collect_versions)

    try:
        asked = {pool.submit(look, new, old): name for name, new, old in pairs}
        return {asked[answer]: answer.result() for answer in wait(asked, timeout=CHANGES_SECONDS if seconds is None else seconds).done if not answer.exception()}
    finally:
        for answer in asked:
            answer.cancel()

        pool.shutdown(wait=False)


# ---- 16.0: one list of all versions of a game, with how far each one is
def load_parts():
    """
    16.3: every part of this program, now. The watcher and a launch live as long as a game; when a new version is installed meanwhile, a part that they load only later would be
    the new one's, and does not fit to this one.
    """
    for name in PROGRAM_FILES:
        if name.endswith(".py") and name not in ("savemanager.py", "artwork.py"):
            try:
                own_part(name[:-3])
            except Exception:
                plog.debug("%s could not be loaded ahead", name, exc_info=True)


def own_part(name):
    """A program file of ours beside this one, wherever Python was started."""
    import importlib
    sys.path.insert(0, str(SCRIPT_DIR)) if str(SCRIPT_DIR) not in sys.path else None
    return importlib.import_module(name)


def progress_file(device_name):
    """What was read of old versions. Only kept to be quick (.cache: not in the copy of the settings on the NAS); without it they are read again."""
    return state_path("progress.cache", device_name)


def progress_kept(device_name):
    try:
        saveread = own_part("saveread")
        data = json.loads(progress_file(device_name).read_text(encoding="utf-8"))
        return data["games"] if data["format"] == saveread.PROGRESS_FORMAT and isinstance(data["games"], dict) else {}
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def progress_of(game, rows, settings, device_name, seconds=None):
    """
    {number of the row: what saveread.to_keep read of it, None = it cannot be read}. A row that was not read in time is not in it: it is there the next time. A version never changes,
    so it is read once: it counts while its files (size, number, newest date) and the game's Include / Exclude are the same. What is no version (Current, the save here) is read each time.
    rows: dicts with near, found, size, files, newest (collect_versions, collect_restore_points).
    """
    from concurrent.futures import ThreadPoolExecutor, wait
    saveread = own_part("saveread")
    sm, name = sys.modules[__name__], game["Name"]
    include, exclude = game.get("Include", []), list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))
    rules, known, answers, asked = [include, exclude], progress_kept(device_name).get(name) or {}, {}, {}
    kept = known.get("kept", {}) if known.get("rules") == rules else {}
    mark = lambda row: [row["size"], row["files"], row["newest"]]
    is_same = lambda one, two: one[:2] == two[:2] and abs((one[2] or 0) - (two[2] or 0)) <= TIME_TOLERANCE_SECONDS
    key = lambda row: Path(row["near"]).name if row.get("near") and Path(row["near"]).parent.name == "Versions" else None

    def read(row):
        files = in_its_places(game, {k: v for k, v in row["found"].items() if is_wanted(k, include, exclude)})      # what a restore would put back
        found = saveread.to_keep(sm, game, files)

        for path in list(files.values())[:20]:              # a reader calls a NAS that went away "cannot be read" as well: that is never remembered
            with open(path, "rb") as f:
                f.read(1)

        return found

    pool = ThreadPoolExecutor(max_workers=max(1, min(16, int(settings.get("CheckThreads", 6) or 1))))

    try:
        for number, row in enumerate(rows):
            entry = kept.get(key(row))

            if entry and is_same(entry["mark"], mark(row)):
                answers[number] = entry["read"]
            elif row["found"]:
                asked[pool.submit(read, row)] = number

        new = {asked[one]: one.result() for one in wait(asked, timeout=CHANGES_SECONDS if seconds is None else seconds).done if not one.exception()}
    finally:
        for one in asked:
            one.cancel()

        pool.shutdown(wait=False)

    answers.update(new)
    fresh = {key(rows[number]): {"mark": mark(rows[number]), "read": found} for number, found in new.items() if key(rows[number])}

    if fresh:
        try:
            games, there = progress_kept(device_name), {key(row) for row in rows}      # read again: another window may have written it by now
            before = (games.get(name) or {}).get("kept", {}) if (games.get(name) or {}).get("rules") == rules else {}
            both = dict(before, **fresh)

            if len(both) > 2 * len(rows) + 20:              # versions that were cleared away
                both = {one: entry for one, entry in both.items() if one in there}

            games[name] = {"rules": rules, "kept": both}
            write_text_atomic(progress_file(device_name), json.dumps({"format": saveread.PROGRESS_FORMAT, "games": games}, ensure_ascii=False))
        except (OSError, TypeError, ValueError):
            plog.debug("%s: what was read of its versions is not remembered", name, exc_info=True)

    return answers


VERSION_WHY = {"PreRestore": "safety copy", "ConflictCopy": "kept: two saves", HALF_VERSION: "NOT WHOLE", "": "a newer save came"}


def version_why(name):
    """Why this version was made, in words, from the fourth part of its folder name."""
    parts = name.split(" (")[0].split("__")
    last = parts[3] if len(parts) > 3 else ""
    return "emulators in step" if last.startswith("Unify-") else VERSION_WHY.get(last, last)


def all_entries(game, config, platform):
    """[(entry of Games.json, "" or the name of its program)]: this game, and for a linked one (emulator and recomp) its other entries: each has backups of its own."""
    settings = config.get("Settings", {})
    others = {one["Name"] for one in linked_entries(game, settings, platform)} - {game["Name"]}

    if not others:
        return [(game, "")]

    def program(entry):
        instep = own_part("instep")
        groups = instep.with_entries(sys.modules[__name__], step_groups_of(settings, platform, entry), settings, platform)
        return "/".join(dict.fromkeys(copy for group in groups for copy in instep.entry_copies(sys.modules[__name__], group, entry["Name"]))) or entry["Name"]

    return [(entry, program(entry)) for entry in [game] + [one for one in config.get("Games", []) if one["Name"] in others]]


def saves_now(game, program, config, platform, known):
    """The rows of timeline that are no versions: the save here, the one on the NAS, the last backup here. One that holds the same save as a row before it (known, by fingerprint) is put into that row."""
    settings, found = config.get("Settings", {}), []
    device_name, exclude = get_device_name(settings, platform), list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))

    for kind, where, reason, root in zip(("nas", "local"), ("NAS", "local"), ("on the NAS now", "last backup here"), get_roots(settings, platform)):
        try:
            if not root or not reachable(root):
                continue

            folder = game_dir(Path(root), game["Name"])
            there = set(os.listdir(folder))

            if "Current" not in there:
                continue

            files, size, count, newest, _ = look_at_files(folder / "Current")
            digest, about = read_meta(folder).get("digest"), about_shared(folder)
        except OSError:
            continue

        if count:
            found.append((digest, dict(kind=kind, where=[where], saved=about["saved"] or newest, device=about["device"] or "?", reason=reason, size=size, files=count, newest=newest,
                                       path=folder / "Current", near=folder / "Current", found=files, whole=PUSH_MARKER not in there)))

    save_set = get_save_set(newest_switch_copy(game, platform), settings, platform)
    files = save_set.files(game.get("Include", []), exclude) if save_set else {}

    if files:
        stats = [path.stat() for path in files.values()]
        size, newest = sum(stat.st_size for stat in stats), max(stat.st_mtime for stat in stats)
        others = [row for _, row in found] + list(known.values())      # a save of gigabytes is only read when it can be the same as one of them
        digest = folder_digest(files) if any((row["size"], row["files"]) == (size, len(files)) for row in others) else None
        found.insert(0, (digest, dict(kind="now", where=["here"], saved=newest, device=device_name, reason="your save now", size=size, files=len(files), newest=newest,
                                      path=None, near=None, found=files, whole=True)))

    rows = []

    for digest, row in found:
        row = dict(row, id=row["kind"], ids=[(game["Name"], row["kind"])], game=game, program=program, replaced=None, pin=False)

        if digest and digest in known:
            known[digest]["ids"] += row["ids"]
            known[digest]["where"] += row["where"]
            continue

        rows.append(row)

        if digest:
            known[digest] = row

    return rows


def version_row(name, row, program=""):
    """A row of collect_versions (with its game) as a row of timeline."""
    try:
        replaced = version_time(row["path"])
    except OSError:
        replaced = None

    return dict(row, id=name, ids=[(row["game"]["Name"], name)], kind="version", program=program, saved=row["newest"], replaced=replaced, device=version_device(row["path"].name) or "?",
                reason=version_why(name), whole=not is_not_whole(row["path"]))


def timeline(game, config, platform, seconds=6, far=True, linked=True):
    """
    16.0: one list of every save there is of a game: the one here, the one on the NAS and every version of every device, also of the other entry of a linked game. The newest first, by when
    it was PLAYED (the name of a version says when it was replaced); the save here is on top. Only reads. far=False: without how far they are; linked=False: only this entry.
    [{"id": 'now' | 'nas' | 'local' | the folder's name, "ids", "kind": now | nas | local | version, "game", "program", "saved", "replaced", "device", "reason", "where", "size", "files",
      "pin", "whole", "path", "near", "far": what the save says, "" = cannot be read, None = not read in time, "furthest": "" | yes | probably}]
    """
    settings, rows, known = config.get("Settings", {}), [], {}

    for entry, program in all_entries(game, config, platform) if linked else [(game, "")]:
        rows += saves_now(entry, program, config, platform, known)
        rows += [version_row(name, dict(row, game=entry), program) for name, row in collect_versions(entry, settings, platform)]

    rows.sort(key=lambda row: (row["kind"] == "now", row["saved"] or 0, row["replaced"] or 0), reverse=True)

    for row in rows:
        row.update(far=None, furthest="")

    if far:
        add_progress(rows, settings, get_device_name(settings, platform), seconds)

    return rows


def add_progress(rows, settings, device_name, seconds):
    """Fills in "far" and "furthest" of the rows of timeline. A save that is not whole is never called the furthest, and nobody is while one was not read yet."""
    try:
        saveread = own_part("saveread")
        sm, read, until = sys.modules[__name__], {}, time.monotonic() + seconds

        for name in dict.fromkeys(row["game"]["Name"] for row in rows):
            mine = [n for n, row in enumerate(rows) if row["game"]["Name"] == name]
            found = progress_of(rows[mine[0]]["game"], [rows[n] for n in mine], settings, device_name, max(0.5, until - time.monotonic()))
            read.update({mine[n]: kept for n, kept in found.items()})

        for n, kept in read.items():
            rows[n]["far"] = saveread.far_text(sm, kept)

        whole = [n for n, row in enumerate(rows) if row["whole"] and row["found"]]

        if all(n in read for n in whole):
            best, guess = saveread.furthest_of(sm, [{"files": rows[n]["found"], "kept": read[n], "same": (rows[n]["size"], rows[n]["files"], int(rows[n]["newest"]))} for n in whole])

            for n in best:
                rows[whole[n]]["furthest"] = "probably" if guess else "yes"
    except Exception as error:                              # it only helps you to choose
        plog.info("COMPARE  progress of the versions not read (%s: %s)", error.__class__.__name__, error)


def version_line(row, room=78):
    """A row of timeline as one line for gaming mode: when it was played, device, how far, why it was made. The middle is cut, never the marks behind it."""
    device = big_cut(row["device"], 10) + (f" {big_cut(row['program'], 8)}" if row["program"] else "")
    marks = [{"yes": "FURTHEST", "probably": "FURTHEST?"}.get(row["furthest"], ""), "" if row["reason"] == VERSION_WHY[""] else row["reason"], "PINNED" if row["pin"] else ""]
    start, end = f"{format_time(row['saved'])}  {device}  ", "".join(f"  {mark}" for mark in marks if mark)
    far = "not read yet" if row["far"] is None else row["far"] or f"{human_size(row['size'])}, {row['files']} file(s)"
    return big_cut(start + big_cut(far, max(8, room - len(start) - len(end))) + end, room)


def outcome(ok, result, text):
    """The RESULT of 16.0 that a button gets, also in the Deck's quick menu."""
    return {"ok": ok, "result": result, "sent": False, "text": " ".join(str(text).split())}


def restore_one(row, config, platform, sure=None, others=None):
    """put_row_back; when you sit there (others None), something unknown that is open on the PC is asked about instead of refused (solving.really_closed)."""
    solving = own_part("solving")

    with solving.really_closed(sys.modules[__name__], config, platform, row["game"], solving.typed(sys.modules[__name__])) if others is None else contextlib.nullcontext():
        return put_row_back(row, config, platform, sure, others)


def put_row_back(row, config, platform, sure=None, others=None):
    """
    16.0: puts one row of timeline in the place of the save here, by the one way there is (restore_version): the save that is here goes into Versions first, and Undo brings it back.
    Not while the game is open: looked at before, and again right before the files are replaced. sure(lines of the comparison) asks for the yes, None = you said it already.
    others: is it for the other devices too? None = ask, as after every restore; False = it stays here and waits in NEEDS YOU. Returns the RESULT.
    """
    solving = own_part("solving")
    game, settings = row["game"], config.get("Settings", {})
    device_name, name = get_device_name(settings, platform), game["Name"]
    runs = lambda: solving.something_runs(sys.modules[__name__], config, platform, game)
    save_set = get_save_set(game, settings, platform)

    if not save_set:
        return outcome(False, "failed", "This game has no save path on this device.")

    exclude = list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))
    mine = save_set.files(game.get("Include", []), exclude)
    kept = in_its_places(game, {k: v for k, v in row["found"].items() if is_wanted(k, game.get("Include", []), exclude)})

    try:
        same = row["kind"] == "now" or kept and not describe_restore(kept, mine)
    except OSError as error:
        return outcome(False, "failed", f"That version cannot be read now ({error}). Nothing was changed.")

    if same:
        return outcome(True, "done", "That version is the same as your save now. Nothing was changed.")

    is_open = runs()

    if is_open:
        return outcome(False, "open", f"{is_open} is open. Close it first, then try again. Nothing was changed.")

    if sure and not sure(compare_lines(game, kept, mine, (f"{row['device']}, {format_time(row['saved'])}", "Your save now"))):
        return outcome(False, "failed", "Nothing was changed.")

    said, seen = [], ()
    listener = logging.Handler(logging.WARNING)
    listener.emit = lambda record: said.append(record.getMessage())
    log.addHandler(listener)

    try:
        with solving.watch_games(sys.modules[__name__], config, platform, ask=runs) as seen:
            text = restore_version(game, row["near"], config, platform)
    except OSError as error:                                # the NAS or a drive went away; what was begun is put back by apply_restore
        text = f"It could not be read or written ({error})."
    finally:
        log.removeHandler(listener)

    if did_what(text) != "restored":
        return outcome(False, "open" if seen and seen[-1] else "failed", " ".join([text] + said))

    plog.info("RESTORE  %s: %s put back", name, row["id"])

    if others is None:
        print(f"\n{text}")
        choose_after_restore(game, settings, platform, device_name)
        return outcome(True, "done", "")                    # all of it was said already

    import contextlib
    import io

    with contextlib.redirect_stdout(io.StringIO()) as answer:
        choose_after_restore(game, settings, platform, device_name, answer=others)

    return outcome(True, "done", f"{text} {answer.getvalue()}")


def ask_restore(lines):
    print("\n" + "\n".join(lines))
    return ask("\nPut this one back? Your save now is kept first. [y/N]: ").strip().lower() == "y"


def restore_named(args, config, platform):
    """
    16.0: restore "<game>" --version <name of a version | nas> [--yes] [--also-others] [--json]: one version without the typed questions, for a button. The exact name of the game only.
    --json: the last line is the RESULT as one line of JSON.
    """
    def end(result):
        print(json.dumps(result) if getattr(args, "json", False) else f"\n{result['text']}".rstrip())
        return 0 if result["ok"] else 1

    game, yes = next((one for one in config["Games"] if one["Name"] == args.game), None), getattr(args, "yes", False)

    if not getattr(args, "version", None):
        return end(outcome(False, "failed", "--yes, --also-others and --json need --version (versions \"<game>\" shows the names)."))

    if game is None:
        return end(outcome(False, "failed", f"There is no game with exactly the name '{args.game or ''}'."))

    row = next((one for one in timeline(game, config, platform, far=False, linked=False) if (game["Name"], args.version) in one["ids"]), None)

    if row is None:
        primary, _ = get_roots(config.get("Settings", {}), platform)
        away = primary and not reachable(primary)
        return end(outcome(False, "offline" if away else "failed", f"No version '{args.version}' of this game was found" + (": the NAS cannot be reached." if away else ".") + " Nothing was changed."))

    if yes and not row["whole"]:
        return end(outcome(False, "failed", "That copy is not whole: files of two moments. Nothing was changed."))

    if not yes and getattr(args, "json", False):
        return end(outcome(False, "asks", "Without --yes this is asked first."))

    return end(restore_one(row, config, platform, None if yes else ask_restore, (True if getattr(args, "also_others", False) else False) if yes else None))


def versions_json(args, config, platform):
    """versions "<game>" --json: timeline as one line of JSON, without folders. The exact name of the game only."""
    game = next((one for one in config["Games"] if one["Name"] == args.game), None)

    if game is None:
        print(json.dumps({"error": f"There is no game with exactly the name '{args.game}'."}))
        return 1

    keep = ("id", "kind", "program", "saved", "replaced", "device", "reason", "where", "size", "files", "pin", "whole", "far", "furthest")
    rows = [dict({key: row[key] for key in keep}, game=row["game"]["Name"]) for row in timeline(game, config, platform)]
    print(json.dumps({"version": __version__, "device": get_device_name(config.get("Settings", {}), platform), "game": game["Name"], "versions": rows}))
    return 0


def cmd_versions(args, config, platform):
    """
    14.7.2  'versions <game>': every kept version of one game from the NAS and the local folder in one list,
    newest first, with device, reason, size and pin. Read only.
    """
    if getattr(args, "json", False):                        # 16.0
        return versions_json(args, config, platform)

    settings = config.get("Settings", {})
    selected = find_games(config["Games"], args.game)

    if not selected:
        print(f"No game matched: {args.game}")
        return 1

    if len(selected) > 1:
        print(f"'{args.game}' matches several games, be more specific:")

        for game in selected[:30]:
            print(f"  - {game['Name']}")

        return 1

    game, versions = selected[0], []

    if not getattr(args, "compare", None) and not getattr(args, "extract", None):
        print(f"\n  {READING}", flush=True)

    entries = all_entries(game, config, platform)           # 16.0: a linked game has versions under both of its names

    for entry, _ in entries:
        versions += [(name, dict(row, game=entry)) for name, row in collect_versions(entry, settings, platform)]

    menu = getattr(args, "versions", None) is not None      # 16.0: a menu asks right after the list; the words of the command were only a line that was cut off there
    args.versions = versions                                # the numbers of this list, for the question of game menu 11
    compare_pair = getattr(args, "compare", None)
    extract = getattr(args, "extract", None)

    if compare_pair:                                        # 14.7.3: what changed between two versions
        a, b = (_pick_version(versions, x) for x in compare_pair)

        if not a or not b:
            print("Pick two versions by their number in the list (1 = newest) or their folder name.")
            return 1

        files_a = {k: v for k, v in list_files(a[1]["path"], [], []).items() if k != "PINNED.txt"}
        files_b = {k: v for k, v in list_files(b[1]["path"], [], []).items() if k != "PINNED.txt"}
        added = sorted(set(files_b) - set(files_a))
        removed = sorted(set(files_a) - set(files_b))
        changed = sorted(k for k in set(files_a) & set(files_b)
                         if files_a[k].stat().st_size != files_b[k].stat().st_size or file_hash(files_a[k]) != file_hash(files_b[k]))
        same = len(set(files_a) & set(files_b)) - len(changed)
        print(f"\n  {game['Name']}:  {a[0]}  ->  {b[0]}")

        for title, items in (("Added", added), ("Removed", removed), ("Changed", changed)):
            print(f"  {title} ({len(items)}):" + ("" if items else " -"))

            for item in items[:40]:
                print(f"     {item}")

            if len(items) > 40:
                print(f"     ... and {len(items) - 40} more")

        print(f"  The same: {same} file(s)")
        return 0

    if extract:                                             # 14.7.3: look inside an old save without touching yours
        version, target = _pick_version(versions, extract[0]), Path(extract[1]).expanduser()

        if not version:
            print("Pick the version by its number in the list (1 = newest) or its folder name.")
            return 1

        if target.exists() and any(target.iterdir()):
            print(f"{target} is not empty - pick a new or empty folder (nothing was copied).")
            return 1

        count = 0

        for relative, path in list_files(version[1]["path"], [], []).items():
            if relative == "PINNED.txt":
                continue

            (target / relative).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target / relative)
            count += 1

        print(f"Copied {count} file(s) of {version[0]} to {target}. Your save and the backups were not touched.")
        return 0

    news, far = read_versions(entries, versions, settings, get_device_name(settings, platform))
    readable = any(far.values())

    for entry, program in entries:
        mine = [(number, name, row) for number, (name, row) in enumerate(versions, start=1) if row["game"] is entry]
        print(f"\n  {entry['Name']}: {len(mine)} version(s)" + (f"   ({program}; the same game)" if entry is not game else ""))

        for number, name, row in mine:
            parts = name.split("__")

            try:
                when = datetime.fromtimestamp(version_time(row["path"])).strftime("%Y-%m-%d %H:%M:%S")
            except (OSError, ValueError, OverflowError):
                when = name[:20]

            device = parts[2] if len(parts) > 2 else "?"
            reason = parts[3] if len(parts) > 3 else ""
            print(f"  {number:>3}  {when}  {device:<8} {human_size(row['size']):>10}  {row['files']:>4} file(s)  "
                  f"{'+'.join(row['where']):<9} {'PINNED ' if row['pin'] else ''}{reason}")

            if readable and far.get(number) != "":          # 16.0: what the save itself says; the date above is when it was replaced
                print(f"       how far: {far.get(number) or 'not read in time, it is there the next time'}  (played {format_time(row['newest'])})")

            text = news.get(number) or ("the oldest one kept" if number == mine[-1][0] else "what is new in it could not be read in time")
            print("\n".join(textwrap.wrap(text, 80, initial_indent="       ", subsequent_indent="         ")[:3]))

    if versions and not menu:
        print("  Compare two:  versions \"<game>\" --compare 2 1     Copy one out:  versions \"<game>\" --extract 3 <empty folder>")

    return 0


def read_versions(entries, versions, settings, device_name):
    """16.0: ({number in the list: what is new in it}, {number: how far it is, "" = cannot be read}) for cmd_versions, both within CHANGES_SECONDS. What is not known in time is not in it."""
    from concurrent.futures import ThreadPoolExecutor
    news, far, until = {}, {}, time.monotonic() + CHANGES_SECONDS
    left = lambda: max(0.1, until - time.monotonic())
    places = [(entry, [n for n, (_, row) in enumerate(versions) if row["game"] is entry]) for entry, _ in entries]

    def progress():
        saveread = own_part("saveread")

        for entry, mine in places:
            found = progress_of(entry, [versions[n][1] for n in mine], settings, device_name, left())
            far.update({mine[n] + 1: saveread.far_text(sys.modules[__name__], kept, 50) for n, kept in found.items()})

    with Progress("Reading the versions"), ThreadPoolExecutor(1) as pool:
        reading = pool.submit(progress)

        for entry, mine in places:
            found = version_changes(entry, [versions[n] for n in mine], settings, left())
            news.update({n + 1: found[versions[n][0]] for n in mine if versions[n][0] in found})

        if reading.exception():                             # it only helps you to find a version
            plog.info("COMPARE  progress of the versions not read (%s)", reading.exception())

    return news, far


def _one_game(config, query):
    """The one game a name points at, or None after saying why."""
    selected = find_games(config["Games"], query or "")

    if len(selected) == 1:
        return selected[0]

    if not selected:
        print(f"No game matched: {query}")
    else:
        print(f"'{query}' matches several games, be more specific:")

        for game in selected[:30]:
            print(f"  - {game['Name']}")

    return None


def cmd_export(args, config, platform):
    """
    14.7.3  'export <game>': the game's save files on THIS device in one zip (Backups/Exports), to keep or move.
    Uses the game's Include / Exclude rules like a backup. Reads only.
    """
    import zipfile

    settings = config.get("Settings", {})
    game = _one_game(config, args.game)

    if game is None:
        return 1

    save_set = get_save_set(game, settings, platform)

    if not save_set or not save_set.exists():
        print(f"{game['Name']} has no save folder on this device.")
        return 1

    exclude = list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))
    files = save_set.files(game.get("Include", []), exclude)

    if not files:
        print(f"No save files of {game['Name']} found (check Include / Exclude).")
        return 1

    target = Path(args.to) if getattr(args, "to", None) else (
        BACKUP_DIR / "Exports" / f"{safe_name(game['Name'])}-{datetime.now():%Y%m%d-%H%M%S}.zip")
    target.parent.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for relative, path in sorted(files.items()):
            archive.write(path, relative)

    print(f"Exported {len(files)} file(s) of {game['Name']} to {target}")
    return 0


SUSPECT_PATTERNS = ("*.log", "*.tmp", "*.dmp", "*.mdmp", "*crash*", "*shadercache*", "*shader_cache*", "*cache*",
                    "*screenshot*", "*.png", "*.jpg", "*.bmp")


def exclude_suggestions(files):
    """14.8.8: (paths, patterns, total size) of counted files that look like logs / caches / screenshots, or None."""
    hits, patterns, size = [], [], 0

    for relative, path in files.items():
        lower = relative.lower().replace("\\", "/")
        pattern = next((pat for pat in SUSPECT_PATTERNS if fnmatch.fnmatch(lower, pat)
                        or fnmatch.fnmatch(lower.rsplit("/", 1)[-1], pat)), None)

        if pattern:
            hits.append(relative)
            patterns.append(pattern) if pattern not in patterns else None

            try:
                size += path.stat().st_size
            except OSError:
                pass

    return (sorted(hits), patterns, size) if hits else None


def cmd_testrules(args, config, platform):
    """
    14.7.3  'testrules <game> [--include P ...] [--exclude P ...]': which files of the game count now, and which
    would with the patterns you are thinking of. Changes nothing - copy the patterns into Games.json yourself.
    """
    settings = config.get("Settings", {})
    game = _one_game(config, args.game)

    if game is None:
        return 1

    save_set = get_save_set(game, settings, platform)

    if not save_set or not save_set.exists():
        print(f"{game['Name']} has no save folder on this device.")
        return 1

    include = game.get("Include", [])
    exclude = list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))
    every = save_set.files([], [])
    now = save_set.files(include, exclude)
    print(f"\n  {game['Name']}: {len(every)} file(s) in {save_set.describe()}")
    print(f"  Counted now: {len(now)}   Left out now: {len(every) - len(now)}   "
          f"(Include {include or 'everything'}, Exclude {exclude or 'nothing'})")

    if args.include is None and args.exclude is None:
        for relative in sorted(set(every) - set(now))[:40]:
            print(f"     left out: {relative}")

        suspects = exclude_suggestions(now)                 # 14.8.8

        if suspects:
            print(f"  These look like logs, caches, screenshots or crash dumps ({len(suspects[0])} file(s), "
                  f"{human_size(suspects[2])}):")

            for relative in suspects[0][:15]:
                print(f"     {relative}")

            print(f'  If the game does not need them, add to its Exclude: {json.dumps(suspects[1])}'
                  f'  (try first: testrules "{game["Name"]}" --exclude {" ".join(suspects[1])})')

        return 0

    trial_include = include if args.include is None else args.include
    trial_exclude = exclude if args.exclude is None else list(settings.get("GlobalExclude", [])) + args.exclude
    trial = save_set.files(trial_include, trial_exclude)
    gained, lost = sorted(set(trial) - set(now)), sorted(set(now) - set(trial))
    print(f"  With Include {trial_include or 'everything'} and Exclude {trial_exclude or 'nothing'}: {len(trial)} counted")

    for title, items in (("would be added", gained), ("would be left out", lost)):
        print(f"  {title} ({len(items)}):" + ("" if items else " -"))

        for item in items[:40]:
            print(f"     {item}")

    print("  Nothing was changed. Copy the patterns into the game's Include / Exclude in Games.json if they are right.")
    return 0


def cmd_space(args, config, platform):
    """
    14.7.3  'space [--local] [--top N]': which games take the most room in the backups (Current + Versions),
    and the free space left. Reads only; walking a large NAS can take a while.
    """
    settings = config.get("Settings", {})
    primary, fallback = get_roots(settings, platform)
    root = fallback if getattr(args, "local", False) else primary

    if not root or not reachable(root):
        print("That backup folder is not reachable.")
        return 1

    folders = [f for f in game_folders(root) if f.is_dir() and not f.name.startswith(("_", "."))]
    sizes = []
    version_sizes = {}

    with Progress("Measuring backups", total=len(folders)) as bar:
        for folder in folders:
            bar.step(folder.name)
            current = versions = 0

            for path in folder.rglob("*"):
                try:
                    if path.is_file():
                        size = path.stat().st_size
                        rel = path.relative_to(folder).parts

                        if rel[0] == "Versions":
                            versions += size

                            if len(rel) > 2:                # 14.8.8: per version, for --versions
                                version_sizes[(folder.name, rel[1])] = version_sizes.get((folder.name, rel[1]), 0) + size
                        else:
                            current += size
                except OSError:
                    continue

            kept = len([v for v in (folder / "Versions").iterdir() if v.is_dir()]) if (folder / "Versions").is_dir() else 0
            sizes.append((current + versions, current, versions, kept, folder.name))

    sizes.sort(reverse=True)
    total = sum(s[0] for s in sizes)
    top = getattr(args, "top", None) or 15
    print(f"\n  {root}: {len(sizes)} game folder(s), {human_size(total)} in all, "
          f"{human_size(shutil.disk_usage(root).free)} free")
    print(f"  {'total':>10} {'current':>10} {'versions':>10}  kept  game")

    for all_size, current, versions, kept, name in sizes[:top]:
        print(f"  {human_size(all_size):>10} {human_size(current):>10} {human_size(versions):>10}  {kept:>4}  {name}")

    if getattr(args, "versions", False):                    # 14.8.8: the biggest single versions
        print(f"\n  The {top} biggest versions:")

        for (game, version), size in sorted(version_sizes.items(), key=lambda item: item[1], reverse=True)[:top]:
            print(f"  {human_size(size):>10}  {game}  /  {version}")

    print("  Fewer versions: VersionCount / VersionThinAfterDays (per game or in Settings).")
    return 0


def cmd_schema(args, config, platform):
    """
    14.7.3  'schema': writes Games.schema.json next to the program. Add  "$schema": "./Games.schema.json",  as the
    first line inside Games.json and VS Code / Visual Studio suggest the key names as you type. Your own extra keys
    stay allowed.
    """
    path_keys = sorted(KNOWN_GAME_KEYS + [k + s for k in KNOWN_GAME_KEYS for s in KEY_SUFFIXES
                                          if k.endswith("Source") or k == "Process"])
    text_keys = {k: {"type": "string"} for k in path_keys if "Source" in k}
    game_props = {k: text_keys.get(k, {}) for k in path_keys}
    game_props["Name"] = {"type": "string", "description": "Shown in the menu; the backup folder is named after it"}
    game_props["Include"] = game_props["Exclude"] = {"type": "array", "items": {"type": "string"}}
    setting_keys = sorted(set(KNOWN_SETTING_KEYS) | {item[2] or item[1] for item in SETTING_ITEMS})
    schema = {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "title": f"Game Save Manager {__version__} Games.json",
        "type": "object",
        "properties": {
            "$schema": {"type": "string"},
            "Settings": {"type": "object", "properties": {k: {} for k in setting_keys}},
            "Games": {"type": "array", "items": {"type": "object", "required": ["Name"], "properties": game_props}},
        },
    }
    target = SCRIPT_DIR / "Games.schema.json"
    write_json_atomic(target, schema, ensure_ascii=False)
    print(f"Written: {target}")
    print('Add  "$schema": "./Games.schema.json",  as the first line inside Games.json for key suggestions in your editor.')
    return 0


def cmd_bundle(args, config, platform):
    """
    14.7.2  'bundle': one zip for asking for help - version, this month's program log, the end of crash.log and
    Games.json with your user name and network addresses blanked. Written to Backups/Support; nothing is sent.
    """
    import zipfile

    settings = config.get("Settings", {})
    device_name = get_device_name(settings, platform)
    user = Path.home().name

    def clean(text):
        if user and len(user) > 2:
            text = re.sub(re.escape(user), "<user>", text, flags=re.IGNORECASE)

        text = re.sub(r"(?i)(https?://)[^/\s\"']+", r"\1<server>", text)                   # 15.5.0: host names (RomM) and Steam ids too
        text = re.sub(r"\b7656119\d{10}\b|(?<=userdata/)\d{4,12}|(?<=userdata\\)\d{4,12}", "<steam id>", text)
        text = re.sub(r"(?<=userdata\\\\)\d{4,12}", "<steam id>", text)
        text = re.sub(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", "<ip>", text)
        return re.sub(r"(\\\\\\\\|//)[A-Za-z0-9_.-]+(?=[\\\\/])", r"\1<server>", text)

    def tail(path, lines):
        try:
            return "\n".join(Path(path).read_text(encoding="utf-8", errors="replace").splitlines()[-lines:])
        except OSError:
            return ""

    folder = BACKUP_DIR / "Support"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"GameSaveManager-support-{datetime.now():%Y%m%d-%H%M%S}.zip"
    logs = SCRIPT_DIR / "Logs"

    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("version.txt", f"Game Save Manager {__version__}\nPlatform: {platform}\nPython: {sys.version}\n")
        archive.writestr("Program-log.txt", clean(tail(logs / safe_name(device_name) / f"Program-{datetime.now():%Y-%m}.log", 3000)))
        archive.writestr("crash-log.txt", clean(tail(logs / "crash.log", 300)))
        archive.writestr("Games.json.txt", clean(tail(CONFIG_PATH, 100000)))

    print(f"Support bundle written: {target}")
    print("Your user name and network addresses are blanked, MyIDs.json is not included. Look through it before you send it.")
    return 0


def cmd_status(args, config, platform):
    """15.2.0 (TODO 168): 'status --json' prints the same facts as one JSON object (for scripts), and nothing else."""
    if not getattr(args, "json", False):
        facts = {}
        code = status_screen(args, config, platform, facts)

        if getattr(args, "fix", False):                     # 15.2.0 (TODO 206): the menu offers to fix what it can
            offer_fixes(facts, config, platform)

        return code

    import contextlib, io
    facts = {}

    with contextlib.redirect_stdout(io.StringIO()):
        code = status_screen(argparse.Namespace(**dict(vars(args), problems=True)), config, platform, facts)

    print(json.dumps(facts, indent=2, ensure_ascii=False))
    return code if getattr(args, "problems", False) else 0


def offer_fixes(facts, config, platform):
    """15.2.0: after Status (More tools), one question per problem this program can fix itself. Enter = no."""
    settings = config.get("Settings", {})

    send = set(facts.get("waiting_uploads") or ()) - set(facts.get("waiting_for_choice") or ())      # 16.0

    if send and facts.get("nas", {}).get("reachable") and not holiday_mode(settings, platform):
        if ask(f"\n  Send the {len(send)} waiting backup(s) to the NAS now? [y/N]: ").strip().lower() == "y":
            cmd_sync(argparse.Namespace(), config, platform)

    if facts.get("needs_you"):
        if ask(f"\n  {len(facts['needs_you'])} save(s) changed in two places. Choose now? [y/N]: ").strip().lower() == "y":
            device_name = get_device_name(settings, platform)

            if waiting_conflicts(device_name):
                choose_conflicts(config, platform)

            if step_waiting(device_name):
                run_module("instep", config, platform, argparse.Namespace(preview=False, yes=False))


def in_colour(text, level):
    """15.9.20 (TODO 294): the text in the colour of the health check ("ok", "warn", "fail") on a real screen; plain in a file, a pipe and gaming mode."""
    try:
        sys.path.insert(0, str(SCRIPT_DIR))
        import healthcheck
        return f"\033[{healthcheck.COLOURS[level]}m{text}\033[0m" if healthcheck.colour_on() else text
    except Exception:
        return text


def status_screen(args, config, platform, facts):
    """
    One screen that answers "is everything OK?": version, device, Holiday mode, NAS reachable, clock,
    backups waiting to upload, games being played on the other device, unfinished uploads, newer program on the NAS.
    Read only: it changes nothing.
    """
    settings = config.get("Settings", {})
    device_name = get_device_name(settings, platform)
    primary, fallback = get_roots(settings, platform)
    facts.update(version=__version__, device=device_name, platform=platform, holiday=holiday_mode(settings, platform))

    print()
    print(f"  Game Save Manager {__version__} on {device_name} ({platform})")

    if holiday_mode(settings, platform):
        print(in_colour("  HOLIDAY MODE is on: backups stay local; the NAS is not used.", "warn"))

        try:                                                # 14.7.2: home again?
            raw_root = settings.get("BackupRoots", {}).get(platform)

            if raw_root and reachable(Path(expand_path(raw_root, settings, platform))):
                print("  The NAS answers: if you are home, switch Holiday mode off (Settings) and run Sync all.")
        except Exception:
            passed_over("the NAS was not asked for Holiday mode")

    try:                                                    # 15.1.0; the Deck: only when it is set up there
        sys.path.insert(0, str(SCRIPT_DIR))
        import pcwatch

        if platform == "Windows" or pcwatch.service_on():
            running, text = pcwatch.status(sys.modules[__name__], device_name)
            troubles = [t["text"] for t in pcwatch.problems(sys.modules[__name__], device_name).values()]
            facts["pc_watcher" if platform == "Windows" else "deck_watcher"] = {"running": running, "text": text, "problems": troubles}
            print(f"  {'PC' if platform == 'Windows' else 'Deck'} watcher: {text}" + "".join(in_colour(f"\n    not solved yet: {t}", "warn") for t in troubles))
    except Exception:
        passed_over("the watcher could not be asked")

    nas_ok = bool(primary) and reachable(primary)
    facts.update(nas={"folder": str(primary) if primary else None, "reachable": nas_ok}, local={"folder": str(fallback) if fallback else None})
    low_space = []

    def free_space(folder):
        """14.7.1: ', 123.4 GB free' (with a warning under 2 GB), or '' when it cannot be read."""
        try:
            free = shutil.disk_usage(folder).free
        except (OSError, ValueError):
            return ""

        if free < LOW_SPACE_BYTES:
            low_space.append(str(folder))

        return f", {human_size(free)} free" + (in_colour("  ** LOW: backups may fail **", "fail") if free < LOW_SPACE_BYTES else "")

    if primary:
        print(f"  NAS folder: {primary}  ->  {'reachable' + free_space(primary) if nas_ok else in_colour('NOT reachable', 'fail')}")

    if nas_ok:                                              # 14.8.7: explains slow syncs (Deck Wi-Fi)
        speed = nas_answer_ms(primary)

        facts["nas"]["answer_ms"] = speed

        if speed is not None:
            print(f"  NAS answer time: {speed} ms" + (in_colour("  (slow: syncs will take longer)", "warn") if speed > SLOW_NAS_MS else ""))

    nas_readonly = False      # 14.8.10: the write test took ~3 s on the NAS; Sync all still makes it before syncing

    if fallback:
        fallback_ok = reachable(fallback)
        facts["local"]["reachable"] = fallback_ok
        print(f"  Local fallback: {fallback}  ->  {'reachable' + free_space(fallback) if fallback_ok else in_colour('NOT reachable', 'fail')}")

    if nas_ok:
        skew = clock_skew(primary)
        facts["clock_ahead_of_nas_seconds"] = None if skew is None else round(skew)

        if skew is not None and abs(skew) > 120:
            print(in_colour(f"  Clock: this device is {abs(int(skew))} s {'ahead of' if skew > 0 else 'behind'} the NAS.", "warn"))

    if not shared_enabled(settings, platform):
        print("  Shared settings: off on this device (SharedConfig).")
    elif nas_ok:
        try:
            with open(nas_dir(primary, SHARED_FOLDER) / "last-change.json", "r", encoding="utf-8") as f:
                last = json.load(f)
            print(f"  Shared settings: on. Last change: {last.get('file')} by {last.get('device')} at {last.get('when')}.")
        except (OSError, ValueError):
            print("  Shared settings: on (nothing shared yet).")

    if nas_ok:                                              # 14.7.3: which version the other devices run
        for other, version, when in other_device_versions(settings, platform, primary):
            facts.setdefault("other_devices", []).append({"device": other, "version": version, "seen": when})
            if version_key(version) < version_key(__version__):
                print(f"  {other} runs {version} (seen {when[:16].replace('T', ' ')}): older - install the newer one there with U.")
            elif version_key(version) > version_key(__version__):
                print(f"  {other} runs {version}: newer than this device - press U here.")
            else:
                print(f"  {other} runs the same version ({version}).")

        try:                                                # 15.9.33: what the other devices could not do
            sys.path.insert(0, str(SCRIPT_DIR))
            import otherdevices
            lists = otherdevices.read_others(sys.modules[__name__], settings, platform, primary)
            facts["other_problems"] = [{"device": other, **{k: data.get(k) for k in ("when", "last_sync", "problems")}} for other, data in lists]

            for other, data in lists:
                if data.get("last_sync"):
                    print(f"  {other}: last Sync without a problem {str(data['last_sync'])[:16].replace('T', ' ')}.")

            for line in otherdevices.lines(lists, most=20):
                print(in_colour(f"  {line}", "warn"))
        except Exception:
            plog.debug("status: the other devices' problems are not known", exc_info=True)

    waiting, playing, unfinished, looked = [], [], [], []
    backed_up = set()                                       # 14.8.7: folder names with a backup record
    there = {}                                              # 16.0: {folder on the NAS: (its record, played elsewhere, an upload marker)}, read once

    if nas_ok:
        from concurrent.futures import ThreadPoolExecutor

        def look(game_folder):                              # 14.8.10: 8 at a time (each NAS read waits on the network)
            if game_folder.name.startswith(("_", ".")):
                return None

            try:                                            # 16.0: one listing says which of the three files there are
                with os.scandir(game_folder) as listing:
                    names = {entry.name for entry in listing}
            except OSError:
                if not game_folder.is_dir():
                    return None

                names = {"meta.json", PLAYING_MARKER, PUSH_MARKER}      # it cannot be listed: ask for each, never "nothing there"

            return (read_meta(game_folder) if "meta.json" in names else {},
                    playing_elsewhere(game_folder, device_name) if PLAYING_MARKER in names else None,
                    PUSH_MARKER in names and (game_folder / PUSH_MARKER).exists())

        with ThreadPoolExecutor(max_workers=8) as pool:
            folders = list(game_folders(primary))
            there = {folder: found for folder, found in zip(folders, pool.map(look, folders)) if found}

    if fallback and reachable(fallback):
        for game_folder in game_folders(fallback):
            if not game_folder.is_dir():
                continue

            if not read_meta(game_folder).get("last_backup"):
                continue

            backed_up.add(game_folder.name)
            looked.append(game_folder)

        def waits_here(folder):
            shared = game_dir(primary, folder.name)
            return local_backup_waiting(folder, shared, there[shared][0] if shared in there else None)

        waits_ = at_once(waits_here, looked, settings) if nas_ok else [True] * len(looked)      # 15.9.8
        waiting += [f.name for f, waits in zip(looked, waits_) if waits]                    # 14.7.7

    for folder, (record, other, busy) in there.items():
        if other:
            playing.append(f"{folder.name} (on {other[0]} since {other[1]})")

        if busy:
            unfinished.append(folder.name)

        if record.get("last_backup") or record.get("digest"):      # records from v12 have only a digest
            backed_up.add(folder.name)

    def show(title, items, empty, level="warn"):
        if not items:
            print(f"  {empty}")
            return

        print(in_colour(f"  {title} ({len(items)}):", level) if level else f"  {title} ({len(items)}):")

        for item in items[:20]:
            print(f"     - {item}")

        if len(items) > 20:
            print(f"     ... and {len(items) - 20} more")

    # 16.0: Sync does not send these before the choice
    held = {safe_name(game["Name"]) for game in config.get("Games", []) if linked_hold(device_name, game["Name"])} | {safe_name(name) for name in waiting_conflicts(device_name)} if waiting else set()
    show("Local backups waiting to upload", [f"{name}  (waits for your choice: NEEDS YOU)" if name in held else name for name in waiting],
         "No local backups waiting to upload.")

    if nas_ok:
        show("Being played on another device now", playing, "No game is being played on another device.", None)
        show("Unfinished uploads (an upload stopped part way)", unfinished, "No unfinished uploads.")

        try:
            newer = newer_on_nas(config, platform)
        except Exception:
            newer = None

        facts["newer_program_on_nas"] = newer[0] if newer else None

        if newer:
            print(f"  A newer program ({newer[0]}) is on the NAS: use Upgrade to install it.")

    if set(waiting) - held and nas_ok and not holiday_mode(settings, platform):
        print("  Tip: run 'sync' (or Sync all) to upload the waiting backups now.")

    try:                                                    # 14.7.1: likely typing mistakes in Games.json
        typos = config_typos(read_games_json()[0])
    except Exception:
        typos = []

    if typos:
        show("Games.json: keys that look mistyped (the program ignores them)", typos, "")

    try:                                                    # 14.7.2
        notes = config_notes(read_games_json()[0])
    except Exception:
        notes = []

    if notes:
        show("Games.json: worth a look", notes, "")

    games = config.get("Games", [])
    shared = overlapping_saves(games, settings, platform)   # 14.8.7

    if shared:
        show("Games that share a save folder on this device (each backs up the other's files)", shared, "")

    unsaved = []

    if nas_ok:                                              # 14.8.7: only when the NAS can be checked (local backups count too)
        unsaved = never_backed_up(games, settings, platform, backed_up, [primary])

        if unsaved:
            show("Saves on this device that were never backed up (Backup all, or back up the game)", unsaved, "", "fail")

    try:                                                    # 14.8.7: the last automatic RomM sync
        with open(romm_auto_file(), "r", encoding="utf-8") as f:
            last_auto = json.load(f)
        stamp = datetime.fromisoformat(last_auto["when"]).strftime("%d/%m/%y %H:%M")
        state = "on" if settings.get("RommAutoSync", False) else "off now"
        print(f"  RomM automatic sync ({state}): last ran {stamp}"
              f"{' (' + last_auto['at'] + ')' if last_auto.get('at') else ''}: {last_auto.get('result')}.")
    except (OSError, ValueError, KeyError, TypeError):
        if settings.get("RommAutoSync", False):
            print("  RomM automatic sync: on, has not run yet.")

    try:                                                    # 16.0
        sys.path.insert(0, str(SCRIPT_DIR))
        import healthcheck
        tried = healthcheck.proof_line(sys.modules[__name__], device_name, settings)
        print(in_colour(f"  {tried}", "warn" if "NOT right" in tried else "ok")) if tried else None
    except Exception:
        passed_over("the last proof of the backups could not be read")

    facts.update(waiting_uploads=waiting, waiting_for_choice=sorted(set(waiting) & held), played_elsewhere=playing, unfinished_uploads=unfinished, games_json_typos=typos,
                 games_json_notes=notes, low_space=low_space, shared_save_folders=shared, never_backed_up=unsaved)

    try:
        facts["needs_you"] = sorted(set(waiting_conflicts(device_name)) | set(step_waiting(device_name)))
    except Exception:
        facts["needs_you"] = []

    if getattr(args, "problems", False):                    # 14.7.2: for scripts - exit code 1 when something needs you
        nas_down = bool(primary) and not nas_ok
        count = len(waiting) + len(unfinished) + len(typos) + len(notes) + len(low_space) + int(nas_down) + len(shared) + len(unsaved) + int(nas_readonly)
        facts["problems"] = count
        print(in_colour(f"  Problems: {count}", "warn" if count else "ok"))
        return 1 if count else 0

    return 0


def cmd_folders(args, config, platform):
    """
    14.8.7: read-only report of backup folders that no game in Games.json uses, and of games whose Current folder is
    empty, on the NAS and in the local backup folder. Nothing is deleted: tidy by hand (TESTING 3b).
    """
    settings = config.get("Settings", {})
    primary, fallback = get_roots(settings, platform)
    names = {}

    for game in config.get("Games", []):
        if isinstance(game, dict) and game.get("Name"):
            names[safe_name(game["Name"]).lower()] = game["Name"]

    print()
    found_any = False

    for label, root in (("NAS", primary), ("Local", fallback)):
        if not root:
            continue

        if not reachable(root):
            print(f"  {label} folder {root}: not reachable, skipped.")
            continue

        unused, empty = [], []

        for game_folder in game_folders(root):
            if not game_folder.is_dir() or game_folder.name.startswith(("_", ".", "!")):     # "!" = your own folders
                continue

            try:
                shown = str(game_folder.relative_to(root))
            except ValueError:
                shown = game_folder.name

            if game_folder.name.lower() not in names:
                unused.append(shown)
            elif not has_any_file(game_folder / "Current"):
                versions = game_folder / "Versions"
                kept = sum(1 for v in versions.iterdir() if v.is_dir()) if versions.is_dir() else 0
                empty.append(f"{shown}  (empty Current, {kept} version(s) kept)")

        print(f"  {label} folder {root}:")

        for title, items in (("Folders no game uses (left from a removed or renamed game?)", unused),
                             ("Games with an empty Current folder (the program makes these again)", empty)):
            print(f"    {title}: {len(items) or 'none'}")

            for item in sorted(items, key=str.lower):
                print(f"       - {item}")

            found_any = found_any or bool(items)

    if found_any:
        print("\n  Nothing was changed or deleted. Check a folder before deleting it by hand.")

    return 0


def _walk_text(value, path=""):
    """14.8.8: (where, text) for every text and key inside a JSON value."""
    if isinstance(value, dict):
        for key, item in value.items():
            yield (f"{path}.{key}" if path else str(key)), str(key)
            yield from _walk_text(item, f"{path}.{key}" if path else str(key))
    elif isinstance(value, list):
        for number, item in enumerate(value):
            yield from _walk_text(item, f"{path}[{number}]")
    elif value is not None:
        yield path, str(value)


def cmd_search(args, config, platform):
    """
    14.8.8  'search <text>': finds a game by part of its name, a title ID or game code in its paths, in the title
    lists, RomM links (never the token) and the backup folders. Reads only.
    """
    settings = config.get("Settings", {})
    text = args.text.lower()
    hits = []

    for game in config.get("Games", []):
        if not isinstance(game, dict):
            continue

        name = str(game.get("Name", ""))

        if text in name.lower():
            hits.append(f"Game: {name}")
            continue

        keys = [key for key, value in game.items() if isinstance(value, str) and text in value.lower() and key != "Name"]

        if keys:
            hits.append(f"Game: {name}   (in {', '.join(keys[:3])})")

    for file_name in ("SwitchTitles.json", "EmulatorTitles.json", "Categories.json"):
        try:
            with open(SCRIPT_DIR / file_name, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            continue

        found = {where.split(".")[0].split("[")[0] for where, value in _walk_text(data) if text in value.lower()}

        for where in sorted(found)[:15]:
            entry = data.get(where) if isinstance(data, dict) else None
            hits.append(f"{file_name}: {where}" + (f" = {entry}" if isinstance(entry, str) else ""))

    try:
        with open(SCRIPT_DIR / "RomM.json", "r", encoding="utf-8") as f:
            links = json.load(f).get("links", {})

        for name, link in links.items():
            if text in name.lower() or text in str(link.get("rom_name", "")).lower():
                hits.append(f"RomM link: {name}  ->  {link.get('rom_name')}")
    except (OSError, ValueError, AttributeError):
        pass

    for label, root in zip(("NAS", "Local"), get_roots(settings, platform)):
        if root and reachable(root):
            for folder in game_folders(root):
                if text in folder.name.lower():
                    hits.append(f"{label} backup folder: {folder.relative_to(root)}")

    print()

    for hit in hits:
        print("  " + hit)

    print(f"\n  {len(hits)} found for '{args.text}'." if hits else f"  Nothing found for '{args.text}'.")
    return 0


def cmd_devices(args, config, platform):
    """14.8.8  'devices': every device, the version it runs and when it last backed up a game (from the NAS). Reads only."""
    settings = config.get("Settings", {})
    device_name = get_device_name(settings, platform)
    primary, _ = get_roots(settings, platform)
    print(f"\n  {device_name} (this device): {__version__}, {platform}")

    if not primary or not reachable(primary):
        print("  The NAS is not reachable: the other devices cannot be seen.")
        return 1

    for other, version, when in other_device_versions(settings, platform, primary):
        note = " (older: install the newer one there with U)" if version_key(version) < version_key(__version__) else ""
        print(f"  {other}: {version}, last start seen {when[:16].replace('T', ' ')}{note}")

    last = {}

    for folder in game_folders(primary):
        meta = read_meta(folder) if folder.is_dir() else {}
        who, when = meta.get("last_device"), meta.get("last_backup")

        if who and when and (who not in last or when > last[who][0]):
            last[who] = (when, meta.get("game") or folder.name)

    print("\n  Last backup on the NAS by each device:")

    for who, (when, game) in sorted(last.items()):
        print(f"  {who}: {when[:16].replace('T', ' ')}  ({game})")

    if not last:
        print("  none recorded yet")

    return 0


def cmd_pinned(args, config, platform):
    """14.8.8  'pinned': every pinned version of every game, NAS and local, with its label. Reads only."""
    settings = config.get("Settings", {})
    count = 0
    print()

    for label, root in zip(("NAS", "Local"), get_roots(settings, platform)):
        if not root or not reachable(root):
            continue

        for folder in game_folders(root):
            versions = folder / "Versions"

            if not versions.is_dir():
                continue

            for version in sorted(versions.iterdir()):
                if version.is_dir() and is_pinned(version):
                    try:
                        note = (version / PIN_FILE).read_text(encoding="utf-8").strip()
                    except OSError:
                        note = ""

                    print(f"  {label:<5} {folder.name}  /  {version.name}" + (f"   [{note}]" if note else ""))
                    count += 1

    print(f"\n  {count} pinned version(s). Pin or unpin one: game menu, Versions." if count else
          "  No pinned versions. Pin one from the game menu (Versions) to keep it for good.")
    return 0


def cmd_idle(args, config, platform):
    """
    14.8.8  'idle [--days N]': games whose newest backup on the NAS is older than N days (default 365): candidates to
    archive or to keep fewer versions of. Reads only.
    """
    settings = config.get("Settings", {})
    primary, _ = get_roots(settings, platform)

    if not primary or not reachable(primary):
        print("The NAS is not reachable.")
        return 1

    cutoff = (datetime.now() - timedelta(days=args.days)).isoformat(timespec="seconds")
    rows = []

    for folder in game_folders(primary):
        when = read_meta(folder).get("last_backup") if folder.is_dir() else None

        if when and when < cutoff:
            rows.append((when, folder.name))

    print(f"\n  Games with no backup for more than {args.days} day(s): {len(rows)}")

    for when, name in sorted(rows):
        print(f"  {when[:10]}  {name}")

    if rows:
        print("  Nothing was changed. Their backups stay until you remove them yourself.")

    return 0


def cmd_drill(args, config, platform):
    """
    14.8.8  'drill [game] [--count N]': a restore drill. Copies the newest NAS copy of a game (random ones if no game
    is named) into a temporary folder and checks that it holds exactly what its record says. Changes nothing.
    """
    import random

    sys.path.insert(0, str(SCRIPT_DIR))
    import healthcheck

    settings = config.get("Settings", {})
    primary, _ = get_roots(settings, platform)

    if not primary or not reachable(primary):
        print("The NAS is not reachable.")
        return 1

    if getattr(args, "game", None):
        game = _one_game(config, args.game)

        if game is None:
            return 1

        picks = [game_dir(primary, game["Name"])]
    else:
        picks = [f for f in game_folders(primary) if f.is_dir() and read_meta(f).get("digest") and (f / "Current").is_dir()]
        random.shuffle(picks)
        picks = picks[:max(1, args.count)]

    failed = 0
    _HASH_CACHE.clear()                                     # really read them
    used = {game_dir(primary, g["Name"]).name: g for g in config["Games"] if g.get("Locations")}      # 15.9.15
    print()

    for folder in picks:
        meta = read_meta(folder)
        files = list_files(folder / "Current", [], []) if (folder / "Current").is_dir() else {}

        if not meta.get("digest") or not files:
            print(f"  SKIP  {folder.name}: no record or no files to check")
            continue

        size = sum(p.stat().st_size for p in files.values())

        if size > DRILL_MAX_BYTES:
            print(f"  SKIP  {folder.name}: {human_size(size)} is too big for a drill")
            continue

        # 16.0: put back with the code of a real restore (healthcheck.prove); one that is being sent now is no failure
        wrong = healthcheck.what_is_wrong(sys.modules[__name__], folder, get_save_set(used[folder.name], settings, platform) if folder.name in used else None)
        state, why = ("unsure", "it is being sent now, or cannot be read") if wrong is None else ("wrong", wrong) if wrong else healthcheck.prove(sys.modules[__name__], folder, used.get(folder.name))

        if state == "unsure":
            print(f"  SKIP  {folder.name}: {why}")
            continue

        if state == "right" and platform == "Windows":
            now = datetime.now().isoformat(timespec="seconds")
            healthcheck.note_checked(sys.modules[__name__], get_device_name(settings, platform), folder.name, same_day=True, when=now, bad="", proved=now, unproved="", untried="")

        ok = state == "right"
        failed += 0 if ok else 1
        print(f"  {'PASS' if ok else 'FAIL'}  {folder.name}: {len(files)} file(s), {human_size(size)}"
              + ("" if ok else "  - the copy does not match its record: run  repair  to see why" if wrong and "zip" not in wrong else f"  - {why}"))

    print("\n  Nothing was changed (the copies were made in a temporary folder and removed).")
    return 1 if failed else 0


DRILL_MAX_BYTES = 512 * 1024 * 1024


def cmd_whereis(args, config, platform):
    """
    14.8.11  'whereis <game>': everything about one game's save in one place, to find out why a save did not arrive:
    this device's save (folder, files, newest file, fingerprint), the NAS and local backups (who wrote Current and
    when, the same as here or not), which devices made the kept versions, and other NAS folders with the same Switch
    title ID or game code. Reads only.
    """
    settings = config.get("Settings", {})
    game = _one_game(config, args.game)

    if game is None:
        return 1

    name = game["Name"]
    include = game.get("Include", [])
    exclude = list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))
    save_set = get_save_set(game, settings, platform)
    here = save_set.files(include, exclude) if save_set and save_set.exists() else {}
    here_digest = folder_digest(here) if here else None
    print(f"\n  {name}")
    print(f"  This device ({get_device_name(settings, platform)}): {save_set.describe() if save_set else 'no save path here'}")

    if here:
        newest = max(p.stat().st_mtime for p in here.values())
        print(f"     {len(here)} file(s), newest file {format_time(newest)}, fingerprint {here_digest[:12]}")
    elif save_set:
        print("     no save files there")

    codes = set(SWITCH_ID.findall(" ".join(str(v) for v in game.values() if isinstance(v, str))))      # 15.9.0: Switch 2 too

    for label, root in zip(("NAS", "Local"), get_roots(settings, platform)):
        if not root or not reachable(root):
            print(f"  {label}: not reachable")
            continue

        folder = game_dir(Path(root), name)
        meta = read_meta(folder)
        current = list_files(folder / "Current", [], []) if (folder / "Current").is_dir() else {}
        print(f"  {label}: {folder}")

        if not current:
            print("     no Current copy" + (" (the folder exists)" if folder.is_dir() else " (no folder)"))
        else:
            same = "the SAME as this device" if here_digest and meta.get("digest") == here_digest else (
                "DIFFERENT from this device" if here_digest else "nothing here to compare")
            print(f"     Current: {len(current)} file(s), written by {meta.get('last_device', '?')} on "
                  f"{str(meta.get('last_backup', '?'))[:16].replace('T', ' ')} - {same}")

            if meta.get("source"):
                print(f"     from: {meta['source']}")

        versions = folder / "Versions"
        by_device = {}

        for version in (versions.iterdir() if versions.is_dir() else []):
            parts = version.name.split("__")

            if version.is_dir() and len(parts) >= 3:
                by_device.setdefault(parts[2], []).append(parts[0] + " " + parts[1].replace("-", ":"))

        for device, stamps in sorted(by_device.items()):
            print(f"     versions by {device}: {len(stamps)}, newest {max(stamps)}")

        if label == "NAS" and codes:
            others = [f for f in game_folders(Path(root)) if f != folder and any(c.lower() in f.name.lower() for c in codes)]

            for other in others:
                other_meta = read_meta(other)
                print(f"     ALSO on the NAS with the same title ID: {other.relative_to(root)} (written by "
                      f"{other_meta.get('last_device', '?')} on {str(other_meta.get('last_backup', '?'))[:16].replace('T', ' ')})")

    print("\n  Nothing was changed. If the other device's save is not in the NAS Current copy, that device did not back it"
          "\n  up under this name: run  whereis  there too, or look at its logs in _GameSaveManager/logs/<device>.")
    return 0


def cmd_log(args, config, platform):
    """14.8.7: the last lines of this device's program log: problem lines only, or every line with --all."""
    settings = config.get("Settings", {})
    folder = SCRIPT_DIR / "Logs" / safe_name(get_device_name(settings, platform))
    logs = sorted(folder.glob("Program-*.log")) if folder.is_dir() else []

    if not logs:
        print(f"No program log yet in {folder}.")
        return 0

    try:
        with open(logs[-1], "r", encoding="utf-8", errors="replace") as f:
            lines = [line.rstrip("\n") for line in f]
    except OSError as error:
        print(f"Cannot read {logs[-1]}: {error}")
        return 1

    if not getattr(args, "all", False):
        lines = [line for line in lines if "WARNING" in line[:40] or "ERROR" in line[:40] or "CRASH" in line[:60]]

    shown = lines[-max(1, args.count):]
    print(f"\n  {logs[-1]}  ({'every line' if getattr(args, 'all', False) else 'problem lines'}, last {len(shown)})\n")

    for line in shown:
        print("  " + line)

    if not shown:
        print("  No problem lines this month.")

    return 0


RECENT_KEEP = 40


def recent_file(device_name):
    return state_path("recent.json", device_name)


def load_recent(device_name):
    """15.4.0: the last save changes this device knows of, newest first: [(when, game, device that made it)]. Reads one small file
    here, so the watcher's icon menu never waits for the NAS."""
    try:
        data = json.loads(recent_file(device_name).read_text(encoding="utf-8"))
        return sorted(((str(e["when"]), name, str(e["device"])) for name, e in data.items()), reverse=True)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return []


def short_stamp(when):
    """'2026-12-15T11:20:05' -> '15/12 11:20'."""
    try:
        return datetime.fromisoformat(str(when)).strftime("%d/%m %H:%M")
    except ValueError:
        return str(when)[:16]


def where_text(name, by, config, platform, late=None):
    """16.0: where the newest save of this game is, as far as this device knows: 'on the NAS', 'not on the NAS yet' ... late: the answer of sendwaiting.here_only, when it is there already."""
    settings = config.get("Settings", {})
    device_name = get_device_name(settings, platform)

    if by != device_name:
        return "fetched from " + by

    if name in waiting_conflicts(device_name):
        return "waits for your choice (NEEDS YOU)"

    if holiday_mode(settings, platform) or not get_roots(settings, platform)[0]:
        return "only on this device"

    if late is None:
        sys.path.insert(0, str(SCRIPT_DIR)) if str(SCRIPT_DIR) not in sys.path else None
        import sendwaiting
        late = sendwaiting.here_only(sys.modules[__name__], config, platform)

    return "not on the NAS yet" if name in late else "on the NAS"


def last_save_line(config, platform):
    """
    15.9.36 (TODO 9): "Last save: Three Houses, 23 Dec 17:01, on the NAS" for the first screen of gaming mode, where Steam shows no notices: is what I
    just played safe? From files of this device only, "" when nothing is known.
    """
    try:
        settings = config.get("Settings", {})
        device_name = get_device_name(settings, platform)
        when, name, by = load_recent(device_name)[0]
        there = where_text(name, by, config, platform)
        return f"Last save: {big_cut(name_shown(name, config.get('Games', [])), 34)}, {day_text(datetime.fromisoformat(when).timestamp())}, {there}."
    except Exception:
        return ""


def note_recent(device_name, game_name, by, when=None, rows=None):
    """15.4.0: remembers a new save (or several: rows of load_recent's kind). Never stops the caller."""
    if rows is None:                                        # 16.0
        note_event(device_name, "backup" if by == device_name else "fetched", game_name, by=by)

    try:
        known = {name: (stamp, device) for stamp, name, device in load_recent(device_name)}

        for stamp, name, device in rows if rows is not None else [(when or datetime.now().isoformat(timespec="seconds"), game_name, by)]:
            if stamp >= known.get(name, ("",))[0]:
                known[name] = (stamp, device)

        newest = sorted(known.items(), key=lambda item: item[1][0], reverse=True)[:RECENT_KEEP]
        write_json_atomic(recent_file(device_name), {name: {"when": stamp, "device": device} for name, (stamp, device) in newest},
                          ensure_ascii=False)
    except Exception:
        plog.debug("recent saves not written", exc_info=True)


# 16.0  What happened: one list on each device, State/<device>-events.jsonl. Everything else in State says how it is NOW; a failure, a choice, a restore or a copy for a
# linked program was only in the log. The Decky panel, the icon by the clock, gaming mode and the command "events" show this list; event_line makes every sentence of it.
# what: backup, fetched, restored, chosen, linked, failed, notsent, sent, conflict, problem, proof, updated. Raw game names in the file; the name you know is made when it is shown.
EVENTS_KEEP = 200
EVENTS_LOCK = threading.Lock()


def events_file(device_name):
    return state_path("events.jsonl", device_name)


def read_events(path):
    """[event], oldest first. A line that a power cut left half, or that is no event, is passed over."""
    found = []

    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            lines = f.read().split("\n")
    except OSError:
        return found

    for line in lines:
        try:
            event = json.loads(line) if line.strip() else None
        except ValueError:
            continue

        if isinstance(event, dict) and all(isinstance(event.get(key), str) for key in ("when", "what")):
            found.append(event)

    return found


def events_turn(path):
    """
    The open lock file while this program writes in the list, or None. Two programs that write at the same moment wrote over each other on Windows. Held for some
    milliseconds, waited for at most a second: then it is written all the same.
    """
    try:
        file = open(path.with_suffix(".turn"), "a+b")
    except OSError:
        return None

    for _ in range(100):
        try:
            save_turn.hold(file)
            return file
        except OSError:
            time.sleep(0.01)

    file.close()
    return None


def note_event(device_name, what, game="", text="", by=""):
    """
    Adds one line to the list of what happened. Called in the middle of backups and restores, so it never raises, asks or stops anything. The same thing (what, game, by) within
    a minute is one event: a backup is written to the local folder and to the NAS. A problem, or something without a game, is the same only when its text is.
    """
    try:
        now = datetime.now()
        event = {"when": now.isoformat(timespec="seconds"), "what": what, "game": str(game or ""), "by": str(by or ""), "text": " ".join(str(text or "").split())[:200]}
        same = ("what", "game", "by") + (("text",) if what == "problem" or not game else ())
        path = events_file(device_name)
        path.parent.mkdir(parents=True, exist_ok=True)

        with EVENTS_LOCK:
            turn = events_turn(path)

            try:
                known = read_events(path)

                for old in reversed(known):
                    try:
                        if all(old.get(key, "") == event[key] for key in same) and 0 <= (now - datetime.fromisoformat(old["when"])).total_seconds() < 60:
                            return
                    except (ValueError, TypeError):
                        continue

                with open(path, "a", encoding="utf-8", errors="replace", newline="\n") as f:      # one write, and it starts a line of its own
                    f.write("\n" + json.dumps(event, ensure_ascii=False))

                if len(known) >= 2 * EVENTS_KEEP:
                    write_text_atomic(path, "".join("\n" + json.dumps(e, ensure_ascii=False) for e in (known + [event])[-EVENTS_KEEP:]))
            finally:
                if turn:
                    turn.close()
    except Exception:
        plog.debug("an event was not noted", exc_info=True)


def load_events(device_name, count=50):
    """What happened on this device, newest first. Reads one small file here."""
    try:
        return read_events(events_file(device_name))[::-1][:count]
    except Exception:
        return []


def event_line(event, games=(), here=None, not_sent=()):
    """
    The one place that makes a sentence of an event: '23/12 17:01  Three Houses: backed up, on the NAS'. games: the entries, for the names. here: this device's name; an event of
    another device ("device" in it) starts with that name. not_sent: the games whose last backup did not reach the NAS; or {game: where its last save is} (where_text).
    """
    return f"{short_stamp(event.get('when'))}  " + ": ".join(part for part in event_parts(event, games, here, not_sent) if part)


def event_parts(event, games=(), here=None, not_sent=()):
    """16.0: event_line in three parts, for a screen with a line for each: (the other device or "", the game or "", what happened)."""
    what, name, by, text = (str(event.get(key) or "") for key in ("what", "game", "by", "text"))
    who = by if by and by != here else "this device"
    where = not_sent.get(name, "") if isinstance(not_sent, dict) else "not on the NAS yet" if name in not_sent else ""

    if what in ("failed", "notsent") and text:              # 16.1: the error of Windows with its paths stays in the log
        text = own_part("otherdevices").plain_why(text)

    more = f" ({text})" if text else ""
    said = {"backup": "backed up" + (f", {where}" if where else ""),
            "fetched": f"fetched from {who if by else 'another device'}",
            "restored": "a save from the backups was put back",
            "chosen": f"the save of {who} was chosen",
            "linked": f"the save of {text or 'one program'} was copied to its linked program",
            "failed": "could not be backed up" + more,
            "notsent": "was not sent to the NAS" + more,
            "sent": "sent to the NAS now",
            "conflict": (text or "two different saves") + ", waits for your choice (NEEDS YOU)",
            "proof": text or "a backup was tried out, it is good",
            "updated": text or "Game Save Manager was updated",
            "joined": text or "linked with its other program",
            "added": "added to your games"}.get(what, text or what)
    device = event.get("device")
    return device if device and device != here else "", name_shown(name, games) if name and what != "problem" else "", said      # a problem's text names the game itself


def what_happened(config, platform, count=30, late=None):
    """
    The events of this device and, as far as they are known here, of the others (otherdevices.others_events), newest first, each with "device", "line" and "parts" (event_parts).
    Reads only files of this device. A backup elsewhere that was fetched here is told once, and "on the NAS" stands only at the last save of a game. late: as in where_text.
    """
    settings, games = config.get("Settings", {}), config.get("Games", [])
    here = get_device_name(settings, platform)
    sys.path.insert(0, str(SCRIPT_DIR)) if str(SCRIPT_DIR) not in sys.path else None
    import otherdevices, sendwaiting
    mine = [dict(event, device=here) for event in load_events(here, 2 * EVENTS_KEEP)]
    fetched, last, where = {}, {}, {}

    for event in reversed(mine):
        name = event.get("game")

        if event["what"] == "fetched":
            fetched[(name, safe_name(event.get("by") or ""))] = event["when"]

        if event["what"] in ("backup", "fetched"):
            last[name] = event

    others = [event for event in otherdevices.others_events(otherdevices.seen(sys.modules[__name__], here))
              if not (event["what"] == "backup" and event["when"] <= fetched.get((event.get("game"), event["device"]), ""))]
    shown = sorted(mine + others, key=lambda event: event["when"], reverse=True)[:max(0, count)]

    try:
        late = sendwaiting.here_only(sys.modules[__name__], config, platform) if late is None else late
        where = {name: where_text(name, here, config, platform, late) for name, event in last.items() if event["what"] == "backup" and any(event is one for one in shown)}
    except Exception:
        plog.debug("where the last saves are is not known", exc_info=True)

    at = lambda event: where if event is last.get(event.get("game")) else ()
    return [dict(event, line=event_line(event, games, here, at(event)), parts=list(event_parts(event, games, here, at(event)))) for event in shown]


def cmd_events(args, config, platform):
    """16.0: what happened, newest first. --json: one line of JSON, for the Decky panel."""
    events = what_happened(config, platform, args.count)

    if getattr(args, "json", False):
        print(json.dumps({"version": __version__, "device": get_device_name(config.get("Settings", {}), platform), "events": events}, ensure_ascii=False))
        return 0

    print("\n  What happened, newest first\n" if events else "\n  Nothing yet: this list begins with version 16.0.")

    for event in events:
        print("  " + event["line"])

    if getattr(args, "wait", False):                        # from the icon by the clock: the window would be gone at once
        ask("\nPress Enter to close...")

    return 0


def recent_saves(config, platform):
    """Every backed-up game, read from its meta.json: [(name, (when, device, "Main" / "Local"))], newest first."""
    settings = config.get("Settings", {})
    primary, fallback = get_roots(settings, platform)
    found = {}

    for where, root in (("Main", primary), ("Local", fallback)):
        if not root or not reachable(root):
            continue

        for game_folder in game_folders(root):
            meta = read_meta(game_folder) if game_folder.is_dir() else {}
            when = meta.get("last_backup")

            if not when:
                continue

            name = meta.get("game") or game_folder.name

            if name not in found or when > found[name][0]:
                found[name] = (when, meta.get("last_device") or "unknown", where)

    rows = sorted(found.items(), key=lambda item: item[1][0], reverse=True)

    if rows:
        note_recent(get_device_name(settings, platform), "", "", rows=[(when, name, device) for name, (when, device, _) in rows[:RECENT_KEEP]])

    return rows


def cmd_recent(args, config, platform):
    """Recently backed-up games, read from each game's meta.json (newest first)."""
    rows = recent_saves(config, platform)[:args.count]

    if not rows:
        print("No backups with a record of when they were made yet.")
        return 0

    print()

    for name, (when, device, where) in rows:
        stamp = datetime.fromisoformat(when).strftime("%d/%m/%y %H:%M")
        print(f"  {stamp}  {name}   (by {device}, {where})")

    return 0


def cmd_desktopicon(args, config, platform):
    """Steam Deck: creates a double-clickable 'Game Save Manager' icon on the desktop."""
    art = None

    try:                                                    # 14.8.14: the program's own icon
        sys.path.insert(0, str(SCRIPT_DIR))
        import artwork
        art = artwork.unpack(sys.modules[__name__])
    except Exception:
        art = None

    if platform == "Windows":
        if art is None:
            print("On Windows just double-click GameSaveManager.bat (or savemanager.py).")
            return 0

        made = artwork.windows_shortcuts(sys.modules[__name__], art)
        print("Made: " + (", ".join(made) if made else "none (PowerShell could not make them)"))
        return 0 if made else 1

    desktop = Path.home() / "Desktop"

    if not desktop.exists():
        desktop = Path.home()

    icon = desktop / "Game Save Manager.desktop"
    script = Path(__file__).resolve()
    text = ("[Desktop Entry]\nType=Application\nName=Game Save Manager\n"
            f'Exec={sys.executable} "{script}"\nPath={script.parent}\n'
            f"Terminal=true\nIcon={art['icon'] if art else 'utilities-terminal'}\n")

    with open(icon, "w", encoding="utf-8") as f:
        f.write(text)

    icon.chmod(0o755)
    apps = Path.home() / ".local" / "share" / "applications"

    try:
        apps.mkdir(parents=True, exist_ok=True)
        entry = apps / "game-save-manager.desktop"

        with open(entry, "w", encoding="utf-8") as f:
            f.write(text)

        entry.chmod(0o755)
        print(f"Also added to the applications list: {entry}")
        print("(Steam > Add a Game > Add a Non-Steam Game now lists 'Game Save Manager'.)")
    except OSError:
        pass

    print(f"Created: {icon}")
    print("If double-clicking asks, right-click it and choose 'Allow Launching'.")
    return 0


def run_module(module_name, config, platform, args):
    """Runs categories.py / switchunify.py (they sit next to this file)."""
    sys.path.insert(0, str(SCRIPT_DIR))

    plog.info("TOOL     %s", module_name)

    try:
        module = __import__(module_name)
    except ImportError as error:
        plog.error("TOOL     %s could not be loaded from %s: %s", module_name, SCRIPT_DIR, error)
        print(f"{module_name}.py is missing next to the program ({error}). Install the full package with Upgrade.")
        return 1

    try:
        return module.run(sys.modules[__name__], config, platform, args)
    except Exception as error:
        plog.exception("TOOL     %s stopped with an error", module_name)
        print(f"{module_name} stopped with an error: {error}\nFull details: {program_log_path()}")
        return 1


TOOLS_SECTIONS = (("Every day", ("Backup all", "Backup one", "Status", "Sync all", "Sync local", "Share settings", "Keep emulators", "PC watcher", "Send waiting", "Deck watcher", "What happened", "Linked games", "Panel in a window")),
                  ("Restore and history", ("Restore", "Recently", "List games", "Furthest", "Versions of")),
                  ("RomM", ("RomM",)),
                  ("Checks and space", ("Check the NAS", "Mend the NAS", "Put right", "Space used", "Support bundle")),
                  ("Setup", ("",)))            # 14.8.12: headings by what an item is; its number never changes
# 16.0: the first page of More tools, by how a line begins, never by number; then the letter of each heading, and words that find a line without standing in it
TOOLS_FIRST = ("Backup all games", "Backup one game", "Restore a game", "Recently backed up", "Status", "Sync all: preview", "Keep emulators", "Furthest save of one game", "Find moved games", "Put right what")
TOOLS_LETTERS = {"Every day": "e", "Restore and history": "h", "RomM": "r", "Checks and space": "c", "Setup": "s"}
TOOLS_WORDS = {"Put right what": "solve problems choose two different saves", "Keep emulators": "linked games", "New games found": "add a game, link linked games", "What happened": "events history",
               "Versions of one game": "timeline history all versions", "Set up this device": "new device", "Panel for": "plugin"}


def tools_items(config, platform):
    """The lines of More tools: [(label, action)]. 15.4.0: a function of its own, because gaming mode shows the same list."""
    primary, fallback = get_roots(config.get("Settings", {}), platform)
    blank = dict(game=None, skip=[], platform=None, dry_run=False, force_nas=False)

    def backup_one():
        game = choose_game(config["Games"])

        if game:
            cmd_backup(argparse.Namespace(**dict(blank, game=game["Name"])), config, platform)

    items = [
        ("Backup all games", lambda: cmd_backup(argparse.Namespace(**blank), config, platform)),
        ("Backup one game", backup_one),
        ("Restore a game", lambda: cmd_restore(argparse.Namespace(game=None), config, platform)),
        ("List games", lambda: cmd_list(argparse.Namespace(), config, platform)),
        ("Recently backed up", lambda: cmd_recent(argparse.Namespace(count=15), config, platform)),
        ("Status (is everything OK?)", lambda: cmd_status(argparse.Namespace(fix=True), config, platform)),
        ("Share settings now (Games.json, MyIDs, title lists via the NAS)",
         lambda: cmd_share(argparse.Namespace(), config, platform)),
    ]

    if primary and fallback:
        items.append(("Sync local backups to the NAS", lambda: cmd_sync(argparse.Namespace(), config, platform)))

    items.append(("Auto-assign categories (genres) to games", lambda: run_module(
        "categories", config, platform, argparse.Namespace(online=None, yes=False, overwrite=False))))
    items.append(("Switch: one save for all emulators (set up / check)", lambda: run_module(
        "switchunify", config, platform, argparse.Namespace(yes=False))))
    items.append(("Show the Steam launch option for a game",
                  lambda: cmd_launchoption(argparse.Namespace(game=None), config, platform)))

    if platform != "Windows":
        items.append(("Create a desktop icon for this menu",
                      lambda: cmd_desktopicon(argparse.Namespace(), config, platform)))

    # 14.7.3 (added at the end so the numbers above stay the same)
    items.append(("Space used by the backups (biggest games)",
                  lambda: cmd_space(argparse.Namespace(local=False, top=15), config, platform)))
    items.append(("Support bundle (a zip to ask for help, names blanked)",
                  lambda: cmd_bundle(argparse.Namespace(), config, platform)))
    items.append(("Games.json key suggestions for your editor (Games.schema.json)",
                  lambda: cmd_schema(argparse.Namespace(), config, platform)))
    # 14.7.5 (again at the end)
    items.append(("Sync all: preview (what would happen, nothing is changed)",
                  lambda: cmd_syncall(argparse.Namespace(only="", skip="", yes=True, preview=True), config, platform)))
    # 14.7.7
    items.append(("Check the NAS copies against their records (lists only)",
                  lambda: cmd_repair(argparse.Namespace(fix=False), config, platform)))
    items.append(("Mend the NAS copies that can be mended safely",
                  lambda: cmd_repair(argparse.Namespace(fix=True), config, platform)))
    # 14.8.0
    items.append(("Group the backup folders (Emu/Switch/...): show what would move",
                  lambda: cmd_layout(argparse.Namespace(apply=False, undo=False, no_other_device=False), config, platform)))
    # 14.8.1 (at the end, so the numbers above stay the same)
    items.append(("RomM: what would be sent or fetched (changes nothing)",
                  lambda: run_module("romm", config, platform, argparse.Namespace(action="list", game=None, yes=False))))
    items.append(("RomM: sync the linked emulator saves (asks first)",
                  lambda: run_module("romm", config, platform, argparse.Namespace(action="sync", game=None, yes=False))))
    items.append(("Icon and Steam library pictures for Game Save Manager (asks first)",           # 14.8.14
                  lambda: run_module("artwork", config, platform, argparse.Namespace(what="all", yes=False))))
    items.append(("Keep emulators and recomps in step (do it now, choose what waits)",                   # 15.0.0
                  lambda: run_module("instep", config, platform, argparse.Namespace(preview=False, yes=False))))

    items.append(("Quiver recomps: check Games.json against your Quiver Launcher library (asks before each change)",   # 15.3.0
                  lambda: run_module("quiver", config, platform, argparse.Namespace(fix=True, folder=None))))

    if platform == "Windows":                               # 15.1.0
        items.append(("PC watcher: is it running, does it start with Windows",
                      lambda: run_module("pcwatch", config, platform, argparse.Namespace(status=True, install=False, remove=False))))

    items.append(("RomM: link new games and sync every linked save (asks first)",                 # 15.3.1
                  lambda: run_module("romm", config, platform, argparse.Namespace(action="update", game=None, yes=False, all=False, gone=False))))
    items.append(("Game names by ID (Switch, PS2, PS1, GameCube): list them, give one a name",                   # 15.4.0
                  lambda: run_module("gameids", config, platform, argparse.Namespace(id=None, name=None, ask=True))))
    items.append(("Furthest save: compare all copies of every game (changes nothing)",                            # 15.5.0
                  lambda: run_module("saveread", config, platform, argparse.Namespace(game=None))))
    items.append(("Furthest save of one game: compare all its copies, choose one",
                  lambda: run_module("saveread", config, platform, argparse.Namespace(game=None, ask=True))))

    if platform != "Windows":                               # 15.8.0
        items.append(("Send waiting backups to the NAS by itself (a timer, on or off)",
                      lambda: run_module("sendwaiting", config, platform, argparse.Namespace(ask=True))))
        items.append(("Deck watcher: back up games started without the launch option (on or off)",
                      lambda: run_module("pcwatch", config, platform, argparse.Namespace(ask=True))))

    items.append(("Find moved games: save folders that are gone, and where they are now (asks before each change)",          # 15.9.0
                  lambda: run_module("moved", config, platform, argparse.Namespace(fix=True))))
    items.append(("Games the watcher cannot see: give them their program name (asks one by one)",                            # 15.9.1
                  lambda: run_module("pcwatch", config, platform, argparse.Namespace(names=True))))
    items.append(("Put right what can be put right here (asks about each thing)",                                             # 15.9.17
                  lambda: __import__("healthcheck").fix(sys.modules[__name__], config, platform)))
    items.append(("What happened (backups, fetches, problems; newest first)",                                                 # 16.0
                  lambda: cmd_events(argparse.Namespace(count=25), config, platform)))

    if platform != "Windows":
        items.append(("Panel for the Deck's quick menu (Decky): make the file to install",                                    # 16.0
                      lambda: run_module("deckpanel", config, platform, argparse.Namespace(zip=""))))

    items.append(("New games found on this device (one yes adds them)", lambda: find_new_games(config, platform)))          # 16.0
    items.append(("Set up this device: what is done, what is left (a new PC or Deck)",                      # 16.0
                  lambda: run_module("newdevice", config, platform, argparse.Namespace(nas=None, check=False))))
    items.append(("Linked games: which programs have a copy, are they in step (changes nothing)",                              # 16.0
                  lambda: run_module("deckpanel", config, platform, argparse.Namespace(page="linked"))))

    def versions_of_one():
        game = choose_game(config["Games"])

        if game:
            look_at_versions(game, config, platform)

    items.append(("Versions of one game: how far each one is, compare two, put one back", versions_of_one))                            # 16.0

    if platform == "Windows":
        items.append(("Panel in a window by the clock (also: a click on the watcher's icon)", lambda: print("\n" + own_part("pcpanel").start(sys.modules[__name__])[1])))      # 16.1

    return items


def tools_like(items, text):
    """15.9.21 (TODO 296): the numbers of the tools whose line holds every word that was typed, in any order; capitals do not matter."""
    words = text.lower().split()
    known = lambda label: " ".join([label] + [more for start, more in TOOLS_WORDS.items() if label.startswith(start)]).lower()      # 16.0
    return [n for n, (label, _) in enumerate(items, start=1) if words and all(word in known(label) for word in words)]


def tools_by_heading(items):
    """[(heading, the numbers of its tools)]: every tool once, under the first heading that knows how its line begins (14.8.12)."""
    found, shown = [], set()

    for heading, starts in TOOLS_SECTIONS:
        numbers = [n for n, (label, _) in enumerate(items, start=1) if n not in shown and any(label.startswith(start) for start in starts)]
        shown.update(numbers)
        found += [(heading, numbers)] if numbers else []

    return found


def tools_menu(config, platform, short=False):
    """More tools. short (16.0, T in the main menu): first the most used ones and a letter for each heading. A number is the same everywhere and
    works on every page. The command 'tools' shows the whole list, as always."""
    device = get_device_name(config.get("Settings", {}), platform)
    items, only = tools_items(config, platform), None
    sections = tools_by_heading(items)
    letters = {TOOLS_LETTERS[heading]: numbers for heading, numbers in sections} if short else {}

    while True:
        print()
        print("=" * 45)
        print(f" Tools   {device} ({platform})")
        print("=" * 45)

        if letters and only is None:
            most = [n for start in TOOLS_FIRST for n, (label, _) in enumerate(items, start=1) if label.startswith(start)]
            pages = [("Most used", sorted(most))]
        else:
            pages = [(heading, [n for n in numbers if only is None or n in only]) for heading, numbers in sections]

        for heading, numbers in pages:
            if numbers:
                print(f"\n {heading}")

                for number in numbers:
                    print(f" {number:>2}  {items[number - 1][0]}")

        if letters and only is None:
            print("\n All of them")

            for heading, numbers in sections:
                print(f"  {TOOLS_LETTERS[heading].upper()}  {heading}   ({len(numbers)})")

            print("  W  The whole list")

        print("\n  Q  Quit" if only is None else "\n  Q  Back" if letters else "\n  Q  The whole list")
        choice = ask("\nSelect: " if BIG_STATE.get("ask") else "\nSelect (a number, a letter, or a word to look for): " if letters else
                     "\nSelect (a number, or a word to look for): ").strip().lower()

        if choice in ("q", ""):
            if only is None:
                return 0

            only = None                                     # 15.9.21: from what was found back to the whole list
            continue

        if choice in letters or (letters and choice == "w"):
            only = letters.get(choice, range(1, len(items) + 1))
            continue

        if not choice.isdigit():
            only = tools_like(items, choice) or None

            if only is None:
                print(f"\nNo tool has '{choice}' in its line.")

            continue

        if choice.isdigit() and 1 <= int(choice) <= len(items):
            label, action = items[int(choice) - 1]
            plog.info("TOOLS    %s", label)

            try:
                action()
            except Exception as error:
                plog.exception("TOOLS    '%s' stopped with an error", label)
                print(f"\n'{label}' stopped with an error: {error}\nFull details: {program_log_path()}")

            ask("\nPress Enter to continue...")


# ----------------------------------------------------------------------
# Game menu + Service (timed background backups)
# ----------------------------------------------------------------------
BACKUP_LOCK = threading.Lock()


def process_names(game):
    """
    Every key that starts with 'Process' (Process, ProcessDX12, Processdmc1 ...) can hold one
    program name or a list of names. The game counts as running if ANY of them is running.
    """
    names = []

    for key, value in game.items():
        if not key.lower().startswith("process"):
            continue

        for item in (value if isinstance(value, list) else [value]):
            if isinstance(item, str) and item.strip():
                names.append(item.strip())

    return names


def linux_process_running(names):
    """Is one of these programs open? The Deck watcher's own list: the program itself, a Windows program under Proton or the script
    behind an interpreter; never a folder or another word that only has the same name, and never this program's own command lines."""
    sys.path.insert(0, str(SCRIPT_DIR))
    import pcwatch
    wanted = {pcwatch.plain(name) for name in names}
    return bool(wanted & pcwatch.as_known(pcwatch.proc_programs()[0], wanted))      # 15.9.35: an emulator's other names too


def process_running_any(names):
    if not names:
        return False

    if sys.platform.startswith("win"):
        return any(process_running(n) for n in names)

    return linux_process_running(names)


def start_timer_backups(game, settings, platform, device_name):
    """
    While the game runs (under 'launch'), back up every BackupIntervalMinutes (game or Settings;
    0 = off). Returns an Event; set it to stop. Runs in the background and never blocks the game.
    """
    minutes = float(game.get("BackupIntervalMinutes") or settings.get("BackupIntervalMinutes", 0) or 0)

    if minutes <= 0:
        return None

    stop = threading.Event()

    def loop():
        while not stop.wait(minutes * 60):
            try:
                with BACKUP_LOCK:
                    log.info("Timed backup while the game is running...")
                    result, nas_status = post_game_backup(game, settings, platform, device_name)
                    log.info("Timed backup: %s | NAS: %s", result, nas_status)
            except Exception:
                log.exception("Timed backup failed")

    threading.Thread(target=loop, daemon=True).start()
    return stop


# ---- menu settings that belong to THIS device (pins, favourites, hidden, recently played) ----
def menu_state_file(device_name):
    return state_path("menu.json", device_name)


def load_menu_state(device_name):
    try:
        with open(menu_state_file(device_name), "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}

    data.setdefault("flags", {})
    data.setdefault("played", {})
    data.setdefault("categories", {})
    return data


def save_menu_state(device_name, state):
    write_json_atomic(menu_state_file(device_name), state)


# ----------------------------------------------------------------------
# 14.7.7  Gaming mode (Steam Deck): a few big choices, driven by the controller
# ----------------------------------------------------------------------
def gaming_mode():
    """True inside the Deck's gaming mode (gamescope). SAVEMANAGER_BIG=1 forces it, =0 switches it off."""
    forced = os.environ.get("SAVEMANAGER_BIG")

    if forced in ("0", "1"):
        return forced == "1"

    if sys.platform.startswith("win") and "1" in (os.environ.get("SteamTenfoot"), os.environ.get("SteamGamepadUI")):
        return True                                         # 15.3.0: started from Steam's Big Picture mode on Windows

    return bool(os.environ.get("GAMESCOPE_WAYLAND_DISPLAY")) or os.environ.get("XDG_CURRENT_DESKTOP", "").lower() == "gamescope"


KEY_NAMES = {"\x1b[A": "up", "\x1b[B": "down", "\x1bOA": "up", "\x1bOB": "down", "\r": "select", "\n": "select", " ": "select",
             "\x1b": "back", "\x7f": "back", "\x08": "back", "w": "up", "k": "up", "s": "down", "j": "down", "e": "select",
             "q": "back", "b": "back", "a": "select", "\x1b[D": "left", "\x1b[C": "right", "\x1bOD": "left", "\x1bOC": "right"}


def decode_pad_event(data, state):
    """
    One 8-byte Linux joystick event (time, value, type, number) -> "up" / "down" / "select" / "back" / None.
    Buttons: 0 (A) = select, 1 (B) = back, on press. D-pad: axis 7 (or the left stick, axis 1), once per push.
    """
    import struct

    if len(data) != 8:
        return None

    _, value, kind, number = struct.unpack("IhBB", data)

    if kind & 0x80:                    # the first events only report where everything is
        return None

    if kind == 1 and value == 1:
        return {0: "select", 1: "back"}.get(number)

    if kind == 2 and number in (1, 7):
        where = "up" if value < -16000 else "down" if value > 16000 else None

        if where != state.get(number):
            state[number] = where
            return where

    if kind == 2 and number in (0, 6):     # 14.8.16: left / right = a page up / down in a long list
        where = "left" if value < -16000 else "right" if value > 16000 else None

        if where != state.get(number):
            state[number] = where
            return where

    return None


XINPUT_BUTTONS = {0x0001: "up", 0x0002: "down", 0x0004: "left", 0x0008: "right", 0x1000: "select", 0x2000: "back"}


def xinput_names(buttons, stick_x, stick_y):
    """
    15.3.1: what a Windows controller (XInput: Steam's own controller in Big Picture, an Xbox pad ...) is holding now, as
    the names the gaming menu uses: D-pad or left stick = up / down / left / right, A = select, B = back.
    """
    held = {name for bit, name in XINPUT_BUTTONS.items() if buttons & bit}

    if stick_y > 16000:
        held.add("up")
    elif stick_y < -16000:
        held.add("down")

    if stick_x < -16000:
        held.add("left")
    elif stick_x > 16000:
        held.add("right")

    return held


def _xinput_reader(queue, stop):
    """15.3.1: reads up to four Windows controllers into the queue, once per press. Silent when Windows has no XInput."""
    import ctypes

    class PadState(ctypes.Structure):
        _fields_ = [("packet", ctypes.c_uint32), ("buttons", ctypes.c_uint16), ("left_trigger", ctypes.c_ubyte),
                    ("right_trigger", ctypes.c_ubyte), ("lx", ctypes.c_short), ("ly", ctypes.c_short),
                    ("rx", ctypes.c_short), ("ry", ctypes.c_short)]

    dll = None

    for name in ("xinput1_4", "xinput1_3", "xinput9_1_0"):
        try:
            dll = ctypes.WinDLL(name)
            break
        except OSError:
            continue

    if dll is None:
        return

    held, absent = {}, {}                      # absent: a pad that was not there is looked for again after 2 seconds

    while not stop.is_set():
        for pad in range(4):
            if time.time() < absent.get(pad, 0):
                continue

            state = PadState()

            if dll.XInputGetState(pad, ctypes.byref(state)) != 0:
                absent[pad], held[pad] = time.time() + 2, set()
                continue

            now = xinput_names(state.buttons, state.lx, state.ly)

            for name in ("up", "down", "left", "right", "select", "back"):
                if name in now and name not in held.get(pad, set()):
                    queue.put(name)

            held[pad] = now

        time.sleep(0.03)


def _pad_reader(queue, stop):
    """Reads every /dev/input/js* (the controller as Steam presents it) into the queue. Linux only; silent if none.
    15.3.1: on Windows the controllers are read through XInput instead (_xinput_reader)."""
    if sys.platform.startswith("win"):
        try:
            _xinput_reader(queue, stop)
        except Exception:
            passed_over("no controller here: the keyboard still works")
        return

    import select

    handles = []

    for path in sorted(glob.glob("/dev/input/js*")):
        try:
            handles.append(open(path, "rb", buffering=0))
        except OSError:
            pass

    states = {handle: {} for handle in handles}

    try:
        while handles and not stop.is_set():
            ready, _, _ = select.select(handles, [], [], 0.3)

            for handle in ready:
                try:
                    name = decode_pad_event(handle.read(8), states[handle])
                except OSError:
                    handles.remove(handle)
                    continue

                if name:
                    queue.put(name)
    finally:
        for handle in handles:
            handle.close()


def typed_key(char):
    """15.4.0: a key of a real keyboard while the on-screen keyboard is open."""
    special = {"\r": "enter", "\n": "enter", "\x08": "erase", "\x7f": "erase", "\x1b": "escape"}
    return special.get(char) or (f"char:{char}" if len(char) == 1 and char.isprintable() else None)


def _key_reader(queue, stop):
    """Reads the keyboard one key at a time (arrows, Enter, Esc, W/S ...) into the queue."""
    try:
        if sys.platform.startswith("win"):
            import msvcrt

            while not stop.is_set():
                if not msvcrt.kbhit():
                    time.sleep(0.05)
                    continue

                char = msvcrt.getwch()

                if char in ("\x00", "\xe0"):
                    name = {"H": "up", "P": "down", "K": "left", "M": "right"}.get(msvcrt.getwch())
                elif BIG_STATE.get("typing"):               # 15.4.0: the on-screen keyboard is open: letters are letters
                    name = typed_key(char)
                else:
                    name = KEY_NAMES.get(char.lower() if len(char) == 1 else char)

                if name:
                    queue.put(name)
        else:
            import select
            import termios
            import tty

            fd = sys.stdin.fileno()
            saved = termios.tcgetattr(fd)

            try:
                tty.setcbreak(fd)

                while not stop.is_set():
                    if not select.select([fd], [], [], 0.3)[0]:
                        continue

                    char = os.read(fd, 1).decode("utf-8", "ignore")

                    if char == "\x1b" and select.select([fd], [], [], 0.05)[0]:
                        char += os.read(fd, 2).decode("utf-8", "ignore")

                    name = KEY_NAMES.get(char) or KEY_NAMES.get(char.lower())

                    if BIG_STATE.get("typing") and len(char) == 1:
                        name = typed_key(char)

                    if name:
                        queue.put(name)
            finally:
                termios.tcsetattr(fd, termios.TCSADRAIN, saved)
    except Exception:
        passed_over("no keyboard here: the controller still works")


def unfinished_sessions(device_name, games):
    """
    14.8.1: games whose launch never finished on this device (the program, the PC or the Deck stopped while the game
    ran, so its save was not backed up afterwards): [(game, lock file)]. A launch that is still running is not listed.
    """
    found = []
    prefix = f"{safe_name(device_name)}-launch-"
    by_leaf = {safe_name(game["Name"]): game for game in games}

    try:
        locks = sorted(state_files("launch-*.lock", device_name))
    except OSError:
        return found

    for lock in locks:
        try:
            if pid_alive(lock.read_text(encoding="utf-8").strip()):
                continue
        except OSError:
            continue

        game = by_leaf.get(lock.name[len(prefix):-len(".lock")])

        if game and not with_the_watcher(lock):             # 15.9.1
            found.append((game, lock))

    return found


def back_up_unfinished(game, lock, config, platform):
    """Backs the game up now (local folder, then the NAS) and clears the leftover launch lock when that worked."""
    settings = config.get("Settings", {})
    handed = finish_handed(lock, config, platform)          # 15.9.1: with everything else that launch left to do
    result, nas_status = handed or post_game_backup(game, settings, platform, get_device_name(settings, platform))

    if result in ("backed_up", "unchanged"):
        try:
            lock.unlink()
        except OSError:
            pass

    plog.info("RECOVER  %s: %s, NAS %s", game["Name"], result, nas_status)
    return result, nas_status


CHANGED = Said("changed", "changed")                         # 16.0: what pull_now and settle_one say with only_choice when there is nothing to choose (any more): they did nothing


def send_kept(game, settings, platform, device_name):
    """16.0: you chose this device's save (keep_this_save): it is sent now. True: it is on the NAS. Never raises: the choice stands, and it goes up at the next backup or Sync all."""
    try:
        result, nas_status = post_game_backup(newest_switch_copy(game, platform), settings, platform, device_name)
        return nas_status in ("pushed", "same", "NAS direct") and result in ("backed_up", "unchanged")
    except Exception:
        log.exception("%s: this device's save is kept, but could not be sent now", game["Name"])
        return False


def pull_now(game, config, platform, choose=None, only_choice=False):
    """
    14.8.1 "Get the other device's save now" for one game. Uses the same check and the same fetch as Sync all (the
    save here is kept in Versions first). choose(game, details) is asked only when both devices changed the save and
    answers "nas", "mine" or None. Returns a sentence saying what happened (Said).
    only_choice (16.0): you were shown two saves and answer now. When they are no choice any more, nothing is done and the answer is CHANGED: on an old
    screen "keep mine" fetched the other save, because meanwhile that was the thing to do. (Two sides that are the same by now are still settled.)
    """
    settings = config.get("Settings", {})
    device_name = get_device_name(settings, platform)
    primary, _ = get_roots(settings, platform)
    name, game = game["Name"], newest_switch_copy(game, platform)      # 15.9.0: with emulators kept apart, the one that was backed up

    if not primary or not reachable(primary):
        return Said("offline", "The NAS is not reachable - nothing fetched.")

    if choose and shrunk(device_name, name):                # 16.0: there can be a third answer
        return settle_one(game, config, platform, choose, only_choice)

    state, details = (analyze_for_pull if only_choice else verdict)(game, settings, platform, device_name, primary)

    if state == "linked":                                   # 16.0
        return Said("linked", f"Nothing was changed: {details['why']}.")

    state = waits_by_date(device_name, name, state, details)

    if only_choice and state not in ("conflict", "uptodate"):
        return CHANGED

    if state == "uptodate":
        set_base(device_name, name, details["remote_digest"])
        note_conflict(device_name, name, None)              # 15.8.1: nothing left to choose
        renew_local_backup(game, settings, platform, device_name, read_meta(details["game_folder"]))      # 15.9.0: or Sync sends that one
        return Said("same", "This device already has the same save as the NAS.")

    if state == "local_ahead":
        return Said("newer_here", "This device's save is the newer one - nothing fetched (Sync all or a backup sends it).")

    if state == "nocloud":
        return Said("nothing", "There is no backup of this game on the NAS yet.")

    if state == "nopath":
        return Said("nopath", "This game has no save path on this device.")

    if state == "busy":
        return Said("busy", "The other device is uploading this game right now - try again in a moment.")

    if state == "conflict":
        pick = choose(game, details) if choose else None

        if pick == "mine":
            set_base(device_name, name, details["remote_digest"])
            plog.info("PULLNOW  %s: both changed - this device's save kept", name)
            noted = keep_this_save(game, settings, platform, device_name)                   # 14.8.20 (was: forgotten)
            settle_linked(game, "mine", settings, platform, device_name)                    # 16.0
            return kept_text(noted, "It is sent to the NAS at the next backup or Sync all.")

        if pick != "nas" and details.get("further"):        # 15.9.1
            if name not in waiting_conflicts(device_name):
                note_conflict(device_name, name, details["further"])

            return Said("waits", f"This device's save is newer, but it was {details['further']}. Nothing was changed: it waits for your choice.")

        if pick != "nas":
            return Said("both", f"Both devices changed this save - nothing was changed (this device and {details['device']}).")

    ok = do_pull(game, settings, platform, device_name, details)
    plog.info("PULLNOW  %s: %s", name, "fetched" if ok else "could not fetch")

    if ok:
        note_conflict(device_name, name, None)                                              # 14.8.12

        if state == "conflict":
            note_event(device_name, "chosen", name, by=details.get("device") or "another device")      # 16.0
            settle_linked(game, "nas", settings, platform, device_name)                     # 16.0

    return (Said("fetched", f"Fetched the save from {details['device']}. The save you had is in Versions (game menu 9 undoes it).") if ok
            else Said("failed", "Could not fetch it (see the log) - your save is unchanged."))


def conflict_text(game, details, device_name):
    return (f"{shown_name(game)}: this device ({device_name}) newest file {format_time(details.get('local_newest'))}, "
            f"{len(details.get('local_files', {}))} file(s)   |   {details.get('device')} newest file "
            f"{format_time(details.get('remote_newest'))}, {len(details.get('remote_files', {}))} file(s)"
            + (f"\n  This device's save was {details['further']}." if details.get("further") else ""))      # 15.9.1


MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def day_text(when):
    """15.9.1: a moment as '20 Dec 18:02', with the year when it is not this year's."""
    moment = datetime.fromtimestamp(when)
    return f"{moment.day} {MONTHS[moment.month - 1]} {'' if moment.year == datetime.now().year else str(moment.year) + ' '}{moment:%H:%M}"


def apart_text(seconds):
    """15.9.1: '15 hours' for the time between two saves."""
    minutes = int(abs(seconds) // 60)
    number, word = (minutes, "minute") if minutes < 90 else (round(minutes / 60), "hour") if minutes < 48 * 60 else (round(minutes / 1440), "day")
    return "less than a minute" if not number else f"{number} {word}{'' if number == 1 else 's'}"


def record_time(record, key):
    """15.9.1: a date in a record (meta.json) in seconds, or None."""
    try:
        return datetime.fromisoformat(str(record[key])).timestamp()
    except (KeyError, ValueError, OSError):
        return None


COMMON_SAVES = {}                                           # 15.9.1: what last_common_save found in this run


def last_common_save(name, settings, platform, device_name):
    """
    15.9.1: when the save was made that this device last had in common with the NAS, or None when no copy of it is here to prove it. The
    fingerprint of that save is in State/<device>.json; the local backup or one of its versions still holds it. Reads at most 64 MB, only here.
    """
    base, fallback = get_base(device_name, name), get_roots(settings, platform)[1]

    if not base or not fallback:
        return None

    folder = game_dir(fallback, name)
    record = read_meta(folder)
    key = (str(folder), base, record.get("last_backup"))

    if key in COMMON_SAVES:
        return COMMON_SAVES[key]

    found, room = record_time(record, "newest_save_time") if base in (record.get("digest"), record.get("part_of")) else None, 64 * 1024 * 1024

    try:
        kept = [v for v in (folder / "Versions").iterdir() if v.is_dir() and not v.name.endswith(".partial")] if found is None else []

        for version in sorted(kept, key=version_time, reverse=True)[:25]:
            files = {k: v for k, v in list_files(version, [], []).items() if k != PIN_FILE}
            room -= sum(path.stat().st_size for path in files.values())

            if room < 0:
                break

            if files and folder_digest(files) == base:
                found = max(path.stat().st_mtime for path in files.values())
                break
    except OSError:
        pass

    COMMON_SAVES[key] = found
    return found


def two_sides(game, settings, platform, device_name, details=None, primary=None):
    """
    15.9.1 (TODO 292): (when the save here was made, when the one on the NAS, which device made that). Each is None when no file or record
    says it. details: what the question already knows; primary: the NAS folder when it answers and there are no details.
    """
    if details is None:
        save_set = get_save_set(newest_switch_copy(game, platform), settings, platform)
        files = save_set.files(game.get("Include", []), list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))) if save_set else {}
        here = max((path.stat().st_mtime for path in files.values()), default=None)
        meta = read_meta(game_dir(primary, game["Name"])) if primary else {}
    else:
        here, meta = details.get("local_newest"), read_meta(details["game_folder"]) if details.get("game_folder") else {}

    return here, record_time(meta, "newest_save_time") or record_time(meta, "last_backup"), meta.get("last_device")


def conflict_why(game, settings, platform, device_name, details=None, primary=None):
    """
    15.9.1 (TODO 292): why a save waits for your choice, in one text: "Both changed since the last common save (14 Dec 10:12): PC (this device)
    20 Dec 18:02, Deck 21 Dec 09:14, 15 hours later." Only what files and records say; what is not known is left out.
    """
    name = game["Name"]

    try:
        entry = load_conflicts(device_name).get(name) or {}
        why = str(entry.get("why", ""))
        here, there, other = two_sides(game, settings, platform, device_name, details, primary)
        common, rest = last_common_save(name, settings, platform, device_name), why.partition(": ")[2]
        both = False

        if NEW_PLACE in why:                                # 15.9.23
            text = "The save here is " + NEW_PLACE
        elif SHRUNK in why:                                 # 16.0
            shared = primary or details and details.get("game_folder") and Path(details["game_folder"]).parent
            before = from_before(game, settings, platform, device_name, read_meta(game_dir(shared, name)).get("digest")) if shared else None
            text = (f"Not sent: this save {holds_less(entry).replace('than before', 'than the last backup')}"
                    + (f". The one from before is version {entry['kept']} on this device" if entry.get("kept") else "")
                    + (", and it is not on the NAS: the copy there is another one, mostly older" if before else ""))
        elif OLDER_THAN_SHARED in why or (details or {}).get("behind"):
            text = "The save here is an older one than the shared copy"
        elif ADDED_HERE in why:                             # 16.0
            text = "You added this game here, and the NAS had a save of it already"
        elif RESTORED_HERE in why:
            text = "This save was put back here and not chosen for the other devices yet"
        elif PLACE_CAME_BACK in why:
            text = "The save here is " + PLACE_CAME_BACK
        elif why == CHOSEN_BEFORE:
            text = "Changed on another device after you chose the save of this one"
        elif why.startswith("laid out differently") and rest:
            text = "Not sent: the save here " + ("is " if rest.startswith("laid out") else "") + rest
        elif common:
            text, both = f"Both changed since the last common save ({day_text(common)})", True
        elif get_base(device_name, name):
            text = "Both changed since the last sync (its date is not on record)"
        else:
            text = "No save they had in common is on record"

        sides = [f"{device_name} (this device) {day_text(here)}"] if here else []
        sides += [f"{other or 'the NAS copy'} {day_text(there)}"] if there else []

        if here and there:
            sides.append(apart_text(there - here) + (" later" if there - here >= 60 else " earlier" if here - there >= 60 else " apart"))

        text += (": " + ", ".join(sides) if sides else "") + "."
        text += f" The last common save is from {day_text(common)}." if common and not both and why != CHOSEN_BEFORE else ""
        since = [int(length) for start, length in load_playtime(device_name).get(name, {}).get("sessions", [])
                 if common and (record_time({"start": start}, "start") or 0) > common]

        if since:                                           # the notes keep the newest 30
            text += (f" Played here {len(since)}{'+' if len(since) >= 30 else ''} time{'' if len(since) == 1 else 's'} since then, "
                     f"{human_duration(sum(since))}.")

        return text
    except Exception as error:                              # it only explains: it never stops a choice
        plog.info("COMPARE  %s: why it waits is not shown (%s: %s)", name, error.__class__.__name__, error)
        return ""


def why_lines(text, width=80):
    """15.9.1: conflict_why as lines for the screen (gaming mode's FULL MENU cuts what is wider than 83)."""
    import textwrap
    return textwrap.wrap(text, width, initial_indent="  ", subsequent_indent="  ")


def big_screen_size():
    """14.8.9: (columns, rows) of a real screen, or None when the output is not a screen (tests, a log)."""
    try:
        if not sys.stdout.isatty():
            return None
        size = shutil.get_terminal_size((80, 24))
        return size.columns, size.lines
    except (OSError, ValueError, AttributeError):
        return None


def big_clear():
    """14.8.9: clears the screen so each gaming-mode screen replaces the last instead of piling up below it."""
    if BIG_STATE.get("painting"):                           # 15.3.1: big_choose draws over the old screen in one go
        return

    if big_screen_size() is None:
        print("\n" * 2)
        return

    if os.name == "nt" and not BIG_STATE.get("vt"):
        os.system("")                                       # switches on screen codes in the Windows console
        BIG_STATE["vt"] = True

    sys.stdout.write("\x1b[2J\x1b[3J\x1b[H")
    sys.stdout.flush()


BIG_STATE = {}


def big_frame(draw, size):
    """15.3.1: runs draw() (which prints one gaming-mode screen) into memory, then shows it in one go (big_paint).
    Not a screen (size None: a log, a test): printed as before."""
    if size is None:
        draw()
        return

    screen, real_out = io.StringIO(), sys.stdout
    BIG_STATE["painting"], sys.stdout = True, screen

    try:
        draw()
    finally:
        BIG_STATE["painting"], sys.stdout = False, real_out

    big_paint(screen.getvalue())


def big_paint(text):
    """
    15.3.1: one gaming-mode screen written in one go over the last one: to the top, each line ends by blanking the rest of
    its old line, then everything below is blanked. Nothing is wiped first, so the window never shows an empty screen
    between two key presses (the flicker in Steam's Big Picture mode on Windows).
    """
    if os.name == "nt" and not BIG_STATE.get("vt"):
        os.system("")                                       # switches on screen codes in the Windows console
        BIG_STATE["vt"] = True

    body = "\x1b[K\n".join(text.rstrip("\n").split("\n"))
    sys.stdout.write("\x1b[?25l\x1b[H" + body + "\x1b[K\x1b[J\x1b[?25h")
    sys.stdout.flush()


def big_header(title, note=""):
    big_clear()
    print("  " + "=" * 56)
    print(f"   {title}")
    print("  " + "=" * 56)

    if note:
        print(f"   {note}")

    print()


def big_cut(text, room):
    """14.8.16: text cut to `room` characters (a line that wraps pushes the menu off the screen)."""
    text = str(text)
    return text if room is None or len(text) <= room else text[:max(1, room - 3)] + "..."


def big_choose(title, lines, next_key, note="", start=0):
    """
    One screen of big lines; returns the chosen line number, or None for back. Used by every gaming-mode screen.
    14.8.9: redrawn in place; a list longer than the screen shows the part around the choice. 14.8.16: nothing is
    ever wider than the window (the note is wrapped, long lines are cut), so a menu that fits never scrolls.
    Tests may send "pick:<text>" as a key: the first line holding that text is chosen.
    """
    import textwrap
    position = start if 0 <= start < len(lines) else 0

    while True:
        size = big_screen_size()
        BIG_STATE["drawn"] = size
        width = size[0] - 1 if size else None

        if isinstance(note, list):                          # 15.4.0: printed lines as they are, then the question, whole
            asked = textwrap.wrap(note[-1], max(20, width - 4))[:4] if size else note[-1:]
            notes = ([big_cut(line, width - 4) for line in note[:-1]][-max(1, size[1] - 18):] if size else note[:-1]) + asked
        else:
            notes = (textwrap.wrap(note, max(20, width - 4))[:3] if size else [note]) if note else []

        big_frame(lambda: big_choose_draw(title, lines, notes, size, width, position), size)

        room = size[1] - 6 - (len(notes) + 1 if notes else 0) if size else 0
        gap = 2 if not size or len(lines) * 2 <= room else 1
        shown = len(lines) if not size or len(lines) * gap <= room else max(3, room - 2)
        key = next_key()

        if key == "up":
            position = (position - 1) % len(lines)
        elif key == "down":
            position = (position + 1) % len(lines)
        elif key == "left":
            position = max(0, position - shown)
        elif key == "right":
            position = min(len(lines) - 1, position + shown)
        elif key == "back":
            return None
        elif key == "select":
            return position
        elif str(key).startswith("pick:"):
            wanted = key[5:].lower()
            found = next((n for n, line in enumerate(lines) if wanted in str(line).lower()), None)

            if found is None:
                raise LookupError(f"no line with '{key[5:]}' on the screen '{title}': {lines}")

            return found


def big_choose_draw(title, lines, notes, size, width, position):
    """15.3.1: prints one big_choose screen (split out so it can be drawn into a buffer first)."""
    big_header(big_cut(title, width and width - 4))

    for line in notes:
        print(f"   {line}")

    if notes:
        print()

    room = size[1] - 6 - (len(notes) + 1 if notes else 0) if size else 0
    gap = 2 if not size or len(lines) * 2 <= room else 1     # no blank lines when they would not fit
    shown = len(lines) if not size or len(lines) * gap <= room else max(3, room - 2)
    first = min(max(0, position - shown // 2), max(0, len(lines) - shown))

    if first > 0:
        print("   ... more above ...")

    for number in range(first, min(len(lines), first + shown)):
        print(f"   {'>>>' if number == position else '   '}  {big_cut(lines[number], width and width - 9)}")

        if gap == 2:
            print()

    if first + shown < len(lines):
        print(f"   ... more below ({position + 1} of {len(lines)}) ...")

    more = "   Left / right: a page" if shown < len(lines) else ""
    print(big_cut(f"   D-pad / arrows: move      A / Enter: choose      B / Esc: back{more}", width))


def letter_groups(games, most=18):
    """14.8.16: games A-Z in groups of at most `most`: [("A - C  (17)", [...]), ...] so a list fits one screen."""
    by_letter = {}

    for game in sorted(games, key=lambda g: g["Name"].lower()):
        letter = game["Name"][:1].upper()
        by_letter.setdefault(letter if letter.isalpha() else "#", []).append(game)

    groups, letters, held = [], [], []

    def close():
        if held:
            name = letters[0] if len(letters) == 1 else f"{letters[0]} - {letters[-1]}"
            groups.append((f"{name}   ({len(held)})", list(held)))
            letters.clear()
            held.clear()

    for letter in sorted(by_letter, key=lambda l: (l != "#", l)):
        found = by_letter[letter]

        if len(held) + len(found) > most:
            close()

        if len(found) > most:
            parts = [found[i:i + most] for i in range(0, len(found), most)]
            groups += [(f"{letter}   {n} of {len(parts)}: {part[0]['Name'][:24]} ...   ({len(part)})", part)
                       for n, part in enumerate(parts, start=1)]
            continue

        letters.append(letter)
        held += found

    close()
    return groups


SETTING_STEPS = {"BackupIntervalMinutes": [0, 5, 10, 15, 30, 60], "VersionCount": [10, 25, 50, 100, 200],
                 "VersionThinAfterDays": [0, 14, 30, 60, 90], "VersionDays": [0, 7, 14, 30, 60, 90], "NasPushSeconds": [10, 25, 40, 60],
                 "SlowNasSeconds": [10, 20, 40, 60], "NasReachableSeconds": [3, 5, 8, 15],
                 "WaitAfterGameExitSeconds": [0, 5, 10, 20], "StaleBackupDays": [7, 14, 30, 60],
                 "ProgressAfterSeconds": [1, 2, 5, 10], "KeepLogDays": [0, 31, 90, 180, 365],
                 "GamingTextSize": [0, 8, 10, 12, 14, 16, 18, 20]}


def setting_default(note):
    """14.8.16: the default a Settings line names in its own note ("default 25", "default on"), or None."""
    found = re.search(r"default (\d+ days?\b|\w+)", note)      # 16.0: "1 day" is one of the choices of a line

    if not found:
        return None

    word = found.group(1)
    return {"on": True, "off": False}.get(word.lower(), int(word) if word.isdigit() else word)


class _BigCapture:
    """14.8.9: stands in for the screen while a gaming-mode action runs: shows everything and keeps a copy."""

    def __init__(self, stream):
        self.stream = stream
        self.parts = []

    def write(self, text):
        self.parts.append(text)
        return self.stream.write(text)

    def text(self):
        return "".join(self.parts).replace("\r", "\n")

    def fresh(self):
        """15.4.0: what was printed since the last call."""
        new, self.parts = "".join(self.parts), []
        return new

    def __getattr__(self, name):
        return getattr(self.stream, name)


class _BigHold(_BigCapture):
    """
    15.4.0: the screen while a normal menu runs in gaming mode. What it prints is held back for half a second: a menu asks its
    question long before that and is then drawn as lines, so its text never flashes by. Real work that takes longer is shown.
    """
    WAIT = 0.5

    def __init__(self, stream, label):
        super().__init__(stream)
        self.label, self.held, self.timer, self.lock = label, None, None, threading.Lock()

    def hold(self):
        self.drop()

        if big_screen_size():
            self.held, self.timer = [], threading.Timer(self.WAIT, self.release)
            self.timer.daemon = True
            self.timer.start()

    def release(self):
        with self.lock:
            if self.held is not None:
                bar = "  " + "=" * 56
                self.stream.write(f"\x1b[2J\x1b[H{bar}\n   {self.label} ...\n{bar}\n\n" + "".join(self.held))
                self.stream.flush()
                self.held = None

    def drop(self):
        with self.lock:
            self.held = None

            if self.timer:
                self.timer.cancel()
                self.timer = None

    def write(self, text):
        with self.lock:
            self.parts.append(text)

            if self.held is None:
                return self.stream.write(text)

            self.held.append(text)
            return len(text)


BIG_SUMMARY_WORDS = ("SUMMARY", "Problems", "WARNING", "ERROR", "FAILED", "CONFLICT", "BOTH CHANGED", "GONE HERE",
                     "not reachable", "Fetched", "fetched", "sent", "Done:", "Result", "PASS", "FAIL", "is now", "Nothing",
                     "runs ", "Kept", "restored", "put back", "Not enough room")


def big_summary(text, result=None):
    """14.8.9: up to 10 short lines that say what happened (problem lines first), from an action's output."""
    lines, seen = [], set()

    for line in text.splitlines():
        line = line.strip()

        if line and line not in seen and any(word in line for word in BIG_SUMMARY_WORDS):
            seen.add(line)
            lines.append(line if len(line) <= 160 else line[:156].rsplit(" ", 1)[0] + " ...")      # 16.0: two lines on the screen, and never cut in a word

    problems = [l for l in lines if any(w in l for w in ("WARNING", "ERROR", "FAILED", "CONFLICT", "FAIL ", "not reachable"))]
    rest = [l for l in lines if l not in problems]
    picked = (problems[:5] + rest[-(10 - min(5, len(problems))):])[:10]

    if isinstance(result, int) and not isinstance(result, bool):
        choice = any(w in l for l in problems for w in ("CONFLICT", "BOTH CHANGED"))      # 14.8.16
        picked.append("Finished with problems (see below)." if result else
                      "Finished - a save needs your choice: NEEDS YOU on the first screen." if choice else "Finished without problems.")

    return picked or ["Finished."]


def romm_links():
    """14.8.9: the names of the games linked to RomM on this device (empty if RomM is not set up)."""
    try:
        with open(SCRIPT_DIR / "RomM.json", "r", encoding="utf-8") as f:
            return set(json.load(f).get("links", {}))
    except (OSError, ValueError, AttributeError):
        return set()


NOT_WHOLE = ("That copy is not whole: an upload to it stopped halfway, or it cannot be read now. Nothing was changed. The next backup of the device "
             "that sent it makes it whole; until then keep this device's save or take an older version.")


def restore_version(game, version_path, config, platform):
    """
    14.8.9: puts one kept version back (gaming mode). Your save is kept first as a Pre-restore snapshot, exactly as a
    restore from the desktop menu does; a restore that would not fit is refused.
    """
    settings = config.get("Settings", {})
    device_name = get_device_name(settings, platform)
    save_set = get_save_set(game, settings, platform)

    if not save_set:
        return Said("nopath", "This game has no save path on this device.")

    include = game.get("Include", [])
    exclude = list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))
    seen = upload_state(Path(version_path).parent) if Path(version_path).name == "Current" else None      # 16.0
    # 15.9.32: by the rules, as cmd_restore does: a Pre-restore version may hold files that they leave out, which belong to the device they came from
    restore_files = in_its_places(game, {k: v for k, v in list_files(Path(version_path), include, exclude).items() if k != PIN_FILE})
    current_files = save_set.files(include, exclude)

    if not restore_files:
        return Said("failed", "That version holds no files - nothing was changed.")

    if Path(version_path).name == "Current" and not nas_copy_complete(Path(version_path).parent, restore_files):       # 15.9.5
        return Said("failed", NOT_WHOLE)

    changes = (describe_fetch(restore_files, current_files, version_path, game, save_set, settings, platform) if Path(version_path).name == "Current" else      # 15.9.0
               describe_restore(restore_files, current_files))
    copied = apply_restore(game, settings, platform, device_name, save_set, restore_files, current_files, changes, True, by_hand=True, seen=seen)
    plog.info("BIGMENU  restored %s from %s: %s", game["Name"], Path(version_path).name, copied)
    return (Said("failed", "Nothing was changed.") if copied is None else
            Said("restored", f"Done: {copied} file(s) restored. Your save from before is kept (UNDO THE LAST RESTORE puts it back)."))


class BigLeave(KeyboardInterrupt):
    """15.4.0: B on a question where Enter would DO something: leaves the whole action, as Ctrl+C does in the normal menu."""


def big_pager(title, summary, text, next_key):
    """A page to read. summary: shown first, D-pad down reads everything; None = the text at once (15.4.0). A / B goes on."""
    import textwrap

    if big_screen_size() is None:                           # not a screen: print it once (tests, logs)
        print("\n   " + "\n   ".join(["SUMMARY:"] + ["  " + line for line in summary] if summary is not None else text.splitlines()))
        print("\n   Done.\n\n   A / Enter: back to the menu")

        while next_key() not in ("select", "back"):
            pass

        return

    top, reading, paused = 0, summary is None, _ProgramLogTee.paused
    _ProgramLogTee.paused = True                            # 14.8.16: reading a page again is not a new problem

    try:
        while True:
            size = big_screen_size() or (80, 24)
            BIG_STATE["drawn"] = size
            width, height = max(20, size[0] - 5), max(5, size[1] - 6)
            lines = []

            for line in (text.splitlines() if reading else ["SUMMARY:", ""] + list(summary)):
                lines += textwrap.wrap(line, width, replace_whitespace=False, drop_whitespace=False) or [""]

            last = max(0, len(lines) - height)
            top = min(top, last)

            def draw():
                big_header(big_cut(title, width))

                for line in lines[top:top + height]:
                    print("   " + line)

                foot = (f"Up / down: read ({min(len(lines), top + height)} of {len(lines)})   A / B: back" if reading
                        else "A / B: back      Down: read everything")
                print(big_cut(f"   {foot}", width))

            big_frame(draw, size)                           # 15.3.1: in one go, no flicker
            key = next_key()

            if key in ("down", "right"):
                top = 0 if not reading else min(last, top + height - 1)
                reading = True
            elif key in ("up", "left"):
                reading = summary is None or (reading and top > 0)
                top = max(0, top - height + 1)
            elif key in ("select", "back"):
                return
    finally:
        _ProgramLogTee.paused = paused


BIG_KEYS = [list("1234567890"), list("qwertyuiop"), list("asdfghjkl'"), list("zxcvbnm,.-"), list(":/\\_@&!()+"),
            ["SHIFT", "SPACE", "DELETE", "CLEAR", "DONE", "CANCEL"]]


def big_type(title, question, next_key, start="", above=()):
    """
    15.4.0: an on-screen keyboard: D-pad to move, A types the letter, B deletes the last one (nothing typed = cancel). A real
    keyboard types too (Enter = done, Esc = cancel). Returns the text, or None when cancelled. Tests may send "type:<text>".
    """
    import textwrap
    text, shift, row, col = str(start or ""), False, 1, 0
    BIG_STATE["typing"] = True                              # _key_reader then sends letters instead of menu moves

    try:
        while True:
            size = big_screen_size()
            BIG_STATE["drawn"] = size
            width = (size[0] - 1) if size else None

            def draw():
                big_header(big_cut(title, width and width - 4))
                asked = textwrap.wrap(question, max(20, width - 4))[:4] if size else [question]

                for line in [l for l in above if l.strip()][-max(1, size[1] - 22):] if size else above:
                    print(big_cut(f"   {line}", width))

                for line in asked:
                    print(f"   {line}")

                shown = text if not width or len(text) <= width - 8 else "..." + text[-(width - 12):]
                print(f"\n   > {shown}_\n")

                for r, keys in enumerate(BIG_KEYS):
                    cells = [(k.upper() if shift and len(k) == 1 else k) for k in keys]
                    print("   " + "".join(f"[{c}]" if (r, n) == (row, col) else f" {c} " for n, c in enumerate(cells)))

                print()
                print(big_cut("   D-pad: move    A: type it    B: delete (empty: cancel)    a real keyboard works too", width))

            big_frame(draw, size)
            key = str(next_key())

            if key.startswith("type:"):
                return key[5:]

            if key.startswith("char:"):
                text += key[5:]
            elif key == "enter":
                return text
            elif key == "escape":
                return None
            elif key in ("erase", "back"):
                if not text:
                    return None

                text = text[:-1]
            elif key in ("up", "down"):
                old, row = len(BIG_KEYS[row]), (row + (1 if key == "down" else -1)) % len(BIG_KEYS)
                col = min(len(BIG_KEYS[row]) - 1, col * len(BIG_KEYS[row]) // old)
            elif key in ("left", "right"):
                col = (col + (1 if key == "right" else -1)) % len(BIG_KEYS[row])
            elif key == "select" or key.startswith("pick:"):
                pressed = key[5:] if key.startswith("pick:") else BIG_KEYS[row][col]

                if pressed == "DONE":
                    return text

                if pressed == "CANCEL":
                    return None

                if pressed == "SHIFT":
                    shift = not shift
                elif pressed == "SPACE":
                    text += " "
                elif pressed == "DELETE":
                    text = text[:-1]
                elif pressed == "CLEAR":
                    text = ""
                else:
                    text += pressed.upper() if shift else pressed
    finally:
        BIG_STATE["typing"] = False


def big_plain(raw):
    """15.4.0: printed text without screen codes; of a progress line only what stood there last."""
    raw = re.sub(r"\x1b\][^\x07]*\x07|\x1b\[[0-9;?]*[A-Za-z]", "", raw).replace("\r\n", "\n")
    return re.sub(r"[^\n]*\r", "", raw)


SAFE_ENTER = re.compile(r"cancel|skip|back|later|finish|leave|none|nothing|decide|as they are|as it is|\bno\b", re.I)
BACK_WORDS = re.compile(r"^\W*(cancel|back|quit|none|no\b|nothing|leave|decide later)", re.I)
TEXT_QUESTIONS = re.compile(r"^(game name|name of|category|label|folder|save folder|part of|program name|path of|new value|type part"
                            r"|romm address|pairing|watch for|check only)", re.I)


def read_question(prompt, text):
    """
    15.4.0: makes a typed question answerable with a controller. prompt: what ask() shows; text: what was printed since the last
    question. Returns {"read": only Enter is wanted, "title", "lines": the printed text without its choices, "options": [(what to
    answer, line)], "many": several numbers may be chosen, "typing": other text is possible too, "direct": only text is wanted,
    "start": the line to start on, "back": what B answers, or None = leave the action (Enter would do something and there is no
    "cancel")}. Anything it does not understand can still be typed.
    """
    prompt = " ".join(str(prompt).split())
    low, printed = prompt.lower(), text.splitlines()
    lines, options, letters, headed, typable = [], {}, [], "", False

    for number, line in enumerate(printed):
        bare = line.strip()

        if len(bare) > 3 and not bare.strip("=-"):          # a ruler; the line between two of ==== is the title
            if bare[0] == "=" and number >= 2 and printed[number - 2].strip().startswith("==="):
                headed = printed[number - 1].strip()
                lines = [l for l in lines if l.strip() != headed]

            continue

        choice = re.match(r"^\s{0,6}(\d{1,3})(?:[.)]\s+|\s{2,})(\S.*)$", line)
        head = re.match(r"^\s*[A-Z][A-Za-z ]+?\s*:\s+(?=[A-Z?]\s)(.*)$", line)      # "Checks    : D Dashboard   K Health check"

        if (choice or re.match(r"^\s{1,4}[A-Z?]\s{2,}\S", line)) and lines and re.fullmatch(r"[A-Z][A-Za-z0-9 ]{1,24}", lines[-1].strip()):
            lines.pop()                                     # the heading of a group of choices ("Every day", "Pinned")

        if choice:
            if choice.group(1) == "1" and "1" in options:   # a new list: the one before it was only to read
                options = {}

            what, *more = re.split(r"\s{4,}(?=[a-z]  \S)", choice.group(2))
            options[choice.group(1)] = " ".join(what.split())
            letters += [(extra[0], extra[3:]) for extra in more]                     # "0  no, leave it alone      s  search"
        elif head and all(re.match(r"^[A-Z?]\s+\S", piece) for piece in re.split(r"\s{3,}", head.group(1).strip())):
            letters += [(piece[0].lower(), piece[1:].strip()) for piece in re.split(r"\s{3,}", head.group(1).strip())]
        elif re.match(r"^\s{1,4}[A-Z?]\s{2,}\S", line):     # "  Q  Quit"
            letters.append((bare[0].lower(), bare[1:].strip()))
        elif re.match(r"^\s*n next page", line):            # the pages of a game list
            pieces = re.split(r"\s{3,}", bare)
            letters += [(piece[0], piece[2:]) for piece in pieces if re.match(r"^\w \w", piece)]
            typable = True
        elif options and re.match(r"^\s{6,}\S", line) and not bare.startswith("("):
            options[list(options)[-1]] += "   " + " ".join(bare.split())             # the second line of a choice
        else:
            lines.append(line.rstrip())

    while lines and not lines[-1].strip():
        lines.pop()

    while lines and not lines[0].strip():
        lines.pop(0)

    found = {"read": False, "title": headed, "lines": lines, "options": [], "many": False, "typing": False, "direct": False, "start": 0, "back": ""}
    everything = [line.rstrip() for line in printed if line.strip().strip("=-")]
    yes_no = re.search(r"\[(y)/(n)\]", prompt, re.I)

    if yes_no:
        return dict(found, options=[("y", "YES"), ("n", "NO")], start=0 if yes_no.group(1) == "Y" else 1, back="n", lines=everything)

    if "type yes" in low:
        return dict(found, options=[("YES", "YES, DO IT"), ("", "NO, CANCEL")], start=1, lines=everything)

    said = {}                                               # "N = use the other one   M = keep mine   Enter = decide later"

    for key, what in re.findall(r"(?<![\w'])(Enter|[A-Z]|\d) = (.+?)(?=\s(?:Enter|numbers|[A-Z]|\d) = |\)|:$|$)", prompt):
        said["" if key == "Enter" else key if key.isdigit() else key.lower()] = what.strip(" ,.(:")

    for match in re.finditer(r"press enter to ([^:,]+)", prompt, re.I):
        said.setdefault("", match.group(1).strip(" ."))

    for match in re.finditer(r"type ([A-Z]) to ([^:]+)", prompt):
        said.setdefault(match.group(1).lower(), match.group(2).strip())

    if "press enter" in low and not (set(said) - {""}) and "type" not in low:
        return dict(found, read=True, lines=printed)

    text_wanted = bool(TEXT_QUESTIONS.search(prompt))
    rows = [] if text_wanted else list(options.items()) + [(k, w) for k, w in letters if k not in options]
    rows += [(key, what) for key, what in said.items() if key and key not in dict(rows)]

    if len(letters) > 8:                                    # the main menu: what it can do first, then its pinned and recent games
        rows.sort(key=lambda row: row[0].isdigit())

    found["many"] = not text_wanted and bool(options) and bool(re.search(r"numbers|comma", low))
    found["typing"] = not rows or text_wanted or typable or bool(re.search(r"\btype|words|path", low))
    found["direct"] = found["typing"] and not rows

    if "" in said:
        rows.append(("", said[""]))

    leave = next((key for key, what in rows if key in ("0", "q", "") and BACK_WORDS.search(what)), None)
    found["back"] = leave if leave is not None else "" if "" not in said or SAFE_ENTER.search(said[""]) else None
    found["options"] = rows
    return found


def big_ask(prompt, text, next_key, label):
    """15.4.0: answers one ask() of the normal menus with the controller: lines to choose, a page to read, or the keyboard."""
    text = big_plain(text)
    question = read_question(prompt, text)
    title, short = (question["title"] or label).upper(), " ".join(str(prompt).split())

    if question["read"]:
        if text.strip():
            big_pager(title, None, text.strip("\n"), next_key)

        return ""

    def leave():
        if question["back"] is None:
            raise BigLeave()

        return question["back"]

    if question["direct"]:
        answer = big_type(title, short, next_key, above=question["lines"])
        return answer if answer is not None else leave()

    places = BIG_STATE.setdefault("places", {})             # a menu that comes back stands where you left it
    marked, place = [], question["start"]

    if len(question["options"]) > 3 and not question["many"]:
        place = next((n for n, (_, what) in enumerate(question["options"]) if what == places.get(title)), place)


    while True:
        rows = question["options"]
        lines, answers = [], []

        if question["many"]:                                # [x] in front of each chosen number; the first line goes on
            enter = dict(rows).get("", "none")
            lines.append(f"GO ON with {len(marked)} chosen" if marked else f"GO ON, none chosen  ({enter})")
            answers.append(("go", None))

            for key, what in rows:
                if key.isdigit():
                    lines.append(f"[{'x' if key in marked else ' '}] {what}")
                    answers.append(("mark", key))

            rows = [(key, what) for key, what in rows if key and not key.isdigit()]

        for key, what in rows:
            lines.append(what[:1].upper() + what[1:])
            answers.append(("answer", key))

        if question["typing"]:
            lines.append("TYPE IT ...")
            answers.append(("type", None))

        shown = [line for line in question["lines"] if line.strip()]

        if len(shown) > 8:
            lines.append(f"READ EVERYTHING ABOVE  ({len(shown)} lines)")
            answers.append(("read", None))

        picked = big_choose(title, lines, next_key, shown[-8:] + [short], place)

        if picked is None:
            return leave()

        place, (what, key) = picked, answers[picked]

        if what == "answer":
            places[title] = dict(question["options"])[key]

        if what == "go":
            return ("," if "comma" in short.lower() else " ").join(marked)

        if what == "answer":
            return key

        if what == "mark":
            marked.remove(key) if key in marked else marked.append(key)
        elif what == "read":
            big_pager(title, None, "\n".join(question["lines"]), next_key)
        else:
            answer = big_type(title, short, next_key)

            if answer is not None:
                return answer


def big_pause(seconds):
    """15.4.0: time.sleep, but in gaming mode three quick presses of B stop the waiting, as Ctrl+C does in the normal menu (three:
    a single B may belong to Steam or to the game, which the controller reader cannot tell apart)."""
    pressed, until, backs = BIG_STATE.get("pressed"), time.time() + seconds, []

    if not pressed:
        time.sleep(seconds)
        return

    while time.time() < until:
        if pressed() == "back":
            backs = [t for t in backs if time.time() - t < 3] + [time.time()]

            if len(backs) >= 3:
                raise KeyboardInterrupt

            continue

        time.sleep(0.1)


def big_menu(config, platform, keys=None):
    """
    The gaming-mode menu: big lines, moved with the D-pad (or arrows / W S), A or Enter to choose, B or Esc to go
    back. 14.8.16: a short first screen with folders, so every screen fits the window (16.0: GAMES, BACK UP AND RESTORE,
    CHECKS, SETTINGS and MORE, which holds ROMM, MORE TOOLS, SET UP, PROGRAM and FULL MENU). 15.4.0: MORE TOOLS, SET UP and FULL MENU run the normal menus: their questions become lines to
    choose (big_ask), and only what needs text opens the on-screen keyboard (big_type). keys: an iterator of "up" / "down" /
    "left" / "right" / "select" / "back" / "pick:<text>" / "type:<text>" (tests).
    """
    import queue as queue_module
    import textwrap

    settings = config.get("Settings", {})
    device_name = get_device_name(settings, platform)
    events = queue_module.Queue()
    stop = threading.Event()

    if keys is None:
        for reader in (_key_reader, _pad_reader):
            threading.Thread(target=reader, args=(events, stop), daemon=True).start()

        def next_key():
            while True:
                try:
                    return events.get(timeout=0.4)
                except queue_module.Empty:
                    if big_screen_size() != BIG_STATE.get("drawn"):       # 14.8.16: the window changed size
                        return "redraw"

        def pressed():
            """15.4.0: a key that was pressed while something runs, or None."""
            try:
                return events.get_nowait()
            except queue_module.Empty:
                return None

        def flush():
            """15.4.0: forgets the keys pressed while something ran (a game was played meanwhile ...)."""
            while pressed() is not None:
                pass
    else:
        keys = iter(keys)

        def next_key():
            return next(keys, "back")

        pressed, flush = next_key, lambda: None

    blank = dict(game=None, skip=[], platform=None, dry_run=False, force_nas=False)
    NS = argparse.Namespace

    def confirm(question):
        return big_choose(question, ["YES", "NO"], next_key, start=1) == 0

    def pager(title, summary, text):
        big_pager(title, summary, text, next_key)

    def pad(label, action):
        """15.4.0: runs something of the normal menus here: every question it asks is answered with the controller (big_ask)."""
        plog.info("BIGMENU  %s", label)
        catch, state = _BigHold(sys.stdout, label), "ok"
        BIG_STATE["places"] = {}
        catch.hold()
        sys.stdout = catch

        def answer(prompt):
            paused, _ProgramLogTee.paused = _ProgramLogTee.paused, True
            catch.drop()
            sys.stdout = catch.stream

            try:
                flush()
                return big_ask(prompt, catch.fresh(), next_key, label)
            finally:
                catch.hold()
                sys.stdout, _ProgramLogTee.paused = catch, paused

        BIG_STATE["ask"], BIG_STATE["pressed"] = answer, pressed

        try:
            result = action()

            if isinstance(result, str):
                print(f"\n   {result}")
        except KeyboardInterrupt:                           # BigLeave too
            state = "left"
            print("\n   Left: nothing more was done.")
        except Exception as error:
            state = "error"
            plog.exception("BIGMENU  '%s' stopped with an error", label)
            print(f"\n   That stopped with an error: {error}")
        finally:
            BIG_STATE["ask"] = BIG_STATE["pressed"] = None
            catch.drop()
            sys.stdout = catch.stream

        plog.info("BIGDONE  %s: %s", label, state)
        rest = big_plain(catch.fresh()).strip("\n")
        flush()

        if rest.strip():
            keep_result(label, big_summary(rest), rest)
            pager(label.upper(), None, rest)

    def done(label, action):
        """Runs an action on its own page, keeps what it printed, then shows the summary."""
        plog.info("BIGMENU  %s", label)
        big_header(label + " ...")
        result, state, catch = None, "ok", _BigCapture(sys.stdout)
        sys.stdout = catch

        try:
            result = action()

            if isinstance(result, str):
                print(f"\n   {result}")
            elif isinstance(result, int) and result:
                state = f"code {result}"
        except Exception as error:
            state = "error"
            plog.exception("BIGMENU  '%s' stopped with an error", label)
            print(f"\n   That stopped with an error: {error}")
        finally:
            sys.stdout = catch.stream

        summary = big_summary(catch.text(), result)
        plog.info("BIGDONE  %s: %s", label, state)          # 14.8.16: lets the logs show which tests were done
        keep_result(label, summary, catch.text())
        pager(label.upper(), summary, catch.text())
        return result

    def keep_result(label, summary, text):
        try:                                                # 14.8.15: kept, so it can be read again (and from the PC)
            last = SCRIPT_DIR / "Logs" / safe_name(device_name) / "Gaming-last-result.txt"
            last.parent.mkdir(parents=True, exist_ok=True)
            last.write_text(f"{datetime.now():%d-%m-%Y %H:%M:%S}  {label}\n\n" + "\n".join(summary) + "\n\n" + text,
                            encoding="utf-8")
        except OSError:
            pass

    def act(label, kind, action):
        """kind "open" = a screen of its own; "do" = run it and show the result; "pad" = it may ask things (15.4.0)."""
        if kind == "pad":
            pad(label, action)
            return

        if kind == "open":
            plog.info("BIGMENU  %s", label)
            action()
            return

        LAST_SYNC["conflicts"] = []
        done(label, action)

        if label.startswith("SYNC ALL") and LAST_SYNC["conflicts"]:     # 14.8.12: choose straight away
            for name in list(LAST_SYNC["conflicts"]):
                game = next((g for g in config["Games"] if g["Name"] == name), None)

                if game is not None:
                    done(name, lambda g=game: choose_here(g))

        if BIG_STATE.pop("restart", False):                 # 14.8.12: a new version was installed
            print("\n   Starting the new version ...")
            os.execv(sys.executable, [sys.executable, str(SCRIPT_DIR / "savemanager.py"), "bigmenu"])

    def folder(title, build, note=""):
        """A screen of (label, kind, action) lines, built again each time so switches show their new state."""
        place = 0

        while True:
            items = build()

            if not items:                                   # everything on this screen is settled
                return

            picked = big_choose(title, [label for label, _, _ in items] + ["BACK"], next_key, note, place)

            if picked is None or picked == len(items):
                return

            place = picked
            act(*items[picked])

    def folders(*pairs):
        """Lines that open a folder each: (label, what builds its lines)."""
        return [(name, "open", (lambda n=name, b=build: folder(n.rstrip(" >"), b))) for name, build in pairs]

    # ---------------------------------------------------------------- one game
    def pick_side(game, details):
        lines = compare_lines(game, details.get("remote_files", {}), details.get("local_files", {}), (f"From {details.get('device')}", "This device"))
        why = conflict_why(game, settings, platform, device_name, details)                  # 15.9.1: under the comparison

        if why:
            lines = lines or textwrap.wrap(conflict_text(game, details, device_name), 80)
            lines = (lines if len(lines) <= 12 else lines[:2] + lines[-10:]) + [why]        # the head says which side is which: it stays

        picked = big_choose("MUCH SMALLER THAN BEFORE" if shrunk(device_name, game["Name"]) else "CHANGED ON BOTH DEVICES", [f"USE THE SAVE FROM {str(details.get('device')).upper()}  (mine goes to Versions)",
                                                         "KEEP THIS DEVICE'S SAVE  (it is sent to the NAS now)", "DECIDE LATER"]
                            + ([f"PUT BACK {before_line(details)}"] if details.get("before") else []),      # 16.0
                            next_key, lines or conflict_text(game, details, device_name))
        return {0: "nas", 1: "mine", 3: "before"}.get(picked)

    def closed_question(text):
        return big_choose("IS THE GAME CLOSED?", ["NO, CHANGE NOTHING", "YES, IT IS CLOSED"], next_key, text) == 1

    def choose_here(game, get=None):
        """16.0: a choice between two saves: never under an open game, and a save that is kept is sent at once."""
        return own_part("solving").choice_on_screen(sys.modules[__name__], game, config, platform, pick_side, closed_question, get)

    def pick_version(game, title, kinds=("version",)):
        """One save of a game: a row of timeline (16.0: of every device, with how far it is), or None."""
        big_header(big_cut(f"{title}: {game['Name'].upper()}", GAMING_COLS - 5))
        print(f"   {READING}", flush=True)
        found = [row for row in timeline(game, config, platform) if row["kind"] in kinds]
        rows = found[:40]

        if not rows:
            done(title, lambda: "No kept versions of this game were found.")
            return None

        note = f"Newest first{f' (40 of {len(found)})' if len(found) > 40 else ''}. The date is when it was played. No word behind it = a newer save came."
        note += " FURTHEST? = probably the furthest." if any(row["furthest"] == "probably" for row in rows) else ""
        note += f" {VERSION_WHY['PreRestore'].capitalize()} = from before a restore or a fetch." if any(row["reason"] == VERSION_WHY["PreRestore"] for row in rows) else ""
        width = (big_screen_size() or (88, 30))[0] - 10     # the room of a line in big_choose
        picked = big_choose(f"{title}: " + game["Name"].upper(), [version_line(row, width) for row in rows] + ["BACK"], next_key, note)
        return None if picked is None or picked == len(rows) else rows[picked]

    def restore_screen(game):
        """14.8.9: pick one kept version and restore it (the save you have is kept first as a Pre-restore snapshot)."""
        found = pick_version(game, "RESTORE", ("nas", "local", "version"))

        if not found:
            return

        entry = found["game"]                               # 16.0: of a linked game it can be the other one
        save_set = get_save_set(entry, settings, platform)  # 15.5.0: both saves next to each other before you say yes
        mine = save_set.files(entry.get("Include", []), list(settings.get("GlobalExclude", [])) + list(entry.get("Exclude", []))) if save_set else {}
        lines = compare_lines(entry, found["found"], mine, ("The old version", "Your save now"))

        def put():
            """15.9.3: a restore, then the question of the normal menu: is this save for your other devices too? B and no answer = no."""
            return restore_one(found, config, platform)["text"] or None

        if big_choose(f"RESTORE THE SAVE FROM {format_time(found['saved'])}? (your save is kept first)", ["YES", "NO"], next_key, lines, start=1) == 0:
            pad("RESTORE A VERSION", put)

    def pin_screen(game):
        """14.8.16: pin or unpin one kept version (a pinned version is never deleted by the version limits)."""
        found = pick_version(game, "PIN OR UNPIN")

        if not found:
            return

        def change():
            path = Path(found["path"])

            if is_pinned(path):
                (path / PIN_FILE).unlink()
                return f"Unpinned {path.name} (normal version limits apply again)."

            write_if_changed(path / PIN_FILE, "pinned in gaming mode\n")
            return f"Pinned {path.name}: it is never deleted by the version limits."

        done("PIN OR UNPIN A VERSION", change)

    def status_screen(game):
        picked = big_choose("STATUS OF " + game["Name"].upper(), ["PLAYING", "FINISHED", "DROPPED", "AUTOMATIC  (from when it was last played)", "BACK"], next_key)

        if picked in (0, 1, 2, 3):
            set_flag(device_name, game, "Status", ["Playing", "Finished", "Dropped", ""][picked])

    def compare_versions(game):                             # 15.4.0: game menu 11
        cmd_versions(NS(game=game["Name"], versions=[]), config, platform)
        pair = ask("\nCompare two? Choose two numbers (Enter = back): ").split()

        if len(pair) == 2:
            cmd_versions(NS(game=game["Name"], compare=pair), config, platform)

    def watch_now(game):                                    # 15.4.0: game menu 1
        if not process_names(game):
            return "The program name of this game is not known, so its end cannot be noticed. Use its Steam launch line instead."

        print("Start the game now. Its save is backed up while it runs and once more when it closes.")
        monitor_game(game, config, platform)

    def category_screen(game):                              # 15.4.0: game menu 8
        state, title = load_menu_state(device_name), "CATEGORY OF " + game["Name"].upper()
        known = sorted({c for g in config["Games"] for c in game_categories(g, state)}, key=str.lower)
        picked = big_choose(title, known + ["A NEW ONE ...", "NONE  (use the platform)", "BACK"], next_key)

        if picked is None or picked == len(known) + 2:
            return

        text = known[picked] if picked < len(known) else "" if picked == len(known) + 1 else big_type(
            title, "Category (comma separated):", next_key)

        if text is not None:
            set_category(device_name, game, text.strip())

    def game_screen(game):
        def build():
            state = load_menu_state(device_name)
            on = lambda key: "REMOVE FROM" if game_flag(state, game, key) else "ADD TO"
            items = [
                ("BACK UP NOW", "do", lambda: cmd_backup(NS(**dict(blank, game=game["Name"])), config, platform)),
                ("GET THE OTHER DEVICE'S SAVE", "do", lambda: choose_here(game, pull_now)),
                ("RESTORE A VERSION", "open", lambda: restore_screen(game)),
                ("UNDO THE LAST RESTORE", "pad", lambda: undo_last_restore(game, config, platform)),
            ]

            if game["Name"] in romm_links():
                items.append(("SYNC WITH ROMM", "do", lambda: run_module("romm", config, platform, NS(
                    action="sync", game=game["Name"], yes=True, all=False, gone=False))))
            elif romm_links():
                items.append(("LINK TO A ROM IN ROMM", "pad", lambda: run_module("romm", config, platform, NS(
                    action="link", game=game["Name"], yes=False, all=False, gone=False))))

            return items + [
                ("LIST THE VERSIONS, COMPARE TWO", "pad", lambda: compare_versions(game)),
                ("WATCH IT NOW  (backs up while you play)", "pad", lambda: watch_now(game)),
                (f"CATEGORY: {', '.join(game_categories(game, state)) or '-'}", "open", lambda: category_screen(game)),
                ("WHERE IS THIS SAVE?  (here, NAS, who wrote it)", "do", lambda: cmd_whereis(NS(game=game["Name"]), config, platform)),
                ("DETAILS", "do", lambda: show_details(game, settings, platform, device_name, load_menu_state(device_name))),
                ("PIN OR UNPIN A VERSION  (pinned = never deleted)", "open", lambda: pin_screen(game)),
                ("EXPORT THE SAVE TO A ZIP", "do", lambda: cmd_export(NS(game=game["Name"], to=None), config, platform)),
                (f"{on('Favourite')} FAVOURITES", "open", lambda: set_flag(device_name, game, "Favourite", not game_flag(state, game, "Favourite"))),
                (f"{on('Pinned')} PINNED GAMES", "open", lambda: set_flag(device_name, game, "Pinned", not game_flag(state, game, "Pinned"))),
                ("SHOW IN THE LISTS AGAIN" if game_flag(state, game, "Hidden") else "HIDE FROM THE LISTS", "open",
                 lambda: set_flag(device_name, game, "Hidden", not game_flag(state, game, "Hidden"))),
                ("STATUS: PLAYING / FINISHED / DROPPED", "open", lambda: status_screen(game)),
                (("TAKE BACK INTO THE LISTS AND SYNC ALL" if game["Name"] in put_away(settings, platform) else
                  "PUT AWAY ON EVERY DEVICE  (nothing is deleted)"), "do",      # 15.9.30
                 lambda: print(put_game_away(game, config, back=game["Name"] in put_away(settings, platform)))),
                ("EDIT: SAVE FOLDER, FILES, VERSIONS, PROGRAMS", "pad", lambda: run_module("editgame", config, platform, NS(entry=game))),      # 15.9.6
            ]

        folder(game["Name"].upper(), build)

    # ---------------------------------------------------------------- lists of games
    def short_list(title, games):
        def build():
            look_at_marks(config, platform)                 # 15.9.29: as in the desktop lists; built again after a game was opened
            look_at_page(games, config, platform)
            return [(big_cut(g["Name"] + (f"  ({also_known(g)})" if also_known(g) else ""), GAMING_COLS - 10 - len(save_mark(g["Name"]))) + save_mark(g["Name"]), "open",
                     (lambda game=g: game_screen(game))) for g in games]

        folder(title, build)

    def game_list(title, games):
        if not games:
            done(title, lambda: "No games here yet.")
            return

        groups = letter_groups(games)

        if len(games) <= 20 or len(groups) < 2:
            short_list(title, sorted(games, key=lambda g: g["Name"].lower()))
        else:
            folder(f"{title} ({len(games)})", lambda: [(label, "open", (lambda l=label, f=found: short_list(f"{title}: {l}", f)))
                                                       for label, found in groups])

    def sorted_games():
        state = load_menu_state(device_name)
        here = available_games(config["Games"], settings, platform, away=True)
        gone = put_away(settings, platform)
        visible = [g for g in here if not game_flag(state, g, "Hidden") and g["Name"] not in gone]
        return state, visible, [g for g in here if g not in visible]

    def categories():
        state, visible, _ = sorted_games()
        found = {}

        for game in visible:
            for category in (game_categories(game, state) or ["(no category)"]):
                found.setdefault(category, []).append(game)

        folder("CATEGORIES", lambda: [(f"{name}   ({len(found[name])})", "open", (lambda n=name: game_list(n.upper(), found[n])))
                                      for name in sorted(found, key=str.lower)])

    def recent_games():
        state, visible, _ = sorted_games()
        played = dict(state.get("played", {}))

        for name, entry in load_playtime(device_name).items():
            played[name] = max(str(played.get(name, "")), str(entry.get("last", "")))

        recent = [g for g in sorted(visible, key=lambda g: str(played.get(g["Name"], "")), reverse=True) if played.get(g["Name"])][:12]

        if not recent:
            done("RECENT GAMES", lambda: "No game has been played or opened on this device yet.")
            return

        short_list("RECENT GAMES", recent)

    def latest_saves():
        """15.4.0: which saves changed last, when and on which device (the NAS's records)."""
        big_header("LATEST SAVE CHANGES ...")
        by_name = {g["Name"]: g for g in config["Games"]}
        rows = [(name, when, device) for name, (when, device, _) in recent_saves(config, platform) if name in by_name][:20]

        if not rows:
            done("LATEST SAVE CHANGES", lambda: "No backups with a record of when they were made yet.")
            return

        folder("LATEST SAVE CHANGES", lambda: [(f"{short_stamp(when)}  {shown_name(by_name[name])}   (by {device})", "open",
                                                (lambda g=by_name[name]: game_screen(g))) for name, when, device in rows])

    def marked_games():
        """15.4.0: pinned games and favourites on one screen."""
        state, visible, _ = sorted_games()
        mine = [g for g in visible if game_flag(state, g, "Pinned")]
        mine += [g for g in visible if game_flag(state, g, "Favourite") and g not in mine]

        if not mine:
            done("FAVOURITES AND PINNED", lambda: "None yet: open a game and choose ADD TO FAVOURITES or ADD TO PINNED GAMES.")
            return

        short_list("FAVOURITES AND PINNED", mine)

    def search_games():                                     # 15.4.0: main menu S
        text = big_type("SEARCH", "Part of the game's name:", next_key)

        if text and text.strip():
            found = find_games(sorted_games()[1], text)[:40]

            if found:
                short_list(f"SEARCH: {text.strip().upper()}", found)
            else:
                done("SEARCH", lambda: f"No game matched: {text.strip()}")

    def games_folder():
        state, visible, hidden = sorted_games()
        marked = lambda key: [g for g in visible if game_flag(state, g, key)]
        return [
            ("SEARCH BY NAME", "open", search_games),
            (f"ALL GAMES A-Z   ({len(visible)})", "open", lambda: game_list("ALL GAMES", visible)),
            (f"FAVOURITES   ({len(marked('Favourite'))})", "open", lambda: game_list("FAVOURITES", marked("Favourite"))),
            (f"PINNED GAMES   ({len(marked('Pinned'))})", "open", lambda: game_list("PINNED GAMES", marked("Pinned"))),
            ("CATEGORIES", "open", categories),
            (f"HIDDEN GAMES   ({len(hidden)})", "open", lambda: game_list("HIDDEN GAMES", hidden)),
            ("PLAY TIME", "do", lambda: cmd_playtime(NS(game=None), config, platform)),
            ("PLAYED THIS WEEK", "do", lambda: cmd_playtime(NS(game=None, days=7), config, platform)),
        ]

    # ---------------------------------------------------------------- needs you
    asked_nas = {"until": 0, "root": None}

    def nas_now():
        """15.9.1: the NAS folder when it answers, else None. Asked again after a minute, so a NAS that is off is waited for once."""
        if time.time() > asked_nas["until"]:
            big_header("NEEDS YOU ...")
            root = get_roots(settings, platform)[0]
            asked_nas.update(root=root if root and reachable(root) else None, until=time.time() + 60)

        return asked_nas["root"]

    def step_why(name, entry):
        import instep
        return instep.reason(sys.modules[__name__], device_name, name, entry)

    def who_and_when(name, text, sides):
        """15.9.1: 'CHOOSE: Name  (PC 20 Dec 18:02, Deck 21 Dec 09:14)': a long name gives way, the dates do not."""
        shown = ", ".join(f"{who} {day_text(when)}" for who, when in sides if when)
        room = lambda: GAMING_COLS - 10 - len(f"CHOOSE: {text}  ({shown})")      # big_choose cuts a line at the window's width - 10
        text = text if not shown or room() >= min(20, len(name)) else ""         # the names of the programs say it too
        return f"CHOOSE: {big_cut(name, max(10, room())) if shown else name}{text}" + (f"  ({shown})" if shown else "")

    def needs_you_why():
        """15.9.1 (TODO 292): NEEDS YOU with who saved what and when, and a page that says it in full."""
        waiting, steps, by_name = waiting_conflicts(device_name), step_waiting(device_name), {g["Name"]: g for g in config["Games"]}
        primary = nas_now() if waiting else None
        items, mark = [], "  (emulator or recomp)"
        real = lambda name: name_shown(name, config["Games"])      # 15.9.36: "Dead Cells", it said "Switch - 0100646009FBE000"
        every = [real(name) for name in {*waiting, *steps}]
        called = lambda name: real(name) if real(name) == name or every.count(real(name)) < 2 else f"{name.rsplit('-', 1)[-1].strip()}: {real(name)}"      # two saves of one game

        for item in needs_you():
            name = item[0].partition("CHOOSE: ")[2]

            if name in by_name and name in waiting:
                here, there, other = two_sides(by_name[name], settings, platform, device_name, None, primary)
                item = (who_and_when(called(name), "", [(device_name, here), (other or "NAS", there)]), *item[1:])
            elif name.endswith(mark) and name[:-len(mark)] in steps:
                name = name[:-len(mark)]
                item = (who_and_when(called(name), mark, [(who, record_time(one, "newest")) for who, one in (steps[name].get("copies") or {}).items()]), *item[1:])

            items.append(item)

        def explain():
            for name in sorted(waiting):
                if name in by_name:
                    print(f"\n{called(name)}\n" + "\n".join(why_lines(conflict_why(by_name[name], settings, platform, device_name, None, primary))))

            for name, entry in sorted(steps.items()):
                print(f"\n{called(name)}\n" + "\n".join(why_lines(step_why(name, entry))))

        return items + ([("WHY DO THESE WAIT?  (who saved what, and when)", "pad", explain)] if steps or set(waiting) & set(by_name) else [])

    def needs_you():
        waiting = waiting_conflicts(device_name)
        by_name = {g["Name"]: g for g in config["Games"]}
        items = [(f"BACK UP {shown_name(game).upper()}  (its last session was not saved)", "do",
                  (lambda g=game: own_part("solving").solve(sys.modules[__name__], config, platform, f"session {g['Name']}")["text"]))      # 16.0: as the button of the panel
                 for game, _ in unfinished_sessions(device_name, config["Games"])]
        items += [(f"CHOOSE: {name}", "do", (lambda g=by_name[name]: choose_here(g)))
                  for name in sorted(waiting) if name in by_name]
        items += [(f"CHOOSE: {name}  (emulator or recomp)", "do", (lambda n=name, e=entry: pick_step(n, e)))      # 15.0.0
                  for name, entry in sorted(step_waiting(device_name).items())]
        return items + [(f"WATCHER: {entry['text']}"[:80], "do", (lambda k=key, e=entry: watcher_seen(k, e)))
                        for key, entry in sorted(watcher_problems(device_name).items())]

    def watcher_seen(key, entry):
        """16.0: solve it, take it off the list, or leave it. Without a button the text says what to do."""
        import pcwatch, solving
        sm = sys.modules[__name__]
        problem = next((p for p in solving.problems_here(sm, config, platform) if p["key"] == key), None) or {"button": "", "do": ""}
        lines = textwrap.wrap(f"{entry['text']}  ({short_stamp(entry['when'])})", 80) + ([problem["do"]] if problem["do"] and not problem["button"] else [])
        choices = ([problem["button"].upper()] if problem["button"] else []) + ["TAKE IT OFF THIS LIST", "LATER"]
        picked = big_choose("WATCHER", choices, next_key, lines)
        picked = "LATER" if picked is None else choices[picked]

        if picked == "TAKE IT OFF THIS LIST":
            pcwatch.forget_problem(sm, device_name, key)
            return f"{entry['text']}  ({short_stamp(entry['when'])})  Taken off this list; back up or Sync all does it by hand."

        def which(found, details):                          # both devices changed that save meanwhile
            side = pick_side(next(g for g in config["Games"] if g["Name"] == key.partition(" ")[2]), details)
            return {"nas": "theirs"}.get(side, side)

        return "Left for later." if picked == "LATER" else solving.solve(sm, config, platform, key, which)["text"]

    def pick_step(name, entry):
        import instep

        def pick():
            copies = list(entry.get("copies") or {})
            lines = instep.comparison(sys.modules[__name__], settings, platform, name)
            lines = (lines if len(lines) <= 12 else lines[:2] + lines[-10:]) + [step_why(name, entry)]                # 15.9.1
            picked = big_choose(name_shown(name, config["Games"]).upper(), [f"USE THE SAVE OF {c.upper()}  (the other one is kept)" for c in copies] + ["LATER"], next_key, lines)
            return None if picked is None or picked >= len(copies) else copies[picked]

        return own_part("solving").copies_on_screen(sys.modules[__name__], config, platform, name, pick, closed_question)      # 16.0: not while one of its programs is open

    def both_changed():
        primary, _ = get_roots(settings, platform)

        if not primary or not reachable(primary):
            done("SAVES CHANGED ON BOTH DEVICES", lambda: "The NAS is not reachable.")
            return

        while True:
            big_header("SAVES CHANGED ON BOTH DEVICES ...")
            games = available_games(config["Games"], settings, platform)
            quick = analyze_many(games, settings, platform, device_name, primary, "Looking for saves changed on both devices")
            remembered = waiting_conflicts(device_name)     # 14.8.12: also the ones a backup could not settle
            both = [g for g in games if quick.get(g["Name"], ("",))[0] == "conflict" or g["Name"] in remembered]

            if not both:
                done("SAVES CHANGED ON BOTH DEVICES", lambda: "No save is changed on both devices.")
                return

            picked = big_choose(f"CHANGED ON BOTH DEVICES ({len(both)})", [g["Name"] for g in both] + ["BACK"], next_key)

            if picked is None or picked == len(both):
                return

            game = both[picked]
            done(game["Name"], lambda: choose_here(game))

    # ---------------------------------------------------------------- settings
    def save_setting(key, value, label):
        backup = edit_games_json(lambda data: data.setdefault("Settings", {}).__setitem__(key, value))

        if backup is None:
            return f"{label}: not changed."

        settings[key] = value
        plog.info("BIGMENU  %s set to %s", key, value)
        return f"{label} is now {'ON' if value is True else 'OFF' if value is False else value}."

    def change_setting(item):
        title, section, key, kind, note = item
        now = settings.get(key, setting_default(note))

        if section:                                         # 15.4.0: typed with the on-screen keyboard; this device's value only
            before = str(settings.get(section, {}).get(platform, ""))
            text = big_type(title.upper(), f"{note}. Now: {before or '-'}", next_key, start=before)
            value = (text or "").strip().strip('"')

            if not value or value == before:
                return lambda: f"{title}: not changed."

            def change():
                if not edit_games_json(lambda data: data.setdefault("Settings", {}).setdefault(section, {}).__setitem__(platform, value)):
                    return f"{title}: not changed."

                plog.info("BIGMENU  %s set for this device", section)
                return f"{title} is now {value}. Start the program again for it to take effect."

            return change

        if kind == "text" or isinstance(now, dict):
            return lambda: f"{title}: it differs per device. MORE > FULL MENU > Settings changes it."

        if kind == "bool":
            return lambda: save_setting(key, not bool(now), title)

        options = list(kind) if isinstance(kind, tuple) else sorted(set(SETTING_STEPS.get(key, [])) | ({now} if isinstance(now, (int, float)) else set()))
        typed = kind in ("int", "float")                    # 15.4.0: any other number too
        picked = big_choose(title, [f"{option}{'   (now)' if option == now else ''}" for option in options]
                            + (["ANOTHER NUMBER ..."] if typed else []) + ["BACK"], next_key, note, options.index(now) if now in options else 0)

        if typed and picked == len(options):
            text = (big_type(title.upper(), f"A number, 0 or more ({note}):", next_key) or "").strip()

            if not re.fullmatch(r"\d+" if kind == "int" else r"\d+(\.\d+)?", text):
                return lambda: f"{title}: not changed."

            value = float(text) if "." in text else int(text)
            return lambda: save_setting(key, value, title)

        if picked is None or picked >= len(options):
            return None

        return lambda: save_setting(key, options[picked], title)

    def settings_folder(rare=False):
        def line(item):
            title, section, key, kind, note = item
            now = settings.get(section, {}).get(platform, "-") if section else settings.get(key, setting_default(note))
            shown = "ON" if now is True else "OFF" if now is False else "per device" if isinstance(now, dict) else now

            def change():
                action = change_setting(item)

                if action:
                    done(title, action)

            return (f"{title}: {shown}", "open", change)

        # 15.9.1: only what does something on this device, so that the list fits one screen (FULL MENU > Settings has all of them)
        # 16.0: what is rarely changed is one step further, so that new settings have room
        idle = (lambda title: title.endswith("(Deck)") or title.startswith("Deck:")) if platform == "Windows" else (lambda title: title.startswith(("PC:", "PC watcher")))
        items = [line(item) for item in SETTING_ITEMS if not idle(item[0]) and (setting_key(item) in SETTINGS_RARE) == rare]
        return items if rare else items + folders(("RARELY NEEDED  >", lambda: settings_folder(rare=True)))

    def switch(key, label):
        return (f"{label.upper()}: {'ON' if settings.get(key, False) else 'OFF'}", "do",
                lambda: save_setting(key, not bool(settings.get(key, False)), label))

    # ---------------------------------------------------------------- program
    try:                                                    # 14.8.12: a newer version waiting on the NAS?
        update = newer_on_nas(config, platform)
    except Exception:
        update = None

    just_updated = os.environ.pop("SAVEMANAGER_UPDATED", "")

    def other_device():
        """15.9.33: what the other device could not do. It has to be put right there, or the next Sync all there does it."""
        pager("THE OTHER DEVICE", None, "What another device could not do. Look there, or start Sync all there.\n\n" + "\n\n".join(other_device_problems()))

    def happened():
        """16.0: the list of what happened, here and on the other devices."""
        lines = [event["line"] for event in what_happened(config, platform, 60)]
        pager("WHAT HAPPENED", None, "\n".join(lines) or "Nothing yet: this list begins with version 16.0.")

    def show_last():
        try:
            text = (SCRIPT_DIR / "Logs" / safe_name(device_name) / "Gaming-last-result.txt").read_text(encoding="utf-8")
        except OSError:
            text = "Nothing kept yet."

        parts = text.split("\n\n", 2)
        pager("LAST RESULT", [parts[0], ""] + (parts[1].splitlines() if len(parts) > 1 else []), parts[2] if len(parts) > 2 else "")

    def update_now():
        if not update:
            return "No newer version on the NAS."

        if not confirm(f"INSTALL {update[0]}? (your settings and games are not touched)"):
            return "Not installed."

        result = cmd_upgrade(NS(source=str(update[1]), rollback=False, check=False, yes=True), config, platform)

        if result == 0 and keys is None:
            BIG_STATE["restart"] = True
            os.environ["SAVEMANAGER_UPDATED"] = f"{__version__} -> {update[0]}"

        return "Installed." if result == 0 else "Not installed (see above)."

    def whats_new():
        """16.0: the text itself, at once: a summary of it was a few lines without their beginning."""
        try:
            text = "\n".join((SCRIPT_DIR / "CHANGES.txt").read_text(encoding="utf-8", errors="replace").splitlines()[:80])
        except OSError:
            text = "CHANGES.txt is not there."

        pager("WHAT'S NEW", None, text)

    def healthcheck_run(name):
        sys.path.insert(0, str(SCRIPT_DIR))
        import healthcheck
        return getattr(healthcheck, name)(sys.modules[__name__], config, platform)

    update_item = (f"UPDATE TO {update[0]}  (waiting on the NAS)" if update else f"PROGRAM IS UP TO DATE  ({__version__})", "do", update_now)

    sync_item = ("SYNC ALL  (send my saves, fetch newer ones)", "do", lambda: cmd_syncall(NS(only="", skip="", yes=True), config, platform))

    def backup_folder():
        return [
            ("BACK UP EVERYTHING NOW", "do", lambda: cmd_backup(NS(**blank), config, platform)),
            ("WHAT WOULD SYNC ALL DO?  (changes nothing)", "do", lambda: cmd_syncall(NS(only="", skip="", yes=True, preview=True), config, platform)),
            ("SAVES CHANGED ON BOTH DEVICES", "open", both_changed),
            ("SEND WAITING LOCAL BACKUPS TO THE NAS", "do", lambda: cmd_sync(NS(), config, platform)),
            ("RECENT BACKUPS", "do", lambda: cmd_recent(NS(count=20), config, platform)),
            ("PINNED VERSIONS", "do", lambda: cmd_pinned(NS(), config, platform)),
        ]

    def checks_folder():
        return [
            ("STATUS  (is everything OK?)", "do", lambda: cmd_status(NS(), config, platform)),
            ("HEALTH CHECK", "do", lambda: healthcheck_run("health")),
            ("DASHBOARD", "do", lambda: healthcheck_run("dashboard")),
            ("DEVICES  (versions and last backups)", "do", lambda: cmd_devices(NS(), config, platform)),
            ("RESTORE DRILL  (check 3 random backups)", "do", lambda: cmd_drill(NS(game=None, count=3), config, platform)),
            ("CHECK THE NAS COPIES  (lists only)", "do", lambda: cmd_repair(NS(fix=False, deep=False), config, platform)),
            ("KEEP EMULATORS AND RECOMPS IN STEP NOW", "pad", lambda: run_module("instep", config, platform, NS(preview=False, yes=False))),
            ("SPACE USED BY THE BACKUPS", "do", lambda: cmd_space(NS(local=False, top=15, versions=False), config, platform)),
            ("FOLDERS NO GAME USES", "do", lambda: cmd_folders(NS(), config, platform)),
            ("GAMES WITH NO BACKUP FOR A YEAR", "do", lambda: cmd_idle(NS(days=365), config, platform)),
            ("PROBLEM LINES IN THE LOG", "do", lambda: cmd_log(NS(all=False, count=30), config, platform)),
            ("WHAT HAPPENED  (saves and problems, newest first)", "open", happened),
            ("LINKED GAMES  (which programs, are they in step)", "do", lambda: run_module("deckpanel", config, platform, NS(page="linked"))),      # 16.0
        ]

    def romm_folder():
        run = lambda action: run_module("romm", config, platform, NS(action=action, game=None, yes=True, all=False, gone=False))
        return [
            ("ROMM SYNC NOW  (linked games)", "do", lambda: run("sync")),
            ("WHAT WOULD ROMM SYNC DO?  (changes nothing)", "do", lambda: run("list")),
            ("IS ROMM REACHABLE?", "do", lambda: run("status")),
            switch("RommAutoSync", "RomM sync by itself"),
            ("LINK NEW GAMES, THEN SYNC  (you confirm matches by name)", "pad", lambda: run_module("romm", config, platform, NS(       # 15.4.0
                action="update", game=None, yes=False, all=False, gone=False))),
            ("LINKS WHOSE SAVE IS GONE HERE", "pad", lambda: run_module("romm", config, platform, NS(
                action="unlink", game=None, yes=False, all=False, gone=True))),
            ("PAIR WITH ROMM  (address and code)", "pad", lambda: run_module("romm", config, platform, NS(
                action="pair", game=None, yes=False, all=False, gone=False))),
        ]

    def tools_folder():
        """15.4.0: More tools, the same list as the normal menu's T, by heading."""
        items = tools_items(config, platform)
        return [(f"{heading.upper()}   ({len(numbers)})", "open", (lambda h=heading, m=[items[n - 1] for n in numbers]: folder(
            "MORE TOOLS: " + h.upper(), lambda: [(label, "pad", action) for label, action in m]))) for heading, numbers in tools_by_heading(items)]

    def setup_folder():
        """15.4.0: the 'Set up' letters of the normal menu."""
        return [
            ("ADD A GAME", "pad", lambda: add_game_menu(config, platform)),
            ("GAME NAMES BY ID", "pad", lambda: run_module("gameids", config, platform, NS(id=None, name=None, ask=True))),
            ("MY IDS  (Steam and others that save paths need)", "pad", lambda: cmd_ids(NS(), config, platform)),
            ("STEAM LAUNCH LINE OF A GAME", "pad", lambda: cmd_launchoption(NS(game=None), config, platform)),
            ("NAME EMULATOR FOLDERS", "pad", lambda: cmd_library(NS(), config, platform)),
            ("NEW GAMES ON THIS DEVICE  (look now)", "pad", lambda: find_new_games(config, platform)),      # 16.0
            ("THIS DEVICE  (what is set up, what is left)", "pad", lambda: run_module("newdevice", config, platform, NS(nas=None, check=True))),      # 16.0
        ]

    def full_menu():
        """15.4.0: the whole normal menu, moved with the controller. B goes back one step; on its first screen it comes back here."""
        def whole():
            while True:
                try:
                    service_menu(config, platform)
                    return
                except BigLeave:
                    print("Left: nothing more was done.")

        pad("FULL MENU", whole)

    def program_folder():
        return [
            update_item,
            ("LAST RESULT  (read it again)", "open", show_last),
            ("WHAT'S NEW", "open", whats_new),
            ("SHARE SETTINGS NOW", "do", lambda: cmd_share(NS(), config, platform)),
            ("SUPPORT BUNDLE  (a zip to ask for help)", "do", lambda: cmd_bundle(NS(), config, platform)),
        ]

    def more_folder():
        """16.0: what is not needed every day, so that the first screen stays short."""
        return folders(("ROMM  >", romm_folder), ("MORE TOOLS  >", tools_folder), ("SET UP  >", setup_folder), ("PROGRAM  >", program_folder)) + [
            ("FULL MENU  (everything, with the controller)", "open", full_menu)]

    code = 0
    position = 0                       # the main menu keeps its place when a screen is left

    try:
        while True:
            need = needs_you()
            items = [(f"NEEDS YOU   ({len(need)})", "open", lambda: folder("NEEDS YOU", needs_you_why))] if need else []
            items += [sync_item, ("RECENT GAMES", "open", recent_games), ("LATEST SAVE CHANGES", "open", latest_saves),
                      ("FAVOURITES AND PINNED", "open", marked_games)]
            items += folders(("GAMES  >", games_folder), ("BACK UP AND RESTORE  >", backup_folder), ("CHECKS  >", checks_folder),
                             ("SETTINGS  >", settings_folder), ("MORE  >", more_folder))
            others = other_device_problems(short=True)      # 15.9.33
            items += [(f"THE OTHER DEVICE   ({others})"[:76], "open", other_device)] if others else []
            items += [update_item] if update else []
            new = new_games(config, platform)               # 16.0
            items += [(f"ADD A GAME {new.upper()}", "pad", lambda: find_new_games(config, platform))] if new else []
            notes = []

            if just_updated:                                # 14.8.15: said once after an update restarted the menu
                notes.append(f"Updated {just_updated}. MORE > PROGRAM > LAST RESULT shows what the update printed.")
                just_updated = ""

            if need:
                notes.append(f"NEEDS YOU: {len(need)} save(s) wait for you.")

            if others:
                notes.append(f"{others}: see THE OTHER DEVICE.")

            if holiday_mode(settings, platform):
                notes.append("Holiday mode is ON: saves stay on this device.")

            notes += [line for line in [last_save_line(config, platform)] if line]

            picked = big_choose(f"GAME SAVE MANAGER {__version__}     {device_name}", [label for label, _, _ in items] + ["QUIT"],
                                next_key, " ".join(notes), position)

            if picked is None or picked == len(items):
                break

            position = picked
            act(*items[picked])
    finally:
        stop.set()

    return code


def playtime_file(device_name):
    return state_path("playtime.json", device_name)


def load_playtime(device_name):
    try:
        with open(playtime_file(device_name), "r", encoding="utf-8") as f:
            data = json.load(f)

        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


SHORT_SESSION = 15                                          # seconds


def play_time():
    """16.0: the module that knows about play time (playtime.py)."""
    sys.path.insert(0, str(SCRIPT_DIR)) if str(SCRIPT_DIR) not in sys.path else None
    import playtime
    return playtime


def play_clocks():
    """16.0: two clocks that nobody sets, one of them stands still while the device sleeps (playtime.clocks). None: not known."""
    try:
        return play_time().clocks()
    except Exception:
        return None


def record_play(device_name, game_name, before, after, started, ended):
    """16.0: a session between two play_clocks(): sleep does not count, and a clock that was set does not either. Returns the seconds played, 0 when it does not count."""
    try:
        started, seconds = play_time().played(before, after, started, ended)
    except Exception:
        seconds = (ended - started).total_seconds()

    return int(seconds) if record_session(device_name, game_name, started, ended, seconds) else 0


def record_session(device_name, game_name, started, ended, awake=None):
    """
    14.7.6: adds one play session (from the launch wrapper, 16.0: and from the watcher) to State/<device>-playtime.json:
    { game: { "seconds": total, "count": sessions, "last": when it ended, "sessions": [[start, seconds], newest 30], "spans": see playtime.py } }.
    Sessions under a minute are not counted (a launcher that closed at once); under 15 seconds they are counted as "short"
    (15.2.0: probably crashed or did not start) and logged as SHORT. awake: the seconds of it without the sleep. A time that is known already is not
    counted twice, whoever tells it (playtime.add). True when something was counted. Never stops the caller.
    """
    try:
        return play_time().record(sys.modules[__name__], device_name, game_name, started, ended, awake)
    except Exception:
        plog.exception("PLAYTIME %s: this session could not be counted", game_name)
        return False


def human_duration(seconds):
    seconds = int(seconds or 0)
    hours, minutes = seconds // 3600, (seconds % 3600) // 60
    return f"{hours} h {minutes:02d} min" if hours else f"{minutes} min"


PLAY_STATUS = {"p": "Playing", "f": "Finished", "d": "Dropped"}


def play_status(state, game_name, last_played):
    """Your own choice (game menu 13) or, without one, worked out from when the game was last played."""
    chosen = state.get("flags", {}).get(game_name, {}).get("Status") if isinstance(state, dict) else None

    if chosen in PLAY_STATUS.values():
        return chosen

    if not last_played:
        return "Not played yet"

    try:
        days = (datetime.now() - datetime.fromisoformat(str(last_played))).days
    except ValueError:
        return "-"

    if days <= 14:
        return "Playing"

    return f"Not played for {days} days" if days < 90 else f"On hold ({days} days)"


def all_playtime(settings, platform):
    """
    ({device: play time}, {device: the names that it calls one game}, lines about devices whose numbers are old): this device's file and what each other device sent to
    the NAS; without the NAS what was read last (16.0: playtime.py).
    """
    play, device_name = play_time(), get_device_name(settings, platform)
    others, fresh = play.others(sys.modules[__name__], settings, platform)
    found = {device_name: play.clean(load_playtime(device_name)), **{name: one["games"] for name, one in others.items()}}
    return found, {name: one["linked"] for name, one in others.items()}, [] if fresh else play.as_of(others)


def cmd_playtime(args, config, platform):
    """
    14.7.6  'playtime [game]': time played per game and device, counted by the launch wrapper since 14.7.6 and by the watcher since 16.0. Reads only.
    16.0: a linked game (an emulator and a recomp) is one line with the total of both, and under it a line for each name.
    """
    settings = config.get("Settings", {})
    device_name = get_device_name(settings, platform)
    data, linked, old = all_playtime(settings, platform)
    state, play = load_menu_state(device_name), play_time()
    wanted = (getattr(args, "game", None) or "").lower()
    lists = [*play.linked(sys.modules[__name__], config, platform), *(one for lists in linked.values() for one in lists)]
    names = [one for one in play.families(sorted({n for d in data.values() for n in d}), lists) if any(wanted in n.lower() for n in one)]

    if not names:
        print("No play time recorded yet. It is counted when a game is started through its Steam launch option, or seen by the watcher." if not wanted
              else f"No play time recorded for: {args.game}")
        return 0

    days = getattr(args, "days", None)
    cutoff = (datetime.now() - timedelta(days=days)).isoformat(timespec="seconds") if days else ""      # 14.8.8: the last N days only (7 = week, 30 = month)
    rows = []

    for family in names:
        parts, per, last = {}, {}, ""                       # {name: {device: seconds}}, {device: seconds}

        for name in family:
            for dev, d in data.items():
                entry = d.get(name)
                seconds = 0 if entry is None else sum(sec for start, sec in entry["sessions"] if start >= cutoff) if days else entry["seconds"]

                if entry is not None and (seconds or not days):
                    parts.setdefault(name, {})[dev] = seconds
                    per[dev] = per.get(dev, 0) + seconds
                    last = max(last, str(entry.get("last") or ""))

        if parts:
            rows.append((sum(per.values()) if days else last, " + ".join(sorted(parts, key=lambda n: (-sum(parts[n].values()), n))), per, parts))

    by_device = lambda per: ", ".join(f"{dev} {human_duration(sec)}" for dev, sec in sorted(per.items()))

    if days:
        print(f"\n  Played in the last {days} day(s): {human_duration(sum(row[0] for row in rows))} in all")
    else:
        print()

    for last, name, per, parts in sorted(rows, key=lambda row: row[:2], reverse=True):
        if days:
            print(f"  {human_duration(last):>10}  {name}  ({by_device(per)})")
        else:
            print(f"  {name}:  {human_duration(sum(per.values()))}  ({by_device(per)})   last {last[:16].replace('T', ' ')}   "
                  f"{play_status(state, next((n for n in parts if state.get('flags', {}).get(n, {}).get('Status')), name), last)}")

        for part, its in sorted(parts.items(), key=lambda one: -sum(one[1].values())) if len(parts) > 1 else ():
            print(f"{'':>14}{part}: {human_duration(sum(its.values()))}  ({by_device(its)})")

        if wanted and not days:
            for part in parts:
                for dev in sorted(parts[part]):
                    for start, seconds in data[dev][part]["sessions"][-10:]:
                        print(f"       {start[:16].replace('T', ' ')}  {dev:<8} {human_duration(seconds)}" + (f"  {part}" if len(parts) > 1 else ""))

    if days and not rows:
        print("  Nothing played in that time.")

    if old:
        print(f"  The NAS does not answer. {', '.join(old)}.")

    return 0


def record_played(device_name, game_name):
    try:
        state = load_menu_state(device_name)
        state["played"][game_name] = datetime.now().isoformat(timespec="seconds")
        save_menu_state(device_name, state)
    except OSError:
        pass


def game_flag(state, game, key):
    """Your choice on this device wins; otherwise the value in Games.json (Pinned / Favourite / Hidden)."""
    override = state["flags"].get(game["Name"], {})

    if key in override:
        return bool(override[key])

    return bool(game.get(key))


def set_flag(device_name, game, key, value):
    state = load_menu_state(device_name)
    state["flags"].setdefault(game["Name"], {})[key] = value
    save_menu_state(device_name, state)


CATEGORIES_FILE = SCRIPT_DIR / "Categories.json"
_CATEGORY_CACHE = {}


def categories_file():
    """Categories.json: { "Game name": "Genre, Genre" }  (loaded once)."""
    if "data" not in _CATEGORY_CACHE:
        try:
            with open(CATEGORIES_FILE, "r", encoding="utf-8-sig") as f:
                _CATEGORY_CACHE["data"] = json.load(f)
        except (OSError, ValueError):
            _CATEGORY_CACHE["data"] = {}

    return _CATEGORY_CACHE["data"]


def split_categories(raw):
    parts = raw if isinstance(raw, list) else str(raw or "").split(",")
    return [str(p).strip() for p in parts if str(p).strip()]


def game_categories(game, state=None):
    """
    Your own choice on this device wins. Otherwise: Category in Games.json (also the old
    'Catagory' spelling) + the genres in Categories.json. Last resort: the Platform.
    """
    if state is not None and game["Name"] in state.get("categories", {}):
        return split_categories(state["categories"][game["Name"]]) or ([str(game["Platform"])] if game.get("Platform") else [])

    found = split_categories(game.get("Category") or game.get("Catagory"))
    found += split_categories(categories_file().get(game["Name"]))
    unique = []

    for item in found:
        if item.lower() not in [u.lower() for u in unique]:
            unique.append(item)

    return unique or ([str(game["Platform"]).strip()] if game.get("Platform") else [])


def set_category(device_name, game, text):
    state = load_menu_state(device_name)
    state.setdefault("categories", {})[game["Name"]] = text
    save_menu_state(device_name, state)


SWITCH_TITLES_FILE = SCRIPT_DIR / "SwitchTitles.json"


def load_switch_titles():
    """SwitchTitles.json: { "TITLEID": {"Name": "...", "Ryujinx": "<save id>/0", "RyujinxSteamDeck": "..."} }"""
    try:
        with open(SWITCH_TITLES_FILE, "r", encoding="utf-8-sig") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}

    titles = {}

    for title_id, info in data.items():
        if title_id.startswith("_"):
            continue

        titles[title_id.upper()] = {"Name": info} if isinstance(info, str) else dict(info)

    return titles


def newest_time(path):
    """Newest file date under path. 14.8.10: os.scandir gives each file's date with the listing (was two looks per file)."""
    newest, folders = 0, [str(path)]

    try:
        if Path(path).is_file():
            return Path(path).stat().st_mtime
    except OSError:
        return 0

    while folders:
        try:
            with os.scandir(folders.pop()) as entries:
                for entry in entries:
                    try:
                        if entry.name in EMULATOR_RECORDS and os.path.dirname(entry.path) == str(path):
                            continue                        # 14.8.19: written when the game starts, not when it saves

                        if entry.is_dir(follow_symlinks=False):
                            folders.append(entry.path)
                        elif entry.is_file() and not entry.name.endswith(COPY_TEMP):      # 15.9.14: half a copy left by a power cut is no newer save
                            newest = max(newest, entry.stat().st_mtime)
                    except OSError:
                        continue
        except OSError:
            continue

    return newest


def ryujinx_sub(info, suffix):
    """The Ryujinx save folder for a title on this device: Ryujinx (Windows), RyujinxSteamDeck, or RyujinxPC."""
    keys = ["Ryujinx" + suffix] + (["RyujinxPC", "RyujinxWindows"] if suffix == "" else [])

    for key in keys:
        if info.get(key):
            return info[key]

    return None


def ryujinx_path(base, sub):
    """A relative folder (0000000000000005/0) goes under the Ryujinx save folder; a full path is used as it is."""
    text = str(sub)
    return Path(text) if re.match(r"^([A-Za-z]:[\\/]|/)", text) else base / text


def ryujinx_folder_id(sub):
    parts = [p for p in re.split(r"[\\/]", str(sub)) if p]
    return (parts[-2] if len(parts) >= 2 and re.match(r"^([A-Za-z]:|/)", str(sub)) else parts[0] if parts else "").lower()


RYUJINX_KINDS = {0: "system save", 1: "game save", 2: "download cache", 3: "device save"}


def ryujinx_folder_info(folder):
    """
    (TITLE ID, save type) that Ryujinx recorded for one of its numbered save folders, or None.
    Ryujinx writes an ExtraData0 file into every save folder: its first 8 bytes are the game's title ID
    and byte 0x20 the save type (1 = the player's game save, 3 = a device save, 2 = a download cache).
    """
    try:
        with open(Path(folder) / "ExtraData0", "rb") as f:
            raw = f.read(0x40)
    except OSError:
        return None

    if len(raw) < 0x21:
        return None

    program = int.from_bytes(raw[:8], "little")
    return (f"{program:016X}", raw[0x20]) if program else None


def ryujinx_index(ryu):
    """
    14.8.21: Ryujinx's own list of save folders: { folder name: (TITLE ID, save type) }, or None when it cannot be read.
    It is what Ryujinx opens. ExtraData0 inside a folder only says what the folder was once made for: it is wrong after
    a folder was copied in by hand, and a folder Ryujinx does not use any more keeps it too.
    File: bis/system/save/8000000000000000/0/imkvdb.arc ("0" = finished, "1" = being written). Header "IMKV", a number,
    the number of entries; an entry: "IMEN", key size, value size, key (title ID at 0, save type at 0x20), value (folder at 0).
    """
    home = Path(ryu).parent.parent / "system" / "save" / "8000000000000000"

    for part in ("0", "1"):
        try:
            raw = (home / part / "imkvdb.arc").read_bytes()

            if raw[:4] != b"IMKV":
                continue

            found, at = {}, 12

            for _ in range(int.from_bytes(raw[8:12], "little")):
                key_size, value_size = int.from_bytes(raw[at + 4:at + 8], "little"), int.from_bytes(raw[at + 8:at + 12], "little")
                key, value = raw[at + 12:at + 12 + key_size], raw[at + 12 + key_size:at + 12 + key_size + value_size]

                if raw[at:at + 4] != b"IMEN" or len(key) < 0x21 or len(key) != key_size or len(value) < 8 or len(value) != value_size:
                    raise ValueError("not the expected layout")

                found[f"{int.from_bytes(value[:8], 'little'):016x}"] = (f"{int.from_bytes(key[:8], 'little'):016X}", key[0x20])
                at += 12 + key_size + value_size

            if found:
                return found
        except (OSError, ValueError):
            continue

    return None


LOG_LATER = []                                              # 15.0.0: found while Games.json is read, before the log is open


def ryujinx_folders_changed(ryu, titles, suffix, settings, platform, name_suffix=""):
    """
    14.8.21: remembers which Ryujinx folder each game uses on this device (State/<device>-ryujinx-folders.json). When a
    game turns out to use ANOTHER folder than the program used until now, the save in it may be old: nothing is sent
    over the shared copy until you chose (NEEDS YOU / Sync all). The first time, the folder used until 14.8.20 (the
    newest file date) is the one compared with. Never fails.
    """
    try:
        now = ryujinx_detect(ryu)

        if not now:
            return

        device_name = get_device_name(settings, platform)
        file = state_path("ryujinx-folders.json", device_name)

        try:
            book = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            book = {}

        key = str(ryu)
        before = book.get(key) if isinstance(book.get(key), dict) else ryujinx_detect(ryu, own_list=False)

        if book.get(key) == now or ONLY_LOOK["on"]:
            return

        book[key] = now
        file.parent.mkdir(parents=True, exist_ok=True)
        write_json_atomic(file, book)                       # first, so a game is asked about once

        for title_id, sub in sorted(now.items()):
            was = before.get(title_id)

            if was and was != sub:
                name = f"Switch - {titles.get(title_id, {}).get('Name') or title_id}{name_suffix}"
                LOG_LATER.append(f"RYUJINX  {name}: Ryujinx uses folder {sub} (the program used {was} until now)")
                note_conflict(device_name, name, f"may be {OLDER_THAN_SHARED}: Ryujinx uses folder {sub}, not {was}")
    except Exception:
        passed_over("the folders of Ryujinx could not be compared")


def ryujinx_detect(ryu, own_list=True):
    """
    { TITLE ID: "<folder>/0" } for every game Ryujinx has a save folder for, read from Ryujinx itself, so
    nobody has to link folders by hand. The player's game save is used; a device save only for games
    without one (e.g. Mario Kart 8). Two folders for one game: the one in Ryujinx's own list (14.8.21), then the newest.
    """
    found = {}
    listed = (ryujinx_index(ryu) if own_list else None) or {}

    try:
        folders = [d for d in Path(ryu).iterdir() if d.is_dir() and re.fullmatch(r"[0-9A-Fa-f]{16}", d.name)]
    except OSError:
        return {}

    for folder in folders:
        info = listed.get(folder.name.lower()) or ryujinx_folder_info(folder)

        if not info or info[1] not in (1, 3) or not (folder / "0").is_dir():
            continue

        title_id, kind = info
        rank = (folder.name.lower() in listed, 1 if kind == 1 else 0, newest_time(folder))

        if title_id not in found or rank > found[title_id][0]:
            found[title_id] = (rank, f"{folder.name}/0")

    return {title_id: sub for title_id, (rank, sub) in found.items()}


def add_detected_ryujinx(titles, ryu, suffix, settings=None, changes=None):
    """
    Fills in each title's Ryujinx folder on this device from ryujinx_detect (SwitchTitles.json itself is not changed).
    What Ryujinx recorded wins over a link that points at another game's folder; a link given as a full path is kept.
    Setting SwitchRyujinxAutoLink: false switches this off. 'changes' (a list) receives (title ID, old, new).
    """
    if settings is not None and not settings.get("SwitchRyujinxAutoLink", True):
        return titles

    if not ryu or not Path(ryu).is_dir():
        return titles

    detected = ryujinx_detect(ryu)
    owner = {ryujinx_folder_id(sub): title_id for title_id, sub in detected.items()}
    keys = ["Ryujinx" + suffix] + (["RyujinxPC", "RyujinxWindows"] if suffix == "" else [])

    for title_id, info in titles.items():                  # links that point at ANOTHER game's folder
        sub = ryujinx_sub(info, suffix)

        if sub and not re.match(r"^([A-Za-z]:[\\/]|/)", str(sub)):
            folder = ryujinx_folder_id(sub)

            if folder in owner and owner[folder] != title_id:
                for key in keys:
                    info.pop(key, None)

                if changes is not None:
                    changes.append((title_id, sub, None))

    for title_id, sub in detected.items():
        info = titles.setdefault(title_id, {"Name": title_id})
        current = ryujinx_sub(info, suffix)

        if current and (re.match(r"^([A-Za-z]:[\\/]|/)", str(current)) or ryujinx_folder_id(current) == ryujinx_folder_id(sub)):
            continue

        info["Ryujinx" + suffix] = sub

        if changes is not None:
            changes.append((title_id, current, sub))

    return titles


def switch_emulator_label(base):
    """The emulator a Switch source entry belongs to: SwitchEmulator, else the end of its name ('zEmu_Switch - Eden' -> Eden)."""
    if base.get("SwitchEmulator"):
        return str(base["SwitchEmulator"]).strip()

    name = str(base.get("Name", "")).strip()
    return name.rsplit(" - ", 1)[-1].strip() if " - " in name else (name or "Switch")


def same_path_key(path):
    """One spelling for comparing paths (Windows ignores case and accepts both slashes)."""
    return os.path.normcase(os.path.normpath(str(path)))


def expand_switch(config, platform):
    """
    Entries with  SwitchSource  (a yuzu / Eden / Suyu / Citron profile save folder) and/or
    SwitchRyujinxSource  (Ryujinx's bis/user/save folder) are SWITCH SOURCES, not games. Together they
    turn into ONE game per Switch title ("Switch - <name>"), however many emulators hold a copy of it:
      - the newest copy on this device is the one that is backed up / restored ("Source"),
      - every other emulator's copy is listed in SwitchCopies and kept in step with it (keep_copies_in_step),
        so whichever emulator you start, the same save is there.
    Each device uses its own paths (SwitchSourceSteamDeck ...) but the SAME game names, so the backups are
    shared between devices and between emulators.
    Ryujinx save folders that SwitchTitles.json does not map to a title yet are still backed up, as
    "Switch - Ryujinx other saves (<device>)" (setting SwitchRyujinxOtherSaves, default on).
    """
    settings = config.get("Settings", {})
    suffix = "" if platform == "Windows" else platform
    titles = load_switch_titles()

    # Ryujinx records which game each of its numbered save folders belongs to: use that (no hand linking needed)
    for game in config["Games"]:
        if game.get("SwitchRyujinxSource" + suffix):
            ryu = Path(expand_path(game["SwitchRyujinxSource" + suffix], settings, platform))
            add_detected_ryujinx(titles, ryu, suffix, settings)

            if settings.get("SwitchRyujinxAutoLink", True) and ryu.is_dir():
                ryujinx_folders_changed(ryu, titles, suffix, settings, platform, game.get("SwitchNameSuffix", ""))

    games = []
    primary, fallback = get_roots(settings, platform)
    backed_up = set()

    for root in (primary, fallback):
        if root and reachable(root):
            try:
                backed_up.update(name for name in game_folder_names(root) if name.startswith("Switch - "))
            except OSError:
                pass

    bases = []
    sources = []           # (entry, emulator, yuzu-type profile folder, Ryujinx folder) on this device
    groups = {}            # (title ID, name suffix) -> {"base", "candidates": [(path, emulator, kind)], "processes"}
    ryujinx_roots = []     # (Ryujinx save folder, its entry) for the "other saves" game

    for game in config["Games"]:
        if not any(key.startswith("SwitchSource") or key.startswith("SwitchRyujinxSource") for key in game):
            games.append(game)
            continue

        bases.append(game)
        label = switch_emulator_label(game)
        base_text = game.get("SwitchSource" + suffix)
        ryu_text = game.get("SwitchRyujinxSource" + suffix)
        base = Path(expand_path(base_text, settings, platform)) if base_text else None
        ryu = Path(expand_path(ryu_text, settings, platform)) if ryu_text else None

        if ryu:
            ryujinx_roots.append((ryu, game))

        sources.append((game, label, base, ryu))
        ids = set()

        if base and base.is_dir():
            ids.update(e.name.upper() for e in base.iterdir() if e.is_dir() and re.fullmatch(r"[0-9A-Fa-f]{16}", e.name))

        for title_id, info in titles.items():
            ryu_sub = ryujinx_sub(info, suffix)

            if f"Switch - {info.get('Name')}" in backed_up:
                ids.add(title_id)

            if ryu and ryu_sub and ryujinx_path(ryu, ryu_sub).exists():
                ids.add(title_id)

        for title_id in ids:
            groups.setdefault((title_id, game.get("SwitchNameSuffix", "")), {"base": game, "candidates": [], "processes": []})

    # Every title gets a place in EVERY emulator on this device (same name suffix), so whichever one you start has it.
    for (title_id, name_suffix), group in groups.items():
        info = titles.get(title_id, {})
        ryu_sub = ryujinx_sub(info, suffix)

        for game, label, base, ryu in sources:
            if game.get("SwitchNameSuffix", "") != name_suffix:
                continue

            for process in process_names(game):
                if process not in group["processes"]:
                    group["processes"].append(process)

            if base:
                group["candidates"].append((base / title_id, label, "yuzu"))

            if ryu and ryu_sub:
                group["candidates"].append((ryujinx_path(ryu, ryu_sub), label if label != "Switch" else "Ryujinx", "ryujinx"))

    extra = []

    for (title_id, name_suffix) in sorted(groups):
        group = groups[(title_id, name_suffix)]
        unique = {}

        for path, label, kind in group["candidates"]:
            seen = unique.get(same_path_key(path))

            if seen is None:
                unique[same_path_key(path)] = (path, label, kind)
            elif label not in seen[1].split(" + "):                    # Eden and Suyu sharing one folder = one copy
                unique[same_path_key(path)] = (seen[0], f"{seen[1]} + {label}", kind)

        candidates = list(unique.values())
        existing = [c for c in candidates if c[0].exists()]

        if len(existing) == 1:                                             # 14.8.10: nothing to compare
            source, source_label, _ = existing[0]
        elif existing:
            half = half_copies(title_id)                                   # 15.9.33
            source, source_label, _ = max(existing, key=lambda c: copy_age(c[0], half))
        elif candidates:
            usable = [c for c in candidates if c[0].parent.is_dir()]          # the emulator is installed here
            source, source_label, _ = (usable or candidates)[0]
        else:
            continue

        info = titles.get(title_id, {})
        virtual = {k: v for k, v in group["base"].items()
                   if not k.startswith("Switch") and not k.lower().startswith("process")}

        for number, process in enumerate(group["processes"]):
            virtual["Process" if number == 0 else f"ProcessEmulator{number}"] = process

        virtual["Name"] = f"Switch - {info.get('Name') or title_id}{name_suffix}"
        virtual["Source" + suffix] = str(source)
        virtual["Category"] = "Switch"
        virtual["Virtual"] = True
        virtual["SwitchTitleID"] = title_id
        virtual["SwitchEmulators"] = sorted({label for _, label, _ in candidates})
        virtual["SwitchSourceEmulator"] = source_label

        # Other emulators' copies: a yuzu-type title folder can be created inside an existing profile folder;
        # a Ryujinx folder only counts once Ryujinx has made it (Ryujinx keeps its own list of save folders).
        copies = []

        for path, label, kind in candidates:
            if same_path_key(path) == same_path_key(source):
                continue

            if path.exists() or (kind == "yuzu" and path.parent.is_dir()):
                copies.append({"path": str(path), "emulator": label})

        if copies:
            virtual["SwitchCopies"] = copies

        extra.append(virtual)

    if settings.get("SwitchRyujinxOtherSaves", True) and ryujinx_roots:
        device_name = get_device_name(settings, platform)
        mapped = {ryujinx_folder_id(ryujinx_sub(info, suffix) or "") for info in titles.values()} - {""}
        done = set()

        for ryu, base_game in ryujinx_roots:
            if same_path_key(ryu) in done or not ryu.is_dir():
                continue

            done.add(same_path_key(ryu))

            try:
                folders = [e.name.lower() for e in ryu.iterdir() if e.is_dir()]
            except OSError:
                continue

            if not any(folder not in mapped for folder in folders):
                continue

            other = {k: v for k, v in base_game.items() if not k.startswith("Switch")}
            other["Name"] = f"Switch - Ryujinx other saves ({device_name})" + (f" {len(done)}" if len(done) > 1 else "")
            other["Source" + suffix] = str(ryu)
            other["Exclude"] = list(other.get("Exclude", [])) + [f"{folder}/*" for folder in sorted(mapped)]
            other["Category"] = "Switch"
            other["Virtual"] = True
            other["SwitchOtherSaves"] = True
            extra.append(other)

    config["Games"] = games + extra
    config["_SwitchBases"] = bases
    return config


def half_copies_file(title_id):
    return state_path(f"half-copy-{safe_name(str(title_id).upper())}.json")


def half_copies(title_id):
    """
    15.9.33 (TODO 343): {place: [[file, size, date], ...]} of the emulators' copies that keep_copies_in_step began to replace and did not finish (Steam's Exit game, a power
    cut), or could not replace: the files of the save and those that were there. Such a copy is never taken as the newest save, however new it looks, until it holds a file that is
    neither: then you played there. (Not one date: with a clock that was ahead, real play counted as old.)
    """
    try:
        with open(half_copies_file(title_id), "r", encoding="utf-8") as f:
            data = json.load(f)
        return {k: v for k, v in data.items() if isinstance(v, list)} if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def note_half_copies(title_id, notes):
    """Never raises: without the note the copies are kept in step as before."""
    path = half_copies_file(title_id)

    try:
        if notes:
            write_json_atomic(path, notes)
        else:
            path.unlink(missing_ok=True)
    except OSError as error:
        plog.warning("The note about unfinished emulator copies could not be written (%s)", error)


def file_marks(path):
    """[[file, size, date]] of a save folder, without what an emulator writes when a game only starts."""
    marks = []

    for name, file in list_files(Path(path), [], []).items():
        if name not in EMULATOR_RECORDS and not name.endswith(COPY_TEMP):
            stat = file.stat()
            marks.append([name, stat.st_size, stat.st_mtime])

    return marks


def is_half_copy(path, half):
    known = half.get(same_path_key(path))

    if known is None:
        return False

    try:
        return all(any(name == n and size == s and abs(when - t) <= 2 for n, s, t in known) for name, size, when in file_marks(path))
    except (OSError, TypeError, ValueError):
        return True


def copy_age(path, half):
    """What the newest of several copies is chosen by: (is it whole?, newest file date)."""
    return not is_half_copy(path, half), newest_time(path)


def newest_switch_copy(game, platform):
    """
    The same Switch game, with its Source moved to whichever emulator's copy is newest RIGHT NOW.
    Games.json is read before the game starts, so after playing in another emulator its copy is the
    newest one; this makes sure that copy is the one backed up (and copied to the others), not the old one.
    """
    copies = game.get("SwitchCopies")

    if not copies:
        return game

    suffix = "" if platform == "Windows" else platform
    entries = [{"path": game.get("Source" + suffix, ""), "emulator": game.get("SwitchSourceEmulator") or "emulator"}]
    entries += list(copies)

    half = half_copies(game.get("SwitchTitleID"))

    def age(entry):
        path = Path(str(entry["path"]))
        return copy_age(path, half) if path.exists() else (False, -1)

    best = max(entries, key=age)              # a tie keeps the current Source (it is first)

    if best is entries[0]:
        return game

    log.info("%s: %s has the newest copy - using it.", game["Name"], best.get("emulator"))
    newer = dict(game)
    newer["Source" + suffix] = str(best["path"])
    newer["SwitchSourceEmulator"] = best.get("emulator")
    newer["SwitchCopies"] = [e for e in entries if e is not best]
    return newer


def keep_copies_in_step(game, settings, platform, device_name, backup_root=None, restored=False):
    """
    Makes every other emulator's copy of a Switch game the same as the game's save (the newest copy).
    Before a copy is replaced, its files go into the game's Versions as '<date>__<device>__Unify-<emulator>',
    so nothing is lost. Setting SwitchUnify: false switches this off; SwitchUnifyHold: ["<title ID>", ...] leaves
    those games alone. restored=True (14.8.19): the game's own copy was just fetched or restored, so it is the right
    one even when another emulator's old copy has a newer date. Returns how many copies were updated.
    """
    if not game.get("SwitchCopies") or not settings.get("SwitchUnify", True):
        return 0

    if not restored and shrunk(device_name, game["Name"]):
        return 0                                            # 16.0: the other emulators keep the save from before until you choose

    if str(game.get("SwitchTitleID", "")).upper() in {str(t).upper() for t in settings.get("SwitchUnifyHold") or []}:
        return 0

    game = game if restored else newest_switch_copy(game, platform)
    copies = game.get("SwitchCopies") or []

    suffix = "" if platform == "Windows" else platform
    source = Path(str(game.get("Source" + suffix, "")))
    source_files = list_files(source, [], [])

    if not source_files:
        return 0

    if backup_root is None:
        backup_root, _ = choose_backup_root(settings, platform)

    updated = 0
    title_id = game.get("SwitchTitleID")
    before = half_copies(title_id)
    half = {k: v for k, v in before.items() if k != same_path_key(source)}      # the save itself: whole, or you played there since

    def as_the_save(files):
        return set(files) == set(source_files) and all(quick_same(source_files[r], files[r]) for r in source_files)

    for copy in copies:                                     # 15.9.33: noted before the first file goes, all of them: a fetched or restored save may be the older one
        target = Path(copy["path"])

        try:
            target_files = list_files(target, [], [])

            if as_the_save(target_files):
                half.pop(same_path_key(target), None)
            elif target_files and not another_games_save(game["Name"], source_files, target_files) or not target_files:
                half[same_path_key(target)] = file_marks(source) + file_marks(target)
        except OSError:
            continue

    if half != before:
        note_half_copies(title_id, half)

    for copy in copies:
        target = Path(copy["path"])
        label = safe_name(str(copy.get("emulator") or "emulator"))

        if game_opened():                                   # 15.9.36: its note (half) stays: an older copy never counts as the newest save, and the next look does it
            log.warning("%s: something was started just now, so %s's copy is brought in step later.", game["Name"], label)
            break

        try:
            target_files = list_files(target, [], [])

            if as_the_save(target_files):
                continue

            if another_games_save(game["Name"], source_files, target_files):
                log.warning("%s: %s's copy has none of this save's files - one of them is another game's save. Left alone.",
                            game["Name"], label)
                continue

            versions = game_dir(backup_root, game["Name"]) / "Versions" if backup_root else None

            if target_files and versions and kept_already(versions, target_files, game, settings):
                pass                                        # 15.9.0: this very save is in Versions
            elif target_files:
                if backup_root is None:
                    log.warning("%s: no backup folder for a safety copy - %s's copy was left alone.", game["Name"], label)
                    continue

                snapshot = versions / make_stamp(
                    f"{safe_name(device_name)}__Unify-{label}")

                for relative, path in target_files.items():
                    (snapshot / relative).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(path, snapshot / relative)

            mirror_folder(source, target)
            half.pop(same_path_key(target), None)
            note_half_copies(title_id, half)
            updated += 1
            log.info("%s: %s's copy now matches the newest save.", game["Name"], label)
        except OSError as error:
            log.warning("%s: could not update %s's copy (%s) - left as it was.", game["Name"], label, error)

    return updated


def write_switch_titles(data):
    write_json_atomic(SWITCH_TITLES_FILE, data, ensure_ascii=False)        # 15.2.0: was written in place


def read_switch_raw():
    try:
        with open(SWITCH_TITLES_FILE, "r", encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


EMULATOR_TITLES_FILE = SCRIPT_DIR / "EmulatorTitles.json"


def load_emulator_titles():
    """EmulatorTitles.json: { "RPCS3": { "BLUS30443": "Demon's Souls" }, "PPSSPP": { ... } }"""
    try:
        with open(EMULATOR_TITLES_FILE, "r", encoding="utf-8-sig") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}

    return {label: names for label, names in data.items() if not label.startswith("_") and isinstance(names, dict)}


def pergame_name(names, folder):
    """The folder name, its first 9 characters (PSP/PS3 IDs) or first 16 (Switch) can be listed."""
    return names.get(folder) or names.get(folder[:9]) or names.get(folder[:16])


def pergame_code(together, folder):
    """16.7: the game that a folder belongs to: what PerGameGroup finds at the start of its name, else the folder is a game of its own."""
    found = re.match(together, folder)
    return found[0] if found else folder


def group_folders(game):
    """16.7: the folders on this device of a game that has one for each of its saves (PS3, PSP), as they are now; [] = any other game."""
    if not game or not game.get("PerGameBase"):
        return []

    try:
        with os.scandir(game["PerGameBase"]) as listing:
            return [Path(e.path) for e in sorted(listing, key=lambda e: e.name) if fnmatch.fnmatch(e.name.lower(), game["Include"][0][:-2].lower()) and e.is_dir()]
    except OSError:
        return []


def expand_pergame(config, platform):
    """
    A Games.json entry with  PerGameSource  (and PerGameSourceSteamDeck ...) and  PerGameLabel  turns
    into one game per sub folder: 'RPCS3 - <name>'. Names come from EmulatorTitles.json; anything
    not named yet shows its folder name (name it with: python savemanager.py library).
    Optional: PerGameFilter (a regular expression the folder name must match); PerGameInner (16.6: the save folder inside it, "data/00000001").
    PerGameGroup (16.7): the start of the folder name that says which game it is ("[A-Z]{4}[0-9]{5}"): a PS3 or PSP game makes a folder for each save, and those are one game and one backup.
    Its Source is the whole folder, and Include names the folders of this game, so that a new save of it comes along by itself.
    16.6: a game that only the backups have (played on another device) is in the list too, as with the memory cards, so that it can be fetched.
    """
    settings = config.get("Settings", {})
    suffix = "" if platform == "Windows" else platform
    titles = load_emulator_titles()
    games = []
    extra = []
    bases = []

    for game in config["Games"]:
        if not any(key.startswith("PerGameSource") for key in game):
            games.append(game)
            continue

        bases.append(game)
        text = game.get("PerGameSource" + suffix)

        if not text:
            continue

        label = game.get("PerGameLabel") or game["Name"]
        base = Path(expand_path(text, settings, platform))
        pattern = game.get("PerGameFilter") or r".+"
        names = titles.get(label, {})

        if not base.is_dir():
            continue

        inner = game.get("PerGameInner") or ""
        here = [d for d in sorted(base.iterdir()) if re.fullmatch(pattern, d.name) and (d / inner).is_dir()]
        together = game.get("PerGameGroup")

        if together:
            here = [base / code for code in dict.fromkeys(pergame_code(together, d.name) for d in here)]
        codes = {safe_name(f"{label} - {name}"): code for code, name in names.items()}
        known = {safe_name(f"{label} - {pergame_name(names, d.name) or d.name}") for d in here}

        for folder in sorted(backed_up_names(config, platform)):
            code = codes.get(folder) or folder[len(label) + 3:]

            if folder.startswith(f"{label} - ") and folder not in known and re.fullmatch(pattern, code) and (folder in codes or pattern != r".+"):
                here.append(base / code)

        for folder in here:
            virtual = {k: v for k, v in game.items() if not k.startswith("PerGame")}
            virtual["Name"] = f"{label} - {pergame_name(names, folder.name) or folder.name}"
            virtual["Source" + suffix] = str(folder / inner)

            if together:
                virtual["Source" + suffix], virtual["PerGameBase"] = str(base), str(base)
                virtual["Include"] = [re.sub(r"([\[*?])", r"[\1]", folder.name) + ("*/*" if re.fullmatch(together, folder.name) else "/*")]

            virtual["Category"] = label
            virtual["Virtual"] = True
            virtual["PerGameLabel"] = label
            virtual["EntryName"] = game["Name"]             # 15.9.35, see entry_games
            virtual["PerGameFolder"] = folder.name
            extra.append(virtual)

    config["Games"] = games + extra
    config["_PerGameBases"] = bases
    return config


def backed_up_names(config, platform):
    """16.6: the names of all backup folders, for the entries that stand for many games. Asked once for one reading of Games.json."""
    if "_BackedUp" not in config:
        found = set()

        for root in get_roots(config.get("Settings", {}), platform):
            if root and reachable(root):
                try:
                    found.update(game_folder_names(root))
                except OSError:
                    pass

        config["_BackedUp"] = found

    return config["_BackedUp"]


def perfile_files(game, base):
    """{name: file} of an entry with a game for each file. PerFileDeep (16.6): also one folder deeper, where RetroArch sorts by core: 'mGBA ~ Fire Emblem'."""
    base, pattern = Path(base), game.get("PerFileGlob") or "*"
    files = {p.stem: p for p in sorted(base.glob(pattern)) if p.is_file()}
    return {**files, **{f"{p.parent.name} ~ {p.stem}": p for p in sorted(base.glob("*/" + pattern)) if p.is_file()}} if game.get("PerFileDeep") else files


def expand_perfile(config, platform):
    """
    A Games.json entry with  PerFileSource  (and PerFileSourceSteamDeck ...), PerFileGlob ("*.mcd") and PerFileLabel
    turns into one game per FILE: 'DuckStation - Parasite Eve_1'. Every file is backed up, restored and kept in step
    between devices on its own, so a card changed on the PC and a different card changed on the Deck never clash.
    Files that exist only on the NAS (made on another device) also appear, so they can be pulled to this one.
    """
    settings = config.get("Settings", {})
    suffix = "" if platform == "Windows" else platform
    games = []
    extra = []
    backed_up = backed_up_names(config, platform) if any(game.get("PerFileSource" + suffix) for game in config["Games"]) else set()      # 15.9.1

    for game in config["Games"]:
        if not any(key.startswith("PerFileSource") for key in game):
            games.append(game)
            continue

        text = game.get("PerFileSource" + suffix)

        if not text:
            continue

        label = game.get("PerFileLabel") or game["Name"]
        pattern = game.get("PerFileGlob") or "*"
        extension = os.path.splitext(pattern)[1]            # "*.mcd" -> ".mcd"
        base = Path(expand_path(text, settings, platform))
        files = {}

        if base.is_dir():
            files = perfile_files(game, base)

        known = {safe_name(f"{label} - {stem}") for stem in files}      # 16.6: "Bros..sav" has the folder "Bros": that is no second game

        for folder in backed_up:                           # a file another device made: not here yet
            if extension and folder.startswith(f"{label} - ") and folder not in known:
                stem = folder[len(label) + 3:]
                above, _, name = stem.rpartition(" ~ ") if game.get("PerFileDeep") else ("", "", stem)
                files[stem] = base / above / (name + extension)

        for stem in sorted(files):
            virtual = {k: v for k, v in game.items() if not k.startswith("PerFile")}
            virtual["Name"] = f"{label} - {stem}"
            virtual["Source" + suffix] = str(files[stem])
            virtual["Category"] = label
            virtual["Virtual"] = True
            virtual["PerFileLabel"] = label
            virtual["EntryName"] = game["Name"]
            extra.append(virtual)

    config["Games"] = games + extra
    return config


KNOWN_GAMES = {}                                            # 16.0: (platform, device) -> the games of Games.json as they were read last: a linked game finds its other entries there


def expand_games(config, platform):
    config = expand_perfile(expand_pergame(expand_switch(config, platform), platform), platform)
    KNOWN_GAMES[platform, get_device_name(config.get("Settings", {}), platform)] = config["Games"]
    return config


def known_games(settings, platform):
    """16.0: all games of this device, for what gets only the settings."""
    key = platform, get_device_name(settings, platform)

    if key not in KNOWN_GAMES:
        try:
            expand_games(load_config(), platform)
        except (OSError, ValueError):
            pass

        KNOWN_GAMES.setdefault(key, [])

    return KNOWN_GAMES[key]


def cmd_library(args, config, platform):
    """Lists the per-game emulator folders found here and lets you name the unnamed ones (EmulatorTitles.json)."""
    found = [g for g in config["Games"] if g.get("PerGameFolder")]

    if not found:
        print("No per-game emulator folders found. Add an entry with PerGameSource / PerGameSourceSteamDeck and PerGameLabel.")
        return 0

    titles = load_emulator_titles()
    unnamed = []
    print()

    for game in sorted(found, key=lambda g: g["Name"].lower()):
        label = game["PerGameLabel"]
        folder = game["PerGameFolder"]
        named = pergame_name(titles.get(label, {}), folder) is not None
        print(f"  {label:<10} {folder:<28} {game['Name'] if named else '(not named yet)'}")

        if not named:
            unnamed.append((label, folder))

    while unnamed:
        print()

        for number, (label, folder) in enumerate(unnamed, start=1):
            print(f"  {number:>2}  {label}: {folder}")

        pick = ask("Name which one? (number, Enter = finish): ").strip()

        if not (pick.isdigit() and 1 <= int(pick) <= len(unnamed)):
            break

        label, folder = unnamed[int(pick) - 1]
        name = ask(f"Game name for {folder}: ").strip()

        if name:
            try:
                with open(EMULATOR_TITLES_FILE, "r", encoding="utf-8-sig") as f:
                    data = json.load(f)
            except (OSError, ValueError):
                data = {}

            data.setdefault(label, {})[folder] = name

            write_json_atomic(EMULATOR_TITLES_FILE, data, ensure_ascii=False)    # 15.2.0: was written in place

            unnamed.remove((label, folder))
            print("Saved. Restart the program to see the new name.")

    return 0


def cmd_switch(args, config, platform):
    """
    Lists the Switch games found on this device, lets you name unknown title IDs, and lets you link
    Ryujinx's numbered save folders to games (all saved in SwitchTitles.json).
    """
    settings = config.get("Settings", {})
    suffix = "" if platform == "Windows" else platform
    titles = load_switch_titles()
    found = [g for g in config["Games"] if g.get("SwitchTitleID")]
    unknown = []
    print()

    if not found:
        print("No Switch saves found yet (add a game entry with SwitchSource / SwitchSourceSteamDeck).")

    for game in sorted(found, key=lambda g: g["Name"].lower()):
        title_id = game["SwitchTitleID"]
        known = title_id in titles and str(titles[title_id].get("Name", "")).upper() not in ("", title_id)
        source = resolve_source(game, settings, platform)
        print(f"  {title_id}  {game['Name'] if known else '(unknown - not named yet)'}   {format_time(newest_time(source)) if source else ''}")

        if not known:
            unknown.append(title_id)

    while unknown:
        print()

        for number, title_id in enumerate(unknown, start=1):
            print(f"  {number}  {title_id}")

        pick = ask("Name which one? (number or title ID, optionally followed by the name; Enter = skip): ").strip()
        match = re.fullmatch(r"([0-9A-Fa-f]{16}|\d{1,3})\s*[,;:=-]?\s*(.*)", pick)

        if not match:
            if pick:
                print("Type the number from the list (or the 16-character title ID), e.g.  1  or  1, Pokemon Brilliant Diamond")
            break

        key, name = match.group(1), match.group(2).strip()

        if len(key) == 16:
            if key.upper() not in unknown:
                print(f"{key.upper()} is not in the list above.")
                continue

            title_id = key.upper()
        elif 1 <= int(key) <= len(unknown):
            title_id = unknown[int(key) - 1]
        else:
            print(f"There is no number {key} in the list.")
            continue

        if not name:
            name = ask(f"Game name for {title_id}: ").strip()

        if name:
            data = read_switch_raw()
            entry = data.get(title_id)
            entry = dict(entry) if isinstance(entry, dict) else {}
            entry["Name"] = name                              # other keys (Ryujinx links) are kept
            data[title_id] = entry
            write_switch_titles(data)
            titles = load_switch_titles()
            unknown.remove(title_id)
            print(f"Saved: {name}")

    # Ryujinx save folders (numbered, different on every install): Ryujinx itself records which game each
    # belongs to, so they are linked automatically; only folders it says nothing about are asked about.
    for base in config.get("_SwitchBases", []):
        text = base.get("SwitchRyujinxSource" + suffix)

        if not text:
            continue

        ryu = Path(expand_path(text, settings, platform))

        if not ryu.is_dir():
            continue

        changes = []
        add_detected_ryujinx(titles, ryu, suffix, settings, changes)
        detected = ryujinx_detect(ryu) if settings.get("SwitchRyujinxAutoLink", True) else {}

        if detected:
            print()
            print(f"Ryujinx save folders found automatically ({len(detected)} game(s), read from Ryujinx itself):")

            for title_id, sub in sorted(detected.items(), key=lambda item: titles.get(item[0], {}).get("Name", item[0]).lower()):
                print(f"  {ryujinx_folder_id(sub)}  {titles.get(title_id, {}).get('Name', title_id)}")

            for title_id, old, new in changes:
                if new is None:
                    print(f"  (ignored a saved link of {titles.get(title_id, {}).get('Name', title_id)} to {old}: "
                          f"Ryujinx says that folder belongs to another game)")

        mapped = {ryujinx_folder_id(ryujinx_sub(info, suffix) or "") for info in titles.values()}

        while True:
            loose = []

            for d in sorted(ryu.iterdir()):
                if d.is_dir() and (d / "0").is_dir() and d.name.lower() not in mapped:
                    info = ryujinx_folder_info(d)

                    if info and info[1] not in (1, 3):              # download caches / system saves: nothing to link
                        continue

                    loose.append(d)

            if not loose:
                break

            print()
            print("Ryujinx save folders not linked to a game yet (newest first = the game you played last):")
            loose.sort(key=newest_time, reverse=True)

            for number, folder in enumerate(loose, start=1):
                print(f"  {number}  {folder.name}   last changed {format_time(newest_time(folder))}")

            pick = ask("Link which folder? (list number or the folder name, Enter = finish): ").strip()

            if re.fullmatch(r"[0-9A-Fa-f]{16}", pick):                 # a folder NAME (it is all digits, so check first)
                matches = [d for d in loose if d.name.lower() == pick.lower()]

                if not matches:
                    print(f"{pick} is not in the list above (already linked, or not a Ryujinx save folder).")
                    continue

                folder = matches[0]
            elif pick.isdigit() and 1 <= int(pick) <= len(loose):
                folder = loose[int(pick) - 1]
            else:
                if pick:
                    print("Type the number at the start of the line, or the whole folder name.")
                break

            print(f"\nFolder {folder.name} (last changed {format_time(newest_time(folder))})")
            known_titles = sorted(titles.items(), key=lambda item: item[1].get("Name", "").lower())
            print()

            for number, (title_id, info) in enumerate(known_titles, start=1):
                print(f"  {number:>2}  {info.get('Name')}")

            choice = ask("Which game is this? (number, or type a title ID): ").strip()
            title_id = None

            if re.fullmatch(r"[0-9A-Fa-f]{16}", choice):
                title_id = choice.upper()
            elif choice.isdigit() and 1 <= int(choice) <= len(known_titles):
                title_id = known_titles[int(choice) - 1][0]

            if title_id:
                data = read_switch_raw()
                entry = data.get(title_id, {"Name": titles.get(title_id, {}).get("Name") or title_id})
                entry = {"Name": entry} if isinstance(entry, str) else dict(entry)
                entry["Ryujinx" + suffix] = f"{folder.name}/0"
                data[title_id] = entry
                write_switch_titles(data)
                titles = add_detected_ryujinx(load_switch_titles(), ryu, suffix, settings)
                mapped.add(folder.name.lower())
                print(f"Linked folder {folder.name} to {entry.get('Name') or title_id}.")

    return 0


def put_away(settings, platform):
    """
    15.9.30 (TODO 16): the names of the games that you put away (Settings.PutAway, shared by all devices): gone from the lists, Backup all and Sync all. Their entry,
    save and backups stay, and a game that you play is backed up as always. One that waits for your choice here counts as not put away until you chose.
    """
    away = settings.get("PutAway")

    if not isinstance(away, dict) or not away:
        return set()

    device_name = get_device_name(settings, platform)
    return set(away) - set(waiting_conflicts(device_name)) - set(step_waiting(device_name))


def available_games(games, settings, platform, away=False):
    """Only games that have a save path on THIS device, without the ones that you put away (away=True: those as well)."""
    gone = set() if away else put_away(settings, platform)
    return [g for g in games if g["Name"] not in gone and resolve_source(g, settings, platform)]


def put_game_away(game, config, back=False):
    """Puts a game away on every device, or takes it back. Changes one line in the settings, nothing else. Returns what happened, in words."""
    name = game["Name"]

    def change(data):
        away = data.setdefault("Settings", {}).setdefault("PutAway", {})

        if back:
            away.pop(name, None)
        else:
            away[name] = datetime.now().strftime("%Y-%m-%d")

        if not away:
            del data["Settings"]["PutAway"]

    if edit_games_json(change) is None:
        return "Nothing was changed."

    config.setdefault("Settings", {})
    away = dict(config["Settings"].get("PutAway") or {})
    away.pop(name, None) if back else away.update({name: "now"})
    config["Settings"]["PutAway"] = away
    plog.info("AWAY     %s: %s", name, "taken back" if back else "put away")
    return (f"{name} is back in the lists, Backup all and Sync all." if back else
            f"{name} is put away on every device: not in the lists, Backup all and Sync all any more. Its save and all backups stay. It is in the list of hidden games: main menu V, then H.")


MENU_NEEDS = set()                                          # 15.2.0 (TODO 202): names that need a choice, set by the main menu


MENU_AWAY = set()                                           # 15.9.30: the games that you put away
MENU_WAITS = set()                                          # 15.9.29 (TODO 128): backups made here that are not on the NAS yet
MENU_UNSAVED = set()                                        # ... and saves of the page on the screen that are newer than their backup
MARK_SECONDS = 0.6                                          # a page of a list never waits longer than this for its marks
MARK_READ_BYTES = 32 * 1024 * 1024


def played_since(game, settings, platform, device_name):
    """
    15.9.29: is the save here newer than its last backup? Only files of this device: the dates first, and only for a newer file the content (a game that
    writes the same save again has nothing to back up). False when it is not known: no backup on record here, or a big save.
    """
    game = newest_switch_copy(game, platform)
    save_set, (_, fallback) = get_save_set(game, settings, platform), get_roots(settings, platform)
    files = save_set.files(game.get("Include", []), list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))) if save_set else {}

    if not files or not fallback:
        return False

    seen = [path.stat() for path in files.values()]
    own = read_meta(game_dir(fallback, game["Name"]))
    recent = next((when for when, name, _ in load_recent(device_name) if name == game["Name"]), None)
    known = max((t for t in (backup_time(own), backup_time({"last_backup": recent})) if t), default=None)

    if known is None or max(s.st_mtime for s in seen) <= known + TIME_TOLERANCE_SECONDS or sum(s.st_size for s in seen) > MARK_READ_BYTES:
        return False

    return folder_digest(files) not in (own.get("digest"), get_base(device_name, game["Name"]))


def look_at_page(games, config, platform):
    """15.9.29: notes in MENU_UNSAVED which games of one page of a list are not backed up since they were played. What is not known in time gets no mark."""
    from concurrent.futures import ThreadPoolExecutor, wait
    settings, found = config.get("Settings", {}), set()
    device_name = get_device_name(settings, platform)
    pool, asked = ThreadPoolExecutor(max_workers=6), {}

    try:
        asked = {pool.submit(played_since, game, settings, platform, device_name): game["Name"] for game in games if game["Name"] not in MENU_NEEDS}

        for answer in wait(asked, timeout=MARK_SECONDS).done:
            if not answer.exception() and answer.result():
                found.add(asked[answer])
    finally:
        for answer in asked:
            answer.cancel()

        pool.shutdown(wait=False)

    MENU_UNSAVED.clear()
    MENU_UNSAVED.update(found)


def save_mark(name):
    """The one mark that counts most: a choice, a save that is not backed up, a backup that is not on the NAS."""
    return " [NEEDS YOU]" if name in MENU_NEEDS else " [NOT BACKED UP]" if name in MENU_UNSAVED else " [NOT ON THE NAS]" if name in MENU_WAITS else ""


def look_at_marks(config, platform):
    """What needs a choice and what waits for the NAS, from this device's own files (the main menu does the same by itself)."""
    device_name = get_device_name(config.get("Settings", {}), platform)

    try:
        sys.path.insert(0, str(SCRIPT_DIR))
        import sendwaiting
        waits = set(sendwaiting.here_only(sys.modules[__name__], config, platform))
        needs = {**waiting_conflicts(device_name), **step_waiting(device_name)}
    except Exception:
        plog.debug("marks: what waits is not known", exc_info=True)
        return

    MENU_WAITS.clear()
    MENU_WAITS.update(waits)
    MENU_NEEDS.clear()
    MENU_NEEDS.update(needs)


def marks(state, game):
    known = also_known(game)                                # 15.3.0: "Switch - 0100...  (Kirby and the Forgotten Land)"
    text = (f"  ({known})" if known else "") + save_mark(game["Name"])

    if game_flag(state, game, "Pinned"):
        text += " [P]"

    if game_flag(state, game, "Favourite"):
        text += " [F]"

    if game_flag(state, game, "Hidden"):
        text += " [H]"

    if game["Name"] in MENU_AWAY:
        text += " [PUT AWAY]"

    return text


LAST_PICKED = {}                                            # 15.9.26 (TODO 297): list title -> the game you chose there last, until the program ends


def pick_game(title, games, state, page_size=12, config=None, platform=None):
    """A numbered list with pages. Returns the chosen game or None. 15.9.26: opens on the page of the game that you chose there last."""
    pages = max(1, (len(games) + page_size - 1) // page_size)
    last = next((n for n, g in enumerate(games) if g["Name"] == LAST_PICKED.get(title)), 0)
    start = last // page_size * page_size                   # 15.2.0: a jump starts the page at the game found

    if not games:
        print(f"\n{title}: nothing to show.")
        return None

    while True:
        chunk = games[start:start + page_size]
        page = min(pages - 1, (start + page_size - 1) // page_size)
        print()
        print(f"{title}   (page {page + 1}/{pages}, {len(games)} games)")
        print("-" * 52)

        if config:
            look_at_page(chunk, config, platform)           # 15.9.29

        for number, game in enumerate(chunk, start=1):
            print(f" {number:>2}  {game['Name']}{marks(state, game)}")

        print("\n n next page    p previous page    0 back    or type part of a name to jump there")
        choice = ask("Select: ").strip().lower()

        if choice in ("0", "b", "q", ""):
            return None

        if choice == "n" and start + page_size < len(games):
            start += page_size
        elif choice == "p" and start > 0:
            start = max(0, start - page_size)
        elif choice.isdigit() and 1 <= int(choice) <= len(chunk):
            LAST_PICKED[title] = chunk[int(choice) - 1]["Name"]
            return chunk[int(choice) - 1]
        elif len(choice) > 1 or choice.isalpha() and choice not in "npbq":             # 15.2.0 (TODO 163): jump
            names = [f"{g['Name']} {also_known(g)}".lower() for g in games]
            found = next((n for n, name in enumerate(names) if name.startswith(choice)), None)
            found = found if found is not None else next((n for n, name in enumerate(names) if choice in name), None)

            if found is None:
                print(f"  No game here has '{choice}' in its name.")
            else:
                start = found


def together_lines(name, settings, platform, device_name):
    """16.0: the play time of all devices, and of both names of a linked game, from files of this device only (nothing waits for the NAS); [] when it says nothing new."""
    try:
        play = play_time()
        config = expand_games(load_config(), platform) if settings.get("StepGroups") else {}
        devices, names = play.together(sys.modules[__name__], device_name, name, play.linked(sys.modules[__name__], config, platform))
    except Exception:
        plog.debug("the play time of all devices is not known", exc_info=True)
        return []

    parts = lambda found: ", ".join(f"{one} {human_duration(seconds)}" for one, seconds in sorted(found.items()))
    lines = [f" Play time together : {human_duration(sum(devices.values()))} ({parts(devices)})"] if set(devices) - {device_name} or len(names) > 1 else []
    return lines + ([f"   as {one} : {human_duration(seconds)}" for one, seconds in sorted(names.items(), key=lambda item: -item[1])] if len(names) > 1 else [])


def show_details(game, settings, platform, device_name, state):
    print()
    print("=" * 52)
    print(f" {game['Name']}")
    print("=" * 52)
    print(f" Platform      : {game.get('Platform', '-')}")
    print(f" Categories    : {', '.join(game_categories(game, state)) or '-'}")
    save_set = get_save_set(game, settings, platform)
    print(f" Save folder   : {save_set.describe() if save_set else '-'}")
    print(f" Programs      : {', '.join(process_names(game)) or '(none set - timed backups only)'}")
    print(f" Pinned / Fav / Hidden : {game_flag(state, game, 'Pinned')} / "
          f"{game_flag(state, game, 'Favourite')} / {game_flag(state, game, 'Hidden')}")
    print(f" Last played here : {state['played'].get(game['Name'], '-')}")
    played = load_playtime(device_name).get(game["Name"], {})          # 14.7.6
    if played.get("short"):                                 # 15.2.0
        print(f" Short starts     : {played['short']} ended within {SHORT_SESSION} seconds (crashed or did not start?), last {played.get('last_short', '?').replace('T', ' ')}")

    print(f" Play time here   : {human_duration(played.get('seconds', 0))} in {played.get('count', 0)} session(s) "
          f"(counted since 14.7.6)")

    for line in together_lines(game["Name"], settings, platform, device_name):
        print(line)

    print(f" Status           : {play_status(state, game['Name'], played.get('last') or state['played'].get(game['Name']))}")
    primary, fallback = get_roots(settings, platform)

    for label, root in (("NAS", primary), ("Local", fallback)):
        if root and reachable(root):
            meta = read_meta(game_dir(root, game["Name"]))
            print(f" Last backup ({label}) : {meta.get('last_backup', '-')}  by {meta.get('last_device', '-')}")


GAME_HELP = {                                               # 15.9.26 (TODO 293): ? in the game menu; a test keeps it in step with the numbers
    1: "Start monitoring: for a game you start yourself, not from Steam. Backs up now, every few minutes while it runs, and when it closes.",
    2: "Backup now: this save goes to the NAS (or the local folder when the NAS is away). The save that was there becomes a version.",
    3: "Restore: choose an older version, of any device. Your save now is kept first; 9 brings it back.",
    4: "Details: the save folder, the program names, when it was backed up, play time.",
    5: "Pin: puts the game at the top of the main menu. The save is not touched.",
    6: "Favourites: stands under Favourites in the main menu. V, then F, shows all of them.",
    7: "Hide: leaves it out of the lists. It is still backed up.",
    8: "Category: the group it is shown under in Categories (main menu V, then C).",
    9: "Undo the last restore / pull: the save from before a restore or a fetch on this device comes back.",
    10: "Pin a version: that one is never deleted when old versions are cleared away.",
    11: "List versions: every kept save with its date, device and how far it is; compare two of them, or put one back.",
    12: "Export: a zip of the save, to keep or give away.",
    13: "Status: playing, finished or dropped; only a note for yourself.",
    14: "Get the other device's save now: fetches it when it is newer. Asks when both devices changed the save.",
    15: "Edit: the save folder, which files count, how many versions are kept, the program names. Shows old and new before it writes.",
    16: "Put away: for a game you are done with. Gone from the lists, Backup all and Sync all on every device; its save and backups stay. 16 again takes it back.",
    0: "Back to the menu before."}


def look_at_versions(game, config, platform):
    """Game menu 11, and More tools (16.0)."""
    shown = argparse.Namespace(game=game["Name"], versions=[])
    cmd_versions(shown, config, platform)
    pair = ask("\nCompare two? Type two numbers (e.g. 2 1). Put one back? Type its number. Enter = back: ").split()

    if len(pair) == 2:
        cmd_versions(argparse.Namespace(game=game["Name"], compare=pair), config, platform)
    elif len(pair) == 1:                                    # 16.0
        found = _pick_version(shown.versions, pair[0])
        print("\n" + (restore_one(version_row(*found), config, platform, ask_restore)["text"] if found else "There is no version with that number. Nothing was changed."))


def game_menu(game, config, platform):
    settings = config.get("Settings", {})
    device_name = get_device_name(settings, platform)

    while True:
        state = load_menu_state(device_name)
        print()
        print("=" * 52)
        print(f" {game['Name']}{marks(state, game)}")
        print("=" * 52)
        print(" 1  Start monitoring (timed backups + backup when it closes)")
        print(" 2  Backup now")
        print(" 3  Restore")
        print(" 4  Details")
        print(f" 5  {'Unpin' if game_flag(state, game, 'Pinned') else 'Pin'}")
        print(f" 6  {'Remove from favourites' if game_flag(state, game, 'Favourite') else 'Add to favourites'}")
        print(f" 7  {'Unhide' if game_flag(state, game, 'Hidden') else 'Hide'}")
        print(f" 8  Set category (now: {', '.join(game_categories(game, state)) or '-'})")
        print(" 9  Undo the last restore / pull on this device")
        print("10  Pin / unpin a version (never deleted)")
        print("11  List versions (NAS + local) / compare two / put one back")
        print("12  Export the save to a zip")
        print("13  Status: playing / finished / dropped (now: "
              + play_status(state, game["Name"], load_playtime(device_name).get(game["Name"], {}).get("last")
                            or state["played"].get(game["Name"])) + ")")
        print("14  Get the other device's save now")
        print("15  Edit this game (save folder, files, versions, program names)")
        gone = game["Name"] in put_away(settings, platform)
        print("16  " + ("Take it back into the lists, Backup all and Sync all (every device)" if gone else
                       "Put it away on every device (out of the lists, Backup all, Sync all; nothing is deleted)"))
        print(" ?  What each line does")
        print(" 0  Back")
        choice = ask("\nSelect: ").strip()

        if choice in ("0", ""):
            return
        elif choice == "?":
            print()

            for number, text in GAME_HELP.items():
                print(textwrap.fill(text, 84, initial_indent=f" {number:>2}: ", subsequent_indent="     "))

            ask("\nPress Enter to continue...")
        elif choice == "1":
            monitor_game(game, config, platform)
            ask("\nPress Enter to continue...")
        elif choice == "2":
            cmd_backup(argparse.Namespace(game=game["Name"], skip=[], platform=None, dry_run=False, force_nas=False),
                       config, platform)
            ask("\nPress Enter to continue...")
        elif choice == "3":
            cmd_restore(argparse.Namespace(game=game["Name"]), config, platform)
            ask("\nPress Enter to continue...")
        elif choice == "4":
            show_details(game, settings, platform, device_name, state)
            ask("\nPress Enter to continue...")
        elif choice == "5":
            set_flag(device_name, game, "Pinned", not game_flag(state, game, "Pinned"))
        elif choice == "6":
            set_flag(device_name, game, "Favourite", not game_flag(state, game, "Favourite"))
        elif choice == "7":
            set_flag(device_name, game, "Hidden", not game_flag(state, game, "Hidden"))
        elif choice == "8":
            text = ask("Category (comma separated, empty = use the platform): ").strip()
            set_category(device_name, game, text)
        elif choice == "9":
            undo_last_restore(game, config, platform)
            ask("\nPress Enter to continue...")
        elif choice == "10":
            pin_version_menu(game, config, platform)
            ask("\nPress Enter to continue...")
        elif choice == "11":                                # 14.7.3
            look_at_versions(game, config, platform)
            ask("\nPress Enter to continue...")
        elif choice == "12":
            cmd_export(argparse.Namespace(game=game["Name"], to=None), config, platform)
            ask("\nPress Enter to continue...")
        elif choice == "14":                                # 14.8.1
            def ask_side(g, details):
                print("\n" + conflict_text(g, details, device_name))
                print("\n" + "\n".join(compare_lines(g, details.get("remote_files", {}), details.get("local_files", {}),      # 16.0: as in NEEDS YOU
                                                     (f"N: from {details.get('device')}", "M: mine, this device"))
                                       + why_lines(conflict_why(g, settings, platform, device_name, details))) + "\n")       # 15.9.1
                third = before_line(details)                # 16.0
                print(f"S = {third}\n" if third else "", end="")
                answer = ask(f"{'This save holds much less than before' if shrunk(device_name, g['Name']) else 'Both devices changed this save'}.  N = use the one from {details.get('device')} (yours goes to Versions)   "
                             f"M = keep mine   {'S = the save from before   ' if third else ''}Enter = decide later: ").strip().lower()
                return {"n": "nas", "m": "mine", "s": "before" if third else None}.get(answer)

            solving = own_part("solving")
            print("\n" + solving.choice_on_screen(sys.modules[__name__], game, config, platform, ask_side, solving.typed(sys.modules[__name__]), pull_now))      # 16.0
            ask("\nPress Enter to continue...")
        elif choice == "16":
            print("\n" + put_game_away(game, config, back=game["Name"] in put_away(settings, platform)))
            MENU_AWAY.clear()
            MENU_AWAY.update(put_away(settings, platform))
            ask("\nPress Enter to continue...")
        elif choice == "15":                                # 15.9.6
            run_module("editgame", config, platform, argparse.Namespace(entry=game))
        elif choice == "13":                                # 14.7.6
            pick = ask("P = playing   F = finished   D = dropped   A = automatic (from when it was last played): ").strip().lower()

            if pick in PLAY_STATUS:
                set_flag(device_name, game, "Status", PLAY_STATUS[pick])
            elif pick == "a":
                set_flag(device_name, game, "Status", "")


def monitor_game(game, config, platform):
    """
    The BackupService: back up now, then every BackupIntervalMinutes while the game runs,
    and once more when it closes. Use it for games you start yourself (not through Steam's
    launch option). Ctrl+C stops it after a final backup.
    """
    settings = config.get("Settings", {})
    device_name = get_device_name(settings, platform)
    name = game["Name"]
    names = process_names(game)
    minutes = float(game.get("BackupIntervalMinutes") or settings.get("BackupIntervalMinutes", 5) or 0)
    interval = minutes * 60
    setup_logging("Service-" + name, device_name)
    record_played(device_name, name)
    log.info("Monitoring %s on %s", name, device_name)
    log.info("Watching for: %s", ", ".join(names) if names else "(no program names set - timed backups only; Ctrl+C to stop)")
    log.info("Timed backups every %s minute(s)", f"{minutes:g}" if interval else "- never")

    def backup(reason):
        with BACKUP_LOCK:
            result, nas_status = post_game_backup(game, settings, platform, device_name)

        log.info("%s: %s | NAS: %s", reason, result, nas_status)

    try:
        if not pre_launch_check(game, settings, platform, device_name):
            log.info("Cancelled.")
            return 1
    except Exception:
        log.exception("Cloud check failed - carrying on")

    backup("Starting backup")
    seen = False
    closed = False
    next_backup = time.time() + interval if interval else None

    try:
        while True:
            running = process_running_any(names) if names else True

            if running:
                seen = True
            elif seen:
                closed = True
                break

            if next_backup and time.time() >= next_backup:
                if running:
                    backup("Timed backup")

                next_backup = time.time() + interval

            remaining = max(0, int(next_backup - time.time())) if next_backup else 0
            state_text = "running" if (running and names) else ("waiting for the game to start" if names else "monitoring")
            line = f"{name} | {state_text}" + (f" | next backup in {remaining // 60:02d}:{remaining % 60:02d}" if next_backup else "")

            if BIG_STATE.get("pressed") and not (running and names):                         # 15.4.0
                line += " | B three times: stop"

            sys.stdout.write("\033]0;" + line + "\007\r" + line + "   ")
            sys.stdout.flush()

            if running and names:                           # while you play, the buttons belong to the game
                time.sleep(5)
            else:
                big_pause(5)
    except KeyboardInterrupt:
        print()
        log.info("Stopped by the user - taking a final backup.")

    print()

    if closed:
        log.info("The game closed.")
        time.sleep(int(settings.get("WaitAfterGameExitSeconds", 5)))

    backup("Final backup")
    return 0


MENU_HELP = {                                               # 15.2.0 (TODO 166): ? on the main menu; a test keeps it in step with the letters
    "y": "Sync all: sends the saves that waited for the NAS, then fetches every save another device made later. Asks only when both changed.",
    "b": "Backup all now: every game on this device, to the NAS (or the local folder when the NAS is away or slow).",
    "e": "Restore a game: choose a game and a version (any device's); your save now is kept first, so it can be undone.",
    "x": "What needs you: two different saves to choose from, and everything that went wrong, with a button for each.",
    "s": "Search: type part of a game's name.", "a": "All games on this device, by name; type part of a name to jump.",
    "c": "Categories: games by genre or platform.", "r": "Recent backups: what was backed up last, and by which device.",
    "p": "Pinned games (pin one in its game menu).", "f": "Favourites.", "h": "Hidden games (left out of the lists), and the ones you put away.",
    "n": "Add a game: from the catalogue, by looking for its save folder, or typed in; new games that were found here.", "m": "My IDs: your Steam and other IDs that save paths need.",
    "g": "Settings: the numbered list of settings, with what each one does now.", "o": "Steam setup: lets Steam start games through this program (save check before, backup after).",
    "l": "Steam launch line: the line to paste into a game's launch options in Steam.", "i": "Desktop icon (Deck): an icon to start this program in desktop mode.",
    "d": "Dashboard: old backups, uploads still waiting, space used.", "k": "Health check (also: doctor): program files, NAS, clock, space, what to do about each problem.",
    "u": "Upgrade: install a newer version, or go back to an older one.", "t": "More tools: the most used first, the rest under headings; type a word to find one.",
    "v": "Everything else: the lists of games, your IDs, Steam, the health check. Those letters work here as well.",      # 16.0
    "z": "Again: does the last letter you chose once more (shown after the first one).",
    "q": "Quit.", "?": "This list."}


MENU_FIRST = "ybexsngtudvqz?"                               # 16.0: the first screen; every other letter stands behind V, and works on both


def menu_help(platform, primary, waiting, last=None, first=True):
    """The lines of '?': only the letters this screen shows. first: the main menu; else what is behind V."""
    shown = [k for k in (MENU_FIRST if first else [k for k in MENU_HELP if k not in MENU_FIRST or k in "q?"])
             if (k != "y" or primary) and (k != "x" or waiting) and (k != "i" or platform != "Windows") and (k != "z" or last)]
    lines = [f"  {k.upper()}  {MENU_HELP[k] if first or k != 'q' else 'Back to the main menu.'}" for k in shown]
    return lines + (["  1-9  A game from the lists above: its own menu (back up, restore, versions ...)."] if first else [])


def other_letters(platform, primary, waiting):
    """16.0: V in the main menu: the letters that are not on its first screen. Returns the one that was chosen, or "" = back."""
    while True:
        print()
        print("=" * 60)
        print(" Everything else  (each letter works in the main menu too)")
        print("=" * 60)
        print(" Find      : A All games   C Categories   R Recent backups   P Pinned   F Favourites   H Hidden")
        print(" Set up    : M My IDs   O Steam setup   L Steam launch line" + ("   I Desktop icon" if platform != "Windows" else ""))
        print(" Checks    : K Health check")
        print(" Leave     : Q Back   ? Help")
        choice = ask("\nSelect a letter: ").strip().lower()

        if choice in ("", "q", "v"):
            return ""

        if choice == "?":
            print("\n" + "\n".join(menu_help(platform, primary, waiting, first=False)))
            ask("\nPress Enter to continue...")
        elif len(choice) == 1 and choice in MENU_HELP and choice != "z":
            return choice


NEWER_PROGRAM = {"version": None}                           # 15.9.1: the newer version the start of the program saw on the NAS
LEAVING = {"asked": False}                                  # 15.9.1: Q asks once


def some_names(names, most=4):
    names = sorted(names, key=str.lower)
    return ", ".join(names[:most]) + (" ..." if len(names) > most else "")


def menu_needs(config, platform, choices, problems):
    """
    15.9.1 (TODO 295): the lines under the title of the main menu: "Everything OK", or what needs you, with the names. Only from files of
    this device: the NAS is not asked, so it never waits. choices: the saves to choose; problems: what the watcher could not do.
    """
    settings = config.get("Settings", {})
    device_name = get_device_name(settings, platform)
    waiting, unsaved = {}, []

    try:
        sys.path.insert(0, str(SCRIPT_DIR))
        import sendwaiting
        waiting = sendwaiting.here_only(sys.modules[__name__], config, platform)
        MENU_WAITS.clear()
        MENU_WAITS.update(waiting)                          # 15.9.29
    except Exception:
        plog.debug("main menu: what waits for the NAS is not known", exc_info=True)

    try:
        unsaved = [game["Name"] for game, _ in unfinished_sessions(device_name, config.get("Games", []))]
    except Exception:
        passed_over("games that did not finish could not be looked up")

    newer = NEWER_PROGRAM["version"]
    installed = bool(newer) and version_key(read_version(SCRIPT_DIR / "savemanager.py")) >= version_key(newer)
    count = lambda names, one, more: (len(names), f"{len(names)} {one if len(names) == 1 else more}") if names else (0, "")
    parts = [count(choices, "save to choose (X)", "saves to choose (X)"),
             count(waiting, "backup not on the NAS yet (Y)", "backups not on the NAS yet (Y)"),
             count(unsaved, "last session not backed up", "last sessions not backed up"),
             count(problems, "watcher problem (X)", "watcher problems (X)"),
             (1, f"version {newer} is installed: start the program again" if installed else f"version {newer} is on the NAS (U installs it)") if newer else (0, "")]
    total = sum(number for number, _ in parts)

    others = [f"   - {line}" for line in other_device_problems()]      # 15.9.33

    if not total:
        return [" Everything OK" + (" on this device" if others else "")] + others

    lines = [f" NEEDS YOU: {total} thing{'' if total == 1 else 's'} - " + ", ".join(text for number, text in parts if number)]
    less = [name for name in choices if shrunk(device_name, name)]      # 16.0
    lines += [f"   - {what}: {some_names([name_shown(name, config.get('Games', [])) for name in names])}" for what, names in (("Two different saves", [name for name in choices if name not in less]), ("Much smaller than before, not sent", less), ("Only on this device", waiting), ("Not backed up after playing", unsaved)) if names]
    lines += [f"   - The watcher could not do this: {entry['text']}  ({short_stamp(entry['when'])})" for entry in problems.values()]
    return lines + (["   Press X: it shows each one, with a button that puts it right."] if problems else []) + others      # 16.1


def other_device_problems(short=False):
    """15.9.33: the open problems of the other devices, as the background look at the start of the menu found them (otherdevices.py). Never waits."""
    try:
        import otherdevices
        return otherdevices.in_short() if short else otherdevices.lines()
    except Exception:
        return "" if short else []


def may_leave(config, platform):
    """
    15.9.1 (TODO 301): Q in the main menu: True = close. Asks once when a backup made here is not on the NAS yet and the NAS answers now. The
    NAS is only looked at when this device knows of such a backup, and never in gaming mode (there B is Q).
    """
    if LEAVING["asked"] or BIG_STATE.get("ask"):
        return True

    sm = sys.modules[__name__]

    try:
        sys.path.insert(0, str(SCRIPT_DIR))
        import sendwaiting
        settings = config.get("Settings", {})
        device_name = get_device_name(settings, platform)
        local = sendwaiting.here_only(sm, config, platform)
        primary = get_roots(settings, platform)[0] if local else None

        if not primary or not reachable(primary, min(2.0, REACH_TIMEOUT["seconds"])):
            return True

        found = sendwaiting.waiting(sm, settings, platform, device_name, primary, local)
        sendwaiting.note_old(sm, device_name, {n: digest for n, (_, digest) in local.items() if n not in found})
    except Exception:
        plog.exception("LEAVE    could not look for waiting backups")
        return True

    if not found:
        return True

    LEAVING["asked"] = True
    print(f"\n{len(found)} backup(s) made here are not on the NAS yet: {some_names(found)}")
    answer = ask("S = send now, then close   B = back to the menu   Enter = close, they are sent later: ").strip().lower()

    if answer == "s" and sendwaiting.send(sm, config, platform, found) not in (0, None):
        ask("\nNot everything was sent. Press Enter to close...")

    return answer != "b"


def service_menu(config, platform):
    """The home screen: Pinned, Favourites and Recent first, then search / lists / tools."""
    settings = config.get("Settings", {})
    device_name = get_device_name(settings, platform)
    games = config["Games"]
    last = None                                             # 15.2.0 (TODO 164): Z does it again

    while True:
        state = load_menu_state(device_name)
        here = available_games(games, settings, platform, away=True)
        MENU_AWAY.clear()
        MENU_AWAY.update(put_away(settings, platform))
        hidden = [g for g in here if game_flag(state, g, "Hidden") or g["Name"] in MENU_AWAY]
        visible = [g for g in here if g not in hidden]
        pinned = [g for g in visible if game_flag(state, g, "Pinned")]
        favourites = [g for g in visible if game_flag(state, g, "Favourite") and g not in pinned]
        played = sorted(state["played"], key=lambda n: state["played"][n], reverse=True)
        recent = [g for n in played for g in visible if g["Name"] == n and g not in pinned and g not in favourites][:5]
        numbered = []

        print()
        print("=" * 52)
        print(f" Game Save Manager v{__version__}   {device_name} ({platform})")

        if SAFE["on"]:
            print(" SAFE START (--safe): no NAS, no RomM, no shared settings in this run.")
        elif holiday_mode(settings, platform):
            print(" HOLIDAY MODE: saves stay local. Switch off in G Settings when home, then Y.")

        print("=" * 52)
        waiting_choice = {**waiting_conflicts(device_name), **step_waiting(device_name)}      # 14.8.12 / 15.0.0
        MENU_NEEDS.clear()
        MENU_NEEDS.update(waiting_choice)

        for title, items in (("Pinned", pinned), ("Favourites", favourites[:8]), ("Recent", recent)):
            if items:
                print(f"\n{title}")                        # 16.0: no ruler under it, so that the whole page stays on the screen

                for game in items:
                    numbered.append(game)
                    print(f" {len(numbered):>2}  {game['Name']}")

        if not numbered:
            print("\n (No pinned, favourite or recent games yet - use S to find one.)")

        print()
        # 16.0: right above the letters: with many favourites the top of the page scrolls away (the user's choice)
        print("\n".join(menu_needs(config, platform, waiting_choice, watcher_problems(device_name))))      # 15.9.1
        print("-" * 52)
        primary, fallback = get_roots(settings, platform)
        # 14.8.12: grouped by what they are for. 16.0: ten letters, the others behind V (other_letters); each still works here
        print(" Every day : " + ("Y Sync all (send + get newest)   " if primary else "") + "B Backup all now   E Restore a game"
              + ("   X Choose (both changed)" if waiting_choice else ""))
        print(f" Games     : S Search   N Add a game{new_games(config, platform)}")
        print(" Program   : G Settings   T More tools   U Upgrade   D Dashboard")
        print(" Other     : V Everything else   Q Quit   ? Help" + (f"   Z Again ({last.upper()})" if last else ""))
        print(f" ({len(visible)} games on this device, {len(games) - len(here)} have no save path here)")
        choice = ask("\nSelect (number or letter): ").strip().lower()
        picked = None

        if choice == "v":                                   # 16.0
            choice = other_letters(platform, primary, waiting_choice)

            if not choice:
                continue

        if choice == "z" and last:
            choice = last
        elif len(choice) == 1 and choice in MENU_HELP and choice not in "qz?":
            last = choice

        if choice in ("q", ""):
            if may_leave(config, platform):                 # 15.9.1
                return 0
        elif choice == "?":
            print("\n" + "\n".join(menu_help(platform, primary, waiting_choice, last)))
            ask("\nPress Enter to continue...")
        elif choice.isdigit() and 1 <= int(choice) <= len(numbered):
            picked = numbered[int(choice) - 1]
        elif choice == "s":
            picked = choose_game(visible)
        elif choice == "a":
            picked = pick_game("All games", sorted(visible, key=lambda g: g["Name"].lower()), state, config=config, platform=platform)
        elif choice == "c":
            counts = {}

            for game in visible:
                for category in (game_categories(game, state) or ["(no category)"]):
                    counts.setdefault(category, []).append(game)

                if game.get("Platform"):
                    counts.setdefault("Platform: " + str(game["Platform"]), []).append(game)

            names = sorted(counts, key=str.lower)
            print()

            for number, category in enumerate(names, start=1):
                print(f" {number:>2}  {category}   ({len(counts[category])})")

            pick = ask("Select a category (0 = back): ").strip()

            if pick.isdigit() and 1 <= int(pick) <= len(names):
                category = names[int(pick) - 1]
                picked = pick_game(category, sorted(counts[category], key=lambda g: g["Name"].lower()), state, config=config, platform=platform)
        elif choice == "r":
            cmd_recent(argparse.Namespace(count=15), config, platform)
            ask("\nPress Enter to continue...")
        elif choice == "p":
            picked = pick_game("Pinned", pinned, state, config=config, platform=platform)
        elif choice == "f":
            picked = pick_game("Favourites", [g for g in visible if game_flag(state, g, "Favourite")], state, config=config, platform=platform)
        elif choice == "h":
            picked = pick_game("Hidden", hidden, state)
        elif choice == "b":
            cmd_backup(argparse.Namespace(game=None, skip=[], platform=None, dry_run=False, force_nas=False),
                       config, platform)
            ask("\nPress Enter to continue...")
        elif choice == "n":
            add_game_menu(config, platform)
        elif choice in ("d", "k", "o"):
            sys.path.insert(0, str(SCRIPT_DIR))

            try:
                if choice == "o":
                    import steamsetup
                    action = ask("Steam setup:  1 = set up shortcuts   2 = put a backup file back   "
                                 "3 = RESET (remove the manager's lines)   4 = RELINK (program was moved)   0 = back   (Enter = 1): ").strip()

                    if action == "0":
                        continue

                    steamsetup.run(sys.modules[__name__], config, platform, undo=(action == "2"),
                                   reset=(action == "3"), relink=(action == "4"))
                else:
                    import healthcheck
                    (healthcheck.dashboard if choice == "d" else healthcheck.health)(sys.modules[__name__], config, platform)
            except ImportError as error:
                print(f"A needed file is missing next to the program ({error}).")

            ask("\nPress Enter to continue...")
        elif choice == "g":
            cmd_settings(argparse.Namespace(), config, platform)
        elif choice == "u":
            cmd_upgrade(argparse.Namespace(source=None, rollback=False), config, platform)
            ask("\nPress Enter to continue...")
        elif choice == "m":
            cmd_ids(argparse.Namespace(), config, platform)
            ask("\nPress Enter to continue...")
        elif choice == "e":
            cmd_restore(argparse.Namespace(game=None), config, platform)
            ask("\nPress Enter to continue...")
        elif choice == "l":
            cmd_launchoption(argparse.Namespace(game=None), config, platform)
            ask("\nPress Enter to continue...")
        elif choice == "y" and primary:
            cmd_syncall(argparse.Namespace(only="", skip="", yes=False), config, platform)
            ask("\nPress Enter to continue...")
        elif choice == "x":                                 # 14.8.12
            others = own_part("solving").with_a_number(sys.modules[__name__], config, platform)      # 16.1

            if waiting_conflicts(device_name) or not step_waiting(device_name) and not others:
                choose_conflicts(config, platform)

            if step_waiting(device_name):                   # 15.0.0
                run_module("instep", config, platform, argparse.Namespace(preview=False, yes=False))

            if others:
                own_part("solving").one_by_one(sys.modules[__name__], config, platform)
            else:
                ask("\nPress Enter to continue...")
        elif choice == "i" and platform != "Windows":
            cmd_desktopicon(argparse.Namespace(), config, platform)
            ask("\nPress Enter to continue...")
        elif choice == "t":
            tools_menu(config, platform, short=True)

        if picked is not None:
            game_menu(picked, config, platform)


def cmd_service(args, config, platform):
    """python savemanager.py service ["game"]  - the menu, or straight into monitoring one game."""
    if not args.game:
        return service_menu(config, platform)

    matches = find_games(config["Games"], args.game)
    game = matches[0] if len(matches) == 1 else choose_game(config["Games"], args.game)

    if game is None:
        return 1

    return monitor_game(game, config, platform)


GAMING_ROWS, GAMING_COLS = 30, 88      # 14.8.16: what every gaming-mode screen fits into


def gaming_screen_file():
    """14.8.16: what the gaming-mode window measured last time (this device only)."""
    return state_path("gaming-screen.json")


def read_gaming_screen():
    try:
        with open(gaming_screen_file(), "r", encoding="utf-8") as f:
            data = json.load(f)

        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def gaming_font_points(settings, measured=None):
    """
    The Konsole font size for gaming mode: GamingTextSize when set; else as big as still shows GAMING_ROWS x
    GAMING_COLS characters, worked out from what the window really measured ({points, rows, cols}); 10 before the
    first measurement. 14.8.16: 14.8.15 calculated it from the screen's pixels, which came out far too big.
    """
    try:
        chosen = int(settings.get("GamingTextSize") or 0)
    except (TypeError, ValueError):
        chosen = 0

    if chosen > 0:
        return chosen

    try:
        points, rows, cols = (int((measured or {})[key]) for key in ("points", "rows", "cols"))
        return max(6, min(30, int(min(points * rows / GAMING_ROWS, points * cols / GAMING_COLS))))
    except (KeyError, TypeError, ValueError):
        return 10


def gaming_screen_check(settings):
    """
    14.8.16: inside the gaming-mode window, before anything is shown: measures it and, when the text size is not the
    right one, notes the better size and returns True - the program then ends and relaunch_in_terminal (which waits
    outside the window) opens it again with that size. Normally only the very first time, or on another screen.
    """
    try:
        points, attempt = int(os.environ.get("SAVEMANAGER_FONT_PT") or 0), int(os.environ.get("SAVEMANAGER_FONT_TRY") or 0)
        size = big_screen_size() if points else None

        if not size:
            return False

        for _ in range(12):                                 # the window grows to full screen just after it opens
            time.sleep(0.15)
            again = big_screen_size()

            if again == size and _ >= 3:
                break

            size = again or size

        measured = {"points": points, "rows": size[1], "cols": size[0]}
        wanted = gaming_font_points(settings, measured)
        reopen = attempt < 2 and (wanted < points or wanted > points + 1)
        write_json_atomic(gaming_screen_file(), dict(measured, again=wanted if reopen else 0))
        plog.info("SCREENSIZE  %s columns x %s rows at %s points%s", size[0], size[1], points, f" -> {wanted}" if reopen else "")
        return reopen
    except Exception:
        return False


LEAVE_SECONDS = 25                                          # 16.1: the most that the end of the program may take after its last line in the log (the NAS)


def left_file():
    return state_path("gaming-left.txt")


def leave_now(code):
    """
    16.1, the end of the menu in gaming mode: after closing it the user saw a blank screen until "Abort game", because something still held the program after its last line
    in the log. So: what is to be done at the end is done here (atexit), at most LEAVE_SECONDS long, then the program goes at once, as after a launch.
    """
    import atexit
    code = code if isinstance(code, int) else 0

    def end():
        for step in (lambda: left_file().write_text(os.environ.get("SAVEMANAGER_LEFT", ""), encoding="utf-8"), logging.shutdown, sys.stdout.flush):
            try:
                step()
            except Exception:
                pass

        os._exit(code)

    def too_long():
        plog.warning("LEFT     the end took more than %d s: closed all the same (does the NAS answer?)", LEAVE_SECONDS)
        end()

    guard, started = threading.Timer(LEAVE_SECONDS, too_long), time.time()
    guard.daemon = True
    guard.start()

    try:
        atexit._run_exitfuncs()
    except Exception:
        pass

    plog.info("LEFT     the menu is closed (%.1f s after its end)", time.time() - started)
    end()


def window_until_left(command, env, wait=5.0):
    """16.1: the Konsole window, until it is closed. When the menu in it said goodbye (leave_now) and the window still stands after some seconds, it is closed from here."""
    left_file().unlink(missing_ok=True)
    window, since = subprocess.Popen(command, env=env), None

    while True:
        try:
            window.wait(timeout=0.5)
            return
        except subprocess.TimeoutExpired:
            pass

        try:
            gone = left_file().read_text(encoding="utf-8") == env["SAVEMANAGER_LEFT"]
        except OSError:
            gone = False

        since = (since or time.time()) if gone else None

        if since and time.time() - since > wait:
            plog.warning("LEFT     the window did not close by itself after the menu had ended: closed now")
            window.terminate()

            try:
                window.wait(timeout=wait)
            except subprocess.TimeoutExpired:
                window.kill()
                window.wait()

            return


def close_what_is_left(token):
    """
    16.2, after the window of gaming mode is gone: a program that was started from it keeps Steam waiting ("Abort game"). It is known by the mark that every program of that window
    inherited. Its name goes to the log and it is asked to end; Steam itself never. Returns the names.
    """
    found = []

    for folder in Path("/proc").glob("[0-9]*"):
        try:
            if int(folder.name) == os.getpid() or f"SAVEMANAGER_LEFT={token}".encode() not in (folder / "environ").read_bytes().split(b"\0"):
                continue

            words = [word.decode("utf-8", "replace") for word in (folder / "cmdline").read_bytes().split(b"\0") if word]
            name = Path(words[0]).name if words else "?"
            found.append(name)

            if not name.lower().startswith("steam"):
                os.kill(int(folder.name), 15)
        except (OSError, ValueError):
            continue

    return found


def relaunch_in_terminal(argv, settings=None):
    """Started with no keyboard window (a Steam shortcut, a desktop icon)? Reopen inside Konsole."""
    if sys.platform.startswith("win") or os.environ.get("SAVEMANAGER_TERM"):
        return False

    if sys.stdin is not None and sys.stdin.isatty():
        return False

    terminal = shutil.which("konsole")

    if not terminal:
        return False

    env = dict(os.environ, SAVEMANAGER_TERM="1", SAVEMANAGER_LEFT=f"{os.getpid()}-{int(time.time())}")
    command = ["-e", sys.executable, str(Path(__file__).resolve())] + list(argv)

    try:
        # --nofork: this program waits until the Konsole window is closed. Without it Konsole detaches, this program
        # ends at once, and Steam (gaming mode) believes the "game" stopped and switches back to the library.
        if not gaming_mode():
            subprocess.run([terminal, "--nofork"] + command, env=env)
            return True

        # 14.7.7: gaming mode has no window frame to resize. 14.8.16: opened again once when the text size must change
        points = gaming_font_points(settings or {}, read_gaming_screen())

        for attempt in range(3):
            env.update(SAVEMANAGER_FONT_PT=str(points), SAVEMANAGER_FONT_TRY=str(attempt))
            measured = read_gaming_screen()

            if measured.get("again"):
                write_json_atomic(gaming_screen_file(), dict(measured, again=0))

            window_until_left([terminal, "--nofork", "--fullscreen", "-p", f"Font=Monospace,{points}"] + command, env)
            again = int(read_gaming_screen().get("again") or 0)

            if not again:
                break

            points = again

        left = close_what_is_left(env["SAVEMANAGER_LEFT"])      # 16.2
        plog.info("LEFT     the window is gone%s", f"; still running from it: {', '.join(left)} (asked to end)" if left else ", nothing of it is left")
    except OSError:
        return False

    return True


LEFTOVER_AGE_SECONDS = 7200          # the same 2 hours other devices wait for an upload marker


def is_our_temp(path):
    """
    15.2.0: only files this program made: '<name>.gsm-part' (copy_atomic), '<name>.<pid>-<thread>.tmp' (write_json_atomic), and
    '<name>.part' of older versions only when <name> itself is there too. Before, every '.part' and '.tmp' older than 2 hours
    was deleted from the whole backup folder, Current included, so a game's own file such as Zelda's 'slot00.part' was lost
    from its backup.
    """
    name = path.name

    if name.endswith(COPY_TEMP) or re.search(r"\.\d+-\d+\.tmp$", name):
        return True

    return name.endswith(".part") and (path.parent / name[:-5]).is_file()


def remove_leftovers(folder):
    """
    Deletes temporary files an interrupted copy left behind (see is_our_temp),
    but only ones older than 2 hours, so a copy another device is making right now is never touched.
    Returns how many were removed.
    """
    removed = 0
    folder = Path(folder)

    if not folder.is_dir():
        return 0

    for path in folder.rglob("*"):
        try:
            if path.is_file() and is_our_temp(path) and time.time() - path.stat().st_mtime > LEFTOVER_AGE_SECONDS:
                path.unlink()
                removed += 1
        except OSError:
            continue

    return removed


def tidy_old_logs(settings, device_name):
    """Settings.KeepLogDays (0 = keep every log, the default): deletes this device's run logs older than that."""
    try:
        days = float(settings.get("KeepLogDays", 0) or 0)
    except (TypeError, ValueError):
        return 0

    if days <= 0:
        return 0

    folder = SCRIPT_DIR / "Logs" / safe_name(device_name)
    cutoff = time.time() - days * 86400
    removed = 0

    for path in folder.glob("*.log") if folder.is_dir() else []:
        try:
            if path.stat().st_mtime < cutoff:
                path.unlink()
                removed += 1
        except OSError:
            continue

    return removed


# ----------------------------------------------------------------------
# Shared settings on the NAS (14.7.0)
# ----------------------------------------------------------------------
# Games.json, MyIDs.json and the title/category lists live in <NAS>/_GameSaveManager shared/ as well as next to the
# program. At start (and when you quit) each device compares three copies of each file:
#   base   = the copy this device and the NAS last agreed on (State/shared-base/<file>)
#   mine   = this device's file now
#   shared = the NAS copy now
# A side that still equals the base did not change, so the other side's change is taken. If BOTH changed the same
# setting, this device's value is kept and the difference is listed (and logged). Different games, different
# settings and different IDs changed on each device are all kept - nothing is thrown away.
SHARED_FOLDER = "_GameSaveManager shared"
SHARED_FILES = ["Games.json", "MyIDs.json", "Categories.json", "SwitchTitles.json", "EmulatorTitles.json", "GameIDs.json"]
LOCAL_ONLY_SETTINGS = {"SharedConfig", "DeviceName", "HolidayMode"}        # Settings keys that never leave this device
SHARED_BASE = state_path("shared-base")
SHARED_HISTORY_KEEP = 20                                     # dated NAS copies kept in <shared>/history
SHARED = {"platform": None, "busy": False}                  # filled in by run(); lets edit_games_json share at once
_MISSING = object()


def shared_enabled(settings, platform):
    """Settings.SharedConfig: true (default), false, or { "SteamDeck": false } for one device. Off with --safe."""
    if SAFE["on"]:
        return False

    value = settings.get("SharedConfig", True)

    if isinstance(value, dict):
        value = value.get(platform, True)

    return not (value is False or str(value).lower() in ("false", "off", "no", "0"))


def shared_folder(settings, platform):
    """<NAS>/_GameSaveManager shared, or None when sharing is off, in Holiday mode, or the NAS is not reachable."""
    if not shared_enabled(settings, platform):
        return None

    primary, _ = get_roots(settings, platform)       # None in Holiday mode

    if not primary or not reachable(primary):
        return None

    return nas_dir(primary, SHARED_FOLDER)


def _read_json(path, notes_allowed=False):
    """(data, had_notes) - data is _MISSING when the file does not exist; raises ValueError if it is not valid JSON."""
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            text = f.read()
    except FileNotFoundError:
        return _MISSING, False

    had_notes = notes_allowed and any(line.lstrip().startswith("#") for line in text.splitlines())

    if notes_allowed:
        text = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))

    return json.loads(text), had_notes


def _named_list(value):
    """True for a list like Games: every item is a {...} with a Name."""
    return isinstance(value, list) and all(isinstance(item, dict) and "Name" in item for item in value)


def merge3(base, mine, theirs, where, conflicts):
    """
    Three-way merge (like git does for text, but per setting): returns the merged value and adds
    (where, mine, theirs) to conflicts when both sides changed the same thing differently (mine is kept).
    """
    if mine == theirs:
        return mine

    if mine == base:
        return theirs              # only the other side changed it (or added / deleted it)

    if theirs == base:
        return mine                # only this side changed it

    if isinstance(mine, dict) and isinstance(theirs, dict):
        old = base if isinstance(base, dict) else {}
        merged = {}

        for key in list(mine) + [k for k in theirs if k not in mine]:
            value = merge3(old.get(key, _MISSING), mine.get(key, _MISSING), theirs.get(key, _MISSING),
                           where + [str(key)], conflicts)

            if value is not _MISSING:
                merged[key] = value

        return merged

    if _named_list(mine) and _named_list(theirs):
        # Games: matched by Name (any letter case), so each game merges on its own and the order of mine is kept
        def by_name(items):
            return {str(item["Name"]).lower(): item for item in items}

        old = by_name(base) if _named_list(base) else {}
        mine_map, theirs_map = by_name(mine), by_name(theirs)

        if len(mine_map) != len(mine) or len(theirs_map) != len(theirs):
            # 14.7.1: two games with the same name - merging by name would drop one, so nothing is merged here
            conflicts.append((where + ["(two games share a name)"], "this device's list", "the other device's list"))
            return mine

        merged = []

        for key in list(mine_map) + [k for k in theirs_map if k not in mine_map]:
            label = (mine_map.get(key) or theirs_map.get(key))["Name"]
            value = merge3(old.get(key, _MISSING), mine_map.get(key, _MISSING), theirs_map.get(key, _MISSING),
                           where + [str(label)], conflicts)

            if value is not _MISSING:
                merged.append(value)

        return merged

    conflicts.append((where, mine, theirs))
    return mine if mine is not _MISSING else theirs     # changed-vs-deleted keeps the changed one


def one_sided(mine, theirs, where=()):
    """
    14.7.6: settings that exist on one side only, inside things BOTH sides have (a game both list, the Settings
    block). [(path, "here" or "shared", value)]. Whole games that only one side has are not listed: they are
    always kept. Used the first time a device shares, so nothing comes back unseen (TODO item 95).
    """
    found = []

    if isinstance(mine, dict) and isinstance(theirs, dict):
        for key in list(mine) + [k for k in theirs if k not in mine]:
            if key not in theirs:
                if where:
                    found.append((list(where) + [str(key)], "here", mine[key]))
            elif key not in mine:
                if where:
                    found.append((list(where) + [str(key)], "shared", theirs[key]))
            else:
                found += one_sided(mine[key], theirs[key], list(where) + [str(key)])
    elif _named_list(mine) and _named_list(theirs):
        other = {str(item["Name"]).lower(): item for item in theirs}

        for item in mine:
            if str(item["Name"]).lower() in other:
                found += one_sided(item, other[str(item["Name"]).lower()], list(where) + [str(item["Name"])])

    return found


def lost_paths(before, after):
    """15.9.0: [(game, key, value)] of the save places (Source, SwitchSourceSteamDeck, a Locations entry ...) that games both lists
    have no longer name."""
    def places(value, where=""):
        if isinstance(value, dict):
            for key, inside in value.items():
                if isinstance(inside, str) and inside and "Source" in key:
                    yield where + key, inside
                elif isinstance(inside, (dict, list)):
                    yield from places(inside, f"{where}{key} > ")
        elif isinstance(value, list):
            for number, item in enumerate(value, start=1):
                yield from places(item, f"{where}{item.get('Type') or item.get('Name') or number if isinstance(item, dict) else number} > ")

    games = lambda data: {str(g["Name"]).lower(): g for g in data.get("Games", [])} if isinstance(data, dict) and _named_list(data.get("Games", [])) else {}
    new = games(after)
    return [(game["Name"], key, value) for name, game in games(before).items() if name in new
            for there in [dict(places(new[name]))] for key, value in places(game) if key not in there]


def _drop_path(data, path):
    """Removes one setting named by a one_sided path from merged data (games are found by Name)."""
    for step in path[:-1]:
        if isinstance(data, dict):
            data = data.get(step)
        elif isinstance(data, list):
            data = next((item for item in data if isinstance(item, dict) and str(item.get("Name")) == step), None)
        else:
            return

    if isinstance(data, dict):
        data.pop(path[-1], None)


def _to_shared(name, data):
    """The part of a file that is shared: Games.json without this device's LOCAL_ONLY_SETTINGS."""
    if name != "Games.json" or not isinstance(data, dict):
        return data

    data = json.loads(json.dumps(data))
    settings = data.get("Settings")

    if isinstance(settings, dict):
        for key in LOCAL_ONLY_SETTINGS:
            settings.pop(key, None)

    return data


def _with_local(name, shared, local):
    """Puts this device's LOCAL_ONLY_SETTINGS back into a shared Games.json before it is saved here."""
    if name != "Games.json" or not isinstance(shared, dict) or not isinstance(local, dict):
        return shared

    data = json.loads(json.dumps(shared))

    for key in LOCAL_ONLY_SETTINGS:
        if key in local.get("Settings", {}):
            data.setdefault("Settings", {})[key] = local["Settings"][key]

    return data


def _short(value):
    text = "(not there)" if value is _MISSING else json.dumps(value, ensure_ascii=False)
    return text if len(text) <= 70 else text[:67] + "..."


def _save_local(name, data):
    """Saves a file next to the program, keeping a dated copy of the old one (Backups/Shared/<file>.bak-...)."""
    path = SCRIPT_DIR / name

    if path.exists():
        folder = BACKUP_GAMES if name == "Games.json" else BACKUP_DIR / "Shared"
        folder.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        shutil.copy2(path, folder / f"{name}.bak-{stamp}")

        for old in sorted(folder.glob(f"{name}.bak-*"))[:-KEEP_GAMES_BACKUPS]:
            old.unlink()

    if name == "Games.json" and path.exists():              # 15.9.28: your # note lines stay
        write_text_atomic(path, with_notes(path.read_text(encoding="utf-8-sig"), json.dumps(data, indent=4, ensure_ascii=False)))
    else:
        write_json_atomic(path, data, ensure_ascii=False)

    if name == "MyIDs.json":
        _MYIDS_CACHE.clear()


def _save_shared(folder, name, data, device_name):
    """Saves the NAS copy, keeping a dated copy of the old one in <shared>/history."""
    target = folder / name

    if target.exists():
        history = folder / "history"
        history.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        shutil.copy2(target, history / f"{name}.{stamp}.json")

        for old in sorted(history.glob(f"{name}.*.json"))[:-SHARED_HISTORY_KEEP]:
            old.unlink()

    write_json_atomic(target, data, ensure_ascii=False)
    write_json_atomic(folder / "last-change.json", {"device": device_name, "file": name,
                                                    "when": datetime.now().isoformat(timespec="seconds")})


def note_version_on_nas(settings, platform, primary=None):
    """14.7.3: <NAS>/_GameSaveManager settings/<device>/version.json, so Status can say which version the other runs."""
    try:
        primary = primary or get_roots(settings, platform)[0]

        if not primary:
            return

        target = nas_dir(primary, NAS_SETTINGS) / safe_name(get_device_name(settings, platform)) / "version.json"

        try:
            with open(target, "r", encoding="utf-8") as f:
                if json.load(f).get("version") == __version__:
                    return
        except (OSError, ValueError):
            pass

        write_json_atomic(target, {"version": __version__, "platform": platform,
                                   "when": datetime.now().isoformat(timespec="seconds")})
    except Exception:
        passed_over("the version here was not written on the NAS")


def devices_lagging(settings, platform, minimum=2):
    """15.2.0 (TODO 185): [(device, version, how many releases behind)] of the other devices that are at least 'minimum' behind,
    counted with the versions in CHANGES.txt. Reads only; [] when the NAS cannot be reached."""
    primary, _ = get_roots(settings, platform)

    if not primary or holiday_mode(settings, platform) or not reachable(primary):
        return []

    try:
        releases = set(re.findall(r"^(\d+\.\d+\.\d+)\s*$", (SCRIPT_DIR / "CHANGES.txt").read_text(encoding="utf-8", errors="replace"), re.M))
    except OSError:
        return []

    found = []

    for device, version, _ in other_device_versions(settings, platform, primary):
        behind = len([r for r in releases if version_key(version) < version_key(r) <= version_key(__version__)])

        if behind >= minimum:
            found.append((device, version, behind))

    return found


def other_device_versions(settings, platform, primary):
    """[(device, version, when)] from the other devices' version.json files."""
    found = []
    me = safe_name(get_device_name(settings, platform))

    try:
        for folder in sorted(nas_dir(primary, NAS_SETTINGS).iterdir()):
            if folder.is_dir() and folder.name != me and (folder / "version.json").is_file():
                with open(folder / "version.json", "r", encoding="utf-8") as f:
                    data = json.load(f)
                found.append((folder.name, str(data.get("version", "?")), str(data.get("when", ""))))
    except (OSError, ValueError):
        pass

    return found


def share_settings(settings, platform, interactive=False, quiet=False):
    """
    Brings Games.json, MyIDs.json and the title/category lists in step with <NAS>/_GameSaveManager shared.
    Returns the names of the files that changed HERE (so the caller can reload them). Never stops the program.
    """
    if SHARED["busy"]:
        return []

    SHARED["busy"] = True
    changed_here = []

    try:
        folder = shared_folder(settings, platform)

        if folder is None:
            return []

        device_name = get_device_name(settings, platform)
        folder.mkdir(parents=True, exist_ok=True)
        # 14.7.3; 14.8.7: the NAS root, not the shared folder's parent (that is _GameSaveManager once the program
        # folders are together, and version.json then went to _GameSaveManager/_GameSaveManager settings)
        note_version_on_nas(settings, platform, folder.parent.parent if folder.parent.name == NAS_PROGRAM_DIR else folder.parent)

        with Progress("Sharing settings with the NAS", total=len(SHARED_FILES)) as bar:      # 14.7.1: a slow NAS shows
            for name in SHARED_FILES:
                bar.step(name)

                try:
                    result = _share_one(folder, name, settings, platform, device_name, interactive, quiet)
                except Exception as error:
                    plog.exception("SHARED   %s: not shared this time", name)

                    if not quiet:
                        print(f"Shared settings: {name} was not shared this time ({error}).")

                    continue

                if result == "here":
                    changed_here.append(name)

        return changed_here
    except Exception:
        plog.exception("SHARED   stopped with an error")
        return changed_here
    finally:
        SHARED["busy"] = False


def _share_one(folder, name, settings, platform, device_name, interactive, quiet):
    """One file. Returns 'here' (this device's file changed), 'nas' (NAS copy changed), or '' (nothing to do)."""
    local_path, nas_path, base_path = SCRIPT_DIR / name, folder / name, SHARED_BASE / name
    local, _ = _read_json(local_path, notes_allowed=(name == "Games.json"))

    try:
        nas, _ = _read_json(nas_path)
    except ValueError:
        plog.error("SHARED   %s on the NAS is not valid JSON - left alone, this device's copy used", name)

        if not quiet:
            print(f"Shared settings: the NAS copy of {name} is damaged (not valid JSON). It was left alone; "
                  f"older copies are in {folder / 'history'}.")
        return ""

    base, _ = _read_json(base_path)
    mine = _to_shared(name, local)

    if mine is _MISSING and nas is _MISSING:
        return ""

    if mine is _MISSING:
        # 14.7.1: the file is not on this device (new device, or it was deleted here). A whole file is never
        # removed from the NAS because of that: forget the base so the NAS copy is simply fetched again.
        base = _MISSING

    if nas is _MISSING:                                    # first device: put this one on the NAS
        with sharing_turn(folder, device_name) as turn:
            if not turn or nas_path.exists():
                plog.info("SHARED   %s: the other device is sharing just now - done on the next run", name)
                return ""

            _save_shared(folder, name, mine, device_name)

        write_json_atomic(base_path, mine, ensure_ascii=False)
        plog.info("SHARED   %s put on the NAS (first copy)", name)
        return "nas"

    if base is _MISSING and mine is not _MISSING and mine != nas:
        # First time on this device and the two copies differ: which one wins where they disagree?
        conflicts = []
        merged = merge3(_MISSING, mine, nas, [], conflicts)

        if conflicts:
            if not interactive:
                plog.info("SHARED   %s: first share waits for the menu (%d differences)", name, len(conflicts))
                return ""

            who = "the other device"

            try:
                with open(folder / "last-change.json", "r", encoding="utf-8") as f:
                    who = json.load(f).get("device") or who
            except (OSError, ValueError):
                pass

            print(f"\nShared settings: {name} here and the shared copy on the NAS (from {who}) differ in "
                  f"{len(conflicts)} place(s). Everything that is only on one side is kept either way.")

            for where, a, b in conflicts[:8]:
                print(f"   {' > '.join(where) or name}:  here {_short(a)}   |   NAS {_short(b)}")

            if len(conflicts) > 8:
                print(f"   ... and {len(conflicts) - 8} more")

            pick = ask(f"Where they differ, keep  T = this device's   S = the shared copy ({who})   "
                       f"Enter = decide later: ").strip().lower()

            if pick == "s":
                merged = merge3(_MISSING, nas, mine, [], [])          # same merge, other side wins disagreements
            elif pick != "t":
                return ""

        extras = one_sided(mine, nas) if isinstance(mine, dict) and name != "GameIDs.json" else []      # 14.7.6; 15.4.0: names are just joined

        if extras:
            if not interactive:
                plog.info("SHARED   %s: first share waits for the menu (%d settings exist on one side only)", name, len(extras))
                return ""

            here_only = [e for e in extras if e[1] == "here"]
            shared_only = [e for e in extras if e[1] == "shared"]
            print(f"\nShared settings: {name} - {len(shared_only)} setting(s) exist only in the shared copy and would be ADDED here; "
                  f"{len(here_only)} exist only here and would be added to the shared copy.")

            for path, side, value in (shared_only + here_only)[:12]:
                print(f"   only {'in the shared copy' if side == 'shared' else 'here'}:  {' > '.join(path)} = {_short(value)}")

            if len(extras) > 12:
                print(f"   ... and {len(extras) - 12} more")

            pick = ask("K = keep them all (usual: each device has its own paths)   R = go through them one by one "
                       "(to remove some on both devices)   "
                       "Enter = decide later: ").strip().lower()

            if pick == "r":
                merged = json.loads(json.dumps(merged))

                for path, side, value in extras:
                    answer = ask(f"   {' > '.join(path)} = {_short(value)}  (only {'in the shared copy' if side == 'shared' else 'here'})"
                                 f"  keep it? [Y/n] (n = it is removed on both devices): ").strip().lower()

                    if answer == "n":
                        _drop_path(merged, path)
                        plog.info("SHARED   %s: first share - %s left out (%s only)", name, " > ".join(path), side)
            elif pick != "k":
                return ""

        with save_turn("settings", 60) as here, sharing_turn(folder, device_name) as there:      # 15.9.24
            why = _as_read(folder, name, local, nas) if here and there else "another program or device is saving it"

            if why:                                         # 14.7.1: it changed while the question was on screen
                plog.info("SHARED   %s: %s - first share on the next run", name, why)
                return ""

            if merged != nas:
                _save_shared(folder, name, merged, device_name)

            if merged != mine:
                _save_local(name, _with_local(name, merged, local))

        write_json_atomic(base_path, merged, ensure_ascii=False)
        plog.info("SHARED   %s: first share done", name)
        return "here" if merged != mine else "nas"

    if mine == nas:
        if base != nas:
            write_json_atomic(base_path, nas, ensure_ascii=False)
        return ""

    conflicts = []
    merged = merge3(base, mine, nas, [], conflicts)

    for where, a, b in conflicts:
        plog.warning("SHARED   %s: both devices changed %s - kept this device's %s (other: %s)",
                     name, " > ".join(where), _short(a), _short(b))

    if conflicts and not quiet:
        print(f"\nShared settings: both devices changed the same setting in {name}. This device's value was kept:")

        for where, a, b in conflicts[:8]:
            print(f"   {' > '.join(where)}:  kept {_short(a)}   (other device: {_short(b)})")

        print(f"   The other value is in {folder / 'history'} if you want it back.")

    gone = []

    if name == "Games.json":                                # 15.9.0: said, never stopped: the merge may be right
        gone = [("here, because the other device removed it", *g) for g in lost_paths(mine, merged)]
        gone += [("on the NAS, because this device removed it", *g) for g in lost_paths(nas, merged)]

    def say_gone():
        for where, game, key, value in gone:
            plog.warning("SHARED   %s: %s lost its save place %s %s (it was %s)", name, game, key, where, _short(value))

        if gone and not quiet:
            print(f"\nShared settings: a save place is gone from {name}:")

            for where, game, key, value in gone[:8]:
                print(f"   {game}: {key} is removed {where} (it was {_short(value)})")

            print(f"   {f'... and {len(gone) - 8} more. ' if len(gone) > 8 else ''}Not meant? The copy from before is in "
                  f"{BACKUP_GAMES} and {folder / 'history'}.")

    result = ""

    with save_turn("settings", 60) as here, sharing_turn(folder, device_name) as there:      # 15.9.24: nobody writes either copy between the look and the saving
        why = _as_read(folder, name, local, nas) if here and there else "another program or device is saving it"

        if why:
            plog.info("SHARED   %s: %s - merged on the next run", name, why)
            return ""

        if merged != mine:
            _save_local(name, _with_local(name, merged, local))
            result = "here"
            plog.info("SHARED   %s updated here from the NAS", name)

            if not quiet:
                print(f"Shared settings: {name} updated from the other device's changes.")

        if merged != nas:
            _save_shared(folder, name, merged, device_name)
            result = result or "nas"
            plog.info("SHARED   %s sent to the NAS", name)

    write_json_atomic(base_path, merged, ensure_ascii=False)
    say_gone()
    return result


class sharing_turn:
    """
    15.9.24: one device at a time writes the shared files. Both looked at the NAS copy, found it unchanged and wrote: the change of the first was gone, and at its next start
    that device took it for removed on purpose. The lock is a file that only one can make; two minutes old, its device stopped in the middle.
    False when the other one is at it (waits two seconds at most): then nothing is written, and the next run does it.
    """
    def __init__(self, folder, device_name):
        self.lock, self.device, self.mine = Path(folder) / "sharing.lock", device_name, False

    def __enter__(self):
        for attempt in range(8):
            try:
                with open(self.lock, "x", encoding="utf-8") as f:
                    f.write(self.device)

                self.mine = True
                return True
            except FileExistsError:
                try:
                    if age_there(self.lock) > 120:
                        self.lock.unlink(missing_ok=True)
                        continue
                except OSError:
                    pass                                    # gone just now, or being removed: look again
            except PermissionError:
                pass                                        # Windows: the other one is removing it at this moment

            time.sleep(0.25)

        return False

    def __exit__(self, *_):
        try:
            if self.mine and self.lock.read_text(encoding="utf-8") == self.device:      # 15.9.27: not the lock of the one that took over
                unlink_retry(self.lock, must=False)
        except OSError:
            pass


def _as_read(folder, name, local, nas):
    """15.9.24: "" = both copies are still what was read, and it is our turn on the NAS and here: write now. Else the reason."""
    try:
        here = _read_json(SCRIPT_DIR / name, notes_allowed=(name == "Games.json"))[0]
    except (OSError, ValueError):
        return "this device's file cannot be read just now"

    if here is not local and here != local:
        return "it was changed on this device just now"

    return "" if _nas_copy_still(folder / name, nas) else "the other device changed the NAS copy just now"


def _nas_copy_still(nas_path, seen):
    """14.7.1: True when the NAS copy is still what was read a moment ago (the other device did not save meanwhile)."""
    try:
        now, _ = _read_json(nas_path)
    except (OSError, ValueError):
        return False

    return now == seen


def share_on_exit(platform):
    """Sends anything changed during this run (new game, new setting, new ID) to the NAS copy. Quiet."""
    try:
        settings = load_config().get("Settings", {})
    except Exception:
        return

    share_settings(settings, platform, interactive=False, quiet=True)


def cmd_share(args, config, platform):
    """'share': bring the shared files in step now and say what happened."""
    settings = config.get("Settings", {})
    folder = shared_folder(settings, platform)

    if folder is None:
        if not shared_enabled(settings, platform):
            print("Sharing is off on this device (Settings.SharedConfig).")
        elif holiday_mode(settings, platform):
            print("Holiday mode is on: shared settings wait until you are home.")
        else:
            print("The NAS is not reachable, so nothing was shared. Your own copies are used meanwhile.")
        return 1

    changed = share_settings(settings, platform, interactive=True)
    print(f"Shared folder: {folder}")
    print(f"Updated here: {', '.join(changed) or 'nothing'}")
    print("Everything is in step." if not changed else "Restart the menu to use the updated files.")
    return 0


NAS_SETTINGS = "_GameSaveManager settings"        # on the NAS: a copy of each device's own settings files
SETTINGS_FILES = ["Games.json", "MyIDs.json", "SwitchTitles.json", "Categories.json", "EmulatorTitles.json", "GameIDs.json"]
KEEP_SETTINGS_DAYS = 14
NOT_IN_SETTINGS_COPY = ("-settings-sent.json", "-logs-sent.json", "-progress.json", "-others.json", "-newgames.json", "-linked.json", "panel-work.json", "panel-notice.json", "panel-last-run.txt")      # 16.0: notes about what was sent, and what is only kept to be quick


RULES_FILE = "rules.json"


def game_rules(config):
    """{ game name: [Include list, Exclude list] } plus GlobalExclude: what decides which files count in a fingerprint."""
    rules = {g["Name"]: [sorted(g.get("Include", [])), sorted(g.get("Exclude", []))] for g in config.get("Games", [])
             if g.get("Name")}
    return {"GlobalExclude": sorted(config.get("Settings", {}).get("GlobalExclude", [])), "Games": rules}


def write_rules_to_nas(config, platform):
    """Writes this device's file rules to <NAS>/_GameSaveManager settings/<device>/rules.json (for rules_differences)."""
    settings = config.get("Settings", {})
    primary, _ = get_roots(settings, platform)

    if not primary or not reachable(primary):
        return None

    target = nas_dir(primary, NAS_SETTINGS) / safe_name(get_device_name(settings, platform)) / RULES_FILE
    write_json_atomic(target, game_rules(config), ensure_ascii=False)
    return target


def rules_differences(config, platform):
    """
    [(other device, game name or 'GlobalExclude')] where the other device counts different files for the same game.
    Different Include / Exclude rules make the two devices' fingerprints differ for ever (endless 'conflicts').
    """
    settings = config.get("Settings", {})
    primary, _ = get_roots(settings, platform)
    me = safe_name(get_device_name(settings, platform))
    found = []

    if not primary or not reachable(primary) or not nas_dir(primary, NAS_SETTINGS).is_dir():
        return found

    mine = game_rules(config)

    for folder in sorted(nas_dir(primary, NAS_SETTINGS).iterdir()):
        if not folder.is_dir() or folder.name == me or not (folder / RULES_FILE).is_file():
            continue

        try:
            with open(folder / RULES_FILE, "r", encoding="utf-8") as f:
                theirs = json.load(f)
        except (OSError, ValueError):
            continue

        if theirs.get("GlobalExclude", []) != mine["GlobalExclude"]:
            found.append((folder.name, "GlobalExclude"))

        for name, rule in sorted(mine["Games"].items()):
            other = theirs.get("Games", {}).get(name)

            if other is not None and other != rule:
                found.append((folder.name, name))

    return found


def backup_settings_to_nas(settings, platform):
    """
    Copies this device's settings (Games.json, MyIDs.json, the title files and State/*.json) to
    <NAS>/_GameSaveManager settings/<device>/<date>/, one folder per day, newest 14 kept. If the PC's disk dies or the
    Deck is reset, everything needed to carry on is on the NAS. Never stops the caller.
    16.0: every backup and every Sync all copied all of them again, one after the other (7 to 31 s on the user's PC). Now only what is not in the
    folder of today as it is here: State/<device>-settings-sent.json knows that, and one listing says which names are there.
    """
    try:
        primary, _ = get_roots(settings, platform)

        if not primary or not reachable(primary):
            return None

        device = safe_name(get_device_name(settings, platform))
        device_folder = nas_dir(primary, NAS_SETTINGS) / device
        day = datetime.now().strftime("%Y-%m-%d")
        target = device_folder / day
        files = [SCRIPT_DIR / name for name in SETTINGS_FILES]
        files += sorted(f for f in state_files("*.json") if f.name != "panel-seen.json") if state_path("").is_dir() else []
        note, there, new_day = state_path("settings-sent.json", device), set(), False

        try:
            before = json.loads(note.read_text(encoding="utf-8"))
            sent = dict(before["files"]) if (before["day"], before["folder"]) == (day, str(device_folder)) else {}
        except (OSError, ValueError, KeyError, TypeError):
            before, sent = None, {}

        for folder, start in ((target, ""), (target / "State", "State/")):
            try:
                with os.scandir(folder) as listing:
                    there.update(start + entry.name for entry in listing)
            except FileNotFoundError:
                new_day = new_day or folder == target

        now, todo = {}, []

        for path in files:
            if path.is_file() and not path.name.endswith(NOT_IN_SETTINGS_COPY):
                stamp = path.stat()                         # before the copy: a change during it goes along the next time
                name, state = path.relative_to(SCRIPT_DIR).as_posix(), f"{stamp.st_mtime_ns} {stamp.st_size}"

                if name in there and sent.get(name) == state:
                    now[name] = state
                else:
                    todo.append((path, name, state))

        def copy_one(item):
            path, name, state = item

            try:
                copy_atomic(path, target / name)
                now[name] = state
            except OSError as error:                        # the others still go; this one is not noted, so the next time it is tried again
                return error

        try:
            failed = [error for error in at_once(copy_one, todo, settings) if error]
        finally:
            after = {"day": day, "folder": str(device_folder), "files": dict(sorted(now.items()))}

            if after != before:
                write_json_atomic(note, after, ensure_ascii=False)

        if failed:
            raise failed[0]

        if new_day:
            days = sorted(p for p in device_folder.iterdir() if p.is_dir())

            for old in days[:-KEEP_SETTINGS_DAYS]:
                shutil.rmtree(old, ignore_errors=True)

        log.info("Settings copied to the NAS: %s", target)
        return target
    except Exception as error:                       # a settings copy must never break a backup run
        log.warning("Could not copy the settings to the NAS (%s).", error)
        return None


def tidy_old_backups():
    """Moves backup files that earlier versions left in the main folder into Backups/. Safe to run every time."""
    moved = 0

    for old in list(SCRIPT_DIR.glob("Games.json.bak-*")):
        BACKUP_GAMES.mkdir(parents=True, exist_ok=True)
        shutil.move(str(old), str(BACKUP_GAMES / old.name))
        moved += 1

    old_upgrades = SCRIPT_DIR / "Upgrade-backups"

    if old_upgrades.is_dir():
        BACKUP_UPGRADES.mkdir(parents=True, exist_ok=True)

        for folder in list(old_upgrades.iterdir()):          # list() first: do not move things while walking the folder
            if not (BACKUP_UPGRADES / folder.name).exists():
                shutil.move(str(folder), str(BACKUP_UPGRADES / folder.name))
                moved += 1

        try:
            old_upgrades.rmdir()                  # only works if it is empty now
        except OSError:
            pass

    if moved:
        print(f"Tidied {moved} old backup item(s) into the Backups folder.")


# ----------------------------------------------------------------------
# Start
# ----------------------------------------------------------------------
def run():
    parser = argparse.ArgumentParser(description=f"Game Save Manager v{__version__}")
    parser.add_argument("--os", choices=["Windows", "SteamDeck", "Linux"],
                        help="pretend to be another device (for testing)")
    parser.add_argument("--timing", action="store_true", help="say how long each step of the start took (to find what is slow)")
    parser.add_argument("--safe", action="store_true",
                        help="when something hangs: this run uses no NAS, no RomM and no shared settings (like Holiday mode, nothing is changed)")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("list", help="list games and their paths on this device").set_defaults(func=cmd_list)

    p_backup = sub.add_parser("backup", help="back up all games, or one game")
    p_backup.add_argument("game", nargs="?", help="game name (partial / fuzzy is fine)")
    p_backup.add_argument("--skip", action="append", default=[], help="exact game name to skip (repeatable)")
    p_backup.add_argument("--platform", help="only games whose Platform matches, e.g. Recomp")
    p_backup.add_argument("--dry-run", action="store_true", help="show what would change, write nothing")
    p_backup.add_argument("--force-nas", action="store_true", help="back up to the NAS even if it looks slow")
    p_backup.add_argument("--only-the-save", action="store_true", help="used by the Deck's watcher: no emulator's copy and no linked program is brought in step")
    p_backup.set_defaults(func=cmd_backup)

    p_restore = sub.add_parser("restore", help="restore a game from any device's backup")
    p_restore.add_argument("game", nargs="?", help="game name (partial / fuzzy is fine; with --version the exact name)")
    p_restore.add_argument("--version", metavar="NAME", help="put back this version (its folder name, as  versions \"<game>\" --json  gives it) or nas; the save here is kept first")
    p_restore.add_argument("--yes", action="store_true", help="with --version: without a question; not while the game is open")
    p_restore.add_argument("--also-others", action="store_true", help="with --yes: the next backup sends it to your other devices too (without it, it waits in NEEDS YOU)")
    p_restore.add_argument("--json", action="store_true", help="with --version: the last line is the result as one line of JSON")
    p_restore.set_defaults(func=cmd_restore)

    p_sync = sub.add_parser("sync", help="copy local fallback backups to the NAS")
    p_sync.add_argument("--quick", action="store_true", help="pass over the games that were in step at the last look, as Sync all does")      # 16.10: the watcher
    p_sync.set_defaults(func=cmd_sync, alone=True)

    p_service = sub.add_parser("service", help="game menu, or monitor one game (timed backups + backup on close)")
    p_service.add_argument("game", nargs="?")
    p_service.set_defaults(func=cmd_service)

    sub.add_parser("switch", help="list Switch titles found on this device and name unknown ones").set_defaults(func=cmd_switch)

    p_cats = sub.add_parser("categories", help="give every game genres (Categories.json), fix 'Catagory' spellings")
    p_cats.add_argument("--online", action="store_true", default=None, help="also ask Steam for genres of games no rule knows")
    p_cats.add_argument("--offline", dest="online", action="store_false", help="never use the internet")
    p_cats.add_argument("--overwrite", action="store_true", help="also replace genres that are already there")
    p_cats.add_argument("--yes", action="store_true", help="no questions")
    p_cats.set_defaults(func=lambda a, c, p: run_module("categories", c, p, a) or 0)

    p_unify = sub.add_parser("switchunify", help="one save per Switch game for all emulators (converts old whole-folder entries)")
    p_unify.add_argument("--yes", action="store_true", help="no questions")
    p_unify.set_defaults(func=lambda a, c, p: run_module("switchunify", c, p, a) or 0)

    p_pc = sub.add_parser("pcwatch", help="notice games that were opened outside this program, back them up when they close (PC and Deck)")
    p_pc.add_argument("--install", action="store_true", help="start it with Windows / with the Deck, and now")
    p_pc.add_argument("--remove", action="store_true", help="do not start it by itself any more, and stop it")
    p_pc.add_argument("--status", action="store_true", help="is it running? On the Deck also: which games it cannot see")
    p_pc.add_argument("--names", action="store_true", help="games without a program name (Process): proposes one, asks about each, then writes them")
    p_pc.add_argument("--auto", action="store_true", help="how Windows (while the setting PcWatch is on) and the Deck's service start it: no window")
    p_pc.set_defaults(func=lambda a, c, p: run_module("pcwatch", c, p, a) or 0)

    p_sw = sub.add_parser("sendwaiting", help="send backups that never reached the NAS; on the Deck also by itself, with a timer")
    p_sw.add_argument("--install", action="store_true", help="Deck: a timer looks every 15 minutes, and after waking up")
    p_sw.add_argument("--remove", action="store_true", help="Deck: take the timer away")
    p_sw.add_argument("--status", action="store_true", help="what waits, and is the timer on? Sends nothing")
    p_sw.add_argument("--auto", action="store_true", help="how the timer starts it: ends at once when nothing waits")
    p_sw.set_defaults(func=lambda a, c, p: run_module("sendwaiting", c, p, a) or 0)

    p_panel = sub.add_parser("panel", help="what the Deck's quick menu shows (Decky Loader), and the file that puts it there")
    p_panel.add_argument("--zip", nargs="?", const="", metavar="FOLDER", help="make \"Game Save Manager.zip\" there (default: Downloads)")
    p_panel.add_argument("--window", action="store_true", help="the panel in a window by the clock (Windows): the same as a click on the watcher's icon")
    p_panel.add_argument("--json", action="store_true", help="what the panel shows, as one line of JSON (changes nothing)")
    p_panel.add_argument("--code", action="store_true", help=argparse.SUPPRESS)      # 16.3: the page itself, for Decky
    p_panel.add_argument("--plugin", type=int, default=0, help=argparse.SUPPRESS)      # 16.2: the number of the file that Decky has
    p_panel.add_argument("--pages", action="store_true", help=argparse.SUPPRESS)      # 16.10: the overview with the other pages, for the window
    p_panel.add_argument("--page", default="", metavar="KEY", help="this page instead of the overview: linked, events, or the key of a problem (solve --list)")
    p_panel.add_argument("--do", nargs=argparse.REMAINDER, metavar="WORD", help="a button of the panel: backup, sync, instep, solve KEY, choose KEY SIDE TOKEN")
    p_panel.add_argument("--set", metavar="KEY", help="a setting of the panel, with --value")
    p_panel.add_argument("--value", metavar="VALUE", help="with --set: on, off or one of the values")
    p_panel.set_defaults(func=lambda a, c, p: run_module("deckpanel", c, p, a) or 0)

    p_qv = sub.add_parser("quiver", help="Quiver Launcher's recomps and ports against Games.json: missing, no program, moved save folder")
    p_qv.add_argument("--fix", action="store_true", help="ask about each change (add a game, set its program, use the new save folder)")
    p_qv.add_argument("--folder", help="the Quiver Launcher folder (else the setting QuiverFolder, else found by itself)")
    p_qv.set_defaults(func=lambda a, c, p: run_module("quiver", c, p, a) or 0)

    p_mv = sub.add_parser("moved", help="save folders that are gone because a game or launcher was moved: where are they now? (changes nothing)")
    p_mv.add_argument("--fix", action="store_true", help="ask about each one, then change Games.json (a copy is kept)")
    p_mv.set_defaults(func=lambda a, c, p: run_module("moved", c, p, a) or 0)

    p_ng = sub.add_parser("newgames", help="games with a save on this device that are not in your list yet: shows them, and adds the ones you choose")
    p_ng.add_argument("--list", action="store_true", help="only show them, ask nothing")
    p_ng.add_argument("--cloud", action="store_true", help="also the games whose save Steam Cloud keeps already")
    p_ng.add_argument("--split", action="store_true", help="a backup for each game of 3DS and RetroArch, in place of one for the whole emulator (shows it and asks)")
    p_ng.add_argument("--look", action="store_true", help="used by the watcher: only remember what is found, for the menus")
    p_ng.set_defaults(func=lambda a, c, p: run_module("newgames", c, p, a) or 0)

    p_ed = sub.add_parser("edit", help="change one game's entry: save folder, files, conflicts, versions, program names (asks before each change)")
    p_ed.add_argument("game", nargs="?", help="game name (partial / fuzzy is fine)")
    p_ed.set_defaults(func=lambda a, c, p: run_module("editgame", c, p, a) or 0)

    p_step = sub.add_parser("instep", help="keep emulators and recomps in step (Settings.StepGroups): do it now, choose what waits")
    p_step.add_argument("--preview", action="store_true", help="only show what would be copied")
    p_step.add_argument("--yes", action="store_true", help="no questions (what needs a choice stays waiting)")
    p_step.add_argument("--link", action="store_true", help="games that are here in an emulator and as a recomp and are not linked: shows them and asks")      # 16.0
    p_step.add_argument("--finish", action="store_true", help=argparse.SUPPRESS)               # 16.0: for the watcher: what the last steps left to do
    p_step.add_argument("--only-the-save", action="store_true", help=argparse.SUPPRESS)
    p_step.set_defaults(func=lambda a, c, p: run_module("instep", c, p, a) or 0)

    sub.add_parser("tools", help="restore, sync, launch options and other tools").set_defaults(
        func=lambda a, c, p: tools_menu(c, p))

    p_launch = sub.add_parser("launch", help="check for a newer save, run the game, back up afterwards")
    p_launch.add_argument("--force-nas", action="store_true", help="wait for the NAS backup however long it takes")
    p_launch.add_argument("game", help="game name as in Games.json")
    p_launch.add_argument("command", nargs=argparse.REMAINDER, help="-- then the game's command")
    p_launch.set_defaults(func=cmd_launch)
    p_watch = sub.add_parser("launchwatch", help="used by launch itself on the Deck: backs up when Steam closed it with the game")
    p_watch.add_argument("pid", type=int)
    p_watch.add_argument("--handed", action="store_true", help="used by the PC watcher: what a launch that has ended left to it (setting LaunchHandsOver)")
    p_watch.set_defaults(func=cmd_launchwatch)

    p_recent = sub.add_parser("recent", help="recently backed-up games")
    p_recent.add_argument("--count", type=int, default=15)
    p_recent.set_defaults(func=cmd_recent)

    p_events = sub.add_parser("events", help="what happened: backups, fetches, choices, problems, newest first (changes nothing)")
    p_events.add_argument("--count", type=int, default=30)
    p_events.add_argument("--json", action="store_true", help="as one line of JSON, for the Deck's quick menu")
    p_events.add_argument("--wait", action="store_true", help=argparse.SUPPRESS)               # for the icon by the clock
    p_events.set_defaults(func=cmd_events)

    sub.add_parser("share", help="bring Games.json, MyIDs and title lists in step with the NAS now").set_defaults(
        func=cmd_share)
    p_status = sub.add_parser("status", help="one screen: NAS, waiting uploads, games played elsewhere (changes nothing)")
    p_status.add_argument("--problems", action="store_true", help="also print a count and exit with code 1 when anything needs you")
    p_status.add_argument("--json", action="store_true", help="the same facts as one JSON object, for scripts (15.2.0)")
    p_status.set_defaults(func=cmd_status)
    p_versions = sub.add_parser("versions", help="list every kept version of one game (NAS and local), newest first")
    p_versions.add_argument("game")
    p_versions.add_argument("--compare", nargs=2, metavar=("OLD", "NEW"), help="what changed between two versions (numbers from the list)")
    p_versions.add_argument("--extract", nargs=2, metavar=("VERSION", "FOLDER"), help="copy one version into a new or empty folder")
    p_versions.add_argument("--json", action="store_true", help="the versions, the save here and the one on the NAS as one line of JSON (the exact name of the game)")
    p_versions.set_defaults(func=cmd_versions)
    p_export = sub.add_parser("export", help="the game's save files on this device in one zip (Backups/Exports)")
    p_export.add_argument("game")
    p_export.add_argument("--to", help="zip file to write (default Backups/Exports/<game>-<date>.zip)")
    p_export.set_defaults(func=cmd_export)
    p_rules = sub.add_parser("testrules", help="which files of a game count, and which would with other Include / Exclude")
    p_rules.add_argument("game")
    p_rules.add_argument("--include", nargs="*", help="patterns to try instead of the game's Include")
    p_rules.add_argument("--exclude", nargs="*", help="patterns to try instead of the game's Exclude")
    p_rules.set_defaults(func=cmd_testrules)
    p_space = sub.add_parser("space", help="which games take the most room in the backups")
    p_space.add_argument("--local", action="store_true", help="the local backup folder instead of the NAS")
    p_space.add_argument("--top", type=int, default=15)
    p_space.add_argument("--versions", action="store_true", help="also list the biggest single versions")
    p_space.set_defaults(func=cmd_space)
    p_romm = sub.add_parser("romm", help="RomM link: pair, status, link <game>, unlink <game>, list, sync (see romm.py)")
    p_romm.add_argument("action", nargs="?", default="status", help="pair | status | link | unlink | list | sync | update (link new games, then sync)")
    p_romm.add_argument("game", nargs="?", help="game name for link / unlink, or a filter for list / sync")
    p_romm.add_argument("--yes", action="store_true", help="sync without asking; a save changed on both sides is only listed")
    p_romm.add_argument("--all", action="store_true", help="with link: suggest a ROM for every game that can be linked, confirm in one go")
    p_romm.add_argument("--gone", action="store_true", help="with unlink: unlink every GONE HERE save at once (asks first)")
    p_romm.set_defaults(func=lambda a, c, p: run_module("romm", c, p, a))
    p_pull = sub.add_parser("pullnow", help="get the other device's save for one game now (yours is kept in Versions)")
    p_pull.add_argument("game")
    p_pull.set_defaults(func=lambda a, c, p: (lambda g: 1 if g is None else print(pull_now(g, c, p)) or 0)(_one_game(c, a.game)))
    p_layout = sub.add_parser("layout", help="group the backup folders (Emu/Switch/...); shows what would move unless --apply")
    p_layout.add_argument("--apply", action="store_true", help="move the folders (every device must run 14.8.0 or newer)")
    p_layout.add_argument("--undo", action="store_true", help="move them back into the root")
    p_layout.add_argument("--no-other-device", action="store_true", help="with --apply: no other device uses this backup folder")
    p_layout.set_defaults(func=cmd_layout)
    p_repair = sub.add_parser("repair", help="list NAS copies that do not hold what their record says (--fix mends the safe ones)")
    p_repair.add_argument("--fix", action="store_true", help="copy the missing files in again where the record matches this device's save")
    p_repair.add_argument("--deep", action="store_true", help="read and check every NAS copy, not only empty ones and old markers (slow)")
    p_repair.set_defaults(func=cmd_repair)
    p_ids = sub.add_parser("gameid", help="names for games called by their ID (Switch, PS2, PS1, GameCube): list them, look one up, give one a name")
    p_ids.add_argument("id", nargs="?", help="e.g. 0100646009FBE000, SLUS-21191, GZLE")
    p_ids.add_argument("name", nargs="?", help="the name to give it")
    p_ids.set_defaults(func=lambda a, c, p: run_module("gameids", c, p, a))
    p_far = sub.add_parser("furthest", help="which copy of a save is furthest: all games (changes nothing), or one game and choose")
    p_far.add_argument("game", nargs="?")
    p_far.add_argument("--look", action="store_true", help="only show, do not ask")
    p_far.set_defaults(func=lambda a, c, p: run_module("saveread", c, p, a))
    sub.add_parser("bigmenu", help="the gaming-mode menu (controller / arrow keys); opens by itself in the Deck's gaming mode").set_defaults(
        func=lambda a, c, p: big_menu(c, p))
    p_play = sub.add_parser("playtime", help="time played per game, on all devices together (counted by the launch option and the watcher)")
    p_play.add_argument("game", nargs="?")
    p_play.add_argument("--days", type=int, help="only the last N days (7 = a week, 30 = a month)")
    p_play.set_defaults(func=cmd_playtime)
    p_search = sub.add_parser("search", help="find a game by part of its name, a title ID or code (read only)")
    p_search.add_argument("text")
    p_search.set_defaults(func=cmd_search)
    sub.add_parser("devices", help="every device, its version and its last backup (read only)").set_defaults(func=cmd_devices)
    sub.add_parser("pinned", help="every pinned version of every game (read only)").set_defaults(func=cmd_pinned)
    p_idle = sub.add_parser("idle", help="games with no backup for a long time (read only)")
    p_idle.add_argument("--days", type=int, default=365)
    p_idle.set_defaults(func=cmd_idle)
    p_drill = sub.add_parser("drill", help="restore drill: copy a NAS backup to a temporary folder and check it (changes nothing)")
    p_drill.add_argument("game", nargs="?")
    p_drill.add_argument("--count", type=int, default=1, help="how many random games")
    p_drill.set_defaults(func=cmd_drill)
    p_where = sub.add_parser("whereis", help="one game's save here, on the NAS and locally, who wrote each and when (read only)")
    p_where.add_argument("game")
    p_where.set_defaults(func=cmd_whereis)
    p_art = sub.add_parser("artwork", help="the program's icon and Steam library pictures (Steam shortcut, desktop / Start menu)")
    p_art.add_argument("--what", choices=("all", "steam", "desktop", "remove-others"), default="all",
                       help="remove-others: take the shortcut out of every Steam profile but yours")
    p_art.add_argument("--all-users", action="store_true", help="every Steam profile on this computer, not only yours")
    p_art.add_argument("--yes", action="store_true", help="do not ask")
    p_art.set_defaults(func=lambda a, c, p: run_module("artwork", c, p, a))
    sub.add_parser("folders", help="backup folders no game uses and empty Current folders (read only)").set_defaults(func=cmd_folders)
    p_log = sub.add_parser("log", help="the last problem lines of this device's program log (--all for every line)")
    p_log.add_argument("--all", action="store_true", help="every line, not only problems")
    p_log.add_argument("--count", type=int, default=30)
    p_log.set_defaults(func=cmd_log)
    sub.add_parser("schema", help="write Games.schema.json (key suggestions in VS Code / Visual Studio)").set_defaults(func=cmd_schema)
    sub.add_parser("bundle", help="write a support zip (version, logs, Games.json with names blanked) to Backups/Support").set_defaults(
        func=cmd_bundle)

    sub.add_parser("desktopicon", help="Steam Deck: make a double-click icon").set_defaults(func=cmd_desktopicon)

    p_group = sub.add_parser("launchgroup", help="launch a command with save sync for a whole group of games (e.g. Switch)")
    p_group.add_argument("group", help="category or platform name, e.g. Switch")
    p_group.add_argument("command", nargs=argparse.REMAINDER, help="-- then the command")
    p_group.set_defaults(func=cmd_launchgroup)

    sub.add_parser("addgame", help="add a game to Games.json (catalogue, by playing, or by typing the folder)").set_defaults(
        func=lambda a, c, p: add_game_menu(c, p))

    p_up = sub.add_parser("upgrade", help="install a new version without touching your settings or Games.json")
    p_up.add_argument("source", nargs="?", help="new .zip or folder")
    p_up.add_argument("--rollback", action="store_true", help="restore the files from before the last upgrade")
    p_up.add_argument("--check", action="store_true", help="show what would change, install nothing")
    p_up.add_argument("--auto", action="store_true", help="used by the Deck's watcher (setting DeckSelfUpdate): no question, only while nothing is open, and back again when the new version does not start")
    p_up.set_defaults(func=cmd_upgrade)

    p_all = sub.add_parser("syncall", help="send waiting saves to the NAS, then fetch the newest save for every game")
    p_all.add_argument("--only", default="", help='only games containing these names, e.g. "elden, dark souls"')
    p_all.add_argument("--skip", default="", help="leave these games out")
    p_all.add_argument("--yes", action="store_true", help="do not ask about conflicts (they are listed instead)")
    p_all.add_argument("--preview", action="store_true", help="only list what would be uploaded, fetched or asked; change nothing")
    p_all.set_defaults(func=cmd_syncall)

    p_new = sub.add_parser("newdevice", help="a PC or Deck that was installed again or has a new disk: settings and saves back from the NAS, step by step")      # 16.0
    p_new.add_argument("--nas", default=None, metavar="PATH", help="the folder with the backups on the NAS, when it is not found by itself")
    p_new.add_argument("--check", action="store_true", help="only the list of what is done and what is left, nothing is changed")
    p_new.set_defaults(func=lambda a, c, p: run_module("newdevice", c, p, a) or 0)

    sub.add_parser("settings", help="change settings from a menu").set_defaults(func=cmd_settings)
    sub.add_parser("library", help="name the games found in per-game emulator folders").set_defaults(func=cmd_library)
    sub.add_parser("version", help="show the version").set_defaults(func=cmd_version)

    p_steam = sub.add_parser("steamsetup", help="put the launch options into your non-Steam shortcuts (closes and reopens Steam)")
    p_steam.add_argument("--yes", action="store_true", help="do not ask for confirmation")
    p_steam.add_argument("--only", default="", help='only these shortcuts/games, e.g. "duskfade, blue dragon"')
    p_steam.add_argument("--skip", default="", help="leave these out")
    p_steam.add_argument("--all-users", action="store_true", help="every Steam profile on this computer, not only the one logged in last")
    p_steam.add_argument("--group", default="", help='only one group: a Platform ("Cracked", "Recomp", "Emulators"), an emulator ("Ryujinx", "DuckStation") or a category')
    p_steam.add_argument("--undo", action="store_true", help="put back the shortcuts file from before the last setup")
    p_steam.add_argument("--reset", action="store_true", help="remove the manager's launch lines from every shortcut (keeps everything else)")
    p_steam.add_argument("--relink", action="store_true", help="point every manager launch line at THIS copy of the program (after moving it)")
    p_steam.set_defaults(func=lambda a, c, p: __import__("steamsetup").run(
        sys.modules[__name__], c, p, yes=a.yes, only=name_filter(a.only), skip=name_filter(a.skip),
        undo=a.undo, reset=a.reset, relink=a.relink, group=a.group, all_users=a.all_users) or 0)

    for name, helptext in (("health", "check Games.json, Tailscale, the NAS, space and permissions"),
                           ("dashboard", "stale backups, pending uploads, storage"),
                           ("verify", "check that backed-up files still match their fingerprint"),
                           ("doctor", "the same as health: every check, and what to do about each problem (15.2.0)")):
        def make(command):
            def run_tool(args, cfg, plat):
                sys.path.insert(0, str(SCRIPT_DIR))
                module = __import__("steamsetup" if command == "steamsetup" else "healthcheck")

                if getattr(args, "some", False):            # 15.9.10
                    return module.verify_some(sys.modules[__name__], cfg, plat)

                function = {"health": "health", "doctor": "health", "dashboard": "dashboard", "verify": "verify", "steamsetup": "run"}[command]
                code = getattr(module, function)(sys.modules[__name__], cfg, plat) or 0
                return module.fix(sys.modules[__name__], cfg, plat) if getattr(args, "fix", False) else code      # 15.9.17

            return run_tool

        sub.add_parser(name, help=helptext).set_defaults(func=make(name))

    for name in ("doctor", "health"):
        sub.choices[name].add_argument("--fix", action="store_true", help="after the checks: put right what the program can, one question for each kind")

    sub.choices["verify"].add_argument("--some", action="store_true", help="only a few, the ones not looked at for the longest time (the PC watcher does this once a day)")

    p_choose = sub.add_parser("choose", help="two different saves of one game: compare them and choose (without a name: which games wait for it)")      # 16.0
    p_choose.add_argument("game", nargs="?", help="the game's exact name")
    p_choose.add_argument("side", nargs="?", help='with --token: "mine", "theirs", "before", or the name of a linked program')
    p_choose.add_argument("--token", default="", help="from choose <game> --json: it stands for the saves that were shown; when they are others by now, nothing is done")
    p_solve = sub.add_parser("solve", help="put one open problem of this device right (--list: which ones there are)")
    p_solve.add_argument("key", nargs="?", help='the problem as --list names it, for example "send Dead Cells"')
    p_solve.add_argument("--list", action="store_true", help="every open problem of this device, only looks")

    for p_one in (p_choose, p_solve):
        p_one.add_argument("--json", action="store_true", help="the last line printed is one line of JSON (for the Deck's panel); nothing is asked")
        p_one.add_argument("--wait", action="store_true", help=argparse.SUPPRESS)      # from the icon by the clock: the window stays open
        p_one.set_defaults(func=lambda a, c, p: run_module("solving", c, p, a))

    sub.add_parser("ids", help="find your own IDs (Steam, Rockstar, Ubisoft...) and save them in MyIDs.json").set_defaults(func=cmd_ids)

    p_option = sub.add_parser("launchoption", help="print the Steam launch option line for a game")
    p_option.add_argument("game", nargs="?")
    p_option.set_defaults(func=cmd_launchoption)

    args = parser.parse_args()
    platform = args.os or detect_platform()
    SAFE["on"] = bool(getattr(args, "safe", False))

    if SAFE["on"]:
        print("SAFE START: this run uses no NAS, no RomM and no shared settings. Backups go to the local folder. Start without --safe to go back.")

    # A menu started from a Steam shortcut (or from the Konsole it opens) inherits Steam's game variables, which
    # would make every question answer itself with "nothing" and the window close at once. Only a game launch keeps them.
    if args.command not in ("launch", "launchgroup"):
        for variable in ("SteamGameId", "SteamAppId", "SteamOverlayGameId"):
            os.environ.pop(variable, None)

        steam_note = clear_steam_appid()
    else:
        steam_note = ""

    if args.command == "pcwatch" and args.auto and platform != "Windows" and mend_own_update():      # 16.0
        print("The version from before the update is back: starting again.")
        sys.exit(75)                                        # pcwatch.AGAIN_CODE; that file is of the version that has just gone

    if args.command == "panel" and args.window:             # 16.1: the window itself loads nothing: each look and each action is a program of its own
        sys.path.insert(0, str(SCRIPT_DIR))
        import pcpanel
        sys.exit(pcpanel.main(sys.modules[__name__], platform))

    if args.command == "panel" and (args.json or args.code or args.do is not None or args.set):      # 16.0: how it is now: only this device's files: no log, no NAS, no shared settings
        sys.path.insert(0, str(SCRIPT_DIR))
        import deckpanel
        deckpanel.first(sys.modules[__name__], platform, args)      # ends the program, but for an action when Games.json can be read

    if args.command == "sendwaiting" and args.auto:         # 15.8.0: every 15 minutes: no log, no NAS, no settings when nothing waits
        try:
            sys.path.insert(0, str(SCRIPT_DIR))
            import sendwaiting
            plain = load_config()
            REACH_TIMEOUT["seconds"] = float(plain.get("Settings", {}).get("NasReachableSeconds", 5))
            wanted = sendwaiting.look(sys.modules[__name__], plain, platform)
        except Exception:                                   # e.g. Games.json is being written: the next look is in 15 minutes
            wanted = {}

        if not wanted:
            sys.exit(0)

    if args.command == "launchwatch" and not args.handed:   # 14.8.17: first wait (nothing is loaded while the game runs)
        args.info = watch_launch(args.pid)

    try:
        with Progress("Loading your games (checking the backup folders)"), timed("Games.json and the save folders"):
            config = expand_games(load_config(), platform)
    except FileNotFoundError:
        start_program_log(get_device_name({}, platform), args.command or "menu")

        if (args.command is None and sys.stdin is not None and sys.stdin.isatty() and not launched_by_steam()      # 16.0
                and ask("There are no settings here yet. Is this a new or newly installed PC or Deck, to be set up from the NAS? [y/N]: ").strip().lower() == "y"):
            args = parser.parse_args(["--os", platform, "newdevice"])

        if args.command not in ("version", "upgrade", "newdevice"):
            print(f"Games.json was not found in {SCRIPT_DIR}")
            print("Put Games.json in the same folder as savemanager.py and try again.")
            print("A PC or Deck that was installed again, or has a new disk: python savemanager.py newdevice")      # 16.0
            sys.exit(1)

        config = {"Settings": {}, "Games": []}

    if not any(isinstance(handler, logging.FileHandler) for handler in plog.handlers):
        start_program_log(get_device_name(config.get("Settings", {}), platform), args.command or "menu")
        log_what_waited()

    if steam_note:
        plog.info("STEAMID  %s", steam_note)

    if args.command not in ("version", "upgrade") and config["Games"] and finish_half_way(config, platform):      # 15.9.18: also before a game starts
        config = expand_games(load_config(), platform)

    started = time.time()
    REACH_TIMEOUT["seconds"] = float(config.get("Settings", {}).get("NasReachableSeconds", 5))

    try:
        PROGRESS_AFTER["seconds"] = max(0.0, float(config.get("Settings", {}).get("ProgressAfterSeconds", 2)))
    except (TypeError, ValueError):
        pass

    tidy_step = timed("Program files, old backups and logs")
    tidy_step.__enter__()

    if args.command not in ("launch", "launchgroup", "launchwatch", "upgrade", "choose", "solve", "panel"):     # never slow down a game start / never touch an upgrade
        try:
            back = restore_missing_program_files()          # 14.8.2

            if back:
                print(f"Added the program file(s) this version needs: {', '.join(back)} (from its package in Backups/Packages).")
        except Exception:
            passed_over("the program files could not be looked at")

        try:
            tidy_old_backups()
        except OSError as error:
            print(f"(Could not tidy old backups: {error})")

        try:
            settings_now = config.get("Settings", {})
            gone = tidy_old_logs(settings_now, get_device_name(settings_now, platform))

            if gone:
                print(f"Deleted {gone} log file(s) older than {settings_now.get('KeepLogDays')} days (setting KeepLogDays).")
        except OSError as error:
            print(f"(Could not tidy old logs: {error})")

    tidy_step.__exit__()

    if args.command in (None, "service", "tools", "restore") and not getattr(args, "version", None) and relaunch_in_terminal(sys.argv[1:], config.get("Settings", {})):
        sys.exit(0)

    if args.command is None and gaming_mode() and gaming_screen_check(config.get("Settings", {})):      # 14.8.16
        sys.exit(0)

    # Shared settings: Games.json, MyIDs.json ... in step with the NAS copy (never before a game launch: speed first)
    SHARED["platform"] = platform
    only_look = (args.command == "events" or args.command == "versions" and args.json or args.command == "newdevice" and args.check      # 16.0: at once, and nothing is written on the NAS
                 or args.command == "newgames" and args.look
                 or args.command == "choose" and args.json and not args.side or args.command == "solve" and (args.list or not args.key))
    share_now = args.command not in ("launch", "launchgroup", "launchwatch", "upgrade", "share", "choose", "solve", "panel") and not only_look

    if share_now:
        interactive = args.command in (None, "tools", "settings", "addgame") and not launched_by_steam()

        with timed("Shared settings (NAS)"):
            if share_settings(config.get("Settings", {}), platform, interactive=interactive, quiet=not interactive):
                config = expand_games(load_config(), platform)

    if args.command not in ("version", "upgrade") and not only_look:      # 14.8.9: logs to the NAS when the program ends
        import atexit
        atexit.register(push_logs, config.get("Settings", {}), platform, config)

    if args.command is None:
        crash_hint()                                        # 14.8.8
        show_whats_new()

        try:
            import otherdevices
            otherdevices.look_at_others(sys.modules[__name__], config, platform)      # 15.9.33: in the background
            play_time().look_ahead(sys.modules[__name__], config.get("Settings", {}), platform)      # 16.0: the same for the play time in a game's details
        except Exception:
            plog.exception("OTHERS   could not look at the other devices' problems")

        try:
            with timed("Newer version, other devices (NAS)"):
                newer = newer_on_nas(config, platform)
                NEWER_PROGRAM["version"] = newer[0] if newer else None   # 15.9.1: the line under the menu's title says it
                lagging = devices_lagging(config.get("Settings", {}), platform)

            for other, version, behind in lagging:          # 15.2.0
                print(f"*** {other} still runs {version}, {behind} versions behind this one: start the manager there and press U. ***")
        except Exception:
            passed_over("newer versions and other devices could not be looked at")

        if args.timing:
            show_step_times()

        if gaming_mode():                                   # 14.7.7: the controller menu (the normal menu needs a keyboard)
            code = big_menu(config, platform)
        else:
            try:                                            # 14.8.1: a game whose last session was never backed up
                for game, lock in ([] if launched_by_steam() else unfinished_sessions(
                        get_device_name(config.get("Settings", {}), platform), config["Games"])):
                    answer = ask(f"\n{game['Name']}: its last session on this device was not backed up (the program or the "
                                 f"computer stopped).\nBack it up now?  Y = yes   N = not now   D = do not ask again: ").strip().lower()

                    if answer == "y":
                        print("Result: %s, NAS: %s" % back_up_unfinished(game, lock, config, platform))
                    elif answer == "d":
                        remove_lock(lock)
            except Exception:
                plog.exception("RECOVER  check stopped with an error")

            code = service_menu(config, platform)

        gaming = gaming_mode() and not sys.platform.startswith("win")

        if gaming:
            big_clear()
            print("\n\n   Closing Game Save Manager ...", flush=True)      # 16.1: the screen was empty while the NAS got its last notes

        share_on_exit(platform)
        plog.info("END      menu  code %s  after %.0f s", code, time.time() - started)

        if gaming:
            leave_now(code)

        sys.exit(code)

    if args.timing:
        show_step_times()

    code = args.func(args, config, platform)

    if share_now:
        share_on_exit(platform)

    if args.command != "launchwatch":
        plog.info("END      %s  code %s  after %.1f s", args.command, code, time.time() - started)

    if args.command == "bigmenu" and gaming_mode() and not sys.platform.startswith("win"):
        leave_now(code)                                     # 16.1: the menu after an update: it is started again as this command

    if args.command in ("launch", "launchgroup"):
        # Leave at once (even if a network thread is still stuck) so Steam never waits on us.
        logging.shutdown()
        os._exit(code if isinstance(code, int) else 0)

    sys.exit(code)


MIN_PYTHON = (3, 8)


def main():
    """Wraps run() so a crash is always written to Logs/crash.log (a double-clicked window closes fast)."""
    if sys.version_info < MIN_PYTHON:                       # 14.8.7: a clear line instead of a traceback later
        print(f"Game Save Manager needs Python {'.'.join(map(str, MIN_PYTHON))} or newer; this is "
              f"{sys.version.split()[0]}. Install a newer Python (Windows: python.org; Deck: it ships 3.11).")
        sys.exit(1)

    logs_folder = SCRIPT_DIR / "Logs"

    try:
        logs_folder.mkdir(parents=True, exist_ok=True)

        if "launch" in sys.argv or "launchgroup" in sys.argv:
            with open(logs_folder / "launch-calls.log", "a", encoding="utf-8") as f:
                f.write(f"{datetime.now():%d-%m-%Y %H:%M:%S}  {sys.argv}\n")
    except OSError:
        pass

    try:
        run()
    except SystemExit:
        raise
    except KeyboardInterrupt:
        print("\nCancelled.")
        sys.exit(130)
    except Exception:
        import traceback

        text = traceback.format_exc()
        plog.error("CRASH    %s\n%s", sys.argv, text)
        print(text)

        try:
            with open(logs_folder / "crash.log", "a", encoding="utf-8") as f:
                f.write(f"{datetime.now():%d-%m-%Y %H:%M:%S}  {sys.argv}\n{text}\n")
        except OSError:
            pass

        if sys.stdin is not None and sys.stdin.isatty():
            ask("Something went wrong (saved to Logs/crash.log). Press Enter to close...")
        sys.exit(1)


if __name__ == "__main__":
    main()
