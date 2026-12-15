# Subphase 1.2 · Expression implementation specification

Start after user review. Use C1 as the recommended diagnostic baseline and C2 as the independent alternative unless the user directs otherwise. Match [Sheet C](../../renders/phase_1_1/sheet_C_final_candidates.png) and [Sheet D](../../renders/phase_1_1/sheet_D_expression_compat.png). Keep originals and render parameters versioned.

## Art direction and state model

Pin neutral eye centers, eye footprint, brow budget and mouth inset per family. Keep F1 close-set ink pills and arc identity. Keep F2’s distinct brows and mouth interior. Limit hue accents to motivated intensity and keep the family at full expression. Use changes in mouth corners, opening and brow angle before adding features. Offset one brow or mouth corner for confusion, suspicion or a smirk. Give surprise raised brows and a modest round mouth, fear pinched inward-up brows and a tighter mouth, and shock a wider silhouette with a longer hold. Separate happy arc from laugh with a wide open smile and curved eyes. Anger leans brows inward and narrows eyes. For intensity author low and high keys for a subset; compare confusion/anger and surprise/fear/shock at the same scale. Use a closed/blend/open blink around gaze breaks or phrasing; fewer blinks during a locked alarm beat. F1 can shift head or whole eye footprints subtly where pupil-based gaze would change the identity. Retain feature gutter at ¾ without spill onto profile.

| State | Ownership and resolution |
|---|---|
| Neutral identity | Character head/face family, UV placement and graphic weight |
| Emotion | Named, timed key with intensity and authored transition if needed |
| Gaze | Bounded direction with head lead or follow, plus family-specific use of pupils |
| Blink | Overrides eye opening while preserving positions and brow composition |
| Speech | Dialogue-only active speaker and timed mouth states; emotion still drives brows, eyes and the resting mouth |
| Accent | Explicit allowlisted visible accent for a family and intensity; off by default |

For speech prototype rest, open, wide, rounded and closed-lip silhouettes. Use a hold before returning to rest and verify speaker handoff. Start with authored reaction changes over 2–4 frames at studio fps where the performance calls for a snap; quiet turns can use one transitional drawing. Use discrete changes where interpolation deforms the ink. Blink + eye gaze, dialogue + fear, accent + strong emotion, neutral return and overlapping speakers require composed tests.

## Implementation sequence

1. Trace `Actor.face`, `face_at`, the per-frame bake and the head material-image callback in `bounce/render/blender_render.py`. The current contract is discrete full-image keys. Capture a reproduction with a neutral key and an old named face before designing new inputs. Trace the explicit dialogue lane or add a small optional prototype input if the dialogue lane is absent. Timeline sanitization should reject unknown actor IDs and unregistered states and retain old face keys.
2. Use the existing UV approach and `blender/style02_faces_v11.py` where applicable. Prototype neutral, joy, anger, surprise, fear, confusion and high shock. Keep identifiers and art under versioned names. Choose one representative pair of methods for an apples-to-apples still comparison.
3. Full textures are a reliable authored control and backward-compatible fallback. Layered eyes/brows/mouth reduce combinatorial authoring and support independent states but expose alpha filtering, bleed and draw-order risks. Preferred experiment is a hybrid that composites registered transparent layers into cached full-face images keyed by family and resolved state, with bespoke full images for exceptional expressions. Measure cache size, repeated-state reuse, rerun determinism and edge stability before selecting the implementation. Share masks/UV padding and verify texture sRGB plus alpha, avoiding double premultiplication.
4. Author dialogue-only mouth keys beside narration and prove silent listeners keep their emotional rest state. Make blink preserve brows, and preserve emotion/gaze through speech. Retain explicit old full-texture behavior when no optional state is authored.
5. Run the relevant clip check and render matched Cycles CPU front, both ¾, profile boundary and the existing 180 px study sizes. Record camera/pose/color settings, face-path lineage, engine cost and failures. Review timed transition strips at frame steps and a full-size still with live caption guides. Present compact evidence, including verified neutral pairs and conflicting-state checks, for user approval before expansion.

The current clip spec remains a compatible source. Technical acceptance requires deterministic routing, fallback, correct active speaker, UV stability and clean validation. Artistic acceptance requires the user’s judgment of identity, emotion distinction and mobile readability. Scope ends with the proof and choice of approach.
