"""
16.0  Settling a problem from anywhere: a button in the Decky panel, the icon by the clock, gaming mode, doctor --fix. This file decides nothing about a save; it only
asks and calls what the program has already.
    problems_here     every open problem of this device, with the words on its button, or what to do when there is none
    solve             puts one of them right. One that needs a choice between two saves changes nothing by itself: it answers "asks"
    look, choose      two different saves: look shows both (only reads) and gives a token for exactly these two; choose settles it, and does nothing when the token is not the
                      one of the saves that are there now: a screen can be old. This is the one way to choose without a typed question
    something_runs    may a save be replaced now? Everything here that can put another save in its place asks it before the work and again right before the files are replaced:
                      the Deck's quick menu opens over a running game
A key names a problem: "<kind> <game or name>" (otherdevices.own_problems). Commands (exact names only; with --json the last line printed is one line of JSON; exit code 0 = ok):
    choose --json | choose "<game>" --json | choose "<game>" mine --token T --json          solve --list --json | solve "<key>" --json
The answer of solve and choose: {"ok", "result", "sent", "text"}; result = kept | fetched | settled | done | changed | busy | open | offline | asks | failed.
"""
import argparse
import contextlib
import hashlib
import io
import json
import shutil
import tempfile
import time
from pathlib import Path

OURS = ("savemanager.py", "gamesavemanager.sh", "gamesavemanager.bat")
LAUNCHES = ("launch", "launchgroup", "launchwatch")


def our_menu(words):
    """Is this Steam's line around our own menu (gaming mode)? Steam starts it as it starts a game, and it is none. 'launch' is a game."""
    names = {word.strip('"').replace("\\", "/").rsplit("/", 1)[-1].lower() for word in words}
    return "SteamLaunch" in words and bool(names & set(OURS)) and not set(words) & set(LAUNCHES)


SAID_CLOSED = {"on": False}      # you said yourself that the game is closed (really_closed); only on the PC, only for one work


def by_launch(sm, device, numbers, only=None):
    """Does a 'launch' run now? Its lock names a program that lives. One that cannot be read counts as yes; an old one without a number is what a power cut left. only: of these games."""
    for lock in sm.state_files("launch-*.lock", device):
        if only is not None and lock.name not in {f"{sm.safe_name(device)}-launch-{sm.safe_name(name)}.lock" for name in only}:
            continue

        try:
            if int(lock.read_text(encoding="utf-8").strip()) in numbers:
                return True
        except FileNotFoundError:
            continue
        except ValueError:
            if time.time() - lock.stat().st_mtime < 60:     # it is being written
                return True

    return False


def programs_of(sm, config, platform, game):
    """The program names that can have this game's save open, also those of its linked programs and of the other emulators. game None: of every game."""
    import instep
    import pcwatch
    settings, names = config.get("Settings", {}), set()

    for one in config.get("Games", []) if game is None else [game, *sm.linked_entries(game, settings, platform)]:
        names |= {pcwatch.plain(name) for name in sm.process_names(one)}

    linked = settings.get("StepGroups") and settings.get("KeepInStep", True)

    for group in (instep.groups(sm, settings, platform) if game is None else sm.step_groups_of(settings, platform, game)) if linked else ():
        names |= {pcwatch.plain(name) for copy in group["copies"] for name in copy["process"]}

    return names


def something_runs(sm, config, platform, game=None, running=None, commands=None):
    """
    The name of what is open now and may use this game's save (game None: any save), "" = nothing. On the Deck every game counts, whoever knows it, and every emulator; on the
    PC the programs in Games.json (a game without one cannot be seen there). When it cannot be answered, that counts as open.
    running, commands: the watcher's own ways to ask for the list of programs (the PC, the Deck); else pcwatch's.
    """
    try:
        import pcwatch
        windows, lines = platform == "Windows", []

        if windows:
            names, numbers = (running or pcwatch.running_programs)()
        else:
            lines = (commands or pcwatch.proc_commands)()

            if not lines:
                raise OSError("there is no list of programs")

            names, numbers = set().union(*(pcwatch.command_names(words) for _, words in lines)), {number for number, _ in lines}

        said = windows and SAID_CLOSED["on"]                # then only this very game counts, and its own programs
        only = None if not said else [one["Name"] for one in ([game, *sm.linked_entries(game, config.get("Settings", {}), platform)] if game else ())]

        if by_launch(sm, sm.get_device_name(config.get("Settings", {}), platform), numbers, only):
            return "a game (by launch)"

        wanted = programs_of(sm, config, platform, game)
        found = sorted((names if windows else pcwatch.as_known(names, wanted)) & wanted)
        return found[0] if found else "" if windows else pcwatch.open_game([line for line in lines if not our_menu(line[1])]) or ""
    except Exception as error:
        return "" if SAID_CLOSED["on"] and platform == "Windows" else f"something ({error})"


# ---------------------------------------------------------------- the answers, and the watch over a game that starts
WAIT = 20                                                   # seconds for another Game Save Manager that is busy: somebody looks at a button and waits


def told(ok, result, text, sent=False):
    return {"ok": ok, "result": result, "sent": bool(sent), "text": text}


BUSY = "Another Game Save Manager is busy with the saves right now. Try again in a moment."
OTHER_SAVE = "Nothing was changed: one of the saves is another one than you were shown. Look again, then choose."


def is_open(name):
    return told(False, "open", f"Nothing was changed: {name} is open, and it could write its old save again. Close it first, then try again.")


@contextlib.contextmanager
def watch_games(sm, config, platform, game=None, ask=None):
    """
    While this works, it is asked again right before the files of a save are put in place whether something was opened (sm.game_opened); what was found is in the list that this
    gives. When something is open at the beginning, a backup writes no other emulator's copy and no linked program.
    ask (16.8): another way to ask (the watcher's own list of programs); then only the question is set, and what a backup writes stays as it is.
    The one place, with only_the_save, that sets GAME_OPENED and ONLY_THE_SAVE; at its end both are again what they were.
    """
    before, opened = (sm.GAME_OPENED["ask"], sm.ONLY_THE_SAVE["on"]), []
    look = ask or (lambda: something_runs(sm, config, platform, game))

    def question():
        opened.append(look())
        return opened[-1] or None

    sm.GAME_OPENED["ask"], sm.ONLY_THE_SAVE["on"] = question, before[1] or not ask and bool(look())

    try:
        yield opened
    finally:
        sm.GAME_OPENED["ask"], sm.ONLY_THE_SAVE["on"] = before


