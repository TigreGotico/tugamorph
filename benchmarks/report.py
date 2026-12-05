"""Build docs/benchmarks.md and the figure data from benchmarks/results/*.json.

    python -m benchmarks.report

Every number on the page comes from the result files. `docs/img/plot_benchmarks.py`
draws the figure from `figure_data`.
"""
import json
from collections import Counter
from pathlib import Path

from benchmarks.datasets import DATASETS
from benchmarks.ud_map import CONTENT, FEATURES, NOMINAL, NON_VERBS, NUMBER, SYSTEMS, TENSE_MOOD_TO_UD

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "benchmarks" / "results"
PAGE = ROOT / "docs" / "benchmarks.md"
FIGURE = "docs/img/benchmarks"
LABELS = {"baseline": "form", "no_pos": "no POS", "gold_pos": "gold POS"}


def read_results():
    return [json.loads((RESULTS / f"{name}.json").read_text(encoding="utf-8"))
            for name in DATASETS if (RESULTS / f"{name}.json").exists()]


def entries(results):
    """(label, variety, metrics) for each dataset, and for each variety of a split treebank."""
    out = []
    for r in results:
        out.append((r["dataset"], r["variety"], r))
        for variety, block in r.get("by_variety", {}).items():
            out.append((f"{r['dataset']} {variety}", variety, block))
    return out


def figure_data(results):
    table = entries(results)
    return {"systems": [LABELS[s] for s in SYSTEMS],
            "datasets": [label for label, _, _ in table],
            "accuracy": {label: [b["lemma"][s]["content"] for s in SYSTEMS] for label, _, b in table}}


def md_table(head, rows, aligns):
    sep = "".join(" :--- |" if a == "l" else " ---: |" for a in aligns)
    lines = ["| " + " | ".join(head) + " |", "|" + sep]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def fmt(value):
    return "-" if value is None else f"{value:.2f}"


def lemma_tables(results):
    table = entries(results)
    content = md_table(
        ["Dataset", "Variety", "Content tokens", *LABELS.values()],
        [(label, variety, b["lemma"]["baseline"]["content_tokens"],
          *(fmt(b["lemma"][s]["content"]) for s in SYSTEMS)) for label, variety, b in table],
        "ll" + "r" * 4)
    every = md_table(
        ["Dataset", "Tokens", *LABELS.values()],
        [(label, b["lemma"]["baseline"]["tokens"], *(fmt(b["lemma"][s]["all"]) for s in SYSTEMS))
         for label, _, b in table],
        "l" + "r" * 4)
    by_upos = []
    for s in SYSTEMS:
        by_upos.append(f"### Lemma accuracy by UPOS: {LABELS[s]}\n\n" + md_table(
            ["Dataset", *CONTENT],
            [(label, *(fmt(b["lemma"][s]["by_upos"].get(u, {}).get("accuracy")) for u in CONTENT))
             for label, _, b in table],
            "l" + "r" * len(CONTENT)))
    return content, every, "\n\n".join(by_upos)


def nominal_table(results):
    """Gold-tag NOUN and ADJ accuracy of the trivial baseline (lowercase, drop a final -s) and of tugamorph."""
    head = ["Dataset", *(f"{u} {name}" for u in NOMINAL for name in ("strip -s", "tugamorph"))]
    rows = [(label, *(fmt(v) for u in NOMINAL for v in (b["strip_s"][u]["accuracy"],
                                                        b["lemma"]["gold_pos"]["by_upos"].get(u, {}).get("accuracy"))))
            for label, _, b in entries(results)]
    return md_table(head, rows, "l" + "r" * 4)


def feature_tables(results):
    table = entries(results)
    scores = md_table(
        ["Dataset", "Verbs", "No gold features", "No verbal reading", *FEATURES, "Exact"],
        [(label, v["tokens"], v["excluded_without_gold_features"], v["no_verbal_reading"],
          *(fmt(v["features"][f]["accuracy"]) for f in FEATURES), fmt(v["exact_match"]))
         for label, _, b in table for v in [b["verb_features"]]],
        "l" + "r" * 9)
    mapping = md_table(
        ["tugamorph `tense_mood`", "Mood", "Tense", "VerbForm"],
        [(f"`{k}`", *(v or "-" for v in vals)) for k, vals in TENSE_MOOD_TO_UD.items()], "llll")
    gold, emitted = Counter(), Counter()
    for r in results:
        gold.update(r["verb_features"]["gold_values"])
        emitted.update(r["verb_features"]["emitted_values"])
    producible = {f"{f}={v}" for vals in TENSE_MOOD_TO_UD.values()
                  for f, v in zip(("Mood", "Tense", "VerbForm"), vals) if v}
    producible |= {f"Person={p}" for p in (1, 2, 3)} | {f"Number={v}" for v in NUMBER.values()}
    never = md_table(
        ["UD value", "Gold tokens", "tugamorph emits"],
        [(f"`{k}`", n, emitted.get(k, 0)) for k, n in sorted(gold.items(), key=lambda kv: -kv[1])
         if k not in producible] or [("none", 0, 0)], "lrr")
    return scores, mapping, never


