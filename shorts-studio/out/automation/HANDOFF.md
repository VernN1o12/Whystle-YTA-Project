# Handoff

Updated: 2026-12-22
Branch: `automation-v1`

## Done
- Task 1 `8753ed7`: `visual_check.py` handles dict-shaped `episode.json.shots`.
- Task 2 `3feac0b`: `queue.json`: glass-rain, cold-sun, venus-year, colors-had-sounds = `needs_human`.
  `next_brief.py --peek` -> exit 3 (no ready briefs).
- Task 3: `upload_youtube.py --check` -> `needs_reauth` (exit 4). `NEEDS_OWNER.md` written, toast sent.
  Uploads blocked: owner only; all non-upload work continues.
- Task 4 `bcbe956` (+ `4b58273`, `b2b95d1`): V4 motion polish (idle breathing/weight shift/blink/
  headTilt, 0.55 s entrances, caption-synced talk mouth, handheld camera drift + locked-shot push-in,
  card Ken Burns drift). Evidence `v4.md`.
- Task 5 `bc8999e`, `fd13a78`, `7648af1`, `8e6795c`, `8b8df1f`, `d7d6979`, `38bd289`:
  built `moon-fingernails-v2` as a new episode through `beats.json` -> `shots.json`; reused v1 script
  (72 words), voice, sfx and 4 science claims; reframed S4/S8/S10/S12 and moved versus card to S7;
  full clean run `run_episode.py --from gates` all stages exit 0 (`status.json` ok); authored
  `publish.json`; evidence `v5.md`. v1 source/artifacts verified untouched.

## Key numbers
- v1 `moon-fingernails` (snapshot `out/moon-fingernails-v1/`): 26.8 s, -14.0 LUFS, -1.5 dBTP,
  10 shots, 20.5 cuts/min, 1 look (look_variety FAIL), visual_check FAIL on 6 rules (looks 1,
  inserts 0%, bucket 100%, cards 0, devices 1, body-action 0).
- v2 `moon-fingernails-v2`: 26.8 s, -14.0 LUFS, -1.5 dBTP, 13 segments / 12 shots + loop,
  27.3 cuts/min, 9 look_variety looks (PASS, target 6), visual_check PASS (looks 10, inserts 58%,
  bucket 17%, cards 4, devices 12, body-action 1), 18 QA frames 0 failed, verify OK,
  `shortscheck --publish` 0/0, 0 credits.
- Clean run stage timings (s): preflight 3.3, gates 0.3, voice 1.1, plan 0.5, stills 167.9, sound 1.2,
  render 265.7 (3 chunks, concurrency 2), master 10.8, verify 3.0, look-variety 2.5, thumbnail 13.7,
  publish-kit 0.1.
- Upload token: `invalid_grant` (owner re-login needed).

## Blocked: owner
- Uploads (`invalid_grant`). Owner runs `python scripts/upload_youtube.py --login`; do not touch
  `WhystleYouTubeReauth`. All uploads stay private.
- `out/automation/OWNER_APPROVED_V2` missing: nightly scheduler stays unregistered; max 3 episodes/week
  cap applies once it exists (task 6).

## Decisions
- `automation-v1` created at `6dc439a`; all work commits there; `main` preserved.
- Shape patch absent; fixed `visual_check.py` directly (dict shots normalised).
- No renders of the four failing queue items; re-authoring deferred to V6 fresh briefs.
- Uploads paused only; everything else continues.
- V4 uses caption-driven talk mouth, 12 Hz idle/entrance/camera/card motion; all $0.
- V5 v2 is a new episode reusing v1 voice/script/sfx/claims; hand-authored via beats -> shots;
  loop returns to S1; cards S3/S5/S7/S10; S12 stroll left to match entrance direction.

## Questions for Claude
1. Was `visual_check_shape_fix.patch` supposed to be more than dict-shaped `ep.shots` support?
2. V5 keeps the v1 script/science and builds `moon-fingernails-v2` by hand through the V3 beat-sheet
   workflow (beats.json -> shots.json); the authoring model is exercised in task 7. OK?
3. `colors-had-sounds` has no `index.tsx`/composition so it cannot render as-is; still `needs_human`?

## Next step
Infra + task 6: create `scripts/resume_agent.py` (lock, 2 h max, `out/automation/resume.log`, quiet
exit on limit error), register `WhystleAgentResume` (every 3 h 08:00-23:00, wake), add project-level
`opencode.json` deny rules, then implement/test the task 6 nightly job respecting the 3/week cap
and no scheduler registration until `OWNER_APPROVED_V2` exists. Then tasks 7-9.
