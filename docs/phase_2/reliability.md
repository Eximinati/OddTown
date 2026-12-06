# Reliability evidence: locks, interruption, cache (2026-12-04)

Rerunnable: `python tools/reliability_demo.py` (scenarios A-F, about 35 min here) and `python tools/reliability_demo.py --resume-test`
(D2, about 10 min). Raw numbers: `docs/phase_2/reliability_evidence.json`.
Test clip: the first two beats of `blackboard_1b` (9.45 s, 2 segments of about 114 frames), drawn at 180x320 and 2 samples with
Blender 3.6 on the HD 4600, diagnostic mode, `render_jobs` 1. The renderer code was frozen first (any edit to
`blender_render.py`, `sets*.py`, `fx.py` or `blender/*.py` invalidates every cache on purpose). The throwaway clip folder was
deleted afterwards. Everything below is what the program itself printed or what was measured, not what the demo expected.

**Run on the code at commit `4a92507`.** Later commits changed `fx.py`, `blender/props.py` and `audio_tools/mix.py` (clock hold, model gate, sfx names), which by design invalidates every cache; the demo was not repeated on that final code, so the numbers show the mechanisms, not the final commit. The commercial and clock paths of the final code were checked separately by tests and by a real commercial still.

## Two real processes, one clip (C)

While one `story_render.py` was drawing segment 1, a second real process was started on the same clip.
It was refused after **0.4 s** with:
`.job.lock is held by PID 11376 running story_render.py _rel_demo for 10 s. Wait for that job to finish, then rerun.`
The first process was still running afterwards. (Unit tests of the locking code, including two real processes, a killed supervisor
that must stop its Blender child, and a lock file that is only metadata, are in `tests/test_phase_1b_infra.py::JobLockTests`
and pass; this demo is the end-to-end version on the real command.)

## Interruption (D, D2)

* D: the first process (a forced redraw of segment 1) was killed with `taskkill /T /F` (process and Blender child) after it had written
  its first frames. The clip lock was free again immediately; the next ordinary run finished in 18.4 s (both segments still
  cached, because the forced redraw writes to a scratch folder and the old frames stayed valid). The visual post steps (grade, captions, video,
  encode) re-ran: by design, starting any redraw clears them, because frames are about to change.
* D2: a changed plan (segment 1 must be redrawn) was killed 70 s into the redraw with **15 frames** already written. The rerun
  said `segment 1 will re-render`, finished in 431 s, against 475 s for a complete redraw of the same segment (measured in an
  earlier run). That 44 s saving is consistent with only the missing frames being drawn; I did not log which frames Blender drew (the clip
  is deleted). **Resumed frames are pixel-identical to fresh renders**: frame 8 (written by the killed process), frame 25 and
  frame 73 (written by the resumed process) differ from a freshly drawn still of the same frame by a mean absolute difference of
  **0.000** out of 255. Two fresh stills of the same frame also differ by 0.000: rendering here is deterministic, but PNG *file bytes*
  of identical pictures can differ, so frames are compared by decoded pixels (an earlier byte-hash comparison reported a false
  mismatch; the script now hashes pixels).
* Not demonstrated end to end here: the machine losing power, or a truncated PNG (the cache checks PNG headers and trailers and
  redraws such frames, covered by unit tests, not forced in this demo).

## Selective regeneration (A, B, E, F)

| step | what changed | what the program redrew | time |
|---|---|---|---|
| A | nothing cached | segment 0 and 1, all post steps | 968.5 s |
| B | nothing | **nothing**: both segments and all five post steps cached, Blender not started | 8.9 s |
| E | one shot's camera angle in beat 1 | `--list-changes` predicted, and the run did, exactly: segment 1 redrawn, **segment 0 cached** (frames not touched), audio mix cached, grade/captions/video/encode rerun | 472 s |
| F1 | music level (`--only-post --music-db 17`) | no segment, no picture step; **audio mix and encode only** | 11.8 s |
| F2 | caption style (`--only-post --captions phrase`) | no segment; captions, video, encode; audio mix cached | 17.8 s |

In F the 3D frames of both segments were byte-identical before and after.
The prediction (`--list-changes`) and the actual redraw agreed in E; `--list-changes` writes nothing (a bug that rewrote
`subtitles.srt` in a dry run was found by the Codex review and fixed).
What a cached segment depends on: the baked plan, render options (resolution, samples, quality, mode, Blender build),
the renderer sources, the character and set records and their assets, the 3D fonts. What the audio and caption steps depend on is
separate, so changing narration, music, sound effects, captions or grade never touches the 3D frames.

## Known gaps

* Closed gaps from `codex_review.md`: `bounce/core/segcache.py` now stores and verifies per-frame SHA-256 `frame_digests` in `cache_key.json` (commercial mode refuses digestless or tampered frames), and the legacy standalone `bounce/run.py` path refuses commercial renders and `/oddtown` partial/resume runs (directing users to `make_video.py` / `story_render.py`).
* One clip at a time per machine: the GPU lock deliberately serialises Blender jobs; a second clip waits or is refused, never runs in parallel.
* The demo is small (about 230 frames). A 1440-frame short has more chances to meet a driver reset; `docs/phase_2/render_profiles.md`
  keeps the stop conditions.
