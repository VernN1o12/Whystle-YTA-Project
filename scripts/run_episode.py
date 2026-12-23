"""Step 9: the unattended runner. One command from an authored episode to a verified master.

python <skill>/scripts/run_episode.py <slug> [--from STAGE] [--to STAGE] [--allow-paid]
                                      [--max-minutes 240] [--resume]

Stages, in order: preflight, gates, voice, plan, stills, sound, render, master, verify, look-variety,
thumbnail, publish-kit. Preflight always runs, even with --from. --to stops after that stage. --resume
keeps chunk files that already exist and pass the chunk QA. look-variety measures the finished master:
too few distinct pictures marks the run needs_human before the thumbnail and the publish kit.

The runner is idempotent for derived files: voice/plan/stills/sound rewrite their own outputs, the
render stage replaces out/<slug>/chunks/ and the raw cut, and master replaces the final. It never
deletes source episode data or public stems. The only files it removes are stale chunks when
--resume is not used, out/<slug>/chunks/ after verify.py prints "verify OK" (disk hygiene), and its
own lock file. Preflight warns when free disk is below 15 GB and stops below 10 GB.

Writes out/<slug>/status.json after every stage and appends to out/<slug>/run.log. A non-zero exit
stops the run, marks the status needs_human and leaves the partial work in place. Secrets are never
logged: the child scripts read .env themselves.
"""
import json, os, pathlib, shutil, subprocess, sys, time, urllib.request
from datetime import datetime

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8')

SKILL = pathlib.Path(__file__).resolve().parent.parent
STUDIO = SKILL / 'shorts-studio'
if not (STUDIO / 'src' / 'episodes').exists():
    STUDIO = pathlib.Path.cwd()
if not (STUDIO / 'src' / 'episodes').exists():
    raise SystemExit('Run this from the studio folder (the one with src/episodes and package.json).')
SCRIPTS = SKILL / 'scripts'
OUT = STUDIO / 'out'
AUTOMATION = OUT / 'automation'
PY = sys.executable
NPX = 'npx.cmd' if os.name == 'nt' else 'npx'

STAGES = ['preflight', 'gates', 'voice', 'plan', 'stills', 'sound', 'render', 'master', 'verify',
          'look-variety', 'thumbnail', 'publish-kit']
CHUNK = 288
MIN_FREE_GB = 10
WARN_FREE_GB = 15
KOKORO = os.environ.get('KOKORO_CONTAINER', 'kokoro')
KOKORO_URL = os.environ.get('KOKORO_URL', 'http://localhost:7860/tts/voices')
DOCKER_DESKTOP = [
    pathlib.Path(os.environ.get('LOCALAPPDATA', '')) / 'Programs' / 'DockerDesktop' / 'Docker Desktop.exe',
    pathlib.Path(r'C:\Program Files\Docker\Docker\Docker Desktop.exe'),
]


class StageError(Exception):
    pass


class LockError(StageError):
    pass


# ---------------------------------------------------------------- small helpers
def now():
    return datetime.now().astimezone().isoformat(timespec='seconds')


def load_json(p, default=None):
    p = pathlib.Path(p)
    return json.loads(p.read_text(encoding='utf-8-sig')) if p.exists() else default


def save_json(p, data):
    p = pathlib.Path(p)
    tmp = p.with_suffix(p.suffix + '.tmp')
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    tmp.replace(p)


def ep_dir(slug):
    return STUDIO / 'src' / 'episodes' / slug


def out_dir(slug):
    d = OUT / slug
    d.mkdir(parents=True, exist_ok=True)
    return d


def load_episode(slug):
    p = ep_dir(slug) / 'episode.json'
    if not p.exists():
        raise StageError(f'no episode.json at {p}')
    return load_json(p)


def rel(p):
    return pathlib.Path(p).resolve().relative_to(STUDIO).as_posix()


def uses_paid_engine(value):
    """True if any voice/sound engine in the episode data is elevenlabs."""
    if isinstance(value, dict):
        engine = value.get('engine')
        if isinstance(engine, str) and engine.lower() == 'elevenlabs':
            return True
        return any(uses_paid_engine(v) for v in value.values())
    if isinstance(value, list):
        return any(uses_paid_engine(v) for v in value)
    return False


