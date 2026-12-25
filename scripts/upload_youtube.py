"""Step 11: upload a finished Short to YouTube as a private video.

python <skill>/scripts/upload_youtube.py <slug> [--dry-run] [--force]
python <skill>/scripts/upload_youtube.py --login [--no-reminder]
python <skill>/scripts/upload_youtube.py --check [--notify]
python <skill>/scripts/upload_youtube.py --remind [--force]
python <skill>/scripts/upload_youtube.py --schedule-reminder

The upload uses the recommended title, description and tags from out/<slug>/publish.json, the verified
out/<slug>/<slug>-final.mp4, and out/<slug>/thumbnail.png. It always sets privacyStatus=private: this
script never publishes a video. The upload is resumable and is skipped when out/<slug>/upload.json already
records a successful video id (use --force only when a duplicate is really wanted).

OAuth is a Desktop client kept in .secrets/ (git-ignored). The app stays in Google's Testing mode, so the
refresh token expires after about 7 days. --login opens the browser and replaces the token; it also
registers a Windows Task Scheduler reminder on day 6. --check refreshes the token and exits 10 when the
day-6 reminder is due; --remind shows that reminder and is what the scheduled task runs.

A refresh error (invalid_grant and friends) marks the queue item needs_reauth, writes the reason to
out/<slug>/upload.json, and sends a free local alert (log + Windows toast, optional Telegram). The same
alert is used for the day-6 reminder. The owner must re-run --login before the next upload.

Exit codes: 0 uploaded / healthy / reminder not due, 1 upload or kit failure, 4 needs_reauth,
10 day-6 reminder due, 11 no token (run --login).
"""
import argparse
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta

import notify

SKILL = pathlib.Path(__file__).resolve().parents[1]
STUDIO = SKILL / 'shorts-studio'
SCRIPTS = SKILL / 'scripts'
OUT = STUDIO / 'out'
QUEUE = SKILL / 'queue.json'
CHANNEL = SKILL / 'channel.json'
SECRETS = SKILL / '.secrets'
DEFAULT_CLIENT = SECRETS / 'client_secret.json'
DEFAULT_TOKEN = SECRETS / 'youtube_token.json'
SCOPES = [
    'https://www.googleapis.com/auth/youtube.upload',
    'https://www.googleapis.com/auth/youtube.force-ssl',
]
TASK_NAME = 'WhystleYouTubeReauth'
PRIVACY = 'private'


class UploadError(Exception):
    pass


class NeedsReauth(UploadError):
    pass


def now():
    return datetime.now().astimezone()


def now_iso():
    return now().isoformat(timespec='seconds')


def log(msg):
    print(f'upload: {msg}', flush=True)


def rel(path):
    path = pathlib.Path(path)
    try:
        return str(path.resolve().relative_to(STUDIO.resolve()))
    except ValueError:
        return str(path)


def load_json(path, default=None):
    path = pathlib.Path(path)
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding='utf-8-sig'))


def save_json(path, data):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.tmp')
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    os.replace(tmp, path)


def parse_dt(value):
    if not value:
        return None
    return datetime.fromisoformat(str(value).replace('Z', '+00:00'))


def token_paths(args):
    client = pathlib.Path(os.environ.get('YOUTUBE_CLIENT_SECRET') or args.client_secret or DEFAULT_CLIENT)
    token = pathlib.Path(os.environ.get('YOUTUBE_TOKEN') or args.token or DEFAULT_TOKEN)
    meta = token.with_name(token.stem + '-meta.json')
    return client, token, meta


def save_token(creds, token):
    token.parent.mkdir(parents=True, exist_ok=True)
    token.write_text(creds.to_json(), encoding='utf-8')
    try:
        os.chmod(token, 0o600)
    except OSError:
        pass


def save_meta(meta_path, meta):
    save_json(meta_path, meta)


def http_reason(error):
    try:
        body = error.content.decode('utf-8', 'replace')
        data = json.loads(body)
        err = data.get('error') or {}
        message = str(err.get('message') or '').strip()
        reasons = [str(d.get('reason')) for d in err.get('errors') or [] if d.get('reason')]
        if reasons:
            return f'{message} ({", ".join(reasons)})'.strip()
        return message or body[:300]
    except Exception:
        return str(error)[:300]


