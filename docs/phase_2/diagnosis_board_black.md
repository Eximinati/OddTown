# Why the classroom board rendered near-black, and the fix (2026-12-04)

Evidence: `renders/phase_2/diagnostics/board_matrix_before_after.jpg` (read the labels), numbers in
`docs/phase_2/board_matrix_results.json`, script `tools/board_matrix.py` (a record of how the run was made, **not** rerunnable as is: it hard-codes the session's scratch folder, a
deleted `git worktree` of commit 98d7985 and the bakes stored there; adapt the paths to rerun), earlier single-factor runs in `grid1.jpg` / `grid2.jpg`.
Every cell is the **same bake** (same frame, 360x640, 8 samples, same characters and camera); only the one thing named
in the label changes. "Board RGB" is the mean colour of a patch of the board face (0-255, display-referred).

## Result

| lighting preset | OLD (98d7985), 3.6 EEVEE | NEW (fix), 3.6 EEVEE |
|---|---|---|
| suspense | 0, 0, 0 | 0, 54, 42 |
| dramatic_confrontation | 0, 0, 0 | 0, 43, 19 |
| supernatural_mystery | 0, 16, 5 | 1, 55, 46 |
| bright_everyday | 34, 57, 53 | 34, 57, 53 (unchanged) |
| warm_afternoon | 8, 48, 39 | 8, 48, 39 (unchanged) |

Same bake, different engine or Blender version (suspense preset):

| | OLD | NEW |
|---|---|---|
| 3.6 EEVEE | 0, 0, 0 | 0, 54, 42 |
| 3.6 Cycles (CPU) | 0, 0, 0 | 0, 3, 0 (see "Unexplained") |
| 5.3 Cycles (CPU) | 0, 4, 3 | 31, 60, 51 |

## Cause

The board face points toward +Y and is dark green (`#254842`, matte). The dim story presets put too little light on a vertical face turned toward the audience (adding light there is the only
thing that changed the result, see below). A near-black surface that receives almost no light stays black. It is **not**:

* **Blender 3.6** - the old code is near-black in 3.6 EEVEE, 3.6 Cycles and 5.3 Cycles (0-4 in every engine/version);
* **specular or material** - a run with specular 0 and roughness 1 on the same bake stayed (0, 0, 0);
* **albedo** - quadrupling the board's base colour stayed (0, 0, 0);
* **camera angle or grading** - the bright and warm presets, same camera and same grade, show the board correctly (34, 57, 53);
  the stills are taken before any grade.

Only the preset changes the result, and only adding light to the board face brings it back: with an added fill light at
150 / 400 / 900 W on the suspense bake the board reads (0, 0, 0) / (0, 41, 26) / (26, 82, 71).

## Fix

`lighting_presets.py`: each preset has `board_fill` (watts), and a soft rectangular area light `BoardWash` above and in
front of the board lights the board without shadows (so it never lights the faces around it). Values: suspense 520,
dramatic_confrontation 520, night_interior 400, supernatural_mystery 300; the bright presets keep 0 and render
**pixel-identically** to before (table above). Tests: `tests/test_phase_2_stabilization.py::BoardLight`.
The look is still dim and moody (board mean around 50, not 150): that is the point of those presets.

## Unexplained / not done

* 3.6 Cycles shows hardly any gain from the same light (0, 3, 0), while 3.6 EEVEE and 5.3 Cycles do. 3.6 Cycles is not a
  production path here (EEVEE on the HD 4600 is); I did not chase it.
* This run measured one frame (57) of the benchmark. The full previews were **not** re-rendered (not authorised); the
  previews in `renders/phase_1b/previews/` still show the old dark board until the clips are redrawn. The redraw
  configuration and cost are in `docs/phase_2/render_profiles.md`.
* Whether a user likes the new board brightness is an approval decision; nobody has approved it.
