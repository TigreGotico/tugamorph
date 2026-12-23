# Conjugation

<!-- agent-hint
covers: conjugate and verb_forms
source: tugamorph/_conjugate.py, tugamorph/data/verb_cells.tsv
generated: the tables between the markers, by scripts/gen_conjugation_docs.py
verify: python -m pytest -q tests/test_conjugation.py tests/test_conjugation_docs.py
see: mwl.md
-->

`conjugate(infinitive, variety)` returns the simple forms of a Portuguese verb. `verb_forms(infinitive, variety)` returns the same forms as one set.

```python
from tugamorph import conjugate, verb_forms

forms = conjugate("ficar")
forms[("pres_ind", 1, "sg")]    # ('fico',)
forms[("pret_perf", 1, "sg")]   # ('fiquei',)
forms[("pret_perf", 1, "pl")]   # ('ficámos',)
conjugate("ficar", "pt-BR")[("pret_perf", 1, "pl")]   # ('ficamos',)
forms[("participle", None, "fpl")]   # ('ficadas',)
conjugate("sentir")[("pres_ind", 1, "sg")]   # ('sinto',)
conjugate("obter")[("pres_ind", 3, "sg")]   # ('obtém',)
conjugate("ouvir")[("pres_ind", 1, "sg")]   # ('ouço', 'oiço')
("pres_ind", 1, "sg") in conjugate("banir")   # False
sorted(verb_forms("sair"))[:4]   # ['saem', 'sai', 'saia', 'saiais']
```

## The result

`conjugate` returns a dict. The key is a cell `(tense_mood, person, number)`. The value is a tuple of the forms of that cell. A cell with two forms lists the regular form first.

The labels are the ones of `VerbalAnalysis` and of `tugamorph/data/verb_paradigms.json`:

| `tense_mood` | Cells |
| :--- | :--- |
| `pres_ind`, `pret_perf`, `imperf`, `pret_mqp`, `fut_ind`, `conditional`, `subj_pres`, `subj_imperf`, `subj_fut`, `inf_pessoal` | Persons 1 to 3, numbers `sg` and `pl`. |
| `imperative`, `imperative_neg` | Persons 2 and 3 in the singular, persons 1, 2 and 3 in the plural. |
| `infinitive`, `gerund` | `(tense_mood, None, None)`. |
| `participle` | `(participle, None, agreement)` with agreement `msg`, `fsg`, `mpl` or `fpl`. |

A regular verb has 76 cells. When the first and the third person singular share a form (`falava`), both cells hold it. The negative imperative of the second person singular (`não fales`) is a cell too. The saved Priberam pages do not print it.

A defective verb has only the cells that exist. `banir` has no first person singular in the present, no present subjunctive and no negative imperative.

## Varieties

The `variety` argument is `"pt-PT"` (the default) or `"pt-BR"`. Another value raises `ValueError`. The two varieties differ in these cells:

| Cell | `pt-PT` | `pt-BR` | Source |
| :--- | :--- | :--- | :--- |
| First person plural of the preterite of an -ar verb | `falámos` | `falamos` | C&C p. 85 |
| `dar`, present subjunctive and imperative, first person plural | `dêmos` | `demos` | Priberam, C&C p. 85 |
| `ouvir` and `reouvir`, present, first person singular and the cells made from it | `ouço`, `oiço` | `ouço` | C&C p. 453 |
| `mobiliar`, stressed forms | `mobilio` (the regular paradigm; no source prints it) | `mobílio` | C&C p. 438 prints `mobílio` for Brazil and says that Portugal prefers `mobilar` |

C&C is Cunha and Cintra, *Nova Gramática do Português Contemporâneo*.

## Errors

- `ValueError`: the word is not an infinitive (`casa`, `além-mar`), or the variety is unknown.
- `NoParadigm`, a subclass of `ValueError`: the word is a verb, but no source in this package gives its irregular forms. The function never returns a regular paradigm for such a verb. The message names the reason. The list below shows each case.

