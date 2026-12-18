# Handoff

Updated: 2026-12-18
Branch: `automation-v1`

## Done
- Task 1 `8753ed7`: `visual_check.py` handles dict-shaped `episode.json.shots`.
- Task 2 `3feac0b`: `queue.json`: glass-rain, cold-sun, venus-year, colors-had-sounds = `needs_human`.
  `next_brief.py --peek` -> exit 3 (no ready briefs).
- Task 3: `upload_youtube.py --check` -> `needs_reauth` (exit 4). `NEEDS_OWNER.md` written, toast sent.
  Blocked: owner only. Uploads paused; everything else continues.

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

## Questions for Claude
1. Was `visual_check_shape_fix.patch` supposed to be more than dict-shaped `ep.shots` support?
   (That was the only crash; calibration still passes.)
2. The brief names 3 tasks as hard stops but only reauth fired. Anything else you want escalated?
3. `colors-had-sounds` is a local episode not previously queued; is adding it to `queue.json` right?

## Next step
Task 4 (V4): motion polish in the engine; measure render time per stage.
