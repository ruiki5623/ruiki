"""Optional voice I/O boundary for Ruiki; no desktop authority.

The caller supplies STT and TTS adapters. Speech transcripts are untrusted text.
This module never submits commands, confirms actions or accesses the microphone
without an explicit caller invocation.
"""
from dataclasses import dataclass
from typing import Callable

MAX_UTTERANCE = 2048


@dataclass(frozen=True)
class VoiceTurn:
    transcript: str
    reply: str


def normalize_transcript(value: str) -> str:
    if not isinstance(value, str):
        raise ValueError("VOICE_TRANSCRIPT_TYPE")
    value = " ".join(value.split())
    if not value or len(value) > MAX_UTTERANCE or len(value.encode("utf-8")) > 8192:
        raise ValueError("VOICE_TRANSCRIPT_SIZE")
    return value


class VoiceConversation:
    """Push-to-talk orchestration; reply must be read-only conversation text.

    listen() obtains one transcript; respond(text) returns non-executable text;
    speak(text) plays the reply. The host must enforce the read-only boundary.
    """

    def __init__(self, listen: Callable[[], str],
                 respond: Callable[[str], str],
                 speak: Callable[[str], None]):
        if not all(callable(fn) for fn in (listen, respond, speak)):
            raise TypeError("VOICE_ADAPTER")
        self.listen, self.respond, self.speak = listen, respond, speak

    def turn(self) -> VoiceTurn:
        transcript = normalize_transcript(self.listen())
        reply = self.respond(transcript)
        if not isinstance(reply, str) or not reply.strip() or len(reply) > 2048:
            raise ValueError("VOICE_REPLY")
        self.speak(reply)
        return VoiceTurn(transcript, reply)
