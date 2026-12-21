"""Resume the Whystle automation agent when a session ends.

python <skill>/scripts/resume_agent.py [--dry-run] [--max-seconds 7200]

Runs, from the skill root:
    opencode run --auto "Read shorts-studio/out/automation/AUTONOMY.md and AGENT_STATE.md, then continue the work."

Safety:
- out/automation/resume.lock holds the PID; a second live instance exits 2 and does nothing.
  A stale lock (dead PID) is cleared.
- The child is killed with its process tree after --max-seconds (default 7200 = 2 hours).
- Lifecycle lines are appended to out/automation/resume.log (never the child's full transcript).
- Rate-limit/quota errors are detected in the child output; the script logs the pause and exits 0
  quietly (the running agent records "paused: limit" in AGENT_STATE.md).
- Only the built-in free opencode models are used; this script never selects a paid provider.

Exit codes: 0 done (or quiet limit pause/dry run), 2 lock refused, 124 timeout, otherwise child exit.
Registered as Windows Task Scheduler task WhystleAgentResume (every 3 h, 08:00-23:00, wake to run).
"""
import argparse
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime

sys.stdout.reconfigure(encoding='utf-8')

ROOT = pathlib.Path(__file__).resolve().parents[1]
STUDIO = ROOT / 'shorts-studio'
AUTOMATION = STUDIO / 'out' / 'automation'
LOCK = AUTOMATION / 'resume.lock'
LOG = AUTOMATION / 'resume.log'
PROMPT = ('Read shorts-studio/out/automation/AUTONOMY.md and AGENT_STATE.md, '
          'then continue the work.')
MAX_SECONDS = 2 * 60 * 60
LIMIT_RE = re.compile(
    r'FreeUsageLimitError|rate[\s_-]?limit|too many requests|usage limit|'
    r'quota (?:exceeded|exhausted|limit)|insufficient quota|out of credits|\b429\b',
    re.IGNORECASE,
)
SECRET_RES = [
    (re.compile(r'(?i)\b([A-Z0-9_]*(?:TOKEN|KEY|SECRET|PASSWORD))\s*=\s*[^\s]+'), r'\1=[redacted]'),
    (re.compile(r'sk-[A-Za-z0-9_-]{10,}'), 'sk-[redacted]'),
    (re.compile(r'(?i)\bBearer\s+[A-Za-z0-9._~+/-]+=*'), 'Bearer [redacted]'),
]


def now():
    return datetime.now().astimezone().isoformat(timespec='seconds')


def log(message):
    AUTOMATION.mkdir(parents=True, exist_ok=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(f'[{now()}] {message}\n')


def redact(text):
    out = str(text or '')
    for pat, repl in SECRET_RES:
        out = pat.sub(repl, out)
    return out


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


def acquire_lock():
    AUTOMATION.mkdir(parents=True, exist_ok=True)
    for _ in range(2):
        try:
            fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                json.dump({'pid': os.getpid(), 'started': now()}, f)
            return True
        except FileExistsError:
            try:
                data = json.loads(LOCK.read_text(encoding='utf-8-sig'))
            except Exception:
                data = {}
            pid = data.get('pid')
            if isinstance(pid, int) and pid_alive(pid):
                log(f'lock busy: another resume is active (pid {pid}); exit 2')
                return False
            LOCK.unlink(missing_ok=True)
    log('could not acquire out/automation/resume.lock; exit 2')
    return False


def release_lock():
    try:
        data = json.loads(LOCK.read_text(encoding='utf-8-sig'))
        if data.get('pid') == os.getpid():
            LOCK.unlink(missing_ok=True)
    except Exception:
        pass


def kill_tree(proc):
    if os.name == 'nt':
        subprocess.run(['taskkill', '/F', '/T', '/PID', str(proc.pid)], capture_output=True)
    else:
        proc.kill()


def opencode_command():
    exe = shutil.which('opencode.cmd') or shutil.which('opencode')
    if not exe:
        return None
    return [exe, 'run', '--auto', PROMPT]


def is_limit_error(text):
    return bool(LIMIT_RE.search(text or ''))


def tail_lines(path, count=5):
    try:
        lines = pathlib.Path(path).read_text(encoding='utf-8', errors='replace').splitlines()
    except OSError:
        return []
    return [line for line in lines if line.strip()][-count:]


def run_once(cmd, max_seconds):
    tmp_dir = AUTOMATION
    tmp_dir.mkdir(parents=True, exist_ok=True)
    fd, out_name = tempfile.mkstemp(prefix='resume-out-', suffix='.log', dir=str(tmp_dir))
    os.close(fd)
    out_path = pathlib.Path(out_name)
    started = time.monotonic()
    timed_out = False
    log(f'start pid={os.getpid()} max={int(max_seconds)}s')
    log('$ opencode run --auto <resume prompt>')
    try:
        with open(out_path, 'w', encoding='utf-8', errors='replace') as out:
            proc = subprocess.Popen(cmd, cwd=str(ROOT), stdout=out, stderr=subprocess.STDOUT)
            try:
                rc = proc.wait(timeout=max_seconds)
            except subprocess.TimeoutExpired:
                timed_out = True
                log(f'timeout after {int(max_seconds)}s; killing pid {proc.pid}')
                kill_tree(proc)
                try:
                    rc = proc.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    rc = 124
        elapsed = time.monotonic() - started
        try:
            text = out_path.read_text(encoding='utf-8', errors='replace')
        except OSError:
            text = ''
        if is_limit_error(text):
            log(f'rate/quota limit detected; paused quietly (exit 0) after {elapsed:.0f}s')
            return 0
        if timed_out:
            log(f'timeout; exit 124 after {elapsed:.0f}s')
            return 124
        if rc != 0:
            for line in tail_lines(out_path):
                log('  ' + redact(line)[:300])
        log(f'finished exit={rc} in {elapsed:.0f}s')
        return int(rc)
    finally:
        try:
            out_path.unlink(missing_ok=True)
        except OSError:
            pass


def main(argv=None):
    ap = argparse.ArgumentParser(description='Run one bounded opencode resume session.')
    ap.add_argument('--dry-run', action='store_true', help='print the command and exit')
    ap.add_argument('--max-seconds', type=int, default=MAX_SECONDS,
                    help='kill the child after this many seconds (default 7200 = 2 h)')
    args = ap.parse_args(argv)
    if args.max_seconds <= 0:
        print('resume_agent: --max-seconds must be positive', file=sys.stderr)
        return 2
    cmd = opencode_command()
    if not cmd:
        log('opencode is not on PATH; exit 1')
        return 1
    if args.dry_run:
        print(f'cwd: {ROOT}')
        print(' '.join(cmd))
        return 0
    if not acquire_lock():
        return 2
    try:
        return run_once(cmd, args.max_seconds)
    finally:
        release_lock()


if __name__ == '__main__':
    raise SystemExit(main())
