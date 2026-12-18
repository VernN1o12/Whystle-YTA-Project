"""Step 0c: headless authoring. Turn one queued brief into a gate-passing episode.

python <skill>/scripts/author_episode.py [<slug>] [--attempts 3] [--model MODEL]
                                        [--vision-model MODEL] [--timeout 1800]
                                        [--no-vision] [--strict-storyboard] [--no-publish]
                                        [--dry-run] [--reset-attempts]

The model writes only src/episodes/<slug>/episode.json and shots.json. The harness runs the
deterministic stages itself: voice.py, plan.py, npm run typecheck, shortscheck.py and
check_episode.py --require-timeline. A failed gate is fed back to the model for the next attempt.
At most 3 attempts; after that the queue item becomes needs_human and all partial work stays.

On success it also fixes shotCount in src/episodes/index.ts, renders the storyboard for a numeric
and optional vision review, writes a first-pass out/<slug>/publish.json, and marks the queue item
rendering. Exit codes: 0 authored, 1 needs_human/failed, 2 lock refused, 3 no ready brief.
"""
import argparse
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from datetime import datetime
from string import Template

import next_brief
import run_episode

sys.stdout.reconfigure(encoding='utf-8')

ROOT = pathlib.Path(__file__).resolve().parents[1]
STUDIO = run_episode.STUDIO
SCRIPTS = run_episode.SCRIPTS
OUT = run_episode.OUT
PY = run_episode.PY
MODEL = 'opencode/deepseek-v4.1-flash-free'
VISION_MODEL = 'opencode/nemotron-3.5-super-vl-free'
OPENCODE = shutil.which('opencode.cmd') or shutil.which('opencode')
NPM = shutil.which('npm.cmd') or shutil.which('npm')
MAX_ATTEMPTS = 3
FALLBACK_MODELS = [
    'opencode/nemotron-3.5-lightning-free',
    'opencode/big-pickle',
    'opencode/mimo-v2.6-flash-free',
]

PROTECTED = [
    'scripts',
    'SKILL.md',
    'references',
    'shorts-studio/src/engine',
    'shorts-studio/src/index.ts',
    'shorts-studio/package.json',
    'shorts-studio/package-lock.json',
]

SECRETS = [
    (re.compile(r'(?i)\b(FREESOUND_API_TOKEN|FREESOUND_CLIENT_ID|ELEVENLABS_API_KEY|OPENAI_API_KEY|'
                r'OPENROUTER_API_KEY|FREELMAPI_KEY|API_KEY|TOKEN|SECRET)\s*=\s*[^\s]+'), r'\1=[redacted]'),
    (re.compile(r'sk-[A-Za-z0-9_-]{10,}'), 'sk-[redacted]'),
    (re.compile(r'(?i)\bBearer\s+[A-Za-z0-9._~+/-]+=*'), 'Bearer [redacted]'),
]


def now():
    return datetime.now().astimezone().isoformat(timespec='seconds')


def redact(text):
    text = str(text or '')
    for pat, repl in SECRETS:
        text = pat.sub(repl, text)
    return text


def read_json(path, default=None):
    path = pathlib.Path(path)
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write_json(path, data):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def snapshot(paths):
    """Remember the bytes of the files one pass must not touch."""
    return {pathlib.Path(p): (p.read_bytes() if p.exists() else None) for p in paths}


def restore_snapshot(guard):
    """Put the guarded files back after a pass; return the names that actually changed."""
    changed = []
    for p, data in guard.items():
        if data is None:
            if p.exists():
                p.unlink()
                changed.append(p.name)
        elif not p.exists() or p.read_bytes() != data:
            p.write_bytes(data)
            changed.append(p.name)
    return changed


def ep_dir(slug):
    return STUDIO / 'src' / 'episodes' / slug


def out_dir(slug):
    d = OUT / slug
    d.mkdir(parents=True, exist_ok=True)
    return d


def log(slug, msg):
    line = f'[{now()}] {msg}'
    print(line)
    with (out_dir(slug) / 'authoring.log').open('a', encoding='utf-8') as f:
        f.write(redact(line) + '\n')


