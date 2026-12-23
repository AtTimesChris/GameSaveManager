"""
15.0.0: keeps the save folders of ONE game the same in several programs on this device (an emulator and a recomp, two
emulators, two installations of one emulator), so whichever you open carries on from the last one you played.

Settings in Games.json:
  "KeepInStep": true                         (default; false switches all of it off)
  "StepGroups": [ { "Name": "Xenoblade Chronicles 2",
                    "SwitchTitle": "0100E95004038000",        the Switch game that is backed up after a change (optional)
                    "Exclude": ["sce_sys/*"],                 files that belong to one program only (optional)
                    "PerFolder": true, "Skip": ["..."],       every sub folder is a game of its own (optional)
                    "Copies": [ {"Name": "Lichii", "Path": "D:\\...", "Process": ["lichii"]},
                                {"Name": "XC2 Recomp", "Path": "D:\\...", "PathSteamDeck": "/home/..."} ] } ]
Path is a folder or one file. A copy without a path for this device does not count here.

The rules (State/<device>-instep.json remembers the save that was the same everywhere, "the base"):
  one copy changed since then        -> the others get it (what they had is kept in Backups/Keep in step)
  two copies changed differently     -> you are asked
  never in step yet and different    -> you are asked
  the changed one looks like a new game (less than half of what there was) -> you are asked
  a program of the group is open     -> left for the next time
"""
import hashlib, json, os, re, shutil, time
from datetime import datetime
from pathlib import Path

KEEP = 30                                                   # safety copies per game and program


def state_file(sm, device):
    return sm.SCRIPT_DIR / "State" / f"{sm.safe_name(device)}-instep.json"


def load_state(sm, device):
    try:
        data = json.loads(state_file(sm, device).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_state(sm, device, state):
    state_file(sm, device).parent.mkdir(parents=True, exist_ok=True)
    sm.write_json_atomic(state_file(sm, device), state)


def groups(sm, settings, platform):
    """The groups of this device: [{"name", "title", "exclude", "copies": [{"name", "path", "process"}]}]."""
    suffix = "" if platform == "Windows" else platform
    found = []

    for group in settings.get("StepGroups") or []:
        if not isinstance(group, dict) or not group.get("Name") or group.get("Off"):
            continue

        copies = []

        for copy in group.get("Copies") or []:
            text = copy.get("Path" + suffix)

            if text:
                process = copy.get("Process") or []
                copies.append({"name": str(copy.get("Name") or "copy"), "path": Path(sm.expand_path(text, settings, platform)),
                               "process": [process] if isinstance(process, str) else list(process)})

        if group.get("PerFolder"):                          # e.g. one folder per 3DS title
            copies = [c for c in copies if c["path"].is_dir()]
            skip = {str(s).lower() for s in group.get("Skip") or []}
            names = sorted({d.name for c in copies for d in c["path"].iterdir() if d.is_dir() and d.name.lower() not in skip})
            found += [{"name": f"{group['Name']} - {name}", "title": "", "exclude": group.get("Exclude") or [],
                       "copies": [dict(c, path=c["path"] / name) for c in copies]} for name in names] if len(copies) > 1 else []
            continue

        copies = [c for c in copies if c["path"].exists() or c["path"].parent.is_dir()]      # that program is not here

        if len(copies) > 1:
            found.append({"name": str(group["Name"]), "title": str(group.get("SwitchTitle") or "").upper(),
                          "exclude": group.get("Exclude") or [], "copies": copies})

    return found


def files_of(sm, copy, exclude):
    if copy["path"].is_file():
        return {"": copy["path"]}

    return sm.list_files(copy["path"], [], exclude) if copy["path"].is_dir() else {}


def look(sm, copy, exclude):
    """One copy as it is now: its files, a fingerprint of their contents (None = no save), how much is in it."""
    files, digest, used = files_of(sm, copy, exclude), hashlib.sha256(), 0
    newest = 0

    for name in sorted(files):
        data = files[name].read_bytes()
        digest.update(name.encode("utf-8") + b"\0" + hashlib.sha256(data).digest())
        used += len(data) - data.count(0) - data.count(255)
        newest = max(newest, files[name].stat().st_mtime)

    return {"files": files, "digest": digest.hexdigest() if files and used else None, "used": used, "newest": newest}


def target_of(path, name):
    return path if name == "" else path / name


def decide(seen, base):
    """(what to do, name of the copy that wins, why) from {copy name: look()} and the base fingerprint."""
    real = {n: s for n, s in seen.items() if s["digest"]}

    if not real:
        return "nothing", None, ""

    kinds = {s["digest"] for s in real.values()}

    if len(kinds) == 1:
        name = next(iter(real))
        return ("same" if len(real) == len(seen) else "copy"), name, ""

    if base is None:
        return "ask", None, "these have not been in step before and are different"

    changed = {n: s for n, s in real.items() if s["digest"] != base}

    if len({s["digest"] for s in changed.values()}) > 1:
        return "ask", None, "played in more than one of them since they were the same"

    name = next(iter(changed))
    before = next((s for s in real.values() if s["digest"] == base), None)

    if before and (changed[name]["used"] * 2 < before["used"] or len(changed[name]["files"]) * 2 < len(before["files"])):
        return "ask", None, f"the newer save ({name}) is less than half as big as the one before - a new game?"

    return "copy", name, ""


def keep_safe(sm, group, copy, files):
    """What a copy holds goes to Backups/Keep in step/<game>/<date>__<program> before it is replaced."""
    folder = sm.SCRIPT_DIR / "Backups" / "Keep in step" / sm.safe_name(group["name"])
    stamp, number = f"{datetime.now():%Y-%m-%d__%H-%M-%S}", 1
    place = folder / f"{stamp}__{sm.safe_name(copy['name'])}"

    while place.exists():
        number += 1
        place = folder / f"{stamp}-{number}__{sm.safe_name(copy['name'])}"

    for name, path in files.items():
        target = place / (name or path.name)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)

        if target.read_bytes() != path.read_bytes():
            raise OSError(f"the safety copy of {path} is not the same")

    old = sorted(d for d in folder.iterdir() if d.is_dir() and d.name.endswith("__" + sm.safe_name(copy["name"])))

    for extra in old[:-KEEP]:
        shutil.rmtree(extra, ignore_errors=True)

    return place


