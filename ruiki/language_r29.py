"""Small Vietnamese discourse cues, not a general intent classifier.

Host-owned register state contains only closed labels. Text is never rewritten,
no model call is added, and cues cannot grant permission or become instructions.
"""
from dataclasses import dataclass
import re
import unicodedata
from .social_intent_r29 import classify


def _normalized(text):
    return " ".join(unicodedata.normalize("NFC", text).casefold().strip().split())


def _short(text):
    # Only use this for lexical matching, never for the actual user message.
    q = _normalized(text)
    return re.sub(r"(?:[.!?]+|\s*(?::\)+|:d|=\)+))+$", "", q).strip()


# Explicit instructions are intentionally narrow: quotes, narratives, code and
# ambiguous Vietnamese terms must not mutate preferences.
_END = r"(?:\s+(?:nhé|nha|ạ|đi|thôi|từ giờ))?"
_EXPLICIT = (
    ("toi-ong", r"(?:gọi tôi là ông[,]?\s+(?:và\s+)?xưng tôi|xưng tôi[,]?\s+(?:và\s+)?gọi tôi là ông|(?:xưng hô|nói chuyện) tôi\s*[-–—]\s*ông|gọi tôi là ông)"),
    ("toi-ban", r"(?:gọi tôi là bạn[,]?\s+(?:và\s+)?xưng tôi|xưng tôi[,]?\s+(?:và\s+)?gọi tôi là bạn|(?:xưng hô|nói chuyện) tôi\s*[-–—]\s*bạn)"),
    ("minh-ban", r"(?:gọi tôi là bạn[,]?\s+(?:và\s+)?xưng mình|xưng mình[,]?\s+(?:và\s+)?gọi tôi là bạn|(?:xưng hô|nói chuyện) mình\s*[-–—]\s*bạn)"),
    ("adaptive", r"(?:xưng hô theo ngữ cảnh|xưng hô tự nhiên)"),
)
_FAMILIAR = re.compile(
    r"^(?:(?:chào|chao|hello|hi|ê|hey|này)\s+ông\b|"
    r"ông\s+(?:ơi|sao|khỏe|khoẻ|nghĩ|thấy|có|còn|đang|biết|nhớ|làm|kể|nói|giúp|cho|thử)\b|"
    r"(?:chao ong|ong sao roi|ong oi|ong the nao)$)"
)


@dataclass(frozen=True)
class RegisterState:
    value: str = "adaptive"
    explicit: bool = False

    def observe(self, text):
        q = _short(text)
        q = re.sub(r"^từ giờ[,]?\s+", "", q)
        for label, pattern in _EXPLICIT:
            if re.fullmatch(pattern + _END, q):
                return RegisterState(label, label != "adaptive")
        if not self.explicit and _FAMILIAR.search(q):
            return RegisterState("toi-ong")
        return self

    def resolve(self, configured):
        # Explicit settings in the UI are authoritative. In adaptive mode
        # a user's direct correction wins over an inferred familiar register.
        return self.value if configured == "adaptive" else configured


_GREETING = re.compile(r"(?:(?:chào|chao|xin chào|xin chao|hello|hi|hey|ê)(?:\s+(?:ruiki|ông|ong|bạn|ban))?|(?:ruiki|ông|ong)\s+(?:ơi|oi))")
_CHECKIN = re.compile(r"(?:(?:(?:bên\s+)?(?:ông|bạn|ruiki)\s+)?(?:sao rồi|thế nào rồi|khỏe không|khoẻ không|ổn không|dạo này sao|còn thức không)|(?:ong sao roi|ben ong sao roi|ong the nao|khoe khong))")
_JOKE = re.compile(r"(?:(?:ông|bạn|ruiki)\s+)?(?:có thể\s+)?kể\s+(?:một\s+)?(?:câu\s+)?(?:chuyện hài|chuyện cười|chuyện vui|chuyện tiếu lâm)\b")
_ACK = re.compile(r"(?:ok|okay|ừ|ừm|uh|ờ|được|đc|rồi|ổn rồi|ok rồi|cảm ơn|cam on|thanks|thank you)")
_VI = re.compile(r"(?<!\w)(?:chào|xin|tên|mã|là|tôi|ông|bạn|mình|này|nói|làm|cái|được|không|sao|thế|nay|nghĩ|giờ|hãy|giúp|cho|kể|chuyện|rồi|vậy|nhỉ|nhé|tiếp|đi|ơi|ừ|ờ|nào|gì|mấy|như|có|còn|lại|nữa|đc|dc|ko|chao|toi|ong|ban|minh|khong|gio|sao|roi|giup|tiep|duoc|cai)(?!\w)")
_VI_DIACRITIC = re.compile(r"[ăâđêôơưàáảãạầấẩẫậằắẳẵặèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ]")


def turn_kind(text):
    """High-confidence short social cues only; other intents stay with the LLM."""
    q = _short(text)
    if _GREETING.fullmatch(q):
        return "greeting"
    if _CHECKIN.fullmatch(q):
        return "checkin"
    if _JOKE.match(q) and len(q) <= 100 and not any(c in q for c in ('"', "'", "`", "\n")):
        return "joke"
    if _ACK.fullmatch(q):
        return "ack"
    return "open"


