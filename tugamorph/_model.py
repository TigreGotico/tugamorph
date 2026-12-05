"""Enums and dataclasses of a morphological analysis."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import auto, Enum
from typing import Any, Dict, List, Optional, Tuple

from tugamorph._derivation import Derivation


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
