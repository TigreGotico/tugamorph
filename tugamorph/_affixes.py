"""Prefix, suffix and clitic tables."""
from __future__ import annotations

from typing import Dict, List, Tuple

from tugamorph._model import PrefixCategory, SuffixCategory


# Prefixes by category; the analyzer tries the longest first.
PREFIX_TABLE: List[Tuple[str, PrefixCategory]] = [
    # Position / spatial
    ('circum', PrefixCategory.POSITION),
    ('extra', PrefixCategory.POSITION),
    ('inter', PrefixCategory.POSITION),
    ('infra', PrefixCategory.POSITION),
    ('intra', PrefixCategory.POSITION),
    ('retro', PrefixCategory.POSITION),
    ('super', PrefixCategory.POSITION),
    ('sobre', PrefixCategory.POSITION),
    ('supra', PrefixCategory.POSITION),
    ('trans', PrefixCategory.POSITION),
    ('ante', PrefixCategory.POSITION),
    ('peri', PrefixCategory.POSITION),
    ('endo', PrefixCategory.POSITION),
    ('post', PrefixCategory.TEMPORAL),
    ('pre', PrefixCategory.TEMPORAL),
    ('pos', PrefixCategory.TEMPORAL),
    ('pós', PrefixCategory.TEMPORAL),
    ('pré', PrefixCategory.TEMPORAL),
    ('sub', PrefixCategory.POSITION),
    ('sob', PrefixCategory.POSITION),
    ('exo', PrefixCategory.POSITION),
    ('per', PrefixCategory.POSITION),
    ('ex', PrefixCategory.POSITION),

    # Negation
    ('contra', PrefixCategory.NEGATION),
    ('anti', PrefixCategory.NEGATION),
    ('des', PrefixCategory.NEGATION),
    ('dis', PrefixCategory.NEGATION),
    ('in', PrefixCategory.NEGATION),
    ('im', PrefixCategory.NEGATION),
    ('ir', PrefixCategory.NEGATION),
    ('an', PrefixCategory.NEGATION),
    ('a', PrefixCategory.NEGATION),

    # Repetition
    ('re', PrefixCategory.REPETITION),

    # Intensity / quantity
    ('hiper', PrefixCategory.INTENSITY),
    ('ultra', PrefixCategory.INTENSITY),
    ('multi', PrefixCategory.INTENSITY),
    ('pluri', PrefixCategory.INTENSITY),
    ('super', PrefixCategory.INTENSITY),
    ('maxi', PrefixCategory.INTENSITY),
    ('mini', PrefixCategory.SIZE),
    ('semi', PrefixCategory.QUANTITY),
    ('mono', PrefixCategory.QUANTITY),
    ('poli', PrefixCategory.QUANTITY),

    # Connection
    ('con', PrefixCategory.CONNECTION),
    ('com', PrefixCategory.CONNECTION),
    ('cor', PrefixCategory.CONNECTION),
    ('co', PrefixCategory.CONNECTION),
    ('ad', PrefixCategory.CONNECTION),
    ('ab', PrefixCategory.CONNECTION),

    # Duality
    ('ambi', PrefixCategory.DUALITY),
    ('bi', PrefixCategory.DUALITY),
    ('di', PrefixCategory.DUALITY),

    # Quantity / number
    ('hexa', PrefixCategory.QUANTITY),
    ('penta', PrefixCategory.QUANTITY),
    ('tetra', PrefixCategory.QUANTITY),
    ('tri', PrefixCategory.QUANTITY),
    ('uni', PrefixCategory.QUANTITY),
]

