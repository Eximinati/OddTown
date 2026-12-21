"""The one commercial gate every commercial render passes, whatever the entry point or renderer (Phase 3B review fix).

Entry points that can produce commercial output, and where they call this module:
    make_video.py final          -> bounce/tools/story_render.py main (quality final = commercial mode)
    make_video.py post           -> story_render.py main --only-post (commercial when the frames were)
    story_render.py <clip> --mode commercial | --quality final   (direct CLI)
    renderer_choice.backend(final=True) for Three.js            (threejs_final.static_problems -> character_problems)
    bounce/run.py standalone      refuses commercial mode outright (only story_render's children draw commercial frames)

Each commercial run must pass, in this order:
    1. project approvals   the clip is a /oddtown project (bounce/clips/<name>/project.json) whose look, audio and final
                           approvals are the user's own words and still match the files (tools/oddtown.py final_gate)
    2. character approval  every cast member is a studio original whose identity record has status "production-approved"
                           AND an owner approval block (the user's quoted words and the date) - never written by code
    3. assets, voice, music provenance.preflight: every asset, face picture, set, voice and music file cleared in
                           assets/manifest.json
Renderer-specific checks (Three.js export provenance, calibration, frame integrity) stay in threejs_final.py and run on top.
Diagnostic mode never blocks; it only reports.
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import provenance  # noqa: E402
import styles  # noqa: E402

APPROVED_CHARACTER_STATUSES = ("production-approved",)


def approval_block_problem(rec):
    """A production-approved record must say who approved it and with which words. None = acceptable."""
    a = rec.get("approval")
    if not isinstance(a, dict):
        return "its status says approved but it has no owner approval block (approval.user_said, approval.date)"
    said = str(a.get("user_said") or "").strip()
    if len(said) < 2 or not a.get("date"):
        return "its approval block lacks the owner's quoted words or the date"
    sys.path.insert(0, str(ROOT / "tools"))
    import oddtown
    why = oddtown.approval_words_problem(said)
    if why:
        return "its recorded approval words do not read as a yes (%s)" % why
    return None


def character_problems(avatars, man=None, root=ROOT):
    """2 + the provenance of each record and its dependencies (provenance.check_actor). Any renderer."""
    man = man or provenance.Manifest()
    out = []
    for avatar in sorted(set(avatars)):
        parsed = styles.parse(avatar)
        if not parsed:
            out.append("character %s: legacy Roblox-origin avatars are never commercial" % avatar)
            continue
        path = Path(styles.record_path(avatar, str(root)))
        try:
            rec = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            out.append("character %s: no readable identity record" % avatar)
            continue
        if rec.get("status") not in APPROVED_CHARACTER_STATUSES:
            out.append("character %s is %r, not approved by the owner for production" % (avatar, rec.get("status")))
        else:
            why = approval_block_problem(rec)
            if why:
                out.append("character %s: %s" % (avatar, why))
        why = provenance.check_actor(man, avatar)
        if why:
            out.append(why)
    return out


def project_problems(clip, post_final=False, clips_dir=None):
    """1. The clip must be a /oddtown project with valid user approvals (the old project-less workflow is diagnostic only)."""
    clip = Path(clip).resolve()
    clips_dir = Path(clips_dir or ROOT / "bounce" / "clips").resolve()
    if not (clip / "project.json").is_file():
        return ["%s has no /oddtown project record (project.json), so no user approvals can be checked; commercial "
                "output needs `oddtown.py project new` and the user's look, audio and final approvals" % clip.name]
    try:
        meta = json.loads((clip / "project.json").read_text(encoding="utf-8"))
    except ValueError:
        return ["%s/project.json is not readable JSON" % clip.name]
    if meta.get("benchmark") or meta.get("publishable") is False:
        return ["%s is marked benchmark/not publishable in project.json" % clip.name]
    if clip.parent != clips_dir:
        return ["%s is not under bounce/clips, where approvals are recorded" % clip]
    sys.path.insert(0, str(ROOT / "tools"))
    import oddtown
    try:
        return list(oddtown.final_gate(clip.name, post_final=post_final))
    except SystemExit as e:                                   # a malformed record stops here with its reason
        return [str(e)]


def cast_of(bakes):
    avatars = set()
    for b in bakes:
        d = json.loads(b) if isinstance(b, (str, bytes)) else b
        avatars.update((d.get("actors") or {}).values())
    return avatars


def report(clip, bakes, mode, need_audio=True, post_final=False, man=None, root=ROOT, clips_dir=None):
    """-> provenance.Report. Commercial mode adds project and character approvals to the asset/voice/music preflight."""
    man = man or provenance.Manifest()
    rep = provenance.preflight(clip, bakes, mode, need_audio=need_audio, man=man)
    if mode == provenance.COMMERCIAL:
        extra = ["project: " + p for p in project_problems(clip, post_final=post_final, clips_dir=clips_dir)]
        seen = set(rep.problems)
        for p in character_problems(cast_of(bakes), man=man, root=root):
            if not any(p in q for q in seen):                 # check_actor problems already reported by preflight
                extra.append("character: " + p)
        rep.problems = extra + rep.problems
    return rep


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="Run the full commercial gate for a clip's baked segments (no rendering)")
    ap.add_argument("clip")
    ap.add_argument("--post-final", action="store_true")
    a = ap.parse_args(argv)
    clip = Path(a.clip)
    bakes = [p.read_text(encoding="utf-8") for p in sorted((clip / "segs").glob("*/bake.json"))]
    rep = report(clip, bakes, provenance.COMMERCIAL, post_final=a.post_final)
    print(rep.text())
    return 0 if rep.ok else 1


if __name__ == "__main__":
    sys.exit(main())
