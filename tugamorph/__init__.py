"""Morphological analyser for Portuguese: segmentation, verbal paradigms, clitics,
prefix stacking, compounds, syllabification and stress, with feature export.

    analyzer = PortugueseMorphAnalyzer()
    analyzer.analyze("extraordinariamente").segmentation_str()

silabificador gives the syllables and the stress. A part of speech comes from the
caller's `pos_tag` argument.
"""


from __future__ import annotations

import json
import re
from pathlib import Path
from functools import lru_cache
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Dict, List, Optional, Tuple, Any

from silabificador import stressed_index, syllabify

from tugamorph._derivation import Derivation, derive, gentilic, known_derivations, toponym
from tugamorph._ido_infinitives import ATTESTED_INFINITIVES
from tugamorph._nominal import masculine, singular, singular_candidates


# ─────────────────────────────────────────────
# Enums
# ─────────────────────────────────────────────

class MorphemeType(Enum):
    PREFIX = auto()
    ROOT = auto()
    THEMATIC_VOWEL = auto()
    TENSE_MOOD = auto()
    PERSON_NUMBER = auto()
    SUFFIX = auto()
    CLITIC = auto()
    INTERFIXE = auto()  # linking element in compounds

    def __str__(self):
        return self.name.lower()


class PrefixCategory(Enum):
    NEGATION = auto()
    REPETITION = auto()
    POSITION = auto()
    INTENSITY = auto()
    CONNECTION = auto()
    DUALITY = auto()
    QUANTITY = auto()
    SIZE = auto()
    TEMPORAL = auto()

    def __str__(self):
        return self.name.lower()


class SuffixCategory(Enum):
    ADVERB = auto()
    NOUN_ABSTRACT = auto()
    NOUN_AGENT = auto()
    NOUN_ACTION = auto()
    NOUN_PLACE = auto()
    ADJECTIVE = auto()
    DIMINUTIVE = auto()
    AUGMENTATIVE = auto()
    PEJORATIVE = auto()
    SCIENTIFIC = auto()
    GENTILICO = auto()  # nationality / origin
    COLLECTIVE = auto()

    def __str__(self):
        return self.name.lower()


class StressPattern(Enum):
    OXYTONE = auto()  # aguda: last syllable
    PAROXYTONE = auto()  # grave: penultimate (most common in PT)
    PROPAROXYTONE = auto()  # esdrúxula: antepenultimate
    UNKNOWN = auto()

    def __str__(self):
        return self.name.lower()


class CliticPosition(Enum):
    PROCLITIC = auto()  # before verb: "me disse"
    ENCLITIC = auto()  # after verb: "disse-me"
    MESOCLITIC = auto()  # inside verb: "dir-me-ia"
    NONE = auto()

    def __str__(self):
        return self.name.lower()


# ─────────────────────────────────────────────
# Data Classes
# ─────────────────────────────────────────────

@dataclass
class Morpheme:
    """A single morpheme with its type, surface form, and span."""
    form: str
    mtype: MorphemeType
    label: str = ""
    start: int = 0
    end: int = 0

    def __repr__(self):
        return f"<{self.mtype}: '{self.form}' ({self.label})>"


@dataclass
class CliticInfo:
    """Clitic pronoun details."""
    form: str
    position: CliticPosition = CliticPosition.NONE
    person: Optional[int] = None
    number: Optional[str] = None  # 'sg' or 'pl'
    case: Optional[str] = None  # 'acc', 'dat', 'refl'


@dataclass
class VerbalAnalysis:
    """Full verbal morphology decomposition."""
    conjugation_class: Optional[int] = None  # 1 (-ar), 2 (-er), 3 (-ir)
    tense_mood: str = "none"
    person: Optional[int] = None  # 1, 2, 3
    number: Optional[str] = None  # 'sg', 'pl'
    thematic_vowel: Optional[str] = None
    is_irregular: bool = False
    is_past_participle: bool = False  # True when tense_mood == "participle"
    lemma_guess: Optional[str] = None
    allomorph: Optional[str] = None  # the irregular stem variant


@dataclass
class PhonologicalFeatures:
    """Phonological properties of the word."""
    syllable_count: int = 0
    syllables: List[str] = field(default_factory=list)
    stressed_syllable_index: Optional[int] = None  # 0-indexed from start
    stress_pattern: StressPattern = StressPattern.UNKNOWN
    has_nasal_diphthong: bool = False
    has_oral_diphthong: bool = False
    has_hiatus: bool = False
    has_nasal_vowel: bool = False
    ends_in_nasal: bool = False
    has_digraph: bool = False


