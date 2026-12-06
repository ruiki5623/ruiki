# R26 — Owner holdout commitment

Recorded 2026-12-06. Status: HASH_RECEIVED / ENTRY_CONFIRMATION_PENDING.

Owner-supplied SHA-256 of private holdout file:

`230240e5ecce1125ee7adab23407e3a0ebb7f8bcbeaf42041d38fa4b699466a2`

The digest is syntactically valid (64 hexadecimal characters). The implementation author has not received or inspected the holdout contents. This is a commitment supplied by the owner, not a recomputed digest or proof of independence. The file remains private. Its creation date, scenario counts, independent authoring method and owner confirmation that the implementation author has not seen the cases remain to be confirmed privately. No holdout content or author identity is recorded here.

Preserved R25 collection source offered at `0ca5c5083086a022ef7152dc8af4e6e5c7f8a444`; research documentation baseline `5a3ef47799f4e4c67d7dd0d07d629e7c9871b718`.

Before opening Core edits, complete the [corrective entry gate](r26-corrective-entry-gate.md). Verify the exact file hash when the holdout is later opened, after freezing the corrective snapshot and evaluation protocol. A changed digest requires a separately documented commitment; do not replace this record silently.
