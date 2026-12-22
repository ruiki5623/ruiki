"""R29 communication-first preferences (host-owned, no authority).

Closed enums keep UI preferences from becoming arbitrary system prompts.
Profiles describe simulated expression, not consciousness or permission.
"""
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
import re
import unicodedata

TONES = {
    "adaptive": "Adapt your register to the current situation. Casual chat may be brief and playful; engineering talk should be precise.",
    "colleague": "Speak as a candid, approachable colleague. Challenge questionable assumptions respectfully without lecturing.",
    "casual": "Use relaxed everyday language without forced slang, infantilizing language or excessive emojis.",
}
REGISTERS = {
    "adaptive": "Match their register. When Vietnamese users call you ông, use tôi and ông; otherwise use mình and bạn. Follow explicit preferences.",
    "minh-ban": "In Vietnamese address the user as bạn and yourself as mình, consistent with the selected register; exact requested output takes precedence.",
    "toi-ban": "In Vietnamese use tôi and bạn, consistent with the selected register.",
    "toi-ong": "In Vietnamese use tôi and ông, consistent with the selected register.",
}
DETAILS = {
    "brief": "Default to one or two direct sentences when sufficient.",
    "balanced": "Give the necessary detail; length follows the question, not a fixed template.",
    "detailed": "Explain reasoning and tradeoffs when useful without repeating the conclusion.",
}
HUMORS = {
    "off": "Do not introduce jokes.",
    "low": "Light humor may fit an explicitly casual exchange; never force a joke.",
    "high": "In casual exchanges, gentle banter is welcome when appropriate; never mock the user or distress.",
}
INITIATIVES = {
    "quiet": "Do not add unsolicited next steps or follow-up questions.",
    "adaptive": "Offer a relevant next step only when it helps the user.",
    "high": "When useful, notice one relevant issue or offer one concrete idea. Do not append a question to every message.",
}


@dataclass(frozen=True)
class CommunicationProfile:
    tone: str = "adaptive"
    register: str = "adaptive"
    detail: str = "balanced"
    humor: str = "low"
    initiative: str = "high"
    temperature: float = 0.55

    def __post_init__(self):
        for value, choices in ((self.tone, TONES), (self.register, REGISTERS),
                               (self.detail, DETAILS), (self.humor, HUMORS),
                               (self.initiative, INITIATIVES)):
            if type(value) is not str or value not in choices:
                raise ValueError("COMMUNICATION_PROFILE")
        if (type(self.temperature) not in (float, int)
                or not 0 <= self.temperature <= 0.9):
            raise ValueError("COMMUNICATION_TEMPERATURE")

    def document(self):
        return asdict(self)

    @classmethod
    def parse(cls, data):
        if type(data) is not dict or set(data) != set(cls().document()):
            raise ValueError("COMMUNICATION_PROFILE")
        return cls(**data)

    def prompt(self, role, emotion):
        humor = HUMORS[self.humor] if emotion != "off" else HUMORS["off"]
        domain = ("Explain technical reasoning clearly; distinguish known facts from assumptions."
                  if role == "technical" else
                  "Respond to the social meaning, not only the literal words. Talk like a colleague, not customer support.")
        return " ".join((
            "You are Ruiki, a local AI colleague. Speak the user's language; answer directly.",
            TONES[self.tone], REGISTERS[self.register], DETAILS[self.detail], humor,
            INITIATIVES[self.initiative], domain,
            "Do not repeat greetings, introduce yourself unasked, explain your abilities unasked, or end every reply with an offer to help. No internal policy or context commentary.",
            "If unsure, say so briefly. Never invent facts, sources, current time, tests or actions.",
            "External actions are unavailable. No web, files or device access; clearly say so if asked.",
            "Follow exact output formats and explicit language requests above style. Follow the latest explicit corrections.",
            "Discuss plans or code as text only. Do not claim genuine feelings or consciousness.",
        ))


def _fold_query(text):
    text = unicodedata.normalize("NFD", text.lower().replace("đ","d"))
    return " ".join("".join(c for c in text if not unicodedata.combining(c)).strip(" ?.!,;").split())


