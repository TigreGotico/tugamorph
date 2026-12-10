"""Verb data: the verb table, the regular endings and the irregular stems."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from tugamorph._infinitives import ATTESTED_INFINITIVES


# Endings shared by the 2nd (-er) and 3rd (-ir) conjugation: the class comes from the stem.
_ID_PARTICIPLES = frozenset({'ido', 'ida', 'idos', 'idas'})
_IA_IMPERFECT = frozenset({'ia', 'ias', 'íamos', 'íeis', 'iam'})
_CLASS_AMBIGUOUS_ENDINGS = _ID_PARTICIPLES | _IA_IMPERFECT

# Infinitives missing from ATTESTED_INFINITIVES: vir, the -pôr family and the -vir compounds.
_OTHER_INFINITIVES = frozenset({
    'vir', 'advir', 'convir', 'intervir', 'provir', 'revir', 'sobrevir',
    'antepor', 'compor', 'contrapor', 'decompor', 'descompor', 'dispor',
    'expor', 'impor', 'indispor', 'interpor', 'opor', 'predispor',
    'pressupor', 'propor', 'recompor', 'repor', 'sobrepor', 'superpor',
    'supor', 'transpor',
})
# Tenses of the verb table that an untagged word skips: their forms are often nouns or adverbs.
_NOUN_LIKE_TENSES = frozenset({'participle', 'imperative', 'imperative_neg', 'pret_mqp', 'inf_pessoal'})

# A word does not begin with a consonant pair outside _ONSET_PAIRS ("lm" in "realmente" ends "real").
_VALID_ONSET = re.compile(r'[^aeiouáàâãéêíóôõú]{2}')
_ONSET_PAIRS = re.compile(r'[pbtdcgfv][lr]|ch|lh|nh|qu|gu|[sxk][tpcmn]|ps|pn|gn|mn|tm|tl|rr|ss')

def _verb_paradigms() -> Dict[str, Tuple[str, str, Optional[int], Optional[str]]]:
    """Form -> (lemma, tense_mood, person, number) for the verbs of data/verb_paradigms.json.

    A form of two verbs takes both lemmas joined by "/" in table order (fui: "ser/ir",
    vimos: "ver/vir"). An impersonal infinitive is its own lemma (vir, not "ver/vir").
    """
    path = Path(__file__).with_name('data') / 'verb_paradigms.json'
    table = {}
    for form, readings in json.loads(path.read_text(encoding='utf8'))['forms'].items():
        reading = next((r for r in readings if r[1] == 'infinitive'), None)
        lemma = reading[0] if reading else '/'.join(r[0] for r in readings)
        _, tm, per, num = reading or readings[0]
        table[form] = (lemma, tm, per or None, num)
    return table


def _lemma_frequency() -> Dict[str, int]:
    """Lemma -> corpus count from data/lemma_frequency.tsv; a lemma not in the file counts 0."""
    path = Path(__file__).with_name('data') / 'lemma_frequency.tsv'
    rows = (line.split('\t') for line in path.read_text(encoding='utf8').splitlines()
            if not line.startswith('#'))
    return {lemma: int(count) for lemma, count in rows}


LEMMA_FREQUENCY = _lemma_frequency()
_VERB_TABLE = _verb_paradigms()
_TABLE_LEMMAS = frozenset(lemma for lemma, _, _, _ in _VERB_TABLE.values() if '/' not in lemma)
_ALL_INFINITIVES = ATTESTED_INFINITIVES | _OTHER_INFINITIVES | {
    form for form, (_, tm, _, _) in _VERB_TABLE.items() if tm == 'infinitive'}


# Verbal inflection patterns: (suffix, tense_mood, person, number, conjugation_class_filter)
# conjugation_class_filter=0 means any class
# Ordered longest-first for greedy matching
# A form that is the 1st and the 3rd person singular of one tense (falava, fale) carries
# person 3, as in data/verb_paradigms.json.
VERBAL_ENDINGS: List[Tuple[str, str, int, str, int]] = [
    # Subjuntivo imperfeito
    ('ássemos', 'subj_imperf', 1, 'pl', 1),
    ('êssemos', 'subj_imperf', 1, 'pl', 2),
    ('íssemos', 'subj_imperf', 1, 'pl', 3),
    ('ásseis', 'subj_imperf', 2, 'pl', 1),
    ('êsseis', 'subj_imperf', 2, 'pl', 2),
    ('ísseis', 'subj_imperf', 2, 'pl', 3),
    ('assem', 'subj_imperf', 3, 'pl', 1),
    ('essem', 'subj_imperf', 3, 'pl', 2),
    ('issem', 'subj_imperf', 3, 'pl', 3),
    ('asses', 'subj_imperf', 2, 'sg', 1),
    ('esses', 'subj_imperf', 2, 'sg', 2),
    ('isses', 'subj_imperf', 2, 'sg', 3),
    ('asse', 'subj_imperf', 3, 'sg', 1),
    ('esse', 'subj_imperf', 3, 'sg', 2),
    ('isse', 'subj_imperf', 3, 'sg', 3),

    # Subjuntivo futuro
    ('armos', 'subj_fut', 1, 'pl', 1),
    ('ermos', 'subj_fut', 1, 'pl', 2),
    ('irmos', 'subj_fut', 1, 'pl', 3),
    ('ardes', 'subj_fut', 2, 'pl', 1),
    ('erdes', 'subj_fut', 2, 'pl', 2),
    ('irdes', 'subj_fut', 2, 'pl', 3),
    ('arem', 'subj_fut', 3, 'pl', 1),
    ('erem', 'subj_fut', 3, 'pl', 2),
    ('irem', 'subj_fut', 3, 'pl', 3),
    ('ares', 'subj_fut', 2, 'sg', 1),
    ('eres', 'subj_fut', 2, 'sg', 2),
    ('ires', 'subj_fut', 2, 'sg', 3),

    # Subjuntivo presente
    ('emos', 'subj_pres', 1, 'pl', 1),  # (cant)emos → -ar verbs use -e-
    ('amos', 'subj_pres', 1, 'pl', 2),  # (com)amos → -er verbs use -a-

    # Pretérito perfeito
    ('ámos', 'pret_perf', 1, 'pl', 1),
    ('amos', 'pret_perf', 1, 'pl', 1),
    ('emos', 'pret_perf', 1, 'pl', 2),
    ('imos', 'pret_perf', 1, 'pl', 3),
    ('aram', 'pret_perf', 3, 'pl', 1),
    ('eram', 'pret_perf', 3, 'pl', 2),
    ('iram', 'pret_perf', 3, 'pl', 3),
    ('aste', 'pret_perf', 2, 'sg', 1),
    ('este', 'pret_perf', 2, 'sg', 2),
    ('iste', 'pret_perf', 2, 'sg', 3),
    ('ou', 'pret_perf', 3, 'sg', 1),
    ('eu', 'pret_perf', 3, 'sg', 2),
    ('iu', 'pret_perf', 3, 'sg', 3),
    ('ei', 'pret_perf', 1, 'sg', 1),
    ('i', 'pret_perf', 1, 'sg', 2),

    # Imperfeito do indicativo
    ('ávamos', 'imperf', 1, 'pl', 1),
    ('íamos', 'imperf', 1, 'pl', 0),  # 2nd/3rd conj
    ('áveis', 'imperf', 2, 'pl', 1),
    ('íeis', 'imperf', 2, 'pl', 0),
    ('avam', 'imperf', 3, 'pl', 1),
    ('iam', 'imperf', 3, 'pl', 0),
    ('avas', 'imperf', 2, 'sg', 1),
    ('ias', 'imperf', 2, 'sg', 0),
    ('ava', 'imperf', 3, 'sg', 1),
    ('ia', 'imperf', 3, 'sg', 0),

    # Futuro do indicativo (with thematic vowel — longer matches beat suffix/pret_perf ambiguity)
    ('aremos', 'fut_ind', 1, 'pl', 1),
    ('eremos', 'fut_ind', 1, 'pl', 2),
    ('iremos', 'fut_ind', 1, 'pl', 3),
    ('areis', 'fut_ind', 2, 'pl', 1),
    ('ereis', 'fut_ind', 2, 'pl', 2),
    ('ireis', 'fut_ind', 2, 'pl', 3),
    ('arão', 'fut_ind', 3, 'pl', 1),
    ('erão', 'fut_ind', 3, 'pl', 2),
    ('irão', 'fut_ind', 3, 'pl', 3),
    ('arás', 'fut_ind', 2, 'sg', 1),
    ('erás', 'fut_ind', 2, 'sg', 2),
    ('irás', 'fut_ind', 2, 'sg', 3),
    ('arei', 'fut_ind', 1, 'sg', 1),
    ('erei', 'fut_ind', 1, 'sg', 2),
    ('irei', 'fut_ind', 1, 'sg', 3),
    ('ará', 'fut_ind', 3, 'sg', 1),
    ('erá', 'fut_ind', 3, 'sg', 2),
    ('irá', 'fut_ind', 3, 'sg', 3),
    # Futuro do indicativo (generic — fallback for irregular stems)
    ('remos', 'fut_ind', 1, 'pl', 0),
    ('reis', 'fut_ind', 2, 'pl', 0),
    ('rão', 'fut_ind', 3, 'pl', 0),
    ('rás', 'fut_ind', 2, 'sg', 0),
    ('rei', 'fut_ind', 1, 'sg', 0),
    ('rá', 'fut_ind', 3, 'sg', 0),

    # Condicional (with thematic vowel for 1st conj — ensures longest match beats suffix)
    ('aríamos', 'conditional', 1, 'pl', 1),
    ('eríamos', 'conditional', 1, 'pl', 2),
    ('iríamos', 'conditional', 1, 'pl', 3),
    ('aríeis', 'conditional', 2, 'pl', 1),
    ('eríeis', 'conditional', 2, 'pl', 2),
    ('iríeis', 'conditional', 2, 'pl', 3),
    ('ariam', 'conditional', 3, 'pl', 1),
    ('eriam', 'conditional', 3, 'pl', 2),
    ('iriam', 'conditional', 3, 'pl', 3),
    ('arias', 'conditional', 2, 'sg', 1),
    ('erias', 'conditional', 2, 'sg', 2),
    ('irias', 'conditional', 2, 'sg', 3),
    ('aria', 'conditional', 3, 'sg', 1),
    ('eria', 'conditional', 3, 'sg', 2),
    ('iria', 'conditional', 3, 'sg', 3),
    # Condicional (generic — fallback for irregular stems)
    ('ríamos', 'conditional', 1, 'pl', 0),
    ('ríeis', 'conditional', 2, 'pl', 0),
    ('riam', 'conditional', 3, 'pl', 0),
    ('rias', 'conditional', 2, 'sg', 0),
    ('ria', 'conditional', 3, 'sg', 0),

    # Presente do indicativo - 1st conj
    ('amos', 'pres_ind', 1, 'pl', 1),
    ('ais', 'pres_ind', 2, 'pl', 1),
    ('as', 'pres_ind', 2, 'sg', 1),
    ('am', 'pres_ind', 3, 'pl', 1),

    # Presente do indicativo - 2nd conj
    ('emos', 'pres_ind', 1, 'pl', 2),
    ('eis', 'pres_ind', 2, 'pl', 2),
    ('es', 'pres_ind', 2, 'sg', 2),
    ('em', 'pres_ind', 3, 'pl', 2),

    # Presente do indicativo - 3rd conj
    ('imos', 'pres_ind', 1, 'pl', 3),
    ('is', 'pres_ind', 2, 'pl', 3),
    ('es', 'pres_ind', 2, 'sg', 3),
    ('em', 'pres_ind', 3, 'pl', 3),

    # Non-finite forms
    ('ando', 'gerund', 0, '', 1),
    ('endo', 'gerund', 0, '', 2),
    ('indo', 'gerund', 0, '', 3),
    ('ados', 'participle', 0, 'mpl', 1),
    ('adas', 'participle', 0, 'fpl', 1),
    ('idos', 'participle', 0, 'mpl', 2),
    ('idas', 'participle', 0, 'fpl', 2),
    ('ado', 'participle', 0, 'msg', 1),
    ('ada', 'participle', 0, 'fsg', 1),
    ('ido', 'participle', 0, 'msg', 2),
    ('ida', 'participle', 0, 'fsg', 2),

    # Infinitivo pessoal
    ('armos', 'inf_pessoal', 1, 'pl', 1),
    ('ermos', 'inf_pessoal', 1, 'pl', 2),
    ('irmos', 'inf_pessoal', 1, 'pl', 3),
    ('ares', 'inf_pessoal', 2, 'sg', 1),
    ('eres', 'inf_pessoal', 2, 'sg', 2),
    ('ires', 'inf_pessoal', 2, 'sg', 3),
    ('arem', 'inf_pessoal', 3, 'pl', 1),
    ('erem', 'inf_pessoal', 3, 'pl', 2),
    ('irem', 'inf_pessoal', 3, 'pl', 3),

    # Infinitivo impessoal (must come last — short endings)
    ('ar', 'infinitive', 0, '', 1),
    ('er', 'infinitive', 0, '', 2),
    ('ir', 'infinitive', 0, '', 3),
    ('or', 'infinitive', 0, '', 2),  # pôr family
]

# Regular endings that also end many nouns (casa, parte, como). The analyzer reads them only
# under a VERB or AUX tag. Endings from the Priberam conjugation pages of falar, viver and
# partir-class servir (dicionario.priberam.org/conjugar/<verb>).
TAGGED_VERBAL_ENDINGS: List[Tuple[str, str, int, str, int]] = [
    ('o', 'pres_ind', 1, 'sg', 1),
    ('o', 'pres_ind', 1, 'sg', 2),
    ('o', 'pres_ind', 1, 'sg', 3),
    ('a', 'pres_ind', 3, 'sg', 1),
    ('e', 'pres_ind', 3, 'sg', 2),
    ('e', 'pres_ind', 3, 'sg', 3),
    ('e', 'subj_pres', 3, 'sg', 1),
    ('es', 'subj_pres', 2, 'sg', 1),
    ('em', 'subj_pres', 3, 'pl', 1),
    ('a', 'subj_pres', 3, 'sg', 0),
    ('as', 'subj_pres', 2, 'sg', 0),
    ('am', 'subj_pres', 3, 'pl', 0),
    ('amos', 'subj_pres', 1, 'pl', 3),
    ('i', 'pret_perf', 1, 'sg', 3),
    ('astes', 'pret_perf', 2, 'pl', 1),
    ('estes', 'pret_perf', 2, 'pl', 2),
    ('istes', 'pret_perf', 2, 'pl', 3),
    ('ara', 'pret_mqp', 3, 'sg', 1),
    ('aras', 'pret_mqp', 2, 'sg', 1),
    ('áramos', 'pret_mqp', 1, 'pl', 1),
    ('era', 'pret_mqp', 3, 'sg', 2),
    ('eras', 'pret_mqp', 2, 'sg', 2),
    ('êramos', 'pret_mqp', 1, 'pl', 2),
    ('ira', 'pret_mqp', 3, 'sg', 3),
    ('iras', 'pret_mqp', 2, 'sg', 3),
    ('íramos', 'pret_mqp', 1, 'pl', 3),
]

# Irregular verb stem → lemma mappings
# Maps allomorph stems to (lemma, typical_tense_context)
IRREGULAR_STEMS: Dict[str, Tuple[str, str]] = {
    # ser / ir
    'fo': ('ser/ir', 'pret_perf'),
    'fu': ('ser/ir', 'subj_imperf'),
    'sej': ('ser', 'subj_pres'),
    'sou': ('ser', 'pres_ind'),
    'som': ('ser', 'pres_ind'),
    'era': ('ser', 'imperf'),
    # estar
    'estiv': ('estar', 'pret_perf'),
    'estej': ('estar', 'subj_pres'),
    # ter
    'tiv': ('ter', 'pret_perf'),
    'tenh': ('ter', 'subj_pres'),
    # haver
    'houv': ('haver', 'pret_perf'),
    'haj': ('haver', 'subj_pres'),
    # fazer
    'fiz': ('fazer', 'pret_perf'),
    'faç': ('fazer', 'subj_pres'),
    'far': ('fazer', 'fut_ind'),
    # dizer
    'diss': ('dizer', 'pret_perf'),
    'dig': ('dizer', 'subj_pres'),
    'dir': ('dizer', 'fut_ind'),
    # trazer
    'troux': ('trazer', 'pret_perf'),
    'trag': ('trazer', 'subj_pres'),
    'trar': ('trazer', 'fut_ind'),
    # poder
    'pud': ('poder', 'pret_perf'),
    'poss': ('poder', 'subj_pres'),
    # querer
    'quis': ('querer', 'pret_perf'),
    'queir': ('querer', 'subj_pres'),
    # saber
    'soub': ('saber', 'pret_perf'),
    'saib': ('saber', 'subj_pres'),
    # pôr
    'pus': ('pôr', 'pret_perf'),
    'ponh': ('pôr', 'subj_pres'),
    # vir
    'vie': ('vir', 'pret_perf'),
    'venh': ('vir', 'subj_pres'),
    # ver
    'vi': ('ver', 'pret_perf'),
    'vej': ('ver', 'subj_pres'),
    # dar
    'de': ('dar', 'subj_pres'),
    'dê': ('dar', 'subj_pres'),
    # ir
    'vou': ('ir', 'pres_ind'),
    'vai': ('ir', 'pres_ind'),
    'vã': ('ir', 'subj_pres'),
    # caber
    'coub': ('caber', 'pret_perf'),
    'caib': ('caber', 'subj_pres'),
}

# Remainders each irregular stem accepts: "vi" opens "viu" and "vida" alike, so a stem
# fires only when an ending of its own paradigm follows.
_PERS_SUBJ = frozenset({'o', 'a', 'as', 'amos', 'ais', 'am'})
_SUBJ = frozenset({'a', 'as', 'amos', 'ais', 'am'})
# The "-e" preterite family (fiz, disse, pude, soube) with its imperfect and future subjunctive.
_PRET_E = frozenset({
    'e', 'este', 'emos', 'estes', 'eram',
    'esse', 'esses', 'essem', 'éssemos',
    'er', 'eres', 'ermos', 'erem',
    'era', 'eras', 'éramos',
})
# Same family for a stem whose 1sg is the bare stem (fiz, quis, pus).
_PRET_BARE = _PRET_E | frozenset({''})
# "-rei/-ria" futures built on a contracted stem: farei, direi, trarei.
_FUT_CONTRACTED = frozenset({
    'ei', 'ás', 'á', 'emos', 'eis', 'ão',
    'ia', 'ias', 'íamos', 'íeis', 'iam',
})

IRREGULAR_STEM_ENDINGS: Dict[str, frozenset] = {
    'fo': frozenset({'ste', 'i', 'mos', 'stes', 'ram', 'sse', 'sses', 'ssem',
                     'r', 'res', 'rmos', 'rem', 'ra', 'ras'}),
    'fu': frozenset({'i'}),
    'sej': _SUBJ,
    'sou': frozenset({''}),
    'som': frozenset({'os'}),
    'era': frozenset({'', 's', 'm', 'is'}),
    'estiv': _PRET_E,
    'estej': _SUBJ,
    'tiv': _PRET_E,
    'tenh': _PERS_SUBJ,
    'houv': _PRET_E,
    'haj': _SUBJ,
    'fiz': _PRET_BARE,
    'faç': _PERS_SUBJ,
    'far': _FUT_CONTRACTED,
    'diss': _PRET_E,
    'dig': _PERS_SUBJ,
    'dir': _FUT_CONTRACTED,
    'troux': _PRET_E,
    'trag': _PERS_SUBJ,
    'trar': _FUT_CONTRACTED,
    'pud': _PRET_E,
    'poss': _PERS_SUBJ,
    'quis': _PRET_BARE,
    'queir': _SUBJ,
    'soub': _PRET_E,
    'saib': _SUBJ,
    'pus': _PRET_BARE,
    'ponh': _PERS_SUBJ,
    'vie': frozenset({'ste', 'mos', 'stes', 'ram', 'sse', 'sses', 'ssem',
                      'r', 'res', 'rmos', 'rem', 'ra', 'ras'}),
    'venh': _PERS_SUBJ,
    'vi': frozenset({'', 'm', 'ste', 'u', 'mos', 'stes', 'ram',
                     'sse', 'sses', 'ssem', 'r', 'res', 'rmos', 'rem',
                     'ra', 'ras', 'a', 'as', 'am', 'sto', 'stos', 'sta',
                     'stas'}),
    'vej': _PERS_SUBJ,
    'de': frozenset({'i', 'u', 'mos', 'ram', 'ste', 'stes', 's', 'em',
                     'sse', 'sses', 'ssem', 'r', 'res', 'rmos', 'rem', 'ra',
                     'ras'}),
    'dê': frozenset({'', 's', 'em'}),
    'vou': frozenset({''}),
    'vai': frozenset({'', 's'}),
    'vã': frozenset({'o', 's'}),
    'coub': _PRET_E,
    'caib': _SUBJ,
}
