"""What the script asks to HEAR, turned into a timeline. Never substitutes: a mood or effect we do not have is a
problem that says what to ask the user for.

plan.json:  "music": "sigma"            the bed for the video (moods below); a beat may set "music" to change it
            beat "hit": "w4"            (or a list) a moment that DESERVES a screen punch; it punches only if a main
                                        beat of the music lands there
            beat "sfx": [["hit", "w4", 0.8]]

    python tools/sounds.py list                       the moods and what we have
    python tools/sounds.py <clip>                     problems, and where the punches land
    python tools/sounds.py add <file> --mood sad [--source "the user's own words about where it is from"]
"""
import argparse
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "audio_tools"))
import beats  # noqa: E402

MOODS = dict(sigma="cold win, comeback, power move (phonk)", hype="fast, competitive, rising (phonk)",
             sad="loss, loneliness, being left out", happy="relief, friendship, good ending", funny="awkward, silly",
             suspense="something is wrong, a countdown, a secret", epic="giant stakes, a battle, a reveal",
             romantic="a crush, a blush, a soft moment")
MANIFEST = ROOT / "assets" / "manifest.json"
NEAR = 0.25          # a main beat this close to the marked moment counts as the same hit
GAP = 2.5            # seconds between punches: a house limit, so the punch keeps meaning something


def library():
    rows = json.loads(MANIFEST.read_text(encoding="utf-8"))["assets"]
    return [r for r in rows if r.get("category") == "music" and r.get("moods") and (ROOT / r["local_path"]).is_file()]


def sfx_names():
    names = set(re.findall(r"^    '(\w+)': lambda", (ROOT / "audio_tools" / "mix.py").read_text(encoding="utf-8"), re.M))
    for folder in ("assets/sfx", "Sounds"):
        for f in (ROOT / folder).glob("*.wav"):
            names |= {f.stem, re.sub(r"_\d+$", "", f.stem)}
    return names


def _clip(name):
    p = Path(name)
    return p if (p / "plan.json").is_file() or p.is_dir() else ROOT / "bounce" / "clips" / str(name)


def declared(clip):
    plan = _clip(clip) / "plan.json"
    if not plan.is_file():
        return False
    d = json.loads(plan.read_text(encoding="utf-8"))
    return any(d.get(k) for k in ("music",)) or any(b.get(k) for b in d.get("beats", []) for k in ("music", "hit"))


