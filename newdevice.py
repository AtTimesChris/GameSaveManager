"""
16.0: a PC or Deck that is broken, has a new disk or was installed again gets its settings and saves back from the NAS:
  python savemanager.py newdevice              step by step, one question for each
  python savemanager.py newdevice --nas N:/    the backup folder on the NAS, when it is not found by itself
  python savemanager.py newdevice --check      only the list: what is done, what is left
Started without Games.json in a window, the program offers it by itself. It needs an unpacked program folder and a connected NAS, nothing else.

It is for a device that takes the place of the one from before, under the same name. A second PC or Deck beside the first one would have the same
name (names are kept for each kind of device), and two devices with one name is what no save survives: so that is refused.

Nothing is remembered: each step looks up by itself whether it is done, so it can be stopped at any moment, also by a power cut, and started again.
Nothing on the NAS is replaced. A save that is on this device already (a game that was started anew) is never replaced and never sent: it waits in NEEDS
YOU. Steam, Windows' start and services are changed only by the command that always did it, after a yes of its own; Enter is always "not now".
The notes of the old device about its last common saves are not brought back: with them old saves would count as "in step".
"""
import json, os, re, shutil, sys, time
from datetime import datetime
from pathlib import Path

SHARED_IN = ("", "Games/Saves")                             # where the backup folder lies in a share; there is no search over drives
CLOCK_OFF = 120                                             # seconds, as warn_if_clock_off
MARKS = {"done": "[done]", "todo": "[to do]", "yours": "[you]", "left": "[you]", "later": "[later]"}      # left: only you can, but the next step can be done


class Setup:
    """What one run knows. Nothing of it is written down."""
    def __init__(self, sm, platform, typed=None, check=False):
        self.sm, self.platform, self.typed, self.check = sm, platform, typed, check
        self.root = self.shared = self.config = self.plan = self.search = self.clock = self.writable = None
        self.replaces, self.healthy, self.refused, self.failed = False, False, set(), {}
        self.load()

    def load(self):
        """The settings here. True when there are any."""
        try:
            self.config = self.sm.expand_games(self.sm.load_config(), self.platform)
            self.settings = self.config.get("Settings", {})
            self.device = self.sm.get_device_name(self.settings, self.platform)
        except FileNotFoundError:
            self.config, self.settings, self.device = None, {}, ""

        self.plan = self.search = None
        return self.config is not None

    def primary(self):
        return self.sm.get_roots(self.settings, self.platform)[0] if self.config else self.root


def yes(sm, question):
    """Only a typed Y: a window without a keyboard answers nothing at all."""
    return sm.ask(f"\n{question} [y/N]: ").strip().lower() in ("y", "yes")


# ---------------------------------------------------------------- the NAS
def network_places(platform, mounts="/proc/mounts"):
    """The network folders that are connected now: Windows' network drives, the Deck's cifs / nfs mounts."""
    if platform == "Windows":
        if os.name != "nt":
            return []

        import ctypes
        import string
        drives = ctypes.windll.kernel32.GetLogicalDrives()
        return [Path(f"{letter}:/") for n, letter in enumerate(string.ascii_uppercase) if drives >> n & 1 and ctypes.windll.kernel32.GetDriveTypeW(f"{letter}:\\") == 4]

    try:
        lines = [line.split() for line in Path(mounts).read_text(encoding="utf-8", errors="replace").splitlines()]
    except OSError:
        return []

    return [Path(words[1].replace("\\040", " ")) for words in lines if len(words) > 2 and words[2] in ("cifs", "smb3", "nfs", "nfs4")]


