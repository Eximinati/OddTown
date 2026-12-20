# Card: Three.js rendering (Phase 3A: previews; finals gated by commercial safeguards)

Blender and Three.js are both approved first-class renderers (R9), chosen apart from the visual style. A project with
`"renderer": "threejs"` is drawn by Three.js and never silently by Blender.

What works now (code and tests; no frame has been looked at yet, so never claim visual parity):
1. `python make_video.py preview <name>` on a Three.js project draws with `renderers/threejs` (Style 02 R6 characters, classroom,
   pizza box). Features it lacks (most effects, held items, props without an export, depth of field, the look grade) are printed;
   drawing anyway needs `--allow-missing`, only when the user accepted a diagnostic preview. jointed-10 rigs and sets without
   an export are refused.
2. Assets come from one Blender export (`tools/export_glb.py`), cached by content key in `renderers/threejs/assets/cache`. The
   renderer uses the current export made for the bake's own lighting preset, never the newest file; stale exports are listed
   by `python bounce/core/glb_select.py`.
3. Profiles: `--threejs-quality fast|balanced|high` (default balanced; `preview` = Phase 2's picture). Each costly effect
   can be switched off: `--threejs-effects bloom=off,dof=off`. Bloom and grade follow the Blender look; depth of field is
   in `high`. The profile is fixed for the whole render.
4. `final` on a Three.js project runs only when every safeguard in `bounce/core/threejs_final.py` passes: owner-approved
   characters (status `production-approved`, set only on the owner's words), cleared GLB provenance, current exports, a final
   profile, nothing missing, a matching calibration, verified frames and output. Today the cast is unapproved, so finals stop.
5. A Blender reference preview still needs `--blender-reference`, only when the user asks for one (R8 budget).

Setup (isolated, R2): `npm ci` inside `renderers/threejs`; Edge or Chrome is reused on Windows. Details and limits:
`python tools/oddtown.py docs docs/THREEJS_RENDERER.md --section "Limits"`; feature status: `docs/RENDERER_MATRIX.md`.
Gates: R2, R6, R8, R9, R13.
