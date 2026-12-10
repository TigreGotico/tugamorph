"""The conjugator against saved Priberam pages, the grammars and the UD treebanks.

Every expected value comes from a source: tests/data/priberam_conjugation.tsv (Priberam pages),
tests/data/ud_verb_forms.tsv (UD treebanks), or a form that a grammar prints. C&C is Cunha &
Cintra, Nova Gramática do Português Contemporâneo; Said Ali is the Gramática Elementar, 9th
edition; AO90 is the Acordo Ortográfico of 1990.
"""
import collections
import csv
from pathlib import Path

import pytest

from tugamorph import NoParadigm, conjugate, verb_forms
from tugamorph._verbs import _ALL_INFINITIVES

DATA = Path(__file__).resolve().parent / "data"


def read_rows(name):
    with open(DATA / name, encoding="utf8") as handle:
        return list(csv.reader((line for line in handle if not line.startswith("#")), delimiter="\t"))


def cell_of(tm, person, number):
    if tm == "participle":
        return (tm, None, "msg")
    return (tm, int(person) or None, number or None)


PRIBERAM = collections.defaultdict(list)
for lemma, tm, person, number, form in read_rows("priberam_conjugation.tsv"):
    PRIBERAM[lemma].append((cell_of(tm, person, number), form))

# Cells where the conjugator ships another form than the saved Priberam page, and why.
PRIBERAM_DIFFERENCES = {
    ("ler", ("pres_ind", 3, "pl")): ("lêem", "AO90 Base IX 7 removes the circumflex: leem"),
    ("devir", ("participle", None, "msg")): ("devido", "C&C p. 455 gives convindo for convir; devir follows vir"),
}


def test_priberam_pages_are_read_back_form_for_form():
    compared, differences = 0, {}
    for verb, rows in PRIBERAM.items():
        paradigm = conjugate(verb)
        for cell, form in rows:
            compared += 1
            if form not in paradigm.get(cell, ()):
                differences[(verb, cell)] = form
    assert len(PRIBERAM) == 23
    assert compared == 1570 + 72
    assert differences == {key: page for key, (page, _) in PRIBERAM_DIFFERENCES.items()}


