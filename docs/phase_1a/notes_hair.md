# Phase 1A · Style 02 hairstyles

All five IDs are implemented in [style02_hair.py](../../blender/style02_hair.py). Call `build(hair_id, color_hex, collection, head_variant="H1", name="hair")` and parent each returned mesh to the head with its local transform at identity. Nora also returns the barrette. `HAIR` lists the supported heads and the headphone flags. The short crop has the only permissive headphone flag. No headphone geometry was fitted in these hair studies.

| ID | Construction | Triangles per H1 or H2 |
|---|---|---:|
| `hair-s02-kai-layered` | Lifted hand-shaped sweep with overlapping fringe lengths, two small flyaways and a spiral-sculpted cap that tapers into the nape | 24,590 |
| `hair-s02-long-layered` | Curtain fringe, asymmetric cheek pieces, a broad back fall with nested layers and a surface-seated enamel barrette | 28,878 |
| `hair-s02-teacher` | Receding temple line, low swept-back crest and vertex-painted silver bands at the temples | 17,178 |
| `hair-s02-short-textured` | Close cap with rows of small angled wedges and a crisp forehead edge | 16,994 |
| `hair-s02-side-part` | Asymmetric cap with a recessed part, branching comb lines and a shallow sweep on the tucked side | 15,342 |

Each scalp shell uses the studio head profiles and a rim that turns into the head. The locks use tapered lens sections with longitudinal relief. Hair color comes from the caller's hex in scene-linear vertex colors, with darker roots and shallow streaks. The hair token supplies the material family. Roughness is 0.66 and specular IOR level is 0.23. Geometry and surface details are original and procedural. The studio F1 neutral image is used on the study heads.

## Visual review

| Reviewed pass | Finding and revision |
|---|---|
| [Kai round 1](../../renders/phase_1a/hairstyles/kai_round_1.png) | The nape ended in a heavy edge and the crown read as separate wide strips. Raised and reshaped the hairline, reduced the fringe thickness and projected the rear tracks onto the cap. |
| [Kai round 2](../../renders/phase_1a/hairstyles/kai_round_2.png) | The projected locks gave the crown direction, but their intersections still looked ragged in profile. Smoothed the head-ring interpolation and moved most of the rear flow into the continuous sculpted cap. |
| [Kai round 3](../../renders/phase_1a/hairstyles/kai_round_3.png) | The whorl read from the top, while the frontal edge stayed too even and the central overhang cast a heavy shadow. Shaped the front rim, thinned and staggered the lifted tips, and softened the smaller flyaway. |
| [Kai round 4](../../renders/phase_1a/hairstyles/kai_round_4.png) and lineup | The wider orbit still showed a low nape and the first supporting studies had a partly buried clip, broad grey temples and a plain side-part rear. Raised Kai's nape, projected the barrette onto the finished hair, broke the temple grey into directional bands and extended the comb grooves behind the side part. |
| Pose and final review | The first rigid Nora fall intersected the torso on both diagonals. Shortened the far face-framing piece, moved the tapered rear lengths back and refined the nape underlayer until all three tested poses passed the torso intersection check. Widened the pose framing to keep the swung-out ends in view. |

The comparison shows less concentrated gloss and a more directional silhouette on Kai. The fine grooves become subtle at phone scale, and a couple of seams remain apparent where the upper sweep overlaps the temple. Nora's long fall stands away from the back to clear the torso and moves as a rigid mass with the head. The pose check covers the bare torso box at neutral, −25° yaw / −18° pitch / −7° roll and +25° yaw / +18° pitch / +8° roll, with clearance against the eventual outfit and backpacks still open. Artistic approval is pending.

## Reproduce and verify

Run from the repo root in PowerShell.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
$study = (Resolve-Path 'tools/render_hair_studies.py').Path
& $blender -b --factory-startup --python-exit-code 1 --python $study -- test
& $blender -b --factory-startup --python-exit-code 1 --python $study -- full
python -B tools/render_hair_studies.py full --sheets
```

Blender 5.3.0 EEVEE ran all ten H1/H2 builds and raised `ValueError` on an unknown ID. The test verifies the object transform and collection contract, the triangle budget, frontal clearance against the original head mesh, sampled upper scalp coverage and Nora's clearance against the torso box. Nora's lowest vertex is at head-local Z = −1.72. Art-direction token validation reported zero problems.

The sheets use AgX with None, 0 EV, gamma 1, a soft area key and a weaker area fill. The legacy and new builds use the same H1/F1 pose, orthographic camera, base hair hex, lighting and exposure. The old material retains the original roughness and specular values. Nora's study uses wider framing for the long fall.

- [Five-style lineup](../../renders/phase_1a/hairstyles/lineup.png)
- [Kai eight-angle turnaround](../../renders/phase_1a/hairstyles/kai_turnaround.png)
- [Matched legacy comparison](../../renders/phase_1a/hairstyles/before_after.png)
- [Kai H2 fit](../../renders/phase_1a/hairstyles/kai_h2_fit.png)
- [Kai and Nora head tilt and turn](../../renders/phase_1a/hairstyles/head_tilt_turn.png)

## Lead revision after integration (2026-12-03)

On the assembled character Nora's fall read as a detached ponytail in profile. The lead added side drape and back
corner locks to `hair-s02-long-layered`, thickened the back fall and pulled the lowest rear vertices toward the head.
Pose check limits changed in `tools/render_hair_studies.py`: pitch -12/+10, roll -7/+6.

**Known limit:** hair tips graze the shoulders by up to 0.18 stud on turn-right with look-up. The triangle counts
and the "passed all three poses" statement above describe the version before this revision.

