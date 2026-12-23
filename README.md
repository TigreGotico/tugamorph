# TugaMorph

<!-- agent-hint
covers: what tugamorph does, how to install it and how to run it
source: tugamorph/__init__.py, pyproject.toml
generated: no
verify: python -c "import re,sys,subprocess as s,textwrap as w; t=open(sys.argv[1]).read(); b=lambda k: ''.join(w.dedent(x) for x in re.findall(r'^ *\x60{3}'+k+r'\n(.*?)^ *\x60{3}',t,re.S|re.M)); f=lambda p: p.stdout+'FAILED'*bool(p.returncode); r=lambda *c: f(s.run(c,capture_output=True,text=True)); sys.exit(r(sys.executable,'-c',b('python'))!=b('text') or any(r('bash','-c',c).split()!=re.sub('(?m)^# ','',o).split() for c,o in re.findall(r'(?m)^(\w.*)\n((?:# .*\n)+)',b('bash'))))" README.md
see: docs/index.md
-->

TugaMorph is a rule-based morphological analyzer for European Portuguese. It splits a word into prefixes, root, suffix, verbal ending and clitic pronoun, and gives its syllables and stress. It also conjugates verbs (Portuguese and Mirandese), derives words and gives the gender of a noun.

It needs Python 3.11 or later. Its one dependency is [silabificador](https://github.com/TigreGotico/silabificador). The optional `lexicon` extra adds the [tugalex](https://github.com/TigreGotico/tugalex) word list.

## Install

```bash
uv pip install --prerelease=allow tugamorph
```

## Quickstart

```python
from tugamorph import PortugueseMorphAnalyzer

analyzer = PortugueseMorphAnalyzer()
print(analyzer.analyze("extraordinariamente"))
```

```text
MorphAnalysis('extraordinariamente')
  segmentation: [extra]-[ordinaria]-[mente]
  pos: ADV
  prefixes: extra (position)
  root: 'ordinaria'
  suffix: mente (adverb)
  phonology: ex.tra.or.di.na.ri.a.men.te, paroxytone
```

The analyzer gives one parse for each word. It does not model ambiguity.

## Documentation

| Page | What you get there |
| :--- | :--- |
| [Index](docs/index.md) | The reading order of all pages |
| [Quickstart](docs/quickstart.md) | Analyze words and export features |
| [Analysis](docs/analysis.md) | The pipeline, the inventories and the limitations |
| [API](docs/api.md) | Classes and functions |
| [Benchmarks](docs/benchmarks.md) | Scores on the Universal Dependencies Portuguese treebanks |

## Test

```bash
uv pip install --prerelease=allow -e '.[test]'
pytest tests
```

## License

Apache-2.0. The text is in [LICENSE](LICENSE).

Some data files derive from other sources. Each file names its source, and the terms where they are known:

- `lemma_frequency.tsv`, `function_words.json`, `noun_gender.json`, `noun_gender_ud.json`, `verb_paradigms.json` and `verb_cells.tsv` in `tugamorph/data/`, in the header of the file.
- `tugamorph/mwl/data/`, in its `README.md`.
