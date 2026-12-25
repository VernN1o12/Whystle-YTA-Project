# Needs owner

## 1. YouTube re-login — RESOLVED 2026-12-25
Owner completed `upload_youtube.py --login` (token obtained 2026-12-25T09:29:19+08:00).
All three V6 episodes were uploaded privately and read back via the YouTube API:
- `longer-days`: `-AVmku65uqo` — `privacyStatus=private`, `uploadStatus=processed`
- `lightning-heat`: `6YwFZg6uZIg` — `privacyStatus=private`, `uploadStatus=processed`
- `closest-to-space`: `deoVmzK-rNw` — `privacyStatus=private`, `uploadStatus=processed`

Nothing was made public. Re-login is needed again before the refresh token expires around
2027-01-01 09:29 +08:00; `WhystleYouTubeReauth` is scheduled for 2026-12-31 09:30 +08:00.

## 2. Review the three private uploads (owner-only)
Watch each private video in YouTube Studio. Local references: `out/<slug>/storyboard.jpg` and
`out/<slug>/thumbnail.png` (free vision VL was unavailable 503/429, so `owner_review=true`). Only
the owner sets a video public and pins the comment. Titles/URLs are in `channel.json`.

## 3. `WhystleNightly` registration waits on owner approval
`out/automation/OWNER_APPROVED_V2` is missing; `WhystleNightly` stays unregistered (3/week cap).
Task 6 lid-closed wake test is also owner-only (AC policy verified in `phase6.md`).

## 4. Optional
Telegram alerts need `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` in env; toast + `alerts.jsonl`
work without it.
