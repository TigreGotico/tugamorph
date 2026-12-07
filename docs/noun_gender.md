# Noun gender

`noun_gender(word)` returns the grammatical gender of a Portuguese noun.

```python
from tugamorph import noun_gender

noun_gender("problema")    # "Masc"
noun_gender("síndromes")   # "Fem"
noun_gender("personagem")  # "Both"
noun_gender("tatu")        # None
```

| Value | Meaning |
| :--- | :--- |
| `"Fem"` | The noun is feminine. |
| `"Masc"` | The noun is masculine. |
| `"Both"` | The noun is in real use with both genders (`personagem`, `capital`). |
| `None` | No exception entry and no suffix rule applies. |

A plural form takes the gender of its singular. The function does not use the context of the word. A noun with two meanings of two genders returns `"Both"` only when it is listed.

## How it decides

1. The exception table. It lists a form first, then the singular of the form.
2. The suffix rules, longest suffix first. The first rule that matches decides.
3. `None`.

The suffix rules are in `tugamorph/data/noun_gender.json`. Each rule has a source with its count of right and wrong forms and tokens in the UD data. A rule with many exceptions is not in the file. For example `-l`, `-e`, `-ão`, `-ice`, `-oma` and `-ista` are not rules, because their nouns split between the two genders.

| Gender | Suffixes |
| :--- | :--- |
| `Fem` | `-ície`, `-dade`, `-ção`, `-são`, `-agem`, `-tude`, `-ose`, `-gem`, `-ez`, `-eza`, `-ura`, `-ância`, `-ência`, `-a` |
| `Masc` | `-ema`, `-grama`, `-ume`, `-or`, `-ismo`, `-mento`, `-o` |

The exception table has two files. `noun_gender.json` holds the manual entries, each group with its source (`text2spoken NOUN_GENDER`, `native speaker report`, or `unsourced` for a word that a reviewer must check). `noun_gender_ud.json` holds the nouns that the suffix rules get wrong or leave open, with the UD vote counts as the source. A form needs 3 votes and a 90% majority. A form with 5 votes and no such majority is `"Both"`. The script `scripts/gen_noun_gender.py` builds the file.

## Accuracy

The score counts singular NOUN tokens of the UD Portuguese treebanks (192,770 tokens). A token is right when the function returns its gender, or `"Both"`.

| Table built from | Scored on | Right | Wrong | No answer |
| :--- | :--- | ---: | ---: | ---: |
| All splits | All splits | 97.21% | 0.46% | 2.33% |
| Train splits | Dev and test splits | 96.48% | 0.50% | 3.02% |

The first row is a fit to the data and gives the upper bound. The second row is the expected score on a text that the table has not seen.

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
