"""Deterministic source-anchor diagnostics and a numbered presentation arm.

Neither relocation candidates nor presentation labels constitute acceptance.
The original exact-anchor gate continues to validate the original source.
"""
import copy
import json


def locate_quote(lines, claimed, quote):
    if type(claimed) is not int or not isinstance(quote, str) or not quote.strip():
        raise ValueError('invalid candidate anchor')
    candidates = [i for i, line in enumerate(lines, 1) if line.strip() == quote.strip()]
    if claimed in candidates:
        status = 'EXACT'
    elif len(candidates) == 1:
        status = 'RELOCATABLE'
    elif candidates:
        status = 'AMBIGUOUS'
    else:
        status = 'MISSING'
    return {'status': status, 'candidates': candidates}


def numbered_prompt(context, protocol):
    view = copy.deepcopy(context)
    target = view['segments'][0]
    lines = target['text'].splitlines(keepends=True)
    if target['path'] != view['target'] or target['start'] != 1 or target['end'] != len(lines):
        raise ValueError('numbering requires whole target')
    target['numbered_text'] = ''.join(f'{i:04d} | {line}' for i, line in enumerate(lines, 1))
    del target['text']
    return (protocol + 'The target numbered_text is a display view of original source. Copy its displayed line number and the source text after the separator (not the label) into each finding. Source hashes refer to original unnumbered bytes.\n'
            + json.dumps(view, sort_keys=True, separators=(',', ':'), ensure_ascii=False) + '\n')
