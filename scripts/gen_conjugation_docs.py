"""Write the tables of docs/conjugation.md from the conjugator and the committed fixtures.

Usage: python3 scripts/gen_conjugation_docs.py [--check]
--check exits with status 1 when the page differs from the generated tables.
"""
import collections
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from conjugation_treebank import read_fixture, report  # noqa: E402
from tugamorph import NoParadigm, conjugate  # noqa: E402
from tugamorph._conjugate import _paradigm  # noqa: E402
from tugamorph._verbs import _ALL_INFINITIVES  # noqa: E402

PAGE = ROOT / "docs" / "conjugation.md"
START, END = "<!-- conjugation-tables:start -->", "<!-- conjugation-tables:end -->"
DATA = ROOT / "tests" / "data"

CLASSES = {
    "table": ("The 15 verbs of the table", "Priberam pages of the 15 verbs (`data/verb_cells.tsv`)"),
    "compound": ("Compounds of a verb of the table", "The base verb, with the accents of the Priberam pages of reobter and reconvir"),
    "prover": ("prover, desprover", "C&C p. 451"),
    "regular": ("Regular verbs, with the spelling changes of the stem", "C&C pp. 404-405 and p. 428"),
    "ear": ("-ear", "C&C pp. 437-438"),
    "iar-ei": ("ansiar, incendiar, mediar, odiar, remediar", "C&C pp. 438-439"),
    "iar-both": ("-iar verbs with two forms (negocio, negoceio)", "C&C p. 439, AO90 base II 2 e"),
    "air": ("-air (cair, sair, trair)", "Said Ali pp. 76-77, AO90 base XI 1"),
    "uir": ("-uir (influir, construir)", "C&C p. 436, AO90 base XI 1"),
    "uzir": ("-uzir (conduzir)", "C&C p. 455"),
    "ler": ("ler, crer and their derivatives", "C&C p. 440, AO90 base IX 7"),
    "rir": ("rir, sorrir", "C&C p. 453"),
    "alternation": ("Verbs with a vowel or consonant change in the stem", "C&C pp. 433-436, 439-440, 443-453"),
    "defective": ("Defective verbs", "C&C pp. 446, 460-461"),
}


def table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "| " + " | ".join(":---" for _ in header) + " |"]
    lines += ["| " + " | ".join(str(c).replace("|", "/") for c in row) + " |" for row in rows]
    return "\n".join(lines)


def read_tsv(name):
    with open(DATA / name, encoding="utf8") as handle:
        return [row for row in csv.reader((l for l in handle if not l.startswith("#")), delimiter="\t")]


def classes():
    kinds, refused, malformed = collections.Counter(), collections.defaultdict(list), []
    for verb in sorted(_ALL_INFINITIVES):
        try:
            kinds[_paradigm(verb, False)[0]] += 1
        except NoParadigm as error:
            refused[str(error).split(": ", 1)[1]].append(verb)
        except ValueError:
            malformed.append(verb)
    return kinds, refused, malformed


def priberam():
    rows = read_tsv("priberam_conjugation.tsv")
    differing = 0
    for lemma, tm, person, number, form in rows:
        cell = (tm, None, "msg") if tm == "participle" else (tm, int(person) or None, number or None)
        differing += form not in conjugate(lemma).get(cell, ())
    return len({r[0] for r in rows}), len(rows), differing


def render():
    kinds, refused, malformed = classes()
    accepted = sum(kinds.values())
    out = ["### Attested infinitives by class",
           f"The list `ATTESTED_INFINITIVES` and the infinitives of the verb table hold {len(_ALL_INFINITIVES)} "
           f"entries. The conjugator accepts {accepted}, refuses {sum(map(len, refused.values()))} with "
           f"`NoParadigm`, and rejects {len(malformed)} that are no infinitive (a hyphen, or no verb ending).",
           table(["Class", "Infinitives", "Source"],
                 [[CLASSES[k][0], kinds[k], CLASSES[k][1]] for k in CLASSES if kinds[k]]),
           "### Refused infinitives",
           table(["Reason", "Count", "Infinitives"],
                 [[reason, len(verbs), ", ".join(verbs)] for reason, verbs in sorted(refused.items())]),
           "### Priberam pages"]
    verbs, forms, differing = priberam()
    out.append(f"The fixture `tests/data/priberam_conjugation.tsv` holds {forms} forms of {verbs} saved pages. "
               f"`conjugate` gives {forms - differing} of them in the cell of the page. "
               f"The other {differing} are in the list of choices.")
    stats, lemmas, _, refused_tokens = report(read_fixture(DATA / "ud_verb_forms.tsv"))
    out += ["### UD treebanks",
            "Each row counts the VERB and AUX tokens of the test split whose lemma `conjugate` accepts. "
            "A hit is a token whose lower-case form is in `verb_forms(lemma, variety)`.",
            table(["Treebank", "Tokens", "Lemmas", "Hits", "Misses", "Recall"],
                  [[name, s["tokens"], len(lemmas[name]), s["hits"], s["misses"],
                    f"{s['hits'] / s['tokens']:.4f}"] for name, s in stats.items()]),
            f"Tokens of refused lemmas, left out: {sum(refused_tokens.values())}."]
    rows = read_tsv("conjugation_roundtrip.tsv")
    total = [sum(int(r[i]) for r in rows) for i in (1, 2, 3)]
    out += ["### Read-back by the analyzer",
            f"`PortugueseMorphAnalyzer.analyze` reads {total[1]} of {total[0]} forms of {len(rows)} verbs "
            f"({total[1] / total[0]:.1%}) with the verb as lemma. With `pos_tag=\"VERB\"` it reads "
            f"{total[2]} ({total[2] / total[0]:.1%}).",
            ]
    return "\n\n".join(out)


def main():
    text = PAGE.read_text(encoding="utf8")
    head, rest = text.split(START)
    tail = rest.split(END)[1]
    new = f"{head}{START}\n\n{render()}\n\n{END}{tail}"
    if "--check" in sys.argv:
        sys.exit(0 if new == text else 1)
    PAGE.write_text(new, encoding="utf8")


if __name__ == "__main__":
    main()
