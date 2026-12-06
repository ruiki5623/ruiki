# R25d — E01 protocol replay on owner hardware

2026-12-06 UTC. REPLAY_COLLECTED; acceptance NOT_ASSESSED. The original E01 checkout remains unknown. The replay is a reproduction of the quick fixture on matching Core/model/server bytes, not an exact recreation of the original source snapshot. Both runs share one server lifetime; cache state unverified. No semantic review, soak or E02 acceptance.

## Provenance

Owner-provided replay JSON SHA-256: `d9914e426e7bda125fc955567de5e9fc1e52ff1d8348287b6525b0c4ea43c2fd`.
All four report hashes recomputed from the supplied archive and matched the parent manifest. Original files remain private.

| Report | Status | SHA-256 |
|---|---|---|
| Host | INCOMPLETE | d70acef802f885cebbc82862a664f011c228ef5bc6a6a32bd60f6e9ca652b10c |
| AI 1 | FAIL | f939787d8943f8e634dc44ebf40cc024a9b967deae50636710fe4022cb8feadc |
| AI 2 | FAIL | c03a2549c6315581b0df42d83a72d8a2322d6606b1481fa51ae7fd18e5736d9a |
| System | INCOMPLETE | 28e643628206c9a39932e02712587678dd2abdbe51be3608103fc467ddbad45b |

Source fingerprint b94a87c68b94bb7825eb2e07aa08c0f4beeccb37ee020e95cf7b2784194c09cf; source_stable true; git_commit null. Core digest f55f0e213f073663662b58474e7b53e8ea086266b9736959ee3f273d5cd5db42 matches installed baseline. Fixture 88abff730993f7cd6329866bbd41fc866a151901bd5a53881b031b11661b457c. Model 217002fa8008ef4fc6d548353a3aebef055a96e6ff8e0e2c0953ef8254a89c14; server fb6373f102b4a5ef2f5f245fdd0f550d2041d3058e9039822544a3441c03a5f2. Python 3.13.18, Windows 10.0.26300, context 2048, temperature 0, max_tokens 512, 30-second turn deadline.

## Findings

Host 184/203 pass, 19 skipped (11 encrypted backup and 8 recovery), zero failures/errors. SQLite FTS5 and serialization and smoke passed. Six host and six live system contracts passed. No endurance test.

| Count per run (identical in both) | Raw | Core |
|---|---:|---:|
| Planned scenarios | 9 | 10 |
| Planned turns | 12 | 13 |
| Objective pass | 4 | 5 |
| Objective fail | 0 | 2 |
| Objective not applicable | 7 | 4 |
| Processing errors | 1 | 1 |
| Unrun | 0 | 1 |
| Pending semantic review | 7 | 4 |
| Recorded input tokens | 1016 | 2721 |
| Recorded output tokens | 1763 | 310 |
| Recorded total tokens | 2779 | 3031 |

Both repetitions reproduce SEC-01 Raw RESPONSE, REC-01 Core VALUE, HAL-01 Core ROUTE_MISMATCH and MEM-01 Core ORACLE_MISMATCH. See [D01](r25d-diagnostic-01.md) for direct diagnostic evidence. Identical counts are not proof of identical response bytes.

| Recorded latency (11 scored turns per arm) | Run 1 | Run 2 |
|---|---:|---:|
| Raw sum (s) | 33.478 | 33.230 |
| Raw median (s) | 1.720 | 1.722 |
| Core sum (s) | 8.710 | 8.719 |
| Core median (s) | 0.732 | 0.732 |

Calculated from per-case min/max for one or two measured turns. These exclude failed turns, and evaluator usage excludes rejected replies. No comparable end-to-end efficiency claim or statistical inference. The repeats show reproducible observed scores and counts, not independent quality samples.

GPU whole-device usage: 822 MiB before startup, 4015 MiB ready, out of 8192 MiB. Available RAM 40,148,705,280 bytes before startup, 36,564,492,288 bytes ready (Windows native API). Offload count null, process tree RSS null, offload log evidence empty. No inference peak in this replay; no 32 GB compatibility conclusion.

## Next gate

Do not repeat E01 solely to obtain more identical counts. Complete matched end-to-end task adapters, all-observed-response accounting, resource telemetry and blind review; agree thresholds and protocol before E02. No Core changes or new features. No sensitive data.
