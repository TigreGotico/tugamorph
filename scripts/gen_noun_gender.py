"""Generate tugamorph/data/noun_gender_ud.json from the UD Portuguese treebanks.

The file holds the suffix rules and the nouns that the rules get wrong or leave open, with
the UD vote counts as the source.

Votes. A form is a lowercase alphabetic word of 3 letters or more. Its votes are the
singular NOUN tokens with a Gender feature. A form counts only when at least 50% of its
tokens, over all UPOS except PROPN, are NOUN: tagging noise (uma, agora, importante) does not
enter. A PROPN token does not count, because a capitalised noun (Lei, Tribunal) joins the
lowercase form.

Rules. The manual rules of data/noun_gender.json hold first and replace a generated rule of
the same suffix. A suffix of CANDIDATES is a rule when, over the forms that no longer rule claims, it
has at least 5 forms, at least 90% of its votes and at least 85% of its forms agree with its
majority gender. Candidates are tried longest first.

Entries. Let M be the gender of the larger vote and m the smaller. A form with 3 votes or
more and a minority share under 20% takes M, unless the rules already give M. A form with a
minority of 3 votes or more and a share of 20% or more is "Both", unless the rules give M.

All 25 files of the nine treebanks plus CINTIL are sources. Licences: CC BY-SA 4.0 (most),
CC BY (DANTEStocks, Porttinari), CC BY-SA 3.0 (PUD), CC BY-NC-ND 4.0 (CINTIL).

The script also writes tests/data/ud_noun_votes.tsv (form, Fem votes, Masc votes), the
fixture of the coverage test, and prints the held-out score: rules and entries built from
the train splits only, with the manual exceptions, scored on the dev and test splits.

Usage: TUGAMORPH_BENCH_CACHE=<dir> python3 scripts/gen_noun_gender.py
<dir>/r2.19/UD_Portuguese-*/*.conllu must exist.
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from benchmarks.datasets import UD_RELEASE, cache_dir  # noqa: E402
from tugamorph._nominal import gender_by, singular, suffix_gender  # noqa: E402

CANDIDATES = (
    "ície", "dade", "ção", "são", "agem", "tude", "ose", "gem", "ez", "eza", "ura", "ância",
    "ência", "ema", "oma", "grama", "ume", "or", "ismo", "mento", "ice", "ista", "ite", "ente",
    "ão", "ã", "z", "m", "s", "e", "a", "o")
LICENCE = ("Derived from the UD Portuguese treebanks, https://universaldependencies.org. "
           "Licences: CC BY-SA 4.0 (Alienista, Bosque, GSD, PetroGold, PortJur, PPrincipe), "
           "CC BY 4.0 (DANTEStocks, Porttinari), CC BY-SA 3.0 (PUD), CC BY-NC-ND 4.0 (CINTIL). "
           "Attribution to the treebank authors.")
MIN_LETTERS = 3
MIN_NOUN_SHARE = 0.5
MIN_VOTES = 3
MAX_MINORITY_SHARE = 0.2
MIN_MINORITY_VOTES = 3
MIN_RULE_FORMS = 5
MIN_RULE_TOKEN_SHARE = 0.9
MIN_RULE_FORM_SHARE = 0.85


def votes(paths):
    """Form -> Counter of Gender over singular NOUN tokens, and the number of forms with votes
    that the letter filter and the noun-share filter dropped."""
    counts = defaultdict(Counter)
    tokens, nouns = Counter(), Counter()
    for path in paths:
        for line in path.read_text(encoding="utf-8").splitlines():
            cols = line.split("\t")
            if len(cols) < 6 or not cols[0].isdigit():
                continue
            form = cols[1].lower()
            if cols[3] == "PROPN":
                continue
            tokens[form] += 1
            if cols[3] != "NOUN":
                continue
            nouns[form] += 1
            feats = dict(f.split("=", 1) for f in cols[5].split("|") if "=" in f)
            if feats.get("Number") == "Sing" and feats.get("Gender") in ("Fem", "Masc"):
                counts[form][feats["Gender"]] += 1
    plain = {form: c for form, c in counts.items() if len(form) >= MIN_LETTERS and form.isalpha()}
    kept = {form: c for form, c in plain.items() if nouns[form] / tokens[form] >= MIN_NOUN_SHARE}
    return kept, len(counts) - len(plain), len(plain) - len(kept)


def select_rules(counts, fixed):
    """[(suffix, gender, evidence)] chosen from the candidates, longest suffix first. The
    `fixed` manual rules take part in the claim of a form but are not part of the result."""
    rules = []
    fixed_suffixes = {r[0] for r in fixed}
    for suffix in sorted(set(CANDIDATES) - fixed_suffixes, key=lambda s: (-len(s), s)):
        fem = masc = fem_forms = masc_forms = 0
        for form, c in counts.items():
            if form.endswith(suffix) and suffix_gender(form, by_length(rules + fixed)) is None:
                fem, masc = fem + c["Fem"], masc + c["Masc"]
                fem_forms, masc_forms = (fem_forms + (c["Fem"] >= c["Masc"]),
                                         masc_forms + (c["Fem"] < c["Masc"]))
        gender = "Fem" if fem >= masc else "Masc"
        right, wrong = (fem, masc) if gender == "Fem" else (masc, fem)
        forms_right, forms_wrong = (fem_forms, masc_forms) if gender == "Fem" else (masc_forms, fem_forms)
        forms = forms_right + forms_wrong
        if forms >= MIN_RULE_FORMS and right / (right + wrong) >= MIN_RULE_TOKEN_SHARE \
                and forms_right / forms >= MIN_RULE_FORM_SHARE:
            evidence = (f"UD r2.19 singular NOUN forms, {gender} right/wrong: "
                        f"{forms_right}/{forms_wrong} forms, {right}/{wrong} tokens")
            rules.append((suffix, gender, evidence))
    return rules


def by_length(rules):
    return sorted(rules, key=lambda r: -len(r[0]))


def build(counts, rules, covered):
    base = {"exceptions": covered, "rules": rules}
    entries = {}
    for form, c in counts.items():
        total = c["Fem"] + c["Masc"]
        major = "Fem" if c["Fem"] >= c["Masc"] else "Masc"
        minor = c["Masc" if major == "Fem" else "Fem"]
        if form in covered or suffix_gender(form, rules) == major:
            continue
        if total < MIN_VOTES or (form.endswith("s") and singular(form) in counts
                                 and gender_by(singular(form), base)):
            continue
        if minor / total < MAX_MINORITY_SHARE:
            entries[form] = [major, c["Fem"], c["Masc"]]
        elif minor >= MIN_MINORITY_VOTES:
            entries[form] = ["Both", c["Fem"], c["Masc"]]
    return dict(sorted(entries.items()))


def table(counts, manual_words, fixed):
    """The generated rules and entries, and the rules (manual first) that decide."""
    rules = select_rules(counts, fixed)
    entries = build(counts, by_length(rules + fixed), manual_words)
    return rules, entries


def score(counts, data):
    """Token counts (right, both, wrong, none) of `gender_by` over `data`, the votes of
    `counts` being the gold."""
    n = Counter()
    for form, c in counts.items():
        predicted = gender_by(form, data)
        for gender, votes_ in c.items():
            key = ("none" if predicted is None else "both" if predicted == "Both"
                   else "right" if predicted == gender else "wrong")
            n[key] += votes_
    return n


def gender_data(rules, entries, manual_words, fixed):
    exceptions = {w: row[0] for w, row in entries.items()}
    exceptions.update(manual_words)
    return {"exceptions": exceptions, "rules": by_length(rules + fixed)}


def row(label, scored_on, n):
    total = sum(n.values())
    shares = " | ".join(f"{100 * n[k] / total:.2f}%" for k in ("right", "both", "wrong", "none"))
    return f"| {label} | {scored_on} | {total:,} | {shares} |"


def main():
    root = cache_dir() / UD_RELEASE
    paths = sorted(root.glob("UD_Portuguese-*/*.conllu"))
    manual = json.loads((ROOT / "tugamorph/data/noun_gender.json").read_text(encoding="utf-8"))
    manual_words = {w: g for group in manual["exceptions"] for w, g in group["words"].items()}
    fixed = [(r["suffix"], r["gender"]) for r in manual["rules"]]
    counts, short, noise = votes(paths)
    rules, entries = table(counts, manual_words, fixed)
    is_train = lambda p: p.name.endswith("-train.conllu")  # noqa: E731
    train = votes(p for p in paths if is_train(p))[0]
    held = votes(p for p in paths if not is_train(p))[0]
    t_rules, t_entries = table(train, manual_words, fixed)
    print(row("Rules and entries from all splits, with the manual entries", "all splits",
              score(counts, gender_data(rules, entries, manual_words, fixed))))
    print(row("Rules and entries from the train splits only, with the manual entries",
              "dev and test splits", score(held, gender_data(t_rules, t_entries, manual_words, fixed))))
    print("held-out rules:", " ".join(f"{s}:{g}" for s, g, _ in t_rules))
    head = {
        "source": f"UD Portuguese {UD_RELEASE} votes Fem/Masc: the entry [gender, Fem votes, Masc "
                  "votes] counts singular NOUN tokens of the form. Generated by "
                  "scripts/gen_noun_gender.py.",
        "licence": LICENCE,
        "rule": "The longest matching suffix rule decides. A form gets an entry when the rules "
                "give another answer or none: its gender when the minority holds under 20% of "
                "the votes, Both when the minority has 3 votes and 20% or more. A form needs 3 "
                "votes and at least 50% of its tokens tagged NOUN. A plural form has no entry when its singular has votes and the rules or the manual entries give it a gender.",
    }
    out = ROOT / "tugamorph" / "data" / "noun_gender_ud.json"
    rows = [json.dumps(head, ensure_ascii=False, indent=1)[:-2] + ",", ' "rules": [']
    rows += [f'  {{"suffix": {json.dumps(s, ensure_ascii=False)}, "gender": "{g}", "source": '
             f'{json.dumps(e, ensure_ascii=False)}}},' for s, g, e in rules]
    rows[-1] = rows[-1].rstrip(",")
    rows += [" ],", ' "entries": {']
    rows += [f"  {json.dumps(w, ensure_ascii=False)}: {json.dumps(r)}," for w, r in entries.items()]
    rows[-1] = rows[-1].rstrip(",")
    rows += [" }", "}"]
    out.write_text("\n".join(rows) + "\n", encoding="utf-8")
    json.loads(out.read_text(encoding="utf-8"))
    fixture = ROOT / "tests" / "data" / "ud_noun_votes.tsv"
    fixture.write_text("".join(f"{w}\t{c['Fem']}\t{c['Masc']}\n" for w, c in sorted(counts.items())),
                       encoding="utf-8")
    print(f"{len(paths)} files, {len(counts)} forms kept; dropped with votes: {short} by the letter "
          f"filter, {noise} by the noun-share filter; {len(rules)} rules, {len(entries)} entries -> {out}")


if __name__ == "__main__":
    main()
