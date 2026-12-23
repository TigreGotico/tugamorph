# Quickstart

<!-- agent-hint
covers: how to analyze words and export the result
source: tugamorph/_analyzer.py, tugamorph/_model.py
generated: no
verify: python -c "import re,sys,subprocess as s,textwrap as w; t=open(sys.argv[1]).read(); b=lambda k: ''.join(w.dedent(x) for x in re.findall(r'^ *\x60{3}'+k+r'\n(.*?)^ *\x60{3}',t,re.S|re.M)); f=lambda p: p.stdout+'FAILED'*bool(p.returncode); r=lambda *c: f(s.run(c,capture_output=True,text=True)); sys.exit(r(sys.executable,'-c',b('python'))!=b('text') or any(r('bash','-c',c).split()!=re.sub('(?m)^# ','',o).split() for c,o in re.findall(r'(?m)^(\w.*)\n((?:# .*\n)+)',b('bash'))))" docs/quickstart.md
see: analysis.md
-->

Make one analyzer and call `analyze` for each word.

## Example

```python
from tugamorph import PortugueseMorphAnalyzer

analyzer = PortugueseMorphAnalyzer()
result = analyzer.analyze("extraordinariamente")

print(result.root)
print(result.prefixes)
print(result.suffix)
print(result.phonology.syllables)
```

```text
ordinaria
[('extra', <PrefixCategory.POSITION: 3>)]
('mente', <SuffixCategory.ADVERB: 1>)
['ex', 'tra', 'or', 'di', 'na', 'ri', 'a', 'men', 'te']
```

## Steps

1. Install the package.

   ```bash
   uv pip install --prerelease=allow tugamorph
   ```

2. Call `segment` when you want only the segmentation.
3. Call `analyze_batch` for a list of words.

   ```python
   from tugamorph import PortugueseMorphAnalyzer

   analyzer = PortugueseMorphAnalyzer()
   for r in analyzer.analyze_batch(["desfazer", "infelizmente", "disseram"]):
       print(r.original, "->", r.segmentation_str())
   ```

   ```text
   desfazer -> [des]-[faz]-[er]
   infelizmente -> [in]-[feliz]-[mente]
   disseram -> [disseram]
   ```

   `disseram` is one morpheme because the table of irregular verb forms holds it. Its lemma is `dizer`.

4. Pass the part of speech in `pos_tag` when you know it. It decides between a verbal reading and a suffix reading.
5. Export the result with `to_feature_dict()`, `to_feature_vector()` (17 numbers) or `to_json()`.

---
[Home](index.md) · [Analysis →](analysis.md)