class Run:
    def __init__(self, slug, started):
        self.slug = slug
        self.started = started
        self.od = out_dir(slug)
        self.log_path = self.od / 'run.log'
        self.status_path = self.od / 'status.json'
        self.stages = []
        self.warnings = []
        self.state = 'running'
        self.error = None
        self.stage = None
        self.stage_started = None

    def log(self, msg):
        line = f'[{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}] {msg}'
        print(line, flush=True)
        with open(self.log_path, 'a', encoding='utf-8') as f:
            f.write(line + '\n')

    def status(self, state=None, stage=None, error=None):
        if state is not None:
            self.state = state
        if stage is not None:
            self.stage = stage
        if error is not None:
            self.error = error
        save_json(self.status_path, {
            'slug': self.slug,
            'state': self.state,
            'needs_human': self.state == 'failed',
            'started': self.started,
            'updated': now(),
            'stage': self.stage,
            'stage_started': self.stage_started,
            'error': self.error,
            'warnings': self.warnings,
            'stages': self.stages,
        })


def pid_alive(pid):
    if os.name == 'nt':
        r = subprocess.run(['tasklist', '/FI', f'PID eq {pid}', '/NH'], capture_output=True, text=True)
        return str(pid) in r.stdout
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def acquire_lock(slug):
    AUTOMATION.mkdir(parents=True, exist_ok=True)
    p = AUTOMATION / 'run.lock'
    for _ in range(2):
        try:
            fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                json.dump({'pid': os.getpid(), 'slug': slug, 'started': now()}, f)
            return p
        except FileExistsError:
            try:
                data = load_json(p, {}) or {}
            except Exception:
                data = {}
            pid = data.get('pid')
            if isinstance(pid, int) and pid_alive(pid):
                raise LockError(f'another run is active: pid {pid}, slug {data.get("slug")}')
            p.unlink(missing_ok=True)
    raise LockError('could not acquire out/automation/run.lock')


def release_lock(p):
    try:
        data = load_json(p, {}) or {}
        if data.get('pid') == os.getpid():
            p.unlink(missing_ok=True)
    except Exception:
        pass


def kill_tree(proc):
    if os.name == 'nt':
        subprocess.run(['taskkill', '/F', '/T', '/PID', str(proc.pid)], capture_output=True)
    else:
        proc.kill()


def exec_cmd(run, cmd, timeout_s):
    """Run a command in the studio, stream its output to the log, return (exit, output)."""
    if timeout_s <= 0:
        raise StageError('global time limit reached')
    run.log('$ ' + ' '.join(str(c) for c in cmd))
    t0 = time.monotonic()
    try:
        proc = subprocess.Popen(cmd, cwd=STUDIO, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, encoding='utf-8', errors='replace')
    except FileNotFoundError:
        raise StageError(f'command not found: {cmd[0]}')
    try:
        out, _ = proc.communicate(timeout=timeout_s)
    except subprocess.TimeoutExpired:
        kill_tree(proc)
        out, _ = proc.communicate()
        if out:
            for line in out.splitlines():
                run.log('  ' + line)
        raise StageError(f'timed out after {timeout_s / 60:.0f} min: {cmd[0]}')
    if out:
        for line in out.splitlines():
            run.log('  ' + line)
    run.log(f'exit {proc.returncode} in {time.monotonic() - t0:.1f} s')
    return proc.returncode, out


def run_cmd(run, cmd, timeout_s, what):
    rc, out = exec_cmd(run, cmd, timeout_s)
    if rc != 0:
        tail = '\n'.join(out.strip().splitlines()[-12:])
        raise StageError(f'{what}: exit {rc}' + (f'\n{tail}' if tail else ''))
    return out


def probe_duration(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(path)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def probe_video_duration(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=duration',
                        '-of', 'csv=p=0', str(path)], capture_output=True, text=True)
    try:
        return float(r.stdout.strip().split(',')[0])
    except ValueError:
        return probe_duration(path)


# ---------------------------------------------------------------- preflight
def docker_ok():
    try:
        return subprocess.run(['docker', 'info'], capture_output=True, timeout=20).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def kokoro_healthy():
    try:
        with urllib.request.urlopen(KOKORO_URL, timeout=4) as r:
            return r.status == 200 and bool(json.load(r))
    except Exception:
        return False


def wait_for(fn, seconds, step=3):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if fn():
            return True
        time.sleep(step)
    return fn()


