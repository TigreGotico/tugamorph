"""Strict-xfail gates for known lemma and segmentation defects."""
import pytest

from tugamorph import PortugueseMorphAnalyzer

A = PortugueseMorphAnalyzer()


def _gate(issue, cases):
    return pytest.mark.parametrize(
        "word,lemma",
        [pytest.param(w, l, marks=pytest.mark.xfail(
            strict=True, reason=f"TigreGotico/tugamorph#{issue}")) for w, l in cases],
    )


def _cases(cases):
    return pytest.mark.parametrize("word,lemma", cases)


@_cases([("fá-lo-ia", "fazer"), ("comprá-lo", "comprar"), ("vendê-la", "vender"),
         ("parti-los", "partir"), ("fê-lo", "fazer"), ("fi-lo", "fazer"), ("di-lo", "dizer"),
         ("encontramo-nos", "encontrar"), ("lavamo-nos", "lavar"), ("sentamo-nos", "sentar"),
         ("dir-lhe-ei", "dizer"), ("far-se-á", "fazer"), ("comprá-lo-ia", "comprar"),
         ("vendê-lo-emos", "vender"), ("dir-se-ia", "dizer"), ("disse-lhe", "dizer"),
         ("trá-lo", "trazer"), ("trá-los", "trazer"), ("levá-la", "levar"), ("lavá-los", "lavar"),
         ("dá-lo-ei", "dar"), ("vê-lo", "ver"), ("tê-lo", "ter"), ("dar-te-ei", "dar"),
         ("ver-nos-emos", "ver")])
def test_clitic_host_lemma(word, lemma):
    assert A.analyze(word).lemma_guess == lemma


@_gate(13, [("dá-mo", "dar"), ("pô-lo", "pôr"),
            ("amá-lo", "amar"), ("amá-lo-ás", "amar"),
            ("tra-lo", "trazer"),
            ("dá-ma", "dar"), ("deu-mo", "dar"), ("disse-lho", "dizer")])
def test_clitic_host_lemma_pending(word, lemma):
    assert A.analyze(word).lemma_guess == lemma


@pytest.mark.parametrize("word,lemma,is_verbal", [
    ("guarda-chuva", None, False), ("segunda-feira", None, False), ("bem-vindo", None, False),
    ("ex-marido", None, True)])
def test_hyphenated_non_verb_reading_unchanged(word, lemma, is_verbal):
    r = A.analyze(word)
    assert (r.lemma_guess, r.verbal is not None) == (lemma, is_verbal)


@pytest.mark.parametrize("word,lemma", [
    ("vai-se", "ir"), ("vai-nos", "ir"), ("vai-lhe", "ir"), ("foi-se", "ser/ir"),
    ("foi-lhe", "ser/ir"), ("fui-me", "ser/ir"), ("vi-o", "ver"), ("comi-o", "comer"),
    ("bebi-a", "beber"), ("vendi-a", "vender"), ("corri-o", "correr"), ("dei-lhe", "dar"),
    ("levei-a", "levar"), ("comprei-o", None), ("vá-se", None), ("pá-lo", None),
    ("qui-los", "quer"), ("Paraná-se", None),
    ("chá-lo", None), ("sofá-la", None), ("maracujá-lo", None), ("robô-lo", None),
    ("metrô-lo", None), ("crochê-lo", None), ("táxi-lo", None), ("javali-lo", None)])
def test_clitic_form_keeps_its_current_lemma(word, lemma):
    assert A.analyze(word).lemma_guess == lemma


@pytest.mark.parametrize("word,segmentation", [("vá-se", "[se]-[vá]"), ("pá-lo", "[lo]-[pá]")])
def test_unrestorable_clitic_host_keeps_its_segmentation(word, segmentation):
    assert A.analyze(word).segmentation_str() == segmentation


@_cases([("terei", "ter"),
         ("teria", "ter"), ("porei", "pôr"), ("seria", "ser"),
         ("venderia", "vender"), ("haverá", "haver"), ("terão", "ter"),
         ("será", "ser"), ("poria", "pôr"), ("poríamos", "pôr")])
