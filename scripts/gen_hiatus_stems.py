"""Write tugamorph/data/hiatus_stems.tsv: which verbs stress an "i" or "u" that forms a hiatus.

AO90 Base X 1 and C&C pp. 86-87 put an acute accent on a stressed "i" or "u" that follows a
vowel without forming a diphthong (saúda, faísca, arruína). The spelling of the infinitive does
not show the hiatus, so each verb needs evidence. A candidate is an infinitive of
`_ALL_INFINITIVES` whose stem ends in a vowel, "i" or "u", and consonants.

Evidence, in this order:
  0. AO90 Base XIV 1 names the verbs `arruinar`, `esmiuçar`, `faiscar` and `faulhar` among the
     words where an "i" or "u" stands in hiatus with the vowel before it (source ao90:base XIV 1).
  1. UD treebanks: a token of the lemma, spelled with the accent, in a stem-stressed cell.
  2. tugalex word list: a cognate (saúde, ruína, miúdo) or a verb form that holds the accented
     stem, after the verbal prefixes are removed.
  3. The saved Priberam pages: the same, in the words that the pages list.
  3b. The saved WikiPron list of Brazilian Portuguese: a form of the verb itself (reúso), not a
     cognate.
  4. Without an accented source: a UD token spelled without the accent, then the plain cognate
     (pauta, causa) in the two word lists, then a plain form of the verb in WikiPron. A text can omit an accent, so this evidence never
     overrides 1 to 3.
The "-izar" verbs after a vowel are a rule of the conjugator, not rows here.
A verb with no evidence is refused (source "refused:...") when its stem, after the verbal
prefixes, matches a tugalex word that ends in the accented vowel (baú for abaular): the
sources do not decide between the hiatus and the diphthong. A verb that ends in another verb
attested without the accent (desenjaular, enjaular) takes that reading.

Columns: infinitive, accented stem (empty when the verb is attested without the accent),
source. Usage: python3 scripts/gen_hiatus_stems.py [--check | --report]
  --check   exit 1 when the file differs from the generated one
  --report  print the counts and the groups
The inputs are the tugalex package, the UD cache (~/.cache/tugatagger/bench) and the Priberam
pages of the papers library; without them the script exits with status 2.
"""
import collections
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

OUT = ROOT / "tugamorph" / "data" / "hiatus_stems.tsv"
UD_DIR = Path.home() / ".cache" / "tugatagger" / "bench" / "r2.19"
PAPERS = (Path.home() / "Vault" / "TigreGotico" / "Papers" / "Languages" / "Portuguese"
          / "Orthography and Dictionaries")
WIKIPRON = PAPERS / "wikipron_por_latn_bz_broad.tsv"
AO90 = PAPERS / "acordo-ortografico-1990-portal.md"
REGIONS = ("lbx", "rjx", "spx", "lda", "mpx", "dli")
CANDIDATE = re.compile(r"([aeiou])([iu])([^aeiouáéíóúâêôãõ]+)$")
IZAR = re.compile(r"(?<![qg])[aeou]iz$")
STRESSED_ENDINGS = ("o", "as", "a", "am", "e", "es", "em")
NOUN_ENDINGS = ("o", "a", "e", "")
PREFIXES = ("a", "en", "es", "em", "des", "re", "de", "sobre", "sub", "inter", "pre", "pro")
# A word that fits a stem by chance.
REJECTED = {("tainar", "taíne"): "ethnonym Taíno; the verb comes from tainha"}


def split(inf):
    """(stem, accented stem) of a candidate; None when the infinitive has no vowel, "i" or "u" and
    consonants before its ending, or when the "u" belongs to "gu" or "qu" and is no vowel."""
    stem = inf[:-2]
    m = CANDIDATE.search(stem)
    if not m or (m.group(1) == "u" and stem[m.start(1) - 1:m.start(1)] in ("q", "g")):
        return None
    return stem, stem[:m.start(2)] + {"i": "í", "u": "ú"}[m.group(2)] + stem[m.end(2):]


