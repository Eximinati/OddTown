# OddTown audit summary (public)

This is the shareable summary of an internal technical and creative audit of OddTown (audited commit `5d0988cb`,
2026-12-19) and of the Phase 0 stabilization that followed (branch `phase0-stabilization`, 2026-12-20). The full
report, issue register and working papers are kept privately by the owner; detailed security findings are not
published here.

## Where the engine stood

OddTown is a working pipeline: story bible by an independent novelist, `plan.json`, an animated bake in Python, a
Blender render per beat, captions, a mix and an MP4, with a commercial provenance gate and a large unit-test suite.
For the new goal, original romance and romantic-fantasy Shorts (40-60 s) and 5-10 minute episodes, the audit rated
it **3 / 10 for production readiness** and found 88 issues (6 P0, 28 P1, 35 P2, 19 P3). The main themes:

1. The commercial gate blocked every clip at that commit.
2. Core romance staging (hugs that connect, hand-holding, tender expressions) was missing or not working.
3. Pacing, captions and script templates were tuned for fast comedy Shorts, not romance.
4. Thin music licensing; no romantic track; a silent "romantic -> happy" substitution.
5. High AI-context cost per video and slow per-frame rendering on the target PC.

## What Phase 0 fixed (verified by tests)

| Area | Fix |
|---|---|
| Commercial gate | Judges a clip on what it really uses, including indirect dependencies; unrelated unreviewed assets warn instead of blocking; used assets never bypass approval |
| Character approvals | One generated status table (`assets/character_status.json`) checked in tests and CI; seven Style 02 characters remain unapproved pending owner review |
| Legacy Roblox-origin avatars | Diagnostic-only, refused in preflight as well as at render time |
| Owner-supplied sounds | Kept; commercial use waits for licence evidence |
| Silent substitutions | No mood swap for missing music; unknown set names refused; missing ambience reported |
| Video length | One registry (`production/formats/lengths.json`): micro, standard, extended Shorts, long-form, legacy town format, custom |
| Narration | Never sped up unless explicitly allowed; length report in seconds and words |
| Rendering defaults | One Blender job by default; Blender version pinned per machine, unsupported versions refused |
| Setup and tests | Python 3.11+ floor, pinned `requirements.lock`, look-only setup installs nothing, verified model downloads, lazy optional imports, cross-platform path handling, CI workflow |

Test suite: 378 tests with 2 failures and 1 error before; 422 tests, 0 failures, 0 errors, 3 skipped (Blender or
Windows only) after.

## What is next (design only in Phase 0)

A recurring-character universe (character registry, relationships, timeline, indexed story context for the
novelist), a small set of romance locations built one story at a time, and Three.js as a second renderer alongside
Blender, sharing the same story, cast and timeline data. Romance staging verbs, romance pacing and licensed romantic
music are the first launch requirements.
