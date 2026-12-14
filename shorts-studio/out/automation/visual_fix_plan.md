# Whystle Shorts Visual Fix - V0-V6 Execution Plan

Date: 2026-12-14
Branch: `automation-v1`
Budget: $0
Benchmark: `stop-time` (54.9 s master; `stillroom`; 20 shots; 4 phases; 1 light card reused as a poster)
Automated baseline: `moon-fingernails` v1 (26.8 s master; `void`; 10 shots; 1 measured look)
Status: approved. Execution starts in Build mode.

## Locked owner decisions

1. `stop-time` is the benchmark.
2. Calibrate the visual contract to what `stop-time` actually achieves. `stop-time` must pass with
   margin, `moon-fingernails-v1` must fail, and every failure must name the shot and the rule.
   Re-calibrate after three approved episodes.
3. Cards and documentation first. Build no new 3D sets in V2. Revisit new sets only if the owner says
   `moon-fingernails-v2` still looks flat after V5.
4. Defer the mouth until after V5. If still needed, use a precomputed voice-amplitude envelope written
   by a script as one number per frame, not word-timing mouth flaps.
5. Save this plan in the plan folder and as `out/automation/visual_fix_plan.md`.
6. Move the `author_episode.py` prompt fix to the start of V1: remove the `moon-fingernails` exemplar,
   remove the hardcoded `void` + spyglass template, allow `stillroom`, and use `stop-time` as the visual
   exemplar. No authoring run may produce another v1-like episode while the rest is built.
7. Do not register a nightly Task Scheduler job until V3 passes. If one is already registered, disable
   it until then. Current read-only check found no nightly job; only `WhystleYouTubeReauth` exists
   (2026-12-16 09:00). Leave the reauth task alone.
8. Fix captions in `plan.py`: keep a number and its unit together. `captions.maxWords` is 2 and
   `check_episode.py` must not be weakened. Use a display form such as `3.8 cm` as two tokens while the
   spoken form stays `three point eight centimeters`, or let an explainer card carry the number.
9. Keep upload `M42nT-qXMUc` private. Never make v1 public. Leave `colors-had-sounds` alone.

## Non-negotiables

- Do not modify or weaken `shortscheck.py`, `check_episode.py`, `qa_frames.py`, `master.py` or
  `verify.py`. Fix episode data instead.
- No paid services. Local ffmpeg, Python, numpy/PIL, Remotion and KokoroTTS only.
- No secrets in logs. `.secrets/` stays out of commits and output.
- Small reversible commits on `automation-v1`.
- Preserve all old work. Snapshot v1 before generating v2.
- The old `colors-had-sounds` folder is untracked and out of scope; never stage or change it.
- Uploads stay private. The owner reviews and publishes manually.

## V0 - Diagnosis

Deliverables:

- `out/automation/visual_diagnosis.md`
- `out/automation/visual_fix_plan.md` (copy of this plan)

Write the confirmed evidence:

| Measure | `moon-fingernails` v1 | `stop-time` |
|---|---|---|
| Preset / length | snap, 26.8 s | twist, 54.9 s |
| Shots | 10 | 20 |
| Set / phases | `void`, none | `stillroom`, 0/1/2/3 |
| Inserts with no actor | 0% | 50% |
| Distinct looks measured | 1 | 6 |
| Camera regions | 5, all in front of the same orb | 16: desk, window, poster, black screen |
| Body-action shots | 0/10 | 2/10 |
| Front-on actor shots | 10/10 | 10/10 |
| Explainer card | 0 | 1 full-screen card, reused as poster |
| Number caption | `three point` / `eight centimeters` split | card carries the full number |

Record the root causes:

1. The visual data stages one picture ten times. The benchmark stages six pictures inside one rich set.
   Pacing, cut rate and camera-move size are already comparable; visual substance is the gap.
