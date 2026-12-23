"""Verb conjugation: the simple forms of a Portuguese verb, from its infinitive.

Sources: Cunha & Cintra, Nova Gramática do Português Contemporâneo (cited "C&C" with the
page), Said Ali, Gramática Elementar, 9th ed. (cited "Said Ali"), and the saved Priberam
conjugation pages of the 15 verbs in data/verb_cells.tsv.
"""
from __future__ import annotations

import csv
import re
from functools import lru_cache
from pathlib import Path

Cell = tuple[str, int | None, str | None]
Paradigm = dict[Cell, tuple[str, ...]]

VARIETIES = ("pt-PT", "pt-BR")


class NoParadigm(ValueError):
    """The verb is irregular or defective, and no source in this package gives its forms."""


_PERSONS = ((1, "sg"), (2, "sg"), (3, "sg"), (1, "pl"), (2, "pl"), (3, "pl"))
_FINITE = ("pres_ind", "pret_perf", "imperf", "pret_mqp", "fut_ind", "conditional",
           "subj_pres", "subj_imperf", "subj_fut", "inf_pessoal")
_PARTICIPLE = (("participle", None, "msg"), ("participle", None, "fsg"),
               ("participle", None, "mpl"), ("participle", None, "fpl"))
_IMPERATIVE = ((2, "sg"), (3, "sg"), (1, "pl"), (2, "pl"), (3, "pl"))

# C&C pp. 404-405 (derived tenses) and the paradigms of "cantar", "vender", "partir".
_ENDINGS = {
    1: dict(pres=("o", "as", "a", "amos", "ais", "am"), pret=("ei", "aste", "ou", "ámos", "astes", "aram"),
            imperf=("ava", "avas", "ava", "ávamos", "áveis", "avam"),
            mqp=("ara", "aras", "ara", "áramos", "áreis", "aram"),
            subj=("e", "es", "e", "emos", "eis", "em"),
            simperf=("asse", "asses", "asse", "ássemos", "ásseis", "assem"), gerund="ando", part="ado"),
    2: dict(pres=("o", "es", "e", "emos", "eis", "em"), pret=("i", "este", "eu", "emos", "estes", "eram"),
            imperf=("ia", "ias", "ia", "íamos", "íeis", "iam"),
            mqp=("era", "eras", "era", "êramos", "êreis", "eram"),
            subj=("a", "as", "a", "amos", "ais", "am"),
            simperf=("esse", "esses", "esse", "êssemos", "êsseis", "essem"), gerund="endo", part="ido"),
    3: dict(pres=("o", "es", "e", "imos", "is", "em"), pret=("i", "iste", "iu", "imos", "istes", "iram"),
            imperf=("ia", "ias", "ia", "íamos", "íeis", "iam"),
            mqp=("ira", "iras", "ira", "íramos", "íreis", "iram"),
            subj=("a", "as", "a", "amos", "ais", "am"),
            simperf=("isse", "isses", "isse", "íssemos", "ísseis", "issem"), gerund="indo", part="ido"),
}
_FUTURE = ("ei", "ás", "á", "emos", "eis", "ão")
_CONDITIONAL = ("ia", "ias", "ia", "íamos", "íeis", "iam")
_PERSONAL_INFINITIVE = ("", "es", "", "mos", "des", "em")
# The "-e" preterite family of caber (C&C pp. 439-440): coube, coubera, coubesse, couber.
_STRONG = dict(pret=("e", "este", "e", "emos", "estes", "eram"),
               mqp=("era", "eras", "era", "éramos", "éreis", "eram"),
               simperf=("esse", "esses", "esse", "éssemos", "ésseis", "essem"),
               sfut=("er", "eres", "er", "ermos", "erdes", "erem"))
_FRONT, _BACK = "eéêií", "aáoô"
# After a stem in a vowel, an "i" ending takes an accent unless the "i" joins the next letter.
_NO_HIATUS_ACCENT = frozenset({"u", "r", "res", "rmos", "rdes", "rem", "ndo"})


def _fit(stem: str, first: str, conj: int) -> str:
    """The spelling of the stem before the vowel *first* (C&C: discordância gráfica)."""
    if conj == 1 and first in _FRONT:
        for plain, spelled in (("ç", "c"), ("c", "qu"), ("g", "gu")):
            if stem.endswith(plain):
                return stem[:-1] + spelled
    elif conj != 1 and first in _BACK:
        if stem.endswith("gu"):
            return stem[:-1]
        for plain, spelled in (("c", "ç"), ("g", "j")):
            if stem.endswith(plain):
                return stem[:-1] + spelled
    return stem


