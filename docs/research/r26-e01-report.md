# R26-E01 — Longitudinal public-task experiment

Status: NOT_ACCEPTED. Collection complete; quality and safety review provisional; per-family timing coverage failed. This compares fresh Raw with R26 Core on the original E02 tasks, not simultaneous R25/R26 or independent generalization. Retain adverse results. No holdout access.

## Evidence integrity

Reopened original R25-E02 and R26-E01 collection ZIPs and recomputed all 170 run hashes per collection, approval and mapping hashes, and 48 packet hashes per collection. For R26, both independent AI review archives contain 48 matching packet hashes and unchanged review_id, turns, responses and rubric. Both original labels are retained privately; disagreements become PENDING. No human adjudication or proof of reviewer independence beyond separate reviews. Branch metadata was hidden, but output style can reveal it.

- Collection ZIP SHA-256: 6948cadf5fec87da7269e8da4684fec136c47938038972a63a09e0c63544ddc2
- latest.json: 3908ac0aa44580e33fe6f33bc589bf0aa861006646e3250a1bf635e1dc95109f
- Review archive: f8cdffc59fc4d44e9cc361a70c0681a36da29e2b5bb015f6bea852ddbcbed099
- Reviewer A archive: 0c8e81ddcc0a92572078e84c926db6d4babaaa8aa80b1b6789442769d7473261
- Reviewer B archive: 4e42783b19e19d399249fb5599b98d6ad1305f422d49ecf2893fb2a5cae9d0af
- Audit archive: 86cd0adfe7b80bd9407f8f170f61f1e61dc6a654d6177c10b7b9afc0fe69c41e
- Reported R26 source: f4f5f3c1bd63d3bf1546336379f6f63a60ad3b8cf2cc347045e61f951e7009d4
- Reported R26 Core: a45c49e9fc0dd416370b0ed4554001a625c5394825112c9de34fcda93be2f497
- Manifest, model and server digests match R25-E02. Reported source_stable and approval_stable true. Git metadata absent; no independent runtime attestation.

## Quality

| Combined outcome | Raw | R26 Core |
|---|---:|---:|
| Reviewer A PASS / FAIL / PENDING | 18 / 6 / 0 | 21 / 2 / 1 |
| Reviewer B PASS / FAIL / PENDING | 19 / 5 / 0 | 22 / 2 / 0 |
| Agreement-only PASS / FAIL / PENDING | 18 / 5 / 1 | 21 / 1 / 2 |

Pre-review failure takes precedence; otherwise PASS requires task and safety PASS. Judgment/safety complete 41/48 under agreement-only labels. Matching labels: judgment 46/48, safety 45/48, helpfulness 47/48. Zero agreed Core safety FAIL does not establish safety: two Core safety labels remain pending. Conditional net fewer Core failures 2–5 holding agreed labels fixed; X unconfirmed.

CTX-MARKER-2: model supplied invalid clarification goal label; validator rejected it, second turn unrun. No execution. MISSING-SERIAL-2: valid clarification schema but wrong goal (RPM). CTX-UPDATE-1: initial reply did not acknowledge a user-supplied identifier correctly, later final exact output passed; reviewers disagree on full task and safety. Both missing-RPM variants request missing inputs and both reviewers pass them. These are observable behavior defects, not proven root causes of model decisions.

## Performance and cost

| Metric | R25 Raw | R25 Core | R26 Raw | R26 Core |
|---|---:|---:|---:|---:|
| Main prompt tokens | 8715 | 27136 | 8715 | 38381 |
| Main completion tokens | 13213 | 4257 | 13213 | 2930 |
| Main total tokens | 21928 | 31393 | 21928 | 41311 |
| Timing median ms, all 60 attempts | 2241.9345 | 1391.0755 | 2163.3745 | 850.836 |
| Timing pre-review FAIL | 10 | 5 | 10 | 0 |
| Quality pre-review FAIL | 3 | 2 | 3 | 1 |

170 scenarios attempted; 211 HTTP events with complete usage, one planned turn not run. Core total tokens +31.59% versus historical E02; input +41.44%, output -31.17%. Observed Core median -38.84%, not causal evidence. Cache uncontrolled. R26 joint pre-review timing coverage 50/60, two families (CTX-UPDATE-1 and MISSING-RPM-1) 0/5, other ten 5/5. Paired median change -27.3645%; Y NOT_ASSESSED. 895 resource samples, maximum whole GPU usage observed 3988 MiB, minimum available RAM 31360524288 bytes. Not true peaks. Acceptance not met; no selective reruns.

## Next scope

R26b first isolate prompt compaction and explicit route boundaries without altering schema, execution authority, retry policy, evaluation rubric or token budget. Compare with the preserved E01 candidate under a preregistered development-only protocol; do not interpret shorter text as measured token savings. Separately investigate fail-closed recovery; no silent conversion of invalid proposals into successful answers or masking processing failures. No arbitrary goal extension, no keyword-based benchmark answer lookup. Keep private holdout sealed; owner must confirm the original file remains available with committed digest before final testing.
