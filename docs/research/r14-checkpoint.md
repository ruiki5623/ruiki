# R14 — typed knowledge abstraction and lossless factoring
2026-12-06. [Module](../../ruiki/abstraction.py), [tests](../../tests/test_abstraction.py), [actual test output](r14-test-output.txt).

R14 adds a separate declarative Knowledge IR pilot, not executable Skill IR. Each record carries ID, domain, typed expression tree, guards and source identifiers. Expressions use only mm and dimensionless ratio, with typed mul/div/add and literal/reference leaves. Deterministic structural normalization replaces leaves with typed slots while preserving repeated-leaf equality patterns. Records with identical normalized tree shape can share a template; original domain, guard and source metadata remain on each record. The encoder selects factoring only when it reduces canonical uncompressed JSON bytes including templates, references, bindings and comma overhead, against the same bundle structure with an empty template list. Reconstruction validates the tree and record schema, unique IDs and slot bindings. No semantic equivalence or applicability is inferred by matching shape. Guard/source strings are preserved metadata, not verified evidence or executable conditions.

Actual execution: Python 3.13.5 Linux container; isolated copies of the new module and test, `python -m unittest discover -s tests -v`: 14/14 methods passed in 0.151s. All corpora of 1, 2, 10, 100, 1000 generated records round-trip with equal canonical JSON. Committed source blob 294d6123fde3d0146ce32af85a18774e5a955ae4, test aa1b3addf9a509e0c50136829f042319b81e79ce, log 069cab9466fb1f5c8fb4cde9ade7185834c4ca41 match executed local files. Existing package regression tests were not rerun in this checkpoint.

## Size comparison
Synthetic corpus intentionally repeats the same scale/ratio tree across CAD, drawing and photo labels, with unique reference names, IDs and source IDs. All sizes are actual serialized bytes (UTF-8 compact sorted-key JSON); zlib level 9 applied separately to each complete bundle.

| Records | Flat JSON | Factored JSON | Flat + zlib | Factored + zlib |
|---:|---:|---:|---:|---:|
| 1 | 222 | 222 | 148 | 148 |
| 2 | 420 | 416 | 179 | 190 |
| 10 | 1986 | 1590 | 311 | 313 |
| 100 | 20076 | 15270 | 1610 | 1564 |
| 1000 | 205476 | 156570 | 15256 | 14610 |

At 1000 records, raw factoring saves 23.80%, but against zlib-compressed flat JSON the additional savings are only 4.23%. At 2 and 10 records, factoring worsens compressed storage. Do not interpret JSON bytes as tokens or memory usage. These numbers include record metadata and templates but not code, indexes, database overhead or ingestion/reconstruction cost. Structural reuse may still help executable composition/retrieval, which must be tested independently. Reproduction from repository root:
```python
import sys, zlib
sys.path.insert(0, 'tests')
from test_abstraction import corpus
from ruiki.abstraction import encode, pack
for n in (1, 2, 10, 100, 1000):
    r = corpus(n)
    a, b = encode({'templates': [], 'records': r}), encode(pack(r))
    print(n, len(a), len(b), len(zlib.compress(a,9)), len(zlib.compress(b,9)))
```

## Limits and next step
Standalone module not integrated into SQLite, retrieval, evidence lifecycle or runtime. No automatic extraction from prose, semantic relation inference, cross-domain execution, general anti-unification of differing internal operators, independent domain holdout, actual LLM/token/GPU/RAM measurements or competitor comparison. Synthetic corpus is deliberately repetitive; do not generalize savings to real knowledge. Raw format cost rule is not compressed minimum-description-length selection. In-memory objects may share references; no immutable snapshot or hostile-input security guarantee. Bounds: 1000 records, 64 expression nodes, depth 16; not a complete resource budget for arbitrary input. Source strings do not establish provenance validity. Next R15: explicit domain adapters and typed composition with negative-transfer checks, preserve evidence and guards, and test held-out domain instances without asserting shared shape implies transfer. No new runtime dependency.
