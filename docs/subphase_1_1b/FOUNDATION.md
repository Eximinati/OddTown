# Subphase 1.1B — working art-direction foundation

Status: draft, pending user review. Checkpoint 282a776. C1 (H1/F1) is the recommendation; C2 (H2/F2) remains an alternative. Neither is approved. These conventions are proposals, not evidence of achieved quality.

## Identity and inheritance

Oddtown is a working studio name, not a mandatory channel identity. Make original, emotionally legible stories with appealing characters, intentional staging, coherent materials and commercially cleared inputs. Voice: curious, clear, playful when appropriate; genre may change. Avoid generic primitive assemblies, undifferentiated gloss, arbitrary detail and effects that obscure acting. Story begins promptly; intros are optional and short.

Studio sets provenance, safety, evidence and quality gates. Style sets its geometry, face and movement language. Series sets audience, genre, palette, branding and world rules. Scene selects a mood and shot within that continuity. A series may override artistic defaults; it may not override commercial clearance or claim approval. Record deliberate deviations and compare against the relevant approved baseline.

| Style | Initial identity proposal; all pending |
|---|---|
| 01 Blocky | Architectural square masses, visible planar breaks, deliberately graphic joints. |
| 02 Roblox-like | Readable avatar silhouette, simplified block body, softened head, graphic face and sculpted hair. |
| 03 Fantasy | Species-specific anatomy, crafted shapes, costume layers and magical material vocabulary. |
| 04 Robotic | Mechanical articulation, engineered panel breaks and optional display expressions. |
| 05 Voxel | Explicit grid, stepped silhouette and discrete material blocks; avoid smoothing away the grid. |
| 06 Faceless | Identity through silhouette, posture, costume and gesture; eyes and mouth are not required. |

## Style 02 design direction

Keep head/body relationships stable within a character, and establish ratios from the chosen approved model rather than inventing universal numbers. Large head and broad body give immediate avatar recognition; hair, clothing and accessories provide distinct secondary silhouettes. Separate limbs and props in silhouette. Rounded head, structured torso and varied hair clumps should form a coherent hierarchy; bevels alone do not supply appeal. Vary clump size and direction, keep crown, temples and nape connected, and review front, profile and rear. Prevent a uniformly glossy helmet. Clothing should have a readable major silhouette, then selectively add collar, cuffs, pockets and seams appropriate to shot scale. Use geometry for silhouette, color for broad panels, roughness for fabric response, normal maps only where close shots justify them. Keep feet grounded and joints readable.

Face identity, emotion, gaze, blink and speech are independent states. Preserve each family's neutral placement and line character across expressions. Design intensities and transitions before multiplying variants; test front, three-quarter and phone-size views. Explore layered eyes/brows/mouth with a hybrid fallback where seams or occlusion make layering fail; compare with complete textures for filtering, combinatorial cost and angle stability before choosing. Narration must not drive a character's mouth. The next phase should prototype a small expressive set and compositing interactions, compare C1 and C2 without modifying their originals, and request user review before expansion.

Character records should identify stable ID, style, head, face, body proportions, skin material, hair, palette, wardrobe and accessories, personality, movement, voice, capabilities and outfit continuity. Do not invent missing Kai details; extract and verify them from his actual asset before a sample is accepted. Faceless and robot capabilities must not require a humanoid mouth.

## Color and materials

Palette is story-specific: assign dominant, supporting, neutral and focal accents; hold saturation for story emphasis and check character/background separation in grayscale. A color script records beat, emotion, palette, light motivation, exposure and transition. Skin tones remain stable in character identity, while lighting legitimately changes their appearance. Hex codes are display-referred sRGB references, not scene-linear shader values. Convert sRGB to linear before supplying linear values; document view transform, look, exposure and light when comparing. Proposed baseline: Blender AgX, exposure 0, with intentional per-scene adjustments; final appearance is render-dependent.

Material tests should compare a shared neutral light and a motivated scene light. Skin uses soft broad highlights; hair uses directed, broken highlights; cotton is diffuse and matte; denim adds restrained weave; leather has broader specular and subtle grain; plastic is smoother; painted wood retains a painted surface with edge cues; natural wood has directionally consistent grain; metals use metallic response and material-specific roughness; glass needs controlled reflection and transmission; ceramic has smooth glaze; paper and chalkboard are matte; concrete and stone have larger irregularity; painted walls and flooring need scale-appropriate variation; vegetation avoids identical leaf color; emissive magic must preserve form and not clip the image. Values must be calibrated in Blender 5.3 renders, not presented as validated presets.

