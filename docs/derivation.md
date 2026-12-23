# Derivation

<!-- agent-hint
covers: derived words, gentilics and place names
source: tugamorph/_derivation.py, tugamorph/data/derivation.json
generated: the suffix tables, by scripts/gen_derivation_docs.py
verify: python -c "import re,sys,subprocess as s,textwrap as w; t=open(sys.argv[1]).read(); b=lambda k: ''.join(w.dedent(x) for x in re.findall(r'^ *\x60{3}'+k+r'\n(.*?)^ *\x60{3}',t,re.S|re.M)); f=lambda p: p.stdout+'FAILED'*bool(p.returncode); r=lambda *c: f(s.run(c,capture_output=True,text=True)); sys.exit(r(sys.executable,'-c',b('python'))!=b('text') or any(r('bash','-c',c).split()!=re.sub('(?m)^# ','',o).split() for c,o in re.findall(r'(?m)^(\w.*)\n((?:# .*\n)+)',b('bash'))))" docs/derivation.md && python -m pytest -q tests/test_derivation.py tests/test_derivation_docs.py
see: noun_gender.md
-->

`derive` builds the words that a suffix makes from a base. The analyzer reads them back. All suffix behavior is in `tugamorph/data/derivation.json`. Each row has a source.

## Example

A dog has the name Jurebes. These calls give the words for it:

```python
from tugamorph import derive, gentilic, toponym

print([(d.form, d.pos) for d in derive("Jurebes", "eiro")])
print([d.form for d in derive("Jurebes", "eiro", result_pos="NOUN")])
print(derive("Jurebes", "oso")[0].form)
print(derive("Jurebes", "ico")[0].form)
print(derive("Jurebes", "ar")[0].form)
print(derive("jurebar", "dor")[0].form)
print(toponym("Jurebes", "ónia")[0].form)
print(toponym("Jurebes", "ónia", variant="pt-BR")[0].form)
print(gentilic("Jurebónia")[0].form)
```

```text
[('jurebeiro', 'ADJ'), ('jurebeiro', 'NOUN'), ('jurebeseiro', 'ADJ'), ('jurebeseiro', 'NOUN')]
['jurebeiro', 'jurebeseiro']
jureboso
jurébico
jurebar
jurebador
Jurebónia
Jurebônia
jurebonense
```

The first form is the best one. A form that has two readings (`-eiro` makes an adjective and a noun) comes once for each POS, one after the other. `result_pos` keeps one POS.

Each result is a `Derivation` with the fields `form`, `base`, `suffix`, `pos`, `gloss`, `rule`, `source`, `kind`, `attested_only`, `category` and `attested`. `rule` names the trimming rule that built the form.

The analyzer reads a derived word when the caller names the base:

```python
from tugamorph import AnalysisConfig, PortugueseMorphAnalyzer

analyzer = PortugueseMorphAnalyzer(AnalysisConfig(known_bases=("Jurebes",)))
result = analyzer.analyze("jureboso")
print(result.base, result.derivation.suffix, result.derivation.pos, result.lemma_guess)
```

```text
Jurebes oso ADJ jureboso
```

The lemma is the derived word, as in Universal Dependencies. The analyzer sets `base` and `derivation` only for a base in `known_bases`. A word of no known base, such as `raposo` or `coragem`, has no derivation.

## Functions

| Function | Result |
| :--- | :--- |
| `derive(base, suffix=None, pos=None, variant="pt-PT")` | The forms of `suffix`. Without `suffix`, the forms of every suffix with a source that attaches to the POS of `base`. |
| `gentilic(place, suffix=None, variant="pt-PT")` | Gentilic forms of a place name. The default suffix is `-ense`. |
| `toponym(base, former, variant="pt-PT")` | Place names that a former such as `-lândia` makes. |

`pos` is `NOUN`, `ADJ`, `VERB` or `PROPN`. Without it, a capitalised base is `PROPN`, a lower-case word in `-ar`, `-er` or `-ir` is `VERB`, and any other word is `NOUN`. A named suffix that has no row for that POS still runs on its own rows. A rule that does not fit the base gives no form, so `derive("Jurebes", "dor")` is empty: `-dor` needs a verb.

`variant` is `pt-PT` or `pt-BR`. It decides the accent of a proparoxytone before `m` or `n` and the spelling of `-ónia` and `-ônia`.

## How a form is built

