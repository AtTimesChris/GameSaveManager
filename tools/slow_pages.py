"""
How long does the panel need on the real saves? Only reads; nothing is written, sent or chosen. Run it in the live folder after a change to reading or comparing: made-up saves on a quick disk never show
that something is slow (16.10: one page needed more than 100 seconds and no test noticed).

    python -B -I tools/slow_pages.py [seconds]      how long it may try the kinds of saves, after half a minute for the lists (60)

Prints the panel's pages, then, for the game with the most files of each emulator or system, what a page with its two saves would need; only what takes more than 5 seconds gets a line. About the limits:
the panel waits 20 seconds for a page and 120 for one with a choice.
"""
import json, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT, MUCH = Path(__file__).resolve().parent.parent, 5


def pages():
    began = time.monotonic()
    done = subprocess.run([sys.executable, "-B", "-X", "utf8", str(ROOT / "savemanager.py"), "panel", "--json", "--pages"], cwd=ROOT, capture_output=True, stdin=subprocess.DEVNULL, timeout=120)
    found = json.loads(done.stdout.decode("utf-8").strip().splitlines()[-1])
    print(f"The panel's pages: {time.monotonic() - began:.1f} s")
    return [row["page"] for row in found.get("rows", []) if str(row.get("page", "")).startswith("choice ")]


def main(most):
    waiting = pages()
    sys.path.insert(0, str(ROOT))
    import savemanager as sm
    import deckpanel, saveread, solving
    platform = sm.detect_platform()

    for page in waiting:
        began = time.monotonic()
        deckpanel.look(sm, platform, page)
        print(f"{page}: {time.monotonic() - began:.1f} s")

    sm.ONLY_LOOK["on"] = True
    config = sm.expand_games(sm.load_config(), platform)
    settings = config["Settings"]
    primary, kinds = sm.get_roots(settings, platform)[0], {}

    def files_of(game):
        try:
            return game, sm.list_files(sm.game_dir(primary, game["Name"]) / "Current", [], [])
        except OSError:
            return game, {}

    with ThreadPoolExecutor(8) as pool:
        for game, files in pool.map(files_of, sm.available_games(config["Games"], settings, platform)):
            kind = game["Name"] if game["Name"].startswith("zEmu") else game["Name"].split(" - ")[0] if " - " in game["Name"] else "PC games"
            kinds[kind] = max(kinds.get(kind, (game, {})), (game, files), key=lambda one: len(one[1]))

    tried, slow, end = 0, 0, time.monotonic() + most

    for game, files in sorted(kinds.values(), key=lambda one: -len(one[1])):
        if not files:
            continue

        if time.monotonic() > end:
            break

        began = time.monotonic()

        with solving.reading_room() as room:
            near = solving.seen_here(sm, files, {}, sm.game_dir(primary, game["Name"]), room)      # as if every file were another one here
            sm.folder_digest(near)
            saveread.compare_copies(sm, game, [near, near], ["a", "b"])

        tried, took = tried + 1, time.monotonic() - began

        if took > MUCH:
            slow += 1
            print(f"  {took:.0f} s  {game['Name']} ({len(files)} files)")

    print(f"{tried} of {sum(1 for _, files in kinds.values() if files)} kinds of saves tried (most files first), {slow} need more than {MUCH} seconds.")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 60)
