"""Diminutives are read as a listed base plus a diminutive suffix.

Gold pairs come from Ribeiro 1885, Grammatica portugueza, par. 237-238, and Said Ali
1966, Gramatica elementar, "Diminutivos". -ito and -ico also end non-diminutives, so a
base word decides (DIMINUTIVE_BASES, plus the tugalex word list when installed).
-ino/-ina and the doubled diminutive (pequenininho) follow an owner ruling (native pt-PT
speaker); no saved source names -ino.
"""
import pytest

from tugamorph import PortugueseMorphAnalyzer, SuffixCategory


@pytest.fixture(scope="module")
def analyzer():
    return PortugueseMorphAnalyzer()


SOURCE_EXAMPLES = [
    ("gatinho", "gat", "inho", "gato"),
    ("mocita", "moc", "ita", "moça"),
    ("irmãzinha", "irmã", "zinha", "irmã"),
    ("cafezinho", "cafe", "zinho", "café"),
    ("livrinho", "livr", "inho", "livro"),
    ("livrozinho", "livro", "zinho", "livro"),
    ("florzinha", "flor", "zinha", "flor"),
    ("cãozito", "cão", "zito", "cão"),
    ("mesinha", "mes", "inha", "mesa"),
    ("pequeninho", "pequen", "inho", "pequeno"),
    ("pequenito", "pequen", "ito", "pequeno"),
    ("pequenico", "pequen", "ico", "pequeno"),
    ("pequenino", "pequen", "ino", "pequeno"),  # owner ruling
    ("pequenina", "pequen", "ina", "pequena"),  # feminine suffix, feminine base
]


@pytest.mark.parametrize("word,root,suffix,base", SOURCE_EXAMPLES)
def test_diminutive_with_base(analyzer, word, root, suffix, base):
    r = analyzer.analyze(word)
    assert r.suffix == (suffix, SuffixCategory.DIMINUTIVE)
    assert r.root == root
    assert r.lemma_guess == base


@pytest.mark.parametrize("word", ["histórico", "político", "latino", "bonito", "apito", "menino", "destino", "favorito"])
def test_not_a_diminutive(analyzer, word):
    r = analyzer.analyze(word)
    assert not (r.suffix and r.suffix[1] == SuffixCategory.DIMINUTIVE)
    assert r.lemma_guess is None or r.lemma_guess not in ("pequeno", "gato")


DOUBLED = [
    ("pequenininho", "pequen", "inho", "pequeno"),  # owner ruling: -in- + -inho
    ("pequenininha", "pequen", "inha", "pequena"),
    ("pequenitinho", "pequen", "inho", "pequeno"),
]


@pytest.mark.parametrize("word,root,suffix,base", DOUBLED)
def test_doubled_diminutive(analyzer, word, root, suffix, base):
    r = analyzer.analyze(word)
    assert r.suffix == (suffix, SuffixCategory.DIMINUTIVE)
    assert r.root == root
    assert r.lemma_guess == base
    assert r.diminutive_depth == 2


def test_single_diminutive_is_not_double(analyzer):
    assert analyzer.analyze("pequeninho").diminutive_depth == 1


STACKS = [
    ("menininhazinha", "menin", "zinha", "menina", 2),  # Ribeiro & Silva 2024, p.19
    ("cachorrinhozinho", "cachorr", "zinho", "cachorro", 2),
    ("pouquinhozinhozinho", "pouqu", "zinho", "pouco", 3),
    ("livrinholo", "livr", "olo", "livro", 2),  # Ribeiro 1885, par. 238 (bolinholo)
]


@pytest.mark.parametrize("word,root,suffix,base,depth", STACKS)
def test_stacks_from_the_literature(analyzer, word, root, suffix, base, depth):
    r = analyzer.analyze(word)
    assert r.suffix == (suffix, SuffixCategory.DIMINUTIVE)
    assert (r.root, r.lemma_guess, r.diminutive_depth) == (root, base, depth)


def test_zinho_then_inho_is_not_read(analyzer):
    # Ribeiro & Silva 2024, p.19: "-zinho + -inho" was not observed
    assert analyzer.analyze("gatozinhoinho").diminutive_depth == 0


@pytest.mark.parametrize("word", ["farinha", "toucinho", "arminho", "alvarinho"])
def test_base_gender_must_agree(analyzer, word):
    assert analyzer.analyze(word).lemma_guess not in ("faro", "touca", "arma", "alvará")


def test_base_in_e(analyzer):
    assert analyzer.analyze("bigodinho").lemma_guess == "bigode"


@pytest.mark.parametrize("word", ["carinho", "galinha", "sobrinho", "cortinha", "ancinho", "andorinha"])
def test_lexicalised_word_is_no_diminutive(analyzer, word):
    # Priberam links none of these to a base word (data/diminutives.json)
    assert analyzer.analyze(word).diminutive_depth == 0


@pytest.mark.parametrize("word,base", [("igrejinha", "igreja"), ("bigodinho", "bigode"),
                                       ("vaquinha", "vaca"), ("cabelinho", "cabelo")])
def test_priberam_verified_base(analyzer, word, base):
    r = analyzer.analyze(word)
    assert (r.lemma_guess, r.diminutive_depth) == (base, 1)


@pytest.mark.parametrize("word,base", [
    ("cafezinho", "café"), ("livrinho", "livro"), ("gatinho", "gato"), ("irmãzinha", "irmã"),
    ("pequenininho", "pequeno"), ("gato", None), ("apito", None), ("carinho", None)])
def test_result_exposes_the_diminutive_base(analyzer, word, base):
    assert analyzer.analyze(word).base == base
