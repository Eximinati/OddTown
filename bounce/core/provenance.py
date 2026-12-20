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
import re
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import styles  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "assets" / "manifest.json"
LOCK = ROOT / "assets" / "provenance_lock.json"      # sha256 of every cleared file covered by a folder / wildcard entry
COMMERCIAL, DIAGNOSTIC = "commercial", "diagnostic"
CLEARED = {"cleared-original", "cleared-mit", "cleared-cc0", "cleared-ofl", "cleared-cc0-verified-source",
           "cleared-royalty-free-no-resale", "cleared-apache-2.0", "cleared-cc-by",
           "cleared-user-attested-credit"}   # the owner of this studio decided it, with credit; not a verified licence
CODE_DIRS = ("bounce/", "blender/", "tools/", "audio_tools/", "docs/", "tests/")
CODE_SUFFIX = {".py", ".md", ".txt"}
PENDING_HASHES = ("pending-download", "pending", "")
BLOCKING = ("restricted", "blocked", "candidate", "unverified")   # a specific entry with one of these beats any broad grant


_WIN_ABS = re.compile(r"^(?:[A-Za-z]:[\\/]|\\\\[^\\])")


def _foreign_absolute(path):
    """True for a Windows drive or UNC path on a POSIX machine (pathlib treats it as relative there)."""
    return os.name != "nt" and bool(_WIN_ABS.match(str(path)))


def _blocking(entry):
    return str(entry.get("commercial_usage_status", "")).startswith(BLOCKING)


def mode_from_env():
    value = os.environ.get("ODDTOWN_MODE", DIAGNOSTIC).strip().lower()
    if value not in (COMMERCIAL, DIAGNOSTIC):
        raise ValueError("ODDTOWN_MODE must be 'commercial' or 'diagnostic', not %r" % value)
    return value


TEXT_SUFFIX = {".md", ".txt", ".json"}


def sha256_file(path):
    """sha256 of the bytes; text files are hashed with LF line endings so a Windows / Git checkout does not change the digest."""
    if Path(path).suffix.lower() in TEXT_SUFFIX:
        return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


class Manifest:
    def __init__(self, path=MANIFEST, root=ROOT, lock=LOCK):
        self.root = Path(root)
        self.lock = json.loads(Path(lock).read_text(encoding="utf-8")) if Path(lock).is_file() else {}
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        self.entries = data["assets"]
        self.by_id = {e["asset_id"]: e for e in self.entries}

    def rel(self, path):
        if _foreign_absolute(path):                  # "C:/x" or a "\\\\server" share on Linux: never inside this checkout
            return None
        try:
            return Path(path).resolve().relative_to(self.root).as_posix()
        except ValueError:
            return None

    def find(self, rel, unpinned=False):
        """Every entry that claims this repo-relative path. unpinned=True also looks at generated-at-render-time patterns."""
        hits = []
        for e in self.entries:
            patterns = [e.get("local_path", "")] + list(e.get("covers", [])) + (list(e.get("covers_unpinned", [])) if unpinned else [])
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
    try:
        rp = p.resolve()
    except OSError:
        rp = p
    rel = man.rel(p)
    for x in extra_ok:
        if x and rp.is_relative_to(Path(x).resolve()):
            return None
    if rel is None:
        return "%s is outside the project (a system or personal file: no licence record)" % p
    if rel.startswith(CODE_DIRS) and (p.suffix.lower() in CODE_SUFFIX or rel.endswith(".json")):
        return None
    if p.suffix.lower() in (".py", ".pyc"):
        return None
    hits = man.find(rel, unpinned=True)
    if not hits:
        return "%s has no entry in assets/manifest.json" % rel
    if any(_blocking(e) or e.get("commercial_usage_status") == "restricted-roblox-terms" for e in hits):
        e = next(e for e in hits if _blocking(e) or e.get("commercial_usage_status") == "restricted-roblox-terms")
        return "%s is %s (%s)" % (rel, e.get("commercial_usage_status"), e["asset_id"])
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
    pinned_here = man.find(rel)                        # matched by local_path / covers (not generated-at-render-time)
    if pinned_here and not any(str(e.get("file_hash", "")).startswith("sha256:") for e in good):
        want = man.lock.get(rel)
        if want is None:
            return "%s is not in assets/provenance_lock.json (new file: review it, then run `python bounce/core/provenance.py --lock`)" % rel
        if p.is_file() and sha256_file(p) != want:
            return "%s changed since it was locked (assets/provenance_lock.json)" % rel
    return None