def only_the_save(sm, on=True):
    """16.8: from now on a backup writes (on) no other emulator's copy and no linked program. Inside watch_games: until its end; a command of its own: until it ends."""
    sm.ONLY_THE_SAVE["on"] = bool(on)


# ---------------------------------------------------------------- the problems of this device
SYNC = "Sync all"
# kind: (the words on its button, what to do by hand). "" = no button: then the second one is all there is to say.
KINDS = {
    "session": ("Back it up now", ""),
    "choice": ("Compare and choose", ""),
    "linked": ("Compare and choose", ""),
    "backup": ("Try the backup again", ""),
    "send": ("Send what waits", ""),
    "damaged": ("Put the backup right", ""),
    "fetch": ("Fetch it now", ""),
    "instep": ("Bring them in step now", ""),
    "after": ("Back up its games now", ""),
    "watcher": ("Start the watcher", ""),
    "settings": ("Read the settings again", ""),
    "restore": ("", "The backup itself is right. Restore this game on your other device, or read the log to see what this one could not write."),
    "update": ("", "Press U in the menu (gaming mode: UPDATE) to install it by hand."),
    "profile": ("", "Open the health check: it says which user of the emulator has the newer saves. Choose that one in the emulator, or change the entry with Edit a game."),
    "unseen": ("", f"The watcher tries it again by itself. {SYNC} backs up everything meanwhile."),
    "sync": ("", f"Start {SYNC}: it says why a backup is not sent."),
    "newer": ("", "If the game shows your old save: close it without saving and start it again."),
}
ASKS = ("choice", "linked")


def text_here(entry):
    """The text of a problem for this device's own screens: the list was written for the other ones."""
    text = entry["text"].removeprefix("watcher: ").replace("its last backup is only on that device", "its last backup is only on this device")
    return text.removesuffix(" there") if text.endswith("waits for your choice there") else text


def games_of_program(sm, config, name):
    import pcwatch
    return [game for game in config.get("Games", []) if name in {pcwatch.plain(one) for one in sm.process_names(game)}]


def button_of(sm, config, platform, kind, entry):
    """(words, what to do by hand) for this very problem: a button that cannot work is none."""
    words, by_hand = KINDS.get(kind, ("", "The log says more: python savemanager.py log"))

    if kind in ("session", "choice", "backup", "send", "fetch") and entry["game"] not in {game["Name"] for game in config.get("Games", [])}:      # and never a game that is only called like it
        return "", "This game is not on this device any more, so there is nothing to do for it here."

    if kind == "damaged" and not entry["game"]:
        return "", "No game here uses this backup, so this device cannot put it right. Restore an older version, or look on your other device."

    if kind == "after" and not games_of_program(sm, config, entry["key"].partition(" ")[2]):
        return "", "No game here has this program any more. More tools > Backup all games makes sure."

    if kind == "watcher" and platform != "Windows":
        import pcwatch

        if not pcwatch.service_on():
            return "", "The watcher is switched off here. More tools > Deck watcher switches it on."

    return words, by_hand


def problems_here(sm, config, platform, late=None):
    """
    Every open problem of this device, oldest first, from this device's files only: [{"key", "game", "name" (as it is shown), "text", "since", "button": the words on it, "asks":
    it needs a choice, "do": what to do by hand when button is ""}]. late: the answer of sendwaiting.here_only, when it is there already.
    """
    import otherdevices
    found = []

    for entry in otherdevices.own_problems(sm, config, platform, late):
        kind, _, name = entry["key"].partition(" ")
        words, by_hand = button_of(sm, config, platform, kind, entry)
        found.append(dict(entry, text=text_here(entry), name=sm.name_shown(entry["game"] or name, config.get("Games", [])), button=words, asks=kind in ASKS, do=by_hand))

    return found


# ---------------------------------------------------------------- two different saves: look
def this_one(platform):
    return {"Windows": "This PC", "SteamDeck": "This Deck"}.get(platform, "This device")


def named(device):
    """"the PC", in a sentence."""
    return device[:1].lower() + device[1:] if device.lower().startswith(("the ", "another ")) else f"the {device}"


def make_token(*parts):
    """It stands for exactly these saves: made from what is in them, never from a date. Nothing is stored, it is worked out again."""
    return hashlib.sha256("\n".join(map(str, parts)).encode("utf-8")).hexdigest()[:24]


def token_of(sm, name, details):
    before = details.get("before")
    return make_token(name, sm.folder_digest(details["local_files"]), sm.read_meta(details["game_folder"]).get("digest"), sm.folder_digest(details["remote_files"]),
                      before["name"] if before else "")


def nothing_found(key, state, why):
    return {"key": key, "name": "", "state": state, "token": "", "why": why, "sides": [], "compare": None}


def side(number, title, button, files, about, off=""):
    return {"id": number, "title": title, "button": button, "off": off}, files, about


NEAR_MOST, ROOM = 300 * 1024 * 1024, "gsm-look-"     # 16.11: the largest save that is copied to this device to be looked at; the temporary folder for it


@contextlib.contextmanager
def reading_room():
    """16.11: an empty temporary folder, gone afterwards. One that a stopped look left behind goes when it is an hour old."""
    for old in Path(tempfile.gettempdir()).glob(f"{ROOM}*"):
        try:
            if time.time() - old.stat().st_mtime > 3600:
                shutil.rmtree(old, ignore_errors=True)
        except OSError:
            pass

    with tempfile.TemporaryDirectory(prefix=ROOM, ignore_cleanup_errors=True) as folder:
        yield Path(folder)


def nearby(sm, files, room):
    """16.11: the same files, copied from the NAS into `room`, several at a time: a comparison reads each of them more than once. A few files or a very large save stay where they are."""
    if len(files) < 8 or sum(sm.several_at_a_time(lambda path: path.stat().st_size, files.values())) > NEAR_MOST:
        return files

    near = {name: room / name for name in files}

    for folder in {path.parent for path in near.values()}:
        folder.mkdir(parents=True, exist_ok=True)

    sm.several_at_a_time(lambda name: shutil.copy2(files[name], near[name]), files)
    return near


