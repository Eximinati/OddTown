# Missing asset: search, adapt, build, register (in this order)

The story is already decided (`story_bible.md`). Search and adapt only toward what it describes; a near match used in
its place is a substitute and needs the user's yes.


1. `python tools/oddtown.py assets --q "<words>" [--category X --style Y]`: exact id, then compatible variants, then adaptable ones.
2. Adapt before building: a new outfit/hair for an existing actor is a NEW id and a NEW cast record version (`kai` stays `kai` v1.0.0; the
   variant is `kai` v1.1.0 or `s02:kai_winter`); old projects keep their pinned version.
3. Build procedurally and original (Style 02): props `blender/school_props.py` + builder in `bounce/render/proplib.py` + size in `bounce/core/propinfo.py`;
   sets `bounce/render/setlib/<name>.py/.json`; characters `blender/style02_*` + `assets/style02/cast/<id>.json`. Keep the generator source.
4. External assets only if cleared: exact licence page, download date, sha256, author, attribution, modifications; CC0/PD/OFL or a paid licence with its
   terms. Ask before a large download. Never `assets/avatars_classic`, `assets/models`, `assets/cache` or catalogue search for commercial work.
5. Validate: scale (studs), origin (bottom centre), materials on real geometry, a still of the asset in its beat, `make_video.py check`.
6. Register: manifest entry (`cleared-original`, `generator`, `tags`, `version`, `dependencies`), then `python bounce/core/provenance.py --lock`
   (a human has just reviewed what changed: here, the author is the studio and the change is the new file; say so in the report), then
   `python tools/asset_index.py > docs/phase_2/asset_ids.md`.
7. Immutable: never edit a registered asset in place if an old video used it; add a new version id. `project sync` pins versions and hashes.
8. Do not mark anything `approved`: new assets are `production-candidate-unapproved` until the user says otherwise.
9. `project usage <name> --new-assets 1` so reuse is measurable.
