# R22 — authenticated snapshot export (partial security milestone)
2026-12-06. [Implementation](../../ruiki/encrypted_backup.py), [tests](../../tests/test_encrypted_backup.py), [full regression output](r22-test-output.txt).

## Decision and blocker
SQLCipher is the preferred candidate for transparent full-database encryption, including database pages and appropriate journaling behavior. Consult the [SQLCipher API](https://www.zetetic.net/sqlcipher/sqlcipher-api/) and [migration guide](https://www.zetetic.net/sqlcipher/encrypting-plaintext-databases/). The existing Linux container has neither sqlcipher executable, shared library nor sqlcipher3/pysqlcipher3 Python bindings. Windows binding, supported version, build reproducibility, license, FTS5 compatibility, and recovery workflow remain to be verified. No SQLCipher installed or executed. Windows [DPAPI](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata) current-user key wrapping is a candidate, not implemented; cross-device recovery needs separate key handling.

Implement a limited optional authenticated export now using the already installed cryptography 46.0.4 library, not a custom cipher. See [AESGCM documentation](https://cryptography.io/en/stable/hazmat/primitives/aead/). This does NOT encrypt the live workspace or replace the old plaintext backup API. No claim of safe sensitive-data deployment. The dependency is optional and loaded only when encrypted snapshot APIs are invoked; no installation performed, no cloud/API required. Deployment dependency provenance/pin still requires review.

## Implementation
Trusted host provides a random 32-byte key, never embedded in code, stored by this module or passed through command line arguments. Existing workspace transaction bounds serialized SQLite snapshot to 16 MiB. Snapshot is deserialized and checked in an in-memory SQLite connection before export. AES-256-GCM encrypts the complete serialized database with fresh random 96-bit nonce and authenticates versioned header (magic plus nonce); file contains header, ciphertext and tag. Exclusive creation prevents overwrite. No plaintext snapshot file intentionally created. Inspect validates format/size, authenticates before parsing SQLite and checks the recovered snapshot in memory. It reports metadata only. Wrong key/tamper reject; missing backend raises CRYPTO_BACKEND_REQUIRED, no plaintext fallback in this API.

No live restoration API, key persistence, DPAPI integration, password KDF, rotation, atomic crash-safe publication, rollback prevention, or encryption for source DB, existing backups, journal, swap/pagefile, logs or process memory. Python cannot guarantee zeroization. Whole-image copies and authenticated ciphertext allocations can exceed the snapshot size in memory. Size limit is a provisional prototype cap; large workspaces and WAL-mode/alternate SQLite builds not validated. A crash or disk write failure can leave an incomplete encrypted destination. The snapshot can contain logically deleted historical bytes inside ciphertext. Do not store sensitive real-world records in the current plaintext workspace. Do not expose keys or decrypted data. Losing the key prevents recovery; key management/recovery must be designed before use.

## Actual execution
Linux CPython 3.13.5, SQLite 3.46.1, cryptography 46.0.4. Targeted 10/10 passed in 0.366s; full suite 128/128 passed in 12.636s (118 existing and 10 new; no skips in this environment). Tests cover a seeded skill-containing snapshot, plaintext marker/header absence in output, wrong key, tag corruption, truncation, nonce difference, plaintext rejection, exclusive creation, key length, snapshot size and snapshot isolation after source change. Not a security audit or exhaustive leakage scan. Source/test/log blobs match actual local executed files.

Illustrative smoke timing only: one-note workspace serialized 159744 bytes; encrypted export 159787 bytes (43-byte overhead). Seven sequential export/inspect pairs on same development container, medians 0.630 ms export and 0.546 ms inspect (first call included library loading). Not a performance distribution, memory benchmark or target-machine measurement. No Windows, GPU, SQLCipher or DPAPI test.

Run from repo root in an environment with a vetted compatible cryptography package:
```sh
python -m unittest discover -s tests -p test_encrypted_backup.py -v
python -m unittest discover -s tests -v
```
Tests use generated disposable keys and synthetic records; if optional backend missing, the encrypted-backup suite is skipped, not evidence of encryption success.

## Release gate remains open
R22a: actual SQLCipher connection factory with no plaintext fallback; full Core/FTS5/schema/backup regression, wrong-key and wrong-backend rejection, authenticated/encrypted recovery into new destination, current-user OS key protection and portable recovery plan, source-copy migration and residual plaintext audit. Do not label live workspace encrypted until tested on the intended platform. Continue R23 adaptive routing on non-sensitive fixtures without weakening this gate.
