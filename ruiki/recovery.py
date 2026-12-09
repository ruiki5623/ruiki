"""Deterministic, explicit recovery suggestions. No model or side effects."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Advice:
    category: str
    instruction: str


def advice(kind,code):
    # Only fixed host-produced codes are actionable. Unknown failures fail closed.
    if kind=="files" and code in ("NOT_FOUND","SCAN_INCOMPLETE","PARTIAL"):
        return Advice("LOCAL_SCOPE","Chọn thư mục phù hợp hơn hoặc nhỏ hơn. Tìm lại đúng từ khóa, không tự mở rộng phạm vi.")
    if kind in ("note","notes") and code in ("UNKNOWN","NOT_FOUND"):
        return Advice("MISSING_DATA","Kiểm tra khóa và dữ liệu trong Kho tri thức. Chỉ đọc lại sau khi dữ liệu đã được bổ sung hoặc sửa đúng.")
    if kind=="videos" and code=="YOUTUBE_API_KEY_REQUIRED":
        return Advice("CONFIGURATION","Chỉ thử lại nếu key hợp lệ đã có trong môi trường của tiến trình. Nếu không, dừng và dùng tìm kiếm YouTube bằng trình duyệt như tác vụ mới.")
    if kind in ("wiki","videos") and code=="PROVIDER_TRANSPORT":
        return Advice("TRANSIENT","Kiểm tra mạng rồi xác nhận một lần gọi lại cùng nguồn và từ khóa.")
    if kind in ("wiki","videos") and code in ("PROVIDER_HTTP_500","PROVIDER_HTTP_502","PROVIDER_HTTP_503","PROVIDER_HTTP_504"):
        return Advice("TRANSIENT","Nguồn trả lỗi máy chủ; chỉ gọi lại nếu ông chọn thử lại.")
    return None


def exception_code(exc):
    """Recognize exact known ValueError codes; no arbitrary exception-text routing."""
    if type(exc) is not ValueError:
        return "UNCLASSIFIED"
    s=str(exc)
    if s=="YOUTUBE_API_KEY_REQUIRED: use browser search instead":
        return "YOUTUBE_API_KEY_REQUIRED"
    if s in ("PROVIDER_TRANSPORT","PROVIDER_HTTP_500","PROVIDER_HTTP_502","PROVIDER_HTTP_503","PROVIDER_HTTP_504"):
        return s
    return "UNCLASSIFIED"
