---
paths:
  - "romm.py"
---

# RomM

For every change to the RomM link. Plan and calls: `docs/ROMM_PLAN.md`.

- RomM: Sync all links by itself only certain matches (`romm.sure_links`: a Switch title ID, also in RomM's file name; a GameCube code,
  which RomM may keep as hex; a PS2 / PS1 disc code), and since 16.1 a name when nothing can go wrong (`sure_by_name`: whole name, one ROM, not taken, no save of it in RomM); other name matches wait for `romm link --all` or `romm update` (More tools).
- RomM: `read_all_saves` answers all plans at once; "no save there" is always asked again for that ROM. The token never follows a redirect.
- RomM's `content_hash` of a zip is made from its contents, not the file (`romm.zip_fingerprint`); `base` keeps the plain MD5.
- `RomM.json` and `Backups/RomM` can be opened only by the user's own account (`romm.only_yours`, done again at every save: a new file gets the folder's rights).
- `RomM.json` (address, token, links) is local to a device: never read it aloud, share it, back it up or commit it.
