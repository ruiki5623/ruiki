# R17 — profiling-led Python optimization (Rust deferred)
2026-12-06. [Optimized module](../../ruiki/abstraction.py), [exact R14 reference](../../experiments/r17-profile/reference.py), [benchmark](../../experiments/r17-profile/bench.py), [raw measurements](../../experiments/r17-profile/result.json), [parity tests](../../tests/test_optimization.py), [full regression output](../../experiments/r17-profile/test-output.txt).

Verified all 23 prior package/test Python blob hashes against the GitHub tree before editing. Profiled R14 pack on 1000 repeated synthetic records using cProfile: 0.165s profiled total, encode 6001 calls / 0.121s cumulative, shape 0.107s cumulative (overlapping; not additive). This is one profile, not representative end-to-end. Replaced per-leaf and per-template JSON keys in pack with validated structural tuples, preserving numeric representation via repr (including int versus float and signed zero). Cost calculation cancels identical metadata fields rather than serializing both whole records; key/separator overhead is 16 bytes plus bindings/index minus expression. Output schema unchanged. Existing public shape and validation retained.

Actual Linux container CPython 3.13.5, same synthetic R14 corpus and same machine, one warmup then seven timed calls per method/size, sequential reference then optimized. Input construction excluded. Separate single tracemalloc run per method for traced peak allocations, not RSS or total RAM. Samples and outliers retained in raw JSON. No confidence interval or randomized run order.

| Records | Reference median ms | Optimized median ms | Speedup | Reference traced peak bytes | Optimized traced peak bytes |
|---:|---:|---:|---:|---:|---:|
| 10 | 0.262955 | 0.148163 | 1.775x | 18560 | 13308 |
| 100 | 3.250997 | 1.413731 | 2.300x | 186231 | 102928 |
| 1000 | 27.731592 | 15.330538 | 1.809x | 897710 | 524169 |

1000-record median reduction 44.7%; traced allocation peak reduction 41.6%. One reference sample at 100 records was 71.233338 ms; median used, all samples retained. Canonical output compared byte-for-byte before timing. Four new parity tests cover 64 numeric pairs, 960 mixed seeded records in 12 batches, 104 records across 13 tree depths, and 100 Unicode/escaped-metadata records. Full package unittest: 72/72 passed in 12.639s (68 prior + 4 new). No proof for every possible input. New source and test/benchmark/output blobs checked against executed local files; original reference preserved verbatim.

Reproduce from repository root:
```sh
python experiments/r17-profile/bench.py
python -m unittest discover -s tests -v
```

Decision: keep this measured Python optimization; no Rust adoption at this gate. rustc/cargo and nvidia-smi absent in test container. Rust candidate X1 remains uncompiled; no native dependency added. This checkpoint profiles only pack, not SQLite retrieval, DAG execution, provider process memory, or inference. The repetitive synthetic corpus is not representative of general knowledge, and timing is subject to container load. No measured total-RAM/VRAM or 32 GB compatibility, Windows, real model, or competitive result. Preserve prior design goal of Python orchestration and native kernels only where whole-workload profiling supports them. Next R18: executable evaluation fixtures and same-model controls, real local endpoint and owner-machine preflight, then comparator runs when approved dependencies and compatible environment are available.
