"""Score tugamorph on every dataset and write benchmarks/results/<dataset>.json.

    python -m benchmarks.run [--dataset gsd ...]

Lemma: `lemmatize(form)` against the gold lemma, with no POS and with the gold UPOS as
`pos_tag` (tugamorph reads UPOS names, so the map is the identity). The baseline lemma is
the lowercased form. Verb features: the analysis of each gold VERB or AUX token, made with
the gold UPOS, against the gold UD FEATS through `TENSE_MOOD_TO_UD`. Lemmas compare
lowercased.
"""
import argparse
import importlib.metadata
import json
from collections import Counter
from pathlib import Path

from tugamorph import PortugueseMorphAnalyzer

from benchmarks.datasets import DATASETS, UD_RELEASE, load
from benchmarks.ud_map import CONTENT, FEATURES, NOMINAL, NON_VERBS, NUMBER, SYSTEMS, TENSE_MOOD_TO_UD

RESULTS = Path(__file__).parent / "results"
ERRORS = RESULTS / "errors"
TOP_ERRORS = 50


def predicted_feats(analysis):
    """UD FEATS for a tugamorph analysis, or None when it has no verbal reading."""
    verbal = analysis.verbal
    if verbal is None or verbal.tense_mood == "none":
        return None
    mood, tense, form = TENSE_MOOD_TO_UD.get(verbal.tense_mood, (None, None, None))
    number = verbal.number[-2:] if verbal.number else None  # participles read "msg", "fpl"
    feats = {"Mood": mood, "Tense": tense, "VerbForm": form,
             "Person": str(verbal.person) if verbal.person else None, "Number": NUMBER.get(number)}
    return {k: v for k, v in feats.items() if v}


class Scorer:
    def __init__(self):
        self.analyzer = PortugueseMorphAnalyzer()
        self.cache = {}
        self.lemmas = {}

    def analyze(self, form, pos):
        key = (form, pos)
        if key not in self.cache:
            self.cache[key] = self.analyzer.analyze(form, pos_tag=pos)
        return self.cache[key]

    def lemma(self, form, pos):
        key = (form, pos)
        if key not in self.lemmas:
            self.lemmas[key] = self.analyzer.lemmatize(form, pos_tag=pos).lower()
        return self.lemmas[key]


def new_block():
    return {
        "sentences": 0, "tokens": 0,
        "lemma": {s: {} for s in SYSTEMS},  # system -> upos -> [tokens, correct]
        "features": {f: [0, 0] for f in FEATURES}, "exact": [0, 0], "verbs": 0, "verbs_no_gold": 0,
        "verbs_no_reading": 0,
        "emitted": Counter(), "gold_values": Counter(),
        "unchanged": {s: [0, 0] for s in ("no_pos", "gold_pos")},
        "no_analysis": [0, 0],
        "verbal_on_non_verb": {s: {u: [0, 0] for u in NON_VERBS} for s in ("no_pos", "gold_pos")},
        "hosts": [0, 0, 0],  # hosts, no lemma, lemma equal to gold
        "strip_s": {u: [0, 0] for u in NOMINAL},  # trivial baseline, upos -> [tokens, correct]
    }


def has_no_analysis(a):
    clitic = a.clitic is not None and a.clitic.position.name != "NONE"
    verbal = a.verbal is not None and a.verbal.tense_mood != "none"
    return not (verbal or a.suffix or a.prefixes or clitic or a.is_compound or a.lemma_guess)


def score_sentence(scorer, sent, blocks, errors):
    for block in blocks:
        block["sentences"] += 1
        block["tokens"] += len(sent.tokens)
        block["hosts"][0] += len(sent.clitic_hosts)
    for surface, gold in sent.clitic_hosts:
        guess = scorer.analyze(surface, None).lemma_guess
        for block in blocks:
            block["hosts"][1] += guess is None
            block["hosts"][2] += guess is not None and guess.lower() == gold.lower()
    for form, upos, lemma, feats in sent.tokens:
        if lemma != "_":
            gold = lemma.lower()
            predictions = {"baseline": form.lower(), "no_pos": scorer.lemma(form, None),
                           "gold_pos": scorer.lemma(form, upos)}
            for system, pred in predictions.items():
                for key in ("all", upos):
                    for block in blocks:
                        cell = block["lemma"][system].setdefault(key, [0, 0])
                        cell[0] += 1
                        cell[1] += pred == gold
                if pred != gold:
                    errors[system][(form.lower(), gold, pred, upos)] += 1
        if upos in NOMINAL and lemma != "_":
            guess = form.lower().removesuffix("s")
            for block in blocks:
                block["strip_s"][upos][0] += 1
                block["strip_s"][upos][1] += guess == lemma.lower()
        if upos in CONTENT:
            plain, tagged = scorer.analyze(form, None), scorer.analyze(form, upos)
            for system, analysis in (("no_pos", plain), ("gold_pos", tagged)):
                for block in blocks:
                    block["unchanged"][system][0] += 1
                    block["unchanged"][system][1] += scorer.lemma(form, None if system == "no_pos" else upos) == form.lower()
                    if upos in NON_VERBS:
                        cell = block["verbal_on_non_verb"][system][upos]
                        cell[0] += 1
                        cell[1] += predicted_feats(analysis) is not None
            for block in blocks:
                block["no_analysis"][0] += 1
                block["no_analysis"][1] += has_no_analysis(plain)
        if upos in ("VERB", "AUX"):
            for block in blocks:
                if "VerbForm" not in feats:
                    block["verbs_no_gold"] += 1
                    continue
                block["verbs"] += 1
                predicted = predicted_feats(scorer.analyze(form, upos))
                block["verbs_no_reading"] += predicted is None
                predicted = predicted or {}
                for f in FEATURES:
                    if f in feats or f in predicted:
                        block["features"][f][0] += 1
                        block["features"][f][1] += feats.get(f) == predicted.get(f)
                gold_five = {f: feats[f] for f in FEATURES if f in feats}
                block["exact"][0] += 1
                block["exact"][1] += gold_five == predicted
                block["gold_values"].update(f"{f}={v}" for f, v in gold_five.items())
                block["emitted"].update(f"{f}={v}" for f, v in predicted.items())


