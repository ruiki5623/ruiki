# R28 Developer Agent — checkpoint DA-01

Status: **EXPERIMENTAL / MOCK VALIDATED ONLY**. Separate research branch based on UI 0.4.7 (7461952f11efa75f580cc2cfc6a6de45f9c36989). Preserve the existing baseline and all adverse R25/R26 results.

## Goal and boundary

Give Ruiki a small, reliable code-review workflow before adding an autonomous coding loop. Use only owner-selected **trusted, disposable synthetic workspaces without private data or secrets**. No administrator privileges, downloads, external API fallback, automatic writes, tool execution or integration into UI/RAEE. Existing Core, policy, memory and native UI are unchanged.

- Inventory and literal search with bounded scan and explicit incomplete indicator.
- Read selected UTF-8 source files; record relative path and SHA-256. Typical secret/hidden/build paths, symbolic links/reparse points, hardlinks, device names, binary and oversize files are rejected or skipped.
- Ask a configured local OpenAI-compatible endpoint to review specified files and propose a unified diff and focused tests. The reply is **unverified text** (including any patch), not an executable action. It may be wrong, incomplete or malformed. No patch is applied and no tests execute.
- Explicit `--approve-local-context` is required per ask. Only selected files enter the request. A local endpoint could itself be a proxy or retain data: verify its identity and configuration. A local model may continue inference after request interruption.
- Reuse the existing Windows foreground mutex; not a hard GPU resource cap, and does not prevent all competing model processes.

## Windows quickstart

From the root of this research checkout, use the existing Python 3.13 environment. Example paths are placeholders; create a disposable synthetic project, not the actual Lab.IoT repo.

```powershell
py -3.13 -B -m ruiki.developer_r28 --workspace "L:\Ruiki\DevTest" inventory

py -3.13 -B -m ruiki.developer_r28 --workspace "L:\Ruiki\DevTest" search "def add"

py -3.13 -B -m ruiki.developer_r28 --workspace "L:\Ruiki\DevTest" read "src/calc.py"

# First start the verified existing model endpoint separately at port 8080.
# Inspect the selected file and approve only synthetic, non-sensitive context.
py -3.13 -B -m ruiki.developer_r28 --workspace "L:\Ruiki\DevTest" ask "Review the add function. Propose a correction and focused tests." --file "src/calc.py" --port 8080 --model local --approve-local-context
```

Repeat `--file` up to eight times. Paths use forward slash and are relative to the selected workspace. `--port` and `--model` target a compatible local server, allowing later model comparisons without changing the default Core model. `--timeout` bounds individual I/O waits (not an end-to-end wall-clock guarantee). No model download or server launch occurs.

JSON output includes status, source hashes, reply and explicit false markers for executed/applied/tests_run. Inspect any proposed patch in a separate disposable checkout and run tests manually after review.

## Verification

Run only the targeted test suite:

```powershell
py -3.13 -B -m unittest discover -s tests -p test_developer_r28.py -v
```

Development Linux / Python 3.12.16: **18 PASS, 0 FAIL, 0 SKIP** against synthetic temporary directories and a mock HTTP server. Covers path and device denial, symlink/hardlink, scope, file size/binary, result evidence, scan cap, explicit approval, model request contents, no write, refusal of tool calls, truncation, HTTP and encoding errors. Existing baseline adapters were reproduced from the pinned branch for these targeted tests. No full-suite, Windows, real-model, UI, or real project benchmark has been run.

## Limitations and next gate

This is a conservative scoped reader, **not an operating-system sandbox or DLP**. Secrets hidden inside permitted source files are not detected; concurrent untrusted changes, Windows junction/ACL behavior, and physical containment need dedicated testing. Scan output is bounded and may be incomplete; source hashes attest bytes read, not truth. Model response must not be interpreted as a command or confirmation. The target model's real task quality, performance and safety are unvalidated.

DA-02: owner-machine synthetic real-model test; compare Qwen baseline and candidate models after verified downloads and explicit approval. DA-03: strict patch preview, stale-hash binding and approval; apply/test only in disposable, isolated workspace with rollback and independent evidence. DA-04: UI/TaskGate integration, task queue, multiple workspace profiles and handoff to Codex. No automatic promotion or merge to main.
