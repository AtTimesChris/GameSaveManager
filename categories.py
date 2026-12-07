"""
Categories auto-assign                       python savemanager.py categories [--online | --offline] [--overwrite] [--yes]
                                             (menu: T More tools > Auto-assign categories)

Gives every game genres, so the C (Categories) menu and  launchgroup <category>  cover all of them.
The genres are written to Categories.json (a file the upgrade MERGES, so your own entries are kept).
Nothing is replaced unless you use --overwrite; you see the whole list before anything is saved.

Where the genres come from, in this order:
  1. the same game under a slightly different name in Categories.json
     ("yRecomp_Sonic 06" -> "Sonic 06", "Dragon Quest VII" = "Dragon Quest 7", a small typo ...)
  2. simple rules: an emulator entry gets "Emulator" + its console family, a recomp gets "Recomp",
     an entry with "Mods" in its name gets "Mods"
  3. (optional, asks first) Steam's genres and top tags, by the game's SteamAppID or a name search

It also fixes the misspelt key "Catagory" in Games.json (renamed to "Category"; a copy of Games.json is kept).
"""

import json
import re
import shutil
from datetime import datetime
from difflib import SequenceMatcher

ROMAN = {"ii": "2", "iii": "3", "iv": "4", "v": "5", "vi": "6", "vii": "7", "viii": "8", "ix": "9", "x": "10",
         "xi": "11", "xii": "12", "xiii": "13", "xiv": "14", "xv": "15", "xvi": "16"}
NOISE = {"the", "a", "of", "and", "edition", "remastered", "remaster", "definitive", "goty", "deluxe",
         "complete", "enhanced", "directors", "cut", "hd", "pc", "full"}
PREFIXES = re.compile(r"^(zemu_|yrecomp_|recomp_|switch - |rpcs3 - |duckstation - |ppsspp - )", re.I)
SIMILAR_ENOUGH = 0.88          # 1.0 = identical names

CONSOLE_FAMILY = [
    (r"\b(ps1|ps2|ps3|ps4|ps5|psp|psx|vita|duckstation|pcsx2|rpcs3|shadps4|ppsspp)\b", "PlayStation"),
    (r"\b(switch|gc|gamecube|wii|wiiu|3ds|ds|n64|snes|nes|gba|gb|dolphin|citra|azahar|cemu|ryujinx|eden|suyu|citron)\b",
     "Nintendo"),
    (r"\b(xbox|xemu|xenia)\b", "Xbox"),
    (r"\b(retroarch|mame|genesis|megadrive|dreamcast|saturn)\b", "Retro"),
]


def words(name):
    """'Dragon Quest VII: Fragments' -> ['dragon', 'quest', '7', 'fragments']"""
    text = PREFIXES.sub("", str(name)).replace("_", " ")
    text = re.sub(r"\(.*?\)|\[.*?\]", " ", text.lower())          # (USA) [0100...] and similar
    parts = re.findall(r"[a-z0-9]+", text.replace("'", ""))
    return [ROMAN.get(p, p) for p in parts if p not in NOISE]


def key(name):
    return " ".join(words(name))


def best_match(name, known):
    """(known name, how similar 0..1) for the closest name in Categories.json, or (None, 0)."""
    wanted = key(name)

    if not wanted:
        return None, 0

    best = (None, 0)

    for other in known:
        other_key = key(other)

        if not other_key:
            continue

        if other_key == wanted:
            return other, 1.0

        # A different number is a different game (Dark Souls vs Dark Souls 2); a missing "1" is not.
        if {w for w in wanted.split() if w.isdigit()} - {"1"} != {w for w in other_key.split() if w.isdigit()} - {"1"}:
            continue

        score = SequenceMatcher(None, wanted, other_key).ratio()

        # 'Assassins Creed 4 Black Flag' vs 'Assassin's Creed Black Flag': every word of the shorter name is in the longer one
        short, long_ = sorted((wanted.split(), other_key.split()), key=len)

        if len(short) >= 2 and set(short) <= set(long_):
            score = max(score, 0.9)

        if score > best[1]:
            best = (other, score)

    return best if best[1] >= SIMILAR_ENOUGH else (None, 0)


def rule_genres(game):
    """Genres a game gets from simple rules (no internet)."""
    name = str(game.get("Name", ""))
    platform = str(game.get("Platform", ""))
    lower = name.lower().replace("_", " ").replace("-", " ")
    found = []

    is_emulator = platform == "Emulators" or name.lower().startswith("zemu")

    if is_emulator and not game.get("Virtual"):
        found.append("Emulator")

    if is_emulator or game.get("Virtual"):
        for pattern, family in CONSOLE_FAMILY:
            if re.search(pattern, lower):
                found.append(family)
                break

    if platform == "Recomp" or name.lower().startswith(("yrecomp", "recomp")):
        found.append("Recomp")

    if re.search(r"\bmods?\b", lower):
        found.append("Mods")

    return found


def online_genres(game, gameinfo):
    """Steam genres + top tags, by SteamAppID or by a close name match in Steam's search. [] when unsure."""
    appid = game.get("SteamAppID")

    if not appid:
        try:
            results = gameinfo.steam_search(str(PREFIXES.sub("", game["Name"])).replace("_", " "))
        except (OSError, ValueError):
            return [], None

        for found_id, found_name in results:
            if key(found_name) == key(game["Name"]) or SequenceMatcher(None, key(found_name), key(game["Name"])).ratio() >= 0.92:
                appid = found_id
                break

    if not appid:
        return [], None

    try:
        genres = gameinfo.steam_genres(appid)
    except (OSError, ValueError):
        return [], appid

    genres += [tag for tag in gameinfo.steam_tags(appid) if tag not in genres]
    return genres[:5], appid