@dataclass
class MorphologicalAnalysis:
    """Complete morphological analysis result for a single word."""
    original: str
    normalized: str
    morphemes: List[Morpheme] = field(default_factory=list)
    prefixes: List[Tuple[str, PrefixCategory]] = field(default_factory=list)
    root: str = ""
    suffix: Optional[Tuple[str, SuffixCategory]] = None
    clitic: Optional[CliticInfo] = None
    verbal: Optional[VerbalAnalysis] = None
    phonology: PhonologicalFeatures = field(default_factory=PhonologicalFeatures)
    pos_tag: Optional[str] = None  # UPOS tag (NOUN, VERB, ADJ, ADV, etc.)

    # Character-level features
    word_length: int = 0
    vowel_count: int = 0
    consonant_count: int = 0
    is_capitalized: bool = False
    has_accent: bool = False
    has_hyphen: bool = False

    # Compound analysis
    is_compound: bool = False
    compound_parts: List[str] = field(default_factory=list)

    # Top-level lemma guess (populated for verbs and derivational words)
    lemma_guess: Optional[str] = None

    # 0 for a word that is no diminutive, 2 for pequenininho (base + -in- + -inho), 3 for a triple
    diminutive_depth: int = 0
    # The word a diminutive derives from (cafezinho -> "café"), None for any other word
    base: Optional[str] = None
    # The base and suffix of a derived word (jureboso: base Jurebes, suffix oso); None for any other word
    derivation: Optional[Derivation] = None

    def segmentation_str(self) -> str:
        """Return a human-readable morpheme segmentation like: [des]-[faz]-[er]"""
        if not self.morphemes:
            return self.normalized
        return "-".join(f"[{m.form}]" for m in self.morphemes)

    def to_feature_dict(self) -> Dict[str, Any]:
        """Flat dictionary suitable for tabular ML features."""
        d = {
            'word': self.normalized,
            'word_length': self.word_length,
            'vowel_count': self.vowel_count,
            'consonant_count': self.consonant_count,
            'is_capitalized': self.is_capitalized,
            'has_accent': self.has_accent,
            'has_hyphen': self.has_hyphen,
            'syllable_count': self.phonology.syllable_count,
            'syllables': self.phonology.syllables,
            'stressed_syllable_index': self.phonology.stressed_syllable_index,
            'stress_pattern': str(self.phonology.stress_pattern),
            'has_nasal_diphthong': self.phonology.has_nasal_diphthong,
            'has_oral_diphthong': self.phonology.has_oral_diphthong,
            'has_hiatus': self.phonology.has_hiatus,
            'n_prefixes': len(self.prefixes),
            'prefix_types': [str(p[1]) for p in self.prefixes],
            'root': self.root,
            'suffix_type': str(self.suffix[1]) if self.suffix else 'none',
            'has_clitic': self.clitic is not None and self.clitic.position != CliticPosition.NONE,
            'clitic_position': str(self.clitic.position) if self.clitic else 'none',
            'is_compound': self.is_compound,
            'n_morphemes': len(self.morphemes),
            'pos_tag': self.pos_tag,
        }
        if self.verbal:
            d.update({
                'conjugation_class': self.verbal.conjugation_class,
                'tense_mood': self.verbal.tense_mood,
                'person': self.verbal.person,
                'number': self.verbal.number,
                'thematic_vowel': self.verbal.thematic_vowel,
                'is_irregular': self.verbal.is_irregular,
                'lemma_guess': self.verbal.lemma_guess,
            })
        return d

    def to_feature_vector(self) -> List[float]:
        """Numerical vector for embedding / ML input."""
        d = self.to_feature_dict()
        vec = [
            float(d['word_length']),
            float(d['vowel_count']),
            float(d['consonant_count']),
            float(d['is_capitalized']),
            float(d['has_accent']),
            float(d['has_hyphen']),
            float(d['syllable_count']),
            float(d['has_nasal_diphthong']),
            float(d['has_oral_diphthong']),
            float(d['has_hiatus']),
            float(d['n_prefixes']),
            float(d['n_morphemes']),
            float(d['is_compound']),
            float(d.get('is_irregular', False)),
            float(d.get('conjugation_class') or 0),
            float(d.get('person') or 0),
            1.0 if d.get('number') == 'sg' else (2.0 if d.get('number') == 'pl' else 0.0),
        ]
        return vec

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_feature_dict(), ensure_ascii=False, indent=indent)

    def __repr__(self):
        parts = [f"MorphAnalysis('{self.original}')"]
        parts.append(f"  segmentation: {self.segmentation_str()}")
        if self.pos_tag:
            parts.append(f"  pos: {self.pos_tag}")
        if self.prefixes:
            parts.append(f"  prefixes: {', '.join(f'{p[0]} ({p[1]})' for p in self.prefixes)}")
        parts.append(f"  root: '{self.root}'")
        if self.suffix:
            parts.append(f"  suffix: {self.suffix[0]} ({self.suffix[1]})")
        if self.verbal and self.verbal.tense_mood != 'none':
            v = self.verbal
            parts.append(
                f"  verbal: {v.tense_mood} {v.person or '?'}{'sg' if v.number == 'sg' else 'pl' if v.number == 'pl' else '?'} (conj {v.conjugation_class or '?'})")
            if v.is_irregular:
                parts.append(f"  irregular: {v.allomorph} → {v.lemma_guess}")
        if self.clitic and self.clitic.position != CliticPosition.NONE:
            parts.append(f"  clitic: -{self.clitic.form} ({self.clitic.position})")
        syl_str = '.'.join(
            self.phonology.syllables) if self.phonology.syllables else f"{self.phonology.syllable_count} syl"
        parts.append(f"  phonology: {syl_str}, {self.phonology.stress_pattern}")
        return "\n".join(parts)


# ─────────────────────────────────────────────
# Configuration
# ─────────────────────────────────────────────

@dataclass
class AnalysisConfig:
    """Toggle components of the analysis pipeline."""
    extract_prefixes: bool = True
    extract_suffixes: bool = True
    extract_verbal: bool = True
    extract_clitics: bool = True
    extract_phonology: bool = True
    detect_compounds: bool = True
    max_prefix_stack: int = 3
    min_root_length: int = 2  # Don't strip root below this length

    pos_disambiguate: bool = True  # Use POS to break verbal vs suffix ties
    # Bases whose derived words the analyzer recognises (jureboso from "Jurebes"); see docs/derivation.md
    known_bases: Tuple[str, ...] = ()


# ─────────────────────────────────────────────
# Lexicon Data
# ─────────────────────────────────────────────

# Prefixes: ordered longest-first per category to avoid partial matches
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

# Suffixes: ordered longest-first per category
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

# A word does not begin with a consonant pair outside _ONSET_PAIRS ("lm" in "realmente" ends "real").
_VALID_ONSET = re.compile(r'[^aeiouáàâãéêíóôõú]{2}')
_ONSET_PAIRS = re.compile(r'[pbtdcgfv][lr]|ch|lh|nh|qu|gu|[sxk][tpcmn]|ps|pn|gn|mn|tm|tl|rr|ss')

# Irregular future and conditional stems: the infinitive without accent (pôr → por).
_IRREGULAR_FUTURE_STEMS = {'ter': 'ter', 'ser': 'ser', 'pôr': 'por', 'vir': 'vir'}
_FUTURE_ENDINGS = (('ei', 1, 'sg'), ('ás', 2, 'sg'), ('á', 3, 'sg'),
                   ('emos', 1, 'pl'), ('eis', 2, 'pl'), ('ão', 3, 'pl'))
_CONDITIONAL_ENDINGS = (('ia', 1, 'sg'), ('ias', 2, 'sg'), ('ia', 3, 'sg'),
                        ('íamos', 1, 'pl'), ('íeis', 2, 'pl'), ('iam', 3, 'pl'))

# vir imperfect and gerund (vinha, vindo) share no stem with the infinitive.
_VIR_WHOLE_WORDS = {
    'vinha': ('vir', 'imperf', 1, 'sg'), 'vinhas': ('vir', 'imperf', 2, 'sg'),
    'vínhamos': ('vir', 'imperf', 1, 'pl'), 'vínheis': ('vir', 'imperf', 2, 'pl'),
    'vinham': ('vir', 'imperf', 3, 'pl'), 'vindo': ('vir', 'gerund', 0, None),
}

# Verbal inflection patterns: (suffix, tense_mood, person, number, conjugation_class_filter)
# conjugation_class_filter=0 means any class
# Ordered longest-first for greedy matching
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
    ('asse', 'subj_imperf', 1, 'sg', 1),
    ('esse', 'subj_imperf', 1, 'sg', 2),
    ('isse', 'subj_imperf', 1, 'sg', 3),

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
    ('ava', 'imperf', 1, 'sg', 1),
    ('ia', 'imperf', 1, 'sg', 0),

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
    ('aria', 'conditional', 1, 'sg', 1),
    ('eria', 'conditional', 1, 'sg', 2),
    ('iria', 'conditional', 1, 'sg', 3),
    # Condicional (generic — fallback for irregular stems)
    ('ríamos', 'conditional', 1, 'pl', 0),
    ('ríeis', 'conditional', 2, 'pl', 0),
    ('riam', 'conditional', 3, 'pl', 0),
    ('rias', 'conditional', 2, 'sg', 0),
    ('ria', 'conditional', 1, 'sg', 0),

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


