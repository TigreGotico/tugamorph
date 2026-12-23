# API reference

<!-- agent-hint
covers: the public classes and functions
source: tugamorph/__init__.py, tugamorph/_model.py
generated: no
verify: python -c "import re,sys,subprocess as s,textwrap as w; t=open(sys.argv[1]).read(); b=lambda k: ''.join(w.dedent(x) for x in re.findall(r'^ *\x60{3}'+k+r'\n(.*?)^ *\x60{3}',t,re.S|re.M)); f=lambda p: p.stdout+'FAILED'*bool(p.returncode); r=lambda *c: f(s.run(c,capture_output=True,text=True)); sys.exit(r(sys.executable,'-c',b('python'))!=b('text') or any(r('bash','-c',c).split()!=re.sub('(?m)^# ','',o).split() for c,o in re.findall(r'(?m)^(\w.*)\n((?:# .*\n)+)',b('bash'))))" docs/api.md
see: advanced.md
-->

All names are in the `tugamorph` package.

## Example

```python
from tugamorph import PortugueseMorphAnalyzer

analyzer = PortugueseMorphAnalyzer()
print(analyzer.lemmatize("flores", pos_tag="NOUN"))
```

```text
flor
```

## Imports

```python
from tugamorph import (
    PortugueseMorphAnalyzer,
    AnalysisConfig,
    MorphologicalAnalysis,
    Morpheme, CliticInfo, VerbalAnalysis, PhonologicalFeatures,
    MorphemeType, PrefixCategory, SuffixCategory, StressPattern, CliticPosition,
    PREFIX_TABLE, SUFFIX_TABLE, IRREGULAR_STEMS,
)
```

## `PortugueseMorphAnalyzer`

Build one and use it again.

```
PortugueseMorphAnalyzer(config: Optional[AnalysisConfig] = None)
```

`config` defaults to a fresh `AnalysisConfig()` with every stage enabled. The
constructor pre-sorts the lexical tables for greedy longest-first matching.

### Methods