def auth_error_text(error):
    """RefreshError stringifies as a tuple; keep the human-readable first field."""
    if getattr(error, 'args', None):
        first = error.args[0]
        if isinstance(first, str) and first.strip():
            return first.strip()[:600]
    return str(error).strip()[:600]


def queue_set(slug, **fields):
    """Update one queue item if it exists. Older episodes are not in the queue."""
    if not slug or not QUEUE.exists():
        return False
    data = load_json(QUEUE, {}) or {}
    item = next((x for x in data.get('items') or [] if x.get('slug') == slug), None)
    if not item:
        return False
    if fields.get('status') == 'needs_reauth' and item.get('status') != 'needs_reauth':
        fields.setdefault('status_before_reauth', item.get('status'))
    if fields.get('status') == 'uploaded':
        fields['last_error'] = ''
        fields['reauth_required'] = False
    item.update(fields)
    save_json(QUEUE, data)
    return True


def notify_reauth(slug, reason, extra=''):
    message = f'{slug + ": " if slug else ""}{reason}'
    if extra:
        message += f'\n{extra}'
    message += '\nRun: python scripts/upload_youtube.py --login'
    try:
        result = notify.send('YouTube re-login required', message, source='upload_youtube')
        if not result.get('toast', (None,))[0] and result.get('telegram', (None,))[0] is None:
            log('alert logged; toast unavailable and Telegram not configured')
    except Exception as e:
        log(f'warning: alert could not be sent: {type(e).__name__}: {e}')


def handle_reauth(slug, reason, token, meta_path, extra=''):
    reason = str(reason).strip().rstrip('.')[:600]
    queue_updated = queue_set(
        slug, status='needs_reauth', reauth_required=True,
        last_error=f'YouTube refresh token expired or revoked: {reason}. Run upload_youtube.py --login.',
    )
    if slug:
        path = OUT / slug / 'upload.json'
        record = load_json(path, {}) or {}
        record.update({
            'slug': slug,
            'state': 'needs_reauth',
            'error': reason,
            'checked_at': now_iso(),
            'token': rel(token),
            'token_meta': rel(meta_path),
        })
        save_json(path, record)
    notify_reauth(slug, reason, extra)
    if queue_updated:
        log(f'{slug}: queue status needs_reauth')
    elif slug:
        log(f'{slug}: no queue item; upload.json records needs_reauth')
    log('re-login with: python scripts/upload_youtube.py --login')


def check_kit(slug):
    """Validate the publish kit, final video and thumbnail before any API call."""
    ep_path = STUDIO / 'src' / 'episodes' / slug / 'episode.json'
    tl_path = STUDIO / 'src' / 'episodes' / slug / 'timeline.json'
    kit_path = OUT / slug / 'publish.json'
    video = OUT / slug / f'{slug}-final.mp4'
    thumb = OUT / slug / 'thumbnail.png'
    if not ep_path.exists():
        raise UploadError(f'no episode.json for {slug}')
    if not tl_path.exists():
        raise UploadError(f'no timeline.json for {slug}')
    if not kit_path.exists():
        raise UploadError(f'no publish kit at {rel(kit_path)}')
    if not video.exists() or video.stat().st_size == 0:
        raise UploadError(f'no final video at {rel(video)}')

    kit = load_json(kit_path, {}) or {}
    titles = kit.get('titles') or []
    recommended = [t for t in titles if isinstance(t, dict) and t.get('recommended')]
    if len(recommended) != 1:
        raise UploadError(f'publish.json must have exactly one recommended title, found {len(recommended)}')
    title = str(recommended[0].get('text') or '').strip()
    description = str(kit.get('description') or '')
    tags = [str(t).strip() for t in kit.get('tags') or [] if str(t).strip()]
    if not title or len(title) > 100:
        raise UploadError(f'title must be 1-100 characters, got {len(title)}')
    if not description or len(description) > 5000:
        raise UploadError(f'description must be 1-5000 characters, got {len(description)}')
    if not tags:
        raise UploadError('publish.json has no tags')
    if len(','.join(tags)) > 500:
        raise UploadError(f'tags are too long for YouTube: {len(",".join(tags))} characters (limit 500)')

    # The deterministic gates, exactly as a human would run them.
    for name, cmd in (
        ('shortscheck --publish', [sys.executable, str(SCRIPTS / 'shortscheck.py'), slug, '--publish']),
        ('verify', [sys.executable, str(SCRIPTS / 'verify.py'), slug]),
    ):
        proc = subprocess.run(cmd, cwd=str(STUDIO), capture_output=True, text=True,
                              encoding='utf-8', errors='replace')
        tail = '\n'.join((proc.stdout + proc.stderr).strip().splitlines()[-8:])
        if proc.returncode != 0:
            raise UploadError(f'{name} failed (exit {proc.returncode}):\n{tail}')
        if name == 'verify' and 'verify OK' not in (proc.stdout + proc.stderr):
            raise UploadError('verify.py exited 0 but did not print "verify OK"')
    log(f'kit OK: {title!r}')

    seconds = None
    report = OUT / slug / 'report.json'
    if report.exists():
        seconds = (load_json(report, {}) or {}).get('seconds')
    if seconds is None:
        tl = load_json(tl_path, {}) or {}
        fps = tl.get('fps') or 30
        seconds = round((tl.get('total') or 0) / fps, 1) if tl.get('total') else None

    episode = load_json(ep_path, {}) or {}
    return {
        'slug': slug,
        'kit': kit,
        'title': title,
        'description': description,
        'tags': tags,
        'video': video,
        'thumbnail': thumb if thumb.exists() else None,
        'seconds': seconds,
        'preset': episode.get('preset') or (load_json(CHANNEL, {}) or {}).get('default_preset'),
    }


