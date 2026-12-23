"""Phase 6/7: the nightly job. Next brief -> author -> render -> verify -> private upload -> notify.

python <skill>/scripts/nightly.py [--dry-run | --status | --weekly-summary | --self-test
                                  | --register-task | --unregister-task]
                                  [--max-minutes 240] [--author-timeout 7200]

One episode per run, never parallel with another episode run or the resume agent:
- out/automation/nightly.lock holds the nightly PID; a stale lock is cleared.
- If out/automation/resume.lock or out/automation/run.lock belongs to a live process, it exits 2.
- A keep-awake (SetThreadExecutionState) is held for the whole run and released on exit.

Until out/automation/OWNER_APPROVED_V2 exists:
- at most 3 authored episodes per rolling 7 days (out/automation/nightly_runs.json is the ledger);
- the Task Scheduler task WhystleNightly stays unregistered (--register-task refuses);
- only episodes that pass every gate are uploaded, and uploads are always private.
After the marker exists the 3/week cap is lifted, but gates and private-only uploads still apply.

Flow in one run:
1. Weekly cap check (quiet skip when reached).
2. If the queue has a rendered/needs_reauth episode whose status.json is ok, retry its private
   upload first instead of authoring a new episode.
3. Otherwise check the upload token with upload_youtube.py --check. If re-login is needed, notify and
   stop before authoring (nothing is published; no episode is wasted).
4. No ready brief: exit 0 quietly.
5. author_episode.py (next ready brief, up to 3 attempts in its own loop), then run_episode.py
   (gates, voice, plan, stills, sound, chunked render, master, verify, look-variety, thumbnail,
   publish-kit), then confirm verify.py + shortscheck/check_episode/visual_check/check_beats, then
   upload_youtube.py (private only) and confirm upload.json says uploaded + private.
6. notify.py on success (title, duration, gates, unsourced/review claims, Studio link, "pin the
   comment") and on failure (stage + error). Re-login stops notify once with the exact command.

Exit codes: 0 uploaded/success or clean skip (cap, no brief), 1 failure, 2 lock refused,
4 upload needs re-login (owner action). Log: out/automation/nightly.log (lifecycle + output tails,
never secrets). Ledger: out/automation/nightly_runs.json.

Phase 7 hardening:
- Network steps retry with exponential backoff (5 s, 10 s; 3 tries): the free private upload and
  upload --check (never a reauth exit 4/11) and the optional Telegram send inside notify.py (HTTP
  429/5xx and network errors only). Paid actions are never retried; the pipeline has no paid path.
- Disk hygiene: run_episode.py removes only out/<slug>/chunks/ after verify.py prints "verify OK"
  and warns when free disk is below 15 GB (hard stop below 10 GB). Every run refreshes
  out/automation/weekly_summary.md with episodes made, failures by stage and average run time.

--register-task creates Windows Task Scheduler task WhystleNightly: daily 02:00, WakeToRun,
StartWhenAvailable, AllowStartIfOnBatteries, DontStopIfGoingOnBatteries, IgnoreNew, 6 h limit,
running pythonw.exe scripts/nightly.py from the skill root. It refuses while OWNER_APPROVED_V2 is
missing. Power prerequisites verified separately: AC wake timers enabled (RTCWAKE=1), AC sleep
never, AC lid close = do nothing.
"""
import argparse
import contextlib
import ctypes
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta

sys.stdout.reconfigure(encoding='utf-8')

ROOT = pathlib.Path(__file__).resolve().parents[1]
STUDIO = ROOT / 'shorts-studio'
SCRIPTS = ROOT / 'scripts'
AUTOMATION = STUDIO / 'out' / 'automation'
QUEUE = ROOT / 'queue.json'
MARKER = AUTOMATION / 'OWNER_APPROVED_V2'
LEDGER = AUTOMATION / 'nightly_runs.json'
WEEKLY_SUMMARY = AUTOMATION / 'weekly_summary.md'
LOCK = AUTOMATION / 'nightly.lock'
LOG = AUTOMATION / 'nightly.log'
RESUME_LOCK = AUTOMATION / 'resume.lock'
RUN_LOCK = AUTOMATION / 'run.lock'
PY = sys.executable
SLEEP = time.sleep  # indirection so the self-test never waits on a real backoff

TASK_NAME = 'WhystleNightly'
TASK_AT = '02:00'
WEEK = timedelta(days=7)
CAP_WITHOUT_APPROVAL = 3
RETRY_ATTEMPTS = 3       # total tries for transient network failures on free steps
RETRY_BACKOFF = 5.0      # seconds before retry 2; doubled before retry 3 (5 s, 10 s)
PENDING_STATUSES = ('rendering', 'rendered', 'needs_reauth')
REQUIRED_STAGES = ('gates', 'plan', 'render', 'master', 'verify', 'look-variety', 'publish-kit')
SECRET_RES = [
    (re.compile(r'(?i)\b([A-Z0-9_]*(?:TOKEN|KEY|SECRET|PASSWORD))\s*=\s*[^\s]+'), r'\1=[redacted]'),
    (re.compile(r'sk-[A-Za-z0-9_-]{10,}'), 'sk-[redacted]'),
    (re.compile(r'(?i)\bBearer\s+[A-Za-z0-9._~+/-]+=*'), 'Bearer [redacted]'),
]


# ---------------------------------------------------------------- small helpers
def aware_now():
    return datetime.now().astimezone()


def now():
    return aware_now().isoformat(timespec='seconds')


def parse_dt(value):
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=aware_now().tzinfo)
    return dt


def redact(text):
    out = str(text or '')
    for pat, repl in SECRET_RES:
        out = pat.sub(repl, out)
    return out


