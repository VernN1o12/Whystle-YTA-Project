# Phase 5 — Private YouTube upload

Date: 2026-12-10, UTC+08.
Status: **complete; `moon-fingernails` is live on YouTube as a private test upload.**
Branch: `automation-v1`.
Commits: `ba422be` (uploader, alerter, schema/docs) and `d696eaf` (upload record, cleaner reauth alerts).

The uploader turns a passing publish kit into a private YouTube video. It never publishes publicly, never posts a
comment, and never logs a token or client secret. Re-running is a no-op once the video id is recorded.

---

## 1. What was added

| File | Change |
|---|---|
| `scripts/upload_youtube.py` | New uploader: OAuth login, resumable private upload, thumbnail, API read-back, duplicate guard, `needs_reauth`, day-6 reminder |
| `scripts/notify.py` | New free alerter: JSONL log, Windows toast, optional Telegram via environment variables |
| `scripts/next_brief.py` | Accepts the new `needs_reauth` queue status |
| `channel.json` | `youtube` config (`category_id` 28, `made_for_kids` false, private default) and the `moon-fingernails` upload entry |
| `.gitignore` | `.secrets/` is ignored before any token is written |
| `requirements.txt` | Pinned free Google API libraries |
| `SKILL.md` | Section 13 documents setup, commands, reauth, reminder and exit codes |
| `OPENCODE_AUTOMATION_PLAN.md` | Phase 5 tasks/acceptance and Appendix C status list include `needs_reauth` |

No gate was changed: `shortscheck.py`, `check_episode.py`, `qa_frames.py`, `master.py` and `verify.py` are untouched.

---

## 2. Authentication and reminders

- OAuth client type: **Desktop**, redirect `http://localhost`. The client JSON lives at
  `.secrets/client_secret.json`; `YOUTUBE_CLIENT_SECRET` can override it.
- Scopes requested: `youtube.upload` and `youtube.force-ssl` (thumbnail upload needs the latter).
- Token: `.secrets/youtube_token.json`, mode restricted where the filesystem supports it. The refresh token is
  stored only there; it is git-ignored and was never printed.
- Authorized channel: **Whystle Animation** (`UCqS2iK12dSLIXlhSLMIvv-Q`).
- Login time: `2026-12-10T21:01:14+08:00`; refresh checked OK after login.
- The app stays in Google Testing mode. Expected refresh-token expiry: about **2026-12-17 21:01 +08**.
- The login registers Windows Task Scheduler task `WhystleYouTubeReauth`, action
  `pythonw.exe scripts/upload_youtube.py --remind`, start boundary **2026-12-16 09:00 +08**. Task state is Ready
  and `NextRunTime` is 2026-12-16 09:00.
- `--check` forces a token refresh, reports age and expiry, and exits 10 from day 6. A daily job can surface it.
- The login log is at `%TEMP%\opencode\yt-login.out.log`; it contains the consent URL, not the token.

---

## 3. Upload behavior

```bash
python ../scripts/upload_youtube.py <slug> [--dry-run] [--force]
python ../scripts/upload_youtube.py --login [--no-reminder]
python ../scripts/upload_youtube.py --check [--notify]
python ../scripts/upload_youtube.py --remind [--force]
python ../scripts/upload_youtube.py --schedule-reminder
```

Before any API call the uploader re-runs `shortscheck.py <slug> --publish` and `verify.py <slug>`, then reads the
recommended title, description and tags from `out/<slug>/publish.json`. It uploads
`out/<slug>/<slug>-final.mp4` resumably with:

- `privacyStatus: private`
- `selfDeclaredMadeForKids` from `channel.json` (`false`)
- `categoryId: 28`, `defaultLanguage: en`, `license: youtube`, `embeddable: true`
- `notifySubscribers: false`

After upload it calls `videos.list(part=status,snippet)`, refuses to continue if the API does not report private,
sets `out/<slug>/thumbnail.png`, and writes:

- `out/<slug>/upload.json` — video id, URL, state, privacy, thumbnail result, verified snapshot
- `out/<slug>/status.json` — `youtube_id`, `upload_url`, `uploaded_at`
- `channel.json` — the existing `uploads` entry (no duplicate entry) and one `next_action`
- `queue.json` — `uploaded` when the slug is in the queue (older episodes are not)

