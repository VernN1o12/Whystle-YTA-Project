# Shot kit

The menu an author uses to turn a beat into a picture. Read this with `references/data-contract.md`; the data
keys here are the ones `check_episode.py`, `visual_check.py` and the renderer actually read.

## The six-second test

A Short is not a slideshow of Mara talking. Before writing `shots.json`, make sure the episode can answer yes to
all of these:

- **A new picture every 2-3 s.** 20-30 cuts a minute, median shot 1.5-3.5 s, no hold over 5.5 s without internal
  action.
- **Distinct looks.** At least 3 for `snap`, 5 for `twist`/`choice`, 6 for `choice-long`. A look is the picture,
  not the shot: two shots of the same set, phase and framing are one look.
- **Non-character inserts.** At least 30% of shots have no actor. Object, light, screen, poster or environment.
- **No bucket over 55%.** Set + phase + subject (actor or insert) is the bucket. Ten `void` actor shots is one
  bucket at 100%, which is the v1 failure.
- **Devices.** At least 4 for `snap`, 5 for `twist`/`choice`, 6 for `choice-long`: sets, phases, inserts, cards,
  FX and body action count.
- **Body action.** At least one `stroll`/`march`/`sit`/`fall` shot for `snap`; at least 15% of actor shots
  otherwise.
- **Caption integrity.** A number and its unit are one caption unit (`3.8 cm`), never `three point` on one card
  and `eight centimeters` on the next.
- **Cards on inserts.** Never put an explainer card over a face. The panel occupies the top third of the frame;
  the caption band at `y: 0.7` must stay clear.

`visual_check.py` scores the data; `look_variety.py` measures the finished master. Both must pass. The static
gate is necessary but not sufficient: ten staged shots can still render as one dark room.

## Sets

A set is a procedural painted world built once per episode. Keep a Short to **four sets or fewer**; five or more
full worlds at 1080 x 1920 push the GPU toward a context loss. `phase` is a number the set's `update()` reads.

| Set | Picture | Light | Use it for |
|---|---|---|---|
| `studio` | warm plaster room: tall window, plank floor, desk, shelf, swatch board, rug, plant | `studio` | the normal world, opening, human scale, a room the audience recognises |
| `void` | dark painted stage with six floating colour orbs | `void` | one cosmic or abstract look; not the whole film |
| `scan` | dark lab with one portrait brain-scan monitor | `void` | a medical or technical readout insert |
| `scan2` | the same lab with two subjects | `void` | comparison of two readings, two patients |
| `stillroom` | dark study: one hard window shaft, suspended dust, desk, mug caught mid-fall, hanging droplets, stopped clock | `still` | time-stop explainers, light/photon proof, frozen-room poster |
| `habitat` | Mars habitat: deck, O2 dial, dead scrubber, suit bay, cryo pod, table, hatch, comms screen | `habitat` | survival choices, life-support stakes |
| `mars_surface` | butterscotch sky, rust dust, rover, backup dome, comms dish, Earth | `mars` | exterior scale, distance from home, travel |
| `greenhouse` | glass dome, two algae bioreactors, hatch, grow beds, O2 screen | `greenhouse` | food/oxygen, sealed-system proof |
| `schematic` | portrait power board: central cell and five systems | `schematic` | one diagram that explains the whole system |

### `stillroom` phases

`stillroom` is the benchmark set for a reason: it gives four genuinely different pictures without a new model.

| Phase | What the room does | Beats it serves |
|---|---|---|
| `0` | the room as it was: warm shaft, dust, mug mid-fall, clock stopped | hook, normal world, poster callback |
| `1` | the light dies: the shaft goes out, one spark remains | the black-screen turn, "nothing reaches your eyes" |
| `2` | the photon streak: one bright trail crosses the dark | light is frozen, photon proof, the mechanism |
| `3` | the single spark: almost dark, one point of light | the smallest unit, a quiet payoff, loop |