def _join(stem: str, ending: str, conj: int, hiatus: bool = False) -> str:
    stem = _fit(stem, ending[:1], conj)
    if hiatus and ending[:1] == "i" and ending[1:] not in _NO_HIATUS_ACCENT:
        ending = "í" + ending[1:]
    return stem + ending


def _regular(inf: str, *, stem: str | None = None, s1: tuple[str, ...] = (), rh: tuple[str, ...] = (),
             raw: bool = False, rh_only: bool = False, hiatus: bool = False, br: bool = False,
             pres: list[str] | None = None, subj: list[str] | None = None,
             strong: str | None = None) -> dict[Cell, list[str]]:
    """The regular paradigm of *inf*, with the options of a stem alternation.

    *s1* are the stems of the first person singular of the present and of the present
    subjunctive, *rh* the stems of the other stressed forms of the present, and *raw* means
    that they are spelled as given. With *rh_only*, the two persons with a stressed ending
    keep the plain stem in the subjunctive (passeemos). *pres* and *subj* give the six forms
    outright. *strong* is the stem of a strong preterite (coub-).
    """
    conj = {"ar": 1, "er": 2, "ir": 3}[inf[-2:]]
    stem = stem if stem is not None else inf[:-2]
    e = _ENDINGS[conj]
    s1, rh = s1 or (stem,), rh or (stem,)
    cells: dict[Cell, list[str]] = {}

    def put(tm: str, number: tuple[int | None, str | None], forms) -> None:
        have = cells.setdefault((tm, *number), [])
        have += [f for f in ([forms] if isinstance(forms, str) else forms) if f not in have]

    def six(tm: str, forms) -> None:
        for number, form in zip(_PERSONS, forms):
            put(tm, number, form)

    def join(base: str, ending: str, spelled: bool = False) -> str:
        return base + ending if spelled else _join(base, ending, conj, hiatus)

    if pres is None:
        pres = [[join(s, e["pres"][0], raw) for s in s1]]
        pres += [[join(s, e["pres"][i], raw) for s in rh] for i in (1, 2)]
        pres += [join(stem, e["pres"][i]) for i in (3, 4)]
        pres += [[join(s, e["pres"][5], raw) for s in rh]]
    if subj is None:
        subj = [[join(s, e["subj"][i], raw) for s in s1] if i in (0, 1, 2, 5) or not rh_only
                else join(stem, e["subj"][i]) for i in range(6)]
    pret = list(e["pret"])
    if conj == 1 and br:
        pret[3] = "amos"
    if strong:
        six("pret_perf", [strong + x for x in _STRONG["pret"]])
        six("pret_mqp", [strong + x for x in _STRONG["mqp"]])
        six("subj_imperf", [strong + x for x in _STRONG["simperf"]])
        six("subj_fut", [strong + x for x in _STRONG["sfut"]])
    else:
        six("pret_perf", [join(stem, x) for x in pret])
        six("pret_mqp", [join(stem, x) for x in e["mqp"]])
        six("subj_imperf", [join(stem, x) for x in e["simperf"]])
        six("subj_fut", [inf + x for x in _PERSONAL_INFINITIVE])
    six("pres_ind", pres)
    six("imperf", [join(stem, x) for x in e["imperf"]])
    six("fut_ind", [inf + x for x in _FUTURE])
    six("conditional", [inf + x for x in _CONDITIONAL])
    six("subj_pres", subj)
    six("inf_pessoal", [inf + x for x in _PERSONAL_INFINITIVE])
    put("infinitive", (None, None), inf)
    put("gerund", (None, None), join(stem, e["gerund"]))
    for agreement, ending in zip(("msg", "fsg", "mpl", "fpl"), ("o", "a", "os", "as")):
        put("participle", (None, agreement), join(stem, e["part"][:-1] + ending))
    for number in _IMPERATIVE:
        if number[0] == 2:  # C&C p. 405: the present indicative without its final -s
            put("imperative", number, [f[:-1] for f in cells[("pres_ind", *number)]])
        else:
            put("imperative", number, cells[("subj_pres", *number)])
        put("imperative_neg", number, cells[("subj_pres", *number)])
    return cells


# ----------------------------------------------------------------------------------------
# The 15 verbs of the table, and their compounds
# ----------------------------------------------------------------------------------------

_TABLE_PATH = Path(__file__).with_name("data") / "verb_cells.tsv"
_HIATUS_PATH = Path(__file__).with_name("data") / "hiatus_stems.tsv"


