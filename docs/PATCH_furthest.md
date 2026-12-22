# Patch for the furthest save (TODO 325)

What `saveread.settles` needs in `savemanager.py`, which another chat works on. Each "Old" text is in the file exactly once (at a18a412); replace it by
"New". `tests/test_1591.py` applies the same blocks to its own copy, skips what is in already, and names a block that does not fit any more.
Nothing changes for Ask, AutoNewest and AlwaysLocal. Looked at and left alone: `pull_now`, `settle_one`, NEEDS YOU and the PC watcher's own fetch
(they do not use ConflictPolicy today either: there you choose, or it waits for you), `sendwaiting.py` (it leaves every waiting choice alone).

## 1. The fourth value in Settings

File: `savemanager.py`. After the three that are there, the default stays Ask; the Settings menu and gaming mode both read this line.

Old:
```python
("Ask", "AutoNewest", "AlwaysLocal"), "default Ask"),
```
New:
```python
("Ask", "AutoNewest", "AlwaysLocal", "Furthest"), "default Ask; Furthest: the save that is further, else you are asked"),
```

## 2. The one place that asks saveread

File: `savemanager.py`. Used by the launch check, Sync all and its preview; anything that goes wrong here means "you are asked".

Old:
```python
def how_far(game, points, seconds=6):
```
New:
```python
def furthest_side(game, local_files, remote_files, game_folder, device, behind=False):
    """
    15.9.0, ConflictPolicy Furthest: ("mine" | "nas" | None, a sentence for the screen and the log). None = ask, as the policy Ask does.
    Only reads (saveread.settles). behind: the save here did not change, it is an older one; then only the NAS copy can be the further one,
    because a further save here means that somebody went back on purpose.
    """
    try:
        import saveread

        if nas_copy_complete(game_folder, remote_files):
            side, why = saveread.settles(sys.modules[__name__], game, local_files, remote_files)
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
        return None, f"Furthest could not decide: {why}."

    return side, f"{'The save from ' + str(device) if side == 'nas' else 'The save of this device'} is further and is used: {why}. The other one is kept in Versions."


def how_far(game, points, seconds=6):
```

## 3. The check before a game starts: what the policies are

File: `savemanager.py`. Only the text above `pre_launch_check`.

Old:
```python
    ConflictPolicy (per game or in Settings): Ask (default), AutoNewest, AlwaysLocal.
```
New:
```python
    ConflictPolicy (per game or in Settings): Ask (default), AutoNewest, AlwaysLocal, Furthest (15.9.0: furthest_side, else it asks).
```

## 4. The check before a game starts

File: `savemanager.py`. The same steps as AutoNewest for the side that is named; else the question of today with one line more. Reading takes longer than
comparing dates, so first `enter_point_of_no_return`: when the time limit started the game meanwhile, nothing is recorded or replaced.

Old:
```python
        if policy == "AutoNewest":
            use_remote = remote_newest > local_newest
            log.info("ConflictPolicy AutoNewest - %s.", "using the cloud save" if use_remote else "keeping this device's save")
        else:
            why = ("The save on this device is older than the cloud save." if behind else
                   "Both devices changed this save since they last synced."
                   if both_changed else "A newer save was found in the cloud.")
```
New:
```python
        side, said = (furthest_side(game, local_files, remote_files, game_folder, remote_device, behind)       # 15.9.0
                      if policy == "Furthest" else (None, ""))

        if policy == "AutoNewest":
            use_remote = remote_newest > local_newest
            log.info("ConflictPolicy AutoNewest - %s.", "using the cloud save" if use_remote else "keeping this device's save")
        elif side:
            if not enter_point_of_no_return():
                log.warning("The game has already started - nothing was changed (further: %s).", "the cloud save" if side == "nas" else "this device's save")
                return True

            use_remote = side == "nas"
            show_status(f"{name}: {said}")
        else:
            why = ("The save on this device is older than the cloud save." if behind else
                   "Both devices changed this save since they last synced."
                   if both_changed else "A newer save was found in the cloud.")

            if said:
                log.info("%s: %s", name, said)
                why += f"\n{said}"
```

## 5. Sync all --preview

File: `savemanager.py`. It says what would really happen, and why; it only reads, as before.

Old:
```python
                what = {"AlwaysLocal": "this device's save is kept", "AutoNewest": "the newer one is taken"}.get(policy, "you are asked")
```
New:
```python
                what = {"AlwaysLocal": "this device's save is kept", "AutoNewest": "the newer one is taken"}.get(policy, "you are asked")

                if policy == "Furthest":                    # 15.9.0
                    side, said = furthest_side(game, details["local_files"], details["remote_files"], details["game_folder"],
                                               details["device"], details.get("behind"))
                    what = said if side else f"you are asked. {said}"

```

## 6. Sync all

File: `savemanager.py`. As block 4. With --yes nothing is asked: a game that cannot be decided is left alone and listed, as with Ask.

Old:
```python
            if policy == "AutoNewest":
                use_remote = details["remote_newest"] > (details["local_newest"] or 0)
            elif interactive:
                message = (f"{name}\n\n{'The save on this device is older than the NAS save.' if details.get('behind') else 'Both devices changed this save.'}\n\n"
```
New:
```python
            side, said = None, ""

            if policy == "Furthest":                        # 15.9.0
                side, said = furthest_side(game, details["local_files"], details["remote_files"], details["game_folder"],
                                           details["device"], details.get("behind"))
                log.info("[%d/%d] %s: %s", number, len(games), name, said)
                said = f"\n{said}"

            if policy == "AutoNewest":
                use_remote = details["remote_newest"] > (details["local_newest"] or 0)
            elif side:
                use_remote = side == "nas"
            elif interactive:
                message = (f"{name}\n\n{'The save on this device is older than the NAS save.' if details.get('behind') else 'Both devices changed this save.'}{said}\n\n"
```

---

For the documents, when the blocks are in (not changed here):
- `docs/ARCHITECTURE.md`, "conflict handled by ConflictPolicy": the fourth value, and that `saveread.SETTLES` lists which readers may decide.
- `docs/SAVE_FORMATS.md`, A Link to the Past: each slot is kept twice (the second at + 0xF00); items at 0x340-0x35F, pieces of heart 0x36B, magic 0x37B,
  the player's name 0x3D9-0x3E4. All from the game's known layout, not checked on a real save; `settles` uses them only to ask more often.
- Speed: before a game the copy on the NAS is read twice (once against its record, as AutoNewest does before a fetch, and once for the progress).
- `docs/COMMANDS.md`: nothing, there is no new command. `V14-GUIDE.txt` on the device: as `examples/V14-GUIDE - Example.txt`, section 5.
