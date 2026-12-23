"""Mirandese conjugation (tugamorph.mwl) against the two sources that the rules cite.

tests/data/mwl_convencao.tsv holds the paradigms of the Convenção Ortográfica da Língua
Mirandesa (1999) as printed; tests/data/mwl_ferreira.tsv the paradigms of Amadeu Ferreira's verb
lessons (2007). Every cell where the conjugator differs from the print is listed below with the
reason.
"""
import csv
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from tugamorph.mwl import analyze, conjugate, verb_forms

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(__file__).resolve().parent / "data"
PERSONS = [(1, "sg"), (2, "sg"), (3, "sg"), (1, "pl"), (2, "pl"), (3, "pl")]


def _rows(name):
    with (DATA / name).open(encoding="utf8", newline="") as handle:
        for row in csv.DictReader((line for line in handle if not line.startswith("#")), delimiter="\t"):
            cell = (row["tense_mood"], int(row["person"]) if row["person"] else None, row["number"] or None)
            yield row["infinitive"], cell, frozenset(row["forms"].split(";"))


# Cells of the Convenção that the conjugator does not copy: (infinitive, cell) -> conjugator forms.
CONVENCAO_DIFFERENCES = {
    # Typos, read on the page images: every other paradigm of pp. 37-59 has the regular ending.
    ("partir", ("subj_pres", 3, "pl")): {"pártan"},       # p. 39 prints párten, the indicative form
    ("ber", ("subj_pres", 2, "sg")): {"beias"},            # p. 44 prints beia
    ("anchir", ("gerund", None, None)): {"anchindo"},      # p. 42 prints anchendo
    ("screbir", ("pret_perf", 2, "pl")): {"screbistes"},   # p. 58 prints srebistes
    # Ferreira's second form of the subjunctive of -ar verbs (lesson -ar §2 and §6).
    ("cantar", ("subj_pres", 1, "pl")): {"cantemos", "cántemos"},
    ("cantar", ("subj_pres", 2, "pl")): {"canteis", "cántedes"},
    # Ferreira's lessons on ser and haber add forms.
    ("ser", ("pres_ind", 2, "sg")): {"sós", "yes"},
    ("ser", ("pres_ind", 3, "sg")): {"ye", "yê"},
    ("ser", ("imperative", 2, "sg")): {"sei", "sé"},
    ("haber", ("pres_ind", 1, "pl")): {"hemos", "habemos"},
    ("haber", ("pres_ind", 2, "pl")): {"heis", "habeis"},
    **{("ser", ("imperf", *p)): {f, "y" + f}
       for p, f in zip(PERSONS, ["era", "eras", "era", "éramos", "érades", "éran"])},
}


def _adenda(forms):
    """The Adenda (2000) drops the circumflex of iê and uô."""
    return frozenset(f.replace("iê", "ie").replace("uô", "uo") for f in forms)


@pytest.mark.parametrize("infinitive", sorted({inf for inf, _, _ in _rows("mwl_convencao.tsv")}))
def test_convencao_paradigms(infinitive):
    printed = {cell: forms for inf, cell, forms in _rows("mwl_convencao.tsv") if inf == infinitive}
    mine = conjugate(infinitive)
    assert set(mine) == set(printed)
    for cell, forms in printed.items():
        expected = CONVENCAO_DIFFERENCES.get((infinitive, cell), _adenda(forms))
        assert set(mine[cell]) == set(expected), cell


# Cells of Ferreira's lessons that the conjugator does not copy.
FERREIRA_DIFFERENCES = {
    # Typos: the cell breaks the pattern of the other paradigms of the lessons.
    ("bibir", ("pret_perf", 1, "pl")): {"bibimos"},            # bibinos
    ("antrubiar", ("pret_mqp", 2, "pl")): {"antrubiárades"},   # antrubiarades
    ("tener", ("pret_mqp", 1, "pl")): {"tubíramos"},           # tubiramos
    ("tener", ("pret_mqp", 2, "pl")): {"tubírades"},           # tubirades
    ("tener", ("subj_pres", 2, "sg")): {"tengas"},             # tenga; the Convenção p. 41 prints tengas
    ("bariar", ("pret_perf", 3, "sg")): {"bariou"},            # bariei, the 1st person
    ("barear", ("pret_perf", 3, "sg")): {"bareou"},            # bareeou
    # The Convenção's forms next to Ferreira's.
    ("beilar", ("subj_pres", 1, "pl")): {"beilemos", "béilemos"},
    ("beilar", ("subj_pres", 2, "pl")): {"beileis", "béiledes"},
    ("ser", ("pres_ind", 3, "sg")): {"ye", "yê"},
}


@pytest.mark.parametrize("infinitive", sorted({inf for inf, _, _ in _rows("mwl_ferreira.tsv")}))
def test_ferreira_paradigms(infinitive):
    mine = conjugate(infinitive)
    for inf, cell, forms in _rows("mwl_ferreira.tsv"):
        if inf == infinitive:
            assert set(mine[cell]) == set(FERREIRA_DIFFERENCES.get((inf, cell), forms)), cell