def shared_games(sm, place):
    """(the backup folder in this place, its shared Games.json, what is wrong): (None, None, "") when there is none. Only reads."""
    if not sm.reachable(place):
        return Path(place), None, "not reachable now"

    for inside in SHARED_IN:
        root = Path(place) / inside if inside else Path(place)

        if not sm.reachable(root):
            continue

        try:
            finished, found = sm.run_with_timeout(lambda: sm._read_json(sm.nas_dir(root, sm.SHARED_FOLDER) / "Games.json")[0], 20)
        except ValueError:
            return root, None, "its shared Games.json is damaged. Older ones are in the folder 'history' beside it: put one back first (the other device may have a whole one)"
        except OSError as error:
            return root, None, f"its shared Games.json cannot be read ({error})"

        if not finished:
            return root, None, "it does not answer"

        if found is sm._MISSING:
            continue

        if not isinstance(found, dict) or not isinstance(found.get("Settings"), dict) or not sm._named_list(found.get("Games")):
            return root, None, "its shared Games.json is damaged (no settings or no games in it). Older ones are in the folder 'history' beside it"

        return root, found, ""

    return None, None, ""


def step_nas(at):
    sm = at.sm

    if at.config:
        if sm.holiday_mode(at.settings, at.platform):
            return "yours", "Holiday mode is on, so the NAS is not used: switch it off in Settings, then start this again", None

        root = at.primary()

        if not root:
            return "yours", "Games.json names no NAS folder for this device (Settings > NAS backup folder on this device)", None

        if not sm.reachable(root):
            return "yours", (f"your settings say {root}, and that is not reachable. Connect the NAS there as it was before (the same letter or folder), or change "
                             "it (Settings > NAS backup folder on this device), then start this again"), None
    elif not at.root:
        def choose():
            for place in [at.typed] if at.typed else network_places(at.platform):
                if take(place, asking=not at.typed):
                    return True

            while True:
                text = sm.ask("\nType or drag the backup folder on the NAS here, e.g. N:/ or /home/deck/nas (Enter = stop): ").strip().strip("\"'")

                if not text:
                    return False

                if take(text):
                    return True

        def take(place, asking=False):
            root, found, wrong = shared_games(sm, place)

            if wrong or not root:
                print(f"  {root or place}: {wrong or 'no settings of Game Save Manager there'}.")
                return False

            if asking and not yes(sm, f"The backups are in {root} ({len(found['Games'])} entries). Is that the right folder?"):
                return False

            at.root, at.shared = root, found
            return True

        return "todo", "the folder with your backups has to be found", choose

    root = at.primary()

    if at.writable is None and not at.check:
        at.writable = sm.nas_writable(root)

    if at.writable is False:
        return "yours", f"{root} can be read but not written to (read-only, or full?). Put that right first, then start this again", None

    return "done", str(root), None


# ---------------------------------------------------------------- who is this, and its settings
def last_copy(sm, root, name):
    """The newest dated copy of a device's settings on the NAS, or None."""
    try:
        days = [d for d in (sm.nas_dir(root, sm.NAS_SETTINGS) / sm.safe_name(name)).iterdir() if re.fullmatch(r"\d{4}-\d\d-\d\d", d.name)]
        return max(days, key=lambda d: d.name, default=None)
    except OSError:
        return None


def step_device(at):
    if at.config:
        return "done", f"{at.device} ({at.platform})", None

    names = at.shared["Settings"].get("DeviceNames")
    name = names.get(at.platform) if isinstance(names, dict) else None

    if not name:
        return "yours", (f"the settings on the NAS know no device of this kind ({at.platform}), so there is nothing to put back. A first device is set up by hand: "
                         "copy Games.json here and give it a name (DeviceNames)"), None

    if at.replaces:
        return "done", f"it takes the place of {name}", None

    copy = last_copy(at.sm, at.root, name)
    others = ", ".join(str(n) for p, n in names.items() if p != at.platform)

    def ask():
        print(f"\nOn the NAS this kind of device is called '{name}'" + (f"; its settings were last copied there on {copy.name}" if copy else "") + (f". Other devices: {others}." if others else "."))
        at.replaces = yes(at.sm, f"Does this one take the place of '{name}' (a new disk, installed again, or the old one is broken and not used any more)?")

        if not at.replaces:
            print("  Then it stops here: nothing was changed. A second device of the same kind would have the same name, and each would take the other's saves for its own.")

        return at.replaces

    return "todo", f"does it take the place of '{name}'?", ask