def bring(sm, group, winner, copy, seen):
    """Makes one copy the same as the winner: safety copy, files, check. Puts the old files back when the check fails."""
    source, old = seen[winner["name"]], seen[copy["name"]]

    # 15.9.32: a memory card that is one file here and a folder there: the old save was removed, and the new one could not be written
    if (source["files"].keys() == {""}) != copy["path"].is_file() and (old["files"] or copy["path"].is_dir()):
        raise OSError("one of the two saves is a single file and the other a folder")

    left_out = sm.left_out_in_the_way(lambda name: target_of(copy["path"], name), source["files"], old["files"]) if copy["path"].is_dir() else {}      # kept as well
    place = keep_safe(sm, group, copy, dict(old["files"], **left_out)) if old["files"] or left_out else None
    # One of the programs' folders may be chosen by date elsewhere (Switch emulators): the winner must look like the newest.
    touch = source["newest"] <= old["newest"]

    def write(files):
        for name in set(files_of(sm, copy, group["exclude"])) - set(files):
            target_of(copy["path"], name).unlink(missing_ok=True)

        for name, path in files.items():
            target = target_of(copy["path"], name)

            if name:                                        # 15.9.32: also when the old files are put back
                sm.make_room(target, copy["path"])

            sm.copy_atomic(path, target)

            if touch:
                os.utime(target)

        if copy["path"].is_dir():                           # 15.9.32: Windows keeps the capitals that a folder had
            sm.right_capitals(copy["path"], files)

    try:
        write(source["files"])

        if look(sm, copy, group["exclude"])["digest"] != source["digest"]:
            raise OSError("the copied save is not the same as the original")
    except OSError:                                         # 15.9.32: also when the copying itself fails
        if place:
            write({("" if copy["path"].is_file() else p.relative_to(place).as_posix()): p for p in place.rglob("*") if p.is_file()})

        raise


def open_programs(sm, group):
    return [c["name"] for c in group["copies"] if c["process"] and sm.process_running_any(c["process"])]


