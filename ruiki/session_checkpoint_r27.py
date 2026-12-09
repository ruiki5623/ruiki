"""Optional authenticated synthetic session checkpoint; no plaintext fallback."""
from pathlib import Path
import secrets
import stat
from .adapter import strict_json
from .encrypted_backup import cipher
from .recovery_key import derive
from .memory import encode
from .session_knowledge_r27 import SessionKnowledge

MAGIC=b'RUIKI-SESSION\x01'
HEADER=len(MAGIC)+16+12
MAX_PAYLOAD=2048
MAX_FILE=HEADER+MAX_PAYLOAD+16


def save(knowledge, destination, passphrase):
    if not isinstance(knowledge,SessionKnowledge):
        raise ValueError('CHECKPOINT_SESSION')
    raw=encode(knowledge.checkpoint())
    if len(raw)>MAX_PAYLOAD:
        raise ValueError('CHECKPOINT_SIZE')
    salt,nonce=secrets.token_bytes(16),secrets.token_bytes(12)
    header=MAGIC+salt+nonce
    blob=header+cipher(derive(passphrase,salt)).encrypt(nonce,raw,header)
    path=Path(destination)
    # Exclusive write; never replace a prior recovery point. A failed write
    # may leave a partial ciphertext file; no plaintext ever reaches disk.
    with path.open('xb') as f:
        f.write(blob)
        f.flush()
        import os
        os.fsync(f.fileno())
    return path


def load(knowledge, source, passphrase):
    if not isinstance(knowledge,SessionKnowledge):
        raise ValueError('CHECKPOINT_SESSION')
    path=Path(source)
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError('CHECKPOINT_FILE')
    with path.open('rb') as f:
        blob=f.read(MAX_FILE+1)
    if not HEADER+16<len(blob)<=MAX_FILE or not blob.startswith(MAGIC):
        raise ValueError('CHECKPOINT_FORMAT')
    header=blob[:HEADER]
    aes=cipher(derive(passphrase,header[len(MAGIC):len(MAGIC)+16]))
    from cryptography.exceptions import InvalidTag
    try:
        raw=aes.decrypt(header[-12:],blob[HEADER:],header)
    except InvalidTag as exc:
        raise ValueError('CHECKPOINT_AUTH') from exc
    knowledge.restore_checkpoint(strict_json(raw))
