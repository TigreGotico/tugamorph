"""Singular form of a Portuguese noun or adjective, from data/plural_rules.json."""
import json
from functools import lru_cache
from pathlib import Path
from typing import Dict, List


@lru_cache(maxsize=None)
def _rules() -> Dict:
    path = Path(__file__).with_name('data') / 'plural_rules.json'
    data = json.loads(path.read_text(encoding='utf8'))
    return {
        'words': frozenset(w for row in data['invariable'] for w in row.get('words', ())),
        'endings': tuple(e for row in data['invariable'] for e in row.get('endings', ())),
        'irregular': {row['plural']: row['singular'] for row in data['irregular']},
        'rows': data['rules'],
    }


def singular_candidates(word: str) -> List[str]:
    """Singular forms the plural rules allow for `word`, most likely first. A word that
    reads as a singular has none."""
    rules = _rules()
    if word in rules['words'] or word.endswith(rules['endings']):
        return []
    if word in rules['irregular']:
        return [rules['irregular'][word]]
    found: List[str] = []
    for row in rules['rows']:
        plural = row['plural']
        stem = word[:-len(plural)]
        if (word.endswith(plural) and len(stem) >= row.get('min_stem', 1)
                and stem[-1] in row.get('after', stem[-1])
                and stem[-1] not in row.get('not_after', '')
                and not stem.endswith(tuple(row.get('unless', ())))):
            found += [stem + s for s in row['singular'] if stem + s not in found]
    return found


def singular(word: str) -> str:
    """The singular of a plural noun or adjective (``anos`` -> ``ano``), else `word`."""
    return next(iter(singular_candidates(word)), word)
