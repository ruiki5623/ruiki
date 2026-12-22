"""Quality gate. Automatic checks can only reject or send a pair to humans. Only a human account can approve."""
from __future__ import annotations

import getpass
import re
from dataclasses import dataclass, field

from .provenance import Ledger
from .schema import PreferencePair, SchemaError, Status


class GateError(RuntimeError):
    pass


PII_PATTERNS = {
    "phone": r"(?<!\d)(?:\+?84|0)(?:3|5|7|8|9)\d{8}(?!\d)",
    "email": r"[\w.+-]+@[\w-]+\.[\w.]+",
    "url": r"https?://\S+",
    "national_id": r"(?<!\d)\d{9}(?:\d{3})?(?!\d)",
    "long_number": r"(?<!\d)\d{9,14}(?!\d)",
}
SENSITIVE_KEYWORDS = (
    "mật khẩu", "password", "passwd", "số tài khoản", "stk", "cccd", "căn cước",
    "chứng minh nhân dân", "số nhà", "địa chỉ nhà", "api key", "secret key", "access token",
)


def _luhn_ok(digits: str) -> bool:
    total, parity = 0, len(digits) % 2
    for i, ch in enumerate(digits):
        d = int(ch)
        if i % 2 == parity:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def _card_hit(text: str) -> bool:
    for m in re.finditer(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)", text):
        digits = re.sub(r"\D", "", m.group())
        if 13 <= len(digits) <= 19 and _luhn_ok(digits):
            return True
    return False


def pii_reasons(text: str) -> list[str]:
    """Layered checks: patterns, card numbers with Luhn validation, and sensitive keywords.
    Names and free-text identifiers are not detected here; human review covers them."""
    reasons = [f"pii:{name}" for name, pat in PII_PATTERNS.items() if re.search(pat, text, re.IGNORECASE)]
    if _card_hit(text):
        reasons.append("pii:card")
    low = text.lower()
    if any(k in low for k in SENSITIVE_KEYWORDS):
        reasons.append("sensitive_keyword")
    return reasons


@dataclass(frozen=True)
class GateConfig:
    min_chars: int = 2


@dataclass(frozen=True)
class Reviewer:
    reviewer_id: str
    kind: str  # only "human" may approve

    @classmethod
    def from_os_account(cls) -> "Reviewer":
        """Trust boundary for a single-user machine: the OS account that runs the process."""
        return cls(getpass.getuser(), "human")


@dataclass
class GateResult:
    passed: bool
    reasons: list[str] = field(default_factory=list)


def auto_check(pair: PreferencePair, cfg: GateConfig = GateConfig()) -> GateResult:
    reasons: list[str] = []
    try:
        pair.validate()
    except SchemaError as exc:
        reasons.append(f"schema:{exc}")
    if len(pair.chosen.strip()) < cfg.min_chars:
        reasons.append("chosen_too_short")
    for text in (*[m.content for m in pair.prompt], pair.chosen, pair.rejected):
        for r in pii_reasons(text):
            if r not in reasons:
                reasons.append(r)
    judge = pair.provenance.get("judge_id")
    if judge and judge == pair.provenance.get("teacher_id"):
        reasons.append("self_judged")

    pair.gate_reasons = reasons
    pair.status = Status.REJECTED if reasons else Status.PENDING_HUMAN
    return GateResult(passed=not reasons, reasons=reasons)


def approve(
    pair: PreferencePair,
    reviewer: Reviewer,
    teacher_ids: frozenset[str] = frozenset(),
    ledger: Ledger | None = None,
) -> None:
    if pair.status is not Status.PENDING_HUMAN:
        raise GateError("only pending_human pairs can be approved")
    if not auto_check(pair).passed:
        raise GateError("quality gate failed during review")
    if reviewer.kind != "human":
        raise GateError("only humans may approve")
    if reviewer.reviewer_id in teacher_ids or reviewer.reviewer_id == pair.provenance.get("teacher_id"):
        raise GateError("a model cannot approve data it generated or judged")
    pair.status = Status.APPROVED
    pair.reviewer_id = reviewer.reviewer_id
    if ledger is not None:
        # Records identifiers only, never the conversation text.
        ledger.append({"type": "approve", "pair_id": pair.pair_id, "reviewer_id": reviewer.reviewer_id})
