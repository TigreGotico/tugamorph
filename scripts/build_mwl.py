"""Build tugamorph/mwl/data/verbs.tsv from the saved Sendim em Linha verb pages.

    python3 scripts/build_mwl.py verbs.jsonl

Each line of verbs.jsonl is one verb page: {"verb", "url", "tenses": {label: {person: [form, count]}}}.
The infinitive comes from the "Formas nominais / Infinitivo" cell, because the "verb" field of
62 lines is URL-encoded. A cell with two infinitives ("traer; traier") gives each
infinitive the whole paradigm.
"""
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "tugamorph" / "mwl" / "data" / "verbs.tsv"

# page label -> (mode, tense)
LABELS = {
    "Formas nominais / Infinitivo": ("nominal", "infinitive"),
    "Formas nominais / Particípio": ("nominal", "participle"),
    "Formas nominais / Gerúndio": ("nominal", "gerund"),
    "Indicativo / Presente": ("indicative", "present"),
    "Indicativo / Pretérito imperfeito": ("indicative", "imperfect"),
    "Indicativo / Pretérito perfeito": ("indicative", "perfect"),
    "Indicativo / Pretérito mais-que-perfeito": ("indicative", "pluperfect"),
    "Indicativo / Futuro": ("indicative", "future"),
    "Conjuntivo / Presente": ("subjunctive", "present"),
    "Conjuntivo / Pretérito imperfeito": ("subjunctive", "imperfect"),
    "Conjuntivo / Futuro": ("subjunctive", "future"),
    "Condicional": ("conditional", "present"),
    "Imperativo": ("imperative", "present"),
    "Infinitivo pessoal": ("personal_infinitive", "present"),
}
PERSONS = {"": "", "you": "1sg", "tu": "2sg", "el/eilha": "3sg",
           "nós": "1pl", "bós": "2pl", "eilhes/eilhas": "3pl"}


def main(path: str) -> None:
    rows, verbs, forms = [], 0, 0
    for line in Path(path).read_text(encoding="utf8").splitlines():
        page = json.loads(line)
        verbs += 1
        infinitives = [i.strip() for i in page["tenses"]["Formas nominais / Infinitivo"][""][0].split(";")]
        for label, cells in page["tenses"].items():
            mode, tense = LABELS[label]
            for person, (text, count) in cells.items():
                forms += 1
                for infinitive in infinitives:
                    for form in text.split(";"):
                        rows.append((infinitive, mode, tense, PERSONS[person], form.strip(), count))
    with OUT.open("w", encoding="utf8", newline="") as handle:
        handle.write("infinitive\tmode\ttense\tperson\tform\tarchive_count\n")
        for row in rows:
            handle.write("\t".join(map(str, row)) + "\n")
    print(f"verbs in: {verbs}, forms in: {forms}, rows out: {len(rows)}")


if __name__ == "__main__":
    main(sys.argv[1])
