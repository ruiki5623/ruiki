# Ruiki — P0 upstream screening (30 candidates)

2026-12-06. Level E1: public upstream page / search result verified for all 30; license indicators inspected for a subset. NOT a pinned source-code, dependency, license or runtime audit. Candidate dispositions are research hypotheses; no adoption approval. Missing evidence is pending, not a negative rating. All rows still require commit pin, actual license review, dependency and platform audit, reproducible build, resource measurements, and evaluation before selection. No claims of benchmark success.

| ID | Upstream evidence | Preliminary disposition | License indicator | Capability hypothesis | Required next test |
|---|---|---|---|---|---|
| R001 | [agentskills/agentskills](https://github.com/agentskills/agentskills) | STUDY | Apache-2.0 repo; docs separately review | Skill discovery, metadata and lazy loading | Import round-trip; preserve references; scripts untrusted |
| R003 | [obra/superpowers](https://github.com/obra/superpowers) | STUDY | MIT | Engineering workflow gates | Compare task pass rate and tokens vs ungated loop |
| R004 | [github/spec-kit](https://github.com/github/spec-kit) | STUDY | Pending | Specification to implementation workflow | Compare traceability and conflicting requirements |
| R005 | [mattpocock/skills](https://github.com/mattpocock/skills) | STUDY | Pending | Engineering skill decomposition | Identify overlap with Spec Kit and Superpowers; compare paired tasks |
| R016 | [modelcontextprotocol/modelcontextprotocol](https://github.com/modelcontextprotocol/modelcontextprotocol) | STUDY | Pending | Protocol for tool interoperability | Schema validation, capability scope, cancellation and untrusted results |
| R020 | [pydantic/pydantic](https://github.com/pydantic/pydantic) | ADOPT candidate | Pending | Typed validation | Invalid unit/type and extra fields; CPU latency vs stdlib |
| R024 | [SWE-agent/mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent) | STUDY | Pending | Small execution loop | Replay task in disposable workspace; stop and timeout; local provider |
| R031 | [langchain-ai/langgraph](https://github.com/langchain-ai/langgraph) | HOLD | Pending | Checkpoint and stateful orchestration | Compare small custom state machine; recovery, memory footprint |
| R035 | [HKUDS/nanobot](https://github.com/HKUDS/nanobot) | STUDY | Pending | Lightweight personal agent structure | Offline provider and skill-loading behavior; inspect dependency footprint |
| R041 | [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp) | ADAPT candidate | MIT | Local inference process | Windows CUDA; peak VRAM, token speed and context; model license separate |
| R059 | [microsoft/LLMLingua](https://github.com/microsoft/LLMLingua) | HOLD | MIT | Prompt compression | Preserve hard constraints; compression overhead and pass rate |
| R061 | [asg017/sqlite-vec](https://github.com/asg017/sqlite-vec) | ADOPT candidate | MIT and Apache-2.0 files present; confirm scope | Embedded vector retrieval | Exact recall vs int8/binary; Windows loading; index size |
| R063 | [unum-cloud/USearch](https://github.com/unum-cloud/USearch) | HOLD | Pending | Approximate nearest neighbor search | Compare recall, disk, RAM and latency vs exact search |
| R069 | [huggingface/sentence-transformers](https://github.com/huggingface/sentence-transformers) | ADAPT candidate | Pending | Embeddings and rerank | CPU latency, Vietnamese retrieval; separate model license |
| R072 | [microsoft/graphrag](https://github.com/microsoft/graphrag) | STUDY | Pending | Graph-augmented retrieval | Compare indexing cost and task success vs explicit relations |
| R078 | [networkx/networkx](https://github.com/networkx/networkx) | HOLD | Pending | Graph operations | Cycle detection and dependency traversal vs SQLite recursive CTE |
| R088 | [openzim/libzim](https://github.com/openzim/libzim) | ADAPT candidate | GPL-2.0-or-later | ZIM read/write archive | Windows packaging, license review, archive random access and size |
| R092 | [meta/zstd](https://github.com/meta/zstd) | ADOPT candidate | Pending | General lossless compression | Round-trip hash, random access design, ratio and memory |
| R093 | [sqlite/sqlite](https://github.com/sqlite/sqlite) | ADOPT candidate | Public domain source per README | Embedded relational state/FTS | FTS5 availability; migrations; crash recovery |
| R099 | [tree-sitter/tree-sitter](https://github.com/tree-sitter/tree-sitter) | ADAPT candidate | Pending | Incremental parsing | Parse supported languages; detect duplicate AST structure; grammar licenses |
| R101 | [MineDojo/Voyager](https://github.com/MineDojo/Voyager) | STUDY | MIT | Executable skill reuse, feedback loop | Local simulated task without GPT-4; independent acceptance |
| R102 | [ellisk42/ec](https://github.com/ellisk42/ec) | STUDY | MIT label; subfolder notices review | Program synthesis and learned abstractions | Tiny DSL search; held-out tasks; invalid generalization |
| R115 | [HypothesisWorks/hypothesis](https://github.com/HypothesisWorks/hypothesis) | ADOPT candidate | Pending | Property-based verification | Generate counterexamples for unit conversion, boundaries and composition |
| R116 | [pytest-dev/pytest](https://github.com/pytest-dev/pytest) | ADOPT candidate | Pending | Regression test runner | Deterministic fixtures; fail closed; no execution of untrusted test code |
| R121 | [vercel-labs/agent-desktop](https://github.com/vercel-labs/agent-desktop) | ADAPT candidate | Apache-2.0 | Accessibility-based desktop tool | Windows VM; read-only observation; denied writes; missing accessibility nodes |
| R124 | [microsoft/playwright](https://github.com/microsoft/playwright) | ADAPT candidate | Pending | Browser automation and E2E tests | Local browser fixture, explicit permissions and browser storage cost |
| R137 | [giampaolo/psutil](https://github.com/giampaolo/psutil) | ADOPT candidate | BSD-3-Clause | CPU, RAM and process telemetry | Measure actual RSS; GPU telemetry separate; test overhead |
| R141 | [google-deepmind/mujoco](https://github.com/google-deepmind/mujoco) | ADAPT candidate | Pending | Physics simulation | CPU-only toy feedback system; seed and stability; no real hardware actuation |
| R177 | [colour-science/colour](https://github.com/colour-science/colour) | ADAPT candidate | Pending | Color science calculations | Reference conversions; profiles and illuminants; no medical diagnosis |
| R195 | [open-policy-agent/opa](https://github.com/open-policy-agent/opa) | HOLD | Pending | Independent policy evaluation | Compare typed in-process deny-by-default gate vs OPA; test bypass attempts |

## Architecture implications
Use explicit typed relations before LLM-generated graphs; use FTS baseline before dense search; use a deterministic workflow before adding orchestration libraries. Native archive format does not replace mutable registry. Separate skill import format from internal IR. Keep tool actions behind independent permission checks; never rely on prompt compliance. Quantize only after evaluation. No dependency selected yet.

## Canonical identifiers corrected
R069 UKPLab/sentence-transformers -> huggingface/sentence-transformers (redirect); R092 facebook/zstd -> meta/zstd (redirect); R137 psutil/psutil -> giampaolo/psutil (old URL inaccessible; official source found).

## Evidence levels
E0 candidate; E1 upstream identity and description; E2 commit-pinned source and license inspection; E3 reproducible runtime and dependency audit; E4 benchmark. This document completes E1 for P0, not the P0.2 exit gate. All runtime/maintenance/security details not explicitly observed remain unknown.