# ─────────────────────────────────────────────
# Main Analyzer
# ─────────────────────────────────────────────

_VERBAL_POS = frozenset({'VERB', 'AUX'})
_NOMINAL_POS = frozenset({'NOUN', 'PROPN', 'ADJ', 'ADV'})
# A caller tag from this set keeps a closed-class form out of the function-word table.
_OPEN_POS = frozenset({'NOUN', 'PROPN', 'ADJ', 'VERB', 'AUX'})

# A caller tag from this set makes the plural rules decide the lemma.
_NUMBER_POS = frozenset({'NOUN', 'ADJ'})

_CLASS_VOWEL = {1: 'a', 2: 'e', 3: 'i'}
_VOWEL_CLASS = {'a': 1, 'e': 2, 'i': 3}
_INFINITIVE_SUFFIX = {'a': 'ar', 'e': 'er', 'i': 'ir'}

# A clitic host ending in one of these lost its final r, s or z before the clitic.
_CLITIC_HOST_ENDINGS = frozenset('áêôíi')
_UNSTRESS = str.maketrans('áêôí', 'aeoi')
_RESTORED_CONSONANTS = ('r', 's', 'z')
_INFINITIVE_LEMMA_ENDINGS = ('ar', 'er', 'ir')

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


# Finite endings that plural nouns (animais, papéis) and -aria nouns (padaria) share. -as and -es
# stay out: they end the 2nd person singular of common verbs (sabes, falas) as often as a plural.
_NOUN_LIKE_ENDINGS = frozenset({'is', 'ais', 'eis', 'aria', 'eria', 'iria', 'ria'})
_PLURAL_TO_SINGULAR = (('ais', 'al'), ('éis', 'el'), ('eis', 'el'), ('óis', 'ol'), ('is', 'il'), ('s', ''))


def _reads_as_noun(word: str, ending: str) -> bool:
    """True when an untagged `word` with a noun-like verbal `ending` is a noun: its singular
    (or the word itself, for -aria) is a listed word. Without the list the ending decides."""
    if ending not in _NOUN_LIKE_ENDINGS:
        return False
    listed = _lexicon_words()
    if listed is None:
        return True
    if ending.endswith('ria'):
        return word in listed
    return any(word.endswith(plural) and word[:-len(plural)] + singular in listed
               for plural, singular in _PLURAL_TO_SINGULAR)


_FOLD = str.maketrans('áàâãéêíóôõúüç', 'aaaaeeiooouuc')


@lru_cache(maxsize=None)
def _lexicon_words() -> Optional[frozenset]:
    """The tugalex word list (Portugal), or None when the optional `tugalex` is not installed."""
    try:
        from tugalex import TugaLexicon
    except ImportError:
        return None
    return frozenset(TugaLexicon().get_wordlist("lbx"))


@lru_cache(maxsize=None)
def _bases_by_key() -> Dict[str, Tuple[str, ...]]:
    """Accent-folded key -> base words. The optional `tugalex` word list (Portugal)
    adds to DIMINUTIVE_BASES; without it only the cited list applies."""
    words = set(DIMINUTIVE_BASES)
    # A short word is too often a chance match (apito is not apo + -ito).
    words.update(w for w in _lexicon_words() or () if len(w) >= 4)
    index: Dict[str, List[str]] = {}
    for w in sorted(words, key=lambda w: (w not in DIMINUTIVE_BASES, w)):
        index.setdefault(w.translate(_FOLD), []).append(w)
    return {k: tuple(v) for k, v in index.items()}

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


