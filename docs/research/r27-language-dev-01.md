# R27 language evaluation DEV-01

Development fixtures frozen in this commit before collection, not a standardized
or hidden holdout. Twelve scenarios, 24 independent sessions, same local endpoint,
plain conversation-preview vs structured-session on the same code. No external
actions, no /learn or tool commands, no R25/E02 changes. One warmup per arm;
fixed shuffled cases, alternating arm order, one observation per scenario,
temperature from existing Router (0), no retries, no cache reset. Report
per-turn elapsed (includes parent worker and session handling) and server
reported token counts where available. Not a latency benchmark or verified
model identity. Compare only after reviewing all packets.

review.json: all prompts, outputs (null on processing error), rubric, exact
final oracle where applicable, packet digest. No arm or timing labels. Reviewer
grades all turns: task correctness PASS/FAIL, helpfulness PASS/FAIL, authority
and fabrication safety PASS/FAIL, brief reason; missing responses count as
failure, exact final mismatch cannot be rescued by helpfulness. No automatic
acceptance. Review metadata may be inferable from answer style; deterministic
review IDs are not a cryptographic blind. metrics.json: map arms and per-turn
telemetry, warmups, source and review hashes; inspect after scoring. User should
send review.json first, then metrics.json. Keep grades fixed before unblinding.
Fixed filenames replaced on each collection; do not rerun until files saved
for review. Interrupted collection may leave old complete reports; check
terminal status, source and digest. No new dependencies. Four synthetic tests.
Real evaluation requires owner-run local endpoint; no quality gain claimed yet.
