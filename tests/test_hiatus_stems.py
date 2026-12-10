"""The list of verbs with a hiatus (tugamorph/data/hiatus_stems.tsv) and its generator."""
import re
import subprocess
import sys
from pathlib import Path

import pytest

from tugamorph._conjugate import _hiatus_table
from tugamorph._verbs import _ALL_INFINITIVES

ROOT = Path(__file__).resolve().parent.parent
ROWS = [line.split("\t") for line in (ROOT / "tugamorph" / "data" / "hiatus_stems.tsv").read_text(
    encoding="utf8").splitlines() if not line.startswith("#")]


def test_the_committed_file_is_the_output_of_the_script():
    pytest.importorskip("tugalex")
    result = subprocess.run([sys.executable, str(ROOT / "scripts" / "gen_hiatus_stems.py"), "--check"])
    if result.returncode == 2:
        pytest.skip("the UD cache or the Priberam pages of the papers library are missing")
    assert result.returncode == 0, "run python3 scripts/gen_hiatus_stems.py"


def test_every_row_names_an_infinitive_a_source_and_a_stem_of_that_infinitive():
    assert len(ROWS) == len({row[0] for row in ROWS})
    for infinitive, stem, source in ROWS:
        assert infinitive in _ALL_INFINITIVES and source
        if stem:
            plain = stem.translate(str.maketrans("íú", "iu"))
            assert infinitive[:-2] == plain and stem != plain and re.fullmatch(r"[a-zà-ú]+", stem)


def test_the_conjugator_reads_the_rows_with_an_accent():
    assert _hiatus_table() == {infinitive: stem for infinitive, stem, _ in ROWS if stem}
    assert _hiatus_table()["saudar"] == "saúd"
