"""
16.0: the Steam Deck installs a new version by itself, when you switched that on (settings DeckSelfUpdate, default off, and DeckSelfUpdateAfter: how long
the version must be out, default 1 day). The PC never does. Upgrade by hand (menu U, UPDATE in gaming mode, --rollback) is as it was.

The Deck's watcher asks every half hour (look). A package on the NAS is taken when another device runs that version for so long, it is no version that you
went back from or that did not start here, and nothing is open: no game, no emulator, no other window of this program. It then runs the ordinary Upgrade as a
program of its own, `upgrade --auto <package>`: checked, all files or none, the old version kept. What that does more is in Update:
  tried    the new version is started in a copy first (its version, and its watcher's --status). It does not start: nothing here was touched
  begin    right before the files are replaced it asks once more whether something is open, and holds the turn of the backups
  counts   started once more, in its place now. It does not start: back to the version that was kept a moment ago
Then the watcher starts again as the new version, and only when that one has got through a whole round the update counts (`trial` in upgrade_note). When it
stops each time, or the power went while the files were replaced, savemanager.mend_own_update puts the old version back at the next start.

For a panel or a script: controls(settings) says what can be set and how it is now, set_control(sm, key, value) changes it.
"""
import json, os, re, shutil, subprocess, sys, tempfile, threading
from datetime import datetime
from pathlib import Path

SWITCH, AFTER = "DeckSelfUpdate", "DeckSelfUpdateAfter"
CHOICES = ("At once", "1 day", "3 days", "7 days")          # as in SETTING_ITEMS
FAILED, STARTS_NOT, NOT_NOW, STUCK = 1, 3, 4, 5             # how `upgrade --auto` ends; 2 is what a wrong command line gives, 0 = installed
DAY = 24 * 3600
ROUND = 1800                                                # seconds between two looks at the NAS
FIRST = 300                                                 # after a start or waking up: newer saves go first, and you may be about to play
PAUSE = 6 * 3600                                            # after an installation that failed
TRY_SECONDS = 120                                           # for one start of the new version
READY_SECONDS = 600                                         # until the files are replaced: a NAS that hangs may not keep the watcher from its games for longer


# ---------------------------------------------------------------- the settings, for the menus, gaming mode and the panel
def is_on(settings):
    return settings.get(SWITCH) is True


def after(settings):
    """'1 day': how long a version must be out. A value written by hand counts too (2, "2 days"); what cannot be read is 1 day."""
    text = str(settings.get(AFTER, "")).strip().lower()
    found = re.fullmatch(r"(\d{1,4})( days?)?", text)

    if text == "at once" or found and int(found.group(1)) == 0:
        return CHOICES[0]

    days = int(found.group(1)) if found else 1
    return f"{days} day{'' if days == 1 else 's'}"


def wait_seconds(settings):
    return 0 if after(settings) == CHOICES[0] else int(after(settings).split()[0]) * DAY


def controls(settings):
    """What a panel shows: a switch, and a control with several values."""
    now = after(settings)
    return [{"key": SWITCH, "text": "Install new versions by itself", "on": is_on(settings)},
            {"key": AFTER, "text": "A new version must be out for", "value": now, "choices": [*CHOICES, *([now] if now not in CHOICES else [])]}]


def set_control(sm, key, value):
    """(done, text). value: True / False or on / off for the switch, one of CHOICES for the time. Any other value changes nothing."""
    text = str(value).strip()

    if key == SWITCH:
        new = {"on": True, "true": True, "off": False, "false": False}.get(text.lower())
    elif key == AFTER:
        new = next((choice for choice in CHOICES if choice.lower() == text.lower()), None)
    else:
        new = None

    if new is None:
        return False, f"Not changed: {key} cannot be {text!r}."

    was = {}

    def change(data):
        settings = data.setdefault("Settings", {})
        was["same"] = settings.get(key) == new
        settings[key] = new
        was["text"] = (f"New versions by itself: {'on, ' + (after(settings) if wait_seconds(settings) else 'at once') + ' after the PC' if is_on(settings) else 'off'}."
                       + (" It looks within a few minutes, while nothing is open, then every half hour." if is_on(settings) else ""))
        return not was["same"]

    try:
        saved = sm.edit_games_json(change)
    except (OSError, ValueError) as error:
        return False, f"Not changed: Games.json could not be written ({error})."

    if saved:
        sm.plog.info("UPGRADE  %s set to %s", key, new)

    return bool(saved or was.get("same")), was.get("text", "Not changed.")


