"""Diminutives are read as a listed base plus a diminutive suffix.

Gold pairs come from Ribeiro 1885, Grammatica portugueza, par. 237-238, and Said Ali
1966, Gramatica elementar, "Diminutivos". -ito and -ico also end non-diminutives, so a
base word from DIMINUTIVE_BASES decides. No saved source names -ino as a diminutive
suffix; the xfail rows name that gap.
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
]


@pytest.mark.parametrize("word,root,suffix,base", SOURCE_EXAMPLES)
def test_diminutive_with_base(analyzer, word, root, suffix, base):
    r = analyzer.analyze(word)
    assert r.suffix == (suffix, SuffixCategory.DIMINUTIVE)
    assert r.root == root
    assert r.lemma_guess == base


@pytest.mark.parametrize("word", ["histórico", "político", "latino", "bonito", "apito", "menino"])
def test_not_a_diminutive(analyzer, word):
    r = analyzer.analyze(word)
    assert not (r.suffix and r.suffix[1] == SuffixCategory.DIMINUTIVE)
    assert r.lemma_guess is None or r.lemma_guess not in ("pequeno", "gato")


@pytest.mark.xfail(strict=True, reason="no saved source names -ino as a diminutive suffix")
@pytest.mark.parametrize("word", ["pequenino", "pequenininho"])
def test_ino_diminutive_gap(analyzer, word):
    r = analyzer.analyze(word)
    assert r.suffix[1] == SuffixCategory.DIMINUTIVE
    assert r.lemma_guess == "pequeno"
