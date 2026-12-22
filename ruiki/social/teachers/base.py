"""SL-03 teacher contract. Every teacher returns the same response shape and reports cost."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

PURPOSES = frozenset({"analyze", "train"})
# Public material may be analyzed by a consented cloud teacher, but it is not training consent.
ALLOWED_ANALYZE_ORIGINS = frozenset({"licensed", "synthetic", "public"})
ALLOWED_TRAIN_ORIGINS = frozenset({"licensed", "synthetic"})
ALLOWED_CLOUD_DATA_ORIGINS = ALLOWED_ANALYZE_ORIGINS  # backward-compatible alias


class TeacherError(RuntimeError):
    pass


class TeacherTimeout(TeacherError):
    pass


class PolicyError(TeacherError):
    """Consent, privacy or purpose rules forbid this call."""


class BudgetExceeded(RuntimeError):
    pass


@dataclass(frozen=True)
class TeacherRequest:
    messages: list[dict[str, str]]
    sampling: dict[str, Any] = field(default_factory=dict)
    max_tokens: int = 1024
    timeout_s: float = 60.0
    data_origin: str = "unknown"
    purpose: str = "analyze"


@dataclass(frozen=True)
class TeacherResponse:
    text: str
    teacher_id: str
    model: str
    cost_usd: float
    latency_s: float
    usage: dict[str, Any] = field(default_factory=dict)


class Teacher(ABC):
    is_local: bool = True

    def __init__(self, teacher_id: str, model: str):
        self.teacher_id = teacher_id
        self.model = model

    @abstractmethod
    def generate(self, req: TeacherRequest) -> TeacherResponse:
        ...

    def max_cost(self, req: TeacherRequest) -> float:
        """Upper bound on the cost of one call, used for budget reservation before the call."""
        return 0.0
