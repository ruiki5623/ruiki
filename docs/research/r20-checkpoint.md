# R20 — scoped user-memory retrieval and context budgeting
2026-12-06. [Module](../../ruiki/memory.py), [tests](../../tests/test_memory.py), [full regression output](r20-test-output.txt).

R20 retrieves persistent R19 user notes through an explicit trusted-host MemoryContext. The allowed keys are exact identifiers, not prefixes or model-generated permissions; no default keys are allowed. Search normalizes case and diacritics (including Vietnamese đ), counts distinct overlapping terms between query and key/body, and breaks ties by caller-supplied scope order. It reads only permitted active rows. A selection contains immutable revision/digest pins rather than note bodies. Materialization rechecks context identity, scope, current revisions, SHA-256 of canonical note content, and exact serialized budget inside a transaction. Any changed or deleted selected note invalidates the whole selection. The result is tagged unverified_user_notes; no data is automatically sent to an LLM or added to the evidence ledger. This is a trusted Python API, not an authorization sandbox.

Limits: 64 permitted keys per context, 8 returned notes (default 4), 256 query characters, 16 unique query terms, 128–8192 bytes of serialized JSON (default 2048). Whole notes are skipped if they cannot fit; no truncation or summarization. Budget includes escaping, metadata, and envelope, but excludes the CLI newline and any future outer prompt. It is not a tokenizer measurement. Existing R19 note limits and schema are unchanged.

Actual Linux CPython 3.13.5 execution: before editing, all 25 existing package/test Python blobs and R18 runner/fixtures and R17 reference matched GitHub. New targeted suite 14/14 passed in 0.475s; full suite 108/108 passed in 12.773s (94 regression + 14 new). Tests cover Vietnamese unaccented query, scope exclusion, empty scope, relevance/priority order, absent matches, UTF-8 and JSON-escape budget, stale revision/deletion, changed body without revision update, cross-context reuse, invalid parameters, modified size, and instruction-like notes staying unverified. New committed blobs matched executed files: memory d9eeb64668f2604d64a56af2095ba5a42250eeb9; test 03798993571fbe58ade776d6bdb912fed8a1807c; output 011358925eb5ba6a7e3de49d1807a28544a85863.

## Reproduce
From repository root, after creating a private R19 workspace with notes:
```powershell
python -m ruiki.memory F:/RuikiData/workspace.db --query "thiet ke den" --allow project --allow fan --budget 2048
python -m unittest discover -s tests -v
```
Example Windows invocation; automated tests ran on Linux. CLI explicitly prints permitted note bodies; avoid logging or sharing personal notes. No new runtime dependency.

## Remaining limitations
Lexical overlap is not semantic retrieval, relevance ranking has not been independently benchmarked, and the bounded scan is not a scalable general search engine. Priority is host-provided, not learned. Pins prevent using changed selected rows at materialization time, not changes after bytes have been returned; unselected notes can change ranking. No expiry dates, short-term session memory, automatic LLM injection, tokenizer budget, prompt-injection defense proof, authenticated capabilities, encryption or retention migration. User-note plaintext and backup risks remain. No real model or target-PC resource measurements. Next R21: bounded session context and explicit integration of scoped memory with local inference, with separate token accounting and user confirmation of memory disclosure. Keep all prior evidence/skill permissions independent of retrieved text.
