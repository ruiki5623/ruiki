# R27 goal and constraint tracking — experiment 01

Owner-approved next development step following Adaptive Context 01. Reuse
SessionKnowledge's bounded, volatile revision slots rather than a separate
database. Available in existing opt-in adaptive-context shell mode only.
Explicit commands: /goal SUBJECT.METRIC OP VALUE UNIT, /observe SUBJECT.METRIC
VALUE UNIT, /goals [SUBJECT]. Use ASCII lowercase names (max 16 chars each),
decimal literals (up to 12 integer and six fractional digits), exact unit
match and < <= = >= >. No implicit conversion or float comparison. One
criterion per subject/metric; group is conjunction. Goal and observation
consume existing slots, so capacity remains small. No autonomous extraction,
task hierarchy, action blocking, planning integration or external execution.
Each observation is a new user report even if value unchanged. On criterion
revision, require a later report before evaluating it. Unknown if missing,
stale, malformed or unit mismatch. Any violation dominates unknown; all
criteria met yields MET_REPORTED, never verified completion. Report age in
wall time not known; user reports can be wrong. Generic /fact and /learn
still accept unverified user-approved slots, not authenticated sensor data.
The deterministic report is separate from free-text LLM reasoning, which
remains fallible. Existing namespace selection keeps sibling goal/obs slots
when root selected, not an access control. No new dependencies or model calls.
Seven synthetic tests cover boundaries, multiple criteria, revision freshness,
bad units, malformed slots, withdrawal, reset, scope, and no inference.
No real Qwen inference, production readiness or frozen acceptance claim.
