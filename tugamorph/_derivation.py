"""Productive derivation from data/derivation.json: a base plus a suffix gives the derived forms."""
import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

from silabificador import syllabify

VARIANTS = ('pt-PT', 'pt-BR')
_STRIP_ACCENTS = str.maketrans('áàâéèêíìóòôúù', 'aaaeeeiiooouu')
_NUCLEUS = 'aeiou'


@dataclass(frozen=True)
class Derivation:
    """One derived form of `base`. `rule` is the id of the base-trimming rule that built it."""
    form: str
    base: str
    suffix: str
    pos: str
    gloss: str
    rule: str
    source: str
    kind: str
    attested_only: bool = False
    category: Optional[str] = None


@lru_cache(maxsize=None)
def _data() -> Dict:
    path = Path(__file__).with_name('data') / 'derivation.json'
    data = json.loads(path.read_text(encoding='utf8'))
    for row in data['rules'].values():
        row['pattern'] = re.compile(row['match'])
    for row in data['rows']:
        row.setdefault('variants', [{'form': row['suffix']}])
    return data


def _cite(source) -> str:
    return source if isinstance(source, str) else source['cite']


def _accent_last_syllable(stem: str, variant: str) -> str:
    """Write the accent of a proparoxytone whose stress is on the last syllable of `stem`."""
    syllables = syllabify(stem)
    if ''.join(syllables) != stem:
        return stem
    last = syllables[-1]
    strong = [i for i, c in enumerate(last) if c in 'aeo']
    vowels = strong or [i for i, c in enumerate(last) if c in _NUCLEUS]
    if not vowels:
        return stem
    at = len(stem) - len(last) + vowels[0]
    vowel = stem[at]
    before_nasal = stem[at + 1:at + 2] in ('m', 'n')
    if vowel == 'a' and before_nasal:
        accented = 'â'
    elif vowel in 'eo' and before_nasal and variant == 'pt-BR':
        accented = 'ê' if vowel == 'e' else 'ô'
    else:
        accented = 'áéíóú'[_NUCLEUS.index(vowel)]
    return stem[:at] + accented + stem[at + 1:]


def _join_spelling(stem: str, suffix: str, pairs: List[List[str]]) -> str:
    """Join stem and suffix; c, g and c-cedilla change before e or i."""
    if suffix[0] in 'eiéí':
        for plain, spelled in pairs:
            if stem.endswith(plain):
                return stem[:-len(plain)] + spelled + suffix
    return stem + suffix


def _variant_form(row: Dict, base: str, rule: str, variant: str) -> Optional[str]:
    """The suffix spelling for a trimmed candidate, or None when no variant of the row fits."""
    for option in row['variants']:
        if 'rules' in option and rule not in option['rules']:
            continue
        if 'base_ends' in option and not base.endswith(tuple(option['base_ends'])):
            continue
        return row.get('spelling', {}).get(variant, option['form'])
    return None


def _forms(row: Dict, base: str, variant: str) -> List[Derivation]:
    data = _data()
    lower = base.lower()
    found: List[Derivation] = []
    for rule_id in row['trim']:
        rule = data['rules'][rule_id]
        if not rule['pattern'].search(lower):
            continue
        stem = rule['pattern'].sub(rule['replace'], lower, count=1)
        suffix = _variant_form(row, lower, rule_id, variant)
        if suffix is None or len(stem) < rule['min_stem']:
            continue
        stem = stem.translate(_STRIP_ACCENTS)
        if row['stress'] == 'base_last':
            stem = _accent_last_syllable(stem, variant)
        form = _join_spelling(stem, suffix, data['orthography']['pairs'] if row['alternation'] else [])
        if row['kind'] == 'toponym':
            form = form.capitalize()
        if all(d.form != form or d.pos != row['pos'] for d in found):
            found.append(Derivation(form, base, row['suffix'], row['pos'], row['gloss'], rule_id,
                                    _cite(row['source']), row['kind'], row['attested_only'],
                                    row.get('category')))
    return found


def infer_pos(base: str) -> str:
    """PROPN for a capitalised base, VERB for a lower-case infinitive, else NOUN."""
    if base[:1].isupper():
        return 'PROPN'
    return 'VERB' if base.endswith(('ar', 'er', 'ir')) else 'NOUN'


def _check_variant(variant: str) -> None:
    if variant not in VARIANTS:
        raise ValueError(f'variant must be one of {VARIANTS}, got {variant!r}')