def seen_here(sm, files, here, folder, room):
    """
    16.12: the save on the NAS, as little of it read as can be, only to show it: its files are known by the note next to the backup (savemanager.files_noted). One that is the same here
    is read here; of one that does not say how far the game is only the fingerprint counts; the others are copied to this device first. Without a note: nearby, as before.
    """
    noted, progress = sm.files_noted(folder, sm.read_meta(folder))

    if not noted:
        return nearby(sm, files, room)

    stats, found, rest = dict(zip(files, sm.several_at_a_time(lambda path: path.stat(), files.values()))), {}, []

    for name, path in files.items():
        sha, size = noted.get(name, ("", -1))
        known = {"seen": stats[name], "sha": sha if size == stats[name].st_size else ""}
        mine = here.get(name)

        if known["sha"] and mine and mine.stat().st_size == size and sm.file_hash(mine) == sha:
            found[name] = sm.seen_file(mine, **known)
        elif known["sha"] and progress is not None and name not in progress:
            found[name] = sm.seen_file(path, **known)
        else:
            found[name] = path
            rest.append(name)

    if sum(stats[name].st_size for name in rest) <= NEAR_MOST:
        for name in rest:
            (room / name).parent.mkdir(parents=True, exist_ok=True)

        sm.several_at_a_time(lambda name: shutil.copy2(files[name], room / name), rest)
        found.update({name: room / name for name in rest})

    return found


def look_at_game(sm, config, platform, key, name, room=None):
    """(the answer of look without the comparison, the game, details as settle_one gives them, the saves of the sides, who made them). Only reads.
    room (16.11): a temporary folder: the save on the NAS is read there. Only for showing: who replaces something works with the files themselves."""
    settings = config.get("Settings", {})
    device, (primary, _) = sm.get_device_name(settings, platform), sm.get_roots(settings, platform)
    game = next((g for g in config.get("Games", []) if g["Name"] == name), None)
    answer = lambda state, why, **more: (dict(nothing_found(key, state, why), name=sm.shown_name(game) if game else name, **more), game, {}, [], [])

    if game is None:
        return answer("gone", "This game is not on this device any more.")

    if sm.holiday_mode(settings, platform):
        return answer("offline", "Holiday mode is on, so the NAS is not used. You can choose when it is off again.")

    if not primary or not sm.reachable(primary):
        return answer("offline", "The NAS is not reachable now, and one of the two saves is there. Try again later.")

    game = sm.newest_switch_copy(game, platform)

    if sm.linked_hold(device, name):
        return answer("other", f"Not yet: {sm.linked_hold(device, name)}.")

    note, folder = sm.load_conflicts(device).get(name) or {}, sm.game_dir(primary, name)
    waits = name in sm.waiting_conflicts(device)

    if sm.held_for_choice(note.get("why", "")) and waits:
        details, meta = sm.held_details(game, settings, platform, device, primary)
        state = ("busy" if sm.upload_runs(folder / sm.PUSH_MARKER, device) else
                 "uptodate" if sm.same_as_shared(details, meta) else "conflict" if details["local_files"] or details["remote_files"] else "nopath")
    else:
        state, details = sm.analyze_for_pull(game, settings, platform, device, primary)

        if state == "conflict" and settings.get("StepGroups") and settings.get("KeepInStep", True) and name in sm.linked_known(device)[1]:
            import instep
            state = "local_ahead" if instep.line_goes_on(sm, game, settings, platform, sm.read_meta(folder)) else state
        else:
            state = sm.waits_by_date(device, name, state, details)

    if (state != "conflict" or not details.get("remote_files")) and not sm.reachable(primary):      # it went away while it was looked at: then everything looks like "nothing there"
        return answer("offline", "The NAS stopped answering. Try again later.")

    if state != "conflict":
        return answer(*{"uptodate": ("same", "This device has the same save as the NAS: there is nothing to choose."),
                        "busy": ("busy", "Another device is sending this game to the NAS right now. Try again in a moment."),
                        "nopath": ("gone", "This game has no save on this device."),
                        "nocloud": ("other", f"There is no save of this game on the NAS, so there is nothing to choose: {SYNC} sends this one."),
                        "pull": ("other", f"Nothing to choose: only another device changed this save. {SYNC} fetches it."),
                        "local_ahead": ("other", f"Nothing to choose: this device goes on from the save on the NAS. {SYNC} sends it."),
                        "linked": ("other", f"Not yet: {details.get('why')}.")}.get(state, ("other", f"Nothing to choose here now. {SYNC} settles it.")), raw=state)

    if room and details.get("remote_files"):
        details["remote_files"] = seen_here(sm, details["remote_files"], details["local_files"], folder, room)

    here, there, before = this_one(platform), str(details.get("device") or "the other device"), details.get("before")
    there = "The NAS" if there == device else there         # an older save of this device itself: "the PC" on both sides says nothing
    runs = something_runs(sm, config, platform, game)
    off = f"{runs} is open: close it first" if runs else ""
    sides = [side("mine", here, f"Use the save of {here[0].lower() + here[1:]}", details["local_files"], {"device": device})] if details["local_files"] else []
    sides += [side("theirs", there, f"Use the save {'on' if there == 'The NAS' else 'of'} {named(there)}", details["remote_files"], sm.about_shared(folder), off)] if details["remote_files"] else []
    sides += [side("before", "The one before", f"Put back {sm.before_line(details)}", before["files"], {"device": device, "saved": before["newest"]}, off)] if before else []
    found = dict(answer("choose", sm.conflict_why(game, settings, platform, device, details))[0], token=token_of(sm, name, details), sides=[one[0] for one in sides])
    return found, game, details, [one[1] for one in sides], [one[2] for one in sides]