# (infinitive, cell) -> the forms the source prints, in the order of the source.
GRAMMAR = {
    # C&C p. 428, "Irregularidade verbal e discordância gráfica"
    "C&C p.428 ficar": ("ficar", ("pret_perf", 1, "sg"), ("fiquei",)),
    "C&C p.428 justiçar": ("justiçar", ("pret_perf", 1, "sg"), ("justicei",)),
    "C&C p.428 chegar": ("chegar", ("pret_perf", 1, "sg"), ("cheguei",)),
    "C&C p.428 vencer 1sg": ("vencer", ("pres_ind", 1, "sg"), ("venço",)),
    "C&C p.428 vencer subj": ("vencer", ("subj_pres", 3, "sg"), ("vença",)),
    "C&C p.428 tanger 1sg": ("tanger", ("pres_ind", 1, "sg"), ("tanjo",)),
    "C&C p.428 tanger subj": ("tanger", ("subj_pres", 3, "sg"), ("tanja",)),
    "C&C p.428 erguer 1sg": ("erguer", ("pres_ind", 1, "sg"), ("ergo",)),
    "C&C p.428 erguer subj": ("erguer", ("subj_pres", 3, "sg"), ("erga",)),
    "C&C p.428 restringir 1sg": ("restringir", ("pres_ind", 1, "sg"), ("restrinjo",)),
    "C&C p.428 restringir subj": ("restringir", ("subj_pres", 3, "sg"), ("restrinja",)),
    "C&C p.428 extinguir 1sg": ("extinguir", ("pres_ind", 1, "sg"), ("extingo",)),
    "C&C p.428 extinguir subj": ("extinguir", ("subj_pres", 3, "sg"), ("extinga",)),
    # C&C pp. 437-438, -ear, -iar, and the five verbs (incendiar)
    "C&C p.438 passear 1sg": ("passear", ("pres_ind", 1, "sg"), ("passeio",)),
    "C&C p.438 passear 2sg": ("passear", ("pres_ind", 2, "sg"), ("passeias",)),
    "C&C p.438 passear 1pl": ("passear", ("pres_ind", 1, "pl"), ("passeamos",)),
    "C&C p.438 passear 3pl": ("passear", ("pres_ind", 3, "pl"), ("passeiam",)),
    "C&C p.438 passear subj 3sg": ("passear", ("subj_pres", 3, "sg"), ("passeie",)),
    "C&C p.438 passear subj 1pl": ("passear", ("subj_pres", 1, "pl"), ("passeemos",)),
    "C&C p.438 passear subj 2pl": ("passear", ("subj_pres", 2, "pl"), ("passeeis",)),
    "C&C p.438 passear imperative 2pl": ("passear", ("imperative", 2, "pl"), ("passeai",)),
    "C&C p.438 anunciar 1sg": ("anunciar", ("pres_ind", 1, "sg"), ("anuncio",)),
    "C&C p.438 anunciar subj 2pl": ("anunciar", ("subj_pres", 2, "pl"), ("anuncieis",)),
    "C&C p.438 incendiar 1sg": ("incendiar", ("pres_ind", 1, "sg"), ("incendeio",)),
    "C&C p.438 incendiar 3pl": ("incendiar", ("pres_ind", 3, "pl"), ("incendeiam",)),
    "C&C p.438 incendiar 1pl": ("incendiar", ("pres_ind", 1, "pl"), ("incendiamos",)),
    "C&C p.438 incendiar subj 2sg": ("incendiar", ("subj_pres", 2, "sg"), ("incendeies",)),
    "C&C p.438 incendiar subj 1pl": ("incendiar", ("subj_pres", 1, "pl"), ("incendiemos",)),
    "C&C p.438 incendiar imperative 2sg": ("incendiar", ("imperative", 2, "sg"), ("incendeia",)),
    "C&C p.439 criar": ("criar", ("pres_ind", 1, "sg"), ("crio",)),
    "AO90 Base V 2 e: negociar": ("negociar", ("pres_ind", 1, "sg"), ("negocio", "negoceio")),
    "AO90 Base V 2 e: premiar": ("premiar", ("pres_ind", 1, "sg"), ("premio", "premeio")),
    # AO90 Base V 2 g: -oar and -uar
    "AO90 Base V 2 g: abençoar": ("abençoar", ("pres_ind", 2, "sg"), ("abençoas",)),
    "AO90 Base V 2 g: destoar": ("destoar", ("pres_ind", 1, "sg"), ("destoo",)),
    "AO90 Base V 2 g: acentuar": ("acentuar", ("pres_ind", 1, "sg"), ("acentuo",)),
    # Said Ali p. 77, "cair", and AO90 Base X 1
    "Said Ali cair 1sg": ("cair", ("pres_ind", 1, "sg"), ("caio",)),
    "Said Ali cair 2sg": ("cair", ("pres_ind", 2, "sg"), ("cais",)),
    "Said Ali cair 3sg": ("cair", ("pres_ind", 3, "sg"), ("cai",)),
    "Said Ali cair 1pl": ("cair", ("pres_ind", 1, "pl"), ("caímos",)),
    "Said Ali cair 2pl": ("cair", ("pres_ind", 2, "pl"), ("caís",)),
    "Said Ali cair 3pl": ("cair", ("pres_ind", 3, "pl"), ("caem",)),
    "Said Ali cair imperfect 1sg": ("cair", ("imperf", 1, "sg"), ("caía",)),
    "Said Ali cair imperfect 1pl": ("cair", ("imperf", 1, "pl"), ("caíamos",)),
    "Said Ali cair preterite 1sg": ("cair", ("pret_perf", 1, "sg"), ("caí",)),
    "Said Ali cair preterite 2sg": ("cair", ("pret_perf", 2, "sg"), ("caíste",)),
    "Said Ali cair preterite 3sg": ("cair", ("pret_perf", 3, "sg"), ("caiu",)),
    "Said Ali cair preterite 3pl": ("cair", ("pret_perf", 3, "pl"), ("caíram",)),
    "Said Ali cair pluperfect 1pl": ("cair", ("pret_mqp", 1, "pl"), ("caíramos",)),
    "Said Ali cair future": ("cair", ("fut_ind", 1, "sg"), ("cairei",)),
    "Said Ali cair subj 1pl": ("cair", ("subj_pres", 1, "pl"), ("caiamos",)),
    "Said Ali cair subj imperfect 1sg": ("cair", ("subj_imperf", 1, "sg"), ("caísse",)),
    "Said Ali cair subj future 2sg": ("cair", ("subj_fut", 2, "sg"), ("caires",)),
    "Said Ali cair imperative 2sg": ("cair", ("imperative", 2, "sg"), ("cai",)),
    "Said Ali cair imperative 2pl": ("cair", ("imperative", 2, "pl"), ("caí",)),
    "Said Ali cair gerund": ("cair", ("gerund", None, None), ("caindo",)),
    "AO90 Base X 1 atrair subj 3pl": ("atrair", ("subj_pres", 3, "pl"), ("atraiam",)),
    "AO90 Base X 1 atrair subj imperfect": ("atrair", ("subj_imperf", 3, "sg"), ("atraísse",)),
    "AO90 Base X 1 atrair imperative 2pl": ("atrair", ("imperative", 2, "pl"), ("atraí",)),
    "Said Ali sair: same model": ("sair", ("pres_ind", 1, "pl"), ("saímos",)),
    # C&C p. 436 names influir as the model; AO90 Base X 1: influíste
    "C&C p.436 instruir 1sg": ("instruir", ("pres_ind", 1, "sg"), ("instruo",)),
    "C&C p.436 instruir 2sg": ("instruir", ("pres_ind", 2, "sg"), ("instruis",)),
    "C&C p.436 instruir 3sg": ("instruir", ("pres_ind", 3, "sg"), ("instrui",)),
    "C&C p.436 obstruir 3pl": ("obstruir", ("pres_ind", 3, "pl"), ("obstruem",)),
    "C&C p.436 construir 2sg": ("construir", ("pres_ind", 2, "sg"), ("construis", "constróis")),
    "C&C p.436 construir 3sg": ("construir", ("pres_ind", 3, "sg"), ("construi", "constrói")),
    "C&C p.436 construir 3pl": ("construir", ("pres_ind", 3, "pl"), ("construem", "constroem")),
    "C&C p.436 destruir 2sg": ("destruir", ("pres_ind", 2, "sg"), ("destruis", "destróis")),
    "AO90 Base X 1 influir preterite 2sg": ("influir", ("pret_perf", 2, "sg"), ("influíste",)),
    "AO90 Base X 7 arguir 1sg": ("arguir", ("pres_ind", 1, "sg"), ("arguo",)),
    # C&C p. 455, -uzir; p. 405, the imperative
    "C&C p.455 conduzir 3sg": ("conduzir", ("pres_ind", 3, "sg"), ("conduz",)),
    "C&C p.405 aduzir imperative": ("aduzir", ("imperative", 2, "sg"), ("aduz", "aduze")),
    "C&C p.405 traduzir imperative": ("traduzir", ("imperative", 2, "sg"), ("traduz", "traduze")),
    # C&C p. 433, servir; Said Ali p. 78, mentir
    "C&C p.433 servir 1sg": ("servir", ("pres_ind", 1, "sg"), ("sirvo",)),
    "C&C p.433 servir 2sg": ("servir", ("pres_ind", 2, "sg"), ("serves",)),
    "C&C p.433 servir 1pl": ("servir", ("pres_ind", 1, "pl"), ("servimos",)),
    "C&C p.433 servir subj 1pl": ("servir", ("subj_pres", 1, "pl"), ("sirvamos",)),
    "C&C p.433 servir imperative 2sg": ("servir", ("imperative", 2, "sg"), ("serve",)),
    "C&C p.433 servir imperative 2pl": ("servir", ("imperative", 2, "pl"), ("servi",)),
    "C&C p.433 servir negative 2pl": ("servir", ("imperative_neg", 2, "pl"), ("sirvais",)),
    "Said Ali mentir 1sg": ("mentir", ("pres_ind", 1, "sg"), ("minto",)),
    "Said Ali mentir 3pl": ("mentir", ("pres_ind", 3, "pl"), ("mentem",)),
    "Said Ali mentir subj 3sg": ("mentir", ("subj_pres", 3, "sg"), ("minta",)),
    "Said Ali mentir: sentir": ("sentir", ("pres_ind", 1, "sg"), ("sinto",)),
    # C&C p. 433, dormir
    "C&C p.433 dormir 1sg": ("dormir", ("pres_ind", 1, "sg"), ("durmo",)),
    "C&C p.433 dormir 2sg": ("dormir", ("pres_ind", 2, "sg"), ("dormes",)),
    "C&C p.433 dormir subj 1pl": ("dormir", ("subj_pres", 1, "pl"), ("durmamos",)),
    "Said Ali cobrir 1sg": ("cobrir", ("pres_ind", 1, "sg"), ("cubro",)),
    "Said Ali cobrir 2sg": ("cobrir", ("pres_ind", 2, "sg"), ("cobres",)),
    "Said Ali cobrir derived": ("descobrir", ("pres_ind", 1, "sg"), ("descubro",)),
    "C&C p.435 polir 1sg": ("polir", ("pres_ind", 1, "sg"), ("pulo",)),
    "C&C p.435 polir 2sg": ("polir", ("pres_ind", 2, "sg"), ("pules",)),
    "C&C p.435 sortir 1sg": ("sortir", ("pres_ind", 1, "sg"), ("surto",)),
    # C&C pp. 434-435, agredir; p. 435, frigir and acudir
    "C&C p.435 agredir 1sg": ("agredir", ("pres_ind", 1, "sg"), ("agrido",)),
    "C&C p.435 agredir 1pl": ("agredir", ("pres_ind", 1, "pl"), ("agredimos",)),
    "C&C p.435 agredir 3pl": ("agredir", ("pres_ind", 3, "pl"), ("agridem",)),
    "C&C p.435 agredir imperative 2sg": ("agredir", ("imperative", 2, "sg"), ("agride",)),
    "C&C pp.434-435 prevenir 1sg": ("prevenir", ("pres_ind", 1, "sg"), ("previno",)),
    "C&C p.435 frigir 1sg": ("frigir", ("pres_ind", 1, "sg"), ("frijo",)),
    "C&C p.435 frigir 2sg": ("frigir", ("pres_ind", 2, "sg"), ("freges",)),
    "C&C p.435 frigir subj 1pl": ("frigir", ("subj_pres", 1, "pl"), ("frijamos",)),
    "C&C p.435 acudir 1sg": ("acudir", ("pres_ind", 1, "sg"), ("acudo",)),
    "C&C p.435 acudir 2sg": ("acudir", ("pres_ind", 2, "sg"), ("acodes",)),
    "C&C p.435 acudir 3pl": ("acudir", ("pres_ind", 3, "pl"), ("acodem",)),
    "C&C p.435 acudir 1pl": ("acudir", ("pres_ind", 1, "pl"), ("acudimos",)),
    "C&C p.436 fugir 1sg": ("fugir", ("pres_ind", 1, "sg"), ("fujo",)),
    "C&C p.436 fugir 3sg": ("fugir", ("pres_ind", 3, "sg"), ("foge",)),
    "C&C p.436 subir 3sg": ("subir", ("pres_ind", 3, "sg"), ("sobe",)),
    "C&C p.436 subir 1sg": ("subir", ("pres_ind", 1, "sg"), ("subo",)),
    "C&C p.436 entupir": ("entupir", ("pres_ind", 2, "sg"), ("entupes", "entopes")),
    # C&C p. 452, medir and pedir
    "C&C p.452 pedir 1sg": ("pedir", ("pres_ind", 1, "sg"), ("peço",)),
    "C&C p.452 pedir 2sg": ("pedir", ("pres_ind", 2, "sg"), ("pedes",)),
    "C&C p.452 pedir subj 1pl": ("pedir", ("subj_pres", 1, "pl"), ("peçamos",)),
    "C&C p.452 medir 1sg": ("medir", ("pres_ind", 1, "sg"), ("meço",)),
    "C&C p.452 medir imperative 2sg": ("medir", ("imperative", 2, "sg"), ("mede",)),
    "C&C p.452 impedir": ("impedir", ("pres_ind", 1, "sg"), ("impeço",)),
    "C&C p.452 despedir": ("despedir", ("subj_pres", 3, "sg"), ("despeça",)),
    # C&C p. 453, ouvir and rir
    "C&C p.453 ouvir 1sg": ("ouvir", ("pres_ind", 1, "sg"), ("ouço", "oiço")),
    "C&C p.453 ouvir 2sg": ("ouvir", ("pres_ind", 2, "sg"), ("ouves",)),
    "C&C p.453 ouvir subj 1pl": ("ouvir", ("subj_pres", 1, "pl"), ("ouçamos", "oiçamos")),
    "C&C p.453 rir 1sg": ("rir", ("pres_ind", 1, "sg"), ("rio",)),
    "C&C p.453 rir 2sg": ("rir", ("pres_ind", 2, "sg"), ("ris",)),
    "C&C p.453 rir 2pl": ("rir", ("pres_ind", 2, "pl"), ("rides",)),
    "C&C p.453 rir 3pl": ("rir", ("pres_ind", 3, "pl"), ("riem",)),
    "C&C p.453 rir subj 1pl": ("rir", ("subj_pres", 1, "pl"), ("riamos",)),
    "C&C p.453 rir imperative 2sg": ("rir", ("imperative", 2, "sg"), ("ri",)),
    "C&C p.453 rir imperative 2pl": ("rir", ("imperative", 2, "pl"), ("ride",)),
    "C&C p.453 sorrir": ("sorrir", ("pres_ind", 1, "sg"), ("sorrio",)),
    # C&C p. 440, crer and ler
    "C&C p.440 crer 1sg": ("crer", ("pres_ind", 1, "sg"), ("creio",)),
    "C&C p.440 crer 2sg": ("crer", ("pres_ind", 2, "sg"), ("crês",)),
    "C&C p.440 crer 3pl": ("crer", ("pres_ind", 3, "pl"), ("creem",)),
    "C&C p.440 crer subj 1pl": ("crer", ("subj_pres", 1, "pl"), ("creiamos",)),
    "C&C p.440 crer imperative 2pl": ("crer", ("imperative", 2, "pl"), ("crede",)),
    "C&C p.440 ler 1sg": ("ler", ("pres_ind", 1, "sg"), ("leio",)),
    "C&C p.440 ler 3pl": ("ler", ("pres_ind", 3, "pl"), ("leem",)),
    "C&C p.440 ler imperative 2sg": ("ler", ("imperative", 2, "sg"), ("lê",)),
    "AO90 Base IX 7 releem": ("reler", ("pres_ind", 3, "pl"), ("releem",)),
    "AO90 Base IX 7 tresleem": ("tresler", ("pres_ind", 3, "pl"), ("tresleem",)),
    "AO90 Base IX 7 descreem": ("descrer", ("pres_ind", 3, "pl"), ("descreem",)),
    # C&C pp. 443-444, perder; p. 450, valer; pp. 439-440, caber; p. 447, requerer
    "C&C p.444 perder 1sg": ("perder", ("pres_ind", 1, "sg"), ("perco",)),
    "C&C p.444 perder 2sg": ("perder", ("pres_ind", 2, "sg"), ("perdes",)),
    "C&C p.444 perder subj 1pl": ("perder", ("subj_pres", 1, "pl"), ("percamos",)),
    "C&C p.444 perder imperative 2pl": ("perder", ("imperative", 2, "pl"), ("perdei",)),
    "C&C p.450 valer 1sg": ("valer", ("pres_ind", 1, "sg"), ("valho",)),
    "C&C p.450 valer 3sg": ("valer", ("pres_ind", 3, "sg"), ("vale",)),
    "C&C p.450 valer subj 1pl": ("valer", ("subj_pres", 1, "pl"), ("valhamos",)),
    "C&C p.450 equivaler": ("equivaler", ("pres_ind", 1, "sg"), ("equivalho",)),
    "C&C p.450 desvaler": ("desvaler", ("subj_pres", 3, "sg"), ("desvalha",)),
    "C&C pp.439-440 caber 1sg": ("caber", ("pres_ind", 1, "sg"), ("caibo",)),
    "C&C pp.439-440 caber preterite 1sg": ("caber", ("pret_perf", 1, "sg"), ("coube",)),
    "C&C pp.439-440 caber preterite 3pl": ("caber", ("pret_perf", 3, "pl"), ("couberam",)),
    "C&C pp.439-440 caber preterite 1pl": ("caber", ("pret_perf", 1, "pl"), ("coubemos",)),
    "C&C pp.439-440 caber pluperfect 1pl": ("caber", ("pret_mqp", 1, "pl"), ("coubéramos",)),
    "C&C pp.439-440 caber subj 1pl": ("caber", ("subj_pres", 1, "pl"), ("caibamos",)),
    "C&C pp.439-440 caber subj imperfect 2pl": ("caber", ("subj_imperf", 2, "pl"), ("coubésseis",)),
    "C&C pp.439-440 caber subj future 1pl": ("caber", ("subj_fut", 1, "pl"), ("coubermos",)),
    "Said Ali requerer 1sg": ("requerer", ("pres_ind", 1, "sg"), ("requeiro",)),
    "Said Ali requerer 3sg": ("requerer", ("pres_ind", 3, "sg"), ("requer",)),
    "Said Ali requerer subj 1pl": ("requerer", ("subj_pres", 1, "pl"), ("requeiramos",)),
    "Said Ali requerer imperative 2sg": ("requerer", ("imperative", 2, "sg"), ("requere",)),
    "C&C p.447 requerer preterite": ("requerer", ("pret_perf", 3, "sg"), ("requereu",)),
    # C&C p. 451, prover; pp. 442-455, participles of derivatives
    "C&C p.451 prover present 1sg": ("prover", ("pres_ind", 1, "sg"), ("provejo",)),
    "C&C p.451 prover preterite 1sg": ("prover", ("pret_perf", 1, "sg"), ("provi",)),
    "C&C p.451 prover preterite 2sg": ("prover", ("pret_perf", 2, "sg"), ("proveste",)),
    "C&C p.451 prover preterite 3sg": ("prover", ("pret_perf", 3, "sg"), ("proveu",)),
    "C&C p.451 prover pluperfect": ("prover", ("pret_mqp", 1, "sg"), ("provera",)),
    "C&C p.451 prover subj imperfect": ("prover", ("subj_imperf", 1, "sg"), ("provesse",)),
    "C&C p.451 prover subj future": ("prover", ("subj_fut", 2, "sg"), ("proveres",)),
    "C&C p.451 prover participle": ("prover", ("participle", None, "msg"), ("provido",)),
    "C&C p.451 desprover": ("desprover", ("pret_perf", 1, "sg"), ("desprovi",)),
    "C&C p.455 desdizer participle": ("desdizer", ("participle", None, "msg"), ("desdito",)),
    "C&C p.455 contrafazer participle": ("contrafazer", ("participle", None, "msg"), ("contrafeito",)),
    "C&C p.455 prever participle": ("prever", ("participle", None, "msg"), ("previsto",)),
    "C&C p.455 impor participle": ("impor", ("participle", None, "msg"), ("imposto",)),
    "C&C p.455 entreabrir participle": ("entreabrir", ("participle", None, "msg"), ("entreaberto",)),
    "C&C p.455 descobrir participle": ("descobrir", ("participle", None, "msg"), ("descoberto",)),
    "C&C p.455 convir participle": ("convir", ("participle", None, "msg"), ("convindo",)),
    "C&C p.455 reescrever participle": ("reescrever", ("participle", None, "msg"), ("reescrito",)),
    "C&C p.455 escrever participle feminine plural": ("escrever", ("participle", None, "fpl"), ("escritas",)),
    "C&C p.455 abrir participle": ("abrir", ("participle", None, "msg"), ("aberto",)),
    # C&C pp. 456-457, verbs with two participles
    "C&C p.456 aceitar": ("aceitar", ("participle", None, "msg"), ("aceitado", "aceito", "aceite")),
    "C&C p.456 entregar": ("entregar", ("participle", None, "msg"), ("entregado", "entregue")),
    "C&C p.456 matar": ("matar", ("participle", None, "msg"), ("matado", "morto")),
    "C&C p.456 pagar": ("pagar", ("participle", None, "msg"), ("pago",)),
    "C&C p.457 empregar": ("empregar", ("participle", None, "msg"), ("empregado", "empregue")),
    "C&C p.456 eleger": ("eleger", ("participle", None, "msg"), ("elegido", "eleito")),
    "C&C p.457 imprimir": ("imprimir", ("participle", None, "msg"), ("imprimido", "impresso")),
    "C&C p.457 extinguir": ("extinguir", ("participle", None, "msg"), ("extinguido", "extinto")),
    "C&C p.456 aceitar feminine plural": ("aceitar", ("participle", None, "fpl"), ("aceitadas", "aceitas", "aceites")),
    # C&C p. 446, prazer; p. 461, soer
    "C&C p.446 prazer present": ("prazer", ("pres_ind", 3, "sg"), ("praz",)),
    "C&C p.446 prazer preterite": ("prazer", ("pret_perf", 3, "sg"), ("prouve",)),
    "C&C p.446 prazer pluperfect": ("prazer", ("pret_mqp", 3, "sg"), ("prouvera",)),
    "C&C p.446 prazer subj imperfect": ("prazer", ("subj_imperf", 3, "sg"), ("prouvesse",)),
    "C&C p.446 prazer subj future": ("prazer", ("subj_fut", 3, "sg"), ("prouver",)),
    "C&C p.446 prazer subj present": ("prazer", ("subj_pres", 3, "sg"), ("praza",)),
    "C&C p.447 comprazer preterite": ("comprazer", ("pret_perf", 1, "sg"), ("comprazi",)),
    "C&C p.461 soer": ("soer", ("pres_ind", 3, "sg"), ("sói",)),
    "C&C p.461 soer 3pl": ("soer", ("pres_ind", 3, "pl"), ("soem",)),
    "C&C p.461 soer imperfect 1pl": ("soer", ("imperf", 1, "pl"), ("soíamos",)),
    # C&C p. 460, banir and falir
    "C&C p.460 banir 2sg": ("banir", ("pres_ind", 2, "sg"), ("banes",)),
    "C&C p.460 banir 3sg": ("banir", ("pres_ind", 3, "sg"), ("bane",)),
    "C&C p.460 banir 1pl": ("banir", ("pres_ind", 1, "pl"), ("banimos",)),
    "C&C p.460 banir 3pl": ("banir", ("pres_ind", 3, "pl"), ("banem",)),
    "C&C p.460 banir imperative 2sg": ("banir", ("imperative", 2, "sg"), ("bane",)),
    "C&C p.460 banir imperative 2pl": ("banir", ("imperative", 2, "pl"), ("bani",)),
    "C&C p.460 abolir 3sg": ("abolir", ("pres_ind", 3, "sg"), ("abole",)),
    "C&C p.460 colorir 1pl": ("colorir", ("pres_ind", 1, "pl"), ("colorimos",)),
    "C&C p.460 falir 1pl": ("falir", ("pres_ind", 1, "pl"), ("falimos",)),
    "C&C p.460 falir 2pl": ("falir", ("pres_ind", 2, "pl"), ("falis",)),
    "C&C p.460 falir imperative 2pl": ("falir", ("imperative", 2, "pl"), ("fali",)),
    "C&C p.461 precaver 2pl": ("precaver", ("pres_ind", 2, "pl"), ("precaveis",)),
    "C&C p.461 precaver preterite": ("precaver", ("pret_perf", 1, "sg"), ("precavi",)),
    "C&C p.461 precaver imperative 2pl": ("precaver", ("imperative", 2, "pl"), ("precavei",)),
    # Priberam, reobter and reconvir: accents of the compounds of ter and vir
    "Priberam reobter 2sg": ("obter", ("pres_ind", 2, "sg"), ("obténs",)),
    "Priberam reobter 3sg": ("obter", ("pres_ind", 3, "sg"), ("obtém",)),
    "Priberam reobter 3pl": ("obter", ("pres_ind", 3, "pl"), ("obtêm",)),
    "Priberam reobter imperative": ("manter", ("imperative", 2, "sg"), ("mantém",)),
    "Priberam reconvir 3sg": ("intervir", ("pres_ind", 3, "sg"), ("intervém",)),
    "Priberam reconvir 3pl": ("intervir", ("pres_ind", 3, "pl"), ("intervêm",)),
    "Priberam reconvir 2sg": ("convir", ("pres_ind", 2, "sg"), ("convéns",)),
    "Priberam reconvir preterite": ("convir", ("pret_perf", 3, "sg"), ("conveio",)),
    "C&C p.446 compor": ("compor", ("pres_ind", 3, "sg"), ("compõe",)),
    "C&C p.446 compor 2sg": ("compor", ("pres_ind", 2, "sg"), ("compões",)),
    "C&C p.446 compor preterite": ("compor", ("pret_perf", 3, "sg"), ("compôs",)),
    "C&C p.446 compor infinitive": ("compor", ("infinitive", None, None), ("compor",)),
    "C&C p.446 dispor 1sg": ("dispor", ("pres_ind", 1, "sg"), ("disponho",)),
    "C&C p.446 repor imperative": ("repor", ("imperative", 2, "sg"), ("repõe",)),
    "C&C p.442 predizer": ("predizer", ("pres_ind", 3, "sg"), ("prediz",)),
    "C&C p.442 predizer preterite": ("predizer", ("pret_perf", 1, "sg"), ("predisse",)),
    "C&C p.443 satisfazer 1sg": ("satisfazer", ("pres_ind", 1, "sg"), ("satisfaço",)),
    "C&C p.443 satisfazer preterite": ("satisfazer", ("pret_perf", 3, "sg"), ("satisfez",)),
    "C&C p.443 desfazer future": ("desfazer", ("fut_ind", 1, "sg"), ("desfarei",)),
    "C&C p.451 antever": ("antever", ("pres_ind", 3, "sg"), ("antevê",)),
    "C&C p.451 rever 3pl": ("rever", ("pres_ind", 3, "pl"), ("reveem",)),
    "AO90 Base IX 7 preveem": ("prever", ("pres_ind", 3, "pl"), ("preveem",)),
    "C&C p.455 sobrevir": ("sobrevir", ("pres_ind", 3, "sg"), ("sobrevém",)),
    # AO90 Base IX 7 and the Priberam page of "ver"
    "AO90 Base IX 7 veem": ("ver", ("pres_ind", 3, "pl"), ("veem",)),
}