def preflight(run, slug, allow_paid, deadline):
    ep = load_episode(slug)
    if not allow_paid and uses_paid_engine(ep):
        raise StageError('episode data selects the paid elevenlabs engine; rerun with --allow-paid only after owner approval')
    for tool in ('ffmpeg', 'ffprobe', 'node'):
        if not shutil.which(tool):
            raise StageError(f'{tool} is not on PATH')
    free = shutil.disk_usage(STUDIO).free / 2 ** 30
    run.log(f'free disk: {free:.1f} GB')
    if free < WARN_FREE_GB:
        msg = (f'low disk: {free:.1f} GB free (warn below {WARN_FREE_GB} GB, '
               f'hard stop below {MIN_FREE_GB} GB)')
        run.log('warning: ' + msg)
        run.warnings.append(msg)
    if free < MIN_FREE_GB:
        raise StageError(f'only {free:.1f} GB free; need at least {MIN_FREE_GB} GB')

    if not docker_ok():
        exe = next((p for p in DOCKER_DESKTOP if p.exists()), None)
        if not exe:
            raise StageError('Docker is not running and Docker Desktop was not found')
        run.log(f'Docker is not running; starting {exe}')
        subprocess.Popen([str(exe)], cwd=str(exe.parent), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if not wait_for(docker_ok, min(180, max(10, deadline - time.monotonic()))):
            raise StageError('Docker Desktop did not become ready in 180 s')
    run.log('Docker is ready')

    state = subprocess.run(['docker', 'inspect', '-f', '{{.State.Running}}', KOKORO], capture_output=True, text=True)
    if state.returncode != 0:
        raise StageError(f'Kokoro container "{KOKORO}" was not found')
    if state.stdout.strip() != 'true':
        run.log(f'starting Kokoro container {KOKORO}')
        run_cmd(run, ['docker', 'start', KOKORO], min(120, deadline - time.monotonic()), 'docker start kokoro')
    if not wait_for(kokoro_healthy, min(120, max(10, deadline - time.monotonic()))):
        run.log('Kokoro is up but not answering; restarting it once')
        run_cmd(run, ['docker', 'restart', KOKORO], min(120, deadline - time.monotonic()), 'docker restart kokoro')
        if not wait_for(kokoro_healthy, min(120, max(10, deadline - time.monotonic()))):
            raise StageError(f'Kokoro did not answer at {KOKORO_URL}')
    run.log(f'Kokoro is ready at {KOKORO_URL}')


# ---------------------------------------------------------------- stages
def stage_gates(run, slug, deadline):
    run_cmd(run, [PY, str(SCRIPTS / 'shortscheck.py'), slug], deadline - time.monotonic(), 'shortscheck')
    run_cmd(run, [PY, str(SCRIPTS / 'check_episode.py'), slug], deadline - time.monotonic(), 'check_episode')


def stage_voice(run, slug, deadline):
    run_cmd(run, [PY, str(SCRIPTS / 'voice.py'), slug], deadline - time.monotonic(), 'voice')


def stage_plan(run, slug, deadline):
    run_cmd(run, [PY, str(SCRIPTS / 'plan.py'), slug], deadline - time.monotonic(), 'plan')
    run_cmd(run, [PY, str(SCRIPTS / 'check_episode.py'), slug, '--require-timeline'],
            deadline - time.monotonic(), 'check_episode --require-timeline')
    run_cmd(run, [PY, str(SCRIPTS / 'visual_check.py'), slug],
            deadline - time.monotonic(), 'visual_check')


def stage_stills(run, slug, deadline):
    stills = str(SCRIPTS / 'stills.mjs')
    run_cmd(run, ['node', stills, slug, '--scale', '0.5'], deadline - time.monotonic(), 'stills')
    run_cmd(run, ['node', stills, slug, '--guides', '--scale', '0.5'], deadline - time.monotonic(), 'stills --guides')
    run_cmd(run, [PY, str(SCRIPTS / 'board.py'), slug], deadline - time.monotonic(), 'board')
    run_cmd(run, [PY, str(SCRIPTS / 'board.py'), slug, '--guides'], deadline - time.monotonic(), 'board --guides')


def stage_sound(run, slug, deadline):
    run_cmd(run, [PY, str(SCRIPTS / 'sfx.py'), slug], deadline - time.monotonic(), 'sfx')


def frame_stats(img):
    a = np.asarray(img.convert('RGB'), dtype=np.float32) / 255.0
    mx = a.max(axis=2)
    mn = a.min(axis=2)
    luma = a @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    sat = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0.0)
    gx = np.abs(np.diff(luma, axis=1)).mean()
    gy = np.abs(np.diff(luma, axis=0)).mean()
    return dict(luma=float(luma.mean()), std=float(luma.std()), sat=float(sat.mean()),
                edge=float((gx + gy) * 255.0))


