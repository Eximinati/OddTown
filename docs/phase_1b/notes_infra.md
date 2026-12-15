# Phase 1B: render locks and selective regeneration

## What changed

- `bounce/core/joblock.py` uses Windows byte-range locks or POSIX `flock`. The file is permanent; its OS lock is not. A holder publishes its PID, process creation identity, hostname, command, start time and heartbeat. Age never overrides an OS lock. A segment worker needs both leases from its actual, live parent. The independent Windows job-object test verifies that killing a supervisor also stops a managed child.
- The story holds `<clip>/.job.lock` through bake planning, rendering and post. It holds `bounce/out/.gpu.lock` once for the segment draw phase, including parallel segments when gentle mode is off. Standalone `run.py` shares the GPU lock, and takes the project lock of its output clip when writing there. Cached runs and `--only-post` do not take the GPU lock.
- `bounce/core/segcache.py` hashes exact bake bytes, render options, renderer sources/data, applicable cast and manifest records (including dependencies), and a schema version. A matching record still requires the exact PNG file set and valid headers/dimensions. New draws stay under `segs/<n>/.render-work/<key>/` until validated; a rerun of the same key draws missing or incomplete ranges. An interrupted or failed attempt is not advertised as a complete segment.
- Post has independent grade, captions, audio-mix, silent-video and final-mux keys. The uncaptioned grade output lives in `.post-cache/grade-frames/`; caption-only changes start from that output rather than changing previously captioned frames. Music-only changes rerun mix and mux, without rewriting joined PNGs or re-encoding the silent video.

## Run it

```powershell
python make_video.py status [name]
python make_video.py preview <name> --list-changes
python make_video.py final <name> --list-changes --force-segs 0,3
python make_video.py post <name> --music-db 24
```

Remove `--list-changes` from a preview/final command **only after the owner authorizes a render**. `--segs` limits actual draws, but final post is blocked if any unselected segment still needs updating. `--only-post` uses the saved segment render settings and requires verified, current segment caches; a pre-cache clip needs one authorized render first. `segcache.explain(clip, index)` compares on-disk bake/dependency inputs against the record; the CLI supplies freshly planned inputs to report unbaked plan changes as well.

## Verification (Windows, Python 3.14.7)

`python -m unittest discover tests` (existing resource warnings omitted):

```text
----------------------------------------------------------------------
Ran 29 tests in 15.407s
OK
```

`python -m unittest discover tests -p test_phase_1b_infra.py -v`: `Ran 7 tests in 2.671s` / `OK`. The tests use real Python processes for exclusion, stale metadata, delegation and Windows child cleanup; the media integration test uses synthetic PNGs and mocked media subprocesses. It verifies both no-op post and that a music-byte change only calls mix/mux and leaves joined frame timestamps unchanged.

```text
> python make_video.py status
GPU: free
No clip jobs running.
> python make_video.py status blackboard_s02
GPU: free
Clip blackboard_s02: free

> python bounce/tools/story_render.py bounce/clips/blackboard_s02 --list-changes
segment 0 will re-render: missing or invalid cache record (key 4cbb319b)
segment 1 will re-render: missing or invalid cache record (key 4c61c1cb)
segment 2 will re-render: missing or invalid cache record (key 0f5fef2f)
segment 3 will re-render: missing or invalid cache record (key 19143940)
segment 4 will re-render: missing or invalid cache record (key 53256e5a)
segment 5 will re-render: missing or invalid cache record (key 43a4002c)
segment 6 will re-render: missing or invalid cache record (key 13fbb870)
post grade: will run (key 68126ea3)
post captions: will run (key 9f46f8bf)
post audio-mix: will run (key 78dbcccf)
post video: will run (key 84fae80d)
post encode: will run (key 63369e45)
Dry-run exit: 0; clip file metadata changes: 0
```

The metadata comparison checked every clip file's path, length and last-write time. `python make_video.py check blackboard_s02` reported **64 problem(s)** (occlusion, board visibility and framing). That clip does not pass staging QA; no staging files were changed in this workstream.

## Open items and limits

- **Voice is not yet a lock participant.** The allowed `make_video.py` scope excludes the `voice`/`dub` write paths. The lead should wrap those writes with the same `<clip>/.job.lock` before running voice and render sessions concurrently.
- No Blender or GPU execution, real FFmpeg post/encode, visual QA, or frame-byte comparison was performed. Actual resume pixels, GPU behavior and delivery quality remain unverified. Windows cannot run Python cleanup on `TerminateProcess`; hard termination only has the OS cleanup guarantees, not the friendly stop message. The legacy standalone explicit `BOUNCE_RESUME` path retains the old Blender completion-stamp behavior; story caches never trust that stamp. POSIX hard-kill descendant containment was not verified.
- PNG checks detect missing frames, wrong dimensions and damaged headers/trailers, not arbitrary pixel-stream corruption. Renderer sources and some shared assets are fingerprinted conservatively, so unrelated edits in those directories can invalidate more than one segment. The first render after this change does not trust old frames without a matching cache record.
