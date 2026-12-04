"""Commercial-production gate: nothing reaches a commercial render unless assets/manifest.json says it is cleared.

Two modes (stamped on every output and part of every cache key):

    commercial   enforcing. Any avatar, file, font, voice or music that is unknown, restricted or not cleared stops the job.
    diagnostic   nothing is blocked, the report is printed, and the output is stamped "not publishable". Use it for the
                 legacy Roblox-origin avatars, Edge-TTS previews, benchmarks and any work that is never published.

Pure Python (no bpy). Used in three places so a bypass in one is caught by the next:
    1. preflight()        story_render.py / make_video.py, before any Blender job starts (and before post-processing)
    2. check_blender()    blender_render.py, after the scene is built: every image / font / sound the scene really loaded
    3. font_paths()       sets_school.text and tools/post.py: system fonts are not used in commercial mode

What counts as "cleared": a manifest entry whose commercial_usage_status is in CLEARED, whose files are really on disk
(not "pending-download"), and, if file_hash is "sha256:<hex>", whose bytes still match.  Source code under bounce/,
blender/, tools/, audio_tools/ and docs/ is the engine itself (MIT upstream + original) and needs no entry; every
other file does.  Procedural geometry built by that code is covered by the engine entries.
Known limits: see docs/phase_2/commercial_gate.md.
"""
import fnmatch
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "assets" / "manifest.json"
COMMERCIAL, DIAGNOSTIC = "commercial", "diagnostic"
CLEARED = {"cleared-original", "cleared-mit", "cleared-cc0", "cleared-ofl", "cleared-cc0-verified-source",
           "cleared-royalty-free-no-resale", "cleared-apache-2.0"}
CODE_DIRS = ("bounce/", "blender/", "tools/", "audio_tools/", "docs/", "tests/")
CODE_SUFFIX = {".py", ".md", ".txt"}
PENDING_HASHES = ("pending-download", "pending", "")


def mode_from_env():
    value = os.environ.get("ODDTOWN_MODE", DIAGNOSTIC).strip().lower()
    if value not in (COMMERCIAL, DIAGNOSTIC):
        raise ValueError("ODDTOWN_MODE must be 'commercial' or 'diagnostic', not %r" % value)
    return value


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


class Manifest:
    def __init__(self, path=MANIFEST, root=ROOT):
        self.root = Path(root)
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        self.entries = data["assets"]
        self.by_id = {e["asset_id"]: e for e in self.entries}

    def rel(self, path):
        try:
            return Path(path).resolve().relative_to(self.root).as_posix()
        except ValueError:
            return None

    def find(self, rel):
        """Every entry that claims this repo-relative path."""
        hits = []
        for e in self.entries:
            patterns = [e.get("local_path", "")] + list(e.get("covers", []))
            for p in patterns:
                if not p:
                    continue
                if rel == p or (p.endswith("/") and rel.startswith(p)) or fnmatch.fnmatch(rel, p):
                    hits.append(e)
                    break
        return hits

    def usable(self, entry):
        return entry.get("commercial_usage_status") in CLEARED and str(entry.get("file_hash", "")) not in PENDING_HASHES

    def by_hash(self, digest):
        return [e for e in self.entries if e.get("file_hash") == "sha256:" + digest]


def check_path(man, path, extra_ok=()):
    """-> None when the file may be used commercially, else a reason string."""
    p = Path(path)
    rel = man.rel(p)
    if any(str(p).replace("\\", "/").startswith(str(x).replace("\\", "/")) for x in extra_ok if x):
        return None
    if rel is None:
        return "%s is outside the project (a system or personal file: no licence record)" % p
    if rel.startswith(CODE_DIRS) and (p.suffix.lower() in CODE_SUFFIX or rel.endswith(".json")):
        return None
    if p.suffix.lower() in (".py", ".pyc"):
        return None
    hits = man.find(rel)
    if not hits:
        return "%s has no entry in assets/manifest.json" % rel
    good = [e for e in hits if man.usable(e)]
    if not good:
        e = hits[0]
        if e.get("commercial_usage_status") in CLEARED:
            return "%s: %s is cleared on paper but has no verified file hash yet (%s)" % (rel, e["asset_id"], e.get("file_hash"))
        return "%s is %s (%s)" % (rel, e.get("commercial_usage_status"), e["asset_id"])
    for e in good:
        h = str(e.get("file_hash", ""))
        if h.startswith("sha256:") and p.is_file() and sha256_file(p) != h[7:]:
            return "%s changed since it was cleared (%s)" % (rel, e["asset_id"])
    return None


