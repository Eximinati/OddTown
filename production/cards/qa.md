# Card: quality control

Before showing a preview, and again before a final.

1. Automatic: `python make_video.py check <name>` = 0; `python tools/oddtown.py bible check <name>`; `python tools/oddtown.py script check <name> --require-plan`;
   `python tools/sounds.py <clip>`; `python tools/audio_qa.py <file>`; `python tools/check_clearance.py <clip>`.
2. Pictures: the contact-sheet questions in `preview.md`, step 5, from pictures you opened (R13). A technical pass is not
   artistic approval (R1). Director mode: `python tools/director.py check <name> --stage final`.
3. Story: `production/qa/review_checklists.md`; originality (`production/writing/originality_review.md`, R11).
4. Before a final (R7): `python bounce/core/provenance.py <clip> --mode commercial`, `python tools/character_status.py --check`,
   approvals of look, audio and final in the user's words (R1). Never weaken a gate to pass it.
5. Report: what was verified, what was not, what the user must decide (R13).

Gates: R1, R7, R11, R13.
