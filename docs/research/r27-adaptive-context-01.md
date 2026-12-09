# R27 adaptive context experiment 01

Opt-in --adaptive-context requires --structured-session. Existing default
and structured-only routes remain unchanged, including language DEV-01.
Maintain the original six-pair working store. For each adaptive request keep
an intact recent suffix <=2048 compact JSON UTF-8 bytes; select older
user-only utterances against that suffix, up to the existing 1536-byte
context envelope. Combined serialized data <=3584 bytes (not total HTTP
payload and NOT a tokenizer or 2048-token context-window guarantee).
No clipping of individual values, no extra model calls, dependencies or disk.

Fact namespace selection: if exactly one root matches query terms in keys
or values, retain that entire root, including sibling goals and constraints.
Ambiguous or no match keeps all active facts. /focus PREFIX explicitly filters
fact keys to exact prefix or dot descendants; /focus off clears it, /focus
shows it, /reset clears it. Focus is a context preference, not a privacy
or execution boundary; history can still mention other subjects. Send omitted
fact count so the model is instructed not to infer absence. Lexical matching
can misclassify, and short/implicit queries may not retrieve needed history.
Goals are declared slots, not automatically inferred or tracked plans.
Selection is not semantic verification.

Six synthetic tests for scope, sibling constraints, fallback, recent suffix,
old user retrieval, opt-in and local commands. CI separate. No live model,
token reduction or quality improvement claimed. Prior benchmark fixtures
unchanged; new mode must be measured independently before promotion.
