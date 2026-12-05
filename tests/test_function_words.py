"""Closed-class words keep their dictionary lemma and are never cut.

Gold lemmas follow the UD Portuguese guidelines, which lemmatise a determiner or pronoun
to the masculine singular and split a contraction into syntactic words: "do" is "de" + "o",
and the lemma of the contraction is the lemma of its first word.
"""
import importlib.util
import json
from pathlib import Path

import pytest

from tugamorph import PortugueseMorphAnalyzer

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def analyzer():
    return PortugueseMorphAnalyzer()


TAGGED = [
    ("mais", "ADV", "mais"), ("como", "ADV", "como"), ("para", "ADP", "para"),
    ("não", "ADV", "não"), ("que", "SCONJ", "que"), ("muito", "ADV", "muito"),
    ("já", "ADV", "já"), ("ainda", "ADV", "ainda"), ("sobre", "ADP", "sobre"),
    ("até", "ADP", "até"), ("contra", "ADP", "contra"), ("durante", "ADP", "durante"),
    ("quando", "ADV", "quando"), ("depois", "ADV", "depois"), ("agora", "ADV", "agora"),
    ("do", "ADP", "de"), ("na", "ADP", "em"), ("pelo", "ADP", "por"), ("ao", "ADP", "a"),
    ("dum", "ADP", "de"), ("nesta", "ADP", "em"),
    ("as", "DET", "o"), ("os", "DET", "o"), ("uma", "DET", "um"), ("estas", "DET", "este"),
    ("minhas", "DET", "meu"), ("aquela", "DET", "aquele"), ("sua", "DET", "seu"),
]


@pytest.mark.parametrize("form,pos,lemma", TAGGED)
def test_closed_class_lemma_with_gold_pos(analyzer, form, pos, lemma):
    assert analyzer.lemmatize(form, pos_tag=pos) == lemma


@pytest.mark.parametrize("form,lemma", [
    ("mais", "mais"), ("como", "como"), ("ainda", "ainda"), ("na", "em"),
    ("as", "o"), ("uma", "um"), ("estas", "este"), ("minhas", "meu")])
def test_closed_class_lemma_without_pos(analyzer, form, lemma):
    assert analyzer.lemmatize(form) == lemma


def test_a_caller_tag_that_names_a_verb_skips_the_table(analyzer):
    labels = [m.label for m in analyzer.analyze("como", pos_tag="VERB").morphemes]
    assert "function_word" not in labels


def test_adverbs_in_mente_keep_the_suffix_analysis(analyzer):
    assert analyzer.analyze("felizmente").segmentation_str() == "[feliz]-[mente]"


def test_a_closed_class_word_has_no_suffix_and_no_verbal_reading(analyzer):
    result = analyzer.analyze("mais")
    assert (result.root, result.suffix, result.verbal) == ("mais", None, None)


def test_data_file_names_its_source_and_a_reading_per_word():
    data = json.loads((ROOT / "tugamorph" / "data" / "function_words.json").read_text(encoding="utf8"))
    assert "train splits" in data["source"] and "Bosque" in data["source"]
    assert "first word" in data["convention"]
    assert data["words"]["as"][0] == ["DET", "o"]
    assert all(readings and all(len(r) == 2 for r in readings) for readings in data["words"].values())


def test_generator_reads_counts_and_contractions():
    spec = importlib.util.spec_from_file_location("gen", ROOT / "scripts" / "gen_function_words.py")
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    conllu = (
        "# sent_id = 1\n"
        "1-2\tdo\t_\t_\t_\t_\t_\t_\t_\t_\n"
        "1\tde\tde\tADP\t_\t_\t0\t_\t_\t_\n"
        "2\to\to\tDET\t_\t_\t0\t_\t_\t_\n"
        "3\tAs\to\tDET\t_\t_\t0\t_\t_\t_\n"
        "4\tcasas\tcasa\tNOUN\t_\t_\t0\t_\t_\t_\n"
        "\n"
        "# sent_id = 2\n"
        "1-2\tdo\t_\t_\t_\t_\t_\t_\t_\t_\n"
        "1\tde\tde\tADP\t_\t_\t0\t_\t_\t_\n"
        "2\to\to\tDET\t_\t_\t0\t_\t_\t_\n"
        "3\tas\to\tDET\t_\t_\t0\t_\t_\t_\n"
        "4\tcasas\tcasa\tNOUN\t_\t_\t0\t_\t_\t_\n\n")
    words = gen.build(conllu.splitlines())
    assert words["as"] == [["DET", "o"]]
    assert words["do"] == [["ADP", "de"]]
    assert "casas" not in words


def test_consigo_takes_the_pronoun_lemma(analyzer):
    assert analyzer.lemmatize("consigo") == "com"


@pytest.mark.xfail(strict=True, reason="tugamorph issue 38: consigo is also conseguir, 1sg present")
def test_consigo_offers_the_verb_reading(analyzer):
    assert analyzer.lemmatize("consigo", pos_tag="VERB") == "conseguir"


def test_benchmark_page_names_the_function_word_source():
    text = (ROOT / "docs" / "benchmarks.md").read_text(encoding="utf8")
    assert "train splits of the Bosque, GSD and Porttinari treebanks" in text
