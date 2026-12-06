# R19 — persistent workspace and explicit user memory
2026-12-06. [Workspace](../../ruiki/workspace.py), [tests](../../tests/test_workspace.py), [full test output](r19-test-output.txt).

Adds an opt-in workspace around the existing Core, without modifying the demo, shell or Core schema version. Explicit creation starts empty; no synthetic seed or user note is silently installed. A separate workspace schema marker identifies version 1. Opening requires the Core application/version identifiers, required table names, workspace version, SQLite quick_check and foreign_key_check; legacy or unknown versions are refused, not migrated. Status checks current skill eligibility against existing evidence and receipt gates. User notes use a separate table, exact ASCII keys, UTF-8 body, revision compare-and-set, explicit deletion with tombstone (no old note body retained by the logical table), and 256 total key slots including tombstones, maximum 4096 UTF-8 bytes per note. Notes do not become evidence or enter model prompts. The workspace exposes Core through a trusted local Python API.

Backups use SQLite's backup API into a new exclusive destination, then verify the destination's structural checks; existing files cannot be overwritten. A 30-second progress callback is best-effort, not a hard deadline. Recovery is demonstrated by opening the backup as a separate workspace. Backup preserves verified skill execution and earlier note state. No live restore over existing DB, encryption, authenticated integrity, hostile database sandbox or secure erasure. Use trusted local directories, not untrusted/concurrently replaced paths.

Actual run in Linux CPython 3.13.5 SQLite 3.46.1: all previous package/test Python blobs and R18 fixtures/R17 reference matched current GitHub tree before commit. 94/94 unit test methods passed in 11.785s (80 existing and 14 new). CLI smoke run: init, put, get, backup and reopen status succeeded in a disposable directory. Tests cover two-connection revision conflict, UTF-8 limit, tombstone quota, persistence, existing and missing path rejection, legacy/future workspace marker, evidence separation, backup no-overwrite, backup execution of 21 mm, and stale skill status. New source/test/log read-back blobs match local executed hashes e1c1b46acf5d0e0a126750e90d315007f62537c7, 893390c0e258f68467a8a45a236dd15cfc91559e, e942e4d10cdc7df9ec517369daed4d87941cc9f0.

## Use from repository root (PowerShell)
Prefer a data directory outside the repository. Create the parent directory first.
```powershell
python -m ruiki.workspace init F:/RuikiData/workspace.db
'Example note' | python -m ruiki.workspace put F:/RuikiData/workspace.db --key project --expected 0
python -m ruiki.workspace get F:/RuikiData/workspace.db --key project
python -m ruiki.workspace status F:/RuikiData/workspace.db
python -m ruiki.workspace backup F:/RuikiData/workspace.db --destination F:/RuikiData/backup.db
```
These are example Windows commands; smoke tests were on Linux. Notes are plaintext. Never store credentials or share workspace/backups with public reviewers. Deletion is logical, not guaranteed removal of bytes from SQLite free pages, journals or backups. Reusing a key requires its current revision, including after deletion.

## Limits and next step
R19 first slice, not unified alpha. Creation is not crash-atomic and concurrent initialization unsupported. Table-name checks do not attest full schema, triggers, or semantic integrity of every historical record; reopening is not a security boundary. Backup structural checks do not verify all business-level evidence or receipts, and process crash may leave an incomplete destination. No migration or compaction, tombstone slots can exhaust quota, note search or automatic memory retrieval, persistent conversation, cross-domain integration, provider sandbox, model or target hardware validation. No new runtime dependency. Next: unify workspace-backed task and explicit memory retrieval with a host-controlled scope; test retention and migration on copies; extend primitives beyond scaling, actual local inference and independent held-out evaluation. Preserve the existing R18a documentation.