def channel_settings():
    channel = load_json(CHANNEL, {}) or {}
    yt = channel.get('youtube') or {}
    category = str(yt.get('category_id') or '28')
    if not category.isdigit():
        raise UploadError(f'channel.json youtube.category_id must be numeric, got {category!r}')
    made_for_kids = yt.get('made_for_kids', False)
    if isinstance(made_for_kids, str):
        made_for_kids = made_for_kids.strip().lower() in ('1', 'true', 'yes')
    return channel, {'category_id': category, 'made_for_kids': bool(made_for_kids)}


def upload_video(youtube, video, body):
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload

    media = MediaFileUpload(str(video), mimetype='video/mp4', chunksize=4 * 1024 * 1024, resumable=True)
    request = youtube.videos().insert(
        part='snippet,status', body=body, media_body=media, notifySubscribers=False,
    )
    response = None
    attempt = 0
    last_pct = -10
    while response is None:
        try:
            status, response = request.next_chunk()
        except HttpError as e:
            code = int(getattr(e.resp, 'status', 0) or 0)
            if code == 401:
                raise NeedsReauth(f'YouTube returned HTTP 401 during upload: {http_reason(e)}')
            if code in (500, 502, 503, 504) and attempt < 3:
                attempt += 1
                log(f'upload HTTP {code}; retry {attempt}/3 in {2 ** attempt}s')
                time.sleep(2 ** attempt)
                continue
            raise UploadError(f'YouTube upload failed: HTTP {code}: {http_reason(e)}')
        except (OSError, TimeoutError) as e:
            if attempt < 3:
                attempt += 1
                log(f'network error during upload; retry {attempt}/3 in {2 ** attempt}s')
                time.sleep(2 ** attempt)
                continue
            raise UploadError(f'network error during upload: {e}')
        if status:
            pct = int(round(status.progress() * 100))
            if pct >= last_pct + 10:
                log(f'upload {pct}%')
                last_pct = pct
    video_id = (response or {}).get('id')
    if not video_id:
        raise UploadError(f'YouTube returned no video id: {response}')
    return video_id


def verify_upload(youtube, video_id):
    res = youtube.videos().list(part='status,snippet', id=video_id).execute()
    items = res.get('items') or []
    if not items:
        raise UploadError(f'uploaded video {video_id} is not readable yet')
    item = items[0]
    status = item.get('status') or {}
    snippet = item.get('snippet') or {}
    return {
        'privacy': status.get('privacyStatus'),
        'upload_status': status.get('uploadStatus'),
        'made_for_kids': status.get('madeForKids'),
        'title': snippet.get('title'),
    }


