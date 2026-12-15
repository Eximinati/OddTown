# Oddtown Studio — Research-Based Production Guide

Synthesized from official YouTube documentation, `bounce/STYLE.md` / `BOUNCE_ANIMATION_GUIDE.md`, and light-novel/animation craft principles.

---

## 1. Short-Form Storytelling Rules (~30s Shorts, 9:16)
1. **Frame-1 Visual Hook (0–2.5s)**: Motion must fill the frame within the first 6 frames (`>= 2.5` studs actor/prop displacement in 1.0s). Open at the *payoff* or active firing of the premise, understandable with sound off.
2. **Curiosity Gap & Story Compression**: State the concrete rule + immediate consequence in sentence 1 (`<= 16 words`). Cut exposition; show rather than tell.
3. **Escalation & Rehooks**: Introduce a meaningful shift every 4–6 seconds (discovery -> test -> complication -> ticking clock -> last-second pivot).
4. **Satisfying Payoff / Twist**: End on a concrete visual callback or reversal on the final beat—no lingering morals or "subscribe" outros.
5. **Mobile Composition (1080×1920)**: Place subject head tops ~33–35% from top of frame (`shots.py` default); keep center-lower band (`61%` down) unobstructed for single-word lowercase Fredoka Bold captions (`post.py`).

## 2. Long-Form Storytelling Rules (5–10 min Episodic Light Novel)
1. **Episodic Quest / Mini-Arc Structure**: Each episode resolves one concrete localized crisis/discovery while advancing the overarching mystery (*Oddtown — The Forbidden Protocol*).
2. **Gated World-Building**: Reveal rules through character tests, consequences, and diegetic terminals/boards rather than lore dumps.
3. **Continuity Tracking**: Log character knowledge, unlocked protocols, physical damage/props, and relationship shifts in `series/forbidden-protocol/continuity.json` after every episode.
4. **Scene Transitions & Cliffhangers**: Use motivated visual bridges (location establishing shot, prop callback, audio sting) and end episodes on an intriguing question or unexpected protocol trigger.

## 3. Animation Direction (Expressive Motion, Even for Robots)
1. **Speed Contrast + Damped Springs**: Fast 1.5–3 frame pose-to-pose snaps (`30 fps` reference) landing on a spring (`std` 15% overshoot, `pop` 47%, `light` 5–11%) rather than mushy linear/slow ease-in-out.
2. **Overlap & Follow-Through**: Face swaps 1 frame *before* body; head & arms lag +1 frame behind torso; carried props trail by 1.5–2 frames.
3. **Alive vs. Dead Contrast**: Living characters always retain subtle idle drift (`±1–2°`); dead/powered-down/frozen bodies hold exact zero motion.
4. **Readable Silhouettes & Weight**: Keep limbs clear of torso silhouette; counter-swing legs during torso pitch (`pitch_legs`) so planted feet never skate.

## 4. Cinematography Rules
1. **Cut Rhythm**: Cut every 1.0–2.5s (max 3.0s) in Shorts; motivate camera moves (exponential ease-out `0.85/fr` into steady drift).
2. **Framing & Screen Direction**: Respect the 180-degree line during two-character dialogues; use `wide` for spatial staging/gags, `medium` for action, `close` for emotional turns, `ground` low-angles for reveals/threats.
3. **Blocking Validation**: Always pass `make_video.py check` (`0 problem(s)`): zero `BACK` (`>70°` off-face), `BLOCK`, `INSIDE`, `EDGE`, or `TINY` flags.

## 5. Audio Production
1. **Local TTS & Alignment**: `edge-tts` (`en-US-AndrewNeural`) or offline `kokoro-onnx` (`Apache-2.0`, 82M params, CPU-fast) -> silence tightening -> `pocketsphinx` forced alignment (`timings.json`).
2. **Mixing & Mastering**: Sidechain/envelope duck music bed (`-21 dB` under voice); layer foley footsteps per floor surface + story SFX (`+5 dB` peak over voice RMS); compress (`3:1`) and loudness-normalize to `-14 LUFS`, `-1 dB` true peak (`audio_tools/mix.py`).

## 6. YouTube Monetization & Policy Compliance
1. **Originality & Reused Content**: All scripts, staging, animations, and voiceovers must be originally authored; avoid templated/repetitive low-effort uploads (YouTube Inauthentic Content policy).
2. **Synthetic / Altered Content Disclosure**: Official YouTube policy requires disclosure when synthetic media depicts *realistic* people/events a viewer could mistake for real; clearly stylized/animated 3D cartoon worlds do not require realistic-media disclosure unless realistic voices/likenesses of real people are simulated.
3. **Audience Classification (COPPA / Made for Kids)**: Classify accurately per episode. Story-driven light-novel mystery aimed at teens/general animation audiences (complex plot, mild peril, serialized lore) should be marked **Not Made for Kids** if not directed primarily at young children—preserving comments, playlists, and personalized ads. Avoid mislabeling kid-directed content.
4. **Copyright**: Zero uncleared music/SFX/models. Track every asset in `assets/manifest.json`.