2. `author_episode.py` points the model at `moon-fingernails` and hardcodes a `void` + spyglass shot
   template. It also omits `stillroom` from the allowed set/light list and hardcodes `Preset: snap`.
3. `plan.py` has no number-aware caption grouping. `captions.maxWords = 2` produces the split.
4. There is no audio-driven mouth. Expressions swap fixed mouth shapes. `stand` has no body idle bob;
   blinking does work.
5. `references/sets.md` and `references/data-contract.md` omit `stillroom` and its phases.

Acceptance: the diagnosis states the benchmark slug, confirms or corrects each MD root cause, and
records the scheduler status. No code changes in V0. Commit:

`docs(visual): add V0 diagnosis and execution plan`

## V1 - Unblock authoring first, then add calibrated gates

### V1a - Prompt fix first (blocking; before any authoring run)

Modify `scripts/author_episode.py`:

- Remove `src/episodes/moon-fingernails/episode.json` and `shots.json` from the visual reading list.
- Read `src/episodes/stop-time/episode.json` and `shots.json` as the visual reference. Use its staging,
  not its script.
- Remove the hardcoded shot template with `"set": "void"`, `"light": "void"`, `"prop": "spyglass"`.
  Replace it with a pointer to the shot shape in `stop-time/shots.json`.
- Replace the allowed set/light pairs with all registered sets and lights, including
  `stillroom`/`still`, and document phases 0-3 for `stillroom`.
- Remove the hardcoded `Preset: snap`, `780 frames` and fixed `8-12 shots` text. Read the preset from
  the queue brief or `episode.json.short.preset`; use that preset's word/shot/length ranges.
- Extract the reusable sound block to `references/sound-template.json` so the prompt no longer needs
  `moon-fingernails` at all. Keep the same cached clips and levels.
- Keep the rules that prevent invented fields, invented sources, paid services and publishing.

Canary before committing: build the prompt without running the model and assert it contains no
`moon-fingernails` visual reference, no hardcoded `void`/spyglass template, and does contain
`stop-time` and `stillroom`. Commit before any authoring or render can run.

Commit: `fix(author): use stop-time staging, allow stillroom, drop v1 template`
### V1b - Static visual gate

Add `scripts/visual_check.py <slug> [--calibrate <slug>...] [--preset <preset>]`.

Read `episode.json`, `shots.json` and `timeline.json` (timeline optional; required when present).
Print one row per rule with metric, target, pass/fail and the offending shot ids. Exit 1 on failure.

V1 rules, calibrated to `stop-time` and v1:

| Rule | snap | twist / choice | choice-long | Why |
|---|---|---|---|---|
| Static looks = unique `(set, phase, subject_kind, card)` | >= 3 | >= 5 | >= 6 | v1 = 1; stop-time = 8+ |
| Non-character inserts | >= 30% | >= 30% | >= 30% | v1 = 0%; stop-time = 50% |
| Max share in one `(set, phase, subject)` bucket | <= 50% | <= 50% | <= 50% | v1 = 100%; stop-time = 40% |
| Explainer-card appearances | >= 1 | >= 2 (1 unique + callback) | >= 3 | v1 = 0 |
| Staging devices = sets + phases + inserts + card appearances + FX kinds | >= 4 | >= 5 | >= 6 | v1 = 3; stop-time = 15+ |
| Body-action actor shots | >= 1 shot | >= 15% | >= 15% | v1 = 0%; stop-time = 20% |
| Number + unit caption integrity | required | required | required | v1 splits the 3.8 cm phrase |

Do not gate front-on/centred in V1. Both episodes are 100% front-on because the engine faces the actor
at the camera; the rule has no signal. Revisit only in V4.

Do not gate framing-type count in V1. v1 already uses close/medium/wide, so it cannot separate the
episodes.

