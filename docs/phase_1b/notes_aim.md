# Phase 1B: aim and Nora hair clearance

## A3: rigid R6 targeting

`bounce/moves/aim.py` uses the sampled world root (including pivot and ground compensation), torso XYZ rotation, and each shoulder's XZY rotation. It aims the ray from the shoulder pivot through the bottom-centre of the hand box, which is `(side * 0.50, 0, -1.50)` in shoulder-rest coordinates (`side` is -1 for left, +1 for right), not the arm's local `-Z` axis. The inverse solves swing and mirrored twist after undoing raise. It prefers neutral raise when possible. `pointing_error_deg` forward-kinematics the returned channels with the engine's joint matrices.

- `aim.solve_point(actor, t, target_xyz, side=None, bias=0.05)` returns `channels`, `side`, `reachable`, `body_turn` (a suggested root yaw delta), `torso_lead` (a suggested absolute torso twist), and the head/gaze recommendations. Unless explicitly pinned, it prefers the nearer shoulder, using the right arm in a near tie, or the other arm if only that arm is reachable. Rear targets and targets outside the joint envelope return a clamped pose. `torso_twist=...` re-solves for a planned torso key without changing the actor.
- The engine does not enforce global joint limits. The solver preserves the old point twist range (`-115..35`), the documented down-to-overhead swing range (`0..180`), and a conservative sideways raise envelope (`-75..90`). It limits head turn to `-45..45`, nod to `-25..25`, and recommended torso lead to an 18-degree delta. These are target-key limits, not a clamp on all spring/layer motion.
- `act.point(actor, t, at_xyz=(0, -9.7, 5.2))`, or `act.point(actor, t, at_xy=(0, -9.7), target_height=5.2)`, lead with gaze/head and use the solved arm pose after torso lead. XY-only keeps the shallow upward pointing intent. `persona.point_once` supports the same target options; Vance uses a controlled six-frame arm travel, a short hold and a five-frame release, without an arm spring or wobble. `act.look_at(actor, t, xyz)` and `act.look(..., at_xyz=xyz)` drive the head, decal eyes and optional torso follow; angle-based `look` still works.
- Aim is a pose solve, not continuous target tracking or arm/torso/prop collision IK. A root-turn recommendation does not move the actor; stage it and solve again. On moving actors the settled keys can drift as the stance changes. Eye cues are discrete, and head aim approximates the painted eye line (it does not solve rotation of the decal's pupils or compensate arbitrary head tilt).

### Classroom error (degrees)

Each cell is left/right. `*` means reported unreachable, with the residual error of the clamped pose. Targets are the board `(0, -9.7, 5.2)` and eye-height marks from beat `b04` of `blackboard_s02`: Kai `(-7.4, -2.8, 4.58)`, Nora `(-3.4, -2.6, 4.58)`, and Vance `(2.8, -7.0, 4.58)`. Reachable entries round to `0.000` degrees. The walking-lean stance includes root lift/pivot, torso pitch/roll/twist and a preturned head.

| Stance (x, y, yaw) | Board | Kai | Nora | Vance |
|---|---:|---:|---:|---:|
| Front (0, -4, 180) | 0.000/0.000 | 13.697*/10.475* | 17.770*/28.011* | 0.000/0.000 |
| Three-quarter (4, -5, 162) | 0.000/0.000 | 10.966*/0.000 | 11.422*/0.000 | 0.000/0.000 |
| Side (5, -8, 180) | 0.000/0.000 | 25.091*/24.423* | 31.799*/35.832* | 16.494*/31.775* |
| Near (-1.5, -8.4, 220) | 0.000/0.000 | 74.754*/82.368* | 73.581*/58.683* | 0.000/0.000 |
| Far (2.5, 6, 194) | 0.000/0.000 | 0.437*/0.000 | 0.000/0.000 | 0.000/0.000 |
| Reverse (-1, -1, 5) | 76.492*/77.986* | 12.361*/13.773* | 36.476*/20.607* | 55.229*/68.326* |
| Walking lean (2.8, -1, 165) | 0.000/0.000 | 17.522*/0.000 | 14.464*/0.000 | 0.000/0.000 |
| Student-facing (-6, -8, 12) | 23.666*/31.098* | 0.000/0.000 | 0.000/0.000 | 13.103*/6.160* |

### Lead integration (no plan changes made here)

- `bounce/tools/plan_story.py:555` (`look`): pass `at_xyz=d.get("xyz")` at the `A.look` call on line 556; leave legacy `turn`/`nod` defaults in place.
- `bounce/tools/plan_story.py:567` (`point`): at the calls on lines 569 and 571, pass `at_xyz=d.get("xyz"), target_height=d.get("height"), side=d.get("side")` on both persona and generic paths. Retain `tuple(d.get("xy", (0., 8.)))` as the fallback. Author the board point with `"xyz": [0, -9.7, 5.2]`.
- `bounce/tools/plan_story.py:574` (`gaze`): leave `gaze.dir` as-is for a decal-only cue. If adding `gaze.xyz`, append `aim.aim_head(a, t, d["xyz"])["entry_gaze"]` at line 575 instead of `d["dir"]` for that case. Use `look.xyz` when the whole head should follow. Update the verb summary near lines 31-32 with the supported fields.

## A2: Nora hair clearance

The long fall was entirely rigid to the head and swept into the cardigan on wide yaw. The overlapping ear drape tips also dipped into the shoulder when the head pitched back. The same `hair-s02-long-layered` mesh now has a weighted torso-space Hook on the lower rear locks, blending through the nape into head-following roots. The lock mass is drawn closer to the back, and the short ear drape tips end higher above the shoulder. The barrette, chestnut colour, material roles, hairstyle ID and wardrobe are unchanged. The bind uses the existing cast head joint and torso in the provided collection; standalone hair builds without that rig remain unbound, head-local rest meshes.

`python -B tools/check_hair_clearance.py` runs Blender 5.3.0 in background using only evaluated geometry. It builds Nora through `style02_cast`, using the original hair Git blob `fbe36194edf543ddc6d9474bb6f40ae1903e5f9b` for the baseline and the same current wardrobe on both sides. The probe checks vertices of both hair meshes against the evaluated cardigan torso (including collar) and both sleeve meshes. It uses ray parity for closed mesh components and nearest oriented surface for open components; it takes the maximum depth across components. It also checks that the Hook does not shift the authored rest tip and that the tip stays fixed relative to the torso when the head turns 90 degrees.

```text
Pose                   Before    After  (studs)
neutral                0.0000   0.0000
walk mid-stride        0.0000   0.0000
head turn -45          0.1740   0.0000
head turn +45          0.1740   0.0000
head turn -90          0.2008   0.0000
head turn +90          0.2008   0.0000
head down 25           0.0000   0.0000
head up 25             0.0660   0.0000
both arms raised       0.0000   0.0000
right arm point        0.0000   0.0000
Rear edge below head-local z=-0.60: -0.9842 -> -0.7991 stud (head-local Y)
```

This is a vertex/pose sample, not a continuous sweep or triangle-intersection proof. The satchel and simultaneous extreme poses were not included. The side-profile improvement is geometric, not visually verified; the lead should inspect the neutral side and a wide head turn in the turnaround, including the nape blend. No renders, GPU work, frame output or artistic approval in this workstream.

## Test results

- `python -m unittest discover tests -p test_phase_1b_aim.py`: `Ran 7 tests in 0.202s` / `OK`.
- `python -m unittest discover tests`: final run `Ran 29 tests in 16.966s` / `OK` (existing `ResourceWarning`s). An earlier run observed a transient integration error in the concurrently edited runner's legacy mock interface; it was absent in the final run.
- `python -B tools/check_hair_clearance.py`: exited 0, measured `0.0000` stud in all ten poses as printed above (threshold `0.02`).
- `python make_video.py check blackboard_s02`: `64 problem(s)` (shot occlusion, framing and board readability). Repeating the same check with the pre-change `act.py`/`persona.py` loaded from Git in memory returned `64 problem(s)` and an identical report. No camera or plan edits attempted.
