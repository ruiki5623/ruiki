"""Provenance and an append-only, hash-chained ledger. The ledger stores hashes only, never conversation text."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .schema import canonical_json, sha256_text
from .paths import guarded, create_bytes

GENESIS = "0" * 64


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def make_provenance(
    *,
    source_id: str,
    teacher_id: str,
    model: str,
    prompt_version: str,
    sampling: dict[str, Any],
    cost_usd: float,
    raw_text: str,
    judge_id: str | None = None,
    conversation_id: str | None = None,
) -> dict[str, Any]:
    return {
        "source_id": source_id,
        "teacher_id": teacher_id,
        "model": model,
        "prompt_version": prompt_version,
        "created_at": utc_now(),
        "sampling": dict(sampling),
        "cost_usd": float(cost_usd),
        "raw_sha256": sha256_text(raw_text),
        "judge_id": judge_id,
        "conversation_id": conversation_id,
    }


class Ledger:
    def __init__(self, path: str | Path):
        self.path = guarded(path)

    def _read(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        lines = self.path.read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines if line.strip()]

    def append(self, event: dict[str, Any]) -> str:
        if not self.verify():
            raise ValueError("LEDGER_TAMPERED")
        records = self._read()
        prev = records[-1]["hash"] if records else GENESIS
        record: dict[str, Any] = {"ts": utc_now(), "event": event, "prev": prev}
        record["hash"] = sha256_text(prev + canonical_json(record))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        return record["hash"]

    def verify(self) -> bool:
        prev = GENESIS
        for rec in self._read():
            if rec.get("prev") != prev:
                return False
            body = {k: v for k, v in rec.items() if k != "hash"}
            if sha256_text(prev + canonical_json(body)) != rec.get("hash"):
                return False
            prev = rec["hash"]
        return True

    def checkpoint(self) -> str:
        records = self._read()
        return records[-1]["hash"] if records else GENESIS

    def contains(self, digest: str) -> bool:
        return any(r["hash"] == digest for r in self._read()) and self.verify()


def write_checkpoint(ledger: Ledger, path: str | Path) -> str:
    """Write only the head hash. Commit this file to Git to anchor the ledger without putting data in Git."""
    digest = ledger.checkpoint()
    create_bytes(path, f"{digest}  {ledger.path.name}\n".encode("utf-8"))
    return digest