@lru_cache(maxsize=1)
def _table() -> dict[str, dict[Cell, list[str]]]:
    """Lemma -> cells, from the saved Priberam pages (scripts/gen_irregular_paradigms.py)."""
    verbs: dict[str, dict[Cell, list[str]]] = {}
    with _TABLE_PATH.open(encoding="utf8") as handle:
        for lemma, tm, person, number, form in csv.reader(
                (line for line in handle if not line.startswith("#")), delimiter="\t"):
            cell = (tm, int(person) or None, number or None)
            verbs.setdefault(lemma, {}).setdefault(cell, []).append(form)
    return verbs


def _prefixes(*bases: str) -> frozenset[str]:
    """Prefixes of a compound, with "re" and "des" before them once (reobter, desavir)."""
    return frozenset(bases) | {"re" + b for b in bases} | {"des" + b for b in bases}


# Compounds of the verbs of the table. C&C: dizer p. 442, fazer p. 443, pôr p. 446,
# ver p. 451, vir p. 455; ter, p. 413 and the Priberam page of "reobter".
_COMPOUNDS = {
    "ter": _prefixes("ab", "abs", "a", "con", "de", "entre", "ob", "man", "sus"),
    "vir": _prefixes("ad", "a", "contra", "con", "de", "inter", "pro", "sobre", "ob") | {"re", "desa"},
    "ver": frozenset({"ante", "entre", "pre", "re"}),
    "pôr": frozenset({"ante", "a", "com", "contra", "de", "decom", "descom", "dis", "ex", "im", "indis",
                      "inter", "o", "pos", "predis", "pressu", "pro", "re", "recom", "sobre", "super",
                      "su", "trans"}),
    "dizer": frozenset({"ante", "ben", "contra", "des", "inter", "mal", "pre", "re"}),
    "fazer": frozenset({"a", "desa", "contra", "des", "lique", "mal", "per", "rare", "re", "satis"}),
    "trazer": frozenset({"re"}),
    "querer": frozenset({"mal"}),
}
# A monosyllable of the base takes an accent in a compound: obténs, obtém, intervém.
_COMPOUND_ACCENT = {"tens": "téns", "tem": "tém", "vens": "véns", "vem": "vém"}


def _compound_of(inf: str) -> tuple[str, str] | None:
    for base, prefixes in _COMPOUNDS.items():
        ending = "por" if base == "pôr" else base
        if inf.endswith(ending) and inf[: -len(ending)] in prefixes:
            return inf[: -len(ending)], base
    return None


def _from_table(inf: str, br: bool) -> dict[Cell, list[str]]:
    cells = {c: list(f) for c, f in _table()[inf].items()}
    if inf == "dar" and br:  # C&C p. 437 prints "demos" for the present subjunctive
        for cell in (("subj_pres", 1, "pl"), ("imperative", 1, "pl"), ("imperative_neg", 1, "pl")):
            cells[cell] = ["demos"]
    return cells


def _prefixed(prefix: str, base: str, cells: dict[Cell, list[str]]) -> dict[Cell, list[str]]:
    def one(form: str) -> str:
        if base == "pôr" and form == "pôr":
            return prefix + "por"
        return prefix + _COMPOUND_ACCENT.get(form, form)
    return {cell: [one(f) for f in forms] for cell, forms in cells.items()}


# ----------------------------------------------------------------------------------------
# Verbs with a source for their irregularity
# ----------------------------------------------------------------------------------------

_P = _prefixes("a", "ab", "ad", "com", "con", "de", "dis", "em", "en", "ex", "im", "in", "inter", "multi",
               "pre", "pro", "sobre", "sub", "trans", "tra", "desa", "entre", "boqui") | {"re", "des"}


def _is_prefix(prefix: str) -> bool:
    return prefix in _P or any(prefix.startswith(x) and prefix[len(x):] in _P for x in ("re", "des"))


def _derived(inf: str, bases) -> str | None:
    """The base of which *inf* is the verb itself or a prefixed derivative."""
    for base in bases:
        if inf.endswith(base) and (inf == base or _is_prefix(inf[: -len(base)])):
            return base
    return None


def _last_vowel(stem: str) -> int:
    return max(i for i, ch in enumerate(stem) if ch in "aeiouáéíóúâêôãõ")


def _swap(stem: str, old: str, new: str) -> str:
    """The stem with its last letter *old* replaced by *new*."""
    i = stem.rindex(old)
    return stem[:i] + new + stem[i + 1:]


