"""
16.0  Settling a problem from anywhere: a button in the Decky panel, the icon by the clock, gaming mode. This file decides nothing about a save; it only asks and calls what
the program has already.

something_runs: may a save be replaced now? Everything that can put another save in its place from a button asks this first: the Deck's quick menu opens over a running game.
"""
import time

OURS = ("savemanager.py", "gamesavemanager.sh", "gamesavemanager.bat")
LAUNCHES = ("launch", "launchgroup", "launchwatch")


def our_menu(words):
    """Is this Steam's line around our own menu (gaming mode)? Steam starts it as it starts a game, and it is none. 'launch' is a game."""
    names = {word.strip('"').replace("\\", "/").rsplit("/", 1)[-1].lower() for word in words}
    return "SteamLaunch" in words and bool(names & set(OURS)) and not set(words) & set(LAUNCHES)


def by_launch(sm, device, numbers):
    """Does a 'launch' run now? Its lock names a program that lives. One that cannot be read counts as yes; an old one without a number is what a power cut left."""
    for lock in (sm.SCRIPT_DIR / "State").glob(f"{sm.glob_name(sm.safe_name(device))}-launch-*.lock"):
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

        if by_launch(sm, sm.get_device_name(config.get("Settings", {}), platform), numbers):
            return "a game (by launch)"

        wanted = programs_of(sm, config, platform, game)
        found = sorted((names if windows else pcwatch.as_known(names, wanted)) & wanted)
        return found[0] if found else "" if windows else pcwatch.open_game([line for line in lines if not our_menu(line[1])]) or ""
    except Exception as error:
        return f"something ({error})"