def set_thumbnail(youtube, video_id, thumb):
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload

    if not thumb or not thumb.exists():
        return False, 'no thumbnail.png'
    if thumb.stat().st_size > 2 * 1024 * 1024:
        return False, f'thumbnail is {thumb.stat().st_size} bytes (limit 2 MB)'
    try:
        youtube.thumbnails().set(
            videoId=video_id,
            media_body=MediaFileUpload(str(thumb), mimetype='image/png', resumable=False),
        ).execute()
    except HttpError as e:
        return False, f'HTTP {getattr(e.resp, "status", "?")}: {http_reason(e)}'
    return True, None


def update_records(slug, kit, video_id, url, channel_id, channel_title, thumb_ok, thumb_error, verified):
    uploaded_at = now_iso()
    record = {
        'slug': slug,
        'state': 'uploaded',
        'video_id': video_id,
        'url': url,
        'privacy': PRIVACY,
        'title': kit['title'],
        'channel_id': channel_id,
        'channel_title': channel_title,
        'uploaded_at': uploaded_at,
        'thumbnail_set': bool(thumb_ok),
        'thumbnail_error': thumb_error,
        'verified': verified,
    }
    save_json(OUT / slug / 'upload.json', record)

    status_path = OUT / slug / 'status.json'
    if status_path.exists():
        status = load_json(status_path, {}) or {}
        status['youtube_id'] = video_id
        status['upload_url'] = url
        status['uploaded_at'] = uploaded_at
        save_json(status_path, status)

    channel, _ = channel_settings()
    uploads = channel.setdefault('uploads', [])
    entry = next((x for x in uploads if x.get('slug') == slug), None)
    if entry is None:
        entry = {
            'slug': slug,
            'date_prepared': now().date().isoformat(),
            'views_24h': None,
            'views_7d': None,
            'published': None,
        }
        uploads.append(entry)
    entry.update({
        'title': kit['title'],
        'preset': kit.get('preset'),
        'seconds': kit.get('seconds'),
        'status': 'private on YouTube, awaiting owner review',
        'privacy': PRIVACY,
        'youtube_id': video_id,
        'url': url,
        'uploaded_at': uploaded_at,
        'next_action': 'Watch the private upload; set it public and pin the comment when approved.',
    })
    channel['next_action'] = (
        f'Review {slug} in YouTube Studio (private). Set it public and pin the comment when happy.'
    )
    save_json(CHANNEL, channel)

    queue_set(slug, status='uploaded', youtube_id=video_id, video=rel(kit['video']))
    log(f'video id {video_id}; {url}')
    log(f'channel.json and out/{slug}/upload.json updated')


def login(client, token, meta_path):
    from google_auth_oauthlib.flow import InstalledAppFlow

    if not client.exists():
        raise UploadError(
            f'no OAuth client secret at {client}. Put the Desktop client JSON there or set YOUTUBE_CLIENT_SECRET.'
        )
    log(f'using OAuth client {client}')
    flow = InstalledAppFlow.from_client_secrets_file(str(client), SCOPES)
    log('opening the browser; sign in with the channel owner account and approve the two YouTube scopes')
    creds = flow.run_local_server(
        port=0,
        access_type='offline',
        prompt='consent',
        authorization_prompt_message='Authorize Whystle uploads: {url}',
        success_message='Whystle upload access saved. You can close this window.',
    )
    if not creds.refresh_token:
        raise UploadError(
            'Google did not return a refresh token. Remove the app at myaccount.google.com/permissions '
            'and run --login again.'
        )
    save_token(creds, token)
    meta = {
        'obtained_at': now_iso(),
        'scopes': list(creds.scopes or SCOPES),
        'refresh_token': True,
        'client_secret_file': str(client),
        'channel_id': None,
        'channel_title': None,
    }
    try:
        from googleapiclient.discovery import build
        youtube = build('youtube', 'v3', credentials=creds, cache_discovery=False)
        items = youtube.channels().list(part='snippet', mine=True).execute().get('items') or []
        if items:
            meta['channel_id'] = items[0].get('id')
            meta['channel_title'] = (items[0].get('snippet') or {}).get('title')
            log(f'authorized channel: {meta["channel_title"]} ({meta["channel_id"]})')
        else:
            log('warning: no channel returned for this Google account')
    except Exception as e:
        log(f'warning: could not read the channel after login: {type(e).__name__}: {str(e)[:300]}')
    save_meta(meta_path, meta)
    log(f'token saved to {rel(token)} (git-ignored)')
    return meta