1. The first trimming rule that fits the base gives a stem. Each rule of the row gives one form, in the order of the row. When two rules fit, the form of the first is first. `Jurebes` gives `jureboso` and then `jurebesoso`.
2. The suffix variant that fits the rule and the end of the base gives the suffix spelling. `-iano` is `-iano` after a consonant or `-o`, `-ano` after `-a` and `-eano` after `-e`.
3. A suffix that bears the stress takes the base without its written accent. A suffix that has no stress (`-ico`, `-ia`) puts the stress on the last syllable of the stem. The result is proparoxytone, so that syllable takes a written accent. `silabificador` finds the syllable.
4. Before a suffix that starts with `e` or `i`, a final `c` becomes `qu` and `g` becomes `gu` when the base ends in `-ca`, `-co`, `-cos`, `-cas`, `-ga`, `-go`, `-gos` or `-gas`. A final `ç` becomes `c`. This applies to the rows that allow it. `branco` gives `branquear`, `foco` gives `foquista`, and `Marrocos` gives `marroquino`.
5. Before a suffix that starts with `a`, `o` or `u`, a final `qu` becomes `c` and `gu` becomes `g` when the base ends in `-que` or `-gue`. `Moçambique` gives `moçambicano`, and `toque` gives `tocar`.

Only the rule `drop_final_unstressed_vowel_and_s` rests on an owner ruling. The accent of an unstressed suffix in step 3 follows Acordo Ortográfico 1990, Base XI. The removal of the base accent follows Base XIII for `-mente` and for suffixes that start with `z`, and the table applies it to every stressed suffix. The saved sources do not state the `c` and `g` alternations in steps 4 and 5, so their source is `NOT FOUND`. Two Ciberdúvidas answers state the `ç` to `c` step only in part.

A suffix that is `attested_only` is recognised in analysis but never generated, unless the caller names it.

## Attested forms that the rules do not give

Some words keep an irregular form: `camoniano` from `Camões`, `sonolento` from `sono`. They are rows in `exceptions`. For these bases and suffixes, `derive`, `gentilic` and `toponym` return the attested form alone, with `attested` true, and not the regular form. `derive("Camões", "iano")` gives `camoniano`. The analyzer reads these forms when the caller names the base.

A join that gives no word gives no form. A stem that ends in the vowel that the suffix starts with has no form (`pó` and `-oso`), except for a gentilic or a place name, where `Ibaté` gives `ibateense`. A stem that already ends in the start of the suffix has no form (`mágica` and `-ico`). A `-s` before a suffix that starts with `s` is written once (`Jurebestão`).

## Gentilics

`gentilic` gives the regular formation of a gentilic. It does not know the attested gentilics: it gives `portense` for `Porto`, where the attested form is `portuense`, and `francense` for `França`, where the attested form is `francês`. Attested gentilics come from the toponym dataset in `tugalex`: `TugaLexicon.toponym("Porto")[0]["demonyms"]` lists them, and `TugaLexicon.gentilic("portuense")` gives the place. `gentilic` does not call `tugalex`.

## Suffix tables

<!-- derivation-tables:start -->

### Suffixes with a source