@pytest.mark.parametrize("source", GRAMMAR)
def test_a_form_printed_in_a_source(source):
    infinitive, cell, forms = GRAMMAR[source]
    assert conjugate(infinitive)[cell] == forms


def test_the_cells_that_a_defective_verb_lacks():
    banir, falir = conjugate("banir"), conjugate("falir")
    assert ("pres_ind", 1, "sg") not in banir
    assert not [cell for cell in banir if cell[0] in ("subj_pres", "imperative_neg")]
    assert sorted(cell[1:] for cell in banir if cell[0] == "imperative") == [(2, "pl"), (2, "sg")]
    assert sorted(cell[1:] for cell in falir if cell[0] == "pres_ind") == [(1, "pl"), (2, "pl")]
    assert sorted(cell[1:] for cell in falir if cell[0] == "imperative") == [(2, "pl")]
    assert not [cell for cell in conjugate("caber") if cell[0].startswith("imperative")]
    assert sorted(cell[0] for cell in conjugate("prazer") if cell[1:] != (None, None) and cell[2] == "pl") == []


@pytest.mark.parametrize("verb", ["doer", "moer", "roer", "adequar", "jaguar", "minguar", "jazer", "intermediar",
                                  "explodir", "extorquir", "reaver", "espedir", "arrancor"])