def status_lines(sm, settings, device):
    """For pcwatch --status on the Deck."""
    if not is_on(settings):
        return ["  New versions: you install them (menu U). Settings can let the Deck do it by itself"]

    try:
        text = json.loads((sm.SCRIPT_DIR / "State" / f"{sm.safe_name(device)}-pcwatch.json").read_text(encoding="utf-8")).get("update")
    except (OSError, ValueError, AttributeError):
        text = ""

    return [f"  New versions: installed by itself, {after(settings).lower()} after your other device" + (f". {text}" if text else "")]


# ---------------------------------------------------------------- may it be installed?
PRESSED = "GSM_PANEL_WORK"                                  # in the environment of `upgrade --auto` when somebody pressed the button (by_button)


def at_work(sm, config, platform, commands, mine, playing=False):
    """
    What is open that must end first (None = nothing): a game or emulator (solving.something_runs), or another program of the save manager: a menu, a launch, its
    helper, a sync. mine: the process numbers that do not count. A list that is empty or cannot be read counts as something.
    playing (16.3): you pressed the button yourself: a game may be open, and the launch that waits for it (it has all its parts loaded: sm.load_parts); a menu or a sync may not.
    """
    import solving

    try:
        commands = commands()
    except Exception as error:
        return f"something ({error})"

    if not commands:
        return "something (no list of programs)"

    found = "" if playing else solving.something_runs(sm, config, platform, commands=lambda: commands)

    if found:
        return found

    # that one leaves our own menu out, also Steam's line around it: here it counts
    # 16.2: a look of the panel, and the watcher itself, change no save and hold nothing open (a backup that it makes is a program of its own)
    looks = lambda words: "panel" in words and "--json" in words or "pcwatch" in words and "--auto" in words or playing and bool(set(words) & {"launch", "launchgroup", "launchwatch"})
    ours = [number for number, words in commands if number not in mine and not looks(words) and (any("savemanager.py" in w.lower() for w in words) or solving.our_menu(words))]
    return "another window of Game Save Manager" if ours else None


def out_for(sm, settings, platform, primary, version):
    """
    Seconds since another device runs this version (or a newer one), None = none does. By the date of its version.json, which is written once for each version:
    first by the clock of the NAS (age_there), and when the text in it says less, that counts. So no wrong clock on one of the devices makes it early.
    """
    longest = None

    for device, runs, when in sm.other_device_versions(settings, platform, primary):
        if sm.version_key(runs) < sm.version_key(version):
            continue

        try:
            age = max(0, sm.age_there(sm.nas_dir(primary, sm.NAS_SETTINGS) / device / "version.json"))
        except OSError:
            continue                                        # the NAS went away: nobody knows

        try:
            told = (datetime.now() - datetime.fromisoformat(when)).total_seconds()
            age = min(age, told) if told >= 0 else age      # a date in the future says nothing
        except (TypeError, ValueError):
            pass

        longest = max(age, longest or 0)

    return longest


def on_nas(sm, config, platform):
    """(version, package, why it waits: "" = it may be installed) of the newest package on the NAS, None = nothing newer there."""
    settings = config.get("Settings", {})
    primary, _ = sm.get_roots(settings, platform)

    if sm.holiday_mode(settings, platform) or not primary or not sm.reachable(primary):
        return None

    found = sm.newer_on_nas(config, platform)

    if not found:
        return None

    version, package = found

    if sm.version_key(version) <= sm.version_key(sm.skipped_version()):
        return version, package, f"left alone, {sm.upgrade_note('skipped').get('why') or 'you went back from it'}; menu U installs it"

    out = out_for(sm, settings, platform, primary, version)

    if out is None:                                         # not there yet, or that device went back from it
        return version, package, "waits until your other device runs it"

    if out < wait_seconds(settings):
        return version, package, f"waits until your other device has run it for {after(settings)}"

    return version, package, ""


