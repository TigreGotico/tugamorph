"""Loader, scoring and docs-freshness checks for the benchmark harness. No network."""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from benchmarks import report  # noqa: E402
from benchmarks.datasets import DATASETS, _bosque_variety, parse_conllu  # noqa: E402
from benchmarks.ud_map import SYSTEMS  # noqa: E402
from benchmarks.run import ERRORS, Scorer, new_block, predicted_feats, score_sentence  # noqa: E402

CONLLU = """\
# sent_id = CF1-1
# text = Vê-lo cantavam.
1-2\tVê-lo\t_\t_\t_\t_\t_\t_\t_\t_
1\tVê\tver\tVERB\t_\tVerbForm=Inf\t0\troot\t_\t_
2\tlo\to\tPRON\t_\tCase=Acc\t1\tobj\t_\t_
2.1\tx\tx\tNOUN\t_\t_\t_\t_\t_\t_
3\tcantavam\tcantar\tVERB\t_\tMood=Ind|Number=Plur|Person=3|Tense=Imp|VerbForm=Fin\t1\tconj\t_\t_

# sent_id = CP2-1
1\tSim\tsim\tINTJ\t_\t_\t0\troot\t_\t_

"""


def test_parse_conllu_keeps_words_lemmas_and_clitic_hosts():
    sentences = parse_conllu(CONLLU.splitlines(keepends=True))
    assert [s.sent_id for s in sentences] == ["CF1-1", "CP2-1"]
    assert [(f, u, lemma) for f, u, lemma, _ in sentences[0].tokens] == [
        ("Vê", "VERB", "ver"), ("lo", "PRON", "o"), ("cantavam", "VERB", "cantar")]
    assert sentences[0].tokens[2][3]["Tense"] == "Imp"
    assert sentences[0].clitic_hosts == [("Vê-lo", "ver")]
    assert sentences[1].clitic_hosts == []


def test_bosque_variety_from_sent_id_prefix():
    assert _bosque_variety("CF1-1") == "pt-BR"
    assert _bosque_variety("CP2-1") == "pt-PT"


def test_predicted_feats_for_an_imperfect_and_a_participle():
    scorer = Scorer()
    assert predicted_feats(scorer.analyze("cantavam", "VERB")) == {
        "Mood": "Ind", "Tense": "Imp", "VerbForm": "Fin", "Person": "3", "Number": "Plur"}
    assert predicted_feats(scorer.analyze("cantadas", "VERB")) == {"VerbForm": "Part", "Number": "Plur"}
    assert predicted_feats(scorer.analyze("mesa", "NOUN")) is None


def test_score_sentence_counts_by_hand():
    sentence = parse_conllu(CONLLU.splitlines(keepends=True))[0]
    block, errors = new_block(), {s: Counter() for s in SYSTEMS}
    scorer = Scorer()
    assert scorer.lemma("cantavam", None) == scorer.lemma("cantavam", "VERB") == "cantar"
    score_sentence(scorer, sentence, [block], errors)
    # Two VERB tokens have a gold lemma. The lowercased form is right for neither.
    assert block["lemma"]["baseline"]["VERB"] == [2, 0]
    assert block["lemma"]["no_pos"]["all"][0] == 3
    assert errors["baseline"][("cantavam", "cantar", "cantavam", "VERB")] == 1
    assert ("cantavam", "cantar", "cantar", "VERB") not in errors["gold_pos"]
    assert block["hosts"][0] == 1
    # "cantavam" matches on all five features. "Vê" has only VerbForm=Inf in the gold.
    assert block["verbs"] == 2 and block["exact"][1] >= 1


def test_every_dataset_has_a_result_file_with_its_split_and_license():
    for name, ds in DATASETS.items():
        result = json.loads((report.RESULTS / f"{name}.json").read_text(encoding="utf-8"))
        assert (result["dataset"], result["split"], result["license"]) == (name, ds.split, ds.license)
        errors = json.loads((ERRORS / f"{name}.json").read_text(encoding="utf-8"))
        assert len(errors["no_pos"]) == len(errors["gold_pos"]) == 50
        assert set(errors["no_pos"][0]) == {"form", "gold", "predicted", "upos", "count"}


def test_docs_page_matches_result_files():
    results = report.read_results()
    assert report.PAGE.read_text(encoding="utf-8") == report.render(results)


def test_figure_data_matches_result_files():
    expected = report.figure_data(report.read_results())
    stored = json.loads((ROOT / "docs" / "img" / "benchmarks.json").read_text(encoding="utf-8"))
    assert stored == expected