def look_at_copies(sm, config, platform, key, name):
    """The same for the programs of a linked game on this device: a side is called as its program. details: the group (instep.groups)."""
    import instep
    settings = config.get("Settings", {})
    device = sm.get_device_name(settings, platform)
    entry = instep.waiting(sm, device).get(name)
    group = next((g for g in instep.with_entries(sm, instep.groups(sm, settings, platform), settings, platform) if g["name"] == name), None) if settings.get("KeepInStep", True) else None
    game = {"Name": name, "SwitchTitleID": group["title"] if group else ""}
    answer = lambda state, why: (dict(nothing_found(key, state, why), name=sm.name_shown(name, config.get("Games", []))), game, group, [], [])

    if group is None:
        return answer("gone", "This game is not linked on this device any more.")

    if entry is None:
        return answer("gone", "This does not wait for a choice any more.")

    seen = [(copy["name"], instep.look(sm, copy, group["exclude"])) for copy in group["copies"]]
    seen = [(copy, one) for copy, one in seen if one["digest"]]

    if len(seen) < 2:
        return answer("other", f"Only one of the programs has a save now. {SYNC} settles it.")

    same = len({one["digest"] for _, one in seen}) == 1
    runs = something_runs(sm, config, platform, entry_of(config, group))
    off = f"{runs} is open: close it first" if runs else ""
    by_name = {copy["name"]: copy for copy in group["copies"]}
    sides = [side(copy, copy, f"Use the save of {copy}", instep.readable(sm, by_name[copy], one["files"], group["copies"], same=True), {"saved": one["newest"]}, off) for copy, one in seen]
    found = answer("same", "All programs of this game have the same save now: there is nothing to choose.") if same else answer("choose", instep.reason(sm, device, name, entry))
    found = dict(found[0], token=make_token(name, *sorted(f"{copy}:{one['digest']}" for copy, one in seen)), sides=[one[0] for one in sides])
    return found, game, group, [one[1] for one in sides], [one[2] for one in sides]


def entry_of(config, group):
    """A game of Games.json that stands for this linked game: something_runs finds its other programs through it. None: every game is asked about."""
    names = [name for name, _ in group.get("entries") or ()]
    return next((game for game in config.get("Games", []) if game["Name"] in names), None)


def look_closer(sm, config, platform, key, room=None):
    kind, _, name = key.partition(" ")

    if kind == "linked":
        return look_at_copies(sm, config, platform, key, name)

    if kind in ("choice", "fetch"):
        try:
            return look_at_game(sm, config, platform, key, name, room)
        except OSError as error:                            # the NAS went away between two files
            return dict(nothing_found(key, "offline", f"The saves could not be read now ({error}). Try again later."), name=sm.name_shown(name, config.get("Games", []))), None, {}, [], []

    return nothing_found(key, "other", KINDS.get(kind, ("", ""))[1] or "There is nothing to choose here."), None, {}, [], []


def look(sm, config, platform, key):
    """
    Two (or more) different saves next to each other: {"key", "name", "state", "token", "why", "sides": [{"id", "title", "button", "off"}], "compare"}. Only reads. state: choose |
    same | busy | offline | gone | other (why says it). off: why this side cannot be chosen now, "" = it can. compare: saveread.compare_copies, a side for each of "sides", in that
    order; None when it cannot be made.
    """
    with reading_room() as room:
        found, game, _, saves, about = look_closer(sm, config, platform, key, room)

        if found["state"] == "choose":
            try:
                import saveread
                found["compare"] = saveread.compare_copies(sm, game, saves, [one["title"] for one in found["sides"]], about) if len(saves) > 1 else None
            except Exception as error:                      # it only helps you choose
                sm.plog.info("COMPARE  %s: not shown (%s: %s)", found["name"], error.__class__.__name__, error)

    found.pop("raw", None)
    return found


# ---------------------------------------------------------------- choose
def not_now(found):
    """The answer when there is nothing to choose: from what look found."""
    result = {"busy": "busy", "offline": "offline"}.get(found["state"], "changed")
    return told(False, result, f"Nothing was changed. {found['why']}")


def choose(sm, config, platform, key, side, token):
    """
    You were shown two saves (look) and chose one side. Nothing happens when they are not those two any more. The other save is kept, as always (Versions, or Keep in step).
    "mine" and "before" are sent to the NAS at once; "theirs" sends nothing.
    """
    kind, _, name = key.partition(" ")

    if not token or kind not in ("choice", "fetch", "linked"):
        return told(False, "failed", "Nothing was changed: look at the saves first, then choose.")

    try:
        with sm.save_turn("backup", WAIT, say=False) as mine:
            if not mine:
                return told(False, "busy", BUSY)

            result = (choose_copy if kind == "linked" else choose_side)(sm, config, platform, key, name, side, token)
    except Exception as error:
        sm.plog.exception("CHOOSE   %s: stopped", key)
        result = told(False, "failed", f"That stopped with an error: {error}. The log says more.")

    sm.plog.info("CHOOSE   %s: %s: %s (%s)%s", key, side, result["result"], result["text"], ", sent" if result["sent"] else "")
    return result


def settle_same(sm, config, platform, key, name):
    """Both sides are the same save by now: noted, nothing is replaced."""
    game = next(g for g in config["Games"] if g["Name"] == name)
    text = sm.settle_one(game, config, platform, None, only_choice=True)
    return told(True, "settled", "Settled: both sides have the same save now.") if sm.did_what(text) == "same" else told(False, "changed", OTHER_SAVE)


