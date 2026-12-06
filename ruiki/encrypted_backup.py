"""Optional authenticated snapshot export. Live workspace remains plaintext."""
from contextlib import closing, contextmanager
from pathlib import Path
import secrets
import sqlite3
from .workspace import Workspace, check

MAGIC = b'RUIKI-SNAPSHOT\x01'
MAX_BYTES = 16 * 1024 * 1024


def cipher(key):
    if type(key) is not bytes or len(key) != 32:
        raise ValueError('KEY_LENGTH')
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    except ImportError as exc:
        raise ValueError('CRYPTO_BACKEND_REQUIRED') from exc
    return AESGCM(key)


def export(workspace, destination, key):
    aes = cipher(key)
    if not isinstance(workspace, Workspace): raise ValueError('WORKSPACE')
    destination = Path(destination)
    with closing(sqlite3.connect(':memory:')) as snapshot:
        snapshot.execute('PRAGMA temp_store=MEMORY')
        with workspace.core.tx():
            pages = workspace.core.db.execute('PRAGMA page_count').fetchone()[0]
            size = workspace.core.db.execute('PRAGMA page_size').fetchone()[0]
            if pages * size > MAX_BYTES: raise ValueError('SNAPSHOT_SIZE')
            # Serialize the consistent source inside its existing transaction.
            raw = workspace.core.db.serialize()
        if len(raw) > MAX_BYTES: raise ValueError('SNAPSHOT_SIZE')
        # SQLite deserialize cannot open WAL-format images. Normalize only
        # the private serialized copy, per sqlite.org/c3ref/deserialize.html.
        if raw.startswith(b'SQLite format 3\x00') and raw[18:20] == b'\x02\x02':
            raw = raw[:18] + b'\x01\x01' + raw[20:]
        snapshot.deserialize(raw)
        check(snapshot)
    nonce = secrets.token_bytes(12)
    header = MAGIC + nonce
    encrypted = aes.encrypt(nonce, raw, header)
    # No plaintext fallback and no overwrite. Only ciphertext reaches this file.
    with destination.open('xb') as out:
        out.write(header + encrypted)
    return destination


@contextmanager
def recovered_snapshot(path, key):
    """Authenticate, then open a read-only-by-default in-memory recovery view."""
    aes = cipher(key)
    from cryptography.exceptions import InvalidTag
    header_size = len(MAGIC) + 12
    with Path(path).open('rb') as src:
        blob = src.read(MAX_BYTES + header_size + 17)
    if not header_size + 16 < len(blob) <= MAX_BYTES + header_size + 16 or not blob.startswith(MAGIC):
        raise ValueError('SNAPSHOT_FORMAT')
    header = blob[:header_size]
    try:
        raw = aes.decrypt(header[-12:], blob[header_size:], header)
    except InvalidTag as exc:
        raise ValueError('SNAPSHOT_AUTH') from exc
    with closing(sqlite3.connect(':memory:')) as db:
        db.execute('PRAGMA temp_store=MEMORY')
        db.deserialize(raw)
        check(db)
        db.execute('PRAGMA query_only=ON')
        yield db, len(raw)


def inspect_snapshot(path, key):
    with recovered_snapshot(path, key) as (db, size):
        return {'workspace_version': db.execute('SELECT version FROM workspace_meta').fetchone()[0],
                'notes': db.execute('SELECT count(*) FROM user_note WHERE deleted=0').fetchone()[0],
                'snapshot_bytes': size}