Use phases deliberately: a phase change is a new look even from the same camera. Do not use phase 1 and phase 3
back to back unless the difference is the point.

## Props

Hand props are drawn in the actor's canvas and must be held:

- `keys` — a ring of three keys; arrival, access, ordinary life.
- `wrench` — repair, a job, practical competence.
- `clipboard` — a checklist, a measurement, a plan.
- `seal` — a locking seal; a hatch, a promise, a closed system.
- `spyglass` — distance, looking at something far away.
- `paper` — a note, a map, a printed number.

Set dressing is part of the set, not a hand prop: the mug, desk, window, poster, light card, droplets, stopped
clock, dust, rug, plant and books in `studio`/`stillroom`; the O2 dial, scrubber, suit bay, cryo pod and comms
screen in `habitat`; the rover, dome and dish on `mars_surface`.

Rules:

- A prop meant to be held goes on the actor (`prop`), never floated in the set at hand height.
- A set prop is staged in the set and framed as an insert. Do not put a tiny prop at 8 km and expect it to read.
- One hero object per insert. Two competing readouts make neither readable at phone size.

## FX

`fx` entries are 2D cards drawn in the shot, in seconds on the shot clock:

```json
{ "kind": "ring", "x": -2.4, "y": 2.75, "z": -1.95, "t0": 0, "t1": 1.0, "size": 2.6, "seed": 3 }
```

| Kind | Picture | Use |
|---|---|---|
| `ring` | expanding sound rings | a hit, a pulse, a sonar-like beat |
| `note` | a musical note | music, an idea, a light moment |
| `burst` | an impact burst | a reveal, a snap, a hard cut |
| `star` | small stars | a sparkle, a precise point of light |

Use one effect per beat at most. FX are seasoning; an episode with an effect on every shot reads as noise.

## Modes and acting keys

Modes: `stand`, `stroll`, `march`, `sit`, `fall`. `stroll` and `march` move the actor; the others hold a pose.

Each actor has a base pose and optional `keys` (same shape plus `t`, in seconds on the shot clock). Interpolate
with `ease: "linear" | "out" | "inOut"`.

| Key | Unit | What it does |
|---|---|---|
| `x`, `y`, `z` | metres | position in the set; `y` is the ground plane, not height above it |
| `yaw` | radians | turn the whole body |
| `scale` | 1 = adult | resize for a child, a giant, a distant figure |
| `mode` | mode | stance or locomotion |
| `expr` | expression | `neutral`, `stern`, `grin`, `laugh`, `whistle`, `nervous`, `shock`, `relief`, `relief_open`, `dazed`, `pained`, `smile`, `smile_closed`, `lick` |
| `look` | -1..1 | eye direction; use it to point at the object being discussed |
| `blink` | bool/number | blink at this key |
| `phase` | number | set-specific state (see `stillroom`, `schematic`) |
| `wave` | 0..1 | raise the free hand; suppressed while a hand prop is out |
| `tilt` | radians | body lean |
| `headTilt` | radians | head tilt, small values |
| `facing` | -1, 0, 1 | turn the flat canvas left/right/front |
| `fork` | bool | Mara's signature fork; do not combine with a hand prop |
| `helmet` | `on`, `off`, `carry` | Mars wardrobe |
| `prop` | hand prop | keys, wrench, clipboard, seal, spyglass, paper |

Acting rules:

- The first actor key is at `t: 0`; the last is at or before `dur`. A key after `dur` leaves the actor frozen.
- Give the actor something to do: a head turn to the object, a weight shift, a `stroll` entrance, a prop hand.
- `stroll` needs somewhere to go. Move `x`/`z` across the shot, not in place.
- A reaction is a cut: `shock` on the face after the insert lands harder than a reaction in the same wide.

## Camera vocabulary

A camera is a list of keys. Two keys make a move; one key is locked off. The first key is `t: 0`, the last is
`t: dur`.