def step_group(sm, group, state, forced=None, preview=False, restored=None):
    """One game. Returns (what happened, name of the copy that won, why). restored (15.9.14): the copy that you just restored by hand."""
    half = sm.half_copies(group["title"]) if group["title"] and not forced and not restored else {}

    if any(sm.is_half_copy(c["path"], half) for c in group["copies"]):      # 15.9.33: half of a save is no newer work: the emulators are made whole first
        return "nothing", None, ""

    seen = {c["name"]: look(sm, c, group["exclude"]) for c in group["copies"]}
    entry = state.setdefault("groups", {}).setdefault(group["name"], {})
    waiting = state.setdefault("waiting", {})
    what, name, why = decide(seen, entry.get("digest"))

    if forced and seen.get(forced, {}).get("digest"):
        what, name, why = "copy", forced, "you chose it"

    if restored and what in ("copy", "ask") and seen[restored]["digest"]:       # 15.9.14: a newer save of a linked program took its place again
        what, name, why = "copy", restored, "you restored it"

    if what == "nothing" or preview:
        return what, name, why

    if what == "ask":
        waiting[group["name"]] = {"why": why, "when": datetime.now().isoformat(timespec="seconds"),
                                  "copies": {n: {"newest": datetime.fromtimestamp(s["newest"]).isoformat(timespec="seconds"),
                                                 "files": len(s["files"]), "used": s["used"]} for n, s in seen.items() if s["digest"]}}
        return what, name, why

    if what == "copy":
        busy = open_programs(sm, group)

        if busy:
            if restored:                                    # they differ now by your own choice: you are asked later, no copy wins by itself
                entry.pop("digest", None)

            return "open", name, ", ".join(busy)

        winner = next(c for c in group["copies"] if c["name"] == name)
        failed = []

        for copy in group["copies"]:
            if copy["name"] == name or seen[copy["name"]]["digest"] == seen[name]["digest"]:
                continue

            try:
                bring(sm, group, winner, copy, seen)
            except OSError as error:
                failed.append(f"{copy['name']}: {error}")

        if failed:
            return "failed", name, "; ".join(failed)

    waiting.pop(group["name"], None)
    entry.update(digest=seen[name]["digest"], when=datetime.now().isoformat(timespec="seconds"))
    entry["from"] = name
    return what, name, why


def restored_copy(sm, group, folders):
    """15.9.14: the name of the copy that lies in one of these save folders (or holds it); None when there is none, or more than one."""
    for folder in folders:
        here = [c["name"] for c in group["copies"] if c["path"] == folder or folder in c["path"].parents or c["path"] in folder.parents]

        if here:
            return here[0] if len(here) == 1 else None

    return None


def step_all(sm, settings, platform, when="", preview=False, restored=()):
    """All groups. Returns [(group, what, winner, why)]; only a real change or a problem is logged. restored: folders you just restored by hand."""
    device = sm.get_device_name(settings, platform)
    state, before, results = load_state(sm, device), None, []
    before = json.dumps(state, sort_keys=True)
    here = groups(sm, settings, platform)

    for group in here:
        try:
            what, name, why = step_group(sm, group, state, preview=preview, restored=restored_copy(sm, group, restored))
        except OSError as error:
            what, name, why = "failed", None, str(error)

        results.append((group, what, name, why))

        if preview:
            continue

        if what == "copy":
            sm.log.info("In step: %s - the save of %s is now in: %s", group["name"], name,
                        ", ".join(c["name"] for c in group["copies"] if c["name"] != name))
            sm.plog.info("INSTEP   %s: %s -> the others (%s)", group["name"], name, when)
        elif what in ("ask", "open", "failed"):
            text = {"ask": "NEEDS YOU", "open": "waits, this is open", "failed": "could not be copied"}[what]
            sm.log.warning("In step: %s - %s: %s", group["name"], text, why)
            sm.plog.info("INSTEP   %s: %s: %s (%s)", group["name"], what, why, when)

    for name in set(state.get("waiting", {})) - {g["name"] for g in here}:
        state["waiting"].pop(name)                          # the game or a program is gone

    if not preview and json.dumps(state, sort_keys=True) != before:
        save_state(sm, device, state)

    return results


def waiting(sm, device):
    return load_state(sm, device).get("waiting") or {}


def choose(sm, settings, platform, group_name, copy_name):
    """You chose the copy that goes to the others."""
    device = sm.get_device_name(settings, platform)
    group = next((g for g in groups(sm, settings, platform) if g["name"] == group_name), None)

    if group is None:
        return "That game is not on this device any more."

    with sm.save_turn("instep", 60) as mine:                # 15.1.0
        if not mine:
            return "Not done: another Game Save Manager is bringing the saves in step. Try again in a moment."

        state = load_state(sm, device)
        what, name, why = step_group(sm, group, state, forced=copy_name)
        save_state(sm, device, state)

    sm.plog.info("INSTEP   %s: chosen %s: %s %s", group_name, copy_name, what, why)
    return {"copy": f"Done: {group_name} carries on from {copy_name} everywhere. The other save is kept in Backups\\Keep in step.",
            "open": f"Close this first, then choose again: {why}."}.get(what, f"Not done: {why or what}.")


