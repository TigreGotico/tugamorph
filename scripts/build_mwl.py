"""Build the Mirandese verb data of tugamorph.mwl from the sources.

    python3 scripts/build_mwl.py convencao convencao_ortografica_lingua_mirandesa_1999.pdf
    python3 scripts/build_mwl.py irregular

`convencao` reads the verb paradigms of the Convenção Ortográfica da Língua Mirandesa (1999),
PDF pp. 31-53 (printed pp. 37-59), and writes them as printed to tests/data/mwl_convencao.tsv.
It needs `pdftotext` (poppler). The PDF font maps a character code c to the glyph of the Mac
standard glyph order: c + 29 below 98, else the Mac Roman byte c - 98 + 0x80.

`irregular` writes tugamorph/mwl/data/irregular.tsv: the cells of the irregular verbs whose forms
differ from the class rules of tugamorph/mwl/_verbs.py. The forms are those of
tests/data/mwl_convencao.tsv, changed by the rules in ADENDA and by CORRECTIONS and FERREIRA below.
"""
import collections
import csv
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONVENCAO_TSV = ROOT / "tests" / "data" / "mwl_convencao.tsv"
IRREGULAR_TSV = ROOT / "tugamorph" / "mwl" / "data" / "irregular.tsv"

PERSONS = [(1, "sg"), (2, "sg"), (3, "sg"), (1, "pl"), (2, "pl"), (3, "pl")]
FINITE = ["pres_ind", "imperf", "fut_ind", "pret_perf", "pret_mqp",
          "subj_pres", "subj_imperf", "subj_fut", "conditional", "inf_pessoal"]
# printed page = PDF page + 6: Ferreira cites "cantar, p. 37" (PDF p. 31) and "haber, p. 51" (PDF p. 45).
PAGE_OFFSET = 6
MODELS = {31: "cantar", 32: "comer", 33: "partir"}
HEADERS = [(r"Presente", "pres"), (r"Pretérito Imperfeito", "imperf"), (r"Futuro", "fut"),
           (r"Pretérito Perfeito", "pret_perf"), (r"Pretérito Mais que Perfeito", "pret_mqp"),
           (r"Mais-que-Perfeito", "pret_mqp"), (r"Pretérito", None),
           (r"PARTIC.PIO PASSADO", "participle"), (r"(INFINITIVO )?IMPESSOAL", "infinitive"),
           (r"(INFINITIVO )?PESSOAL", "inf_pessoal"), (r"INFINITIVO", None), (r"GER.?NDIO", "gerund"),
           (r"IMPERATIVO", "imperative"), (r"CONDICIONAL", "conditional"),
           (r"INDICATIVO", None), (r"CONJUNTIVO", None)]
INDICATIVE = {"pres": "pres_ind", "imperf": "imperf", "fut": "fut_ind"}
SUBJUNCTIVE = {"pres": "subj_pres", "imperf": "subj_imperf", "fut": "subj_fut"}


def _decode(text: str) -> str:
    out = []
    for ch in text:
        code = ord(ch)
        if ch in "\n\f ":
            out.append(ch)
        elif code < 98:
            out.append(chr(code + 29))
        else:
            out.append(bytes([code - 98 + 0x80]).decode("mac_roman"))
    return "".join(out)


def _page(pdf: str, number: int) -> str:
    raw = subprocess.run(["pdftotext", "-f", str(number), "-l", str(number), "-layout", pdf, "-"],
                         capture_output=True, text=True, check=True).stdout
    return _decode(raw)


def _header(token: str):
    for pattern, label in HEADERS:
        if re.fullmatch(pattern, token):
            return True, label
    return False, None


