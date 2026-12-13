"""Generate tugamorph/data/verb_paradigms.json from saved Priberam conjugation pages.

Input: a directory with one saved page per verb, named priberam_conjugar_<verb>.html,
as served by https://dicionario.priberam.org/conjugar/<verb>. The script reads no network.

Each simple form of a page becomes a row: indicative, conjunctive, personal infinitive,
conditional, imperative, gerund and past participle. Compound forms and forms with a
hyphen (hei-de) are not rows. A page prints the participle in the masculine singular only;
the script adds the -a, -os and -as forms of an -o participle (dado: dada, dados, dadas),
except for ser, estar and poder: these verbs have no passive, so their participle does not
agree (sido, never sida). A form that is the 1st and the 3rd person singular of one tense
(houve, era) keeps the 3rd person reading.

The script also writes tugamorph/data/verb_cells.tsv: every row of every page, one line per
(lemma, tense_mood, person, number), so that a form that two cells share (the imperative and
the present subjunctive) keeps both cells.

Usage: python3 scripts/gen_irregular_paradigms.py <directory of saved pages>
"""
import html
import json
import re
import sys
from pathlib import Path

VERBS = ("ser", "ir", "ver", "vir", "ter", "dar", "por", "estar", "haver", "fazer", "dizer",
         "poder", "saber", "querer", "trazer")
FETCHED = "2026-12-05"
INVARIABLE_PARTICIPLE = ("ser", "estar", "poder")
PARTICIPLE_NUMBER = {"o": "msg", "a": "fsg", "os": "mpl", "as": "fpl"}
PERSONS = {"eu": (1, "sg"), "tu": (2, "sg"), "ele/ ela/ você": (3, "sg"),
           "nós": (1, "pl"), "vós": (2, "pl"), "eles/ elas/ vocês": (3, "pl")}
# (h2 section, h5 tense) -> tense_mood label of VerbalAnalysis
TENSES = {
    ("Indicativo", "Presente"): "pres_ind",
    ("Indicativo", "Pretérito Perfeito"): "pret_perf",
    ("Indicativo", "Pretérito Imperfeito"): "imperf",
    ("Indicativo", "Pretérito Mais-Que-Perfeito"): "pret_mqp",
    ("Indicativo", "Futuro"): "fut_ind",
    ("Conjuntivo", "Presente"): "subj_pres",
    ("Conjuntivo", "Pretérito Imperfeito"): "subj_imperf",
    ("Conjuntivo", "Futuro"): "subj_fut",
    ("Infinitivo", "Pessoal"): "inf_pessoal",
    ("Infinitivo", "Impessoal"): "infinitive",
    ("Condicional", None): "conditional",
    ("Imperativo", "Afirmativo"): "imperative",
    ("Imperativo", "Negativo"): "imperative_neg",
    ("Gerúndio", None): "gerund",
    ("Particípio Passado", None): "participle",
}
TOKEN = re.compile(
    r'<h1>(?P<lemma>[^<]+)</h1>'
    r'|<h2[^>]*>\s*(?P<h2>[^<]+?)\s*</h2>'
    r'|<h5[^>]*>\s*(?P<h5>[^<]+?)\s*</h5>'
    r'|<div class="ConjugaNumeroPessoa smallText">(?P<p1>[^<]*)</div>(?P<f1>[^<]*)</div>'
    r'|<span class="Imperativo">(?P<f2>[^<]*)</span><div class="ConjugaImperativoNumeroPessoa smallText">(?P<p2>[^<]*)</div>'
    r'|<span class="ImperativoNegativo"><span class="smallText">não </span>(?P<f3>[^<]*)</span>'
    r'<div class="ConjugaImperativoNumeroPessoa smallText">(?P<p3>[^<]*)</div>'
    r'|<div class="p dp-conj__wrapper">(?P<f4>[^<]+)</div>')
FORM = re.compile(r"[a-záàâãéêíóôõúç]+")


