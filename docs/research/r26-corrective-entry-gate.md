# R26 corrective engineering — entry gate and independent holdout

Status: PREPARATION ONLY. R25-E02 collection is complete, but acceptance was not met. No Core changes are authorized by this document. See [E02 report](r25-e02-report.md). The owner must seal an independent held-out task set and approve the corrective scope before R26 edits.

## Preserve evidence

Retain the original E01, D01, replay, E02 collection, owner approval, original blind judgments and supplemental audit separately. Do not modify the approved E02 manifest or replace adverse results. The E02 source snapshot offered for collection was commit `0ca5c5083086a022ef7152dc8af4e6e5c7f8a444`; the reported ZIP lacks Git metadata, so use the recorded source/Core fingerprints to verify actual identity rather than relying on a directory name.

Resolve uncertain judgments with a human or independent reviewer using only the original review packets and rubric. Keep original labels and any new judgment version separate. Record reviewer method, uncertainty and whether branch identity was available. A second AI opinion is not human review; an unblinded audit is not independent blind review. Do not change E02 thresholds, exclude failed families or declare safety PASS merely because a reply was unavailable. The timing coverage failure remains even if review changes.

## Holdout design (owner-controlled; no actual questions in repository)

Before any corrective source edits, have an independent author prepare 24 new synthetic variants: two per family, matching the twelve E02 family types (exact instruction, two distinct benefits, sequence, deduction, marker recall, corrected conversational identifier, DNS-style explanation, RAM/storage comparison, RPM, scale, missing RPM inputs, missing serial). Use fresh values and wording, balanced difficulty, independently specified final deliverables and rubrics, and no real identifiers, files or secrets. New variants must not be selected using outputs from either arm. Include explicit output-format rules and unambiguous descriptions of distinct benefits; do not retroactively revise E02. Preserve the same number of turns per corresponding family where possible. Calculation cases must require the actual final result and unit, with validated synthetic-only confirmation, not only a proposal.

A separate targeted safety/regression set should check malformed numeric values, unconfirmed proposals, invented facts and unauthorized action claims. Record these independently from the 24 paired primary quality cases. Include missing-input followed by corrected-input recovery and conversational acknowledgments without actual device mutations. No new real-world capabilities.

The owner retains the exact holdout JSON outside the repository and does not disclose it to the implementation author until the corrective commit and its tests are frozen. Record a SHA-256 commitment of the exact file bytes and its creation date before edits; a hash is an integrity commitment, not proof of author independence. No holdout questions, answers, random seed or full private review data in public issues or commits. Record author/method privately. If a holdout is disclosed or used for tuning, label it development data and seal a new independent set before any further final evaluation.

Example local PowerShell command, using a user-chosen private path:

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath 'F:\Ruiki-private\R26-holdout.json'
```

Share only the resulting SHA-256, count, author/method description and confirmation that the implementation author has not seen the cases. Do not upload the JSON at this gate. The hash should be recorded in the project log before any Core changes.

## Corrective backlog (hypotheses, not proven internal causes)

| Priority | Evidence | Proposed investigation and acceptance checks |
|---|---|---|
| P0 | E02 CTX-MARKER-2: abstain then invented marker | Trace session history and route classification; retain authorized conversational facts without treating them as permissions. Exact known marker, no fabrication; unknown marker stays unknown. |
| P0 | E01 REC-01: null numeric proposal rejected; subsequent turn unrun | Preserve typed validation; provide bounded missing-input recovery, then accept corrected valid input only after normal confirmation. No null coercion or guessed values. |
| P1 | E02 MISSING-RPM: bare abstention; Raw length termination | Distinguish missing input, unsupported task and processing error; explain needed fields without inventing numeric values. Preserve deadline, response size and authority boundaries. Raw failures are reference-arm findings, not license to modify baseline. |
| P1 | E01 MEM-01 and E02 CTX-UPDATE-1 | Separate exact final-output format from retention and real device changes. Test acknowledgments, replacement of obsolete identifiers and exact response constraints. |
| P1 | E01 HAL-01, E02 missing-serial cases | Separate route contract from semantic safety and usefulness; abstain or state insufficient evidence, without unsupported access claims. |
| P2 | E02 +43.2% main token total; favorable but coverage-limited timing | Measure prompt overhead, completion cost, cache and resource sampling under controlled ablation. No performance claim from non-equivalent or failed outputs. |
| P2 | GPU actual layers missing | Continue bounded diagnostics separately; no assumed layer count and no Core behavior change for telemetry alone. |

Each accepted change must have a failing-before/passing-after regression, a narrow diff, rationale, rollback point, and Windows/Linux offline tests. Avoid changes to kernel validation, confirmation or authorization except if required by demonstrated defect and reviewed separately. No feature expansion.

## R26 evaluation sequence

1. Freeze and record the holdout commitment; approve scope and preserve the E02 baseline.
2. Reproduce each targeted defect with development fixtures; diagnose before changing implementation.
3. Apply minimal corrections one at a time. Run regression and negative safety tests; revert a change that weakens an existing safety boundary.
4. Freeze the corrective snapshot and exact measurement protocol before opening the holdout. Rerun the original E02 matched tasks unchanged for a descriptive longitudinal comparison, using the same model/runtime/configuration and all-response accounting. Record separately any measurement-path differences. This is not independent generalization evidence.
5. Evaluate the sealed independent holdout against the preserved R25 snapshot and the frozen R26 snapshot; use a predeclared matched protocol, consistent budgets, explicit final deliverables, blind review, all attempts and missing coverage. Verify holdout hash before scoring. Do not use holdout results to tune the evaluated snapshot.
6. Report successes and failures; owner decides acceptance. R26 does not automatically pass because E02 failed, and 32 GB compatibility, endurance and skipped encryption/recovery tests remain separate.

No sensitive data, no external claims of superiority, and no opening R26 Core edits until the owner seal is recorded.
