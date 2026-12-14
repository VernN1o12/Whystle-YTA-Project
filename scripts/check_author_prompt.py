"""Canary for the authoring prompt: no v1 exemplar, no hardcoded void/spyglass shot, preset-driven.

python <skill>/scripts/check_author_prompt.py

Run this after editing author_episode.py PROMPT or PRESET_SPECS, and before any authoring run.
Exit 0 = the prompt carries the benchmark staging and the queue's preset; 1 = drift found.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import author_episode  # noqa: E402  (import after the path fix)

ITEM = {
    'slug': 'canary',
    'preset': 'twist',
    'brief': {'hook': 'A canary brief', 'premise': 'A canary premise', 'twist': 'A canary twist'},
}


def prompt_for(preset):
    item = dict(ITEM, preset=preset)
    return author_episode.build_prompt('canary', item, 'Canary', 1, '')


def main():
    bad = []

    def want(cond, msg):
        if not cond:
            bad.append(msg)

    text = prompt_for('twist')
    want('stop-time' in text, 'the prompt does not point at stop-time')
    want('stillroom' in text, 'the prompt does not allow stillroom')
    want('moon-fingernails' not in text, 'the prompt still reads the moon-fingernails exemplar')
    want('"set": "void"' not in text, 'the prompt still hardcodes a void shot')
    want('"prop": "spyglass"' not in text, 'the prompt still hardcodes the spyglass prop')
    want('Preset: twist (46-78 s, 115-148 words, 12-20 shots, 5-7 beats).' in text,
         'the twist preset line is missing or out of date')
    want('1860 frames (62.0 s)' in text, 'the twist frame target is wrong')
    want('pattern is "twist"' in text, 'twist should use the twist pattern')

    snap = prompt_for('snap')
    want('Preset: snap (24-35 s, 62-90 words, 8-12 shots, 3-5 beats).' in snap,
         'the snap preset line is missing or out of date')
    want('885 frames (29.5 s)' in snap, 'the snap frame target is wrong')

    choice = prompt_for('choice')
    want('pattern is "choice"' in choice, 'choice should use the choice pattern')

    try:
        author_episode.build_prompt('canary', {'slug': 'x', 'preset': 'nope'}, 'X', 1, '')
    except SystemExit:
        pass
    else:
        bad.append('an unknown preset was accepted silently')

    for msg in bad:
        print(f'FAIL {msg}')
    if bad:
        return 1
    print('ok authoring prompt: stop-time staging, stillroom, preset-driven, no v1 template')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