def _two_columns(text: str) -> tuple[str | None, dict[str, list[str]]]:
    """A page with an indicative column and a subjunctive column."""
    lines = text.split("\n")
    title, split = None, None
    for line in lines:
        if "INDICATIVO" in line and "CONJUNTIVO" in line:
            split = (line.index("INDICATIVO") + len("INDICATIVO") + line.index("CONJUNTIVO")) // 2
            break
        match = re.fullmatch(r"\s*([A-Z][A-Z /]+?)(?:\s+\d+)?\s*", line)
        if match and title is None and "AMOSTRAGEM" not in line and "VERBOS" not in line:
            title = match.group(1).strip().lower()
    current = {"L": None, "R": None}
    cells: dict[str, list[str]] = collections.defaultdict(list)
    started = False
    for line in lines:
        if "INDICATIVO" in line and "CONJUNTIVO" in line:
            started = True
            continue
        if not started or not line.strip() or re.match(r"\s*\d+ ", line):
            continue
        for match in re.finditer(r"\S+(?: \S+)*", line):
            token = match.group(0)
            side = "L" if (match.start() + match.end()) / 2 < split else "R"
            is_header, label = _header(token)
            if is_header:
                if label:
                    current[side] = (INDICATIVE if side == "L" else SUBJUNCTIVE).get(label, label)
            elif not token.startswith("Modelo"):
                cells[current[side]].append(token)
    return title, dict(cells)


def _three_verbs(text: str, tenses: dict[str, str]) -> dict[str, dict[str, list[str]]]:
    """PDF pp. 34-35: tener, ser and star side by side."""
    current = None
    out = {verb: collections.defaultdict(list) for verb in ("tener", "ser", "star")}
    for line in text.split("\n")[2:]:
        line = line.strip()
        if not line or line in ("INDICATIVO", "CONJUNTIVO"):
            continue
        is_header, label = _header(line)
        if is_header:
            current = tenses.get(label, label) if label else current
            continue
        tokens = re.split(r"\s{2,}", line)
        if len(tokens) == 2 and " " in tokens[1] and "/" not in tokens[1]:
            tokens = [tokens[0], *tokens[1].split(" ")]  # "seriemos stariemos"
        assert len(tokens) == 3, line
        for verb, token in zip(out, tokens):
            out[verb][current].append(token)
    return out


def _rows(infinitives: list[str], cells: dict[str, list[str]], pdf_page: str):
    printed = "-".join(str(int(p) + PAGE_OFFSET) for p in pdf_page.split("-"))
    for tense_mood, forms in cells.items():
        if tense_mood in FINITE:
            persons = PERSONS if len(forms) == 6 else [(3, "sg"), (3, "pl")]  # doler: 3rd person only
        elif tense_mood == "imperative":
            persons = [(2, "sg"), (2, "pl")]
        else:
            persons = [("", "msg" if tense_mood == "participle" else "")]
        assert len(forms) == len(persons), (infinitives, tense_mood, forms)
        for (person, number), form in zip(persons, forms):
            for infinitive in infinitives:
                yield (infinitive, tense_mood, person, number,
                       ";".join(f.strip() for f in form.split("/")),
                       f"Convenção 1999 p. {printed} (PDF p. {pdf_page})")


def convencao(pdf: str) -> None:
    rows = []
    for number in [31, 32, 33, *range(36, 54)]:
        title, cells = _two_columns(_page(pdf, number))
        rows += _rows(MODELS.get(number, title).split(" / "), cells, str(number))
    indicative = _three_verbs(_page(pdf, 34), INDICATIVE)
    subjunctive = _three_verbs(_page(pdf, 35), SUBJUNCTIVE)
    for verb in ("tener", "ser", "star"):
        rows += _rows([verb], {**indicative[verb], **subjunctive[verb]}, "34-35")
    with CONVENCAO_TSV.open("w", encoding="utf8", newline="") as handle:
        handle.write("infinitive\ttense_mood\tperson\tnumber\tforms\tsource\n")
        for row in rows:
            handle.write("\t".join(map(str, row)) + "\n")
    print(f"pages in: 23, verbs out: {len({r[0] for r in rows})}, rows out: {len(rows)}")