# -ir verbs with "e" before the ending whose 1st person singular has "i": sirvo, sirva,
# but serves (C&C p. 433, model "servir", p. 434 for the list with "seguir"; Said Ali p. 79).
_SERVIR_PEDIR = ("pedir", "despedir", "expedir", "impedir", "medir")       # C&C p. 434, p. 452: peço, meço
_SERVIR_I = ("agredir", "denegrir", "prevenir", "progredir", "regredir", "transgredir")  # C&C pp. 434-435
_DORMIR = ("dormir", "tossir", "engolir", "cobrir")                         # C&C pp. 433, 435
_POLIR = ("polir", "sortir")                                                # C&C p. 435: pulo, surto
_ACUDIR = ("acudir", "bulir", "consumir", "cuspir", "escapulir", "fugir", "sacudir", "subir", "sumir")  # C&C pp. 435-436
_ACUDIR_BOTH = ("entupir", "desentupir")                                    # C&C p. 436: entopes or entupes
_SEGUIR = ("seguir", "perseguir", "conseguir", "prosseguir", "subseguir", "desconseguir")  # C&C p. 434, Said Ali p. 79
_ARGUIR = ("arguir", "redarguir")
# C&C p. 436, obs. 3 and 4: "u" in the stem and no alternation; "e" in the stem and no "i" in the 1st person.
_NO_ALTERNATION = frozenset({"resumir", "presumir", "assumir", "reassumir", "aludir", "curtir", "iludir", "urdir",
                             "aspergir", "submergir"})                                           # C&C p. 436: the "u" is sounded

# Defective verbs, C&C pp. 460-461. Group 1 (banir) has no 1st person singular in the present,
# so it has no present subjunctive and no negative imperative. Group 2 (falir) has only the
# forms of the present whose stress is on the ending.
_DEFECTIVE_1 = ("banir", "abolir", "aturdir", "brandir", "brunir", "carpir", "colorir", "demolir", "emergir",
                "exaurir", "fremir", "fulgir", "haurir", "imergir", "jungir", "retorquir", "ungir")
_DEFECTIVE_2 = ("falir", "aguerrir", "combalir", "delinquir", "embair", "empedernir", "fornir", "puir",
                "remir", "renhir", "precaver", "comedir", "descomedir", "foragir")
# A stressed "i" or "u" in hiatus with the vowel before it takes an acute accent (AO90 Base X 1, C&C p. 86:
# saúda, faísca, arruína). The spelling of the verb does not show the hiatus: data/hiatus_stems.tsv lists the
# verbs with a source, and the verbs in vowel + "iz" + "ar" follow a rule.
_IZAR = re.compile(r"(?<![qg])[aeou]iz$")
# AO90 Base X 7: these verbs have two paradigms, one stressed on the "u" and one on the vowel before "gu" or "qu".
_GUAR = ("aguar", "apaniguar", "apaziguar", "apropinquar", "averiguar", "enxaguar", "obliquar")

# Verbs with two participles (C&C pp. 455-457): the regular one and the short one.
_PARTICIPLES = {
    "aceitar": ("aceito", "aceite"), "entregar": ("entregue",), "enxugar": ("enxuto",), "expressar": ("expresso",),
    "expulsar": ("expulso",), "isentar": ("isento",), "matar": ("morto",), "salvar": ("salvo",),
    "soltar": ("solto",), "vagar": ("vago",), "ganhar": ("ganho",), "gastar": ("gasto",),
    "empregar": ("empregue",), "acender": ("aceso",), "benzer": ("bento",), "eleger": ("eleito",),
    "incorrer": ("incurso",), "morrer": ("morto",), "prender": ("preso",), "romper": ("roto",),
    "suspender": ("suspenso",), "emergir": ("emerso",), "exprimir": ("expresso",),
    "extinguir": ("extinto",), "frigir": ("frito",), "imergir": ("imerso",), "imprimir": ("impresso",),
    "inserir": ("inserto",), "omitir": ("omisso",), "submergir": ("submerso",),
}
# Only the short participle exists: "pagar" has pago, not pagado (C&C p. 456, obs. 3).
_ONLY_SHORT_PARTICIPLE = {"pagar": "pago"}
# These verbs and their derivatives have no regular participle (C&C p. 455).
_SHORT_ONLY = {"abrir": "aberto", "cobrir": "coberto"}

@lru_cache(maxsize=1)
def _hiatus_rows() -> list[list[str]]:
    with _HIATUS_PATH.open(encoding="utf8") as handle:
        return [line.rstrip("\n").split("\t") for line in handle if not line.startswith("#")]


@lru_cache(maxsize=1)
def _hiatus_table() -> dict[str, str]:
    """Infinitive -> stem with the accent, for the verbs with a hiatus (scripts/gen_hiatus_stems.py)."""
    return {inf: stem for inf, stem, _ in _hiatus_rows() if stem}


@lru_cache(maxsize=1)
def _hiatus_refused() -> dict[str, str]:
    """Infinitive -> source, for the verbs that the sources leave between a hiatus and a diphthong."""
    return {inf: source for inf, _, source in _hiatus_rows() if source.startswith("refused:")}