def load_credentials(token):
    from google.auth.exceptions import RefreshError
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    if not token.exists():
        raise NeedsReauth(f'no token at {rel(token)}; run upload_youtube.py --login')
    try:
        creds = Credentials.from_authorized_user_file(str(token), SCOPES)
    except Exception as e:
        raise NeedsReauth(f'token file is not usable: {type(e).__name__}: {str(e)[:200]}')
    if not creds.valid:
        if not creds.refresh_token:
            raise NeedsReauth('token has no refresh_token; run upload_youtube.py --login')
        try:
            creds.refresh(Request())
        except RefreshError as e:
            raise NeedsReauth(auth_error_text(e))
        except Exception as e:
            raise UploadError(f'could not refresh the token: {type(e).__name__}: {str(e)[:300]}')
        save_token(creds, token)
    return creds


def force_refresh(token):
    from google.auth.exceptions import RefreshError
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    if not token.exists():
        raise NeedsReauth(f'no token at {rel(token)}; run upload_youtube.py --login')
    try:
        creds = Credentials.from_authorized_user_file(str(token), SCOPES)
    except Exception as e:
        raise NeedsReauth(f'token file is not usable: {type(e).__name__}: {str(e)[:200]}')
    if not creds.refresh_token:
        raise NeedsReauth('token has no refresh_token; run upload_youtube.py --login')
    try:
        creds.refresh(Request())
    except RefreshError as e:
        raise NeedsReauth(auth_error_text(e))
    except Exception as e:
        raise UploadError(f'could not refresh the token: {type(e).__name__}: {str(e)[:300]}')
    save_token(creds, token)
    return creds


def reminder_at(meta):
    obtained = parse_dt((meta or {}).get('obtained_at'))
    if not obtained:
        return None
    if obtained.tzinfo is None:
        obtained = obtained.astimezone()
    due = (obtained + timedelta(days=6)).astimezone()
    reminder = due.replace(hour=9, minute=0, second=0, microsecond=0)
    if reminder < due:
        # 09:00 on day 6 is before the 6-day mark when login happened after 09:00;
        # do_remind would then see age < 6 and silently skip the alert.
        reminder = due.replace(second=0, microsecond=0)
        if reminder < due:
            reminder += timedelta(minutes=1)
    return reminder


def expiry_at(meta):
    obtained = parse_dt((meta or {}).get('obtained_at'))
    if not obtained:
        return None
    if obtained.tzinfo is None:
        obtained = obtained.astimezone()
    return (obtained + timedelta(days=7)).astimezone()


def schedule_reminder(meta):
    when = reminder_at(meta)
    if not when:
        raise UploadError('token meta has no obtained_at; run --login')
    if sys.platform != 'win32':
        return when, 'Task Scheduler is Windows-only; reminder date printed for manual scheduling'
    pythonw = pathlib.Path(sys.executable).with_name('pythonw.exe')
    exe = str(pythonw if pythonw.exists() else sys.executable)
    script = str(pathlib.Path(__file__).resolve())
    at = when.strftime('%Y-%m-%dT%H:%M:%S')
    ps1 = r"""
$ErrorActionPreference = 'Stop'
$action = New-ScheduledTaskAction -Execute $env:WHYSTLE_EXE -Argument ('"' + $env:WHYSTLE_SCRIPT + '" --remind')
$trigger = New-ScheduledTaskTrigger -Once -At ([datetime]::ParseExact($env:WHYSTLE_AT, 'yyyy-MM-ddTHH:mm:ss', [Globalization.CultureInfo]::InvariantCulture))
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable
Register-ScheduledTask -TaskName 'WhystleYouTubeReauth' -Action $action -Trigger $trigger -Settings $settings -Description 'Whystle YouTube refresh-token re-login reminder' -Force | Out-Null
"""
    env = dict(os.environ, WHYSTLE_EXE=exe, WHYSTLE_SCRIPT=script, WHYSTLE_AT=at)
    path = None
    try:
        with tempfile.NamedTemporaryFile('w', suffix='.ps1', delete=False, encoding='utf-8') as f:
            f.write(ps1)
            path = f.name
        proc = subprocess.run(
            ['powershell.exe', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', path],
            env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60,
        )
    finally:
        if path:
            try:
                os.unlink(path)
            except OSError:
                pass
    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout or '').strip().splitlines()[-5:]
        raise UploadError(f'could not register the day-6 reminder: {" / ".join(tail)}')
    return when, f'Task Scheduler task {TASK_NAME}'


