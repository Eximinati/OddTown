# Card: character design (a new reusable character)

Scope: build and register the character only; no video (R6 reusable asset).

1. The look: the user's pick or their "you choose" (`route`). `python tools/oddtown.py menu <look>` lists the cast already built.
2. Search before building: `python tools/oddtown.py assets --category character --style <id> --q "<words>"`.
3. Build the smallest way that gives a new identity:
   - a block character in a look: copy the nearest record to `assets/style<NN>/cast/<new-id>.json`, set `id`, colours, hair,
     personality, keep its status (Voxel needs only that file);
   - a new shape (hair, outfit, jointed design): that look's builder in `blender/` and `assets/manifest.json` entries
     (`CHARACTERS.md`: `python tools/oddtown.py docs CHARACTERS.md --section "other looks"`);
   - a Roblox-style avatar: the `new-character` skill.
4. `python tools/rig_check.py`, then a still: `python tools/set_shot.py <set> --actor "sNN:<id>@0,0,0,happy"`. Look at it.
5. Register (`production/workflows/missing_assets.md`, steps 6-8): manifest entry, lock, asset index. The record stays
   `production-candidate-unapproved` / `awaiting-owner-review` until the user approves it in their words (R1, R7);
   `python tools/character_status.py --check` must still pass.
6. Recurring cast: the universe record (`docs/UNIVERSE.md`) points at this asset record; ages and family are the owner's to set.

Gates: R1, R2 (paid or downloaded assets), R6, R7, R10, R11.
