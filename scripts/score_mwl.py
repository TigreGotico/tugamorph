"""Score tugamorph.mwl.conjugate against a private oracle: the saved Sendim em Linha verb pages.

    python3 scripts/score_mwl.py verbs.jsonl [--json out.json] [--diffs out.tsv]

verbs.jsonl holds the Verbix forms that sendim.net shows, one verb page per line:
{"verb", "url", "tenses": {label: {person: [forms, count]}}}. The forms are under CC BY-NC 3.0;
the file stays outside this repository and the wheel. This script reads it and prints numbers
only. A cell agrees when the set of forms of the oracle and of the conjugator are equal.
"""
import argparse
import collections
import csv
import functools
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tugamorph.mwl import conjugate  # noqa: E402
from tugamorph.mwl._verbs import _kinds, _tables  # noqa: E402

LABELS = {
    "Formas nominais / Infinitivo": "infinitive", "Formas nominais / Particípio": "participle",
    "Formas nominais / Gerúndio": "gerund", "Indicativo / Presente": "pres_ind",
    "Indicativo / Pretérito imperfeito": "imperf", "Indicativo / Pretérito perfeito": "pret_perf",
    "Indicativo / Pretérito mais-que-perfeito": "pret_mqp", "Indicativo / Futuro": "fut_ind",
    "Conjuntivo / Presente": "subj_pres", "Conjuntivo / Pretérito imperfeito": "subj_imperf",
    "Conjuntivo / Futuro": "subj_fut", "Condicional": "conditional", "Imperativo": "imperative",
    "Infinitivo pessoal": "inf_pessoal",
}
PERSONS = {"": (None, None), "you": (1, "sg"), "tu": (2, "sg"), "el/eilha": (3, "sg"),
           "nós": (1, "pl"), "bós": (2, "pl"), "eilhes/eilhas": (3, "pl")}


def load(path: str) -> dict[str, dict[tuple, frozenset[str]]]:
    oracle = {}
    for line in Path(path).read_text(encoding="utf8").splitlines():
        page = json.loads(line)
        cells = {}
        for label, persons in page["tenses"].items():
            tense_mood = LABELS[label]
            for person, (text, _count) in persons.items():
                number = PERSONS[person]
                if tense_mood == "participle":
                    number = (None, "msg")
                cells[(tense_mood, *number)] = frozenset(f.strip() for f in text.split(";"))
        for infinitive in cells[("infinitive", None, None)]:
            oracle[infinitive] = cells
    return oracle


# Why a cell differs. "rule:" = the conjugator follows a cited source that the oracle does not
# follow; "defect:" = a known gap of the conjugator (docs/mwl.md, "Known defects").
STEM_VOWEL = "defect: stem vowel alternation (no source in the package lists the verbs)"
VERBS = {
    **{v: STEM_VOWEL for v in ("abeixar", "antrar", "lhebar", "spetar", "bolber", "calcer", "chober", "colher",
                               "correr", "morrer", "poder", "ampedir", "morrir", "pedir", "recebir", "rendir",
                               "seguir", "sentir", "serbir")},
    **{v: "defect: compound of an irregular verb" for v in ("mantener", "çfazer")},
    "coser": "defect: 3rd person singular without -e (cos)",
    "caer": "defect: -aer verb with i (caio); only traer has a source",
    "caincar": "defect: hiatus or diphthong (ca-in-car) is not in the spelling",
    **{v: "rule: accent of a paroxytone in -n (Convenção p. 27, rule 2.2.2)" for v in ("cuntar", "cuncluir")},
    **{v: "rule: the u of gu only before e and i (Convenção p. 20)" for v in ("cunseguir", "stinguir", "çtinguir")},
    **{v: "rule: every -ear verb takes the i (Ferreira -iar/-ear II §3)" for v in ("bendear", "patear")},
}
SPELLING = "rule: c is written qu, ç is written c, before e (Convenção pp. 19 and 22)"
DOUBLE = "rule: the verb has two conjugations (Ferreira -iar/-ear II §4)"
IAR2 = "rule: the 2nd type of -iar has í before e (Ferreira -iar §2.2: baríe)"
IRREGULAR = "rule: the paradigm of an irregular verb in the Convenção or in Ferreira (data/irregular.tsv)"