def candidates(infinitives):
    """The candidates as (infinitive, stem, accented stem)."""
    words = [inf for inf in sorted(infinitives) if re.fullmatch(r"[a-zà-ú]+", inf)]
    return [(inf, *split(inf)) for inf in words if split(inf)]


def read_wordlist():
    from tugalex import TugaLexicon
    lexicon = TugaLexicon()
    words = set()
    for region in REGIONS:
        words.update(lexicon.get_wordlist(region))
    return words


def read_priberam():
    words = set()
    for path in sorted(PAPERS.glob("priberam_*")):
        words.update(re.findall(r"[a-zà-ú]+", path.read_text(encoding="utf8", errors="ignore").lower()))
    return words


def read_ud():
    """lemma -> set of lower-case forms of the VERB and AUX tokens of the four test splits."""
    forms = collections.defaultdict(set)
    for path in sorted(UD_DIR.glob("*/*.conllu")):
        for line in path.read_text(encoding="utf8").splitlines():
            cells = line.split("\t")
            if len(cells) > 7 and cells[3] in ("VERB", "AUX"):
                forms[cells[2].lower()].add(cells[1].lower())
    return forms


def read_wikipron():
    return {line.split("\t")[0].lower() for line in WIKIPRON.read_text(encoding="utf8").splitlines()}


def read_ao90_verbs(infinitives):
    """The verbs that AO90 Base XIV 1 names with arruinar: an i or u in hiatus with the vowel before it."""
    line = next(l for l in AO90.read_text(encoding="utf8").splitlines() if "id=14-1" in l)
    named = line[line.index("arruinar"):].split(";")[0]
    return {w for w in re.findall(r"[a-zà-ú]+", named) if w in infinitives and split(w)}


def forms_in(inf, stem, vocabulary):
    """The stem-stressed forms of the verb, spelled as the conjugator spells them, that are in *vocabulary*."""
    from tugamorph._conjugate import _fit
    conj = {"ar": 1, "er": 2, "ir": 3}[inf[-2:]]
    return sorted(f for e in STRESSED_ENDINGS if (f := _fit(stem, e[0], conj) + e) in vocabulary)


def oxytone(stem, wordlist):
    """A tugalex word that ends in the accented vowel of the stem or of a base of it (baú for abaul-)."""
    for base in bases(stem):
        word = split(base + "ar")[1].rstrip("bcdfghjklmnpqrstvwxyzç")
        if len(word) >= 3 and word in wordlist:
            return word
    return None


def bases(stem):
    """The stem and the stem without its verbal prefixes (arruin- gives ruin-, ressaud- gives saud-)."""
    out, todo = [stem], [stem]
    while todo:
        current = todo.pop()
        for prefix in PREFIXES:
            if current.startswith(prefix) and len(current) - len(prefix) >= 3:
                rest = current[len(prefix):]
                if rest[0] == rest[1]:
                    rest = rest[1:]
                if split(rest + "ar") and rest not in out:
                    out.append(rest)
                    todo.append(rest)
    return out


def match_accented(inf, stem, vocabulary, label):
    """The word of *vocabulary* that holds the accented stem (or a base of it), or None."""
    for base in bases(stem):
        mark = split(base + "ar")[1]
        for ending in NOUN_ENDINGS:
            word = mark + ending
            if word in vocabulary and (inf, word) not in REJECTED:
                return f"{label}:{word}"
    return None


def match_plain(stem, vocabulary, label):
    for ending in NOUN_ENDINGS[:3]:
        if stem + ending in vocabulary:
            return f"{label}:{stem + ending}"
    return None


def match_izar(stem, vocabulary, label):
    """A word in -ísmo or -ísta that holds the accented stem of an -izar verb (judaísmo)."""
    head = split(stem + "ar")[1][:-1]
    for ending in ("smo", "sta"):
        if head + ending in vocabulary:
            return f"{label}:{head + ending}"
    return None


