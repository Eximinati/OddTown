"""Where the user finds their videos: a folder of their own, outside the engine.

The engine keeps working in bounce/clips/<name>/out.mp4, which every new preview or final replaces. After each render this
copies the result out:

    <videos folder>/<name>/<name> - preview.mp4    replaced by the next preview ("... preview 2.mp4" while it is open in a player)
    <videos folder>/<name>/<name> - final.mp4      never replaced: a different final becomes "<name> - final 2.mp4"

The folder is "videos_folder" in settings.json, or else  Videos/Oddtown  in the user's home folder.
"""
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLIPS = ROOT / "bounce" / "clips"


def folder():
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    import settings
    chosen = settings.load().get("videos_folder")
    if chosen:
        return Path(os.path.expandvars(os.path.expanduser(str(chosen))))
    home = Path.home()
    for name in ("Videos", "Movies"):                  # Windows and Linux, macOS
        if (home / name).is_dir():
            return home / name / "Oddtown"
    return home / "Oddtown Videos"


def _sha(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def kind_of(clip):
    """What the out.mp4 that is in the clip right now is: "final" or "preview"."""
    clip = Path(clip)
    marker = clip / ".post-cache" / "kind.txt"
    if marker.is_file():
        return "final" if marker.read_text(encoding="utf-8").strip() == "final" else "preview"
    try:                                               # videos drawn before this file existed
        size = json.loads((clip / "segs" / "0" / "render_record.json").read_text(encoding="utf-8"))["resolution"]
        return "final" if min(size) >= 1080 else "preview"
    except (OSError, ValueError, KeyError, TypeError):
        return "preview"


def mark(clip, kind):
    marker = Path(clip) / ".post-cache" / "kind.txt"
    marker.parent.mkdir(exist_ok=True)
    marker.write_text(kind, encoding="utf-8")


def _place(video, name, kind):
    home = folder() / name
    home.mkdir(parents=True, exist_ok=True)
    dest = home / ("%s - %s.mp4" % (name, kind))
    if kind == "final":
        digest, n = _sha(video), 1
        while dest.exists():
            if _sha(dest) == digest:
                return dest                            # this exact video is already saved
            n += 1
            dest = home / ("%s - final %d.mp4" % (name, n))
    tmp = dest.with_name(dest.name + ".part")
    shutil.copyfile(video, tmp)
    try:
        for n in range(2, 30):
            try:
                os.replace(tmp, dest)
                return dest
            except PermissionError:                    # Windows: the last one is open in a video player
                if kind == "final":
                    raise
                dest = home / ("%s - %s %d.mp4" % (name, kind, n))
        raise PermissionError("every name for this preview is open in another program")
    finally:
        tmp.unlink(missing_ok=True)


def save(clip, kind):
    """Copy the clip's out.mp4 (and its subtitles) to the videos folder. -> the saved path, or None.
    A copy that fails is reported and never fails the render; clips outside bounce/clips (tests) are left alone."""
    clip = Path(clip).resolve()
    video = clip / "out.mp4"
    if clip.parent != CLIPS.resolve() or not video.is_file():
        return None
    try:
        dest = _place(video, clip.name, kind)
        srt = clip / "subtitles.srt"
        if srt.is_file():
            shutil.copyfile(srt, dest.with_suffix(".srt"))
        _credits(clip, dest)
    except (OSError, ValueError) as e:
        print("could not copy the video to your videos folder (%s). It is still at %s" % (e, video), flush=True)
        return None
    return dest


def _credits(clip, dest):
    """Next to the video: the text to paste under it when something in it needs credit. Nothing needed, no file."""
    note = dest.with_name(dest.stem + " - paste in description.txt")
    try:
        from bounce.core import credits
        text = credits.text_for(clip)
    except Exception as e:  # noqa: BLE001  (a credits problem must not lose the video)
        print("could not work out the credits for this video (%s)" % e, flush=True)
        return
    if text:
        note.write_text(text, encoding="utf-8")
        print("credits to paste in the description:", note, flush=True)
    elif note.is_file():
        note.unlink()


def keep_existing_final(clip):
    """Before a render replaces out.mp4: if what is there now is a finished full-size video, make sure it is saved."""
    clip = Path(clip).resolve()
    if clip.parent == CLIPS.resolve() and (clip / "out.mp4").is_file() and kind_of(clip) == "final":
        dest = save(clip, "final")
        if dest is None:
            raise RuntimeError("this video has a finished full-size version and it could not be saved to your videos folder "
                               "first, so nothing was rendered over it. Copy %s somewhere safe, then try again." % (clip / "out.mp4"))
        print("your finished video is safe at", dest, flush=True)