def under_review(man, path):
    """True when the only thing holding a character record back is that its design still waits for review."""
    stops = [e for e in man.find(man.rel(path), unpinned=True)
             if _blocking(e) or e.get("commercial_usage_status") == "restricted-roblox-terms"]
    return bool(stops) and all(e.get("commercial_usage_status") == "candidate-pending-review" for e in stops)


SHARED_DIRS = ("assets/sfx", "assets/fonts")         # read by every render (mixer, captions): always enforced
SCOPED_DIRS = ("assets/style02/posters", "assets/style02/wardrobe", "assets/style02/outfits", "assets/style02/cast",
               "assets/style01/cast", "assets/style03/cast", "assets/style04/cast",
               "assets/style05/cast", "assets/style06/cast", "assets/style07/cast")


def check_dirs(man, rels=SHARED_DIRS + SCOPED_DIRS, used=None):
    """Every file in these folders (a new or swapped file is caught whether or not the render uses it today).

    used=None keeps the old behaviour (every problem returned as a list). With used=ClipUse(...) the result is
    (problems, warnings): a problem in a shared folder, in a file the clip depends on, or in a file no manifest entry
    claims blocks; a problem in a file only some other clip could use is a warning, so one unreviewed character
    record does not stop every other video (OT-QA-01)."""
    out, warn = [], []
    for rel in rels:
        for f in sorted((man.root / rel).rglob("*")):
            if f.is_file():
                if rel.endswith("/cast") and under_review(man, f) and (used is None or not used.has_record(man, f)):
                    continue                          # an unused design: preflight still refuses it when an actor uses it
                why = check_path(man, f)
                if not why:
                    continue
                if used is None or rel in SHARED_DIRS or used.depends_on(man, f, rel):
                    out.append(why)
                else:
                    warn.append(why + " [not used by this clip]")
    return out if used is None else (out, warn)


def dependency_closure(man, ids):
    """Every manifest id reachable from ids through "dependencies" (the ids themselves included)."""
    seen, queue = set(), list(ids)
    while queue:
        dep = queue.pop(0)
        if dep in seen:
            continue
        seen.add(dep)
        e = man.by_id.get(dep)
        if e:
            queue.extend(x for x in e.get("dependencies", []) or [] if x not in seen)
    return seen


def record_ids(rec):
    """Manifest ids a character identity record builds (the same keys style02_cast.import_cast reads)."""
    used = set(rec.get("dependencies", []))
    for key in ("head", "face", "hair", "outfit"):
        if isinstance(rec.get(key), dict) and rec[key].get("asset_id"):
            used.add(rec[key]["asset_id"])
    used.update(a["asset_id"] for a in rec.get("accessories", []) if a.get("asset_id"))
    return used


class ClipUse:
    """What one clip really loads: the identity records of its actors and every manifest id their records and its
    sets depend on, directly or through other entries."""

    def __init__(self, man, avatars, sets):
        self.records, ids = set(), set()
        for avatar in avatars:
            if not styles.parse(avatar):
                continue
            path = Path(styles.record_path(avatar, man.root))
            self.records.add(path.resolve())
            try:
                ids |= record_ids(json.loads(path.read_text(encoding="utf-8")))
            except (OSError, ValueError):
                pass                                  # check_actor reports the missing / unreadable record
        for s in sets:
            for e in man.entries:
                if e.get("category") == "environment" and e.get("local_path") == "bounce/render/setlib/%s.py" % s:
                    ids.add(e["asset_id"])
        self.ids = dependency_closure(man, ids)

    def has_record(self, man, f):
        return Path(f).resolve() in self.records

    def depends_on(self, man, f, folder):
        if folder.endswith("/cast"):                  # every record shares one broad covering entry: decide by file
            return self.has_record(man, f)
        hits = man.find(man.rel(f), unpinned=True)
        if not hits:
            return True                               # unclaimed file: nothing proves it is unused, fail closed
        return any(e["asset_id"] in self.ids for e in hits)


