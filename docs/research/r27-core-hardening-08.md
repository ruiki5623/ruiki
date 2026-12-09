# R27 core hardening — checkpoint 08 (development only)

Learning / Evolution: reuse PlanRun, SkillBook and EvolutionBook. Validate
terminal attempt history, cursor, order, retry bounds, result consistency and
elapsed sum before saving a skill or recording a trial. This is in-process
consistency, not cryptographic proof of execution or truth. Existing owner
judgment still required; no automatic skill promotion.

Current skill schema has no specialist profile. Deny saving non-general plans
rather than silently losing scope on replay. No database migration. General
owner-reviewed workflows remain supported and each replay requires fresh step
confirmation. Future profile persistence must be explicitly designed.

Bind replay trial origin to the plan, pins, run ID and variant in memory.
Candidate records require a previously recorded owner-PASS baseline for the
same skill digest; candidate generation remains an adjacent duplicate-read
hypothesis. Baseline and candidate metadata remain separate, original skill
unchanged. This does not establish equivalence, paired measurement, independent
semantic review or resistance to malicious Python callers/DB writers.
Existing historical trial rows are not retroactively verified. No extra
persistent text, schema, dependency or model calls. Duplicate names already
rejected; equivalent workflows may still have deliberate aliases, so no
automatic deletion or semantic deduplication. No new dependency or holdout.

Six synthetic regressions. CI separate. Scope persistence, true independent
oracle review for general workflows, live storage encryption and Windows/Qwen
tests remain unresolved. No release merge or acceptance claim.
