"""Plural to singular rules (data/plural_rules.json).

Gold pairs are my own forms, checked against the rule names in Said Ali 1966, Gramática
elementar, 'Formação do plural' and 'Plural dos adjetivos', not read back from the code.
"""
import json
from pathlib import Path

import pytest

from tugamorph import PortugueseMorphAnalyzer
from tugamorph._nominal import singular

RULES = Path(__file__).parent.parent / 'tugamorph' / 'data' / 'plural_rules.json'


def pairs(text):
    return [tuple(p.split()) for p in text.replace('\n', ' ').split(',') if p.strip()]


AFTER_VOWEL = pairs("""
casas casa, livros livro, meninas menina, carros carro, mesas mesa, portas porta,
gatos gato, cadeiras cadeira, janelas janela, cidades cidade, noites noite, pontes ponte,
dentes dente, cafés café, sofás sofá, avós avó, irmãs irmã, manhãs manhã, tatus tatu,
bambus bambu, anos ano, contos conto, pessoas pessoa, dias dia, coisas coisa, preços preço,
empresas empresa, jogos jogo, grandes grande, mercados mercado, pais pai, leis lei,
reis rei, bois boi, semanas semana, polícias polícia, exemplos exemplo
""")
ANTES_ES = pairs("""
flores flor, vezes vez, luzes luz, mulheres mulher, senhores senhor, dores dor,
cores cor, lugares lugar, mares mar, narizes nariz, rapazes rapaz,
cruzes cruz, atores ator, motores motor, pintores pintor, doutores doutor, calores calor,
valores valor, favores favor, amores amor, horrores horror, professores professor,
autores autor, tambores tambor, jogadores jogador, trabalhadores trabalhador,
vendedores vendedor, melhores melhor, maiores maior
""")
OES_AES_AOS = pairs("""
milhões milhão, situações situação, corações coração, nações nação, ações ação,
estações estação, opiniões opinião, tubarões tubarão, lições lição, canções canção,
eleições eleição, informações informação, relações relação, funções função,
condições condição, decisões decisão, razões razão, limões limão, balões balão,
botões botão, cães cão, pães pão, capitães capitão, alemães alemão, escrivães escrivão,
mãos mão, irmãos irmão, cidadãos cidadão, órgãos órgão, cristãos cristão, chãos chão,
grãos grão
""")
AIS_OIS_UIS = pairs("""
animais animal, jornais jornal, capitais capital, hospitais hospital, canais canal,
metais metal, sinais sinal, materiais material, locais local, gerais geral,
iguais igual, normais normal, rouxinóis rouxinol, espanhóis espanhol, sóis sol,
lençóis lençol, faróis farol, anzóis anzol, azuis azul, cônsules cônsul
""")
EIS_IS = pairs("""
papéis papel, anéis anel, pincéis pincel, cruéis cruel, fiéis fiel, amáveis amável,
possíveis possível, sensíveis sensível, notáveis notável, automóveis automóvel,
úteis útil, fáceis fácil, hábeis hábil, difíceis difícil, fósseis fóssil,
fuzis fuzil, barris barril, covis covil, ardis ardil, gentis gentil, civis civil
""")
NASAL = pairs("""
homens homem, jardins jardim, bons bom, tons tom, sons som, jovens jovem, bens bem,
nuvens nuvem, viagens viagem, imagens imagem, ordens ordem, origens origem,
atuns atum, alguns algum, fins fim, jardins jardim, mercadorias mercadoria
""")
INVARIABLE = pairs("""
lápis lápis, pires pires, ourives ourives, simples simples, ônibus ônibus, vírus vírus,
atlas atlas, português português, inglês inglês, mês mês, país país, cais cais, gás gás,
tênis tênis, bônus bônus, oásis oásis, cortês cortês, japonês japonês, francês francês
""")
IRREGULAR = pairs("""
réis real, caracteres caráter, males mal, mães mãe, meses mês, países país, gases gás,
fregueses freguês, portugueses português, franceses francês, ingleses inglês,
japoneses japonês, chineses chinês, teses tese, hipóteses hipótese
""")


@pytest.mark.parametrize('plural,expected',
                         AFTER_VOWEL + ANTES_ES + OES_AES_AOS + AIS_OIS_UIS + EIS_IS + NASAL
                         + INVARIABLE + IRREGULAR)
def test_singular(plural, expected):
    assert singular(plural) == expected


@pytest.fixture(scope='module')
def analyzer():
    return PortugueseMorphAnalyzer()


# The most frequent wrong lemmas of Bosque (docs/benchmarks.md) before the plural rules.
@pytest.mark.parametrize('form,tag,lemma', [
    ('anos', 'NOUN', 'ano'), ('contos', 'NOUN', 'conto'), ('pessoas', 'NOUN', 'pessoa'),
    ('dias', 'NOUN', 'dia'), ('vezes', 'NOUN', 'vez'), ('coisas', 'NOUN', 'coisa'),
    ('preços', 'NOUN', 'preço'), ('situações', 'NOUN', 'situação'),
    ('empresas', 'NOUN', 'empresa'), ('jogos', 'NOUN', 'jogo'), ('grandes', 'ADJ', 'grande'),
    ('melhores', 'ADJ', 'melhor'),
])
def test_tagged_plural_lemma(analyzer, form, tag, lemma):
    assert analyzer.lemmatize(form, pos_tag=tag) == lemma


def test_verb_tag_keeps_verb_reading(analyzer):
    assert analyzer.lemmatize('cantas', pos_tag='VERB') == 'cantar'


def test_every_row_has_a_source_and_a_quote_unless_not_found():
    data = json.loads(RULES.read_text(encoding='utf8'))
    for section in ('invariable', 'irregular', 'rules'):
        for row in data[section]:
            assert row['source']
            assert row['source'] == 'NOT FOUND' or row['quote']