def check_actor(man, avatar):
    if not avatar.startswith("s02:"):
        return ("avatar %r is a legacy Roblox-origin asset (restricted-roblox-terms): only Style 02 originals (s02:<id>) "
                "may be used commercially" % avatar)
    cid = avatar[4:]
    path = man.root / "assets" / "style02" / "cast" / (cid + ".json")
    if not path.is_file():
        return "no Style 02 identity record for %r" % cid
    rec = json.loads(path.read_text(encoding="utf-8"))
    bad = []
    for dep in rec.get("dependencies", []):
        e = man.by_id.get(dep)
        if e is None:
            bad.append("%s (not in the manifest)" % dep)
        elif not man.usable(e):
            bad.append("%s (%s)" % (dep, e.get("commercial_usage_status")))
    return ("character %r depends on uncleared assets: %s" % (cid, ", ".join(bad))) if bad else None


def check_set(man, set_name):
    for e in man.entries:
        if e.get("category") == "environment" and e.get("local_path") == "bounce/render/setlib/%s.py" % set_name \
                and man.usable(e):
            return None
    return ("set %r has no cleared environment entry (cleared sets: %s)" % (
        set_name, ", ".join(sorted(os.path.basename(e["local_path"])[:-3] for e in man.entries
                                   if e.get("category") == "environment" and man.usable(e)
                                   and e.get("local_path", "").startswith("bounce/render/setlib/")))))


VOICE_PROVIDERS = {"edge": "voice-provider-edge", "kokoro": "voice-provider-kokoro",
                   "elevenlabs": "voice-provider-elevenlabs"}


def check_voice(man, clip):
    """The narration must come with audio/voice_provenance.json (written by make_voice) naming a cleared provider and
    the exact bytes of the voice file."""
    audio = Path(clip) / "audio"
    raw = sorted(audio.glob("vo_raw.*"))
    if not raw:
        return "no narration file (audio/vo_raw.*)"
    side = audio / "voice_provenance.json"
    if not side.is_file():
        return "narration has no voice_provenance.json (who made this voice, under which terms, is unknown)"
    rec = json.loads(side.read_text(encoding="utf-8"))
    if sha256_file(raw[0]) != rec.get("sha256"):
        return "narration file changed after voice_provenance.json was written"
    entry = man.by_id.get(VOICE_PROVIDERS.get(rec.get("provider"), "-"))
    if entry is None:
        return "voice provider %r has no manifest entry" % rec.get("provider")
    if not man.usable(entry):
        return "voice provider %r is %s: %s" % (rec.get("provider"), entry.get("commercial_usage_status"),
                                               entry.get("license_evidence"))
    return None


def check_music(man, clip):
    for f in sorted((Path(clip) / "audio").glob("music.*")):
        hits = man.by_hash(sha256_file(f))
        if not hits or not man.usable(hits[0]):
            return "audio/%s is not recorded as cleared (add a manifest entry with file_hash sha256:%s)" % (
                f.name, sha256_file(f)[:12] + "...")
    return None


class Report:
    def __init__(self, mode):
        self.mode, self.problems = mode, []

    def add(self, what, msg):
        if msg:
            self.problems.append("%s: %s" % (what, msg))

    @property
    def ok(self):
        return not self.problems

    def text(self):
        head = "PROVENANCE (%s mode): %s" % (self.mode, "all assets cleared" if self.ok else
                                              "%d problem(s)" % len(self.problems))
        return "\n".join([head] + ["  - " + p for p in self.problems])

    def enforce(self):
        """commercial: stop the job. diagnostic: never block."""
        if self.mode == COMMERCIAL and not self.ok:
            raise RuntimeError("Commercial gate: this video cannot be rendered for publishing.\n" + self.text() +
                               "\nUse --mode diagnostic for work that will never be published.")