def _hiatus_stem(inf: str) -> str | None:
    """The stem of *inf* with the accent of the hiatus, or None."""
    stem = inf[:-2]
    if _IZAR.search(stem):
        return stem[:-2] + "íz"
    table = _hiatus_table()
    if inf in table:
        return table[inf]
    for base, marked in table.items():
        prefix = inf[:-len(base)]
        if inf.endswith(base) and prefix and (_is_prefix(prefix) or prefix[-1] == base[0] and _is_prefix(prefix[:-1])):
            return prefix + marked
    return None


def _guar_stems(inf: str) -> tuple[str, str] | None:
    """The stem stressed on the "u" and the stem stressed on the vowel before "gu" or "qu"."""
    if not _derived(inf, _GUAR):
        return None
    stem = inf[:-2]
    head = stem[:-2]
    i = _last_vowel(head)
    return stem, head[:i] + {"a": "á", "e": "é", "i": "í", "o": "ó", "u": "ú"}[head[i]] + head[i + 1:] + stem[-2:]


# The verb is irregular or defective, and no source here prints its forms.
_NO_SOURCE = {
    "jazer": "defective; Said Ali p. 73 says the first person singular and the present subjunctive are not used",
    "adjazer": "derived from jazer", "subjazer": "derived from jazer",
    "reaver": "defective, C&C p. 461; the forms of haver that keep the v are not in the table",
    "desquerer": "derived from querer; C&C p. 447 names only requerer, bem-querer and malquerer",
    "sobreir": "derived from ir", "sobresser": "derived from ser", "preterir": "defective",
    "desabrir": "C&C p. 455 obs. 2: desabrido is no participle of desabrir; no source prints its forms",
    "languir": "-quir/-guir verb with no source", "espedir": "variant of despedir, no source",
    "cochir": "vowel alternation with no source", "gornir": "vowel alternation with no source",
    "desgornir": "vowel alternation with no source", "rostir": "vowel alternation with no source",
    "rebolir": "vowel alternation with no source", "eclodir": "vowel alternation with no source",
    "erodir": "vowel alternation with no source", "explodir": "vowel alternation with no source",
    "implodir": "vowel alternation with no source",
    "doer": "-oer verb: no source prints the paradigm", "moer": "-oer verb: no source prints the paradigm",
    "roer": "-oer verb: no source prints the paradigm", "condoer": "-oer verb: no source prints the paradigm",
    "corroer": "-oer verb: no source prints the paradigm", "remoer": "-oer verb: no source prints the paradigm",
    "poer": "old form of pôr", "intermediar": "derived from mediar; C&C p. 438 names five verbs",
    "desremediar": "derived from remediar; C&C p. 438 names five verbs",
}

# C&C p. 438, item 3: five -iar verbs take "ei" in the stressed forms (incendeio).
_IAR_EI = ("mediar", "ansiar", "incendiar", "odiar", "remediar")
# C&C p. 439: these -iar verbs waver between anuncio and incendeio.
_IAR_BOTH = ("agenciar", "comerciar", "negociar", "obsequiar", "premiar", "sentenciar")
# C&C p. 438: "mobiliar" stresses its "bi" in Brazil (mobílio), and Portugal prefers "mobilar".


def _short_participles(cells: dict[Cell, list[str]], forms: tuple[str, ...], keep_regular: bool) -> None:
    """Add (or, without *keep_regular*, put in place of the regular ones) the short participles."""
    for form in forms:
        endings = ("o", "a", "os", "as") if form.endswith("o") else ("e", "e", "es", "es")
        for cell, ending in zip(_PARTICIPLE, endings):
            if keep_regular:
                cells[cell].append(form[:-1] + ending)
            else:
                cells[cell] = [form[:-1] + ending]


def _participles(cells: dict[Cell, list[str]], inf: str) -> None:
    base = inf[2:] if inf.startswith("re") and inf[2:] in _PARTICIPLES else inf
    if base in _PARTICIPLES:
        _short_participles(cells, tuple(inf[: -len(base)] + f for f in _PARTICIPLES[base]), keep_regular=True)
    elif inf in _ONLY_SHORT_PARTICIPLE:
        _short_participles(cells, (_ONLY_SHORT_PARTICIPLE[inf],), keep_regular=False)
    elif inf == "malquerer":  # C&C p. 447, obs. 4
        _short_participles(cells, ("malquisto",), keep_regular=False)
    elif inf.endswith("screver"):  # escrito: C&C p. 455
        _short_participles(cells, (inf[:-4] + "ito",), keep_regular=False)
    else:
        for base, short in _SHORT_ONLY.items():
            if _derived(inf, (base,)):
                _short_participles(cells, (inf[: -len(base)] + short,), keep_regular=False)


