---
name: video-edit
description: "Edit or build vertical 9:16 short-form videos (Reels, TikTok, Shorts) in two house styles measured from reference edits: Editorial (cream, ink and red Arabic kinetic type, typewriter names, selection highlights, a red sphere pill) and Glass (deep navy with glass UI cards, blur-focus English titles, colour-world scene changes, a talking subject on a stool). Use for any video edit, motion graphics intro, personal-brand reel, ad or explainer cut."
---

# Video edit

Two house styles, measured frame by frame from the person's reference edits. Treat the numbers as the style. Every
cut lands on a beat or a spoken word; nothing sits still for more than ~1.5 s.

## Shared rules (both styles)

- **Canvas** 1080×1920, 30 fps, H.264 yuv420p, AAC 48 kHz, loudness **−14 LUFS integrated**, true peak −1 dB.
- **Length** 8–15 s per idea. A scene lasts **0.4–1.5 s**; quick lists swap every **0.45 s**.
- **The entrance is blur-focus**: blur 15–30 px → 0 with opacity, over **0.2–0.4 s**, expo-out. Titles may also rise
  20–60 px or scale 0.9→1. No slides from off-screen, no bounces on type.
- **The exit is a blur-out of the whole frame** (0–40 px over 0.2–0.25 s) or a push into an object that fills the
  frame (scale ×6, ease in-out, 0.35 s). No crossfades, no wipes, no glitch.
- **Type** sits in the upper third or dead centre. Keep 120 px clear at top, 320 px at the bottom and 140 px on the
  right for the platform UI.
- **One accent per frame**: one red word, one lime italic word, one highlighted item.
- **Sound**: every visual event has a sound and the biggest one lands on the reveal; see Sound design.
- No stock templates, emoji, drop shadows on type, or more than two fonts.

## Style A: Editorial (Arabic, personal brand)

| | |
|---|---|
| Grounds | cream `#eeeae0`, ink `#0e090b`; alternate them every 1–2 scenes. A faint 180 px grid (4% line) sits on title cards. |
| Accent | red `#f31c22`; wine `#7a0d12` for a text selection box, pink `#f2b8b5` for its fading state |
| Type | IBM Plex Sans Arabic 700 for hero words (≈120 px), 500 for lists (≈64 px). Stretch with kashida: «أهـــلاً», «إحســان». |
| Signature moves | **Selected word**: the first word appears inside a wine selection box on ink, cuts to cream with the box gone pink, then deselects (0.15 s). **Typewriter name** with a red caret, ≈20 graphemes/s. **Silhouette**: a black cut-out of the subject with a word knocked out of the head, pushed back to small as the name types above. **Dot → pill**: a dot in a red ring grows (back-out) into a cream pill holding a glossy red sphere; the role blurs in on the sphere; the pill then pushes into the lens to cut to cream. **Role list**: one line, the second word swaps every 0.45 s with a blur, red wavy underline under the first word and a tiny line icon after it. **End card**: real photo with the name and «برمجة · أمن سيبراني · ...» building item by item; then ink card, name + logo mark. |
| Ending | hard cut to ink, name types on, logo blurs in under it, 0.6 s silence tail. |

Template: `editorial.html`.

## Style B: Glass (English, ad or explainer)

