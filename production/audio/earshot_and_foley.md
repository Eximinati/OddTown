# Sound effects and Earshot (evaluated 2026-12-05; decision: DEFERRED, with reasons)

What it is (read from the repository README and file tree, `Leonxlnx/earshot`, MIT licence, last push 2026-11-22): a CPU-only generator of sound effects,
922 designs rendered by code, 309 learned from CC0/public-domain recordings (each credited in its own CREDITS.md), `earshot make "<words>"`. Install by
`pip install git+https://github.com/Leonxlnx/earshot` (NOT PyPI: that name is another project); numpy, scipy, soundfile, soxr, numba (~350 MB), no model download.
Why it fits: free, local, CPU, no GPU contention, a catalogue that includes footsteps, chalk-like foley, room tone, whooshes, chimes.
Why deferred: (1) this project already ships verified sfx in `assets/sfx` with a licence file and a manifest entry per sound, enough for Test A and the next several videos;
(2) installing ~350 MB of packages needs the user's approval (large download) and nobody asked for new sounds yet; (3) the per-sample CREDITS.md files have not been read
here, so no catalogue sound is cleared for commercial use; (4) its listening features use a model (extra download) we do not need.
When to adopt: a story needs a sound `assets --category "sound effect"` lacks. Then, with the user's OK: install into a venv, generate the sound, read the CREDITS.md entry for
its source recordings, add a manifest entry (with the generating command and hash), and lock it. Until then, do not claim it is part of the pipeline.
Existing sfx catalogue: `python tools/oddtown.py assets --category "sound effect"`.

## Update 2026-12-16: installed (user asked)
Venv: `D:/3d_animation_videoo/tools/earshot/venv`, models in `D:/3d_animation_videoo/tools/earshot/home`. Use it with `EARSHOT_HOME` set to that folder and `EARSHOT_OFFLINE=1`, e.g. `<venv>/Scripts/python -m earshot describe file.wav`. Its answers are a model's description of the sound, not a human listen.

## Music, effects and the screen beat

- Sound is part of the script (read the Sound section of `bounce/STORY_PIPELINE.md`): name the music mood for each turn of the
  story, the sound effects, and the few moments that deserve a screen punch (`hit`). If a mood or effect is missing, ask the user
  for it; never substitute a weaker one.
- Before previewing, run `python tools/sounds.py <clip>` and clear every PROBLEM it lists.
