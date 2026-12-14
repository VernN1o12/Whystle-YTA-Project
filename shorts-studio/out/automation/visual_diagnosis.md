# Visual diagnosis: `moon-fingernails` v1 vs the `stop-time` benchmark

Date: 2026-12-14
Branch: `automation-v1`
Benchmark: `stop-time` (`out/stop-time/stop-time-final.mp4`, 54.9 s master)
Automated baseline: `moon-fingernails` v1 (`out/moon-fingernails/moon-fingernails-final.mp4`, 26.8 s master)

## Verdict

The owner's diagnosis is confirmed: pacing, cut rate, motion energy and loudness are comparable. The
gap is **visual substance**. `moon-fingernails` stages one picture ten times. `stop-time` stages six
different pictures inside one rich set.

## Measured evidence

| Measure | `moon-fingernails` v1 | `stop-time` |
|---|---|---|
| Preset / master length | snap, 26.8 s | twist, 54.9 s |
| Picture length (storyboard) | 26.3 s | 49.0 s |
| Shots | 10 | 20 |
| Set | `void` in all 10 | `stillroom` in all 20 |
| Set phases | none | 0, 1, 2, 3 |
| Non-character inserts | 0% | 50% (10 of 20) |
| Distinct looks (MD measurement) | 1 | 6 |
| Camera positions/regions | 5, all in front of the same yellow orb | 16: desk, window, poster, black screen, light beam |
| Actor body-action shots | 0/10 | 2/10 |
| Actor shots with no `facing`/`yaw` key | 10/10 | 10/10 |
| Explainer card | 0 | 1 full-screen card, reused as a wall poster |
| Actor props | `spyglass` in 10/10 | none (mug, poster and desk are set dressing) |
| FX kinds | `ring`, `star` | none |
| Caption chunks | 38, `maxWords` 2 | 85, `maxWords` 2 |
| Camera move distance per shot | 0.10-0.55 m dolly | 0.09-0.31 m dolly |

The last row is important: the benchmark does **not** win by moving the camera more. It wins by
pointing the camera at different things.

## Root causes

1. **The visual data is one repeated picture.** Every `moon-fingernails` shot is `void`, `stand`,
   front-on Mara, `spyglass`, with only `expr`, `look` and `headTilt` keys. The camera dolly is tiny and
   always points at the same orb. There is no cutaway, insert, diagram, object close-up or set phase.

2. **The authoring prompt teaches the bad example.** `scripts/author_episode.py` tells the model to
   read `src/episodes/moon-fingernails/episode.json` and `shots.json` as the visual reference. It
   hardcodes a `void` + `spyglass` shot template, omits `stillroom` from its allowed set/light list,
   and hardcodes `Preset: snap` with a 780-frame target. The model is doing what it was told.

3. **The benchmark's advantage is staging, not acting.** `stop-time` uses one set, but it uses the
   room's geography: desk close-up, window beam, night window, full-screen light card, frozen mug,
   black screen, poster callback. It has ten actor-free inserts. Its actor keys are also mostly
   expression/head-tilt, and only two actor shots have body travel. The primary fix is visual
   staging; acting polish comes second.

4. **Caption split confirmed.** `moon-fingernails` uses `captions.maxWords: 2`. `plan.py` groups
   without number awareness, producing `three point` on one card and `eight centimeters` on the next,
   with `eight` in the accent list. The viewer sees "EIGHT CENTIMETERS" without the leading "three
   point".

5. **Mouth and idle confirmed.** There is no audio-driven mouth. The mouth is a fixed shape selected by
   `expr`. `stand` has zero body bob; only `march` and `stroll` bob. Blinking is driven by the director
   and does work.

6. **Documentation drift.** `references/sets.md` and `references/data-contract.md` omit `stillroom` and
   its phases even though `sets/index.ts` registers it.

## Why the MD's starting quotas cannot be used literally

The MD says the benchmark must pass with margin, but several starting values fail `stop-time` itself:

| MD starting rule | `stop-time` | `moon-fingernails` v1 | Problem |
|---|---|---|---|
| Max 2 consecutive shots in the same set | 20 | 10 | Benchmark uses one set for all 20 shots |
| Wren shots with real body action >= 50% | 20% | 0% | Benchmark fails |
| Front-on and centred <= 40% | 100% | 100% | Engine faces the actor at camera by default; no signal |
| Explainer cards >= 2 | 1 unique, reused | 0 | Literal unique count fails |
| Recurring prop in >= 3 shots | 0 actor props | spyglass in 10 | Rewards the bad episode |

V1 therefore calibrates on the benchmark's measured values. The rules that separate the episodes are:
distinct static looks, non-character inserts, maximum share in one set/phase/subject bucket, card
appearances, staging devices, body-action shots, and caption number/unit integrity. Front-on and
framing-type counts are not V1 gates.

## Scheduler and scope checks

- No nightly Task Scheduler job is registered.
- The only relevant scheduled task is `WhystleYouTubeReauth` on 2026-12-16 09:00. It is out of scope and
  has not been changed.
- Upload `M42nT-qXMUc` remains private. v1 must not be made public.
- `shorts-studio/src/episodes/colors-had-sounds/` is untracked and out of scope. It has not been staged
  or changed.

## What V1 must prove

- `visual_check.py stop-time` exits 0 with margin.
- `visual_check.py moon-fingernails` exits 1 and names the offending shots and rules.
- `look_variety.py` reports 6 looks for `stop-time` and 1 for `moon-fingernails`.
- The authoring prompt no longer points at v1 or the hardcoded `void`/spyglass template, and allows
  `stillroom`.
- `3.8 cm` is one caption card while the spoken form stays `three point eight centimeters`.