def coverage_table(results):
    rows = []
    for label, _, b in entries(results):
        c = b["coverage"]
        nv = c["verbal_reading_of_non_verbs"]["no_pos"]
        rows.append((label, c["content_tokens"], fmt(c["lemma_equals_form"]["no_pos"]), fmt(c["no_analysis"]),
                     *(fmt(nv[u]["share"]) for u in NON_VERBS),
                     c["clitic_hosts"]["tokens"], fmt(c["clitic_hosts"]["no_lemma"]),
                     fmt(c["clitic_hosts"]["lemma_correct"])))
    return md_table(
        ["Dataset", "Content tokens", "Lemma = form", "No analysis", *[f"{u} read as verb" for u in NON_VERBS],
         "Clitic hosts", "Host: no lemma", "Host: lemma correct"],
        rows, "l" + "r" * 10)


def error_table(results):
    """Top 10 wrong (form, gold, predicted) triples, summed over the per-dataset error lists."""
    total = Counter()
    for r in results:
        errors = json.loads((RESULTS / "errors" / f"{r['dataset']}.json").read_text(encoding="utf-8"))
        for e in errors["no_pos"]:
            total[(e["form"], e["gold"], e["predicted"])] += e["count"]
    top = sorted(total.items(), key=lambda kv: (-kv[1], kv[0]))[:10]
    return md_table(["Form", "Gold lemma", "Predicted lemma", "Tokens"],
                    [(f"`{f}`", f"`{g}`", f"`{p}`", n) for (f, g, p), n in top], "lllr")


def upos_error_table(results):
    """Wrong lemmas by gold UPOS, all tokens, summed over the datasets."""
    sums = {s: {} for s in ("no_pos", "gold_pos")}
    for r in results:
        for s, cells in sums.items():
            for u, c in r["lemma"][s]["by_gold_upos"].items():
                tot = cells.setdefault(u, [0, 0])
                tot[0] += c["tokens"]
                tot[1] += c["wrong"]
    wrong_all = {s: sum(c[1] for c in cells.values()) for s, cells in sums.items()}
    order = sorted(sums["no_pos"], key=lambda u: -sums["no_pos"][u][1])
    rows = [(u, sums["no_pos"][u][0], sums["no_pos"][u][1], fmt(100 * sums["no_pos"][u][1] / wrong_all["no_pos"]),
             sums["gold_pos"][u][1], fmt(100 * sums["gold_pos"][u][1] / wrong_all["gold_pos"])) for u in order]
    return md_table(["Gold UPOS", "Tokens", "Wrong, no POS", "Share", "Wrong, gold POS", "Share"], rows, "l" + "r" * 5)


def bosque_error_table():
    """The 40 most frequent wrong lemmas of Bosque with no POS."""
    errors = json.loads((RESULTS / "errors" / "bosque.json").read_text(encoding="utf-8"))
    return md_table(["Form", "Gold lemma", "Predicted lemma", "UPOS", "Tokens"],
                    [(f"`{e['form']}`", f"`{e['gold']}`", f"`{e['predicted']}`", e["upos"], e["count"])
                     for e in errors["no_pos"][:40]], "llllr")


def render(results):
    content, every, by_upos = lemma_tables(results)
    scores, mapping, never = feature_tables(results)
    sources = md_table(
        ["Dataset", "Treebank", "Release", "Split", "License", "Evidence for the variety"],
        [(r["dataset"], r["treebank"], r["release"], r["split"], r["license"], r["variety_evidence"])
         for r in results], "l" * 6)
    alt = ", ".join(f"{n} {a[2]:.1f}%" for n, a in figure_data(results)["accuracy"].items())
    versions = results[0]["versions"]
    return PAGE_TEMPLATE.format(
        content=content, every=every, by_upos=by_upos, nominal=nominal_table(results), scores=scores, mapping=mapping, never=never,
        coverage=coverage_table(results), upos_errors=upos_error_table(results), bosque_errors=bosque_error_table(), error_table=error_table(results), sources=sources, alt=alt, words=results[0]["words"],
        tugamorph=versions["tugamorph"], silabificador=versions["silabificador"],
        first_content=", ".join(CONTENT))


