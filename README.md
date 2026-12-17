# Town Story Engine

Make **"In this town..."** story videos: the vertical Roblox-style Shorts where a weird rule runs a whole town.
Blocky characters in real Roblox clothing, bouncy animation, a narrator, one-word captions, fast cuts. You
describe the idea; **Claude writes it, stages it, voices it and renders it** on your own computer.

![The 33 characters that come with it](assets/cast_lineup.jpg)

**Cost:** everything is free except Claude. You need a **Claude Pro plan** (or higher) to use Claude Code. The voices, Blender and
the other tools have free options.

---

## Use it from Codex, Claude, OpenCode, Antigravity or Cline

Install [Node.js](https://nodejs.org) and [Git](https://git-scm.com/downloads), then run this in a terminal:

```
npx skills add eximinati/oddtown --skill oddtown-studio -g
```

Pick your AI tool when it asks. Then tell it: *"set up oddtown"*. It downloads the rest of the project (about 500 MB)
the first time. If you're told "not found" or asked to log in, the project is private: ask its owner to add you on GitHub.

---

## Start here (about 15 minutes, no coding)

New to all of this? **[TUTORIAL.md](TUTORIAL.md)** walks through every click, with what you'll see at each step.

### 1. Get Claude

1. Get a Claude plan at **https://claude.ai** (Pro or higher includes Claude Code).
2. Install the **Claude desktop app**: **https://claude.ai/download**, and sign in.

### 2. Get this folder

1. Download it: **[oddtown.zip](https://github.com/eximinati/oddtown/archive/refs/heads/main.zip)**.
   (Or click the green **Code** button on the front page, then **Download ZIP**.)
2. Open your Downloads, right-click the ZIP, click **Extract All**, and put it somewhere easy, like your Desktop.

### 3. Open it in Claude

1. In the Claude app, click **Code** (top left).
2. Choose this folder (the one with `README.md` in it) as your project folder.
3. Type: **`set me up`** and press Enter.

Claude checks your computer and installs what's missing: Python packages, FFmpeg (glues picture and sound
together) and **Blender** (the free 3D program that draws the video). It explains each step and tells you if you
need to click anything. Then it makes a short **test video** so you know it all works.

### 4. Make videos

Type **`/oddtown`** and say what you want. Or just talk to Claude:

- *"Make a video: in this town, every time you lie, your nose grows."*
- *"Give me 3 video ideas."*
- *"Here's my script: ..."* (say "exactly" if you don't want it changed)
- *"Make a new character: a gym coach with a beard."*

Your videos appear in your own **Videos > Oddtown** folder, outside this project: `<name> - preview.mp4` for the quick version
and `<name> - final.mp4` for the full-size one (1080x1920, ready for Shorts / TikTok / Reels). Want another folder? Set
`"videos_folder"` in `settings.json`, or just tell the AI.


## `/oddtown`: from a rough idea to a finished video

Type `/oddtown` in Claude Code and talk normally. A few things you can say:

- `/oddtown my_script.txt` to turn your rough script into a video
- *"surprise me with a school mystery"*
- *"use my script exactly"*, when you don't want a single word changed
- *"make scene 3 darker"* or *"resume my last project"*

### Your first video, as an example

1. Write a few lines in a file called `my_script.txt`, in your own words. It can be rough:

   > In this town your luck is a number. Sam has 3 left. He needs to pass a test today.

2. Put the file in this folder, then type `/oddtown my_script.txt`.
3. Answer the questions it asks: which look, whether you like the new script, and who should read it.
4. Watch the preview and say what to change, in plain words: *"the ending is weak"*, *"Sam should blush there"*.

### What happens, start to finish

1. **You pick a look.** It shows you pictures of the styles first.
2. **Your script gets worked on.** A rough script becomes a proper story: who these people are, what each one does,
   what they say, what the place is like, and why each moment leads to the next. The ending has to pay off something
   you saw early on. You read it and say yes or ask for changes. (Say "exactly" and your words stay as they are.)
3. **You choose the narrator.**
   - *Edge voice*: free and automatic. Good for previews.
   - *Google voice*: you make it yourself in [Google AI Studio](https://aistudio.google.com/generate-speech). The skill
     hands you the script and the settings (Gemini Flash TTS, voice "Leda", a lively storyteller style). You press
     Run, download the file and give it back. (Google Flow can't export narration on its own.)
4. **The scenes are staged.** Where everyone stands, how they move, what their faces do (blushing, shy, nervous,
   starry and more), and how the camera travels around them.
5. **Sound is added.** The script names the mood for each part (sigma, sad, happy, epic and so on), the sound
   effects, and the few moments big enough to punch the screen. The punch only happens when a main beat of the music
   lands on that moment. If a sound or mood is missing, you're asked for it. Nothing weaker is swapped in.
6. **It checks itself.** Blocked faces, back-of-head shots, things off screen and missing sounds get fixed before
   anything is drawn.
7. **You get a small preview.** Watch and listen. Nobody can judge the sound but you.
8. **You approve the full-size video.** It's only drawn when you say so, because it takes a long time.

Videos run from about **1 minute 6 seconds to 2 minutes** unless you ask for something else. That is roughly
200 to 360 words of script.

### The seven looks

Blocky, Roblox-like, Fantasy, Robotic, Voxel, Faceless and Spirit-kin (anime). `/oddtown` shows you pictures
before you choose.

### Making the Google voice

1. Open [aistudio.google.com/generate-speech](https://aistudio.google.com/generate-speech) and sign in with a Google account.
2. Click **Create new dialog**.
3. Model: **Gemini Flash TTS** (pick the newest one in the list).
4. Voice: click the speaker card and search **Leda**.
5. Style: *"Storyteller for a short video: lively, clear, quick but never rushed; a tiny pause before each twist."*
6. Paste the script Claude gave you, press **Run**, listen, then click the download arrow beside the player.
7. Give Claude the file, or tell it where it saved.

Read the script exactly as written. If the words don't match, Claude will ask you to make it again.

### Music and sound effects

| mood | when it's used |
|---|---|
| sigma, hype | a comeback, a win, something fast (phonk) |
| sad | loss, being left out |
| happy, funny | good endings, awkward moments |
| epic | a huge reveal or fight |
| suspense, romantic | secrets and crushes. **No tracks yet:** you'll be asked to add one |

The screen punches only on big moments (a fall, someone vanishing, the big number), never on every beat.

`python tools/sounds.py list` shows what's there. Tracks live in `assets/music/`, effects in `assets/sfx/` and
`Sounds/`. To add your own:

```
python tools/sounds.py add song.mp3 --mood sad --source "where you got it, in your own words"
```

Without the source, the track works in previews only. If you post a video that uses a track from
`assets/music/CREDITS.txt`, copy that credit line into the description.

### Good to know

- Drawing takes a while. On an old computer even a small preview of a 30-second video took over 10 minutes, so a
  2-minute one can take an hour. Full size (1080p) is slower still and can crash an old graphics card. Preview first.
- Claude can't hear anything. Always listen yourself before you post.
- The Edge voice's terms for publishing aren't confirmed. Use the Google voice or your own for videos you post.
- The files in `Sounds/` came with no licence notes. Check you're allowed to use them before you publish.
- More detail: [docs/phase_2/oddtown_guide.md](docs/phase_2/oddtown_guide.md) and
  [bounce/STORY_PIPELINE.md](bounce/STORY_PIPELINE.md).

---

## Free vs paid options

| part | free option (default) | other options |
|---|---|---|
| the brain (script, staging) | (needs Claude Pro) | Claude API key also works in Claude Code |
| voice | **Microsoft voices** via edge-tts: free, no account | **Google AI Studio** (free tier) · **Kokoro**: offline · **ElevenLabs**: paid after a small free plan · your own recording |
| music | tracks by mood in `assets/music/` | add your own with `tools/sounds.py add` |
| drawing the video | **Blender** (free) | |
| characters | 33 included; mix and match into new ones | any Roblox item with a free Roblox API key ([CHARACTERS.md](CHARACTERS.md)) |

Keys you add (ElevenLabs, Roblox) go in `keys.env`, which never leaves your computer.

**This project never asks for your Roblox password or browser cookie.** If any tool asks for your `.ROBLOSECURITY`
cookie, don't give it: that's how accounts get stolen.

## What your computer needs

- Windows 10/11 or a Mac (Linux works too). Tested on Windows 11.
- About 3 GB free space (Blender + this folder + renders).
- Any normal computer works; a graphics card makes rendering faster. How long a video takes depends a lot on the computer.
- Internet for the free voice (or use the offline Kokoro voice).

## For the curious: doing it by hand

Claude runs these for you, but you can too:

```
python setup_check.py --fix                         install / check everything
python make_video.py demo                           test video -> Videos/Oddtown/demo/
python make_video.py new my_video --text "In this town, ..."
# write bounce/clips/my_video/plan.json  (format: top of bounce/tools/plan_story.py; example: examples/demo)
python make_video.py voice my_video                 narration + word timings (Google: add --google file.wav)
python make_video.py check my_video                 fix every problem it lists
python make_video.py preview my_video               quick look
python make_video.py final my_video                 full quality
```

How it works: `plan.json` says, for each sentence, where it happens, who stands where and what they do on which
word. The engine animates it with spring physics, picks camera shots, adds extras, footsteps and effects, and
Blender renders it. Details: [bounce/STORY_PIPELINE.md](bounce/STORY_PIPELINE.md).

## Problems?

- *"Sound is missing"*: it names the mood or effect. Get a track you're allowed to use and add it (see above).
- *`/oddtown` isn't recognised*: you opened the wrong folder. Open the one that has `README.md` in it.
- *The computer is very slow or the screen goes black while drawing*: ask Claude to draw one part at a time.

Tell Claude what happened (*"it says Blender was not found"*). The `setup` skill knows the usual fixes. Or run
`python setup_check.py` and read the `[MISSING]` lines.

## License

The code and docs are MIT licensed (see [LICENSE](LICENSE)): use them, change them, make money with your videos.
Included third-party assets keep their own terms: Roblox avatar items and models belong to Roblox and their
creators (bundled so the tool works out of the box; use them under Roblox's terms); sound effects are from Kenney
(CC0) and BigSoundBank (free, don't resell the raw sounds), see `assets/sfx/LICENSES.md`; ground textures are
ambientCG (CC0); fonts Fredoka and Montserrat are SIL Open Font License. Not affiliated with Roblox.