## Sources and choices

The forms come from three kinds of source:

- The saved Priberam conjugation pages of 15 verbs (`ser`, `ir`, `ver`, `vir`, `ter`, `dar`, `pôr`, `estar`, `haver`, `fazer`, `dizer`, `poder`, `saber`, `querer`, `trazer`). `scripts/gen_irregular_paradigms.py` writes them to `tugamorph/data/verb_cells.tsv`.
- Compounds of these verbs add a prefix to the forms of the base. A monosyllable takes an accent (`obténs`, `obtém`, `intervém`). `pôr` loses its circumflex (`compor`, but `compôs`).
- C&C and Said Ali, *Gramática Elementar*, for the classes of the verb: the spelling changes of the stem (`ficar`, `fiquei`; `vencer`, `venço`), the vowel changes (`servir`, `sirvo`; `dormir`, `durmo`; `acudir`, `acodes`), `-ear`, `-iar`, `-air`, `-uir`, `-uzir`, `ler`, `crer`, `rir`, `perder`, `valer`, `caber` and the defective verbs.
- AO90 Base X 1 and C&C p. 86 for the accent of a stressed `i` or `u` in hiatus (`saúdo`, `faísco`). AO90 Base X 7 for the two paradigms of `aguar`, `apaniguar`, `apaziguar`, `apropinquar`, `averiguar`, `desaguar`, `enxaguar` and `obliquar` (`averiguo` and `averíguo`). Both paradigms are in the cells of both varieties, the regular spelling first.
- Ribeiro, *Grammatica Portugueza* (1885), p. 124, and Said Ali, *Grammatica Historica* (1931), p. 149, for `parir`: `pairo`, `pares`, `pare`. The present subjunctive `paira` follows from the first person.

The sources disagree in these cells. The conjugator ships the reading in the last column.

| Cell | Reading A | Reading B | Shipped |
| :--- | :--- | :--- | :--- |
| `ler`, present, third person plural | Priberam page: `lêem` | AO90 Base IX 7 and C&C p. 440: `leem` | `leem` |
| `ver`, present, third person plural | `verb_paradigms.json`: `vêem` | Priberam page: `veem`, AO90 Base IX 7 | `veem` |
| `devir`, participle | Priberam page: `devido` | C&C p. 455: the participle of a compound of `vir` is `vindo` (`convindo`) | `devindo` |
| `dar`, present subjunctive and preterite, first person plural | Priberam: `dêmos` (subjunctive), `demos` (preterite) | C&C p. 85: `demos` (subjunctive), `dêmos` (preterite) | The Priberam reading |
| `engolir` | C&C p. 435: the model `dormir` (`engulo`) | Said Ali p. 76: the model `acudir` | `engulo` |
| `submergir`, `aspergir` | C&C p. 436: spelled like a regular verb (`asperjo`) | Said Ali p. 79: `submergir` follows the model `servir` | Regular |
| `adequar` | C&C p. 461: only the personal infinitive and the participle | The treebanks hold `adequem` and `adequavam` | Refused |

The analyzer keeps `vêem` in its own table. `conjugate` reads the saved page.

Four more choices:

- A verb with two participles lists the regular one first (`aceitado`, `aceito`, `aceite`). `pagar` has `pago` only (C&C p. 456). The verbs of the groups `dizer`, `fazer`, `pôr`, `ver`, `vir`, `escrever`, `abrir` and `cobrir` have the short participle only (C&C p. 455).
- `ouvir` has `oiço` in `pt-PT` only (C&C p. 453).
- A prefix leads to the base verb only when it is on a list in `tugamorph/_conjugate.py`. `dever` is no compound of `ver`, and `devir` is a compound of `vir`.
- The -air model of Said Ali (`cair`, `sair`, `esvair`, `trair`, `subtrair`, `atrair`, `retrair`, `contrair`) covers every attested -air verb. Verbs outside his list (`arrair`, `jumbair`) follow the same model without a source of their own.