# Suffixes by category; the analyzer tries the longest first.
SUFFIX_TABLE: List[Tuple[str, SuffixCategory]] = [
    # Scientific / learned
    ('logia', SuffixCategory.SCIENTIFIC),
    ('grafia', SuffixCategory.SCIENTIFIC),
    ('metria', SuffixCategory.SCIENTIFIC),
    ('scopia', SuffixCategory.SCIENTIFIC),
    ('nomia', SuffixCategory.SCIENTIFIC),
    ('cracia', SuffixCategory.SCIENTIFIC),
    ('patia', SuffixCategory.SCIENTIFIC),
    ('fobia', SuffixCategory.SCIENTIFIC),
    ('filia', SuffixCategory.SCIENTIFIC),

    # Adverb
    ('mente', SuffixCategory.ADVERB),

    # Noun: abstract / state
    ('ização', SuffixCategory.NOUN_ABSTRACT),
    ('imento', SuffixCategory.NOUN_ABSTRACT),
    ('amento', SuffixCategory.NOUN_ABSTRACT),
    ('ência', SuffixCategory.NOUN_ABSTRACT),
    ('ância', SuffixCategory.NOUN_ABSTRACT),
    ('idade', SuffixCategory.NOUN_ABSTRACT),
    ('ição', SuffixCategory.NOUN_ABSTRACT),
    ('ção', SuffixCategory.NOUN_ABSTRACT),
    ('são', SuffixCategory.NOUN_ABSTRACT),
    ('ismo', SuffixCategory.NOUN_ABSTRACT),
    ('dade', SuffixCategory.NOUN_ABSTRACT),
    ('tura', SuffixCategory.NOUN_ABSTRACT),
    ('ura', SuffixCategory.NOUN_ABSTRACT),
    ('ice', SuffixCategory.NOUN_ABSTRACT),
    ('eza', SuffixCategory.NOUN_ABSTRACT),
    ('ez', SuffixCategory.NOUN_ABSTRACT),

    # Noun: agent / doer
    ('eiro', SuffixCategory.NOUN_AGENT),
    ('eira', SuffixCategory.NOUN_AGENT),
    ('ista', SuffixCategory.NOUN_AGENT),
    ('ante', SuffixCategory.NOUN_AGENT),
    ('ente', SuffixCategory.NOUN_AGENT),
    ('ário', SuffixCategory.NOUN_AGENT),
    ('ária', SuffixCategory.NOUN_AGENT),
    ('dor', SuffixCategory.NOUN_AGENT),
    ('dora', SuffixCategory.NOUN_AGENT),

    # Noun: action / result
    ('agem', SuffixCategory.NOUN_ACTION),
    ('ança', SuffixCategory.NOUN_ACTION),
    ('ença', SuffixCategory.NOUN_ACTION),
    ('ida', SuffixCategory.NOUN_ACTION),

    # Noun: place
    ('ário', SuffixCategory.NOUN_PLACE),
    ('aria', SuffixCategory.NOUN_PLACE),
    ('ório', SuffixCategory.NOUN_PLACE),
    ('eiro', SuffixCategory.NOUN_PLACE),

    # Gentílico (nationality / origin)
    ('ense', SuffixCategory.GENTILICO),
    ('ês', SuffixCategory.GENTILICO),
    ('esa', SuffixCategory.GENTILICO),
    ('ano', SuffixCategory.GENTILICO),
    ('ana', SuffixCategory.GENTILICO),

    # Collective
    ('agem', SuffixCategory.COLLECTIVE),
    ('edo', SuffixCategory.COLLECTIVE),
    ('ada', SuffixCategory.COLLECTIVE),

    # Adjective
    ('ável', SuffixCategory.ADJECTIVE),
    ('ível', SuffixCategory.ADJECTIVE),
    ('esco', SuffixCategory.ADJECTIVE),
    ('esca', SuffixCategory.ADJECTIVE),
    ('ável', SuffixCategory.ADJECTIVE),
    ('oso', SuffixCategory.ADJECTIVE),
    ('osa', SuffixCategory.ADJECTIVE),
    ('ivo', SuffixCategory.ADJECTIVE),
    ('iva', SuffixCategory.ADJECTIVE),
    ('ico', SuffixCategory.ADJECTIVE),
    ('ica', SuffixCategory.ADJECTIVE),
    ('udo', SuffixCategory.ADJECTIVE),
    ('uda', SuffixCategory.ADJECTIVE),
    ('ado', SuffixCategory.ADJECTIVE),
    ('vel', SuffixCategory.ADJECTIVE),
    ('al', SuffixCategory.ADJECTIVE),
    ('ar', SuffixCategory.ADJECTIVE),
    ('il', SuffixCategory.ADJECTIVE),

    # Diminutive
    ('zinho', SuffixCategory.DIMINUTIVE),
    ('zinha', SuffixCategory.DIMINUTIVE),
    ('inho', SuffixCategory.DIMINUTIVE),
    ('inha', SuffixCategory.DIMINUTIVE),
    ('zito', SuffixCategory.DIMINUTIVE),
    ('zita', SuffixCategory.DIMINUTIVE),

    # Augmentative
    ('alhão', SuffixCategory.AUGMENTATIVE),
    ('arrão', SuffixCategory.AUGMENTATIVE),
    ('anzil', SuffixCategory.AUGMENTATIVE),
    ('aréu', SuffixCategory.AUGMENTATIVE),
    ('ão', SuffixCategory.AUGMENTATIVE),
    ('ona', SuffixCategory.AUGMENTATIVE),
    ('aço', SuffixCategory.AUGMENTATIVE),
    ('aça', SuffixCategory.AUGMENTATIVE),

    # Pejorative
    ('orra', SuffixCategory.PEJORATIVE),
    ('astro', SuffixCategory.PEJORATIVE),
    ('eco', SuffixCategory.PEJORATIVE),
    ('elho', SuffixCategory.PEJORATIVE),
]

# Clitic pronouns with grammatical info: (form, person, number, case)
CLITIC_TABLE: Dict[str, Tuple[int, str, str]] = {
    'me': (1, 'sg', 'acc/dat'),
    'te': (2, 'sg', 'acc/dat'),
    'se': (3, 'sg', 'refl'),
    'o': (3, 'sg', 'acc'),
    'a': (3, 'sg', 'acc'),
    'lhe': (3, 'sg', 'dat'),
    'nos': (1, 'pl', 'acc/dat'),
    'vos': (2, 'pl', 'acc/dat'),
    'os': (3, 'pl', 'acc'),
    'as': (3, 'pl', 'acc'),
    'lhes': (3, 'pl', 'dat'),
    'lo': (3, 'sg', 'acc'),
    'la': (3, 'sg', 'acc'),
    'los': (3, 'pl', 'acc'),
    'las': (3, 'pl', 'acc'),
}
