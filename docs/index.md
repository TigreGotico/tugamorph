# TugaMorph documentation

<!-- agent-hint
covers: the reading order of the docs
source: docs/
generated: no
verify: python -c "import re,sys,subprocess as s,textwrap as w; t=open(sys.argv[1]).read(); b=lambda k: ''.join(w.dedent(x) for x in re.findall(r'^ *\x60{3}'+k+r'\n(.*?)^ *\x60{3}',t,re.S|re.M)); f=lambda p: p.stdout+'FAILED'*bool(p.returncode); r=lambda *c: f(s.run(c,capture_output=True,text=True)); sys.exit(r(sys.executable,'-c',b('python'))!=b('text') or any(r('bash','-c',c).split()!=re.sub('(?m)^# ','',o).split() for c,o in re.findall(r'(?m)^(\w.*)\n((?:# .*\n)+)',b('bash'))))" docs/index.md && diff <(ls docs/*.md | grep -v index.md | xargs -n1 basename | sort) <(grep -o '([a-z0-9_-]*\.md)' docs/index.md | tr -d '()' | sort -u)
see: ../README.md
-->

TugaMorph tells you how a Portuguese word is built: prefixes, root, suffix, verbal ending, clitic, syllables and stress.

![Lemma accuracy on content words with gold POS, per treebank, between 84.3% (cintil) and 93.8% (pud).](img/benchmarks.png)

[Benchmarks](benchmarks.md) gives the method and the numbers.

## Quickstart

```bash
uv pip install --prerelease=allow tugamorph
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
