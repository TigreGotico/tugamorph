"""Derivation from data/derivation.json.

Each table row is (base, suffix, derived form). The gold forms come from the examples in the
saved sources named per table (Pezatti 1989 and 1990, Rio-Torto 1998, Priberam DLPO, Antunes
2017, Ciberduvidas, Acordo Ortografico 1990 Base XI, Pereira 2009). A row marked `dict` is a
word of the Portuguese dictionary that the saved sources do not quote.
"""
import json
from pathlib import Path

import pytest

from tugamorph import AnalysisConfig, PortugueseMorphAnalyzer, SuffixCategory, derive, gentilic, toponym
from tugamorph._derivation import VARIANTS

DATA = json.loads((Path(__file__).parents[1] / "tugamorph" / "data" / "derivation.json").read_text(encoding="utf8"))

DERIVATIONS = [
    # -oso: Pezatti 1989, p. 104-106
    ("ambição", "oso", "ambicioso"), ("infecção", "oso", "infeccioso"), ("superstição", "oso", "supersticioso"),
    ("conceito", "oso", "conceituoso"), ("espírito", "oso", "espirituoso"), ("monstro", "oso", "monstruoso"),
    ("alga", "oso", "algoso"),
    # -ento: Pezatti 1989, p. 108
    ("gordura", "ento", "gordurento"), ("grude", "ento", "grudento"), ("luar", "ento", "luarento"),
    ("penugem", "ento", "penugento"), ("rabugem", "ento", "rabugento"), ("ferrugem", "ento", "ferrugento"),  # dict
    # -udo: Pezatti 1989, p. 109-110
    ("barba", "udo", "barbudo"), ("bigode", "udo", "bigodudo"), ("beiço", "udo", "beiçudo"),
    ("colhão", "udo", "colhudo"), ("bojo", "udo", "bojudo"), ("bico", "udo", "bicudo"),
    ("corpo", "udo", "corpudo"), ("braço", "udo", "braçudo"), ("sorte", "udo", "sortudo"),
    # -ável, -ível: Abralin; Rio-Torto 1998, p. 28
    ("alugar", "ável", "alugável"), ("dizer", "ável", "dizível"), ("adorar", "ável", "adorável"),
    ("evitar", "ável", "evitável"), ("amar", "ável", "amável"), ("beber", "ável", "bebível"),  # last 2: dict
    # -eiro, adjective: Rio-Torto 1998, p. 27
    ("hotel", "eiro", "hoteleiro"), ("cerveja", "eiro", "cervejeiro"), ("ordem", "eiro", "ordeiro"),
    ("festa", "eiro", "festeiro"), ("praia", "eiro", "praieiro"),  # dict
    # -eiro, agent: Arean-Garcia 2011 (all dict)
    ("sapato", "eiro", "sapateiro"), ("pastel", "eiro", "pasteleiro"), ("livro", "eiro", "livreiro"),
    ("cozinha", "eiro", "cozinheiro"), ("vaca", "eiro", "vaqueiro"), ("carta", "eiro", "carteiro"),
    # -esco: Rio-Torto 1998, p. 27
    ("gigante", "esco", "gigantesco"), ("Dante", "esco", "dantesco"), ("frade", "esco", "fradesco"),
    ("símio", "esco", "simiesco"), ("burla", "esco", "burlesco"), ("carnaval", "esco", "carnavalesco"),  # last 2: dict
    # -ino: Rio-Torto 1998, p. 27; Priberam vieirino
    ("cristal", "ino", "cristalino"), ("Vieira", "ino", "vieirino"), ("Alpes", "ino", "alpino"),  # dict
    # -ico: Priberam, Acordo Base XI 3
    ("átomo", "ico", "atómico"), ("símbolo", "ico", "simbólico"), ("granito", "ico", "granítico"),
    ("método", "ico", "metódico"), ("medusa", "ico", "medúsico"), ("cena", "ico", "cénico"),
    ("academia", "ico", "académico"), ("anatomia", "ico", "anatómico"), ("economia", "ico", "económico"),
    # -al: Rio-Torto 1998, p. 27
    ("comércio", "al", "comercial"), ("indústria", "al", "industrial"), ("cultura", "al", "cultural"),
    ("sócio", "al", "social"), ("pessoa", "al", "pessoal"), ("centro", "al", "central"),  # dict
    # -iano, -ano, -eano: Ciberduvidas 10950, 1028, 18625; Priberam
    ("Kant", "iano", "kantiano"), ("Kepler", "iano", "kepleriano"), ("Queirós", "iano", "queirosiano"),
    ("Shakespeare", "iano", "shakespeareano"), ("Machado", "iano", "machadiano"),
    ("Hamilton", "iano", "hamiltoniano"), ("Pessoa", "iano", "pessoano"), ("Marx", "iano", "marxiano"),
    # -ista, -ismo: Priberam, Areán-García 2011
    ("Marx", "ista", "marxista"), ("Sebastião", "ista", "sebastianista"), ("jornal", "ista", "jornalista"),
    ("liberal", "ista", "liberalista"), ("sul", "ista", "sulista"), ("Buda", "ista", "budista"),
    ("carta", "ista", "cartista"), ("Porto", "ista", "portista"),
    ("Marx", "ismo", "marxismo"), ("Sebastião", "ismo", "sebastianismo"), ("Salazar", "ismo", "salazarismo"),
    ("Pombal", "ismo", "pombalismo"), ("liberal", "ismo", "liberalismo"), ("álcool", "ismo", "alcoolismo"),
    ("humano", "ismo", "humanismo"),
    # -dor: Rio-Torto 1998, p. 26; Abralin armador
    ("armar", "dor", "armador"), ("jogar", "dor", "jogador"), ("vender", "dor", "vendedor"),
    ("correr", "dor", "corredor"), ("servir", "dor", "servidor"), ("lavar", "dor", "lavador"),
    # -ice: Pezatti 1990, p. 167
    ("doido", "ice", "doidice"), ("burro", "ice", "burrice"), ("criança", "ice", "criancice"),
    ("tolo", "ice", "tolice"), ("velho", "ice", "velhice"), ("maluco", "ice", "maluquice"),
    ("meigo", "ice", "meiguice"),
    # -agem, nominal base: Pezatti 1990, p. 163-164
    ("folha", "agem", "folhagem"), ("vilão", "agem", "vilanagem"), ("frio", "agem", "friagem"),
    ("vadio", "agem", "vadiagem"), ("malandro", "agem", "malandragem"), ("ferro", "agem", "ferragem"),
    ("camarada", "agem", "camaradagem"), ("vagabundo", "agem", "vagabundagem"),
    # -agem, verbal base
    ("lavar", "agem", "lavagem"), ("molhar", "agem", "molhagem"), ("abordar", "agem", "abordagem"),
    ("montar", "agem", "montagem"), ("adubar", "agem", "adubagem"), ("cilindrar", "agem", "cilindragem"),
    ("tatuar", "agem", "tatuagem"),
    # -ada, -aria: Rio-Torto 1998, p. 28; Caetano
    ("pássaro", "ada", "passarada"), ("abril", "ada", "abrilada"), ("faca", "ada", "facada"),
    ("pedra", "ada", "pedrada"), ("colher", "ada", "colherada"), ("cabeça", "ada", "cabeçada"),
    ("livro", "aria", "livraria"), ("pastel", "aria", "pastelaria"), ("sapato", "aria", "sapataria"),
    ("peixe", "aria", "peixaria"), ("papel", "aria", "papelaria"),
    # verbs: Puc-Rio; Pereira 2009; Lemle 2002; Rio-Torto 1998
    ("adubo", "ar", "adubar"), ("alegre", "ar", "alegrar"), ("árbitro", "ar", "arbitrar"),
    ("gelo", "ar", "gelar"), ("culpa", "ar", "culpar"), ("limite", "ar", "limitar"),
    ("grade", "ear", "gradear"), ("lote", "ear", "lotear"), ("branco", "ear", "branquear"),
    ("claro", "ear", "clarear"), ("falso", "ear", "falsear"), ("golo", "ear", "golear"),
    ("mártir", "izar", "martirizar"), ("ameno", "izar", "amenizar"), ("frágil", "izar", "fragilizar"),
    ("atual", "izar", "atualizar"), ("banal", "izar", "banalizar"), ("monitor", "izar", "monitorizar"),
    ("claro", "ificar", "clarificar"), ("dano", "ificar", "danificar"), ("digno", "ificar", "dignificar"),
    ("justo", "ificar", "justificar"), ("puro", "ificar", "purificar"), ("santo", "ificar", "santificar"),
]


