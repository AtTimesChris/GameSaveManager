# Reading saves: how two copies were compared, and how far each one is

Worked out on 2026-12-12 / 13 while looking for the furthest save of each game. Everything here only READS. The scripts are in
`Testing/save-tools/` (git-ignored: they hold this PC's paths).

## In the program (15.6.0)

`saveread.py` reads these by itself (`furthest`, Restore, every choice): Echoes, Kirby, both Mario + Rabbids, Dread, Mario Kart 8, Scarlet / Violet, A Link to the
Past, Minish Cap, Bloodborne (guess), PARAM.SFO texts (guess), and any JSON or Unreal Engine (`GVAS`) save with a field called play time (guess). Echoes: the most
hearts are ONE byte at 0x26. Sparks of Hope: `myPlayTime = { myMilliseconds = l...}` and `my...CompletionRatio` in the unpacked text. Not in it yet:
Link's Awakening, Zelda 1, Fire Emblem (GBA), Chrono Trigger.

`memcards.py` (15.6.0) reads PS1, PS2 and GameCube cards game by game: time, percent or level from the save's own name (Metal Gear Solid, Parasite Eve, Castlevania,
Suikoden 1 / 2, Vagrant Story, Dragon Quest VIII), hearts for The Wind Waker and Twilight Princess. Only compared, not read: Crash 2, CTR, Harry Potter, Xena,
Spider-Man, God of War, Ratchet, Devil May Cry 1-3, MGS3, Jackie Chan, Tenkaichi 3 and the other GameCube games (their text is a date).

## The method, for any game

1. **Same or not:** a fingerprint (hash) of every file. Two folders with the same fingerprints are the same save, whatever the dates say. This takes
   hundreds of copies down to a few different ones.
2. **Leave out what is not progress:** an emulator's own records (`ExtraData0/1`, `.metadata`, `sce_sys`), replays, notes, another game's files.
3. **Which is further:** read it from inside the file: percent, chapters, hearts, badges, play time. Never from the date (a copy or an upload
   gives old saves a new date) and never from the size alone.
4. **When the layout is not known:** take several different saves of the same game and look for the bytes that change; check the guess against something the
   user can see in the game (a screenshot, a number of hearts). Count the bytes that are not blank only to spot an empty or brand-new save.
5. **Still unsure:** put each copy in an own folder and let the user load it.

## Saves that hold many games

| Container | How a single game is taken out |
|---|---|
| PS2 memory card (`.ps2`, 8650752 bytes) | Pages of 512 bytes + 16 bytes of error check (skip those). The header gives the page and cluster sizes and the file table; follow the chain of clusters of each folder. Every game is a folder (`BASLUS-...`); its `icon.sys` holds the name. A card that does not start with `Sony PS2 Memory Card Format` was never formatted. |
| PS1 memory card (`.mcd`, 131072 bytes) | Starts with `MC`; 15 entries of 128 bytes from byte 128; first byte 0x51 = in use; the game's code is at byte 10 of the entry. |
| GameCube (`.gci`) | One file per save already: game code at byte 0, file name at byte 8. |
| Ryujinx numbered folders | Its own list `bis/system/save/8000000000000000/0/imkvdb.arc`: `IMKV`, a count, then `IMEN` entries (key: title ID at 0, save type at 0x20; value: folder number at 0). |
| PSP / PS3 (`PARAM.SFO`) | Plain text fields: title, sub title, detail (place, level, play time). PS3: one folder per save. |
| DeSmuME (`.dsv`) | The raw save plus 122 bytes at the end (`\|-DESMUME SAVE-\|`); RetroArch `.srm` is the raw save. |

## Single games

