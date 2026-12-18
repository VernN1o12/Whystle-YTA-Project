"""Canary for the two authoring prompts: benchmark staging, preset-driven, no v1 exemplar.

python <skill>/scripts/check_author_prompt.py

Run this after editing author_episode.py PROMPT_A, PROMPT_B or PRESET_SPECS, and before any authoring run.
Exit 0 = Pass A writes the script and beat sheet, Pass B writes shots.json from it, and both carry the queue's
preset; 1 = drift found.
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


def prompts_for(preset):
    item = dict(ITEM, preset=preset)
    return (author_episode.build_prompt_a('canary', item, 'Canary', 1, ''),
            author_episode.build_prompt_b('canary', item, 'Canary', 1, ''))


def main():
    bad = []

    def want(cond, msg):
        if not cond:
            bad.append(msg)

    a, b = prompts_for('twist')
    for name, text in (('A', a), ('B', b)):
        want('stop-time' in text, f'prompt {name} does not point at stop-time')
        want('stillroom' in text, f'prompt {name} does not allow stillroom')
        want('moon-fingernails' not in text, f'prompt {name} still reads the moon-fingernails exemplar')
        want('"set": "void"' not in text, f'prompt {name} still hardcodes a void shot')
        want('"prop": "spyglass"' not in text, f'prompt {name} still hardcodes the spyglass prop')
        want('At least 30 percent' in text, f'prompt {name} does not require inserts')
        want('55 percent' in text, f'prompt {name} does not cap one bucket at 55 percent')
        want('Use at least 5 distinct' in text, f'prompt {name} does not ask for five twist looks')
        want('Use at least 5 staging devices' in text, f'prompt {name} does not ask for five devices')
        want('At least 15 percent of actor shots show a body action' in text,
             f'prompt {name} has the wrong twist body-action rule')

    want('Preset: twist (46-78 s, 115-148 words, 12-20 shots, 5-7 beats).' in a,
         'the twist preset line is missing or out of date in prompt A')
    want('1860 frames (62.0 s)' in a, 'the twist frame target is wrong in prompt A')
    want('pattern is "twist"' in a, 'twist should use the twist pattern')
    want('beats.json' in a, 'prompt A does not name beats.json')
    want('"see"' in a and '"proof"' in a and '"shots"' in a,
         'prompt A does not carry the beat row schema')
    want('one row per script beat' in a, 'prompt A does not require one row per script beat')
    want('Do not write shots.json in this pass' in a,
         'prompt A does not keep Pass B ownership of shots.json')
    want('at least 2 explainer card(s), maximum 3' in a, 'prompt A has the wrong twist card target')

    want('Preset: twist (12-20 shots, 1860 frames).' in b, 'the twist preset line is missing in prompt B')
    want('timeline.json' in b, 'prompt B does not read the planned timeline')
    want('len / fps' in b, 'prompt B does not derive dur from the segment length')
    want('Do not edit episode.json, beats.json' in b, 'prompt B does not protect the beat sheet')
    want('The beat sheet is the plan' in b, 'prompt B does not follow the beat sheet')
    want('"actors": []' in b, 'prompt B does not show the insert shape')

    a_snap, b_snap = prompts_for('snap')
    want('Preset: snap (24-35 s, 62-90 words, 8-12 shots, 3-5 beats).' in a_snap,
         'the snap preset line is missing or out of date in prompt A')
    want('885 frames (29.5 s)' in a_snap, 'the snap frame target is wrong')
    want('At least one actor shot shows a body action' in a_snap,
         'the snap body-action rule is wrong in prompt A')
    want('at least 1 explainer card(s), maximum 2' in a_snap, 'the snap card target is wrong')
    want('Preset: snap (8-12 shots, 885 frames).' in b_snap, 'the snap preset line is missing in prompt B')

    a_choice, _ = prompts_for('choice')
    want('pattern is "choice"' in a_choice, 'choice should use the choice pattern')

    for build in (author_episode.build_prompt_a, author_episode.build_prompt_b):
        try:
            build('canary', {'slug': 'x', 'preset': 'nope'}, 'X', 1, '')
        except SystemExit:
            pass
        else:
            bad.append(f'{build.__name__} accepted an unknown preset silently')

    for msg in bad:
        print(f'FAIL {msg}')
    if bad:
        return 1
    print('ok authoring prompts: two passes, stop-time staging, stillroom, preset-driven, no v1 template')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
