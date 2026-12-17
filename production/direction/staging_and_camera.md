# Staging and camera (the rules `make_video.py check` enforces, with how to satisfy them)

What to show for a line (feelings, gestures, poses, which shot and why): `performance.md`, next to this file. Read that first.

Full rules: `bounce/STORY_PIPELINE.md` (read it before staging); shot catalogue: `python tools/oddtown.py assets --category camera`; verbs:
`--category animation`.
- **Face rule (Style 02):** faces are flat pictures. A subject must face within 70° of the lens or `BACK`/`SIDE` fires. Students facing the board are filmed from the
  board side; a teacher facing the class from the back of the room. `world_az`: az = actor yaw puts the camera in front of the actor; facing = (-sin yaw, cos yaw).
- **Cuts:** a cut every 1-3 s, none over 3 s of the same shot; hook beat has motion in the first second.
- **Insert shots** need `prop:<name>` (or a board). Close text: keep inside the safe area; the TEXT check measures cut-off.
- **Blocking:** no actor hides another (OCCLUDED/BLOCK), no body overlaps (spread by ≥ 1.0 stud), nothing tiny (INSIDE/size check), no ceiling-dominated frames (el ≤ ~30°), no exterior sky in an interior.
- **Continuity:** every beat is a fresh scene: re-specify held items, glow, chalk text, clock times in each beat that shows them.
- **Landscape:** `"aspect": "16:9"`; wide two-shots and groups are cheap; close-ups need less headroom.
- **Stills first:** `python bounce/tools/story_still.py <clip> <beat> <seconds> --out <dir>` (~25 s each, one Blender job). Read the image. Fix before a full preview.
- If a plan cannot pass `check`, change the staging, never the check (the engine's checks are the contract).

## Physical coverage

The picture engine's visual-coverage report warns when narration names a physical action but the beat has no matching
verb, prop or effect. It does not replace artistic judgment. Cover important events with a readable action sequence:
anticipation, action, impact/consequence, and reaction. Reuse continuous actor state across camera shots when possible.
Do not reset an object or prop at every cut.

Derive shot lengths from the action and narration, not a universal three-second rule. Use wide establishing views,
motivated inserts, scale comparisons and reaction shots when they reveal information. Treat repeated raised-arm poses,
floating labels and generic cyan/orange glows as failures until a still proves otherwise.
