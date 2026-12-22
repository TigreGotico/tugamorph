# Recipes

<!-- agent-hint
covers: configuration, lemmas and how to extend the tables
source: tugamorph/_analyzer.py, tugamorph/_model.py
generated: no
verify: python -c "from tugamorph import PortugueseMorphAnalyzer as A; a=A(); assert a.analyze('vive', pos_tag='VERB').lemma_guess == 'viver' and a.analyze('vendia').lemma_guess != 'vender'"
see: api.md
-->

This page shows how to configure the analyzer, read lemmas and extend the tables.

## Configuration

`AnalysisConfig` toggles pipeline stages and tunes their parameters. Pass it to
the constructor:

```python
from tugamorph import PortugueseMorphAnalyzer, AnalysisConfig

config = AnalysisConfig(
    extract_prefixes=True,
    extract_suffixes=True,
    extract_verbal=True,
    extract_clitics=True,
    extract_phonology=True,
    detect_compounds=True,
    max_prefix_stack=3,     # cap nested prefixes, e.g. sub-des-envolvimento
    min_root_length=2,      # never strip a root shorter than this
    pos_disambiguate=True,  # let POS break verbal-vs-suffix ties
    known_bases=("Jurebes",),  # read jureboso as a derived word; see derivation.md
)

analyzer = PortugueseMorphAnalyzer(config)
```

The example above only shows the fields and their defaults, except `known_bases`, which is empty by default. Turn a stage off and the related fields stay at their defaults. For example
with `extract_prefixes=False`, `result.prefixes` is always `[]` and the prefix is
left on the root.

## Clitics

Pronouns attached to verbs are pulled off before the rest of the analysis. The
analyzer handles enclitics (after the verb) and mesoclitics (inside a future or
conditional form):

```python
from tugamorph import PortugueseMorphAnalyzer

analyzer = PortugueseMorphAnalyzer()
analyzer.analyze("disse-me").clitic
# CliticInfo(form='me', position=<CliticPosition.ENCLITIC>, person=1, number='sg', case='acc/dat')

r = analyzer.analyze("dir-se-ia")
r.clitic.position     # <CliticPosition.MESOCLITIC>
r.verbal.lemma_guess  # 'dizer', because the remaining 'diria' is recognized as irregular
```

`CliticInfo` carries the pronoun `form`, its `position`, and grammatical
`person` / `number` / `case`.

## Compounds

Hyphenated words are split: the non-final parts become compound morphemes and the
head (last part) is analyzed normally.

```python
r = analyzer.analyze("guarda-chuva")
r.is_compound        # True
r.compound_parts     # ['guarda', 'chuva']
```

## Verbal or suffix reading

Many endings can be a derivational suffix or a verbal inflection. The longest match wins. The part of speech then decides, and without `pos_tag` the analyzer guesses it. A tag forces the reading:

```python
analyzer.analyze("cantaria", pos_tag="NOUN").suffix             # the suffix -aria
analyzer.analyze("cantaria", pos_tag="VERB").verbal.lemma_guess  # 'cantar'
```

The `-ia` imperfect of the 2nd and 3rd conjugation gets a lemma only when
the caller passes `pos_tag="VERB"` or `"AUX"`. Many nouns end in `-ia`
(`garantia`, `mania`), so `analyzer.analyze("vendia")` gives no lemma and
`analyzer.analyze("vendia", pos_tag="VERB").lemma_guess` gives `vender`.

## Nominal lemmas

A caller `pos_tag` of `NOUN` or `ADJ` gives the UD lemma: the singular, and for an
`ADJ` the masculine singular. The stem stays in `root`.

```python
analyzer.lemmatize("anos", pos_tag="NOUN")         # 'ano'
analyzer.lemmatize("flores", pos_tag="NOUN")       # 'flor'
analyzer.lemmatize("primeiras", pos_tag="ADJ")     # 'primeiro'
analyzer.lemmatize("padaria", pos_tag="NOUN")      # 'padaria', root 'pad'
analyzer.lemmatize("rapidamente")                  # 'rapidamente'
```

