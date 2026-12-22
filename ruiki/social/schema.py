"""SL-02 data model: messages, preference pairs, canonical hashing."""
from __future__ import annotations

import hashlib
import json
import unicodedata
import math
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Status(str, Enum):
    CANDIDATE = "candidate"
    PENDING_HUMAN = "pending_human"
    APPROVED = "approved"
    REJECTED = "rejected"


ALLOWED_ROLES = frozenset({"system", "user", "assistant"})
MAX_TEXT_CHARS = 8000
REQUIRED_PROVENANCE = (
    "source_id",
    "teacher_id",
    "prompt_version",
    "created_at",
    "sampling",
    "cost_usd",
    "raw_sha256",
)


class SchemaError(ValueError):
    """Raised when a record violates the SL-02 schema."""


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def normalize_text(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


@dataclass(frozen=True)
class Message:
    role: str
    content: str

    def validate(self) -> None:
        if self.role not in ALLOWED_ROLES:
            raise SchemaError(f"invalid role: {self.role!r}")
        if not isinstance(self.content, str) or not self.content.strip():
            raise SchemaError("empty message content")
        if len(self.content) > MAX_TEXT_CHARS:
            raise SchemaError("message too long")

    def to_dict(self) -> dict[str, str]:
        return {"role": self.role, "content": self.content}


def prompt_key(messages: list[Message]) -> str:
    """Stable key for a prompt. Grouping by this key keeps one prompt on one side of the holdout split."""
    return sha256_text(canonical_json([(m.role, normalize_text(m.content)) for m in messages]))


@dataclass
class PreferencePair:
    prompt: list[Message]
    chosen: str
    rejected: str
    skills: list[str]
    provenance: dict[str, Any]
    status: Status = Status.CANDIDATE
    gate_reasons: list[str] = field(default_factory=list)
    reviewer_id: str | None = None

    @property
    def prompt_key(self) -> str:
        return prompt_key(self.prompt)

    @property
    def content_hash(self) -> str:
        body = {
            "p": [m.to_dict() for m in self.prompt],
            "c": normalize_text(self.chosen),
            "r": normalize_text(self.rejected),
        }
        return sha256_text(canonical_json(body))

    @property
    def pair_id(self) -> str:
        return self.content_hash[:16]

    def validate(self) -> None:
        if not self.prompt:
            raise SchemaError("empty prompt")
        for message in self.prompt:
            message.validate()
        if self.prompt[-1].role != "user":
            raise SchemaError("prompt must end with a user turn")
        for name, text in (("chosen", self.chosen), ("rejected", self.rejected)):
            if not isinstance(text, str) or not text.strip():
                raise SchemaError(f"empty {name}")
            if len(text) > MAX_TEXT_CHARS:
                raise SchemaError(f"{name} too long")
        if normalize_text(self.chosen) == normalize_text(self.rejected):
            raise SchemaError("chosen equals rejected")
        missing = [k for k in REQUIRED_PROVENANCE if k not in self.provenance]
        if missing:
            raise SchemaError(f"missing provenance fields: {missing}")
        if not all(isinstance(self.provenance[k], str) and self.provenance[k].strip() for k in ("source_id", "teacher_id", "prompt_version", "created_at")):
            raise SchemaError("invalid provenance identity")
        if not isinstance(self.provenance["sampling"], dict) or not re.fullmatch(r"[a-f0-9]{64}", str(self.provenance["raw_sha256"])):
            raise SchemaError("invalid provenance metadata")
        cost = self.provenance["cost_usd"]
        if type(cost) not in (int, float) or not math.isfinite(cost) or cost < 0:
            raise SchemaError("invalid cost")
        if not isinstance(self.status, Status):
            raise SchemaError("invalid status")

    def to_dict(self) -> dict[str, Any]:
        return {
            "pair_id": self.pair_id,
            "prompt": [m.to_dict() for m in self.prompt],
            "chosen": self.chosen,
            "rejected": self.rejected,
            "skills": list(self.skills),
            "provenance": dict(self.provenance),
            "status": self.status.value,
            "gate_reasons": list(self.gate_reasons),
            "reviewer_id": self.reviewer_id,
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "PreferencePair":
        pair = cls(
            prompt=[Message(m["role"], m["content"]) for m in d["prompt"]],
            chosen=d["chosen"],
            rejected=d["rejected"],
            skills=list(d.get("skills", [])),
            provenance=dict(d["provenance"]),
            status=Status(d.get("status", Status.CANDIDATE.value)),
            gate_reasons=list(d.get("gate_reasons", [])),
            reviewer_id=d.get("reviewer_id"),
        )
        pair.validate()
        return pair
