# Shots, performance, effects, graphics and sound

## Camera and editorial · 1.10

Board geography, screen axis and beats before setting lenses. Keep actors on consistent sides of the 180° line and match eyeline heights and directional movement. Re-establish via a wide, a neutral on-axis shot or a visible camera/actor move before crossing. For focal length examples assume a 36 mm horizontal sensor fit. Start at 24–32 mm for spatial views, 35–50 mm for shared or medium shots, and 55–85 mm for close shots. Move camera distance to set perspective and use focal length to refine coverage. Use eye height for peer dialogue, lower or higher views when story power or geography warrants. Check edges, prop silhouettes, headroom, lead space and parallax. Use depth with planes and value first, shallow focus only where the shot’s information allows.

| Shot | Story task |
|---|---|
| Establishing / wide | Show route and screen axis, or isolate a full-body action and its consequence |
| Medium | Keep torso, hands or prop and face in a shared read |
| Close / extreme close | Isolate a reaction or one essential clue; use the extreme for strong information hierarchy |
| Over-the-shoulder / reverse | Keep shared axis and reciprocal eyes; avoid blocking the speaking mouth |
| Reaction | Show what changed internally and let the performance settle |
| Insert | Identify a meaningful object or reveal one legible detail |
| Reveal | Withhold the result through composition, then release it on a glance, light change, motion or cut |

Comedy needs setup, payoff and reaction with room for hold. Suspense favors controlled information and offscreen lead space. Horror establishes geography and lets negative space hold tension. Drama preserves reciprocity and reaction time. Action preserves direction and readable contact, with a reset after disorientation. Dialogue cuts on intent, handoffs or interruption. Magical reveals show source, audience reaction and consequence, in the order that preserves discovery. Use moves to track, reveal or change relationship. Let static shots hold a meaningful beat. Assemble rough cuts with timed dialogue and silence. Cut on new information or useful action continuity, and choose J/L sound overlap when it clarifies a transition. [Composition board](../../renders/phase_1_1b/07_camera.png).

Portrait favors layered depth, z-axis blocking and vertically staggered subjects. Landscape permits lateral relationships and wider establishing frames. Reframe from the same beat for both, with captions/actual platform overlays visible in preview. The token insets are left/top/right/bottom proportions and are proposals for a first mockup. Burn proof at phone size around 360 px wide, check detail against bright and dark backgrounds, and adapt path and caption zone when a face, hand or hero object enters it.

## Animation and personality · 1.5

Stage intent in a readable key pose. Anticipate action with an opposite shift or held gaze. Space keys to communicate acceleration, weight and resistance; transfer weight before lifting the foot and align soles with the surface. Use overlap for the arms and head settling at different times. A secondary action should reinforce the main intention and preserve the silhouette. Include pickup, grip, impact and release poses for props. An idle can breathe subtly or track the other actor, with a clear baseline and no constant bobbing. Record rhythm, asymmetry, range, reaction delay, directed eye/head and gesture priorities for each character. Store those as performance notes alongside the existing move names.

| Direction | Stance and walk | Gesture and transition |
|---|---|---|
| Confident | Open stance and steady purposeful stride | Direct head lead and measured gestures; quick decision, steady hold |
| Nervous | Narrower support and hesitant steps | Guarded hands, small head checks and delayed commitment |
| Energetic | Forward balance and quick pickups | Larger gestures with decisive stops, quick reaction then overshoot settle |
| Calm | Stable weight and unhurried stride | Economy, soft release and measured breath |
| Analytical | Pause to observe before shifting | Eye/head lead, precise pointing, brief consideration before speaking |
| Mischievous | Off-center stance with purposeful approach | One-sided gestures, held glance and sharp payoff |
| Strict | Upright posture and firm stops | Compact direct cues, stable head and controlled emphasis |
| Mysterious | Balanced silhouette, predictable weight and delayed arrival | Sparse gesture, timed gaze and quiet pauses |

Use the existing pose and bake system. In 1.5 compare walk, stop, idle and a prop interaction at the studio fps with side/¾ evidence. Character direction can differ per scene as the character’s emotional trajectory changes.

## Effects

Describe cue, trigger, source pose, local scale (relative to hero prop/actor), peak, decay, end state, palette role, spill and best fallback. Magic activation reads charge → event → residue. An appearance or teleport needs a start/end mark, screen geography and readable silhouette. Disappearance clears the source last if it is the clue. Glowing objects keep shape at peak. Impact gets a short contact flash, weight cue and decay. Speed streaks follow the vector and release at rest. Particles and weather use depth layers and occasional motivated light. Transitions should follow point of view or time. Emotional emphasis can use a simple graphic accent cleared for the series. Keep footprint around the source, brighten only the necessary area and evaluate at final scale.

Voxel effects preserve stepped units, robots use defined signals and planar spill, fantasy can use layered runes with tangible light, Style 02 favors a clear graphic shape plus contact cue, and faceless styles may use a costume or pose accent. Establish a zero-volume fallback, instance particles, limit transparency overdraw and keep bloom intensity bounded by silhouette. No performance benchmark is implied.

## Typography, captions and channel graphics

Proposed defaults live in [tokens](tokens.json). Use Fredoka Semibold/Bold for friendly narration and Montserrat Bold/ExtraBold for headlines or timers where the series calls for it. Face-legible weight, clear counters and differentiated glyphs matter at small scale. Set caption size relative to the short edge. Use white or light fill with a dark outline and modest shadow if needed. Reserve one high-contrast highlight for emphasis and test grayscale. Keep captions short and allow phrase grouping when single words become distracting. Use left/right placement logic for landscape two-shots and a stable open region for portrait. Apply the insets as guides and override per shot based on faces, props and delivery UI. Key countdowns to meaningful beats, use tabular figures or fixed digit widths and test the last digit. Make graphic titles briefly readable after the hook. Use subdued, separated episode numbers and thumbnail text only where it adds the missing premise.

World graphics such as board writing and interfaces belong to the set with perspective, viewing distance, occlusion and light. Overlays remain screen-space and follow graphic hierarchy. Match interface accent to story color and avoid exposing a clue before the intended reveal. Verify the exact distributed font and its notice, covering substitutions and localized glyphs. Source rights and local findings are in [Research](RESEARCH.md).

## Audio identity

Record the narrator persona, pace and distance, then each character’s vocal placement, articulation, emotional range and cadence. Keep separate tracks for narration, actor-ID dialogue, room tone, Foley, score and effects. Test silence as an intentional gap before a reveal and leave room tone below natural pauses. Tie Foley to grips, steps and impacts, use ambiences to establish place, and layer effects by story scale so one sound leads. Sound bridges can carry a location or transition. Use sidechain or timed ducking below speech, release with the phrase and check consonants and mix in mono and on phone speakers. Preserve transients in the impact tracks and check the encoded master for clipping. Existing local mix uses −14 LUFS, −1 dBTP and LRA 5 as a workflow starting point. Measure integrated loudness, true peak and speech clarity against the actual delivery spec.

Only an authored dialogue clip assigned to an actor emits speaking states. Narration, music and effects leave characters at their authored emotion/rest. Keep voice/model licenses, performer permissions, score and each SFX source as separately auditable records. Use existing local audio tooling and cached narration/alignment. Confirm reuse rights for selected generated speech or voice weights before release.
