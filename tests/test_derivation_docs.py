"""The generated block of docs/derivation.md equals the tables that scripts/gen_derivation_docs.py makes."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_the_generated_block_is_fresh():
    result = subprocess.run([sys.executable, str(ROOT / "scripts" / "gen_derivation_docs.py"), "--check"])
    assert result.returncode == 0, "run python3 scripts/gen_derivation_docs.py"