@functools.lru_cache(maxsize=1)
def _printed() -> dict[tuple, frozenset[str]]:
    """The cells of tests/data/mwl_convencao.tsv, without the circumflex of iê and uô (Adenda)."""
    path = Path(__file__).resolve().parent.parent / "tests" / "data" / "mwl_convencao.tsv"
    out = {}
    with path.open(encoding="utf8", newline="") as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            cell = (row["tense_mood"], int(row["person"]) if row["person"] else None, row["number"] or None)
            out[(row["infinitive"], cell)] = frozenset(row["forms"].replace("iê", "ie").replace("uô", "uo").split(";"))
    return out


def classify(infinitive: str, cell: tuple, gold: frozenset[str], got: frozenset[str]) -> str:
    if infinitive in VERBS:
        return VERBS[infinitive]
    if cell in _tables()[1].get(infinitive, {}) or _printed().get((infinitive, cell)) == got:
        return IRREGULAR
    if len(_kinds(infinitive)) > 1 and gold < got:
        return DOUBLE
    if _kinds(infinitive) == ("iar2",):
        return IAR2
    respelled = {re.sub(r"ç(eis)$", r"c\1", re.sub(r"([cg])(eis)$", lambda m: m[1].replace("c", "q") + "u" + m[2], g))
                 for g in gold}
    if respelled == got:
        return SPELLING
    return "unexplained"


def group(infinitive: str) -> str:
    if infinitive in _tables()[1]:
        return "irregular"
    return "+".join(_kinds(infinitive)) + "/" + infinitive[-2:]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("oracle")
    parser.add_argument("--json")
    parser.add_argument("--diffs")
    args = parser.parse_args()
    oracle = load(args.oracle)
    by_tense = collections.defaultdict(lambda: [0, 0])
    by_group = collections.defaultdict(lambda: [0, 0, 0])
    diffs = []
    reasons: collections.Counter = collections.Counter()
    reason_verbs = collections.defaultdict(set)
    for infinitive, cells in sorted(oracle.items()):
        mine = conjugate(infinitive)
        verb_ok = True
        for cell, gold in cells.items():
            got = frozenset(mine.get(cell, ()))
            by_tense[cell[0]][1] += 1
            if got == gold:
                by_tense[cell[0]][0] += 1
            else:
                verb_ok = False
                reason = classify(infinitive, cell, gold, got)
                reasons[reason] += 1
                reason_verbs[reason].add(infinitive)
                diffs.append((infinitive, group(infinitive), *cell, ";".join(sorted(gold)), ";".join(sorted(got)), reason))
        g = by_group[group(infinitive)]
        g[0] += verb_ok
        g[1] += 1
    total = [sum(v[0] for v in by_tense.values()), sum(v[1] for v in by_tense.values())]
    print(f"verbs in: {len(oracle)}, cells in: {total[1]}, cells that agree: {total[0]} ({total[0] / total[1]:.1%})")
    print("\n| tense_mood | cells | agree | % |\n| :--- | ---: | ---: | ---: |")
    for tense_mood, (ok, n) in sorted(by_tense.items(), key=lambda kv: kv[1][0] / kv[1][1]):
        print(f"| {tense_mood} | {n} | {ok} | {ok / n:.1%} |")
    print("\n| class | verbs | verbs with every cell in agreement | % |\n| :--- | ---: | ---: | ---: |")
    for name, (ok, n, _) in sorted(by_group.items(), key=lambda kv: -kv[1][1]):
        print(f"| {name} | {n} | {ok} | {ok / n:.1%} |")
    print("\n| why the cells differ | cells | verbs |\n| :--- | ---: | ---: |")
    for reason, n in reasons.most_common():
        print(f"| {reason} | {n} | {len(reason_verbs[reason])} |")
    if args.json:
        Path(args.json).write_text(json.dumps({
            "verbs": len(oracle), "cells": total[1], "agree": total[0],
            "by_tense": {k: {"cells": n, "agree": ok} for k, (ok, n) in sorted(by_tense.items())},
            "by_class": {k: {"verbs": n, "agree": ok} for k, (ok, n, _) in sorted(by_group.items())},
            "differences": {k: {"cells": n, "verbs": len(reason_verbs[k])} for k, n in reasons.most_common()},
        }, indent=1, ensure_ascii=False) + "\n", encoding="utf8")
    if args.diffs:
        with open(args.diffs, "w", encoding="utf8") as handle:
            handle.write("infinitive\tclass\ttense_mood\tperson\tnumber\toracle\tconjugate\treason\n")
            for row in diffs:
                handle.write("\t".join("" if x is None else str(x) for x in row) + "\n")
        print(f"\ndiff rows out: {len(diffs)} -> {args.diffs}")


if __name__ == "__main__":
    main()
