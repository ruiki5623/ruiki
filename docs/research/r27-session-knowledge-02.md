# R27 session knowledge experiment 02 — owner-reviewed distillation

Baseline caa2f05 CI PASS. Previous local exploratory run showed suggestion
treated as installed component and old project label lost outside recent
window. No live result yet for structured session. This checkpoint reduces
manual fact entry without allowing assistant responses to become facts.

Opt-in structured session now supports /learn STATEMENT or "ghi nhớ:" with
explicit natural-language content, /get KEY exact host lookup. One isolated
model request per learn command, max 256 generated tokens, source <=1024 UTF8
bytes, up to four candidates, existing active keys only (no values/history).
The model proposes mappings, not authority. Parent and host validate exact
schema, unique keys and exact unambiguous value occurrence in source, compute
character spans, preview old/new values and revision. Lexical evidence cannot
prove entailment, distinguish negation, infer semantic key equivalence or
verify reality. Owner must confirm all proposed mappings by typing yes.
Cancel/malformed/over-quota/stale state means no writes. Batch commits in
memory atomically; /get and /fact use no model. Explicit commands may contain
user-provided false information; no independent truth claim. No autonomous
external action, automatic learning from assistant output, or persistent DB.
Source spans are preview only; current slots retain revision and turn,
not the full original provenance chain. Natural-language chat still uses
prior bounded retrieval and can hallucinate; no broad automatic extraction.
No change to default chat, frozen baseline, evaluation gates or dependencies.
Six synthetic/mock tests; real extraction accuracy and token cost not measured.