def score_frame(path):
    s = frame_stats(Image.open(path))
    # The same gates as qa_frames.py, applied to one sampled frame.
    ok = (0.06 <= s['luma'] <= 0.88 and 0.02 <= s['std'] <= 0.45
          and 0.4 <= s['edge'] <= 40 and 0.05 <= s['sat'] <= 0.95)
    return ok, s


def sample_frame(video, t, dest):
    dest.unlink(missing_ok=True)
    subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-y', '-i', str(video), '-ss', f'{max(0, t):.3f}',
                    '-frames:v', '1', '-update', '1', str(dest)], capture_output=True)
    return dest.exists() and dest.stat().st_size > 0


def qa_video_frame(video, t, dest, what):
    if not sample_frame(video, t, dest):
        raise StageError(f'{what}: could not sample a frame at {t:.2f} s')
    ok, s = score_frame(dest)
    if not ok:
        raise StageError(f'{what}: blank or broken frame at {t:.2f} s '
                         f'(luma {s["luma"]:.2f}, std {s["std"]:.2f}, sat {s["sat"]:.2f}, edge {s["edge"]:.2f})')


def render_chunk(run, slug, comp_id, index, a, b, deadline, resume):
    od = out_dir(slug)
    chunks = od / 'chunks'
    chunks.mkdir(parents=True, exist_ok=True)
    qa = chunks / 'qa'
    qa.mkdir(exist_ok=True)
    dest = chunks / f'chunk{index}.mp4'

    if resume and dest.exists() and dest.stat().st_size > 0:
        try:
            qa_chunk(dest, qa, index, f'chunk {index} (resumed)')
            run.log(f'chunk {index}: kept existing {dest.name}')
            return
        except StageError as e:
            run.log(f'chunk {index}: existing file failed QA, re-rendering ({e})')

    last = None
    for conc in (2, 1):
        cmd = [NPX, 'remotion', 'render', 'src/index.ts', comp_id, rel(dest), f'--frames={a}-{b}',
               f'--concurrency={conc}', '--log=error', '--gl=angle', '--timeout=180000']
        rc, out = exec_cmd(run, cmd, deadline - time.monotonic())
        if rc != 0:
            last = f'render exit {rc} at concurrency {conc}'
            run.log(f'chunk {index}: {last}; retrying at concurrency 1' if conc == 2 else f'chunk {index}: {last}')
            continue
        try:
            qa_chunk(dest, qa, index, f'chunk {index}')
            return
        except StageError as e:
            last = str(e)
            run.log(f'chunk {index}: {last}; retrying at concurrency 1' if conc == 2 else f'chunk {index}: {last}')
    raise StageError(f'chunk {index} failed: {last}')


def qa_chunk(chunk, qa_dir, index, what):
    dur = probe_video_duration(chunk)
    if dur <= 0.05:
        raise StageError(f'{what}: no playable video ({chunk})')
    for label, t in (('start', 0.0), ('middle', dur / 2), ('end', max(0.0, dur - 0.1))):
        qa_video_frame(chunk, t, qa_dir / f'chunk{index}-{label}.png', f'{what} {label}')


