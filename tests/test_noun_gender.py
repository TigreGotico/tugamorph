"""Noun gender (data/noun_gender.json, data/noun_gender_ud.json).

The gold gender of each noun is its UD Portuguese r2.19 vote count, Fem/Masc, from singular
NOUN tokens (https://universaldependencies.org, licences in docs/noun_gender.md). It is not read back from the
suffix rules. tests/data/ud_noun_votes.tsv holds the votes of every form; the gold table
below must match it. A noun with no UD votes is in UNSOURCED.
"""
import json
from pathlib import Path

import pytest

from tugamorph import noun_gender
from tugamorph._nominal import _gender_data

VOTES = Path(__file__).parent / 'data' / 'ud_noun_votes.tsv'

# word, gender, Fem votes, Masc votes
GOLD = [
    ('síndrome', 'Fem', 7, 1), ('foto', 'Fem', 17, 0), ('moto', 'Fem', 6, 0), ('mão', 'Fem', 122, 0),
    ('lei', 'Fem', 324, 1), ('flor', 'Fem', 60, 0), ('mulher', 'Fem', 288, 0),
    ('análise', 'Fem', 356, 0), ('pele', 'Fem', 24, 0), ('cidade', 'Fem', 419, 0),
    ('casa', 'Fem', 484, 0), ('mesa', 'Fem', 67, 0), ('liberdade', 'Fem', 133, 0),
    ('operação', 'Fem', 233, 0), ('viagem', 'Fem', 112, 0), ('ordem', 'Fem', 202, 0),
    ('paz', 'Fem', 139, 0), ('luz', 'Fem', 92, 0), ('voz', 'Fem', 106, 0), ('cor', 'Fem', 48, 0),
    ('ponte', 'Fem', 66, 0), ('noite', 'Fem', 292, 2), ('classe', 'Fem', 97, 0),
    ('árvore', 'Fem', 14, 1), ('mãe', 'Fem', 132, 0), ('série', 'Fem', 211, 1),
    ('paixão', 'Fem', 34, 0), ('nação', 'Fem', 23, 0), ('aprendizagem', 'Fem', 23, 0),
    ('juventude', 'Fem', 21, 0),
    ('problema', 'Masc', 0, 375), ('mapa', 'Masc', 0, 192), ('dia', 'Masc', 1, 1038),
    ('leite', 'Masc', 0, 29), ('sangue', 'Masc', 1, 43), ('livro', 'Masc', 0, 227),
    ('homem', 'Masc', 0, 282), ('sistema', 'Masc', 0, 532), ('programa', 'Masc', 1, 362),
    ('diploma', 'Masc', 0, 39), ('tema', 'Masc', 1, 111), ('carro', 'Masc', 0, 159),
    ('amor', 'Masc', 0, 62), ('calor', 'Masc', 0, 60), ('avião', 'Masc', 0, 56),
    ('irmão', 'Masc', 0, 37), ('coração', 'Masc', 0, 60), ('país', 'Masc', 0, 669),
    ('governo', 'Masc', 0, 445), ('ministro', 'Masc', 0, 291), ('pai', 'Masc', 0, 161),
    ('clima', 'Masc', 0, 69), ('órgão', 'Masc', 0, 88), ('fim', 'Masc', 0, 568),
    ('tribunal', 'Masc', 1, 109), ('sal', 'Masc', 0, 41), ('sinal', 'Masc', 0, 135),
    ('nariz', 'Masc', 0, 6),
    ('tributação', 'Fem', 8, 1),
    ('hidrogenação', 'Fem', 12, 2),
    ('fortaleza', 'Fem', 5, 1),
    ('carrinho', 'Masc', 1, 4),
    ('estufa', 'Fem', 22, 3),
    ('cunha', 'Fem', 8, 1),
    ('estudante', 'Both', 6, 13),
    ('cliente', 'Both', 3, 51),
    ('espiral', 'Fem', 2, 0),
    ('personagem', 'Both', 20, 6), ('capital', 'Both', 89, 79),
]
COMMON_GENDER = ['paciente', 'visitante', 'cronista', 'automobilista', 'jornalista', 'colega',
                 'intérprete', 'atleta', 'presidente', 'jovem', 'colunista', 'burocrata']
# Greek neuter -ma nouns, gender from the dictionary (unsourced grammar fact)
GREEK_NEUTER = ['morfema', 'lexema', 'anagrama', 'holograma', 'cardiograma', 'organograma',
                'histograma', 'pentagrama', 'epigrama', 'monograma']