Calibration note: the benchmark's light card is a set piece with no data marker. Add a non-rendering
`visual.cards` annotation to `stop-time/episode.json` for S5 (card) and S9/S10 (poster callback), or
treat cards as informational for the benchmark and hard-gate them from V2. Prefer the annotation: it
does not change the render and lets the card rule calibrate. Do not re-run `plan.py` on stop-time.

Wire the gate into:

- `scripts/author_episode.py` `gate_report`, after `check_episode --require-timeline`.
- `scripts/run_episode.py` `stage_plan`, after `plan.py` and `check_episode --require-timeline`.

Acceptance: `visual_check.py stop-time` exits 0 with margin; `visual_check.py moon-fingernails` exits 1
and names the exact failing shots and rules.

### V1c - Measured look gate

Add `scripts/look_variety.py <video.mp4>`:

- Sample at 15 fps; 72x128 grey for motion, 45x80 colour for looks.
- Hard cut = mean frame difference above 12; merge cuts closer than 3 frames.
- Per shot, take the middle frame; 4x4x4 colour histogram; group by L1 distance / 2 below 0.30.
- Report shots, cuts/min, distinct looks, near-static frame share and loudness (`ffmpeg ebur128`).
- Thresholds: snap >= 3 looks; twist/choice >= 5; choice-long >= 6; never below 25% of shots.
- Exit 1 if the measured look count is below target.

Calibrate: `stop-time` = 6 looks; `moon-fingernails` v1 = 1 look. Both are already measured.

Wire a new `look-variety` stage after `verify` in `run_episode.py`. On failure, write the report,
set `needs_human`, skip thumbnail/publish-kit, and leave all files in place. Do not auto-publish.

### V1d - Caption number/unit fix

Modify `scripts/plan.py` only:

- Add a small number/unit display map. Example: spoken `three point eight centimeters` becomes display
  `3.8 cm` (two tokens), while `words.json` and the spoken script stay unchanged.
- Apply the merge across punctuation-free number phrases; keep one caption chunk for the number and
  unit even when the display form uses two tokens. Never create a chunk that ends after `point` or
  separates the unit from its number.
- Update `moon-fingernails/episode.json` `captions.accent` to the display token's bare form (`38` for
  `3.8`) so the number still gets the gold accent. `check_episode.py` does not validate accent words,
  so no gate change is needed.
- Regression-test on `moon-fingernails` and `stop-time`: generate timelines only, do not render.
  Confirm `3.8 cm` is one caption card, `check_episode.py` still passes, and unrelated captions are
  unchanged except recorded number forms.
- If the display form proves unsafe, fall back to letting the V2 explainer card carry the full number
  and keep the spoken caption text intact. Do not weaken `check_episode.py`.

Acceptance for V1:

- Prompt no longer references the v1 visual exemplar or hardcoded void/spyglass shot.
- `visual_check.py` passes stop-time with margin and fails v1 with shot-level messages.
- `look_variety.py` reports 6 looks for stop-time and 1 for v1; stop-time passes, v1 fails.
- `3.8 cm` is one caption card; no gate weakened.
- Commits: prompt, gates, caption fix.

## V2 - Shot kit and explainer cards

Deliverables:

- `references/shot-kit.md` documenting:
  - Existing sets: `studio`, `void`, `scan`, `scan2`, `stillroom`, `habitat`, `mars_surface`,
    `greenhouse`, `schematic`.
  - `stillroom` phases 0-3: room as it was, light dies, photon streak, single spark/dark state.
  - Props: `keys`, `wrench`, `clipboard`, `seal`, `spyglass`, `paper`; plus set dressing such as the
    mug, desk, window, poster and light card.
  - FX: `ring`, `note`, `burst`, `star`.
  - Modes: `stand`, `stroll`, `march`, `sit`, `fall`.
  - Acting keys: `x`, `y`, `z`, `yaw`, `scale`, `mode`, `expr`, `look`, `blink`, `phase`, `wave`,
    `tilt`, `headTilt`, `facing`, `fork`, `helmet`, `prop`.
  - Camera vocabulary: dolly, truck, crane, pan/tilt, zoom, 3/4 angle, foreground parallax.
  - Card types and when to use each.
