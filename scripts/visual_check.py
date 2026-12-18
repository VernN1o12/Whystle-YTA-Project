"""Static visual gate: does the episode stage more than one picture?

python <skill>/scripts/visual_check.py <slug> [--preset P] [--expect pass|fail]
python <skill>/scripts/visual_check.py --calibrate

Reads src/episodes/<slug>/{episode.json,shots.json,timeline.json}. The contract is calibrated to the
`stop-time` benchmark: it must pass with margin, `moon-fingernails` v1 must fail with shot-level messages.
Re-calibrate after three approved episodes.

Rules (snap / twist / choice / choice-long):
  static looks, unique (set, phase, actor-or-insert, card)      3 / 5 / 5 / 6
  non-character inserts (actor-free shots)                   >= 30% for every preset
  max share in one (set, phase, actor-or-insert) bucket      <= 55%
  card appearances                                            1 / 2 / 2 / 3
  staging devices (sets + phases + inserts + cards + FX)       4 / 5 / 5 / 6
  actor shots with a body action                            1 shot / 15% / 15% / 15%
  caption number + unit stays on one card                      required

The card rule is hard from V2: `ExplainerCard`, `ChoiceCard` and `VoteCard` ship, and `check_episode.py`
validates the `cards` block before the voice stage. Do not gate front-on or framing types: the engine faces every
actor at the camera, so both episodes measure 100% front-on and the rule has no signal.
"""
import argparse
import collections
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
STUDIO = ROOT / 'shorts-studio'
EPISODES = STUDIO / 'src' / 'episodes'

TARGETS = {
    'snap': {'looks': 3, 'inserts': 0.30, 'bucket': 0.55, 'cards': 1, 'devices': 4, 'body': 1},
    'twist': {'looks': 5, 'inserts': 0.30, 'bucket': 0.55, 'cards': 2, 'devices': 5, 'body': 0.15},
    'choice': {'looks': 5, 'inserts': 0.30, 'bucket': 0.55, 'cards': 2, 'devices': 5, 'body': 0.15},
    'choice-long': {'looks': 6, 'inserts': 0.30, 'bucket': 0.55, 'cards': 3, 'devices': 6, 'body': 0.15},
}
CARDS_HARD = True  # cards ship in V2; the rule is hard from here on

NUMBER_WORDS = {
    'zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven',
    'twelve', 'thirteen', 'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen',
    'twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety',
    'hundred', 'thousand', 'million', 'billion', 'trillion', 'dozen', 'point',
}
UNIT_WORDS = {
    'second', 'seconds', 'minute', 'minutes', 'hour', 'hours', 'day', 'days', 'week', 'weeks',
    'month', 'months', 'year', 'years', 'meter', 'meters', 'metre', 'metres', 'centimeter',
    'centimeters', 'centimetre', 'centimetres', 'millimeter', 'millimeters', 'kilometer',
    'kilometers', 'kilometre', 'kilometres', 'mile', 'miles', 'foot', 'feet', 'inch', 'inches',
    'kilogram', 'kilograms', 'gram', 'grams', 'kelvin', 'degrees', 'degree', 'percent', 'liter',
    'liters', 'litre', 'litres', 'ton', 'tons', 'tonne', 'tonnes', 'km', 'cm', 'mm', 'kg', 'mph',
    'kmh', 'lightyears', 'parsecs', 'au',
}


def read(name, slug):
    p = EPISODES / slug / name
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding='utf-8-sig'))


