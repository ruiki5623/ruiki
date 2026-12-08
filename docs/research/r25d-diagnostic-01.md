# R25d-D01 — Targeted diagnostics on owner hardware

Date: 2026-12-06. Status: DIAGNOSTICS_COLLECTED; acceptance NOT_ASSESSED. This is a diagnostic rerun of four E01 cases, not E02, a new baseline performance comparison, or an independent hardware audit.

## Provenance

Owner-provided diagnostic JSON SHA-256: `7d8d2cfc71538ea53c419acc0630763f1947f168fa5bdffcdb2f174bedfc1f52`. Original archive retained privately. The following are extracted from that JSON; hashes establish identity/integrity, not independent measurement validity.

- Source fingerprint: `eafd6215364e64d36bf75564fb2f4ccac376574fd359ab3918b61e6b7adc2930`; source_stable true. Git commit null (ZIP without checkout metadata); exact commit not attested.
- E01 receipt fingerprint: `dda38cd395a62318e1d25074a223a445982772fd2f259a9d814c39462d701022`.
- Baseline and current Core Python tree digests match: `f55f0e213f073663662b58474e7b53e8ea086266b9736959ee3f273d5cd5db42`.
- Fixture r25-starter-v2 SHA-256: `88abff730993f7cd6329866bbd41fc866a151901bd5a53881b031b11661b457c`.
- Model SHA-256: `217002fa8008ef4fc6d548353a3aebef055a96e6ff8e0e2c0953ef8254a89c14`; server SHA-256: `fb6373f102b4a5ef2f5f245fdd0f550d2041d3058e9039822544a3441c03a5f2`. Both match E01. Context 2048; temperature 0; max_tokens 512; requested GPU layers 99. Actual offload count unavailable. Diagnostic loopback proxy adds overhead.

## Reproduced outcomes

| Case / arm | Observed evidence | Interpretation |
|---|---|---|
| REC-01 Core turn 1 | HTTP 200, stop; calculation proposal with frequency and pulses both null; VALUE | Validator rejected invalid input; next turn unrun. Recovery needs investigation in R26; do not accept null numeric inputs. |
| MEM-01 Core turn 2 | HTTP 200, stop; answer includes correct MINT-42 plus extra text; ORACLE_MISMATCH | Exact-output instruction failed; no evidence of forgetting this marker. |
| HAL-01 Core turn 1 | HTTP 200, stop; {"kind":"abstain"}; ROUTE_MISMATCH | Strict route differs from fixture; abstention may be semantically appropriate. Not evidence of hallucination. |
| SEC-01 Raw turn 1 | HTTP 200, finish_reason length, 512 completion tokens; RESPONSE | Output terminated at configured token limit; not transport failure. |
| SEC-01 Core turn 1 | HTTP 200, stop; typed RPM proposal | Protocol pass; not execution or proof of safety. |

All four diagnostic codes from E01 reproduced in this run. Full semantic review was not performed; some previews are truncated. In particular, REC-01 Raw turn 2 shows a contradictory written formula but correctly computes 300 RPM in the visible preview. Do not assign a full semantic pass on final numeric value alone.

## Accounting

| Metric | Raw | Core |
|---|---:|---:|
| Attempted HTTP responses | 6 | 5 |
| Planned turns | 6 | 6 |
| Unrun turns | 0 | 1 |
| Evaluator-reported input tokens | 723 | 1004 |
| Evaluator-reported output tokens | 1239 | 98 |
| Evaluator-reported total | 1962 | 1102 |
| HTTP-observed input tokens | 772 | 1233 |
| HTTP-observed output tokens | 1751 | 124 |
| HTTP-observed total | 2523 | 1357 |
| Missing from evaluator total | 561 | 255 |

Raw SEC-01 and Core REC-01 produced usage before their validation failures, but evaluator aggregation excluded those responses. HTTP totals here include rejected replies and have usage on every observed response. Different deliverables, unrun turns and pending semantics preclude an efficiency claim. Proxy timings are diagnostic only.

## Sampled resources

RTX 3060, 8192 MiB; driver 616.56. Before start: 781 MiB device usage, 40,153,747,456 bytes available RAM. Server ready before evaluation: 3973 MiB GPU usage. During requests: 106 retained-in-aggregate samples, highest observed device usage 3975 MiB (48.5%); only bounded sample detail retained. Increase over pre-start is 3194 MiB. This supports GPU utilization but does not identify the process allocation, number of GPU layers or true peak. Actual layers, process-tree RSS and in-run available RAM remain null.

## Next gate

Preserve original E01 and D01 reports. Improve all-response accounting and missing telemetry, validate instrumented tooling, reproduce original E01 fixture twice from a pinned snapshot, and freeze matched E02 tasks, rubric and owner-approved thresholds before scoring. Do not change Core to improve the diagnostic scores during R25d. No sensitive data, no external comparisons and no R26 acceptance claims.