def pct(part, whole):
    return round(100 * part / whole, 2) if whole else None


def finalize(block):
    out = {"sentences": block["sentences"], "tokens": block["tokens"], "lemma": {}}
    for system in SYSTEMS:
        cells = block["lemma"][system]
        content = [sum(cells.get(u, [0, 0])[i] for u in CONTENT) for i in (0, 1)]
        out["lemma"][system] = {
            "tokens": cells["all"][0],
            "all": pct(cells["all"][1], cells["all"][0]),
            "content_tokens": content[0],
            "content": pct(content[1], content[0]),
            "by_upos": {u: {"tokens": cells[u][0], "accuracy": pct(cells[u][1], cells[u][0])}
                        for u in CONTENT if u in cells},
            "by_gold_upos": {u: {"tokens": c[0], "wrong": c[0] - c[1]}
                             for u, c in sorted(cells.items()) if u != "all"},
        }
    out["verb_features"] = {
        "tokens": block["verbs"],
        "excluded_without_gold_features": block["verbs_no_gold"],
        "no_verbal_reading": block["verbs_no_reading"],
        "exact_match": pct(*reversed(block["exact"])),
        "features": {f: {"tokens": c[0], "accuracy": pct(c[1], c[0])}
                     for f, c in block["features"].items()},
        "gold_values": dict(sorted(block["gold_values"].items())),
        "emitted_values": dict(sorted(block["emitted"].items())),
    }
    out["strip_s"] = {u: {"tokens": c[0], "accuracy": pct(c[1], c[0])} for u, c in block["strip_s"].items()}
    out["coverage"] = {
        "content_tokens": block["no_analysis"][0],
        "lemma_equals_form": {s: pct(c[1], c[0]) for s, c in block["unchanged"].items()},
        "no_analysis": pct(block["no_analysis"][1], block["no_analysis"][0]),
        "verbal_reading_of_non_verbs": {
            s: {u: {"tokens": c[0], "share": pct(c[1], c[0])} for u, c in by.items()}
            for s, by in block["verbal_on_non_verb"].items()},
        "clitic_hosts": {"tokens": block["hosts"][0],
                         "no_lemma": pct(block["hosts"][1], block["hosts"][0]),
                         "lemma_correct": pct(block["hosts"][2], block["hosts"][0])},
    }
    return out


def versions():
    return {pkg: importlib.metadata.version(pkg) for pkg in ("tugamorph", "silabificador")}


def run_dataset(scorer, name):
    ds = DATASETS[name]
    total, by_variety = new_block(), {}
    errors = {s: Counter() for s in SYSTEMS}
    for sent in load(ds):
        blocks = [total]
        if ds.variety_of:
            blocks.append(by_variety.setdefault(ds.variety_of(sent.sent_id), new_block()))
        score_sentence(scorer, sent, blocks, errors)
    result = {
        "dataset": name, "treebank": ds.treebank, "release": UD_RELEASE, "split": ds.split,
        "license": ds.license, "variety": ds.variety, "variety_evidence": ds.variety_evidence,
        "words": "syntactic words (multiword tokens split)", "versions": versions(),
    }
    result.update(finalize(total))
    if by_variety:
        result["by_variety"] = {v: finalize(b) for v, b in sorted(by_variety.items())}
    (RESULTS / f"{name}.json").write_text(
        json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    top = {"dataset": name, "release": UD_RELEASE, "note": "Forms and lemmas only, most frequent first."}
    for system in ("no_pos", "gold_pos"):
        top[system] = [{"form": f, "gold": g, "predicted": p, "upos": u, "count": n}
                       for (f, g, p, u), n in sorted(errors[system].items(),
                                                     key=lambda kv: (-kv[1], kv[0]))[:TOP_ERRORS]]
    (ERRORS / f"{name}.json").write_text(
        json.dumps(top, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{name}: {result['tokens']} tokens, lemma content "
          f"{result['lemma']['baseline']['content']} / {result['lemma']['no_pos']['content']} / "
          f"{result['lemma']['gold_pos']['content']}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", nargs="*", default=list(DATASETS), choices=list(DATASETS))
    args = parser.parse_args()
    RESULTS.mkdir(exist_ok=True)
    ERRORS.mkdir(exist_ok=True)
    scorer = Scorer()
    for name in args.dataset:
        run_dataset(scorer, name)
    print(f"{len(args.dataset)} datasets written")


if __name__ == "__main__":
    main()
