---
name: oddtown-story-director
description: >-
  Write, structure, stage, and validate original 30-second Shorts and 5-10 minute
  light-novel episodes for Oddtown Studio using make_video.py and plan.json.
  Use when creating a new script, updating series continuity, or staging beats.
---

# Oddtown Story Director

## Steps
0. Before staging, make the story bible: follow `production/workflows/story_bible.md` and, in a pass that opens no engine files, `.claude/agents/oddtown-novelist.md`.
1. Check `AGENTS.md`, `docs/ART_DIRECTION.md`, and `docs/PRODUCTION_GUIDE.md` for Style 02 (Roblox-like) priorities and storytelling rules.
2. Write `script.txt` following `docs/PRODUCTION_GUIDE.md`:
   - Meaningful cause-and-effect beats (`approach -> physical action -> visual magic trigger -> asymmetric reaction -> clear prop reveal`).
   - Visual pauses between big beats; never repeat identical both-arms-raised poses across surprise, fear, and joy (use posture, head angle, torso lean, one-arm gestures, and face swaps together).
   - Intentional shot composition (`establishing -> medium action -> board/prop insert -> close-up reaction -> reveal/payoff`) minimizing empty ceiling/floor and keeping captions off faces/props.
3. Initialize and voice:
   ```powershell
   python make_video.py new <clip> --script <script.txt>
   python make_video.py voice <clip> --target <seconds>
   ```
   System windows (levels, quests, warnings): in `signs`, `"follow": "<actor>"` floats one above a head and `"hud": true` puts it at the
   top of the screen (styles `holo`, `holo_red`, `jade`, `jade_red`). `check` also reports WINDOW and HELD problems: see
   `bounce/STORY_PIPELINE.md` "System windows". Narration is one continuous read, `--max-pause` 0.35 or more.
4. Author `plan.json` (`set`, `place`, `props`, `signs`, `do`, `sfx`, `shots`) keeping actors >= 4.2 studs apart outside `_contact` windows and keeping cameras unobstructed (`world_az: true` when framing room-axis shots).
5. Validate before rendering:
   ```powershell
   python make_video.py check <clip>
   ```
   Fix every reported issue until output ends with `0 problem(s)`.