def num(v, fallback=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return fallback


def bare(text):
    return re.sub(r'[^a-z0-9]', '', str(text).lower())


def has_body_action(shot):
    """A shot counts when the body travels: stroll/march with x or z movement, or a sit/fall pose."""
    for actor in shot.get('actors') or []:
        if not isinstance(actor, dict):
            continue
        mode = str(actor.get('mode') or 'stand')
        if mode in ('sit', 'fall'):
            return True
        if mode not in ('stroll', 'march'):
            continue
        keys = [k for k in (actor.get('keys') or []) if isinstance(k, dict)]
        if len(keys) < 2:
            continue
        dx = abs(num(keys[-1].get('x'), num(actor.get('x'))) - num(keys[0].get('x'), num(actor.get('x'))))
        dz = abs(num(keys[-1].get('z'), num(actor.get('z'))) - num(keys[0].get('z'), num(actor.get('z'))))
        if max(dx, dz) >= 0.15:
            return True
    return False


def caption_breaks(captions):
    """Split captions into hard breaks and readable wraps.

    A hard break hides part of a number: a chunk that ends (or the next one that starts) on `point`, or a
    display form such as `3.8` / `cm`. A readable wrap (`free ten` / `seconds`) is reported but passes: the
    benchmark does it, and the viewer still reads the number and the unit in order.
    """
    hard, soft = [], []
    caps = [c for c in captions or [] if isinstance(c, dict) and str(c.get('text') or '').strip()]
    for i in range(len(caps) - 1):
        left = str(caps[i]['text']).strip().split()
        right = str(caps[i + 1]['text']).strip().split()
        if not left or not right:
            continue
        last, first = bare(left[-1]), bare(right[0])
        pair = (i, caps[i]['text'], caps[i + 1]['text'])
        if last == 'point' or first == 'point':
            hard.append(pair)
        elif re.fullmatch(r'\d+(?:[.,]\d+)?', last) and first in UNIT_WORDS:
            hard.append(pair)
        elif (last in NUMBER_WORDS and first in UNIT_WORDS) or last.isdigit() and first in UNIT_WORDS:
            soft.append(pair)
    return hard, soft


def analyse(slug, preset=None):
    ep = read('episode.json', slug)
    if not ep:
        raise SystemExit(f'no episode.json for {slug!r} under {EPISODES}')
    shots_file = read('shots.json', slug) or {}
    bodies = shots_file.get('shots') or {}
    timeline = read('timeline.json', slug) or {}
    preset = preset or str((ep.get('short') or {}).get('preset') or 'snap')
    if preset not in TARGETS:
        raise SystemExit(f'{slug}: unknown preset {preset!r}')

    cards_by_shot = collections.Counter()
    segs = [s for s in timeline.get('segments') or [] if isinstance(s, dict)]
    for seg in segs:
        if seg.get('card'):
            cards_by_shot[seg.get('shot')] += 1
    for card in timeline.get('cards') or []:
        if not isinstance(card, dict):
            continue
        a = card.get('a')
        for seg in segs:
            if seg.get('a') is not None and seg.get('b') is not None and seg['a'] <= a < seg['b']:
                cards_by_shot[seg.get('shot')] += 1
                break
    for card in (ep.get('visual') or {}).get('cards') or []:
        if isinstance(card, dict) and card.get('shot'):
            cards_by_shot[card['shot']] += 1

    raw_shots = ep.get('shots') or []
    if isinstance(raw_shots, dict):
        # Some episodes key shots by id ({'S1': {...}}) instead of a list. Normalise both shapes so the
        # gate reports rules rather than crashing on a KeyError.
        entries = []
        for sid, body in raw_shots.items():
            if str(sid).startswith('_'):
                continue
            item = dict(body) if isinstance(body, dict) else {}
            item.setdefault('id', sid)
            entries.append(item)
    else:
        entries = []
        for item in raw_shots:
            if isinstance(item, dict):
                entries.append(item)
            elif isinstance(item, str):
                entries.append({'id': item})

    recs = []
    for entry in entries:
        sid = str(entry.get('id') or '')
        body = bodies.get(sid) if isinstance(bodies.get(sid), dict) else {}
        actors = body.get('actors')
        is_actor = bool(actors) if actors is not None else True
        set_name = str(body.get('set') or entry.get('set') or '')
        phase = body.get('phase', 0)
        cards = cards_by_shot.get(sid, 0)
        recs.append({
            'id': sid,
            'set': set_name,
            'phase': phase,
            'kind': 'actor' if is_actor else 'insert',
            'card': 'card' if cards else None,
            'shots_int': 1,
            'body': is_actor and has_body_action(body),
        })

    def shot_key(r):
        m = re.match(r'([A-Za-z]*)(\d+)', str(r['id']))
        return (m.group(1), int(m.group(2))) if m else (str(r['id']), 0)

    recs.sort(key=shot_key)

    n = len(recs)
    looks = {(r['set'], r['phase'], r['kind'], r['card']) for r in recs}
    inserts = [r for r in recs if r['kind'] == 'insert']
    buckets = collections.Counter((r['set'], r['phase'], r['kind']) for r in recs)
    max_bucket = max(buckets.values()) if buckets else 0
    max_bucket_key = buckets.most_common(1)[0][0] if buckets else ()
    max_ids = [r['id'] for r in recs if (r['set'], r['phase'], r['kind']) == max_bucket_key]
    actor_recs = [r for r in recs if r['kind'] == 'actor']
    body = [r['id'] for r in actor_recs if r['body']]
    fx_kinds = {str(f.get('kind')) for f in (ep.get('fx') or []) if isinstance(f, dict) and f.get('kind')}
    extra_phases = {r['phase'] for r in recs if num(r['phase'], 0) > 0}
    card_count = sum(cards_by_shot.values())
    devices = len({r['set'] for r in recs if r['set']}) + len(extra_phases)
    devices += 1 if inserts else 0
    devices += card_count
    devices += len(fx_kinds)

    caps = timeline.get('captions') or []
    hard_breaks, soft_breaks = caption_breaks(caps)

    t = TARGETS[preset]
    rows = []

    def add(rule, metric, target, ok, offenders, hard=True):
        rows.append({'rule': rule, 'metric': metric, 'target': target, 'ok': ok,
                     'offenders': offenders, 'hard': hard})

    def ids(xs, limit=12):
        xs = list(xs)
        return ', '.join(xs[:limit]) + (' ...' if len(xs) > limit else '') if xs else '-'

    add('static looks', len(looks), f'>={t["looks"]}', len(looks) >= t['looks'],
        f'sets={ids({r["set"] for r in recs})} buckets={len(buckets)}')
    add('non-character inserts', f'{len(inserts) / n:.0%}' if n else '0%', '>=30%',
        bool(n) and len(inserts) / n >= t['inserts'],
        '-' if inserts else f'all {len(actor_recs)} shots have an actor')
    add('max bucket share', f'{max_bucket / n:.0%}' if n else '0%', '<=55%',
        bool(n) and max_bucket / n <= t['bucket'],
        f'{max_bucket_key[0]} phase {max_bucket_key[1]} {max_bucket_key[2]}: {ids(max_ids)}')
    add('card appearances', card_count, f'>={t["cards"]}', card_count >= t['cards'],
        '-', hard=CARDS_HARD)
    add('staging devices', devices, f'>={t["devices"]}', devices >= t['devices'],
        f'sets={len({r["set"] for r in recs if r["set"]})} phases={len(extra_phases)} '
        f'inserts={1 if inserts else 0} cards={card_count} fx={len(fx_kinds)}')
    if t['body'] == 1:
        add('body-action shots', len(body), '>=1', bool(body), f'actor shots: {ids([r["id"] for r in actor_recs])}')
    else:
        share = len(body) / len(actor_recs) if actor_recs else 0.0
        add('body-action shots', f'{share:.0%}', '>=15%', share >= t['body'],
            f'actor shots: {ids([r["id"] for r in actor_recs])}')
    add('caption number + unit', 'split' if hard_breaks else 'intact', 'intact', not hard_breaks,
        '; '.join(f'{i + 1}: {a!r} / {b!r}' for i, a, b in hard_breaks)
        or (f'{len(soft_breaks)} readable wrap(s)' if soft_breaks else '-'))

    return {'slug': slug, 'preset': preset, 'rows': rows, 'n': n, 'caption_count': len(caps),
            'missing_timeline': not bool(caps), 'cards_hard': CARDS_HARD}


def show(result):
    slug, preset = result['slug'], result['preset']
    failed = [r for r in result['rows'] if not r['ok'] and r['hard']]
    print(f'{slug} ({preset}): {result["n"]} shots, {result["caption_count"]} caption chunks')
    print(f'  {"rule":24} {"metric":10} {"target":10} status  detail')
    for r in result['rows']:
        status = 'ok' if r['ok'] else ('FAIL' if r['hard'] else 'info')
        print(f'  {r["rule"]:24} {str(r["metric"]):10} {r["target"]:10} {status:7} {r["offenders"]}')
    if result['missing_timeline']:
        print('  FAIL timeline.json has no captions: run plan.py first')
        failed.append({'rule': 'timeline captions'})
    for r in failed:
        print(f'FAIL {slug}: {r["rule"]} missed {r["target"]} ({r["offenders"]})')
    if not failed:
        print(f'PASS {slug}: the visual contract is met')
    return 0 if not failed else 1


def calibrate(preset_overrides=None):
    """stop-time must pass, moon-fingernails v1 must fail: the contract is only useful if it separates them."""
    expected = [('stop-time', 'twist', 0), ('moon-fingernails', 'snap', 1)]
    bad = 0
    old = [{'text': 'three point'}, {'text': 'eight centimeters'}]
    good = [{'text': '3.8 cm'}, {'text': 'farther out'}]
    if not caption_breaks(old)[0] or caption_breaks(good)[0]:
        print('FAIL calibration: the caption rule no longer flags a split decimal or accepts "3.8 cm"')
        bad += 1
    for slug, preset, want in expected:
        result = analyse(slug, preset)
        code = 0 if all(r['ok'] or not r['hard'] for r in result['rows']) and not result['missing_timeline'] else 1
        print(f'--- {slug}: expected {"pass" if want == 0 else "fail"}, got {"pass" if code == 0 else "fail"} ---')
        show(result)
        if code != want:
            bad += 1
    if bad:
        print(f'FAIL calibration: {bad} episode(s) landed on the wrong side')
        return 1
    print('ok calibration: stop-time passes with margin and moon-fingernails v1 fails')
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description='Static visual gate for one episode.')
    ap.add_argument('slug', nargs='?')
    ap.add_argument('--preset', choices=sorted(TARGETS))
    ap.add_argument('--expect', choices=('pass', 'fail'))
    ap.add_argument('--calibrate', action='store_true', help='run stop-time and moon-fingernails with expectations')
    args = ap.parse_args(argv)
    if args.calibrate:
        return calibrate()
    if not args.slug:
        ap.error('a slug or --calibrate is required')
    try:
        result = analyse(args.slug, args.preset)
    except SystemExit as e:
        print(e, file=sys.stderr)
        return 2
    code = show(result)
    if args.expect:
        want = 0 if args.expect == 'pass' else 1
        if code != want:
            print(f'FAIL expected {args.expect} for {args.slug}')
            return 1
    return code


if __name__ == '__main__':
    raise SystemExit(main())