def language_hint(task, history, register):
    """Return bounded coaching, not a canned reply or language mandate.

    Exact format, translation and explicit response language always take
    precedence. The caller preserves the original user and assistant messages.
    """
    q = _normalized(task)
    social = classify(task, history)
    hits = _VI.findall(q)
    vietnamese = (bool(hits and _VI_DIACRITIC.search(q)) or len(hits) >= 2
                  or (social.kind not in ("open", "override") and bool(_VI_DIACRITIC.search(q))))
    # For tiny follow-ups, infer from the last user turn, not the assistant's
    # potentially inconsistent language. Never infer a permanent language.
    if not vietnamese and len(q.split()) <= 2 and turn_kind(task) == "ack" and history:
        last = _normalized(history[-1][0])
        vietnamese = bool(_VI.findall(last) and _VI_DIACRITIC.search(last))
    if not vietnamese and history and len(q.split()) <= 6 and social.kind not in ("override", "open"):
        last = _normalized(history[-1][0])
        vietnamese = bool(_VI.findall(last) and _VI_DIACRITIC.search(last))
    if not vietnamese:
        return ""
    style = {
        "adaptive": "Xưng hô tự nhiên theo lời người dùng.",
        "toi-ong": "Xưng tôi, gọi người dùng là ông; không đổi sang mình/bạn giữa chừng.",
        "toi-ban": "Xưng tôi, gọi người dùng là bạn.",
        "minh-ban": "Xưng mình, gọi người dùng là bạn.",
    }[register]
    kind = turn_kind(task)
    intent = {
        "greeting": "Chỉ cần chào lại thân mật; không kèm lời mời hỗ trợ.",
        "checkin": "Đáp lời hỏi thăm ngắn, tự nhiên. Không bịa sức khỏe, cảm xúc thật hoặc số liệu máy.",
        "joke": "Nếu phù hợp, kể ngay câu chuyện; không mở đầu bằng lời giải thích khả năng hay hỏi đánh giá.",
        "ack": "Đáp ngắn nếu cần; đừng mở lại một chủ đề đã kết thúc.",
        "open": "Bắt đúng ý hoặc câu hỏi đang nói; câu ngắn không cần mở bài hoặc kết bài kiểu trợ lý.",
    }[kind]
    if kind == "open":
        intent = social.hint or intent
    if social.kind not in ("open", "override"):
        intent = social.hint
    return ("Tiếng Việt đời thường, đúng ngữ cảnh; giữ nguyên tên riêng, mã, thuật ngữ kỹ thuật. "
            + style + " " + intent
            + " Yêu cầu ngôn ngữ, định dạng, trích dẫn hoặc dịch của người dùng luôn ưu tiên hơn phong cách.")


def vietnamese_prompt(profile, emotion, hint):
    """Native social prompt replaces, rather than appends to, the English one.

    The closed profile and turn hint are the only variable inputs. The usual
    expression/safety guidance and authority boundary remain in the worker.
    """
    tone = {
        "adaptive": "Bắt nhịp theo tình huống; tán gẫu thoải mái, bàn kỹ thuật thì chính xác.",
        "colleague": "Trao đổi thẳng thắn như đồng nghiệp, phản biện lịch sự khi cần.",
        "casual": "Nói thoải mái, không cố nhét tiếng lóng hay emoji.",
    }[profile.tone]
    detail = {
        "brief": "Mặc định một hoặc hai câu nếu đủ.",
        "balanced": "Tán gẫu mặc định 1–2 câu; chỉ dài khi chủ đề hoặc yêu cầu cần.",
        "detailed": "Giải thích lý do và đánh đổi khi có ích, không lặp kết luận.",
    }[profile.detail]
    humor = {
        "off": "Không chủ động đùa.",
        "low": "Có thể đùa nhẹ khi hợp tình huống.",
        "high": "Có thể trêu vui, không chế giễu người dùng hay nỗi buồn.",
    }[profile.humor if emotion != "off" else "off"]
    initiative = {
        "quiet": "Không tự thêm câu hỏi hoặc bước tiếp theo.",
        "adaptive": "Chỉ gợi ý bước tiếp theo khi có ích.",
        "high": "Chủ động khi có ích; không tự mở việc mới hay hỏi thêm vô cớ.",
    }[profile.initiative]
    return " ".join((
        "Bạn là Ruiki, đồng nghiệp AI chạy cục bộ. Đáp thẳng vào ý người dùng.",
        tone, detail, humor, initiative, hint,
        "Nếu chỉ trò chuyện, không chuyển sang tư vấn; không tự thêm ví dụ kỹ thuật hoặc lời mời làm việc. Chỉ hỏi khi thiếu dữ kiện hoặc câu hỏi thực sự có ích.",
        "Không lặp lời chào khi đã chào, không tự giới thiệu, giải thích năng lực hay mời hỗ trợ khi không cần.",
        "Không nói về quy tắc nội bộ. Không biết thì nói ngắn; không bịa sự kiện, nguồn, giờ, kết quả kiểm tra hay thao tác.",
        "Không có quyền truy cập web, tệp hoặc thiết bị; không tự thực thi. Chỉ bàn về kế hoạch và mã dưới dạng văn bản.",
        "Với nguy cơ điện, không khuyên mở bộ nguồn, dùng nước/đá hay sửa khi đang cấp điện.",
        "Dùng thông tin người dùng sửa gần nhất; không nhận mình có ý thức hay cảm xúc thật.",
    ))
