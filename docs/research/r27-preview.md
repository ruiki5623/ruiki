# R27 runnable integration preview — scope and verification

Goal: shorten feedback loop with a real local workspace; do not treat the 252 leads as dependencies or completed capabilities. R26-E01 is the retained reference; R26b NOT_ACCEPTED and R26c decoder research remain separate. Do not overwrite existing experimental artifacts or open holdout. No reviewer identifiers or judgments imported.

| Research idea | Implemented subset | Deferred |
|---|---|---|
| AgentMemory, Graphiti, LongMemEval | Scoped user library, revisions, stale checks, withdrawal, active-only FTS5 | Automatic extraction, temporal world models, cross-session reasoning benchmarks |
| Graphify, retrieval | Explicit FTS5 search and source id/revision | AST/semantic graph, graph retrieval |
| Skill distillation, typed DAG | Reuse kernel for RPM and scale; fixed engineering functions | Learned skill induction, novel composition |
| Policy/security | Fixed action allowlist, explicit browser confirmation, loopback origin/token checks, no model tools | Formal model checking, sandbox, security audit |
| Local runtime | Reuse pinned model/server, offline fallback | New inference engines, grammar constraints, GPU telemetry |

## Owner acceptance smoke checklist (not run in CI)

1. Clone branch into new L:\Ruiki\R27-app; verify commit. Use existing Python 3.13. Run unittest and synthetic demo; record exit codes and skips.
2. Launch offline with a new separate test data path and --no-browser if automated. Check UI at http://127.0.0.1:8765. Verify subnet 192.168.1.10/24 -> .0 network/.255 broadcast; RPM 12 Hz 3 ppr -> 240; reject missing guard and ppr=0; scale 8 x 4 -> 32; power 12 V x 2 A -> 24 W. Check host/origin/token denials, non-loopback unreachable. Do not expose server.
3. Import a synthetic UTF-8 document, search, edit, check previous revision, stale update rejected, withdraw then verify no active search hit, restart and confirm persistence. Do not touch real notes. Verify local Calculator and Notepad only after owner confirmation.
4. Stop offline service. With explicit owner approval start pinned model from existing R25, confirm ready; send benign Vietnamese chat, recall an invented identifier in same chat, reset, attach synthetic note with preview then attempt stale attach after update. Record actual response, latency, usage when available, failures and model readiness. No acceptance if model not ready. No retry-to-pass.
5. Ctrl+C close; verify only own server stopped. Report commit, checks and exit codes, screenshots if desired, machine info, model status, test cases PASS/FAIL/NOT_RUN and limitations. Keep reports outside Git. Do not label quality/safety proven based on smoke.

Future: C00 capability probe and isolated C01/C02 structured generation tests, C03/C04 typed contextual state, independent development suite and holdout later. This preview changes delivery order, not prior scientific results. No automatic merge.
