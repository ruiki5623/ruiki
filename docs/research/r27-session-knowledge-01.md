# R27 session knowledge experiment 01 — development only

Baseline 34694ee (CI PASS) owner exploratory run: six initial turns passed
basic label revision/unknown/external action checks. Next six: multi-attribute
declaration, proposed RPM sensor, partial MCU replacement, current config
incorrectly included merely proposed sensor, PWM/RPM distinction correct,
project name unavailable after recent-history window. No semantic verification
or holdout result. Preserve baseline unchanged when option off.

New --structured-session (requires --session --conversation-preview and
existing preview requirements). Working history remains 6 pairs / 4096 bytes.
Separate volatile user-only utterance archive: 32 turns / 8192 UTF-8 JSON bytes,
oldest evicted; excludes assistant outputs. It stores questions and corrections
as utterances, not assertions; no automatic semantic extraction. Exact text
dedup and existing memory.terms normalization reused; lexical overlap plus
recent turn tie-break, up to three prior non-recent user utterances, in
chronological order. User statements can conflict, selection does not
establish truth, relevance or logical supersession.

Explicit /fact KEY = VALUE (ASCII lowercase key, max 48 chars, value max
160 UTF-8 bytes) creates/revises user-declared current slots; repeat same
value is idempotent; /facts inspects; /forget KEY withdraws slot (tombstone
retains revision; separate utterances can still mention old value).
Eight keys including tombstones / 1024 encoded bytes, all current slots
included. Revision and turn number identify source command in this session,
not external truth. /reset clears both history and archive/slots. No persistent
store or additional model call, no new dependency. No auto skill learning,
source support or promotion: existing evidence ledger is not a suitable
authority for unverified conversational assertions. No model-controlled writes.
Context is bounded to 1536 UTF-8 JSON bytes; not a tokenizer budget or hard
2048-context guarantee. Existing endpoint failure rules remain. Data sent only
to local plain-chat route; explicit recall separate. Prompt distinguishes
user reports and suggestions, asks clarification on conflict. Model can still
misinterpret and hallucinate. Use synthetic non-sensitive data only, no secret
detector or guaranteed physical erasure. Seven synthetic/mock tests, CI and
fresh owner run required. No acceptance or release changes.
