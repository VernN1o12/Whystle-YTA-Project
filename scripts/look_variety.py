"""Measured look gate: how many different pictures does the finished Short actually show?

python <skill>/scripts/look_variety.py <video.mp4> [--slug SLUG] [--preset P] [--expect pass|fail]

Samples the master at 15 fps into 72x128 frames. A hard cut is a mean grey-frame difference above 12;
cuts closer than 3 frames merge. Each shot contributes the 4x4x4 colour histogram of its middle frame;
histograms whose L1 distance / 2 is below 0.30 are the same look.

Targets: snap >= 3, twist/choice >= 5, choice-long >= 6, and never fewer than 25% of the detected shots.
Calibrated 2026-12: stop-time measures 6 looks, moon-fingernails v1 measures 1. This is the gate that
catches ten staged pictures that all render as the same dark room, which the static data check cannot see.
"""
import argparse
import json
import math
import pathlib
import re
import subprocess
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
EPISODES = ROOT / 'shorts-studio' / 'src' / 'episodes'

LOOK_TARGETS = {'snap': 3, 'twist': 5, 'choice': 5, 'choice-long': 6}
CUT_DIFF = 12.0      # mean grey difference (0-255) that counts as a hard cut
CUT_MERGE = 3        # frames; two cuts inside this window are one cut
LOOK_DIST = 0.30     # L1 distance / 2 below which two shot histograms are the same look
STATIC_DIFF = 0.5    # mean grey difference under which a frame is near-static


def probe_seconds(video):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(video)],
                       capture_output=True, text=True, errors='replace')
    try:
        return float((r.stdout or '').strip().splitlines()[0])
    except (ValueError, IndexError):
        return 0.0


def decode(video, fps=15, w=72, h=128):
    cmd = ['ffmpeg', '-v', 'error', '-i', str(video), '-vf', f'fps={fps},scale={w}:{h}:flags=area',
           '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-']
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        raise SystemExit(f'ffmpeg could not decode {video}: {r.stderr.decode("utf-8", "replace")[-800:]}')
    buf = np.frombuffer(r.stdout, dtype=np.uint8)
    n = buf.size // (w * h * 3)
    if n < 2:
        raise SystemExit(f'{video}: only {n} frames decoded')
    return buf[:n * w * h * 3].reshape(n, h, w, 3), fps


def hist(frame):
    q = frame.astype(np.uint16) // 64
    idx = (q[..., 0] * 16 + q[..., 1] * 4 + q[..., 2]).ravel()
    h = np.bincount(idx, minlength=64).astype(np.float32)
    return h / max(1.0, float(h.sum()))


def loudness(video):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(video), '-af', 'ebur128', '-f', 'null', '-'],
                       capture_output=True, text=True, errors='replace')
    found = re.findall(r'I:\s*(-?\d+(?:\.\d+)?)\s*LUFS', r.stderr or '')
    return float(found[-1]) if found else None


def analyse(video, preset=None):
    seconds = probe_seconds(video)
    frames, fps = decode(video)
    grey = frames @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    diff = np.abs(np.diff(grey, axis=0)).mean(axis=(1, 2))
    cuts, last = [], -CUT_MERGE
    for i, d in enumerate(diff):
        if d <= CUT_DIFF:
            continue
        if i - last < CUT_MERGE:
            continue
        cuts.append(i + 1)
        last = i
    bounds = [0, *cuts, len(frames)]
    shots = [(bounds[i], bounds[i + 1]) for i in range(len(bounds) - 1) if bounds[i + 1] > bounds[i]]

    reps, members = [], []
    for a, b in shots:
        h = hist(frames[min(len(frames) - 1, (a + b) // 2)])
        best, best_d = None, LOOK_DIST
        for k, rep in enumerate(reps):
            d = float(np.abs(rep - h).sum() / 2)
            if d < best_d:
                best, best_d = k, d
        if best is None:
            reps.append(h)
            members.append([(a, b)])
        else:
            members[best].append((a, b))
            reps[best] = np.mean([reps[best], h], axis=0)

    static = float((diff < STATIC_DIFF).mean()) if diff.size else 0.0
    if not preset:
        preset = 'snap' if seconds < 35 else 'twist' if seconds < 60 else 'choice' if seconds < 75 else 'choice-long'
    target = max(LOOK_TARGETS.get(preset, 5), math.ceil(0.25 * len(shots)))
    return {
        'video': pathlib.Path(video), 'seconds': seconds, 'preset': preset,
        'frames': len(frames), 'sample_fps': fps, 'shots': len(shots),
        'cuts_per_min': len(cuts) / max(1e-6, seconds / 60.0),
        'looks': len(members), 'members': members, 'static': static,
        'loudness': loudness(video), 'target': target,
    }


def show(r):
    name = r['video'].name
    print(f'{name}: {r["seconds"]:.1f} s, {r["shots"]} shots detected ({r["cuts_per_min"]:.0f} cuts/min), '
          f'{r["looks"]} distinct look(s), {r["static"]:.0%} near-static frames')
    for k, shots in enumerate(r['members'], 1):
        spans = ', '.join(f'{a / r["sample_fps"]:.1f}-{b / r["sample_fps"]:.1f}s' for a, b in shots)
        print(f'  look {k}: {spans}')
    lufs = 'unknown' if r['loudness'] is None else f'{r["loudness"]:.1f} LUFS'
    ok = r['looks'] >= r['target']
    print(f'  loudness {lufs}; target {r["target"]} looks ({r["preset"]}, 25% floor): '
          f'{"PASS" if ok else "FAIL"}')
    return 0 if ok else 1


def preset_from_slug(slug):
    p = EPISODES / slug / 'episode.json'
    if not p.exists():
        raise SystemExit(f'no episode.json for {slug!r}')
    return str((json.loads(p.read_text(encoding='utf-8-sig')).get('short') or {}).get('preset') or 'snap')


def main(argv=None):
    ap = argparse.ArgumentParser(description='Measured look gate for one rendered Short.')
    ap.add_argument('video')
    ap.add_argument('--slug')
    ap.add_argument('--preset', choices=sorted(LOOK_TARGETS))
    ap.add_argument('--expect', choices=('pass', 'fail'))
    args = ap.parse_args(argv)
    video = pathlib.Path(args.video)
    if not video.exists():
        print(f'no video at {video}', file=sys.stderr)
        return 2
    preset = args.preset or (preset_from_slug(args.slug) if args.slug else None)
    code = show(analyse(video, preset))
    if args.expect:
        want = 0 if args.expect == 'pass' else 1
        if code != want:
            print(f'FAIL expected {args.expect} for {video.name}')
            return 1
    return code


if __name__ == '__main__':
    raise SystemExit(main())
