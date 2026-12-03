"""Freesound search and download for sfx.py: CC0 and Creative Commons Attribution only, HQ MP3 previews, cached
in library/sfx/ and shared by every episode.

    python <skill>/scripts/freesound.py "heavy pneumatic hatch" --seconds 2
    python <skill>/scripts/freesound.py --id 718440
    python <skill>/scripts/freesound.py "ambient mars drone" --seconds 30 --n 8

The CLI only searches and prints candidates; it downloads nothing. sfx.py calls resolve() to fetch a missing clip:
the pick and its license are stored in library/sfx/freesound-index.json so a repeated episode never searches again.

Search is strongest with 2-4 concrete words ("metal hatch", "servo whir", "wind gust"), not a foley paragraph; the
result list in --dry is the place to audition, then pin the winner by id in episode.json:

    "sound": {"clips": {"hatch": {"engine": "freesound", "id": 718440, "seconds": 1.5}}}

Previews are full-length 44.1 kHz MP3 transcodes served from the public CDN: no OAuth flow, no per-file download
quota, and plenty of quality for a sound effect under a voice. Licenses outside CC0 / CC-BY are never used
(NC and Sampling+ are excluded): CC-BY picks write an attribution line into out/<slug>/attribution.json.
"""
import hashlib, json, re, sys, urllib.error, urllib.parse, urllib.request

from wi import LIB, freesound_token, load_json, save_json

API = 'https://freesound.org/apiv2'
FIELDS = 'id,name,previews,license,duration,username,avg_rating,num_downloads,tags'
INDEX = 'freesound-index.json'
STOP = set('''a an the and or no not with without in on of to for at by from as is are was were be been being
it its this that these those single soft quiet deep low little tiny bright dark dry warm cold high short long slow
fast heavy light close past moving move continuous held steady gentle very really just some any'''.split())


def license_kind(url):
    u = (url or '').lower()
    if 'publicdomain/zero' in u:
        return 'CC0'
    if '/licenses/by/' in u:
        return 'CC-BY'
    if '/licenses/by-nc' in u:
        return 'CC-BY-NC'
    if 'sampling+' in u:
        return 'Sampling+'
    return 'other'


def page_url(sound):
    return f"https://freesound.org/s/{sound['id']}/"


def attribution(sound):
    """The credit line a CC-BY sound needs in the video description."""
    return f"\"{sound['name']}\" by {sound.get('username', 'unknown')} (freesound.org/s/{sound['id']}), {license_kind(sound.get('license'))}"


def _get(url):
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            raise SystemExit('Freesound rejected the token: check FREESOUND_API_TOKEN in the environment or .env.')
        if e.code == 429:
            raise SystemExit('Freesound rate limit hit: wait a minute and re-run.')
        raise SystemExit(f'Freesound HTTP {e.code}: {url.split("?")[0]}')


def terms(query):
    """The meaningful words of a foley prompt: no articles, no filler qualifiers."""
    return [w for w in re.findall(r"[a-z']+", query.lower()) if len(w) > 2 and w not in STOP]


def _variants(query):
    """The full query, then a short keyword version, then the lead word: wide enough to find a recording."""
    out = [query]
    t = terms(query)
    if len(t) >= 2:
        out.append(' '.join(dict.fromkeys(t[:3])))
    if t:
        out.append(t[0])
    seen, uniq = set(), []
    for q in out:
        if q.lower() not in seen:
            seen.add(q.lower())
            uniq.append(q)
    return uniq


def search(query, seconds=None, limit=15, sort='score'):
    """CC0/CC-BY sounds for a foley-style query, no longer than `seconds`.
    Runs the full prompt first, then keyword variants, and merges the hits by id."""
    secs = float(seconds or 30)
    hits, seen = [], set()
    for q in _variants(query):
        params = {
            'query': q,
            'filter': f'duration:[0 TO {secs:.2f}] (license:"Creative Commons 0" OR license:"Attribution")',
            'sort': sort,
            'page_size': str(limit),
            'fields': FIELDS,
            'token': freesound_token(),
        }
        raw = _get(API + '/search/text/?' + urllib.parse.urlencode(params))
        for s in json.loads(raw).get('results', []):
            if s['id'] not in seen:
                seen.add(s['id'])
                hits.append(s)
        if len(hits) >= limit:
            break
    return hits