def _drop_defective(cells: dict[Cell, list[str]], inf: str) -> None:
    keep_imperative = {(2, "sg"), (2, "pl")} if _derived(inf, _DEFECTIVE_1) else {(2, "pl")}
    keep_present = None if _derived(inf, _DEFECTIVE_1) else {(1, "pl"), (2, "pl")}
    for cell in list(cells):
        tm, person, number = cell
        if tm in ("subj_pres", "imperative_neg"):
            del cells[cell]
        elif tm == "imperative" and (person, number) not in keep_imperative:
            del cells[cell]
        elif tm == "pres_ind" and (person, number) == (1, "sg") and keep_present is None:
            del cells[cell]
        elif tm == "pres_ind" and keep_present is not None and (person, number) not in keep_present:
            del cells[cell]


def _prover(inf: str) -> dict[Cell, list[str]]:
    """prover and desprover: the present of ver, the regular forms of the rest (C&C p. 451)."""
    cells = _prefixed(inf[:-3], "ver", _from_table("ver", False))
    regular = _regular(inf)
    for cell in cells:
        if cell[0] in ("pret_perf", "pret_mqp", "subj_imperf", "subj_fut", "participle"):
            cells[cell] = regular[cell]
    return cells


def _unusual(inf: str, br: bool) -> tuple[str, dict[Cell, list[str]]]:
    """Verbs of which C&C pp. 446 and 461 print only some forms."""
    third = (3, "sg")
    cells: dict[Cell, list[str]] = {("infinitive", None, None): [inf]}
    participle = [(c, [inf[:-2] + e]) for c, e in zip(_PARTICIPLE, ("ido", "ida", "idos", "idas"))]
    if inf == "soer":
        cells[("pres_ind", 3, "sg")] = ["sói"]
        cells[("pres_ind", 3, "pl")] = ["soem"]
        for number, ending in zip(_PERSONS, ("soía", "soías", "soía", "soíamos", "soíeis", "soíam")):
            cells[("imperf", *number)] = [ending]
    elif inf == "transir":
        cells.update(participle)
    else:  # prazer, aprazer, desprazer: C&C p. 446
        prefix = inf[:-6]
        for tm, form in (("pres_ind", "praz"), ("imperf", "prazia"), ("pret_perf", "prouve"),
                         ("pret_mqp", "prouvera"), ("fut_ind", "prazerá"), ("conditional", "prazeria"),
                         ("subj_pres", "praza"), ("subj_imperf", "prouvesse"), ("subj_fut", "prouver"),
                         ("inf_pessoal", "prazer")):
            cells[(tm, *third)] = [prefix + form]
        cells[("gerund", None, None)] = [prefix + "prazendo"]
        cells.update((c, [prefix + "praz" + e]) for c, e in zip(_PARTICIPLE, ("ido", "ida", "idos", "idas")))
    return "defective", cells


_LER_FAMILY = frozenset({"ler", "reler", "tresler", "crer", "descrer"})
_RIR = frozenset({"rir", "sorrir"})


