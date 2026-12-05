"""Strict check of a generated face picture (commercial gate). Kept outside face_state.py on purpose: face_state.py is part of every
segment's cache key, and this check must be able to tighten without redrawing finished videos.

A cached face is made by code at render time, so no manifest hash can pin it. Its file name says exactly how it was made
(emotion-level-gaze-blink-mouth-accent-traittag). We redraw it from the identity record and require the PIXELS to agree (the generator
is deterministic: real cached faces differ by 0). No memo file: a writable memo would let an edited picture vouch for itself.
A picture that does not exist yet is accepted only if its name is one our generator would write for the identity record as it is now
(the renderer creates it from the same code). -> None when fine, else a reason."""
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAX_PIXEL_DIFF = 3                      # LANCZOS / PNG round trip noise; a visibly edited patch is far above this
_SEEN = {}                              # in-process only: (path, size, mtime_ns) -> None


def _face_state():
    sys.path[:0] = [str(ROOT / "bounce" / "core")]
    import face_state
    return face_state


def verify(path):
    import numpy as np
    from PIL import Image
    fs = _face_state()
    path = os.path.abspath(path)
    name, cast_id = os.path.basename(path), os.path.basename(os.path.dirname(path))
    if os.path.dirname(os.path.dirname(path)) != os.path.abspath(fs.CACHE) or not name.endswith(".png"):
        return "%s is not inside the face cache" % path
    parts = name[:-4].split("-")
    if len(parts) != 7:
        return "%s: not a name our face generator produces" % name
    emotion, level, gaze, blink, mouth, accent, tag = parts
    try:
        rec = fs.load_record(cast_id)
    except ValueError as e:
        return "%s: %s" % (name, e)
    want = hashlib.sha1(json.dumps([fs.VERSION, rec["face"]["traits"]], sort_keys=True).encode()).hexdigest()[:8]
    if tag != want:
        return "%s was made for different face traits than the identity record has now" % name
    if not os.path.isfile(path):
        return None                                           # not drawn yet: the renderer makes it from this same code
    st = os.stat(path)
    key = (path, st.st_size, st.st_mtime_ns)
    if key in _SEEN:
        return None
    try:
        fresh = fs.draw(rec["face"]["traits"], emotion, 0.9 if level == "hi" else 0.5, gaze, blink, mouth, None if accent == "auto" else accent)
        fresh = np.asarray(fresh.resize((1024, 1024), Image.LANCZOS).convert("RGBA"), dtype=np.int16)
        have = np.asarray(Image.open(path).convert("RGBA"), dtype=np.int16)
    except Exception as e:  # noqa: BLE001  (fail closed)
        return "%s: could not be compared with a fresh drawing (%s)" % (name, e)
    if have.shape != fresh.shape or int(np.abs(have - fresh).max()) > MAX_PIXEL_DIFF:
        return "%s does not match what the face generator draws for that name (substituted or edited picture)" % name
    _SEEN[key] = None
    return None