def test_a_verb_without_a_source_raises(verb):
    with pytest.raises(ValueError):
        conjugate(verb)
    if verb != "arrancor":
        with pytest.raises(NoParadigm):
            conjugate(verb)


def test_a_word_that_is_no_infinitive_raises():
    for word in ("casa", "além-mar", "ar", "falar-se", "FALAR", ""):
        with pytest.raises(ValueError):
            conjugate(word)
        assert not isinstance(ValueError(), NoParadigm)


def test_an_unknown_variety_raises():
    with pytest.raises(ValueError, match="en-US"):
        conjugate("falar", "en-US")
    with pytest.raises(ValueError):
        verb_forms("falar", "pt")


VARIETY_CELLS = {
    ("falar", ("pret_perf", 1, "pl")): ("falámos", "falamos"),
    ("passear", ("pret_perf", 1, "pl")): ("passeámos", "passeamos"),
    ("dar", ("subj_pres", 1, "pl")): ("dêmos", "demos"),
    ("dar", ("imperative", 1, "pl")): ("dêmos", "demos"),
    ("dar", ("imperative_neg", 1, "pl")): ("dêmos", "demos"),
}


def test_the_varieties_differ_in_the_documented_cells_only():
    differing = {}
    for verb in sorted(_ALL_INFINITIVES | {"dar", "passear", "mobiliar"}):
        try:
            pt, br = conjugate(verb, "pt-PT"), conjugate(verb, "pt-BR")
        except ValueError:
            continue
        assert pt.keys() == br.keys(), verb
        diff = {cell for cell in pt if pt[cell] != br[cell]}
        if diff:
            differing[verb] = diff
    present = {"pres_ind", "subj_pres", "imperative", "imperative_neg"}
    for verb, cells in differing.items():
        if verb == "dar":
            assert cells == {("subj_pres", 1, "pl"), ("imperative", 1, "pl"), ("imperative_neg", 1, "pl")}
        elif verb == "mobiliar":
            assert {cell[0] for cell in cells} <= present | {"pret_perf"}, verb
        elif verb.endswith("ouvir"):
            assert {cell[0] for cell in cells} <= present, verb
        else:
            assert cells == {("pret_perf", 1, "pl")} and verb.endswith("ar"), verb
    assert differing["falar"] == {("pret_perf", 1, "pl")}
    assert {"dar", "mobiliar", "ouvir", "reouvir", "passear"} <= set(differing)
    for (verb, cell), (pt, br) in VARIETY_CELLS.items():
        assert pt in conjugate(verb, "pt-PT")[cell]
        assert br in conjugate(verb, "pt-BR")[cell]
    assert conjugate("mobiliar", "pt-BR")[("pres_ind", 1, "sg")] == ("mobílio",)
    assert conjugate("mobiliar", "pt-PT")[("pres_ind", 1, "sg")] == ("mobilio",)
    assert conjugate("ouvir", "pt-PT")[("pres_ind", 1, "sg")] == ("ouço", "oiço")
    assert conjugate("ouvir", "pt-BR")[("pres_ind", 1, "sg")] == ("ouço",)