def write_lock(man=None):
    """Re-pin every cleared file covered by a folder/wildcard entry. Run only after reviewing what changed."""
    man = man or Manifest()
    lock = {}
    for e in man.entries:
        if not man.usable(e) or _blocking(e) or str(e.get("file_hash", "")).startswith("sha256:"):
            continue
        for pat in [e.get("local_path", "")] + list(e.get("covers", [])):
            if not pat or pat.startswith("<") or "#" in pat:
                continue
            base = man.root
            for f in base.glob(pat + "**/*" if pat.endswith("/") else pat):
                if f.is_file() and not man.rel(f).startswith(CODE_DIRS):
                    lock[man.rel(f)] = sha256_file(f)
    LOCK.write_text(json.dumps(dict(sorted(lock.items())), indent=0), encoding="utf-8")
    return len(lock)


def check_actor(man, avatar):
    if not styles.parse(avatar):                       # one policy with blender_render.py: refused here, before any bake
        e = man.by_id.get("roblox-bundled-avatars")
        status = e.get("commercial_usage_status") if e else "no manifest entry"
        return ("avatar %r is a legacy Roblox-origin asset (%s): only studio originals (%s) may be used commercially; "
                "use --mode diagnostic for previews" % (avatar, status, ", ".join(p + ":<id>" for p in styles.STYLES)))
    cid = styles.parse(avatar)[1]
    path = Path(styles.record_path(avatar, man.root))
    if not path.is_file():
        return "no Style %s identity record for %r" % (styles.parse(avatar)[0][1:], cid)
    why = check_path(man, path)                           # the record itself must be a reviewed, locked file
    if why:
        return "identity record: " + why
    rec = json.loads(path.read_text(encoding="utf-8"))
    bad = []
    used = record_ids(rec)                              # every id the loader (style02_cast.import_cast) really builds
    seen = set()
    queue = sorted(used)
    while queue:
        dep = queue.pop(0)
        if dep in seen:
            continue
        seen.add(dep)
        e = man.by_id.get(dep)
        if e is None:
            bad.append("%s (not in the manifest)" % dep)
        elif not man.usable(e) or _blocking(e):
            bad.append("%s (%s)" % (dep, e.get("commercial_usage_status")))
        else:
            queue.extend(x for x in e.get("dependencies", []) if x not in seen)
    return ("character %r depends on uncleared assets: %s" % (cid, ", ".join(bad))) if bad else None


def check_set(man, set_name):
    for e in man.entries:
        if e.get("category") == "environment" and e.get("local_path") == "bounce/render/setlib/%s.py" % set_name \
                and man.usable(e) and not _blocking(e):
            seen, queue, bad = set(), list(e.get("dependencies", [])), []
            while queue:
                dep = queue.pop(0)
                if dep in seen:
                    continue
                seen.add(dep)
                de = man.by_id.get(dep)
                if de is None or not man.usable(de) or _blocking(de):
                    bad.append(dep)
                else:
                    queue.extend(x for x in de.get("dependencies", []) if x not in seen)
            if bad:
                return "set %r depends on uncleared assets: %s" % (set_name, ", ".join(bad))
            return None
    return ("set %r has no cleared environment entry (cleared sets: %s)" % (
        set_name, ", ".join(sorted(os.path.basename(e["local_path"])[:-3] for e in man.entries
                                   if e.get("category") == "environment" and man.usable(e)
                                   and e.get("local_path", "").startswith("bounce/render/setlib/")))))