def evidence(infinitives, wordlist, priberam, ud, wikipron, ao90):
    """(accent rows, plain rows, undecided, conflicts, rule, refused) from the candidates.

    An accented form proves the hiatus. A token without the accent proves it only when no
    accented source exists, because a text can omit an accent; those verbs are the conflicts.
    The verbs of the -izar rule are not rows; *rule* holds their source, or "rule only".
    *refused* maps a verb with no evidence to the oxytone word of its stem."""
    accent, plain, undecided, conflicts, rule, refused = {}, {}, [], [], {}, {}
    for inf, stem, mark in candidates(infinitives):
        seen = ud.get(inf, ())
        with_accent = sorted(f for f in seen if f.startswith(mark) and f[len(mark):] in STRESSED_ENDINGS)
        without = sorted(f for f in seen if f.startswith(stem) and f[len(stem):] in STRESSED_ENDINGS)
        marked = forms_in(inf, mark, wikipron)
        found = ("ao90:base XIV 1" if inf in ao90 else None) or (f"ud:{with_accent[0]}" if with_accent else None) \
            or match_accented(inf, stem, wordlist, "tugalex") or match_accented(inf, stem, priberam, "priberam") \
            or (f"wikipron:{marked[0]}" if marked else None)
        if IZAR.search(stem):
            rule[inf] = found or match_izar(stem, wordlist, "tugalex") or "rule only"
        elif found:
            accent[inf] = (mark, found)
            if without:
                conflicts.append((inf, without[0], found))
        else:
            found = f"ud:{without[0]}" if without else None
            found = found or match_plain(stem, wordlist, "tugalex") or match_plain(stem, priberam, "priberam")
            unmarked = forms_in(inf, stem, wikipron)
            found = found or (f"wikipron:{unmarked[0]}" if unmarked else None)
            if found:
                plain[inf] = found
            elif oxytone(stem, wordlist):
                refused[inf] = oxytone(stem, wordlist)
            else:
                undecided.append(inf)
    for inf in list(refused):
        base = next((v for v in plain if v != inf and inf.endswith(v)), None)
        if base:
            plain[inf] = f"base:{base}"
            del refused[inf]
    return accent, plain, undecided, conflicts, rule, refused


def render(accent, plain, refused):
    rows = [(inf, mark, source) for inf, (mark, source) in accent.items()]
    rows += [(inf, "", source) for inf, source in plain.items()]
    rows += [(inf, "", f"refused:tugalex:{word}") for inf, word in refused.items()]
    lines = ["# infinitive\taccented stem\tsource (generated by scripts/gen_hiatus_stems.py)"]
    lines += ["\t".join(row) for row in sorted(rows)]
    return "\n".join(lines) + "\n"


def main():
    from tugamorph._verbs import _ALL_INFINITIVES
    if not (UD_DIR.exists() and WIKIPRON.exists() and AO90.exists()):
        print("input missing: UD cache, WikiPron list or AO90 text", file=sys.stderr)
        sys.exit(2)
    accent, plain, undecided, conflicts, rule, refused = evidence(
        _ALL_INFINITIVES, read_wordlist(), read_priberam(), read_ud(), read_wikipron(), read_ao90_verbs(_ALL_INFINITIVES))
    text = render(accent, plain, refused)
    if "--report" in sys.argv:
        shapes = [i for i in _ALL_INFINITIVES if re.fullmatch("[a-zà-ú]+", i) and CANDIDATE.search(i[:-2])]
        print(f"shape {len(shapes)}: gu/qu {len(shapes) - len(candidates(_ALL_INFINITIVES))}, candidates "
              f"{len(candidates(_ALL_INFINITIVES))}: accent {len(accent)}, rule {len(rule)}, plain {len(plain)}, "
              f"refused {len(refused)}, undecided {len(undecided)}")
        print("conflicts", conflicts)
        for inf, (mark, source) in sorted(accent.items()):
            print("accent", inf, mark, source)
        for inf, source in sorted(rule.items()):
            print("rule", inf, source)
        for inf, source in sorted(plain.items()):
            print("plain", inf, source)
        print("refused", refused)
        print("undecided", " ".join(undecided))
    elif "--check" in sys.argv:
        sys.exit(0 if OUT.read_text(encoding="utf8") == text else 1)
    else:
        OUT.write_text(text, encoding="utf8")


if __name__ == "__main__":
    main()