- Four card templates as DOM/SVG overlays, not 3D:
  1. Big number (`3.8 cm`, `300,000 km/s`).
  2. A-vs-B comparison.
  3. Ruler / scale bar.
  4. Timeline or labelled diagram.
- A `cards` block in `episode.json`, resolved by `plan.py` into `timeline.cards`:
  `{at, kind, title, value, unit, left, right, ticks, note}`. Render with a generic
  `ExplainerCard` component. The card must leave the caption band clear or hide captions while up.
- Card motion: cheap CSS/SVG drift or staggered reveal; no per-frame WebGL cost.
- Update `references/data-contract.md` and `references/sets.md` with `stillroom` and the card block.
- Update `new_episode.py` and the standard `index.tsx` template to render `ExplainerCard`.

V2 scope: use `stillroom`/`studio` for room, window, desk and poster beats; keep `void` for one space
look. Build no new 3D sets. Revisit only if the owner says v2 is still flat.

Acceptance: four card types render in a still; at least six sets documented with exact data keys; FX,
prop and acting menus documented; one demo still shows a card at phone size with the caption band clear.
Commit: `feat(visual): add shot kit and explainer cards`

## V3 - Two-pass authoring, beat sheet and self-review

- Add `beats.json` per episode: one row per spoken beat with `caption`, `see`, `set`, `framing`,
  `action`, `device` (prop/FX/card) and `proof`.
- Pass A writes `episode.json` + `beats.json`. Pass B writes `shots.json` from the beat sheet and shot
  kit only. Implement as two bounded `opencode run` calls in `author_episode.py`; do not rely on one
  prompt to do both.
- Update the prompt to read `references/shot-kit.md` and the visual contract, use `stop-time` as the
  visual exemplar, and require a distinct picture for every beat and a proof for every number.
- Add `beats.json` validation: every caption beat has a `see` entry different from the previous beat;
  every number has a card/insert proof; every shot has a reason to exist.
- Update the storyboard review prompt to the MD Appendix B checklist, not just "is Mara visible".
  If no vision model is available, rely on numeric checks and mark for owner review.
- Bounded repair: max 3 attempts, then `needs_human` with the failing gate output attached.
- Update `SKILL.md` step 4 to point at `shot-kit.md`, the visual contract and `beats.json`.
- Check `new_episode.py` / the queue for preset support; the prompt must never hardcode `snap` again.

Acceptance: given a brief, the system produces a beat sheet where every beat has a distinct visual and
every number has proof; `shots.json` passes `visual_check.py`. Do not register the nightly job until
this passes and the owner confirms.

Commit: `feat(author): two-pass beat sheet and visual self-review`
## V4 - Motion polish

- Add idle breathing/weight shift for `stand`, using the cheapest reliable method: mesh-level bob/sway
  in `stage.tsx` or a small pose oscillation. Blinking already exists.
- Require at least one entrance/exit using `x` + `mode: stroll`; author eye-lines and head turns to the
  object being discussed.
- Camera: vary starting regions and motivate moves. Do not gate on move types; the benchmark also uses
  simple dollies and the differentiator is staging.
- Add secondary motion only if cheap: prop swing, dust, hair, small screen shake on sound hits.
- Mouth: deferred until after V5. If needed, implement a precomputed voice-amplitude envelope as one
  number per frame, written by a script, and apply it to the lead actor. No word-timing flaps.

Acceptance: v1/v2 side-by-side shows Mara moving in every shot; render time stays within budget; no
regression in `qa_frames.py` or `verify.py`.

Commit: `feat(motion): add idle, entrances and purposeful staging`

## V5 - Regenerate `moon-fingernails-v2` and stop for owner review

