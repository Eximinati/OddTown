# Report: assets and credits, render times, and the story flow

17 December 2026. Three parts:

1. Are all the assets ours? (audit item 4)
2. How long a video really takes to draw (audit item 11)
3. Does the novelist's work reach the screen? (audit item 13: **report only, nothing has been changed**)

---

## 1. Are all the assets ours?

**Most of them are. Some are not.** How this was checked: every entry in `assets/manifest.json`, the files on disk, git history,
and lookups of actual item numbers against Roblox's public catalog.

| What | Ours? | Evidence | Credit needed? |
|---|---|---|---|
| Characters in the seven looks and the murim cast (heads, faces, hair, clothes) | **Yes** | Drawn by code in `blender/`. All 115 manifest entries marked "Original" point at a source file that exists. | No |
| Newer places and props built in code | **Yes** | Same as above. | No |
| **33 older characters** in `assets/avatars_classic/` | **No** | Each one is assembled from Roblox catalog item numbers. See the lookups below. Added by the original author of the engine, 27 Nov 2026. | **Yes** |
| **Older school and town places** (`bounce/render/sets_school.py`) | **No** | They load about 25 community models from Roblox (`assets/models/`): bus, desks, benches, houses and more. See below. | **Yes (recommended)** |
| The engine's starting code | **No** | It began as Town Story Engine by CocajolaOffical, MIT licence. Free to use, change and sell. | Not in videos. Keep the `LICENSE` file. |
| Sound effects in `assets/sfx/` | No, but free | Kenney (CC0) and BigSoundBank (free for commercial use; don't resell the raw files). | No |
| Ground textures | No, but free | ambientCG, CC0. | No |
| Caption fonts | No, but free | Fredoka and Montserrat, SIL Open Font License. | No |
| `sad_piano10`, `happy_hopeful`, `epic_titans` music | No, but free | Listed as CC0 by the library they came from. | No |
| **`phonk_m3FdDWZ36DI` and `phonk_noVxce8ajD4` music** | **No** | By Alex-Productions, CC BY 3.0. The licence text saved next to each file says: *"you must include the following in your video description"*. | **Yes, required** |
| **3 songs in `Sounds/background music/`** | **Unknown** | No artist, no licence. `I'll Be The One.mp3` was exported from Clipchamp. `Ts Pmo.mp3` has the file signature of a track saved from a streaming site. | **Don't post with these until you know where they came from** |
| **`assets/music/suspense_bg1.mp3`** | **Unknown** | Added to the music library today by another session. It is a byte-for-byte copy of `Sounds/background music/bg1.mp3`, one of the three above, and is the track for the mood `suspense`. Later that day the owner said "it's copyright free", so it is cleared on their word (no licence page checked, artist unknown). | No credit known |
| 11 short sounds in `Sounds/*.wav` | **Unknown** | No source recorded (the README says so too). | Check before posting |

### The Roblox lookups

| Item in our files | What it is on Roblox | Made by |
|---|---|---|
| `6456894334` (ben's shirt) | [Orange T-Shirt](https://www.roblox.com/catalog/6456894334) | The Simple Clothing Group. |
| `6460587931` (ben's pants) | [grey shorts](https://www.roblox.com/catalog/6460587931) | Corset y2k |
| `5163409072` (dad's shirt) | [Grey Sweater](https://www.roblox.com/catalog/5163409072) | SHOP MORTIFY! |
| `63690008` (dad's hair) | [Pal Hair](https://www.roblox.com/catalog/63690008) | Roblox |
| `9680600452` (the school bus) | school bus | Au_vriel (marked public domain on Roblox) |
| `10904552162` (vending machine) | Snack Vending Machine Mesh PBR | Ligij (marked public domain on Roblox) |

### How to give credit, and where

**Where:** the video's description on YouTube. On TikTok or Instagram, the caption. Nothing needs to appear inside the video.

**What:** copy only the blocks for things that are in that video.

If it uses `phonk_m3FdDWZ36DI` (the artist asks for this exact text, unchanged):

```
Phonk Powerful | Last Call by Alex-Productions
https://youtu.be/m3FdDWZ36DI
Music promoted by http://onsound.eu/
```

If it uses `phonk_noVxce8ajD4`:

```
Phonk Powerful | Ascend by Alex-Productions
https://youtu.be/noVxce8ajD4
Music promoted by http://onsound.eu/
```

(`assets/music/CREDITS.txt` has a shorter, reworded version. The artist's licence says not to change the credit, so use the text above.)

If it uses any of the older Roblox characters or older school/town places:

```
Some characters, clothing and models are from Roblox and its community creators (roblox.com).
Not affiliated with or endorsed by Roblox.
```

If it uses only our seven looks, our places, and the CC0 music: **no credit needed at all.**

### Other situations worth knowing

- **"No Copyright Music" on YouTube does not mean no credit.** It usually means "free if you credit me". That is exactly the case for the two phonk tracks.
- **Credit is not the same as permission for the Roblox items.** Roblox said in 2022 that people can keep making and monetising videos with their avatars
  ([Roblox developer forum](https://devforum.roblox.com/t/update-to-roblox-licensing-program-brand-guidelines/1843674)). Copies of its newer terms reportedly
  restrict "Classic Avatars" off the platform. I could not open Roblox's official terms page to confirm either way (it refused the request).
  For videos you want to monetise without worrying about this, use the seven looks.
- **Publishing this folder is a bigger deal than publishing a video.** If the project goes on GitHub for other people, it hands out the Roblox files and
  the songs in `Sounds/` themselves. Take those out of a public copy.
- **YouTube's "altered or synthetic content" label** is aimed at realistic content. Obviously animated videos are generally reported as exempt. A voice made
  to sound like a real person is not. (This is from third-party guides; check YouTube's own help page before relying on it.)
- **YouTube monetisation has an "inauthentic content" rule** against mass-produced, repetitive videos. This applies to batches of near-identical Shorts
  even when every asset is yours. Different stories and real editing choices are the protection.
- **Voices:** your own recording is yours. Kokoro is Apache-2.0. For the free Edge voice no commercial permission was found. Google AI Studio is allowed in
  this app on your decision; its terms have not been read here.

This is research, not legal advice.

---

## 2. How long a video takes to draw

The old estimate gave the same answer for preview and full size. These are measured from the videos already drawn on this computer
(i7-4790, Intel HD 4600, Blender 3.6), using the finish time of every rendered segment.

| | Sample | Seconds per frame |
|---|---|---|
| Preview, 540x960 | 9,005 frames, 12 videos | about 2 to 4 (some scenes much slower) |
| Full size, 1080x1920 | 2,833 frames, 2 videos | about 8 to 12 |

Cross-check: `n01_aura` (64 s, full size) took 4 h 32 min from start to finished file.

| Video length | Preview | Full size |
|---|---|---|
| 30 seconds | 25 min to 1 hour | 1.5 to 2.5 hours |
| 66 seconds | about 1 to 2 hours | about 3.5 to 5.5 hours |
| 90 seconds | about 1.2 to 3 hours | about 5 to 7.5 hours |
| 2 minutes | about 1.6 to 4 hours | about 6.5 to 10 hours |

`python tools/oddtown.py estimate <name> --res 1080x1920` now works this out from the renders on whatever computer it runs on,
and only falls back to the numbers above on a computer that has not drawn anything yet.

---

## 3. Does the novelist's work reach the screen?

**Update, later the same day: asked "Want me to build A, B and C?", the reply was "Fix anything left." A, B and C are built** (`tools/bible_plan.py`; how to use them is in
`production/workflows/story_bible.md`, section 5). D and E are not built. The findings below are as they were measured before the change.

Short answer: **the novelist is good. Most of what it writes is lost in the step after it.**

Four of your videos have both the novelist's shot list (`bible/production.json`) and the staging that was drawn (`plan.json`). Side by side:

| | aura_test | broom_999 | forgotten_block | moon_pendant |
|---|---|---|---|---|
| Sound effects: written -> in the video | 36 -> **4** | 121 -> 93 | 20 -> **3** | 22 -> **0** |
| Visual effects: written -> in the video | 31 -> **0** | 117 -> **3** | 17 -> 9 | 17 -> **0** |
| Music changes: written -> in the video | 7 -> 3 | 28 -> **0** (no music set) | 2 -> **0** (no music set) | 4 -> **0** (no music set) |
| Props: written -> in the video | 14 -> **1** | 43 -> 31 | 6 -> **0** | 4 -> 2 |
| Dialogue shots: written -> in the video | 1 -> 1 | 5 -> 11 | 1 -> 1 | 3 -> **0** |
| Scenes with the described lighting | **0** of 14 | **0** of 61 | **0** of 9 | **0** of 29 |
| Camera shots: written -> directed | 19 -> 21 | 56 -> 89 | 12 -> 13 | 50 -> **0** (all automatic) |

(`moon_pendant` was still being worked on in another session while this was measured, so its column may improve.)

### Why

1. **The handoff is done by hand.** After the novelist finishes, the AI has to read a long JSON file and retype it as `plan.json`, following a table in
   `story_bible.md`. Shots and faces mostly survive. Effects, lighting, music and props are what gets dropped when it runs long.
2. **Nothing checks the handoff.** There is a command for it (`bible covered`), but nothing calls it. `final` only checks that a bible file *exists*.
3. **The checklist is too big to use.** It makes one item per unique sentence: 512 items for broom_999, 172 for moon_pendant, 115 for forgotten_block.
   All three are still 100% unticked. No session has ever completed one.
4. **`check` looks for mistakes, not for missing richness.** It catches a camera inside a wall. A video with no music, no effects and flat lighting passes.

### What I would change, in order of how much better the videos get

| | Change | What you would notice | Size |
|---|---|---|---|
| **A** | **Write the first `plan.json` automatically from the novelist's shot list.** A new command puts every shot on its word, with its camera move, faces, sound effects, music changes and a lighting mood already filled in. The AI then directs and fixes instead of retyping. | The biggest jump. Videos start out with sound, music and lighting. | Medium |
| **B** | **Replace the 512-item checklist with a short one**: each character, place, prop, effect and sound *once* (usually 30 to 50 items), ticked automatically where the engine already has it. Whatever is left is what gets auto-built. | Props and effects from the story actually appear. Works with the new "build without asking" rule. | Small |
| **C** | **Make `check` compare the video with the story**: "the story has 17 effects, this video has 0", "no music is set", "no scene has lighting". `final` already refuses to start while `check` fails. | It becomes impossible to spend 6 hours drawing a flat version by accident. | Small |
| **D** | **Give characters their own voices for their spoken lines.** Today one narrator reads everything, including dialogue. | Dialogue scenes feel like scenes. Probably the biggest single gain for engagement after A. | Large |
| **E** | **A "would I keep watching?" pass on the preview**: look at the first 3 seconds and every 10-second stretch, and fix the dullest one before showing you. | Stronger hooks, fewer dead spots. | Small |

My recommendation: **A, B and C together** (they are one pipeline), try it on one real story, compare the two videos, then decide on D.