It deliberately does **not** post or pin a comment. The vote/pin comment stays a manual owner action.

---

## 4. Acceptance evidence — `moon-fingernails`

Kit gates on the exact uploaded file:

```text
shortscheck.py moon-fingernails --publish   -> 0 errors, 0 warnings
verify.py moon-fingernails                  -> verify OK
```

| Item | Value |
|---|---|
| Video id | `M42nT-qXMUc` |
| URL | https://youtube.com/shorts/M42nT-qXMUc |
| Uploaded at | `2026-12-10T21:03:01+08:00` |
| Privacy (API) | `private` |
| Upload status (API) | `processed` |
| Title (API) | `The Moon Is Leaving at Fingernail Speed 🌙` |
| Description | 176 characters, matches the publish kit |
| Tags | 10, matching the publish kit |
| Made for kids (API) | `false`; `selfDeclaredMadeForKids` sent as `false` |
| License / embeddable | `youtube` / `true` |
| Thumbnail | `thumbnails.set` succeeded; 1080x1920, 416,528 bytes |
| Video | 10,856,223 bytes, 26.8 s, -14.0 LUFS, -1.5 dBTP |
| SHA-256 | `359a9300d732d2c97168e635326108d502c74256c2b33e52030a94c20ea467ef` |

The immediate post-upload snapshot in `upload.json` was taken while YouTube was still processing, so its
`made_for_kids` field is `null`. A fresh `videos.list` after processing reports `false`; the request itself always
sent `false`. The record's `verified.privacy` is `private` and `thumbnail_set` is `true`.

## 5. Duplicate guard

```text
python ../scripts/upload_youtube.py moon-fingernails
upload: already uploaded as M42nT-qXMUc (https://youtube.com/shorts/M42nT-qXMUc); use --force to upload again
exit 0
```

`upload.json` is the source of truth; `--force` is the only path that can create a duplicate.

## 6. Failure paths

| Test | Result |
|---|---|
| `--check` with the real token | exit 0; token refreshed; reminder not due |
| `--check` with a temp token whose age is 7 days | exit 10; day-6 reminder due; no real files touched |
| `--check` with a temp token whose refresh token is invalid | exit 4; `REAUTH REQUIRED: invalid_grant: Bad Request`; real token untouched |
| `needs_reauth` on a temp copy of `queue.json` (`glass-rain`) | status `needs_reauth`, `status_before_reauth: rendering`, `reauth_required: true`, reason in `upload.json`; `next_brief.py` accepts the queue |
| `notify.py --title ... --message ...` | exit 0; `out/automation/alerts.jsonl` entry written; Windows toast shown |
| Missing token | exit 11 with “run upload_youtube.py --login” |

On a `RefreshError`/`invalid_grant` during an upload, the real queue item is marked `needs_reauth`, the previous
status is preserved, `out/<slug>/upload.json` records the reason, and the owner gets the alert. The fix is
`--login`, then retry. No token value is written to alerts or logs.

## 7. Notes and limits

- The upload is **private**. The owner must watch it in YouTube Studio and set it public when happy; nothing in
  this phase publishes automatically.
- The pinned comment is not posted by the API. Copy it from `publish.json` and pin it manually after publishing.
- `channel.json` says `Whystle Animations`; the authorized YouTube channel is **Whystle Animation** (singular).
  The uploader records the API title in `upload.json`, so this is a naming discrepancy to resolve, not an upload
  failure.
- The content is stylized animation, not realistic synthetic media; no altered-content field was sent. Google’s
  current Studio flow still asks the owner to confirm disclosures at review time.
- Testing-mode refresh tokens expire after about 7 days. The day-6 task and `--check` exist precisely because the
  token will expire if the owner does not re-login.
- Free tier only: Google’s API libraries and the YouTube Data API quota. No paid service was used.

## 8. Owner next actions

1. Open https://youtube.com/shorts/M42nT-qXMUc while signed in as the channel owner and watch the private upload.
2. Check title, description, tags, thumbnail and “made for kids” in YouTube Studio.
3. If approved, set it public and pin the comment from `out/moon-fingernails/publish.json`.
4. Re-login before **2026-12-17** (the day-6 toast is **2026-12-16 09:00**):
   `python ../scripts/upload_youtube.py --login`.