# ---------------------------------------------------------------- the watcher's side
def look(watcher, now):
    """Every minute, by the Deck's watcher (pcwatch.Watcher.new_version). True: another version is in place, so the watcher ends and is started again."""
    sm = watcher.sm

    if not watcher.update_looked:                           # the first whole round of this program
        watcher.update_looked = True
        proved(watcher)
        tell(watcher)

    if watcher.update_stuck and now >= watcher.next_update:
        watcher.next_update = now + ROUND

        if sm.roll_back(sm.UPGRADE_BACKUPS / str(sm.upgrade_note("trial").get("kept"))) == 0:
            watcher.update_stuck = False
            sm.write_upgrade_note("trial")
            tell(watcher)

    if watcher.update_stuck:
        return False

    chosen = (is_on(watcher.settings), after(watcher.settings))

    if chosen != watcher.update_chosen:                     # 16.2: "At once" did nothing for up to half an hour
        watcher.next_update = 0 if watcher.update_chosen is not None and chosen[0] else watcher.next_update
        watcher.update_chosen = chosen

    if not is_on(watcher.settings):
        watcher.update_text = ""
        watcher.solved("update")

        if now >= watcher.awake + FIRST and not now < watcher.next_update <= now + PAUSE and not watcher.now_open():      # 16.2: only looked, for the button in the panel
            watcher.next_update = now + ROUND
            found = on_nas(sm, watcher.config, watcher.platform)
            watcher.newer = found[0] if found else ""

        return False

    if now < watcher.awake + FIRST or now < watcher.next_update <= now + PAUSE:      # further away than that: the clock was put back
        return False

    if watcher.open or watcher.closed or watcher.handing or watcher.busy() or watcher.now_open() or at_work(sm, watcher.config, watcher.platform, watcher.commands, {os.getpid()}):
        return False                                        # it stays due: soon after the game

    watcher.next_update = now + ROUND
    found = on_nas(sm, watcher.config, watcher.platform)

    watcher.newer = found[0] if found else ""

    if not found:
        watcher.update_text = ""
        return False

    version, package, why = found
    text = f"{version} is on the NAS: {why}" if why else ""

    if text and text != watcher.update_text:
        watcher.log(text)

    watcher.update_text = text
    return False if why else install(watcher, now, version, package)


def install(watcher, now, version, package):
    sm = watcher.sm
    watcher.log(f"installing {version} (this is {sm.__version__})")
    code = watcher.command("upgrade", "--auto", str(package))
    there = sm.read_version(sm.SCRIPT_DIR / "savemanager.py")

    if sm.version_key(there) == sm.version_key(version) and code not in (STARTS_NOT, STUCK):
        watcher.log(f"{version} is installed: starting again")
        return True

    if sm.kept_before_cut() and sm.upgrade_note("trial"):   # it was ended in the middle: the next start puts the old version back
        watcher.log(f"the installation of {version} was cut off: starting again")
        return True

    if code == STARTS_NOT:
        tell(watcher)
    elif code == STUCK:
        watcher.next_update, watcher.update_stuck = now + ROUND, True
        watcher.stamp = watcher.files_stamp()               # this one goes on: what lies there now could not take over. It tries again to put the old version back
        watcher.problem("update", f"Version {version} does not start here, and {sm.__version__} could not be put back yet (see the log). It is tried again every half hour.")
    elif code == NOT_NOW or not sm.reachable(sm.get_roots(watcher.settings, watcher.platform)[0]):
        watcher.log(f"{version} was not installed now, nothing was changed: later again")
    else:
        watcher.next_update = now + PAUSE
        watcher.problem("update", f"Version {version} could not be installed by itself (see the log). Nothing was changed, {sm.__version__} still runs. Menu U tries it too.")

    return False