@pytest.mark.parametrize("base,suffix,expected", DERIVATIONS)
def test_derive_gives_the_attested_form_first(base, suffix, expected):
    assert derive(base, suffix)[0].form == expected


GENTILICS = [
    ("Penedo", None, "penedense"), ("Jundiaí", None, "jundiaiense"), ("Ibaté", None, "ibateense"),
    ("Uberlândia", None, "uberlandense"), ("Dublin", None, "dublinense"), ("Jurebónia", None, "jurebonense"),
    ("Piracicaba", "ano", "piracicabano"), ("Mombaça", "ano", "mombaçano"), ("Atibaia", "ano", "atibaiano"),
    ("Poconé", "ano", "poconeano"), ("Morungaba", "ano", "morungabano"), ("Peru", "ano", "peruano"),
    ("Anápolis", "ino", "anapolino"),
    ("Dijon", "ês", "dijonês"), ("Marselha", "ês", "marselhês"), ("Pontevedra", "ês", "pontevedrês"),
    ("Milão", "ês", "milanês"), ("Paquistão", "ês", "paquistanês"), ("Barcelona", "ês", "barcelonês"),
    ("Israel", "ita", "israelita"), ("Vietname", "ita", "vietnamita"), ("Iémen", "ita", "iemenita"),
    ("Moab", "ita", "moabita"), ("Sodoma", "ita", "sodomita"), ("Carmelo", "ita", "carmelita"),
    ("Brasil", "eiro", "brasileiro"), ("Campinas", "eiro", "campineiro"), ("Minas", "eiro", "mineiro"),
    ("Alemanha", "ão", "alemão"), ("Bretanha", "ão", "bretão"), ("Beira", "ão", "beirão"),
    ("Cairo", "ota", "cairota"),
]


