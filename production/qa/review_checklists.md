# Review checklists (what each gate really proves)

**Story:** the hook is visible in 1 s; every line is showable; the rehook lands; the ending pays a cost; script words == plan == narration (`script check`).
**Staging:** `make_video.py check` = 0 (or every waiver is visible and told to the user); stills of the hook, each new prop/effect beat and a wide LOOKED AT (faces readable,
effect visible, text not clipped, no one blocked or tiny).
**Direction:** watched on mute, every line still makes sense: the town is shown when the line says town, a new name is a shot of that
person, a speaker is seen speaking, a feeling is readable on a face, nobody walks backwards for no reason (`../direction/performance.md`).
**Render:** 540x960 preview, frames complete, contact sheets `sheet_*.jpg` sampled; digests recorded (`frame_digests`) so a changed frame cannot be reused silently.
**Audio:** `audio_qa.py` numbers; the model cannot hear: the USER listens. Captions match the words (`subtitles.srt`).
**Commercial:** `python bounce/core/provenance.py <clip> --mode commercial` (every actor, set, prop, face, voice). The only open item is usually the voice: own recording or a
cleared provider. A preview with a diagnostic voice is labelled "diagnostic".
**Visual critic (premium or stubborn problems):** ask a fresh reader to name what is wrong in each still before telling them what to look for.
**Director mode:** `python tools/director.py check <name> --stage final`: every prompt requirement implemented, verified,
deferred (user's words) or blocked; six evidence items looked at; ten visual gates each with evidence and a note.
**Not provable by code:** taste, humour, whether the story is good, whether it sounds right. Say so; never record an approval the user did not give in their own words.
