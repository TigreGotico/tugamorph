"""Letter classes, part-of-speech sets, diminutive data and closed-class words."""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from tugamorph._model import SuffixCategory


# Portuguese digraphs
DIGRAPHS = {'ch', 'lh', 'nh', 'rr', 'ss', 'qu', 'gu'}

# Vowels (including accented)
VOWELS = set('aeiouáéíóúâêîôûãõàü')
ACCENTED_VOWELS = set('áéíóúâêîôûãõà')
CONSONANTS = set('bcdfghjklmnpqrstvwxyzç')

# Nasal diphthong patterns
NASAL_DIPHTHONGS = re.compile(
    r'(ão|ãe|õe|ãi|am(?=[^aeiou]|$)|em(?=[^aeiou]|$)|om(?=[^aeiou]|$)|an(?=[^aeiou]|$)|en(?=[^aeiou]|$)|on(?=[^aeiou]|$)|in(?=[^aeiou]|$)|un(?=[^aeiou]|$))')
ORAL_DIPHTHONGS = re.compile(r'(ai|au|ei|eu|iu|oi|ou|ui|ãi|ãu|õi|õe)')

_VERBAL_POS = frozenset({'VERB', 'AUX'})
_NOMINAL_POS = frozenset({'NOUN', 'PROPN', 'ADJ', 'ADV'})
# A caller tag from this set keeps a closed-class form out of the function-word table.
_OPEN_POS = frozenset({'NOUN', 'PROPN', 'ADJ', 'VERB', 'AUX'})

# A caller tag from this set makes the plural rules decide the lemma.
_NUMBER_POS = frozenset({'NOUN', 'ADJ'})

_CLASS_VOWEL = {1: 'a', 2: 'e', 3: 'i'}
_VOWEL_CLASS = {'a': 1, 'e': 2, 'i': 3}
_INFINITIVE_SUFFIX = {'a': 'ar', 'e': 'er', 'i': 'ir'}
# Class 0 is an ending of both the -er and the -ir class.
_CLASS_INFINITIVES = {1: ('ar',), 2: ('er',), 3: ('ir',), 0: ('er', 'ir')}

# Only these clitics take a host that lost its final r, s or z (dá-lo, fê-la).
_RESTORING_CLITICS = frozenset({'lo', 'la', 'los', 'las'})
_ELIDED_ACCENTS = frozenset('áêô')
_UNSTRESS = str.maketrans('áêô', 'aeo')
_RESTORED_CONSONANTS = ('r', 's', 'z')
_VOWELS = frozenset('aeiouáéíóúâêôãõ')

# Suffix categories whose root is a stable noun or adjective lemma.
_LEMMA_CATS = frozenset({
    SuffixCategory.NOUN_ABSTRACT, SuffixCategory.NOUN_AGENT,
    SuffixCategory.NOUN_ACTION, SuffixCategory.NOUN_PLACE,
    SuffixCategory.ADJECTIVE, SuffixCategory.ADVERB,
    SuffixCategory.SCIENTIFIC, SuffixCategory.GENTILICO,
})

# -ito/-ita, -ico/-ica and -ino/-ina end many non-diminutives (bonito, apito, histórico,
# latino), so they count only after a cited base word or a base that Priberam links to the
# word (data/diminutives.json). -inho/-inha/-zinho/-zinha/-zito/-zita may also take a base
# from the optional tugalex word list.
_DIMINUTIVE_SUFFIXES = ('zinho', 'zinha', 'zito', 'zita', 'inho', 'inha', 'ito', 'ita', 'ico', 'ica',
                        'ino', 'ina')
_LEXICON_SUFFIXES = frozenset({'zinho', 'zinha', 'zito', 'zita', 'inho', 'inha'})

