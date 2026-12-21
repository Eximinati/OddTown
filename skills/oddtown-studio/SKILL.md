---
name: oddtown-studio
description: Make vertical "In this town..." Roblox-style 3D story videos from an idea or a script. Downloads the Oddtown Studio engine on first use. Use when the user wants an Oddtown or "In this town..." video, or says "set up oddtown".
---

# Oddtown Studio

This skill is only the door. The engine (Python, Blender scripts, characters, sounds) lives in its own folder.

It comes with seven looks (Blocky, Roblox-like, Fantasy, Robotic, Voxel, Faceless, Spirit-kin anime) and many built sets.
Choose characters and places to fit the script, keep the major characters in one art direction, and build a new
character or set when none fits. The how is in the engine's `production/cards/` (character and environment cards), reached through its CLAUDE.md.

1. **Find the engine:** a folder that has `make_video.py` and `tools/oddtown.py`. Check the current folder, then
   `oddtown-studio` in the current folder and in the user's home folder.
2. **Not there? Download it.** Tell the user it is about 500 MB, then run:
   `git clone --depth 1 https://github.com/eximinati/oddtown.git oddtown-studio`
   If git is missing, help them install it. If GitHub says "not found" or asks for a login, the project is private:
   they need to ask its owner for access, then sign in themselves.
3. **Work inside that folder.** Read its `CLAUDE.md` and follow it, whichever AI tool you are.
4. **First time** (no `settings.json`): follow `.claude/skills/setup/SKILL.md`.
5. **Then** follow `.claude/skills/oddtown/SKILL.md` for what the user asked. When it names another skill, read
   `.claude/skills/<name>/SKILL.md`. When it names the `oddtown-novelist` agent and your tool has no such agent,
   follow `AGENTS.md` ("Steps worded for Claude Code"): a fresh AI writes the story, never this chat.
