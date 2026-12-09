"""Bounded postconditions for R27 retrieval, not factual truth verification."""
from dataclasses import dataclass
from pathlib import Path
import re
import stat
from urllib.parse import urlsplit, parse_qs
from .workflow import Step, _reparse

@dataclass(frozen=True)
class Check:
    ok: bool
    label: str
    detail: str


def check_result(step, result, *, root=None):
    if not isinstance(step, Step):
        raise ValueError("STEP_REQUIRED")
    if step.kind == "files":
        try:
            if not isinstance(result,dict) or not isinstance(result.get("paths"),list) or len(result["paths"])>50 or root is None:
                return Check(False,"FILE_UNVERIFIED","Kết quả tìm file không hợp lệ.")
            directory=Path(root).resolve(strict=True)
            if Path(result["root"]).resolve(strict=True)!=directory:
                return Check(False,"SCOPE_MISMATCH","Phạm vi tìm kiếm không khớp.")
            if not result["paths"]:
                if result.get("complete") is True:
                    return Check(False,"NOT_FOUND","Không tìm thấy file khớp trong phạm vi đã quét.")
                return Check(False,"SCAN_INCOMPLETE","Chưa quét hết hoặc gặp lỗi; chưa thể kết luận không có file.")
            for value in result["paths"]:
                path=Path(value)
                info=path.lstat()
                if _reparse(info) or not stat.S_ISREG(info.st_mode) or not path.resolve(strict=True).is_relative_to(directory) or step.value.casefold() not in path.name.casefold():
                    return Check(False,"FILE_MISMATCH","File không còn đúng phạm vi/tên.")
            if result.get("complete") is not True:
                return Check(False,"PARTIAL","Có file hợp lệ, nhưng chưa quét hết phạm vi; không đánh dấu bước hoàn tất.")
            return Check(True,"RETRIEVED","Đã kiểm tra lại sự tồn tại, loại file và tên trong phạm vi; không xác minh nội dung.")
        except (OSError,RuntimeError,TypeError,ValueError,KeyError):
            return Check(False,"FILE_UNVERIFIED","Không kiểm tra lại được file.")
    if step.kind=="note":
        if not isinstance(result,dict) or result.get("key")!=step.value or type(result.get("id")) is not int or result.get("revoked")!=0 or not isinstance(result.get("body"),str):
            return Check(False,"UNKNOWN","Không có phiên bản hiện hành khớp khóa.")
        return Check(True,"RETRIEVED","Đã đọc bản ghi hiện hành tại thời điểm truy vấn; nội dung chưa kiểm chứng.")
    if step.kind=="notes":
        ok=isinstance(result,list) and 1<=len(result)<=20 and all(isinstance(r,dict) and type(r.get("id")) is int and isinstance(r.get("key"),str) and isinstance(r.get("preview"),str) for r in result)
        return Check(ok,"RETRIEVED" if ok else "NOT_FOUND","Kết quả FTS5, không phải xác minh nội dung." if ok else "Không có bản ghi khớp.")
    if step.kind in ("wiki","videos"):
        if not isinstance(result,list) or not 1<=len(result)<=8:
            return Check(False,"NOT_FOUND","Nguồn không trả về kết quả.")
        try:
            for row in result:
                if not isinstance(row,dict) or not isinstance(row.get("title"),str) or not row["title"].strip():
                    raise ValueError()
                p=urlsplit(row["url"])
                if p.scheme!="https" or p.username or p.password or p.port is not None or p.fragment:
                    raise ValueError()
                params=parse_qs(p.query)
                if step.kind=="wiki":
                    if p.hostname!="vi.wikipedia.org" or p.path!="/" or set(params)!={"curid"} or len(params["curid"])!=1 or not re.fullmatch(r"[1-9][0-9]*",params["curid"][0]):
                        raise ValueError()
                elif p.hostname!="www.youtube.com" or p.path!="/watch" or set(params)!={"v"} or len(params["v"])!=1 or not re.fullmatch(r"[A-Za-z0-9_-]{11}",params["v"][0]):
                    raise ValueError()
        except (KeyError,TypeError,ValueError,AttributeError):
            return Check(False,"SOURCE_MISMATCH","Kết quả nguồn sai cấu trúc/đích.")
        return Check(True,"RETRIEVED","Đã nhận kết quả từ nguồn và kiểm tra đích URL; chưa kiểm chứng nội dung hay phát video.")
    return Check(False,"OBSERVATION_REQUIRED","Cần quan sát kết quả thực tế.")
