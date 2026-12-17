# Performance and camera: how to act and shoot any line

Read this before staging a video, whatever kind it is. It answers one question for every line of narration:
**what do we see, so that somebody watching on mute still gets it?**

## The five rules `check` measures

`python make_video.py check <name>` measures these on the real cameras (`bounce/tools/direct_check.py`).

| the line | what must be on screen | what goes wrong without it |
|---|---|---|
| opens "In this town / world / city / school..." | the place itself, wide, with people moving in it (ESTABLISH) | a kid's face while the narrator talks about a town |
| names a character for the first time | that character, biggest in the frame, at the word of the name (INTRO) | "His best friend Mia" over a shot of Leo |
| says, shouts, whispers, asks, or calls a name | the speaker: mouth moving (`say`), hands working (`gesture`), in shot (SPEAKER) | words coming from nobody |
| hated, cried, was scared, was embarrassed... | that face, from the front, close enough to read (EMOTION) | the right face drawn 40 pixels tall |
| anything that is not about backing away | nobody walking backwards (BACKSTEP) | a worried kid moonwalking down the hall |

To break one on purpose: `"direct_ok": {"EMOTION": "we only see his back: he does not want us to see"}` in that beat.
`check` shows every waiver to the user.

## How to direct a line, in order

1. **Who is this line about?** The camera goes to them on the word that names them.
2. **What is the verb?** Show it happening. A rule with a cause and an effect needs both, in order: *Mia shouts* (cut)
   *Leo drops*. Never only the effect.
3. **What do they feel?** Pick the row in the emotion table. Face + body + distance + sound, all four.
4. **Who sees it happen?** Cut to their reaction for half a second. Reactions are where the joke or the hurt lands.
5. **What would I miss on mute?** If the answer is anything, add it: a prop, a gesture, a sign, an insert.

## Emotions

Faces are `{"do": "face", "face": ...}`, poses `{"do": "pose", "pose": ...}`, moving gestures
`{"do": "gesture", "kind": ..., "until": ...}`. A posture reads from across the room and a face does not, so always give both.

| feeling | face | hold still | keep moving | camera | sound |
|---|---|---|---|---|---|
| hate, disgust | `disgusted`, `furious` | `yuck`, `fists` | `stomp`, `no` | `close` from the front | voice: "Ugh!" |
| anger | `angry`, `angry+` | `fists`, `hips` | `stomp` | `low_angle`, push in | voice: "Hey!" / `hit` |
| annoyance | `annoyed` | `facepalm`, `arms_crossed` | `no` | `medium_close` | voice: "Hmph." |
| sadness | `sad`, `sad+` | `slump` | `cry` | `high_angle`, slow push | `sad` |
| grief, loneliness | `sad+` | `slump`, `turn_away` | `cry` | `wide`, them small in it, then `close` | silence, then music |
| fear | `scared`, `scared+` | `cower`, `guard_chest` | `shiver`, `look_around` | `high_angle`, then `close` | `rise` |
| shock | `shocked` | `recoil`, `gasp`, `hands_on_head` | `double_take` | `reaction`, punch in | `whoosh` + voice: "Huh?!" |
| worry | `worried`, `nervous` | `guard_chest` | `look_around` | `medium_close` | `tick` |
| embarrassment, shyness | `embarrassed` | `shy`, `hands_on_face` | `no` | `medium_close` | voice: "Uhh..." |
| joy | `happy+`, `excited+` | `victory`, `both_arms_up` | `laugh`, `clap` + `hop` | `medium`, push in | `sparkle` + voice: "Yes!" |
| laughing at someone | `laughing` | `point` | `laugh` | `two_shot`, then the victim close | voice: "Ha!" |
| pride | `confident` | `proud`, `hips`, `flex_r` | `yes` | `low_angle` | `ding` |
| smugness | `smirking` | `arms_crossed`, `proud` | `yes` | `low_angle`, slow push | `ting` |
| curiosity | `curious` | `lean_inspect`, `think` | `look_around` | over to the object, then an `insert` | `ui_question` |
| suspicion | `suspicious` | `sneaky`, `think` | `double_take` | `close`, slow push | `tick` |
| confusion | `confused` | `shrug`, `think` | `look_around` | `medium_close` | `ui_question` |
| relief | `relieved` | `slump` then `proud` | `yes` | `pull_back` | voice: "Phew." |
| love, gratitude | `happy`, `relieved` | `offer`, `guard_chest` | `yes` | `two_shot`, slow push | `sparkle`, music change |
| determination | `determined` | `fists` | `yes`, then walk | `low_angle`, push in | music lifts |
| tiredness | `tired` | `slump` | | `wide`, hold | voice: "Haaah..." |

## Things people do

