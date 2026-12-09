# R27 core hardening — checkpoint 05 (development only)

Cognitive / Evidence: tighten the shared JSON and parent-worker contracts,
not the model prompt, evaluator criteria, or routing algorithm. Python JSON
accepts 1e999 as infinity, escaped lone surrogates, and non-UTF8 byte encodings.
Reject these before typed interpretation. Preserve valid Unicode and bounded
typed calculations. Validate worker request size and exact allowed keys; parent
requires exact reply/proposal + usage envelope or one bounded error code.
Recall is read-only in both child and parent. No added model calls, dependencies,
retries or persistent data. Existing missing-null clarification is preserved.

Six synthetic regression tests. This change does NOT prove factual correctness,
numerical provenance, prompt injection immunity, semantic grounding or decoder
grammar compatibility. The model can still invent plausible values; existing
explicit confirmation and typed kernel remain necessary. No automatic execution.
Next: isolated explicit-source binding for numeric inputs, contradiction/missing
conditions, paired held-out semantic review only after protocol approval.
Do not rerun or reinterpret frozen R25/R26 results; this development commit
changes parser behavior and must be identified separately in future evaluation.
No release promotion or owner-model test. CI separate.