def merge(*lists):
    result = []

    for items in lists:
        for item in items:
            item = str(item).strip()

            if item and item.lower() not in [r.lower() for r in result]:
                result.append(item)

    return result


def run(sm, config, platform, args):
    overwrite = bool(getattr(args, "overwrite", False))
    yes = bool(getattr(args, "yes", False))
    online = getattr(args, "online", None)

    try:
        with open(sm.CATEGORIES_FILE, "r", encoding="utf-8-sig") as f:
            cats = json.load(f)
    except (OSError, ValueError):
        cats = {}

    known = {name: value for name, value in cats.items() if not name.startswith("_") and str(value).strip()}
    raw = sm.load_config()
    misspelt = [g["Name"] for g in raw.get("Games", []) if "Catagory" in g]

    # Every game the menu can show: real entries + the per-title Switch / per-game emulator entries.
    games = [g for g in config["Games"] if not g.get("SwitchOtherSaves")]
    proposals = []          # (name, genres, where from)
    unsure = []

    for game in sorted(games, key=lambda g: g["Name"].lower()):
        name = game["Name"]
        own = sm.split_categories(game.get("Category") or game.get("Catagory"))
        has_file_entry = bool(known.get(name))

        if has_file_entry and not overwrite:
            continue

        rules = rule_genres(game)
        match, score = best_match(name, [k for k in known if k != name])
        matched = sm.split_categories(known.get(match)) if match else []

        own_specific = [c for c in own if c.lower() not in ("switch", str(game.get("Platform", "")).lower())]

        if own_specific and not overwrite:
            continue                                   # Games.json already gives it a real category of its own

        genres = merge(matched, rules)

        if matched:
            where = "same game" if score == 1.0 else f"similar name: {match}"
            proposals.append((name, genres, where, game))
        elif rules and game.get("Platform") == "Emulators" and not game.get("Virtual"):
            proposals.append((name, genres, "emulator rule", game))
        else:
            unsure.append((game, rules))

    print()
    print("=" * 62)
    print(" Auto-assign categories")
    print("=" * 62)

    # ---------------------------------------------------------------- online for the rest (asks first)
    if unsure and online is None and not yes:
        print(f"\n{len(unsure)} game(s) have no genres and no similar name in Categories.json.")
        online = sm.ask("Ask Steam for their genres (needs the internet, a few seconds per game)? [y/N]: ").strip().lower() == "y"

    still_unsure = []

    if unsure and online:
        try:
            import gameinfo
        except ImportError:
            gameinfo = None
            print("gameinfo.py is missing next to the program - skipping the Steam lookup.")

        for number, (game, rules) in enumerate(unsure, start=1):
            if gameinfo is None:
                still_unsure.append((game, rules))
                continue

            print(f"  Steam {number}/{len(unsure)}: {game['Name']}", flush=True)
            genres, appid = online_genres(game, gameinfo)

            if genres:
                proposals.append((game["Name"], merge(genres, rules), f"Steam app {appid}", game))
            else:
                still_unsure.append((game, rules))
    else:
        still_unsure = unsure

    for game, rules in still_unsure:
        if rules:
            proposals.append((game["Name"], rules, "rule only", game))

    unknown = [game["Name"] for game, rules in still_unsure if not rules]

    # ---------------------------------------------------------------- show
    if proposals:
        print(f"\nGenres to add to Categories.json ({len(proposals)}):\n")

        for name, genres, where, _ in proposals:
            print(f"  {name[:40]:<40}  {', '.join(genres)[:36]:<36}  ({where})")

    if misspelt:
        print(f"\n'Catagory' will be renamed to 'Category' in Games.json for: {', '.join(misspelt)}")

    if unknown:
        print(f"\nNo genres found for {len(unknown)} game(s) (they still show under their Platform):")
        print("  " + "; ".join(unknown[:25]) + (" ..." if len(unknown) > 25 else ""))
        print("  Add them by hand in Categories.json, or in a game's menu (category option).")

    if not proposals and not misspelt:
        print("\nEvery game already has genres - nothing to do.")
        return 0

    if not yes and sm.ask("\nSave these? [y/N]: ").strip().lower() != "y":
        print("Nothing saved.")
        return 1

    # ---------------------------------------------------------------- save
    if proposals:
        sm.BACKUP_GAMES.mkdir(parents=True, exist_ok=True)

        if sm.CATEGORIES_FILE.exists():
            shutil.copy2(sm.CATEGORIES_FILE, sm.BACKUP_GAMES / f"Categories.json.bak-{datetime.now():%Y%m%d-%H%M%S}")

        for name, genres, _, _ in proposals:
            cats[name] = ", ".join(genres)

        temp = sm.CATEGORIES_FILE.with_name("Categories.json.tmp")

        with open(temp, "w", encoding="utf-8") as f:
            json.dump(cats, f, indent=4, ensure_ascii=False)

        sm.replace_retry(temp, sm.CATEGORIES_FILE)
        sm._CATEGORY_CACHE.clear()
        print(f"Saved {len(proposals)} game(s) to Categories.json (the old one is in Backups/Games.json).")

    if misspelt:
        def change(data):
            for game in data["Games"]:
                if "Catagory" in game:
                    old = game.pop("Catagory")
                    game["Category"] = ", ".join(sm.split_categories(game.get("Category")) +
                                                 [c for c in sm.split_categories(old)
                                                  if c.lower() not in [x.lower() for x in sm.split_categories(game.get("Category"))]])

        if sm.edit_games_json(change) is not None:
            print(f"Fixed the 'Catagory' spelling for {len(misspelt)} game(s) in Games.json.")

    return 0
