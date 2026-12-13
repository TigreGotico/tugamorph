# Mirandese verbs

<!-- agent-hint: The data is `tugamorph/mwl/data/verbs.tsv`, built by `scripts/build_mwl.py`. Its source and licence (CC BY-NC 3.0) are in `tugamorph/mwl/data/README.md`. verify: `python -m pytest tests/test_mwl.py` -->

[Index](index.md) | [Conjugation](conjugation.md)

The subpackage `tugamorph.mwl` gives the simple forms of a Mirandese verb and the readings of a
verb form. `import tugamorph` does not load it. There is one Mirandese variety.

```python
from tugamorph.mwl import analyze, conjugate, verb_forms

conjugate("cantar")[("pres_ind", 1, "sg")]   # ('canto',)
conjugate("ser")[("pres_ind", 3, "sg")]      # ('ye', 'yê')
"cántan" in verb_forms("cantar")             # True
analyze("fui")                               # two readings of ser, with archive_count 695
```

## The result

`conjugate` and `verb_forms` return the same types as the Portuguese functions: a dict from a
cell `(tense_mood, person, number)` to a tuple of forms, and a set of forms. The labels are the
ones in [conjugation.md](conjugation.md). A verb has one participle cell,
`("participle", None, "msg")`. The table has no negative imperative.

An infinitive that is not in the table raises `NoParadigm`. A word that is no infinitive raises
`ValueError`.

## Analysis

`analyze(form)` returns a list of `MwlAnalysis`, one for each reading of the form. `MwlAnalysis`
is a `VerbalAnalysis` with the extra field `archive_count`. The infinitive is in `lemma_guess`.
The list is empty for an unknown form.

`archive_count` is how many times the form occurs in the Sendim em Linha archive. The site gives one count
for each cell. A cell with two forms (`ye; yê`) has one row per form, and both rows carry the
count of the cell. A form can therefore have a different count in two cells. A verb with two
infinitives (`traer; traier`) has the same paradigm under both.

## Data

The table has 940 verbs. Its source, columns and licence are in
[tugamorph/mwl/data/README.md](../tugamorph/mwl/data/README.md). The licence is CC BY-NC 3.0:
use of the table must be non-commercial.
