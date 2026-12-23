# Phonology

<!-- agent-hint
covers: the syllable, stress and diphthong fields
source: tugamorph/_analyzer.py, tugamorph/_model.py
generated: no
verify: python -c "import re,sys,subprocess as s,textwrap as w; t=open(sys.argv[1]).read(); b=lambda k: ''.join(w.dedent(x) for x in re.findall(r'^ *\x60{3}'+k+r'\n(.*?)^ *\x60{3}',t,re.S|re.M)); f=lambda p: p.stdout+'FAILED'*bool(p.returncode); r=lambda *c: f(s.run(c,capture_output=True,text=True)); sys.exit(r(sys.executable,'-c',b('python'))!=b('text') or any(r('bash','-c',c).split()!=re.sub('(?m)^# ','',o).split() for c,o in re.findall(r'(?m)^(\w.*)\n((?:# .*\n)+)',b('bash'))))" docs/phonology.md
see: api.md
-->

Each result has a `PhonologicalFeatures` object in `result.phonology`. The analyzer reads it from the spelling, and [silabificador](https://github.com/TigreGotico/silabificador) splits the syllables.

## The fields

```python
from tugamorph import PortugueseMorphAnalyzer

analyzer = PortugueseMorphAnalyzer()
r = analyzer.analyze("extraordinariamente")
p = r.phonology

print(p.syllable_count, p.syllables)
print(p.stressed_syllable_index, p.stress_pattern)
```

```text
9 ['ex', 'tra', 'or', 'di', 'na', 'ri', 'a', 'men', 'te']
7 paroxytone
```

`stressed_syllable_index` counts from 0. The other fields are true or false:

| Field | True when the word has |
| :--- | :--- |
| `has_nasal_diphthong` | `ão`, `ãe`, `õe` or `ãi`, or a vowel with a nasal consonant: `am`, `em`, `om`, `an`, `en`, `on`, `in` or `un`, before a consonant, before an accented vowel or at the end. Most of these are nasal vowels, not diphthongs, so the field is also true for `cantar`, `dente` and `bom`. |
| `has_oral_diphthong` | `ai`, `ei`, `ou` and similar pairs |
| `has_hiatus` | adjacent vowels that form no diphthong |
| `has_nasal_vowel` | `ã` or `õ` |
| `ends_in_nasal` | a nasal sound at the end |
| `has_digraph` | `ch`, `lh`, `nh`, `rr`, `ss`, `qu` or `gu` |

## Stress

`stress_pattern` is one of `OXYTONE` (last syllable), `PAROXYTONE` (penultimate,
the Portuguese default), `PROPAROXYTONE` (antepenultimate), or `UNKNOWN`.

silabificador gives the stressed syllable (`stressed_index`), and the pattern is
its distance from the last syllable: 0 is oxytone, 1 is paroxytone, 2 or more is
proparoxytone. In a hyphenated compound the stress sits in the last element.

```python
for word in ("casa", "cantar", "rápido"):
    print(word, analyzer.analyze(word).phonology.stress_pattern)
```

```text
casa paroxytone
cantar oxytone
rápido proparoxytone
```

`casa` has the default stress, `cantar` ends in `-r`, and `rápido` has a written accent.

## Diphthongs and hiatus

```python
print(analyzer.analyze("pão").phonology.has_nasal_diphthong)
print(analyzer.analyze("cantar").phonology.has_nasal_diphthong)
print(analyzer.analyze("pai").phonology.has_oral_diphthong)
print(analyzer.analyze("saída").phonology.has_hiatus)
```

```text
True
True
True
True
```

## In the feature exports

The phonology fields surface in `to_feature_dict()` as `syllable_count`,
`syllables`, `stressed_syllable_index`, `stress_pattern` (as a string),
`has_nasal_diphthong`, `has_oral_diphthong`, and `has_hiatus`.

The numeric vector
includes `syllable_count`, `has_nasal_diphthong`, `has_oral_diphthong`, and
`has_hiatus`. See [api.md](api.md) for the full ordering.

---
[← Recipes](advanced.md) · [Home](index.md) · [Derivation →](derivation.md)
