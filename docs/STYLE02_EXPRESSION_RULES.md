# Style 02 F1 Expression Rules

## Visual direction

- Keep the F1 close-set dark pill eyes and the existing neutral mouth geometry as the identity anchor. Do not add pupils, eye whites, or cheek decoration to the everyday face.
- Build emotion from the eye silhouette, brow angle/height, mouth silhouette, and left/right asymmetry together. Keep line weight and feature spacing consistent across states.
- Reserve white eye fields for one-off high-intensity reactions; retain large dark pupils and the same ink outline. Compare them against enlarged dark pills at final camera size before adopting them.
- Surprise is raised brows and open eyes with a modest round mouth. Shock adds a wider eye silhouette and longer mouth hold. Fear turns brows inward/up and tightens the mouth; do not reuse the surprise face.
- Confusion uses mismatched brows/eye heights and a questioning mouth. Suspicion uses one raised brow, lowered lids, and a nearly flat mouth. Annoyance narrows; anger adds inward brow pressure; fury changes the whole eye and mouth silhouette.
- Happiness is a broad relaxed curve. Excitement opens the mouth and lifts the brows. Laughter closes/curves the eyes and uses a broad open smile so it cannot read as shock.
- Prefer authored discrete in-betweens for graphic decals. A fast reaction may change in 2–4 frames, then hold long enough to read; quieter emotional changes should pass through one motivated intermediate face. Avoid frame-by-frame expression chatter.
- Blink as a brief closed-eye beat between phrases or during a gaze reset, with irregular intervals. Do not force a blink over a held shock, fear, or speaking emphasis. Pair gaze changes with head turns when the decal design cannot support a clean eye shift.
- Voiceover is not character dialogue. Only explicitly assigned dialogue should animate the active speaker's mouth; use a small authored mouth-state set and leave the emotional eye/brow design intact.

## Current engine contract

`Actor.face(t, name)` stores sorted `(time, name)` keys. `face_at(t)` selects the latest key at or before the sample time. `Scene.bake()` writes that identifier into each actor's per-frame state; `bounce/render/blender_render.py` swaps the head material image in `frame_change_pre`. This is a discrete decal swap, not a blend-shape system. The face directory and accepted identifiers must agree with the renderer's face lookup.

The current `Actor` API has no interpolation, gaze, blink scheduler, or dialogue mouth channel. Author expression changes as explicit face keys; do not imply a transition where the renderer only swaps images.