Use sRGB for color textures, Non-Color for roughness, normal and masks; label maps by asset, variant, channel and resolution. Align UV texel density to shot importance, prevent stretched patterns, and test filtering at target output. Share materials and textures, start with small textures and increase only for demonstrated close-up need; measure memory on target hardware. Source licenses and dependency licenses individually in assets/manifest.json; unknown rights block publishable use.

## Environment and shots

For the classroom, plan a teacher zone, sightlines to board, desk access, doors and window daylight before dressing. Use character-relative furniture, clear paths and interaction space. Establish architectural trim, believable construction and a few story-specific signs of use; group details instead of scattering duplicates. Background assets need silhouette and broad color; interactive assets need contact surfaces; close-up assets need construction and surface cues; hero props need bespoke detail and readable story function.

The existing daytime image `renders/phase_0_5/classroom_and_hero/classroom_daytime.png` shows a large uninterrupted floor, dark board and comparatively flat wall, with hard simplified trim and limited material differentiation. Framing removes much furniture from this view; more objects alone would not fix its lighting, detail hierarchy or composition. Evaluate wider and reverse angles before generalizing. Rebuild is deferred.

Light from plausible windows and fixtures; use fill to preserve expression, soft contact shadows for grounding and controlled rim only when separation needs it. Daytime, golden hour, indoor night, comedy, drama, mystery, horror, discovery and action should vary motivation and contrast, not obscure unfinished geometry. Establish screen direction and eye lines before shot/reverse-shot; use wide shots for geography, medium for acting, close-ups for emotion, inserts for story objects, and reveals for controlled information. Choose camera height and lens for intent, and use movement only when motivated. For portrait and landscape, reserve captions according to actual platform overlays and test a phone-size output; never assume one fixed safe zone covers all platforms.

## Movement, effects, typography and sound

Use anticipation, timing, spacing, weight, follow-through and grounded contact in service of intention. Confident, nervous, energetic, calm, analytical, mischievous, strict and mysterious personalities should differ in posture, gesture amplitude, reaction delay and transitions; avoid stereotypes and apply individual direction. Effects communicate cause, scale and duration; their palette and cost belong to the series, and their brightness must not conceal the action. Use readable licensed fonts with strong contrast and restrained outlines; world graphics are physical story elements, overlay captions are editorial. Verify exact bundled font license evidence before production use. Dialogue takes priority over music and effects; use ducking, controlled transitions and intentional silence. Set loudness targets per delivery platform after measuring; no universal loudness value is assumed here. Verify voice, music and effects rights separately.

## Review and provenance

Statuses: unacceptable (unreadable or broken), prototype (idea visible, major gaps), improved/unapproved (progress without sign-off), production candidate (evidence and technical checks complete), user-approved (explicit user decision). Review silhouette, proportions, faces, hair, clothing, materials, environment, light, composition, motion, story, technical correctness and rights independently. Never translate technical success into artistic approval. Compare matched camera, lighting, color management and output size against the last approved baseline. Record component/version, commit, evidence, user rating only if supplied, decision, limitations and next action. Asset manifest remains authoritative; add creator, source, license evidence, version, hash, modification history, dependencies, scale and compatibility to its entries as applicable.

## Research and references

Established workflow: visual development aligns shape, composition and emotion with story ([Disney](https://www.disneyanimation.com/process/visual-development/)); color scripts track emotional flow, staging and light ([Ralph Eggleston](https://www.productiondesignerscollective.org/how-do-you-define-production-design-for-animation/)); modeling and look development must coordinate with rigging and animation ([Disney modeling](https://www.disneyanimation.com/process/modeling/), [look development](https://www.disneyanimation.com/process/look-development/)). [Pixar's pipeline](https://sciencebehindpixar.org/pipeline/story-and-art) describes color scripts and story artwork. [Blender color management](https://docs.blender.org/manual/en/5.0/render/color_management/displays_views.html) documents exposure and view transforms. [Disney's procedural trees paper](https://media.disneyanimation.com/uploads/production/publication_asset/54/asset/tangledProcTrees.pdf) shows concept-to-procedural-to-final production stages. External artwork is reference only, not production content. The project-specific conventions above are proposals rather than claims that these sources prescribe them.

## Remaining evidence before this phase can be completed

Build and inspect the requested studio, six-style, Style 02, palette, proportions, environment and composition boards; inspect actual external visual sheets and color scripts; render material swatches using Cycles CPU; document Kai and a scene from real data; validate palette/config override handling; inspect supported Antigravity configuration and install a concise skill; produce a complete component and approval registry. Four failed host EEVEE tests yielded no frames: do not infer performance from them. R1 remains separate.
