# D02 / D06 — distillation consolidation checkpoint

Reference: `699ffa79f4e5eb5ff935731b35ed82a649fa441e`. D01 CI succeeded before this change. Research registry remains canonical on research/epistemic-foundations.

## Consolidate before expanding

| Problem | Existing implementation / evidence | Decision |
|---|---|---|
| Tree abstraction | R14 abstraction.py; R15 composition.py | Reuse; no parallel Knowledge IR |
| Exact contract routing | R21 core fast path; R27 deterministic_proposal | Reuse; no new router or agent |
| Context projection | D01; R27 snapshot/context | Keep isolated until real-model comparison |
| Duplicate workflow structure | R27 SkillBook derive/instantiate, no cross-skill grouping | D02 read-only candidate index |
| Feedback across domains | First-principles Map C; no shared pure assessment contract | D06 bounded measurement assessment |
| Live encryption and permissions | Open blocker | Do not bypass with hashes or caller booleans |

## D02

Sources: [Stitch pinned code](https://github.com/mlb2251/stitch/blob/350804b7b35807c78bd21c313785ae5152ae2985/src/compression.rs) (bounded abstraction and stop when no gain); [FounderOS pinned catalog](https://github.com/Bennettxai/FounderOS/blob/e26392ca2558eca8287b09a48bd04060b4003fb5/lib/skills-catalog.ts) (metadata discovery); existing Ruiki R14/R15/R27. Independently implemented structural index, not upstream algorithm reproduction.

Canonicalize already validated compiled command sequences; preserve order, literal arguments and parameter positions. Group only same shape, retain original names and digests, ignore revoked entries and deny corrupt records. No auto merge/delete/execute, no semantic equivalence or storage reduction claim. Synthetic gate: six active skills -> five shapes, only a/b grouped; alternate command spelling and sample accepted, reordered/fixed/distinct arguments rejected from group. Source unchanged; new binding parity; distinct pins. Do not interpret synthetic fixture completion as actual tool success.

## D06 (early bounded slice)

Sources: [Voyager pinned README](https://github.com/MineDojo/Voyager/blob/55e45a880755d0c8c66ca7fb5fe7962ac8974f89/README.md) (environment feedback and self-verification), Ruiki first-principles Map C, [verification gates](https://github.com/ai-boost/awesome-harness-engineering/blob/8514a4c3c0ac746d95fe5cb141bfd970dec24c29/templates/VERIFICATION_GATES.md). Extract only measurement comparison, explicit unit and budget; no autonomous action, external code or model call. Test seven authored cases for fan RPM, network latency and CAD length, including unverified, missing and failed measurements. Invalid types, wrong units, malformed sequences and budget overflow must fail. PASS means an in-range observation in this assessment window, not stable control or future guarantee. Caller measured flag is not independent attestation. No true held-out transfer claim.

D03 adaptive routing, D04 long-term state, D05 epistemic verification, D07 supervised improvement and D08 security remain open; do not claim completion from this slice. Next test D02 on separately authored fixtures and D06 on independent reference observations; do not modify frozen R26 gates or access holdout. No production integration, live data, new dependency or promotion.

Run:
```
python -B -m ruiki.distill_d02
python -B -m ruiki.feedback_d06
python -B -m unittest discover -s tests -v
```
