# RomM link plan — Game Save Manager 14.8.6

Status (14.8.6): **steps 1 to 5 built.** Paired with the user's RomM 5.4.1 on 2026-12-09; about 27 single-file saves
linked and sent. 14.8.6 adds folder saves as one zip (step 5: `zip_bytes` is stored, sorted, fixed date, so the same
files give the same MD5 on every device; `zip_targets` refuses names that leave the save folder), `RommAutoSync`
(after Sync all, before and after a Steam launch; `AUTO_TIMEOUT` 8 s) and GONE HERE (synced before, missing here: never
fetched without the user's F). A link records `kind` (file / zip); a link without one is from before 14.8.6 = file.
Open: whether RomM's own player reads `.mcd` / `.gci` as stored (TESTING 12.15). History below.

Earlier status: **Steps 1 to 4 built in 14.8.1 for single-file saves** (`romm.py`; the user chose two-way on 2026-12-09). Tested
against a stand-in server that follows RomM 5.4.1's own API description (read from the user's server, `/openapi.json`,
without signing in); **never run against the real server with a token**. Open: folder saves (step 5), syncing after
each backup, the Deck. First real use: `romm pair`, `romm link "<game>"`, then `romm list` (changes nothing) before
`romm sync`. What follows is the plan as written before building. RomM runs in Docker on the user's NAS (port 8080).
Goal (user): emulator saves backed up by this program also reach RomM, so RomM's copy does not go stale.

Source: RomM's documentation at docs.romm.app, read on 2026-12-09 (pages: Client API tokens, Device sync protocol,
API reference, Saves and states, Users and roles, Ecosystem). The documentation does not list every endpoint; each
RomM instance serves its own full reference at `<romm address>/api/docs`. **Check there before building**: the
documentation states no minimum version for any of this.

## 1. What RomM offers (as documented)

| Need | RomM's way |
|---|---|
| Sign in without a password | A **Client API Token** per user (up to 25), sent as `Authorization: Bearer rmm_...`. It can be limited to scopes and given an expiry. |
| Get the token onto a device without pasting it | Pairing: RomM 5.4.1 shows a code such as `7PR2-3TF6` (letters and digits; the docs said 8 digits) for well under a minute, single use; the device sends it to `POST /api/client-tokens/exchange` and receives the token. |
| Scopes this program would need | `roms.read` (find the ROM), `assets.read` + `assets.write` (saves), `devices.read` + `devices.write` (device sync). |
| Tell RomM about this device | `POST /api/devices` (name, platform, client, hostname ...); returns a `device_id`. Registering twice returns the same device. |
| Ask what needs doing | `POST /api/sync/negotiate` with this device's saves (ROM id, file name, slot, emulator, MD5, changed time). RomM answers per save: upload, download, conflict, delete or nothing, and opens a session. |
| Send a save | `POST /api/saves` (multipart, file field `saveFile`; `rom_id`, `slot`, `device_id`, `session_id`, `content_hash`). |
| Fetch a save | `GET /api/saves/{id}/content`, then `POST /api/saves/{id}/downloaded` to confirm. |
| Finish | `POST /api/sync/sessions/{session_id}/complete`. |
| A conflict | RomM reports it and leaves the decision to the client. The documentation suggests keeping both by uploading the local copy without a slot (such copies are never pruned). |

Not documented on the pages read: a plain "list this ROM's saves" call, a delete call, and looking a ROM up by file
hash. `GET /api/roms` and `GET /api/roms/filter-values?search_term=` exist for finding ROMs.

## 2. Answer to "two folders, or let RomM read this program's folder?"

Neither. RomM keeps saves under its own `/romm/assets/<user>/<rom>/` and records them in its database; the
documentation describes saves arriving through the upload call, the in-browser player or device sync, and says nothing
about picking up files placed in that folder by hand. So:

- This program keeps backing up to the NAS exactly as now (versions, conflict handling, both devices).
- For games linked to a ROM in RomM, it **also** sends the save to RomM through the calls above, after a successful
  backup. RomM is one more place the save goes, like the planned Manic Emu copy, not a replacement for the NAS backup.

## 3. Things already covered without this program

- **RetroArch**: RomM is a WebDAV target for RetroArch's own Cloud Sync. If RetroArch is the emulator, that may be all
  that is needed for those cores.
- **Steam Deck**: the documentation names a community app, DeckRommSync, as syncing saves on a Deck. Worth a look before
  building the Deck side here.

## 4. Proposed steps (each a small release)

1. **Connect and look** (read only): a local file `RomM.json` (address, token; never shared through the NAS, never in
   git), pairing by the 8-digit code so no token is typed or pasted, then list platforms and ROMs. Command
   `romm status`. Confirms the instance's version and that the calls behave as documented.
2. **Link games to ROMs**: for each emulator game, search RomM by name and let the user pick; the ROM id is stored per
   game in `RomM.json`. Nothing is sent yet.
3. **Upload after backup, one way**: single-file saves first (DuckStation `.mcd`, RetroArch `.srm`). After a backup of a
   linked game, upload the save with its MD5; a failure never affects the NAS backup. `romm push` does all linked games.
4. **Two-way** (only if wanted): use negotiate; a download goes through this program's normal restore path (snapshot
   first); a conflict keeps both, as RomM suggests.
5. Folder saves (Switch, PS2 folder card): RomM stores a save as one file, so these need zipping and a decision on the
   format RomM's player expects. Last.

## 5. Decisions needed from the user (1 answered: two-way; 3: the server runs 5.4.1)

1. One way (this program -> RomM) or two-way? One way is much smaller and cannot overwrite anything of yours.
2. Which emulators matter in RomM first?
3. RomM's version (About page), and create a Client API Token with the scopes in section 1 when step 1 is built. The
   token is entered by you (pairing code), never by Claude.
4. RomM is reached over the home network only? (Away from home the upload would simply wait.)