@pytest.mark.parametrize("infinitive, cell, forms", [
    # spelling of the stem (Convenção pp. 19, 20, 22)
    ("tocar", ("subj_pres", 3, "pl"), ("tóquen",)),
    ("tocar", ("pret_perf", 1, "sg"), ("toquei",)),
    ("pegar", ("subj_pres", 1, "sg"), ("pegue",)),
    ("lhançar", ("subj_pres", 2, "pl"), ("lhanceis", "lháncedes")),
    ("nacer", ("pres_ind", 1, "sg"), ("naço",)),
    ("cunseguir", ("pres_ind", 1, "sg"), ("cunsego",)),
    # accent of a paroxytone in -n and of a falling diphthong (Convenção p. 27; Ferreira -ar §8)
    ("beilar", ("pres_ind", 3, "pl"), ("béilan",)),
    ("abaluar", ("pres_ind", 3, "pl"), ("abalúan",)),
    ("guiar", ("pres_ind", 3, "pl"), ("guían",)),
    # -iar and -ear (Ferreira, lessons -iar/-ear)
    ("balanciar", ("pres_ind", 1, "sg"), ("baláncio",)),
    ("criar", ("subj_pres", 3, "sg"), ("críe",)),
    ("ansaiar", ("pres_ind", 3, "pl"), ("ansáian",)),
    ("passear", ("pres_ind", 1, "sg"), ("passeio",)),
    ("anunciar", ("pres_ind", 1, "sg"), ("anúncio", "anuncio")),
    ("negociar", ("pres_ind", 1, "sg"), ("negócio", "negoceio")),
])
def test_rules(infinitive, cell, forms):
    assert set(conjugate(infinitive)[cell]) == set(forms)


@pytest.mark.parametrize("infinitive", sorted(
    {inf for name in ("mwl_convencao.tsv", "mwl_ferreira.tsv") for inf, _, _ in _rows(name)}
    | {"arrodiar", "crer", "negociar", "rir"}
))
def test_analyze_finds_every_conjugated_form(infinitive):
    """Every form that conjugate makes is found by analyze in the same cell."""
    for cell, forms in conjugate(infinitive).items():
        for form in forms:
            readings = analyze(form, infinitives={infinitive})
            assert cell in {(a.tense_mood, a.person, a.number) for a in readings}, (infinitive, cell, form)


def test_defective_doler_has_third_persons_only():
    paradigm = conjugate("doler")
    assert paradigm[("pres_ind", 3, "sg")] == ("duole",)  # duôle, without the circumflex (Adenda)
    assert ("pres_ind", 1, "sg") not in paradigm
    assert ("imperative", 2, "sg") not in paradigm


def test_cells_and_verb_forms():
    paradigm = conjugate("cantar")
    assert len(paradigm) == 65
    assert paradigm[("infinitive", None, None)] == ("cantar",)
    assert paradigm[("participle", None, "msg")] == ("cantado",)
    assert {"canto", "cántan", "cantórun", "cantai"} <= verb_forms("cantar")


def test_every_infinitive_has_a_paradigm_and_a_non_verb_raises():
    assert conjugate("xyzar")[("pres_ind", 1, "sg")] == ("xyzo",)
    with pytest.raises(ValueError):
        conjugate("casa")


def test_analyze_ambiguous_form_lists_every_reading():
    readings = {(a.lemma_guess, a.tense_mood, a.person, a.number) for a in analyze("fui")}
    assert ("ser", "pret_perf", 1, "sg") in readings
    assert ("ser", "pret_perf", 3, "sg") in readings
    assert ("ir", "pret_perf", 1, "sg") in readings


def test_analyze_regular_form_and_filter():
    (reading,) = analyze("cantórun", infinitives={"cantar"})
    assert (reading.lemma_guess, reading.tense_mood, reading.person, reading.number) == ("cantar", "pret_perf", 3, "pl")
    assert reading.conjugation_class == 1
    assert "cantar" in {a.lemma_guess for a in analyze("canto")}
    # trai: present of traer/traier, and the rule imperative of a verb *trair
    assert {a.lemma_guess for a in analyze("trai")} == {"traer", "traier", "trair"}
    assert {a.lemma_guess for a in analyze("trai", infinitives={"traer", "traier"})} == {"traer", "traier"}
    assert analyze("qwrtx") == []


@pytest.mark.parametrize("form", ["Canto", "CANTO", "Cantarei", "CANTAREI", "Cantórun", "CANTÓRUN"])
def test_analyze_ignores_case(form):
    """Case does not change the readings, including at the start of a sentence."""
    assert analyze(form) == analyze(form.lower())


@pytest.mark.parametrize("form", ["123ar", "123", "Canto.", "", "qwrtx", "ÁÉÍÓÚ", "çAR", "💣ar"])
def test_analyze_returns_a_list_for_arbitrary_strings(form):
    """A string that makes no valid infinitive candidate has no readings."""
    assert analyze(form) == []


def test_import_tugamorph_does_not_load_mwl():
    code = "import sys, tugamorph; sys.exit(any(m.startswith('tugamorph.mwl') for m in sys.modules))"
    assert subprocess.run([sys.executable, "-c", code]).returncode == 0


def test_package_data_is_apache_and_has_no_verb_table():
    """The wheel ships the rules data only: no copy of the Verbix table (CC BY-NC) of sendim.net."""
    globs = tomllib.loads((ROOT / "pyproject.toml").read_text())["tool"]["setuptools"]["package-data"]["tugamorph"]
    shipped = {p.name for g in globs if g.startswith("mwl/") for p in (ROOT / "tugamorph").glob(g)}
    assert shipped == {"README.md", "classes.tsv", "irregular.tsv"}
    assert "Apache-2.0" in (ROOT / "tugamorph" / "mwl" / "data" / "README.md").read_text(encoding="utf8")
    assert not list((ROOT / "tugamorph").rglob("verbs.tsv"))