# Feminine -ema nouns, exceptions to the Greek neuter rule
FEM_EMA = ['algema', 'seriema', 'jurema', 'postema']
# Feminine and masculine -l nouns that no rule decides: the answer is None
OPEN_CLASS_L = ['vogal', 'credencial', 'diagonal', 'vertical', 'cascavel', 'moral']
# Nouns that are also closed-class words: UD NOUN votes bem 0/59, mal 0/37
HOMOGRAPHS = [('mal', 'Masc'), ('males', 'Masc'), ('bem', 'Masc'), ('bens', 'Masc'), ('nada', 'Masc')]
UNSOURCED = [('tribo', 'Fem'), ('cal', 'Fem'), ('pente', 'Masc'), ('cárie', 'Fem')]
PLURALS = [('problemas', 'Masc'), ('síndromes', 'Fem'), ('cidades', 'Fem'), ('mãos', 'Fem'),
           ('leis', 'Fem'), ('flores', 'Fem'), ('corações', 'Masc'), ('países', 'Masc'),
           ('capitais', 'Both'), ('irmãos', 'Masc'), ('operações', 'Fem'), ('Problemas', 'Masc'), ('braços', 'Masc'), ('preços', 'Masc')]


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


@pytest.mark.parametrize('word', ['tatu', 'lápis', 'xyz', '', 'uma', 'agora', 'sim', 'as'])
def test_no_entry_and_no_rule_gives_none(word):
    assert noun_gender(word) is None


@pytest.mark.parametrize('word', GREEK_NEUTER)
def test_greek_neuter_nouns_are_masculine(word):
    assert noun_gender(word) == 'Masc'
    assert noun_gender(word + 's') == 'Masc'


@pytest.mark.parametrize('word', FEM_EMA)
def test_feminine_ema_noun_is_an_exception_to_the_rule(word):
    assert noun_gender(word) == 'Fem'
    assert noun_gender(word + 's') == 'Fem'


@pytest.mark.parametrize('word', OPEN_CLASS_L)
def test_l_nouns_without_an_entry_have_no_gender(word):
    assert noun_gender(word) is None


@pytest.mark.parametrize('word,gender', HOMOGRAPHS)
def test_noun_that_is_also_a_closed_class_word(word, gender):
    assert noun_gender(word) == gender


@pytest.mark.parametrize('word', COMMON_GENDER)
def test_common_gender_noun_takes_both_articles(word):
    assert noun_gender(word) == 'Both'
    assert noun_gender(word + 's') == 'Both'


def test_exception_beats_suffix_rule():
    assert noun_gender('dor') == 'Fem'  # -or is Masc
    assert noun_gender('diploma') == 'Masc'  # -a is Fem
    assert noun_gender('mão') == 'Fem'  # -o is Masc


def test_suffix_rule_decides_a_word_the_table_lacks():
    assert noun_gender('xadade') == 'Fem'
    assert noun_gender('xamento') == 'Masc'
    assert noun_gender('xação') == 'Fem'


def test_coverage_of_ud_singular_noun_tokens():
    shares = {'right': 0, 'both': 0, 'wrong': 0, 'none': 0}
    for form, (fem, masc) in ud_votes().items():
        predicted = noun_gender(form)
        for gender, votes in (('Fem', fem), ('Masc', masc)):
            key = ('none' if predicted is None else 'both' if predicted == 'Both'
                   else 'right' if predicted == gender else 'wrong')
            shares[key] += votes
    total = sum(shares.values())
    print(f'\nUD singular NOUN tokens: {total}; ' + ', '.join(
        f'{k} {100 * v / total:.2f}%' for k, v in shares.items()))
    assert total == 183739
    assert shares['right'] / total >= 0.98
    assert shares['wrong'] / total <= 0.0039


MANUAL = json.loads((Path(__file__).parents[1] / 'tugamorph' / 'data' / 'noun_gender.json').read_text(encoding='utf8'))
STILL_UNSOURCED = {'automobilista', 'motorista', 'taxista', 'terrorista', 'gerente', 'adolescente', 'servente'}


def test_only_the_listed_entries_are_unsourced():
    marked = {w for g in MANUAL['exceptions'] if 'unsourced' in g['source'] for w in g['words']}
    marked_plurals = {w for w in marked if w.endswith('s') and w[:-1] in marked}
    assert marked - marked_plurals == STILL_UNSOURCED
    assert all('unsourced' not in row['source'] for row in MANUAL['rules'])


def test_every_group_cites_a_named_source():
    for group in MANUAL['exceptions']:
        assert group['source'].startswith(('text2spoken', 'native speaker', 'Priberam', 'common-gender',
                                           'free gender', 'unsourced', 'nouns that are also', 'UD r2.19'))
    assert all('Ribeiro 1885' in r['source'] and 'Said Ali' in r['source'] for r in MANUAL['rules'])


def test_personagem_is_free_gender_not_common_gender():
    groups = {w: g['source'] for g in MANUAL['exceptions'] for w in g['words']}
    assert groups['personagem'].startswith('free gender') and 'nome feminino ou masculino' in groups['personagem']
    assert groups['estudante'].startswith('common-gender')
    assert noun_gender('personagem') == noun_gender('personagens') == 'Both'


def test_personagens_is_an_exception_table_key():
    words = {w for g in MANUAL['exceptions'] for w in g['words']}
    assert 'personagens' in words and 'personagems' not in words
    assert _gender_data()['exceptions']['personagens'] == 'Both'
