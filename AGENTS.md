# AGENTS.md — tugamorph

Rule-based morphological analyzer for Portuguese. Segments words into prefixes, roots, suffixes, verbal inflections, and clitics, and emits structured analyses (dataclass, feature dict, 17-dim vector, JSON) for NLP pipelines and linguistic research.

## Setup

```bash
pip install -e .
```

The standard library plus `silabificador`, which a plain install pulls in and
which carries syllabification and stress (Python 3.11+).

## Test

```bash
python -m unittest discover tests -v
```

~250 tests in `tests/test_pt_morphology.py` covering character features, prefix/suffix extraction, the full verbal paradigm, irregular verbs, clitics (enclitic + mesoclitic), compounds, phonology, feature export, POS disambiguation, and regression cases.

## Lint/Typecheck

None configured.

## Layout

- `tugamorph/__init__.py` — the public API: it re-exports the public names of the private modules below.
- `tugamorph/_model.py` — enums (`MorphemeType`, `PrefixCategory`, `SuffixCategory`, `StressPattern`, `CliticPosition`) and dataclasses (`Morpheme`, `CliticInfo`, `VerbalAnalysis`, `PhonologicalFeatures`, `MorphologicalAnalysis`, `AnalysisConfig`).
- `tugamorph/_affixes.py` — `PREFIX_TABLE`, `SUFFIX_TABLE` and `CLITIC_TABLE`.
- `tugamorph/_verbs.py` — the verb table read from `tugamorph/data/verb_paradigms.json` (made by `scripts/gen_irregular_paradigms.py`), `VERBAL_ENDINGS`, `TAGGED_VERBAL_ENDINGS`, `IRREGULAR_STEMS` and `IRREGULAR_STEM_ENDINGS`. `tugamorph/_infinitives.py` is made by `scripts/gen_infinitives.py`.
- `tugamorph/_conjugate.py` — `conjugate`, `verb_forms` and `NoParadigm`: the simple forms of a verb, from `tugamorph/data/verb_cells.tsv` (made by `scripts/gen_irregular_paradigms.py`) and the verb classes of Cunha & Cintra; the verbs with an accented hiatus are in `tugamorph/data/hiatus_stems.tsv` (made by `scripts/gen_hiatus_stems.py`). Docs: `docs/conjugation.md`.
- `tugamorph/_lexicon.py` — letter classes, part-of-speech sets, diminutive data and closed-class words.
- `tugamorph/_analyzer.py` — `PortugueseMorphAnalyzer`, `lemmatize_word`, `is_past_participle` and the optional tugalex word list (`_lexicon_words`, which tests patch on this module).
- `benchmarks/` — UD treebank benchmark (`python -m benchmarks.run`, then `python -m benchmarks.report`); results in `benchmarks/results/`, page `docs/benchmarks.md`.
- `tugamorph/version.py` — semver block managed by gh-automations.
- `tests/test_pt_morphology.py` — single unittest module.
- `setup.py` — packaging.

Entry points: none. This is an importable library, not an OVOS/OPM plugin or skill — no entry-point group is declared.

Public API: `PortugueseMorphAnalyzer`, `AnalysisConfig`, plus the module-level data tables which are intended to be extended in place (`PREFIX_TABLE.append(...)`, `analyzer._irregular_whole_words[...]`, `analyzer._prefix_block_stems[...]`).

## Conventions (Org hard rules)

- Branches: `dev` (work) and `master` (stable). NEVER `main`.
- Never edit `tugamorph/version.py`. gh-automations bumps semver from conventional-commit prefixes (`feat:`, `fix:`, `feat!:`).
- New repos private by default; do not make a source repo public without asking.
- Commit identity: JarbasAi <jarbasai@mailfence.com>.
- Reference `OpenVoiceOS/gh-automations` reusable workflows at `@dev`.
- No Neon / `neon-*` references.
- No meta-commentary in docs/commits/code (no history, no dates, describe current state only).
- CI is provided by OpenVoiceOS/gh-automations reusable workflows.

## Gotchas

- Editing the lexical tables is the normal extension path. The tables are shared objects: `tugamorph.PREFIX_TABLE` and `tugamorph._affixes.PREFIX_TABLE` are the same list.
- Analysis is single-best-parse and heuristic — no ambiguity modeling, no full lemmatization. A verb lemma comes from the verb table `tugamorph/data/verb_paradigms.json` (15 irregular verbs, from Priberam) or from a regular ending whose infinitive is in `tugamorph/_infinitives.py`; see `docs/api.md`. The pipeline is ordered: irregular whole-word lookup short-circuits first, then clitics, compounds, prefix stacking, irregular stems, suffix vs verbal ending (longest-match-wins), root extraction, phonology.
- Suffix-vs-verbal ties: longest match wins; equal-length ties default to verbal. A caller-supplied `pos_tag` overrides this via `pos_disambiguate`.
- The prefix blocklist (`_prefix_block_stems`) is manually curated; uncommon words may get false prefix splits.
- Syllables, stress index and stress pattern come from silabificador, a required dependency.
- European Portuguese focus; BP-specific morphology is not specially annotated.