def proved(watcher):
    """The first round of a version that was installed by itself is over: from now on it counts."""
    sm, trial = watcher.sm, watcher.sm.upgrade_note("trial")

    if trial and trial.get("version") == sm.__version__:
        sm.write_upgrade_note("trial")
        watcher.log(f"version {sm.__version__} was installed by itself and works")
        sm.note_event(watcher.device, "updated", text=f"Game Save Manager was updated to {sm.__version__} by itself")
        watcher.notice("Game Save Manager", f"This Deck now runs version {sm.__version__}.")


def tell(watcher):
    """A version that did not start here is a problem that stays visible until a newer one is installed; it is noted only once."""
    sm = watcher.sm
    skipped = sm.upgrade_note("skipped")

    if not skipped.get("failed"):
        watcher.solved("update")
    elif not skipped.get("told"):
        watcher.problem("update", f"Version {skipped.get('version')} does not work on this Deck ({skipped.get('why')}). It went back to {sm.__version__} by itself. "
                                  "A newer version is tried again.")
        sm.write_upgrade_note("skipped", **dict(skipped, told=True))


# ---------------------------------------------------------------- the side of `upgrade --auto` (savemanager.cmd_upgrade)
def starts(sm, folder, platform, version):
    """
    (why the program in this folder does not work, was it not certain). --safe: without the NAS. The second start loads the watcher, the part that must live for
    the Deck to go on. Too slow, or ended from outside because the Deck goes off: not certain.
    """
    for words in (("version",), ("pcwatch", "--status")):
        try:
            run = subprocess.run([sys.executable, str(folder / "savemanager.py"), "--safe", "--os", platform, *words], cwd=str(folder), stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=TRY_SECONDS, creationflags=sm.NO_WINDOW)
        except (subprocess.TimeoutExpired, OSError):
            return "", True

        lines = run.stdout.decode("utf-8", "replace").strip().splitlines()

        if run.returncode < 0:
            return "", True

        if run.returncode:
            return f"'{' '.join(words)}' stopped with code {run.returncode}: {(lines or ['no text'])[-1][:200]}", False

        if words == ("version",) and f"Game Save Manager {version}" not in [line.strip() for line in lines]:
            return "it does not say that it is this version", False

    return "", False


class Update:
    """What an Upgrade by the watcher does more than one by hand. Only in a process of its own: `upgrade --auto`."""

    def __init__(self, sm, config, platform):
        self.sm, self.config, self.platform, self.turn = sm, config, platform, None
        self.limit = threading.Timer(READY_SECONDS, os._exit, (NOT_NOW,))       # nothing here is changed before begin()
        self.limit.daemon = True
        self.limit.start()

    def tried(self, new_dir, version, names):
        """0 = it starts in a copy of the program folder, with a copy of your settings; else how to end. Nothing here is changed."""
        sm = self.sm

        if sm.version_key(version) <= sm.version_key(sm.__version__):
            print(f"Nothing to do: {version} is not newer than {sm.__version__}.")
            return FAILED

        folder = Path(tempfile.mkdtemp(prefix="gsm-upgrade-"))

        try:
            sm.tell_work(f"Trying {version} in a test folder", 25)      # 16.2: for the button in the panel

            for name in dict.fromkeys([*sm.PROGRAM_FILES, *names, *sm.REPLACE_FILES, *sm.MERGE_FILES, "Games.json", "MyIDs.json"]):
                source = new_dir / name if name in names and (new_dir / name).is_file() else sm.SCRIPT_DIR / name

                if source.is_file():
                    shutil.copyfile(source, folder / name)

            problem, unsure = starts(sm, folder, self.platform, version)
        except OSError as error:
            problem, unsure = "", True
            print(f"It could not be copied: {error}")
        finally:
            shutil.rmtree(folder, ignore_errors=True)

        if problem:
            return self.not_this_one(version, problem)

        if unsure:
            print("The new version could not be tried in time. Nothing was installed.")
            sm.plog.info("UPGRADE  %s could not be tried in time: not installed", version)

        return FAILED if unsure else 0

    def not_this_one(self, version, problem):
        self.sm.plog.warning("UPGRADE  %s does not work here: %s", version, problem)
        self.sm.skip_version(version, problem, failed=True)
        print(f"{version} does not work here ({problem}). It is not installed.")
        return STARTS_NOT

    def begin(self, version, kept):
        """The last question before a program file is touched. Raises NotNow; else no backup or sync begins until end()."""
        sm = self.sm
        self.limit.cancel()
        self.turn = sm.save_turn("backup", 0, say=False)

        if not self.turn.__enter__():
            raise sm.NotNow("a backup or sync is running")

        import pcwatch
        found = at_work(sm, self.config, self.platform, pcwatch.proc_commands, {os.getpid(), os.getppid()}, bool(os.environ.get(PRESSED)))      # the watcher started this one, or the button

        if found:
            raise sm.NotNow(f"{found} is open")

        sm.write_upgrade_note("trial", version=version, kept=kept.name, starts=0)
        sm.tell_work(f"Putting the files of {version} in place", 65)

    def end(self):
        """The files are in place, or the old ones are. When it was cut off in between, the note stays for mend_own_update."""
        sm = self.sm

        if self.turn:
            self.turn.__exit__()

        try:
            if sm.read_version(sm.SCRIPT_DIR / "savemanager.py") == sm.__version__ and not sm.halfway_note().exists():
                sm.write_upgrade_note("trial")
        except OSError:
            pass                                            # mend_own_update clears it away

    def counts(self, kept, version):
        """0 = it starts in its place too; else the version from before it is back."""
        sm = self.sm
        sm.tell_work(f"Starting {version} once", 80)
        problem, _ = starts(sm, sm.SCRIPT_DIR, self.platform, version)      # it did a moment ago in the copy, so a slow start is only slow

        if not problem:
            return 0

        self.not_this_one(version, problem)

        if sm.roll_back(kept):
            return STUCK

        sm.write_upgrade_note("trial")
        return STARTS_NOT


