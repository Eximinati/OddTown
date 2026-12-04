# Over-bright effects, clock hands, sky and cut-away (2026-12-04)

Evidence images: `renders/phase_2/diagnostics/fx_before_after.jpg` (top row = Phase 1B code, bottom row = now; same
frames, same Blender 3.6, same bake), `clock2.jpg`, `sky.jpg`, `ext.jpg`, `mug_before.jpg`.
Stills of corrected shots: `renders/phase_2/stills/`.

## 1. Over-bright mug effect (and the white clock wall)

| | before | after |
|---|---|---|
| glow disc emission (`GLOW_STRENGTH`) | 3.0 | 1.1 |
| shockwave ring peak (`RING_PEAK`) | 6.0 | 2.5 |
| `appear_burst` glow | full intensity | x 0.6 |
| `time_reset` glow | full intensity | x 0.7 |
| `time_reset` flash light (`TIME_RESET_PEAK`) | 700 W, 2 units from the wall | 45 W |

Cause (matched test): the same beat re-rendered with only these constants changed. At 3.0 the glow disc by itself
saturates the mug and the wall behind it (mug and wall both clip to white in the top-left frame); the 700 W flash put
a white wall behind the clock in beat 8. At the new values the mug keeps its handle, its stripe and the coffee, the
sparkles stay, and the clock face is readable. The look is a judgement; values are named constants at the top of
`bounce/render/fx.py`, and each effect still takes `intensity` per use.
Not tested: whether Blender 5.3 Cycles shows the same blow-out (only the 3.6 EEVEE path was compared).

## 2. Clock hands: mirrored (a real bug)

The clock hangs on a wall facing +Y. The viewer sees it from the front, so the viewer's right is world -X. The hand
tip for `rotation_euler.y = r` is at `(sin r, cos r)` in (x, z), which sweeps counter-clockwise on screen.
The Phase 1B code set `rotation_euler.y = +angle`, so every clock ran backwards: 3:06 displayed as 8:54, and the
effect "the chalk wrote back at 3:06" would have shown the wrong time. 6:00 and 12:00 hide it (symmetric), which is
why earlier stills looked right.

Fix: `bounce/render/clockmath.py` (`blender_y_deg(a) = -a`, pure Python, unit-tested) used at both places in `fx.py`.
Tests (`tests/test_phase_2_stabilization.py`):
* the hour hand at H:00 points at the numeral drawn on the dial (all 12 hours, using the dial's own numeral formula);
* seven asymmetric times (3:00, 9:00, 3:07, 3:06, 12:15, 5:40, 10:10) read back correctly through the same maths;
* **positive control**: the old `+angle` rotation reads 3:06 as 8:54 (the test passes only because the old bug is detected);
* `fx.py` may not contain the old assignment.

## 3. Does the clock agree with the narration? (new audit)

`bounce/tools/clock_audit.py`, run by `make_video.py check` as `CLOCK:` lines: for every clock time the narration
says ("three oh six"), what the clock event shows at that word, including a rewind that starts after the word.
On `room204_loop` the only two mismatches were hypothetical statements ("if it had been three oh nine ...") where the
clock correctly shows something else; they are listed in the plan as `clock_waivers` with a reason and the narrated-word
index. A waiver without a reason, or for a word that is not a clock time, is itself an error (tests).

## 4. Camera cut-away and sky

The classroom is a cut-away: no outside walls. A camera outside it is fine if it sees only the room. The old check
flagged any outside camera (two false alarms in the benchmark) and missed a real case: beat 0 at 0.9-2.1 s showed 35-37 %
sky and void over the cut-away (`sky.jpg`, `ext.jpg`).
New `cine.sky_fraction`: rays through the frame; a ray is sky if it misses the room box (ceiling counts as ceiling)
and the 40-stud ground apron. Threshold 3 %. Tests include three negative controls (inside camera 0 %; outside camera
across the room < 3 %; looking away sees sky) and the old plan as a positive control.