| Game | Where the progress is |
|---|---|
| Zelda Echoes of Wisdom | `save.meta`: blocks `Sm` (208 bytes) per slot: saved at 0x18, hearts now / most at 0x24 / 0x26 (now in quarters), place at 0x30. `thumb.bin`: 256 x 144 RGB picture after 16 bytes. |
| Kirby and the Forgotten Land | `file0` is MessagePack: `ClearPercentCache`, `ClearedStoryStageKindMax`, `PointStarCount`. |
| Mario + Rabbids Kingdom Battle | JSON: `myMaxChapterCompletedCount`. |
| Mario + Rabbids Sparks of Hope | 4 bytes, then zlib; `SHK_Metadata.SAVE` has the play time and completion. |
| Metroid Dread | `common.bmssv`: name, 8 bytes, value (float): `PlayTime`, `ITEM_MAX_LIFE`; `ScenarioID` = the area. |
| Mario Kart 8 Deluxe | `userdata.dat`: one byte per cup, trophies from 0x710, stars from 0x610 (3 gold, 2 silver, 1 bronze). Found by comparing 13 saves. |
| Pokemon Scarlet | XOR with a fixed 127-byte pad, then blocks each scrambled with their own key; block 0xEDAFF794 = play time. Only trusted when the whole file reads without an error. |
| Link's Awakening (Switch) | Name at 0x20, area at 0x38, rupees at 0x7C, date at 0x88. |
| A Link to the Past | Slots of 0x500: health 0x36C (8 = a heart), sword 0x359, pendants 0x374, crystals 0x37A, stage 0x3C5; valid when 0x3E5 is AA 55. Each slot is kept twice (the second at + 0xF00); items 0x340-0x35F, pieces of heart 0x36B, magic 0x37B, the player's name 0x3D9-0x3E4 (from the known layout, not checked on a real save; `settles` uses them only to ask more often). |
| Zelda 1 | Slot items from 0x1A, 0x28 bytes each: sword +0, rupees +0x16, hearts +0x18, triforce +0x1A. |
| Minish Cap | 8192 bytes, every 8 bytes reversed: hearts at slot + 0xAB, rupees at + 0xC0. |
| Fire Emblem (GBA) | Block list at 0x64; in a block: time in 1/60 s at 0, gold at 8, chapter at 0x0E. |
| Chrono Trigger | Slots of 0xA00; play time as single digits at 0x5E5-0x5E7 (a good guess, not confirmed). |
| Ocarina of Time (Switch 2, Longshot), Tears of the Kingdom | `slot_xx/progress.sav`: `04 03 02 01`, size of the table at 8, then from 0x28 pairs (murmur3 of a name, value): 0xE573F564 play time in seconds, 0xFBE01DA1 `PlayerStatus.MaxLife` (4 a heart), 0xA77921D7 rupees. Proven: the time rose by exactly the seconds between six saves. |
| The Wind Waker / Twilight Princess (`.gci`) | Most health (big-endian, 2 bytes) at 0x2048 + slot x 0x770 (4 a heart) / 0x4048 + slot x 0xA94 (5 a heart). |
| Echoes, the opening | Place `OP_...`: Link has 20 hearts there; counts as the start. |
| Bloodborne | `userdata0000`: play time in milliseconds at 8 (a good guess, the user's memory agrees). |

## Why these six ask (15.9.4, TODO 333)

`Furthest` may choose by itself only with a reader that shows every slot, and only when a further save can never read less far. Looked at one by one; only what is written above counts
as proven, nothing was filled in from memory. Each case is a made-up pair of saves in `tests/test_1594b.py` (7-9), where the reader names one and the other has more of something.

| Game | Proven | Missing |
|---|---|---|
| Echoes of Wisdom | hearts and place of each slot | items, echoes, story: hours without a new heart look like nothing. 0x18 is when it was saved, not how long was played |
| Kirby and the Forgotten Land | the highest percent, the last stage | which save file of the game a number belongs to, and whether `file0` holds all of them |
| Rabbids Kingdom Battle | finished chapters | which file is which slot; what was done inside a chapter |
| Rabbids Sparks of Hope | the longest play time and the completion in the list `SHK_Metadata.SAVE` | which entry is which save; the saves themselves are not read |
| Mario Kart 8 Deluxe | trophies and stars of each cup | coins, rating, unlocked parts, records (where a LOWER time is better) |
| Minish Cap | hearts of each slot, rupees of the slot | items, story, and whether a slot was deleted |

What would change it: two or more real saves of one game with a known difference (the user's yes is needed to read them), as was done for Ocarina of Time (six saves) and Mario Kart (13).
The comparison screen shows every slot of Echoes and Minish Cap (`SLOTS_SEEN`); that only helps the person who chooses.

## Recomp and emulator

The same file in both: Xenoblade 2, Fortune's Weave, Pokopia, Ocarina of Time (Switch 2), Echoes (all inside a folder named after the recomp's own user), Dusklight
and Melee (`.gci`), Crash 2 (`.mcd`), Minish Cap (mGBA byte order). Never copied between them: `<user>.meta`, `sce_sys`, `ExtraData`.
