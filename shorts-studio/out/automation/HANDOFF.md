# Handoff

Updated: 2026-12-18
Branch: `automation-v1`

## Done
- Task 1 `8753ed7`: `visual_check.py` handles dict-shaped `episode.json.shots`.
- Task 2 `3feac0b`: `queue.json`: glass-rain, cold-sun, venus-year, colors-had-sounds = `needs_human`.
  `next_brief.py --peek` -> exit 3 (no ready briefs).
- Task 3: `upload_youtube.py --check` -> `needs_reauth` (exit 4). `NEEDS_OWNER.md` written, toast sent.
  Blocked: owner only. Uploads paused; everything else continues.
- Task 4 `bcbe956`: V4 motion polish (idle breathing/weight shift/blink/headTilt, 0.55 s entrances,
  caption-synced talk mouth, handheld camera drift + locked-shot push-in, card Ken Burns drift).
  tsc 0; `visual_check --calibrate` 0; `check_episode` 0 errors for stop-time + moon-fingernails;
  `check_author_prompt` 0. 60-frame chunk 33.4 s (concurrency 2, incl. launch+encode). Evidence `v4.md`.

## Key numbers
- Calibration: `stop-time` PASS (20 shots, 7 looks, 50% inserts, 50% max bucket, 3 cards, 8 devices,
  20% body action). `moon-fingernails` v1 FAIL (6 rules).
- `colors-had-sounds`: 20 shots, 4 buckets, fails looks (4<5), cards (0<2), devices (4<5).
- Upload token: age 7.9 d, expected expiry 2026-12-17 21:01 +08:00, `invalid_grant`.

## Blocked: owner
- Uploads (`invalid_grant`). Owner runs `python scripts/upload_youtube.py --login`; do not touch
  `WhystleYouTubeReauth`.
- `OWNER_APPROVED_V2` missing: nightly scheduler stays unregistered; 3/week cap once it exists.

## Decisions
- `automation-v1` created at `6dc439a`; all work commits there.
- Shape patch absent; fixed `visual_check.py` directly (dict shots normalised).
- Added `colors-had-sounds` as a `needs_human` queue item (was not in the queue).
- No renders of the four failing episodes; re-authoring happens after V4/V5.
- V4 mouth driven by caption clock (`speech`), 12 Hz quantised idle; camera auto push-in on stills;
  card drift; all $0 and reversible (`git revert bcbe956`).

## Questions for Claude
1. Was `visual_check_shape_fix.patch` supposed to be more than dict-shaped `ep.shots` support?
2. V5 keeps the v1 script/science and builds `moon-fingernails-v2` by hand through the V3 beat-sheet
   workflow (beats.json -> shots.json); the authoring model is exercised in task 7. OK?
3. `colors-had-sounds` has no `index.tsx`/composition so it cannot render as-is; still `needs_human`?

## Next step
Task 5 (V5): snapshot v1 under `out/moon-fingernails-v1/`, build `moon-fingernails-v2` as a new episode
(stillroom/studio + one void look, 4 card kinds, inserts, callback loop), run gates + look_variety,
render/master/verify, write `v5.md` with before/after numbers.