@pytest.mark.parametrize("place,suffix,expected", GENTILICS)
def test_gentilic(place, suffix, expected):
    assert gentilic(place, suffix)[0].form == expected


TOPONYMS = [
    ("Fin", "lândia", "Finlândia"), ("Tai", "lândia", "Tailândia"), ("Zé", "lândia", "Zelândia"),
    ("Suazi", "lândia", "Suazilândia"), ("Uber", "lândia", "Uberlândia"), ("Ir", "lândia", "Irlândia"),
    ("Lusitano", "ia", "Lusitânia"), ("Hispano", "ia", "Hispânia"), ("Russo", "ia", "Rússia"),
    ("Greco", "ia", "Grécia"), ("Sueco", "ia", "Suécia"),
    ("Paqui", "stão", "Paquistão"), ("Afegani", "stão", "Afeganistão"), ("Cazaqui", "stão", "Cazaquistão"),
    ("Uzbequi", "stão", "Uzbequistão"), ("Quirgui", "stão", "Quirguistão"), ("Tajiqui", "stão", "Tajiquistão"),
    ("Petro", "ópolis", "Petrópolis"), ("Floriano", "ópolis", "Florianópolis"), ("Teresa", "ópolis", "Teresópolis"),
    ("Indiana", "ópolis", "Indianópolis"), ("Helio", "ópolis", "Heliópolis"),
]


