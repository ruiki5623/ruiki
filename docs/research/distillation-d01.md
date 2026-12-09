# D01 — Distilled context principle (development candidate)

Sources inspected at pinned revisions:
- R255 OpenViking [context layers](https://github.com/volcengine/OpenViking/blob/2283a7cddede190ddc4d2a813bcf5b292f7a5ee1/docs/en/concepts/03-context-layers.md) and selected [sidecar code](https://github.com/volcengine/OpenViking/blob/2283a7cddede190ddc4d2a813bcf5b292f7a5ee1/openviking/storage/abstract_overview.py). Directory-level summaries are navigation hints, may lag changes. Ruiki requires exact current revision before recovery; no generated summary or upstream code reuse.
- R258 Caveman [recovery contract](https://github.com/JuliusBrussee/caveman/blob/c5fea1e0b4f1a619f1c92f0ca5faa78d746bff97/docs/technical/context-recovery.md) and selected [recovery client](https://github.com/JuliusBrussee/caveman/blob/c5fea1e0b4f1a619f1c92f0ca5faa78d746bff97/packages/pi-extension/src/recovery.ts). Recoverable source does not prove equal quality; hash is not authorization. No proxy, store or upstream code reused.
- R256 Awesome Harness Engineering [verification gates](https://github.com/ai-boost/awesome-harness-engineering/blob/8514a4c3c0ac746d95fe5cb141bfd970dec24c29/templates/VERIFICATION_GATES.md). Test invalid behavior, check subject and separate unmeasurable from success.

**Distilled principle:** expose only contract-relevant fields; keep source and revision independently recoverable; never drop required constraints; fail closed on schema, scope or freshness mismatch; compare with unmodified baseline.

Existing R27 already has exact-key snapshot, deduplication, preview confirmation and stale checks. Do not duplicate these in production. D01 is an isolated standard-library experiment for one synthetic schema, not a new runtime. Only explicitly designated fixture diagnostic padding is deferred; it is not safe to classify arbitrary diagnostic text as irrelevant. Source stays in caller memory. No new database, no automatic retention, no claim of access control from a hash or boolean.

Run:
```
python -B -m ruiki.distill_d01
python -B -m unittest discover -s tests -v
```

Predeclared development gates: 4/4 fixture oracles; exact recovery for 3 projected records; full pass-through for one short record; reject missing guards/units, unknown schema, stale revision/content, scope mismatch, unapproved recovery and tampered preview. Initial serialized bytes must decrease. No claim about total bytes if recovery is requested, actual tokens, latency, safety or generalization. Next independent real-model experiment must compare raw vs projected plus retrieval cost, using separate public development tasks and no changes to frozen acceptance criteria.

Status: implementation candidate; CI and owner acceptance separate. No integration, dependency, model call, live data, holdout access or promotion.