| Suffix | Kind | Result | Base | Meaning | Trimming rules, in order | Source |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| -oso | Derivation | ADJ | NOUN/PROPN | provido de; abundante em | ao_cao_to_ci, drop_final_unstressed_vowel_and_s, drop_final_unstressed_vowel, keep_final_consonant, keep_final_stressed_vowel | Pezatti 1989, Alfa 33 |
| -ento | Derivation | ADJ | NOUN | abundante em; com a qualidade de | drop_final_unstressed_vowel, drop_final_em, keep_final_consonant | Pezatti 1989, Alfa 33 |
| -udo | Derivation | ADJ | NOUN | provido de (muitas vezes parte do corpo) | drop_final_unstressed_vowel, drop_final_ao, keep_final_consonant | Pezatti 1989, Alfa 33 |
| -ável | Derivation | ADJ | VERB | que se pode V | drop_infinitive_ending | Abralin, Sufixos de duas faces |
| -eiro | Derivation | ADJ | NOUN/PROPN | relativo a | drop_final_unstressed_vowel_and_s, drop_final_unstressed_vowel, drop_final_em, keep_final_consonant | Rio-Torto 1998, Alfa 42 |
| -esco | Derivation | ADJ | NOUN/PROPN | semelhante a; próprio de | drop_final_unstressed_vowel, keep_final_consonant, keep_final_stressed_vowel | Rio-Torto 1998, Alfa 42 |
| -ino | Derivation | ADJ | NOUN/PROPN | semelhante a; relativo a | drop_final_unstressed_vowel_and_s, drop_final_unstressed_vowel, keep_final_consonant | Rio-Torto 1998, Alfa 42 |
| -ico | Derivation | ADJ | NOUN/PROPN | relativo a | drop_final_unstressed_vowel_and_s, drop_final_ia, drop_final_unstressed_vowel, keep_final_consonant | Priberam DLPO, sufixo-ico |
| -al | Derivation | ADJ | NOUN | relativo a | drop_final_unstressed_vowel, keep_final_consonant, keep_final_stressed_vowel | Rio-Torto 1998, Alfa 42 |
| -iano | Derivation | ADJ | NOUN/PROPN | relativo a (nome próprio) | keep_final_consonant, drop_final_unstressed_vowel | Ciberduvidas 10950 |
| -ista | Derivation | NOUN | NOUN/PROPN | adepto de; profissional de; especialista em | ao_to_an, drop_final_unstressed_vowel, keep_final_consonant, keep_final_stressed_vowel | Arean-Garcia 2011, ALFAL |
| -ismo | Derivation | NOUN | NOUN/PROPN | doutrina de; atitude de | ao_to_an, drop_final_unstressed_vowel, keep_final_consonant, keep_final_stressed_vowel | Priberam DLPO, suf-ismo |
| -eiro | Derivation | NOUN | NOUN/PROPN | agente; profissional de | drop_final_unstressed_vowel_and_s, drop_final_unstressed_vowel, drop_final_em, keep_final_consonant | Basilio 1987, quoted in Melo & Gomes 2000 |
| -dor | Derivation | NOUN | VERB | agente: que V | drop_infinitive_r | Rio-Torto 1998, Alfa 42 |
| -ice | Derivation | NOUN | NOUN/ADJ | qualidade pejorativa de | drop_final_unstressed_vowel, keep_final_consonant | Pezatti 1990, Alfa 34 |
| -agem | Derivation | NOUN | VERB | ação ou resultado de V | drop_infinitive_ending | Pezatti 1990, Alfa 34 |
| -agem | Derivation | NOUN | NOUN/ADJ | coletivo; estado de | ao_to_an, drop_final_unstressed_vowel, keep_final_consonant | Pezatti 1990, Alfa 34 |
| -ada | Derivation | NOUN | NOUN | golpe; coletivo; evento | drop_final_unstressed_vowel, keep_final_consonant | Rio-Torto 1998, Alfa 42 |
| -aria | Derivation | NOUN | NOUN | lugar de; atividade de | drop_final_unstressed_vowel, keep_final_consonant | Caetano, Rivalidade sufixal |
| -ar | Derivation | VERB | NOUN/ADJ/PROPN | conversão: fazer, usar ou tornar a base | drop_final_unstressed_vowel_and_s, drop_final_unstressed_vowel, keep_final_consonant, keep_final_stressed_vowel | PUC-Rio, verbos denominais em -ar |
| -ear | Derivation | VERB | NOUN/ADJ | tornar ou fazer como a base | drop_final_unstressed_vowel, keep_final_consonant | PUC-Rio, verbos denominais em -ar |
| -izar | Derivation | VERB | NOUN/ADJ/PROPN | tornar a base | drop_final_unstressed_vowel_and_s, drop_final_unstressed_vowel, keep_final_consonant, keep_final_stressed_vowel | Pereira 2009, Verba 36 |
| -ificar | Derivation | VERB | NOUN/ADJ | tornar a base (causativo) | drop_final_unstressed_vowel, keep_final_consonant | Pereira 2009, Verba 36 |
| -ense | Gentilic | ADJ | PROPN | natural de; relativo a (padrão) | drop_final_ia, ao_to_an, drop_final_unstressed_vowel, keep_final_stressed_vowel, keep_final_consonant | Antunes, Pardo and Almeida 2017, STIL |
| -ano | Gentilic | ADJ | PROPN | natural de | drop_final_unstressed_vowel, keep_final_stressed_vowel, keep_final_consonant | Antunes 2017, dissertacao UFSCar |
| -ino | Gentilic | ADJ | PROPN | natural de | drop_final_is_after_l, drop_final_unstressed_vowel, keep_final_consonant | Melo & Gomes 2000, Adjetivos patrios brasileiros |
| -ês | Gentilic | ADJ | PROPN | natural de | drop_final_unstressed_vowel, ao_to_an, keep_final_consonant, keep_final_stressed_vowel | Ciberduvidas 36997 |
| -ita | Gentilic | ADJ | PROPN | natural de (helenismos, topónimos bíblicos) | drop_final_unstressed_vowel, keep_final_consonant | Ciberduvidas 37273 |
| -eiro | Gentilic | ADJ | PROPN | natural de (poucos gentílicos) | drop_final_unstressed_vowel_and_s, drop_final_unstressed_vowel, keep_final_consonant | Ciberduvidas 32614 |
| -ão | Gentilic | ADJ | PROPN | natural de | drop_final_anha, drop_final_unstressed_vowel | Antunes 2017, dissertacao UFSCar |
| -lândia | Place name | PROPN | PROPN | terra, país (de -land + -ia) | keep_final_stressed_vowel, keep_final_consonant, drop_final_unstressed_vowel | Ciberduvidas 11671 |
| -ia | Place name | PROPN | PROPN | locativo pátrio latino | drop_final_unstressed_vowel, keep_final_consonant | Ciberduvidas 11671 |
| -stão | Place name | PROPN | PROPN | terra, país (persa -stan) | keep_final_stressed_vowel, keep_final_consonant | Ciberduvidas 11671 |
| -ópolis | Place name | PROPN | PROPN | cidade (grego polis) | drop_final_unstressed_vowel, keep_final_consonant, keep_final_stressed_vowel | Ciberduvidas 4847 |