@pytest.mark.parametrize("base,former,expected", TOPONYMS)
def test_toponym(base, former, expected):
    assert toponym(base, former)[0].form == expected


# c and g before e or i take qu and gu (issue 43). Braguista is a shape check only: it is not a word.
FRONT_VOWEL_ALTERNATION = [
    ("foco", "ista", "foquista"), ("Braga", "ista", "braguista"), ("Franco", "ista", "franquista"),
    ("amigo", "ismo", "amiguismo"), ("banco", "eiro", "banqueiro"), ("barco", "eiro", "barqueiro"),
]


@pytest.mark.parametrize("base,suffix,expected", FRONT_VOWEL_ALTERNATION)
def test_c_and_g_before_a_front_vowel_take_qu_and_gu(base, suffix, expected):
    assert derive(base, suffix)[0].form == expected


# A base in -que or -gue drops the u before a or o or u (issue 47): moçambicano, tocar.
BACK_VOWEL_ALTERNATION = [
    ("toque", "ar", "tocar"),
]


@pytest.mark.parametrize("base,suffix,expected", BACK_VOWEL_ALTERNATION)
def test_qu_and_gu_before_a_back_vowel_take_c_and_g(base, suffix, expected):
    assert derive(base, suffix)[0].form == expected


def test_mocambique_gentilic_in_ano_takes_c():
    assert gentilic("Moçambique", "ano")[0].form == "moçambicano"


# A cut -cos, -cas, -gos or -gas base takes qu or gu before e or i (issue 47): marroquino.
def test_c_of_a_cut_cos_base_takes_qu_before_i():
    assert derive("Marrocos", "ino")[0].form == "marroquino"


@pytest.mark.xfail(strict=True, reason="TigreGotico/tugamorph#59: -ista keeps the final -os, so no cut stem ends in c")
def test_marcos_ista_takes_qu():
    assert derive("Marcos", "ista")[0].form == "marquista"


# Forms that must not change with the -que, -gue and -cos alternations (checked against origin/dev).
ALTERNATION_GUARDS = [
    ("foco", "oso", "focoso"), ("fogo", "oso", "fogoso"), ("doce", "eiro", "doceiro"),
    ("Jurebes", "oso", "jureboso"), ("Jurebes", "eiro", "jurebeiro"), ("Jurebes", "ico", "jurébico"),
    ("Jurebes", "iano", "jurebesiano"), ("jurebe", "ar", "jurebar"),
]


@pytest.mark.parametrize("base,suffix,expected", ALTERNATION_GUARDS)
def test_alternation_guards_are_unchanged(base, suffix, expected):
    assert derive(base, suffix)[0].form == expected


def test_frances_and_grecia_are_unchanged():
    assert gentilic("França", "ês")[0].form == "francês"
    assert toponym("Greco", "ia")[0].form == "Grécia"


def test_toponym_of_a_base_that_already_ends_in_the_former_gives_nothing():
    assert toponym("Turquia", "ia") == []


# Acordo Ortografico 1990, Base XI 3: pt-PT acute, pt-BR circumflex before m and n.
SPELLING_PAIRS = [
    ("Amaz", "ónia", "Amazónia", "Amazônia"), ("Maced", "ónia", "Macedónia", "Macedônia"),
    ("Babil", "ónia", "Babilónia", "Babilônia"), ("Caled", "ónia", "Caledónia", "Caledônia"),
    ("Jurebes", "ónia", "Jurebónia", "Jurebônia"),
]


@pytest.mark.parametrize("base,former,european,brazilian", SPELLING_PAIRS)
def test_spelling_alternation_onia(base, former, european, brazilian):
    assert toponym(base, former, "pt-PT")[0].form == european
    assert toponym(base, former, "pt-BR")[0].form == brazilian


@pytest.mark.parametrize("base,european,brazilian", [
    ("cena", "cénico", "cênico"), ("academia", "académico", "acadêmico"), ("anatomia", "anatómico", "anatômico"),
    ("átomo", "atómico", "atômico"), ("símbolo", "simbólico", "simbólico"),
])
def test_ico_follows_the_variety(base, european, brazilian):
    assert derive(base, "ico", variant="pt-PT")[0].form == european
    assert derive(base, "ico", variant="pt-BR")[0].form == brazilian


