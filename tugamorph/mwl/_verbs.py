"""Mirandese conjugation from rules: infinitive -> cells, form -> analyses.

Sources (docs/mwl.md lists each rule with its page):

- "Convenção": Convenção Ortográfica da Língua Mirandesa, Câmara Municipal de Miranda do
  Douro and Centro de Linguística da Universidade de Lisboa, 1999. Printed page numbers.
- "Ferreira": Amadeu Ferreira, the verb lessons of the course of Mirandese of the SAL
  (2007), on sendim.net/gramatica/berbos. Cited by lesson and paragraph.
"""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from tugamorph import VerbalAnalysis
from tugamorph._conjugate import Cell, Paradigm

_DATA = Path(__file__).with_name("data")
_PERSONS = ((1, "sg"), (2, "sg"), (3, "sg"), (1, "pl"), (2, "pl"), (3, "pl"))
_CLASS = {"ar": 1, "er": 2, "ir": 3}
_INFINITIVE_RE = re.compile(r"[a-zçáéíóúâêôãõ]*(ar|er|ir)")

# The endings of the three models: Convenção pp. 37 (cantar), 38 (comer), 39 (partir).
# Ferreira, lessons "Cunjugaçon de ls berbos an -ar / -er / -ir", §2 (beilar, nacer, bibir), agree.
_ENDINGS = {
    "ar": dict(pres=("o", "as", "a", "amos", "ais", "an"),
               imperf=("aba", "abas", "aba", "ábamos", "ábades", "ában"),
               pret_perf=("ei", "este", "ou", "emos", "estes", "órun"),
               pret_mqp=("ara", "aras", "ara", "áramos", "árades", "áran"),
               subj=("e", "es", "e", "emos", "eis", "en"),
               subj_imperf=("asse", "asses", "asse", "ássemos", "ássedes", "ássen"),
               subj_fut=("ar", "ares", "ar", "armos", "ardes", "áren"),
               inf_pessoal=("ar", "ares", "ar", "armos", "ardes", "áren"),
               imperative="ai", gerund="ando", participle="ado"),
    "er": dict(pres=("o", "es", "e", "emos", "eis", "en"),
               imperf=("ie", "ies", "ie", "iemos", "iedes", "ien"),
               pret_perf=("i", "iste", "iu", "imos", "istes", "írun"),
               pret_mqp=("ira", "iras", "ira", "íramos", "írades", "íran"),
               subj=("a", "as", "a", "amos", "ades", "an"),
               subj_imperf=("isse", "isses", "isse", "íssemos", "íssedes", "íssen"),
               subj_fut=("ir", "ires", "ir", "irmos", "irdes", "íren"),
               inf_pessoal=("er", "eres", "er", "ermos", "erdes", "éren"),
               imperative="ei", gerund="endo", participle="ido"),
    "ir": dict(pres=("o", "es", "e", "imos", "is", "en"),
               imperf=("ie", "ies", "ie", "iemos", "iedes", "ien"),
               pret_perf=("i", "iste", "iu", "imos", "istes", "írun"),
               pret_mqp=("ira", "iras", "ira", "íramos", "írades", "íran"),
               subj=("a", "as", "a", "amos", "ades", "an"),
               subj_imperf=("isse", "isses", "isse", "íssemos", "íssedes", "íssen"),
               subj_fut=("ir", "ires", "ir", "irmos", "irdes", "íren"),
               inf_pessoal=("ir", "ires", "ir", "irmos", "irdes", "íren"),
               imperative="i", gerund="indo", participle="ido"),
}
# Future and conditional: the infinitive + these endings (Convenção pp. 37-39).
_FUTURE = ("ei", "ás", "á", "emos", "eis", "an")
_CONDITIONAL = ("ie", "ies", "ie", "iemos", "iedes", "ien")
_PRES_STEM_STRESSED = (0, 1, 2, 5)
_STEM_STRESSED_CELLS = frozenset(
    [("pres_ind", *_PERSONS[i]) for i in _PRES_STEM_STRESSED]
    + [("subj_pres", *p) for p in _PERSONS] + [("imperative", 2, "sg")])

