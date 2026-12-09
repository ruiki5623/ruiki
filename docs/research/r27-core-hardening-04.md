# R27 core hardening — checkpoint 04 (development only)

Security/Knowledge: R27 personal notes (personal.py, workflow.py,
snapshot_r27.py) and skill/trial databases (skills_r27.py, evolution_r27.py)
are distinct from the R22 workspace/core database (workspace.py, store.py).
Existing authenticated encrypted_backup and recovery_key cover snapshots of
the latter, not live R27 notes/skills. Revocation is not secure deletion.

Fix exact-key and FTS joins to require revision key identity, including the
direct library API. Synthetic corrupt current mapping must not return another
key's body or count as active for revocation. This is not full FTS integrity
verification. Persistent UI warning and explicit plaintext save confirmation
are defense in depth, not a guarantee that data is non-sensitive.

Candidate SQLCipher: official API
https://www.zetetic.net/sqlcipher/sqlcipher-api/ and source
https://github.com/sqlcipher/sqlcipher. Stock SQLite ignores unknown PRAGMAs;
detect cipher_version on in-memory connection before creating a disk fixture.
Do not install a package automatically or endorse a build. sqlcipher3.dbapi2
is an unapproved candidate interface, not a pinned or audited dependency.

Explicit command (only if owner already has a trusted candidate backend):
```powershell
python -B -m ruiki.cipher_probe_r27 --run-synthetic
```
Random throwaway key/marker; isolated temp directory; FTS5 write/reopen/search,
wrong-key rejection, header/marker screening, quick_check and cleanup.
No real data, key persistence, network, migrations, automatic fallback,
or release integration. Stock SQLite/missing backend regression only; positive
encrypted runtime not exercised by CI. CAPABILITY_PASS would be screening
evidence, not cryptographic proof or live storage acceptance.

Required before adoption: pinned Python 3.13 Windows x64 build, license and
transitive dependency audit; validate rollback journal, WAL, temp files,
crash recovery, backup, quota and FTS parity; measure latency and RAM.
Design per-store random keys with audited Windows user-bound protection and
explicit recovery envelope, no keys in argv/env/logs, rotation and loss tests.
Separate threat model for offline disk theft vs unlocked host/malware,
paging/dumps and backups; no secure deletion claim for SSD. No destructive
migration or plaintext fallback. User-approved copy migration only after
verification and recovery testing. Existing live_data_security stays BLOCKED.
R25/R26 gates and release untouched. No real backend run or CI result claimed.