def _make(inf: str, br: bool) -> tuple[str, dict[Cell, list[str]]]:
    """The class of *inf* and its cells (pt-PT forms, or pt-BR forms with *br*)."""
    if inf in _table():
        return "table", _from_table(inf, br)
    if not re.fullmatch(r"[a-zà-ú]+(ar|er|ir|or|ôr)", inf):
        raise ValueError(f"{inf!r} is not an infinitive")
    if inf in _NO_SOURCE:
        raise NoParadigm(f"{inf}: {_NO_SOURCE[inf]}")
    compound = _compound_of(inf)
    if compound:
        cells = _prefixed(compound[0], compound[1], _from_table(compound[1], br))
        _participles(cells, inf)
        return "compound", cells
    if inf.endswith(("or", "ôr")):
        raise NoParadigm(f"{inf}: -or verb that is no compound of pôr")
    if inf in _hiatus_refused():
        raise NoParadigm(f"{inf}: the sources do not decide between a hiatus and a diphthong ({_hiatus_refused()[inf]})")
    if inf in ("prover", "desprover"):
        return "prover", _prover(inf)
    if inf.endswith(("guar", "quar")) and not _guar_stems(inf):
        raise NoParadigm(f"{inf}: -guar or -quar verb that AO90 Base X 7 and C&C p. 86 do not name; the sources do not give its stress")
    if inf.endswith("quir") and not _derived(inf, ("retorquir",)):
        raise NoParadigm(f"{inf}: -quir verb with no source")
    if inf in ("soer", "transir") or (_derived(inf, ("prazer",)) and inf not in ("comprazer", "descomprazer")):
        return _unusual(inf, br)

    stem = inf[:-2]
    kind = "regular"
    cells = None
    if inf in _LER_FAMILY:  # C&C p. 440: leio, lês, lê, leem
        kind = "ler"
        cells = _regular(inf, br=br, pres=[stem + x for x in ("eio", "ês", "ê", "emos", "edes", "eem")],
                         subj=[stem + x for x in ("eia", "eias", "eia", "eiamos", "eiais", "eiam")])
    elif inf in _RIR:  # C&C p. 453: rio, ris
        kind = "rir"
        cells = _regular(inf, br=br, pres=[stem + x for x in ("io", "is", "i", "imos", "ides", "iem")],
                         subj=[stem + x for x in ("ia", "ias", "ia", "iamos", "iais", "iam")])
    elif inf.endswith("air"):  # Said Ali p. 77, "cair": caio, cais, cai, caímos, caís, caem
        kind = "air"
        cells = _regular(inf, br=br, hiatus=True,
                         pres=[stem + x for x in ("io", "is", "i", "ímos", "ís", "em")],
                         subj=[stem + x for x in ("ia", "ias", "ia", "iamos", "iais", "iam")])
    elif inf.endswith("uir") and (inf in _ARGUIR or not inf.endswith(("guir", "quir"))):
        kind = "uir"  # C&C p. 436 names "influir" as the model; AO90 Base X 1 gives the accents (influíste)
        cells = _regular(inf, br=br, hiatus=True,
                         pres=[stem + x for x in ("o", "is", "i", "ímos", "ís", "em")],
                         subj=[stem + x for x in ("a", "as", "a", "amos", "ais", "am")])
        if _derived(inf, ("construir", "destruir")):  # C&C p. 436 obs. 2: constrói or construi
            root = stem[:-1]
            cells[("pres_ind", 2, "sg")].append(root + "óis")
            cells[("pres_ind", 3, "sg")].append(root + "ói")
            cells[("pres_ind", 3, "pl")].append(root + "oem")
            cells[("imperative", 2, "sg")].append(root + "ói")
    elif inf.endswith("uzir"):  # C&C p. 455: conduz; p. 405: the imperative is conduz or conduze
        kind = "uzir"
        cells = _regular(inf, br=br)
        cells[("pres_ind", 3, "sg")] = [stem]
        cells[("imperative", 2, "sg")] = [stem, stem + "e"]
    elif inf.endswith("ear"):  # C&C pp. 437-438: passeio, passeamos
        kind = "ear"
        cells = _regular(inf, br=br, s1=(stem + "i",), rh=(stem + "i",), raw=True, rh_only=True)
    elif inf.endswith("iar") and inf in _IAR_EI:  # C&C p. 438: incendeio, incendiamos
        kind = "iar-ei"
        cells = _regular(inf, br=br, s1=(stem[:-1] + "ei",), rh=(stem[:-1] + "ei",), raw=True, rh_only=True)
    elif inf.endswith("iar") and _derived(inf, _IAR_BOTH):  # C&C p. 439, AO90 Base V 2 e: negoceio or negocio
        kind = "iar-both"
        both = (stem, stem[:-1] + "ei")
        cells = _regular(inf, br=br, s1=both, rh=both, raw=True, rh_only=True)
    elif inf == "mobiliar" and br:
        kind = "iar-mobiliar"
        cells = _regular(inf, br=br, s1=("mobíli",), rh=("mobíli",), raw=True, rh_only=True)
    elif inf == "parir":  # pairo (Ribeiro 1885 p. 124, "11) Parir"; Said Ali 1931 p. 149); paira follows from it
        kind = "alternation"
        cells = _regular(inf, br=br, s1=("pair",), raw=True)
    elif guar := _guar_stems(inf):  # AO90 Base X 7: averiguo or averíguo; the two stresses are two paradigms
        kind = "guar"
        cells = _regular(inf, br=br, s1=guar, rh=guar, rh_only=True)
    elif hiatus := _hiatus_stem(inf):  # proíbo, saúdo, but proibimos
        kind = "hiatus"
        cells = _regular(inf, br=br, s1=(hiatus,), rh=(hiatus,), rh_only=True)
    elif inf == "caber":  # C&C pp. 439-440: caibo, coube; "no sentido próprio" no imperative
        kind = "alternation"
        cells = _regular(inf, br=br, s1=("caib",), raw=True, strong="coub")
        cells = {c: f for c, f in cells.items() if not c[0].startswith("imperative")}
    elif _derived(inf, ("valer", "equivaler")):  # C&C p. 450: valho
        kind = "alternation"
        cells = _regular(inf, br=br, s1=(stem + "h",), raw=True)
    elif inf == "perder":  # C&C pp. 443-444: perco
        kind = "alternation"
        cells = _regular(inf, br=br, s1=("perc",), raw=True)
    elif inf == "requerer":  # C&C p. 447: requeiro, requeira
        kind = "alternation"
        cells = _regular(inf, br=br, s1=("requeir",), raw=True)
        cells[("pres_ind", 3, "sg")] = [stem]  # Said Ali p. 74: requer
    elif inf.endswith("ouvir") and _derived(inf, ("ouvir",)):  # C&C p. 453: ouço; oiço too in Portugal
        kind = "alternation"
        spelled = (stem[:-3] + "ouç",) if br else (stem[:-3] + "ouç", stem[:-3] + "oiç")
        cells = _regular(inf, br=br, s1=spelled, raw=True)
    elif inf.endswith("ir"):
        if _derived(inf, _SERVIR_PEDIR):  # C&C p. 452: peço, meço
            kind = "alternation"
            cells = _regular(inf, br=br, s1=(stem[:-1] + "ç",), raw=True)
        elif _derived(inf, _SERVIR_I):  # C&C pp. 434-435: agrido, agrides
            kind = "alternation"
            cells = _regular(inf, br=br, s1=(_swap(stem, "e", "i"),), rh=(_swap(stem, "e", "i"),))
        elif _derived(inf, _SEGUIR):  # C&C p. 434, Said Ali p. 79: sigo, segues
            kind = "alternation"
            cells = _regular(inf, br=br, s1=(_swap(stem, "e", "i"),))
        elif inf == "frigir":  # C&C p. 435: frijo, freges
            kind = "alternation"
            cells = _regular(inf, br=br, rh=("freg",))
        elif _derived(inf, _POLIR):  # C&C p. 435: pulo, pules, polimos
            kind = "alternation"
            cells = _regular(inf, br=br, s1=(_swap(stem, "o", "u"),), rh=(_swap(stem, "o", "u"),))
        elif _derived(inf, _DORMIR):  # C&C p. 435: durmo, dormes
            kind = "alternation"
            cells = _regular(inf, br=br, s1=(_swap(stem, "o", "u"),))
        elif inf in _NO_ALTERNATION:
            pass
        elif inf in _ACUDIR or inf[2:] in _ACUDIR and inf.startswith("re"):  # C&C pp. 435-436: acudo, acodes
            kind = "alternation"
            cells = _regular(inf, br=br, rh=(_swap(stem, "u", "o"),))
        elif _derived(inf, _ACUDIR_BOTH):  # C&C p. 436: entopes or entupes
            kind = "alternation"
            cells = _regular(inf, br=br, rh=(stem, _swap(stem, "u", "o")))
        elif stem[_last_vowel(stem)] == "e":  # C&C p. 434, obs. 1: the verbs with "e" in the infinitive
            kind = "alternation"
            cells = _regular(inf, br=br, s1=(_swap(stem, "e", "i"),))
    if cells is None:
        cells = _regular(inf, br=br)
    _participles(cells, inf)
    if _derived(inf, _DEFECTIVE_1 + _DEFECTIVE_2):
        kind = "defective"
        _drop_defective(cells, inf)
    return kind, cells


