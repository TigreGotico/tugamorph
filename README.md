# TugaMorph

A rule-based morphological analyzer for Portuguese. It segments words into prefixes, roots, suffixes, verbal inflections, and clitics. It produces structured analyses for NLP pipelines, linguistic research, and language documentation.

The analyzer needs [silabificador](https://github.com/TigreGotico/silabificador) for syllables and stress, which a plain install pulls in, and otherwise only the Python standard library (3.11+). A caller can pass a POS tag per word with `pos_tag`.

## Installation

```bash
pip install tugamorph
```

A plain install pulls in the syllabifier.

## Quick start

```python
from tugamorph import PortugueseMorphAnalyzer

analyzer = PortugueseMorphAnalyzer()

result = analyzer.analyze("extraordinariamente")
print(result)
# MorphAnalysis('extraordinariamente')
#   segmentation: [extra]-[ordinaria]-[mente]
#   prefixes: extra (position)
#   root: 'ordinaria'
#   suffix: mente (adverb)
#   phonology: ex.tra.or.di.na.ri.a.men.te, paroxytone

# Segmentation only
print(analyzer.segment("impossibilidade"))
# [im]-[possibil]-[idade]

# Batch processing
results = analyzer.analyze_batch(["desfazer", "infelizmente", "disseram"])
```

## Coverage

| Component | Entries | Details |
|---|---|---|
| Prefixes | 57 | 9 categories: negation, position, intensity, temporal, repetition, connection, duality, quantity, size |
| Derivational suffixes | 89 | 12 categories: scientific, abstract noun, agent, action, place, adjective, diminutive, augmentative, pejorative, gentílico, collective, adverb |
| Verbal endings | 95 | All tenses, moods, persons, and conjugation classes (1st `-ar`, 2nd `-er`, 3rd `-ir`) |
| Irregular verbs | 40 stem allomorphs + 836 table forms of 15 verbs | ser, ir, ver, vir, ter, dar, pôr, estar, haver, fazer, dizer, poder, saber, querer, trazer |
| Clitics | 15 | Pronoun forms with person, number, and case annotation |

`noun_gender("problema")` returns the gender of a noun (`"Masc"`), from an exception table and suffix rules. See [docs/noun_gender.md](docs/noun_gender.md).

`conjugate("ficar")` returns the simple forms of a verb, by tense, person and number (`fico`, `fiquei`, `ficámos`). See [docs/conjugation.md](docs/conjugation.md).

## Analysis pipeline

```
Input word
  │
  ├─ 0. Irregular whole-word lookup (short-circuit)
  ├─ 1. Clitic extraction (mesoclitic → enclitic)
  ├─ 2. Compound detection (hyphenated)
  ├─ 3. Prefix stacking (longest-first, up to N layers)
  ├─ 4. Irregular stem check
  ├─ 5. Suffix vs verbal ending (longest-match-wins)
  ├─ 6. Root + thematic vowel extraction
  └─ 7. Phonological feature estimation
```

Key design decisions:

- **Longest-match-wins** between suffixes and verbal endings. `-logia` (5 chars, scientific) beats `-ia` (2 chars, imperfeito) for "biologia", but equal-length ties go to the verbal reading, as in "cantaria".
- **Prefix blocklist** prevents false decomposition. "biologia" does not split as `bi-`, and "impossibilidade" does not strip a second `pos-` prefix.
- **Whole-word irregular table** short-circuits the pipeline for the 836 simple forms of 15 irregular verbs (`disseram`, `fizemos`, `vou`, and others), from `tugamorph/data/verb_paradigms.json`. See [docs/api.md](docs/api.md#verb-lemmas).
- **POS-informed disambiguation**: when the caller passes `pos_tag`, VERB/AUX tags force the verbal analysis and NOUN/ADJ tags force the suffix analysis, overriding the length heuristic.

## Output formats

### Structured object

Every call to `analyze()` returns a `MorphologicalAnalysis` dataclass:

```python
result = analyzer.analyze("dir-se-ia")

result.clitic          # CliticInfo(form='se', position=MESOCLITIC, person=3, number='sg', case='refl')
result.verbal          # VerbalAnalysis(tense_mood='fut_ind', is_irregular=True, lemma_guess='dizer', ...)
result.prefixes        # []
result.root            # 'diria'
result.phonology       # PhonologicalFeatures(syllable_count=3, stress_pattern=PAROXYTONE, ...)
result.morphemes       # [<CLITIC: 'se' (mesoclitic)>, <ROOT: 'diria' (irregular:dizer)>]
```

### Feature dictionary

Flat dictionary suitable for tabular ML:

```python
result.to_feature_dict()
# {
#   'word': 'dir-se-ia',
#   'word_length': 9,
#   'vowel_count': 3,
#   'root': 'diria',
#   'has_clitic': True,
#   'clitic_position': 'mesoclitic',
#   'is_irregular': True,
#   'lemma_guess': 'dizer',
#   'tense_mood': 'fut_ind',
#   ...
# }
```

### Numerical vector (17-dim)

```python
result.to_feature_vector()
# [9.0, 3.0, 4.0, 0.0, 0.0, 1.0, 3.0, 0.0, 0.0, 0.0, 0.0, 2.0, 0.0, 1.0, 0.0, 0.0, 1.0]
```

Dimensions: word_length, vowel_count, consonant_count, is_capitalized, has_accent, has_hyphen, syllable_count, has_nasal_diphthong, has_oral_diphthong, has_hiatus, n_prefixes, n_morphemes, is_compound, is_irregular, conjugation_class, person, number.

### JSON

```python
print(result.to_json())
```

## Sentence-level analysis

`analyze_sentence` tags each word with a heuristic guess and analyzes it:

```python
results = analyzer.analyze_sentence("O gato comeria o peixe")
for r in results:
    print(f"{r.original:12} {r.pos_tag:6} {r.segmentation_str()}")
# O            DET    [o]
# gato         NOUN   [gato]
# comeria      VERB   [com]-[eria]
# o            DET    [o]
# peixe        NOUN   [peixe]
```

A caller that holds a POS tagger passes each tag as `pos_tag`. This example uses
[tugatagger](https://github.com/TigreGotico/tugatagger); tugamorph does not import it:

```python
from tugatagger import TugaTagger

tagger = TugaTagger()
sentence = "O gato comeria o peixe"
results = [analyzer.analyze(word, pos_tag=pos) for word, pos in tagger.tag(sentence)]
```

## Configuration

Toggle pipeline stages or tune parameters via `AnalysisConfig`:

```python
from tugamorph import PortugueseMorphAnalyzer, AnalysisConfig

config = AnalysisConfig(
    extract_prefixes=True,
    extract_suffixes=True,
    extract_verbal=True,
    extract_clitics=True,
    extract_phonology=True,
    detect_compounds=True,
    max_prefix_stack=3,     # max nested prefixes (e.g., sub-des-envolvimento)
    min_root_length=2,      # won't strip a root below this length
    pos_disambiguate=True,  # use POS to break verbal vs suffix ties
)

analyzer = PortugueseMorphAnalyzer(config)
```

## Phonological features

Estimated from orthography, with syllabification from silabificador:

| Feature | Example |
|---|---|
| Syllable count | "extraordinariamente" → 9 |
| Stress pattern | oxytone / paroxytone / proparoxytone |
| Nasal diphthong | "ão", "ãe", "õe" |
| Oral diphthong | "ai", "ei", "ou", … |
| Hiatus | adjacent vowels that aren't diphthongs |
| Nasal vowel | "ã", "õ" |
| Digraphs | "ch", "lh", "nh", "rr", "ss", "qu", "gu" |

Stress assignment: an explicit accent mark overrides the default. Otherwise, standard Portuguese rules apply. Words ending in `-a`, `-e`, `-o`, `-am`, or `-em` default to paroxytone. Words ending in `-r`, `-l`, `-z`, `-i`, or `-u` default to oxytone.

## Extending the lexicon

All data tables are module-level lists and dicts:

```python
from tugamorph import PREFIX_TABLE, SUFFIX_TABLE, IRREGULAR_STEMS, PrefixCategory, SuffixCategory

# Add a prefix
PREFIX_TABLE.append(('proto', PrefixCategory.TEMPORAL))

# Add a suffix
SUFFIX_TABLE.append(('teca', SuffixCategory.NOUN_PLACE))
```

To add whole irregular forms or block prefixes from specific stems:

```python
analyzer = PortugueseMorphAnalyzer()

# Irregular whole-word form
analyzer._irregular_whole_words['deram'] = ('dar', 'pret_perf', 3, 'pl')

# Block a prefix on a specific stem
analyzer._prefix_block_stems['recon'] = {'re'}   # don't strip re- from "reconhecer"
```

## Related projects

- **[silabificador](https://github.com/TigreGotico/silabificador)**: rule-based Portuguese syllabifier, about 99.6% accuracy on 53k words
- **[tugatagger](https://github.com/TigreGotico/tugatagger)**: unified POS tagging interface; a caller can pass its tags as `pos_tag`
- **[tugalex](https://github.com/TigreGotico/tugalex)**: Portuguese phonetic lexicon with IPA transcriptions, syllable segmentations, and AO1990 mappings for 5 dialect regions

## Limitations

This is a rule-based heuristic analyzer, not a statistical model.

- **Ambiguity is not modeled.** The analyzer returns a single best parse. Words like "canto" (noun "corner" vs. verb "I sing") match whichever pattern fires first without sentence context.
- **The prefix blocklist is manually curated.** Uncommon words may get false prefix splits. Extend `_prefix_block_stems` as needed.
- **Syllable count is estimated** from orthography. Some hiatus vs. diphthong distinctions need phonological knowledge beyond spelling; silabificador reduces this but does not remove it.
- **Lemmatization is a best-effort guess, not a full lemmatizer.** `lemmatize()` returns the infinitive for recognized verbs and the derivational root for suffixed words, falling back to the input word when it cannot guess. With a `pos_tag` of `NOUN` or `ADJ` it returns the singular (`anos` → `ano`), for an `ADJ` the masculine (`primeiras` → `primeiro`), and never a cut root. An adverb in `-mente` is its own lemma. A closed-class word (`mais`, `como`, `do`) and a determiner or pronoun (`as` → `o`, `minhas` → `meu`) take the UD lemma from `tugamorph/data/function_words.json`.
- **European Portuguese focus.** The suffix, prefix, and verbal tables reflect EP norms. The endings table covers Brazilian Portuguese verbal forms, but it does not annotate BP-specific morphological patterns separately.

## Testing

250 tests covering character features, prefix/suffix extraction, the full verbal paradigm, irregular verbs, clitics (enclitic + mesoclitic), compounds, phonology, feature export, POS disambiguation, and regression cases:

```bash
python -m unittest discover tests -v
```

## License

Apache-2.0. The text is in [LICENSE](LICENSE).

Some data files derive from other sources. Each file names its source, and the terms where they are known:

- `lemma_frequency.tsv`, `function_words.json`, `noun_gender.json`, `noun_gender_ud.json`, `verb_paradigms.json` and `verb_cells.tsv` in `tugamorph/data/`, in the header of the file.
- `tugamorph/mwl/data/`, in its `README.md`.
