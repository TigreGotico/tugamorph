"""Write the tables of docs/conjugation.md from the conjugator and the committed fixtures.

Usage: python3 scripts/gen_conjugation_docs.py [--check]
--check exits with status 1 when the page differs from the generated tables.
"""
import collections
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from conjugation_treebank import read_fixture, report  # noqa: E402
from gen_hiatus_stems import CANDIDATE, IZAR, candidates  # noqa: E402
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
    "iar-ei": ("ansiar, incendiar, mediar, odiar, remediar", "C&C p. 438"),
    "iar-both": ("-iar verbs with two forms (negocio, negoceio)", "C&C p. 439, AO90 Base V 2 e"),
    "air": ("-air (cair, sair, trair)", "Said Ali p. 77, AO90 Base X 1"),
    "uir": ("-uir (influir, construir)", "C&C p. 436, AO90 Base X 1"),
    "uzir": ("-uzir (conduzir)", "C&C p. 455"),
    "ler": ("ler, crer and their derivatives", "C&C p. 440, AO90 Base IX 7"),
    "hiatus": ("Verbs with an accent on a stressed i or u in hiatus (saúdo, faísco)",
               "AO90 Base X 1, C&C p. 86; the table below"),
    "guar": ("-guar and -quar verbs with two paradigms (averiguo, averíguo)", "AO90 Base X 7, C&C p. 86"),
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


def hiatus():
    """The lines of the section on the hiatus, from the committed list and the candidates."""
    rows = [line.split("\t") for line in (ROOT / "tugamorph" / "data" / "hiatus_stems.tsv").read_text(
        encoding="utf8").splitlines() if not line.startswith("#")]
    accent = [(inf, stem, source) for inf, stem, source in rows if stem]
    refused = [row for row in rows if row[2].startswith("refused:")]
    plain = [row for row in rows if not row[1] and row not in refused]
    names = {inf for inf, _, _ in rows}
    found = candidates(_ALL_INFINITIVES)
    rule = [inf for inf, stem, _ in found if IZAR.search(stem)]
    open_ = [inf for inf, stem, _ in found if inf not in names and inf not in rule]
    shape = [i for i in _ALL_INFINITIVES if re.fullmatch("[a-zà-ú]+", i) and CANDIDATE.search(i[:-2])]
    return [
        "### Verbs with a hiatus",
        f"{len(shape)} attested infinitives have a stem that ends in a vowel, `i` or `u`, and consonants. In "
        f"{len(shape) - len(found)} of them the `u` is the silent `u` of `gu` or `qu` (`inquirir`), which is no vowel. "
        f"Of the other {len(found)}: {len(accent) + len(rule)} take the accent, {len(plain)} are attested without "
        f"it (a diphthong: `causa`, `cuida`), {len(refused)} refused with `NoParadigm`, and {len(open_)} have no evidence either way and "
        "keep the plain form. "
        f"`scripts/gen_hiatus_stems.py` writes the evidence to `tugamorph/data/hiatus_stems.tsv`. A source is a token of "
        "a UD treebank (`ud:`), a word of the tugalex lists (`tugalex:`), a word of the saved Priberam pages "
        "(`priberam:`), a form in the WikiPron list (`wikipron:`) or the text of AO90 Base XIV 1 (`ao90:`): "
        "a form of the verb, or a cognate such as `ruína`. The WikiPron list is the pt-BR list. The accent rule "
        "is the same in both varieties (AO90), so the list serves both. WikiPron gives only forms of the verb itself. "
        "A verb with no source whose stem, after its prefixes, matches a tugalex word that ends in the accented "
        "vowel (`baú` for `abaular`) is refused with `NoParadigm`: the sources do not decide between the hiatus "
        "and the diphthong. A verb that ends in another verb attested without the accent takes that reading.",
        f"The {len(rule)} attested verbs in a vowel and `-izar` follow a rule: the `i` of the suffix is a syllable of "
        f"its own ({', '.join(f'`{v}`' for v in rule)}). The word lists hold an accented cognate of three of them "
        "(`juízo`, `judaísmo`, `europeísmo`). No source holds a stem-stressed form of any of the seven.",
        table(["Infinitive", "Stem with the accent", "Source"], [[f"`{i}`", f"`{s}`", src] for i, s, src in accent]),
        f"Refused ({len(refused)}): " + ", ".join(f"`{r[0]}` ({r[2][8:]})" for r in refused) + ".",
        f"Verbs that are not decided ({len(open_)}): " + ", ".join(f"`{v}`" for v in open_) + ".",
    ]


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
           *hiatus(),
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
