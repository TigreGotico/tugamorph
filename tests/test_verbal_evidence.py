"""A verbal reading needs evidence: a noun or adjective tag rules it out, and an untagged
plural (-ais, -eis, -is) or -aria noun keeps its nominal reading when its singular is a listed word.
Without the tugalex word list, an untagged form with such an ending has no verbal reading."""
import pytest

import tugamorph
from tugamorph import PortugueseMorphAnalyzer


@pytest.fixture(scope="module")
def analyzer():
    return PortugueseMorphAnalyzer()


def has_verbal(result):
    return result.verbal is not None and result.verbal.tense_mood != "none"


@pytest.mark.parametrize("word,pos", [
    ("mercado", "NOUN"), ("cansado", "ADJ"), ("casas", "NOUN"), ("fechada", "ADJ"),
    ("livraria", "NOUN"), ("Estados", "PROPN")])
def test_a_nominal_tag_rules_out_a_verbal_reading(analyzer, word, pos):
    assert not has_verbal(analyzer.analyze(word, pos_tag=pos))


@pytest.mark.parametrize("word,lemma", [
    ("casas", "casar"), ("cantaria", "cantar"), ("mercado", "mercar"), ("cantado", "cantar")])
def test_a_verb_tag_keeps_the_verbal_reading(analyzer, word, lemma):
    assert analyzer.lemmatize(word, pos_tag="VERB") == lemma


@pytest.mark.parametrize("word,lemma", [
    ("cantas", "cantar"), ("sabes", "saber"), ("cantais", "cantar"), ("venderia", "vender")])
def test_an_untagged_verb_whose_singular_is_not_a_word_stays_verbal(analyzer, word, lemma):
    assert analyzer.lemmatize(word) == lemma


def test_without_the_word_list_an_ambiguous_ending_is_not_verbal(monkeypatch):
    monkeypatch.setattr(tugamorph._analyzer, "_lexicon_words", lambda: None)
    plain = PortugueseMorphAnalyzer()
    assert not has_verbal(plain.analyze("animais"))
    assert plain.lemmatize("animais", pos_tag="VERB") == "animar"
