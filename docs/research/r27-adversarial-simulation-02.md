# R27 adversarial simulation 02 — reviewed learning tickets

Prior implementation bound an approval to a numeric turn counter. Reset
sets the counter to zero, so a new state can reuse an old turn value (ABA).
The trusted API also accepted caller-supplied pairs after preview instead of
binding the exact displayed values. Existing synchronous shell did not
demonstrate an exploitable race; this hardens the host interface for reuse.

Replace the approval path with a single immutable, instance-bound in-memory
ticket. Exactly one pending ticket; new preview, successful fact write,
withdrawal, remembered user turn or reset invalidates it. Commit only the
reviewed tuple, consume before applying; same-value replay also rejected.
Public view is a fresh copy. Shell clears pending on cancellation, EOF or
exception using finally. No cryptographic protection against malicious Python
code in the same process, no external authority or durable approvals.
Manual trusted /fact remains available; internal preview API changed.

Reserve serialized byte space for worst-case tombstones at admission to
avoid withdrawal exceeding the existing 1024-byte bound. This is more
conservative than previous admission; eight keys is an upper bound, not
guaranteed capacity. No disk migration, new dependency or model calls.
Six new tests plus two adapted existing regressions. No semantic model
performance claim. R25/E02 and language evaluation fixtures unchanged.
