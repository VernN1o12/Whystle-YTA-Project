# Character and cast

**Mara is the channel's hero.** Pip is retired. The old Pip assets and `Bridge.tsx` episodes are archived under
`legacy/` and must not be imported, copied into a new episode, or used as a reference for a new character.

The character lock is `assets/character/mara-lock.png`: a full-scale frame from the studio (interim). Once the
Moon episode is finished, replace it with a frame from that film — the lock must be a real frame, not a concept
drawing. If a new wardrobe makes Mara unrecognisable next to that image, the wardrobe is wrong.

`Wren` remains in the cast as support. She is not retired, but she is not the protagonist.

## The lock

Mara is a flat 2D figure drawn into the same 600 x 1000 canvas as the rest of the cast, then lit by the 3D set.

- **Head:** round, oversized, about one third of the body height. The same head shape and face placement every
  time (`headBlob(seed, BUILD.adult.a, facing)`, seed **17**).
- **Hair:** a low curly puff — a wide scalloped dome above the hairline with three interior curl arcs, and loose
  face-framing curls at the temples. The hairline must leave a clear band of forehead: the brows never fall
  under a fringe. The silhouette must stay Mara.
- **Face:** warm brown skin `#b97a56`, thick dark brows, a small mouth, eyes simple dark ovals. **No glasses.**
  The face carries itself; the eyes must stay legible at phone size, so no dark mass over the brow.
- **Hoops:** two small brass hoops at the earlobes, always together. If the role needs her ears covered, use a
  different head accessory rather than removing one hoop.
- **Outfit:** dark midnight field jacket `#22314e`, a cream knit `#e8ddc8` at the V, olive trousers `#5d6b3a`,
  dark boots, brass buttons `#c9a24a`, a leather belt, a satchel strap.
- **Signature prop:** the brass spyglass. It is optional; when a scene needs both hands, it stays at home.
- **Line:** the same dark plum ink weight as the rest of the cast. No thick-and-thin "comic" outline, no
  gradient skin, no realistic shading.
- **Proportions:** the same rig as `BUILD` in `engine/bridge/toon.ts`. Do not stretch the torso, shrink the
  head, or give Mara five fingers. The house style is a designed simplification.
- **Palette:** midnight / olive / brass / warm brown. No teal, so she never reads as Wren.

The wardrobe, hair styling, age of the role and props may change per episode. The head, face, proportions,
line weight and colour logic do not.

## The cast table

The cast lives in `shorts-studio/src/engine/toon/outfits.ts`. A shot names a `cast` key:

| Key | Who | Wardrobe | Use |
|---|---|---|---|
| `mara` | Mara | midnight field jacket, cream knit, olive trousers, brass hoops, puff | default hero, explainers, studio and void |
| `wren` | Wren | teal overshirt, rust trousers, indigo bob, brass glasses | support, ensemble, music beats, POV for Wren-filmed stories |
| `sam` | Sam | rust jacket, gold cap, kid build | younger brother / audience stand-in |
| `doc` | Doc | cream coat, dark trousers, brown hair | expert, doctor, mission control |
| `voss` | Commander Voss | cream pressure suit, rust shoulder panels, cropped hair | Mars survival lead |
| `chen` | Dr. Chen | teal coveralls, brass belt, dark bob, glasses | Mars botanist |
| `kovic` | Engineer Kovic | orange EVA suit, grey harness, moustache, stout build | Mars engineer |

`voss`, `chen` and `kovic` are **Mars wardrobe variants on the same house rig**, not a different art style. A
survival `choice` may bill the Mars crew as an ensemble: Voss the commander, Chen the botanist, Kovic the
engineer. A `choice-long` is **Mara POV**: bill Mara as the protagonist, with Voss and Chen as the crew who argue,
demonstrate and oppose. Kovic remains available for the short ensemble `choice` but is not in the 90 s cut.

## POV

A `choice-long` is Mara's film. She is in the hook, the failed fix, the decision and the judgement. Voss and
Chen can set the stakes, run the test or push back, but they do not make the choice for her. If a beat can be
played by any crew member, give it to Mara; if it can only be played by the engineer, it is probably a `choice`,
not a `choice-long`.

Do not add a new cast key unless you also add it to `CAST` and render a cast sheet. A key that is not in `CAST`
silently falls back to `mara`, which is worse than a visible error.