def bring_records(at, name):
    """
    What the device had that is no save: the logs of this month and the play time. The logs because the next push_logs writes a file of the same name on
    the NAS: the ones from before would be gone. Never over a file that is here.
    """
    sm, leaf = at.sm, at.sm.safe_name(name)
    wanted, copy = [], last_copy(sm, at.root, name)

    if copy:
        wanted.append((copy / "State" / f"{leaf}-playtime.json", sm.SCRIPT_DIR / "State"))

    try:
        for path in (at.root / sm.NAS_PROGRAM_DIR / "logs" / leaf).iterdir():
            if path.is_file() and time.time() - path.stat().st_mtime < sm.LOG_PUSH_DAYS * 86400:
                wanted.append((path, sm.SCRIPT_DIR / "Logs" / ("" if path.name in ("crash.log", "launch-calls.log") else leaf)))
    except OSError:
        pass

    for path, folder in wanted:
        try:
            target = folder / path.name

            if target.exists() and path.is_file() and path.suffix == ".log" and not sm.same_copy(path, target):
                target = folder / f"{path.stem}-before{path.suffix}"      # this computer has the same name: its log of today is there already

            if path.is_file() and not target.exists():
                sm.copy_atomic(path, target)
        except OSError as error:
            sm.plog.info("NEWDEV   %s was not brought here (%s)", path.name, error)


def bring_settings(at):
    sm, name = at.sm, at.shared["Settings"]["DeviceNames"][at.platform]
    print("  Getting the settings, the lists and the logs of this month ...")
    bring_records(at, name)

    for file in sm.SHARED_FILES:                            # a list that lies in the program folder already counts as not changed here: no question about it
        try:
            here = sm._read_json(sm.SCRIPT_DIR / file, notes_allowed=True)[0]

            if here is not sm._MISSING and not (sm.SHARED_BASE / file).exists():
                sm.write_json_atomic(sm.SHARED_BASE / file, sm._to_shared(file, here), ensure_ascii=False)
        except (OSError, ValueError) as error:
            sm.plog.info("NEWDEV   %s here cannot be read (%s)", file, error)

    # the name goes along: without it this computer's own name would stand on the NAS as one more device, for ever
    sm.share_settings({"BackupRoots": {at.platform: str(at.root)}, "DeviceNames": at.shared["Settings"]["DeviceNames"]}, at.platform)
    sm._MYIDS_CACHE.clear()

    if not at.load():
        print("  The settings could not be fetched from the NAS. Nothing was changed. Another device may be sharing its settings just now: try again in two minutes.")
        return False

    sm.start_program_log(at.device, "newdevice")
    sm.plog.info("NEWDEV   settings fetched from %s: %d game(s)", at.root, len(at.config["Games"]))
    print(f"  Here: {', '.join(f for f in sm.SHARED_FILES if (sm.SCRIPT_DIR / f).exists())}. {len(at.config['Games'])} game(s).")
    return True


def step_settings(at):
    if at.config:
        return "done", f"Games.json is here, {len(at.config['Games'])} game(s)", None

    return "todo", "fetch Games.json, your IDs and the lists from the NAS", lambda: yes(at.sm, "Fetch your settings (Games.json, IDs, lists) from the NAS?") and bring_settings(at)


# ---------------------------------------------------------------- this device
def step_local(at):
    folder = at.sm.get_roots(at.settings, at.platform)[1]

    if not folder:
        return "yours", "no local backup folder is set (Settings > Local backup folder on this device): without the NAS there is no backup then", None

    if at.sm.reachable(folder):
        return "done", str(folder), None

    above = Path(folder.anchor) if at.platform == "Windows" else Path.home() if Path.home() in folder.parents else folder.parent

    if not at.sm.reachable(above):                          # never on the inner disk because a card or drive is out
        return "yours", f"{folder}: {above} is not there. Connect it, or choose another folder (Settings > Local backup folder on this device)", None

    def make():
        if yes(at.sm, f"Make the folder for the backups on this device, {folder}?"):
            try:
                folder.mkdir(parents=True, exist_ok=True)
                return True
            except OSError as error:
                print(f"  It could not be made: {error}")

        return False

    return "todo", f"{folder} has to be made", make