# Base words from the examples in Ribeiro 1885, Grammatica portugueza, par. 237-238
# (gato, moça, irmã, colher, nariz, pagem, marfim, som, jejum, pae, boi, ladrão, abano);
# Said Ali 1966, Gramática elementar, "Diminutivos" (livro, mesa, flor, rei, café, jardim,
# homem, irmão, vintém, lugar, ração, cão); Said Ali 1931, Grammatica historica,
# "Nomes diminutivos" (mesa pequena, jardim pequeno).
DIMINUTIVE_BASES = frozenset({
    'gato', 'moça', 'irmã', 'colher', 'nariz', 'pagem', 'marfim', 'som', 'jejum', 'pai',
    'boi', 'ladrão', 'abano', 'livro', 'mesa', 'flor', 'rei', 'café', 'jardim', 'homem',
    'irmão', 'vintém', 'lugar', 'ração', 'cão', 'pequeno', 'pequena',
})
# What may stand under each suffix, innermost last. Sources:
# - -inho + -zinho (menininhazinha) and -zinho + -zinho (pouquinhozinhozinho): Ribeiro & Silva
#   2024, Veredas 28(2) e45495, p.19; the order -zinho + -inho "não foi observada".
# - -inho + -olo (bolinholo): Ribeiro 1885, par. 238.
# - -ino/-ina: Nunes 1945, Compêndio de gramática histórica, par. 61 (menino, tamanino,
#   pequenino), and owner ruling (native pt-PT speaker).
# - -in- + -inho (pequenininho) and -it- + -inho (pequenitinho): owner ruling (native pt-PT
#   speaker); Marangoni Junior & Monteiro 2024 give piquinininho.
_INNER = {'zinho': ('inho', 'zinho'), 'zinha': ('inha', 'zinha'),
          'inho': ('in', 'it'), 'inha': ('in', 'it'),
          'olo': ('inho',), 'ola': ('inha',)}
# Base-final material per suffix. A suffix in -o takes a base in -o, a suffix in -a a base
# in -a; 'e' fits both (bigode, bigodinho). The empty string is a base that ends in a
# consonant or a stressed vowel, which -inho and -zinho follow directly (lugarinho, cafezinho).
_DIRECT = ('zinho', 'zinha', 'zito', 'zita', 'inho', 'inha')


def _base_endings(sfx: str) -> Tuple[str, ...]:
    gender = 'o' if sfx[-1] == 'o' else 'a'
    if sfx[0] == 'z':
        return ('', gender, 'e')
    return (gender, 'e', '') if sfx in _DIRECT else (gender,)


@lru_cache(maxsize=None)
def _verified_diminutives() -> Dict[str, Optional[str]]:
    """Word -> base, from data/diminutives.json. None marks a word that Priberam does not
    link to a base, such as carinho or galinha."""
    path = Path(__file__).with_name('data') / 'diminutives.json'
    return {w: e['base'] for w, e in json.loads(path.read_text(encoding='utf8')).items()}


@lru_cache(maxsize=None)
def _function_words() -> Dict[str, List[List[str]]]:
    """Form -> [[UPOS, lemma], ...] for closed-class words and contractions, most frequent
    reading first (data/function_words.json)."""
    path = Path(__file__).with_name('data') / 'function_words.json'
    return json.loads(path.read_text(encoding='utf8'))['words']

_FUNCTION_WORDS = {
    "o": "DET", "a": "DET", "os": "DET", "as": "DET", "um": "DET", "uma": "DET",
    "de": "ADP", "do": "ADP", "da": "ADP", "em": "ADP", "no": "ADP", "na": "ADP",
    "por": "ADP", "para": "ADP", "com": "ADP", "sem": "ADP",
    "e": "CCONJ", "mas": "CCONJ", "ou": "CCONJ", "que": "SCONJ", "se": "SCONJ",
    "eu": "PRON", "ele": "PRON", "ela": "PRON", "nós": "PRON", "eles": "PRON",
    "isso": "PRON", "aquilo": "PRON",
    "é": "AUX", "foi": "AUX", "são": "AUX", "está": "AUX", "ser": "AUX", "ter": "AUX",
    "não": "ADV", "sim": "ADV", "muito": "ADV", "mais": "ADV",
}

# Tried in order; the first matching suffix decides.
_POS_SUFFIX_RULES = (
    ("mente", "ADV"), ("ando", "VERB"), ("endo", "VERB"), ("indo", "VERB"),
    ("aram", "VERB"), ("eram", "VERB"), ("iram", "VERB"),
    ("ava", "VERB"), ("ria", "VERB"),
    ("dor", "NOUN"), ("ção", "NOUN"), ("são", "NOUN"),
    ("dade", "NOUN"), ("ismo", "NOUN"), ("ista", "NOUN"),
    ("oso", "ADJ"), ("osa", "ADJ"), ("vel", "ADJ"), ("al", "ADJ"),
    ("ar", "VERB"), ("er", "VERB"), ("ir", "VERB"),
)


_DOUBLING_PREFIXES = frozenset((
    'anti', 'arqui', 'auto', 'contra', 'extra', 'infra', 'intra', 'macro', 'mega', 'micro', 'mini',
    'multi', 'neo', 'proto', 'pseudo', 'retro', 'semi', 'sobre', 'supra', 'tele', 'ultra'))
