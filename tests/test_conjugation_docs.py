"""The examples of docs/conjugation.md run, and its generated block is fresh."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = (ROOT / "docs" / "conjugation.md").read_text(encoding="utf8")


def test_each_example_prints_its_comment():
    scope, checked = {}, 0
    for line in re.search(r"```python\n(.*?)```", PAGE, re.S).group(1).splitlines():
        parts = re.split(r"\s+# ", line)
        if len(parts) == 2:
            assert eval(parts[0], scope) == eval(parts[1], scope), line
            checked += 1
        elif line.strip():
            exec(line, scope)
    assert checked == 10


def test_the_generated_block_is_fresh():
    result = subprocess.run([sys.executable, str(ROOT / "scripts" / "gen_conjugation_docs.py"), "--check"])
    assert result.returncode == 0, "run python3 scripts/gen_conjugation_docs.py"
