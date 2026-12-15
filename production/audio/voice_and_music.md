# Narration, own recording, music (the model cannot hear: say so, always)

**Priority order:** 1. the user's own recording (rights attested by them in their own words), 2. a cleared voice provider, 3. a preview voice.
- Own recording: `python make_video.py voice <clip> --own-audio file.wav --rights "I recorded this and own it"`. Registers `user-supplied` with the user's statement
  (`voice_provenance.json`). If the take does not match the script (>20% words missing) it is refused. The user's text gives the exact words: they may record from the script
  we wrote. Different timing than a previous voice means redrawing the affected segments.
- Providers: **edge** is preview-only (a cloud voice with no usable licence terms): never in a commercial run. **kokoro** (local, Apache-2.0 weights): status
  `candidate-pending-review`: model files are cached in `~/.cache/kokoro` (hashes in the review note) but clearing it is the USER's decision after reading
  `docs/phase_2/kokoro_review.md`. **elevenlabs**: their own key, their own plan: usage rights depend on their plan.
- A voice change = new narration = new word timings. Voice is made BEFORE any frame is drawn.
- Transactional: a failed attempt leaves the previous narration untouched; a kept narration is bound to the exact script (`script_sha256`).
- Music: none by default. Only cleared music; `--music-db`, ducking is automatic. Audio-only edits never redraw frames.
- QA numbers (`tools/audio_qa.py`): loudness, true peak, silence, clipping. They do not say whether it sounds good. Ask the user to listen to voice, mix and music.