def check_uploaded(slug, force):
    path = OUT / slug / 'upload.json'
    record = load_json(path, {}) or {}
    if not force and record.get('state') == 'uploaded' and record.get('video_id'):
        log(f'already uploaded as {record["video_id"]} ({record.get("url")}); use --force to upload again')
        return True
    return False


def do_upload(slug, force, dry_run, token, meta_path):
    kit = check_kit(slug)
    if dry_run:
        log(f'dry run: would upload {rel(kit["video"])} ({kit["video"].stat().st_size / 2 ** 20:.1f} MiB)')
        log(f'dry run: title {kit["title"]!r}')
        log(f'dry run: tags {len(kit["tags"])}, description {len(kit["description"])} chars, '
            f'thumbnail {rel(kit["thumbnail"]) if kit["thumbnail"] else "none"}')
        log(f'dry run: privacy {PRIVACY}; no API call made')
        return 0
    if check_uploaded(slug, force):
        return 0

    creds = load_credentials(token)
    from googleapiclient.discovery import build
    youtube = build('youtube', 'v3', credentials=creds, cache_discovery=False)
    channel, cfg = channel_settings()
    body = {
        'snippet': {
            'title': kit['title'],
            'description': kit['description'],
            'tags': kit['tags'],
            'categoryId': cfg['category_id'],
            'defaultLanguage': 'en',
            'defaultAudioLanguage': 'en',
        },
        'status': {
            'privacyStatus': PRIVACY,
            'selfDeclaredMadeForKids': cfg['made_for_kids'],
            'embeddable': True,
            'license': 'youtube',
        },
    }
    log(f'uploading {rel(kit["video"])} as private')
    video_id = upload_video(youtube, kit['video'], body)
    url = f'https://youtube.com/shorts/{video_id}'
    log(f'uploaded: {url}')
    verified = verify_upload(youtube, video_id)
    log(f'API status: privacy={verified.get("privacy")} upload={verified.get("upload_status")} '
        f'made_for_kids={verified.get("made_for_kids")}')
    if verified.get('privacy') != PRIVACY:
        raise UploadError(f'YouTube reports privacy {verified.get("privacy")!r}, expected private')
    thumb_ok, thumb_error = set_thumbnail(youtube, video_id, kit['thumbnail'])
    if thumb_ok:
        log('thumbnail set')
    else:
        log(f'warning: thumbnail not set: {thumb_error}')
    update_records(
        slug, kit, video_id, url,
        channel_id=verified.get('channel_id') or (load_json(meta_path, {}) or {}).get('channel_id'),
        channel_title=(load_json(meta_path, {}) or {}).get('channel_title'),
        thumb_ok=thumb_ok, thumb_error=thumb_error, verified=verified,
    )
    try:
        notify.send('Private upload complete',
                    f'{slug}: {url}\nPrivacy: private. Review it in YouTube Studio before publishing.',
                    source='upload_youtube')
    except Exception as e:
        log(f'warning: upload alert failed: {type(e).__name__}: {e}')
    return 0


def do_check(token, meta_path, notify_flag):
    meta = load_json(meta_path, {}) or {}
    if not token.exists():
        log(f'no token at {rel(token)}; run upload_youtube.py --login')
        if notify_flag:
            notify_reauth(None, 'No YouTube token is stored.')
        return 11
    obtained = parse_dt(meta.get('obtained_at'))
    if not obtained:
        obtained = datetime.fromtimestamp(token.stat().st_mtime).astimezone()
    age = (now() - obtained).total_seconds() / 86400
    reminder = reminder_at(meta) or (obtained + timedelta(days=6))
    expiry = expiry_at(meta) or (obtained + timedelta(days=7))
    log(f'token age {age:.1f} days; day-6 reminder {reminder.isoformat(timespec="minutes")}; '
        f'expected expiry {expiry.isoformat(timespec="minutes")}')
    try:
        force_refresh(token)
    except NeedsReauth as e:
        log(f'REAUTH REQUIRED: {e}')
        if notify_flag:
            notify_reauth(None, str(e))
        return 4
    if age >= 6:
        log('day-6 reminder is due; re-login before the testing-mode token expires')
        if notify_flag:
            notify.send('YouTube re-login due',
                        f'Refresh token is {age:.1f} days old (expected expiry {expiry.date()}). '
                        'Run: python scripts/upload_youtube.py --login',
                        source='upload_youtube')
        return 10
    log('token refresh OK; no re-login needed yet')
    return 0