VOICE_PROVIDERS = {"edge": "voice-provider-edge", "kokoro": "voice-provider-kokoro",
                   "elevenlabs": "voice-provider-elevenlabs", "user-supplied": "voice-provider-user-supplied",
                   "google-ai-studio": "voice-provider-google-ai-studio", "fish-audio": "voice-provider-fish-audio"}
CONDITIONAL = "conditional-on-usage-evidence"     # production imports: usable only with a recorded plan + saved evidence


def usage_evidence_problem(audio_dir, rec):
    """None when an imported production voice carries the user's record of the plan it was made under and a saved,
    unchanged copy of the evidence (audio_tools/make_voice.py attach_usage_evidence), else why not. Code checks that the
    record exists and is intact; whether the terms allow commercial use is the user's judgement, written in that record."""
    ev = rec.get("usage_evidence")
    fix = ("record the plan and a saved copy of its terms: python audio_tools/make_voice.py <clip> --attach-evidence "
           "<file> --plan \"<plan>\" --terms \"<where the terms are>\"")
    if not isinstance(ev, dict):
        return "voice provider %r needs usage evidence before commercial use; %s" % (rec.get("provider"), fix)
    if ev.get("recorded_by") != "user" or not isinstance(ev.get("plan"), str) or len(ev["plan"].strip()) < 3:
        return "the usage evidence record names no provider plan; " + fix
    rel = str(ev.get("evidence_file", ""))
    path = (Path(audio_dir) / rel).resolve()
    if not rel or Path(audio_dir).resolve() not in path.parents or not path.is_file():
        return "the usage evidence file %r is missing from the clip's audio folder; %s" % (rel, fix)
    if sha256_file(path) != ev.get("evidence_sha256"):
        return "the usage evidence file changed after it was recorded; " + fix
    return None