def comparison(sm, settings, platform, group_name):
    """15.5.0: the copies of a group that waits for a choice, next to each other (lines; [] = cannot be shown)."""
    group = next((g for g in groups(sm, settings, platform) if g["name"] == group_name), None)
    copies = [c for c in (group or {}).get("copies", []) if c["path"].exists()]

    if len(copies) < 2:
        return []

    exclude = list(settings.get("GlobalExclude", [])) + list(group["exclude"])
    files = [sm.list_files(c["path"], [], exclude) for c in copies]
    game = {"Name": group_name, "SwitchTitleID": group["title"]}

    if len(copies) == 2:
        return sm.compare_lines(game, files[0], files[1], (copies[0]["name"], copies[1]["name"]))

    try:
        import saveread
        return [f"  {c['name']:<22}{saveread.short(saveread.read_game(sm, game, f)) or '(how far cannot be read)'}" for c, f in zip(copies, files)]
    except (ImportError, OSError):
        return []


def reason(sm, device, name, entry):
    """15.9.1 (TODO 292): why a game waits for a choice, from the notes: when its copies were last the same, which program saved when."""
    times = {copy: sm.record_time(info, "newest") for copy, info in (entry.get("copies") or {}).items()}
    known = [(copy, when) for copy, when in times.items() if when]
    before = (load_state(sm, device).get("groups") or {}).get(name) or {}
    same = sm.record_time(before, "when") if before.get("digest") else None
    why = str(entry.get("why") or "two different saves")
    text = why[0].upper() + why[1:] + (f" (last the same on {sm.day_text(same)})" if same else "")
    text += ": " + ", ".join(f"{copy} {sm.day_text(when)}" for copy, when in known) if known else ""
    return text + (f", {sm.apart_text(known[1][1] - known[0][1])} apart." if len(known) == 2 else ".")


def ask_waiting(sm, settings, platform):
    """Goes through the games that need a choice (typed numbers)."""
    for name, entry in sorted(waiting(sm, sm.get_device_name(settings, platform)).items()):
        copies = list(entry.get("copies") or {})
        print(f"\n{name}: " + "\n".join(sm.why_lines(reason(sm, sm.get_device_name(settings, platform), name, entry))).strip())
        print("\n".join([""] + comparison(sm, settings, platform, name) + [""]))

        for number, copy in enumerate(copies, start=1):
            info = entry["copies"][copy]
            print(f"  {number}  the save of {copy}   (newest file {info['newest'].replace('T', ' ')}, {info['files']} file(s))")

        pick = sm.ask("  Which one goes to the others? (Enter = later): ").strip()

        if pick.isdigit() and 1 <= int(pick) <= len(copies):
            print("  " + choose(sm, settings, platform, name, copies[int(pick) - 1]))


def run(sm, config, platform, args):
    """python savemanager.py instep [--preview] [--yes]"""
    settings = config.get("Settings", {})

    if not settings.get("KeepInStep", True):
        print("Keep in step is switched off (Settings: KeepInStep).")
        return 0

    preview = getattr(args, "preview", False)

    if preview:
        results = step_all(sm, settings, platform, "by hand", True)
    else:
        with sm.save_turn("instep", 600) as mine:           # 15.1.0: the PC watcher may be at it
            if not mine:
                print("Another Game Save Manager is still bringing the saves in step. Try again in a moment.")
                return 1

            results = step_all(sm, settings, platform, "by hand")

    words = {"same": "in step", "copy": "would be copied from" if preview else "copied from", "nothing": "no save yet",
             "ask": "NEEDS YOU", "open": "waits, open now", "failed": "NOT copied"}
    print(f"\n  Keep in step: {len(results)} game(s) on this device" + ("  (preview, nothing was changed)" if preview else ""))

    for group, what, name, why in results:
        extra = f" {name}" if what == "copy" else f": {why}" if why else ""
        print(f"   {group['name'][:44]:<46}{words[what]}{extra}   [{', '.join(c['name'] for c in group['copies'])}]")

    if not results:
        print("   None set up here (Games.json: Settings > StepGroups).")

    if not preview and not getattr(args, "yes", False):
        ask_waiting(sm, settings, platform)

    return 1 if any(what == "failed" for _, what, _, _ in results) else 0
