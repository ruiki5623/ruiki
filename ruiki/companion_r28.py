"""CP-01 opt-in conversational research client, not a product release.

No desktop, shell, tool, patch-apply, autonomous execution or model installation.
Only the operator chooses endpoints, expression events, facts and checkpoints.
"""
from argparse import ArgumentParser
from dataclasses import dataclass, replace
from getpass import getpass
import re
from threading import Lock
from time import monotonic
import unicodedata

from .adapter import LocalModel
from .chat import MAX_TASK, Session, EMOTIONS
from .mind_r29 import CommunicationProfile, local_answer
from .language_r29 import RegisterState
from .product_router_r28 import ProductRouter
from .product_tasks_r28 import TaskGate

ROLES = ("social", "technical")
EVENTS = {"milestone": "cheerful", "work": "focused", "setback": "concerned",
          "neutral": "calm"}
NUDGE_INTERVAL = 300
MOOD_TURNS = 3
MOOD_SECONDS = 300


def text_check(value, limit=MAX_TASK):
    if (type(value) is not str or not value.strip() or len(value) > limit
            or any(ch not in "\n\t" and unicodedata.category(ch) in ("Cc", "Cs")
                   for ch in value)):
        raise ValueError("COMPANION_TEXT")
    return value


@dataclass(frozen=True)
class Endpoint:
    port: int = 8080
    model: str = "local"

    def __post_init__(self):
        LocalModel(self.port, self.model)
        if (self.model != self.model.strip() or
                any(unicodedata.category(ch).startswith("C") for ch in self.model)):
            raise ValueError("MODEL")


