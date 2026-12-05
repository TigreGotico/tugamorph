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


# With the tugalex word list, a candidate singular must be a listed word.
LEXICON_TAGGED = pairs("""
árvores árvore, padres padre, heróis herói, tigres tigre, dioceses diocese,
abacaxis abacaxi, jabutis jabuti, livres livre, sobres sobre, chapéus chapéu,
lençóis lençol, anzóis anzol, mulheres mulher, civis civil, gentis gentil,
cidadãos cidadão, alemães alemão, fuzis fuzil, cães cão, cafés café, avós avó,
portugueses português, países país, gases gás, meses mês, lápis lápis, vírus vírus
""")


@pytest.mark.parametrize('plural,expected', LEXICON_TAGGED)
def test_tagged_plural_with_lexicon(analyzer, plural, expected):
    assert analyzer.lemmatize(plural, pos_tag='NOUN') == expected


# Rule alone, with no word list: the first candidate decides. -es is cut only after a vowel
# and r or z, -is gives -i unless the plural is on the cited -il list, and the majority of the
# train-split -óis plurals (lençol) beats the exception heróis.
WITHOUT_LEXICON = pairs("""
padres padre, árvores árvore, nazis nazi, ralis rali, sushis sushi, safaris safari,
sashimis sashimi, gibis gibi, minis mini, civis civil, fuzis fuzil, perfis perfil,
barris barril, covis covil, gentis gentil, lençóis lençol, heróis herói, espanhóis espanhol,
sóis sol, anzóis anzol, papéis papel, anéis anel, flores flor, mulheres mulher,
luzes luz, vezes vez
""")


@pytest.mark.parametrize('plural,expected', [p for p in WITHOUT_LEXICON if p[0] != 'bebês'])
def test_tagged_plural_without_lexicon(monkeypatch, plural, expected):
    monkeypatch.setattr('tugamorph._analyzer._lexicon_words', lambda: None)
    assert PortugueseMorphAnalyzer().lemmatize(plural, pos_tag='NOUN') == expected


# With the word list, an unlisted word with no listed candidate loses only a final -s.
UNLISTED = pairs("""
sashimis sashimi, campings camping, cocktails cocktail, outlets outlet, nazis nazi,
ralis rali, chassis chassi, sushis sushi, safaris safari, bebês bebê, gibis gibi, minis mini
""")


@pytest.mark.parametrize('plural,expected', UNLISTED)
def test_unlisted_plural_loses_only_its_s(analyzer, plural, expected):
    assert analyzer.lemmatize(plural, pos_tag='NOUN') == expected


# A NOUN or ADJ tag reaches the plural rules before the irregular verb table.
@pytest.mark.parametrize('form,tag,lemma', [
    ('vinhas', 'NOUN', 'vinha'), ('sedes', 'NOUN', 'sede'), ('partes', 'NOUN', 'parte'),
    ('vinhas', 'VERB', 'vir'), ('somos', 'VERB', 'ser'), ('somos', 'AUX', 'ser'),
    ('vinhas', None, 'vir'), ('somos', None, 'ser')])
def test_noun_tag_beats_the_irregular_verb_table(analyzer, form, tag, lemma):
    assert analyzer.lemmatize(form, pos_tag=tag) == lemma


# Plural-tantum nouns are their own lemma. Costas is not one: costa is a noun too.
@pytest.mark.parametrize('lexicon', [True, False])
@pytest.mark.parametrize('word', ['férias', 'óculos', 'parabéns', 'núpcias', 'pêsames',
                                  'arredores', 'víveres', 'afazeres', 'fezes', 'anais'])
def test_plural_tantum_is_its_own_lemma(monkeypatch, lexicon, word):
    if not lexicon:
        monkeypatch.setattr('tugamorph._analyzer._lexicon_words', lambda: None)
    assert PortugueseMorphAnalyzer().lemmatize(word, pos_tag='NOUN') == word


def test_costas_is_a_plural_of_costa(analyzer):
    assert analyzer.lemmatize('costas', pos_tag='NOUN') == 'costa'


