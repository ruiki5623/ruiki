# R26 corrective checkpoint 02 — P0 regression and longitudinal collector

Status: DEVELOPMENT / NOT_ACCEPTED. Holdout remains private and unopened. No merge.

## Verified regression results

The regression-only commit `3c810f2e69791773981279a0a411727c32c085fb` failed as expected in Windows and Linux CI (run 47637336951): 2 assertion failures and 2 errors on the four new interaction tests. Failure evidence includes an empty retained history after abstention, VALUE for null inputs, rejected clarification schema, and failure to offer a missing-input recovery.

The corrected commit `17cc6c1a1f632835ebdddf121f8e17ebfff48c68` passed both CI jobs (run 47637441573): 221 tests, 201 passed and 20 skipped on each platform. All five new interaction tests passed, including the actual bounded loopback worker test. The platform-specific memory test is one skip; crypto/recovery tests remain separate. These are mocked-model/software regressions, not evidence of actual model accuracy.

## P1 corrective boundary

Added short instructions to respect requested exact visible answer format and explicitly state unavailable information without pretending to retrieve or verify it. This addresses the observed E02 output-format violation without rewriting model output or inserting an oracle answer. It is a prompt-level hypothesis, not an asserted fix for hallucination. P0 changes already distinguish conversational label acknowledgements from external actions and provide explicit missing-input clarification. No general fact-verification or external execution feature has been introduced.

## R26-E01 longitudinal public-task evaluation

The separate `scripts/evaluate_r26.py` and `R26.cmd` preserve the R25 E02 runner and rubric. The collector reuses E02 schedule and thresholds, including 48 quality runs, 120 timing runs, two warmups, 30-second per-turn deadline, 512 output-token cap, temperature zero and context 2048. It pins the manifest SHA-256 to the original E02 report and verifies the preserved R25 Core, server and model against the original configuration. The candidate Core has a distinct digest and is recorded independently. Collection uses the extracted candidate source with the existing baseline runtime/model. Both arms keep the shared bounded HTTP observer. Candidate nonexecuting responses use the same renderer/session logic as the shell. An unexpected calculation is not granted confirmation; only the predeclared exact synthetic proposal may execute. No real data, external actions, retries or automatic acceptance.

Default launcher is plan-only. After final CI and owner approval, run `R26.cmd --interactive` and type `APPROVE R26-E01`. Use the existing R25 installation, not a new installation. The results are a fresh Raw vs R26 comparison on public development tasks with historical R25 E02 as context, not a simultaneous R25/R26 comparison or independent generalization test. Same frozen E02 rubric, X/Y and coverage apply to the fresh Raw/candidate comparison. Keep reports and original baseline separately. No selective reruns.

P2 prompt overhead optimization is deferred until candidate measurements; adding instructions may increase input tokens. Measure the effect before compressing or replacing prompts. Actual GPU offload remains unobserved in prior reports; do not infer it. The sealed holdout protocol and paired R25/R26 evaluator remain a separate gate before independent assessment. Do not open the holdout for development or tune the frozen snapshot after evaluation.

Final collector regression and owner-machine validation are separate from the verified P0 CI run. No new real-model results exist.
