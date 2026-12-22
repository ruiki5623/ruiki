"""Loopback-only teacher. No proxy, redirect, cloud, model install, or fallback."""
import http.client
import json
import math
import time
from urllib.parse import urlsplit

from .base import PolicyError, Teacher, TeacherError, TeacherResponse, TeacherTimeout

class LocalTeacher(Teacher):
    def __init__(self, teacher_id, base_url="http://127.0.0.1:8080", model="local"):
        super().__init__(teacher_id, model)
        u = urlsplit(base_url)
        if u.scheme != "http" or u.hostname != "127.0.0.1" or u.username or u.password or u.path not in ("", "/") or u.query or u.fragment or u.port is None:
            raise PolicyError("literal IPv4 loopback endpoint required")
        self.port = u.port

    def generate(self, req):
        if req.data_origin != "synthetic":
            raise PolicyError("pilot accepts synthetic context only")
        if not 1 <= req.max_tokens <= 1024 or not math.isfinite(req.timeout_s) or not 0 < req.timeout_s <= 120:
            raise PolicyError("invalid request limits")
        body = json.dumps({"model":self.model, "messages":req.messages, "max_tokens":req.max_tokens,
                           "stream":False, "temperature":0.55,
                           "chat_template_kwargs":{"enable_thinking":False}}, ensure_ascii=False).encode()
        if len(body) > 32768:
            raise PolicyError("request too large")
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=req.timeout_s)
        start = time.monotonic()
        try:
            conn.request("POST", "/v1/chat/completions", body, {"Content-Type":"application/json","Accept-Encoding":"identity"})
            resp = conn.getresponse()
            if resp.status != 200 or resp.getheader("Content-Encoding","identity").lower() != "identity":
                raise TeacherError("teacher HTTP status or encoding")
            raw = resp.read(65537)
            if len(raw) > 65536:
                raise TeacherError("teacher response too large")
            doc = json.loads(raw)
            choice, = doc["choices"]
            msg = choice["message"]
            content = msg["content"]
            if choice["finish_reason"] != "stop" or msg.get("tool_calls") or msg.get("function_call") or not isinstance(content,str) or not content.strip() or len(content)>8000:
                raise TeacherError("invalid or truncated reply")
            if doc.get("model") != self.model:
                raise TeacherError("reported teacher model mismatch")
            return TeacherResponse(content, self.teacher_id, self.model, 0.0, time.monotonic()-start, doc.get("usage",{}))
        except TimeoutError as exc:
            raise TeacherTimeout("local teacher timed out") from exc
        except (OSError, http.client.HTTPException, ValueError, TypeError, KeyError) as exc:
            raise TeacherError("local teacher transport or schema") from exc
        finally:
            conn.close()