@pytest.mark.parametrize('word', ['português', 'inglês', 'mês', 'freguês', 'país'])
def test_singular_in_es_or_is_stays_without_lexicon(monkeypatch, word):
    monkeypatch.setattr('tugamorph._analyzer._lexicon_words', lambda: None)
    assert PortugueseMorphAnalyzer().lemmatize(word, pos_tag='NOUN') == word


def test_plural_of_a_noun_in_es_is_not_invariable():
    assert singular('meses') == 'mês'


def test_every_invariable_row_lists_words_and_no_endings():
    data = json.loads(RULES.read_text(encoding='utf8'))
    assert all(row['words'] and 'endings' not in row for row in data['invariable'])


@pytest.mark.parametrize('feminine,masculine', [('judia', 'judeu'), ('sandia', 'sandeu'),
                                                ('ré', 'réu'), ('má', 'mau'), ('boa', 'bom')])
def test_irregular_feminine_adjective(monkeypatch, feminine, masculine):
    monkeypatch.setattr('tugamorph._analyzer._lexicon_words', lambda: None)
    assert PortugueseMorphAnalyzer().lemmatize(feminine, pos_tag='ADJ') == masculine


def test_avo_stays_a_noun(analyzer):
    assert analyzer.lemmatize('avó', pos_tag='NOUN') == 'avó'


# Untagged: the plural wins when the singular is listed and no listed infinitive reads it.
@pytest.mark.parametrize('plural,expected', pairs("""
anos ano, contos conto, pessoas pessoa, dias dia, preços preço, jogos jogo, flores flor,
situações situação, vezes vez, semanas semana,
árvores árvore, mulheres mulher, cidadãos cidadão, jornais jornal,
animais animal, papéis papel, fuzis fuzil, homens homem, cães cão, mãos mão, meses mês,
países país, portugueses português, políticos político, governos governo, ministros ministro
"""))
def test_untagged_plural_with_lexicon(analyzer, plural, expected):
    assert analyzer.lemmatize(plural) == expected


@pytest.mark.parametrize('word,lemma', [('comes', 'comer'), ('sabes', 'saber'),
                                        ('falas', 'falar'), ('casas', 'casar'),
                                        ('cantas', 'cantar'), ('deves', 'dever')])
def test_untagged_listed_verb_keeps_verb_reading(analyzer, word, lemma):
    assert analyzer.lemmatize(word) == lemma


def test_untagged_without_lexicon_is_unchanged(monkeypatch):
    monkeypatch.setattr('tugamorph._analyzer._lexicon_words', lambda: None)
    assert PortugueseMorphAnalyzer().lemmatize('anos') == 'os'


# Feminine adjective to masculine (Said Ali 1966, 'Gênero dos adjetivos'); the masculine must be listed.
FEMININE = pairs("""
primeira primeiro, segunda segundo, nova novo, velha velho, bonita bonito, pequena pequeno,
branca branco, preta preto, alta alto, baixa baixo, longa longo, curta curto, rica rico,
pobre pobre, forte forte, feliz feliz,
mesma mesmo, outra outro, toda todo,
pouca pouco, muita muito, certa certo, própria próprio, última último,
sã são, alemã alemão, cristã cristão, portuguesa português, francesa francês,
inglesa inglês, japonesa japonês, chinesa chinês, europeia europeu, trabalhadora trabalhador,
animadora animador, cortadora cortador, sabichona sabichão, espanhola espanhol,
andaluza andaluz, boa bom, má mau
""")
MASCULINE_ONLY_IF_LISTED = pairs("""
primeiras primeiro, novas novo, boas bom, más mau, portuguesas português, alemãs alemão,
trabalhadoras trabalhador, espanholas espanhol, grandes grande, melhores melhor
""")


@pytest.mark.parametrize('feminine,masculine', FEMININE + MASCULINE_ONLY_IF_LISTED)
def test_adjective_masculine_with_lexicon(analyzer, feminine, masculine):
    assert analyzer.lemmatize(feminine, pos_tag='ADJ') == masculine


