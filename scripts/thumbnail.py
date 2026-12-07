"""Step 10: a 1080x1920 thumbnail from the opening hook, with the episode title.

python <skill>/scripts/thumbnail.py <slug> [--shot S1] [--frame N] [--no-text]

By default the thumbnail uses the first shot's storyboard still (the <Id>Board composition), which is the
author's key pose and has no burned-in captions. It is scored with the same luma/std/edge/saturation
thresholds as qa_frames.py, then fitted to 1080x1920 and the episode's two title lines are overlaid in the
Shorts-safe area (below the 130 px top bar, left of the 130 px right rail, above the 420 px bottom UI).
Writes out/<slug>/thumbnail.png and out/<slug>/thumbnail.json.

--shot picks a different storyboard shot. --frame N instead renders frame N of the main composition (useful
for an action moment, but that frame includes the live caption). --no-text leaves the frame clean. If the
board still fails the numeric QA, the script tries the main composition's hook frames before giving up. No
paid model or service is involved.
"""
import argparse
import json
import os
import pathlib
import re
import subprocess
import sys
from datetime import datetime

from PIL import Image, ImageDraw, ImageFont

import run_episode

sys.stdout.reconfigure(encoding='utf-8')

STUDIO = run_episode.STUDIO
SCRIPTS = run_episode.SCRIPTS
W, H = 1080, 1920
SAFE_TOP = 130
SAFE_BOTTOM = 420
MARGIN_X = 60
PANEL_Y = 190
PANEL_MAX_W = 860
ACCENT = 14
ACCENT_RGB = (242, 181, 68)
FONT_CANDIDATES = [
    pathlib.Path(os.environ.get('WINDIR', r'C:\Windows')) / 'Fonts' / 'arialbd.ttf',
    pathlib.Path(os.environ.get('WINDIR', r'C:\Windows')) / 'Fonts' / 'impact.ttf',
    pathlib.Path(os.environ.get('WINDIR', r'C:\Windows')) / 'Fonts' / 'AGENCYB.TTF',
    pathlib.Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),
]


def now():
    return datetime.now().astimezone().isoformat(timespec='seconds')


def fail(msg):
    print(f'thumbnail: {msg}', file=sys.stderr)
    raise SystemExit(1)


def load_json(path, default=None):
    path = pathlib.Path(path)
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding='utf-8-sig'))


def clean_line(text):
    text = str(text or '').upper().strip()
    text = text.replace('\u2014', '-').replace('\u2013', '-')
    text = re.sub(r"[^A-Z0-9 '&.-]", ' ', text)
    text = re.sub(r'\s+', ' ', text).strip(' .-')
    return text


def balanced_lines(ep, kit):
    raw = ep.get('title')
    if isinstance(raw, list):
        lines = [clean_line(x) for x in raw if clean_line(x)]
    elif isinstance(raw, str):
        lines = [clean_line(x) for x in raw.splitlines() if clean_line(x)]
    else:
        lines = []
    if not lines:
        fallback = (kit or {}).get('thumbnail_text') or ep.get('topic') or ep.get('slug') or ''
        lines = [clean_line(x) for x in str(fallback).splitlines() if clean_line(x)]
    if not lines:
        lines = ['WHYSTLE', 'ANIMATIONS']
    if len(lines) == 1:
        words = lines[0].split()
        if len(words) >= 4:
            mid = (len(words) + 1) // 2
            lines = [' '.join(words[:mid]), ' '.join(words[mid:])]
    elif len(lines) > 2:
        words = ' '.join(lines).split()
        mid = (len(words) + 1) // 2
        lines = [' '.join(words[:mid]), ' '.join(words[mid:])]
    lines = [x for x in lines if x][:2]
    while len(lines) < 2:
        lines.append('')
    return lines


def load_font(size):
    for path in FONT_CANDIDATES:
        if path.exists():
            try:
                return ImageFont.truetype(str(path), size)
            except OSError:
                continue
    return ImageFont.load_default()


def fit_font(draw, lines, max_w, max_h):
    size = 136
    while size >= 56:
        font = load_font(size)
        widths = [draw.textlength(line, font=font) for line in lines if line]
        line_h = int(size * 1.06)
        if (max(widths or [0]) <= max_w) and (len(lines) * line_h <= max_h):
            return font, size, line_h
        size -= 4
    font = load_font(56)
    return font, 56, int(56 * 1.06)


def fit_canvas(im):
    if im.size == (W, H):
        return im
    w, h = im.size
    scale = max(W / w, H / h)
    nw, nh = max(W, int(round(w * scale))), max(H, int(round(h * scale)))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    left = (nw - W) // 2
    top = (nh - H) // 2
    return im.crop((left, top, left + W, top + H))


