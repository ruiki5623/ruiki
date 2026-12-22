"""Local evidence store. Raw prompts and responses are encrypted at rest and expire after a retention window.

Requires the `cryptography` package and the RUIKI_EVIDENCE_KEY environment variable.
If either is missing, the store refuses to start instead of writing plaintext.
Keep the root directory out of Git (see .gitignore in the checkpoint notes).
"""
from __future__ import annotations

import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .schema import canonical_json, sha256_text
from .paths import guarded, create_bytes


class EvidenceError(RuntimeError):
    pass


_ID = re.compile(r"[0-9a-f]{8,64}")


class EvidenceStore:
    def __init__(self, root: str | Path, key: bytes | None = None):
        try:
            from cryptography.fernet import Fernet
        except ImportError as exc:
            raise EvidenceError("cryptography is required; refusing to store evidence unencrypted") from exc
        raw_key = key if key is not None else os.environ.get("RUIKI_EVIDENCE_KEY", "").encode("utf-8")
        if not raw_key:
            raise EvidenceError("RUIKI_EVIDENCE_KEY is not set")
        try:
            self._fernet = Fernet(raw_key)
        except (ValueError, TypeError) as exc:
            raise EvidenceError("invalid evidence key") from exc
        self.root = guarded(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, record_id: str) -> Path:
        if not _ID.fullmatch(record_id):
            raise EvidenceError("record id must be lowercase hex")
        return guarded(self.root / f"{record_id}.bin")

    def put(self, record_id: str, payload: dict[str, Any], retain_days: int = 30, now: datetime | None = None) -> str:
        now = now or datetime.now(timezone.utc)
        body = {"expires_at": (now + timedelta(days=retain_days)).isoformat(), "payload": payload}
        plain = canonical_json(body)
        create_bytes(self._path(record_id), self._fernet.encrypt(plain.encode("utf-8")))
        return sha256_text(plain)

    def _open(self, path: Path) -> dict[str, Any]:
        from cryptography.fernet import InvalidToken

        try:
            return json.loads(self._fernet.decrypt(path.read_bytes()).decode("utf-8"))
        except InvalidToken as exc:
            raise EvidenceError(f"cannot decrypt {path.name}: wrong key or corrupted file") from exc

    def get(self, record_id: str, now: datetime | None = None) -> dict[str, Any]:
        now = now or datetime.now(timezone.utc)
        body = self._open(self._path(record_id))
        if datetime.fromisoformat(body["expires_at"]) <= now:
            raise EvidenceError("record has expired; run purge()")
        return body["payload"]

    def purge(self, now: datetime | None = None) -> int:
        now = now or datetime.now(timezone.utc)
        removed = 0
        for path in self.root.glob("*.bin"):
            if datetime.fromisoformat(self._open(path)["expires_at"]) <= now:
                path.unlink()
                removed += 1
        return removed
