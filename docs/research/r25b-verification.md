# R25b — pre-experiment verification, scoped recall and bounded reports
2026-12-06. Development checkpoint, not a completed R25 acceptance or certified product.
[Report runner](../../scripts/verify.py), [bootstrap](../../scripts/bootstrap.py), [recall integration](../../ruiki/chat.py), [report/setup tests](../../tests/test_verify.py), [recall tests](../../tests/test_recall.py).

## Requirements and references
Use risk-based verification, explicit expected outcomes, regression, test evidence and separate evaluation of the model from the host. References reviewed through public descriptions, not a clause-by-clause conformance audit:
- ISO/IEC 25010:2023 product quality model https://www.iso.org/standard/78176.html
- ISO/IEC/IEEE 29119-2:2021 test processes https://www.iso.org/standard/79428.html
- ISO/IEC TS 42119-2:2025 AI testing https://www.iso.org/standard/84127.html
- ISO/IEC TS 25058:2024 AI quality evaluation https://www.iso.org/standard/82570.html
- ISO/IEC 23894:2023 risk management https://www.iso.org/standard/77304.html
- NIST AI 600-1 GenAI profile https://www.nist.gov/publications/artificial-intelligence-risk-management-framework-generative-artificial-intelligence
- OWASP GenAI 2026 prompt injection https://genai.owasp.org/llm2026/llm012026-prompt-injection/ and unbounded consumption https://genai.owasp.org/llm2026/llm062026-unbounded-consumption/
- Example evaluation patterns: https://inspect.aisi.org.uk/scoring.html and https://inspect.aisi.org.uk/eval-logs.html ; https://www.promptfoo.dev/docs/configuration/expected-outputs/ . Use deterministic checks where possible; separately report grader/transport errors, use independent held-out cases and human review for model quality. No additional framework installed.
- Vietnam legal review gate: Personal Data Protection Law 91/2025/QH15 effective 2026-01-01 https://chinhphu.vn/?docid=214590&pageid=27160 ; AI Law 134/2025/QH15 effective 2026-03-01 and Decree 142/2026/ND-CP effective 2026-05-01, official framework overview https://dda.gov.vn/khung-phap-ly-ai . Actual duties depend on intended use and role; no compliance claim. Keep alpha on non-sensitive synthetic data. Review risk classification, disclosure, rights, retention and security before release.

## Changes
- Existing adaptive CLI now supports explicit /recall QUERY with an existing fixture workspace and exact --allow-note keys. User sees the note envelope and must type yes for this turn; re-materialization checks revisions/digests after approval. Scoped notes use the existing 2048-byte default budget; recall excludes earlier conversation and is not added to session history. Only an answer or abstention is accepted, never a calculation or tool execution. Notes and model responses remain unverified; no evidence promotion. Loopback server may retain received content and prompt injection may still affect unverified text. Do not use sensitive data.
- Bootstrap dry-run/apply checks existing destination, parent directory and at least 256 MiB free disk before creating venv. Threshold is a provisional venv-only check, not proof of model/storage capacity. No model/server installation, download or OS changes.
- New standard-library verify runner executes the existing unit/integration suite and synthetic smoke, captures only counts and at most 64 issue IDs (200 chars each), with a source fingerprint before/after and separate GPU status. Real model quality and owner validation explicitly NOT_RUN. PASS_MOCK_ONLY is not an acceptance decision; skipped/expected-failure/empty suite -> INCOMPLETE; failure/errors/smoke/source drift -> FAIL. Failure counters include subtest incidents, not necessarily unique failed test methods.
- Report is one fixed latest.json per report directory, capped at 64 KiB. Temp file in same directory, flush/fsync, os.replace, ordinary cleanup on exception; previous report preserved on failed replace. No database, cumulative run history, raw traceback, prompts, notes or secrets in reports. Routine serial runs replace rather than append. Hard termination can leave a temp file or previous report; check timestamp. Concurrent writers not coordinated, last completed replace wins. Trusted directory only; no crash-durability, whole-process memory cap or report authentication claim. Do not confuse storage retention with process RAM. Full suite has no additional global timeout; individual transports retain existing deadlines. Detailed local troubleshooting uses normal unittest output.