```json
"cam": [
  { "t": 0.0, "pos": [1.75, 1.45, 1.15], "look": [-0.35, 1.12, -1.3], "fov": 44, "ease": "out" },
  { "t": 2.27, "pos": [1.58, 1.43, 0.95], "look": [-0.25, 1.1, -1.32], "fov": 43, "ease": "out" }
]
```

| Move | How to write it | Use |
|---|---|---|
| locked off | one key | a card, a poster, a punchline hold |
| dolly in/out | `pos` moves toward/away from the `look` point, `look` fixed | emphasis, a realisation |
| truck | `pos` and `look` move sideways together | reveal a room, parallax past a foreground |
| crane | `pos.y` rises or falls, `look` fixed | scale, a body on the floor, a tall window |
| pan/tilt | `pos` fixed, `look` moves | follow an action without moving the camera |
| zoom | `fov` changes, `pos` fixed | a cheap push-in; use sparingly |
| 3/4 angle | `pos` offset in `x` and `z` from the `look` point | the default flattering angle; avoid dead-on |
| foreground parallax | a set prop close to the lens, then truck | depth without a new set |

Rules:

- `fov` 30-50. Wide (40-50) for rooms and inserts, long (30-38) for a face or a readout.
- Keep the `look` point on the subject, not the floor. A camera that looks at the floor reads as a mistake.
- Do not repeat the same framing on adjacent shots. Change size (wide/medium/close), angle (3/4, low, high) or
  subject (actor/insert).
- A move must be motivated: the actor walks, the light changes, a card arrives. A drift with no reason is filler.
- At 1080 x 1920 the Shorts player covers the top bar, bottom title/buttons and right rail. Keep faces and the
  key object inside the safe area; `stills.mjs --guides` draws the covered regions.

## Cards

Cards are DOM/SVG panels in output pixels, drawn by `src/engine/cards.tsx`. They cost no WebGL and read the same
on a phone. `plan.py` resolves `episode.json.cards` into `timeline.cards` with absolute `a`/`b` frames.

### Explainer cards

| Kind | Picture | Use |
|---|---|---|
| `number` | one huge value and unit, with a title and a note | a measurement, a distance, a time |
| `versus` | left label/value, a VS pill, right label/value | A vs B, with/without, before/after |
| `ruler` | a horizontal axis, ticks and a value marker | scale, distance, "where are we on this line" |
| `timeline` | a horizontal axis, ticks and a value marker | a process, a sequence, "now / +100M years" |

```json
"cards": [
  { "at": "S5", "dur": 2.6, "kind": "number", "title": "THE MOON DRIFTS",
    "value": "3.8", "unit": "cm", "note": "every year, farther from Earth" },
  { "at": "S9", "dur": 2.2, "kind": "versus", "title": "TIDE",
    "left": { "label": "MOON", "value": "1.1 m" }, "right": { "label": "NO MOON", "value": "0.4 m" } },
  { "at": "S11", "dur": 2.2, "kind": "ruler", "title": "DISTANCE", "value": "384,400 km",
    "ticks": [{ "at": 0, "label": "EARTH" }, { "at": 1, "label": "MOON" }], "valueAt": 0.62 },
  { "at": "S14", "dur": 2.2, "kind": "timeline", "title": "THE DAY GROWS", "value": "+1.7 ms",
    "ticks": [{ "at": 0, "label": "NOW" }, { "at": 1, "label": "FAR FUTURE" }], "valueAt": 0.55 }
]
```

Card rules:

- Put an **explainer card** on an insert, never on a face. The panel covers the top third; a close-up loses its
  eyes. The small A-D choice badge is different: it is a top-right tag and may sit on an actor shot.
- One idea per card. `title` is a short label, `value` is the number, `unit` is the unit, `note` is one line.
- `ruler` and `timeline` need 2-6 `ticks` with `at` in 0-1 and a short label.
- `dur` 1-20 s. Long enough to read (2-3 s), short enough to keep the pace.
- A card is not a substitute for staging. If the card is the only new picture for 3 s, the shot is still flat.
- Reuse the same fact later as a callback: the number card in the hook can return as a poster in the payoff.

