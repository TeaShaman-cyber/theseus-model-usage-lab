"""Validate the bounded decomposition smoke; not scientific acceptance."""
import math


def validate(receipt):
    if type(receipt.get('peak_rss_kib')) is not int or receipt['peak_rss_kib'] <= 0:
        raise ValueError('invalid RSS')
    rows = receipt.get('prompts', [])
    if len(rows) != 4:
        raise ValueError('expected four trials')
    for row in rows:
        support, selected, coordinates = (row[k] for k in ('support', 'selected', 'coordinates'))
        if not (0 < len(support) <= len(selected) <= 8 and len(support) == len(coordinates)):
            raise ValueError('invalid decomposition sizes')
        if any(type(i) is not int or not 0 <= i < 50257 for i in selected+support):
            raise ValueError('invalid token id')
        if len(set(selected)) != len(selected) or len(set(support)) != len(support) or not set(support) <= set(selected):
            raise ValueError('invalid support')
        if any(not math.isfinite(c) or c <= 0 for c in coordinates):
            raise ValueError('invalid coordinates')
        for key in ('projection_error', 'relative_error'):
            if not math.isfinite(row[key]) or row[key] < 0:
                raise ValueError('invalid numeric evidence')
        if row['projection_error'] > 1e-5 or row['repeat_equal'] is not True:
            raise ValueError('projection or repeat parity failure')