## What the conjugator does not cover

- An irregular verb that no class above names and that is not on the refused list. The conjugator gives such a verb the regular paradigm. It cannot tell that the verb is irregular.
- A word that is no attested verb but ends in `-ar`, `-er` or `-ir` (`xyzar`). The conjugator gives it the regular paradigm. A caller that needs an attested verb tests `infinitive in ATTESTED_INFINITIVES` (`from tugamorph import ATTESTED_INFINITIVES`).
- A verb in the list of undecided verbs of the section on the hiatus. The conjugator spells its stressed forms without an accent.
- A hyphenated word (`bem-fazer`) and a reflexive form (`lavar-se`).
- A defective verb that C&C does not list. The conjugator gives such a verb a full paradigm.
- A verb that the table below lists as refused. The list names the reasons.
- A form that no source prints, such as the pre-1990 spellings (`vêem`, `apóia`) and colloquial infinitives (`fazê`).
- The compound tenses and the clitic forms. `analyze` reads these.

## Coverage and checks

<!-- conjugation-tables:start -->

### Attested infinitives by class

The list `ATTESTED_INFINITIVES` and the infinitives of the verb table hold 8518 entries. The conjugator accepts 8400, refuses 40 with `NoParadigm`, and rejects 78 that are no infinitive (a hyphen, or no verb ending).

| Class | Infinitives | Source |
| :--- | :--- | :--- |
| The 15 verbs of the table | 15 | Priberam pages of the 15 verbs (`data/verb_cells.tsv`) |
| Compounds of a verb of the table | 65 | The base verb, with the accents of the Priberam pages of reobter and reconvir |
| prover, desprover | 2 | C&C p. 451 |
| Regular verbs, with the spelling changes of the stem | 7672 | C&C pp. 404-405 and p. 428 |
| -ear | 303 | C&C pp. 437-438 |
| ansiar, incendiar, mediar, odiar, remediar | 5 | C&C p. 438 |
| -iar verbs with two forms (negocio, negoceio) | 9 | C&C p. 439, AO90 Base V 2 e |
| -air (cair, sair, trair) | 20 | Said Ali p. 77, AO90 Base X 1 |
| -uir (influir, construir) | 58 | C&C p. 436, AO90 Base X 1 |
| -uzir (conduzir) | 22 | C&C p. 455 |
| ler, crer and their derivatives | 4 | C&C p. 440, AO90 Base IX 7 |
| Verbs with an accent on a stressed i or u in hiatus (saúdo, faísco) | 31 | AO90 Base X 1, C&C p. 86; the table below |
| -guar and -quar verbs with two paradigms (averiguo, averíguo) | 8 | AO90 Base X 7, C&C p. 86 |
| rir, sorrir | 1 | C&C p. 453 |
| Verbs with a vowel or consonant change in the stem | 139 | C&C pp. 433-436, 439-440, 443-453 |
| Defective verbs | 46 | C&C pp. 446, 460-461 |

### Verbs with a hiatus

402 attested infinitives have a stem that ends in a vowel, `i` or `u`, and consonants. In 63 of them the `u` is the silent `u` of `gu` or `qu` (`inquirir`), which is no vowel. Of the other 339: 31 take the accent, 198 are attested without it (a diphthong: `causa`, `cuida`), 1 refused with `NoParadigm`, and 109 have no evidence either way and keep the plain form. `scripts/gen_hiatus_stems.py` writes the evidence to `tugamorph/data/hiatus_stems.tsv`. A source is a token of a UD treebank (`ud:`), a word of the tugalex lists (`tugalex:`), a word of the saved Priberam pages (`priberam:`), a form in the WikiPron list (`wikipron:`) or the text of AO90 Base XIV 1 (`ao90:`): a form of the verb, or a cognate such as `ruína`. The WikiPron list is the pt-BR list. The accent rule is the same in both varieties (AO90), so the list serves both. WikiPron gives only forms of the verb itself. A verb with no source whose stem, after its prefixes, matches a tugalex word that ends in the accented vowel (`baú` for `abaular`) is refused with `NoParadigm`: the sources do not decide between the hiatus and the diphthong. A verb that ends in another verb attested without the accent takes that reading.

