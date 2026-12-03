# Sound and mix

Sound is what makes a hard cut feel intentional. Every picture change gets a hit; the voice stays on top; the
music bed is felt, not heard.

## The command

```bash
python ../scripts/sfx.py <slug> --dry   # list clips, cached hits and Freesound candidates; downloads nothing
python ../scripts/sfx.py <slug>         # fetch/generate missing clips, mix stems, write levels
```

`sfx.py` reads the `sound` block in `episode.json`, `timeline.json` and `words.json`, writes
`public/<slug>/sfx.wav` and `public/<slug>/music.wav`, and writes `voiceVol`, `sfxVol`, `musicVol` into
`timeline.json`. The renderer plays those files. It also writes `out/<slug>/attribution.json` with the credit
lines for any CC-BY Freesound clip (an empty list when there are none).

Re-run `sfx.py` after every `plan.py` run. `plan.py` rewrites `timeline.json`; the audio levels must be
recomputed against the new cut.

## The two sources

**Freesound is the default.** Clips are search queries for real recordings, filtered to **CC0** and
**Creative Commons Attribution (CC-BY)** only. The HQ MP3 preview is a full-length 44.1 kHz transcode on the
public CDN: no OAuth, no per-file quota, and plenty for a hit under a voice. The token lives in
`FREESOUND_API_TOKEN` at the skill root `.env`. Results are cached in `library/sfx/` and in
`library/sfx/freesound-index.json`, so a repeated episode makes no request.

**AudioCraft is opt-in per clip.** A clip with `"engine": "audiocraft"` is generated locally by MusicGen (music)
or AudioGen (effects) in `<skill>/.venv-audiocraft` (see `SETUP.md`). It costs nothing to run, but the model
weights are **CC-BY-NC 4.0 (non-commercial)**: on a monetised channel, prefer Freesound and keep generated beds
for tests. On this 4 GB laptop GPU, use `musicgen-small` only; `audiogen-medium` does not fit.

Search like a foley librarian, not a poet: two to four concrete words ("metal hatch", "servo whir", "wind gust",
"ambient synth drone") beat a paragraph. Run `--dry`, audition the top three, and if the auto-pick is wrong pin
the winner by id:

```jsonc
"hatch": { "engine": "freesound", "id": 718440, "seconds": 1.5 }
```

## The `sound` block

```jsonc
"sound": {
  "clips": {
    "alarm": ["habitat alarm pulse", 2.0],
    "hatch": ["metal hatch", 1.5],
    "flash": { "engine": "freesound", "id": 428067, "seconds": 0.6 },
    "music": {
      "engine": "audiocraft",
      "prompt": "ambient Mars soundscape, low wind, distant rumble, slow minor chords",
      "seconds": 30,
      "model": "musicgen-small"
    }
  },
  "events": [
    ["f:0", "alarm", 0.6],
    ["hatch", "hatch", 0.8],
    ["oxygen", "flash", 0.5, "onset"]
  ],
  "repeats": [
    { "at": "algae", "clip": "bubble", "n": 8, "every": 3, "gain": [0.1, 0.2], "pitch": [1.0, 1.3] }
  ],
  "music": { "clip": "music", "until": "Vote+12", "from": 0, "reverse_looks": ["rewind"] },
  "levels": { "sfx_lu": -5.0, "music_lu": -10.5 }
}
```

### `clips`

Three forms:

- `"name": ["query", seconds]` - Freesound search, best safe match, trimmed to `seconds`.
- `"name": {"engine": "freesound", "search": "query", "seconds": 2}` - the same, explicit.
- `"name": {"engine": "freesound", "id": 718440, "seconds": 1.5}` - a hand-picked recording; the license is
  checked before download (CC0 / CC-BY only).
- `"name": {"engine": "audiocraft", "prompt": "...", "seconds": 30, "model": "musicgen-small"}` - local
  generation, cached by model + prompt + length.

The `seconds` value is both the search duration cap and the trim point: a long recording is cut with a short
fade so it does not run under the next shot. Music beds are generated or fetched in 30 s pieces and tiled by
`sfx.py` with a seam fade; set `music.until` to a cue to fade the bed out early.

### `events`

`[cue, clip, gain, align?, until?]`:

- `cue` uses the same grammar as the edit: `f:0`, `s:1.5`, `+18`, a word, `shot+2`.
- `align`: `onset` (default) lands the attack on the cue; `peak` lands the loudest moment on the cue for a
  whoosh or a boom.
- `until`: a cue where the clip is cut with a short fade. Use it for a long alarm under a scene change.
- `gain`: 0-1. A cut accent is usually 0.4-0.8; a bed is 0.1-0.3.