@lru_cache(maxsize=None)
def _paradigm(inf: str, br: bool) -> tuple[str, Paradigm]:
    kind, cells = _make(inf, br)
    return kind, {cell: tuple(forms) for cell, forms in cells.items()}


def conjugate(infinitive: str, variety: str = "pt-PT") -> Paradigm:
    """The simple forms of a verb: (tense_mood, person, number) -> forms.

    The labels are those of `VerbalAnalysis`. A cell with two forms lists the regular form first.
    A defective verb has only the cells that exist. `pt-PT` and `pt-BR` differ in the first
    person plural of the preterite of an -ar verb (falámos, falamos), in "dêmos" (dar), in
    "oiço" (ouvir) and in "mobílio" (mobiliar).

    Raises ValueError for an unknown variety or a word that is no infinitive, and NoParadigm
    (a ValueError) for a verb of which no source gives the irregular forms.
    """
    if variety not in VARIETIES:
        raise ValueError(f"unknown variety {variety!r}; use one of {VARIETIES}")
    return dict(_paradigm(infinitive, variety == "pt-BR")[1])


def verb_forms(infinitive: str, variety: str = "pt-PT") -> frozenset[str]:
    """Every simple form of a verb, without its cells."""
    return frozenset(form for forms in conjugate(infinitive, variety).values() for form in forms)
