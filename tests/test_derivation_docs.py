"""docs/derivation.md carries the tables that scripts/gen_derivation_docs.py makes from the data."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_the_suffix_tables_are_fresh():
    result = subprocess.run([sys.executable, str(ROOT / "scripts" / "gen_derivation_docs.py"), "--check"])
    assert result.returncode == 0, "run python3 scripts/gen_derivation_docs.py"
