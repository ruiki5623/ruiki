# Ruiki R27 Local Preview 1

Runnable integration preview, not production acceptance. It retains the research branch and 252-repository registry; restores the R26-E01 reference chat and matching test rather than the rejected compressed R26b prompt. Existing Core is retained. The new desktop entry point is separate, local-only, and deliberately does not give the LLM execution authority.

## Windows installation (existing machine)

Use a new checkout L:\Ruiki\R27-app, not dev or R25. No administrator, PATH change, model download, dependency installation or migration. Requires existing Python 3.13 with SQLite FTS5. The launcher uses the known local CPython path from DEV-001. Run from the new checkout:

    Run-R27.cmd

Offline tools only:

    Run-R27.cmd --offline

Or explicitly select another existing Python, baseline and data path:

    python -B -m ruiki.desktop --baseline L:\Ruiki\R25 --data L:\Ruiki\R27-data

The server binds 127.0.0.1:8765 (model 127.0.0.1:8080), opens the default browser, and uses the pinned GGUF and llama-server.exe hashes. If model initialization fails, tools remain available and the UI reports the reason. Close the console with Ctrl+C to stop this launcher and its own model process. If 8080 is already occupied, do not kill another process; stop it manually if appropriate or choose --model-port 8081. Do not open a LAN listener. The existing runtime DLLs are not individually pinned. Server stdout is discarded in this preview; model readiness, not GPU offload count, is exposed.

## Actual feature scope

- General text conversation with local model, short volatile history, explicit reset. Separate from R26's adaptive JSON routing. No auto-tool execution, no claimed external access, no verified factual answers.
- Explicit document/notes entry and UTF-8 file import (64 KiB), persistent versioned SQLite library, FTS5 search, historical revisions, withdrawal, stale revision rejection and bounded storage. Selected excerpt only after visible confirmation, latest revision checked again, max 1200 characters; excerpts not retained in chat history. This is retrieval of user data, not verified factual memory or a graph engine.
- Deterministic IPv4 subnet including /31 and /32, RPM and scale via existing typed kernel and explicit guards, Ohm's law, power and theoretical transfer time.
- Local OS/CPU/disk information and explicit Windows Calculator/Notepad launching. No arbitrary shell, file system crawling, browser automation, IoT control, skill auto-learning, STT/TTS, cloud APIs or avatar integration.
- Prior Core research remains available through python -m ruiki demo and prior CLI tools. No synthetic skills silently promoted into the user's library.

Data directory is plaintext, separate from R25 and Git. Withdrawal retains previous content; it is not secure deletion. No automatic telemetry, network exposure or external upload. Single local user; no multi-user or production security guarantees. Browser session token/origin/host checks protect local HTTP mutations; other local programs under the same user are outside this boundary. Do not store sensitive data. No claim that new modules implement the upstream projects themselves.

## Verify before actual use

    python -B -m unittest discover -s tests -v
    python -B -m ruiki demo

See docs/research/r27-preview.md for the handoff checklist and remaining research. CI is offline; model/Windows GUI smoke tests must be performed on the owner machine. No acceptance claim from static or mock tests.
