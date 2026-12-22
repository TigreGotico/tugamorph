"""The licence that the package metadata, the licence file and the README give."""
from importlib.metadata import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_metadata_gives_the_licence_expression_and_file():
    meta = metadata("tugamorph")
    assert meta.get("License-Expression") == "Apache-2.0"
    assert meta.get_all("License-File") == ["LICENSE"]


def test_readme_names_the_licence_of_the_metadata():
    section = (ROOT / "README.md").read_text(encoding="utf-8").split("## License", 1)[1]
    assert "Apache-2.0" in section
    assert "MIT" not in section
