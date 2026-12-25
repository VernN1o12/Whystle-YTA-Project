# DONE

Date: 2026-12-24 (updated 2026-12-25 after owner login + private uploads)
Branch: `automation-v1` (main preserved at `6dc439a`; `master` baseline `0a3fc2a`)
Status: all nine AUTONOMY tasks are done; three V6 episodes are private on YouTube (API-verified). Remaining items are owner review/approval. Resume task disabled.

## Task status

| # | Task | Status | Evidence / commits |
|---|---|---|---|
| 1 | visual_check shape fix patch | done | `8753ed7`; `visual_check --calibrate` exit 0 |
| 2 | Queue cleanup (4 old items `needs_human`) | done | `3feac0b`; `next_brief --peek` exit 3 |
| 3 | upload `--check` | done (owner login 2026-12-25) | token refresh OK, `--check` exit 0; 3 V6 uploads private + API-verified; `NEEDS_OWNER.md` |
| 4 | V4 motion polish | done | `bcbe956`, `4b58273`, `b2b95d1` |
| 5 | V5 `moon-fingernails-v2` | done | `bc8999e`..`38bd289`; `v5.md`; v1 untouched |
| 6 | Phase 6 nightly job | done; registration blocked: owner | `8b65a3d`, `238682a`, `fa3490b`, `5c113a6`, `7eeb09b`, `7f59664`; `phase6.md`; `WhystleNightly` not registered until `OWNER_APPROVED_V2` |
| 7 | V6 three fresh briefs | done | `0e006cc`, `6bc162a`, `7455013`, `cf3a574`, `de686a6`, `a2dcde6`, `ffc49c1`, `a0cce5d`; `v6.md`; 3/3 authored, 3/3 rendered, 3/3 uploaded private (`-AVmku65uqo`, `6YwFZg6uZIg`, `deoVmzK-rNw`) |
| 8 | Cloud spike (swangle vs angle) | done | `64c8114`; `cloud_feasibility.md`; keep local angle |
| 9 | Phase 7 hardening | done | `6b5ecd1`; `phase7.md`; self-test 53 PASS; weekly summary |

Closeout commits: `1436d6d` (HANDOFF), `DONE.md` + state commit (`484fefe`). Post-closeout
(2026-12-25): owner login, three private uploads + API privacy verification, reminder timing fix,
`HANDOFF.md` updated.

## Key numbers
- V6 render wall times: `longer-days` 535.2 s (29.4 s final), `lightning-heat` 390 s (28.6 s
  final), `closest-to-space` 393 s (31.3 s final); all 1080x1920, -14.0 LUFS, 0 credits.
- `closest-to-space`: 88 words, 30.8 s timeline / 925 frames, 9 shots, 5 beats, 33 caption chunks,
  17.9 MB final, 21 QA frames 0 failed, 6 looks / 33 cuts/min, 4 verified claims; chunk cleanup
  freed 26.1 MB after `verify OK`; `nightly.confirm_gates` [] problems.
- Cloud spike: swangle 1129.48 s vs angle 72.8 s per 288 frames (~15.5x wall, ~100x CPU), SSIM
  0.9952 / PSNR 47.35 dB; projected episode ~7 min angle vs ~1.8 h swangle.
- Uploads 2026-12-25 (owner login done 09:29:19 +08:00): `longer-days` `-AVmku65uqo` 09:32:01,
  `lightning-heat` `6YwFZg6uZIg` 09:32:18, `closest-to-space` `deoVmzK-rNw` 09:32:35; API shows
  `privacyStatus=private`, `uploadStatus=processed` for all three; nothing public, 0 comments.
- Day-6 re-login reminder: `WhystleYouTubeReauth` Ready, next run 2026-12-31 09:30 +08:00
  (`--remind`); fixed early-trigger no-op; expected token expiry 2027-01-01 09:29 +08:00.
- Zero paid services, models, API keys or credits used.

## Owner items (exact errors, no secrets)
- `out/automation/OWNER_APPROVED_V2` missing: `WhystleNightly` stays unregistered; 3/week cap.
- Task 6 lid-closed physical test is owner-only (AC wake/power policy verified in `phase6.md`).
- Vision storyboard review: free VL endpoint returned 503 (`longer-days`, `closest-to-space`) and
  429 `provider.free-limit` (`lightning-heat`); numeric storyboard gate passed for all three,
  `owner_review=true`. Storyboards: `out/<slug>/storyboard.jpg`; thumbnails: `out/<slug>/thumbnail.png`.
- Telegram optional: needs owner bot token in env; toast + `alerts.jsonl` work without it.

## Decisions (full details + undo in DECISIONS.md)
- Caption edge rule fixed in `scripts/plan.py` (`avoid_point_edges` DP) + `maxWords` 3 for
  `closest-to-space`; protected checks untouched, existing episodes' caption splits unchanged.
- `closest-to-space` attempts recorded as 2 (pass A attempt 1, pass B attempt 2 output repaired by
  hand and validated by the recovery tail); no third model call.
- Stillroom S6-S8 reframed on real set props; notes/beats corrected to actual set dressing.
- Free models only: deepseek free primary, nemotron free fallback; no paid switch on rate limits.
- V5 kept v1 script/science as new `moon-fingernails-v2`; cloud spike keeps local `--gl=angle`.
- Uploads set `privacyStatus=private` only; owner reviews and publishes manually. Day-6 reminder
  now clamps to the first minute at/after the 6-day mark when login is after 09:00 (was 09:00).
- Old work preserved: `legacy/`, `moon-fingernails-v1`, private upload `M42nT-qXMUc`,
  `colors-had-sounds`, old `out/stop-time/chunks/`, `out/lightning-heat/chunks/`; no force pushes,
  no history rewrites.

## Automation state
- `WhystleAgentResume`: Disabled on 2026-12-24 (exit 0; status Disabled, next run N/A).
- `WhystleNightly`: not registered (requires `OWNER_APPROVED_V2`).
- `WhystleYouTubeReauth`: Ready, next run 2026-12-31 09:30 +08:00 (`upload_youtube.py --remind`).
- Git: `automation-v1` pushed to `origin/automation-v1` (normal push, tracking set, no force);
  commits `989e78b` + `ccc0745` + push-status docs.
- `HANDOFF.md` current (<= 80 lines); `AGENT_STATE.md` final; `DECISIONS.md` current.
- Evidence index: `phase1.md`..`phase7.md`, `v1.md`..`v6.md`, `cloud_feasibility.md`,
  `weekly_summary.md`, `baseline.md`, `visual_diagnosis.md`, `visual_fix_plan.md`,
  `NEEDS_OWNER.md`, `HANDOFF.md`, `DECISIONS.md`, `AGENT_STATE.md`.
