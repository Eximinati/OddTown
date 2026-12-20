# Card: environment (a new or changed set)

Scope: build and register the set only (R6 reusable asset).

1. Search: built-in sets (`bounce/core/setinfo.py`), saved sets (`bounce/render/setlib/`), and
   `python tools/oddtown.py assets --category environment [--commercial]`.
2. Build in `bounce/render/setlib/<name>.json` (and `.py` for new geometry): layout spots, lanes, furniture footprints as `obstacles`,
   at least five pieces of set dressing, extras. Guide: `python tools/oddtown.py docs bounce/STORY_PIPELINE.md --section "0d"`.
3. Coordinates: the story camera sits on +Y looking toward -Y; the hero wall goes at -Y.
4. Check: `python tools/check_clearance.py <clip>`, a still (`python tools/set_shot.py <set>`), phone readability and the look rule (R10).
5. Register: `production/workflows/missing_assets.md` steps 6-8. New sets are fine in previews; publishing needs clearance (R7).

A new geometry kind, material system or lighting system is engine capability: report it and ask first (R6).
Gates: R2, R6, R7, R10.
