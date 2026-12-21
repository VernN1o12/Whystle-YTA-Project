# Handoff

Updated: 2026-12-22
Branch: `automation-v1`

## Done
- Task 1 `8753ed7`: `visual_check.py` handles dict-shaped `episode.json.shots`; `--calibrate` exit 0.
- Task 2 `3feac0b`: queue cleanup, 4 items `needs_human`; `next_brief.py --peek` exit 3.
- Task 3: `upload_youtube.py --check` -> `needs_reauth` (exit 4, `invalid_grant`); `NEEDS_OWNER.md` + toast.
- Task 4 `bcbe956`/`4b58273`/`b2b95d1`: V4 motion polish (idle, entrances, talk mouth, handheld drift,
  auto push-in, card drift). 60-frame chunk 33.4 s (~0.56 s/frame).
- Task 5 `bc8999e`,`fd13a78`,`7648af1`,`8e6795c`,`8b8df1f`,`d7d6979`,`38bd289`: built
  `moon-fingernails-v2` (new episode, v1 untouched), all gates pass, clean run, authored `publish.json`,
  evidence `v5.md`.
- Task 6 `8b65a3d`+`238682a` (resume agent + `WhystleAgentResume`), `fa3490b`+`5c113a6` (deny-only
  `opencode.json`), `7eeb09b`+`7f59664` (`scripts/nightly.py`), evidence `phase6.md`:
  - `WhystleAgentResume` Ready, next 08:00; now also skips while `nightly.lock`/`run.lock` live or
    `agent_active.lock` heartbeat < 12 min (agent refreshes heartbeat each step).
  - `nightly.py`: cap 3 authored eps per rolling 7 days until `OWNER_APPROVED_V2`; `--register-task`
    refuses without marker so `WhystleNightly` is NOT registered; pending upload first; upload
    `--check` before authoring; author -> render -> independent gate confirmation -> private upload
    -> notify; keep-awake; lock; ledger `nightly_runs.json`; self-test 42/42 PASS.
  - Wake probe with identical task settings: fired on schedule 06:57:10 while in Modern Standby
    (entered 06:56:47); probe removed. AC power: RTCWAKE=1 (was 0), STANDBYIDLE=0, LIDACTION=0;
    DC unchanged. Physical lid-close test not possible for the agent; policy verified.

## Key numbers
- v1 `moon-fingernails` snapshot: 26.8 s, 10 shots, 20.5 cuts/min, 1 look, look_variety FAIL,
  visual_check FAIL on 6 rules.
- v2 `moon-fingernails-v2`: 26.8 s, 1080x1920, -14.0 LUFS, -1.5 dBTP, 13 segments / 12 shots,
  27.3 cuts/min, 9 looks (PASS), visual_check PASS (looks 10, inserts 58%, bucket 17%, cards 4,
  devices 12, body-action 1), 18 QA frames 0 failed, verify OK, `shortscheck --publish` 0/0, 0 credits.
- v2 clean stage timings (s): preflight 3.3, gates 0.3, voice 1.1, plan 0.5, stills 167.9, sound 1.2,
  render 265.7 (3 chunks, concurrency 2), master 10.8, verify 3.0, look-variety 2.5, thumbnail 13.7,
  publish-kit 0.1.
- Nightly self-test 42 checks; live `--dry-run` skip/no brief; `--register-task` refusal exit 1;
  deliberate alert test: `notify: log=ok toast=ok telegram=skipped`, redaction OK.

## Blocked: owner
- Uploads: `invalid_grant` (token expired/revoked). Owner runs `python scripts/upload_youtube.py --login`.
  All uploads stay private.
- `out/automation/OWNER_APPROVED_V2` missing: `WhystleNightly` stays unregistered; 3 eps/week cap.
- Telegram (optional) needs owner bot token in environment; toast + `alerts.jsonl` work without it.

## Decisions
- Uploads paused only; all non-upload work continues.
- Queue items `glass-rain`, `cold-sun`, `venus-year`, `colors-had-sounds` stay `needs_human`;
  fresh briefs instead for task 7.
- V5 rebuilt as `moon-fingernails-v2` reusing v1 voice/script/sfx/claims; v1 untouched.
- Nightly counts an authored episode at authoring start; failures count toward the 3/week cap.
- Wake/reauth handling: `needs_reauth` exits 4 with one re-login alert before authoring; upload-side
  reauth alerts once in `upload_youtube.py` (no duplicate nightly toast).

## Questions for Claude
1. V5 keeps the v1 script/science and hand-builds `moon-fingernails-v2`; authoring model is exercised
   in task 7. OK?
2. `colors-had-sounds` has no `index.tsx`/composition; left `needs_human`. OK?
3. Lid-closed physical test is owner-only; is the verified AC policy + manual steps in `phase6.md`
   enough for task 6?

## Next step
Task 7 (V6): add 3 fresh briefs to `queue.json` (status `ready`, `snap`/`twist`), run each end to end
(`python scripts/author_episode.py <slug>`, `python scripts/run_episode.py <slug>`, then private upload
attempt which hits `needs_reauth`); report pass rate, repairs, render time, `needs_human` items. Then
task 8 cloud spike (`--gl=swangle` on stop-time copy) and task 9 Phase 7 hardening.