The 7 attested verbs in a vowel and `-izar` follow a rule: the `i` of the suffix is a syllable of its own (`ajuizar`, `desajuizar`, `desenraizar`, `enraizar`, `europeizar`, `homogeneizar`, `judaizar`). The word lists hold an accented cognate of three of them (`juízo`, `judaísmo`, `europeísmo`). No source holds a stem-stressed form of any of the seven.

| Infinitive | Stem with the accent | Source |
| :--- | :--- | :--- |
| `amiudar` | `amiúd` | tugalex:amiúde |
| `arruinar` | `arruín` | ao90:base XIV 1 |
| `balaustrar` | `balaústr` | tugalex:balaústre |
| `ciumar` | `ciúm` | tugalex:ciúme |
| `coibir` | `coíb` | priberam:coíbe |
| `descafeinar` | `descafeín` | tugalex:cafeína |
| `desmiudar` | `desmiúd` | tugalex:miúdo |
| `enciumar` | `enciúm` | tugalex:ciúme |
| `ensanduichar` | `ensanduích` | tugalex:sanduíche |
| `enviuvar` | `enviúv` | tugalex:viúvo |
| `esmiuçar` | `esmiúç` | ao90:base XIV 1 |
| `faiscar` | `faísc` | ao90:base XIV 1 |
| `faulhar` | `faúlh` | ao90:base XIV 1 |
| `gauchar` | `gaúch` | tugalex:gaúcho |
| `miudar` | `miúd` | tugalex:miúdo |
| `proibir` | `proíb` | ud:proíbe |
| `refaiscar` | `refaísc` | tugalex:faísco |
| `ressaudar` | `ressaúd` | tugalex:saúde |
| `reunir` | `reún` | ud:reúne |
| `reusar` | `reús` | wikipron:reúso |
| `ruidar` | `ruíd` | tugalex:ruído |
| `sanduichar` | `sanduích` | tugalex:sanduíche |
| `saudar` | `saúd` | tugalex:saúde |
| `viuvar` | `viúv` | tugalex:viúvo |

Refused (1): `abaular` (tugalex:baú).

Verbs that are not decided (109): `abajoujar`, `ableitar`, `abrasileirar`, `acoitar`, `adeusar`, `aflautar`, `ajeitar`, `ajoujar`, `aleijar`, `aloirar`, `alourar`, `alveitar`, `amainar`, `amaneirar`, `amanteigar`, `aplainar`, `apoucar`, `aproveitar`, `arraigar`, `arreigar`, `baicar`, `conteirar`, `defraudar`, `desabeirar`, `desaceitar`, `desacoitar`, `desagoirar`, `desajeitar`, `desajoujar`, `desaplaudir`, `desaproveitar`, `desarraigar`, `desarreigar`, `desaugar`, `desaurir`, `desaçaimar`, `descoimar`, `descoitar`, `descoutar`, `desdeixar`, `desdoirar`, `desdourar`, `deseivar`, `deseixar`, `desembainhar`, `desembandeirar`, `desemparceirar`, `desempoeirar`, `desempoleirar`, `desencarreirar`, `desendeusar`, `desenfaixar`, `desenfeixar`, `desenfeudar`, `desenfileirar`, `desenroupar`, `desentaipar`, `desentesourar`, `desentrincheirar`, `desesteirar`, `deslouvar`, `desmadeirar`, `desmoirar`, `desmourar`, `desnoivar`, `desqueixar`, `destoucar`, `destreinar`, `embainhar`, `embandeirar`, `embeiçar`, `emparceirar`, `empoeirar`, `empoleirar`, `empreitar`, `encarreirar`, `endeusar`, `enfaixar`, `enfeixar`, `enfeudar`, `enfileirar`, `enjeitar`, `enroupar`, `entaipar`, `entesourar`, `entrincheirar`, `escaqueirar`, `esfaimar`, `instaurar`, `protoalveitar`, `reaproveitar`, `rebeijar`, `recuidar`, `redoirar`, `redourar`, `reencaixar`, `reendireitar`, `reinstaurar`, `reouvir`, `repairar`, `reteimar`, `retoucar`, `sobredoirar`, `sobredourar`, `sobrepairar`, `subaproveitar`, `subempreitar`, `tresloucar`, `tresnoitar`.