class PortugueseMorphAnalyzer:
    """
    Full-featured Portuguese morphological analyzer.

    Usage:
        analyzer = PortugueseMorphAnalyzer()
        result = analyzer.analyze("extraordinariamente")
        print(result)
        print(result.to_json())

    For batch processing:
        results = analyzer.analyze_batch(["desfazer", "infelizmente", "dir-se-ia"])
    """

    def __init__(self, config: Optional[AnalysisConfig] = None):
        self.config = config or AnalysisConfig()

        self._prefixes = sorted(PREFIX_TABLE, key=lambda x: -len(x[0]))
        self._suffixes = sorted(SUFFIX_TABLE, key=lambda x: -len(x[0]))
        self._verbal = sorted(VERBAL_ENDINGS, key=lambda x: -len(x[0]))
        self._derived = known_derivations(self.config.known_bases)

        clitic_forms = sorted(CLITIC_TABLE.keys(), key=lambda x: -len(x))
        clitic_alt = '|'.join(re.escape(c) for c in clitic_forms)
        self._enclitic_re = re.compile(rf'-({clitic_alt})$')
        self._mesoclitic_re = re.compile(
            rf'^([^-]+)-({clitic_alt})-([^-]+)$'
        )

        # Word stems that must not lose the listed prefixes ("biologia" is not bi+ologia).
        self._prefix_block_stems: Dict[str, set] = {
            'bio': {'bi'},  # biologia, biológico, biólogo…
            'impos': {'pos'},  # impossibilidade, impossível…
            'diss': {'dis', 'di'},  # disse, disseram, dissertação…
            'disc': {'dis', 'di'},  # disco, discurso…
            'diz': {'di'},  # dizer, dizemos…
            'dir': {'di'},  # director, direito…
            'come': {'com', 'co'},  # comer, comércio, comida…
            'comi': {'com', 'co'},
            'comer': {'com', 'co'},
            'comê': {'com', 'co'},  # comêssemos, comêsseis…
            'perig': {'peri', 'per', 'pe'},  # perigoso, perigo…
            'anim': {'an', 'a'},  # animal…
            'and': {'an', 'a'},  # andar…
            'ante': {'ante', 'an', 'a'},  # antes (the word itself)
            'corr': {'cor', 'co'},  # correr, correndo, corresse, corrida… (cor/co are not prefixes here)
        }

        # word → (lemma, tense_mood, person, number); skips the prefix and stem heuristics
        self._irregular_whole_words: Dict[str, Tuple[str, str, Optional[int], Optional[str]]] = {
            'disse': ('dizer', 'pret_perf', 1, 'sg'),
            'dissemos': ('dizer', 'pret_perf', 1, 'pl'),
            'disseram': ('dizer', 'pret_perf', 3, 'pl'),
            'disseste': ('dizer', 'pret_perf', 2, 'sg'),
            'dissesse': ('dizer', 'subj_imperf', 1, 'sg'),
            'disséssemos': ('dizer', 'subj_imperf', 1, 'pl'),
            'fui': ('ser/ir', 'pret_perf', 1, 'sg'),
            'foi': ('ser/ir', 'pret_perf', 3, 'sg'),
            'fomos': ('ser/ir', 'pret_perf', 1, 'pl'),
            'foram': ('ser/ir', 'pret_perf', 3, 'pl'),
            'fosse': ('ser/ir', 'subj_imperf', 1, 'sg'),
            'fôssemos': ('ser/ir', 'subj_imperf', 1, 'pl'),
            'fossem': ('ser/ir', 'subj_imperf', 3, 'pl'),
            'sou': ('ser', 'pres_ind', 1, 'sg'),
            'somos': ('ser', 'pres_ind', 1, 'pl'),
            'é': ('ser', 'pres_ind', 3, 'sg'),
            'era': ('ser', 'imperf', 1, 'sg'),
            'éramos': ('ser', 'imperf', 1, 'pl'),
            'eram': ('ser', 'imperf', 3, 'pl'),
            'estive': ('estar', 'pret_perf', 1, 'sg'),
            'estivemos': ('estar', 'pret_perf', 1, 'pl'),
            'estiveram': ('estar', 'pret_perf', 3, 'pl'),
            'tive': ('ter', 'pret_perf', 1, 'sg'),
            'tivemos': ('ter', 'pret_perf', 1, 'pl'),
            'tiveram': ('ter', 'pret_perf', 3, 'pl'),
            'tenho': ('ter', 'pres_ind', 1, 'sg'),
            'fiz': ('fazer', 'pret_perf', 1, 'sg'),
            'fizemos': ('fazer', 'pret_perf', 1, 'pl'),
            'fizeram': ('fazer', 'pret_perf', 3, 'pl'),
            'fez': ('fazer', 'pret_perf', 3, 'sg'),
            'trouxe': ('trazer', 'pret_perf', 1, 'sg'),
            'trouxemos': ('trazer', 'pret_perf', 1, 'pl'),
            'trouxeram': ('trazer', 'pret_perf', 3, 'pl'),
            'pude': ('poder', 'pret_perf', 1, 'sg'),
            'pudemos': ('poder', 'pret_perf', 1, 'pl'),
            'puderam': ('poder', 'pret_perf', 3, 'pl'),
            'quis': ('querer', 'pret_perf', 1, 'sg'),
            **_VIR_WHOLE_WORDS,
            **{stem + end: (lemma, tm, per, num)
               for lemma, stem in _IRREGULAR_FUTURE_STEMS.items()
               for tm, endings in (('fut_ind', _FUTURE_ENDINGS), ('conditional', _CONDITIONAL_ENDINGS))
               for end, per, num in endings},
            'quisemos': ('querer', 'pret_perf', 1, 'pl'),
            'quiseram': ('querer', 'pret_perf', 3, 'pl'),
            'soube': ('saber', 'pret_perf', 1, 'sg'),
            'soubemos': ('saber', 'pret_perf', 1, 'pl'),
            'souberam': ('saber', 'pret_perf', 3, 'pl'),
            'pus': ('pôr', 'pret_perf', 1, 'sg'),
            'pusemos': ('pôr', 'pret_perf', 1, 'pl'),
            'puseram': ('pôr', 'pret_perf', 3, 'pl'),
            'coube': ('caber', 'pret_perf', 1, 'sg'),
            'coubemos': ('caber', 'pret_perf', 1, 'pl'),
            'couberam': ('caber', 'pret_perf', 3, 'pl'),
            'houve': ('haver', 'pret_perf', 3, 'sg'),
            'houvemos': ('haver', 'pret_perf', 1, 'pl'),
            'houveram': ('haver', 'pret_perf', 3, 'pl'),
            'vim': ('vir', 'pret_perf', 1, 'sg'),
            'viemos': ('vir', 'pret_perf', 1, 'pl'),
            'vieram': ('vir', 'pret_perf', 3, 'pl'),
            'vou': ('ir', 'pres_ind', 1, 'sg'),
            'vai': ('ir', 'pres_ind', 3, 'sg'),
            'vamos': ('ir', 'pres_ind', 1, 'pl'),
            'vão': ('ir', 'pres_ind', 3, 'pl'),
            # vir — present, preterite (high-frequency gaps)
            'vem': ('vir', 'pres_ind', 3, 'sg'),
            'vêm': ('vir', 'pres_ind', 3, 'pl'),
            'venho': ('vir', 'pres_ind', 1, 'sg'),
            'vens': ('vir', 'pres_ind', 2, 'sg'),
            'vimos': ('vir', 'pret_perf', 1, 'pl'),
            'veio': ('vir', 'pret_perf', 3, 'sg'),
            'vieste': ('vir', 'pret_perf', 2, 'sg'),
            'vieram': ('vir', 'pret_perf', 3, 'pl'),
            'viesse': ('vir', 'subj_imperf', 1, 'sg'),
            'viéssemos': ('vir', 'subj_imperf', 1, 'pl'),
            # pôr — present
            'ponho': ('pôr', 'pres_ind', 1, 'sg'),
            'pões': ('pôr', 'pres_ind', 2, 'sg'),
            'põe': ('pôr', 'pres_ind', 3, 'sg'),
            'pomos': ('pôr', 'pres_ind', 1, 'pl'),
            'põem': ('pôr', 'pres_ind', 3, 'pl'),
            'pôs': ('pôr', 'pret_perf', 3, 'sg'),
            'puseste': ('pôr', 'pret_perf', 2, 'sg'),
            'pusesse': ('pôr', 'subj_imperf', 1, 'sg'),
            # querer — subjunctive/imperfect gaps
            'quisesse': ('querer', 'subj_imperf', 1, 'sg'),
            'quisera': ('querer', 'imperf_subj_fut', 1, 'sg'),
            'quero': ('querer', 'pres_ind', 1, 'sg'),
            'quer': ('querer', 'pres_ind', 3, 'sg'),
            'queremos': ('querer', 'pres_ind', 1, 'pl'),
            'querem': ('querer', 'pres_ind', 3, 'pl'),
            # saber — subjunctive gaps
            'soubesse': ('saber', 'subj_imperf', 1, 'sg'),
            'sei': ('saber', 'pres_ind', 1, 'sg'),
            # poder — subjunctive
            'pudesse': ('poder', 'subj_imperf', 1, 'sg'),
            'posso': ('poder', 'pres_ind', 1, 'sg'),
            'pode': ('poder', 'pres_ind', 3, 'sg'),
            'podem': ('poder', 'pres_ind', 3, 'pl'),
            # caber — subjunctive
            'coubesse': ('caber', 'subj_imperf', 1, 'sg'),
            # haver — present
            'hei': ('haver', 'pres_ind', 1, 'sg'),
            'há': ('haver', 'pres_ind', 3, 'sg'),
            # ter — more forms
            'temos': ('ter', 'pres_ind', 1, 'pl'),
            'têm': ('ter', 'pres_ind', 3, 'pl'),
            'tem': ('ter', 'pres_ind', 3, 'sg'),
            'tivesse': ('ter', 'subj_imperf', 1, 'sg'),
            # estar — present
            'estou': ('estar', 'pres_ind', 1, 'sg'),
            'está': ('estar', 'pres_ind', 3, 'sg'),
            'estamos': ('estar', 'pres_ind', 1, 'pl'),
            'estão': ('estar', 'pres_ind', 3, 'pl'),
            'esteve': ('estar', 'pret_perf', 3, 'sg'),
            'estivesse': ('estar', 'subj_imperf', 1, 'sg'),
            # ser — more forms
            'és': ('ser', 'pres_ind', 2, 'sg'),
            'são': ('ser', 'pres_ind', 3, 'pl'),
            'foste': ('ser/ir', 'pret_perf', 2, 'sg'),
            'fostes': ('ser/ir', 'pret_perf', 2, 'pl'),
            'seja': ('ser', 'subj_pres', 3, 'sg'),
            # fazer — subjunctive
            'fizesse': ('fazer', 'subj_imperf', 1, 'sg'),
            'faço': ('fazer', 'pres_ind', 1, 'sg'),
            'faz': ('fazer', 'pres_ind', 3, 'sg'),
            'fazemos': ('fazer', 'pres_ind', 1, 'pl'),
            'fazem': ('fazer', 'pres_ind', 3, 'pl'),
            # dizer — present
            'digo': ('dizer', 'pres_ind', 1, 'sg'),
            'diz': ('dizer', 'pres_ind', 3, 'sg'),
            'dizemos': ('dizer', 'pres_ind', 1, 'pl'),
            'dizem': ('dizer', 'pres_ind', 3, 'pl'),
            'disseste': ('dizer', 'pret_perf', 2, 'sg'),
            # trazer — present
            'trago': ('trazer', 'pres_ind', 1, 'sg'),
            'traz': ('trazer', 'pres_ind', 3, 'sg'),
            'trazemos': ('trazer', 'pres_ind', 1, 'pl'),
            'trazem': ('trazer', 'pres_ind', 3, 'pl'),
            'trouxeste': ('trazer', 'pret_perf', 2, 'sg'),
            # correr — generic ending "remos" beats "emos" by length; pin common forms
            'corremos': ('correr', 'pres_ind', 1, 'pl'),
            'correm': ('correr', 'pres_ind', 3, 'pl'),
            'corre': ('correr', 'pres_ind', 3, 'sg'),
        }

    def analyze(self, word: str, pos_tag: Optional[str] = None) -> MorphologicalAnalysis:
        """Analyze one word. A caller-supplied `pos_tag` (UPOS) is trusted for tiebreaking."""
        original = word.strip()
        normalized = original.lower()

        result = MorphologicalAnalysis(
            original=original,
            normalized=normalized,
            word_length=len(normalized),
            vowel_count=sum(1 for c in normalized if c in VOWELS),
            consonant_count=sum(1 for c in normalized if c in CONSONANTS),
            is_capitalized=original[0].isupper() if original else False,
            has_accent=any(c in ACCENTED_VOWELS for c in normalized),
            has_hyphen='-' in normalized,
        )

        working = normalized

        # A tag the analyzer guesses itself only labels the result. One bare word gives no
        # context: the guess calls "cantado" nominal and "geometria" verbal.
        pos_trusted = pos_tag is not None
        if not pos_trusted:
            pos_tag = self._guess_pos(original)
        result.pos_tag = pos_tag

        # 0. Irregular whole words short-circuit everything
        whole = self._irregular_whole_words.get(working)
        # A NOUN or ADJ tag skips the verb table: vinhas is a plural there, not a form of vir.
        if whole and not (pos_trusted and pos_tag in _NUMBER_POS):
            lemma, tm, per, num = whole
            result.verbal = VerbalAnalysis(
                tense_mood=tm,
                person=per,
                number=num,
                is_irregular=True,
                lemma_guess=lemma,
                allomorph=working,
            )
            result.root = working
            result.lemma_guess = lemma
            result.morphemes.append(Morpheme(working, MorphemeType.ROOT, label=f'irregular:{lemma}'))
            if self.config.extract_phonology:
                result.phonology = self._extract_phonology(normalized)
            return result

        # A closed-class word is never cut. A caller tag picks its reading, and an open-class
        # tag ("para" as VERB) leaves the word to the stem tables.
        readings = _function_words().get(working)
        if readings and not (pos_trusted and pos_tag in _OPEN_POS):
            upos, lemma = next((r for r in readings if r[0] == pos_tag), readings[0])
            result.pos_tag = upos if not pos_trusted else pos_tag
            result.root = working
            result.lemma_guess = lemma
            result.morphemes.append(Morpheme(working, MorphemeType.ROOT, label='function_word'))
            if self.config.extract_phonology:
                result.phonology = self._extract_phonology(normalized)
            return result

        # A word derived from a caller-supplied base is its own lemma.
        derived = self._derived.get(working)
        if derived:
            return self._derived_result(result, derived, pos_trusted)

        # 1. Clitics (mesoclitic first, then enclitic)
        if self.config.extract_clitics:
            working = self._extract_clitics(working, result)

        # 2. Compound detection (hyphenated)
        if self.config.detect_compounds and '-' in working:
            parts = working.split('-')
            if len(parts) >= 2 and all(len(p) >= 2 for p in parts):
                result.is_compound = True
                result.compound_parts = parts
                # the last part is the head
                for p in parts[:-1]:
                    result.morphemes.append(Morpheme(p, MorphemeType.ROOT, label='compound_part'))
                    result.morphemes.append(Morpheme('-', MorphemeType.INTERFIXE, label='hyphen'))
                working = parts[-1]  # analyze the head

        whole_word = working

        # 3. Prefixes (stacking up to max)
        # A listed diminutive base is a whole word: irmã is not ir- + mã.
        if self.config.extract_prefixes and not self._find_diminutive(working):
            working = self._extract_prefixes(working, result)

        # Acordo Ortográfico Base XVI 2.º a: after a vowel-final prefix, r and s double
        # (antirreligioso, antissemita); pre-, com-, ex-, im-, endo-, re- and a- do not.
        base_word = None
        if result.prefixes and result.prefixes[-1][0] in _DOUBLING_PREFIXES and working[:2] in ('rr', 'ss'):
            base_word = working[1:]

        # A known infinitive is its own lemma, whatever the stem tables say.
        infinitive = whole_word if whole_word in ATTESTED_INFINITIVES or whole_word in _OTHER_INFINITIVES else None

        # 4. Irregular check (stem-based, not whole-word — those were caught in step 0)
        irr_found = self._check_irregular(working, result)

        # 5+6. Longest match wins between suffix and verbal ending. A trusted tag
        # (VERB/AUX → verbal, NOUN/PROPN/ADJ/ADV → suffix) overrides length.
        suffix_found = False
        diminutive = None
        verb_found = False
        if not irr_found:
            diminutive = self._find_diminutive(working) if self.config.extract_suffixes else None
            if diminutive:
                sfx_match = (diminutive[0], SuffixCategory.DIMINUTIVE)
            else:
                sfx_match = self._find_suffix(working) if self.config.extract_suffixes else None
            vrb_match = self._find_verbal(working) if self.config.extract_verbal else None

            tag_decides = pos_trusted and self.config.pos_disambiguate
            # A noun, adjective or adverb tag, or a noun-like ending on a listed noun, is no evidence of a verb.
            if vrb_match and ((tag_decides and pos_tag in _NOMINAL_POS)
                              or (not pos_trusted and _reads_as_noun(working, vrb_match[0]))):
                vrb_match = None

            sfx_len = len(sfx_match[0]) if sfx_match else 0
            vrb_len = len(vrb_match[0]) if vrb_match else 0

            pos_prefers_verbal = tag_decides and pos_tag in _VERBAL_POS
            pos_prefers_nominal = tag_decides and pos_tag in _NOMINAL_POS

            if pos_prefers_verbal and vrb_len > 0:
                self._apply_verbal(vrb_match, result)
                verb_found = True
            elif pos_prefers_nominal and sfx_len > 0:
                result.suffix = sfx_match
                suffix_found = True
            elif sfx_len > vrb_len:
                result.suffix = sfx_match
                suffix_found = True
            elif vrb_len > 0:  # verbal wins ties
                self._apply_verbal(vrb_match, result)
                verb_found = True

        # 7. What remains is the root
        root = working
        if verb_found and result.verbal and result.verbal.tense_mood != 'none':
            _ending = ''
            for ending, tm, per, num, conj in self._verbal:
                if working.endswith(ending):
                    _ending = ending
                    root = working[:-len(ending)]
                    # The root's last vowel is the thematic vowel only when it fits the known
                    # class, or when the class is unknown. "unci" in "anunciada" keeps its 'i'.
                    verbal = result.verbal
                    tv = root[-1] if root and root[-1] in 'aei' else None
                    if tv and (verbal.conjugation_class in (None, 0)
                               or tv == _CLASS_VOWEL.get(verbal.conjugation_class)):
                        verbal.thematic_vowel = tv
                        if verbal.conjugation_class in (None, 0):
                            verbal.conjugation_class = _VOWEL_CLASS[tv]
                        root = root[:-1]
                        result.morphemes.append(Morpheme(root, MorphemeType.ROOT, label='verbal_root'))
                        result.morphemes.append(Morpheme(tv, MorphemeType.THEMATIC_VOWEL))
                    else:
                        result.morphemes.append(Morpheme(root, MorphemeType.ROOT, label='verbal_root'))
                    result.morphemes.append(Morpheme(ending, MorphemeType.TENSE_MOOD, label=result.verbal.tense_mood))
                    break
            if result.verbal.tense_mood == 'participle':
                result.verbal.is_past_participle = True
            # Regular verbs: the lemma is prefixes + root + infinitive vowel. The vowel can
            # be baked into the ending ("avam"), so it falls back to the conjugation class.
            if not result.verbal.is_irregular:
                tv = result.verbal.thematic_vowel
                if tv is None and result.verbal.conjugation_class:
                    tv = _CLASS_VOWEL.get(result.verbal.conjugation_class)
                # The -ia imperfect looks like many nouns (garantia, mania): lemmatize
                # it only when the caller tagged the word VERB or AUX.
                untagged_ia = (_ending in _IA_IMPERFECT
                               and not (pos_trusted and pos_tag in ('VERB', 'AUX')))
                ambiguous = _ending in _CLASS_AMBIGUOUS_ENDINGS
                if not untagged_ia and (ambiguous or tv in _INFINITIVE_SUFFIX):
                    stem = ''.join(p[0] for p in result.prefixes) + root
                    if ambiguous:
                        # "comida" is from "comer", "partida" from "partir": the stem picks the
                        # class. A lemma is set only when exactly one candidate is attested.
                        candidates = {2: stem + 'er', 3: stem + 'ir'}
                        hits = [c for c, w in candidates.items() if w in ATTESTED_INFINITIVES]
                        if len(hits) == 1:
                            result.verbal.conjugation_class = hits[0]
                            result.verbal.lemma_guess = candidates[hits[0]]
                        else:
                            result.verbal.conjugation_class = None
                    else:
                        result.verbal.lemma_guess = stem + _INFINITIVE_SUFFIX[tv]
        elif irr_found:
            result.morphemes.append(
                Morpheme(working, MorphemeType.ROOT, label=f'irregular:{result.verbal.lemma_guess}'))
            root = working
        elif suffix_found and result.suffix:
            sfx_form = result.suffix[0]
            root = working[:-len(sfx_form)] if working.endswith(sfx_form) else working
            inner_sfx = diminutive[2] if diminutive else ()
            if inner_sfx:
                # -olo drops the vowel of the -inho under it: livr-inh-olo
                root = root[:-sum(len(i) for i in inner_sfx) + (1 if sfx_form in ('olo', 'ola') else 0)]
            result.morphemes.append(Morpheme(root, MorphemeType.ROOT, label='derivational_root'))
            for inner in reversed(inner_sfx):
                result.morphemes.append(Morpheme(inner, MorphemeType.SUFFIX, label=str(SuffixCategory.DIMINUTIVE)))
            result.morphemes.append(Morpheme(sfx_form, MorphemeType.SUFFIX, label=str(result.suffix[1])))
            if diminutive:
                result.lemma_guess = result.base = diminutive[1]
                result.diminutive_depth = 1 + len(diminutive[2])
            elif result.suffix[1] in _LEMMA_CATS and root:
                # UD: an adverb in -mente is its own lemma, and `root` keeps the adjective stem.
                result.lemma_guess = whole_word if sfx_form == 'mente' else root
        else:
            result.morphemes.append(Morpheme(working, MorphemeType.ROOT, label='root'))

        result.root = root

        if infinitive:
            result.lemma_guess = infinitive
            if result.verbal:
                result.verbal.lemma_guess = infinitive
        elif result.verbal and result.verbal.lemma_guess:
            result.lemma_guess = result.verbal.lemma_guess
        elif base_word:
            result.lemma_guess = base_word  # replaces the stem lemma, which kept both letters

        nominal_lemma = self._nominal_lemma(normalized, pos_tag, pos_trusted, result)
        if nominal_lemma:
            result.lemma_guess = nominal_lemma

        if self.config.extract_phonology:
            result.phonology = self._extract_phonology(normalized)

        return result

    def _derived_result(self, result: MorphologicalAnalysis, derived: Derivation,
                        pos_trusted: bool) -> MorphologicalAnalysis:
        word = result.normalized
        stem = word[:-len(derived.suffix)] if word.endswith(derived.suffix) else word
        result.derivation = derived
        result.base = derived.base
        result.root = stem
        result.lemma_guess = word
        if not pos_trusted:
            result.pos_tag = derived.pos
        result.morphemes.append(Morpheme(stem, MorphemeType.ROOT, label='derivational_root'))
        category = derived.category
        label = category or 'verb'
        result.morphemes.append(Morpheme(derived.suffix, MorphemeType.SUFFIX, label=label))
        if category:
            result.suffix = (derived.suffix, SuffixCategory[category.upper()])
        if self.config.extract_phonology:
            result.phonology = self._extract_phonology(word)
        return result

    @staticmethod
    def _nominal_lemma(word: str, pos_tag: Optional[str], trusted: bool,
                       result: MorphologicalAnalysis) -> Optional[str]:
        """The lemma of a noun or adjective, or None to keep the analysis lemma.

        A caller tag NOUN or ADJ decides: the lemma is the singular, and for an ADJ the masculine,
        never a cut root. An untagged word is a plural only when its singular is a listed word, the
        word is no listed word, and no listed infinitive reads it as a verb.
        """
        listed = _lexicon_words()
        if trusted:
            if pos_tag not in _NUMBER_POS:
                return None
            # A compound takes the singular of each part (nacionais-comunistas).
            lemma = '-'.join(singular(part, listed) for part in word.split('-') if part)
            return masculine(lemma, listed) if pos_tag == 'ADJ' else lemma
        if '-' in word:
            return None
        if listed is None or word in listed:
            return None
        verbal = result.verbal
        if verbal and verbal.lemma_guess and (verbal.lemma_guess in listed
                                              or verbal.lemma_guess in ATTESTED_INFINITIVES):
            return None
        return next((c for c in singular_candidates(word, listed) if c in listed), None)

    def analyze_batch(self, words: List[str]) -> List[MorphologicalAnalysis]:
        """Analyze a list of words."""
        return [self.analyze(w) for w in words]

    def segment(self, word: str) -> str:
        """Return the segmentation string, like ``[des]-[faz]-[er]``."""
        return self.analyze(word).segmentation_str()

    def lemmatize(self, word: str, pos_tag: Optional[str] = None) -> str:
        """Return the infinitive for a verb (``cantavam`` → ``cantar``), the singular for a NOUN
        and the masculine singular for an ADJ (``primeiras`` → ``primeiro``), the form of a
        ``-mente`` adverb, the derivational root for another suffixed word, else the root or *word*."""
        result = self.analyze(word, pos_tag=pos_tag)
        return result.lemma_guess or result.root or word

    @staticmethod
    def _apply_verbal(vrb_match: Tuple, result: MorphologicalAnalysis):
        ending, tense_mood, person, number, conj_class = vrb_match
        if result.verbal is None:
            result.verbal = VerbalAnalysis()
        result.verbal.tense_mood = tense_mood
        result.verbal.person = person if person > 0 else None
        result.verbal.number = number if number else None
        result.verbal.conjugation_class = conj_class if conj_class > 0 else None

    def analyze_sentence(self, sentence: str) -> List[MorphologicalAnalysis]:
        """Analyze each word with the heuristic tag of `_guess_pos`."""
        return [self.analyze(tok, pos_tag=self._guess_pos(tok))
                for tok in re.findall(r'\b\w+\b', sentence)]

    @staticmethod
    def _guess_pos(word: str) -> str:
        """Heuristic UPOS guess from closed-class words and suffixes."""
        lower = word.lower()
        if not word.isalnum():
            return "PUNCT"
        if word.isdigit():
            return "NUM"
        if lower in _FUNCTION_WORDS:
            return _FUNCTION_WORDS[lower]
        for suffix, tag in _POS_SUFFIX_RULES:
            if lower.endswith(suffix) and len(lower) > len(suffix):
                return tag
        if word[0].isupper() and len(word) > 1 and word[1:].islower():
            return "PROPN"
        return "NOUN"

    @staticmethod
    def _clitic_info(form: str, position: CliticPosition) -> CliticInfo:
        person, number, case = CLITIC_TABLE[form]
        return CliticInfo(form=form, position=position, person=person, number=number, case=case)

    def _extract_clitics(self, word: str, result: MorphologicalAnalysis) -> str:
        """Strip a mesoclitic ("dir-se-ia" → "diria") or enclitic ("disse-lhe") pronoun."""
        meso = self._mesoclitic_re.match(word)
        if meso:
            pre, clitic_form, post = meso.groups()
            result.clitic = self._clitic_info(clitic_form, CliticPosition.MESOCLITIC)
            result.morphemes.append(Morpheme(clitic_form, MorphemeType.CLITIC, label='mesoclitic'))
            reconstructed = self._restore_host(pre, post)
            return self._host_with_known_lemma(reconstructed, result)

        enc = self._enclitic_re.search(word)
        if enc:
            clitic_form = enc.group(1)
            result.clitic = self._clitic_info(clitic_form, CliticPosition.ENCLITIC)
            result.morphemes.append(Morpheme(clitic_form, MorphemeType.CLITIC, label='enclitic'))
            host = word[:enc.start()]
            if clitic_form == 'nos' and host.endswith('mo') and host[-3:-2] in _INFINITIVE_SUFFIX:
                # "encontramo-nos": the 1pl -mos lost its -s; the thematic vowel gives the class.
                host = host[:-3] + _INFINITIVE_SUFFIX[host[-3]]
            else:
                host = self._restore_host(host, '')
            return self._host_with_known_lemma(host, result)

        return word

    def _host_with_known_lemma(self, host: str, result: MorphologicalAnalysis) -> str:
        known = self._irregular_whole_words.get(host)
        if known:
            lemma, tm, per, num = known
            result.verbal = VerbalAnalysis(
                tense_mood=tm, person=per, number=num,
                is_irregular=True, lemma_guess=lemma, allomorph=host,
            )
        return host

    def _restore_host(self, host: str, ending: str) -> str:
        """Rebuild a clitic host: "dá" + "lo" → "dar", "dá" + "lo" + "ei" → "darei".

        Each dropped consonant is tried in turn. The -r candidate needs only a verbal
        reading with an infinitive lemma. The -s and -z candidates must also lemmatize to
        an attested infinitive, because the analyzer gives a lemma to nearly any stem.
        With no accepted candidate the accent stays, so the analyzer gives no lemma.
        """
        if host[-1:] not in _CLITIC_HOST_ENDINGS:
            return host + ending
        stripped = host.translate(_UNSTRESS)
        for consonant in _RESTORED_CONSONANTS:
            candidate = stripped + consonant + ending
            found = self.analyze(candidate)
            lemma = found.lemma_guess
            if not (found.verbal and lemma and lemma.endswith(_INFINITIVE_LEMMA_ENDINGS)):
                continue
            if consonant == 'r' or lemma in ATTESTED_INFINITIVES or lemma in _OTHER_INFINITIVES:
                return candidate
        return host + 'r' + ending

    def _extract_prefixes(self, word: str, result: MorphologicalAnalysis) -> str:
        """Strip up to max_prefix_stack prefixes, longest first, honouring the block stems."""
        remaining = word
        for _ in range(self.config.max_prefix_stack):
            matched = False
            for prefix, cat in self._prefixes:
                if remaining.startswith(prefix) and len(remaining) - len(prefix) >= self.config.min_root_length:
                    rest = remaining[len(prefix):]
                    if _VALID_ONSET.fullmatch(rest[:2]) and not _ONSET_PAIRS.fullmatch(rest[:2]):
                        continue
                    # "real" + -mente: what stays before -mente needs a stem of 3 letters.
                    if rest.endswith('mente') and len(rest) > 5 and len(rest) - 5 < 3:
                        continue
                    if any(word.startswith(stem) and prefix in blocked
                           for stem, blocked in self._prefix_block_stems.items()):
                        continue
                    result.prefixes.append((prefix, cat))
                    result.morphemes.append(Morpheme(prefix, MorphemeType.PREFIX, label=str(cat)))
                    remaining = rest
                    matched = True
                    break
            if not matched:
                break
        return remaining

    def _check_irregular(self, word: str, result: MorphologicalAnalysis) -> bool:
        """Match a known irregular stem, longest first, followed by an ending of its paradigm."""
        candidates = sorted((st for st in IRREGULAR_STEMS if word.startswith(st)), key=len, reverse=True)
        for stem in candidates:
            if len(word) <= len(stem) + 6:
                if word[len(stem):] not in IRREGULAR_STEM_ENDINGS.get(stem, frozenset()):
                    continue
                lemma, tense_ctx = IRREGULAR_STEMS[stem]
                if result.verbal is None:
                    result.verbal = VerbalAnalysis()
                result.verbal.is_irregular = True
                result.verbal.lemma_guess = lemma
                result.verbal.allomorph = stem
                result.verbal.tense_mood = tense_ctx
                return True
        return False

    def _find_verbal(self, word: str) -> Optional[Tuple[str, str, int, str, int]]:
        """Return the longest matching VERBAL_ENDINGS entry, or None."""
        for entry in self._verbal:
            ending = entry[0]
            if word.endswith(ending) and len(word) - len(ending) >= self.config.min_root_length:
                return entry
        return None

    @staticmethod
    def _find_diminutive(word: str) -> Optional[Tuple[str, str, Tuple[str, ...]]]:
        """Return (suffix, base, inner suffixes) when `word` is a base plus diminutive suffixes.

        The base may drop its final vowel (gato, gatinho) and may lose an accent or a
        cedilla (café, cafezinho; moça, mocita). The inner suffixes of a stack come
        outermost first (pequen-in-inho gives ('in',)).
        """
        verified = _verified_diminutives()
        if word in verified:
            base = verified[word]
            if base:
                return next((sfx, base, ()) for sfx in _DIMINUTIVE_SUFFIXES if word.endswith(sfx))
        lexicon = word not in verified
        for sfx in _DIMINUTIVE_SUFFIXES + ('olo', 'ola'):
            if word.endswith(sfx):
                found = PortugueseMorphAnalyzer._resolve_diminutive(
                    word[:-len(sfx)], sfx, lexicon and sfx in _LEXICON_SUFFIXES, sfx in ('olo', 'ola'))
                if found:
                    return sfx, found[0], found[1]
        return None

    @staticmethod
    def _resolve_diminutive(stem: str, sfx: str, lexicon: bool, stacked_only: bool):
        """Find the base under `stem` after outer suffix `sfx`; returns (base, inner suffixes).

        A stack is tried before the single reading: pequenino is a base word too.
        """
        bases = _bases_by_key()
        folded = stem.translate(_FOLD)
        if stacked_only:
            folded += sfx[-1]  # -olo follows -inho and drops its vowel: bolinh + olo
        for inner in _INNER.get(sfx, ()):
            if not folded.endswith(inner):
                continue
            rest = folded[:-len(inner)]
            if inner in ('in', 'it'):
                for vowel in _base_endings(sfx)[:1]:
                    found = PortugueseMorphAnalyzer._base(bases, rest + vowel, lexicon)
                    if found:
                        return found, (inner,)
            else:
                found = PortugueseMorphAnalyzer._resolve_diminutive(rest, inner, lexicon, False)
                if found:
                    return found[0], (inner,) + found[1]
        if stacked_only:
            return None
        if any(c in 'áéíóúâêô' for c in stem[-3:]) and sfx not in _DIRECT:
            return None  # proparoxytone: político, música
        for vowel in _base_endings(sfx):
            found = PortugueseMorphAnalyzer._base(bases, folded + vowel, lexicon)
            if found:
                return found, ()
        return None

    @staticmethod
    def _base(bases, key: str, lexicon: bool) -> Optional[str]:
        """The cited base for `key`; any word of the tugalex list when `lexicon` is true."""
        # c and g keep their sound before -i- as qu and gu (pouco, pouquinho; amigo, amiguinho)
        keys = [key] + [key[:-3] + hard + key[-1] for soft, hard in (('qu', 'c'), ('gu', 'g'))
                        if key[-3:-1] == soft]
        for k in keys:
            for word in bases.get(k, ()):
                if lexicon or word in DIMINUTIVE_BASES:
                    return word
        return None

    def _find_suffix(self, word: str) -> Optional[Tuple[str, SuffixCategory]]:
        """Return the longest matching SUFFIX_TABLE entry, or None."""
        for sfx, cat in self._suffixes:
            if word.endswith(sfx) and len(word) - len(sfx) >= self.config.min_root_length:
                return (sfx, cat)
        return None

    def _extract_phonology(self, word: str) -> PhonologicalFeatures:
        """Syllables, stress and sound-class flags read from the spelling."""
        feats = PhonologicalFeatures()

        feats.syllables = syllabify(word)
        feats.syllable_count = len(feats.syllables)
        if feats.syllables:
            index = stressed_index(word)
            feats.stressed_syllable_index = index
            from_end = feats.syllable_count - 1 - index
            feats.stress_pattern = (StressPattern.OXYTONE, StressPattern.PAROXYTONE)[from_end] \
                if from_end < 2 else StressPattern.PROPAROXYTONE

        feats.has_nasal_diphthong = bool(NASAL_DIPHTHONGS.search(word))
        feats.has_oral_diphthong = bool(ORAL_DIPHTHONGS.search(word))

        # Hiatus: two adjacent vowels that are no diphthong
        for i in range(len(word) - 1):
            if word[i] in VOWELS and word[i + 1] in VOWELS:
                pair = word[i:i + 2]
                if not ORAL_DIPHTHONGS.match(pair) and not NASAL_DIPHTHONGS.match(pair):
                    feats.has_hiatus = True
                    break

        feats.has_nasal_vowel = 'ã' in word or 'õ' in word
        feats.ends_in_nasal = word.endswith(('m', 'n', 'ão', 'ãe', 'õe'))
        feats.has_digraph = any(d in word for d in DIGRAPHS)

        return feats


# ─────────────────────────────────────────────
# Module-level convenience API
# ─────────────────────────────────────────────

_default_analyzer: Optional[PortugueseMorphAnalyzer] = None


def _get_analyzer() -> PortugueseMorphAnalyzer:
    global _default_analyzer
    if _default_analyzer is None:
        _default_analyzer = PortugueseMorphAnalyzer()
    return _default_analyzer


def lemmatize_word(word: str, pos_tag: Optional[str] = None) -> str:
    """Return `PortugueseMorphAnalyzer.lemmatize(word)` from a shared default analyzer."""
    return _get_analyzer().lemmatize(word, pos_tag=pos_tag)


def is_past_participle(word: str) -> bool:
    """Return True when *word* reads as a past participle (``anunciada``, ``aprovado``)."""
    result = _get_analyzer().analyze(word)
    return bool(result.verbal and result.verbal.is_past_participle)