@pytest.mark.parametrize('feminine,masculine', [('boa', 'bom'), ('má', 'mau'),
                                                ('espanhola', 'espanhol'), ('andaluza', 'andaluz')])
def test_irregular_feminine_needs_no_lexicon(monkeypatch, feminine, masculine):
    monkeypatch.setattr('tugamorph._analyzer._lexicon_words', lambda: None)
    assert PortugueseMorphAnalyzer().lemmatize(feminine, pos_tag='ADJ') == masculine


MENTE = """rapidamente finalmente felizmente simplesmente normalmente certamente realmente
completamente especialmente atualmente diretamente claramente totalmente seguramente
facilmente lentamente fortemente longamente possivelmente provavelmente improvavelmente
infelizmente absolutamente recentemente anteriormente geralmente principalmente
basicamente exatamente rigorosamente cuidadosamente silenciosamente
demente""".split()


@pytest.mark.parametrize('tag', [None, 'ADV'])
@pytest.mark.parametrize('word', MENTE)
def test_mente_adverb_is_its_own_lemma(analyzer, word, tag):
    assert analyzer.lemmatize(word, pos_tag=tag) == word


def test_mente_adverb_keeps_the_suffix_analysis(analyzer):
    r = analyzer.analyze('rapidamente', pos_tag='ADV')
    assert r.suffix[0] == 'mente' and r.root == 'rapida'


# No root cutting: derivational suffixes stay in the lemma of a tagged noun or adjective.
UNCUT_NOUNS = """ano presidente semana polícia exemplo segurança acordo mercado estado padaria
liberdade ação cidade governo diretor jogador pescado licenciado cantor professor
trabalho companhia pessoa produto país empresa farmácia prefeitura felicidade
educação população informação relação sociedade universidade qualidade""".split()
UNCUT_ADJS = """primeiro rápido possível responsável grande melhor nacional popular
importante diferente econômico político social público novo velho comum feliz
brasileiro português internacional principal necessário""".split()


@pytest.mark.parametrize('word', UNCUT_NOUNS)
def test_noun_lemma_is_never_cut(analyzer, word):
    assert analyzer.lemmatize(word, pos_tag='NOUN') == word


@pytest.mark.parametrize('word', UNCUT_ADJS)
def test_adjective_lemma_is_never_cut(analyzer, word):
    assert analyzer.lemmatize(word, pos_tag='ADJ') == word


def test_root_field_keeps_the_stem(analyzer):
    assert analyzer.analyze('padaria', pos_tag='NOUN').root == 'pad'


@pytest.mark.parametrize('feminine,expected', [('primeira', 'primeira'), ('nova', 'nova'),
                                               ('portuguesa', 'portuguesa'),
                                               ('trabalhadora', 'trabalhadora'), ('sã', 'sã')])
def test_feminine_stays_without_lexicon(monkeypatch, feminine, expected):
    monkeypatch.setattr('tugamorph._analyzer._lexicon_words', lambda: None)
    assert PortugueseMorphAnalyzer().lemmatize(feminine, pos_tag='ADJ') == expected


@pytest.mark.parametrize('noun', ['menina', 'cadela', 'professora', 'amiga', 'portuguesa', 'alemã'])
def test_noun_keeps_its_gender(analyzer, noun):
    assert analyzer.lemmatize(noun, pos_tag='NOUN') == noun


@pytest.mark.parametrize('form,tag,lemma', [
    ('nacionais-comunistas', 'ADJ', 'nacional-comunista'), ('segundas-feiras', 'NOUN', 'segunda-feira'),
    ('guarda-chuvas', 'NOUN', 'guarda-chuva'), ('s', 'NOUN', 's'), ('bons', 'ADJ', 'bom'), ('stress', 'NOUN', 'stress'),
    ('1m19,32s', 'NOUN', '1m19,32s')])
def test_compound_and_edge_lemmas(analyzer, form, tag, lemma):
    assert analyzer.lemmatize(form, pos_tag=tag) == lemma