def choose_side(sm, config, platform, key, name, side, token):
    settings = config.get("Settings", {})
    device = sm.get_device_name(settings, platform)
    found, game, details, _, _ = look_closer(sm, config, platform, key)
    before = sm.folder_digest(details["local_files"]) if details.get("local_files") else ""

    if found["state"] == "same":
        with watch_games(sm, config, platform, game):
            return settle_same(sm, config, platform, key, name)

    if found["state"] != "choose":
        return not_now(found)

    if found["token"] != token:
        return told(False, "changed", OTHER_SAVE)

    if side not in [one["id"] for one in found["sides"]]:
        return told(False, "failed", f"Nothing was changed: there is no save called {side} here.")

    runs = something_runs(sm, config, platform, game) if side != "mine" else ""

    if runs:
        return is_open(runs)

    asked = []

    def pick(_, details):
        """settle_one asks with the saves that it is about to use: they must be the ones you were shown."""
        asked.append(token_of(sm, name, details) == token)
        return ({"theirs": "nas"}.get(side, side)) if asked[-1] else None

    with watch_games(sm, config, platform, game) as opened:
        text = sm.settle_one(next(g for g in config["Games"] if g["Name"] == name), config, platform, pick, only_choice=True)

        if sm.did_what(text) == "changed" or asked and not asked[-1]:
            return told(False, "changed", OTHER_SAVE)

        if sm.did_what(text) == "kept" and name not in sm.waiting_conflicts(device):
            sent = sm.send_kept(game, settings, platform, device)
            sm.linked_after_game(game, config, platform, device)      # its other entries: the same choice
            return told(True, "kept", ("The save from before is back. " if side == "before" else "Kept this device's save. ")
                        + ("It is on the NAS now; the one that was there is in Versions." if sent else f"It is not on the NAS yet: the next backup or {SYNC} sends it."), sent)

        if side == "theirs" and sm.did_what(text) in ("restored", "fetched"):
            return told(True, "fetched", f"The save from {named(next(one['title'] for one in found['sides'] if one['id'] == 'theirs'))} is on this device now. The one you had is in Versions."
                        + (" It waits for another choice now." if name in sm.waiting_conflicts(device) else ""))

    if not asked and sm.did_what(text) == "same":
        return told(True, "settled", "Settled: both sides have the same save now.")

    if any(opened):
        return is_open(next(filter(None, opened)))

    if side != "mine":                                      # 16.1: put in place, and then the NAS went away before that was noted: it said "Nothing was changed"
        save_set = sm.get_save_set(game, settings, platform)
        files = save_set.files(game.get("Include", []), list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))) if save_set else {}

        if files and sm.folder_digest(files) != before:
            return told(True, "fetched", "The save you chose is on this device now, and the one you had is in Versions. The NAS did not answer at the end, so the game still stands in the list: look again when it answers.")

    now = look_closer(sm, config, platform, key)[0]         # did the other device send another save in that moment?
    return told(False, "failed", text) if now["token"] == token else told(False, "changed", OTHER_SAVE) if now["state"] == "choose" else not_now(now)


def choose_copy(sm, config, platform, key, name, side, token):
    import instep
    settings = config.get("Settings", {})
    device = sm.get_device_name(settings, platform)

    with sm.save_turn("instep", WAIT, say=False) as mine:
        if not mine:
            return told(False, "busy", BUSY)

        found, _, group, _, _ = look_closer(sm, config, platform, key)

        if found["state"] not in ("choose", "same"):
            return not_now(found)

        if found["state"] == "choose" and found["token"] != token:
            return told(False, "changed", OTHER_SAVE)

        if side not in [one["id"] for one in found["sides"]]:
            return told(False, "failed", f"Nothing was changed: there is no save called {side} here.")

        game = entry_of(config, group)
        runs = something_runs(sm, config, platform, game) if found["state"] == "choose" else ""

        if runs:
            return is_open(runs)

        with watch_games(sm, config, platform, game) as opened:
            text = instep.choose(sm, settings, platform, name, side)

    if sm.did_what(text) != "kept":
        return is_open(next(filter(None, opened))) if any(opened) else told(False, "failed", text)

    entries = [entry for entry, goes in group.get("entries") or () if goes]

    with watch_games(sm, config, platform, game):
        sm.finish_linked(config, platform, set(entries))    # both entries go to the NAS

    return told(True, "settled", f"All programs of this game carry on from the save of {side}. The other one is kept in Backups, Keep in step.",
                bool(entries) and all(on_the_nas(sm, config, platform, entry) for entry in entries))


def on_the_nas(sm, config, platform, name):
    """As far as this device knows: is the save here the one that is on the NAS?"""
    settings = config.get("Settings", {})
    game = next((sm.newest_switch_copy(g, platform) for g in config.get("Games", []) if g["Name"] == name), None)
    digest = sm.save_digest(game, settings, platform) if game else None
    return bool(digest) and digest == sm.get_base(sm.get_device_name(settings, platform), name)


# ---------------------------------------------------------------- solve
def solve(sm, config, platform, key, ask=None):
    """
    Puts one problem right (its key), with what the program has for it already. After the work the problem itself is looked at again: only when it is gone it counts as done.
    ask(found, details): for a choice between saves, returns the id of a side or None; found = look's answer, details = what settle_one shows (linked: the group). Without
    it such a problem changes nothing and the answer is "asks".
    """
    kind, _, name = key.partition(" ")

    if kind not in KINDS:
        return told(False, "failed", "There is no such problem.")

    try:
        entry = next((one for one in problems_here(sm, config, platform) if one["key"] == key), None)

        if entry is None:
            return told(True, "settled", "Already settled: nothing to do.")

        if kind in ASKS:
            return settle_choice(sm, config, platform, key, ask)

        if not entry["button"]:
            return told(False, "failed", entry["do"])

        if kind in ("watcher", "settings"):                 # no save is touched
            result = WORK[kind](sm, config, platform, entry, ask)
        else:
            with sm.save_turn("backup", WAIT, say=False) as mine:
                if not mine:
                    return told(False, "busy", BUSY)

                result = WORK[kind](sm, config, platform, entry, ask)

        if result["ok"]:
            result = really_gone(sm, config, platform, key, result)
    except Exception as error:
        sm.plog.exception("SOLVE    %s: stopped", key)
        result = told(False, "failed", f"That stopped with an error: {error}. The log says more.")

    sm.plog.info("SOLVE    %s: %s (%s)", key, result["result"], result["text"])
    return result


def really_gone(sm, config, platform, key, result):
    """The watcher keeps its own list: this one goes from it. Any other problem that is still found was not put right, whatever the work said."""
    import otherdevices
    import pcwatch
    device = sm.get_device_name(config.get("Settings", {}), platform)

    if key in pcwatch.read_problems(sm, device):
        pcwatch.forget_problem(sm, device, key)

    still = next((one for one in otherdevices.own_problems(sm, config, platform) if one["key"] == key), None)
    return told(False, "failed", f"It was tried, but this is still so: {text_here(still)}.", result["sent"]) if still else result


def settle_choice(sm, config, platform, key, ask):
    """A choice: shown, asked, and then only choose does something."""
    found, _, details, saves, _ = look_closer(sm, config, platform, key)
    first = found["sides"][0]["id"] if found["sides"] else None

    if found["state"] == "same":                            # nothing to ask
        return choose(sm, config, platform, key, first or "", "the same")

    if found["state"] != "choose":
        return not_now(found)

    if ask is None:
        return told(False, "asks", "There are two different saves: compare them and choose one.")

    side = ask(found, dict(details, saves=saves))
    return choose(sm, config, platform, key, side, found["token"]) if side else told(False, "asks", "Left for later: nothing was changed.")


