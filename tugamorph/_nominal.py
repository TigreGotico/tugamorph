"""Singular form of a Portuguese noun or adjective, from data/plural_rules.json."""
import json
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional

from tugamorph._lexicon import _function_words


@lru_cache(maxsize=None)
def _rules() -> Dict:
    path = Path(__file__).with_name('data') / 'plural_rules.json'
    data = json.loads(path.read_text(encoding='utf8'))
    return {
        'words': frozenset(w for row in data['invariable'] for w in row.get('words', ())),
        'irregular': {row['plural']: row['singular'] for row in data['irregular']},
        'rows': data['rules'],
        'feminine': {row['feminine']: row['masculine'] for row in data['gender_irregular']},
        'gender': [(row['feminine'], row['masculine']) for row in data['gender']],
    }


def singular_candidates(word: str, listed: Optional[frozenset] = None) -> List[str]:
    """Singular forms the plural rules allow for `word`, most likely first. A word that
    reads as a singular has none. A `needs_list` row counts only with a word list and only
    for a listed candidate."""
    rules = _rules()
    if word in rules['words']:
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
                and not stem.endswith(tuple(row.get('unless', ())))
                and (listed is not None or not row.get('needs_list'))):
            found += [stem + s for s in row['singular']
                      if stem + s not in found and (not row.get('needs_list') or stem + s in listed)]
    return found


def singular(word: str, listed: Optional[frozenset] = None) -> str:
    """The singular of a plural noun or adjective (``anos`` -> ``ano``), else `word`.

    With a word list, the first candidate on the list wins, and a listed word is a singular
    already (``lápis``). Without a listed candidate, the first candidate still decides, and a
    word that no rule fits loses a final -s (``campings`` -> ``camping``, ``stress`` stays).
    Without a list, the first candidate decides.
    """
    candidates = singular_candidates(word, listed)
    if listed is None:
        return next(iter(candidates), word)
    listed_candidate = next((c for c in candidates if c in listed), None)
    if listed_candidate or word in listed or word in _rules()['words']:
        return listed_candidate or word
    if candidates:
        return candidates[0]
    return word[:-1] if len(word) > 2 and word.endswith('s') and word[-2].isalpha() and word[-2] != 's' else word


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


@lru_cache(maxsize=None)
def _gender_data() -> Dict:
    folder = Path(__file__).with_name('data')
    manual = json.loads((folder / 'noun_gender.json').read_text(encoding='utf8'))
    corpus = json.loads((folder / 'noun_gender_ud.json').read_text(encoding='utf8'))
    exceptions = {word: row[0] for word, row in corpus['entries'].items()}
    for group in manual['exceptions']:
        exceptions.update(group['words'])
    by_suffix = {row['suffix']: row['gender'] for row in corpus['rules']}
    by_suffix.update({row['suffix']: row['gender'] for row in manual['rules']})
    rules = sorted(by_suffix.items(), key=lambda row: -len(row[0]))
    return {'exceptions': exceptions, 'rules': rules}


def suffix_gender(word: str, rules) -> Optional[str]:
    """The gender of the first rule, ``(suffix, gender, ...)``, whose suffix ends `word`.
    Rules come longest suffix first."""
    for suffix, gender, *_ in rules:
        if word.endswith(suffix):
            return gender
    return None


def gender_by(word: str, data: Dict) -> Optional[str]:
    """`noun_gender` over the gender tables `data` (``exceptions`` and ``rules``)."""
    word = word.lower()
    if word in data['exceptions']:
        return data['exceptions'][word]
    if word in _function_words():
        return None
    if word.endswith('s'):
        word = singular(word)
        if word in data['exceptions']:
            return data['exceptions'][word]
    return suffix_gender(word, data['rules'])


def noun_gender(word: str) -> Optional[str]:
    """The grammatical gender of a Portuguese noun: ``"Fem"``, ``"Masc"``, ``"Both"`` for a
    noun with both genders (``personagem``, ``estudante``), or ``None`` when no entry or rule
    applies, and for a closed-class word (``uma``, ``agora``). A singular or a plural form
    works (``problemas`` -> ``"Masc"``).

    The exception table decides first, for the form and then for its singular. The suffix
    rules in data/noun_gender.json and data/noun_gender_ud.json decide next, longest suffix
    first."""
    return gender_by(word, _gender_data())
