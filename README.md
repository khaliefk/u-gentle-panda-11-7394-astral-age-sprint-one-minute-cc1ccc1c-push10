# Astral Age Sprint: One Minute of Star Magic

A 60 second vertical pilot for an 80s New Age space magic fantasy series. The Star Cartographer opens under a chrome title and a gold sigil halo, walks a neon grid toward a chrome pyramid under a striped sunset, ignites a first spell, enters a chrome temple, crosses an astral sea, reads a glyph gate, rises in a column of gold light, and lowers the hood in the final shot. Each shot carries its chapter caption and a progress row, so the minute reads as one arc from the first frame to the last.

[![make.fun · u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/khaliefk/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c-push10/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/khaliefk/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c-push10/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

Bounty: [Astral Age Sprint: One Minute of Star Magic on make.fun](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

## The video

`video.mp4` runs 60 seconds at 720 by 1280, eight shots of 7.5 seconds each. Every shot moves: the camera drifts in a slow zoom, sigil rings turn, star sparkles twinkle, and each caption fades in and holds. The soundtrack holds four synth pad chords (Am9, Fmaj9, Cmaj9, G6) with sparse pentatonic bells over the top.

Every part of the video comes from this repository. The character, the nebulae, the planets, the sigils, the crystals and the music were drawn and synthesised by the program below. Nothing was sampled, traced or borrowed.

## How it was made

- `make_video.py` draws the eight shots with Pillow and numpy (airbrush nebulae, banded planets, rotating glyph sigils, chrome lettering), renders each shot frame by frame, synthesises `audio.wav` with the standard library, assembles `video.mp4` with ffmpeg, and takes `keyframes.jpg` from the finished video with the stills commands the competition kit publishes. It also writes the mid-shot hero stills to `scenes/`.
- `main.py` copies `keyframes.jpg` to `/output/entry.png` and prints that path. It uses the standard library only.

## Run it

```
python3 make_video.py
python3 main.py
```

The first command needs Pillow, numpy, ffmpeg and ffprobe. The second command writes the sheet to `/output/entry.png`, or to `$MAKEFUN_OUTPUT_DIR/entry.png` when that variable is set.