def check_voice(man, clip):
    """The narration must come with audio/voice_provenance.json (written by make_voice) naming a cleared provider and
    the exact bytes of the voice file."""
    audio = Path(clip) / "audio"
    raw = sorted(audio.glob("vo_raw*"))                 # the same prefix vo_prep.py uses to pick the narration
    if not raw:
        return "no narration file (audio/vo_raw.*)"
    if len(raw) > 1:
        return "both %s exist: which one is the narration is ambiguous" % " and ".join(r.name for r in raw)
    side = audio / "voice_provenance.json"
    if not side.is_file():
        return "narration has no voice_provenance.json (who made this voice, under which terms, is unknown)"
    try:
        rec = json.loads(side.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "narration voice_provenance.json is unreadable or corrupt"
    if sha256_file(raw[0]) != rec.get("sha256"):
        return "narration file changed after voice_provenance.json was written"
    entry = man.by_id.get(VOICE_PROVIDERS.get(rec.get("provider"), "-"))
    if entry is None:
        return "voice provider %r has no manifest entry" % rec.get("provider")
    if rec.get("provider") == "user-supplied":          # the user's own recording: cleared only by the user's own written statement
        if entry.get("commercial_usage_status") != "user-attested-own-recording":
            return "the user-supplied voice policy entry is %s" % entry.get("commercial_usage_status")
        stmt = rec.get("rights_attestation")
        if (rec.get("attested_by") != "user" or not isinstance(stmt, str) or len(stmt.strip()) < 12
                or rec.get("attested_sha256") != rec.get("sha256")):
            return ("your own recording has no rights statement from you (rerun: make_video.py voice <clip> --own-audio <file> "
                    "--rights \"<who recorded it and owns it, in your words>\"). Previews still work without it.")
        try:
            sys.path.insert(0, str(ROOT / "audio_tools"))
            import make_voice
            bad_stmt = make_voice.rights_problem(stmt)
            if bad_stmt:
                return bad_stmt
        except ImportError:
            pass
    elif entry.get("commercial_usage_status") == CONDITIONAL:
        why = usage_evidence_problem(audio, rec)
        if why:
            return why
    elif not man.usable(entry):
        return "voice provider %r is %s: %s" % (rec.get("provider"), entry.get("commercial_usage_status"),
                                               entry.get("license_evidence"))
    if entry.get("local_model") and not entry.get("voice_files"):          # fail closed: a cleared local model must be pinned
        return "voice provider %r is cleared on paper but the manifest pins no model / voice-pack hashes (voice_files)" % rec.get("provider")
    if entry.get("voice_files") and entry["voice_files"] != rec.get("voice_files"):
        return "the %s model / voice files used are not the ones cleared in the manifest" % rec.get("provider")
    prepared = audio / "vo.wav"                           # what the mixer really reads (made from the raw file by vo_prep)
    if prepared.is_file():
        att = audio / "vo_attest.json"
        try:
            a = json.loads(att.read_text(encoding="utf-8")) if att.is_file() else {}
        except (OSError, ValueError):
            a = {}
        if a.get("raw_sha256") != sha256_file(raw[0]) or a.get("vo_sha256") != sha256_file(prepared):
            return "audio/vo.wav is not the prepared version of the cleared narration (run `make_video.py voice` again)"
    return None


def _music_used(man, clip):
    """The music this render will mix (audio_tools/mix.py): the moods in plan.json if it names any, else audio/music.*.
    Never the last render's beats.json, which is rewritten only after this check has run."""
    own = sorted((Path(clip) / "audio").glob("music.*"))
    if not (Path(clip) / "plan.json").is_file():
        return own
    tools = str(ROOT / "tools")
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import sounds
    if not sounds.declared(clip):
        return own
    return [man.root / f for f in sounds.chosen_files(clip)]


def check_music(man, clip):
    used = _music_used(man, clip)
    sfx = Path(clip) / "sfx.json"                       # effects taken from the user's Sounds folder need a record too
    if sfx.is_file():
        for name in sorted({e[1] for e in json.loads(sfx.read_text(encoding="utf-8"))}):
            own = man.root / "Sounds" / (name + ".wav")
            if own.is_file() and not list((man.root / "assets" / "sfx").glob(name + "*.wav")):
                used.append(own)
    for f in used:
        hits = man.by_hash(sha256_file(f))
        if not hits or any(_blocking(e) or e.get("commercial_usage_status") == "restricted-roblox-terms" for e in hits) \
                or not any(man.usable(e) for e in hits):
            return "%s is not recorded as cleared (add a manifest entry with file_hash sha256:%s)" % (
                f.name, sha256_file(f)[:12] + "...")
    return None


class Report:
    def __init__(self, mode):
        self.mode, self.problems, self.warnings = mode, [], []

    def add(self, what, msg):
        if msg:
            self.problems.append("%s: %s" % (what, msg))

    @property
    def ok(self):
        return not self.problems

    def text(self):
        head = "PROVENANCE (%s mode): %s" % (self.mode, "all assets cleared" if self.ok else
                                              "%d problem(s)" % len(self.problems))
        lines = [head] + ["  - " + p for p in self.problems]
        if self.warnings:
            lines.append("  not blocking (assets this clip does not use; review them before another clip does):")
            lines += ["    * " + w for w in self.warnings]
        return "\n".join(lines)

    def enforce(self):
        """commercial: stop the job. diagnostic: never block."""
        if self.mode == COMMERCIAL and not self.ok:
            raise RuntimeError("Commercial gate: this video cannot be rendered for publishing.\n" + self.text() +
                               "\nUse --mode diagnostic for work that will never be published.")


def preflight(clip, bakes, mode, need_audio=True, man=None):
    """bakes: iterable of bake.json texts/dicts for every segment."""
    man = man or Manifest()
    rep = Report(mode)
    avatars, sets, faces, models = set(), set(), set(), set()
    for b in bakes:                                      # every segment on its own: a role name can change avatar between beats
        d = json.loads(b) if isinstance(b, (str, bytes)) else b
        avatars.update(d.get("actors", {}).values())
        sets.add(d.get("set", "baseplate"))
        for fr in d.get("frames", []):
            faces.update(a["face"] for a in fr.get("actors", {}).values() if isinstance(a.get("face"), str) and a["face"])
        models.update(str(p["id"]) for p in d.get("props", []) if isinstance(p, dict) and "id" in p)
    for avatar in sorted(avatars):
        rep.add("actor " + avatar, check_actor(man, avatar))
    for s in sorted(sets):
        rep.add("set", check_set(man, s))
    for face in sorted(faces):                           # every face picture of every frame, not only the first
        if not os.path.isabs(face):                      # a classic avatar's face is a NAME: check the picture it loads
            face = str(man.root / "assets" / "generated" / "faces" / (face + ".png"))
            if not os.path.isfile(face):                 # no picture for that name: the renderer loads nothing
                continue
        rep.add("face", check_path(man, face))
        if mode == COMMERCIAL:                           # generated at render time: prove it is what the generator draws
            rep.add("face", check_generated_face(face))
    for mid in sorted(models):                           # converted Roblox models are loaded through numpy, not as images
        folder = man.root / "assets" / "models" / mid
        if folder.is_dir():
            rep.add("model %s" % mid, check_path(man, folder / "model.json") or check_path(man, folder / "model.npz"))
    blocking, unrelated = check_dirs(man, used=ClipUse(man, avatars, sets))
    for why in blocking:
        rep.add("asset folder", why)
    rep.warnings += ["asset folder: " + w for w in unrelated]
    if need_audio:
        rep.add("voice", check_voice(man, clip))
        rep.add("music", check_music(man, clip))
    return rep


def check_generated_face(face):
    """Face pictures under assets/style02/face_cache are generated, so they cannot be pinned by hash: redraw and compare."""
    cache = (ROOT / "assets" / "style02" / "face_cache").resolve()
    p = Path(face).resolve()
    if cache not in p.parents:
        return None
    try:
        sys.path.insert(0, str(ROOT / "bounce" / "core"))
        import facecheck
        return facecheck.verify(str(p))
    except Exception as e:  # noqa: BLE001  (fail closed)
        return "%s: could not be verified (%s)" % (p.name, e)


def font_paths(candidates, mode):
    """Commercial mode only uses fonts that are inside assets/fonts (cleared-ofl); system fonts are dropped."""
    if mode != COMMERCIAL:
        return list(candidates)
    man = Manifest()
    keep, why = [], []
    fonts_root = (ROOT / "assets" / "fonts").resolve()
    for c in candidates:
        path = Path(c[0]) if isinstance(c, (tuple, list)) else Path(c)
        reason = check_path(man, path) if path.resolve().is_relative_to(fonts_root) else "%s is not in assets/fonts" % path
        (why.append(reason) if reason else keep.append(c))
    if not keep:
        raise RuntimeError("Commercial gate: no cleared font available: " + "; ".join(why))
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
           "warnings": getattr(report, "warnings", []),
           "out_sha256": sha256_file(out) if out.is_file() else None,
           "note": "Asset clearance only. Publishing still needs the user's explicit approval."}
    (Path(clip) / "out.provenance.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    return rec


def main(argv=None):
    import argparse
    if argv is None and len(sys.argv) > 1 and sys.argv[1] == "--lock":
        print("locked %d files -> %s" % (write_lock(), LOCK))
        return 0
    ap = argparse.ArgumentParser(description="Report which assets of a clip are cleared for commercial use")
    ap.add_argument("clip")
    ap.add_argument("--mode", choices=(COMMERCIAL, DIAGNOSTIC), default=COMMERCIAL)
    a = ap.parse_args(argv)
    clip = Path(a.clip)
    if not (clip / "story.py").is_file() and (ROOT / "bounce" / "clips" / a.clip / "story.py").is_file():
        clip = ROOT / "bounce" / "clips" / a.clip
    if not (clip / "story.py").is_file():
        print("clip not found (expected story.py in %s or bounce/clips/%s)" % (a.clip, a.clip), file=sys.stderr)
        return 2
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
