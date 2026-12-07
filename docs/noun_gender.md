# Noun gender

`noun_gender(word)` returns the grammatical gender of a Portuguese noun.

```python
from tugamorph import noun_gender

noun_gender("problema")    # "Masc"
noun_gender("síndromes")   # "Fem"
noun_gender("estudante")   # "Both"
noun_gender("tatu")        # None
```

| Value | Meaning |
| :--- | :--- |
| `"Fem"` | The noun is feminine. |
| `"Masc"` | The noun is masculine. |
| `"Both"` | The noun takes both genders. |
| `None` | No exception entry and no suffix rule applies, or the word is a closed-class word (`uma`, `agora`). |

A plural form takes the gender of its singular. The function does not use the context of the word.

## What Both means

`"Both"` covers three cases:

- A common-gender noun has one form and takes both articles with the same meaning: `o estudante`, `a estudante`. A grammar calls it a noun of two genders.
- A free-gender noun is a noun that a dictionary lists as feminine or masculine, with the same meaning: `personagem`.
- A noun such as `capital` or `grama` changes its meaning with the gender: `a capital` (the city), `o capital` (the money).

The function does not tell the cases apart. The groups are in `tugamorph/data/noun_gender.json`, each with its source and the UD votes. Seven common-gender nouns have no dictionary page in the papers library, so their group is marked `unsourced` and a reviewer must check it.

## How it decides

1. The exception table. It lists a form first, then the singular of the form.
2. A closed-class word has no gender, unless the exception table lists it as a noun (`o mal`, `o bem`).
3. The suffix rules, longest suffix first. The first rule that matches decides.
4. `None`.

`scripts/gen_noun_gender.py` chooses the suffix rules from a list of candidate suffixes, longest first. A candidate is a rule when it has at least 5 forms, and at least 90% of its votes and 85% of its forms agree with its majority gender. Each rule in `tugamorph/data/noun_gender_ud.json` carries its counts as its source. Two manual rules in `noun_gender.json` hold first and replace a generated rule of the same suffix: `-ema` and `-grama`, the Greek neuter nouns (`problema`, `morfema`, `telegrama`, `holograma`), all Masc. The rule is a partial match of the sources: see Sources. Their feminine nouns (`gema`, `algema`, `alfazema`, `seriema`, `jurema`, `postema`, `grama`) are manual exceptions. A manual rule for `-oma` or `-ama` is not in the data, because `soma`, `coma`, `goma` and `cama` are feminine.

The rules in the data are:

| Gender | Suffixes |
| :--- | :--- |
| `Fem` | `-ância`, `-ência`, `-agem`, `-dade`, `-tude`, `-eza`, `-ose`, `-são`, `-ura`, `-ção`, `-ez`, `-a` |
| `Masc` | `-ema`, `-grama` (manual), `-mento`, `-ismo`, `-ume`, `-or`, `-o` |

The nouns of `-l`, `-e`, `-ão`, `-ice`, `-oma`, `-ista`, `-ite`, `-ente`, `-z`, `-m` and `-s` split between the two genders, so they are not rules. A noun in `-l` that has no entry (`vogal`, `vertical`) has no gender.

The exception table has two files. `noun_gender.json` holds the manual entries, each group with its source (`text2spoken NOUN_GENDER`, `native speaker report`, a grammar or a dictionary, or `unsourced` for a word that a reviewer must check). `noun_gender_ud.json` holds the nouns that the suffix rules get wrong or leave open, with the UD vote counts as the source.

A form enters the UD table only under these conditions:
- It has at least 3 letters and 3 votes.
- At least 50% of its tokens, PROPN tokens excluded, are tagged NOUN. This keeps out tagging noise (`uma`, `agora`, `importante`).
- A plural form has an entry only when its singular has no gender from the rules or the manual entries. The singular path decides otherwise.
- The rules give another answer. A form whose majority gender equals the rule answer has no entry.
- Its minority holds under 20% of the votes (the entry is the majority gender), or has 3 votes or more and 20% or more of the votes (the entry is `"Both"`).

## Accuracy

The score counts singular NOUN tokens of the UD Portuguese treebanks. Each token has one gold gender. A token is right when the function returns that gender. An answer of `"Both"` has its own column. It is not counted as right.

| Table | Scored on | Tokens | Right | Both | Wrong | No answer |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| Rules and entries from all splits, with the manual entries | all splits | 183,739 | 98.02% | 0.82% | 0.38% | 0.78% |
| Rules and entries from the train splits only, with the manual entries | dev and test splits | 51,245 | 97.15% | 1.01% | 0.41% | 1.43% |

The first row measures the data that the package ships, on the data that made it. The second row chooses the suffix rules and the entries from the train splits and scores the other splits. The manual entries are in both rows and have no held-out check. PUD and PPrincipe have no train split, so they count as held out.

## Sources

| Claim | Source |
| :--- | :--- |
| Greek derivatives in `-ma` and `-ta` are masculine (`clima`, `cometa`). | Júlio Ribeiro, Grammatica Portugueza, 1885, §217, pp. 92-93. It covers `-ma` and `-ta` as a class, so it supports `-ema` and `-grama` in part. |
| `asthma`, `cataplasma` and `khrisma` are feminine. `apostema` takes either gender. | Ribeiro 1885, pp. 92-93. |
| `problema`, `telegrama`, `lema` and `sistema` are masculine. | Said Ali, Gramática elementar, 9th ed., 1966, pp. 27-28. |
| A common-gender noun has one ending and two grammatical genders, marked by `o` or `a`. | Said Ali 1966, p. 26. |
| `problema`, `morfema` and `telegrama` are `nome masculino`. `gema`, `alfazema`, `piracema`, `ema`, `algema`, `seriema`, `jurema` and `postema` are `nome feminino`. | Dicionário Priberam. The `nome masculino` label on the `gema` page belongs to the verb `gemer`. |
| `postema` is feminine in the data. | Priberam. Ribeiro 1885, p. 92, lists `apostema` in either gender. |
| The common-gender nouns are `nome de dois géneros`. `agente` also has a masculine-only sense. | Priberam. |
| `personagem` is `nome feminino ou masculino`. | Priberam, and Ribeiro 1885, p. 92, for free gender. |
| `cal` and `cárie` are `nome feminino`. `pente`, `mal`, `bem` and `nada` are `nome masculino`. | Priberam. |
| `bens` is a plural of `bem`. | Priberam labels it `nome masculino plural`. |
| `males` | Priberam has no label for it. It appears only in examples under `mal`. |

No source in the papers library lists these common-gender nouns: `automobilista`, `motorista`, `taxista`, `terrorista`, `gerente`, `adolescente` and `servente`. They stay `unsourced`.

## Data licence

The UD counts derive from the Portuguese treebanks of [Universal Dependencies](https://universaldependencies.org), release 2.19. The licence of each treebank:

| Treebank | Licence |
| :--- | :--- |
| Alienista, Bosque, GSD, PetroGold, PortJur, PPrincipe | CC BY-SA 4.0 |
| DANTEStocks, Porttinari | CC BY 4.0 |
| PUD | CC BY-SA 3.0 |
| CINTIL | CC BY-NC-ND 4.0 |

The data files `noun_gender.json`, `noun_gender_ud.json` and `tests/data/ud_noun_votes.tsv` carry these terms with attribution to the treebank authors.

---
[← Derivation](derivation.md) · [Home](index.md)