FERREIRA_IAR = "Ferreira, \"Ls berbos an -IAR i an -EAR\" (2007)"


def _between(text: str, start: str, end: str) -> str:
    begin = text.index(start) + len(start)
    return text[begin:text.index(end, begin)]


def _infinitives(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-zçãõáéíóú]+", text) if w.endswith(("ar", "er", "ir"))]


def classes(berbos_md: str) -> None:
    """Write data/classes.tsv from the verb lists of the two -iar/-ear lessons (saved berbos.md)."""
    text = Path(berbos_md).read_text(encoding="utf8")
    first = _infinitives(_between(text, "Eiqui queda ua lista, mui ancumpleta, destes berbos:", "2.2. Berbos"))
    second = _infinitives(_between(text, "de ls berbos an –iar de l 2º tipo:", "2.3. Falsos"))
    false = _infinitives(_between(text, "Ls berbos ansaiar", "nun fázen parte"))
    both = _infinitives(_between(text, "puode bariar antre l 1º i l 2º tipo", "Lista de berbos cun cunjugaçon"))
    pairs = [tuple(p.strip() for p in line.split("/")) for line in _between(
        text, "tamien se puoden cunjugar cumo ls berbos an –ear", "5. Berbos cun doble forma").splitlines() if "/" in line]
    rows: dict[str, tuple[str, str]] = {}
    for verb in first:
        rows[verb] = ("iar1", f"{FERREIRA_IAR} §2.1")
    for verb in second:
        rows[verb] = ("iar2", f"{FERREIRA_IAR} §2.2")
    for verb in ["ansaiar", *false]:
        rows[verb] = ("regular", f"{FERREIRA_IAR} §2.3")
    for verb in both:
        order = "iar2;iar1" if rows.get(verb, ("",))[0] == "iar2" else "iar1;iar2"
        rows[verb] = (order, f"{FERREIRA_IAR} (II) §4, first list")
    for iar, ear in pairs:
        rows[iar] = ("iar1;ear", f"{FERREIRA_IAR} (II) §4, second list")
    path = ROOT / "tugamorph" / "mwl" / "data" / "classes.tsv"
    with path.open("w", encoding="utf8", newline="") as handle:
        handle.write("# The -iar verbs that the lessons list. An -iar verb that is not listed takes iar2 (stress\n"
                     "# on the i, a regular verb, §2.2) or, after a vowel, the regular rules (§2.3). Every -ear\n"
                     "# verb takes the i of §3. Generated by scripts/build_mwl.py classes.\n")
        handle.write("infinitive\tclasses\tsource\n")
        for verb in sorted(rows):
            handle.write(f"{verb}\t{rows[verb][0]}\t{rows[verb][1]}\n")
    print(f"lists in: 5 + {len(pairs)} pairs, verbs out: {len(rows)}")


FERREIRA = "Ferreira, \"Cunjugaçon de l berbo SER\" (2007)"
FERREIRA_HT = "Ferreira, \"Cunjugaçon de ls berbos HABER i TENER\" (2007)"
CHECK = "the rule form; the printed form breaks the pattern of every other paradigm on pp. 37-59"
# (infinitive, tense_mood, person, number) -> (forms, source). Each replaces the printed cell.
CORRECTIONS = {
    # Typos of the Convenção, read on the page images.
    ("ber", "subj_pres", 2, "sg"): ("beias", f"Convenção p. 44 prints beia; {CHECK}"),
    ("anchir", "gerund", None, None): ("anchindo", f"Convenção p. 42 prints anchendo; {CHECK}"),
    ("screbir", "pret_perf", 2, "pl"): ("screbistes", f"Convenção p. 58 prints srebistes; {CHECK}"),
    # Forms of Ferreira's lessons that the Convenção does not print.
    ("ser", "pres_ind", 2, "sg"): ("sós;yes", f"{FERREIRA} §1-2: yes in the border speech and Zenízio"),
    ("ser", "pres_ind", 3, "sg"): ("ye;yê", f"{FERREIRA} §1 writes ye; Convenção pp. 24 and 40 write yê"),
    ("ser", "imperative", 2, "sg"): ("sei;sé", f"{FERREIRA} §1 and §3: sé"),
    ("haber", "pres_ind", 1, "pl"): ("hemos;habemos", f"{FERREIRA_HT} I §1"),
    ("haber", "pres_ind", 2, "pl"): ("heis;habeis", f"{FERREIRA_HT} I §1"),
    ("antrubiar", "participle", None, "msg"): ("antrubiado;trúbio", f"{FERREIRA_IAR} §2.1"),
}
for _i, (_person, _number) in enumerate(PERSONS):  # yera, yeras... (Ferreira, SER §1 and §2)
    _plain = ("era", "eras", "era", "éramos", "érades", "éran")[_i]
    CORRECTIONS[("ser", "imperf", _person, _number)] = (f"{_plain};y{_plain}", f"{FERREIRA} §1-2")
