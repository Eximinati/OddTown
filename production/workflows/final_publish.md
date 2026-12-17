# Final export and the publishing package (manual publication only)

Gate (all must hold): `check` = 0 (`final` runs it and refuses to start otherwise); user approved `look`, `audio`, `final` (their words, current revision); `provenance.py <clip> --mode commercial`
clean (a cleared voice: the user's own recording with `--rights`, or a cleared provider); `tools/audio_qa.py` numbers fine; the user authorised
the resolution. 1080x1920 is unqualified on the Intel HD 4600: first propose ONE authorised native still (stop if over 60 s, a driver reset, or
memory pressure), report the measured seconds, and only then discuss a full draw. Never call an upscale native. Honest alternatives: deliver the
verified 540x960 preview-quality file, or draw native in many resumable sessions, or render on other hardware: the user decides.

`make_video.py final <name> --authorize-1080p` (16:9 -> 1920x1080). Check the file printed after `YOUR VIDEO:` plays, `out.provenance.json` says publishable_assets true.
Package (only when asked): title options (original, no clickbait lies), description, tags if useful, thumbnail (`bounce/tools/thumb.py`), SRT
(`subtitles.srt`), credits (OFL fonts, CC0/free sounds from `assets/sfx/LICENSES.md`), provenance summary, project archive path.
Never upload. Never promise monetisation, claim-proofing or views. The user must listen to the audio before publishing.