def test_future_conditional_lemma(word, lemma):
    assert A.analyze(word).lemma_guess == lemma


@_cases([("vendia", "vender"), ("partia", "partir"),
         ("bebíamos", "beber"), ("sentiam", "sentir")])
def test_imperfect_lemma_needs_verb_tag(word, lemma):
    assert A.analyze(word, pos_tag="VERB").lemma_guess == lemma
    assert A.analyze(word, pos_tag="AUX").lemma_guess == lemma
    assert A.analyze(word).lemma_guess is None


@_cases([("dizia", "dizer"), ("havia", "haver"), ("fazia", "fazer")])
def test_imperfect_of_a_table_verb_needs_no_tag(word, lemma):
    assert A.analyze(word).lemma_guess == lemma


@pytest.mark.parametrize("tag", [None, "NOUN"])
@pytest.mark.parametrize("word", [
    "garantia", "garantias", "media", "mania", "elegia", "vigia", "polia",
    "comedia"])
def test_ia_nouns_get_no_verb_lemma(word, tag):
    singular = "garantia" if word == "garantias" else word  # a noun lemma, never a verb
    expected = singular if tag == "NOUN" or word == "garantias" else None
    assert A.analyze(word, pos_tag=tag).lemma_guess == expected


@pytest.mark.parametrize("word", [
    pytest.param("casas", marks=pytest.mark.xfail(
        strict=True, reason="TigreGotico/tugamorph#15: casar is a listed verb, and a noun-like "
                            "-as drops sabes, falas and deves on PPrincipe")),
    "animais", "papéis", "padaria", "livraria"])
def test_noun_has_no_verbal_reading(word):
    r = A.analyze(word)
    assert r.verbal is None or r.verbal.tense_mood == "none"


def test_realmente_has_no_re_prefix():
    r = A.analyze("realmente")
    assert not r.prefixes
    assert "[re]" not in r.segmentation_str()


@_cases([("prever", "prever"), ("supor", "supor"), ("vir", "vir"),
         ("rever", "rever"), ("reler", "reler"), ("compor", "compor"),
         ("propor", "propor"), ("impor", "impor")])
def test_own_infinitive_lemma(word, lemma):
    assert A.analyze(word).lemma_guess == lemma


@pytest.mark.parametrize("word,lemma,seg", [
    ("refazer", "refazer", "[re]-[faz]-[er]"),
    ("desfazer", "desfazer", "[des]-[faz]-[er]"),
    ("prefixo", None, "[pre]-[fixo]"),
    ("felizmente", "felizmente", "[feliz]-[mente]"),
    ("rapidamente", "rapidamente", "[rapida]-[mente]"),
    ("ver", "ver", "[ver]"),
    ("vimos", "ver/vir", "[vimos]"),
    ("viu", "ver", "[viu]"),
    ("pôr", "pôr", "[pôr]"),
    ("tinha", "ter", "[tinha]"),
    ("garantia", None, "[garant]-[ia]"),
    ("realmente", "realmente", "[real]-[mente]"),
])
def test_prefix_stripper_controls(word, lemma, seg):
    r = A.analyze(word)
    assert (r.lemma_guess, r.segmentation_str()) == (lemma, seg)


@_cases([("vinha", "vir"), ("vindo", "vir"), ("virei", "vir"),
         ("virá", "vir"), ("viria", "vir"), ("vinham", "vir"),
         ("viremos", "vir")])
def test_vir_forms_lemma(word, lemma):
    assert A.analyze(word).lemma_guess == lemma


@pytest.mark.parametrize("word", [
    "vida", "soma", "dia", "tia", "sério", "terreno", "vinho",
    "vindima", "vírus"])
def test_lookalike_words_get_no_verb_lemma(word):
    assert A.analyze(word).lemma_guess is None


def test_porem_is_a_conjunction_with_its_own_lemma():
    assert A.analyze("porém").lemma_guess == "porém"


