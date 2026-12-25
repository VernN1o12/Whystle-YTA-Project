# Handoff

Updated: 2026-12-25
Branch: `automation-v1` (`main` preserved at `6dc439a`; `master` baseline `0a3fc2a`)

## Uploads (private, verified via YouTube API)
| Episode | Video ID | API status | Uploaded (+08:00) |
|---|---|---|---|
| `longer-days` | `-AVmku65uqo` | `private`, processed | 2026-12-25T09:32:01 |
| `lightning-heat` | `6YwFZg6uZIg` | `private`, processed | 2026-12-25T09:32:18 |
| `closest-to-space` | `deoVmzK-rNw` | `private`, processed | 2026-12-25T09:32:35 |

- `upload_youtube.py <slug>` exit 0 all three; URLs `https://youtube.com/shorts/<id>`; thumbnails
  set; `queue.json` -> `uploaded`; `channel.json`, `out/<slug>/upload.json`, `alerts.jsonl` updated.
- API read-back (`videos.list(part=status,snippet)`): `privacyStatus=private`, `uploadStatus=processed`,
  channel `Whystle Animation` for all three. Nothing public.
- Day-6 reminder: `WhystleYouTubeReauth` Ready, runs `2026-12-31T09:30:00+08:00` (`--remind`).
  Fixed `reminder_at` (old 09:00 trigger no-op'd since login 09:29:19 < 6 days); clamps to 6-day
  mark. `--check` exit 0 (refresh OK; expiry 2027-01-01 09:29); reminder unit test 8/8 PASS.
- Push: pending normal push of `automation-v1` to `origin` (no force); result in `AGENT_STATE.md`.

## Done
- Task 1 `8753ed7`: `visual_check.py` handles dict-shaped `episode.json.shots`; `--calibrate` exit 0.
- Task 2 `3feac0b`: queue cleanup, 4 old items `needs_human`; `next_brief.py --peek` exit 3.
- Task 3: owner login done 2026-12-25; upload auth OK; all three V6 uploads complete above.
- Task 4 `bcbe956`/`4b58273`/`b2b95d1`: V4 motion polish; 60-frame chunk 33.4 s (~0.56 s/frame).
- Task 5 `bc8999e`..`38bd289`: `moon-fingernails-v2` (v1 untouched), gates/clean run/`publish.json`, `v5.md`.
- Task 6 `8b65a3d`,`238682a`,`fa3490b`,`5c113a6`,`7eeb09b`,`7f59664`: resume agent, deny-only
  `opencode.json`, `nightly.py`, `phase6.md`; `WhystleNightly` NOT registered until
  `OWNER_APPROVED_V2` (3/week cap); wake probe OK in Modern Standby; lid-close test owner-only.
- Task 7 V6, evidence `v6.md` (3/3 authored, 3/3 rendered, 3/3 uploaded private + API verified):
  - `longer-days`: `0e006cc` (free nemotron fallback), caption unit fix `6bc162a`, 29.4 s; upload `-AVmku65uqo`.
  - `lightning-heat`: `7455013` (attempt 2, free fallback), camera/pose repair, 28.6 s `cf3a574`, upload `6YwFZg6uZIg`.
  - `closest-to-space`: attempt 1 pass A/B deepseek free; `de686a6` (`plan.py` `avoid_point_edges`
    DP, `maxWords` 3, stillroom S6-S8 repair); tail `a2dcde6` (gates pass, numeric board 9/9, free
    vision 503 -> `owner_review=true`, publish kit ok); clean 31.3 s `ffc49c1`; upload `deoVmzK-rNw`.
- Task 8 `64c8114`: `cloud_feasibility.md`; swangle vs angle SSIM 0.9952 / PSNR 47.35 dB but
  ~15.5x wall / ~100x CPU -> keep local `--gl=angle`, swangle only headless fallback.
- Task 9 `6b5ecd1`: free-step retries/backoff (never reauth exits 4/11 or paid), `cleanup_chunks`
  after `verify OK`, <15 GB warning, weekly summary, self-test 53 PASS, `phase7.md`.

## Key numbers
- V6 walls: `longer-days` 535.2 s, `lightning-heat` 390 s, `closest-to-space` 393 s; all 1080x1920,
  -14.0 LUFS, 0 credits. `closest-to-space`: 88 words, 30.8 s / 925 frames, 9 shots, 5 beats,
  33 caption chunks, 17.9 MB, 21 QA frames 0 failed, 6 looks / 33 cuts/min, 4 verified claims,
  chunks cleanup freed 26.1 MB, `nightly.confirm_gates` [] problems.
- V5 `moon-fingernails-v2`: 26.8 s, 9 looks, 18 QA frames 0 failed, verify OK, 0 credits; phase 7 self-test 53 PASS.

## Blocked: owner
- `OWNER_APPROVED_V2` missing: `WhystleNightly` stays unregistered; 3/week cap.
- Task 6 lid-closed physical test: owner-only (AC policy verified in `phase6.md`).
- Vision storyboard review unavailable for all three V6 episodes (free VL 503/429): numeric gates
  passed, `owner_review=true`; storyboards at `out/<slug>/storyboard.jpg`.
- Private uploads await owner review before anything is made public (`channel.json` next_action).
- Telegram optional: needs owner bot token in env; toast + `alerts.jsonl` work without it.

## Decisions
- Caption edge fix in `plan.py` (`avoid_point_edges`), protected gates untouched; existing
  episodes' caption splits byte-identical.
- `closest-to-space` attempts recorded as 2 (pass A attempt 1, pass B attempt 2 output repaired by
  hand and validated by the recovery tail); no third model call.
- Stillroom S6-S8 reframed on real set props; notes/beats describe actual set dressing only.
- Uploads stay private (`privacyStatus=private`); `upload_youtube.py` never publishes or comments.
- Reminder fix: `reminder_at` clamps to at/after the 6-day mark (never earlier than 09:00).
- Free models only (deepseek free / nemotron free fallback); zero paid usage.
- V5 reuses v1 script/science as `moon-fingernails-v2`; cloud spike keeps local angle.
- Full options/undo for every decision in `out/automation/DECISIONS.md`.

## Questions for Claude
1. Register `WhystleNightly` as soon as `OWNER_APPROVED_V2` exists, keeping the 3/week cap?
2. Is owner review of the three private uploads plus V6 storyboards/thumbnails enough given the
   free vision endpoint was unavailable (503/429)?
3. After approving a private upload, should the owner set it public/pin the comment manually, or
   should an explicitly-approved publish step be built?

## Next step
None for the agent. All nine tasks done; three V6 uploads private + API-verified; day-6 reminder
scheduled 2026-12-31 09:30; normal push of `automation-v1` pending (result in `AGENT_STATE.md`).
Owner actions: review uploads/storyboards, add `OWNER_APPROVED_V2` when ready, lid-closed test.