### `repeats`

`{ at, clip, n, every, gain: [lo, hi], pitch: [lo, hi] }`. One clip repeated with small pitch and gain
variation. Use it for algae bubbles, suit hiss ticks, UI beeps, footsteps or a countdown. `every` is frames.

### `music`

`{ clip, from?, until?, reverse_looks? }`:

- The bed starts at `from` (default 0) and is tiled to `until`.
- `until` is a cue, not a duration. `"Vote+12"` fades out 12 frames after the word "Vote".
- `reverse_looks` plays the bed backwards at double speed during a named look (e.g. a rewind). Use it only if
  the episode defines that look.

### `levels`

`sfx_lu` and `music_lu` are the integrated loudness of each stem **relative to the voice**:

- Mars: `sfx_lu: -5.0`, `music_lu: -10.5` - effects sit 5 LU under the voice, music 10.5 LU under.
- Default: `sfx_lu: 1.5`, `music_lu: -9.5` - a louder, more stylised mix.
- If the voice is buried, lower the effects/music (more negative). If the hits disappear on a phone speaker,
  raise `sfx_lu` by 1-2 LU, not the master.

## Sound design for a Short

- **Cut accents:** a small whoosh, tick, thunk or servo on every picture change. The sound should match the
  object: metal for a hatch, a soft tick for a UI, a low pulse for an alarm, a hiss for a suit.
- **Choice cards:** a paper/card tick when A-D appears, and a distinct hit for the letter. Do not use a cash
  register or a game-show sound; the tone is survival, not a quiz show.
- **The vote card:** keep the music under the card. A hard cut at the question reads as the end of the video
  before the viewer has voted. Add a soft card tick when it lands and let the bed run to the loop.
- **The hook:** one strong sound in the first second. The alarm, the crack, the countdown.
- **The catch:** drop the music for one beat before the constraint lands, then bring it back.
- **The loop:** the last hit should be the first hit again, or a quiet echo of it. Do not end on a riser that
  resolves after the cut.
- **Silence is a tool.** One second of no music under a line can do more than another layer.

## Mix and master

`sfx.py` normalises each stem and computes the three volumes. `master.py` does the final loudness pass. For a
chunked render, pass `--remix` so the mix is rebuilt from the stems rather than the concatenated chunk audio:

```bash
python ../scripts/master.py <slug> --skip-render --remix
```

Each AAC chunk carries about 43 ms of encoder priming; concatenating ten chunks puts the voice 0.34 s late by
70 s. The picture is fine, but the lip sync is not. `--remix` mixes `voice.wav`, `sfx.wav` and `music.wav` at the
timeline volumes, then normalises that mix, so the voice is sample-aligned at every cut.

Targets:

- **-14 LUFS integrated**, +/- 1 LU.
- **True peak under -1.0 dBTP.**
- Voice forward and intelligible on a phone speaker.
- Music 5-10 dB under the voice; effects 3-8 dB under the voice at their peak.
- No clipping, no long silence at the head or tail, no audio after the last word beyond the `tail`.

`master.py` prints the measured LUFS, true peak and Shorts spec. `verify.py` re-measures the final file and
fails if the mix or spec is off. Do not publish on "it sounds fine on my headphones" alone.

## Licenses and attribution

- Only **CC0** and **CC-BY** Freesound clips are fetched. NC, Sampling+ and other licenses are filtered out.
- CC0 needs no credit. CC-BY does: `sfx.py` writes the exact lines to `out/<slug>/attribution.json` and prints
  them. Put them in the video description before publishing.
- Never use a copyrighted song, film sting, game sound or a competitor's audio.
- AudioCraft weights are CC-BY-NC 4.0; a generated clip is not a publish-safe asset on a monetised channel.
  Freesound is the default for a reason.

## Cost and caching

- Everything is free: Freesound, local AudioCraft, local KokoroTTS. `costs.json` rows are 0-credit records of
  what was fetched or generated.
- `sfx.py --dry` lists what is missing and the top Freesound candidates before anything is downloaded.
- Freesound picks are cached by query + sound id; AudioCraft takes by model + prompt + length. The library is
  shared across episodes: reuse a hatch, a servo or an alarm instead of fetching a near-duplicate.

## Do not

- Do not use copyrighted music, film stings, game sounds or a competitor's audio.
- Do not publish a CC-BY clip without its credit line in the description.
- Do not put a loud hit on every word; the cuts are the rhythm, not the syllables.
- Do not let the music mask the voice. If you cannot hear every word on a phone, the mix is wrong.
- Do not add a sound after the last word unless it is part of the loop.
- Do not master to -14 LUFS by ear; run the measurement.
