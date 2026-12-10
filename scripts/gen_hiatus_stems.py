"""Write tugamorph/data/hiatus_stems.tsv: which verbs stress an "i" or "u" that forms a hiatus.

AO90 Base X 1 and C&C pp. 86-87 put an acute accent on a stressed "i" or "u" that follows a
vowel without forming a diphthong (saúda, faísca, arruína). The spelling of the infinitive does
not show the hiatus, so each verb needs evidence. A candidate is an infinitive of
`_ALL_INFINITIVES` whose stem ends in a vowel, "i" or "u", and consonants.

Evidence, in this order:
  1. UD treebanks: a token of the lemma, spelled with the accent, in a stem-stressed cell.
  2. tugalex word list: a cognate (saúde, ruína, miúdo) or a verb form that holds the accented
     stem, after the verbal prefixes are removed.
  3. The saved Priberam pages: the same, in the words that the pages list.
  4. Without an accented source: a UD token spelled without the accent, then the plain cognate
     (pauta, causa) in the two word lists. A text can omit an accent, so this evidence never
     overrides 1 to 3.
The "-izar" verbs after a vowel are a rule of the conjugator, not rows here.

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


def evidence(infinitives, wordlist, priberam, ud):
    """(accent rows, plain rows, undecided, conflicts, rule) from the candidates.

    An accented form proves the hiatus. A token without the accent proves it only when no
    accented source exists, because a text can omit an accent; those verbs are the conflicts.
    The verbs of the -izar rule are not rows; *rule* holds their source, or "rule only"."""
    accent, plain, undecided, conflicts, rule = {}, {}, [], [], {}
    for inf, stem, mark in candidates(infinitives):
        seen = ud.get(inf, ())
        with_accent = sorted(f for f in seen if f.startswith(mark) and f[len(mark):] in STRESSED_ENDINGS)
        without = sorted(f for f in seen if f.startswith(stem) and f[len(stem):] in STRESSED_ENDINGS)
        found = (f"ud:{with_accent[0]}" if with_accent else None) or match_accented(inf, stem, wordlist, "tugalex") \
            or match_accented(inf, stem, priberam, "priberam")
        if IZAR.search(stem):
            rule[inf] = found or match_izar(stem, wordlist, "tugalex") or "rule only"
        elif found:
            accent[inf] = (mark, found)
            if without:
                conflicts.append((inf, without[0], found))
        else:
            found = f"ud:{without[0]}" if without else None
            found = found or match_plain(stem, wordlist, "tugalex") or match_plain(stem, priberam, "priberam")
            if found:
                plain[inf] = found
            else:
                undecided.append(inf)
    return accent, plain, undecided, conflicts, rule


def render(accent, plain):
    rows = [(inf, mark, source) for inf, (mark, source) in accent.items()]
    rows += [(inf, "", source) for inf, source in plain.items()]
    lines = ["# infinitive\taccented stem\tsource (generated by scripts/gen_hiatus_stems.py)"]
    lines += ["\t".join(row) for row in sorted(rows)]
    return "\n".join(lines) + "\n"


def main():
    from tugamorph._verbs import _ALL_INFINITIVES
    if not UD_DIR.exists() or not PAPERS.exists():
        print("input missing: UD cache or Priberam pages", file=sys.stderr)
        sys.exit(2)
    accent, plain, undecided, conflicts, rule = evidence(_ALL_INFINITIVES, read_wordlist(), read_priberam(), read_ud())
    text = render(accent, plain)
    if "--report" in sys.argv:
        shapes = [i for i in _ALL_INFINITIVES if re.fullmatch("[a-zà-ú]+", i) and CANDIDATE.search(i[:-2])]
        print(f"shape {len(shapes)}: gu/qu {len(shapes) - len(candidates(_ALL_INFINITIVES))}, candidates "
              f"{len(candidates(_ALL_INFINITIVES))}: accent {len(accent)}, rule {len(rule)}, plain {len(plain)}, "
              f"undecided {len(undecided)}")
        print("conflicts", conflicts)
        for inf, (mark, source) in sorted(accent.items()):
            print("accent", inf, mark, source)
        for inf, source in sorted(rule.items()):
            print("rule", inf, source)
        for inf, source in sorted(plain.items()):
            print("plain", inf, source)
        print("undecided", " ".join(undecided))
    elif "--check" in sys.argv:
        sys.exit(0 if OUT.read_text(encoding="utf8") == text else 1)
    else:
        OUT.write_text(text, encoding="utf8")


if __name__ == "__main__":
    main()
