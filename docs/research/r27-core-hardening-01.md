# R27 core hardening — checkpoint 01 (development only)

Priority: consolidate existing Conductor, execution/authority, verification and
runtime boundaries; then Cognitive and Knowledge/Memory, supervised learning,
and interaction. Eight architectural responsibilities are not eight new services.
Keep modular monolith, current SQLite, existing plan and tool paths. No extra
dependencies, model calls, new holdout, R25/R26 gate changes or release promotion.

Finding: R27 checked specialist profile at planning time, but discarded it when
constructing the GUI PlanRun. Configuration could change after planning. A plan
could also be modified in process without checking its original binding.

This checkpoint binds profile, route, original text and compiled steps to the
existing PlanRun, rechecks at begin (including recovery), preserves profile for
manual preview, and checks plan identity/cursor after the modal confirmation.
Model-proposed capabilities require current configuration at every begin;
explicit deterministic/manual commands retain existing recovery semantics.
The check is an in-process invariant, not a sandbox or cryptographic authorization.
The manual editor is a new owner-reviewed plan; no persistent approval is granted.
Existing skill replay remains general, with its existing independent pin checks.
No claim of actual tool health, semantic truth, atomic cross-thread operations,
or ability to cancel a running external operation.

Synthetic regression covers scope, configuration removal between steps, exact
plan tampering, recovery, invalid route and explicit missing configuration.
Existing CI runs on Windows/Ubuntu. CI results must be recorded separately.
Next checkpoints: verify actual owner host and pinned Qwen; distinguish partial
retrieval from complete goal success; resolve live plaintext storage and key
management before sensitive data; then bounded goal lifecycle and typed
postconditions. Do not add a parallel planner or claim full DAG completion.