### Suffixes without a source for generation

The analysis reads these. `derive` makes them only when the caller names the suffix.

| Suffix | Kind | Result | Base | Meaning |
| :--- | :--- | :--- | :--- | :--- |
| -ítico | Derivation | ADJ | NOUN/PROPN | relativo a |
| -ático | Derivation | ADJ | NOUN/PROPN | relativo a |
| -ota | Gentilic | ADJ | PROPN | natural de |
| -ónia | Place name | PROPN | PROPN | região; país |
| -burgo | Place name | PROPN | PROPN | cidade (alemão -burg) |

### Trimming rules

| Rule | Effect | Source |
| :--- | :--- | :--- |
| `drop_final_unstressed_vowel` | A final unstressed -a, -e or -o is the thematic vowel and falls before the suffix. | Pezatti 1989, Alfa 33 |
| `drop_final_unstressed_vowel_and_s` | A final unstressed -es, -as or -os falls before the suffix. The unaccented spelling marks the vowel as unstressed. | owner ruling, native speaker |
| `drop_final_ia` | A final -ia of a place name falls (supressao of the last elements). | Antunes 2017, dissertacao UFSCar |
| `drop_final_anha` | A final -anha of a place name falls before the gentilic -ao (Alemanha, alemao). | Antunes 2017, dissertacao UFSCar |
| `drop_final_is_after_l` | A final -is after -l falls (Anapolis, anapolino). | Antunes, Pardo and Almeida 2017, STIL |
| `drop_final_em` | An athematic noun in -em loses its whole final (penugem, penugento). | Pezatti 1989, Alfa 33 |
| `drop_final_ao` | An athematic noun in -ao loses its whole final (colhao, colhudo). | Pezatti 1989, Alfa 33 |
| `ao_to_an` | A noun in -ao takes the suffix on its theoretical form in -an (vilao, vilanagem). | Pezatti 1990, Alfa 34 |
| `ao_cao_to_ci` | A noun in -cao takes -oso on its theoretical form in -ci (ambicao, ambicioso). | Pezatti 1989, Alfa 33 |
| `keep_final_consonant` | A final consonant stays and the suffix follows it (Kant, kantiano; Queiros, queirosiano). | Ciberduvidas 10950 |
| `keep_final_stressed_vowel` | A final stressed vowel stays and the suffix follows it (Jundiai, jundiaiense). | Antunes 2017, dissertacao UFSCar |
| `drop_infinitive_r` | A verb gives its theme: the infinitive loses -r and keeps its thematic vowel (armar, arma-dor). | Abralin, Sufixos de duas faces |
| `drop_infinitive_ending` | A verb gives its root: the infinitive loses -ar, -er or -ir (lavar, lav-agem). | Pezatti 1990, Alfa 34 |

### Attested forms that the rules do not give

| Base | Suffix | Form | Note | Source |
| :--- | :--- | :--- | :--- | :--- |
| Camões | -iano | camoniano | base Camões gives camoni-, not a regular cut | Priberam DLPO, camoniano |
| sono | -ento | sonolento | linking consonant -l- | Pezatti 1989, Alfa 33 |
| pau | -ada | paulada | linking consonant -l- | Rio-Torto 1998, Alfa 42 |
| Afeganistão | -ão | afegão | -istão drops | Ciberduvidas 13918 |
| Baudelaire | -iano | baudelairiano | final -e drops and -iano follows; the rule gives -eano | Priberam DLPO, suf-iano |
| Catalunha | -ão | catalão | the stem is catal-, not catalu- | Portal da Lingua Portuguesa, toponimos C |
| Turco | -ia | Turquia | the stress is on the -i- of the suffix and c becomes qu | Ciberduvidas 11671 |

<!-- derivation-tables:end -->

---
[← Phonology](phonology.md) · [Home](index.md) · [Noun gender →](noun_gender.md)