_ACUTE = str.maketrans("aeiou", "áéíóú")
_PLAIN = str.maketrans("áéíóú", "aeiou")
_VOWELS = "aeiouáéíóúâêôãõ"


@dataclass
class MwlAnalysis(VerbalAnalysis):
    """One reading of a Mirandese verb form. The infinitive is in `lemma_guess`."""


def _fit(stem: str, ending: str, ending_class: str) -> str:
    """The spelling of the stem before *ending* (Convenção pp. 19, 20 and 22: letters C, Ç, G, Qu).

    c is [k] before a, o, u and [s] before e, i; ç is [s] before a, o, u; g is [g] before a, o, u;
    before e and i, [k] is written qu and [g] gu, with a u that is not read.
    """
    first = ending[:1]
    if ending_class == "ar" and first in "eé":
        for plain, spelled in (("ç", "c"), ("c", "qu"), ("g", "gu")):
            if stem.endswith(plain):
                return stem[:-len(plain)] + spelled
    elif ending_class != "ar" and first in "aáoó":
        for plain, spelled in (("c", "ç"), ("qu", "c"), ("gu", "g")):
            if stem.endswith(plain):
                return stem[:-len(plain)] + spelled
    return stem


def _stress(stem: str, ending: str, glide_i: bool = False) -> str:
    """The stem with an acute accent on its stressed vowel, before *ending*.

    The stressed vowel is the last vowel of the stem. In a falling diphthong (ai, ei, oi, ou,
    au, ui) the accent goes on the first vowel (béilan, Ferreira -ar §8). A u between q or g
    and e or i is not a vowel (Convenção pp. 20 and 22: toquen, pegue). With *glide_i*, a final
    i of the stem is a glide and the vowel before it takes the accent (antrúbio, Ferreira -iar §2.1).
    """
    letters = list(stem)
    following = letters[1:] + [ending[:1]]
    end = len(letters) - 1 if glide_i and stem.endswith("i") else len(letters)
    vowels = [i for i in range(end) if letters[i] in _VOWELS and not (
        letters[i] == "u" and i > 0 and letters[i - 1] in "qg" and following[i] in ("e", "i", "é", "í"))]
    if not vowels:
        return stem
    last = vowels[-1]
    if letters[last] in "iu" and last - 1 in vowels:
        last -= 1
    letters[last] = letters[last].translate(_ACUTE)
    return "".join(letters)


@lru_cache(maxsize=1)
def _tables() -> tuple[dict[str, tuple[str, ...]], dict[str, dict[Cell, tuple[str, ...]]]]:
    """The classes of the listed -iar verbs, and the cells of the irregular verbs."""
    classes: dict[str, tuple[str, ...]] = {}
    with (_DATA / "classes.tsv").open(encoding="utf8", newline="") as handle:
        for row in csv.DictReader((line for line in handle if not line.startswith("#")), delimiter="\t"):
            classes[row["infinitive"]] = tuple(row["classes"].split(";"))
    irregular: dict[str, dict[Cell, tuple[str, ...]]] = {}
    with (_DATA / "irregular.tsv").open(encoding="utf8", newline="") as handle:
        for row in csv.DictReader((line for line in handle if not line.startswith("#")), delimiter="\t"):
            cell = (row["tense_mood"], int(row["person"]) if row["person"] else None, row["number"] or None)
            irregular.setdefault(row["infinitive"], {})[cell] = tuple(row["forms"].split(";")) if row["forms"] else ()
    return classes, irregular