def _derive(kind: str, base: str, suffix: Optional[str], pos: Optional[str], variant: str) -> List[Derivation]:
    _check_variant(variant)
    rows = [r for r in _data()['rows'] if r['kind'] == kind]
    pos = pos or infer_pos(base)
    if suffix:
        suffix = suffix.lstrip('-')
        named = [r for r in rows if suffix in (r['suffix'], *r.get('spelling', {}).values())]
        rows = [r for r in named if pos in r['base_pos']] or named
    else:
        rows = [r for r in rows if not r['attested_only'] and pos in r['base_pos']
                and (kind != 'gentilic' or r.get('default'))]
    found = [d for r in rows for d in _forms(r, base, variant)]
    # Best form first; the readings of one form (adjective, then noun) stay together.
    rank = {}
    for d in found:
        rank.setdefault(d.form, len(rank))
    return sorted(found, key=lambda d: rank[d.form])


def derive(base: str, suffix: Optional[str] = None, pos: Optional[str] = None,
           variant: str = 'pt-PT', result_pos: Optional[str] = None) -> List[Derivation]:
    """Forms that `suffix` makes from `base`, best first. Without `suffix`, the forms of every
    productive suffix that attaches to the POS of `base` (`pos`, else read from the spelling).
    `result_pos` keeps only the forms of that POS. A named suffix with no source for generation
    (attested_only) works when the caller names it."""
    found = _derive('derivation', base, suffix, pos, variant)
    return [d for d in found if result_pos in (None, d.pos)]


def gentilic(place: str, suffix: Optional[str] = None, variant: str = 'pt-PT') -> List[Derivation]:
    """Gentilic forms of a place name, best first. The default suffix is -ense."""
    return _derive('gentilic', place, suffix, 'PROPN', variant)


def toponym(base: str, former: str, variant: str = 'pt-PT') -> List[Derivation]:
    """Place names that the place-name `former` (-lândia, -ia, -stão, -ópolis, -ónia) makes from `base`."""
    return _derive('toponym', base, former, 'PROPN', variant)


def known_derivations(bases: Iterable[str]) -> Dict[str, Derivation]:
    """Derived form (lower case) -> Derivation for every row, generated and attested-only, of each
    caller-supplied base, in both varieties. The first reading of a form wins."""
    index: Dict[str, Derivation] = {}
    data = _data()
    for base in bases:
        pos = infer_pos(base)
        for exception in data['exceptions']:
            if exception['base'].lower() == base.lower():
                d = Derivation(exception['form'], base, exception['suffix'], exception['pos'], 'irregular',
                               'exception', _cite(exception['source']), exception['kind'])
                index.setdefault(d.form.lower(), d)
        for row in data['rows']:
            if pos in row['base_pos']:
                for variant in VARIANTS:
                    for d in _forms(row, base, variant):
                        index.setdefault(d.form.lower(), d)
    return index


def _base_keys(stem: str, endings: Tuple[str, ...]) -> List[str]:
    stems = [stem]
    for spelled, plain in (('qu', 'c'), ('gu', 'g')):
        if stem.endswith(spelled):
            stems.append(stem[:-len(spelled)] + plain)
    return [s + e for s in stems for e in endings]


_ENDINGS = {'VERB': ('ar', 'er', 'ir'), 'NOUN': ('', 'a', 'o', 'e'), 'ADJ': ('', 'a', 'o', 'e')}
_FOLD = str.maketrans('áàâãéêíóôõúüç', 'aaaaeeiooouuc')


def find_base(word: str, bases_by_key: Dict[str, Tuple[str, ...]]) -> Optional[Derivation]:
    """Read `word` as a listed base plus a lexicon-detectable suffix (famoso gives fama). The
    forward rules must give back `word`, so only a spelling that they produce counts."""
    for row in _data()['rows']:
        if row['detect'] != 'lexicon':
            continue
        for option in row['variants']:
            suffix = option['form']
            if not word.endswith(suffix) or len(word) - len(suffix) < 3:
                continue
            for pos in row['base_pos']:
                if pos not in _ENDINGS:
                    continue
                for key in _base_keys(word[:-len(suffix)].translate(_FOLD), _ENDINGS[pos]):
                    for candidate in bases_by_key.get(key, ()):
                        for variant in VARIANTS:
                            for d in _forms(row, candidate, variant):
                                if d.form == word:
                                    return d
    return None
