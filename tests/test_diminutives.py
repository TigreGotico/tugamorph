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
    assert r.is_double_diminutive


def test_single_diminutive_is_not_double(analyzer):
    assert not analyzer.analyze("pequeninho").is_double_diminutive