# ---------------------------------------------------------------- the screens from before 16.0, with a question in words
# NEEDS YOU in gaming mode, X in the menu, game menu 14, Restore, Undo, furthest. They show and ask as they did; what is done with the answer goes through choose, or is watched
# (replacing), so an open game never gets another save there either, and a save that you keep is sent at once.
@contextlib.contextmanager
def really_closed(sm, config, platform, game, closed):
    """
    Gives "" when a save of this game may be replaced, else the sentence why not. On the PC something unknown is no reason to refuse for ever: a 'launch' of another game, or a
    list of programs that cannot be read. Then closed(question) asks you, and your yes counts until this is over. closed None: nobody can be asked. Its own program is refused.
    """
    before, runs = SAID_CLOSED["on"], something_runs(sm, config, platform, game)

    try:
        if runs and closed and platform == "Windows":
            SAID_CLOSED["on"] = True
            sure = something_runs(sm, config, platform, game)

            if not sure and closed(f"It is not certain that this game is closed: {runs} is open. Is this game closed?"):
                runs = ""
            else:
                SAID_CLOSED["on"], runs = before, sure or runs

        yield (is_open(runs)["text"] + (f" Is {runs} always open, and not this game? Then correct the program name (game menu, Edit this game)."
                                        if platform == "Windows" and not runs.endswith(")") else "")) if runs else ""
    finally:
        SAID_CLOSED["on"] = before


@contextlib.contextmanager
def replacing(sm, config, platform, game, closed):
    """Around the work of a screen that puts another save in place: gives why it may not be done now ("" = go on), and asks again right before the files are replaced."""
    with really_closed(sm, config, platform, game, closed) as why:
        if why:
            yield why
        else:
            with watch_games(sm, config, platform, game):
                yield ""


def typed(sm):
    """closed, for a screen with typed answers (in gaming mode ask draws it)."""
    return lambda text: sm.ask(f"\n{text} [y/N]: ").strip().lower() == "y"


def carry_out(sm, config, platform, key, game, side, token, closed):
    """What you answered on such a screen, for exactly the saves that were shown."""
    if side == "mine":
        return choose(sm, config, platform, key, side, token)["text"]

    with really_closed(sm, config, platform, game, closed) as why:
        return why or choose(sm, config, platform, key, side, token)["text"]


def choice_on_screen(sm, game, config, platform, pick, closed=None, get=None):
    """
    One game of NEEDS YOU, or "get the other device's save" (get: pull_now), asked as before: pick(game, details) shows both and answers "nas", "mine", "before" or None.
    When there is nothing to choose (any more), the work is done that is right then, as it always was. Returns a sentence.
    """
    settings, name = config.get("Settings", {}), game["Name"]
    device = sm.get_device_name(settings, platform)

    if name in sm.linked_known(device)[1]:
        sm.step_now(settings, platform, "before a choice")      # as settle_one: played in its other program a moment ago

    found, now, details, _, _ = look_closer(sm, config, platform, f"choice {name}")

    if found["state"] != "choose":
        with replacing(sm, config, platform, game, closed) if found.get("raw") == "pull" else watch_games(sm, config, platform, game) as why:      # "pull" replaces the save here
            if why and found.get("raw") == "pull":
                return why

            text = (get or sm.settle_one)(game, config, platform, pick)      # pick: another device can send one in this very moment

        if sm.did_what(text) == "kept" and name not in sm.waiting_conflicts(device):
            sm.send_kept(game, settings, platform, device)

        return text

    side = pick(now, details)

    if not side:
        if details.get("further") and name not in sm.waiting_conflicts(device):
            sm.note_conflict(device, name, details["further"])      # as pull_now

        return "Left for later: nothing was changed."

    return carry_out(sm, config, platform, f"choice {name}", now, {"nas": "theirs"}.get(side, side), found["token"], closed)


def copies_on_screen(sm, config, platform, name, pick, closed=None):
    """The same for a linked game whose programs hold different saves. pick() shows them and answers with the name of a program, or None."""
    key = f"linked {name}"
    found, _, group, _, _ = look_closer(sm, config, platform, key)

    if found["state"] == "same":
        return choose(sm, config, platform, key, found["sides"][0]["id"], "the same")["text"]

    if found["state"] != "choose":
        return not_now(found)["text"]

    side = pick()
    return carry_out(sm, config, platform, key, entry_of(config, group), side, found["token"], closed) if side else "Left for later."


def game_named(config, platform, sm, name):
    return next((sm.newest_switch_copy(g, platform) for g in config.get("Games", []) if g["Name"] == name), None)


def work_session(sm, config, platform, entry, ask):
    """The last session was never backed up: what the program asks at its start."""
    device = sm.get_device_name(config.get("Settings", {}), platform)
    result, nas = "failed", ""

    with watch_games(sm, config, platform, game_named(config, platform, sm, entry["game"])):
        for game, lock in sm.unfinished_sessions(device, config.get("Games", [])):
            if game["Name"] == entry["game"]:
                result, nas = sm.back_up_unfinished(game, lock, config, platform)

    sent = nas in ("pushed", "same", "NAS direct")
    return after_backup(sm, device, entry, result in ("backed_up", "unchanged"), sent)


def after_backup(sm, device, entry, good, sent):
    if not good:
        return told(False, "failed", f"{entry['name']} could not be backed up. The log says why.")

    if entry["game"] in sm.waiting_conflicts(device):
        return told(True, "done", f"{entry['name']} is backed up on this device. It waits for your choice now, so it is not sent.")

    return told(True, "done", f"{entry['name']} is backed up{' and on the NAS' if sent else '. It goes to the NAS later'}.", sent)


def back_up(sm, config, platform, name):
    """The ordinary backup of one game. False when it could not be made."""
    with watch_games(sm, config, platform, game_named(config, platform, sm, name)):
        code = sm.cmd_backup(argparse.Namespace(game=name, skip=[], platform=None, force_nas=False, dry_run=False, only_the_save=sm.ONLY_THE_SAVE["on"]), config, platform)

    return code in (0, None)


