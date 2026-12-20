# Card: voice and audio

1. Narration (R7, R12):
   - Preview voice: `python make_video.py voice <name>` (Edge TTS, free, preview-only; it never passes the commercial gate).
   - The user's own recording: `python make_video.py voice <name> --own-audio <file> --rights "<their own sentence>"` (a file at
     `bounce/clips/<name>/audio/vo_raw.mp3` always wins; `--redo` makes a fresh voice after a script change).
   - Google AI Studio download: `python make_video.py voice <name> --google "<file>"` (steps for the user below).
   - Google AI Studio, Fish Audio, ElevenLabs for a posted video: production-eligible only with the user's recorded plan and saved
     usage evidence: `python audio_tools/make_voice.py <clip> --attach-evidence <file> --plan "<their plan>" --terms "<where>"`.
     Never approve a provider or voice yourself (R1, R7).
2. One continuous read, `--max-pause` 0.35 or more; never stitched takes; never sped up to fit (R12). `vo_prep` reports the fit.
3. Music: a mood per story turn from `python tools/sounds.py list`, set as `"music"` in plan.json. The user's own track:
   `python tools/sounds.py add <file> --mood <mood> --source "<their words>"`; it stays preview-only until its rights are verified (R7).
4. Effects and screen punches: `python tools/oddtown.py docs bounce/STORY_PIPELINE.md --section "Sound"`; `python tools/sounds.py <clip>`
   until no PROBLEM. A missing mood or effect is asked for, never substituted.
5. Checks: `python tools/audio_qa.py <file>` (loudness, peaks, clipping, silences). You cannot hear: the user listens (R13).

## Ask this once: who reads it?

Use AskUserQuestion with two options (in chat with numbers if your tool has none).

**Edge voice (free, automatic).** Run `python make_video.py voice <name>`. Say that it is fine for previews, but its terms for
publishing are not verified, so a video meant to be posted needs the Google voice or their own recording.

**Google voice (AI Studio).** Google Flow cannot export narration by itself, so the voice is made in Google AI Studio and they
download it. Give them these steps with the final script pasted underneath, ready to copy:

1. Open https://aistudio.google.com/generate-speech and sign in.
2. Click **Create new dialog** (one speaker).
3. Model: **Gemini 3.8 Flash TTS** (the newest Flash TTS on the list).
4. Voice: click the speaker card, search **Leda** (youthful, higher pitch). For a calmer or deeper story, suggest one other voice.
5. **Style**: "Storyteller for a short video: lively, clear, quick but never rushed; a tiny pause before each twist."
6. Paste the script in the box, press **Run**, listen, then press the download arrow next to the player (a .wav file).
7. Send the file, or tell us where it saved.

When they send it: `python make_video.py voice <name> --google "<file>"`. If the words in the audio do not match the script, the
command says so; ask them to generate it again. You cannot hear it: ask them to listen.

Reference: `production/audio/voice_and_music.md`, `production/audio/earshot_and_foley.md`.
Gates: R1, R2 (paid voices), R7, R12, R13.
