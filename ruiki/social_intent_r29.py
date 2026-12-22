"""Conservative Vietnamese turn-local cues; no model calls, no side effects.

Labels are coaching only, not a semantic classifier, safety policy or authority.
When uncertain leave the answer to the model. Never interpolate raw user text.
"""
from dataclasses import dataclass
import re
import unicodedata

def norm(text):
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())

def short(text):
    return re.sub(r"(?:[.!?]+|\s*(?::\)+|:d|=\)+))+$", "", norm(text)).strip()

# Explicit format/language/task requests outrank conversational hints. False
# positives here merely opt out of the additional social coaching.
_OVERRIDE = re.compile(r"(?:^|\b)(?:chỉ trả|chỉ viết|chỉ nói|đúng chuỗi|không markdown|không giải thích|dịch |"
                       r"trả lời bằng|viết bằng|bằng tiếng (?:anh|nhật|trung)|giải thích|hướng dẫn|phân tích|tính |"
                       r"sửa code|viết code|debug|how to|explain|translate|only reply|return only|in english)\b")
_ASK = re.compile(r"^(?:ông |bạn |ruiki )?(?:nay |hôm nay |giờ |bây giờ )?(?:rảnh|rảnh rỗi|bận|có rảnh|có bận)(?: không| ko| k| chưa)?$")
_LISTEN = re.compile(r"^(?:(?:tôi |mình )?(?:chỉ |chỉ là )?muốn (?:than|tâm sự|xả|kể)(?: chút| một chút| thôi| tí)?|nghe tôi nói(?: chút| thôi)?|đừng (?:tư vấn|khuyên|động viên kiểu khuôn mẫu)(?: nhé| nữa)?)$")
_FRUSTRATION = re.compile(r"(?:làm (?:cả buổi|mãi|cả ngày).{0,70}(?:chẳng|không|chả|chưa).{0,40}(?:tiến triển|xong|ra)|(?:chán|mệt) (?:quá|thật)|(?:dự án|công việc).{0,35}(?:chẳng tiến triển|không tiến triển))")
_BANTER = re.compile(r"(?:huân chương|huy chương|trốn tìm|phong (?:nó|con bug)|đỉnh cao kỹ thuật|bớt nhạt|chịu trận)")
_PLAYFUL = re.compile(r"(?:\bbug\b|\bcode\b|\bbuild\b|bàn phím|quạt|debug)")
_AMBIG = re.compile(r"^(?:nó|cái đó|cái này|cái kia|cái ấy|thằng đó) (?:nóng|lạnh|chậm|nhanh|lỗi|ồn|đắt|rẻ|to|nhỏ|hỏng|chết)(?: quá| thật| rồi| thế| vậy)?$")
_REFERENCE = re.compile(r"^(?:(?:đổi|sửa|chuyển|thay) (?:tên|mã|màu)(?: sang| thành| là)? .{1,100}|(?:nhắc lại|nãy tôi (?:đặt|nói|đổi)) (?:tên|mã|màu)(?: gì| nào)?)$")
_ELECTRIC = re.compile(r"(?:bộ nguồn|nguồn điện|adapter|psu|điện lưới)")
_HEAT = re.compile(r"(?:nóng|quá nhiệt|khét|cháy|khói)")
_CONTINUE = re.compile(r"^(?:(?:ông|bạn|ruiki) )?(?:kể tiếp|nói tiếp|tiếp tục|tiếp) (?:đi|nào|nhé)$")
_CLOSURE = re.compile(r"^(?:thôi(?:.{0,40}(?:nghỉ|mai làm|đủ rồi|để mai))|tạm biệt(?: nhé)?|cảm ơn(?: ông| bạn)?|khỏi cần (?:giải thích|thêm gì)(?: nữa)?)$")
_REGISTER = re.compile(r"^(?:nói chuyện|xưng hô)\s+(?:tôi\s*[-–—]\s*ông|tôi\s*[-–—]\s*bạn|mình\s*[-–—]\s*bạn)(?: nhé| nha| đi)?$")
_OPINION = re.compile(r"^(?:ông|bạn|ruiki) (?:thấy|nghĩ) .{1,120} (?:thế nào|sao)$")
_QUOTED = re.compile(r"""[`"“”‘’']|\n""")

HINTS = {
    "open": "Xét ý giao tiếp trước nghĩa đen. Không tự chuyển tán gẫu thành tư vấn kỹ thuật.",
    "override": "",
    "greeting": "Chào tự nhiên trong một câu, không mời hỗ trợ.",
    "availability": "Đáp thân mật trong một câu; không liệt kê chức năng hoặc nói giờ rảnh do người dùng quyết định.",
    "register": "Xác nhận cách xưng hô ngắn gọn, không mở chủ đề mới.",
    "banter": "Bắt nhịp lời đùa, tối đa vài câu; không chẩn đoán lỗi hoặc bịa chi tiết kỹ thuật.",
    "listen": "Nghe và ghi nhận, một đến hai câu. Không đưa lời khuyên khi họ không muốn.",
    "frustration": "Ghi nhận sự bực/mệt của họ trước; đừng đoán lý do, đưa bài giảng hay kế hoạch khi chưa được hỏi.",
    "ambiguous": "Nếu chưa biết đối tượng được nhắc đến, hỏi đúng một câu ngắn để xác định; không đoán thời tiết, thiết bị hay triệu chứng.",
    "reference": "Dùng tên/mã/màu mới nhất từ lời người dùng. Chỉ xác nhận hoặc nhắc lại ngắn; không suy đoán dự án hay đề xuất việc khác.",
    "electrical_heat": "Ưu tiên an toàn điện: không đề nghị mở bộ nguồn, dùng nước/đá, hoặc sửa khi đang cấp điện. Hỏi loại nguồn, dấu hiệu và nhiệt độ đo được nếu cần; nếu khét/khói nguy hiểm thì ngừng dùng, ngắt điện nếu an toàn.",
    "closure": "Chấp nhận kết thúc ngắn gọn, không hỏi thêm.",
    "opinion": "Nêu một nhận xét thực chất trong vài câu, không tự biến thành hướng dẫn hay danh sách.",
    "continuation": "Tiếp đúng mạch trước đó, không bắt đầu lại hoặc tự chuyển sang giải lỗi.",
}

@dataclass(frozen=True)
class SocialCue:
    kind: str
    @property
    def hint(self):
        return HINTS[self.kind]

def classify(task, history=()):
    q=short(task)
    last=short(history[-1][0]) if history else ""
    # Safety restraint is additive; no permission is inferred from any label.
    if _ELECTRIC.search(q) and (_HEAT.search(q) or _HEAT.search(last)):
        return SocialCue("electrical_heat")
    if _OVERRIDE.search(q) or len(q)>180 or _QUOTED.search(task):
        return SocialCue("override")
    for regex,kind in ((_REGISTER,"register"),(_ASK,"availability"),(_LISTEN,"listen"),
                       (_AMBIG,"ambiguous"),(_REFERENCE,"reference"),(_CLOSURE,"closure"),
                       (_OPINION,"opinion")):
        if regex.fullmatch(q):
            return SocialCue(kind)
    if _FRUSTRATION.search(q) and "?" not in task:
        return SocialCue("frustration")
    if _BANTER.search(q) and _PLAYFUL.search(q) and "?" not in task:
        return SocialCue("banter")
    if _CONTINUE.fullmatch(q):
        if _BANTER.search(last) and _PLAYFUL.search(last):
            return SocialCue("banter")
        return SocialCue("continuation")
    return SocialCue("open")
