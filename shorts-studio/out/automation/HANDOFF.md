# Handoff

Updated: 2026-12-18
Branch: `automation-v1`

## Done
- Task 1: `visual_check.py` now accepts dict-shaped `episode.json.shots`; calibration still passes
  (`stop-time` pass with margin, `moon-fingernails` v1 fails six rules).

## Key numbers
- `stop-time` (twist): 20 shots, 7 static looks, 50% inserts, max bucket 50%, 3 cards, 8 devices,
  20% body action — PASS.
- `moon-fingernails` v1 (snap): 10 shots, 1 look, 0% inserts, 100% one bucket, 0 cards, 0 body
  action — FAIL as calibrated.
- `colors-had-sounds` (twist): 20 shots, 4 buckets, 1 insert, 0 cards — fails 3 rules (no crash).
- `glass-rain`, `cold-sun`, `venus-year` (snap): still the old void template, fail 5–6 rules.

## Blocked
- `out/automation/OWNER_APPROVED_V2` missing: no v2 upload/publish and no nightly scheduler yet.
- No owner login is available; `upload_youtube.py --check` will tell us whether uploads are alive.

## Decisions
- `automation-v1` created at `6dc439a`.
- Shape patch absent; fixed the same defect directly in `visual_check.py`.
- Queue episodes go to `needs_human`; no renders until they are re-authored against V4/V5.

## Questions for Claude
1. Should `colors-had-sounds` be added to `queue.json` as `needs_human` even though it is not a queue
   item? (It is a local episode, not a brief.)
2. After V5, is one owner approval enough to create `OWNER_APPROVED_V2`, or do you want v1/v2/benchmark
   watched side by side first? (Default: side-by-side first.)

## Next step
Task 2: queue statuses to `needs_human`; commit. Then task 3 upload check.
