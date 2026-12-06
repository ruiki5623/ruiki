# R26 corrective work — development checkpoint 01

Status: DEVELOPMENT / NOT FROZEN / NOT ACCEPTED. Start authorized by owner acknowledgement on 2026-12-06 of the proposed corrective workflow. Holdout digest was committed before these changes (see [commitment](r26-holdout-commitment.md)); the implementation has not inspected the private file. Its exact content/count/authoring details have not been independently verified. Do not claim independent generalization until the entry metadata and later byte verification are complete.

The R25 branch remains intact at 7d03b4f6b94a1f3f633ec8a248c614f9db14e27f. Work is isolated to r26/corrective, draft PR #3. No merge or new features. The original E02 collector, manifest, review rules and artifacts are preserved.

## First corrective hypotheses

- **P0 session retention**: source inspection shows that the R25 shell saves only successful answer turns, not abstentions. The E02 report documents a lost/invented marker after abstention; the omission is a plausible contributor, not proof of the entire hallucination mechanism. Development regression uses an unrelated synthetic marker and a mock route, inspecting actual retained history. R26 records validated non-executable visible responses, including abstentions and clarification, with the original user message. History remains bounded, volatile, unverified and not authority. Prompt clarifies that acknowledgment of conversational labels is not an external action and that unknown identifiers must not be invented. Real-model accuracy remains untested.
- **P0 missing parameters**: a strict calculation-shaped reply containing explicit null fields previously reached typed validation and failed. R26 normalizes only known goals with exact input keys, explicit nulls and otherwise valid non-null types into a non-executing clarification; no guessed value or merged historical input. Explicit clarification has a strict whitelist schema. The renderer asks for missing inputs and resubmission of all parameters (Vietnamese wording with technical field names). Other invalid input shapes, extra keys and invalid non-null values still fail. A corrected executable proposal must pass existing validation and explicit confirmation. Explicit note recall remains answer/abstain only.

Regression-first commit: 3c810f2e69791773981279a0a411727c32c085fb.
Correction: 7fa31fcb3a6d761b645ff88755152760689d3a86.
Worker/loopback regression: 17cc6c1a1f632835ebdddf121f8e17ebfff48c68.
Rollback point: R25 baseline branch/commit above, or revert the narrow correction commit and its R26-only tests together. Kernel, memory trust and confirmation interfaces are not changed.

## Next gates

Confirm CI for test-only and corrected snapshots; do not claim a failing-before/passing-after test run until logs support it. Assess remaining P1/P2 items one at a time. The unmodified E02 collector intentionally rejects a different Core digest and does not render the new clarification route; an explicitly versioned R26 evaluator adapter must retain the existing scoring rules and comparable budgets, recognize the real rendered deliverable and verify both baseline and candidate identities. Do not bypass the baseline check or use E02 as acceptance of R26. Holdout remains sealed until the corrective source and protocol are frozen. No owner-machine run yet.