def do_remind(token, meta_path, force):
    meta = load_json(meta_path, {}) or {}
    obtained = parse_dt(meta.get('obtained_at'))
    if not token.exists() or not obtained:
        log('no YouTube token or token meta; run upload_youtube.py --login')
        notify_reauth(None, 'The YouTube token is missing or has no login date.')
        return 11
    age = (now() - obtained).total_seconds() / 86400
    expiry = expiry_at(meta) or (obtained + timedelta(days=7))
    if age < 6 and not force:
        log(f'day-6 reminder not due yet (token age {age:.1f} days)')
        return 0
    message = (
        f'The YouTube refresh token is {age:.1f} days old and is expected to expire around '
        f'{expiry.date()}.\nRun: python scripts/upload_youtube.py --login'
    )
    notify.send('YouTube re-login due', message, source='upload_youtube')
    log(message)
    return 10


def main(argv=None):
    ap = argparse.ArgumentParser(description='Upload a finished Short to YouTube as a private video.')
    ap.add_argument('slug', nargs='?', help='episode slug to upload')
    ap.add_argument('--login', action='store_true', help='run the browser OAuth flow and save a new token')
    ap.add_argument('--check', action='store_true', help='refresh the token and report its age/reminder')
    ap.add_argument('--remind', action='store_true', help='show the day-6 re-login reminder')
    ap.add_argument('--schedule-reminder', action='store_true', help='create/update the day-6 scheduled task')
    ap.add_argument('--no-reminder', action='store_true', help='with --login, do not register the task')
    ap.add_argument('--dry-run', action='store_true', help='validate the kit and print the upload plan')
    ap.add_argument('--force', action='store_true', help='upload even if upload.json says it is done')
    ap.add_argument('--notify', action='store_true', help='with --check, send an alert when action is due')
    ap.add_argument('--client-secret', help='OAuth Desktop client JSON (default .secrets/client_secret.json)')
    ap.add_argument('--token', help='token JSON (default .secrets/youtube_token.json)')
    args = ap.parse_args(argv)

    modes = sum(bool(x) for x in (args.login, args.check, args.remind, args.schedule_reminder))
    if modes > 1:
        print('upload: use only one of --login, --check, --remind, --schedule-reminder', file=sys.stderr)
        return 1
    client, token, meta_path = token_paths(args)

    try:
        if args.login:
            meta = login(client, token, meta_path)
            reminder = reminder_at(meta)
            expiry = expiry_at(meta)
            if args.no_reminder:
                log(f'reminder skipped; re-login by {expiry.date()} (day-6 date {reminder.date()})')
            else:
                try:
                    when, how = schedule_reminder(meta)
                    log(f'day-6 reminder scheduled for {when.isoformat(timespec="minutes")} ({how})')
                except UploadError as e:
                    log(f'warning: {e}')
                    log(f'create it manually for {reminder.date()} or run --schedule-reminder later')
            log(f'refresh token expected to expire around {expiry.isoformat(timespec="minutes")}')
            return 0

        if args.check:
            return do_check(token, meta_path, args.notify)

        if args.remind:
            return do_remind(token, meta_path, args.force)

        if args.schedule_reminder:
            meta = load_json(meta_path, {}) or {}
            when, how = schedule_reminder(meta)
            log(f'day-6 reminder scheduled for {when.isoformat(timespec="minutes")} ({how})')
            return 0

        if not args.slug:
            print('upload: give a slug, or use --login/--check/--remind/--schedule-reminder', file=sys.stderr)
            return 1
        return do_upload(args.slug, args.force, args.dry_run, token, meta_path)
    except NeedsReauth as e:
        if args.slug:
            handle_reauth(args.slug, str(e), token, meta_path)
        else:
            log(f'REAUTH REQUIRED: {e}')
            notify_reauth(None, str(e))
        return 4
    except UploadError as e:
        print(f'upload: {e}', file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print('upload: interrupted', file=sys.stderr)
        return 1
    except Exception as e:
        print(f'upload: unexpected {type(e).__name__}: {str(e)[:500]}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