class TestOwnerExamples:
    """Forms of the invented name Jurebes; the rule `drop_final_unstressed_vowel_and_s` rests on an owner ruling."""

    def test_eiro_cut_first_then_kept(self):
        assert [d.form for d in derive("Jurebes", "eiro") if d.pos == "ADJ"] == ["jurebeiro", "jurebeseiro"]

    def test_each_form_and_pos_comes_once_and_readings_stay_together(self):
        found = [(d.form, d.pos) for d in derive("Jurebes", "eiro")]
        assert found == [("jurebeiro", "ADJ"), ("jurebeiro", "NOUN"),
                         ("jurebeseiro", "ADJ"), ("jurebeseiro", "NOUN")]
        assert len(found) == len(set(found))

    def test_result_pos_keeps_one_pos(self):
        assert [d.form for d in derive("Jurebes", "eiro", result_pos="NOUN")] == ["jurebeiro", "jurebeseiro"]
        assert {d.pos for d in derive("Jurebes", result_pos="VERB")} == {"VERB"}

    def test_oso(self):
        assert derive("Jurebes", "oso")[0].form == "jureboso"

    def test_ico_takes_the_accent(self):
        assert derive("Jurebes", "ico")[0].form == "jurébico"

    def test_itico_is_attested_only_and_works_when_named(self):
        assert derive("Jurebes", "ítico")[0].form == "jurebítico"
        assert derive("Jurebes", "ítico")[0].attested_only
        assert "jurebítico" not in [d.form for d in derive("Jurebes")]

    def test_dor_needs_a_verb(self):
        assert derive("Jurebes", "dor") == []
        assert derive("jurebar", "dor")[0].form == "jurebador"

    def test_ar_converts_the_name(self):
        assert derive("Jurebes", "ar")[0].form == "jurebar"

    def test_iano_keeps_the_final_s(self):
        assert [d.form for d in derive("Jurebes", "iano")] == ["jurebesiano"]

    def test_gentilic(self):
        assert gentilic("Jurebónia")[0].form == "jurebonense"
        assert gentilic("Jurebônia", variant="pt-BR")[0].form == "jurebonense"

    def test_toponym_follows_the_variety(self):
        assert toponym("Jurebes", "ónia")[0].form == "Jurebónia"
        assert toponym("Jurebes", "ónia", variant="pt-BR")[0].form == "Jurebônia"

    def test_default_list_is_every_productive_suffix_of_a_name(self):
        suffixes = {d.suffix for d in derive("Jurebes")}
        assert {"oso", "eiro", "ico", "iano", "ista", "ismo", "ar", "izar"} <= suffixes
        assert not {"ítico", "ático", "ónia"} & suffixes


class TestJoins:
    def test_cedilla_becomes_c_before_e(self):
        assert gentilic("França", "ês")[0].form == "francês"
        assert gentilic("França")[0].form == "francense"

    def test_no_doubled_s_at_a_suffix_that_starts_with_s(self):
        assert toponym("Jurebes", "stão")[0].form == "Jurebestão"

    def test_stem_vowel_equal_to_the_suffix_vowel_gives_nothing(self):
        assert derive("pó", "oso") == []

    def test_a_base_that_ends_in_the_suffix_gives_nothing(self):
        assert derive("mágica", "ico") == []
        assert derive("mágico", "ico") == []

    def test_a_vowel_final_word_gets_no_untrimmed_second_form(self):
        assert [d.form for d in gentilic("Alemanha", "ão")] == ["alemão"]
        assert [d.form for d in derive("folha", "agem")] == ["folhagem"]

    def test_the_double_vowel_of_an_attested_gentilic_stays(self):
        assert gentilic("Ibaté")[0].form == "ibateense"


