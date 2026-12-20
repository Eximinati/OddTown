# Card: Three.js rendering (planned; not implemented yet)

Blender and Three.js are both approved first-class renderers (R9). The renderer is chosen independently of the visual style.
Today only Blender renders. The shared frame data is ready (Bake v2, `docs/BAKE_V2.md`); the renderer is next. Never claim a Three.js render.

What you can do now for a Short meant for Three.js:
1. Produce it exactly as `production.md` up to a checked plan.json (`make_video.py check` = 0). The story, bible, plan and voice are
   renderer-independent.
2. Record the choice: `python tools/oddtown.py project new <name> --renderer threejs ...`. From then on `make_video.py preview`
   and `final` refuse to draw with Blender. A Blender reference preview is drawn only when the user asks for one
   (`python make_video.py preview <name> --blender-reference`, R8 budget applies); a Blender final needs the user to change the
   video's renderer to blender.
3. List what Three.js would need for this story as a capability report (R6), using `docs/RENDERER_MATRIX.md`; do not
   build a Three.js renderer or a new animation engine.
4. The benchmark plan (`docs/THREEJS_BENCHMARK.md`) decides performance, suitable use per machine and priority, never whether the user
   may choose Three.js. A slower first result is reported honestly and improved incrementally.

Installs for the benchmark happen only inside its isolated folder, with the user's yes (R2).
Gates: R2, R6, R9, R13.
