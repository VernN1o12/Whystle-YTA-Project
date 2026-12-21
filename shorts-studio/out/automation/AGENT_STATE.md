# Agent state

Updated: 2026-12-22
Branch: `automation-v1`

## Current task
Task 5 (V5): build `moon-fingernails-v2` as a NEW episode (keep v1). Authoring, gates, stills and
the first full render are done; the run stopped at publish-kit because `out/<slug>/publish.json`
was missing. The publish kit is now authored and passes `shortscheck --publish`; the next run
re-renders the same source end to end to leave a clean `status.json`, then writes `v5.md`.

## Last finished step
Task 5 step 4b (first full render):
- `run_episode.py moon-fingernails-v2 --from gates` ran gates, voice, plan, stills, sound, render,
  master, verify, look-variety, thumbnail; all passed.
- Final master: `out/moon-fingernails-v2/moon-fingernails-v2-final.mp4`, 26.8 s, 1080x1920,
  -14.0 LUFS, -1.5 dBTP, 27.3 cuts/min, 13 segments, 0 credits. `verify.py` ok.
- Render: 3 chunks (0-287, 288-575, 576-789) at concurrency 2: 70.4 + 74.2 + 58.1 = 202.7 s.
  Stills 148.0 s, master 8.9 s, verify 2.5 s, look-variety 2.1 s, thumbnail 11.9 s.
- `look_variety.py`: 26.8 s, 23 shots detected (49 cuts/min), 9 distinct looks, 21% near-static;
  target 6 looks for snap: PASS.
- publish-kit failed only because `out/moon-fingernails-v2/publish.json` did not exist (not a gate
  or render failure). Authored it now (3 titles, one recommended; description 3 lines; 10 tags;
  first tag exact search phrase). `shortscheck.py moon-fingernails-v2 --publish`: 0 errors,
  0 warnings.
- Commits this task: `bc8999e`, `fd13a78`, `7648af1`, `8e6795c`, `8b8df1f`.

## Next step
1. From `shorts-studio` re-run the pipeline for a clean final status:
   `python -X utf8 ../scripts/run_episode.py moon-fingernails-v2 --from gates`
   (about 7 min: stills ~148 s, render ~203 s, master/verify/look/thumbnail/publish ~30 s).
2. Then write `out/automation/v5.md` with before/after numbers. v1 snapshot in
   `out/moon-fingernails-v1/`: 26.8 s, -14.0 LUFS, -1.5 dBTP, 10 shots, 20.5 cuts/min,
   visual_check FAIL on 6 rules (looks 1, inserts 0%, bucket 100%, cards 0, devices 1,
   body-action 0). v2: 12 shots + loop, 27.3 cuts/min, looks 10, inserts 58%, bucket 17%,
   cards 4, devices 12, body-action 1, visual_check PASS.
3. Confirm `src/episodes/moon-fingernails/`, `out/moon-fingernails/`, `public/moon-fingernails/`
   unchanged vs their snapshot; commit v5.md and update AGENT_STATE/HANDOFF/DECISIONS.

## Half-done files
`out/moon-fingernails-v2/` (ignored) has the final mp4, thumbnail, publish.json, board/, frames/,
run.log, status.json. No source file is half-edited. Next task after V5 is task 6 (nightly job +
`scripts/resume_agent.py` + `opencode.json` deny rules), then 7-9.

## Resume command
```
opencode run --auto "Read shorts-studio/out/automation/AUTONOMY.md and AGENT_STATE.md, then continue the work."
```

## Blocked: owner
- Uploads: `invalid_grant` (see `NEEDS_OWNER.md`). Owner runs `upload_youtube.py --login`.
- `OWNER_APPROVED_V2` missing: nightly scheduler stays unregistered; 3/week cap once it exists.