def test_via_stays_ver():
    assert A.analyze("via").lemma_guess == "ver"


def test_prefix_before_doubled_rr_ss_is_kept():
    # Under the 1990 Agreement, r/s after a vowel-final prefix doubles (antissocial, ultrassom).
    from tugamorph import PortugueseMorphAnalyzer
    a = PortugueseMorphAnalyzer()
    assert a.analyze('antissocial').segmentation_str().startswith('[anti]-[ssoci]')
    assert a.analyze('ultrassom').segmentation_str().startswith('[ultra]-')
    assert a.analyze('contrarregra').segmentation_str().startswith('[contra]-')


@pytest.mark.parametrize("word,lemma", [
    ("antissocial", "social"), ("ultrassom", "som"), ("contrarregra", "regra"),
    ("antirracismo", "racismo"), ("contrarrevolução", "revolução")])
def test_prefix_before_doubled_letter_lemma_is_the_base_word(word, lemma):
    assert A.analyze(word).lemma_guess == lemma


@pytest.mark.parametrize("word", [
    "antissocial", "ultrassom", "contrarregra", "antirracismo", "contrarrevolução",
    "arroz", "assar", "carro", "massa", "passo", "correr", "reler", "refazer",
    "ressaca", "ressurgir", "prever", "realmente", "desfazer"])
def test_segments_join_to_the_word(word):
    assert "".join(m.form for m in A.analyze(word).morphemes) == word


@pytest.mark.parametrize("word", [
    "pressão", "pressa", "impressão", "expressão", "expresso", "impressora",
    "endosso", "repressão", "compressão"])
def test_false_prefix_before_doubled_letter_gets_no_base_lemma(word):
    assert A.analyze(word).lemma_guess is None


@pytest.mark.parametrize("word,lemma", [("minissaia", "saia"), ("infrassom", "som")])
def test_doubling_prefix_lemma(word, lemma):
    assert A.analyze(word).lemma_guess == lemma


# A stem + e form of a listed -er or -ir verb whose -ar twin is also listed reads as the
# present of the more frequent lemma. Counts are from data/lemma_frequency.tsv (Linguateca
# AC/DC, totalpt): viver 85924 and vivar absent; vender 35520 and vendar 249; sentir 62601 and
# sentar 12620; chover 3445 and chovar absent.
@_cases([("vive", "viver"), ("vende", "vender"), ("sente", "sentir"), ("atende", "atender"),
         ("cobre", "cobrir"), ("chove", "chover"), ("une", "unir"),
         ("rende", "render"), ("prende", "prender"), ("mente", "mentir"),
         ("comete", "cometer"), ("imprime", "imprimir"), ("age", "agir")])
def test_present_indicative_lemma_with_verb_tag(word, lemma):
    assert A.analyze(word, pos_tag="VERB").lemma_guess == lemma


# The more frequent -ar verb keeps its subjunctive: provar 22227 against prover 1779.
@_cases([("prove", "provar"), ("fale", "falar"), ("ame", "amar"), ("tente", "tentar")])
def test_frequent_ar_verb_keeps_its_subjunctive(word, lemma):
    assert A.analyze(word, pos_tag="VERB").lemma_guess == lemma


@_gate(59, [("foge", "fugir")])
def test_present_with_a_vowel_change_of_the_stem(word, lemma):
    assert A.analyze(word, pos_tag="VERB").lemma_guess == lemma


def test_frequency_counts_decide_the_tie():
    from tugamorph._verbs import LEMMA_FREQUENCY
    assert (LEMMA_FREQUENCY["viver"], LEMMA_FREQUENCY.get("vivar", 0)) == (85924, 0)
    assert (LEMMA_FREQUENCY["sentir"], LEMMA_FREQUENCY["sentar"]) == (62601, 12620)
    assert (LEMMA_FREQUENCY["provar"], LEMMA_FREQUENCY["prover"]) == (22227, 1779)


