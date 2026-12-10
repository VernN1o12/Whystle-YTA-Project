"""Step 0a: the brief queue. Pick the next ready brief and mark it authoring.

python <skill>/scripts/next_brief.py                 # pick the next ready brief, mark it authoring
python <skill>/scripts/next_brief.py --peek          # show the next brief without changing it
python <skill>/scripts/next_brief.py --list          # list every item
python <skill>/scripts/next_brief.py --json          # machine-readable item on stdout
python <skill>/scripts/next_brief.py --slug <slug> --status <status> [--error TEXT]

Reads/writes  <skill>/queue.json  (schema in OPENCODE_AUTOMATION_PLAN.md Appendix C).
Statuses: ready, authoring, rendering, needs_human, needs_reauth, rendered, uploaded, failed.
Exit codes: 0 picked or listed, 3 no ready brief, 1 bad queue or arguments.
"""
import argparse
import json
import os
import pathlib
import sys

sys.stdout.reconfigure(encoding='utf-8')

ROOT = pathlib.Path(__file__).resolve().parents[1]
QUEUE = ROOT / 'queue.json'
STATUSES = ('ready', 'authoring', 'rendering', 'needs_human', 'needs_reauth', 'rendered', 'uploaded', 'failed')


def load_queue():
    if not QUEUE.exists():
        raise SystemExit(f'No queue at {QUEUE}. Create queue.json (Appendix C) first.')
    try:
        data = json.loads(QUEUE.read_text(encoding='utf-8-sig'))
    except json.JSONDecodeError as e:
        raise SystemExit(f'queue.json is not valid JSON: {e}')
    items = data.get('items')
    if not isinstance(items, list):
        raise SystemExit('queue.json: "items" must be a list')
    seen = set()
    for i, item in enumerate(items, 1):
        if not isinstance(item, dict):
            raise SystemExit(f'queue item {i} is not an object')
        slug = item.get('slug')
        if not isinstance(slug, str) or not slug:
            raise SystemExit(f'queue item {i} has no slug')
        if slug in seen:
            raise SystemExit(f'queue item {i} repeats slug {slug!r}')
        seen.add(slug)
        if item.get('status') not in STATUSES:
            raise SystemExit(f'{slug}: status {item.get("status")!r} is not one of {", ".join(STATUSES)}')
        if item.get('preset') not in ('snap', 'twist', 'choice', 'choice-long'):
            raise SystemExit(f'{slug}: preset {item.get("preset")!r} is not snap, twist, choice or choice-long')
        if not isinstance(item.get('brief'), dict):
            raise SystemExit(f'{slug}: brief must be an object')
    return data


def save_queue(data):
    tmp = QUEUE.with_name(QUEUE.name + '.tmp')
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    os.replace(tmp, QUEUE)


def find_item(data, slug):
    return next((item for item in data['items'] if item.get('slug') == slug), None)


def pick_next(data):
    return next((item for item in data['items'] if item.get('status') == 'ready'), None)


def update_item(slug, **fields):
    data = load_queue()
    item = find_item(data, slug)
    if not item:
        raise SystemExit(f'no queue item with slug {slug!r}')
    item.update(fields)
    save_queue(data)
    return item


def main(argv=None):
    ap = argparse.ArgumentParser(description='Pick the next ready brief from queue.json.')
    ap.add_argument('--peek', action='store_true', help='show the next brief without marking it')
    ap.add_argument('--list', action='store_true', help='list every item')
    ap.add_argument('--json', action='store_true', help='print the item as JSON')
    ap.add_argument('--slug', help='update this item instead of picking the next one')
    ap.add_argument('--status', choices=STATUSES, help='set this status (requires --slug)')
    ap.add_argument('--error', default=None, help='set last_error (requires --slug)')
    ap.add_argument('--video', default=None, help='set video path (requires --slug)')
    ap.add_argument('--youtube-id', default=None, help='set youtube_id (requires --slug)')
    ap.add_argument('--attempts', type=int, default=None, help='set attempts (requires --slug)')
    args = ap.parse_args(argv)

    if args.list:
        data = load_queue()
        for item in data['items']:
            print(f'{item["slug"]}\t{item.get("status")}\t{item.get("preset")}\t'
                  f'{item.get("attempts", 0)}\t{item.get("last_error", "")}')
        return 0

    if args.slug:
        if args.status is None and args.error is None and args.video is None and args.youtube_id is None and args.attempts is None:
            raise SystemExit('--slug needs at least one of --status, --error, --video, --youtube-id or --attempts')
        fields = {}
        if args.status is not None:
            fields['status'] = args.status
        if args.error is not None:
            fields['last_error'] = args.error
        if args.video is not None:
            fields['video'] = args.video
        if args.youtube_id is not None:
            fields['youtube_id'] = args.youtube_id
        if args.attempts is not None:
            fields['attempts'] = max(0, args.attempts)
        item = update_item(args.slug, **fields)
        print(json.dumps(item, indent=2, ensure_ascii=False) if args.json else f'{item["slug"]}\t{item.get("status")}')
        return 0

    data = load_queue()
    item = pick_next(data)
    if not item:
        print('no ready briefs', file=sys.stderr)
        return 3
    if not args.peek:
        item['status'] = 'authoring'
        item['attempts'] = 0
        item['last_error'] = ''
        save_queue(data)
    if args.json:
        print(json.dumps(item, indent=2, ensure_ascii=False))
    else:
        print(f'{item["slug"]}\t{item.get("preset")}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
