"""Check the conjugator against the verbs of the UD treebanks, and write the test fixture.

  python3 scripts/conjugation_treebank.py report CACHE      every VERB and AUX token of the cached treebanks
  python3 scripts/conjugation_treebank.py report FIXTURE    the rows of tests/data/ud_verb_forms.tsv
  python3 scripts/conjugation_treebank.py fixture CACHE     write tests/data/ud_verb_forms.tsv

CACHE is a directory <release>/<repository>/<prefix>-test.conllu as the benchmark code
(benchmarks/datasets.py) stores it. A treebank that is not in the cache is skipped. The
script reads no network. The fixture keeps the (lemma, form, FEATS) triples of the
LEMMAS most frequent verb lemmas, with their counts.
"""
import collections
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from benchmarks.datasets import DATASETS, UD_RELEASE, parse_conllu  # noqa: E402
from tugamorph import NoParadigm, verb_forms  # noqa: E402

FIXTURE = ROOT / "tests" / "data" / "ud_verb_forms.tsv"
LEMMAS = 2000
BOSQUE_VARIETY = {"CP": "pt-PT", "CF": "pt-BR"}
# The conjugator takes the two varieties; a treebank of unspecified variety is read as pt-PT.
VARIETY = {"pt-PT": "pt-PT", "pt-PT (inferred)": "pt-PT", "pt-BR": "pt-BR", "pt-BR (inferred)": "pt-BR",
           "unspecified": "pt-PT"}


def feats_text(feats):
    return "|".join(f"{k}={v}" for k, v in sorted(feats.items())) or "_"


def read_conllu(cache):
    """(treebank, variety, lemma, form, feats) -> count, and the file digests."""
    counts, digests = collections.Counter(), {}
    for name, ds in DATASETS.items():
        path = Path(cache) / UD_RELEASE / ds.repo / f"{ds.prefix}-{ds.split}.conllu"
        if not path.exists():
            continue
        digests[name] = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
        with open(path, encoding="utf-8") as handle:
            for sentence in parse_conllu(handle):
                variety = BOSQUE_VARIETY[sentence.sent_id[:2]] if name == "bosque" else VARIETY[ds.variety]
                for form, upos, lemma, feats in sentence.tokens:
                    if upos in ("VERB", "AUX"):
                        counts[(name, variety, lemma, form.lower(), feats_text(feats))] += 1
    return counts, digests


def read_fixture(path):
    counts = collections.Counter()
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.startswith("#"):
            name, variety, lemma, form, feats, count = line.split("\t")
            counts[(name, variety, lemma, form, feats)] = int(count)
    return counts


def report(counts):
    """Per treebank: tokens of accepted lemmas, lemmas, hits, misses; then the commonest misses."""
    stats = collections.defaultdict(lambda: collections.Counter())
    lemmas = collections.defaultdict(set)
    refused = collections.Counter()
    misses = collections.Counter()
    cache = {}
    for (name, variety, lemma, form, feats), n in counts.items():
        key = (lemma, variety)
        if key not in cache:
            try:
                cache[key] = verb_forms(lemma, variety)
            except NoParadigm:
                cache[key] = "refused"
            except ValueError:
                cache[key] = None
        forms = cache[key]
        if forms == "refused":
            refused[(name, lemma)] += n
        if not isinstance(forms, frozenset):
            continue
        stats[name]["tokens"] += n
        lemmas[name].add(lemma)
        if form in forms:
            stats[name]["hits"] += n
        else:
            stats[name]["misses"] += n
            misses[(name, lemma, form, feats)] += n
    return stats, lemmas, misses, refused


def print_report(counts):
    stats, lemmas, misses, refused = report(counts)
    total = collections.Counter()
    print("treebank\ttokens\tlemmas\thits\tmisses\trecall")
    for name in stats:
        s = stats[name]
        total.update(s)
        print(f"{name}\t{s['tokens']}\t{len(lemmas[name])}\t{s['hits']}\t{s['misses']}\t{s['hits'] / s['tokens']:.4f}")
    print(f"all\t{total['tokens']}\t\t{total['hits']}\t{total['misses']}\t{total['hits'] / total['tokens']:.4f}")
    print(f"tokens of refused lemmas: {sum(refused.values())}")
    print("\ncommonest misses (treebank, lemma, form, FEATS, count)")
    merged = collections.Counter()
    for (name, lemma, form, feats), n in misses.items():
        merged[(lemma, form)] += n
    for (lemma, form), n in merged.most_common(50):
        feats = next(f for (nm, lm, fm, f) in misses if (lm, fm) == (lemma, form))
        print(f"{lemma}\t{form}\t{feats}\t{n}")
    print("\ncommonest refused lemmas")
    merged = collections.Counter()
    for (name, lemma), n in refused.items():
        merged[lemma] += n
    for lemma, n in merged.most_common(20):
        print(f"{lemma}\t{n}")


def write_fixture(counts, digests):
    by_lemma = collections.Counter()
    for (name, variety, lemma, form, feats), n in counts.items():
        by_lemma[lemma] += n
    keep = {lemma for lemma, _ in by_lemma.most_common(LEMMAS)}
    rows = sorted((k, n) for k, n in counts.items() if k[2] in keep)
    header = [
        "# Universal Dependencies, release " + UD_RELEASE + ", test split of: "
        + ", ".join(f"{name} (sha256 {digest})" for name, digest in sorted(digests.items())) + ".",
        "# Licences: Bosque, GSD CC BY-SA 4.0; PUD CC BY-SA 3.0; Porttinari CC BY 4.0 (docs/noun_gender.md lists them).",
        f"# One row per (treebank, variety, lemma, form, FEATS) of the {LEMMAS} most frequent VERB and AUX lemmas, "
        "with the token count. Generated by scripts/conjugation_treebank.py.",
        "# treebank\tvariety\tlemma\tform\tFEATS\tcount",
    ]
    FIXTURE.write_text("\n".join(header + ["\t".join((*k, str(n))) for k, n in rows]) + "\n", encoding="utf-8")
    print(f"{len(counts)} triples read, {len(keep)} lemmas kept, {len(rows)} rows written to {FIXTURE}")


if __name__ == "__main__":
    command, source = sys.argv[1], sys.argv[2]
    if command == "fixture":
        write_fixture(*read_conllu(source))
    elif Path(source).is_file():
        print_report(read_fixture(source))
    else:
        print_report(read_conllu(source)[0])