`tugamorph/data/plural_rules.json` holds the plural and gender rules. Each row has a
`source` and a `quote` from the cited grammar. A row with `"source": "NOT FOUND"` has no
saved source. With the optional `tugalex` word list, the first candidate that is a
listed word wins, an adjective takes its masculine only when that masculine is listed,
and an untagged word takes its singular when no listed infinitive reads it as a verb.
Without the list the first rule candidate decides, a feminine adjective stays, and an
untagged word is unchanged. A noun keeps its gender.

With `pos_disambiguate=True`, a `pos_tag` that the caller passes breaks the
tie. `analyze_sentence` tags each word with a heuristic guess:

```python
results = analyzer.analyze_sentence("O gato comeria o peixe")
```

## Verb lemma choice

Some forms fit two listed verbs with the same ending. `vive` fits the present of `viver` and
the subjunctive of `vivar`. The analyzer takes the lemma with the higher corpus count. When
the counts are equal or both lemmas are absent from the count file, the -ar verb wins.

```python
analyzer.analyze("vive", pos_tag="VERB").lemma_guess   # viver
analyzer.analyze("prove", pos_tag="VERB").lemma_guess  # provar
```

The counts are in `tugamorph/data/lemma_frequency.tsv`. `scripts/gen_lemma_frequency.py`
makes the file from the Linguateca AC/DC list `lemas.totalpt.txt`
(https://www.linguateca.pt/acesso/tokens/lemas.totalpt.txt). The file keeps the lemmas that
the analyzer can return as a verb.

Terms of the source, as found: the download page prints no licence. The CETEMPublico part of
the corpus is limited by "Only its direct commercial exploitation is not allowed". The counts
come from automatic annotation and are not revised.

## Extending the lexicon

The lexical tables are plain module-level structures. Append to them before
building an analyzer:

```python
from tugamorph import PREFIX_TABLE, SUFFIX_TABLE, PrefixCategory, SuffixCategory

PREFIX_TABLE.append(('proto', PrefixCategory.TEMPORAL))
SUFFIX_TABLE.append(('teca', SuffixCategory.NOUN_PLACE))

from tugamorph import PortugueseMorphAnalyzer
analyzer = PortugueseMorphAnalyzer()   # picks up the additions on construction
```

Two per-instance dicts let you patch behaviour after construction:

```python
analyzer = PortugueseMorphAnalyzer()

# Register a whole irregular form: word -> (lemma, tense_mood, person, number)
analyzer._irregular_whole_words['deram'] = ('dar', 'pret_perf', 3, 'pl')

# Stop a prefix from being stripped off a specific stem.
analyzer._prefix_block_stems['recon'] = {'re'}   # keep "reconhecer" intact
```

The prefix blocklist prevents false decompositions. It is what keeps `biologia`
from splitting as `bi-ologia`. It is manually curated, so uncommon words may need
a new entry here.

## Feeding an ML pipeline

`to_feature_dict()` rows drop straight into a DataFrame. `to_feature_vector()`
gives a fixed 17-dim numeric vector for models that want tensors:

```python
import csv
words = ["desfazer", "infelizmente", "biologia", "cantaria", "casinha"]
rows = [analyzer.analyze(w).to_feature_dict() for w in words]
# rows is a list of flat dicts with identical core keys
```

## Related libraries

- [silabificador](https://github.com/TigreGotico/silabificador) supplies the
  syllabification used by the phonology stage.
- [tugatagger](https://github.com/TigreGotico/tugatagger) is an example of a tagger whose tags a caller can
  pass as `pos_tag`.
- [tugalex](https://github.com/TigreGotico/tugalex) is a phonetic lexicon with IPA
  transcriptions and dialect mappings, complementary for downstream phonetics.

---
[← API](api.md) · [Home](index.md) · [Phonology →](phonology.md)
