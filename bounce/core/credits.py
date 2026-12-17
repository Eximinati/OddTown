"""What a video has to credit, worked out from what is actually in it. Used for the text file next to each finished video
and for the publishing package. Sources and reasons: docs/reports/2026-12-17-assets-render-time-and-story-flow.md."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# The artist's licence asks for these words exactly, in the video description.
TRACKS = {
    "phonk_m3FdDWZ36DI.mp3": "Phonk Powerful | Last Call by Alex-Productions\nhttps://youtu.be/m3FdDWZ36DI\nMusic promoted by http://onsound.eu/",
    "phonk_noVxce8ajD4.mp3": "Phonk Powerful | Ascend by Alex-Productions\nhttps://youtu.be/noVxce8ajD4\nMusic promoted by http://onsound.eu/",
}
ROBLOX = ("Some characters, clothing and models are from Roblox and its community creators (roblox.com).\n"
          "Not affiliated with or endorsed by Roblox.")


def required(clip):
    """-> the credit blocks this video needs (may be empty)."""
    clip = Path(clip)
    try:
        plan = json.loads((clip / "plan.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    for folder in ("tools", "bounce/core"):
        if str(ROOT / folder) not in sys.path:
            sys.path.insert(0, str(ROOT / folder))
    import sounds
    import styles
    out = []
    if sounds.declared(clip):
        out += [TRACKS[Path(f).name] for f in sounds.chosen_files(clip) if Path(f).name in TRACKS]
    beats = plan.get("beats", [])
    people, sets, models = set((plan.get("cast") or {}).values()), {b.get("set") for b in beats}, False
    drawn = [clip / "segs" / str(i) / "bake.json" for i in range(len(beats))]
    for f in drawn:                                   # what the render really put on screen: background people, model props
        if not f.is_file():
            continue
        bake = json.loads(f.read_bytes())
        people |= set((bake.get("actors") or {}).values())
        sets.add(bake.get("set"))
        models = models or any((ROOT / "assets" / "models" / str(p["id"])).is_dir()
                               for p in bake.get("props") or [] if isinstance(p, dict) and p.get("id"))
    crowds = not any(f.is_file() for f in drawn) and any(b.get("followers") or any(b.get("life") or []) for b in beats)
    classic = ROOT / "assets" / "avatars_classic"
    cast = [a for a in people if not styles.parse(a) and (classic / str(a)).is_dir()]
    # places that are not in setlib/ are the older built-in ones, dressed with Roblox community models
    sets = {str(s or "baseplate").replace("_night", "") for s in sets} - {"baseplate"}
    old = [s for s in sets if not (ROOT / "bounce" / "render" / "setlib" / (s + ".py")).is_file()]
    if cast or old or models or crowds:
        out.append(ROBLOX)
    return out


def text_for(clip):
    blocks = required(clip)
    return "\n\n".join(blocks) + "\n" if blocks else ""
