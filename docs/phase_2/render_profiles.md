# Render profiles for the Intel HD 4600 + Blender 3.6 (prepared 2026-12-04)

Hardware: i7-4790, about 16 GB RAM, Intel HD Graphics 4600 (1 GB shared). Blender 3.6.23 legacy EEVEE (`settings.json -> blender`),
24 fps, `render_jobs` 1, `gentle_gpu` false. The RX 590 is not used and not investigated. 5.3 stays out (EEVEE crashes here;
5.3 Cycles CPU is about 28 s per 540x960 frame, a diagnostic tool only).

| profile | resolution | samples | command | status |
|---|---|---|---|---|
| draft | 360x640 | 4 | `python make_video.py preview <clip> --profile draft` | prepared; the demo used 180x320 / 2 samples |
| preview | 540x960 | 8 | `python make_video.py preview <clip>` | verified (Phase 1B previews) |
| final | 1080x1920 | 24 | `python make_video.py final <clip> --authorize-1080p` | **not qualified**: never drawn or timed on this hardware; refuses without the flag |

Add `--mode commercial` to see exactly what will ship (3D text and captions use only the bundled Montserrat/Fredoka; the default
diagnostic mode for previews may use Windows fonts). `final` is commercial by default.

**Update 2026-12-17:** 1080x1920 has now been drawn and timed here: about 8-12 s per frame (2 videos, 2,833 frames), and previews about 2-4 s per
frame (12 videos, 9,005 frames). Details: `docs/reports/2026-12-17-assets-render-time-and-story-flow.md`. `tools/oddtown.py estimate` measures
this itself. The older notes below are kept as they were written.

## What was measured (this session, same machine)

| run | frames | wall time | per frame |
|---|---|---|---|
| cold draw of 2 beats, 180x320, 2 samples (A) | 228 | 968 s including 2 Blender starts and all post steps | about 4.2 s |
| redraw of one 114-frame beat (E) | 114 | 472 s including post | about 4.1 s |
| one still (any beat, 360x640, 8 samples) | 1 | about 25 s | start-up and shader compile dominate |
| everything cached (B) | 0 | 8.9 s | Blender not started |
| change only music level (F) | 0 | 11.8 s | audio mix and encode only |
| change only captions (F) | 0 | 17.8 s | captions, video, encode |

Reading: on this machine the cost per frame is nearly **independent of resolution** (about 4 s even at 180x320, against about 3 s
at 540x960 in the Phase 1B notes, which I could not reproduce exactly: the scene has 2000+ objects and the time goes to scene updates
and per-frame overhead). So a draft saves little time; its value is smaller files and quicker contact sheets. Plan on about 4 s per
frame at any size until a 540x960 run on the current code confirms the older 3 s.

| clip | frames | estimate at about 3-4 s per frame |
|---|---|---|
| 30 s benchmark (`blackboard_1b`) | 720 | 36-48 min |
| 55 s Room 204 (`room204_loop`) | 1320 | 66-88 min |
| both previews redrawn (what the fixes need to show) | 2040 | about 1.7-2.3 h |
| a 60 s short | 1440 | 72-96 min |
| 75 s to 3 min | 1800-4320 | 1.5-4.8 h |
| long-form 5-10 min | 7200+ | 8-16 h or more: plan as many resumable sessions |

1080x1920 is unmeasured. It has about 4x the pixels of 540x960 and 24 samples; do one authorised single-frame test first (stop
condition: more than 60 s per frame, any driver reset, or memory pressure), then decide. Never mix Blender versions in one video.

## Corrected render configuration for the future redraw (not run)

* Why: the two existing previews were drawn before the board light, the clock direction and rewind-end fixes, the lowered effect
  intensities and the sky and prop-occlusion checks. They show a near-black board in dim scenes, a mirrored clock (and 2:07 at two
  rewind moments) and over-bright mug/clock effects.
* How: `python make_video.py preview blackboard_1b --list-changes` (every segment will say why it is redrawn: renderer files changed),
  then one command per clip: `python make_video.py preview blackboard_1b --mode commercial`. The clip lock and the segment cache
  make it safe to stop and resume (`reliability.md`).
* Needs: the user's go-ahead for a roughly 2 hour job, and for room204 a cleared voice if the result is meant to be a commercial export.
  A diagnostic-mode redraw is fine for judging the look.

## Safety limits (carried forward)

One Blender job at a time (`render_jobs` 1, the GPU lock); no unattended long job without the user's authorisation of resolution,
frames, quality, load, risk and stop conditions; stop at the first driver reset or crash. Do not run `run.py --frames` on a finished clip.
