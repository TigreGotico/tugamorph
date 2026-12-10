"""Score groups and the tugamorph-to-UD feature map. Imports nothing, so the report needs no tugamorph."""
CONTENT = ("NOUN", "VERB", "ADJ", "ADV", "AUX", "PROPN")
NON_VERBS = ("NOUN", "PROPN", "ADJ", "ADV")
NOMINAL = ("NOUN", "ADJ")
SYSTEMS = ("baseline", "no_pos", "gold_pos")
FEATURES = ("Mood", "Tense", "VerbForm", "Person", "Number")

# tugamorph `tense_mood` -> UD (Mood, Tense, VerbForm). UD pages: Tense (Past is the
# preterite, Imp the imperfect, Pqp the one-word Portuguese pluperfect), Mood (Cnd, Ind, Sub),
# VerbForm (Fin, Inf, Part, Ger). A past participle carries VerbForm=Part and no Tense in the
# Portuguese treebanks. The only tugamorph value that is a pluperfect, `imperf_subj_fut`, is
# the "quisera" entry.
TENSE_MOOD_TO_UD = {
    "pres_ind": ("Ind", "Pres", "Fin"),
    "pret_perf": ("Ind", "Past", "Fin"),
    "imperf": ("Ind", "Imp", "Fin"),
    "fut_ind": ("Ind", "Fut", "Fin"),
    "conditional": ("Cnd", None, "Fin"),
    "subj_pres": ("Sub", "Pres", "Fin"),
    "subj_imperf": ("Sub", "Imp", "Fin"),
    "subj_fut": ("Sub", "Fut", "Fin"),
    "imperf_subj_fut": ("Ind", "Pqp", "Fin"),
    "infinitive": (None, None, "Inf"),
    "inf_pessoal": (None, None, "Inf"),
    "gerund": (None, None, "Ger"),
    "participle": (None, None, "Part"),
}
NUMBER = {"sg": "Sing", "pl": "Plur"}