def test_every_accepted_infinitive_has_forms():
    accepted = 0
    for verb in sorted(_ALL_INFINITIVES):
        try:
            paradigm = conjugate(verb)
        except ValueError:
            continue
        accepted += 1
        forms = verb_forms(verb)
        assert forms, verb
        assert verb in forms, verb
        assert not [f for f in forms if " " in f or not f], verb
        assert all(cell[0] for cell in paradigm)
        assert forms == {f for fs in paradigm.values() for f in fs}
    assert accepted > 8000


def test_the_labels_are_those_of_the_analyzer():
    labels = {"pres_ind", "pret_perf", "imperf", "pret_mqp", "fut_ind", "conditional", "subj_pres", "subj_imperf",
              "subj_fut", "inf_pessoal", "infinitive", "imperative", "imperative_neg", "gerund", "participle"}
    cells = conjugate("falar")
    assert {cell[0] for cell in cells} == labels
    assert {cell[1] for cell in cells} == {None, 1, 2, 3}
    assert {cell[2] for cell in cells} == {None, "sg", "pl", "msg", "fsg", "mpl", "fpl"}
    assert len(cells) == 76
    assert verb_forms("falar") == {f for fs in cells.values() for f in fs}
    assert isinstance(verb_forms("falar"), frozenset)