def picked(clip):
    """mood -> the track this video already uses. Kept, so adding songs to the library never changes a video that was
    previewed or approved. To choose again, delete audio/music_pick.json."""
    try:
        data = json.loads((_clip(clip) / "audio" / "music_pick.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def remember(clip, sections):
    """Record which track each mood got. Called by the renderer (never by a dry run). Moods the video no longer uses are dropped."""
    picks = {s["mood"]: s["file"] for s in sections}
    path = _clip(clip) / "audio" / "music_pick.json"
    if picks and picks != picked(clip):
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(picks, indent=1, sort_keys=True), encoding="utf-8")


def _track_for(clip, mood, tracks, kept):
    """The one track this video plays for `mood`, or None when the track it used before is gone."""
    if mood in kept:
        return next((r for r in tracks if r["local_path"] == kept[mood]), None)
    return tracks[int(hashlib.sha256(clip.name.encode()).hexdigest(), 16) % len(tracks)]


def chosen_files(clip):
    """The music files (repo-relative) a render of this video would play right now. Read from plan.json, not from the
    last render's beats.json: the commercial gate asks before anything is drawn or mixed."""
    clip = _clip(clip)
    plan = json.loads((clip / "plan.json").read_text(encoding="utf-8"))
    mood, moods = plan.get("music"), []
    for b in plan.get("beats", []):
        mood = b.get("music", mood)
        if mood and mood not in moods:
            moods.append(mood)
    lib, kept, files = library(), picked(clip), []
    for mood in moods:
        tracks = [r for r in lib if mood in r["moods"]]
        row = _track_for(clip, mood, tracks, kept) if tracks else None
        if row and row["local_path"] not in files:
            files.append(row["local_path"])
    return files


def timeline(clip):
    """-> (sections, punches, problems, notes). Times are seconds in the finished video."""
    clip = _clip(clip)
    plan = json.loads((clip / "plan.json").read_text(encoding="utf-8"))
    tm = json.loads((clip / "timings.json").read_text(encoding="utf-8"))
    times, end = tm["times"], tm["duration"]
    problems, notes, hits, changes = [], [], [], []
    have, mood, word = sfx_names(), plan.get("music"), 0

    def at(spec, first):
        m = re.fullmatch(r"w(\d+)([+-][\d.]+)?", str(spec))
        i = min(first + (int(m.group(1)) if m else 0), len(times) - 1)
        return times[i][0] + (float(m.group(2) or 0) if m else float(spec))

    for n, b in enumerate(plan.get("beats", [])):
        first = min(word, len(times) - 1)
        word += len(str(b.get("text", "")).split())
        mood = b.get("music", mood)
        if not changes or changes[-1][1] != mood:
            changes.append((0.0 if not changes else times[first][0], mood))
        spec = b.get("hit")
        hits += [at(s, first) for s in (spec if isinstance(spec, list) else [spec] if spec else [])]
        wanted = [e[0] for e in b.get("sfx", [])] + [d.get("name") for d in b.get("do", []) if d.get("do") == "sfx"]
        problems += ["beat %d asks for the sound %r and we do not have it: ask the user to put %s.wav in the Sounds folder"
                     % (n, w, w) for w in wanted if w and w not in have]
    sections, punches, lib, kept = [], [], library(), picked(clip)
    for k, (t0, mood) in enumerate(changes):
        t1 = changes[k + 1][0] if k + 1 < len(changes) else end
        if not mood:
            problems.append("no music is chosen: set \"music\" in plan.json to one of %s" % ", ".join(MOODS))
            continue
        tracks = [r for r in lib if mood in r["moods"]]
        if not tracks:
            problems.append("no %r music (%s): ask the user to download one they may use, then run "
                            "python tools/sounds.py add <file> --mood %s --source \"<their words>\""
                            % (mood, MOODS.get(mood, "unknown mood"), mood))
            continue
        row = _track_for(clip, mood, tracks, kept)
        if row is None:
            problems.append("this video uses %s for %r and that track is gone: put it back, or delete audio/music_pick.json to "
                            "pick another (the user then has to approve the sound again)" % (kept[mood], mood))
            continue
        bpm, drop, main = beats.analyse(ROOT / row["local_path"])
        mine = [h for h in hits if t0 <= h < t1]
        offset = drop
        if mine and main:          # slide the music (the narration cannot move) so main beats land on the moments
            def fit(o):
                return sum(max([w * (1 - abs(a - o - (h - t0)) / NEAR) for a, w in main if abs(a - o - (h - t0)) <= NEAR] or [0])
                           for h in mine)
            tries = [a - (h - t0) for a, _ in main for h in mine if a - (h - t0) >= 0]
            offset = max(tries or [drop], key=lambda o: (fit(o), -abs(o - drop)))
        sections.append(dict(t0=round(t0, 3), t1=round(t1, 3), mood=mood, file=row["local_path"], offset=round(offset, 3)))
        for h in mine:
            near = [(abs(a - offset + t0 - h), a - offset + t0, w) for a, w in main if abs(a - offset + t0 - h) <= NEAR]
            t = min(near)[1] if near else None
            if t is None:
                notes.append("moment at %.2fs: no main beat there, so no punch (the sound effect still plays)" % h)
            elif punches and t - punches[-1]["t"] < GAP:
                notes.append("moment at %.2fs: too soon after the last punch, skipped" % h)
            else:
                punches.append(dict(kind="beat", t=round(t, 3), peak=1.0))
    return sections, punches, problems, notes


def add(path, mood, source):
    path = Path(path)
    if mood not in MOODS:
        sys.exit("unknown mood %r: %s" % (mood, ", ".join(MOODS)))
    dst = ROOT / "assets" / "music" / re.sub(r"[^\w.-]+", "_", "%s_%s" % (mood, path.name))
    dst.parent.mkdir(exist_ok=True)
    shutil.copyfile(path, dst)
    row = dict(asset_id="music-" + dst.stem, category="music", moods=[mood], creator="unknown", source_url="local",
               license="as stated by the user" if source else "not recorded", license_evidence="user statement" if source else "none",
               download_date="", version="1", file_hash="sha256:" + hashlib.sha256(dst.read_bytes()).hexdigest(),
               local_path="assets/music/" + dst.name, modification_history="none",
               commercial_usage_status="owner-supplied-verification-pending" if source else "unverified-preview-only")
    # A statement about where a track came from is not licence evidence: previews may use it, commercial renders wait
    # until license_evidence names the saved licence page / text and a person changes the status (Phase 0 policy).
    if source:
        row["user_decision"] = source
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    data["assets"] = [r for r in data["assets"] if r["asset_id"] != row["asset_id"]] + [row]
    MANIFEST.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print("added %s as %s (%s)" % (dst.name, mood, row["commercial_usage_status"]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--mood")
    ap.add_argument("--source")
    a = ap.parse_args()
    if a.what == "list":
        lib = library()
        for m, use in MOODS.items():
            print("%-9s %-45s %s" % (m, use, ", ".join(Path(r["local_path"]).name for r in lib if m in r["moods"]) or
                                     "MISSING - ask the user to download one"))
        print("sound effects: " + ", ".join(sorted(sfx_names())))
    elif a.what == "add":
        add(a.file, a.mood, a.source)
    else:
        sections, punches, problems, notes = timeline(a.what)
        for s in sections:
            print("music %5.1f-%5.1fs %-8s %s from %.1fs" % (s["t0"], s["t1"], s["mood"], Path(s["file"]).name, s["offset"]))
        print("punches at: " + (", ".join("%.2fs" % p["t"] for p in punches) or "none"))
        for line in notes:
            print("note: " + line)
        for line in problems:
            print("PROBLEM: " + line)
        sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
