# Mirandese verbs

<!-- agent-hint
covers: Mirandese conjugation and analysis
source: tugamorph/mwl/_verbs.py, tugamorph/mwl/data/, scripts/build_mwl.py
generated: no
verify: python -c "import re,sys,subprocess as s,textwrap as w; t=open(sys.argv[1]).read(); b=lambda k: ''.join(w.dedent(x) for x in re.findall(r'^ *\x60{3}'+k+r'\n(.*?)^ *\x60{3}',t,re.S|re.M)); f=lambda p: p.stdout+'FAILED'*bool(p.returncode); r=lambda *c: f(s.run(c,capture_output=True,text=True)); sys.exit(r(sys.executable,'-c',b('python'))!=b('text') or any(r('bash','-c',c).split()!=re.sub('(?m)^# ','',o).split() for c,o in re.findall(r'(?m)^(\w.*)\n((?:# .*\n)+)',b('bash'))))" docs/mwl.md && python -m pytest -q tests/test_mwl.py
see: benchmarks.md
-->

The subpackage `tugamorph.mwl` gives the simple forms of a Mirandese verb and the readings of a
verb form. It makes the forms from rules. `import tugamorph` does not load it.

```python
from tugamorph.mwl import analyze, conjugate, verb_forms

print(conjugate("cantar")[("pres_ind", 3, "pl")])
print(conjugate("ser")[("pres_ind", 3, "sg")])
print(conjugate("antrubiar")[("pres_ind", 1, "sg")])
print("cantórun" in verb_forms("cantar"))
print(sorted({r.lemma_guess for r in analyze("fui")}))
```

```text
('cántan',)
('ye', 'yê')
('antrúbio',)
True
['fuer', 'fuir', 'ir', 'ser']
```

`fui` is a form of `ser` and `ir`. The readings of `fuer` and `fuir` come from the rules, which accept every infinitive.

## The result

`conjugate` and `verb_forms` return the same types as the Portuguese functions: a dict from a
cell `(tense_mood, person, number)` to a tuple of forms, and a set of forms. The labels are the
ones in [conjugation.md](conjugation.md). A verb has 65 cells: one participle cell
`("participle", None, "msg")`, and the imperative in the 2nd persons only. A defective verb has
fewer cells: `doler` has the 3rd persons only.

Every infinitive in -ar, -er or -ir has a paradigm. A verb that is not irregular and not listed
gets the rules of its class. A word that is no infinitive raises `ValueError`.

## Analysis

`analyze(form)` returns a list of `MwlAnalysis`, one for each reading of the form. The
infinitive is in `lemma_guess`. 

The function takes off each ending, undoes the accent and the
spelling of the stem, conjugates the candidate infinitives, and keeps the cells that hold the
form. 

Because every infinitive has a paradigm, a form can have readings of verbs that do not
exist: `canto` gives `cantar`, `canter` and `cantir`. Pass `infinitives=` to keep the readings
of known verbs only. The list is empty when no rule makes the form.

## Rules and sources

"Convenção" is the Convenção Ortográfica da Língua Mirandesa (1999), printed pages. "Ferreira"
is Amadeu Ferreira's verb lessons (2007) on sendim.net/gramatica/berbos.

| Rule | Example | Source |
| :--- | :--- | :--- |
| Endings of the three conjugations | canto, cantaba, cantórun, cantarie | Convenção pp. 37-39 (cantar, comer, partir), Ferreira -ar, -er, -ir §2 (beilar, nacer, bibir) |
| Present subjunctive of -ar, 1st and 2nd plural: two forms | cantemos and cántemos, canteis and cántedes | Convenção p. 37, Ferreira -ar §6 |
| Present subjunctive of -er and -ir, 1st and 2nd plural: stress on the stem | cómamos, pártades | Convenção pp. 38-39 |
| Future and conditional: infinitive + ending | cantarei, comerie | Convenção pp. 37-39 |
| Imperative: 2nd persons only | canta, cantai | Convenção pp. 37-39, Ferreira -ar §4 |
| Acute accent on a paroxytone in -n | cántan, béilen | Convenção p. 27, rule 2.2.2, Ferreira -ar §8 |
| Acute accent on a proparoxytone | cómamos, antrúbio | Convenção p. 27, rule 2.3.1 |
| Accent of a falling diphthong on its first vowel | béilan, ansáian | Ferreira -ar §2 and §8 |
| c becomes qu, g becomes gu, ç becomes c before e | toquei, pegue, lhance | Convenção pp. 19, 20, 22 (letters C, Ç, G, Qu) |
| c becomes ç, gu becomes g before a and o | naço, cunsego | Convenção pp. 19-20, Ferreira -er §2 (naço) |
| -iar, 1st type: stress before the i in the present and its imperative | antrúbio, antrúbie | Ferreira -iar §2.1, with its list of verbs |
| -iar, 2nd type: stress on the i, í before e | bario, barían, baríe | Ferreira -iar §2.2, Convenção p. 26, rule 2.1.2.1 (ie of tenie) |
| -iar after a vowel: regular | ansaiar | Ferreira -iar §2.3 |
| -ear: i after the e under stress | bareio, baréian | Ferreira -iar/-ear II §3 |
| Two conjugations of a listed verb | anúncio and anuncio, negócio and negoceio | Ferreira -iar/-ear II §4 |
| No circumflex on ie and uo | quier, bieno, duole | The Adenda (M. B. Ferreira, Revista de Filoloxía Asturiana, p. 341) |