def step_clock(at):
    if at.check:
        return "later", "looked at when you start this without --check", None

    if at.clock is None:
        skew = at.sm.clock_skew(at.primary())
        at.clock = "could not be compared with the NAS" if skew is None else "" if abs(skew) <= CLOCK_OFF else \
            f"{round(abs(skew) / 60)} minute(s) {'ahead of' if skew > 0 else 'behind'} the NAS. Put it right (date and time settings): dates of saves are compared"

    return ("yours", at.clock, None) if at.clock else ("done", "the same as on the NAS", None)


def step_ids(at):
    names = {n for g in at.config["Games"] for _, path in at.sm.save_locations(g, at.settings, at.platform) for n in re.findall(r"\{(\w+)\}", str(path))}

    if not names:
        return "done", "every save folder has its ID", None

    text = f"some save folders need: {', '.join(sorted(names))}"

    if at.platform != "Windows":
        return "yours", text + " (Settings > Variables in Games.json)", None

    def find():
        if not yes(at.sm, f"{text[0].upper()}{text[1:]}. Look for them on this PC?"):
            return False

        at.sm.cmd_ids(None, at.config, at.platform)
        return at.load()

    return "todo", text, find


def step_moved(at):
    """Only when something is found: with empty notes there is little to go by."""
    if at.check:
        return "later", "looked at when you start this without --check", None

    try:
        import moved

        if at.search is None:
            data = at.sm.read_games_json()[0]
            at.search = moved.Search(at.sm, data, data.get("Settings", {}), at.platform)
            at.search.start()

        found = [j for j in at.search.jobs if j["found"]]
    except Exception as error:
        at.sm.plog.exception("NEWDEV   moved folders could not be looked for")
        return "yours", f"could not be looked at ({error}). Later: More tools > Find moved games", None

    if not found:
        return "done", "none is known to be somewhere else", None

    def look():
        if not yes(at.sm, f"{len(found)} save folder(s) of before may be somewhere else now. Look at them one by one?"):
            return False

        moved.fix(at.sm, at.config, at.search)
        return at.load()

    return "todo", f"{len(found)} folder(s) may be somewhere else now", look


# ---------------------------------------------------------------- the saves
def look_at_saves(at):
    """
    What Sync all's own check says about every game, sorted: fetch, same (only the note is missing), mine (a save was here before the first fetch), away (its
    drive is not here), busy (another device is sending it now), linked (its programs here hold different saves: you choose first), unread. Reads only.
    """
    import moved
    sm, plan = at.sm, {"fetch": [], "same": [], "mine": [], "away": [], "unread": [], "busy": [], "linked": [], "size": 0}
    games = sm.available_games(at.config["Games"], at.settings, at.platform)
    drives, found = {}, sm.analyze_many(games, at.settings, at.platform, at.device, at.primary(), "Looking at every game")
    known = sm.load_conflicts(at.device)

    def connected(game):
        for _, path in sm.save_locations(game, at.settings, at.platform):
            drive = str(moved.drive_of(path, at.platform))

            if drives.setdefault(drive, None) is None:
                drives[drive] = sm.reachable(drive)

            if not drives[drive]:
                return False

        return True

    for game in games:
        name = game["Name"]
        state, details = found.get(name, ("unread", {}))
        new_here = sm.get_base(at.device, name) is None     # never in step from here

        if state == "unread":
            plan["unread"].append(name)
        elif state in ("busy", "linked"):
            plan[state].append(name)
        elif state == "uptodate" and new_here:
            plan["same"].append(game)
        elif state == "pull" and name not in at.failed:
            if connected(game):
                plan["fetch"].append(game)
                plan["size"] += sum(p.stat().st_size for p in details["remote_files"].values())
            else:
                plan["away"].append(name)
        elif (state == "conflict" or state == "local_ahead" and new_here) and name not in known:
            plan["mine"].append((name, details.get("further")))

    return plan