def work_backup(sm, config, platform, entry, ask):
    good = back_up(sm, config, platform, entry["game"])
    return after_backup(sm, sm.get_device_name(config.get("Settings", {}), platform), entry, good, good and on_the_nas(sm, config, platform, entry["game"]))


def work_after(sm, config, platform, entry, ask):
    """A program was closed and the watcher could not look after its games."""
    games = [game["Name"] for game in games_of_program(sm, config, entry["key"].partition(" ")[2])]
    bad = [name for name in games if not back_up(sm, config, platform, name)]
    return told(not bad, "failed" if bad else "done", f"Could not be backed up: {', '.join(sm.name_shown(n, config['Games']) for n in bad)}. The log says why." if bad else
                f"{len(games)} game(s) backed up.", not bad and all(on_the_nas(sm, config, platform, name) for name in games))


def nas_or_why(sm, settings, platform):
    """(its folder, None), or (None, the answer)."""
    primary, _ = sm.get_roots(settings, platform)

    if sm.holiday_mode(settings, platform):
        return None, told(False, "offline", "Holiday mode is on, so the NAS is not used. Switch it off first.")

    return (primary, None) if primary and sm.reachable(primary) else (None, told(False, "offline", "The NAS is not reachable now. Try again later: the save itself is safe on this device."))


def work_send(sm, config, platform, entry, ask):
    """Sends all that waits, as the watcher does. A local backup that stopped halfway is made again first."""
    import sendwaiting
    settings, name = config.get("Settings", {}), entry["game"]
    device, (_, fallback) = sm.get_device_name(settings, platform), sm.get_roots(settings, platform)
    primary, why = nas_or_why(sm, settings, platform)

    if why:
        return why

    game = game_named(config, platform, sm, name)

    with watch_games(sm, config, platform, game):
        if game and fallback and (sm.game_dir(fallback, name) / sm.PUSH_MARKER).exists():
            sm.post_game_backup(game, settings, platform, device)

        found = sendwaiting.waiting(sm, settings, platform, device, primary)
        sendwaiting.send(sm, config, platform, found, only=True) if found else sm.cmd_sync(argparse.Namespace(quick=True, alone=True), config, platform)      # Sync also notes what need not be sent (the NAS has a newer one)

    if name in sm.waiting_conflicts(device):
        return told(True, "done", f"{entry['name']} was not sent: there are two different saves now, and it waits for your choice.")

    if on_the_nas(sm, config, platform, name):
        return told(True, "done", f"{entry['name']} is on the NAS now.", True)

    return told(True, "done", f"Nothing of {entry['name']} waits any more: the NAS has this save or a newer one.")


def work_damaged(sm, config, platform, entry, ask):
    """The copy on the NAS has lost or changed files. Only the device that holds that very save can make it right; anything else would put another save there."""
    import healthcheck
    settings, game = config.get("Settings", {}), game_named(config, platform, sm, entry["game"])
    device = sm.get_device_name(settings, platform)
    primary, why = nas_or_why(sm, settings, platform)

    if why:
        return why

    folder = sm.game_dir(primary, entry["game"])
    save_set = sm.get_save_set(game, settings, platform)
    sm._HASH_CACHE.clear()                                  # really read: a fingerprint is remembered by size and date
    state, _ = sm.analyze_for_pull(game, settings, platform, device, primary)

    if state == "uptodate" and healthcheck.what_is_wrong(sm, folder, save_set):
        with watch_games(sm, config, platform, game):
            sm.backup_game(game, settings, platform, primary, device, False, False)

        sm._HASH_CACHE.clear()

    wrong = healthcheck.what_is_wrong(sm, folder, save_set)

    if wrong == "":
        sm.damage_repaired(device, folder.name)
        return told(True, "done", f"The backup of {entry['name']} on the NAS is right again.", True)

    if wrong is None:
        return told(False, "busy", "The backup is being written or cannot be read right now. Try again in a moment.")

    return told(False, "failed", f"This device does not have that save, so it cannot put the backup right. Restore an older version, or start {SYNC} on your other device." if state != "uptodate" else
                f"The backup is still not right: {wrong}.")


def work_fetch(sm, config, platform, entry, ask):
    """A newer save on the NAS that the watcher could not fetch."""
    name = entry["game"]
    found, game, _, _, _ = look_closer(sm, config, platform, f"fetch {name}")

    if found["state"] in ("choose", "same"):
        return settle_choice(sm, config, platform, f"fetch {name}", ask)

    if found.get("raw") == "local_ahead":
        return told(True, "settled", "Nothing to fetch any more: this device's save goes on from the one on the NAS.")

    if found.get("raw") != "pull":
        return not_now(found)

    runs = something_runs(sm, config, platform, game)

    if runs:
        return is_open(runs)

    with watch_games(sm, config, platform, game) as opened:
        text = sm.pull_now(game, config, platform)

    if sm.did_what(text) in ("fetched", "same"):
        return told(True, "fetched", f"{entry['name']}: {text}")

    if sm.did_what(text) == "both":
        return told(False, "asks", "There are two different saves now: compare them and choose one.")

    return is_open(next(filter(None, opened))) if any(opened) else told(False, "failed", f"{text} More tools > Check the NAS copies says whether the copy there is whole.")


def work_instep(sm, config, platform, entry, ask):
    import instep
    runs = something_runs(sm, config, platform) if platform != "Windows" else ""      # on the PC each game asks for its own programs

    if runs:
        return is_open(runs)

    with watch_games(sm, config, platform):
        code = instep.run(sm, config, platform, argparse.Namespace(preview=False, yes=True))

    later = any(not note.get("stepped") for note in instep.todo_notes(sm, sm.get_device_name(config.get("Settings", {}), platform)).values())
    return told(code == 0, "failed" if code else "done", "Not every save could be copied to its linked program. The log says why." if code else
                "Emulators and recomps are in step" + (", except of a game that is open now: that follows when you close it." if later else "."))


