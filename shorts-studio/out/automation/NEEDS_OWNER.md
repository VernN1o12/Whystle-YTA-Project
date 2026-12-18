# Needs owner

## 1. YouTube upload token expired or revoked — uploads blocked (task 3)
Detected 2026-12-18 by `python scripts/upload_youtube.py --check`.

Exact error (no secrets):
```
upload: token age 7.9 days; day-6 reminder 2026-12-16T09:00+08:00; expected expiry 2026-12-17T21:01+08:00
upload: REAUTH REQUIRED: invalid_grant: Token has been expired or revoked.
```
Exit code 4 (`needs_reauth`).

What only the owner can do (login/OAuth consent):
```
cd C:\Users\Jelanelle Mayor\.config\opencode\skills\youtube-automated-workflow
python scripts/upload_youtube.py --login
```

Notes:
- `WhystleYouTubeReauth` was left untouched. No token, secret or client JSON was read, printed or
  committed.
- Uploads are paused. Authoring, gates, rendering, mastering and verification continue.
- All uploads stay private; nothing is published without your approval.