def stage_render(run, slug, deadline, resume):
    ep = load_episode(slug)
    if not ep.get('id'):
        raise StageError('episode.json has no "id" (the Remotion composition id)')
    tl_p = ep_dir(slug) / 'timeline.json'
    if not tl_p.exists():
        raise StageError(f'no timeline.json at {tl_p}; run plan.py first')
    tl = load_json(tl_p)
    total = int(tl.get('total') or 0)
    fps = int(tl.get('fps') or 30)
    if total <= 0:
        raise StageError('timeline.total is not a positive frame count')

    od = out_dir(slug)
    chunks = od / 'chunks'
    chunks.mkdir(parents=True, exist_ok=True)
    if not resume:
        for old in chunks.glob('chunk*.mp4'):
            old.unlink(missing_ok=True)

    ranges = [(i, i * CHUNK, min(i * CHUNK + CHUNK - 1, total - 1))
              for i in range((total + CHUNK - 1) // CHUNK)]
    run.log(f'{total} frames at {fps} fps: {len(ranges)} chunk(s) of up to {CHUNK}')
    for i, a, b in ranges:
        render_chunk(run, slug, ep['id'], i, a, b, deadline, resume)

    parts = chunks / 'parts.txt'
    lines = [f"file 'chunk{i}.mp4'" for i in range(len(ranges))]
    parts.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    raw = od / f'{slug}-raw.mp4'
    run_cmd(run, ['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(parts),
                  '-c', 'copy', str(raw)], deadline - time.monotonic(), 'concat chunks')
    dur = probe_video_duration(raw)
    want = total / fps
    if abs(dur - want) > 1.0:
        raise StageError(f'joined raw is {dur:.2f} s, expected {want:.2f} s')
    run.log(f'joined {len(ranges)} chunk(s): {raw.name} ({dur:.2f} s)')

    vote = tl.get('vote')
    if vote:
        a, b = int(vote.get('a', -1)), int(vote.get('b', -1))
        if not (0 <= a < b <= total):
            raise StageError(f'timeline.vote {a}-{b} is outside 0-{total}')
        qa_dir = chunks / 'qa'
        qa_video_frame(raw, a / fps, qa_dir / 'vote-a.png', 'vote card start')
        qa_video_frame(raw, (b - 1) / fps, qa_dir / 'vote-b.png', 'vote card end')
        run.log(f'vote card frames {a} and {b - 1} are present')


def stage_master(run, slug, deadline):
    run_cmd(run, [PY, str(SCRIPTS / 'master.py'), slug, '--skip-render', '--remix'],
            deadline - time.monotonic(), 'master')
    final = out_dir(slug) / f'{slug}-final.mp4'
    run_cmd(run, [PY, str(SCRIPTS / 'qa_frames.py'), str(final)],
            deadline - time.monotonic(), 'qa_frames')


def chunks_size(path):
    total = 0
    for p in pathlib.Path(path).rglob('*'):
        if p.is_file():
            try:
                total += p.stat().st_size
            except OSError:
                pass
    return total


def cleanup_chunks(slug, out_root=None):
    """Delete only out/<slug>/chunks/ after verify OK; returns bytes freed.

    Refuses anything that is not exactly <out>/<slug>/chunks (no symlinks, no other paths).
    """
    root = pathlib.Path(out_root) if out_root is not None else OUT
    od = root / slug
    chunks = od / 'chunks'
    if not chunks.exists():
        return 0
    try:
        chunks.resolve().relative_to(od.resolve())
    except ValueError:
        raise StageError(f'refusing to delete outside out/{slug}: {chunks}')
    if chunks.name != 'chunks' or chunks.is_symlink() or not chunks.is_dir():
        raise StageError(f'refusing to delete unexpected path: {chunks}')
    size = chunks_size(chunks)
    shutil.rmtree(chunks)
    return size


def stage_verify(run, slug, deadline):
    out = run_cmd(run, [PY, str(SCRIPTS / 'verify.py'), slug], deadline - time.monotonic(), 'verify')
    if 'verify OK' not in out:
        raise StageError('verify.py exited 0 but did not print "verify OK"')
    existed = (OUT / slug / 'chunks').exists()
    freed = cleanup_chunks(slug)
    if existed:
        run.log(f'disk hygiene: removed out/{slug}/chunks/ after verify OK '
                f'({freed / 2 ** 20:.1f} MB freed)')


def stage_look_variety(run, slug, deadline):
    final = out_dir(slug) / f'{slug}-final.mp4'
    if not final.exists():
        raise StageError(f'no final master at {final}')
    run_cmd(run, [PY, str(SCRIPTS / 'look_variety.py'), str(final), '--slug', slug],
            deadline - time.monotonic(), 'look_variety')


def stage_thumbnail(run, slug, deadline):
    run_cmd(run, [PY, str(SCRIPTS / 'thumbnail.py'), slug], deadline - time.monotonic(), 'thumbnail')
    dest = out_dir(slug) / 'thumbnail.png'
    if not dest.exists():
        raise StageError(f'thumbnail was not written: {dest}')
    run.log(f'thumbnail: {rel(dest)}')


def stage_publish_kit(run, slug, deadline):
    kit = out_dir(slug) / 'publish.json'
    if not kit.exists():
        raise StageError(f'no publish kit at {kit}; authoring must write it before upload')
    run_cmd(run, [PY, str(SCRIPTS / 'shortscheck.py'), slug, '--publish'],
            deadline - time.monotonic(), 'shortscheck --publish')


# ---------------------------------------------------------------- main
def parse_args(argv):
    if not argv:
        raise SystemExit(__doc__)
    slug = argv[0]
    opts = {'from': 'preflight', 'to': None, 'allow_paid': False, 'max_minutes': 240, 'resume': False}
    i = 1
    while i < len(argv):
        a = argv[i]
        if a in ('--from', '--to', '--max-minutes'):
            if i + 1 >= len(argv):
                raise SystemExit(f'{a} needs a value')
            key = a[2:].replace('-', '_')
            opts[key] = argv[i + 1]
            i += 2
        elif a == '--allow-paid':
            opts['allow_paid'] = True
            i += 1
        elif a == '--resume':
            opts['resume'] = True
            i += 1
        else:
            raise SystemExit(f'unknown argument: {a}')
    for key in ('from', 'to'):
        if opts[key] and opts[key] not in STAGES:
            raise SystemExit(f'--{key} must be one of: {", ".join(STAGES)}')
    opts['max_minutes'] = float(opts['max_minutes'])
    if opts['max_minutes'] <= 0:
        raise SystemExit('--max-minutes must be positive')
    if opts['to'] and STAGES.index(opts['from']) > STAGES.index(opts['to']):
        raise SystemExit('--from is after --to')
    return slug, opts


def main():
    slug, opts = parse_args(sys.argv[1:])
    started = now()
    run = Run(slug, started)
    lock = None
    deadline = time.monotonic() + opts['max_minutes'] * 60
    try:
        lock = acquire_lock(slug)
        run.log('=' * 70)
        run.log(f'run_episode {slug} from={opts["from"]} to={opts["to"] or "end"} '
                f'limit={opts["max_minutes"]:.0f} min resume={opts["resume"]}')
        if opts['allow_paid']:
            run.log('! --allow-paid is set; the current pipeline has no paid path, so this only bypasses the refusal')
        run.status(state='running')
        start_at = STAGES.index(opts['from'])
        stop_at = STAGES.index(opts['to']) if opts['to'] else len(STAGES) - 1
        for i, stage in enumerate(STAGES):
            if i < start_at and stage != 'preflight':
                continue
            if i > stop_at:
                break
            run.stage = stage
            run.stage_started = now()
            run.status()
            run.log(f'--- {stage} ---')
            t0 = time.monotonic()
            try:
                if stage == 'preflight':
                    preflight(run, slug, opts['allow_paid'], deadline)
                elif stage == 'gates':
                    stage_gates(run, slug, deadline)
                elif stage == 'voice':
                    stage_voice(run, slug, deadline)
                elif stage == 'plan':
                    stage_plan(run, slug, deadline)
                elif stage == 'stills':
                    stage_stills(run, slug, deadline)
                elif stage == 'sound':
                    stage_sound(run, slug, deadline)
                elif stage == 'render':
                    stage_render(run, slug, deadline, opts['resume'])
                elif stage == 'master':
                    stage_master(run, slug, deadline)
                elif stage == 'verify':
                    stage_verify(run, slug, deadline)
                elif stage == 'look-variety':
                    stage_look_variety(run, slug, deadline)
                elif stage == 'thumbnail':
                    stage_thumbnail(run, slug, deadline)
                elif stage == 'publish-kit':
                    stage_publish_kit(run, slug, deadline)
            except StageError as e:
                run.stages.append({'name': stage, 'start': run.stage_started, 'end': now(),
                                   'seconds': round(time.monotonic() - t0, 1), 'exit': 1, 'error': str(e)})
                run.status(state='failed', error=str(e))
                run.log(f'FAILED {stage}: {e}')
                return 1
            run.stages.append({'name': stage, 'start': run.stage_started, 'end': now(),
                               'seconds': round(time.monotonic() - t0, 1), 'exit': 0, 'error': None})
            run.status()
        run.status(state='ok', error=None)
        run.log(f'OK {slug}: all requested stages passed')
        return 0
    except LockError as e:
        print(f'! {e}', flush=True)
        return 2
    except StageError as e:
        if run.stage:
            run.status(state='failed', error=str(e))
        print(f'! {e}', flush=True)
        return 1
    except KeyboardInterrupt:
        run.status(state='failed', error='interrupted')
        print('! interrupted', flush=True)
        return 1
    finally:
        if lock:
            release_lock(lock)


if __name__ == '__main__':
    sys.exit(main())
