# TugaMorph documentation

<!-- agent-hint
covers: the reading order of the docs
source: docs/
generated: no
verify: python -c "import re,glob,os; s=open('docs/index.md').read(); assert {os.path.basename(p) for p in glob.glob('docs/*.md')}-{'index.md'} <= set(re.findall(r'\((\w+\.md)\)', s))"
see: ../README.md
-->

TugaMorph tells you how a Portuguese word is built: prefixes, root, suffix, verbal ending, clitic, syllables and stress.

![Lemma accuracy on content words with gold POS, per treebank, between 84.3% (cintil) and 93.8% (pud).](img/benchmarks.png)

[Benchmarks](benchmarks.md) gives the method and the numbers.

## Quickstart

```bash
uv pip install tugamorph
```

```python
from tugamorph import PortugueseMorphAnalyzer

print(PortugueseMorphAnalyzer().segment("impossibilidade"))
```

```text
[im]-[possibil]-[idade]
```

## Pages

| Page | What you get there |
| :--- | :--- |
| [Quickstart](quickstart.md) | Analyze words and export features |
| [Analysis](analysis.md) | The pipeline, the inventories and the limitations |
| [API](api.md) | Classes and functions |
| [Recipes](advanced.md) | Configuration, lemmas and how to extend the tables |
| [Phonology](phonology.md) | Syllables, stress and diphthongs |
| [Derivation](derivation.md) | Words that a suffix makes from a base |
| [Noun gender](noun_gender.md) | The gender of a noun |
| [Conjugation](conjugation.md) | The simple forms of a Portuguese verb |
| [Mirandese verbs](mwl.md) | Mirandese conjugation and analysis |
| [Benchmarks](benchmarks.md) | Lemma, verb-feature and coverage scores |
