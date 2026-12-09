# R27 conversation preview — owner development response 02

Commit 4c930cf passed CI. Owner's local-model second interactive run: identity
Ruiki, label declaration and original recall correct; rename request interpreted
as physical device rename and denied, subsequent exact-only recall returned
old label. DNS correct at basic level; unknown password not invented.
Missing RPM ppr clarification correct; confirmed 10 Hz / 2 ppr returned
300 RPM through grounded_command with no model call. Route time 0.268 ms
vs prior single observation 1038.468 ms (not whole-task benchmark). Identity
prompt tokens 353 vs 196, original recall 528 vs 292, differing histories.
No JSON or schema rejection observed on these nine turns.

The correction user message was retained, unlike the first run; current
evidence is consistent with semantic confusion between conversational label
updates and external mutation. Do not claim proven internal cause. Update only
opt-in plain-chat prompt: explicitly allow in-chat label replacement,
prioritize user corrections over prior assistant denials, clarify ambiguous
referents and keep external actions unavailable. Remove redundant typed
extraction instruction from plain chat only. No special-case test identifiers,
new tool, DB, model call, automatic action or retry. Two mock tests inspect
prompt boundaries and retained roles, not semantic performance. Future
owner trial should include fresh label values and different subjects, physical
rename vs chat label, unknown facts, and exact answer format. No long-term
memory or general semantic verification claim. No release or frozen
acceptance changes.