class TestResultFields:
    def test_every_field_is_filled(self):
        d = derive("Jurebes", "oso")[0]
        assert (d.base, d.suffix, d.pos, d.rule, d.kind) == (
            "Jurebes", "oso", "ADJ", "drop_final_unstressed_vowel_and_s", "derivation")
        assert d.gloss and "Pezatti" in d.source

    def test_the_second_form_comes_from_the_competing_rule(self):
        assert [(d.form, d.rule) for d in derive("Jurebes", "oso")] == [
            ("jureboso", "drop_final_unstressed_vowel_and_s"), ("jurebesoso", "keep_final_consonant")]

    def test_unknown_variety_is_an_error(self):
        with pytest.raises(ValueError):
            derive("Jurebes", "oso", variant="pt-AO")


class TestExceptions:
    """Attested forms that the rules do not give. They are data, and the rules must not produce them."""

    @pytest.mark.parametrize("base,suffix,form,kind", [
        ("Camões", "iano", "camoniano", "derivation"), ("sono", "ento", "sonolento", "derivation"),
        ("pau", "ada", "paulada", "derivation"), ("Baudelaire", "iano", "baudelairiano", "derivation"),
        ("Afeganistão", "ão", "afegão", "gentilic"), ("Catalunha", "ão", "catalão", "gentilic"),
        ("Turco", "ia", "Turquia", "toponym"),
    ])
    def test_derive_returns_the_attested_form_alone_and_marks_it(self, base, suffix, kind, form):
        function = {"derivation": derive, "gentilic": gentilic, "toponym": toponym}[kind]
        found = function(base, suffix)
        assert [(d.form, d.attested, d.rule) for d in found] == [(form, True, "exception")]

    def test_a_regular_form_of_another_suffix_stays(self):
        assert derive("Camões", "ista")[0].attested is False

    @pytest.mark.parametrize("base,form", [
        ("Camões", "camoniano"), ("sono", "sonolento"), ("pau", "paulada"), ("Baudelaire", "baudelairiano"),
        ("Afeganistão", "afegão"), ("Catalunha", "catalão"), ("Turco", "turquia"),
    ])
    def test_analysis_reads_them_with_the_base(self, base, form):
        analyzer = PortugueseMorphAnalyzer(AnalysisConfig(known_bases=(base,)))
        assert analyzer.analyze(form).base == base


class TestAnalysis:
    def analyzer(self, *bases):
        return PortugueseMorphAnalyzer(AnalysisConfig(known_bases=bases))

    def test_jureboso_reads_as_base_plus_oso(self):
        r = self.analyzer("Jurebes").analyze("jureboso")
        assert r.base == "Jurebes"
        assert r.derivation.suffix == "oso" and r.derivation.pos == "ADJ"
        assert r.suffix == ("oso", SuffixCategory.ADJECTIVE)
        assert r.root == "jureb"
        assert r.pos_tag == "ADJ"

    def test_lemma_is_the_derived_word(self):
        assert self.analyzer("Jurebes").analyze("jureboso").lemma_guess == "jureboso"

    def test_a_trusted_tag_is_kept(self):
        assert self.analyzer("Jurebes").analyze("jureboso", pos_tag="NOUN").pos_tag == "NOUN"

    def test_the_verb_form_of_a_name(self):
        r = self.analyzer("Jurebes").analyze("jurebar")
        assert (r.base, r.derivation.suffix, r.derivation.pos) == ("Jurebes", "ar", "VERB")

    def test_a_derived_noun_of_a_known_verb(self):
        assert self.analyzer("jurebar").analyze("jurebador").base == "jurebar"

    def test_both_varieties_are_read(self):
        analyzer = self.analyzer("Jurebes")
        assert analyzer.analyze("jurébico").base == "Jurebes"
        assert analyzer.analyze("Jurebónia").derivation.suffix == "ónia"
        assert analyzer.analyze("Jurebônia").derivation.suffix == "ónia"

    def test_attested_only_suffix_is_flagged(self):
        d = self.analyzer("Jurebes").analyze("jurebítico").derivation
        assert d.suffix == "ítico" and d.attested_only

    def test_a_word_of_no_known_base_has_no_derivation(self):
        r = self.analyzer("Jurebes").analyze("jureboso")
        assert self.analyzer().analyze("jureboso").derivation is None
        assert r.derivation is not None

    ORDINARY = ("raposo coragem formoso selvagem vantagem dinheiro primeiro cadeira madeira viagem imagem "
                "mensagem doutor amor calor flor maior esposo repouso caso vaso portento sebento tropismo "
                "planificar rebatizar arianismo famoso lavagem pintor cantor mulher dor cor mar lugar "
                "aldeia gelado garagem passagem carro sol").split()

    def test_ordinary_words_have_no_derivation_without_known_bases(self):
        analyzer = PortugueseMorphAnalyzer()
        assert len(self.ORDINARY) >= 40
        assert [w for w in self.ORDINARY if analyzer.analyze(w).derivation is not None] == []

    def test_a_known_base_does_not_leak_to_other_words(self):
        analyzer = self.analyzer("Jurebes")
        assert analyzer.analyze("raposo").derivation is None
        assert analyzer.analyze("jureboso").derivation is not None