def _rules(infinitive: str, kind: str) -> dict[Cell, list[str]]:
    """The paradigm of *infinitive* by the rules of one class.

    *kind* is "regular" (the models of Convenção pp. 37-39), "iar1" (stress before the i of
    -iar: antrúbio, Ferreira -iar §2.1), "iar2" (stress on the i: bario, barían, baríe,
    Ferreira -iar §2.2) or "ear" (an i after the e of the stem under stress: bareio,
    Ferreira -iar/-ear II §3).
    """
    ending_class = infinitive[-2:]
    endings = _ENDINGS[ending_class]
    stem = infinitive[:-2]
    cells: dict[Cell, list[str]] = {}

    def put(tense_mood: str, person: int | None, number: str | None, form: str) -> None:
        have = cells.setdefault((tense_mood, person, number), [])
        if form not in have:
            have.append(form)

    def stem_form(ending: str, accent: bool) -> str:
        """A form with the stress on the stem. *accent*: the accent rules ask for a mark."""
        base = _fit(stem + "i" if kind == "ear" else stem, ending, ending_class)
        if kind == "iar1":
            accent = True  # a proparoxytone (Convenção p. 27, rule 2.3.1)
        if kind == "iar2" and ending[:1] == "e":
            accent = True  # baríe: without the accent, ie is the diphthong of tenie (Convenção p. 26, 2.1.2.1)
        return (_stress(base, ending, glide_i=kind == "iar1") if accent else base) + ending

    def ending_form(ending: str) -> str:
        return _fit(stem, ending, ending_class) + ending

    # A paroxytone in -n takes an acute accent (Convenção p. 27, rule 2.2.2: cánten, póngan),
    # a proparoxytone always does (rule 2.3.1: cómamos).
    for i, (person, number) in enumerate(_PERSONS):
        ending = endings["pres"][i]
        put("pres_ind", person, number,
            stem_form(ending, ending.endswith("n")) if i in _PRES_STEM_STRESSED else ending_form(ending))
        ending = endings["subj"][i]
        if ending_class != "ar":
            put("subj_pres", person, number, stem_form(ending, ending.endswith("n") or i in (3, 4)))
        elif i in _PRES_STEM_STRESSED:
            put("subj_pres", person, number, stem_form(ending, ending.endswith("n")))
        else:
            if kind == "regular":
                put("subj_pres", person, number, ending_form(ending))  # cantemos, canteis (Convenção p. 37)
            # béilemos, béiledes (Ferreira -ar §2 and §6); the only forms of the -iar and -ear models
            put("subj_pres", person, number, stem_form(("emos", "edes")[i - 3], True))
        for tense_mood in ("imperf", "pret_perf", "pret_mqp", "subj_imperf", "subj_fut", "inf_pessoal"):
            put(tense_mood, person, number, ending_form(endings[tense_mood][i]))
        put("fut_ind", person, number, infinitive + _FUTURE[i])
        put("conditional", person, number, infinitive + _CONDITIONAL[i])
    # The imperative has own forms in the 2nd persons only: the present without -s, and -ai, -ei
    # or -i (Convenção pp. 37-39; Ferreira -ar §4).
    put("imperative", 2, "sg", cells[("pres_ind", 3, "sg")][0])
    put("imperative", 2, "pl", stem + endings["imperative"])
    put("infinitive", None, None, infinitive)
    put("gerund", None, None, stem + endings["gerund"])
    put("participle", None, "msg", stem + endings["participle"])
    return cells


def _kinds(infinitive: str) -> tuple[str, ...]:
    """The classes of a verb: the ones listed in data/classes.tsv, else by its ending."""
    listed = _tables()[0].get(infinitive)
    if listed:
        return listed
    if infinitive.endswith("ear"):
        return ("ear",)  # Ferreira -iar/-ear II §3
    if infinitive.endswith("iar") and infinitive[-4:-3] not in _VOWELS:
        return ("iar2",)  # Ferreira -iar §2.2: the verbs of the 2nd type are regular
    return ("regular",)


