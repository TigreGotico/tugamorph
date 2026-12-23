# How the analyzer reads a word

<!-- agent-hint
covers: the pipeline, the inventories and the limitations
source: tugamorph/_analyzer.py, tugamorph/_affixes.py, tugamorph/_verbs.py
generated: no
verify: python -c "import re,sys,subprocess as s,textwrap as w; t=open(sys.argv[1]).read(); b=lambda k: ''.join(w.dedent(x) for x in re.findall(r'^ *\x60{3}'+k+r'\n(.*?)^ *\x60{3}',t,re.S|re.M)); f=lambda p: p.stdout+'FAILED'*bool(p.returncode); r=lambda *c: f(s.run(c,capture_output=True,text=True)); sys.exit(r(sys.executable,'-c',b('python'))!=b('text') or any(r('bash','-c',c).split()!=re.sub('(?m)^# ','',o).split() for c,o in re.findall(r'(?m)^(\w.*)\n((?:# .*\n)+)',b('bash'))))" docs/analysis.md && python -c "import re,tugamorph as m; R=re.findall(r'(?m)^\| [A-Z].* \| (\d+)',open('docs/analysis.md').read()); assert [int(n) for n in R]==[len(x) for x in (m.PREFIX_TABLE,m.SUFFIX_TABLE,m.VERBAL_ENDINGS,m.IRREGULAR_STEMS,m.CLITIC_TABLE)]"
see: api.md
-->

This page shows the order of the steps, the size of the tables and what the analyzer cannot do.

## Example

```python
from tugamorph import PortugueseMorphAnalyzer

analyzer = PortugueseMorphAnalyzer()
for r in analyzer.analyze_sentence("O gato comeria o peixe"):
    print(f"{r.original:8} {r.pos_tag:5} {r.segmentation_str()}")
```

```text
O        DET   [o]
gato     NOUN  [gato]
comeria  VERB  [com]-[eria]
o        DET   [o]
peixe    NOUN  [peixe]
```

`analyze_sentence` guesses a tag for each word from a closed-class list and from suffixes. To use a part-of-speech tagger, pass each of its tags as `pos_tag`. [tugatagger](https://github.com/TigreGotico/tugatagger) is one such tagger.

## Pipeline

```mermaid
flowchart TD
    A[word] --> B{irregular verb form in the table}
    B -- yes --> Z[result]
    B -- no --> C[clitics: mesoclitic, then enclitic]
    C --> D[hyphenated compound]
    D --> E[prefixes, longest first]
    E --> F[irregular stem]
    F --> G[suffix or verbal ending, longest match]
    G --> H[root and thematic vowel]
    H --> I[phonological features]
    I --> Z
```

The longest match wins between a suffix and a verbal ending, and a tie goes to the verbal ending. Only a `pos_tag` that the caller passes to `analyze()` overrides this. In `analyze()`, a guessed tag goes into the result and decides nothing. `analyze_sentence()` guesses a tag for each word from its context and passes it on, so there the guess decides. [Recipes](advanced.md#verbal-or-suffix-reading) gives the exception for noun-like endings such as `-aria`.

A list of blocked stems stops false prefix splits, such as `bi-` in `biologia`.

## Inventories

| Table | Entries |
| :--- | :--- |
| Prefixes | 57, in 9 categories |
| Derivational suffixes | 87, in 12 categories |
| Verbal endings | 134 |
| Irregular verb stems | 40 |
| Clitics | 15 |

The table of whole irregular forms covers 15 verbs: ser, ir, ver, vir, ter, dar, pôr, estar, haver, fazer, dizer, poder, saber, querer and trazer.

## Limitations

- The analyzer gives one parse. It does not model ambiguity, so `canto` gets the reading of one rule, without sentence context.
- The list of blocked stems is manual. An uncommon word can get a false prefix split.
- The syllables come from spelling. Some cases of hiatus and diphthong need more than spelling.
- `lemmatize` is a best effort, not a full lemmatizer. See [Recipes](advanced.md#nominal-lemmas).
- The tables follow European Portuguese. The verb endings cover Brazilian forms, but the analyzer does not mark them.

---
[← Quickstart](quickstart.md) · [Home](index.md) · [API →](api.md)