PAGE_TEMPLATE = """# Benchmarks

<!-- agent-hint: This page is generated by `python -m benchmarks.report` from `benchmarks/results/*.json`. Never edit a number by hand. verify: `python -m pytest tests/test_benchmarks.py` -->

`tugamorph` is scored on the test split of every open Universal Dependencies (UD) Portuguese treebank. The scores are percent. The page covers lemmas, verb features and coverage.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/benchmarks-dark.svg">
  <img alt="Lemma accuracy on content words with gold POS: {alt}" src="img/benchmarks.svg">
</picture>

`img/plot_benchmarks.py` makes this figure from `benchmarks/results/*.json`. Each bar group has three bars: the baseline that copies the form, `lemmatize(form)` with no POS, and `lemmatize(form, pos_tag=gold UPOS)`.

## Lemma accuracy

`lemmatize` returns the infinitive of a verb, the singular of a noun, the masculine singular of an adjective and the form of an adverb in `-mente`. A word with no POS tag that has no verbal reading keeps the derivational root of its suffix, which counts as wrong against a UD lemma. The plural and gender rules are in `tugamorph/data/plural_rules.json`, each row with a source. The baseline column copies the lowercased form and sets the floor for every number.

A closed-class word (preposition, conjunction, pronoun, determiner, frequent adverb) takes its lemma from `tugamorph/data/function_words.json`, which follows the UD Portuguese rules: a determiner or pronoun takes the masculine singular, and a contraction takes the lemma of its first word. CINTIL does not follow them. Its lemma for a determiner or pronoun is the inflected form (`uma` stays `uma`), so the all-token score of CINTIL is far below its floor, and the scores of the other treebanks are above it. The list is drawn from the train splits of the Bosque, GSD and Porttinari treebanks. The test splits of those three treebanks therefore do not hold out the closed-class words.

Content words are {first_content}. Each table covers one score:

{content}

All tokens that have a gold lemma, function words and punctuation included:

{every}

{by_upos}

### Nouns and adjectives against a trivial baseline

With a gold tag, `lemmatize` gets a NOUN or ADJ right mostly by leaving the form alone and dropping a plural -s. The table compares its gold-POS accuracy with the baseline that lowercases the form and drops a final -s. With a gold tag the tag does most of the work.

{nominal}

## Verb features

Each gold VERB or AUX token with a gold `VerbForm` is analyzed with the gold UPOS as `pos_tag`. A VERB or AUX token with no gold features at all is left out and counted under "No gold features". The `VerbalAnalysis` maps to UD features through the table in [Feature map](#feature-map). A feature scores a token when the gold or the analysis has it, and the token is right when both values match. A token that has no verbal reading counts as wrong for every feature the gold has. `Exact` is the share of tokens whose Mood, Tense, VerbForm, Person and Number all match, absent features included.

{scores}

### Feature map

The map follows the UD pages for [Mood](https://universaldependencies.org/u/feat/Mood.html), [Tense](https://universaldependencies.org/u/feat/Tense.html), [VerbForm](https://universaldependencies.org/u/feat/VerbForm.html), [Person](https://universaldependencies.org/u/feat/Person.html) and [Number](https://universaldependencies.org/u/feat/Number.html). `person` maps to `Person`, `sg` and `pl` map to `Number=Sing` and `Number=Plur`, and the number of a participle ("msg", "fpl") uses its last two letters. The gender of a participle is not scored.

{mapping}

Every `tense_mood` value of `tugamorph` has a UD equivalent. `none` means no verbal reading. The value `imperf_subj_fut` appears in one irregular entry, "quisera", which is a pluperfect. UD values in the gold that `tugamorph` never emits:

{never}

## Coverage

All columns use content words and no POS, except the last three. "Lemma = form" is the share of tokens whose lemma equals the lowercased form. "No analysis" is the share with no verbal reading, suffix, prefix, clitic, compound part or lemma. "N read as verb" is the share of gold tokens of that UPOS that get a verbal reading. "Clitic hosts" counts the hyphenated multiword tokens whose first word is a verb, such as "vê-lo". "Host: no lemma" is the share where `lemma_guess` is empty, and "Host: lemma correct" is the share where it equals the gold verb lemma.

{coverage}

## Error classes

The ten most frequent wrong lemmas with no POS, summed over the 50-entry lists of all datasets. A pair outside a list is not counted, so each total is a lower bound.

{error_table}

### Wrong lemmas by gold UPOS

Every token with a gold lemma, function words included, summed over all datasets:

{upos_errors}

### Most frequent wrong lemmas in Bosque

The 40 most frequent pairs with no POS:

{bosque_errors}

## Errors

`benchmarks/results/errors/<dataset>.json` lists the 50 most frequent wrong lemmas of each dataset, once with no POS and once with gold POS. Each entry holds the form, the gold lemma, the predicted lemma, the UPOS and a count. The files hold no sentences.

## Method

- Gold: {words}. Tokens whose gold lemma is `_` do not enter the lemma scores. Lemmas compare lowercased.
- POS map: `tugamorph` reads UPOS names, so the gold UPOS passes through unchanged.
- Data: each treebank downloads on demand from its UD release tag into a cache directory, and never enters this repository. Set `TUGAMORPH_BENCH_CACHE` to move the cache.
- Run: `python -m benchmarks.run` writes the result files and the error lists, and `python -m benchmarks.report` writes this page.
- Versions: tugamorph {tugamorph}, silabificador {silabificador}.

## Sources

{sources}

## Add a dataset

Add one `Dataset` entry to `benchmarks/datasets.py`. For a UD treebank the entry names the repository, the file prefix, the license and the evidence for the variety.

---

[Home](index.md)
"""


def main():
    results = read_results()
    PAGE.write_text(render(results), encoding="utf-8")
    print(f"{len(results)} result files -> {PAGE}")


if __name__ == "__main__":
    main()