## Wardrobe rules

- Wardrobe follows the **topic**, not the mood. A Mars story gets flight suits; a kitchen story gets an apron.
- Keep the palette to 3-5 colours. One accent (brass, red, olive) is enough.
- The outfit must read at phone size. A tiny badge is texture, not information.
- No brands, logos, team crests, real uniforms or famous-character cosplay.
- A hat or helmet may change the silhouette; the face and head shape must still be Mara's (or the cast key's).
- A character can be wet, dusty, frosted or tired. Do not change their skin tone, face shape or age for a beat.

## Helmets

The EVA helmet is drawn in the same flat canvas as the head:

- `"helmet": "off"` — bare head. The default indoors.
- `"helmet": "on"` — a clear bubble over the face, with a gold visor reflection and a metal neck ring.
- `"helmet": "carry"` — the helmet is carried at the left hip, clear of the hand prop.

Rules:

- The bubble must have clearance around the hair. A hoop that touches the forehead reads as a wire, not glass.
- The specular highlight is a **thin streak high on the dome**, not a grey patch on the forehead.
- Frost is a `phase` from 0 to 1. Keep it subtle: a bright white rim reads as cracked glass. Frost creeps in
  from the rim, with a few short streaks, not a spiderweb.
- On the surface, the helmet is on. Indoors, it is off or carried. Do not mix the two in the same shot unless
  the action is the helmet going on or off.

## Hand props

The right hand can hold one prop:

| Prop | Draw |
|---|---|
| `keys` | a small keyring with three keys and a red fob |
| `wrench` | a heavy adjustable wrench |
| `clipboard` | a clipboard with a paper sheet |
| `seal` | a circular locking seal with a brass centre |
| `spyglass` | a brass pocket telescope: leather grip, collar, objective bell, teal lens |

Rules:

- The prop is drawn in the same flat canvas, held by the hanging right hand. It is not a 3D object.
- A prop suppresses the wave. Do not set both `prop` and `wave`; the hand cannot do both.
- The prop must clear the body, the caption band and the card. If it disappears behind a table, move the actor.
- Keep one prop per shot. A character holding keys, a wrench and a clipboard is a clutter read, not a character.
- The spyglass stays at her side. The engine has no raised-prop pose, so "looking through the spyglass" is an
  insert shot (the lens against the light, or the actor facing away) unless a raised pose is added to the rig.

## Acting keys

Each actor has a base pose and optional `keys`:

```json
{
  "name": "voss", "cast": "voss", "x": 0.25, "y": 0, "z": 0.35,
  "expr": "stern", "facing": 0, "helmet": "off", "prop": "keys",
  "keys": [
    { "t": 0, "expr": "stern", "headTilt": 1, "look": -0.3 },
    { "t": 3.7, "expr": "grin", "headTilt": -1, "look": 0.2 },
    { "t": 7.4, "expr": "stern", "headTilt": 0, "look": 0.3 }
  ]
}
```

- `t` is **seconds** on the shot clock, not frames.
- `expr`: `neutral`, `smile`, `grin`, `stern`, `shock`, `nervous`, `pained`, `relief`, `relief_open`, `oops`.
  Use the expression the beat needs; do not smile through a death scene.
- `look`: -1 to 1, the eye direction. Use it to point at a screen, a prop or another actor.
- `headTilt`: degrees of head roll. Small values (1-3) read as life; large values read as a cartoon.
- `facing`: -1, 0 or 1. `0` faces the camera; use 3/4 when the actor is talking to someone.
- `mode`: `stand`, `stroll`, `march`, `sit`, `fall`. The walk cycle is simple; do not ask for a run.
- `phase`: a per-actor number the set or wardrobe can read (frost, suit leak, etc.).
- `blink`: a boolean or a number. A blink is a single-frame accent, not a loop.

Keep the first key at `t: 0` and the last key at or before the shot's `dur`. A key after the cut is a pose the
viewer never sees.

## Cast sheet

After adding or changing a cast entry, render a still of the new look in the studio and compare it to
`assets/character/mara-lock.png`:

```bash
node ../scripts/stills.mjs <slug> S1 --scale 0.5
```

If the new look has a different head shape, eye placement, skin tone or line weight, it is a new character, not
a wardrobe. Either fix it or add it deliberately to the cast table and document it.