def run_capture(cmd, timeout, cwd=STUDIO):
    """Run a command, capture combined output, and kill the process tree on timeout."""
    try:
        proc = subprocess.Popen([str(c) for c in cmd], cwd=str(cwd), stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
    except OSError as e:
        return 127, str(e)
    try:
        out, _ = proc.communicate(timeout=timeout)
        return proc.returncode, out or ''
    except subprocess.TimeoutExpired:
        run_episode.kill_tree(proc)
        try:
            out, _ = proc.communicate(timeout=10)
        except Exception:
            out = ''
        return 124, (out or '') + f'\n[timeout after {timeout}s]'


def kokoro_healthy():
    try:
        with urllib.request.urlopen(run_episode.KOKORO_URL, timeout=4) as r:
            return r.status == 200 and bool(json.load(r))
    except Exception:
        return False


def ensure_kokoro():
    if not run_episode.docker_ok():
        exe = next((p for p in run_episode.DOCKER_DESKTOP if p.exists()), None)
        if not exe:
            raise RuntimeError('Docker is not running and Docker Desktop was not found')
        subprocess.Popen([str(exe)], cwd=str(exe.parent), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if not run_episode.wait_for(run_episode.docker_ok, 180):
            raise RuntimeError('Docker Desktop did not become ready in 180 s')
    state = subprocess.run(['docker', 'inspect', '-f', '{{.State.Running}}', run_episode.KOKORO],
                           capture_output=True, text=True)
    if state.returncode != 0:
        raise RuntimeError(f'Kokoro container "{run_episode.KOKORO}" was not found')
    if state.stdout.strip() != 'true':
        code, out = run_capture(['docker', 'start', run_episode.KOKORO], 120)
        if code != 0:
            raise RuntimeError(f'docker start kokoro failed: {out[-1000:]}')
    if not run_episode.wait_for(kokoro_healthy, 120):
        raise RuntimeError(f'Kokoro did not answer at {run_episode.KOKORO_URL}')


def comp_id_for(slug):
    comp = ''.join(p[:1].upper() + p[1:] for p in re.split(r'[-_]+', slug) if p)
    comp = re.sub(r'[^A-Za-z0-9_]', '', comp)
    if not comp or not re.match(r'[A-Za-z_]', comp):
        comp = 'Ep' + comp
    return comp


def scaffold(slug, title):
    ep = ep_dir(slug)
    if (ep / 'episode.json').exists():
        return read_json(ep / 'episode.json', {}).get('id') or comp_id_for(slug)
    comp = comp_id_for(slug)
    title = re.sub(r'\s+', ' ', (title or slug.replace('-', ' '))).strip()[:80]
    cmd = [PY, str(SCRIPTS / 'new_episode.py'), slug, comp, '--title', title, '--register']
    code, out = run_capture(cmd, 120)
    if code != 0:
        raise RuntimeError(f'new_episode.py failed (exit {code}):\n{out[-2000:]}')
    return comp


def normalize_shots(slug):
    """Clamp clock keys to the shot duration; the model may copy a 5 s template into a 4 s shot."""
    p = ep_dir(slug) / 'shots.json'
    if not p.exists():
        return
    data = read_json(p, {}) or {}
    shots = data.get('shots') or {}
    for shot in shots.values():
        if not isinstance(shot, dict):
            continue
        try:
            dur = float(shot.get('dur'))
        except (TypeError, ValueError):
            dur = 4.0
        if dur <= 0:
            dur = 4.0
        shot['dur'] = dur
        cam = shot.get('cam')
        if isinstance(cam, list):
            for key in cam:
                if isinstance(key, dict) and 't' in key:
                    try:
                        key['t'] = min(max(float(key['t']), 0.0), dur)
                    except (TypeError, ValueError):
                        key['t'] = 0.0
            cam.sort(key=lambda k: k.get('t', 0) if isinstance(k, dict) else 0)
            if cam and isinstance(cam[0], dict):
                cam[0]['t'] = 0.0
        actors = shot.get('actors')
        if isinstance(actors, list):
            names = []
            for actor in actors:
                if not isinstance(actor, dict):
                    continue
                if actor.get('name'):
                    names.append(actor['name'])
                keys = actor.get('keys')
                if isinstance(keys, list):
                    for key in keys:
                        if isinstance(key, dict) and 't' in key:
                            try:
                                key['t'] = min(max(float(key['t']), 0.0), dur)
                            except (TypeError, ValueError):
                                key['t'] = 0.0
                    keys.sort(key=lambda k: k.get('t', 0) if isinstance(k, dict) else 0)
                    if keys and isinstance(keys[0], dict):
                        keys[0]['t'] = 0.0
            dof = shot.get('dof')
            if isinstance(dof, dict) and dof.get('track') and dof['track'] not in names:
                if names:
                    dof['track'] = names[0]
                else:
                    dof.pop('track', None)
    write_json(p, data)


def fix_shot_count(slug, comp_id):
    tl = read_json(ep_dir(slug) / 'timeline.json', {}) or {}
    n = len(tl.get('shots') or [])
    p = STUDIO / 'src' / 'episodes' / 'index.ts'
    src = p.read_text(encoding='utf-8')
    pat = re.compile(r"(id:\s*'" + re.escape(comp_id) + r"',[\s\S]*?shotCount:\s*)\d+")
    new, count = pat.subn(lambda m: m.group(1) + str(n), src, count=1)
    if count != 1:
        raise RuntimeError(f'could not find shotCount for {comp_id} in src/episodes/index.ts')
    p.write_text(new, encoding='utf-8')
    return n


def git_status(paths):
    r = subprocess.run(['git', '-C', str(ROOT), 'status', '--porcelain', '--untracked-files=no', '--', *paths],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    return (r.stdout or '').strip()


def git_restore(paths):
    r = subprocess.run(['git', '-C', str(ROOT), 'checkout', '--', *paths],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()


def check_protected(slug):
    dirty = git_status(PROTECTED)
    if not dirty:
        return
    log(slug, '! the agent changed protected files; restoring them')
    log(slug, '  ' + dirty.replace('\n', '\n  '))
    code, out = git_restore(PROTECTED)
    log(slug, f'  git checkout exit {code}')
    if code != 0:
        raise RuntimeError(f'could not restore protected files: {out[-1000:]}')


def run_check(slug, name, cmd, timeout):
    """Run one deterministic gate and return a report row."""
    t0 = time.monotonic()
    code, out = run_capture(cmd, timeout)
    item = {'name': name, 'exit': code, 'seconds': round(time.monotonic() - t0, 1), 'output': out}
    log(slug, f'  {name}: exit {code} in {item["seconds"]} s')
    if code != 0:
        log(slug, f'  {name} tail: {redact(out[-700:]).replace(chr(10), " | ")}')
    return item


def gate_beats(slug, shots=False):
    name = 'beats-shots' if shots else 'beats'
    cmd = [PY, str(SCRIPTS / 'check_beats.py'), slug]
    if shots:
        cmd.append('--shots')
    return run_check(slug, name, cmd, 120)


def gate_script(slug):
    """After Pass A: the beat sheet is valid, then voice and the planned timeline."""
    return [
        run_check(slug, 'voice', [PY, str(SCRIPTS / 'voice.py'), slug], 900),
        run_check(slug, 'plan', [PY, str(SCRIPTS / 'plan.py'), slug], 180),
    ]


def gate_shots(slug):
    """After Pass B: compile the glue, then the static visual contract."""
    return [
        run_check(slug, 'typecheck', [NPM, 'run', 'typecheck'], 300),
        run_check(slug, 'shortscheck', [PY, str(SCRIPTS / 'shortscheck.py'), slug], 120),
        run_check(slug, 'check_episode', [PY, str(SCRIPTS / 'check_episode.py'), slug, '--require-timeline'], 120),
        run_check(slug, 'visual', [PY, str(SCRIPTS / 'visual_check.py'), slug], 120),
    ]


def failing(report):
    return [r for r in report if r.get('exit') != 0]


# A failure here can be fixed in Pass A. Anything else (typecheck, visual, beats-shots) is Pass B's job.
SCRIPT_GATES = {'beats', 'voice', 'plan', 'shortscheck', 'check_episode'}


def needs_pass_a(report):
    for r in failing(report):
        name = r.get('name')
        if name in SCRIPT_GATES:
            return True
        if name == 'beats-shots' and 'not in timeline.shots' in str(r.get('output') or ''):
            return True
    return False


def report_for_prompt(report):
    parts = []
    for r in failing(report):
        body = redact(r.get('output') or '')[-3500:]
        parts.append(f"### {r['name']} (exit {r['exit']})\n{body}")
    text = '\n\n'.join(parts)
    return text[-9000:]


def claims_report(ep):
    claims = []
    for f in ep.get('science') or []:
        if not isinstance(f, dict):
            continue
        status = str(f.get('status') or '').strip().lower()
        source = str(f.get('source') or '').strip()
        needs = (not status.startswith(('verified', 'arithmetic', 'supported'))
                 or not source
                 or bool(re.search(r'\b(unknown|tbd|placeholder|n/a|none)\b', source, re.I)))
        claims.append({'claim': str(f.get('claim') or ''), 'source': source,
                       'status': status, 'needs_review': needs})
    return claims


SET_TABLE = '''| set | light | what it is |
|---|---|---|
| studio | studio | warm plaster room: tall window, plank floor, desk, shelf, rug |
| void | void | dark stage with the yellow and blue orbs |
| stillroom | still | frozen study: tall window and hard warm shaft, desk with a mug mid-fall, stopped clock. phase 0 = room as it was, 1 = the light dies, 2 = the photon streak, 3 = a single spark in the dark |
| habitat | habitat | Mars habitat interior: deck, O2 dial, suit bay, table, hatch |
| mars_surface | mars | Mars exterior |
| greenhouse | greenhouse | Mars greenhouse |
| schematic | schematic | flat diagram space |
Do not use scan or scan2; they are diagnostic sets.'''

SHOT_SHAPE = '''    {
      "S1": {
        "set": "studio",
        "light": "studio",
        "dur": 3.2,
        "cam": [
          {"t": 0, "pos": [0.40, 1.55, 3.40], "look": [-0.50, 1.25, 0.20], "fov": 38, "ease": "out"},
          {"t": 3.2, "pos": [0.36, 1.53, 3.05], "look": [-0.50, 1.26, 0.20], "fov": 36, "ease": "out"}
        ],
        "actors": [
          {"name": "mara", "cast": "mara", "x": -0.50, "y": 0, "z": 0.20, "mode": "stand",
           "expr": "neutral", "headTilt": 0,
           "keys": [{"t": 0, "expr": "neutral", "headTilt": 0, "look": 0},
                    {"t": 3.2, "expr": "smile", "headTilt": 1, "look": 0}]}
        ],
        "dof": {"track": "mara", "cInf": 10}
      }
    }'''

VISUAL_RULES = Template('''- At least 30 percent of the shot ids are inserts (framing "insert").
- Use at least $looks distinct (set, phase, insert-or-actor) looks and put at most 55 percent of shot ids in
  any one (set, phase, insert-or-actor) bucket. Visit different parts of the set: window, desk, poster, floor.
- Use at least $devices staging devices: a second set or phase, an insert, a full-screen light or black frame,
  an FX kind, a hand prop, a camera crane or truck, an explainer card.
- $body_rule
- Every number in the script gets a proof in its beat: an insert, a light card, an explainer card or a diagram.
- Cards sit on inserts, never over a face. The panel is in the top third; the caption band at y 0.7 stays clear.
- Do not repeat the same set, framing and subject in two adjacent beats.''')

PROMPT_A = Template('''You are authoring the script and beat sheet for one episode of the Whystle Animations YouTube
Shorts channel. Work in shorts-studio. The scaffold for this episode already exists at src/episodes/$slug/ and is
registered.

Read these first with your file tools:
- ../SKILL.md sections 0-4
- ../references/story.md
- ../references/data-contract.md
- ../references/shot-kit.md
- src/episodes/stop-time/episode.json
- src/engine/toon/types.ts

stop-time is the visual benchmark, not a script to copy. Study how its episode data pairs every spoken beat
with a different picture: one rich room, twenty shots, ten of them with no actor at all, cameras that visit the
window, the desk, the light and the poster. Your beat sheet has to promise that variety before a camera is placed.

This pass writes exactly two files:
- src/episodes/$slug/episode.json
- src/episodes/$slug/beats.json
A second pass writes shots.json from your beat sheet. Do not write shots.json in this pass.

Do not edit any other file. Do not edit scripts, gates, engine, package.json, src/episodes/index.ts, or any
existing episode. Do not read .env. Do not run shell commands, voice.py, plan.py, npm, or the gates; the harness
runs them and sends you exact errors.

Brief:
$brief

Preset: $preset ($sec_lo-$sec_hi s, $word_lo-$word_hi words, $shot_lo-$shot_hi shots, $beats beats).
CompId: $comp_id

Hard requirements:
1. script: $beats beats and $word_lo-$word_hi words total. The first sentence is a hook of at most 12 words,
   starts on the subject, and has no greeting. The last line echoes the first line or image. Spell out numbers
   in the spoken text ("three point eight", not "3.8").
2. science: every number or factual claim is an object with claim, working, source, status. status must start
   with verified, arithmetic, hypothetical or supported. Use real named sources (NASA, ESA, Nature, etc.). If
   you are not sure, use status "hypothetical" and say what is uncertain in working. Never invent a source.
3. cast: ["mara"].
4. shots: $shot_lo-$shot_hi entries, ids S1..Sn, each with size, set, key, note. size is close, medium or wide.
5. edit: the first entry is {"shot":"S1","at":"f:0"}. Every later entry uses an absolute seconds cue, for
   example {"shot":"S2","at":"s:3.2"}. Never use +N or word cues. Cues must increase. Aim for about
   $frames frames ($target_s s) in total. The last edit shot is S1 again so the Short loops.
6. sound: copy the "clips" and "levels" objects from ../references/sound-template.json. Write sound.events
   yourself as ["f:0", "<clip>", <vol>] followed by ["s:3.0", "<clip>", <vol>] absolute seconds cues that fit
   your edit. sound.music is {"clip": "music"}. Do not add clips.
7. short: keep preset "$preset". Fill title, search_phrase (3-6 lowercase words), wardrobe, hook, loop.
   pattern is "$pattern". For choice and choice-long also fill vote and the A-D card letters exactly as
   references/data-contract.md describes.
8. title: two short uppercase lines for the thumbnail.
9. captions: on true, maxWords 2, accent 3-4 words that appear in the script, size 104, y 0.7.
10. cards: at least $cards explainer card(s), maximum $card_hi. Put every card on an insert, never over a face.
    Shape: {"at": "S5", "dur": 2.6, "kind": "number", "title": "THE MOON DRIFTS",
            "value": "3.8", "unit": "cm", "note": "every year, farther from Earth"}
    kind is number, versus, ruler or timeline. versus uses left/right {"label": "...", "value": "..."}.
    ruler and timeline use ticks [{"at": 0, "label": "..."}, ...] and valueAt 0-1. Keep value and unit
    separate; never put "3.8 cm" in value. A card is a proof, not a substitute for a new picture.
11. beats.json: one row per script beat, in the same order, under {"beats": [...]}:
    {
      "beat": "1 HOOK",
      "caption": "the exact script text of the beat",
      "see": "the picture: who or what is on screen and what changes",
      "shots": ["S1", "S2"],
      "set": "studio",
      "phase": 0,
      "framing": "medium",
      "action": "Mara turns from the window to the desk",
      "device": "insert + number card",
      "proof": "number card 3.8 cm on S5"
    }
    - One row per script beat, same order and count. "beat" and "caption" copy script[i] exactly.
    - "see" is a picture, not a summary, and must differ from the previous row's picture. "Mara talks" is not
      a picture. Name the place, the object and what changes.
    - "shots" lists every shot id that carries the beat. Every id in episode.shots must appear exactly once
      across the whole sheet; no orphan shots.
    - "set" is one of the offered sets. "phase" is optional and only stillroom uses it (0-3).
    - "framing" is close, medium, wide or insert. An insert has no actor in shots.json.
    - "action" is what moves or changes on screen. "device" names the prop, FX, card, light or insert.
    - "proof" is non-empty for every beat. For every number it must name the insert or card and the shot
      that shows it.
12. Keep the scaffold's id, slug, format, fps, lead, tail and voice. Do not add fields the engine does not know.
13. No brands, real people, gore, medical claims or engagement bait. No "subscribe".
14. Do not render video, do not write out/<slug>/publish.json, and do not run the gates; the harness does that.

Plan the film before you write the sheet:
$visual_rules

Sets and lights (use only these pairs):
$set_table

Previous attempt errors:
$previous

When done, print exactly: AUTHORED $slug
''')

PROMPT_B = Template('''You are the visual director for one episode of the Whystle Animations YouTube Shorts channel.
Work in shorts-studio. The script, shot list, edit and beat sheet are already written for src/episodes/$slug/.

Preset: $preset ($shot_lo-$shot_hi shots, $frames frames). The edit and beat sheet already fix the cut.

Read these first with your file tools:
- ../references/shot-kit.md
- ../references/data-contract.md
- ../references/visual-style.md
- ../references/character.md
- src/episodes/$slug/episode.json
- src/episodes/$slug/beats.json
- src/episodes/$slug/timeline.json
- src/episodes/stop-time/shots.json
- src/engine/toon/types.ts

This pass writes only src/episodes/$slug/shots.json. Do not edit episode.json, beats.json, the edit or any other
file. The beat sheet is the plan: for every row, its "shots" list names the shot ids that must realize "see",
"set", "phase", "framing", "action", "device" and "proof". Put those pictures on screen; do not invent a
different story.

timeline.json lists every shot used by the edit with "len" in frames. Set the shot's "dur" to len / fps (fps is
in timeline.json); the gate rejects a clock more than 0.2 s off. Do not change shot ids, set, phase or framing:
beats.json already fixed them, and shots.json must match.

Hard requirements:
1. shots.json: one entry for every shot id in episode.shots, keyed by id. Use this shape:
$shot_shape
   A shot with no actor uses "actors": [] and a fixed focus, for example "dof": {"focus": 1.80, "cInf": 6}.
   An insert is an actor-free close view of an object, a full-screen light or black frame, a diagram, or a
   room detail.
   stillroom shots may set "phase": 0, 1, 2 or 3, matching beats.json.
   Copy the coordinate and framing scale from stop-time/shots.json; its cameras sit inside the room, not on
   one axis in front of the actor.
   expr is one of: neutral, stern, grin, laugh, whistle, nervous, shock, relief, relief_open, dazed, pained,
   smile, smile_closed, lick. mode is stand, stroll, march, sit or fall. prop is one of: keys, wrench,
   clipboard, seal, spyglass, paper (or omit it).
2. Cards and captions are DOM overlays; do not try to draw them in the 3D set. A card on S5 needs S5 to be an
   insert that holds the object long enough to read.
3. Do not repeat the same camera position, actor pose and phase in two adjacent shots.

The staged film must hit these targets:
$visual_rules

Acting and camera:
- The first actor key is at t: 0; the last is at or before dur. A key after dur leaves the actor frozen.
- Give the actor something to do in every actor shot: a head turn to the object, a weight shift, a stroll
  entrance, a prop hand. A static stand with one expression is a slide.
- stroll and march need x or z to change across the shot. sit and fall hold a pose.
- Camera keys are seconds. The first key is t: 0; the last is t: dur. Use fov 30-50. Keep the look point on
  the subject, not the floor. A move needs a reason: the actor walks, the light changes, a card arrives.
- Change size, angle or subject between adjacent shots.

Sets and lights (use only these pairs):
$set_table

Previous attempt errors:
$previous

When done, print exactly: AUTHORED $slug
''')


# The gate values live in check_episode.py PRESETS. This copy only shapes the prompt, so it repeats the
# ranges on purpose; if a range changes there, change it here too.
PRESET_SPECS = {
    'snap': {'seconds': (24, 35), 'words': (62, 90), 'shots': (8, 12), 'beats': '3-5'},
    'twist': {'seconds': (46, 78), 'words': (115, 148), 'shots': (12, 20), 'beats': '5-7'},
    'choice': {'seconds': (46, 59), 'words': (115, 155), 'shots': (12, 24), 'beats': '5-7'},
    'choice-long': {'seconds': (75, 150), 'words': (190, 260), 'shots': (24, 36), 'beats': '8-10'},
}

# Mirrors the hard rules in visual_check.py. Kept here only to shape the prompt; the gate is authoritative.
BODY_RULE = ('At least one actor shot shows a body action: mode "stroll" or "march" with a different x or z '
             'between keys, or mode "sit" or "fall". Changing only expr does not count.')
BODY_RULE_PCT = ('At least 15 percent of actor shots show a body action: mode "stroll" or "march" with a '
                 'different x or z between keys, or mode "sit" or "fall". Changing only expr does not count.')
VISUAL_TARGETS = {
    'snap': {'looks': 3, 'cards': 1, 'card_hi': 2, 'devices': 4, 'body': BODY_RULE},
    'twist': {'looks': 5, 'cards': 2, 'card_hi': 3, 'devices': 5, 'body': BODY_RULE_PCT},
    'choice': {'looks': 5, 'cards': 2, 'card_hi': 3, 'devices': 5, 'body': BODY_RULE_PCT},
    'choice-long': {'looks': 6, 'cards': 3, 'card_hi': 4, 'devices': 6, 'body': BODY_RULE_PCT},
}


def preset_spec(item):
    preset = str(item.get('preset') or 'snap')
    spec = PRESET_SPECS.get(preset)
    if not spec:
        raise SystemExit(f'{item.get("slug")}: queue preset {preset!r} is not one of '
                         f'{", ".join(PRESET_SPECS)}')
    return preset, spec


def set_preset(slug, preset):
    """The scaffold defaults to snap; write the queue's preset before the model reads the file."""
    p = ep_dir(slug) / 'episode.json'
    ep = read_json(p, {}) or {}
    short = ep.setdefault('short', {})
    if not isinstance(short, dict):
        short = ep['short'] = {}
    short['preset'] = preset
    if preset in ('choice', 'choice-long'):
        short['pattern'] = preset
    write_json(p, ep)


def prompt_values(slug, item, comp_id, previous):
    brief = json.dumps(item.get('brief') or {}, indent=2, ensure_ascii=False)
    prev = previous.strip() if previous else 'None. This is the first attempt.'
    preset, spec = preset_spec(item)
    sec_lo, sec_hi = spec['seconds']
    word_lo, word_hi = spec['words']
    shot_lo, shot_hi = spec['shots']
    target_s = round((sec_lo + sec_hi) / 2, 1)
    pattern = preset if preset in ('choice', 'choice-long') else 'twist'
    visual = VISUAL_TARGETS[preset]
    rules = VISUAL_RULES.substitute(looks=visual['looks'], devices=visual['devices'],
                                    body_rule=visual['body'])
    return dict(
        slug=slug, brief=brief, comp_id=comp_id, previous=prev,
        preset=preset, pattern=pattern,
        sec_lo=sec_lo, sec_hi=sec_hi, word_lo=word_lo, word_hi=word_hi,
        shot_lo=shot_lo, shot_hi=shot_hi, beats=spec['beats'],
        looks=visual['looks'], cards=visual['cards'], card_hi=visual['card_hi'],
        devices=visual['devices'], body_rule=visual['body'],
        frames=int(target_s * 30), target_s=target_s,
        visual_rules=rules, set_table=SET_TABLE, shot_shape=SHOT_SHAPE)


def build_prompt_a(slug, item, comp_id, attempt, previous):
    """Pass A: the script, science, shot list, edit, overlays and beat sheet."""
    return PROMPT_A.substitute(**prompt_values(slug, item, comp_id, previous))


def build_prompt_b(slug, item, comp_id, attempt, previous):
    """Pass B: shots.json from the beat sheet and the planned timeline."""
    return PROMPT_B.substitute(**prompt_values(slug, item, comp_id, previous))


def model_chain(primary):
    chain = []
    for model in [primary, *FALLBACK_MODELS]:
        if model and model not in chain:
            chain.append(model)
    return chain


def model_tag(model):
    return re.sub(r'[^A-Za-z0-9]+', '-', str(model).split('/')[-1]).strip('-').lower() or 'model'


def run_agent(slug, prompt, attempt, model, timeout, pass_name):
    if not OPENCODE:
        raise RuntimeError('opencode is not on PATH')
    prompt_path = out_dir(slug) / f'authoring-prompt-attempt{attempt}{pass_name}.md'
    prompt_path.write_text(prompt, encoding='utf-8')
    log_path = out_dir(slug) / f'authoring-attempt{attempt}{pass_name}-{model_tag(model)}.jsonl'
    cmd = [OPENCODE, 'run', '--model', model, '--auto', '--format', 'json', '--archived',
           '--title', f'author {slug} attempt {attempt}{pass_name}', '--file', str(prompt_path),
           'Follow the attached authoring prompt exactly. Work in shorts-studio.']
    log(slug, f'  opencode pass {pass_name} attempt {attempt} with {model} (timeout {timeout} s)')
    code, out = run_capture(cmd, timeout)
    log_path.write_text(redact(out), encoding='utf-8')
    log(slug, f'  opencode pass {pass_name} exit {code}; log {log_path.name}')
    return code, out


def run_pass_chain(slug, pass_name, build, attempt, previous, args):
    """Run one bounded pass, falling back through the model chain on a crash.

    build(previous_text) returns the prompt, so the retry can carry the partial-output warning.
    """
    model_used = None
    code, out = 1, ''
    attempt_previous = previous
    for index, model in enumerate(model_chain(args.model)):
        if index:
            log(slug, f'  pass {pass_name}: previous model stopped early; trying {model}')
        code, out = run_agent(slug, build(attempt_previous), attempt, model, args.timeout, pass_name)
        if code == 0:
            model_used = model
            break
        attempt_previous = (
            f'The previous model stopped early (exit {code}), so the files for this pass may be '
            f'partially written. Read them and rewrite this pass completely.\n'
            + redact(out)[-1200:])
    return code, out, model_used


def run_storyboard(slug, comp_id, args):
    result = {'numeric_ok': False, 'vision': 'skipped', 'bad': []}
    log(slug, 'storyboard: rendering stills')
    code, out = run_capture(['node', str(SCRIPTS / 'stills.mjs'), slug, '--scale', '0.5'], 300)
    if code != 0:
        result['error'] = f'stills.mjs exit {code}: {out[-1200:]}'
        return result
    code, out = run_capture([PY, str(SCRIPTS / 'board.py'), slug], 120)
    if code != 0:
        result['error'] = f'board.py exit {code}: {out[-1200:]}'
        return result
    board = out_dir(slug) / 'board'
    stills = sorted(board.glob('*.png'))
    if not stills:
        result['error'] = 'no board stills were written'
        return result
    for p in stills:
        try:
            ok, stats = run_episode.score_frame(p)
        except Exception as e:
            result['bad'].append({'file': p.name, 'error': str(e)})
            continue
        if not ok:
            result['bad'].append({'file': p.name,
                                  **{k: round(float(v), 3) for k, v in stats.items()}})
    result['numeric_ok'] = not result['bad']
    if not result['numeric_ok']:
        return result
    if args.no_vision:
        result['owner_review'] = True
        return result
    jpg = out_dir(slug) / 'storyboard.jpg'
    if not jpg.exists():
        result['vision'] = 'unavailable'
        result['vision_error'] = 'storyboard.jpg missing'
        result['owner_review'] = True
        return result
    prompt = storyboard_checklist(slug)
    cmd = [OPENCODE, 'run', '--model', args.vision_model, '--auto', '--format', 'json', '--archived',
           '--title', f'storyboard {slug}', '--file', f'out/{slug}/storyboard.jpg', prompt]
    log(slug, 'storyboard: vision review')
    code, out = run_capture(cmd, 240)
    (out_dir(slug) / 'storyboard-review.log').write_text(redact(out), encoding='utf-8')
    verdict = 'unavailable'
    for line in out.splitlines():
        try:
            ev = json.loads(line)
        except Exception:
            continue
        if ev.get('type') == 'text':
            text = str((ev.get('part') or {}).get('text') or '')
            m = re.search(r'VERDICT:\s*(OK|ISSUES)', text, re.I)
            if m:
                verdict = m.group(1).upper()
    result['vision'] = verdict
    result['vision_exit'] = code
    if verdict == 'unavailable' or code != 0:
        result['owner_review'] = True
    return result


def storyboard_checklist(slug):
    """The vision review asks for six concrete checks plus the beat sheet's expected pictures."""
    beats = read_json(ep_dir(slug) / 'beats.json', {}) or {}
    lines = []
    for i, row in enumerate(beats.get('beats') or [], 1):
        if not isinstance(row, dict):
            continue
        lines.append(f'{i}. {row.get("beat", "")} [{row.get("set", "")}/{row.get("framing", "")}]: '
                     f'{row.get("see", "")}')
    expected = '\n'.join(lines)[-3000:]
    return (
        'Review this storyboard contact sheet for a vertical YouTube Short. Check all six:\n'
        '1. Every frame is a readable picture; no blank, black or near-identical frames.\n'
        '2. In actor shots Mara is visible; no face or key object sits under the Shorts UI or in the caption band.\n'
        '3. The picture changes with the narration; consecutive frames are not the same set, framing and subject.\n'
        '4. Every number has a readable card or insert in its beat.\n'
        '5. Cards sit on inserts, not faces, and their text is legible at phone size.\n'
        '6. The first and last frames echo each other without being a freeze-frame copy.\n'
        + (f'Expected pictures, in order:\n{expected}\n' if expected else '')
        + 'Return exactly two lines: "VERDICT: OK" or "VERDICT: ISSUES", then one short reason.'
    )


EMOJI_BY_TOPIC = [
    ('moon', '🌙'), ('space', '🌌'), ('star', '✨'), ('rain', '🌧️'), ('cold', '❄️'),
    ('ice', '🧊'), ('sun', '☀️'), ('venus', '🪐'), ('planet', '🪐'), ('glass', '✨'),
]
STOP = {'the', 'a', 'an', 'and', 'or', 'of', 'to', 'in', 'on', 'at', 'for', 'with', 'is', 'are',
        'was', 'were', 'it', 'its', 'this', 'that', 'from', 'by', 'as', 'be', 'you', 'your'}


def title_words(text):
    return [w for w in re.sub(r"[^A-Za-z0-9' -]", ' ', str(text or '')).split() if w]


def pick_emoji(text):
    low = str(text or '').lower()
    for key, emoji in EMOJI_BY_TOPIC:
        if key in low:
            return emoji
    return '✨'


def fit_titles(base):
    ws = title_words(base)
    if not ws:
        ws = ['Science', 'Story']
    if len(ws) > 9:
        ws = ws[:9]
    while len(ws) < 5:
        ws.append('Explained')
    v1 = ' '.join(ws)
    v2 = ' '.join(ws + ['Explained'])
    v3 = ' '.join(['Why'] + ws)
    return [v1, v2, v3]


def trim_tag(tag, lo=3, hi=6):
    ws = str(tag).lower().split()
    if len(ws) > hi:
        ws = ws[:hi]
    return ' '.join(ws)


def publish_kit(slug):
    ep = read_json(ep_dir(slug) / 'episode.json', {}) or {}
    short = ep.get('short') or {}
    base = short.get('title') or ep.get('topic') or slug.replace('-', ' ')
    bodies = fit_titles(base)
    emoji = pick_emoji(' '.join([base, str(short.get('hook') or '')]))
    titles = []
    for i, body in enumerate(bodies):
        titles.append({'text': f'{body} {emoji}', 'recommended': i == 0})

    phrase = str(short.get('search_phrase') or '').strip().lower()
    if not 3 <= len(phrase.split()) <= 6:
        ws = [w.lower() for w in title_words(base) if w.lower() not in STOP and len(w) > 2]
        ws = ws[:4]
        while len(ws) < 3:
            ws.append(['science', 'facts', 'shorts'][len(ws) % 3])
        phrase = ' '.join(ws[:6])

    key = [w.lower() for w in title_words(base) if w.lower() not in STOP and len(w) > 2]
    key = list(dict.fromkeys(key)) or ['science']
    kw = key[0]
    candidates = [
        phrase,
        trim_tag(f'{phrase} explained'),
        trim_tag(f'why {phrase}'),
        trim_tag(f'{kw} science facts'),
        trim_tag(f'how {kw} works'),
        trim_tag(f'{kw} explained simply'),
        trim_tag(f'{kw} shorts'),
        'space facts shorts',
        'science shorts',
        'astronomy facts',
        'science explained',
        'shorts feed',
    ]
    tags = []
    for tag in candidates:
        tag = ' '.join(tag.split())
        if tag and tag not in tags:
            tags.append(tag)
    tags = tags[:12]
    while len(tags) < 8:
        tags.append(['space science', 'science facts', 'astronomy shorts'][len(tags) % 3])

    hashtags = [re.sub(r'[^a-z0-9]', '', w.lower()) for w in key[:2]]
    hashtags = [h for h in hashtags if h]
    while len(hashtags) < 2:
        hashtags.append('science')
    line3 = f'#shorts #{hashtags[0]} #{hashtags[1]}'
    hook = str(short.get('hook') or short.get('loop') or 'Mara follows the science behind this Short.').strip()
    if not hook.endswith(('.', '!', '?')):
        hook += '.'
    description = f'{bodies[0]}.\n{hook}\n{line3}'

    kit = {
        'search_phrase': phrase,
        'thumbnail_text': bodies[0].upper()[:24],
        'titles': titles,
        'description': description,
        'tags': tags,
        'pinned_comment': f'{hook} What would you want to see next?',
        'upload_plan': 'Upload as a Short with the recommended title, pin the comment, and check retention at 24 hours.',
    }
    path = out_dir(slug) / 'publish.json'
    write_json(path, kit)
    code, out = run_capture([PY, str(SCRIPTS / 'shortscheck.py'), slug, '--publish'], 120)
    return {'ok': code == 0, 'exit': code, 'output': out, 'path': str(path), 'kit': kit}


def write_record(slug, **fields):
    path = out_dir(slug) / 'authoring.json'
    data = read_json(path, {}) or {}
    data.update(fields)
    data['slug'] = slug
    data['updated'] = now()
    write_json(path, data)


def main(argv=None):
    ap = argparse.ArgumentParser(description='Author one queued brief headlessly.')
    ap.add_argument('slug', nargs='?', help='queue slug; omit to pick the next ready brief')
    ap.add_argument('--attempts', type=int, default=MAX_ATTEMPTS, help='total attempt cap (max 3)')
    ap.add_argument('--model', default=MODEL, help='text model')
    ap.add_argument('--vision-model', default=VISION_MODEL, help='storyboard review model')
    ap.add_argument('--timeout', type=int, default=1800, help='seconds per opencode attempt')
    ap.add_argument('--no-vision', action='store_true', help='skip the vision storyboard review')
    ap.add_argument('--strict-storyboard', action='store_true', help='stop when the vision review says ISSUES')
    ap.add_argument('--no-publish', action='store_true', help='do not write a first-pass publish kit')
    ap.add_argument('--dry-run', action='store_true', help='scaffold and write the first prompt, then stop')
    ap.add_argument('--reset-attempts', action='store_true', help='reset the queue attempt counter')
    args = ap.parse_args(argv)

    if not OPENCODE:
        raise SystemExit('opencode is not on PATH')
    if not NPM:
        raise SystemExit('npm is not on PATH')
    max_attempts = min(max(1, args.attempts), MAX_ATTEMPTS)

    data = next_brief.load_queue()
    if args.slug:
        item = next_brief.find_item(data, args.slug)
        if not item:
            raise SystemExit(f'no queue item with slug {args.slug!r}')
        if item.get('status') in ('rendering', 'rendered', 'uploaded'):
            raise SystemExit(f'{args.slug} is already {item["status"]}; use a new brief')
        if args.reset_attempts:
            item['attempts'] = 0
            item['last_error'] = ''
        item['status'] = 'authoring'
        if not args.dry_run:
            next_brief.save_queue(data)
    else:
        item = next_brief.pick_next(data)
        if not item:
            print('no ready briefs', file=sys.stderr)
            return 3
        item['status'] = 'authoring'
        item['attempts'] = 0
        item['last_error'] = ''
        if not args.dry_run:
            next_brief.save_queue(data)

    slug = item['slug']
    start = int(item.get('attempts') or 0) + 1
    if start > max_attempts:
        raise SystemExit(f'{slug}: {item.get("attempts")} attempt(s) already used; '
                         f'use --reset-attempts to try again')

    lock = None
    try:
        try:
            lock = run_episode.acquire_lock(slug)
        except run_episode.LockError as e:
            print(f'! {e}', file=sys.stderr)
            return 2

        title = str((item.get('brief') or {}).get('hook') or slug.replace('-', ' '))
        try:
            comp_id = scaffold(slug, title)
            preset, _ = preset_spec(item)
            set_preset(slug, preset)
        except Exception as e:
            log(slug, f'! scaffold failed: {e}')
            next_brief.update_item(slug, status='needs_human', last_error=redact(str(e))[:2000])
            return 1

        dirty = git_status(PROTECTED)
        if dirty:
            msg = 'protected files are already modified; commit or stash before authoring:\n' + dirty
            log(slug, '! ' + msg)
            return 1

        if args.dry_run:
            for pass_name, prompt in (
                    ('a', build_prompt_a(slug, item, comp_id, start, '')),
                    ('b', build_prompt_b(slug, item, comp_id, start, ''))):
                path = out_dir(slug) / f'authoring-prompt-attempt{start}{pass_name}.md'
                path.write_text(prompt, encoding='utf-8')
                log(slug, f'dry run: wrote {path}')
            return 0

        try:
            ensure_kokoro()
        except Exception as e:
            log(slug, f'! Kokoro preflight failed: {e}')
            next_brief.update_item(slug, status='needs_human', last_error=redact(str(e))[:2000])
            return 1

        previous = ''
        record = read_json(out_dir(slug) / 'authoring.json', {}) or {}
        if record.get('last_report'):
            previous = str(record['last_report'])[-9000:]
        log(slug, f'authoring {slug} with {args.model}; two passes, attempts {start}-{max_attempts}')

        episode_path = ep_dir(slug) / 'episode.json'
        beats_path = ep_dir(slug) / 'beats.json'
        shots_path = ep_dir(slug) / 'shots.json'

        def save_failure(report, previous_text, attempt_no, model):
            gates = [{'name': r['name'], 'exit': r['exit'], 'seconds': r['seconds'],
                      'output': redact(r.get('output') or '')[-2000:]} for r in report]
            write_record(slug, state='authoring', attempts=attempt_no, comp_id=comp_id,
                         model=model or args.model, gates=gates, last_report=previous_text)
            next_brief.update_item(slug, status='authoring', attempts=attempt_no,
                                   last_error=previous_text[-2000:])

        previous_a = previous
        previous_b = ''
        last_report = previous_a
        stage = 'a'
        attempt = start

        while attempt <= max_attempts:
            next_brief.update_item(slug, status='authoring', attempts=attempt, last_error='')

            if stage == 'a':
                log(slug, f'--- attempt {attempt}/{max_attempts} pass A: script + beat sheet ---')
                guard = snapshot([shots_path])
                code, out, model_used = run_pass_chain(
                    slug, 'a',
                    lambda prev: build_prompt_a(slug, item, comp_id, attempt, prev),
                    attempt, previous_a, args)
                restored = restore_snapshot(guard)
                if restored:
                    log(slug, f'  pass A changed {", ".join(restored)}; restored')
                if code != 0:
                    report = [{'name': 'opencode-a', 'exit': code, 'seconds': 0, 'output': out}]
                else:
                    check_protected(slug)
                    report = [gate_beats(slug)]
                    if not failing(report):
                        report += gate_script(slug)
                failures = failing(report)
                if failures:
                    previous_a = report_for_prompt(report)
                    last_report = previous_a
                    save_failure(report, previous_a, attempt, model_used)
                    log(slug, f'  attempt {attempt} pass A failed: '
                              f'{", ".join(r["name"] for r in failures)}')
                    attempt += 1
                    stage = 'a'
                    continue
                previous_b = ''
                stage = 'b'

            log(slug, f'--- attempt {attempt}/{max_attempts} pass B: shots ---')
            guard = snapshot([episode_path, beats_path])
            code, out, model_used = run_pass_chain(
                slug, 'b',
                lambda prev: build_prompt_b(slug, item, comp_id, attempt, prev),
                attempt, previous_b, args)
            restored = restore_snapshot(guard)
            if restored:
                log(slug, f'  pass B changed {", ".join(restored)}; restored')
            if code != 0:
                report = [{'name': 'opencode-b', 'exit': code, 'seconds': 0, 'output': out}]
            else:
                check_protected(slug)
                normalize_shots(slug)
                report = [gate_beats(slug, shots=True)]
                if not failing(report):
                    report += gate_shots(slug)
            failures = failing(report)
            if failures:
                previous_b = report_for_prompt(report)
                last_report = previous_b
                save_failure(report, previous_b, attempt, model_used)
                log(slug, f'  attempt {attempt} pass B failed: '
                          f'{", ".join(r["name"] for r in failures)}')
                stage = 'a' if needs_pass_a(report) else 'b'
                attempt += 1
                continue

            try:
                n = fix_shot_count(slug, comp_id)
                log(slug, f'  shotCount set to {n}')
            except Exception as e:
                msg = f'shotCount fix failed: {e}'
                log(slug, '! ' + msg)
                gates = [{'name': r['name'], 'exit': r['exit'], 'seconds': r['seconds'],
                          'output': redact(r.get('output') or '')[-2000:]} for r in report]
                write_record(slug, state='needs_human', attempts=attempt, comp_id=comp_id,
                             model=model_used or args.model, gates=gates, last_report=msg)
                next_brief.update_item(slug, status='needs_human', attempts=attempt,
                                       last_error=msg[-2000:])
                return 1

            storyboard = None
            try:
                storyboard = run_storyboard(slug, comp_id, args)
            except Exception as e:
                storyboard = {'numeric_ok': False, 'vision': 'unavailable', 'error': str(e)}
            if not storyboard.get('numeric_ok'):
                report.append({'name': 'storyboard', 'exit': 1, 'seconds': 0,
                               'output': json.dumps(storyboard, ensure_ascii=False)})
            elif storyboard.get('vision') == 'ISSUES' and args.strict_storyboard:
                report.append({'name': 'storyboard-vision', 'exit': 1, 'seconds': 0,
                               'output': json.dumps(storyboard, ensure_ascii=False)})
            failures = failing(report)
            if failures:
                previous_b = report_for_prompt(report)
                last_report = previous_b
                save_failure(report, previous_b, attempt, model_used)
                log(slug, f'  attempt {attempt} storyboard failed')
                stage = 'b'
                attempt += 1
                continue

            kit = None
            if not args.no_publish:
                try:
                    kit = publish_kit(slug)
                except Exception as e:
                    kit = {'ok': False, 'exit': 1, 'output': str(e)}
                if not kit.get('ok'):
                    log(slug, '! publish kit generator failed; this needs a human')
                    gates = [{'name': r['name'], 'exit': r['exit'], 'seconds': r['seconds'],
                              'output': redact(r.get('output') or '')[-2000:]} for r in report]
                    write_record(slug, state='needs_human', attempts=attempt, last_report=redact(kit.get('output') or ''),
                                 gates=gates, claims=[], storyboard=storyboard, publish_kit=kit)
                    next_brief.update_item(slug, status='needs_human', attempts=attempt,
                                           last_error=redact(str(kit.get('output') or ''))[-2000:])
                    return 1

            ep = read_json(ep_dir(slug) / 'episode.json', {}) or {}
            claims = claims_report(ep)
            gates = [{'name': r['name'], 'exit': r['exit'], 'seconds': r['seconds'],
                      'output': redact(r.get('output') or '')[-2000:]} for r in report]
            write_record(slug, state='ok', attempts=attempt, comp_id=comp_id,
                         model=model_used or args.model,
                         gates=gates, claims=claims, storyboard=storyboard, publish_kit=kit,
                         last_report='')
            next_brief.update_item(slug, status='rendering', attempts=attempt, last_error='')
            review = sum(1 for c in claims if c['needs_review'])
            owner = '; storyboard needs owner review' if storyboard and storyboard.get('owner_review') else ''
            log(slug, f'AUTHORING OK {slug} in {attempt} attempt(s); '
                      f'{len(claims)} claim(s), {review} need review{owner}; queue=rendering')
            return 0

        msg = f'{max_attempts} attempt(s) failed; last errors: {last_report[-1500:]}'
        if max_attempts >= MAX_ATTEMPTS:
            write_record(slug, state='failed', attempts=max_attempts, last_report=last_report)
            next_brief.update_item(slug, status='needs_human', attempts=max_attempts, last_error=msg[-2000:])
            log(slug, f'! NEEDS HUMAN {slug}')
            return 1
        write_record(slug, state='authoring', attempts=max_attempts, last_report=last_report)
        next_brief.update_item(slug, status='authoring', attempts=max_attempts, last_error=msg[-2000:])
        log(slug, f'! attempt cap reached; rerun to continue ({max_attempts}/{MAX_ATTEMPTS} used)')
        return 1
    finally:
        if lock:
            run_episode.release_lock(lock)


if __name__ == '__main__':
    raise SystemExit(main())