def conjugate(infinitive: str) -> Paradigm:
    """The simple forms of a Mirandese verb: (tense_mood, person, number) -> forms.

    The labels are those of `tugamorph.conjugate`. A verb follows the rules of its class; the
    cells of data/irregular.tsv replace the rule cells of an irregular verb. An empty cell there
    removes the cell (a defective verb). Raises ValueError for a word that is no infinitive.
    """
    if not _INFINITIVE_RE.fullmatch(infinitive):
        raise ValueError(f"{infinitive!r} is not an infinitive")
    cells: dict[Cell, list[str]] = {}
    for kind in _kinds(infinitive):
        # An -iar verb of the -ear kind takes the stem-stressed forms of its -ear twin
        # (arrodiar: arrodeio, Ferreira -iar/-ear II §4).
        twin = infinitive[:-3] + "ear" if kind == "ear" and infinitive.endswith("iar") else infinitive
        for cell, forms in _rules(twin, kind).items():
            if twin != infinitive and cell not in _STEM_STRESSED_CELLS:
                continue
            have = cells.setdefault(cell, [])
            have += [form for form in forms if form not in have]
    for cell, forms in _tables()[1].get(infinitive, {}).items():
        if forms:
            cells[cell] = list(forms)
        else:
            cells.pop(cell, None)
    return {cell: tuple(forms) for cell, forms in cells.items()}


def verb_forms(infinitive: str) -> frozenset[str]:
    """Every simple form of a verb, without its cells."""
    return frozenset(form for forms in conjugate(infinitive).values() for form in forms)


# Every ending of the rules, without accents, longest first: the keys of the analysis.
_SUFFIXES = sorted({e.translate(_PLAIN) for table in _ENDINGS.values() for value in table.values()
                    for e in ((value,) if isinstance(value, str) else value)}
                   | {"r" + e.translate(_PLAIN) for e in _FUTURE + _CONDITIONAL}
                   | {"edes", "ie", "io", "ia", "ias", "ian", "ies", "ien", "iemos", "iedes", "r"},
                   key=len, reverse=True)


def _candidates(form: str) -> set[str]:
    """Infinitives whose rule paradigm can hold *form*: take off an ending, the accent and the spelling."""
    plain = form.translate(_PLAIN)
    out = set()
    # The future and conditional add their ending to the whole infinitive (Convenção pp. 37-39).
    for ending in _FUTURE + _CONDITIONAL:
        suffix = ending.translate(_PLAIN)
        if plain.endswith(suffix) and len(plain) > len(suffix):
            infinitive = plain[:-len(suffix)]
            if infinitive.endswith(("ar", "er", "ir")):
                out.add(infinitive)
    for suffix in _SUFFIXES:
        if not plain.endswith(suffix) or len(plain) == len(suffix):
            continue
        stem = plain[:-len(suffix)]
        stems = {stem}
        for spelled, base in (("qu", "c"), ("gu", "g"), ("ç", "c"), ("c", "ç"), ("c", "qu"), ("g", "gu")):
            if stem.endswith(spelled):
                stems.add(stem[:-len(spelled)] + base)
        if stem.endswith("ei"):
            stems.add(stem[:-1])  # -ear: bareio -> bare-
            stems.add(stem[:-2] + "i")  # its -iar twin: arrodeio -> arrodi-
        out.update(s + e for s in stems for e in ("ar", "er", "ir")
                   if e != "ar" or any(ch in _VOWELS for ch in s))
    return out


def analyze(form: str, infinitives: frozenset[str] | set[str] | None = None) -> list[MwlAnalysis]:
    """Every reading of *form* by the rules and the irregular verbs; empty when no rule makes it.

    Every infinitive has a rule paradigm, so the infinitive in `lemma_guess` is a guess: "canto"
    gives cantar, canter and cantir. Pass *infinitives* to keep the readings of those verbs only.
    """
    form = form.lower()
    candidates = _candidates(form) | set(_tables()[1])
    if infinitives is not None:
        candidates &= set(infinitives)
    readings = []
    for infinitive in sorted(candidates):
        if not _INFINITIVE_RE.fullmatch(infinitive):
            continue
        for (tense_mood, person, number), forms in conjugate(infinitive).items():
            if form in forms:
                readings.append(MwlAnalysis(
                    conjugation_class=_CLASS[infinitive[-2:]], tense_mood=tense_mood, person=person,
                    number=number, is_past_participle=tense_mood == "participle", lemma_guess=infinitive))
    return readings