TREEBANK_GATE = 0.99


def test_the_treebank_verbs_are_forms_of_their_lemmas():
    tokens, hits = collections.Counter(), collections.Counter()
    for name, variety, lemma, form, _feats, count in read_rows("ud_verb_forms.tsv"):
        try:
            forms = verb_forms(lemma, variety)
        except ValueError:
            continue
        tokens[name] += int(count)
        hits[name] += int(count) * (form in forms)
    assert set(tokens) == {"bosque", "gsd", "porttinari", "pud"}
    for name in tokens:
        assert hits[name] / tokens[name] >= TREEBANK_GATE, (name, hits[name], tokens[name])


# AO90 Base X 1 and C&C p. 86: a stressed "i" or "u" in hiatus takes the acute accent (saúde, faísca,
# ruína, miúdo). Each verb has a source in tugamorph/data/hiatus_stems.tsv, or is an -izar verb after a vowel.
STRESSED = (("pres_ind", 1, "sg"), ("pres_ind", 2, "sg"), ("pres_ind", 3, "sg"), ("pres_ind", 3, "pl"),
            ("subj_pres", 1, "sg"), ("subj_pres", 2, "sg"), ("subj_pres", 3, "sg"), ("subj_pres", 3, "pl"),
            ("imperative", 2, "sg"), ("imperative", 3, "sg"), ("imperative", 3, "pl"), ("imperative_neg", 2, "sg"))
