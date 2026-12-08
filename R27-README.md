# Ruiki R27 — Desktop preview (first usability slice)

Based on frozen R26-E01 Core. No R26b prompt change. This is a usability preview, not a validated general-purpose agent. The historical research/evaluation suite remains separate.

## Windows quick start
Clone this branch into a NEW directory (recommended L:\Ruiki\R27), not the existing dev or R25 baseline. Run R27.cmd. It uses the owner's existing CPython 3.13 path, falling back to uv with no Python download. Tkinter must be present in that Python distribution. Alternatively use python -B -m ruiki.desktop --baseline L:\Ruiki\R25. No new mandatory pip dependency.

Commands: mở youtube; mở nhạc <title>; tìm kiếm <query>; mở chatgpt; hỏi chatgpt <question>; mở video <YouTube watch/short URL or video ID>. Browser launch is requested, not a guarantee that a page loaded or playback started. Chrome if discovered, otherwise default browser. Google/YouTube queries are sent to those services only on explicit user action.

ChatGPT handoff: explicit approval copies the question and opens the site; user manually pastes/sends. Use the site's normal copy action for output, then explicitly import clipboard into Ruiki, inspect/select and copy to the intended Codex or Arduino editor. No automatic harvesting of responses, session cookies, account bypass, blind keystrokes, automatic IDE execution, compile or upload. Optional save-new .ino requires matching existing sketch directory and refuses overwrite. Clipboard is shared OS state; don't import secrets. The app itself does not persist clipboard content.

Local chat and offline calculation open existing R26 consoles. Start model button verifies installed model/runtime against the R25 receipt, fixed executable digest and requested GPU configuration. It starts its own loopback server in a console; no automatic download, no changes to baseline or PATH. If 8080 is occupied, stop and inspect; never kill an unrelated service. Wait until the server console reports readiness. Actual offload and resource use require host verification.

## Acceptance checklist (not yet run on owner Windows)
1. python -B -m unittest discover -s tests -v; preserve all failures/skips.
2. R27.cmd opens GUI; without model, try Unicode Google and YouTube search and manually choose/play the requested track. Try an explicit YouTube video link. Confirm actual page/video separately from launch.
3. Open ChatGPT; prepare a harmless prompt; manually send and copy a small code snippet; preview it and paste into a disposable editor or Arduino sketch, without executing/uploading.
4. Open a trusted local app and passive document through the file picker; verify correct target.
5. Save a new .ino in a matching folder; existing file must not be overwritten.
6. If explicitly approved, start model, wait for readiness, open local chat, check simple Vietnamese conversation and RPM/scale calculation. Close the server console afterward.
7. Report each observed PASS/FAIL/NOT_RUN, screenshots/logs where useful (no credentials or conversation secrets).

Limitations: no autonomous browser selection or playback verification, no automatic ChatGPT output monitoring, no auto-paste into arbitrary apps, no general natural-language tool routing, no persistent user notes, no scoped file search or document indexing in this slice. Windows GUI and real inference must be tested on the target host. Existing Core remains a synthetic research prototype. No holdout or baseline changes. No production-readiness claim.

## Personal tools extension
Open "Kho tri thức / Tra cứu" in R27. Create explicit notes with stable keys, update or revoke current revisions, search active snapshots by text and reopen the database across sessions. Import a selected UTF-8 text file (64 KiB max); the original is not modified. Data is plaintext in data/r27-personal.db, separate from R25. Do not import secrets or Holdout. Revocation retains history; it is not deletion. Max 500 revisions, 8 MiB logical text/source. Source snapshots may become stale; reimport explicitly.
Lookup Wikipedia VI/EN, review title, snippet and source, then open selected page. For optional YouTube result list, supply RUIKI_YOUTUBE_API_KEY via your local environment; no key is stored in Ruiki. User chooses a video, opens its page and verifies playback. No automatic ChatGPT harvesting or IDE execution. Without key, normal YouTube browser search still works.
Host acceptance: test update/restart/revoke, FTS5 search, import a synthetic UTF-8 file, live Wikipedia lookup, YouTube API only if key is already available, and normal browser fallback. Do not acquire credentials or install dependencies automatically. See docs/research/r27-personal-tools.md for sources/limits.

## Task and desktop handoff extension
Use "Trợ lý / Tác vụ" for a plan of up to six command lines. Supported additions: tìm file NAME (choose a directory, copy selected path), đọc ghi chú KEY, tìm ghi chú QUERY, tra wikipedia QUERY, tìm video TITLE (YouTube key required). Unknown input opens the task planner; "AI đề xuất" sends only typed task to the existing local model for a canonical plan. Inspect and confirm each step; failed steps stop the plan. No automatic execution, no automatic passage of retrieved data to the model. No grammar decoding yet.
"Chuyển code vào ô Windows…" launches an independent UIA helper. Optional dependency in requirements-desktop-optional.txt (only install after approval and verify Python compatibility). Copy the desired text explicitly, load clipboard, refresh windows, select intended application, inspect blank Edit controls, select one, confirm writing. Readback verifies exact text; unsupported Codex/Arduino UI controls require manual clipboard. No blind keystrokes, Enter or build/upload. Do not select password or unrelated controls. 
Memory: historical revisions have a read-only viewer; missing current key clears preview; revocation of an existing active note remains possible at logical content quota. Maximum 500 content revisions plus at most 500 reserved tombstones (database physical page limit may still prevent writes).
Host tests: offline tests first, then multi-line plan and model suggestion with harmless inputs; file search in a disposable folder; history and revoke; UIA helper only in an empty disposable editor before Codex/Arduino testing. No live inference or UIA test is implied by offline CI. Preserve existing installation.

## Bounded handoff and compact harness
"Chờ copy / Dừng": user-armed one-shot clipboard watcher, polls for a new text value for up to 60 seconds, stops on first changed text or cancellation, asks before replacing the preview. No automatic clipboard persistence, network transfer, IDE submission or execution. Do not copy secrets while armed; OS clipboard remains shared. Task planner resets stale plans on invalid input and shows cumulative measured step processing time, not total task duration or model cost. Creates the library directory on first task use. Inspired by Microsoft Freehand's minimal harness and budget meter, but retains typed allowlisted steps and explicit confirmations for the local 4B model. No unrestricted shell, no autonomous context mutation, no claims of benchmark superiority. Reference: https://github.com/microsoft/FreeHand ; https://arxiv.org/abs/2612.02442 . Clipboard GUI and Windows UIA remain untested on the owner host.
