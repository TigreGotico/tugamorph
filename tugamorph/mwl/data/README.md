# Mirandese verb data

The conjugator `tugamorph.mwl` makes the forms of a verb from rules (`_verbs.py`). These two
files give the facts that a rule cannot give. `scripts/build_mwl.py` generates both.

| File | Contents |
| :--- | :--- |
| `classes.tsv` | The -iar verbs that Ferreira's lessons list by class: `iar1` (stress before the i: antrúbio), `iar2` (stress on the i: bario), `regular` (a diphthong before -iar: ansaiar), or two classes. Columns: `infinitive`, `classes` (`;` between two), `source`. |
| `irregular.tsv` | The cells of the irregular verbs that differ from the rules. Columns: `infinitive`, `tense_mood`, `person`, `number`, `forms` (`;` between two forms; empty: the verb has no such cell), `source`. |

Each row names its source and page:

- Convenção Ortográfica da Língua Mirandesa, Câmara Municipal de Miranda do Douro and Centro de
  Linguística da Universidade de Lisboa, 1999, pp. 37-59 (the verb paradigms).
- Amadeu Ferreira, the verb lessons of the course of Mirandese of the SAL, 2007, on
  sendim.net/gramatica/berbos.
- The Adenda to the Convenção, which drops the circumflex of iê and uô (Manuela Barros Ferreira,
  "Resposta a uma recensão crítica da Convenção Ortográfica da Língua Mirandesa", Revista de
  Filoloxía Asturiana, p. 341).

## Licence

Apache-2.0, as the package. The files hold verb forms and class names with the page of the
source that prints them. They hold no copy of a verb table. The package does not contain the
Verbix table of sendim.net (CC BY-NC 3.0): `scripts/score_mwl.py` reads a local copy of it to
measure the conjugator, and that copy stays outside the repository.

## Rebuild

    python3 scripts/build_mwl.py convencao convencao_ortografica_lingua_mirandesa_1999.pdf
    python3 scripts/build_mwl.py classes sendim_gramatica/berbos.md
    python3 scripts/build_mwl.py irregular

The first command writes `tests/data/mwl_convencao.tsv`, the paradigms as printed. The last one
keeps the cells that differ from the rules. Each command prints the counts in and out.
