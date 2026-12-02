# To do — Game Save Manager 14.6.1

Planned and requested work. Tick with the version when built; never delete an unfinished item. Design evidence:
`docs/DESIGN_NOTES.md`. A listed item is not approval to build it (AGENTS.md §14).

## Planned
- [ ] **Switch phase 2**: `SwitchUnify: true` (emulator copies kept in step). Needs the user's answer first (see
      DESIGN_NOTES "Switch phase 2"), then a separate live-change proposal.
- [ ] **Steam Deck upgrade**: Deck still on the old version; build the package (savemanager.py + healthcheck.py) for
      Upgrade. Deck paths untested (DuckStation `saves/duckstation/saves` must hold the `.mcd` files; Ryujinx
      auto-link expected to work the same).
- [ ] **Manic Emu (iOS) iCloud sync**: design in DESIGN_NOTES; transport depends on the NAS model / Docker answer.
- [ ] **PCSX2 per-game saves**: after the user checks Folder memory cards (DESIGN_NOTES "PCSX2").
- [ ] **Steam Deck gaming mode with controller**: detect gamescope, big-text controller menu (D-pad/A/B), Steam Input
      layout or stdlib evdev reading.
- [ ] **Export / import setup + merge** of two Games.json files (add missing games, never overwrite).
- [ ] **Dashboard speed**: reads every meta.json twice and walks local backups up to 15 s; read once, make the size
      count optional.
- [ ] `categories.py` and `switchunify.py` are listed in `PROGRAM_FILES` but missing; the Tools menu items print
      "missing". Write them or drop them from the list (behaviour change: ask).

## Ideas offered, not agreed
Restore preview of changes · sync summary pop-up on the Deck · scheduled verify · "in use on another device" warning ·
shared memory-card handling for PS2/GC.

## Old roadmap (from the original specs; audit before treating as missing)
Search (partial/fuzzy/wildcard, ranking) · game organisation and categories (All, Pinned, Favourites, Hidden, Recently
Backed Up, custom) · per-platform paths · conflict policies (built) · Steam integration (built) · background backup ·
templates · import/export · category management · cloud-managed folders · junction recovery · NAS diagnostics.

## Dropped / already there
Wake-on-LAN (dropped). Version pruning exists (`VersionCount`, `VersionThinAfterDays`).