### Choice badge and vote card

- `edit[].card` (A-D) is copied to `timeline.segments[].card`; `ChoiceCard` draws a small A-D badge top-right.
  Use one card per option beat, in A-D order, each on screen at least 0.8 s.
- `episode.vote` is required for `choice-long`; `plan.py` resolves it to `timeline.vote` (absolute `a`/`b`,
  question, four options). `VoteCard` draws the full-screen 4-up and `Captions` is hidden while it holds.
- Add `"chosen": "C"` to `vote` to highlight the option the protagonist picked. Without it, no option is
  highlighted.
- Keep the face above the vote card on the cut before it; the vote card is full-screen and replaces the picture.

## Insert recipes

An insert is the cheapest new look and the cure for "all Mara, all the time".

| Recipe | How | Best for |
|---|---|---|
| object close-up | no actor; camera 0.4-0.8 m from the mug, clock, keys, paper or prop | a number, a clue, a consequence |
| light proof | `stillroom` phase 1/2/3; camera on the shaft, streak or spark | "light is frozen", "a photon", "the smallest thing" |
| screen/diagram | `scan`, `scan2` or `schematic`; camera square to the readout | a measurement, a system, a comparison |
| poster/light card | `stillroom` phase 0 with the camera on the wall card | the thesis, a callback, a chapter title |
| environment | `mars_surface`, `greenhouse`, `habitat` wide, no actor | scale, isolation, stakes |
| hands/object in frame | actor cropped at the hand, face out of frame | a held prop without losing the human |

Do not count a shot as an insert if an actor is still visible. `visual_check.py` counts `actors: []` only.

## Beat-to-shot recipes

| Beat | First shot | Then | Device |
|---|---|---|---|
| hook | medium actor in a distinctive set, 3/4, eye-line to the object | cut to the object or a card | prop, card |
| claim | actor + prop, camera closer than the hook | insert that proves the claim | prop, insert |
| number | insert of the object | number card on the insert | card |
| mechanism | insert A (phase 1) | insert B (phase 2) or actor reaction | phase change |
| turn | wide, low angle, different set or light | close reaction | set/light change |
| payoff | callback angle from the hook | same set, different phase or light | phase, card |
| loop | the first image, re-staged | hold one beat longer | phase, light |

## Look budget

Plan the looks before the shots:

| Preset | Shots | Looks | Inserts | Devices | Body action |
|---|---|---|---|---|---|
| `snap` | 4-12 | >=3 | >=30% | >=4 | >=1 shot |
| `twist` | 8-20 | >=5 | >=30% | >=5 | >=15% of actor shots |
| `choice` | 10-24 | >=5 | >=30% | >=5 | >=15% of actor shots |
| `choice-long` | 20-36 | >=6 | >=30% | >=6 | >=15% of actor shots |

No set/phase/subject bucket over 55%. If one set is over half the film, add an insert or move a beat to another
set; do not add a new set just to game the count.

## Before you commit `shots.json`

- [ ] Every shot has a reason to exist; no two adjacent shots share framing, set and subject.
- [ ] At least 30% of shots are inserts with `actors: []`.
- [ ] At least 3/5/6 distinct looks for the preset, and no bucket over 55%.
- [ ] At least one body-action shot (or 15% of actor shots for twist/choice/choice-long).
- [ ] Every number has a proof: insert, number card or light card.
- [ ] Explainer cards sit on inserts, not faces; the caption band is clear.
- [ ] The first and last shots rhyme, but the last is not a freeze-frame copy.
- [ ] `python ../scripts/check_episode.py <slug>` passes; `python ../scripts/visual_check.py <slug>` passes.
- [ ] After the render, `look_variety.py out/<slug>/<slug>-final.mp4 --slug <slug>` passes.

If a rule fails, fix the data. Do not weaken the gate.