### Refused infinitives

| Reason | Count | Infinitives |
| :--- | :--- | :--- |
| -guar or -quar verb that AO90 Base X 7 and C&C p. 86 do not name; the sources do not give its stress | 5 | adequar, antiquar, contiguar, jaguar, minguar |
| -oer verb: no source prints the paradigm | 6 | condoer, corroer, doer, moer, remoer, roer |
| -quir verb with no source | 5 | conquir, extorquir, faquir, ressequir, suquir |
| -quir/-guir verb with no source | 1 | languir |
| C&C p. 455 obs. 2: desabrido is no participle of desabrir; no source prints its forms | 1 | desabrir |
| defective | 1 | preterir |
| defective, C&C p. 461; the forms of haver that keep the v are not in the table | 1 | reaver |
| defective; Said Ali p. 73 says the first person singular and the present subjunctive are not used | 1 | jazer |
| derived from ir | 1 | sobreir |
| derived from jazer | 2 | adjazer, subjazer |
| derived from mediar; C&C p. 438 names five verbs | 1 | intermediar |
| derived from querer; C&C p. 447 names only requerer, bem-querer and malquerer | 1 | desquerer |
| derived from remediar; C&C p. 438 names five verbs | 1 | desremediar |
| derived from ser | 1 | sobresser |
| old form of pôr | 1 | poer |
| the sources do not decide between a hiatus and a diphthong (refused:tugalex:baú) | 1 | abaular |
| variant of despedir, no source | 1 | espedir |
| vowel alternation with no source | 9 | cochir, desgornir, eclodir, erodir, explodir, gornir, implodir, rebolir, rostir |

### Priberam pages

The fixture `tests/data/priberam_conjugation.tsv` holds 1642 forms of 23 saved pages. `conjugate` gives 1640 of them in the cell of the page. The other 2 are in the list of choices.

### UD treebanks

Each row counts the VERB and AUX tokens of the test split whose lemma `conjugate` accepts. A hit is a token whose lower-case form is in `verb_forms(lemma, variety)`.

| Treebank | Tokens | Lemmas | Hits | Misses | Recall |
| :--- | :--- | :--- | :--- | :--- | :--- |
| bosque | 3212 | 764 | 3190 | 22 | 0.9932 |
| gsd | 3153 | 734 | 3145 | 8 | 0.9975 |
| porttinari | 4332 | 797 | 4331 | 1 | 0.9998 |
| pud | 1371 | 370 | 1370 | 1 | 0.9993 |

Tokens of refused lemmas, left out: 10.

### Read-back by the analyzer

`PortugueseMorphAnalyzer.analyze` reads 46043 of 69944 forms of 1324 verbs (65.8%) with the verb as lemma. With `pos_tag="VERB"` it reads 61329 (87.7%).

<!-- conjugation-tables:end -->

`scripts/conjugation_treebank.py` writes the treebank fixture and prints the same tables for the whole cache. `scripts/conjugation_roundtrip.py` writes the read-back counts.

---
[← Noun gender](noun_gender.md) · [Home](index.md) · [Mirandese verbs →](mwl.md)
