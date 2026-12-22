# Phonology

<!-- agent-hint
covers: the syllable, stress and diphthong fields
source: tugamorph/_analyzer.py, tugamorph/_model.py
generated: no
verify: python -c "from tugamorph import PortugueseMorphAnalyzer as A; a=A(); assert str(a.analyze('cantar').phonology.stress_pattern) == 'oxytone'"
see: api.md
-->

Each result has a `PhonologicalFeatures` object in `result.phonology`. The analyzer reads it from the spelling, and [silabificador](https://github.com/TigreGotico/silabificador) splits the syllables.

## The fields

```python
from tugamorph import PortugueseMorphAnalyzer

analyzer = PortugueseMorphAnalyzer()
r = analyzer.analyze("extraordinariamente")
p = r.phonology

p.syllable_count            # 9
p.syllables                 # ['ex', 'tra', 'or', 'di', 'na', 'ri', 'a', 'men', 'te']
p.stressed_syllable_index   # 0-indexed position of the stressed syllable
p.stress_pattern            # <StressPattern.PAROXYTONE>

p.has_nasal_diphthong       # ão / ãe / õe present?
p.has_oral_diphthong        # ai / ei / ou / …?
p.has_hiatus                # adjacent vowels not forming a diphthong?
p.has_nasal_vowel           # ã / õ present?
p.ends_in_nasal             # word ends in a nasal sound?
p.has_digraph               # ch / lh / nh / rr / ss / qu / gu present?
```

## Stress

`stress_pattern` is one of `OXYTONE` (last syllable), `PAROXYTONE` (penultimate,
the Portuguese default), `PROPAROXYTONE` (antepenultimate), or `UNKNOWN`.

silabificador gives the stressed syllable (`stressed_index`), and the pattern is
its distance from the last syllable: 0 is oxytone, 1 is paroxytone, 2 or more is
proparoxytone. In a hyphenated compound the stress sits in the last element.

```python
analyzer.analyze("casa").phonology.stress_pattern      # paroxytone (default)
analyzer.analyze("cantar").phonology.stress_pattern    # oxytone (ends in -r)
analyzer.analyze("rápido").phonology.stress_pattern    # proparoxytone (accent)
```

## Diphthongs and hiatus

```python
analyzer.analyze("pão").phonology.has_nasal_diphthong   # True  (ão)
analyzer.analyze("pai").phonology.has_oral_diphthong    # True  (ai)
analyzer.analyze("saída").phonology.has_hiatus          # True  (a-í)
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
