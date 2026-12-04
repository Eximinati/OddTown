# Independent Codex review of the Phase 1A + 1B + gate code (2026-12-04)

Reviewer: `codex exec --sandbox read-only` (Codex CLI 0.169.0) on commit `41fe5fd`. It was told not to modify files and to
verify each claim by reading code. It reported 20 findings (11 critical, 6 high, 3 medium). It also listed what it
checked and found sound: the legacy-avatar rejection in Blender, the pinned-file hash check, `music.*` digest check,
invalid mode strings raising, diagnostic exports stamped non-publishable, the encode cache rehashing `out.mp4`, OS-held
lease locks with PID/start-time checks, and the 3.6 frame-by-frame path.
Fixes are in commit `4a92507` (tests: `tests/test_commercial_gate.py::CodexReviewRegressions`,
`tests/test_phase_2_stabilization.py`). Each "fixed" item has a test that passes now; I did not run those tests against the old code to watch them fail, so
they prove the new behaviour, not that the old hole was exactly as described. I did re-read the code behind each finding
before changing it.

| # | Finding (short) | Severity | Disposition |
|---|---|---|---|
| 1 | `--only-post` reused cached settings including `mode`; a diagnostic-drawn frame set could be re-encoded and stamped cleared | critical | **fixed**: cached settings are reused only if the mode matches; otherwise the segment counts as not drawn and post stops |
| 2 | Roblox model geometry (loaded through numpy) bypassed the scene scan | critical | **fixed**: preflight checks every model id in the bake; `blender/props.py load()` refuses uncleared models in commercial mode |
| 3 | Face pictures of frames after the first were never checked | critical | **fixed**: preflight and the draw program check every face file of every frame |
| 4 | Gate hashed `vo_raw.*` but the mixer reads `vo.wav` | critical | **fixed**: `vo_attest.json` binds `vo.wav` to the raw file; two `vo_raw.*` files are an error |
| 5 | Voice sidecar is writable JSON; manifest hash was only a status marker | critical | **partly fixed**: Kokoro model and voice-pack hashes are recorded and must equal the manifest's `voice_files`. The sidecar remains an *honesty record*, not tamper-proof evidence (anyone with disk access can rewrite it). Accepted limit, see below |
| 6 | SFX / ambience samples never checked | critical | **fixed**: every file in `assets/sfx` and `assets/fonts` is checked against the manifest and the lock on each run |
| 7 | Wildcard manifest entries cleared substituted artwork; a specific restriction lost to a broad grant | critical | **fixed**: `assets/provenance_lock.json` pins sha256 of every file under a wildcard/folder entry (186 files); a restricted/blocked entry always wins |
| 8 | Caption font used without status or hash check; font cache not keyed by mode | critical | **fixed** |
| 9 | Actors merged by role name across segments; cast clearance trusted the `dependencies` list | critical | **fixed**: per-avatar set across all segments; the ids the loader really consumes (head, face, hair, outfit, accessories) are checked too |
| 10 | Segment cache stores no digest of frame bytes: a same-size PNG swapped in is accepted | critical | **open, accepted limit**: needs someone with write access to the clip's folders. Accidental mix-ups are covered by item 1 and by `mode` in the key. Recommended next step: record frame digests when a segment is saved and verify them before post |
| 11 | `voice --redo` deleted the old narration before a new one existed, without the clip lock | critical | **fixed**: new voice is made in a scratch folder and swapped in only on success; the command takes the clip lock |
| 12 | Segment key lacked the Blender build and the 3D fonts | high | **fixed** (program size+mtime, `assets/fonts` in the input scan) |
| 13 | Standalone `run.py` partial redraw can mix takes in a shared folder | high | **open**: legacy standalone path; `story_render.py` and `make_video.py` do not use it. Do not use `run.py --frames` on a finished clip |
| 14 | Gentle-resume can report success for a stale `out.mp4` (standalone path) | high | **open**: same legacy path |
| 15 | Legacy resume skips Windows Job Object containment | high | **open**: same legacy path; `gentle_gpu` is false in `settings.json` on this machine |
| 16 | `final` hard-codes 1080x1920 on the HD 4600 | high | **fixed**: `final` and `demo --final` refuse unless `--authorize-1080p` is given; new `preview --profile draft` (360x640) |
| 17 | One-turn rewinds ended at 2:07 instead of 3:07 | high | **fixed and a real on-screen bug**: the hour hand was dragged 30 degrees per turn. Both committed rewinds (room204 beat 0 and beat 16) were affected, so the existing room204 preview shows the wrong time at those two moments. Fixed in `clockmath.rewind_angles`, tested for 0-3 turns |
| 18 | `--list-changes` rewrote `subtitles.srt` | medium | **fixed** |
| 19 | Clock audit carried clock state across beats, but every beat is a fresh scene | medium | **fixed**: each beat restarts at the prop's own pose (1:50); room204 still passes because each beat sets the clock |
| 20 | Sky check treats the floor apron as one solid square; some cut-away cameras read 0 % sky | medium | **open**: the check is conservative in the common cases (all stills checked agree); a camera aimed far to the side of the room at a narrow field of view can be missed. Look at stills for unusual cameras |

## Not re-reviewed

The fixes were checked by tests and by running the code, not by a second Codex pass (cost and time). A second pass on the
diff `41fe5fd..4a92507` is recommended before the first real commercial render.
