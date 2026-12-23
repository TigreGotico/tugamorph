"""Mirandese verb morphology: the simple forms of a verb and the analyses of a form.

The forms come from rules with their sources: the Convenção Ortográfica da Língua Mirandesa
(1999) and Amadeu Ferreira's verb lessons (see docs/mwl.md and data/README.md). Import this
subpackage on its own: `import tugamorph` does not load it.
"""
from tugamorph.mwl._verbs import MwlAnalysis, analyze, conjugate, verb_forms

__all__ = ["MwlAnalysis", "analyze", "conjugate", "verb_forms"]
