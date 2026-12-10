"""Write the tables of docs/derivation.md from tugamorph/data/derivation.json.

Usage: python3 scripts/gen_derivation_docs.py [--check]
--check exits with status 1 when the page differs from the data.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "docs" / "derivation.md"
START, END = "<!-- derivation-tables:start -->", "<!-- derivation-tables:end -->"
KINDS = {"derivation": "Derivation", "gentilic": "Gentilic", "toponym": "Place name"}


def cite(source):
    return source if isinstance(source, str) else source["cite"].split(" (")[0]


def table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "| " + " | ".join(":---" for _ in header) + " |"]
    lines += ["| " + " | ".join(str(c).replace("|", "/") for c in row) + " |" for row in rows]
    return "\n".join(lines)


def render(data):
    rows = [[f"-{r['suffix']}", KINDS[r["kind"]], r["pos"], "/".join(r["base_pos"]), r["gloss"],
             ", ".join(r["trim"]), cite(r["source"])] for r in data["rows"] if not r["attested_only"]]
    attested = [[f"-{r['suffix']}", KINDS[r["kind"]], r["pos"], "/".join(r["base_pos"]), r["gloss"]]
                for r in data["rows"] if r["attested_only"]]
    rules = [[f"`{i}`", r["description"], cite(r["source"])] for i, r in data["rules"].items()]
    exceptions = [[e["base"], f"-{e['suffix']}", e["form"], e["note"], cite(e["source"])]
                  for e in data["exceptions"]]
    return "\n\n".join([
        "### Suffixes with a source",
        table(["Suffix", "Kind", "Result", "Base", "Meaning", "Trimming rules, in order", "Source"], rows),
        "### Suffixes without a source for generation",
        "The analysis reads these. `derive` makes them only when the caller names the suffix.",
        table(["Suffix", "Kind", "Result", "Base", "Meaning"], attested),
        "### Trimming rules",
        table(["Rule", "Effect", "Source"], rules),
        "### Attested forms that the rules do not give",
        table(["Base", "Suffix", "Form", "Note", "Source"], exceptions),
    ])


def main():
    data = json.loads((ROOT / "tugamorph" / "data" / "derivation.json").read_text(encoding="utf8"))
    text = PAGE.read_text(encoding="utf8")
    head, rest = text.split(START)
    tail = rest.split(END)[1]
    new = f"{head}{START}\n\n{render(data)}\n\n{END}{tail}"
    if "--check" in sys.argv:
        sys.exit(0 if new == text else 1)
    PAGE.write_text(new, encoding="utf8")


if __name__ == "__main__":
    main()
