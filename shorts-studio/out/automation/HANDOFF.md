# Handoff

Updated: 2026-12-24
Branch: `automation-v1`

## Done
- Task 1 `8753ed7`: `visual_check.py` handles dict-shaped `episode.json.shots`; `--calibrate` exit 0.
- Task 2 `3feac0b`: queue cleanup, 4 old items `needs_human`; `next_brief.py --peek` exit 3.
- Task 3 blocked: owner: `upload_youtube.py --check` -> `needs_reauth` (exit 4, `invalid_grant`);
  `NEEDS_OWNER.md` + toast. All uploads stay private.
- Task 4 `bcbe956`/`4b58273`/`b2b95d1`: V4 motion polish (idle, entrances, talk mouth, handheld
  drift, auto push-in, card drift). 60-frame chunk 33.4 s (~0.56 s/frame).
- Task 5 `bc8999e`..`38bd289`: built `moon-fingernails-v2` (new episode, v1 untouched), all gates
  pass, clean run, authored `publish.json`, evidence `v5.md`.
- Task 6 `8b65a3d`,`238682a` (resume agent + `WhystleAgentResume`), `fa3490b`,`5c113a6` (deny-only
  `opencode.json`), `7eeb09b`,`7f59664` (`scripts/nightly.py`), evidence `phase6.md`:
  - `WhystleNightly` is NOT registered until `out/automation/OWNER_APPROVED_V2`; 3/week cap.
  - Wake probe fired on schedule in Modern Standby; AC policy verified, lid-close test owner-only.
- Task 7 V6, evidence `v6.md` (3/3 authored, 3/3 rendered, 0/3 uploaded):
  - `longer-days`: authored `0e006cc` (fallback `opencode/nemotron-3.5-lightning-free`), caption
    unit fix `6bc162a`, rendered 29.4 s, upload `needs_reauth`.
  - `lightning-heat`: authored `7455013` (attempt 2, free nemotron fallback), camera/pose repair,
    rendered 28.6 s `cf3a574`, upload `needs_reauth`.
  - `closest-to-space`: attempt 1 pass A/B deepseek free; caption edge fix `de686a6` (`plan.py`
    `avoid_point_edges` DP + `maxWords` 3), stillroom S6-S8 cameras/notes repair; tail `a2dcde6`
    (gates pass, numeric storyboard 9/9, free vision 503 -> `owner_review=true`, publish kit ok);
    rendered clean 08:40:40-08:47:13 31.3 s `ffc49c1`; upload `needs_reauth`.
- Task 8 `64c8114`: `cloud_feasibility.md`; swangle vs angle SSIM 0.9952 / PSNR 47.35 dB but
  ~15.5x wall / ~100x CPU -> keep local `--gl=angle`, swangle only as headless fallback.
- Task 9 `6b5ecd1`: retries with backoff on free upload/`--check`/notifier (never reauth exits
  4/11 or paid), `cleanup_chunks` after `verify OK`, <15 GB warning, weekly summary, self-test
  53 PASS, evidence `phase7.md`.

## Key numbers
- V6 wall times: `longer-days` 535.2 s (29.4 s final, 4 chunks 343.4 s), `lightning-heat` 390 s
  (28.6 s final, 3 chunks 238.2 s), `closest-to-space` 393 s (31.3 s final, 4 chunks 255.2 s);
  all 1080x1920, -14.0 LUFS, 0 credits.
- `closest-to-space`: 88 words, 30.8 s timeline / 925 frames, 9 shots, 5 beats, 33 caption chunks,
  17.9 MB final, 21 QA frames 0 failed, 6 looks / 33 cuts/min (look_variety), 4 claims verified;
  chunk cleanup freed 26.1 MB after `verify OK`; `nightly.confirm_gates` [] problems.
- V5 `moon-fingernails-v2`: 26.8 s, 9 looks, 18 QA frames 0 failed, verify OK, 0 credits.
- Nightly/phase 7 self-test 53 checks PASS; weekly summary written.

## Blocked: owner
- Uploads (task 3 + all rendered episodes): `invalid_grant: Token has been expired or revoked`
  (exit 4 `needs_reauth`). Owner runs `python scripts/upload_youtube.py --login`, then
  `python scripts/upload_youtube.py <slug>`; uploads stay private. See `NEEDS_OWNER.md`.
- `out/automation/OWNER_APPROVED_V2` missing: `WhystleNightly` stays unregistered; 3/week cap.
- Task 6 lid-closed physical test: owner-only (AC policy verified in `phase6.md`).
- Vision storyboard review unavailable for all three V6 episodes (free VL 503/429): numeric gates
  passed, `owner_review=true`; storyboards at `out/<slug>/storyboard.jpg`.
- Telegram optional: needs owner bot token in env; toast + `alerts.jsonl` work without it.

## Decisions
- Caption edge fix lives in `plan.py` (`avoid_point_edges`), protected gates untouched; existing
  episodes' caption splits byte-identical.
- `closest-to-space` recorded attempts 2 (attempt 1 pass A + attempt 2 pass B output repaired by
  hand and validated by the recovery tail); no third model call.
- Stillroom S6-S8 reframed on real set props; notes/beats describe actual set dressing only.
- Free models only throughout (deepseek free / nemotron free fallback); zero paid usage.
- V5 reuses v1 script/science as `moon-fingernails-v2`; cloud spike recommends local angle.
- Full options/undo for every decision in `out/automation/DECISIONS.md`.

## Questions for Claude
1. After owner re-login, should the three pending uploads be run one by one or left for the
   nightly pending-upload step (once `WhystleNightly` is registered)?
2. Is owner review of the three V6 storyboards/thumbnails enough given the free vision endpoint was
   unavailable (503/429)?
3. Should `WhystleNightly` be registered as soon as `OWNER_APPROVED_V2` exists, keeping the 3/week
   cap until then?

## Next step
None. All nine tasks are done or blocked: owner; `DONE.md` written; `WhystleAgentResume` disabled;
`WhystleNightly` not registered (waits on `OWNER_APPROVED_V2`). Owner actions are in `DONE.md`.
