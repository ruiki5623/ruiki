# R27 core hardening — checkpoint 02 (development only)

Conductor / Evidence / Execution: reuse PlanRun and existing result checks.
Add explicit between-step PAUSED/READY transitions, confirmation before resume,
binding/pin recheck, terminal DONE preservation, and a final attempt-budget
guard (steps + existing recovery budget). No new planner, external dependency,
model calls, database schema, persistent checkpoint or automatic replay.
Pause is not cancellation; active browser/provider operations are not killed.

A partial file scan with validated hits remains useful to show in the UI, but
is no longer a successful step. Preserve PARTIAL in recovery and trial metadata.
The owner can choose a bounded retry; completed steps are not replayed.
Conservative policy: the canonical find-file command does not distinguish
"any match" from "all matches", so incomplete enumeration is not completion.
No implication that a complete scan verifies file contents, all inaccessible
directories, or the user's higher-level goal. Existing notes/web checks remain
retrieval postconditions, not truth verification.

Add six synthetic lifecycle/regression tests, no owner data. The existing
skill acceptance gate is preserved. Prior results and frozen R25/R26 thresholds
remain intact. GUI state changes and real Windows behavior need host smoke.
In-memory state is lost at process exit; durable resume needs a separate
security design and must not resume external side effects automatically.
Live plaintext storage blocker and owner-machine D01/Qwen evaluation remain.
CI results are separate from implementation status.