# The Adenda of early 2000 drops the circumflex of the diphthongs iê and uô (M. B. Ferreira,
# "Resposta a uma recensão crítica da Convenção", Revista de Filoloxía Asturiana, p. 341).
# yê of ser keeps it as a second form (CORRECTIONS above).
ADENDA = {"iê": "ie", "uô": "uo"}


def irregular() -> None:
    sys.path.insert(0, str(ROOT))
    from tugamorph.mwl._verbs import _kinds, _rules

    printed: dict[str, dict[tuple, tuple[str, str]]] = collections.defaultdict(dict)
    with CONVENCAO_TSV.open(encoding="utf8", newline="") as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            if row["infinitive"] in MODELS.values():
                continue
            cell = (row["tense_mood"], int(row["person"]) if row["person"] else None, row["number"] or None)
            forms = row["forms"]
            for old, new in ADENDA.items():
                forms = forms.replace(old, new)
            source = row["source"] + (", without the circumflex (Adenda, RFA p. 341)" if forms != row["forms"] else "")
            printed[row["infinitive"]][cell] = (forms, source)
    for (verb, *cell), value in CORRECTIONS.items():
        printed[verb][tuple(cell)] = value
    rows, cells_in = [], 0
    for verb, cells in printed.items():
        cells_in += len(cells)
        rule = {}
        for kind in _kinds(verb):
            for cell, forms in _rules(verb, kind).items():
                rule.setdefault(cell, [])
                rule[cell] += [f for f in forms if f not in rule[cell]]
        for cell in rule:
            # doler: the Convenção prints the 3rd persons only. A verb with one corrected cell
            # (antrubiar) has no printed paradigm.
            if cell not in cells and ("infinitive", None, None) in cells:
                rows.append((verb, *cell, "", printed[verb][("infinitive", None, None)][1] + ", cell not printed"))
        for cell, (forms, source) in cells.items():
            if forms.split(";") != rule.get(cell):
                rows.append((verb, *cell, forms, source))
    with IRREGULAR_TSV.open("w", encoding="utf8", newline="") as handle:
        handle.write("# The cells of the irregular verbs that differ from the rules of _verbs.py. An empty forms\n"
                     "# field removes the cell. Generated by scripts/build_mwl.py irregular.\n")
        handle.write("infinitive\ttense_mood\tperson\tnumber\tforms\tsource\n")
        for verb, tense_mood, person, number, forms, source in sorted(rows, key=lambda r: (r[0], r[1], r[2] or 0, r[3] or "")):
            handle.write(f"{verb}\t{tense_mood}\t{person or ''}\t{number or ''}\t{forms}\t{source}\n")
    print(f"verbs in: {len(printed)}, cells in: {cells_in}, cells out: {len(rows)}")


if __name__ == "__main__":
    {"convencao": convencao, "classes": classes, "irregular": lambda: irregular()}[sys.argv[1]](*sys.argv[2:])
