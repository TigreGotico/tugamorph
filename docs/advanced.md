# Recipes

<!-- agent-hint
covers: configuration, lemmas and how to extend the tables
source: tugamorph/_analyzer.py, tugamorph/_model.py
generated: no
verify: python -c "import re,sys,subprocess as s,textwrap as w; t=open(sys.argv[1]).read(); b=lambda k: ''.join(w.dedent(x) for x in re.findall(r'^ *\x60{3}'+k+r'\n(.*?)^ *\x60{3}',t,re.S|re.M)); f=lambda p: p.stdout+'FAILED'*bool(p.returncode); r=lambda *c: f(s.run(c,capture_output=True,text=True)); sys.exit(r(sys.executable,'-c',b('python'))!=b('text') or any(r('bash','-c',c).split()!=re.sub('(?m)^# ','',o).split() for c,o in re.findall(r'(?m)^(\w.*)\n((?:# .*\n)+)',b('bash'))))" docs/advanced.md && python -c "import re; from importlib.util import find_spec; from tugamorph import PortugueseMorphAnalyzer as A; R=re.search(r'(?m)^\| .*primeiras.* \| \x60(\w+)\x60 \| \x60(\w+)\x60 \|',open('docs/advanced.md').read()); assert A().lemmatize('primeiras',pos_tag='ADJ')==R[1 if find_spec('tugalex') else 2]"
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
print(analyzer.analyze("disse-me").clitic)

r = analyzer.analyze("dir-se-ia")
print(r.clitic.position, r.verbal.lemma_guess)
```

```text
CliticInfo(form='me', position=<CliticPosition.ENCLITIC: 1>, person=1, number='sg', case='acc/dat')
mesoclitic dizer
```

The lemma is `dizer` because the table of irregular forms holds the remaining `diria`.

`CliticInfo` carries the pronoun `form`, its `position`, and grammatical
`person` / `number` / `case`.

## Compounds

Hyphenated words are split: the non-final parts become compound morphemes and the
head (last part) is analyzed normally.

```python
r = analyzer.analyze("guarda-chuva")
print(r.is_compound, r.compound_parts)
```

```text
True ['guarda', 'chuva']
```

## Verbal or suffix reading

Many endings can be a derivational suffix or a verbal inflection. The longest match wins, and endings of equal length go to the verbal reading. A `pos_tag` that you pass forces the reading:

```python
print(analyzer.analyze("cantaria", pos_tag="NOUN").suffix)
print(analyzer.analyze("cantaria", pos_tag="VERB").verbal.lemma_guess)
```

```text
('aria', <SuffixCategory.NOUN_PLACE: 5>)
cantar
```

Without `pos_tag`, `analyze()` writes a guessed tag into the result, but the guess never decides. `analyze_sentence()` passes its guess on, so it can read `cantaria` as the verb. One exception to the tie rule applies to a word with no tag. The endings `-aria`, `-eria`, `-iria`, `-ria`, `-is`, `-ais` and `-eis` also end nouns, so the verbal reading is dropped when the word reads as a noun. With the `tugalex` word list, that means a listed word (`cantaria`). Without the list, it means every word with such an ending.

```python
r = analyzer.analyze("cantaria")
print(r.pos_tag, r.suffix, r.verbal)
```

```text
VERB ('aria', <SuffixCategory.NOUN_PLACE: 5>) None
```

The `-ia` imperfect of the 2nd and 3rd conjugation gets a lemma only when
the caller passes `pos_tag="VERB"` or `"AUX"`. Many nouns end in `-ia`
(`garantia`, `mania`), so an untagged `vendia` has no lemma:

```python
print(analyzer.analyze("vendia").lemma_guess)
print(analyzer.analyze("vendia", pos_tag="VERB").lemma_guess)
```

```text
None
vender
```

## Nominal lemmas

A caller `pos_tag` of `NOUN` or `ADJ` gives the UD lemma: the singular, and for an
`ADJ` the masculine singular. The stem stays in `root`.

```python
print(analyzer.lemmatize("anos", pos_tag="NOUN"))
print(analyzer.lemmatize("flores", pos_tag="NOUN"))
print(analyzer.lemmatize("padaria", pos_tag="NOUN"))
print(analyzer.lemmatize("rapidamente"))
```

```text
ano
flor
padaria
rapidamente
```

The masculine of a feminine adjective needs the `tugalex` word list, which the `lexicon` extra installs:

```bash
uv pip install --prerelease=allow 'tugamorph[lexicon]'
```

| Call | With `lexicon` | Without it |
| :--- | :--- | :--- |
| `analyzer.lemmatize("primeiras", pos_tag="ADJ")` | `primeiro` | `primeira` |

`tugamorph/data/plural_rules.json` holds the plural and gender rules. Each row has a
`source` and a `quote` from the cited grammar. A row with `"source": "NOT FOUND"` has no
saved source. With the optional `tugalex` word list, the first candidate that is a
listed word wins, an adjective takes its masculine only when that masculine is listed,
and an untagged word takes its singular when no listed infinitive reads it as a verb.
Without the list the first rule candidate decides, a feminine adjective stays, and an
untagged word is unchanged. A noun keeps its gender.

With `pos_disambiguate=False`, a `pos_tag` that you pass does not choose between a suffix and a verbal ending.

## Verb lemma choice

Some forms fit two listed verbs with the same ending. `vive` fits the present of `viver` and
the subjunctive of `vivar`. The analyzer takes the lemma with the higher corpus count. When
the counts are equal or both lemmas are absent from the count file, the -ar verb wins.

```python
print(analyzer.analyze("vive", pos_tag="VERB").lemma_guess)
print(analyzer.analyze("prove", pos_tag="VERB").lemma_guess)
```

```text
viver
provar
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