def parse(page: str):
    """Lemma and [(form, tense_mood, person, number)] in page order."""
    body = page[page.index("<h1>"):page.index("</article>")]
    lemma, h2, h5, rows = None, None, None, []
    for m in TOKEN.finditer(body):
        if m["lemma"]:
            lemma = html.unescape(m["lemma"]).strip()
        elif m["h2"]:
            h2, h5 = html.unescape(m["h2"]), None
        elif m["h5"]:
            h5 = html.unescape(m["h5"])
        else:
            form = html.unescape(m["f1"] or m["f2"] or m["f3"] or m["f4"] or "").strip()
            person = html.unescape(m["p1"] or m["p2"] or m["p3"] or "").strip()
            person = re.sub(r"^(que|se) ", "", person)  # conjunctive rows: "que eu", "se eu"
            if not FORM.fullmatch(form):
                continue
            per, num = PERSONS.get(person, (0, None))
            rows.append((form, TENSES[(h2, h5)], per, num))
    return lemma, rows


def main(src: str) -> None:
    forms = {}  # form -> [[lemma, tense_mood, person, number], ...]
    cells = []  # (lemma, tense_mood, person, number, form), every row of every page
    for verb in VERBS:
        lemma, rows = parse((Path(src) / f"priberam_conjugar_{verb}.html").read_text(encoding="utf-8"))
        part = next(f for f, tm, _, _ in rows if tm == "participle")
        if part.endswith("o"):
            rows = [r if r[1] != "participle" else (part, "participle", 0, "msg") for r in rows]
            if verb not in INVARIABLE_PARTICIPLE:
                rows += [(part[:-1] + end, "participle", 0, PARTICIPLE_NUMBER[end])
                         for end in ("a", "os", "as")]
        cells += [(lemma, tm, per, num, form) for form, tm, per, num in rows]
        for form, tm, per, num in rows:
            readings = forms.setdefault(form, [])
            own = next((r for r in readings if r[0] == lemma), None)
            if own is None:
                readings.append([lemma, tm, per, num])
            elif tm == "infinitive" or (own[1:] == [tm, 1, "sg"] and (per, num) == (3, "sg")):
                own[1:] = [tm, per, num]
        print(f"{lemma}: {len(rows)} forms, {len({r[0] for r in rows})} distinct")
    out = Path(__file__).resolve().parent.parent / "tugamorph" / "data" / "verb_paradigms.json"
    data = {
        "source": "Priberam, Dicionário Priberam da Língua Portuguesa, \"Conjugação de <verb>\", "
                  "https://dicionario.priberam.org/conjugar/<verb>, fetched " + FETCHED + ", for: "
                  + ", ".join(VERBS) + ". Generated by scripts/gen_irregular_paradigms.py. "
                  "The -a, -os and -as participle forms follow from the printed -o participle, "
                  "except for " + ", ".join(INVARIABLE_PARTICIPLE) + ".",
        "readings": "form -> [[lemma, tense_mood, person, number], ...], one reading per lemma (the "
                    "impersonal infinitive when the form is one, else the first on the page, but the 3rd "
                    "person singular before the 1st), "
                    "lemmas in the order ser, ir, ver, vir, then the other verbs",
        "forms": dict(sorted(forms.items())),
    }
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    cells_out = out.with_name("verb_cells.tsv")
    header = ("# Priberam, Dicionário Priberam da Língua Portuguesa, \"Conjugação de <verb>\", "
              "saved pages of the papers library. Generated by scripts/gen_irregular_paradigms.py.\n"
              "# lemma\ttense_mood\tperson\tnumber\tform (person 0 and an empty number: not marked)\n")
    cells_out.write_text(header + "".join(
        f"{lemma}\t{tm}\t{per}\t{num or ''}\t{form}\n" for lemma, tm, per, num, form in cells),
        encoding="utf-8")
    print(f"{len(cells)} cells written to {cells_out}")
    print(f"{len(VERBS)} pages read, {len(forms)} forms written to {out}")


if __name__ == "__main__":
    main(sys.argv[1])