def step_saves(at):
    try:
        at.plan = at.plan or look_at_saves(at)
    except OSError as error:
        at.plan = None
        return "yours", f"the saves on the NAS could not be read ({error}). Start this again when it answers", None

    plan, sm = at.plan, at.sm

    if not sm.reachable(at.primary()):                      # then a game looked as if it had no backup
        at.plan = None
        return "yours", "the NAS went away. Start this again when it is back: it goes on where it was", None

    rest = [f"their drive is not here: {', '.join(plan['away'][:5])}"] if plan["away"] else []
    rest += [f"could not be fetched: {', '.join(sorted(at.failed)[:5])} (see the log)"] if at.failed else []
    rest += [f"could not be looked at: {', '.join(plan['unread'][:5])}"] if plan["unread"] else []
    rest += [f"another device is sending: {', '.join(plan['busy'][:5])}. The next Sync all or the watcher fetches it"] if plan["busy"] else []
    rest += [f"their linked programs here hold different saves, so you choose first: {', '.join(plan['linked'][:5])}"] if plan["linked"] else []

    if not (plan["fetch"] or plan["same"] or plan["mine"]):
        return ("left", "; ".join(rest), None) if rest else ("done", "every save of the NAS that belongs here is here", None)

    text = [f"{len(plan['fetch'])} to fetch ({sm.human_size(plan['size'])})"] if plan["fetch"] else []
    text += [f"{len(plan['same'])} here already"] if plan["same"] else []
    text += [f"{len(plan['mine'])} with another save on this device: that one stays, you choose afterwards"] if plan["mine"] else []

    def fetch():
        print(f"\nSaves: {', '.join(text)}.")
        print("Emulators should be installed and opened once before this, or they put an empty profile beside your saves later. Games may come later.")
        return yes(sm, "Fetch the saves now? Close every game and emulator first.") and fetch_saves(at, plan)

    return "todo", ", ".join(text + rest), fetch


def fetch_saves(at, plan):
    """The watcher's own way to fetch (pull_now), one game after the other: what was fetched stays fetched when it stops halfway. Nothing is sent."""
    import healthcheck
    sm = at.sm
    is_open, opened, fetched = healthcheck.a_game_is_open(sm, at.config, at.platform), [], 0
    at.plan = None

    def started():
        opened.append(is_open())
        return opened[-1]

    if started():
        print(f"  {opened[-1]} is open. Close it, then start this again.")
        return False

    sm.setup_logging("NewDevice", at.device)

    with sm.save_turn("backup", 60) as free:
        if not free:
            print("  Another Game Save Manager is busy. Try again in a moment.")
            return False

        for name, further in plan["mine"]:
            sm.note_conflict(at.device, name, further or sm.NEVER_IN_STEP)

        try:
            sm.GAME_OPENED["ask"] = started                 # asked again right before the files of a save are put in place
            todo = plan["same"] + plan["fetch"]

            for number, game in enumerate(todo, start=1):
                if started():
                    print(f"  {opened[-1]} was started. Close it, then start this again: it goes on where it was.")
                    return False

                text = sm.pull_now(game, at.config, at.platform)
                fetched += text.startswith("Fetched")
                print(f"  [{number}/{len(todo)}] {sm.shown_name(game)}: {text.split('.')[0]}")

                if text.startswith("Fetched") or "already has" in text:
                    continue

                if text.startswith(("Both devices", "This device's save")):      # a save that came meanwhile (a linked program's copy): it waits like the others
                    if game["Name"] not in sm.load_conflicts(at.device):
                        sm.note_conflict(at.device, game["Name"], sm.NEVER_IN_STEP)

                    continue

                if sm.linked_hold(at.device, game["Name"]):  # its programs here hold different saves: that choice waits as well
                    continue

                if any(opened):
                    print(f"  {next(filter(None, opened))} was started. Close it, then start this again: it goes on where it was.")
                    return False

                if not sm.reachable(at.primary()):
                    print("  The NAS went away. What was fetched is whole, and nothing else was changed. Start this again when it is back: it goes on where it was.")
                    return False

                at.failed[game["Name"]] = text
        finally:
            sm.GAME_OPENED["ask"] = None

    sm.plog.info("NEWDEV   %d save(s) fetched, %d were here, %d wait for a choice, %d not fetched", fetched, len(plan["same"]), len(plan["mine"]), len(at.failed))
    return True


