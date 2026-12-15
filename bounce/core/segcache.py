"""Content identities and lightweight artifact checks (no Blender or Pillow imports)."""
import glob
import hashlib
import json
from pathlib import Path
import struct
import sys
import time
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import styles  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = 1
PNG = b"\x89PNG\r\n\x1a\n"
IEND = b"\x00\x00\x00\x00IEND\xaeB`\x82"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def value_hash(value):
    return digest(json.dumps(value, sort_keys=True, separators=(",", ":")).encode())


def file_hash(path):
    try:
        with Path(path).open("rb") as file:
            return hashlib.file_digest(file, "sha256").hexdigest()
    except FileNotFoundError:
        return None


def read_record(path):
    try:
        result = json.loads(Path(path).read_bytes())
        return result if isinstance(result, dict) else {}
    except (FileNotFoundError, ValueError):
        return {}


def write_record(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf8")
    tmp.replace(path)


def key_for(inputs):
    return value_hash([SCHEMA, inputs])


def png_size(path):
    try:
        with Path(path).open("rb") as file:
            header = file.read(33)
            if len(header) != 33 or header[:16] != PNG + b"\x00\x00\x00\x0dIHDR":
                return None
            width, height = struct.unpack(">II", header[16:24])
            if not width or not height or zlib.crc32(header[12:29]) != int.from_bytes(header[29:], "big"):
                return None
            if file.seek(-12, 2) < 45 or file.read() != IEND:
                return None
            return width, height
    except OSError:
        return None


def frame_names(first, last):
    return [f"{index:04d}.png" for index in range(first, last + 1)]


def frames_match(folder, names, size=None):
    folder = Path(folder)
    if {path.name for path in folder.glob("*.png")} != set(names):
        return False
    return all((actual := png_size(folder / name)) and (size is None or actual == size) for name in names)


class SegmentInputs:
    def __init__(self, root=ROOT):
        self.root = Path(root)
        self.files = {}
        self.manifest = self.root / "assets/manifest.json"
        entries = json.loads(self.manifest.read_bytes())["assets"]
        self.assets = {entry["asset_id"]: entry for entry in entries}
        self.code = sorted(path for folder in ("bounce/render", "blender")
                           for path in (self.root / folder).rglob("*.py"))
        # faces are NOT listed here: baking creates new face pictures, so a directory listing taken before the bake differs
        # from one taken after it. The faces a segment really uses are added per bake below.
        self.common_assets = {path for name in ("textures", "style02/posters", "props", "fonts")
                              for path in (self.root / "assets" / name).rglob("*") if path.is_file()}

    def hash_file(self, path):
        path = self.root / path
        if path not in self.files:
            self.files[path] = file_hash(path)
        return self.files[path]

    def snapshot(self, baked, settings):
        data = json.loads(baked)
        set_name = data.get("set", "baseplate")
        inputs = {"bake.json": digest(baked)}
        inputs.update({f"settings.{name}": value_hash(value) for name, value in settings.items()})
        paths = set(self.code) | self.common_assets
        paths.update(self.root / name for name in ("bounce/core/face_state.py", "docs/subphase_1_1b/tokens.json",
                                                   f"bounce/render/setlib/{set_name}.json"))
        cache_assets = self.root / "assets"
        for frame in data.get("frames", []):
            for actor in frame.get("actors", {}).values():
                face = actor.get("face")
                if isinstance(face, str):
                    path = Path(face)
                    if path.is_absolute() and path.is_relative_to(cache_assets):
                        paths.add(path)
        ids = {"set-classroom-modern"} if set_name == "classroom" else set()
        for avatar in set(data.get("actors", {}).values()):
            if styles.parse(avatar):
                path = Path(styles.record_path(avatar, self.root))
                paths.add(path)
                cast = json.loads(path.read_bytes())
                ids.update(cast.get("dependencies", []))
                ids.update(part["asset_id"] for part in cast.values() if isinstance(part, dict) and "asset_id" in part)
                ids.update(part["asset_id"] for part in cast.get("accessories", []))
            else:
                ids.add("roblox-bundled-avatars")
                for folder in ("avatars", "avatars_classic"):
                    base = cache_assets / folder / avatar
                    paths.update(path for path in base.rglob("*") if path.is_file())
        seen = set()
        while ids:
            asset_id = ids.pop()
            if asset_id in seen:
                continue
            seen.add(asset_id)
            asset = self.assets.get(asset_id)
            inputs[f"manifest:{asset_id}"] = value_hash(asset)
            if asset:
                ids.update(asset.get("dependencies", []))
                pattern = asset.get("local_path")
                if pattern:
                    paths.update(Path(path) for path in glob.glob(str(self.root / pattern)) if Path(path).is_file())
        inputs.update({path.relative_to(self.root).as_posix(): self.hash_file(path) for path in sorted(paths)})
        return inputs


def changed_inputs(old, inputs):
    previous = old.get("inputs")
    if not isinstance(previous, dict) or old.get("key") != key_for(previous):
        return ["missing or invalid cache record"]
    return sorted(name for name in previous.keys() | inputs.keys() if previous.get(name) != inputs.get(name))


def explain(clip, index, inputs=None):
    """Compare current disk inputs (or a planned snapshot) against the last successful render."""
    folder = Path(clip) / "segs" / str(index)
    old = read_record(folder / "cache_key.json")
    if not old:
        return ["missing or invalid cache record"]
    if inputs is None:
        try:
            inputs = SegmentInputs().snapshot((folder / "bake.json").read_bytes(), old["settings"])
        except (OSError, ValueError, KeyError, AttributeError):
            return ["cannot read current bake, settings or asset inputs"]
    return changed_inputs(old, inputs)


def segment_reason(folder, inputs, settings):
    folder = Path(folder)
    old = read_record(folder / "cache_key.json")
    count = len(frame_names(*settings["frames"]))
    if (old.get("key") != key_for(inputs) or old.get("inputs") != inputs or old.get("settings") != settings or
            old.get("frames") != count or not isinstance(old.get("completed_at"), (float, int))):
        return ", ".join(changed_inputs(old, inputs)) or "invalid cache record"
    if file_hash(folder / "bake.json") != inputs["bake.json"]:
        return "bake.json on disk is missing or changed"
    size = tuple(map(int, settings["res"].split("x")))
    if not frames_match(folder / "frames", frame_names(*settings["frames"]), size):
        return "missing, extra or invalid PNG frames"
    digests = old.get("frame_digests")
    if digests is None:
        if settings.get("mode") == "commercial":      # a commercial frame set must carry the bytes it was drawn with
            return "no frame digests recorded (redraw this segment in commercial mode)"
        return None                                   # diagnostic frames drawn before digests existed stay usable
    if not isinstance(digests, dict) or set(digests) != set(frame_names(*settings["frames"])):
        return "frame digest record does not match the frame list"
    for name in sorted(digests):
        if file_hash(folder / "frames" / name) != digests[name]:
            return "frame %s was changed after it was drawn (digest mismatch)" % name
    return None


def frame_digests(folder, names):
    return {name: file_hash(Path(folder) / name) for name in names}


def save_segment(folder, inputs, settings):
    names = frame_names(*settings["frames"])
    write_record(Path(folder) / "cache_key.json", dict(key=key_for(inputs), inputs=inputs, settings=settings,
                 frames=len(names), frame_digests=frame_digests(Path(folder) / "frames", names), completed_at=time.time()))


def post_keys(*, sources, grade, captions, audio, encode):
    graded = key_for([sources, grade])
    captioned = key_for([graded, captions])
    mixed = key_for(audio)
    video = key_for([captioned, encode])
    return {"grade": graded, "captions": captioned, "audio-mix": mixed, "video": video,
            "encode": key_for([video, mixed, encode])}