HIATUS = {
    "saudar": ("saúdo", "saúdas", "saúda", "saúdam", "saúde", "saúdes", "saúde", "saúdem", "saúda", "saúde",
               "saúdem", "saúdes"),
    "enraizar": ("enraízo", "enraízas", "enraíza", "enraízam", "enraíze", "enraízes", "enraíze", "enraízem",
                 "enraíza", "enraíze", "enraízem", "enraízes"),
    "faiscar": ("faísco", "faíscas", "faísca", "faíscam", "faísque", "faísques", "faísque", "faísquem",
                "faísca", "faísque", "faísquem", "faísques"),
    "arruinar": ("arruíno", "arruínas", "arruína", "arruínam", "arruíne", "arruínes", "arruíne", "arruínem",
                 "arruína", "arruíne", "arruínem", "arruínes"),
    "ajuizar": ("ajuízo", "ajuízas", "ajuíza", "ajuízam", "ajuíze", "ajuízes", "ajuíze", "ajuízem",
                "ajuíza", "ajuíze", "ajuízem", "ajuízes"),
    "amiudar": ("amiúdo", "amiúdas", "amiúda", "amiúdam", "amiúde", "amiúdes", "amiúde", "amiúdem",
                "amiúda", "amiúde", "amiúdem", "amiúdes"),
    "judaizar": ("judaízo", "judaízas", "judaíza", "judaízam", "judaíze", "judaízes", "judaíze", "judaízem",
                 "judaíza", "judaíze", "judaízem", "judaízes"),
    "homogeneizar": ("homogeneízo", "homogeneízas", "homogeneíza", "homogeneízam", "homogeneíze",
                     "homogeneízes", "homogeneíze", "homogeneízem", "homogeneíza", "homogeneíze",
                     "homogeneízem", "homogeneízes"),
    "europeizar": ("europeízo", "europeízas", "europeíza", "europeízam", "europeíze", "europeízes", "europeíze",
                   "europeízem", "europeíza", "europeíze", "europeízem", "europeízes"),
    "descafeinar": ("descafeíno", "descafeínas", "descafeína", "descafeínam", "descafeíne", "descafeínes",
                    "descafeíne", "descafeínem", "descafeína", "descafeíne", "descafeínem", "descafeínes"),
    "proibir": ("proíbo", "proíbes", "proíbe", "proíbem", "proíba", "proíbas", "proíba", "proíbam",
                "proíbe", "proíba", "proíbam", "proíbas"),
    "coibir": ("coíbo", "coíbes", "coíbe", "coíbem", "coíba", "coíbas", "coíba", "coíbam",
               "coíbe", "coíba", "coíbam", "coíbas"),
    "reunir": ("reúno", "reúnes", "reúne", "reúnem", "reúna", "reúnas", "reúna", "reúnam",
               "reúne", "reúna", "reúnam", "reúnas"),
    # the prefix keeps the accent of its base
    "desenraizar": ("desenraízo", "desenraízas", "desenraíza", "desenraízam", "desenraíze", "desenraízes",
                    "desenraíze", "desenraízem", "desenraíza", "desenraíze", "desenraízem", "desenraízes"),
    "esmiuçar": ("esmiúço", "esmiúças", "esmiúça", "esmiúçam", "esmiúce", "esmiúces", "esmiúce", "esmiúcem",
                 "esmiúça", "esmiúce", "esmiúcem", "esmiúces"),
    "reusar": ("reúso", "reúsas", "reúsa", "reúsam", "reúse", "reúses", "reúse", "reúsem",
               "reúsa", "reúse", "reúsem", "reúses"),
    "ressaudar": ("ressaúdo", "ressaúdas", "ressaúda", "ressaúdam", "ressaúde", "ressaúdes", "ressaúde",
                  "ressaúdem", "ressaúda", "ressaúde", "ressaúdem", "ressaúdes"),
}