def work_watcher(sm, config, platform, entry, ask):
    """It had to stop. This never switches on a watcher that you switched off."""
    import pcwatch
    device = sm.get_device_name(config.get("Settings", {}), platform)

    if not pcwatch.status(sm, device)[0]:
        if platform == "Windows":
            if not pcwatch.watch_on(config.get("Settings", {}), platform):
                return told(False, "failed", "The watcher is switched off here. This switches it on: python savemanager.py pcwatch --install")

            pcwatch.start_hidden(sm)
        else:
            import sendwaiting
            sendwaiting.systemctl("reset-failed", pcwatch.UNIT)
            sendwaiting.systemctl("start", pcwatch.UNIT)

        until = time.time() + 20

        while time.time() < until and not pcwatch.lives(sm.SCRIPT_DIR):
            time.sleep(0.5)

        if not pcwatch.lives(sm.SCRIPT_DIR):
            return told(False, "failed", "The watcher did not start. The log says why.")

    return told(True, "done", "The watcher runs again.")


def work_settings(sm, config, platform, entry, ask):
    try:
        sm.load_config()
        return told(True, "done", "Games.json can be read again.")
    except (OSError, ValueError) as error:
        return told(False, "failed", f"Games.json cannot be read: {error}. Older copies of it are in Backups, Games.json.")


WORK = {"session": work_session, "backup": work_backup, "after": work_after, "send": work_send, "damaged": work_damaged, "fetch": work_fetch, "instep": work_instep,
        "watcher": work_watcher, "settings": work_settings}


# ---------------------------------------------------------------- 16.1: X in the menu: every other open problem, with a number
def with_a_number(sm, config, platform):
    """The open problems that are no choice between saves (X shows those itself)."""
    return [one for one in problems_here(sm, config, platform) if not one["asks"]]


def one_by_one(sm, config, platform):
    """The list again after each one, until there is nothing left or you press Enter. A number does what the button in the panel does."""
    while True:
        found = with_a_number(sm, config, platform)

        if not found:
            print("\nNothing else needs you.")
            sm.ask("\nPress Enter to continue...")
            return

        print("\nThis did not work by itself:\n")

        for number, one in enumerate(found, start=1):
            print(f" {number}  {one['button'] or 'Take it off this list'}: {one['text']}" + (f"\n      {one['do']}" if one["do"] and not one["button"] else ""))

        pick = sm.ask("\nNumber = do it now   Enter = back: ").strip()

        if not (pick.isdigit() and 1 <= int(pick) <= len(found)):
            return

        one = found[int(pick) - 1]

        if one["button"]:
            print("\n" + solve(sm, config, platform, one["key"], question(sm))["text"])
            continue

        import pcwatch
        device = sm.get_device_name(config.get("Settings", {}), platform)

        if one["key"] not in pcwatch.read_problems(sm, device):
            print("\nThis one goes by itself when its cause is gone.")
            return

        pcwatch.forget_problem(sm, device, one["key"])
        print("\nTaken off the list. Nothing else was changed.")


# ---------------------------------------------------------------- the commands
def key_of(sm, config, platform, words):
    """The key for a name on the command line, or a key itself; None when nothing here is called exactly so."""
    device, games = sm.get_device_name(config.get("Settings", {}), platform), {g["Name"] for g in config.get("Games", [])}
    linked, waits = set(sm.step_waiting(device)), set(sm.waiting_conflicts(device))
    kind, _, name = words.partition(" ")
    return (f"linked {words}" if words in linked and words not in waits else f"choice {words}" if words in games | waits else
            words if kind in ("choice", "fetch") and name in games | waits or kind == "linked" and name else None)


def question(sm):
    """solve's ask for a window with a keyboard: the two saves, why they wait, and a number."""
    def ask(found, details):
        saves, titles = details["saves"], [one["title"] for one in found["sides"]]
        print(f"\n{found['name']}\n" + "\n".join(sm.why_lines(found["why"])) + "\n")

        if len(saves) > 1:
            print("\n".join(sm.compare_lines({"Name": found["key"].partition(" ")[2], "SwitchTitleID": details.get("title", "")}, saves[0], saves[1], titles[:2])) + "\n")

        for number, one in enumerate(found["sides"], start=1):
            print(f"  {number}  {one['button']}" + (f"   (not now: {one['off']})" if one["off"] else ""))

        pick = sm.ask("  The save you do not choose is kept. Which one? (number, Enter = later): ").strip()
        return found["sides"][int(pick) - 1]["id"] if pick.isdigit() and 1 <= int(pick) <= len(found["sides"]) else None

    return ask


def list_lines(problems):
    return [f"  {one['text']}\n      {'solve ' + chr(34) + one['key'] + chr(34) + ': ' + one['button'] if one['button'] else one['do']}" for one in problems]


def answer(sm, config, platform, args):
    """(what the command found or did, does it go well, the lines for a person)."""
    device = sm.get_device_name(config.get("Settings", {}), platform)

    if args.command == "solve":
        if args.key and not args.list:
            done = solve(sm, config, platform, args.key, None if args.json else question(sm))
            return done, done["ok"], [done["text"]]

        problems = problems_here(sm, config, platform)
        return {"version": sm.__version__, "device": device, "problems": problems}, True, list_lines(problems) or ["Nothing: this device has no open problem."]

    if not args.game:
        waits = [one for one in problems_here(sm, config, platform) if one["asks"]]
        return {"version": sm.__version__, "device": device, "waiting": waits}, True, list_lines(waits) or ["No save is waiting for your choice."]

    key = key_of(sm, config, platform, args.game)

    if key is None:
        done = told(False, "failed", f"No game here is called exactly '{args.game}'.")
        return done, False, [done["text"]]

    if args.side:
        done = choose(sm, config, platform, key, args.side, args.token)
        return done, done["ok"], [done["text"]]

    if args.json:
        return look(sm, config, platform, key), True, []

    done = settle_choice(sm, config, platform, key, question(sm))
    return done, done["ok"], [done["text"]]


def run(sm, config, platform, args):
    """choose and solve. With --json everything that the work prints is kept back, and the answer is the last line."""
    if args.json:
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                data, ok, _ = answer(sm, config, platform, args)
            except Exception as error:
                sm.plog.exception("SOLVE    stopped with an error")
                data, ok = told(False, "failed", f"That stopped with an error: {error}. The log says more."), False

        print(json.dumps(data))                             # only ASCII: whatever the window or the pipe can write
        return 0 if ok else 1

    _, ok, lines = answer(sm, config, platform, args)
    print("\n" + "\n".join(lines))

    if args.wait:                                           # from the icon by the clock: the window would be gone at once
        sm.ask("\nPress Enter to close...")

    return 0 if ok else 1