def step_choice(at):
    names, linked = sorted(at.sm.waiting_conflicts(at.device), key=str.lower), sorted(at.sm.step_waiting(at.device), key=str.lower)
    waits = names + linked

    if not waits:
        return "done", "no save waits for your choice", None

    text = f"{len(waits)} save(s) wait for your choice (NEEDS YOU): {', '.join(waits[:4])}{' ...' if len(waits) > 4 else ''}"

    def choose():
        if not yes(at.sm, f"{text}. Look at them now, one by one?"):
            return False

        if names:
            at.sm.choose_conflicts(at.config, at.platform, names)

        if at.sm.step_waiting(at.device):                   # the first choice mostly settled it for the linked programs too
            import instep
            instep.ask_waiting(at.sm, at.settings, at.platform)

        at.plan = None                                      # what waited for it can be fetched now
        return True

    return "todo", text, choose


# ---------------------------------------------------------------- what starts by itself: each with a yes of its own, Enter = no
def step_watcher(at):
    import pcwatch
    windows = at.platform == "Windows"

    try:
        on = pcwatch.startup_link().is_file() if windows else pcwatch.service_on()
    except (OSError, KeyError):
        on = False

    if on:
        return "done", "starts with " + ("Windows" if windows else "the Deck"), None

    if not windows and not shutil.which("systemctl"):
        return "later", "this system has no systemd, so nothing can start it by itself", None

    def install():
        return yes(at.sm, f"Start the watcher with {'Windows (a shortcut in your Startup folder)' if windows else 'the Deck (a service of your own user)'}? "
                   "It backs up games when they close.") and not at.sm.run_module("pcwatch", at.config, at.platform, words(install=True))

    return "todo", "backs up games that are closed, and fetches newer saves", install


def step_sender(at):
    import sendwaiting

    if at.platform == "Windows":
        return None                                         # the PC's watcher does it

    if not shutil.which("systemctl"):
        return "later", "this system has no systemd, so there is no timer", None

    if sendwaiting.timer_state()[0]:
        return "done", "on", None

    return "todo", "sends backups that could not reach the NAS", lambda: yes(
        at.sm, "Send waiting backups by itself, every 15 minutes (a timer of your own user)?") and not at.sm.run_module("sendwaiting", at.config, at.platform, words(install=True))


def step_steam(at):
    import steamsetup
    later = "add your non-Steam games to Steam first, then: main menu V, then O, Steam setup"

    try:
        files = steamsetup.current_profile_files(steamsetup.shortcut_files(at.sm, at.platform))
        starts = [script for file in files for _, script in steamsetup.managed_scripts(file)]
    except Exception as error:
        return "later", f"Steam's shortcuts could not be read ({error})", None

    if not files:
        return "later", later, None

    if starts and all(at.sm.same_path_key(s) == at.sm.same_path_key(at.sm.SCRIPT_DIR / "savemanager.py") for s in starts):
        return "done", f"{len(starts)} shortcut(s) start their game through this program", None

    if steamsetup.in_gaming_mode(at.platform):
        return "later", "in desktop mode: steamsetup", None

    return "todo", "launch options for your non-Steam games", lambda: yes(
        at.sm, "Put the launch options into your non-Steam games? Steam is closed for it; you see the list first.") and not steamsetup.run(at.sm, at.config, at.platform)


def step_icon(at):
    windows = at.platform == "Windows"
    desktop = Path(os.environ.get("USERPROFILE") or Path.home()) / "Desktop" if windows else Path.home() / "Desktop"

    if (desktop / ("Game Save Manager.lnk" if windows else "Game Save Manager.desktop")).exists():
        return "done", "on the desktop", None

    return "todo", "an icon on the desktop and in the menu", lambda: yes(at.sm, "Make an icon for Game Save Manager on the desktop?") and not at.sm.cmd_desktopicon(None, at.config, at.platform)


def step_health(at):
    if at.healthy:
        return "done", "looked at just now", None

    def look():
        if not yes(at.sm, "Run the health check now?"):
            return False

        import healthcheck
        healthcheck.health(at.sm, at.config, at.platform)
        at.healthy = True
        return True

    return "todo", "a look at everything", look