def candidate_frames(timeline, override):
    total = int(timeline.get('total') or 1)
    if override is not None:
        return [max(0, min(total - 1, int(override)))]
    segs = timeline.get('segments') or []
    if not segs:
        return [min(total - 1, 0)]
    a, b = int(segs[0].get('a', 0)), int(segs[0].get('b', total))
    span = max(1, b - a)
    vals = {a + int(round(span * f)) for f in (0.25, 0.5, 0.75)}
    return sorted(max(0, min(total - 1, v)) for v in vals)


def hook_shot(timeline, override):
    if override:
        return str(override)
    segs = timeline.get('segments') or []
    if segs and segs[0].get('shot'):
        return str(segs[0]['shot'])
    shots = timeline.get('shots') or []
    if shots:
        return str(shots[0].get('id'))
    return 'S1'


def render_board_shot(slug, shot):
    """Render one storyboard shot at full size; it has the key pose and no captions."""
    cmd = ['node', str(SCRIPTS / 'stills.mjs'), slug, shot, '--scale', '1']
    print('thumbnail: ' + ' '.join(cmd))
    try:
        proc = subprocess.run(cmd, cwd=str(STUDIO), capture_output=True, text=True,
                              encoding='utf-8', errors='replace', timeout=300)
    except subprocess.TimeoutExpired:
        fail('stills.mjs timed out after 300 s')
    if proc.returncode != 0:
        tail = '\n'.join((proc.stdout + proc.stderr).strip().splitlines()[-12:])
        fail(f'stills.mjs exit {proc.returncode}\n{tail}')
    dest = run_episode.out_dir(slug) / 'board' / f'{shot}.png'
    if not dest.exists():
        fail(f'stills.mjs did not write {dest}')
    return dest


def render_frames(slug, frames):
    out = run_episode.out_dir(slug) / 'frames'
    out.mkdir(parents=True, exist_ok=True)
    cmd = ['node', str(SCRIPTS / 'stills.mjs'), slug, '--frames', *[str(f) for f in frames],
           '--scale', '1']
    print('thumbnail: ' + ' '.join(cmd))
    try:
        proc = subprocess.run(cmd, cwd=str(STUDIO), capture_output=True, text=True,
                              encoding='utf-8', errors='replace', timeout=300)
    except subprocess.TimeoutExpired:
        fail('stills.mjs timed out after 300 s')
    if proc.returncode != 0:
        tail = '\n'.join((proc.stdout + proc.stderr).strip().splitlines()[-12:])
        fail(f'stills.mjs exit {proc.returncode}\n{tail}')
    paths = []
    for frame in frames:
        p = out / f'f{frame:04d}.png'
        if not p.exists():
            fail(f'stills.mjs did not write {p}')
        paths.append(p)
    return paths


def score_candidates(paths, frames):
    scored = []
    for frame, path in zip(frames, paths):
        try:
            ok, stats = run_episode.score_frame(path)
        except Exception as e:
            scored.append({'frame': frame, 'path': str(path), 'ok': False, 'error': str(e)})
            continue
        score = stats['edge'] + stats['std'] * 80 + stats['sat'] * 40
        scored.append({'frame': frame, 'path': str(path), 'ok': ok,
                       'score': round(score, 3),
                       **{k: round(float(v), 4) for k, v in stats.items()}})
    return scored