| | |
|---|---|
| Grounds | **one colour world per idea**: navy `#041833`→`#183158` radial (the subject's world), black with a red glow (problem), lime/moss `#acc264`/`#485321` (growth). Each world change is a full-frame blur-out/in. |
| Subject | person filmed full-body on a stool against navy, cut out, centred low; a tall rounded glass card (radius 80 px, blue → transparent gradient) stands behind them like a phone. |
| Type | Inter 400 for the set-up line, Inter 800 for the punch word (≈118 px; up to 170 px for the final word), tight tracking −3%. The punch word sits on top of the subject's head. One word in Instrument Serif italic, lime `#e8ff3a` with a glow. |
| UI props | glass chips and app-icon tiles (outlined, rounded 40–90 px) float around the card with small icons; they pop in with back-out 0.4 s, 0.1 s apart. |
| Signature moves | **Light streak** whips across the frame into the cut. **Arrow tile**: an app tile with a white arrow rotates to point down and turns red as the chart line behind it falls; it then dissolves into particles. **Orb + tasks**: a textured sphere in a ring, with task cards (priority tag + label) spawning around it in a spiral every 0.12 s until crowded. Pixel squares in lime flicker around new text. |
| Ending | back to the navy world; "more operational" small, then the punch word blurs in big from scale 1.25 with an icon bubble at its corner. |

Template: `glass.html`.

## Files

`<root>` is this skill's folder.

| File | Does |
|---|---|
| `stage.js` | Timeline engine: `scene(start, end, el, draw)`, `prog`, `ease`, `blurIn`, `blurOut`, `words`, `typeOn` (grapheme-safe for Arabic), `footage(videoEl, start, offset)` for real clips. Every visual is a function of time. |
| `render.mjs` | Renders a page to `--stills t1,t2` PNGs or to an mp4 with `--audio`, normalised to −14 LUFS. `--range a:b`, `--scale 0.5` for drafts. |
| `analyze.sh` | Probes footage or a reference: cut times, loudness, silences, a contact sheet and a waveform. |
| `editorial.html`, `glass.html` | Working templates of each style. Copy one and replace its scenes. |
| `sfx.py` | Synthesizes the house sound effects and mixes them with music and voice from a cue sheet into `mix.wav` at −14 LUFS. |
| `editorial.cues.json`, `glass.cues.json` | Cue sheets that score the two templates. |
| `previews/` | Renders of the two templates as they ship, to compare against. |
| `package.json` | Fonts (IBM Plex Sans Arabic, Inter, Instrument Serif) and Playwright. |

## Steps

1. Make a work folder. Copy `package.json`, `stage.js`, `render.mjs` and the template for the style into it; run
   `npm install`. If Playwright's own browser is missing, set `CHROME_PATH` to an installed Chromium. ffmpeg on PATH.
2. Run `analyze.sh` on every clip the person gives. Look at the sheet; note the usable moments, the voice's words and
   the beat (the waveform's peaks).
3. Write a shot list first: time, world/ground, on-screen text, move, sound. Each cut on a beat or a word. Show it to
   the person when the brief is open-ended.
4. Build the page: one `<section class="scene">` per shot, one `scene()` call each. Put footage in `<video muted>`
   elements registered with `Stage.footage`; cut-outs of the subject as transparent PNG/WebM.
5. Review stills: `node render.mjs page.html stills --stills <two times per scene>` and look at them. Check the
   checklist below.
6. Score it: write `cues.json` from the shot list (one cue per cut and per event) and run
   `python3 sfx.py cues.json mix.wav`. Render: `node render.mjs page.html out.mp4 --audio mix.wav`. Draft with `--scale 0.5`.
7. Verify: run `analyze.sh out.mp4` and confirm duration, cut times and −14 LUFS. Send the mp4 and say what you'd
   change next.

## Sound design

Sound is half the edit: every visual event has a sound, and the loudest sound lands on the biggest reveal. Measured
from the references:

**Editorial (A)** is music-led. A bass-heavy bed at about 88 BPM, kick every 0.68 s, runs under everything; the cuts
sit on kicks. Before the big reveal the bed drops out for ~0.8 s (−13 dB, filtered and wide: a riser) and then a sub
boom (~−9 dB, 40–60 Hz tail of about 0.5 s) lands exactly on the cut into the pill. The ending gets a second hit on
the cut to the end card, then a wide reverse swell and a fade to silence for the last 0.6 s. Mostly mono and centred;
only the risers and swells are wide.

**Glass (B)** is effect-led, with no steady beat. It opens on a wide, bright shimmer and whoosh (stereo side/mid
≈ 1.0, centroid 1–1.6 kHz). Each world change is a whoosh into a low impact (−10 dB, sub-heavy). The arrow scene
has a wide swoosh as the arrow turns, then sharp ticks and a sparkle as the tile dissolves into particles. Task cards
each get a small pop. The final word ("costs") slams with the loudest sub boom of the video (−8 dB) and rings out.

**Map, for both styles**

| Visual event | Sound | `sfx.py` effect |
|---|---|---|
| Hard cut or world change | whoosh ending on the cut, low hit on it | `whoosh` + `hit` |
| The big reveal (the drop) | riser into a sub boom | `riser` + `boom` |
| Typewriter text | key ticks, ~20/s | `typing` |
| Selection, list swap, toggle | one tick | `tick` |
| Chip, card, icon or dot pops in | pop | `pop` |
| Particles, sparkle, glow, opening shimmer | high grains, wide | `shimmer` |
| End card, logo | reverse swell, then fade | `swell` |
| Draft bed when no music is given | kick pulse at the style's tempo | `pulse` |

`sfx.py` synthesizes all of these (original sounds, free to post) and mixes them with the music and voice from a cue
sheet. Each cue's `t` is the cut or event time: `whoosh` and `riser` end on it, the rest start on it. Music ducks
under the voice by `duck` dB (default −8). Copy `editorial.cues.json` or `glass.cues.json` to start, and hear each
effect with `python3 sfx.py --audition sfx`.

```json
{ "duration": 9.0, "fadeOut": 0.6,
  "music": { "file": "music.mp3", "gain": -6, "from": 12.0 },
  "voice": { "file": "vo.wav", "at": 0.2 },
  "cues": [ { "t": 4.0, "sfx": "riser", "gain": -14, "args": { "dur": 0.9 } }, { "t": 4.0, "sfx": "boom", "gain": -3 } ] }
```

Levels: music −6 to −15 dB under voice, impacts −3 to −6, whooshes −8 to −12, ticks and pops −8 to −12, shimmer −12
to −16. Use the person's own music or royalty-free tracks they supply. For richer effects than the synth, the
ElevenLabs skills (`elevenlabs:sound-effects`, `elevenlabs:music`) can generate them; drop the files in as `music` or
mix them in with ffmpeg. Never use a copyrighted track the person did not supply.

## Checklist

- Every scene's text is readable at phone size and outside the UI zones.
- One accent per frame; colours only from the style's palette.
- No frame where nothing moves for over 1.5 s (except the end card hold).
- Cuts line up with beats or words to within one frame, and every cut and pop-in has its sound.
- Arabic is shaped correctly (no broken letters while typing) and reads right to left.
- Final file: 1080×1920, 30 fps, −14 LUFS, starts on motion in the first 0.3 s.