# (short name, title, step, must it be done before the next one). The saves come before what starts by itself: no watcher or game may be busy before they are here.
STEPS = (("nas", "The NAS", step_nas, True), ("device", "Which device is this", step_device, True), ("settings", "Your settings", step_settings, True),
         ("local", "Folder for backups on this device", step_local, False), ("clock", "Clock", step_clock, False), ("ids", "Your own IDs", step_ids, False),
         ("moved", "Moved save folders", step_moved, False), ("saves", "Your saves", step_saves, True), ("choice", "Saves to choose", step_choice, False),
         ("watcher", "Watcher", step_watcher, False), ("sender", "Timer for waiting backups", step_sender, False), ("steam", "Steam", step_steam, False),
         ("icon", "Icon", step_icon, False), ("health", "Health check", step_health, False))


def words(**what):
    import types
    return types.SimpleNamespace(**what)


def by_hand(at):
    """What nobody can do for the user."""
    windows = at.platform == "Windows"
    lines = ["install the emulators and games that you miss, and open each emulator once"]
    lines += ["add your non-Steam games to Steam, then run  steamsetup"]
    lines += [] if windows else ["let the NAS connect by itself after a start (NasMount.sh and NasAutoMount.sh, with your password)", "Tailscale, if you used it"]
    lines += ["link RomM again with a new code (romm)"] if at.settings.get("RommAutoSync") and not (at.sm.SCRIPT_DIR / "RomM.json").exists() else []
    return lines


def look(at, name, step):
    """One step's state. A step that needs what an earlier one brings is for later; one that fails is said, never the end of the whole."""
    if not at.config and name != "nas" and (at.root is None or name not in ("device", "settings")):
        return "later", "after the steps before it", None

    try:
        return step(at)
    except Exception as error:
        at.sm.plog.exception("NEWDEV   %s could not be looked at", name)
        return "yours", f"could not be looked at ({error})", None


def show(at):
    print(f"\n  {at.device or 'This device'} ({at.platform}): what is done, what is left")

    for name, title, step, _ in STEPS:
        found = look(at, name, step)

        if found:
            state, text, _ = found
            print(f"  {MARKS[state]:<8} {title}: {text}")


def run(sm, config, platform, args):
    gaming = bool(sm.BIG_STATE.get("ask"))                  # with the controller: only the list
    at = Setup(sm, platform, getattr(args, "nas", None), getattr(args, "check", False) or gaming)
    print("\n  Set up this device from the NAS")

    if at.check:
        show(at)
        print("\n  Nothing was changed." + (" The steps themselves are done in desktop mode: python savemanager.py newdevice" if gaming else " Without --check it goes through the steps, with a question for each."))
        return 0

    said, code = {}, 0

    while True:
        for number, (name, title, step, needed) in enumerate(STEPS, start=1):
            found = look(at, name, step)

            if found is None:
                continue

            state, text, work = found

            if said.get(name) != (state, text):
                said[name] = (state, text)
                print(f"\n  {number:>2} of {len(STEPS)}  {title}: {text}  {MARKS[state]}")

            if state == "todo" and name not in at.refused:
                try:
                    good = work()
                except Exception as error:                  # one step never ends the rest without a word
                    sm.plog.exception("NEWDEV   %s stopped", name)
                    print(f"  This step stopped: {error}")
                    good = False

                sm.plog.info("NEWDEV   %s: %s", name, "done" if good else "not done")

                if not good or not needed:
                    at.refused.add(name)                    # offered once; what is left of it is in the list at the end

                if good:
                    break                                   # everything is looked at again, from the first step

            if needed and state not in ("done", "left"):
                code = 1
                break
        else:
            break

        if code:
            break

    if config is not None and at.config and config is not at.config:
        config.clear()                                      # the menu goes on with what is here now
        config.update(at.config)

    if code:
        print("\n  It stops here. Start it again at any time: what is done stays done.  python savemanager.py newdevice")
        return 1

    print("\n  Ready. What only you can do:")

    for line in by_hand(at):
        print(f"    - {line}")

    left = [title for name, title, _, _ in STEPS if said.get(name, ("done",))[0] in ("todo", "yours", "left")]
    print(f"  Left for later: {', '.join(left)}. Start this again for the list." if left else "  Every step is done.")
    return 0