def overlay_title(im, lines):
    im = im.convert('RGB')
    draw = ImageDraw.Draw(im)
    font, size, line_h = fit_font(draw, lines, PANEL_MAX_W - (ACCENT + 88), 330)
    widths = [draw.textlength(line, font=font) for line in lines if line]
    panel_w = min(PANEL_MAX_W, int(max(widths or [0]) + ACCENT + 88))
    panel_h = len(lines) * line_h + 64
    x, y = MARGIN_X, PANEL_Y
    if y + panel_h > H - SAFE_BOTTOM:
        y = max(SAFE_TOP + 20, H - SAFE_BOTTOM - panel_h - 20)

    layer = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.rounded_rectangle([x, y, x + panel_w, y + panel_h], radius=24, fill=(9, 11, 26, 236),
                         outline=(255, 255, 255, 30), width=2)
    ld.rounded_rectangle([x, y, x + ACCENT, y + panel_h], radius=ACCENT // 2,
                         fill=ACCENT_RGB + (255,))
    im = Image.alpha_composite(im.convert('RGBA'), layer).convert('RGB')
    draw = ImageDraw.Draw(im)

    tx = x + ACCENT + 40
    ty = y + 30
    stroke = max(3, size // 22)
    for i, line in enumerate(lines):
        if not line:
            continue
        draw.text((tx, ty + i * line_h), line, font=font, fill=(255, 255, 255),
                  stroke_width=stroke, stroke_fill=(9, 11, 26), anchor='lt')
    return im, {'font_size': size, 'panel': [x, y, panel_w, panel_h], 'text_x': tx, 'text_y': ty}


def main(argv=None):
    ap = argparse.ArgumentParser(description='Create a 1080x1920 Shorts thumbnail from the hook frame.')
    ap.add_argument('slug')
    ap.add_argument('--shot', help='storyboard shot to use, e.g. S1 (default: the first segment shot)')
    ap.add_argument('--frame', type=int, help='render one main-composition frame instead of the board still')
    ap.add_argument('--no-text', action='store_true', help='do not overlay the title')
    args = ap.parse_args(argv)

    if args.shot and args.frame is not None:
        fail('use either --shot or --frame, not both')

    ep_path = STUDIO / 'src' / 'episodes' / args.slug / 'episode.json'
    tl_path = STUDIO / 'src' / 'episodes' / args.slug / 'timeline.json'
    if not ep_path.exists():
        fail(f'no episode.json at {ep_path}')
    if not tl_path.exists():
        fail(f'no timeline.json at {tl_path}; run plan.py first')
    ep = load_json(ep_path, {}) or {}
    timeline = load_json(tl_path, {}) or {}
    kit = load_json(run_episode.out_dir(args.slug) / 'publish.json', {}) or {}

    if args.frame is not None:
        frames = candidate_frames(timeline, args.frame)
        paths = render_frames(args.slug, frames)
        scored = score_candidates(paths, frames)
        chosen = scored[0]
        if not chosen.get('ok'):
            print(f'thumbnail: warning: forced frame {chosen["frame"]} did not pass the numeric QA',
                  file=sys.stderr)
        source = pathlib.Path(chosen['path'])
        meta = {'slug': args.slug, 'mode': 'frame', 'frame': chosen['frame'],
                'source': str(source.relative_to(STUDIO)) if source.is_relative_to(STUDIO) else str(source),
                'candidates': scored, 'size': [W, H], 'generated': now()}
    else:
        shot = hook_shot(timeline, args.shot)
        source = render_board_shot(args.slug, shot)
        ok, stats = run_episode.score_frame(source)
        meta = {'slug': args.slug, 'mode': 'board', 'shot': shot,
                'source': str(source.relative_to(STUDIO)) if source.is_relative_to(STUDIO) else str(source),
                'size': [W, H], 'generated': now(),
                'board_qa_ok': bool(ok),
                'board_qa': {k: round(float(v), 4) for k, v in stats.items()}}
        if not ok:
            print(f'thumbnail: warning: board shot {shot} did not pass the numeric QA; '
                  'falling back to main-composition hook frames (captions will be visible)', file=sys.stderr)
            frames = candidate_frames(timeline, None)
            paths = render_frames(args.slug, frames)
            scored = score_candidates(paths, frames)
            passing = [s for s in scored if s.get('ok')]
            if not passing:
                body = '\n'.join(f'  frame {s["frame"]}: {s}' for s in scored)
                fail('no candidate frame passed the numeric QA:\n' + body)
            chosen = max(passing, key=lambda s: s['score'])
            source = pathlib.Path(chosen['path'])
            meta['mode'] = 'frame-fallback'
            meta['frame'] = chosen['frame']
            meta['source'] = str(source.relative_to(STUDIO)) if source.is_relative_to(STUDIO) else str(source)
            meta['candidates'] = scored

    im = fit_canvas(Image.open(source))
    if args.no_text:
        meta['text'] = []
    else:
        lines = balanced_lines(ep, kit)
        im, layout = overlay_title(im, lines)
        meta['text'] = lines
        meta.update(layout)

    dest = run_episode.out_dir(args.slug) / 'thumbnail.png'
    im.convert('RGB').save(dest, 'PNG', optimize=True)
    post_ok, post_stats = run_episode.score_frame(dest)
    meta['thumbnail'] = str(dest.relative_to(STUDIO))
    meta['post_qa_ok'] = bool(post_ok)
    meta['post_qa'] = {k: round(float(v), 4) for k, v in post_stats.items()}
    (run_episode.out_dir(args.slug) / 'thumbnail.json').write_text(
        json.dumps(meta, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')

    text = ' / '.join(meta.get('text') or []) or '(no text)'
    if meta['mode'] == 'board':
        where = f'shot {meta["shot"]}'
    else:
        where = f'frame {meta.get("frame")}'
    print(f'thumbnail: {dest.relative_to(STUDIO)}  {W}x{H}  {where}  text {text!r}')
    if not post_ok:
        print('thumbnail: warning: the final PNG did not pass the numeric QA', file=sys.stderr)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