| the line says | stage it as |
|---|---|
| says, tells, explains | `say` + `gesture: talk`, shot on the speaker |
| shouts, calls someone, calls a name | `say` + `gesture: call` + a `follow` sign with the word ("LEO!") + `pop` |
| whispers, tells a secret | `say` + `pose: whisper`, `two_shot`, the listener in `listen` |
| asks, begs | `say` + `gesture: beg` or `pose: beg`; then the other person's answer |
| says no / refuses | `gesture: no`, `pose: arms_crossed` |
| agrees | `gesture: yes` |
| gives, offers | `pose: offer` or the `give` verb, `insert` on the thing, then the receiver's face |
| shows something | `pose: present`, then `insert` on what they show |
| reaches for, grabs | `pose: reach`, or `pick` |
| hides, sneaks, spies | `pose: sneaky`, a prop or wall between them and the other person |
| waits, searches, looks for | `gesture: look_around` |
| notices, realises | `gesture: double_take`, then push in to `close` |
| beckons, "come here" | `gesture: beckon` |
| cheers, wins | `pose: victory`, `gesture: clap`, extras reacting |
| thanks, apologises | `pose: bow` |
| obeys, "yes sir" | `pose: salute` |
| can't bear the noise | `pose: cover_ears` |
| is cold, is freezing | `gesture: shiver` |
| walks, runs, goes to | `walk` / `run` **to a place**, facing the way they go, camera with `follow: true` |
| backs away | `backwards` (the only time) |
| falls, trips, is hit | the cause first, then `fall`, a low wide shot of the landing, `thud`, somebody's reaction |

## Making a movement read (the animation principles that matter here)

- **Anticipation.** A beat of wind-up before anything big: look before pointing, crouch before jumping, gasp before falling.
- **One idea at a time.** One main action per shot. Extras and props support it and never compete with it.
- **Poses must differ in silhouette.** If two feelings would look the same as a black shadow, pick another pose.
- **Exaggerate.** These bodies have no elbows or knees. Small acting vanishes; lean further, turn further, hold longer.
- **Never cover the mouth of somebody who is talking,** or the face of somebody whose feeling is the point. A hand goes
  beside the cheek. Look at a still: these arms are thick.
- **Reaction after action.** The person it happened to, or the person who saw it, gets the next half second.
- **Nobody is a statue while they talk, and nobody fidgets while they grieve.** Movement matches energy: anger and joy are
  fast, sadness and tiredness are slow and low.

## Shots: which one, and why

`{"at": "w3", "type": "<shot>", "on": "<name>"}`

| shot | use it for | not for |
|---|---|---|
| `establishing` | a new place; "in this town"; after a time jump | a line about one person's feelings |
| `wide` | falls, chases, how big or how alone something is | faces |
| `medium` | introductions, gestures, doing something with the hands | fine detail |
| `medium_close` | talking, mild feelings | full-body action |
| `close` | the feeling the line names | two people |
| `extreme_close` | the one second the story turns | more than once or twice a video |
| `two_shot` | a relationship: giving, arguing, whispering | a solo feeling |
| `reaction` | the half second after something happens | the something itself |
| `insert` | the object the line names, text, what is in the box | people |
| `reveal` | what was hidden until this word | things already seen |
| `low_angle` | power, pride, threat, a hero | somebody being humiliated |
| `high_angle` | small, scared, alone, in trouble | somebody winning |
| `top_down` | a pattern, a crowd, a circle of people around one | faces (there are none from above) |
| `push_in` | realising, deciding, dread building | a joke that should snap |
| `pull_back` | endings, loneliness, "and everyone else..." | the hook |
| `tracking` | somebody walking or running while the line continues | people standing still |

Cut on the word that changes the picture. Change the size when you cut (wide to close, not medium to medium). Stay on the
same side of two people who are talking, or they appear to swap places.

## Kinds of video

| kind | open on | lives on | ends on |
|---|---|---|---|
| "In this town" rule story | the town, wide, the rule already happening | cause, effect, reaction, repeated bigger each time | the rule turned against someone |
| sad / heartwarming | the odd object or habit, close | held faces, inserts of the object, slower cuts, high angles | two people in one frame who were apart before |
| horror / mystery | something slightly wrong in a normal wide shot | what we do not see, slow push-ins, look_around, silence | the reveal, then one reaction |
| comedy | the problem, already going | double takes, reactions, hard cuts, voice sounds | the same joke from a new victim |
| revenge / underdog | the humiliation, high angle | the same place reused as they climb, angles dropping lower | low angle on them, high angle on the bully |
| romance / friendship | the first look between two people | two-shots, offering, shy poses, distance closing | the distance gone |
| action / chase | motion in frame one | tracking, wides, low angles, short cuts | a held wide after the noise stops |
| POV / "be like" skit | a face reacting | talking gestures, sign text, snap zooms | the punchline pose |

## Voice sounds

Short sounds a character makes ("Ugh!", "Huh?!", "Hmph.") sell a feeling more than any effect. Declare them once in
`plan.json` and `make_video.py voice` makes them with the free voice:

```json
"voice_sfx": {"voice_ugh": {"say": "Ugh!", "voice": "en-US-BrianNeural"}}
```

then use them like any sound: `"sfx": [["voice_ugh", "w2", 1.0]]`. One per feeling beat at most. They are preview voices,
like the free narrator.

## Sources

The emotion postures start from Wallbott (1998), *Bodily expression of emotion* (collapsed posture for sadness and shame,
body more than face for pride; how energetic the movement is separates emotions too), the movement rules from the twelve
principles in Thomas and Johnston, *The Illusion of Life*, and the shot meanings from standard film grammar. The poses and
gestures were then drawn on this engine's own characters and kept only if they read.
