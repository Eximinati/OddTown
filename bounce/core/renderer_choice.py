"""Which renderer a video is for, read strictly (production/RULES.md R9). Pure Python, shared by make_video.py,
bounce/tools/story_render.py and bounce/run.py, so no entry point can quietly draw a Three.js video with Blender.

A project's renderer lives in project.json and/or plan.json as "renderer": "blender" | "threejs".
Neither file saying anything = Blender (every video made before Phase 1A). Anything else stops with a reason:
a file that does not parse, a renderer value that is not one of the two names, or the two files disagreeing.
"""
import json
import os

RENDERERS = ("blender", "threejs")
FILES = ("project.json", "plan.json")


class RendererError(ValueError):
    pass


def project_renderer(clip_dir):
    """-> (renderer, source). Raises RendererError when the metadata is malformed or conflicting."""
    found = {}
    for fname in FILES:
        path = os.path.join(str(clip_dir), fname)
        if not os.path.isfile(path):
            continue
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError) as e:
            raise RendererError("%s cannot be read (%s), so the video's renderer is unknown: fix the file before "
                                "drawing anything" % (fname, e)) from None
        if not isinstance(data, dict):
            raise RendererError("%s is not a JSON object, so the video's renderer is unknown" % fname)
        value = data.get("renderer")
        if value is None:
            continue
        if not isinstance(value, str) or value.strip().lower() not in RENDERERS:
            raise RendererError("%s \"renderer\" is %r: it must be \"blender\" or \"threejs\"." % (fname, value))
        found[fname] = value.strip().lower()
    if len(set(found.values())) > 1:
        raise RendererError("project.json says renderer %r but plan.json says %r: ask the user which renderer this "
                            "video is for and make both files agree" % (found["project.json"], found["plan.json"]))
    if found:
        fname, value = next(iter(found.items()))
        return value, fname
    return "blender", "default (neither project.json nor plan.json names a renderer)"


def require_blender(clip_dir, name=None, *, reference=False, final=False):
    """Stop unless Blender may draw this video. A Three.js video gets Blender frames only as a reference preview the
    user asked for (--blender-reference), never as a final. Three.js itself is not implemented yet."""
    renderer, _ = project_renderer(clip_dir)
    name = name or os.path.basename(os.path.normpath(str(clip_dir)))
    if renderer == "blender":
        return "blender"
    if final:
        raise RendererError("%s is a Three.js video, and the Three.js renderer is not implemented yet. A Blender final "
                            "needs the user's decision to change the video's renderer to \"blender\" in project.json."
                            % name)
    if not reference:
        raise RendererError("%s is a Three.js video, and the Three.js renderer is not implemented yet, so nothing was "
                            "drawn. Only when the user asks for a Blender reference preview: python make_video.py "
                            "preview %s --blender-reference" % (name, name))
    return "blender-reference"


THREEJS_FINAL_BLOCKED = ("%s is a Three.js video. Three.js finals stay blocked until all its commercial safeguards pass "
                         "(bounce/core/threejs_final.py, docs/RENDERER_MATRIX.md). Nothing was drawn. Not yet:\n  - %s")


def backend(clip_dir, name=None, *, reference=False, final=False):
    """Which program draws this video: "blender", "threejs" or "blender-reference" (a Blender preview of a Three.js video
    that the user asked for). Never a silent switch: bad metadata, a reference ask on a Blender video, and a Three.js
    final stop with a reason."""
    renderer, _ = project_renderer(clip_dir)
    name = name or os.path.basename(os.path.normpath(str(clip_dir)))
    if reference:
        if renderer != "threejs":
            raise RendererError("--blender-reference is only for a Three.js video; %s is drawn by Blender already" % name)
        if final:
            raise RendererError("%s is a Three.js video: a Blender final needs the user's decision to change the video's "
                                "renderer to \"blender\" in project.json." % name)
        return "blender-reference"
    if renderer == "blender":
        return "blender"
    if final:
        import sys
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import threejs_final                              # Phase 3A: finals open only when every safeguard passes
        problems = threejs_final.static_problems(clip_dir)
        if problems:
            raise RendererError(THREEJS_FINAL_BLOCKED % (name, "\n  - ".join(problems[:12])))
    return "threejs"
