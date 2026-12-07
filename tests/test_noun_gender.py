"""Noun gender (data/noun_gender.json, data/noun_gender_ud.json).

The gold gender of each noun is its UD Portuguese r2.19 vote count, Fem/Masc, from singular
NOUN tokens (CC BY-SA 4.0, https://universaldependencies.org). It is not read back from the
suffix rules. tests/data/ud_noun_votes.tsv holds the votes of every form; the gold table
below must match it. A noun with no UD votes is in UNSOURCED.
"""
from pathlib import Path

import pytest

from tugamorph import noun_gender

VOTES = Path(__file__).parent / 'data' / 'ud_noun_votes.tsv'

# word, gender, Fem votes, Masc votes
GOLD = [
    ('síndrome', 'Fem', 3, 1), ('foto', 'Fem', 10, 0), ('moto', 'Fem', 3, 0), ('mão', 'Fem', 76, 0),
    ('lei', 'Fem', 202, 0), ('flor', 'Fem', 58, 0), ('mulher', 'Fem', 187, 0),
    ('análise', 'Fem', 331, 0), ('pele', 'Fem', 11, 0), ('cidade', 'Fem', 229, 0),
    ('casa', 'Fem', 272, 0), ('mesa', 'Fem', 30, 0), ('liberdade', 'Fem', 96, 0),
    ('operação', 'Fem', 165, 0), ('viagem', 'Fem', 63, 0), ('ordem', 'Fem', 133, 0),
    ('paz', 'Fem', 46, 0), ('luz', 'Fem', 59, 0), ('voz', 'Fem', 45, 0), ('cor', 'Fem', 35, 0),
    ('ponte', 'Fem', 21, 0), ('noite', 'Fem', 163, 2), ('classe', 'Fem', 54, 0),
    ('árvore', 'Fem', 6, 0), ('mãe', 'Fem', 79, 0), ('série', 'Fem', 132, 1),
    ('paixão', 'Fem', 12, 0), ('nação', 'Fem', 10, 0), ('aprendizagem', 'Fem', 9, 0),
    ('juventude', 'Fem', 5, 0),
    ('problema', 'Masc', 0, 166), ('mapa', 'Masc', 0, 175), ('dia', 'Masc', 1, 706),
    ('leite', 'Masc', 0, 16), ('sangue', 'Masc', 1, 21), ('livro', 'Masc', 0, 98),
    ('homem', 'Masc', 0, 130), ('sistema', 'Masc', 0, 413), ('programa', 'Masc', 0, 207),
    ('diploma', 'Masc', 0, 29), ('tema', 'Masc', 1, 70), ('carro', 'Masc', 0, 85),
    ('amor', 'Masc', 0, 25), ('calor', 'Masc', 0, 46), ('avião', 'Masc', 0, 25),
    ('irmão', 'Masc', 0, 21), ('coração', 'Masc', 0, 15), ('país', 'Masc', 0, 389),
    ('governo', 'Masc', 0, 350), ('ministro', 'Masc', 0, 148), ('pai', 'Masc', 0, 83),
    ('clima', 'Masc', 0, 40), ('órgão', 'Masc', 0, 76), ('fim', 'Masc', 0, 304),
    ('tribunal', 'Masc', 0, 48), ('sal', 'Masc', 0, 40), ('sinal', 'Masc', 0, 114),
    ('nariz', 'Masc', 0, 5),
    ('personagem', 'Both', 3, 4), ('capital', 'Both', 36, 37),
]
UNSOURCED = [('tribo', 'Fem'), ('cal', 'Fem'), ('pente', 'Masc'), ('cárie', 'Fem')]
PLURALS = [('problemas', 'Masc'), ('síndromes', 'Fem'), ('cidades', 'Fem'), ('mãos', 'Fem'),
           ('leis', 'Fem'), ('flores', 'Fem'), ('corações', 'Masc'), ('países', 'Masc'),
           ('capitais', 'Both'), ('irmãos', 'Masc'), ('operações', 'Fem'), ('Problemas', 'Masc')]


def ud_votes():
    rows = (line.split('\t') for line in VOTES.read_text(encoding='utf8').splitlines())
    return {form: (int(fem), int(masc)) for form, fem, masc in rows}


@pytest.mark.parametrize('word,gender,fem,masc', GOLD)
def test_gold_matches_ud_votes_and_function(word, gender, fem, masc):
    assert ud_votes()[word] == (fem, masc)
    assert noun_gender(word) == gender


@pytest.mark.parametrize('word,gender', UNSOURCED)
def test_unsourced_nouns(word, gender):
    assert noun_gender(word) == gender


@pytest.mark.parametrize('word,gender', PLURALS)
def test_plural_takes_the_gender_of_its_singular(word, gender):
    assert noun_gender(word) == gender


@pytest.mark.parametrize('word', ['tatu', 'bambu', 'lápis', 'xyz', ''])
def test_no_entry_and_no_rule_gives_none(word):
    assert noun_gender(word) is None


def test_exception_beats_suffix_rule():
    assert noun_gender('dor') == 'Fem'  # -or is Masc
    assert noun_gender('diploma') == 'Masc'  # -a is Fem
    assert noun_gender('mão') == 'Fem'  # -o is Masc


def test_suffix_rule_decides_a_word_the_table_lacks():
    assert noun_gender('xadade') == 'Fem'
    assert noun_gender('xamento') == 'Masc'
    assert noun_gender('xação') == 'Fem'


def test_coverage_of_ud_singular_noun_tokens():
    right = wrong = none = 0
    for form, (fem, masc) in ud_votes().items():
        predicted = noun_gender(form)
        for gender, votes in (('Fem', fem), ('Masc', masc)):
            if predicted is None:
                none += votes
            elif predicted in (gender, 'Both'):
                right += votes
            else:
                wrong += votes
    total = right + wrong + none
    print(f'\nUD singular NOUN tokens: {total}; right {100 * right / total:.2f}%, '
          f'wrong {100 * wrong / total:.2f}%, none {100 * none / total:.2f}%')
    assert total == 131704
    assert right / total >= 0.955
    assert wrong / total <= 0.006
