"""Validate the authoring beat sheet: one distinct picture per spoken beat, a proof for every number.

python <skill>/scripts/check_beats.py <slug> [--shots]

Run from the studio folder. Pass A of author_episode.py writes beats.json; this script runs before the voice
stage. `--shots` also cross-checks shots.json and timeline.json after Pass B: every beat's set/phase/framing
must match the visual data, every shot must be claimed once, and every shot clock must match its segment length.

Exit 0 = the beat sheet is complete; 1 = a row is missing, repeated, unproven or out of sync with shots.json.
This is an authoring gate only. The renderer never reads beats.json, so legacy episodes without one still render.
"""
import argparse
import json
import pathlib
import re
import sys

import wi

# The sets the authoring prompt offers. scan and scan2 exist in the registry but are diagnostic sets, not part
# of the authoring palette (the prompt says the same).
OFFERED_SETS = {'studio', 'void', 'stillroom', 'habitat', 'mars_surface', 'greenhouse', 'schematic'}
FRAMINGS = {'close', 'medium', 'wide', 'insert'}
NUMBER_WORDS = {
    'zero', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve',
    'thirteen', 'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen', 'twenty', 'thirty',
    'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety', 'hundred', 'thousand', 'million', 'billion',
    'trillion', 'dozen', 'half', 'quarter', 'percent',
}
PROOF_WORDS = ('card', 'insert', 'light', 'screen', 'diagram', 'poster', 'readout', 'ruler', 'timeline', 'versus')


def load(p, default=None):
    p = pathlib.Path(p)
    if not p.exists():
        return default
    try:
        return json.loads(p.read_text(encoding='utf-8-sig'))
    except json.JSONDecodeError as e:
        raise SystemExit(f'{p.name}: invalid JSON ({e})')


def words(text):
    return re.findall(r"[a-z0-9]+(?:[.'-][a-z0-9]+)*", str(text or '').lower())


def norm(text):
    return ' '.join(words(text))