def log(message):
    AUTOMATION.mkdir(parents=True, exist_ok=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(f'[{now()}] {message}\n')


def load_json(path, default=None):
    path = pathlib.Path(path)
    return json.loads(path.read_text(encoding='utf-8-sig')) if path.exists() else default


def save_json(path, data):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.tmp')
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    os.replace(tmp, path)


def tail_text(out, lines=8, limit=700):
    text = '\n'.join((out or '').strip().splitlines()[-lines:])
    return redact(text)[-limit:]


def with_backoff(fn, what, retry_if, attempts=None, backoff=None):
    """Call fn() -> (rc, out); retry transient failures with exponential backoff.

    Used only for free network steps (private upload, upload --check, notify). Paid actions are
    never retried: the nightly pipeline has no paid path, and reauth exits are not retried here.
    """
    attempts = RETRY_ATTEMPTS if attempts is None else max(1, int(attempts))
    backoff = RETRY_BACKOFF if backoff is None else max(0.0, float(backoff))
    rc, out = fn()
    for attempt in range(1, attempts):
        if not retry_if(rc, out):
            return rc, out
        delay = backoff * (2 ** (attempt - 1))
        log(f'{what}: transient failure (exit {rc}); retry {attempt + 1}/{attempts} in {delay:g}s')
        SLEEP(delay)
        rc, out = fn()
    if retry_if(rc, out):
        log(f'{what}: giving up after {attempts} attempt(s) (exit {rc})')
    return rc, out


# ---------------------------------------------------------------- state
def approval_present():
    return MARKER.exists()


def load_ledger():
    data = load_json(LEDGER, {}) or {}
    if not isinstance(data.get('runs'), list):
        data['runs'] = []
    return data


def save_ledger(ledger):
    cutoff = aware_now() - timedelta(days=180)
    runs = []
    for rec in ledger.get('runs') or []:
        dt = parse_dt(rec.get('started') or rec.get('id'))
        if dt is None or dt >= cutoff:
            runs.append(rec)
    ledger['runs'] = runs
    save_json(LEDGER, ledger)


def weekly_state(ledger, now_dt=None, approval=None):
    """Rolling 7-day count of authored episodes and the cap that applies right now."""
    now_dt = now_dt or aware_now()
    if approval is None:
        approval = approval_present()
    count = 0
    for rec in (ledger or {}).get('runs') or []:
        if not rec.get('weekly_counted'):
            continue
        dt = parse_dt(rec.get('started') or rec.get('id'))
        if dt is None:
            continue
        if timedelta(0) <= now_dt - dt < WEEK:
            count += 1
    cap = None if approval else CAP_WITHOUT_APPROVAL
    return {
        'approval': bool(approval),
        'count': count,
        'cap': cap,
        'remaining': None if cap is None else max(0, cap - count),
        'blocked': cap is not None and count >= cap,
    }


MADE_RESULTS = ('uploaded', 'needs_reauth', 'upload_failed')


def build_weekly_summary(ledger, now_dt=None, approval=None):
    """Rolling 7-day summary: episodes made, failures by stage, average run time."""
    now_dt = now_dt or aware_now()
    if approval is None:
        approval = approval_present()
    runs = []
    for rec in (ledger or {}).get('runs') or []:
        dt = parse_dt(rec.get('started') or rec.get('id'))
        if dt is None or not (timedelta(0) <= now_dt - dt < WEEK):
            continue
        runs.append(rec)
    started, made, uploaded = [], [], []
    failures, results, durations = {}, {}, []
    for rec in runs:
        result = str(rec.get('result') or 'unknown')
        results[result] = results.get(result, 0) + 1
        slug = rec.get('slug')
        if rec.get('weekly_counted') and slug and slug not in started:
            started.append(str(slug))
        if result in MADE_RESULTS and slug and slug not in made:
            made.append(str(slug))
        if result == 'uploaded' and slug and slug not in uploaded:
            uploaded.append(str(slug))
        if result.endswith('_failed') or result == 'needs_reauth':
            stage = str(rec.get('stage') or 'unknown')
            failures[stage] = failures.get(stage, 0) + 1
        seconds = rec.get('seconds')
        if isinstance(seconds, (int, float)) and result not in ('no_brief', 'cap_reached'):
            durations.append(float(seconds))
    ws = weekly_state(ledger, now_dt, approval)
    try:
        free_gb = round(shutil.disk_usage(STUDIO).free / 2 ** 30, 1) if STUDIO.exists() else None
    except OSError:
        free_gb = None
    return {
        'generated': now_dt.isoformat(timespec='seconds'),
        'window_days': 7,
        'approval': ws['approval'],
        'weekly_counted': ws['count'],
        'cap': ws['cap'],
        'runs': len(runs),
        'episodes_started': started,
        'episodes_made': made,
        'episodes_uploaded': uploaded,
        'failures_by_stage': failures,
        'results': results,
        'average_run_seconds': round(sum(durations) / len(durations), 1) if durations else None,
        'disk_free_gb': free_gb,
    }


def weekly_summary_markdown(summary):
    cap = 'no cap' if summary.get('cap') is None else f'{summary["cap"]}/week'
    avg = summary.get('average_run_seconds')
    lines = [
        '# Weekly summary (rolling 7 days)',
        '',
        f'Generated: {summary.get("generated")}',
        f'Approval: {"OWNER_APPROVED_V2 present" if summary.get("approval") else "not approved"} '
        f'(weekly count {summary.get("weekly_counted")}, cap {cap})',
        '',
        f'- Episodes made: {len(summary.get("episodes_made") or [])}'
        + (f' ({", ".join(summary["episodes_made"])})' if summary.get('episodes_made') else ''),
        f'- Episodes uploaded (private): {len(summary.get("episodes_uploaded") or [])}'
        + (f' ({", ".join(summary["episodes_uploaded"])})' if summary.get('episodes_uploaded') else ''),
        f'- Episodes started: {len(summary.get("episodes_started") or [])}',
        f'- Runs recorded: {summary.get("runs", 0)}',
        f'- Average run time: {str(avg) + " s" if avg is not None else "n/a"}',
        f'- Free disk: {str(summary.get("disk_free_gb")) + " GB" if summary.get("disk_free_gb") is not None else "n/a"}',
    ]
    failures = summary.get('failures_by_stage') or {}
    if failures:
        lines.append('- Failures by stage: ' + ', '.join(f'{k} {v}' for k, v in sorted(failures.items())))
    else:
        lines.append('- Failures by stage: none')
    results = summary.get('results') or {}
    if results:
        lines.append('- Results: ' + ', '.join(f'{k} {v}' for k, v in sorted(results.items())))
    return '\n'.join(lines) + '\n'


def write_weekly_summary(ledger, now_dt=None, approval=None):
    summary = build_weekly_summary(ledger, now_dt, approval)
    WEEKLY_SUMMARY.parent.mkdir(parents=True, exist_ok=True)
    tmp = WEEKLY_SUMMARY.with_name(WEEKLY_SUMMARY.name + '.tmp')
    tmp.write_text(weekly_summary_markdown(summary), encoding='utf-8')
    os.replace(tmp, WEEKLY_SUMMARY)
    return summary


def load_queue():
    data = load_json(QUEUE, {'items': []}) or {}
    if not isinstance(data.get('items'), list):
        data['items'] = []
    return data


def queue_update(slug, **fields):
    data = load_queue()
    item = next((it for it in data['items'] if it.get('slug') == slug), None)
    if not item:
        return False
    item.update(fields)
    save_json(QUEUE, data)
    return True


def master_ready(slug):
    od = STUDIO / 'out' / slug
    status = load_json(od / 'status.json', {}) or {}
    upload = load_json(od / 'upload.json', {}) or {}
    final = od / f'{slug}-final.mp4'
    if upload.get('state') == 'uploaded' and upload.get('video_id'):
        return False
    return status.get('state') == 'ok' and final.exists() and final.stat().st_size > 0


def pending_upload_slugs(items, ready=None):
    """Rendered/needs_reauth queue items whose verified master is waiting for its upload."""
    ready = ready or master_ready
    slugs = []
    for it in items or []:
        slug = it.get('slug')
        if slug and it.get('status') in PENDING_STATUSES and ready(slug):
            slugs.append(str(slug))
    return slugs


# ---------------------------------------------------------------- lock + keep-awake
def pid_alive(pid):
    if os.name == 'nt':
        r = subprocess.run(['tasklist', '/FI', f'PID eq {pid}', '/NH'],
                           capture_output=True, text=True, errors='replace')
        return str(pid) in (r.stdout or '')
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def lock_holder(path):
    try:
        data = json.loads(pathlib.Path(path).read_text(encoding='utf-8-sig'))
    except Exception:
        return None
    pid = data.get('pid')
    if isinstance(pid, int) and pid != os.getpid() and pid_alive(pid):
        return pid
    return None


def blocking_lock():
    for label, path in (('resume agent', RESUME_LOCK), ('episode run', RUN_LOCK)):
        pid = lock_holder(path)
        if pid:
            return f'{label} active (pid {pid}, {path.name})'
    return None


def acquire_lock():
    AUTOMATION.mkdir(parents=True, exist_ok=True)
    for _ in range(2):
        try:
            fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                json.dump({'pid': os.getpid(), 'started': now()}, f)
            return True
        except FileExistsError:
            pid = lock_holder(LOCK)
            if pid:
                log(f'lock busy: nightly already active (pid {pid}); exit 2')
                return False
            try:
                LOCK.unlink()
            except OSError:
                pass
    log('could not acquire out/automation/nightly.lock; exit 2')
    return False


def release_lock():
    try:
        data = json.loads(LOCK.read_text(encoding='utf-8-sig'))
        if data.get('pid') == os.getpid():
            LOCK.unlink(missing_ok=True)
    except Exception:
        pass


class KeepAwake:
    """Ask Windows not to idle-sleep while the job runs; released when the block exits."""

    def __init__(self):
        self.ok = False

    def __enter__(self):
        if os.name == 'nt':
            try:
                # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
                ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
                self.ok = True
                log('keep-awake: on')
            except Exception as e:
                log(f'keep-awake unavailable: {type(e).__name__}')
        return self

    def __exit__(self, *exc):
        if self.ok:
            try:
                ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
                log('keep-awake: off')
            except Exception:
                pass
        return False


# ---------------------------------------------------------------- child processes + alerts
def kill_tree(proc):
    if os.name == 'nt':
        subprocess.run(['taskkill', '/F', '/T', '/PID', str(proc.pid)], capture_output=True)
    else:
        proc.kill()


def run_step(cmd, timeout, cwd=None, log_cmd=True):
    cmd = [str(c) for c in cmd]
    cwd = cwd or STUDIO
    if log_cmd:
        shown = ['python' if c == PY else c for c in cmd]
        log('$ ' + ' '.join(shown))
    try:
        proc = subprocess.Popen(cmd, cwd=str(cwd), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, encoding='utf-8', errors='replace')
    except OSError as e:
        return 127, f'could not start {cmd[0]}: {e}'
    try:
        out, _ = proc.communicate(timeout=timeout)
        rc = proc.returncode
    except subprocess.TimeoutExpired:
        log(f'timeout after {int(timeout)}s; killing pid {proc.pid}')
        kill_tree(proc)
        try:
            out, _ = proc.communicate(timeout=30)
        except subprocess.TimeoutExpired:
            out = ''
        return 124, (out or '') + f'\n[timeout after {int(timeout)}s]'
    out = out or ''
    if out.strip():
        for line in out.strip().splitlines()[-12:]:
            log('  | ' + redact(line)[:400])
    if rc != 0:
        log(f'  (exit {rc})')
    return rc, out


def notify_owner(title, message):
    """Alert the owner. notify.py retries its own Telegram HTTP call; this retries a crashed notifier."""
    message = redact(message)
    log(f'notify: {title}')
    cmd = [PY, str(SCRIPTS / 'notify.py'), '--title', title, '--message', message,
           '--source', 'nightly']
    rc, out = with_backoff(lambda: run_step(cmd, 90, STUDIO, log_cmd=False),
                           'notify', lambda code, _o: code != 0)
    if rc != 0:
        log(f'notify.py failed exit {rc}: {tail_text(out, 3, 300)}')
    return rc


# ---------------------------------------------------------------- messages + gates
def publish_info(slug):
    od = STUDIO / 'out' / slug
    kit = load_json(od / 'publish.json', {}) or {}
    title = None
    for t in kit.get('titles') or []:
        if isinstance(t, dict) and t.get('recommended'):
            title = str(t.get('text') or '').strip()
            break
    if not title:
        uploads = (load_json(STUDIO / 'channel.json', {}) or {}).get('uploads') or []
        entry = next((u for u in uploads if u.get('slug') == slug), {}) or {}
        title = entry.get('title')
    seconds = (load_json(od / 'report.json', {}) or {}).get('seconds')
    if seconds is None:
        tl = load_json(STUDIO / 'src' / 'episodes' / slug / 'timeline.json', {}) or {}
        fps = tl.get('fps') or 30
        if tl.get('total'):
            seconds = round(float(tl['total']) / float(fps), 1)
    return {'title': title or slug, 'seconds': seconds}


def claim_summary(slug):
    od = STUDIO / 'out' / slug
    auth = load_json(od / 'authoring.json', {}) or {}
    claims = auth.get('claims')
    if not isinstance(claims, list):
        ep = load_json(STUDIO / 'src' / 'episodes' / slug / 'episode.json', {}) or {}
        claims = []
        for f in ep.get('science') or []:
            if not isinstance(f, dict):
                continue
            status = str(f.get('status') or '').strip().lower()
            source = str(f.get('source') or '').strip()
            needs = (not status.startswith(('verified', 'arithmetic', 'supported'))
                     or not source
                     or bool(re.search(r'\b(unknown|tbd|placeholder|n/a|none)\b', source, re.I)))
            claims.append({'claim': str(f.get('claim') or ''), 'needs_review': needs})
    review = []
    for c in claims:
        if isinstance(c, dict) and c.get('needs_review'):
            review.append(str(c.get('claim') or c.get('text') or '?').strip())
    return {'total': len(claims), 'review': review}


def studio_link(video_id):
    return f'https://studio.youtube.com/video/{video_id}/edit'


def success_message(slug, upload, info, auth, claims, weekly):
    video_id = upload.get('video_id')
    lines = [f'Episode: {info.get("title") or slug} ({slug})']
    if info.get('seconds'):
        lines.append(f'Duration: {info["seconds"]} s')
    if auth:
        lines.append(f'Authoring: {auth.get("attempts", "?")} attempt(s), all gates exit 0')
    else:
        lines.append('Gates: verify OK, publish kit OK, visual/look-variety gates passed')
    lines.append(f'Claims: {claims.get("total", 0)} with sources; {len(claims.get("review") or [])} need review')
    review = claims.get('review') or []
    if review:
        shown = '; '.join(r[:120] for r in review[:3])
        lines.append('  Review: ' + shown + (' ...' if len(review) > 3 else ''))
    lines.append(f'Upload: private, video id {video_id}')
    lines.append(f'Studio: {studio_link(video_id)}')
    lines.append(f'Watch: {upload.get("url") or "https://youtube.com/shorts/" + str(video_id)}')
    if weekly.get('cap') is not None:
        lines.append(f'Weekly count: {weekly["count"]}/{weekly["cap"]} until OWNER_APPROVED_V2 exists')
    lines.append('Review it in YouTube Studio; set it public only when happy, then pin the comment from '
                 f'out/{slug}/publish.json.')
    return '\n'.join(lines)


def failure_message(slug, stage, error, where=''):
    lines = [f'Slug: {slug or "(none)"}', f'Stage: {stage}', f'Error: {redact(error)[:700]}']
    if where:
        lines.append(where)
    lines.append('No video was published; all uploads stay private.')
    return '\n'.join(lines)


def reauth_message(reason, pending=None, next_slug=None):
    if pending:
        what = f'Pending upload: {pending}'
    elif next_slug:
        what = f'Next brief not started: {next_slug}'
    else:
        what = 'Nightly job paused before starting.'
    return (f'{what}\nUpload check: {redact(reason)[:500]}\n'
            'Run: python scripts/upload_youtube.py --login\n'
            'Nothing was published; uploads stay private and paused until you re-login.')


def confirm_gates(slug):
    """Independent gate confirmation before upload. Returns a list of problems (empty = pass)."""
    problems = []
    od = STUDIO / 'out' / slug
    auth = load_json(od / 'authoring.json', None)
    if auth is not None:
        if auth.get('state') != 'ok':
            problems.append(f'authoring.json state={auth.get("state")!r}')
        for g in auth.get('gates') or []:
            if g.get('exit') != 0:
                problems.append(f'authoring gate {g.get("name")} exit {g.get("exit")}')
    status = load_json(od / 'status.json', {}) or {}
    if status.get('state') != 'ok':
        problems.append(f'status.json state={status.get("state")!r}')
    names = {s.get('name'): s for s in status.get('stages') or []}
    for need in REQUIRED_STAGES:
        st = names.get(need)
        if not st:
            problems.append(f'status.json missing stage {need}')
        elif st.get('exit') != 0:
            problems.append(f'stage {need} exit {st.get("exit")}')
    checks = [
        ('verify', [PY, str(SCRIPTS / 'verify.py'), slug], 180, 'verify OK'),
        ('shortscheck --publish', [PY, str(SCRIPTS / 'shortscheck.py'), slug, '--publish'], 180, None),
        ('shortscheck', [PY, str(SCRIPTS / 'shortscheck.py'), slug], 180, None),
        ('check_episode --require-timeline', [PY, str(SCRIPTS / 'check_episode.py'), slug, '--require-timeline'], 180, None),
        ('visual_check', [PY, str(SCRIPTS / 'visual_check.py'), slug], 180, None),
        ('check_beats', [PY, str(SCRIPTS / 'check_beats.py'), slug], 180, None),
    ]
    for name, cmd, timeout, needle in checks:
        rc, out = run_step(cmd, timeout, STUDIO)
        if rc != 0:
            problems.append(f'{name} exit {rc}')
        elif needle and needle not in out:
            problems.append(f'{name} did not print {needle!r}')
    return problems


# ---------------------------------------------------------------- upload
def do_upload(slug, rec, weekly):
    t0 = time.monotonic()
    cmd = [PY, str(SCRIPTS / 'upload_youtube.py'), slug]
    # Free private upload: retry transient failures with backoff; never retry reauth exits.
    # upload_youtube.py skips a duplicate when upload.json already records the video id.
    rc, out = with_backoff(lambda: run_step(cmd, 1200, STUDIO), f'upload {slug}',
                           lambda code, _o: code not in (0, 4, 11))
    rec['upload_seconds'] = round(time.monotonic() - t0, 1)
    upload = load_json(STUDIO / 'out' / slug / 'upload.json', {}) or {}
    if rc == 0:
        vid = upload.get('video_id')
        privacy = upload.get('privacy') or (upload.get('verified') or {}).get('privacy')
        if upload.get('state') != 'uploaded' or not vid or privacy != 'private':
            err = (f'upload.json is not a verified private upload (state={upload.get("state")!r}, '
                   f'privacy={privacy!r}, video_id={bool(vid)})')
            rec.update(result='upload_failed', stage='upload', error=err)
            notify_owner('Whystle nightly FAILED at upload',
                         failure_message(slug, 'upload', err, f'Record: out/{slug}/upload.json'))
            return 1
        info = publish_info(slug)
        auth = load_json(STUDIO / 'out' / slug / 'authoring.json', None)
        msg = success_message(slug, upload, info, auth, claim_summary(slug), weekly)
        notify_owner('Whystle nightly: private upload ready', msg)
        rec.update(result='uploaded', stage='upload', error=None, slug=slug, video_id=vid,
                   title=info.get('title'))
        log(f'uploaded {slug} as private {vid}')
        return 0
    if rc in (4, 11):
        rec.update(result='needs_reauth', stage='upload', error=tail_text(out, 4, 400))
        log(f'upload {slug}: needs_reauth (exit {rc}; alert + queue handled by upload_youtube.py)')
        return 4
    err = tail_text(out, 8, 700)
    rec.update(result='upload_failed', stage='upload', error=err)
    notify_owner('Whystle nightly FAILED at upload',
                 failure_message(slug, 'upload', err, f'Log: out/{slug}/authoring.json and run.log'))
    return 1


# ---------------------------------------------------------------- the nightly run
def run_nightly(opts):
    started_dt = aware_now()
    started = started_dt.isoformat(timespec='seconds')
    t_start = time.monotonic()
    rec = {'id': started, 'started': started, 'finished': None, 'slug': None, 'result': 'running',
           'stage': None, 'error': None, 'weekly_counted': False}
    ledger = load_ledger()
    approval = approval_present()
    ws = weekly_state(ledger, started_dt, approval)
    log(f'--- nightly start approval={"yes" if approval else "no"} '
        f'week={ws["count"]}/{ws["cap"] if ws["cap"] is not None else "no cap"} ---')
    ledger['runs'].append(rec)

    def finish(code, result, **fields):
        rec.update(fields)
        rec['result'] = result
        rec['finished'] = now()
        rec['seconds'] = round(time.monotonic() - t_start, 1)
        save_ledger(ledger)
        try:
            write_weekly_summary(ledger, aware_now(), approval)
        except OSError as e:
            log(f'weekly summary not written: {type(e).__name__}: {e}')
        log(f'--- nightly end: {result} (exit {code}, {rec["seconds"]} s) ---')
        return code

    if ws['blocked']:
        log(f'weekly cap reached: {ws["count"]}/{ws["cap"]} authored in the last 7 days '
            f'(OWNER_APPROVED_V2 missing); skipping')
        return finish(0, 'cap_reached', stage='cap')

    items = load_queue().get('items') or []
    pending = pending_upload_slugs(items)
    next_ready = next((it for it in items if it.get('status') == 'ready'), None)
    if not pending and not next_ready:
        log('no ready briefs and no pending uploads; nothing to do')
        return finish(0, 'no_brief', stage='queue')

    # One upload token check before any slow/expensive work; retry only transient failures.
    check_cmd = [PY, str(SCRIPTS / 'upload_youtube.py'), '--check']
    rc, out = with_backoff(lambda: run_step(check_cmd, 180, STUDIO), 'upload check',
                           lambda code, _o: code not in (0, 4, 10, 11))
    if rc in (4, 11):
        reason = next((line for line in reversed(out.splitlines()) if line.strip()),
                      f'upload check exit {rc}')
        pending_slug = pending[0] if pending else None
        notify_owner('Whystle nightly paused: YouTube re-login required',
                     reauth_message(reason, pending=pending_slug,
                                    next_slug=(next_ready or {}).get('slug')))
        return finish(4, 'needs_reauth', stage='upload-check', slug=pending_slug,
                      error=tail_text(out, 3, 400))
    if rc not in (0, 10):
        err = tail_text(out, 6, 600)
        slug_hint = pending[0] if pending else (next_ready or {}).get('slug')
        notify_owner('Whystle nightly FAILED at upload check',
                     failure_message(slug_hint, 'upload-check', err))
        return finish(1, 'upload_check_failed', stage='upload-check', error=err)
    if rc == 10:
        log('upload check: token OK, but the day-6 re-login reminder is due')

    if pending:
        slug = pending[0]
        rec['slug'] = slug
        log(f'pending upload first: {slug}')
        code = do_upload(slug, rec, ws)
        return finish(code, rec.get('result') or 'upload_failed', stage=rec.get('stage'),
                      error=rec.get('error'))

    slug = str(next_ready['slug'])
    rec['slug'] = slug
    rec['weekly_counted'] = True
    save_ledger(ledger)  # count the episode before the slow/expensive steps
    log(f'next brief: {slug} ({next_ready.get("preset")})')

    t0 = time.monotonic()
    rc, out = run_step([PY, str(SCRIPTS / 'author_episode.py')], opts.author_timeout, STUDIO)
    rec['author_seconds'] = round(time.monotonic() - t0, 1)
    if rc != 0:
        item = next((it for it in (load_queue().get('items') or []) if it.get('slug') == slug), {}) or {}
        err = redact(str(item.get('last_error') or tail_text(out, 8, 700)))[:900]
        rec.update(stage='author', error=err)
        notify_owner('Whystle nightly FAILED at author',
                     failure_message(slug, 'author', err,
                                     f'Queue status: {item.get("status", "unknown")}. '
                                     f'Details: out/{slug}/authoring.json'))
        return finish(1, 'author_failed')

    auth = load_json(STUDIO / 'out' / slug / 'authoring.json', {}) or {}
    problems = []
    if not auth:
        problems.append('authoring.json missing')
    else:
        if auth.get('state') != 'ok':
            problems.append(f'authoring.json state={auth.get("state")!r}')
        for g in auth.get('gates') or []:
            if g.get('exit') != 0:
                problems.append(f'gate {g.get("name")} exit {g.get("exit")}')
    if problems:
        err = '; '.join(problems)
        queue_update(slug, status='needs_human', last_error=err[:2000])
        rec.update(stage='author', error=err[:900])
        notify_owner('Whystle nightly FAILED at author gates',
                     failure_message(slug, 'author-gates', err))
        return finish(1, 'author_failed')
    rec['attempts'] = auth.get('attempts')
    save_ledger(ledger)

    t0 = time.monotonic()
    rc, out = run_step([PY, str(SCRIPTS / 'run_episode.py'), slug, '--max-minutes',
                        str(opts.max_minutes)], int(opts.max_minutes * 60 + 300), STUDIO)
    rec['render_seconds'] = round(time.monotonic() - t0, 1)
    status = load_json(STUDIO / 'out' / slug / 'status.json', {}) or {}
    if rc != 0:
        stage = status.get('stage') or 'render'
        err = redact(str(status.get('error') or tail_text(out, 8, 700)))[:900]
        queue_update(slug, status='needs_human', last_error=f'run_episode failed at {stage}: {err}'[:2000])
        rec.update(stage=stage, error=err)
        notify_owner(f'Whystle nightly FAILED at {stage}',
                     failure_message(slug, stage, err,
                                     f'Details: out/{slug}/status.json and out/{slug}/run.log'))
        return finish(1, 'render_failed')

    problems = confirm_gates(slug)
    if problems:
        err = '; '.join(problems)
        queue_update(slug, status='needs_human', last_error=f'gate confirmation failed: {err}'[:2000])
        rec.update(stage='gates', error=err[:900])
        notify_owner('Whystle nightly FAILED at gates',
                     failure_message(slug, 'gates', err,
                                     f'Details: out/{slug}/status.json, authoring.json, run.log'))
        return finish(1, 'gate_failed')

    weekly_after = weekly_state(ledger, aware_now(), approval)
    code = do_upload(slug, rec, weekly_after)
    return finish(code, rec.get('result') or 'upload_failed', stage=rec.get('stage'),
                  error=rec.get('error'))


# ---------------------------------------------------------------- task scheduler
def task_plan():
    return {
        'name': TASK_NAME,
        'at': TASK_AT,
        'wake_to_run': True,
        'start_when_available': True,
        'allow_start_if_on_batteries': True,
        'dont_stop_if_going_on_batteries': True,
        'multiple_instances': 'IgnoreNew',
        'execution_limit': 'PT6H',
        'script': str(pathlib.Path(__file__).resolve()),
        'cwd': str(ROOT),
    }


def _run_ps1(ps1, env_extra, timeout=90):
    path = None
    try:
        with tempfile.NamedTemporaryFile('w', suffix='.ps1', delete=False, encoding='utf-8') as f:
            f.write(ps1)
            path = f.name
        proc = subprocess.run(
            ['powershell.exe', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', path],
            env=dict(os.environ, **env_extra), capture_output=True, text=True, encoding='utf-8',
            errors='replace', timeout=timeout,
        )
        return proc.returncode, (proc.stdout or '') + (proc.stderr or '')
    finally:
        if path:
            try:
                os.unlink(path)
            except OSError:
                pass


def register_task():
    if not approval_present():
        msg = 'out/automation/OWNER_APPROVED_V2 is missing; nightly scheduler stays unregistered'
        log('register-task refused: ' + msg)
        print('nightly: ' + msg)
        return 1
    if sys.platform != 'win32':
        print('nightly: Task Scheduler is Windows-only')
        return 1
    pythonw = pathlib.Path(sys.executable).with_name('pythonw.exe')
    exe = str(pythonw if pythonw.exists() else sys.executable)
    ps1 = r"""
$ErrorActionPreference = 'Stop'
$action = New-ScheduledTaskAction -Execute $env:WHYSTLE_EXE -Argument ('"' + $env:WHYSTLE_SCRIPT + '"') -WorkingDirectory $env:WHYSTLE_CWD
$trigger = New-ScheduledTaskTrigger -Daily -At $env:WHYSTLE_AT
$settings = New-ScheduledTaskSettingsSet -WakeToRun -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 6) -MultipleInstances IgnoreNew
$principal = New-ScheduledTaskPrincipal -UserId $env:WHYSTLE_USER -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName 'WhystleNightly' -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Description 'Whystle nightly pipeline (brief, author, render, verify, private upload, notify)' -Force | Out-Null
'registered'
"""
    env = {'WHYSTLE_EXE': exe, 'WHYSTLE_SCRIPT': task_plan()['script'], 'WHYSTLE_CWD': str(ROOT),
           'WHYSTLE_AT': TASK_AT, 'WHYSTLE_USER': os.environ.get('USERNAME', '')}
    rc, out = _run_ps1(ps1, env)
    log(f'register-task: exit {rc} {tail_text(out, 3, 300)}')
    if rc != 0:
        print('nightly: could not register task:\n' + tail_text(out, 6, 600), file=sys.stderr)
        return 1
    print(f'nightly: registered {TASK_NAME} daily at {TASK_AT} (WakeToRun)')
    return 0


def unregister_task():
    if sys.platform != 'win32':
        print('nightly: Task Scheduler is Windows-only')
        return 1
    ps1 = r"""
$t = Get-ScheduledTask -TaskName 'WhystleNightly' -ErrorAction SilentlyContinue
if ($t) { $t | Unregister-ScheduledTask -Confirm:$false; 'unregistered' } else { 'not registered' }
"""
    rc, out = _run_ps1(ps1, {})
    log(f'unregister-task: exit {rc} {tail_text(out, 3, 300)}')
    print('nightly: ' + (tail_text(out, 2, 200) or f'exit {rc}'))
    return 0 if rc == 0 else 1


def task_state():
    if sys.platform != 'win32':
        return 'not Windows'
    ps1 = r"""
$t = Get-ScheduledTask -TaskName 'WhystleNightly' -ErrorAction SilentlyContinue
if ($t) { [string]$t.State } else { 'not registered' }
"""
    rc, out = _run_ps1(ps1, {}, timeout=60)
    return (out.strip().splitlines()[-1] if out.strip() else f'unknown (exit {rc})')


# ---------------------------------------------------------------- read-only modes
def dry_run():
    ledger = load_ledger()
    ws = weekly_state(ledger)
    items = load_queue().get('items') or []
    pending = pending_upload_slugs(items)
    nxt = next((it for it in items if it.get('status') == 'ready'), None)
    if ws['blocked']:
        would = 'skip: weekly cap reached until OWNER_APPROVED_V2 exists'
    elif pending:
        would = f'check upload auth, then upload pending {pending[0]}, confirm private, notify'
    elif not nxt:
        would = 'skip: no ready briefs and no pending uploads'
    else:
        would = (f'check upload auth; author_episode.py ({nxt["slug"]}); run_episode.py {nxt["slug"]}; '
                 'confirm every gate; upload_youtube.py (private); notify')
    print(json.dumps({
        'approval_marker': approval_present(),
        'marker_path': str(MARKER),
        'weekly': ws,
        'pending_uploads': pending,
        'next_ready': nxt.get('slug') if nxt else None,
        'would_do': would,
    }, indent=2, ensure_ascii=False))
    return 0


def status_report():
    ledger = load_ledger()
    items = load_queue().get('items') or []
    data = {
        'approval_marker': approval_present(),
        'marker_path': str(MARKER),
        'weekly': weekly_state(ledger),
        'pending_uploads': pending_upload_slugs(items),
        'next_ready': next((it.get('slug') for it in items if it.get('status') == 'ready'), None),
        'queue': [{k: it.get(k) for k in ('slug', 'status', 'preset')} for it in items],
        'last_runs': (ledger.get('runs') or [])[-5:],
        'task': {'name': TASK_NAME, 'at': TASK_AT, 'wake_to_run': True,
                 'registered_state': task_state(), 'plan': task_plan()},
    }
    print(json.dumps(data, indent=2, ensure_ascii=False))
    return 0


# ---------------------------------------------------------------- self-test
@contextlib.contextmanager
def _patched(**values):
    names = ['ROOT', 'STUDIO', 'SCRIPTS', 'AUTOMATION', 'QUEUE', 'MARKER', 'LEDGER', 'WEEKLY_SUMMARY',
             'LOCK', 'LOG', 'RESUME_LOCK', 'RUN_LOCK', 'run_step', 'notify_owner', 'SLEEP']
    old = {n: globals()[n] for n in names}
    try:
        for k, v in values.items():
            globals()[k] = v
        yield
    finally:
        for k, v in old.items():
            globals()[k] = v


def _point_at(tmp):
    root = pathlib.Path(tmp)
    studio = root / 'shorts-studio'
    scripts = root / 'scripts'
    automation = studio / 'out' / 'automation'
    for d in (root, studio, scripts, automation):
        d.mkdir(parents=True, exist_ok=True)
    return {
        'ROOT': root, 'STUDIO': studio, 'SCRIPTS': scripts, 'AUTOMATION': automation,
        'QUEUE': root / 'queue.json', 'MARKER': automation / 'OWNER_APPROVED_V2',
        'LEDGER': automation / 'nightly_runs.json', 'WEEKLY_SUMMARY': automation / 'weekly_summary.md',
        'LOCK': automation / 'nightly.lock', 'LOG': automation / 'nightly.log',
        'RESUME_LOCK': automation / 'resume.lock', 'RUN_LOCK': automation / 'run.lock',
    }


def _flow(tmp, items, **over):
    """Run run_nightly against temp paths with stubbed children; no real files are touched."""
    p = _point_at(tmp)
    save_json(p['QUEUE'], {'items': items})
    if over.get('approval'):
        p['MARKER'].write_text('approved for test\n', encoding='utf-8')
    if over.get('ledger_runs'):
        save_json(p['LEDGER'], {'runs': over['ledger_runs']})
    notes, calls, sleeps = [], [], []

    def author_ok(args, ctx):
        data = load_queue()
        item = next(it for it in data['items'] if it.get('status') == 'ready')
        item['status'] = 'rendering'
        save_json(p['QUEUE'], data)
        od = p['STUDIO'] / 'out' / item['slug']
        od.mkdir(parents=True, exist_ok=True)
        save_json(od / 'authoring.json', {
            'state': 'ok', 'attempts': 1,
            'gates': [{'name': 'beats', 'exit': 0}, {'name': 'shortscheck', 'exit': 0}],
            'claims': [{'claim': 'c1', 'needs_review': False}, {'claim': 'c2', 'needs_review': True}],
        })
        return 0, 'AUTHORING OK'

    def render_ok(args, ctx):
        slug = args[0]
        od = p['STUDIO'] / 'out' / slug
        od.mkdir(parents=True, exist_ok=True)
        save_json(od / 'status.json', {'slug': slug, 'state': 'ok',
                                       'stages': [{'name': n, 'exit': 0} for n in REQUIRED_STAGES]})
        return 0, 'OK'

    def upload_ok(args, ctx):
        slug = args[0]
        od = p['STUDIO'] / 'out' / slug
        save_json(od / 'publish.json', {'titles': [{'text': 'Demo Title', 'recommended': True}]})
        save_json(od / 'upload.json', {
            'slug': slug, 'state': 'uploaded', 'video_id': 'VID123', 'privacy': 'private',
            'url': 'https://youtube.com/shorts/VID123'})
        data = load_queue()
        for it in data['items']:
            if it['slug'] == slug:
                it['status'] = 'uploaded'
        save_json(p['QUEUE'], data)
        return 0, 'uploaded: https://youtube.com/shorts/VID123'

    def fake_step(cmd, timeout, cwd=None, log_cmd=True):
        cmd = [str(c) for c in cmd]
        name = pathlib.Path(cmd[1]).name if len(cmd) > 1 else cmd[0]
        args = cmd[2:]
        calls.append((name, args))
        if name == 'upload_youtube.py' and '--check' in args:
            c = over.get('check', (0, 'token refresh OK'))
            return c(args, p) if callable(c) else c
        if name == 'author_episode.py':
            return over.get('author', author_ok)(args, p)
        if name == 'run_episode.py':
            return over.get('render', render_ok)(args, p)
        if name == 'upload_youtube.py':
            return over.get('upload', upload_ok)(args, p)
        if name == 'verify.py':
            return over.get('verify', (0, 'verify OK'))
        if name == 'visual_check.py':
            return over.get('visual', (0, 'PASS'))
        return 0, 'ok'

    def fake_notify(title, message):
        notes.append((title, message))
        return 0

    with _patched(**p, run_step=fake_step, notify_owner=fake_notify, SLEEP=sleeps.append):
        code = run_nightly(argparse.Namespace(max_minutes=240, author_timeout=60))
        return {'code': code, 'notes': notes, 'calls': calls, 'paths': p, 'sleeps': sleeps,
                'ledger': load_ledger(), 'queue': load_queue()}


def self_test():
    """Isolated checks in temp folders; never touches the real queue, ledger, task or alerts."""
    checks = 0
    failures = []

    def check(name, cond, detail=''):
        nonlocal checks
        checks += 1
        if not cond:
            failures.append(f'{name}: {detail}')

    # 1. Rolling weekly window and the 3/week cap.
    base = aware_now()
    iso = lambda dt: dt.isoformat(timespec='seconds')
    led = {'runs': [
        {'started': iso(base - timedelta(days=1)), 'weekly_counted': True, 'slug': 'a'},
        {'started': iso(base - timedelta(days=6, hours=23)), 'weekly_counted': True, 'slug': 'b'},
        {'started': iso(base - timedelta(days=7, minutes=1)), 'weekly_counted': True, 'slug': 'old'},
        {'started': iso(base - timedelta(days=2)), 'weekly_counted': False, 'slug': None},
    ]}
    check('weekly window counts 2', weekly_state(led, base, False)['count'] == 2,
          str(weekly_state(led, base, False)))
    led['runs'] += [{'started': iso(base - timedelta(days=3, hours=i)), 'weekly_counted': True,
                     'slug': f'c{i}'} for i in range(2)]
    check('weekly cap blocks at 4 counted', weekly_state(led, base, False)['blocked'] is True)
    check('approval lifts cap', weekly_state(led, base, True)['cap'] is None
          and weekly_state(led, base, True)['blocked'] is False)
    check('3 counted is not blocked', weekly_state({'runs': led['runs'][:2]}, base, False)['blocked'] is False)

    # 2. Redaction + messages.
    red = redact('TOKEN=supersecret123 sk-abcdefghijklmnop Bearer eyJabc.def')
    check('redacts secrets', 'supersecret123' not in red and 'sk-abcdefghijklmnop' not in red
          and 'eyJabc' not in red, red)
    ok_msg = success_message('demo', {'video_id': 'VID9', 'url': 'https://youtube.com/shorts/VID9'},
                             {'title': 'Demo Title', 'seconds': 26.8}, {'attempts': 2},
                             {'total': 4, 'review': ['one claim']}, {'count': 1, 'cap': 3})
    check('success message has studio+pin+review',
          'https://studio.youtube.com/video/VID9/edit' in ok_msg and 'pin the comment' in ok_msg
          and '1 need review' in ok_msg and 'private' in ok_msg and '1/3' in ok_msg, ok_msg)
    fail_msg = failure_message('demo', 'render', 'chunk 1 failed TOKEN=abc')
    check('failure message hides secrets', 'chunk 1 failed' in fail_msg
          and 'TOKEN=[redacted]' in fail_msg and 'TOKEN=abc' not in fail_msg, fail_msg)
    re_msg = reauth_message('invalid_grant', next_slug='fresh')
    check('reauth message has command', 'upload_youtube.py --login' in re_msg and 'fresh' in re_msg)

    # 3. Task plan.
    plan = task_plan()
    check('task plan wake/at/name', plan['name'] == 'WhystleNightly' and plan['at'] == '02:00'
          and plan['wake_to_run'] is True and plan['multiple_instances'] == 'IgnoreNew')

    # 4. Lock: live holder refused, stale cleared, blocking locks detected; register refuses without marker.
    with tempfile.TemporaryDirectory() as td:
        p = _point_at(td)
        child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'])
        try:
            p['LOCK'].write_text(json.dumps({'pid': child.pid, 'started': 'test'}), encoding='utf-8')
            p['RESUME_LOCK'].write_text(json.dumps({'pid': child.pid}), encoding='utf-8')
            p['RUN_LOCK'].write_text(json.dumps({'pid': child.pid}), encoding='utf-8')
            with _patched(**p):
                check('live nightly lock refused', acquire_lock() is False)
                check('live resume lock blocks nightly', 'resume agent' in (blocking_lock() or ''))
                p['RESUME_LOCK'].unlink()
                check('live run lock blocks nightly', 'episode run' in (blocking_lock() or ''))
                p['RUN_LOCK'].unlink()
                p['LOCK'].write_text(json.dumps({'pid': 99999999, 'started': 'stale'}), encoding='utf-8')
                check('stale lock cleared', acquire_lock() is True and p['LOCK'].exists())
                release_lock()
                check('lock released', not p['LOCK'].exists())
                check('register refused without marker', register_task() == 1)
                check('no marker created by refusal', not p['MARKER'].exists())
        finally:
            child.kill()
            child.wait(timeout=10)

    # 5. Flow tests with stubbed child commands in temp dirs.
    ready = lambda slug: {'slug': slug, 'status': 'ready', 'preset': 'snap'}
    recent = [{'started': iso(base - timedelta(days=i + 1)), 'weekly_counted': True,
               'slug': f'old{i}'} for i in range(3)]

    # A: weekly cap reached -> quiet skip.
    with tempfile.TemporaryDirectory() as td:
        res = _flow(td, [ready('fresh')], ledger_runs=recent)
    check('cap: exit 0 quiet skip', res['code'] == 0 and res['notes'] == [] and res['calls'] == [],
          f'{res["code"]} {res["notes"]} {res["calls"]}')
    check('cap: ledger result cap_reached', res['ledger']['runs'][-1]['result'] == 'cap_reached')

    # B: upload precheck needs reauth -> stop before authoring + notify.
    with tempfile.TemporaryDirectory() as td:
        res = _flow(td, [ready('fresh')],
                    check=(4, 'upload: REAUTH REQUIRED: invalid_grant: Token has been expired or revoked.'))
    names = [n for n, a in res['calls']]
    check('reauth: exit 4', res['code'] == 4, str(res['code']))
    check('reauth: author not called', 'author_episode.py' not in names, str(names))
    check('reauth: one notify with command',
          len(res['notes']) == 1 and 're-login' in res['notes'][0][0]
          and 'upload_youtube.py --login' in res['notes'][0][1], str(res['notes']))
    check('reauth: not weekly counted', res['ledger']['runs'][-1].get('weekly_counted') is False
          and res['ledger']['runs'][-1]['result'] == 'needs_reauth', str(res['ledger']['runs'][-1]))

    # C: full success path.
    with tempfile.TemporaryDirectory() as td:
        res = _flow(td, [ready('fresh-two')])
    real = [n for n, a in res['calls']
            if n in ('author_episode.py', 'run_episode.py')
            or (n == 'upload_youtube.py' and '--check' not in a)]
    note = res['notes'][0] if res['notes'] else ('', '')
    check('success: exit 0', res['code'] == 0, str(res['code']))
    check('success: author -> render -> upload order',
          real == ['author_episode.py', 'run_episode.py', 'upload_youtube.py'], str(real))
    check('success: one success note',
          len(res['notes']) == 1 and 'private upload ready' in note[0] and 'VID123' in note[1]
          and 'studio.youtube.com/video/VID123/edit' in note[1] and 'pin the comment' in note[1]
          and 'Weekly count: 1/3' in note[1], str(res['notes']))
    check('success: ledger uploaded+counted',
          res['ledger']['runs'][-1]['result'] == 'uploaded'
          and res['ledger']['runs'][-1]['weekly_counted'] is True
          and res['ledger']['runs'][-1].get('video_id') == 'VID123', str(res['ledger']['runs'][-1]))
    check('success: queue uploaded', res['queue']['items'][0]['status'] == 'uploaded',
          str(res['queue']['items'][0]))
    check('success: weekly count now 1', weekly_state(res['ledger'], aware_now(), False)['count'] == 1)

    # D: authoring failure -> notify + counted + queue needs_human.
    def author_fail(args, p):
        data = load_queue()
        for it in data['items']:
            it.update(status='needs_human', last_error='3 attempt(s) failed: check_beats boom')
        save_json(p['QUEUE'], data)
        return 1, '! NEEDS HUMAN fresh-bad'

    with tempfile.TemporaryDirectory() as td:
        res = _flow(td, [ready('fresh-bad')], author=author_fail)
    check('author failure: exit 1', res['code'] == 1, str(res['code']))
    check('author failure: note title+error',
          len(res['notes']) == 1 and 'FAILED at author' in res['notes'][0][0]
          and 'check_beats boom' in res['notes'][0][1], str(res['notes']))
    check('author failure: ledger+queue',
          res['ledger']['runs'][-1]['result'] == 'author_failed'
          and res['ledger']['runs'][-1]['weekly_counted'] is True
          and res['queue']['items'][0]['status'] == 'needs_human',
          f'{res["ledger"]["runs"][-1]} {res["queue"]["items"][0]}')

    # E: render failure -> queue needs_human, notification has stage + error.
    def render_fail(args, p):
        slug = args[0]
        od = p['STUDIO'] / 'out' / slug
        od.mkdir(parents=True, exist_ok=True)
        save_json(od / 'status.json', {'state': 'failed', 'stage': 'render',
                                       'error': 'chunk 1 failed: WebGL context lost'})
        return 1, 'FAILED render'

    with tempfile.TemporaryDirectory() as td:
        res = _flow(td, [ready('fresh-render')], render=render_fail)
    check('render failure: exit 1', res['code'] == 1)
    check('render failure: note',
          len(res['notes']) == 1 and 'FAILED at render' in res['notes'][0][0]
          and 'chunk 1 failed' in res['notes'][0][1], str(res['notes']))
    check('render failure: queue+ledger',
          res['queue']['items'][0]['status'] == 'needs_human'
          and res['ledger']['runs'][-1]['result'] == 'render_failed'
          and res['ledger']['runs'][-1]['stage'] == 'render',
          f'{res["queue"]["items"][0]} {res["ledger"]["runs"][-1]}')

    # F: pending upload first after re-login; does not author.
    def should_not_author(args, p):
        return 1, 'author should not be called'

    with tempfile.TemporaryDirectory() as td:
        od = pathlib.Path(td) / 'shorts-studio' / 'out' / 'pending-one'
        od.mkdir(parents=True, exist_ok=True)
        save_json(od / 'status.json', {'state': 'ok',
                                       'stages': [{'name': n, 'exit': 0} for n in REQUIRED_STAGES]})
        (od / 'pending-one-final.mp4').write_bytes(b'fake-mp4')

        def upload_pending(args, p):
            slug = args[0]
            save_json(od / 'publish.json', {'titles': [{'text': 'Pending Title', 'recommended': True}]})
            save_json(od / 'upload.json', {'slug': slug, 'state': 'uploaded', 'video_id': 'PEND1',
                                           'privacy': 'private',
                                           'url': 'https://youtube.com/shorts/PEND1'})
            data = load_queue()
            data['items'][0]['status'] = 'uploaded'
            save_json(p['QUEUE'], data)
            return 0, 'uploaded'

        res = _flow(td, [{'slug': 'pending-one', 'status': 'needs_reauth', 'preset': 'snap'}],
                    author=should_not_author, upload=upload_pending)
    names = [n for n, a in res['calls']]
    check('pending: exit 0 + uploaded',
          res['code'] == 0 and res['queue']['items'][0]['status'] == 'uploaded',
          f'{res["code"]} {res["queue"]["items"][0]} {res["notes"]}')
    check('pending: author not called', 'author_episode.py' not in names, str(names))
    check('pending: PEND1 note', len(res['notes']) == 1 and 'PEND1' in res['notes'][0][1], str(res['notes']))

    # G: independent gate confirmation failure blocks upload.
    with tempfile.TemporaryDirectory() as td:
        res = _flow(td, [ready('fresh-gate')], visual=(1, 'FAIL visual_check'))
    real_upload = any(n == 'upload_youtube.py' and '--check' not in a for n, a in res['calls'])
    check('gate failure: exit 1, no upload', res['code'] == 1 and not real_upload, str(res['calls']))
    check('gate failure: note+queue+ledger',
          len(res['notes']) == 1 and 'FAILED at gates' in res['notes'][0][0]
          and 'visual_check exit 1' in res['notes'][0][1]
          and res['queue']['items'][0]['status'] == 'needs_human'
          and res['ledger']['runs'][-1]['result'] == 'gate_failed',
          f'{res["notes"]} {res["queue"]["items"][0]} {res["ledger"]["runs"][-1]}')

    # H: OWNER_APPROVED_V2 lifts the cap.
    with tempfile.TemporaryDirectory() as td:
        res = _flow(td, [ready('fresh-fourth')], ledger_runs=recent, approval=True)
    note = res['notes'][0] if res['notes'] else ('', '')
    check('approved: cap lifted, success',
          res['code'] == 0 and res['ledger']['runs'][-1]['result'] == 'uploaded'
          and len(res['notes']) == 1 and 'Weekly count' not in note[1],
          f'{res["code"]} {res["ledger"]["runs"][-1]} {res["notes"]}')

    # I: no ready briefs -> quiet exit.
    with tempfile.TemporaryDirectory() as td:
        res = _flow(td, [{'slug': 'done', 'status': 'uploaded', 'preset': 'snap'}])
    check('no brief: exit 0 quiet', res['code'] == 0 and res['notes'] == [] and res['calls'] == []
          and res['ledger']['runs'][-1]['result'] == 'no_brief',
          f'{res["code"]} {res["notes"]} {res["calls"]}')

    # J: upload exit 4 during upload is logged without a duplicate nightly toast.
    def upload_reauth(args, p):
        data = load_queue()
        for it in data['items']:
            it['status'] = 'needs_reauth'
        save_json(p['QUEUE'], data)
        return 4, 'upload: REAUTH REQUIRED: invalid_grant'

    with tempfile.TemporaryDirectory() as td:
        res = _flow(td, [ready('fresh-reauth')], upload=upload_reauth)
    j_uploads = [a for n, a in res['calls'] if n == 'upload_youtube.py' and '--check' not in a]
    check('upload reauth: exit 4, queue needs_reauth, no duplicate toast',
          res['code'] == 4 and len(res['notes']) == 0
          and res['queue']['items'][0]['status'] == 'needs_reauth'
          and res['ledger']['runs'][-1]['result'] == 'needs_reauth',
          f'{res["code"]} {res["notes"]} {res["queue"]["items"][0]}')
    check('upload reauth: not retried', len(j_uploads) == 1 and res['sleeps'] == [],
          f'{len(j_uploads)} {res["sleeps"]}')

    # K: transient upload and upload-check failures retry with backoff; permanent failures give up.
    attempts = {'n': 0}

    def upload_flaky(args, p):
        attempts['n'] += 1
        if attempts['n'] < 3:
            return 1, f'transient network error {attempts["n"]}'
        slug = args[0]
        od = p['STUDIO'] / 'out' / slug
        save_json(od / 'upload.json', {'slug': slug, 'state': 'uploaded', 'video_id': 'VIDF',
                                       'privacy': 'private',
                                       'url': 'https://youtube.com/shorts/VIDF'})
        data = load_queue()
        data['items'][0]['status'] = 'uploaded'
        save_json(p['QUEUE'], data)
        return 0, 'uploaded'

    with tempfile.TemporaryDirectory() as td:
        res = _flow(td, [ready('fresh-flaky')], upload=upload_flaky)
    ucalls = [a for n, a in res['calls'] if n == 'upload_youtube.py' and '--check' not in a]
    check('retry: upload succeeds on 3rd try', res['code'] == 0 and len(ucalls) == 3
          and res['queue']['items'][0]['status'] == 'uploaded', f'{res["code"]} {len(ucalls)}')
    check('retry: upload backoff 5s then 10s', res['sleeps'] == [5.0, 10.0], str(res['sleeps']))

    def upload_dead(args, p):
        return 1, 'network unreachable'

    with tempfile.TemporaryDirectory() as td:
        res = _flow(td, [ready('fresh-dead')], upload=upload_dead)
    ucalls = [a for n, a in res['calls'] if n == 'upload_youtube.py' and '--check' not in a]
    check('retry: permanent upload failure gives up after 3 tries',
          res['code'] == 1 and len(ucalls) == 3 and res['sleeps'] == [5.0, 10.0]
          and res['ledger']['runs'][-1]['result'] == 'upload_failed'
          and len(res['notes']) == 1,
          f'{res["code"]} {len(ucalls)} {res["sleeps"]} {res["notes"]}')

    seen = {'n': 0}

    def check_flaky(args, p):
        seen['n'] += 1
        return (1, 'temporary DNS failure') if seen['n'] == 1 else (0, 'token refresh OK')

    with tempfile.TemporaryDirectory() as td:
        res = _flow(td, [ready('fresh-checkflaky')], check=check_flaky)
    ccalls = [a for n, a in res['calls'] if n == 'upload_youtube.py' and '--check' in a]
    check('retry: upload check retried once then succeeds',
          res['code'] == 0 and len(ccalls) == 2 and res['sleeps'] == [5.0],
          f'{res["code"]} {len(ccalls)} {res["sleeps"]}')

    # L: notify retries when the notifier process itself fails.
    with tempfile.TemporaryDirectory() as td:
        p = _point_at(td)
        nsleeps, ncalls = [], []
        seq = [(1, 'notify crashed'), (0, 'notify: log=ok toast=ok telegram=skipped')]

        def flaky_step(cmd, timeout, cwd=None, log_cmd=True):
            ncalls.append(list(cmd))
            return seq[min(len(ncalls) - 1, len(seq) - 1)]

        with _patched(**p, run_step=flaky_step, SLEEP=nsleeps.append):
            check('retry: notify_owner retries a failed notifier', notify_owner('T', 'M') == 0
                  and len(ncalls) == 2 and nsleeps == [5.0], f'{len(ncalls)} {nsleeps}')

    # M: weekly summary (episodes made, failures by stage, average run time) + written markdown.
    with tempfile.TemporaryDirectory() as td:
        p = _point_at(td)
        led = {'runs': [
            {'started': iso(base - timedelta(days=1)), 'slug': 'a', 'result': 'uploaded', 'stage': 'upload',
             'weekly_counted': True, 'seconds': 100.0},
            {'started': iso(base - timedelta(days=2)), 'slug': 'b', 'result': 'render_failed', 'stage': 'render',
             'weekly_counted': True, 'seconds': 50.0},
            {'started': iso(base - timedelta(days=3)), 'slug': 'c', 'result': 'author_failed', 'stage': 'author',
             'weekly_counted': True, 'seconds': 200.0},
            {'started': iso(base - timedelta(days=4)), 'slug': 'd', 'result': 'needs_reauth', 'stage': 'upload',
             'weekly_counted': True},
            {'started': iso(base - timedelta(days=5)), 'slug': 'e', 'result': 'gate_failed', 'stage': 'gates',
             'weekly_counted': True, 'seconds': 30.0},
            {'started': iso(base - timedelta(days=6)), 'slug': None, 'result': 'no_brief', 'stage': 'queue',
             'weekly_counted': False, 'seconds': 1.0},
            {'started': iso(base - timedelta(days=8)), 'slug': 'old', 'result': 'uploaded', 'stage': 'upload',
             'weekly_counted': True, 'seconds': 999.0},
        ]}
        with _patched(**p):
            summ = build_weekly_summary(led, base, False)
            md = weekly_summary_markdown(summ)
            write_weekly_summary(led, base, False)
            md_file = p['WEEKLY_SUMMARY'].read_text(encoding='utf-8')
        check('summary: made/uploaded/started', summ['episodes_made'] == ['a', 'd']
              and summ['episodes_uploaded'] == ['a'] and summ['episodes_started'] == ['a', 'b', 'c', 'd', 'e'],
              str(summ))
        check('summary: failures by stage', summ['failures_by_stage'] ==
              {'upload': 1, 'render': 1, 'author': 1, 'gates': 1}, str(summ['failures_by_stage']))
        check('summary: average run time', summ['average_run_seconds'] == 95.0
              and summ['runs'] == 6, str(summ))
        check('summary: markdown written', 'Episodes made: 2 (a, d)' in md
              and 'Failures by stage: author 1, gates 1, render 1, upload 1' in md
              and 'Average run time: 95.0 s' in md and md_file == md, md)

    # N: the flow refreshes weekly_summary.md after every run.
    with tempfile.TemporaryDirectory() as td:
        res = _flow(td, [ready('fresh-summary')])
        summ_path = res['paths']['WEEKLY_SUMMARY']
        summ_text = summ_path.read_text(encoding='utf-8') if summ_path.exists() else ''
    check('summary: flow writes weekly_summary.md',
          'Episodes made: 1 (fresh-summary)' in summ_text
          and 'Episodes uploaded (private): 1 (fresh-summary)' in summ_text
          and 'Failures by stage: none' in summ_text, summ_text)

    if failures:
        print(f'SELF-TEST FAIL ({len(failures)}/{checks}):')
        for f in failures:
            print('  - ' + f)
        return 1
    print(f'SELF-TEST PASS ({checks} checks; isolated temp dirs, no real task/queue/alerts touched)')
    return 0


# ---------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(description='Whystle nightly job: brief, author, render, verify, private upload, notify.')
    ap.add_argument('--dry-run', action='store_true', help='show the plan without side effects')
    ap.add_argument('--status', action='store_true', help='show approval, weekly count, queue and task state')
    ap.add_argument('--weekly-summary', action='store_true',
                    help='print the rolling 7-day summary and refresh out/automation/weekly_summary.md')
    ap.add_argument('--self-test', action='store_true', help='run isolated self-tests in temp folders and exit')
    ap.add_argument('--register-task', action='store_true',
                    help=f'register Task Scheduler task {TASK_NAME} (requires OWNER_APPROVED_V2)')
    ap.add_argument('--unregister-task', action='store_true', help=f'remove Task Scheduler task {TASK_NAME}')
    ap.add_argument('--max-minutes', type=float, default=240, help='render limit passed to run_episode.py')
    ap.add_argument('--author-timeout', type=int, default=7200, help='seconds allowed for author_episode.py')
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.dry_run:
        return dry_run()
    if args.status:
        return status_report()
    if args.weekly_summary:
        summary = write_weekly_summary(load_ledger())
        print(json.dumps(summary, indent=2, ensure_ascii=False))
        return 0
    if args.register_task:
        return register_task()
    if args.unregister_task:
        return unregister_task()
    if args.max_minutes <= 0 or args.author_timeout <= 0:
        print('nightly: limits must be positive', file=sys.stderr)
        return 2

    busy = blocking_lock()
    if busy:
        msg = f'nightly: {busy}; exit 2'
        log(msg)
        print(msg, file=sys.stderr)
        return 2
    if not acquire_lock():
        return 2
    try:
        with KeepAwake():
            return run_nightly(args)
    finally:
        release_lock()


if __name__ == '__main__':
    raise SystemExit(main())
