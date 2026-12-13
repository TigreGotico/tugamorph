"""Mirandese verb morphology against forms copied by hand from the saved sendim.net verb pages
(Papers/Languages/Iberian/Mirandese/sendim_berbos/verbs.jsonl)."""
import subprocess
import sys

import pytest

from tugamorph import NoParadigm
from tugamorph.mwl import analyze, conjugate, verb_forms

# (infinitive, cell, forms)
GOLD = [
    ("cantar", ("participle", None, "msg"), ("cantado",)),
    ("cantar", ("pres_ind", 1, "sg"), ("canto",)),
    ("cantar", ("pres_ind", 3, "pl"), ("cántan",)),
    ("cantar", ("pret_perf", 3, "pl"), ("cantórun",)),
    ("cantar", ("subj_fut", 3, "pl"), ("cantáren",)),
    ("cantar", ("imperative", 2, "pl"), ("cantai",)),
    ("bender", ("participle", None, "msg"), ("bendido",)),
    ("bender", ("pres_ind", 2, "sg"), ("bendes",)),
    ("bender", ("pret_perf", 1, "sg"), ("bendi",)),
    ("partir", ("pres_ind", 1, "pl"), ("partimos",)),
    ("partir", ("pret_perf", 3, "pl"), ("partírun",)),
    ("partir", ("imperative", 2, "pl"), ("parti",)),
    ("ser", ("pres_ind", 1, "sg"), ("sou",)),
    ("ser", ("pres_ind", 2, "sg"), ("sós", "yes")),
    ("ser", ("pres_ind", 3, "sg"), ("ye", "yê")),
    ("ser", ("pret_perf", 3, "pl"), ("fúrun",)),
    ("ser", ("imperative", 2, "sg"), ("sei", "sé")),
    ("ir", ("pres_ind", 1, "sg"), ("bou",)),
    ("ir", ("pres_ind", 2, "pl"), ("ides",)),
    ("traer", ("pres_ind", 1, "sg"), ("trago", "traio")),
    ("traier", ("pres_ind", 1, "sg"), ("trago", "traio")),
    ("tener", ("participle", None, "msg"), ("tubido", "tenido")),
    ("tener", ("pres_ind", 1, "sg"), ("tengo",)),
    ("tener", ("pret_perf", 3, "sg"), ("tubo",)),
    ("haber", ("pres_ind", 3, "sg"), ("há", "hai")),
    ("haber", ("pres_ind", 1, "pl"), ("hemos", "habemos")),
    ("haber", ("pret_perf", 1, "sg"), ("hoube",)),
]


@pytest.mark.parametrize("infinitive, cell, forms", GOLD)
def test_cell(infinitive, cell, forms):
    assert conjugate(infinitive)[cell] == forms


def test_infinitive_and_verb_forms():
    assert conjugate("cantar")[("infinitive", None, None)] == ("cantar",)
    assert {"canto", "cántan", "cantórun", "cantai"} <= verb_forms("cantar")


def test_unknown_infinitive_as_in_pt():
    with pytest.raises(NoParadigm):
        conjugate("xyzar")
    with pytest.raises(ValueError):
        conjugate("casa")


def test_analyze_ambiguous_form_lists_every_reading():
    # "fui": pretérito perfeito of ser, 1st and 3rd person singular, 695 times in the archive.
    readings = {(a.lemma_guess, a.tense_mood, a.person, a.number, a.archive_count)
                for a in analyze("fui")}
    assert ("ser", "pret_perf", 1, "sg", 695) in readings
    assert ("ser", "pret_perf", 3, "sg", 695) in readings


def test_analyze_unknown_form():
    assert analyze("qwertyx") == []


def test_analyze_carries_count_and_class():
    (reading,) = [a for a in analyze("cantórun") if a.lemma_guess == "cantar"]
    assert (reading.tense_mood, reading.person, reading.number) == ("pret_perf", 3, "pl")
    assert reading.archive_count == 1
    assert reading.conjugation_class == 1


def test_import_tugamorph_does_not_load_mwl():
    code = "import sys, tugamorph; sys.exit(any(m.startswith('tugamorph.mwl') for m in sys.modules))"
    assert subprocess.run([sys.executable, "-c", code]).returncode == 0


def test_two_infinitives_share_a_lemma_cell():
    assert {a.lemma_guess for a in analyze("trai")} == {"traer", "traier"}
    assert ("infinitive", None, None) in conjugate("traer")