@_cases([("existe", "existir"), ("cria", "criar")])
def test_longest_ending_does_not_leave_a_bare_stem(word, lemma):
    assert A.analyze(word, pos_tag="VERB").lemma_guess == lemma


def test_existe_is_third_person():
    assert A.analyze("existe", pos_tag="VERB").verbal.person == 3


@_gate(59, [("detectou", "detectar"), ("injectada", "injectar"), ("datam", "datar"),
            ("mares", None)])
def test_verb_only_infinitive_list(word, lemma):
    assert A.analyze(word, pos_tag="VERB").lemma_guess == lemma


@pytest.mark.parametrize("word", ["sida", "sidos", "estada", "podida"])
def test_participle_of_ser_estar_poder_does_not_agree(word):
    assert A.analyze(word, pos_tag="VERB").lemma_guess is None


def test_untagged_houve_is_third_person():
    assert A.analyze("houve").verbal.person == 3


@pytest.mark.parametrize("word,number", [("dado", "msg"), ("vistas", "fpl"), ("falado", "msg")])
def test_table_participle_reads_as_participle(word, number):
    verbal = A.analyze(word, pos_tag="VERB").verbal
    assert (verbal.is_past_participle, verbal.number) == (True, number)
# A regular form that is the 1st and the 3rd person singular of one tense reads as the
# 3rd person, as the forms of the paradigm table do (tinha, tivesse, teria).
@pytest.mark.parametrize("word,tense", [
    ("falava", "imperf"), ("comia", "imperf"), ("partia", "imperf"),
    ("falasse", "subj_imperf"), ("comesse", "subj_imperf"), ("partisse", "subj_imperf"),
    ("falaria", "conditional"), ("comeria", "conditional"), ("partiria", "conditional"),
    ("fale", "subj_pres"), ("coma", "subj_pres"), ("parta", "subj_pres"),
    ("falara", "pret_mqp"), ("comera", "pret_mqp"), ("partira", "pret_mqp"),
    ("coube", "pret_perf"), ("coubesse", "subj_imperf")])
def test_shared_first_and_third_singular_is_third_person(word, tense):
    verbal = A.analyze(word, pos_tag="VERB").verbal
    assert (verbal.tense_mood, verbal.person, verbal.number) == (tense, 3, "sg")


@pytest.mark.parametrize("word,reading", [
    ("falastes", ("falar", "pret_perf", 2, "pl")), ("comestes", ("comer", "pret_perf", 2, "pl")),
    ("partistes", ("partir", "pret_perf", 2, "pl")), ("falaste", ("falar", "pret_perf", 2, "sg")),
    ("falais", ("falar", "pres_ind", 2, "pl")), ("comeis", ("comer", "pres_ind", 2, "pl")),
    ("partis", ("partir", "pres_ind", 2, "pl")), ("vestes", ("vestir", "pres_ind", 2, "sg")),
    ("prestes", ("prestar", "subj_pres", 2, "sg")), ("restes", ("restar", "subj_pres", 2, "sg"))])
def test_second_person_plural_preterite(word, reading):
    result = A.analyze(word, pos_tag="VERB")
    verbal = result.verbal
    assert (result.lemma_guess, verbal.tense_mood, verbal.person, verbal.number) == reading


@pytest.mark.parametrize("word,tag,lemma", [
    ("vestes", "NOUN", "veste"), ("estes", None, "este"), ("prestes", None, None)])
def test_words_in_estes_that_are_no_preterite(word, tag, lemma):
    assert A.analyze(word, pos_tag=tag).lemma_guess == lemma


@pytest.mark.parametrize("word,number", [
    ("visto", "msg"), ("vista", "fsg"), ("vistos", "mpl"), ("vistas", "fpl")])
def test_untagged_participle_of_ver(word, number):
    result = A.analyze(word)
    verbal = result.verbal
    assert (result.lemma_guess, verbal.tense_mood, verbal.is_past_participle, verbal.number) == (
        "ver", "participle", True, number)