def preflight(clip, bakes, mode, need_audio=True, man=None):
    """bakes: iterable of bake.json texts/dicts for every segment."""
    man = man or Manifest()
    rep = Report(mode)
    actors, sets = {}, set()
    for b in bakes:
        d = json.loads(b) if isinstance(b, (str, bytes)) else b
        actors.update(d.get("actors", {}))
        sets.add(d.get("set", "baseplate"))
    for name, avatar in sorted(actors.items()):
        rep.add("actor " + name, check_actor(man, avatar))
    for s in sorted(sets):
        rep.add("set", check_set(man, s))
    if need_audio:
        rep.add("voice", check_voice(man, clip))
        rep.add("music", check_music(man, clip))
    return rep


def font_paths(candidates, mode):
    """Commercial mode only uses fonts that are inside assets/fonts (cleared-ofl); system fonts are dropped."""
    if mode != COMMERCIAL:
        return list(candidates)
    keep = [c for c in candidates if (Path(c[0]) if isinstance(c, (tuple, list)) else Path(c)).resolve().as_posix()
            .startswith((ROOT / "assets" / "fonts").as_posix())]
    if not keep:
        raise RuntimeError("Commercial gate: no cleared font available (only assets/fonts may be used)")
    return keep


def check_blender(bpy, mode, blender_dirs=()):
    """Every file the finished scene loaded. Raises in commercial mode; returns the list of problems either way."""
    man = Manifest()
    bad = []
    skip = [Path(bpy.utils.resource_path("LOCAL")).parent.as_posix()] + [str(d) for d in blender_dirs]
    for coll, kind in ((bpy.data.images, "image"), (bpy.data.fonts, "font"), (bpy.data.sounds, "sound"),
                       (bpy.data.movieclips, "clip"), (bpy.data.libraries, "linked library")):
        for d in coll:
            fp = getattr(d, "filepath", "") or ""
            if not fp or fp.startswith("<") or (kind == "image" and getattr(d, "source", "") in ("GENERATED", "VIEWER")):
                continue
            path = bpy.path.abspath(fp)
            why = check_path(man, path, extra_ok=skip)
            if why:
                bad.append("%s: %s" % (kind, why))
    if bad and mode == COMMERCIAL:
        raise RuntimeError("Commercial gate (scene check): the scene loaded uncleared files:\n  - " + "\n  - ".join(bad))
    return bad


def stamp(clip, mode, report):
    """<clip>/out.provenance.json: says whether the finished video may be published."""
    out = Path(clip) / "out.mp4"
    rec = {"mode": mode, "publishable_assets": mode == COMMERCIAL and report.ok, "problems": report.problems,
           "out_sha256": sha256_file(out) if out.is_file() else None,
           "note": "Asset clearance only. Publishing still needs the user's explicit approval."}
    (Path(clip) / "out.provenance.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    return rec


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="Report which assets of a clip are cleared for commercial use")
    ap.add_argument("clip")
    ap.add_argument("--mode", choices=(COMMERCIAL, DIAGNOSTIC), default=COMMERCIAL)
    a = ap.parse_args(argv)
    clip = Path(a.clip)
    sys.path[:0] = [str(ROOT / "bounce"), str(ROOT / "bounce" / "core"), str(ROOT / "bounce" / "tools"), str(ROOT)]
    import make_video
    import run
    story = make_video._story(str(clip))
    bakes = [run.bake_scene(story.build(i), story.FPS, i, read_only=True) for i in range(len(story.SEGMENTS))]
    rep = preflight(clip, bakes, a.mode)
    print(rep.text())
    return 0 if rep.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
