# Agent state

Updated: 2026-12-22
Branch: `automation-v1`

## Current task
Task 7 (V6: 3 fresh briefs end to end). Step 7a done: 3 fresh `ready` briefs appended to `queue.json`
(`longer-days`, `lightning-heat`, `closest-to-space`; all preset `snap`, pattern twist; facts checked
against Mitchell & Kirscher 2023 Nature Geoscience, NOAA NWS JetStream, NASA Sun/Chandra/Chimborazo
geodesy via 2016 Geoazur). Existing 4 items stay `needs_human`.

## Last finished step
Step 7a (queue briefs). `next_brief.py --peek --json` returns `longer-days`.

## Next step
Author + render each fresh brief in order, one at a time:
1. `python -X utf8 scripts/author_episode.py longer-days` (free model, 2 passes A/B, up to 3 attempts)
2. `python -X utf8 scripts/run_episode.py longer-days --max-minutes 240`
3. confirm all gates (verify, shortscheck --publish, visual_check, look_variety, check_beats);
   try `python -X utf8 scripts/upload_youtube.py longer-days` -> expected `needs_reauth` (owner block).
Then repeat for `lightning-heat` and `closest-to-space`. Record attempts/repairs, render stage
timings, pass rate and `needs_human` items in `out/automation/v6.md`. If a free model reports
rate-limit/quota errors that cannot be resolved by the free fallback chain: write `paused: limit`
here, save state, stop cleanly (never switch to a paid model). Refresh
`out/automation/agent_active.lock` after each step so the 08:00 resume tick skips.

## Half-done files
`queue.json`: 3 ready items, not yet authored. Nothing rendering.

## Resume command
```
opencode run --auto "Read shorts-studio/out/automation/AUTONOMY.md and AGENT_STATE.md, then continue the work."
```

## Blocked: owner
- Uploads: `invalid_grant` (see `NEEDS_OWNER.md`). Owner runs `python scripts/upload_youtube.py --login`.
- `OWNER_APPROVED_V2` missing: `WhystleNightly` stays unregistered; 3/week cap applies.