def has_number(text):
    for w in words(text):
        if re.fullmatch(r'\d+(?:\.\d+)?', w):
            return w
        for part in re.split(r'[-.]', w):
            if part in NUMBER_WORDS:
                return part
    return ''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('slug')
    ap.add_argument('--shots', action='store_true',
                    help='also cross-check shots.json and timeline.json (after Pass B)')
    args = ap.parse_args()
    slug = args.slug

    ep = load(wi.ep_dir(slug) / 'episode.json')
    if not isinstance(ep, dict):
        raise SystemExit(f'{slug}: episode.json is missing')
    script = [b for b in (ep.get('script') or []) if isinstance(b, dict) and str(b.get('text') or '').strip()]
    if not script:
        raise SystemExit(f'{slug}: episode.script is empty')

    path = wi.ep_dir(slug) / 'beats.json'
    data = load(path)
    if not isinstance(data, dict):
        raise SystemExit(f'{slug}: beats.json is missing (Pass A writes it)')
    rows = data.get('beats')
    if not isinstance(rows, list) or not rows:
        raise SystemExit(f'{slug}: beats.json needs a non-empty "beats" list')

    errors = []
    warned = []

    def err(msg):
        errors.append(msg)

    if len(rows) != len(script):
        err(f'{len(rows)} beat row(s) for {len(script)} script beat(s): one row per beat, in order')

    epshots = {s.get('id'): s for s in (ep.get('shots') or []) if isinstance(s, dict) and s.get('id')}
    claimed = {}
    previous_see = ''
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            err(f'beat {i}: row is not an object')
            continue
        label = str(row.get('beat') or '').strip()
        caption = str(row.get('caption') or '').strip()
        see = str(row.get('see') or '').strip()
        setname = str(row.get('set') or '').strip()
        framing = str(row.get('framing') or '').strip()
        action = str(row.get('action') or '').strip()
        device = str(row.get('device') or '').strip()
        proof = str(row.get('proof') or '').strip()

        if i <= len(script):
            want = str(script[i - 1].get('beat') or '').strip()
            text = str(script[i - 1].get('text') or '').strip()
            if norm(label) != norm(want):
                err(f'beat {i}: label {label!r} does not match script beat {want!r}')
            if norm(caption) != norm(text):
                err(f'beat {i}: caption does not match the script text (copy it exactly)')

        if not see:
            err(f'beat {i}: needs a "see" picture')
        elif norm(see) == previous_see:
            err(f'beat {i}: "see" repeats the previous beat; every beat needs a new picture')
        previous_see = norm(see) if see else previous_see

        if setname not in OFFERED_SETS:
            err(f'beat {i}: set {setname!r} is not one of {", ".join(sorted(OFFERED_SETS))}')
        if framing not in FRAMINGS:
            err(f'beat {i}: framing {framing!r} is not one of {", ".join(sorted(FRAMINGS))}')
        if not action:
            err(f'beat {i}: needs an "action" (what moves or changes on screen)')
        if not device:
            err(f'beat {i}: needs a "device" (prop, FX, card, light or insert)')
        if not proof:
            err(f'beat {i}: needs a "proof" line (what proves this beat, and for a number, where it is shown)')

        phase = row.get('phase')
        if phase is not None and (not isinstance(phase, int) or not 0 <= phase <= 3):
            err(f'beat {i}: phase must be an integer 0-3 (or omitted)')

        shots = row.get('shots')
        if not isinstance(shots, list) or not shots:
            err(f'beat {i}: "shots" must list the shot id(s) that carry this beat')
            shots = []
        for sid in shots:
            if sid not in epshots:
                err(f'beat {i}: shot {sid!r} is not in episode.shots')
            elif sid in claimed:
                err(f'beat {i}: shot {sid} is already claimed by beat {claimed[sid]}')
            else:
                claimed[sid] = i
            shot = epshots.get(sid) or {}
            if setname and shot.get('set') and shot.get('set') != setname:
                err(f'beat {i}: shot {sid} is set {shot.get("set")!r}, but the beat says {setname!r}')
            if framing in ('close', 'medium', 'wide') and shot.get('size') and shot.get('size') != framing:
                err(f'beat {i}: shot {sid} is size {shot.get("size")!r}, but the beat framing is {framing!r}')

        num = has_number(caption)
        if num:
            low = proof.lower()
            if not any(word in low for word in PROOF_WORDS) and not re.search(r'\bs\d+\b', low):
                err(f'beat {i}: number {num!r} needs an insert or card proof, not {proof!r}')

    for sid in epshots:
        if sid not in claimed:
            err(f'shot {sid} has no beat in beats.json')

    shots_checked = 0
    if args.shots:
        visual = load(wi.ep_dir(slug) / 'shots.json')
        vshots = (visual or {}).get('shots') or {}
        timeline = load(wi.ep_dir(slug) / 'timeline.json') or {}
        info = {s.get('id'): s for s in (timeline.get('shots') or []) if isinstance(s, dict)}
        fps = timeline.get('fps') or ep.get('fps') or 30
        for i, row in enumerate(rows, 1):
            if not isinstance(row, dict):
                continue
            setname = str(row.get('set') or '').strip()
            framing = str(row.get('framing') or '').strip()
            phase = row.get('phase')
            for sid in row.get('shots') or []:
                shot = vshots.get(sid)
                if not isinstance(shot, dict):
                    err(f'beat {i}: shot {sid} has no visual data in shots.json')
                    continue
                shots_checked += 1
                if shot.get('set') != setname:
                    err(f'{sid}: shots.json set {shot.get("set")!r} does not match beat {i} set {setname!r}')
                if phase is not None and shot.get('phase') != phase:
                    err(f'{sid}: shots.json phase {shot.get("phase")!r} does not match beat {i} phase {phase!r}')
                actors = shot.get('actors')
                if framing == 'insert' and actors:
                    err(f'{sid}: beat {i} is an insert, but shots.json has actors')
                if framing in ('close', 'medium', 'wide') and not actors:
                    err(f'{sid}: beat {i} is a {framing} actor shot, but shots.json has "actors": []')
                seg = info.get(sid)
                if not seg:
                    err(f'{sid}: not in timeline.shots (is it used in the edit?)')
                    continue
                want = float(seg.get('len') or 0) / float(fps)
                got = float(shot.get('dur') or 0)
                if want and abs(got - want) > 0.2:
                    err(f'{sid}: dur {got:.2f} s does not match the {want:.2f} s segment in timeline.json')

    for msg in warned:
        print(f'  warn {msg}')
    for msg in errors:
        print(f'  ERR  {msg}')
    print(f'{slug}: {len(rows)} beat(s), {len(claimed)}/{len(epshots)} shot(s) claimed'
          + (f', {shots_checked} shot(s) checked against shots.json' if args.shots else ''))
    print(f'{len(errors)} error(s)')
    return 1 if errors else 0


if __name__ == '__main__':
    raise SystemExit(main())