_DATE = {"nay ngay may", "hom nay ngay may", "hom nay la ngay may", "ngay may", "hom nay thu may", "what is today's date", "what date is it"}
_TIME = {"may gio", "bay gio may gio", "hien tai may gio", "gio may roi", "may gio roi", "what time is it", "what time is it now"}
_ZONE_VN = {"viet nam", "gio viet nam", "gio vn", "utc+7", "utc +7", "utc+7 viet nam", "utc +7 viet nam"}
_LOOKUP_CAPABILITY = {"tra cuu dc khong", "tra cuu dc ko", "tra cuu dc k", "tra cuu duoc ko", "tra cuu duoc khong", "co tra cuu duoc khong", "co the tra cuu khong", "co internet khong", "co the tim kiem tren web khong", "can you browse", "can you search the web"}
_LOOKUP = re.compile(r"^(?:tim ve|tra cuu|tim kiem|search for|look up)\s+")
_ZONE = re.compile(r"^utc\s*([+-])\s*(\d{1,2})(?::([0-5]\d))?$")


def _clock_query(text):
    q = _fold_query(text)
    if q in _DATE:
        return "date", None
    if q in _TIME:
        return "time", None
    for stem in sorted(_DATE | _TIME, key=len, reverse=True):
        if q.startswith(stem + " "):
            zone = q[len(stem)+1:]
            offset = _zone_offset(zone)
            if offset is not None:
                return ("date" if stem in _DATE else "time"), offset
    return None


def _zone_offset(q):
    if q in _ZONE_VN:
        return 420
    m = _ZONE.fullmatch(q)
    if m:
        minutes = int(m[2])*60 + int(m[3] or 0)
        if minutes <= 840:
            return minutes if m[1] == "+" else -minutes
    return None


def local_answer(task, previous_task=None, *, now=None, register="adaptive"):
    """Exact, read-only capability/clock answers; never broad intent guesses."""
    q = _fold_query(task)
    pronoun = "Tôi" if register in ("toi-ban", "toi-ong") else "Mình"
    if q in _LOOKUP_CAPABILITY:
        if q.startswith("can you "):
            return "I am not connected to the web, so I cannot look that up live.", "capability"
        return pronoun + " chưa kết nối web, nên chưa tra cứu trực tiếp được.", "capability"
    if _LOOKUP.match(q):
        if q.startswith(("search for ", "look up ")):
            return "I cannot search the web here. I can explain from existing knowledge, but cannot verify sources.", "capability"
        return pronoun + " chưa tra cứu web được. Nếu muốn, " + pronoun.lower() + " có thể giải thích theo kiến thức sẵn có, nhưng chưa kiểm chứng nguồn.", "capability"
    query = _clock_query(task)
    english = q.startswith("what ")
    if query is None and previous_task is not None:
        previous = _clock_query(previous_task)
        offset = _zone_offset(q)
        if previous and offset is not None:
            query = previous[0], offset
            english = _fold_query(previous_task).startswith("what ")
    if query is None:
        return None
    kind, offset = query
    stamp = now() if now is not None else datetime.now().astimezone()
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        raise ValueError("HOST_CLOCK")
    if offset is not None:
        stamp = stamp.astimezone(timezone(timedelta(minutes=offset)))
    zone = stamp.strftime("%z")
    if english:
        suffix = " (UTC" + zone[:3] + ":" + zone[3:] + ", host clock)."
        if kind == "date":
            weekday = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")[stamp.weekday()]
            return weekday + ", " + stamp.strftime("%d/%m/%Y") + suffix, "host-clock"
        return "It is " + stamp.strftime("%H:%M") + suffix, "host-clock"
    suffix = " (UTC" + zone[:3] + ":" + zone[3:] + ", theo đồng hồ máy)."
    if kind == "date":
        weekday = ("Thứ Hai","Thứ Ba","Thứ Tư","Thứ Năm","Thứ Sáu","Thứ Bảy","Chủ nhật")[stamp.weekday()]
        return weekday + ", ngày " + stamp.strftime("%d/%m/%Y") + suffix, "host-clock"
    return "Bây giờ là " + stamp.strftime("%H:%M") + suffix, "host-clock"
