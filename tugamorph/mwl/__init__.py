"""Mirandese verb morphology: the simple forms of a verb and the analyses of a form.

The forms are the Verbix conjugations on sendim.net, with the archive counts of Sendim em Linha
(see data/README.md). Import this subpackage on its own: `import tugamorph` does not load it.
"""
from tugamorph.mwl._verbs import MwlAnalysis, analyze, conjugate, verb_forms

__all__ = ["MwlAnalysis", "analyze", "conjugate", "verb_forms"]
