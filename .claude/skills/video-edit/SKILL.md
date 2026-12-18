---
name: video-edit
description: "Edit any video the person sends into a finished vertical short (Reels, TikTok, Shorts) in one of seven house recipes measured from their reference edits: Arabic and English talking heads, ads, vlogs, motion-graphics intros and cinematic openers. Cuts pauses and fillers, transcribes word by word, cuts the person out of their footage, adds captions, graphics and sound design, and renders an mp4. Use whenever the person sends a video to edit or asks for a reel, intro, ad or explainer."
---

# Video edit

When the person sends a video, edit it end to end without asking what to do: pick the one recipe that matches the
footage, tighten it, design it from the words, score it, render it, check it, send it. Ask only when something is
genuinely theirs to decide (a name's spelling, a logo, music, a claim you cannot verify).

The recipes, measured frame by frame from the person's own reference edits, are in [`recipes.md`](recipes.md). Treat
their numbers as the style.

## When a video arrives

1. **Look.** `analyze.sh <video> an` (cuts, loudness, contact sheet, waveform) and read the sheet.
   `python3 transcribe.py <video> words.json` for word timings. Note: language and dialect, who is on screen, the
   setting, the shot size, whether it is one take or many, anything already burned in (logos, overlays, captions).
2. **Pick one recipe** from the table below. One. Never mix recipes; if two seem to fit, choose by purpose.
3. **Tighten.** `python3 cut.py <video> words.json cut.mp4 --drop "آآ,آآآ,um,uh"` cuts pauses over 0.3 s, fillers
   and broken-off words. Read `cut.words.json` and add `--remove a-b,c-d` (source seconds) for false starts and
   repeated takes, then cut again. Never cut inside a word.
4. **Prep the footage.** `python3 prep.py cut.mp4 layers` writes 1080×1920 frames, a cut-out of the person per frame
   and a face track (about 6× real time on CPU). Look at a few mattes before relying on cut-out effects.
5. **Plan from the words.** Read the transcript and write the plan: which lines carry the argument (statements),
   which words get the accent colour, where an example or a literal image belongs, where the sounds go. Every graphic
   must come from something said or from the person's own material.
6. **Build** the page from the recipe's template: `scene()` per part, `clip()` for the footage, `captions()` for
   running captions, graphics anchored to word times with `wordAt`. Never hard-code a time a word gives you.
7. **Stills first.** `node render.mjs edit.html st --stills <times>` at every graphic and look at them: overflow,
   collisions with the face or with each other, colours outside the recipe, anything leaking between scenes.
8. **Score.** Write `cues.json` (voice from `layers/audio.wav`, one cue per graphic event) and
   `python3 sfx.py cues.json mix.wav`.
9. **Render** `node render.mjs edit.html out.mp4 --audio mix.wav`, then `analyze.sh out.mp4` to confirm length and
   −14 LUFS, and look at its contact sheet. Send the mp4 with two lines: the recipe chosen and why, and what you would
   change next.

## Choosing the recipe

| The footage | Recipe |
|---|---|
| One person to camera, dark room, Arabic, tips or opinion | **R6 Warm talking head** |
| Person standing in a lit dark studio, Arabic, selling a service | **R4 Spotlight ad** |
| Person seated in a white studio, English, personal intro | **R3 Red pop studio** |
| Handheld, several places, casual English | **R7 Vlog pop** |
| No talking: desk, hands, product, b-roll | **R5 Cinematic opener** |
| No footage, Arabic brand or name intro | **R1 Editorial** |
| No footage or a cut-out subject, English ad or explainer | **R2 Glass** |

Footage that fits none: take the recipe of the same language and purpose and keep its type, colours and sound;
adapt only the layout to the shot.

## No slop

The edit should look like a person's craft, not a template or a generator. Hard rules:

- **Everything comes from the words or the person.** No decorative particles, lens flares, light leaks, emoji, stock
  icons, stock footage, stock music, AI-generated people or images, or fake UI with placeholder text.
- **One recipe, one palette, one or two fonts.** No colours outside the recipe. No gradients the recipe does not have.
- **Restraint.** Running captions are 1–3 words. A big statement roughly every 8–10 s, not every sentence. At most one
  graphic besides the captions on screen at a time. One accent colour per frame.
- **No template moves:** spin, page curl, RGB-split glitch, shake on every word, zoom on every sentence, bouncing
  text, karaoke boxes on every word, "like & subscribe" animations, meme sounds (vine boom, airhorn, bruh).
- **The face stays clear.** No text over eyes or mouth; captions below the chin, side words beside the head.
- **Truth.** Never invent names, prices, numbers, testimonials, logos or claims. Spell names as the person writes
  them; transcripts misspell names, so ask when a name will appear on screen.
- **Reuse what is in the footage.** If the video already shows an example (an ad, a product, a screen), lift it from
  the frame for the insert and cover the burned-in copy rather than sourcing a lookalike.
- **Low-resolution sources** stay soft when scaled to 1080×1920: say so and ask for the original file if they have it.

## Shared numbers

- 1080×1920, 30 fps, H.264 yuv420p, AAC 48 kHz, **−14 LUFS integrated**, true peak −1 dB.
- Entrances are blur-focus: blur 10–30 px → 0 with opacity over 0.14–0.4 s, expo-out, optionally rising 20–60 px or
  scaling 0.9 → 1. Exits blur out over 0.18–0.25 s.
- Platform-safe area: 120 px clear at the top, 320 px at the bottom, 140 px on the right.
- Jump cuts in talking footage are hidden by alternating framing (1.0 / 1.12) per segment, with a slow 3% push.

## Files

`<root>` is this skill's folder. Copy `package.json`, `stage.js`, `render.mjs` and the template into a work folder
and run `npm install`; `pip install -r requirements.txt` for the Python tools. If Playwright's browser is missing,
set `CHROME_PATH` to an installed Chromium. ffmpeg must be on the PATH.

| File | Does |
|---|---|
| `analyze.sh` | Cut times, loudness, silences, contact sheet and waveform of any video. |
| `transcribe.py` | Word-timed transcript (ElevenLabs Scribe, any language) → `words.json` and `words.js`. Needs `ELEVENLABS_API_KEY` unless a proxy supplies it. |
| `cut.py` | Removes pauses, fillers, broken-off words and given ranges; writes `cut.mp4` and the retimed `cut.words.json` / `.js`. |
| `prep.py` | Footage → `layers/` (frames, per-frame cut-out matte, face track, audio, `layers.js`). Models download once to `~/.cache/video-edit`: MODNet matting (Apache-2.0), YuNet faces (MIT). |
| `stage.js` | The timeline engine. `scene`, `prog`, `ease`, `blurIn`, `typeOn`, `groupWords`, `captions`, `wordAt`, `clip` (plate, `behind` layer occluded by the person, `front` layer; `zoom`, `headScale`, `silhouette`, `hold`, `headCutout`), `punch`, `whip`, `pixels`. Every visual is a function of time. |
| `render.mjs` | Page → stills (`--stills t1,t2`) or mp4 (`--audio`, `--range a:b`, `--scale 0.5`). |
| `sfx.py` | Synthesized house sound effects + voice + music mixer with ducking, from a cue sheet. |
| `editorial.html`, `glass.html` | R1 and R2 templates (no footage). |
| `spotlight.html` | R4 template: word-timed headlines, glass cards, CTA behind the head, the head-grow pun. |
| `talking-tips.html` | R6 template: running captions, red-bar statements, gold side words, list pills, paper insert. |
| `vlog.html` | R7 template: pop captions with size contrast, word behind the head, head stickers, silhouette flash, whip. |
| `editorial.cues.json`, `glass.cues.json` | Cue sheets for the R1 and R2 templates. |
| `previews/` | Renders of the R1 and R2 templates. |

## Sound

Every graphic event has a sound; the biggest one lands on the biggest moment. Talking videos are voice-led: effects
sit 12–22 dB under the voice. Music only if the person supplies it (or asks for generated music); never a track they
did not give.

| Visual event | Sound | `sfx.py` effect |
|---|---|---|
| Hard cut, world change, insert in or out | whoosh ending on the cut, low hit on it | `whoosh` + `hit` |
| The big reveal | riser into a sub boom | `riser` + `boom` |
| Typewriter text | key ticks, ~20/s | `typing` |
| List item, selection, toggle | one tick | `tick` |
| Side word, card, icon pops in | pop | `pop` |
| Sparkle, glow, opening shimmer | high grains, wide | `shimmer` |
| End card, logo, opening flash | reverse swell | `swell` |
| Draft bed when no music is given | kick pulse | `pulse` |

Cue `t` is the event time: `whoosh` and `riser` end on it, the rest start on it. `voice` and `music` take `file`,
`gain`, `from`, `at`; music ducks under the voice by `duck` dB (default −8). `python3 sfx.py --audition sfx` writes
one wav per effect.

## Checklist before sending

- The recipe is one recipe, and the edit would sit next to its reference without looking foreign.
- No filler, false start or dead pause left; no word cut in half.
- Every caption matches the spoken word and its timing; names spelled right.
- No text over the face, outside the safe area, overflowing or colliding.
- Every graphic is earned by a word; nothing decorative.
- Every graphic event has its sound; voice is clear over effects.
- 1080×1920, 30 fps, −14 LUFS, motion in the first 0.3 s.