class Companion:
    """Serial, read-only dialogue with distinct explicitly configured model roles.

    The shared gate prevents overlapping owned requests, not backend GPU use.
    Failed/canceled turns do not change history or advance the mood counter.
    Persona state describes the simulated assistant, never the user's health.
    """
    def __init__(self, social, technical=None, *, emotion="on", deadline=30,
                 initiative="high", clock=monotonic, profile=None, wall_clock=None):
        if (type(social) is not Endpoint or (technical is not None and type(technical) is not Endpoint)
                or initiative not in ("off", "high")
                or (profile is not None and type(profile) is not CommunicationProfile)):
            raise ValueError("COMPANION_CONFIG")
        self.endpoints = {"social": social, "technical": technical or social}
        gate = TaskGate()
        self._routers = {}
        for role, endpoint in self.endpoints.items():
            router = ProductRouter(endpoint.port, endpoint.model, deadline, adaptive=True,
                                   conversation_preview=True)
            router.gate = gate
            self._routers[role] = router
        self._gate = gate
        self._lock = Lock()
        self._commit = Lock()
        self.session = Session(emotion, structured=True, adaptive_context=True)
        self._clock = clock
        self._mood_turns = 0
        self._mood_until = 0
        self._goal = None
        self._next_nudge = 0
        self._initiative = initiative
        self._profile = profile
        self._wall_clock = wall_clock
        self._workspace_sessions = {}

    def _enter(self):
        if not self._lock.acquire(blocking=False):
            raise ValueError("MODEL_BUSY")
        if self._gate.cancelled():
            self._lock.release()
            raise ValueError("MODEL_CANCELED")

    def _decay(self):
        if self._mood_turns <= 0 or self._clock() >= self._mood_until:
            self.session.mood = "calm"
            self._mood_turns = 0

    def event(self, event):
        if type(event) is not str or event not in EVENTS:
            raise ValueError("COMPANION_EVENT")
        self._enter()
        try:
            self.session.mood = EVENTS[event] if self.session.emotion == "on" else "calm"
            self._mood_turns = MOOD_TURNS if self.session.mood != "calm" else 0
            self._mood_until = self._clock() + MOOD_SECONDS
        finally:
            self._lock.release()

    def set_emotion(self, mode):
        self._enter()
        try:
            self.session.set_emotion(mode)
            self._mood_turns = 0
        finally:
            self._lock.release()

    def configure_communication(self, profile, emotion):
        """Atomic host-only update; never accepts arbitrary instructions."""
        if type(profile) is not CommunicationProfile or type(emotion) is not str or emotion not in EMOTIONS:
            raise ValueError("COMMUNICATION_PROFILE")
        self._enter()
        try:
            if self._profile is None or self._profile.register != profile.register:
                self.session.language = RegisterState()
                for session in self._workspace_sessions.values():
                    session.language = RegisterState()
            self._profile = profile
            if self.session.emotion != emotion:
                self.session.set_emotion(emotion)
                self._mood_turns = 0
        finally:
            self._lock.release()

    def communication_state(self):
        self._enter()
        try:
            self._decay()
            return {"profile": None if self._profile is None else self._profile.document(),
                    "emotion": self.session.emotion, "mood": self.session.mood,
                    "endpoints": {role: {"port": endpoint.port, "model": endpoint.model}
                                  for role, endpoint in self.endpoints.items()}}
        finally:
            self._lock.release()

    def _workspace_session(self, session_id):
        if session_id is None:
            return self.session
        if self._profile is None or type(session_id) is not str or not re.fullmatch(r"[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}", session_id):
            raise ValueError("WORKSPACE_SESSION")
        if session_id not in self._workspace_sessions:
            if len(self._workspace_sessions) >= 64:
                raise ValueError("WORKSPACE_SESSION_LIMIT")
            self._workspace_sessions[session_id] = Session(self.session.emotion, structured=True,
                                                           adaptive_context=True)
        session = self._workspace_sessions[session_id]
        session.emotion = self.session.emotion
        session.mood = self.session.mood
        return session

    def ask(self, task, *, role="social", stop=None, session_id=None):
        task = text_check(task)
        if type(role) is not str or role not in ROLES:
            raise ValueError("COMPANION_ROLE")
        self._enter()
        try:
            self._decay()
            session = self._workspace_session(session_id)
            router = self._routers[role]
            with self._gate.scope(stop):
                if self._gate.cancelled():
                    raise ValueError("MODEL_CANCELED")
                answer = None
                effective_profile = self._profile
                language = session.language
                if self._profile is not None:
                    if self._profile.register == 'adaptive':
                        language = language.observe(task)
                    effective_profile = replace(self._profile, register=language.resolve(self._profile.register))
                    previous = session.history[-1][0] if session.history else None
                    answer = local_answer(task, previous, now=self._wall_clock,
                                          register=effective_profile.register)
                if answer is not None:
                    reply, source = answer
                    meter = None
                else:
                    options = {} if effective_profile is None else {"companion_profile": effective_profile.document()}
                    result = router.route(task, session=session, companion_style=role, **options)
                    reply, source = result["reply"]["text"], "model"
                    meter = result["usage"]
                reply = text_check(reply)
                with self._commit:
                    if self._gate.cancelled():
                        raise ValueError("MODEL_CANCELED")
                    session.remember(task, reply)
                    session.language = language
                    self._mood_turns = max(0, self._mood_turns - 1)
                    self._decay()
                payload = {"role": role, "model": router.model, "port": router.port,
                           "text": reply, "usage": meter, "executed": False}
                if self._profile is not None:
                    payload["source"] = source
                return payload
        finally:
            self._lock.release()

    def fact(self, key, value):
        self._enter()
        try:
            return self.session.knowledge.set_fact(key, value)
        finally:
            self._lock.release()

    def forget(self, key):
        self._enter()
        try:
            self.session.knowledge.forget(key)
        finally:
            self._lock.release()

    def facts(self):
        self._enter()
        try:
            return self.session.knowledge.facts()
        finally:
            self._lock.release()

    def checkpoint(self, path, passphrase, *, restore=False):
        """Explicit encrypted slot-only checkpoint. Import requires empty session."""
        from .session_checkpoint_r27 import save, load
        self._enter()
        try:
            if restore:
                load(self.session.knowledge, path, passphrase)
            else:
                save(self.session.knowledge, path, passphrase)
        finally:
            self._lock.release()

    def reset(self, session_id=None):
        self._enter()
        try:
            if session_id is not None:
                self._workspace_session(session_id)
                del self._workspace_sessions[session_id]
                return
            self.session.reset()
            self._mood_turns = 0
            self._goal = None
            self._next_nudge = 0
        finally:
            self._lock.release()

    def set_goal(self, goal):
        """Owner-selected transient goal, never treated as permission."""
        self._enter()
        try:
            self._goal = text_check(goal, 160) if goal is not None else None
            self._next_nudge = self._clock() + NUDGE_INTERVAL
        finally:
            self._lock.release()

    def nudge(self):
        """Return an optional advisory check-in; host must explicitly poll it.

        No timer, model invocation, desktop observation, or action execution.
        """
        self._enter()
        try:
            now = self._clock()
            if self._initiative != "high" or self._goal is None or now < self._next_nudge:
                return None
            self._next_nudge = now + NUDGE_INTERVAL
            return "Mình tiếp tục mục tiêu này nhé? " + self._goal
        finally:
            self._lock.release()

    def close(self):
        with self._commit:
            self._gate.close()