def score(sound, query):
    """Text relevance first, then rating; CC0 wins a close call because CC-BY needs a credit line."""
    t = terms(query)
    name = (sound.get('name') or '').lower()
    hay = name + ' ' + ' '.join(sound.get('tags') or []).lower()
    relevance = sum(1 for w in t if w in hay) / len(t) if t else 0.0
    lead = 1.0 if t and t[0] in name else 0.0
    rating = float(sound.get('avg_rating') or 0) / 5
    downloads = min(1.0, float(sound.get('num_downloads') or 0) / 10000)
    return 1.6 * relevance + 0.5 * lead + 0.8 * rating + 0.1 * downloads + \
        0.25 * (license_kind(sound.get('license')) == 'CC0')


def _key(name, query, seconds, sound_id=None):
    return hashlib.sha1(f'{name}|{sound_id or query}|{seconds}'.encode()).hexdigest()[:10]


def _index():
    return load_json(LIB / INDEX, {})


def get(sound_id):
    """Metadata for one sound by id, so a hand-picked recording can be pinned in episode.json."""
    params = {'fields': FIELDS, 'token': freesound_token()}
    raw = _get(API + f'/sounds/{int(sound_id)}/?' + urllib.parse.urlencode(params))
    return json.loads(raw)


def cached(name, query, seconds, sound_id=None):
    """A previously resolved clip, or (None, None)."""
    key = _key(name, query, seconds, sound_id)
    row = _index().get(key)
    if row and (LIB / row['file']).exists():
        return LIB / row['file'], row
    return None, None


def resolve(name, query, seconds, sound_id=None):
    """The cached clip for this query or id, or fetch the best safe match.
    Returns (path, meta, was_cached); (None, None, False) if nothing safe was found."""
    path, row = cached(name, query, seconds, sound_id)
    if path:
        return path, row, True
    if sound_id:
        best = get(sound_id)
        if license_kind(best.get('license')) not in ('CC0', 'CC-BY'):
            raise SystemExit(f'Freesound sound {sound_id} is {license_kind(best.get("license"))}: '
                             'only CC0 and CC-BY clips are allowed.')
    else:
        hits = search(query, seconds)
        if not hits:
            return None, None, False
        best = max(hits, key=lambda s: score(s, query))
    preview = (best.get('previews') or {}).get('preview-hq-mp3') or (best.get('previews') or {}).get('preview-lq-mp3')
    if not preview:
        return None, None, False
    LIB.mkdir(parents=True, exist_ok=True)
    path = LIB / f"{name}-fs{best['id']}.mp3"
    if not path.exists():
        path.write_bytes(_get(preview))
    row = {
        'file': path.name, 'id': best['id'], 'name': best['name'], 'username': best.get('username', ''),
        'license': license_kind(best.get('license')), 'license_url': best.get('license', ''),
        'seconds': round(float(best.get('duration') or 0), 3), 'query': query, 'url': page_url(best),
    }
    idx = _index()
    idx[_key(name, query, seconds, sound_id)] = row
    save_json(LIB / INDEX, idx)
    return path, row, False


def main():
    argv = sys.argv[1:]
    if '--id' in argv:
        s = get(int(argv[argv.index('--id') + 1]))
        print(f"[{license_kind(s.get('license'))}] {s['name']} | {float(s.get('duration') or 0):.2f} s | "
              f"rating {float(s.get('avg_rating') or 0):.1f} | {s.get('num_downloads', 0)} downloads | by {s.get('username', '?')}")
        print(page_url(s))
        return
    if not argv or argv[0].startswith('-'):
        raise SystemExit(__doc__)
    query = argv[0]
    seconds = float(argv[argv.index('--seconds') + 1]) if '--seconds' in argv else 30
    n = int(argv[argv.index('--n') + 1]) if '--n' in argv else 8
    hits = search(query, seconds, limit=max(n, 15))
    if not hits:
        print(f'No CC0/CC-BY match for "{query}" at or under {seconds:g} s.')
        return
    print(f'{len(hits)} CC0/CC-BY candidates for "{query}" (best first):')
    for i, s in enumerate(sorted(hits, key=lambda x: score(x, query), reverse=True)[:n], 1):
        print(f"{i}. [{license_kind(s.get('license'))}] {s['name']} | {float(s.get('duration') or 0):.2f} s | "
              f"rating {float(s.get('avg_rating') or 0):.1f} | {s.get('num_downloads', 0)} downloads | by {s.get('username', '?')}")
        print(f'   {page_url(s)}')


if __name__ == '__main__':
    main()