# ---------------------------------------------------------------- 16.2: the button in the panel of the Deck
def by_button(sm, config, platform):
    """
    "Install 16.4 now": the same way as by itself (tried in a copy first, back again when it does not start), without the wait of the setting. Nothing while our own menu is
    open; a game may be (16.3). The turn of the backups is not held here: `upgrade --auto` takes it right before a file is replaced.
    """
    import pcwatch
    import solving
    _, why = solving.nas_or_why(sm, config.get("Settings", {}), platform)

    if why:
        return why

    sm.tell_work("Looking on the NAS for a new version", 5)
    found = sm.newer_on_nas(config, platform)

    if not found:
        return solving.told(True, "newest", f"There is nothing newer on the NAS: {sm.__version__} is the newest version.")

    version, package = found
    runs = at_work(sm, config, platform, pcwatch.proc_commands, {os.getpid()}, playing=True)
    game = "" if runs else solving.something_runs(sm, config, platform)      # only for the words at the end

    if runs:
        return solving.told(False, "open", f"{version} was not installed: {runs} is open. Close it first, then press again.")

    sm.plog.info("UPGRADE  %s: pressed in the panel", version)
    sm.tell_work(f"Reading the package of {version}", 12)

    try:
        code = subprocess.run([sys.executable, str(sm.SCRIPT_DIR / "savemanager.py"), "upgrade", "--auto", str(package)], cwd=str(sm.SCRIPT_DIR), stdin=subprocess.DEVNULL,
                              timeout=1800, creationflags=sm.NO_WINDOW, env={**os.environ, PRESSED: sm.WORK["what"] or "Update"}).returncode
    except subprocess.TimeoutExpired:
        code = FAILED

    if code == 0 and sm.read_version(sm.SCRIPT_DIR / "savemanager.py") == version:
        return solving.told(True, "installed", f"Version {version} is installed. The watcher changes to it {'after the game' if game else 'by itself'}; open this panel again to see it.")

    return solving.told(False, "failed", {NOT_NOW: f"{version} was not installed now: something was opened or is being backed up. Nothing was changed, press again in a moment.",
                                          STARTS_NOT: f"{version} does not work on this Deck, so {sm.__version__} stays. The log says why.",
                                          STUCK: f"{version} does not start here and {sm.__version__} could not be put back yet. The watcher tries it again; the menu (U) can do it too."}.get(
                                              code, f"{version} could not be installed. Nothing was changed; the log says why, and U in the menu tries it too."))