HELP = (
    "/social TEXT, /technical TEXT: chọn model theo vai trò\n"
    "/emotion off|semi|on, /event milestone|work|setback|neutral\n"
    "/fact KEY = VALUE, /facts, /forget KEY, /save PATH, /load PATH\n"
    "/goal TEXT, /clear-goal, /checkin, /reset, /quit\n"
    "Văn bản thường đi vào model giao tiếp. Chỉ dùng dữ liệu tổng hợp."
)


def main(argv=None):
    parser = ArgumentParser(description="Ruiki CP-01 research conversation (synthetic only)")
    parser.add_argument("--social-port", type=int, default=8080)
    parser.add_argument("--social-model", default="local")
    parser.add_argument("--technical-port", type=int)
    parser.add_argument("--technical-model")
    parser.add_argument("--emotion", choices=("off", "semi", "on"), default="on")
    parser.add_argument("--initiative", choices=("off", "high"), default="high")
    parser.add_argument("--deadline", type=float, default=30)
    parser.add_argument("--approve-local-context", action="store_true",
                        help="Approve synthetic dialogue/history transmission to verified loopback endpoints")
    args = parser.parse_args(argv)
    if not args.approve_local_context:
        parser.error("--approve-local-context required; verify endpoint identity and use synthetic data only")
    if (args.technical_port is None) != (args.technical_model is None):
        parser.error("technical port and model must be specified together")
    social = Endpoint(args.social_port, args.social_model)
    technical = (Endpoint(args.technical_port, args.technical_model)
                 if args.technical_port is not None else social)
    client = Companion(social, technical, emotion=args.emotion, deadline=args.deadline,
                       initiative=args.initiative)
    print("Ruiki CP-01 — EXPERIMENTAL / SYNTHETIC ONLY")
    print("Social:", social, "| Technical:", technical)
    print(HELP)
    try:
        while True:
            try:
                line = input("Bạn: ").strip()
            except EOFError:
                break
            if not line:
                continue
            command, _, data = line.partition(" ")
            try:
                if command == "/quit" and not data:
                    break
                if command in ("/social", "/technical"):
                    print("Ruiki:", client.ask(data, role=command[1:])["text"])
                elif command == "/emotion":
                    client.set_emotion(data)
                elif command == "/event":
                    client.event(data)
                elif command == "/fact":
                    key, sep, value = data.partition("=")
                    if not sep:
                        raise ValueError("FACT_SYNTAX")
                    print("Unverified owner fact:", client.fact(key.strip(), value.strip()))
                elif command == "/forget":
                    client.forget(data)
                elif command == "/facts" and not data:
                    print(client.facts())
                elif command in ("/save", "/load"):
                    if not data:
                        raise ValueError("CHECKPOINT_FILE")
                    password = getpass("Checkpoint passphrase (16+ UTF-8 bytes): ").encode("utf-8")
                    try:
                        client.checkpoint(data, password, restore=command == "/load")
                    finally:
                        del password
                    print("Checkpoint complete (explicit slots only).")
                elif command == "/goal":
                    client.set_goal(data)
                elif command == "/clear-goal" and not data:
                    client.set_goal(None)
                elif command == "/checkin" and not data:
                    print(client.nudge() or "Chưa đến lúc đề xuất.")
                elif command == "/reset" and not data:
                    client.reset()
                elif command == "/help" and not data:
                    print(HELP)
                elif command.startswith("/"):
                    print("Lệnh không hỗ trợ. /help")
                else:
                    print("Ruiki:", client.ask(line)["text"])
            except (ValueError, OSError, ImportError) as exc:
                print("Chưa có kết quả:", type(exc).__name__, str(exc)[:100])
    except KeyboardInterrupt:
        pass
    finally:
        client.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
