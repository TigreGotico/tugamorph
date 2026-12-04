"""Singular form of a Portuguese noun or adjective, from data/plural_rules.json."""
import json
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional


@lru_cache(maxsize=None)
def _rules() -> Dict:
    path = Path(__file__).with_name('data') / 'plural_rules.json'
    data = json.loads(path.read_text(encoding='utf8'))
    return {
        'words': frozenset(w for row in data['invariable'] for w in row.get('words', ())),
        'endings': tuple(e for row in data['invariable'] for e in row.get('endings', ())),
        'irregular': {row['plural']: row['singular'] for row in data['irregular']},
        'rows': data['rules'],
        'feminine': {row['feminine']: row['masculine'] for row in data['gender_irregular']},
        'gender': [(row['feminine'], row['masculine']) for row in data['gender']],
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


def singular(word: str, listed: Optional[frozenset] = None) -> str:
    """The singular of a plural noun or adjective (``anos`` -> ``ano``), else `word`.

    With a word list, the first candidate on the list wins, and a word on the list that has no
    listed candidate is a singular already (``lápis``). Without one, the first candidate decides.
    """
    candidates = singular_candidates(word)
    if listed is not None:
        listed_candidate = next((c for c in candidates if c in listed), None)
        if listed_candidate or word in listed:
            return listed_candidate or word
    return next(iter(candidates), word)


def masculine(word: str, listed: Optional[frozenset]) -> str:
    """The masculine of a feminine adjective (``primeira`` -> ``primeiro``), else `word`. Only a
    listed masculine counts, so with no word list a feminine stays (a wrong cut is worse)."""
    rules = _rules()
    if word in rules['feminine']:
        return rules['feminine'][word]
    if listed is not None:
        for feminine, masculines in rules['gender']:
            if word.endswith(feminine):
                stem = word[:-len(feminine)]
                found = next((stem + m for m in masculines if stem + m in listed), None)
                if found:
                    return found
    return word