@pytest.mark.parametrize("verb", HIATUS)
def test_a_stressed_i_or_u_in_hiatus_takes_the_accent(verb):
    forms = conjugate(verb)
    assert tuple(forms[cell] for cell in STRESSED) == tuple((form,) for form in HIATUS[verb])


@pytest.mark.parametrize("verb, cell, form", [
    ("saudar", ("pres_ind", 1, "pl"), "saudamos"), ("saudar", ("pres_ind", 2, "pl"), "saudais"),
    ("saudar", ("subj_pres", 1, "pl"), "saudemos"), ("saudar", ("imperative", 2, "pl"), "saudai"),
    ("saudar", ("pret_perf", 1, "sg"), "saudei"), ("saudar", ("pres_ind", 1, "sg"), "saúdo"),
    ("arruinar", ("pres_ind", 1, "pl"), "arruinamos"), ("arruinar", ("pret_perf", 1, "sg"), "arruinei"),
    ("faiscar", ("subj_pres", 1, "pl"), "faisquemos"), ("faiscar", ("pret_perf", 1, "sg"), "faisquei"),
    ("proibir", ("pres_ind", 1, "pl"), "proibimos"), ("reunir", ("pres_ind", 1, "pl"), "reunimos"),
    ("proibir", ("imperative", 2, "pl"), "proibi"), ("enraizar", ("pres_ind", 1, "pl"), "enraizamos"),
])
def test_a_stressed_ending_takes_no_accent(verb, cell, form):
    assert conjugate(verb)[cell] == (form,)


@pytest.mark.parametrize("verb, first_person", [
    ("pautar", "pauto"), ("causar", "causo"), ("cuidar", "cuido"), ("reinar", "reino"), ("baixar", "baixo"),
    ("treinar", "treino"), ("boiar", "boio"), ("apoiar", "apoio"), ("peneirar", "peneiro"),
    ("desunir", "desuno"), ("pairar", "pairo"),
])
def test_a_diphthong_or_a_consonant_before_the_stress_takes_no_accent(verb, first_person):
    assert conjugate(verb)[("pres_ind", 1, "sg")] == (first_person,)


def test_a_verb_that_the_sources_leave_between_a_hiatus_and_a_diphthong_is_refused():
    with pytest.raises(NoParadigm, match="do not decide between a hiatus and a diphthong"):
        conjugate("abaular")


@pytest.mark.parametrize("verb, first_person", [("louvar", "louvo"), ("enjaular", "enjaulo"),
                                                ("desenjaular", "desenjaulo")])
def test_a_verb_attested_without_the_accent_keeps_the_plain_form(verb, first_person):
    assert conjugate(verb)[("pres_ind", 1, "sg")] == (first_person,)


# Ribeiro 1885, "Grammatica Portugueza", p. 124, "11) Parir": "Pairo, pares, pare; parimos, paris; parem".
# Said Ali 1931, "Gramática Histórica", p. 149: "Em caibo e pairo patenteia-se a metathese de capio e pario".
# The present subjunctive paira derives from pairo (C&C p. 404).
PARIR = {
    "pres_ind": ("pairo", "pares", "pare", "parimos", "paris", "parem"),
    "subj_pres": ("paira", "pairas", "paira", "pairamos", "pairais", "pairam"),
}


@pytest.mark.parametrize("tense", PARIR)
def test_parir_takes_pair_in_the_cells_that_the_grammars_print(tense):
    forms = conjugate("parir")
    persons = ((1, "sg"), (2, "sg"), (3, "sg"), (1, "pl"), (2, "pl"), (3, "pl"))
    assert tuple(forms[(tense, *person)] for person in persons) == tuple((form,) for form in PARIR[tense])
    assert forms[("imperative", 2, "sg")] == ("pare",) and forms[("imperative", 3, "sg")] == ("paira",)


# AO90 Base X 7 prints both paradigms of the verbs of the type of aguar, apaniguar, apaziguar,
# apropinquar, averiguar, desaguar, enxaguar and obliquar, for both varieties.
GUAR = {
    "averiguar": ("averiguo", "averíguo", "averigue", "averígue"),
    "enxaguar": ("enxaguo", "enxáguo", "enxague", "enxágue"),
    "aguar": ("aguo", "águo", "ague", "águe"),
    "desaguar": ("desaguo", "deságuo", "desague", "deságue"),
    "apaziguar": ("apaziguo", "apazíguo", "apazigue", "apazígue"),
    "obliquar": ("obliquo", "oblíquo", "oblique", "oblíque"),
}


@pytest.mark.parametrize("variety", ["pt-PT", "pt-BR"])
@pytest.mark.parametrize("verb", GUAR)
def test_the_guar_verbs_have_the_two_paradigms_of_ao90(verb, variety):
    forms, (plain, marked, subj, subj_marked) = conjugate(verb, variety), GUAR[verb]
    assert forms[("pres_ind", 1, "sg")] == (plain, marked)
    assert forms[("pres_ind", 3, "sg")] == (plain[:-1] + "a", marked[:-1] + "a")
    assert forms[("subj_pres", 3, "sg")] == (subj, subj_marked)
    assert forms[("pres_ind", 1, "pl")] == (plain[:-1] + "amos",)
    assert forms[("subj_pres", 1, "pl")] == (subj + "mos",)
    assert forms[("pret_perf", 1, "sg")] == (plain[:-1] + "ei",)


def test_a_prefixed_guar_verb_follows_its_base():
    assert conjugate("sobreaguar")[("pres_ind", 1, "sg")] == ("sobreaguo", "sobreáguo")
    assert conjugate("desapaziguar")[("pres_ind", 1, "sg")] == ("desapaziguo", "desapazíguo")