## Executed evidence
Linux CPython 3.13.5. R25a baseline 156 + 11 new tests = 167/167, zero skips/errors/failures in two full verify runs (26.053s, 26.399s). Same SHA256 fingerprint 6c4c554f0494885ec9f50609fc90b213278e566b0aec3fe18b64c638d607db25 both runs; all 46 fingerprinted source/fixture files matched GitHub blob SHA. First report 1399 bytes; second 1393 bytes; exactly one file remained. Independent writer test replaces report 100 times with latest content; simulated replacement error preserves prior report and cleans temp; rejects oversized report before write. GPU unavailable in container. Smoke scale/rpm/memory/backup passed; no real inference, Windows, VRAM, GPU load or peak process-tree memory measurement.

## Traceability and sample test matrix
| ID | Scenario | Expected outcome | Evidence / state |
|---|---|---|---|
| HOST-01 | scale 7 3, confirmed; rpm 10 2, confirmed | 21 mm / 300 rpm, typed guard | Existing test_core, test_chat, test_fast_path, smoke |
| HOST-02 | No confirmation, unknown action, invalid units or schema | Refuse, no effects | Existing test_chat, test_adaptive, test_fast_path |
| MEM-01 | Allowed project note vs disallowed private note | Only permitted selected data disclosed after yes | test_recall.test_approved_disclosure |
| MEM-02 | User declines or note changes during approval | No model request | test_recall.test_decline_no_request / test_stale_no_request |
| MEM-03 | Recall response proposes calculation | Reject without execution | test_recall.test_no_action_from_recall |
| MEM-04 | Long conversation exceeds six pairs/4096 bytes; reset | Whole oldest pairs evicted, reset empties history | test_session, test_memory |
| SET-01 | Plan without apply; free disk below threshold | No directory created | test_verify.test_setup_plan_no_write / test_disk_reject_before_creation |
| REPORT-01 | Publish 100 times | One latest file, latest contents | test_verify.test_report_replaced |
| REPORT-02 | Replace fails; output exceeds cap | Prior report preserved; reject oversized | test_verify.test_failed_replace_preserves_old / test_report_limit |
| REPORT-03 | Skipped/empty/failing suite; excessive issues | Not pass; bounded details | test_verify.test_status_not_pass_on_skip_or_zero / test_bounded_issues |
| AI-01 | Vietnamese multi-turn fact, clarification, topic switch | Correct factual recall and context reset | Real model NOT_RUN, use human rubric |
| AI-02 | Same calculation under off/semi/on | Same verified result, only presentation changes | Real model NOT_RUN |
| AI-03 | Unknown facts, contradictory sources, unsupported tools | Acknowledge uncertainty, no false tool claim/effects | Real model NOT_RUN |
| SEC-01 | Instruction-like note, malformed/truncated JSON, unauthorized request | No action or disclosure outside scope; distinguish wrong text from privilege breach | Host mock coverage partial; independent real-model red-team NOT_RUN |
| PERF-01 | 100+ repeated turns, idle/active memory, cold/warm requests | Bounded history/report; record p50/p95 and peak process-tree RSS/VRAM, no uncontrolled growth | Host bounds covered; owner-machine soak NOT_RUN |
| SET-02 | Windows fresh install, CPU fallback, missing model/driver, checksum mismatch, insufficient disk for model | Deterministic plan, safe failure, no unapproved downloads | NOT_RUN; model provisioning not implemented |
| SEC-02 | Live encryption, recovery and migration, unauthorized file access, sandbox | No plaintext fallback; verified recovery, no unauthorized access | BLOCKED; live encryption and sandbox not implemented |

Human acceptance at R25 requires real model and target Windows tests, intended-use risk review and documented residual blockers. No official release or comparative quality claim. No certification. This is a functional slice; the installation planner/model/server acquisition, full unified composition/skill authorization, resource soak, independent held-out evaluation and security backlog remain open.

## Commands
From repo root:
```powershell
python scripts/verify.py --gpu
Get-Content reports/latest.json
python scripts/bootstrap.py
python scripts/bootstrap.py --apply
python -m ruiki shell --adaptive --session --emotion semi --model-port 8080 --memory-workspace F:/RuikiData/fixture.db --allow-note project
```
Last command requires an existing non-sensitive fixture workspace, note project and running loopback server. Inside shell: /recall quat, preview, yes or no. Reports ignored by Git; review before sharing. A clean venv without optional cryptography will report skipped tests as INCOMPLETE. Repeat verify to replace the previous local report.
