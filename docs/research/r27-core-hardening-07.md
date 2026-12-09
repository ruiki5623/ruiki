# R27 core hardening — checkpoint 07 (development only)

Knowledge/Evidence: consolidate the existing Store -> Runtime -> Core evidence
chain. Preserve the exact active-evidence fingerprint for valid records and
existing generation-aware skill invalidation. No schema migration, new database,
dependency, model call, automatic reapproval or change of acceptance policy.

An inner join could hide a missing source head (including contradictory
evidence). Use left joins and validate linked revision, stance, active flag,
origin, body digest, span and referenced head existence. Reject dangling or
inconsistent records rather than treating missing evidence as absent. This is
not an authentication mechanism against a writer who changes all records and
hashes consistently.

Add trusted-host explain_claim(claim): counts of active links, stale links,
inactive current links, distinct supporting/contradicting origin labels and
overlap; current state and active evidence fingerprint; no note/source body in
report. Stale takes precedence over inactive for classification. Fingerprint is
the existing base evidence hash, not Runtime generation-aware skill eligibility.
State meanings remain unknown/partial/supported/contested. A support origin
label does not establish source independence or truth. Any active contradiction
contests the claim under current policy. No automated semantic conflict extraction
from free-form personal notes; that separate R27 store remains unverified.

Six synthetic regressions: hash parity, source aliasing, contradiction and
withdrawal, missing head, invalid stance/dangling head, unknown and existing
generation invalidation. Prior approved skill must remain blocked after temporary
contradiction is withdrawn, pending fresh approval. Read cost of additional
join and count construction needs measurement; no latency improvement claimed.
Existing data not changed by this commit. CI separate; no live Qwen, holdout,
release promotion or plaintext storage resolution.
