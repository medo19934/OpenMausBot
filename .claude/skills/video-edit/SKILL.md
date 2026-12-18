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
- **Sound**: a music bed with a clear pulse; a soft whoosh or riser into every cut and an impact on the big reveal
  (the drop lands on the scene change). Music ducks ~8 dB under voice.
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
6. Render: `node render.mjs page.html out.mp4 --audio mix.wav`. Draft with `--scale 0.5`.
7. Verify: run `analyze.sh out.mp4` and confirm duration, cut times and −14 LUFS. Send the mp4 and say what you'd
   change next.

## Audio

Mix before rendering into one `mix.wav`: voice (if any) + music + SFX, with ffmpeg (`amix`, `adelay`, `sidechaincompress`
for ducking). Use the person's own music or royalty-free tracks they provide; for sound effects and music, the
ElevenLabs skills (`elevenlabs:sound-effects`, `elevenlabs:music`) can generate them. Never use a copyrighted track the
person did not supply.

## Checklist

- Every scene's text is readable at phone size and outside the UI zones.
- One accent per frame; colours only from the style's palette.
- No frame where nothing moves for over 1.5 s (except the end card hold).
- Cuts line up with beats or words to within one frame.
- Arabic is shaped correctly (no broken letters while typing) and reads right to left.
- Final file: 1080×1920, 30 fps, −14 LUFS, starts on motion in the first 0.3 s.