- Snapshot v1 before touching anything: copy the final mp4, timeline, shots, episode, report and
  thumbnail to `out/moon-fingernails-v1/`. Keep upload `M42nT-qXMUc` private and untouched.
- Build `moon-fingernails-v2` as a new episode folder/composition (recommended), keeping the script and
  science. Do not overwrite v1.
- Use `stillroom`/`studio` for room, window, desk and poster beats; use `void` for one space look.
  Add four card types, inserts and a callback. Keep the loop: last image echoes the first.
- Report before/after in `out/automation/visual_fix_report.md`: looks, inserts, cards, caption
  integrity, render time, and gate results.
- HUMAN CHECKPOINT: the owner watches v1, v2 and `stop-time` and says whether v2 is closer. No upload.
  Stop here. Only if the owner says v2 is still flat may we revisit new 3D sets or the mouth.

Acceptance: v2 passes both visual gates, the caption fix is visible, the owner approves the direction,
and v1 remains intact and private.

Commit: `feat(episode): add moon-fingernails-v2 visual rebuild`

## V6 - Integrate and prove

- Wire the static gate into the nightly chain's plan stage and the measured gate after verify.
- Failures become `needs_human` with the report attached; do not auto-publish.
- Run three fresh briefs. Report pass rate, repair counts, render time and any `needs_human` in
  `out/automation/visual_fix_report.md`.
- Private upload only; owner publishes.
- Register the nightly Task Scheduler job only after V3 passes and the owner approves. If a nightly job
  was found earlier, keep it disabled until this point.

Acceptance: at least 2 of 3 fresh episodes pass the visual gates unattended and the owner approves
their look. Re-calibrate the contract after three approved episodes.

## Commit sequence

1. `docs(visual): add V0 diagnosis and execution plan`
2. `fix(author): use stop-time staging, allow stillroom, drop v1 template`
3. `feat(gates): add calibrated visual_check and look_variety`
4. `fix(captions): keep number and unit on one display card`
5. `feat(visual): add shot kit and explainer cards`
6. `feat(author): two-pass beat sheet and visual self-review`
7. `feat(motion): add idle, entrances and purposeful staging`
8. `feat(episode): add moon-fingernails-v2 visual rebuild`
9. `chore(pipeline): wire visual gates into the nightly chain`

## Risks and guards

- Overfitting to one benchmark. Re-calibrate after three approved episodes.
- Gates can be gamed by adding empty sets or FX. The beat sheet, numeric proof rule and measured look
  gate guard against it; owner spot-check remains required.
- DOM cards, idle and mouth changes can affect render time. Test with stills and one chunk before a full
  render; reduce shot count before reducing variety.
- The free authoring model may ignore the kit. Constrain it to the menu with `stop-time` few-shot
  examples and fall back to `needs_human` rather than inventing coordinates or sets.
- The old benchmark has no card metadata. Use the non-rendering `visual.cards` annotation for
  calibration or keep cards informational until V2; do not alter its rendered timeline.
- Documentation drift: update `sets.md` and `data-contract.md` when `stillroom` and cards are added.

## Definition of done

- [ ] `visual_diagnosis.md` written and root cause confirmed.
- [ ] Authoring prompt no longer points at v1 or the hardcoded void/spyglass template; `stillroom` allowed.
- [ ] `visual_check.py` and `look_variety.py` calibrated: stop-time passes with margin, v1 fails.
- [ ] `references/shot-kit.md` exists and four card types render.
- [ ] Beat sheet required before `shots.json`; two-pass authoring and self-review in `SKILL.md`.
- [ ] Mara has idle motion and at least one real action/entrance in v2.
- [ ] Caption number + unit stays together (`3.8 cm`).
- [ ] `moon-fingernails-v2` approved by the owner as clearly better than v1.
- [ ] Gates wired into the nightly chain; three fresh episodes run unattended with a written report.
- [ ] v1 and `M42nT-qXMUc` remain private and untouched.
