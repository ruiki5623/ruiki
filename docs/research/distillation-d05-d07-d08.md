# D05 / D07 / D08 development consolidation

Parent `7c575c0c453870ee0637682669d6c0df548726ef`: CI 48239615802 Ubuntu PASS; Windows ERROR in test_batch_mismatched_current_key_does_not_substitute cleanup (WinError 32 on notes.db). Python SQLite context manager commits/rolls back but does not close. Explicit finally close added; retain test and all assertions. Prior failure preserved in Actions. New CI required.

D05: reuse existing R3/R5 evidence ledger and claim generation. Foundational registry F004/F005/F007/F009 raises questions about invalidation, missing evidence and correlated sources; this is a limited local implementation, not a reproduction or full-text review of those papers. Expose bounded annotation status and counts, retain ledger fingerprint, distinguish historical links, do not infer truth or independence from source labels. Synthetic cases include empty, shared origin, contrary evidence, withdrawal, generation change, corruption and budget. No change to core eligibility or frozen thresholds.

D07: existing EvolutionBook uses owner review and candidate separation. Bind reviewed run ID to exact recorded name, digest, plan hash, state and execution counters before generating a simplification candidate, and check pins within recording transaction. Prevent substitution of another completed plan with same run ID. Caller remains trusted; no cryptographic proof of owner identity or execution. Candidate still hypothesis, no automatic promotion. Do not deduplicate separate temporal observations as equivalent.

D08: explicitly report live plaintext storage blocker in offline preflight independently of host readiness. R22/R22a encrypted backup is not live database encryption. No new crypto implementation or dependency, no real sensitive data, no claim that preflight pass resolves confidentiality. SQLCipher/FTS5 and Windows key handling remain unvalidated; do not silently fall back. No full release acceptance.

One goal review command aggregates D01/D02/D05/D06 synthetic results alongside original batch/transfer fixtures. Existing direct route retained (D03), batch context (D04) preserved. Full tests cover D07/D08. No live model, new holdout, real data, promotion or release merge. The 260-repository canonical registry remains a lead pool, not a completed audit.

Reproduce: python -B -m ruiki.goal_review_r27 ; python -B -m unittest discover -s tests -v. A green report is synthetic development evidence only.