An -iar verb that the lessons do not list takes the 2nd type, which Ferreira calls regular
(§2.2). An -iar verb after a vowel takes the regular rules.

### Irregular verbs

The Convenção prints 21 paradigms of irregular verbs (pp. 40-41 and 42-59): anchir, benir, ber,
caber, chubir, dar, dezir, doler, fazer, haber, ir, oubir, poner, querer, saber, salir, screbir,
ser, star, tener, and traer with traier. `data/irregular.tsv` keeps the cells where they differ from the
rules, each with its page. Ferreira's lessons add forms:

| Cell | Forms | Source |
| :--- | :--- | :--- |
| ser, present, 2nd singular | sós, yes | Ferreira, SER §1-2 |
| ser, present, 3rd singular | ye, yê | Ferreira, SER §1 (ye), Convenção pp. 24 and 40 (yê) |
| ser, imperfect | era and yera, and so on | Ferreira, SER §1-2 |
| ser, imperative, 2nd singular | sei, sé | Ferreira, SER §1 and §3 |
| haber, present, 1st and 2nd plural | hemos and habemos, heis and habeis | Ferreira, HABER i TENER I §1 |
| antrubiar, participle | antrubiado, trúbio | Ferreira -iar §2.1 |

### Typos in the sources

The conjugator does not copy these cells. Each breaks the pattern of every other paradigm in
the same source.

| Source | Printed | Shipped |
| :--- | :--- | :--- |
| Convenção p. 39, partir, present subjunctive, 3rd plural | párten | pártan |
| Convenção p. 42, anchir, gerund | anchendo | anchindo |
| Convenção p. 44, ber, present subjunctive, 2nd singular | beia | beias |
| Convenção p. 58, screbir, preterite, 2nd plural | srebistes | screbistes |
| Ferreira -ir §2, bibir, preterite, 1st plural | bibinos | bibimos |
| Ferreira HABER i TENER II, tener: pluperfect 1st and 2nd plural, present subjunctive 2nd singular | tubiramos, tubirades, tenga | tubíramos, tubírades, tengas |
| Ferreira -iar §2.1, antrubiar, pluperfect, 2nd plural | antrubiarades | antrubiárades |
| Ferreira -iar §2.2, bariar, preterite, 3rd singular | bariei | bariou |
| Ferreira -iar/-ear II §3, barear, preterite, 3rd singular | bareeou | bareou |

`tests/test_mwl.py` checks every cell of the Convenção paradigms (`tests/data/mwl_convencao.tsv`)
and of Ferreira's lessons (`tests/data/mwl_ferreira.tsv`) against these tables.

## Agreement with the sendim.net verb table

sendim.net shows the Verbix conjugation of Mirandese verbs. That table is under CC BY-NC 3.0, so it is not part of this repository or of the wheel. `scripts/score_mwl.py` reads a local copy and prints the agreement by cell.

The cells differ for these reasons. A "rule" difference means that the conjugator follows a cited source where the table does not:

- a verb has two conjugations (Ferreira -iar/-ear II §4) and the table gives one

- a paradigm of an irregular verb in the Convenção or Ferreira

- the 2nd type of -iar has í before e (Ferreira -iar §2.2)

- every -ear verb takes the i (Ferreira -iar/-ear II §3)

- the u of gu comes only before e and i (Convenção p. 20)

- c is written qu, and ç is written c, before e (Convenção pp. 19 and 22)

- the accent of a paroxytone in -n (Convenção p. 27).

A "defect" difference is a gap of the conjugator:

- stem vowel alternation
- -aer verbs with i
- compounds of irregular verbs
- a 3rd person singular without -e
- a hiatus that the spelling does not show.

Examples of the rule differences: the table writes `toceis` and `chegeis` (Convenção: `toqueis`, `chegueis`), `cunseguo` (Convenção: `cunsego`), `quiêr` and `biêno` (Adenda: `quier`, `bieno`), `benirei` (Convenção p. 43: `benerei`) and `ferie` (Convenção p. 50: `farie`, `fazerie`).

### Known defects


- Stem vowel alternation. Some verbs change the stem vowel under stress: `lhebar`, `lhiebo`;
  `poder`, `puodo`; `pedir`, `pido`; `sentir`, `sinto`. The Convenção (p. 24) explains the
  diphthongs ie and uo of a stressed syllable, but no source in the package lists the verbs. The
  conjugator gives the plain stem (`lhebo`, `podo`).

- Compounds of irregular verbs (`mantener`, `çfazer`) get the regular rules.

- `coser` has `cos` in the 3rd person singular; `caer` has an i (`caio`, `caiendo`); `caincar`
  has a hiatus (`caíncan`). No source in the package gives these forms.

---
[← Conjugation](conjugation.md) · [Home](index.md) · [Benchmarks →](benchmarks.md)
