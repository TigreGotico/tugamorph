# Mirandese verb table

`verbs.tsv` holds the simple forms of 940 Mirandese verbs, one row per form.

| Column | Contents |
| :--- | :--- |
| `infinitive` | The infinitive of the verb. |
| `mode` | `nominal`, `indicative`, `subjunctive`, `conditional`, `imperative` or `personal_infinitive`. |
| `tense` | `infinitive`, `participle`, `gerund`, `present`, `imperfect`, `perfect`, `pluperfect` or `future`. |
| `person` | `1sg`, `2sg`, `3sg`, `1pl`, `2pl`, `3pl`. Empty for a nominal form. |
| `form` | The form. |
| `archive_count` | How many times the form occurs in the text archive of Sendim em Linha. |

A cell that the site lists with two forms (`ye; yê`) has one row per form. Both rows hold the
count of the cell, because the site gives one count for it.

## Source

The forms are from Verbix, as shown on sendim.net/berbos (Sendim em Linha). Verbix makes them
from the Convenção Ortográfica da Língua Mirandesa (Manuela Barros Ferreira et al., Câmara
Municipal de Miranda do Douro, 1999). The pages were downloaded on 2026-12-13.

The archive counts are from Sendim em Linha. They count the forms in its Mirandese texts: La
Jinela, La Stória and the course of Mirandese.

## Licence

The forms are under Creative Commons BY-NC 3.0
(https://creativecommons.org/licenses/by-nc/3.0/). The sendim.net footer says that Sendim em
Linha uses them with that licence. Use of this table must name Verbix and Sendim em Linha, and
must be non-commercial.

The facts about the site, from its terms check:

- sendim.net has no robots.txt (HTTP 404). Its pages carry `index, follow`.
- The footer reads "© <year> Sendim em Linha", "Powered by 2GigaLabs". The site has no page of
  terms of use, privacy or licence.
- The verb pages carry the BY-NC note for the Verbix conjugations. The counts are the site's own.

## Rebuild

`python3 scripts/build_mwl.py verbs.jsonl` writes `verbs.tsv` from the saved pages and prints the
counts of verbs in, forms in and rows out.
