# R254 FounderOS — selected source review
Upstream: https://github.com/Bennettxai/FounderOS
Pinned commit: e26392ca2558eca8287b09a48bd04060b4003fb5. MIT LICENSE inspected. Partial source review (E2 partial), no upstream execution, full audit or performance claims. Independent Python implementation, no copied upstream code.
- lib/agents/conductor.ts: explicit @agent route then model selection; unknown name falls back to model and invalid selection falls back to first agent. R27 deliberately rejects unknown explicit profiles, uses no model for profile selection, and checks the selected scope in model worker and parent.
- lib/agents/runtime.ts: registry, configured probes and recorded run status; broadcast uses Promise.all. R27 retains one GUI model slot; no broadcast.
- lib/skills-catalog.ts: metadata-first reading and full skill loaded on demand. R27's existing name search already separates lookup and replay; new capability catalog emits only selected profile commands. Not semantic skill discovery.
- lib/knowledge-index.ts: link/owns/mention/similar edges with evidence, TF-IDF similarity weaker than explicit relations. R27 subsequently implemented scoped literal note links at 2e3d19f040e8a3948c67ec7709febf7498c62690. The selected-skill manifest adds declared tool-use edges tied to step numbers and skill digest. Neither establishes factual support, causality or live tool success.
- lib/paths.ts and lib/demo-mode.ts: separate real/demo data. Keep synthetic fixtures temporary; do not import demo values into live knowledge.
- lib/creative-engine/workflow-run.ts: dependency order, validation and scoped execution. Current R27 recovery is still sequential; no DAG implementation implied.
- lib/agents/chat.ts: per-agent history and tools; no need to copy full history, cloud gateway or parallel agents onto limited VRAM.
Profiles scope proposal generation only, not a persistent access-control boundary. Manually authored plans or skill replay remain existing paths; no new tool privileges. No actual model benchmark, provider check or GUI acceptance yet.
