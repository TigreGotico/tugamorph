"""Look-up of the Mirandese verb table: infinitive -> cells, form -> analyses."""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from tugamorph import NoParadigm, VerbalAnalysis
from tugamorph._conjugate import Cell, Paradigm

_TABLE = Path(__file__).with_name("data") / "verbs.tsv"

# (mode, tense) of the table -> tense_mood label of the pt API
_TENSE_MOOD = {
    ("nominal", "infinitive"): "infinitive",
    ("nominal", "participle"): "participle",
    ("nominal", "gerund"): "gerund",
    ("indicative", "present"): "pres_ind",
    ("indicative", "imperfect"): "imperf",
    ("indicative", "perfect"): "pret_perf",
    ("indicative", "pluperfect"): "pret_mqp",
    ("indicative", "future"): "fut_ind",
    ("subjunctive", "present"): "subj_pres",
    ("subjunctive", "imperfect"): "subj_imperf",
    ("subjunctive", "future"): "subj_fut",
    ("conditional", "present"): "conditional",
    ("imperative", "present"): "imperative",
    ("personal_infinitive", "present"): "inf_pessoal",
}
_CLASS = {"ar": 1, "er": 2, "ir": 3}


@dataclass
class MwlAnalysis(VerbalAnalysis):
    """One reading of a form, with the number of times the form occurs in the Sendim archive."""
    archive_count: int = 0


def _cell(tense_mood: str, person: str) -> Cell:
    if tense_mood == "participle":
        return (tense_mood, None, "msg")
    if not person:
        return (tense_mood, None, None)
    return (tense_mood, int(person[0]), person[1:])


@lru_cache(maxsize=1)
def _load() -> tuple[dict[str, Paradigm], dict[str, list[MwlAnalysis]]]:
    cells: dict[str, dict[Cell, list[str]]] = {}
    readings: dict[str, list[MwlAnalysis]] = {}
    with _TABLE.open(encoding="utf8", newline="") as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            inf, form = row["infinitive"], row["form"]
            tense_mood = _TENSE_MOOD[row["mode"], row["tense"]]
            cell = _cell(tense_mood, row["person"])
            cells.setdefault(inf, {}).setdefault(cell, []).append(form)
            readings.setdefault(form, []).append(MwlAnalysis(
                conjugation_class=_CLASS[inf[-2:]] if inf[-2:] in _CLASS else None,
                tense_mood=tense_mood, person=cell[1], number=cell[2],
                is_past_participle=tense_mood == "participle", lemma_guess=inf,
                archive_count=int(row["archive_count"])))
    return {inf: {c: tuple(f) for c, f in table.items()} for inf, table in cells.items()}, readings


def conjugate(infinitive: str) -> Paradigm:
    """The simple forms of a verb: (tense_mood, person, number) -> forms.

    The labels are those of `tugamorph.conjugate`. Raises ValueError for a word that is no
    infinitive, and NoParadigm (a ValueError) for an infinitive that the table does not list.
    """
    paradigms = _load()[0]
    if infinitive not in paradigms:
        if not re.fullmatch(r"[a-zà-ú]*(ar|er|ir|or|ôr)", infinitive):
            raise ValueError(f"{infinitive!r} is not an infinitive")
        raise NoParadigm(f"{infinitive}: not in the Sendim em Linha verb table")
    return dict(paradigms[infinitive])


def verb_forms(infinitive: str) -> frozenset[str]:
    """Every simple form of a verb, without its cells."""
    return frozenset(form for forms in conjugate(infinitive).values() for form in forms)


def analyze(form: str) -> list[MwlAnalysis]:
    """Every reading of *form* in the table, empty when the form is unknown. Each reading names its infinitive in `lemma_guess`."""
    return list(_load()[1].get(form, ()))
