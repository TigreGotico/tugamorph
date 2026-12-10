"""Morphological analyser for Portuguese: segmentation, verbal paradigms, clitics,
prefix stacking, compounds, syllabification and stress, with feature export.

    analyzer = PortugueseMorphAnalyzer()
    analyzer.analyze("extraordinariamente").segmentation_str()

silabificador gives the syllables and the stress. A part of speech comes from the
caller's `pos_tag` argument.
"""


from tugamorph._affixes import CLITIC_TABLE, PREFIX_TABLE, SUFFIX_TABLE
from tugamorph._analyzer import is_past_participle, lemmatize_word, PortugueseMorphAnalyzer
from tugamorph._conjugate import NoParadigm, conjugate, verb_forms
from tugamorph._derivation import Derivation, derive, gentilic, known_derivations, toponym
from tugamorph._infinitives import ATTESTED_INFINITIVES
from tugamorph._lexicon import (
    ACCENTED_VOWELS,
    CONSONANTS,
    DIGRAPHS,
    DIMINUTIVE_BASES,
    NASAL_DIPHTHONGS,
    ORAL_DIPHTHONGS,
    VOWELS,
)
from tugamorph._model import (
    AnalysisConfig,
    CliticInfo,
    CliticPosition,
    Morpheme,
    MorphemeType,
    MorphologicalAnalysis,
    PhonologicalFeatures,
    PrefixCategory,
    StressPattern,
    SuffixCategory,
    VerbalAnalysis,
)
from tugamorph._nominal import masculine, noun_gender, singular, singular_candidates
from tugamorph._verbs import (
    IRREGULAR_STEM_ENDINGS,
    IRREGULAR_STEMS,
    TAGGED_VERBAL_ENDINGS,
    VERBAL_ENDINGS,
)