BASES = ["Jurebes", "jurebar", "Jurebónia", "Kant", "Pessoa", "Queirós", "Penedo", "Jundiaí", "Marx", "folha",
         "branco", "mártir", "átomo", "ambição", "lavar", "Uberlândia", "Sebastião"]


@pytest.mark.parametrize("base", BASES)
def test_round_trip_every_generated_form_reads_back_to_its_base(base):
    forms = {d.form.lower(): d for variant in VARIANTS for d in derive(base, variant=variant)}
    if base[0].isupper():
        forms.update({d.form.lower(): d for variant in VARIANTS for d in gentilic(base, variant=variant)})
    analyzer = PortugueseMorphAnalyzer(AnalysisConfig(known_bases=(base,)))
    assert forms
    for form, d in forms.items():
        r = analyzer.analyze(form)
        assert r.base == base, form
        assert r.derivation.form.lower() == form


class TestData:
    def test_every_suffix_row_cites_a_quote_or_is_attested_only(self):
        for row in DATA["rows"]:
            if row["attested_only"]:
                assert row["source"] == "NOT FOUND"
            else:
                assert row["source"]["quote"] and row["source"]["cite"] and row["source"]["page"], row["suffix"]

    def test_every_rule_has_a_source(self):
        for rule_id, rule in DATA["rules"].items():
            assert rule["source"], rule_id

    def test_only_one_rule_rests_on_the_owner_ruling(self):
        owner = [i for i, r in DATA["rules"].items() if r["source"] == "owner ruling, native speaker"]
        assert owner == ["drop_final_unstressed_vowel_and_s"]
        assert DATA["orthography"]["source"] == "NOT FOUND"
        assert "Base XIII" in DATA["stress"]["suffix"]["source"]["page"]

    def test_rows_only_name_listed_rules(self):
        for row in DATA["rows"]:
            assert set(row["trim"]) <= set(DATA["rules"]), row["suffix"]

    def test_no_row_asks_for_lexicon_detection(self):
        assert all("detect" not in row for row in DATA["rows"])

    def test_sourced_and_attested_only_counts(self):
        suffixes = {(r["kind"], r["suffix"]) for r in DATA["rows"] if not r["attested_only"]}
        attested = {r["suffix"] for r in DATA["rows"] if r["attested_only"]}
        assert len(suffixes) == 32
        assert sum(1 for r in DATA["rows"] if not r["attested_only"]) == 34
        assert attested == {"ítico", "ático", "ónia", "burgo", "ota"}

    def test_onia_has_the_cited_spelling_pair(self):
        row = next(r for r in DATA["rows"] if r["suffix"] == "ónia")
        assert row["spelling"] == {"pt-PT": "ónia", "pt-BR": "ônia"}
