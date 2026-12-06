"""Portable recovery envelope for a random snapshot key; no password persistence."""
from pathlib import Path
import secrets
from .encrypted_backup import cipher

MAGIC = b'RUIKI-RECOVERY\x01'
SALT_SIZE = 16
NONCE_SIZE = 12
# Version 1 fixes the cost parameters: untrusted files cannot request arbitrary work.
N, R, P = 2**17, 8, 1
HEADER_SIZE = len(MAGIC) + SALT_SIZE + NONCE_SIZE
FILE_SIZE = HEADER_SIZE + 32 + 16


def derive(passphrase, salt):
    if type(passphrase) is not bytes or not 16 <= len(passphrase) <= 1024:
        raise ValueError('PASSPHRASE_LENGTH')
    try:
        from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
    except ImportError as exc:
        raise ValueError('CRYPTO_BACKEND_REQUIRED') from exc
    return Scrypt(salt=salt, length=32, n=N, r=R, p=P).derive(passphrase)


def wrap(key, passphrase, destination):
    if type(key) is not bytes or len(key) != 32: raise ValueError('KEY_LENGTH')
    salt, nonce = secrets.token_bytes(SALT_SIZE), secrets.token_bytes(NONCE_SIZE)
    header = MAGIC + salt + nonce
    payload = cipher(derive(passphrase, salt)).encrypt(nonce, key, header)
    destination = Path(destination)
    with destination.open('xb') as out:
        out.write(header + payload)
    return destination


def unwrap(path, passphrase):
    with Path(path).open('rb') as src:
        blob = src.read(FILE_SIZE + 1)
    if len(blob) != FILE_SIZE or not blob.startswith(MAGIC):
        raise ValueError('RECOVERY_FORMAT')
    header = blob[:HEADER_SIZE]
    salt, nonce = header[len(MAGIC):len(MAGIC)+SALT_SIZE], header[-NONCE_SIZE:]
    aes = cipher(derive(passphrase, salt))
    from cryptography.exceptions import InvalidTag
    try:
        return aes.decrypt(nonce, blob[HEADER_SIZE:], header)
    except InvalidTag as exc:
        raise ValueError('RECOVERY_AUTH') from exc