| Method | Returns | Purpose |
|---|---|---|
| `analyze(word, pos_tag=None)` | `MorphologicalAnalysis` | Full analysis of one word |
| `analyze_batch(words)` | `List[MorphologicalAnalysis]` | `analyze` over a list |
| `lemmatize(word, pos_tag=None)` | `str` | The lemma (see [Recipes](advanced.md#nominal-lemmas)) |
| `segment(word)` | `str` | Just the `[a]-[b]-[c]` segmentation string |
| `analyze_sentence(sentence)` | `List[MorphologicalAnalysis]` | Analyze each word with its heuristic POS guess |

```
analyze(word: str, pos_tag: Optional[str] = None) -> MorphologicalAnalysis
```

`pos_tag` is an optional trusted UPOS hint (`"VERB"`, `"NOUN"`, `"ADJ"`, `"ADV"`,
`"AUX"`, `"PROPN"`, …). When supplied it replaces the heuristic guess and drives
verbal-vs-suffix disambiguation directly. Without it, the analyzer guesses a tag from a closed-class list and from suffixes. A word with a hyphen gets the guess `PUNCT`.

## `MorphologicalAnalysis`

The result dataclass. Fields:

| Field | Type | Notes |
|---|---|---|
| `original` | `str` | The input as given |
| `normalized` | `str` | Lower-cased, stripped |
| `morphemes` | `List[Morpheme]` | Ordered spans (prefixes, root, suffix, clitic, …) |
| `prefixes` | `List[Tuple[str, PrefixCategory]]` | Stacked prefixes, outermost first |
| `root` | `str` | The remaining stem |
| `suffix` | `Optional[Tuple[str, SuffixCategory]]` | Derivational suffix, if any |
| `clitic` | `Optional[CliticInfo]` | Attached pronoun, if any |
| `verbal` | `Optional[VerbalAnalysis]` | Verbal decomposition, if a verb |
| `base` | `Optional[str]` | The word a diminutive derives from (`cafezinho` gives `café`), else `None` |
| `derivation` | `Optional[Derivation]` | The base and suffix of a derived word (see [derivation.md](derivation.md)), else `None` |
| `phonology` | `PhonologicalFeatures` | Syllables / stress / diphthongs |
| `pos_tag` | `Optional[str]` | UPOS tag used or guessed |
| `word_length`, `vowel_count`, `consonant_count` | `int` | Character counts |
| `is_capitalized`, `has_accent`, `has_hyphen` | `bool` | Character flags |
| `is_compound`, `compound_parts` | `bool`, `List[str]` | Hyphenated compounds |

### Result methods

```
segmentation_str() -> str          # "[des]-[faz]-[er]"
to_feature_dict() -> Dict[str, Any]
to_feature_vector() -> List[float] # 17-dim
to_json(indent: int = 2) -> str
```

`to_feature_dict()` is flat and JSON-safe. It always carries the character,
phonology, prefix, suffix, clitic, and compound fields. When the word is verbal,
it also adds `conjugation_class`, `tense_mood`, `person`, `number`, `thematic_vowel`,
`is_irregular`, and `lemma_guess`.

`to_feature_vector()` returns these 17 floats in order:

```
word_length, vowel_count, consonant_count, is_capitalized, has_accent,
has_hyphen, syllable_count, has_nasal_diphthong, has_oral_diphthong,
has_hiatus, n_prefixes, n_morphemes, is_compound, is_irregular,
conjugation_class, person, number
```

(`number` is encoded `sg=1.0`, `pl=2.0`, otherwise `0.0`.)

## Component dataclasses

```
Morpheme(form, mtype: MorphemeType, label="")
```

```
CliticInfo(form, position: CliticPosition, person=None,
           number=None, case=None)   # number 'sg'/'pl'; case 'acc'/'dat'/'refl'
```

```
VerbalAnalysis(conjugation_class=None, tense_mood="none", person=None,
               number=None, thematic_vowel=None, is_irregular=False,
               is_past_participle=False, lemma_guess=None, allomorph=None)
```

`conjugation_class` is `1` (`-ar`), `2` (`-er`), or `3` (`-ir`). `lemma_guess` is
the infinitive of the verb, or `None`.

### Verb lemmas

The verb table `tugamorph/data/verb_paradigms.json` holds every simple form of 15
irregular verbs: ser, ir, ver, vir, ter, dar, pôr, estar, haver, fazer, dizer,
poder, saber, querer and trazer. The forms come from the Priberam conjugation
page of each verb ("Conjugação de <verb>",
https://dicionario.priberam.org/conjugar/<verb>). The pages show one spelling
for each form. `scripts/gen_irregular_paradigms.py` makes the table from the
saved pages. It also adds the `-a`, `-os` and `-as` forms of the participle.
Compound forms and forms with a clitic are not in the table.

A word with the tag `VERB` or `AUX` gets the infinitive of its verb from the table.
A word with no tag also reads the table. It does not read the participle, the
imperative, the pluperfect and the personal infinitive, because many of these
forms are also nouns or adverbs (`dados`, `sede`, `fora`). Any other tag skips
the table.

A form of two verbs gets the two lemmas, joined by `/` in this order: ser, ir,
ver, vir. These forms are:

| Lemma | Forms |
| :--- | :--- |
| `ser/ir` | fui, foste, foi, fomos, fostes, foram, fora, foras, fôramos, fôreis, fosse, fosses, fôssemos, fôsseis, fossem, for, fores, formos, fordes, forem |
| `ver/vir` | vimos, vires, virmos, virdes, virem |

An impersonal infinitive is its own lemma: `vir` gives `vir`.

A regular form gets the lemma that its ending gives, but only when that
infinitive is in the list `tugamorph/_infinitives.py`. The list holds the
`-ar`, `-er` and `-ir` words of the tugalex word list (8,491 words);
`scripts/gen_infinitives.py` makes it. When no listed infinitive fits,
`lemma_guess` is `None`. A word that is itself an infinitive keeps itself
(`detectar`). With the tag `VERB` or `AUX`, the analyzer also tries the endings
that nouns share (`-o`, `-a`, `-e`, `-as`, `-am`, `-em`, `-ara`, `-era`,
`-ira`) and the other endings of the same length. `falamos` gives `falar`, not
`faler`. When one ending fits two listed verbs, the `-ar` verb is the lemma
(`falo` gives `falar`, not `falir`).

The `-ido/-ida/-idos/-idas` participle belongs to the 2nd conjugation
(`comida` from `comer`) or to the 3rd (`partida` from `partir`). The ending
does not say which, so the analyzer reads the class off the stem: it keeps the
candidate infinitive that the lexicon attests. When neither candidate is a
word, as in the noun `avenida`, `lemma_guess` and `conjugation_class` stay
`None`.

```
PhonologicalFeatures(syllable_count=0, syllables=[], stressed_syllable_index=None,
                     stress_pattern=StressPattern.UNKNOWN,
                     has_nasal_diphthong=False, has_oral_diphthong=False,
                     has_hiatus=False, has_nasal_vowel=False,
                     ends_in_nasal=False, has_digraph=False)
```

## Enums

| Enum | Members |
|---|---|
| `MorphemeType` | `PREFIX`, `ROOT`, `THEMATIC_VOWEL`, `TENSE_MOOD`, `SUFFIX`, `CLITIC`, `INTERFIXE` |
| `PrefixCategory` | `NEGATION`, `REPETITION`, `POSITION`, `INTENSITY`, `CONNECTION`, `DUALITY`, `QUANTITY`, `SIZE`, `TEMPORAL` |
| `SuffixCategory` | `ADVERB`, `NOUN_ABSTRACT`, `NOUN_AGENT`, `NOUN_ACTION`, `NOUN_PLACE`, `ADJECTIVE`, `DIMINUTIVE`, `AUGMENTATIVE`, `PEJORATIVE`, `SCIENTIFIC`, `GENTILICO`, `COLLECTIVE` |
| `StressPattern` | `OXYTONE`, `PAROXYTONE`, `PROPAROXYTONE`, `UNKNOWN` |
| `CliticPosition` | `ENCLITIC`, `MESOCLITIC`, `NONE` |

Each enum has a readable `__str__` (e.g. `str(StressPattern.PAROXYTONE)` is
`"paroxytone"`), which is what the feature dict and JSON use.

## `AnalysisConfig`

See [advanced.md](advanced.md) for the full toggle list and what each one changes.

## Derivation

`derive`, `gentilic` and `toponym` return lists of `Derivation`. See [derivation.md](derivation.md).

## Noun gender

`noun_gender(word)` returns `"Fem"`, `"Masc"`, `"Both"` or `None`. See [noun_gender.md](noun_gender.md).

## Conjugation

`conjugate(infinitive, variety="pt-PT")` returns a dict from `(tense_mood, person, number)` to a tuple of forms. `verb_forms(infinitive, variety="pt-PT")` returns the forms as a `frozenset`. `NoParadigm`, a subclass of `ValueError`, marks a verb without a source. See [conjugation.md](conjugation.md).

## Lexical tables

`PREFIX_TABLE`, `SUFFIX_TABLE`, and `IRREGULAR_STEMS` are module-level lists/dicts
intended to be extended in place. See [advanced.md](advanced.md#extending-the-lexicon).

---
[← Analysis](analysis.md) · [Home](index.md) · [Recipes →](advanced.md)
