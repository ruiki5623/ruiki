# Ruiki Social Learning Lab — SL-01

**Independent experimental data preparation. No model promotion; no autonomous execution.**

Owner goal: observe natural interaction, extract reusable interpersonal skills,
and build Ruiki's own Vietnamese conversational data instead of copying the
identity of a VTuber. R29 Mind, Glass workspace, and original Core are unchanged.

## What is implemented

A dependency-free Python/SQLite lab outside the Ruiki runtime:

1. Source registry. The operator must explicitly attest permission to analyze
   and train on the recording AND the associated chat, and attest prior
   anonymization. The rights reference is an opaque token pointing to evidence
   held by the operator. The program cannot independently verify permission.
   Only registered active sources are accepted. The two bundled demo dialogues
   are original synthetic fixtures.
2. Local ingest. Convert one speaker's already-aligned UTF-8 SRT transcript and
   already-anonymized JSONL chat to a bounded JSON bundle. The inbox watcher
   detects newly published bundles and automatically processes them. It is
   a **local export-folder watcher**, not a Twitch/YouTube account watcher,
   downloader, speech recognizer or screen recorder. No website scraping,
   background browser control, remote communication or credential collection.
3. Propose pairs. Join nearby incomplete subtitle fragments conservatively,
   find viewer messages sent 0–30 seconds before each spoken segment, rank
   lexical overlap then latency, keep at most three choices, and identify
   possible skill tags. No causal proof: even the highest-scoring chat may be
   unrelated. Monologue with no chat has no direct pair to approve.
4. Optional semantic annotation via a separately verified loopback model:
   select one of the existing chat choices or null, assign a closed skill tag,
   and provide a short reason. All model output is untrusted and validated.
   Batch annotation is sequential and stops on first failure; no automatic
   approval or failover. Default no model call.
5. Optional original-draft generation from an abstract skill and
   operator-written scenario, without passing source chat/response text into
   the draft prompt. Reject literal equality with source lines, but the
   program cannot guarantee originality or semantic distance. Reviewers must
   inspect/edit drafts. The skill label itself is not training evidence.
6. Explicit individual review: accept a confirmed, authorized pair or a
   manually reviewed original draft, or reject. Review does not run code,
   install an adapter, modify a model, or edit Core. Pending/rejected rows
   never enter export.
7. Create-only export of chat-format SFT JSONL (train, validation, provenance
   manifest including file hashes). Normalize/deduplicate exact pairs first.
   Hold out entire source/session groups, not individual turns. Requires at
   least two distinct reviewed groups after deduplication. Near-duplicate,
   creator-level and cross-session leakage still need later audits; a
   sixteen-case frozen R29 language benchmark remains independently held out.
8. Revoking a source disables it and logically deletes its DB batches and
   candidates (including previously approved rows). Local input files, older
   exports, backups and recoverable disk content are not erased; the operator
   must handle them separately and quarantine any trained derivatives.

Privacy: allowed input fields exclude user IDs, nicknames and other metadata.
Basic contact/handle/URL pattern detection rejects obvious risky text; this is
not a comprehensive PII or toxic-content detector. Use a private local folder
and independently anonymize and review before import. Never submit viewer
logs containing sensitive material. This is not a privacy compliance service.
The lab trusts its local operator; no authentication/ACL management. Do not
expose its DB or input/export folder publicly.

File sizing: 2 MiB per input, 3,000 events per bundle, 1,200 characters per
utterance, max 500 inbox JSON files per scan, max 10,000 reviewed rows per
export, max 100 annotation requests per batch. Move already-processed bundles
out of the inbox periodically, preserving evidence privately where permitted.
Use atomic file publication (the packer uses a hard link, so use a local
filesystem supporting it, e.g. NTFS). An incomplete export without manifest
must not be used. No automatic delete/overwrite. This lab is designed for
small pilot batches, not unbounded 24/7 production capture.

## Begin on Windows without affecting R29

From the existing updated checkout, separate data directory:

```powershell
Set-Location 'L:\Ruiki\R29-Communication'
$Lab = 'L:\Ruiki\SocialLearning-Lab'
uv run --python 3.13 python -B -m ruiki.social_learning --root $Lab init --demo
uv run --python 3.13 python -B -m ruiki.social_learning --root $Lab scan
uv run --python 3.13 python -B -m ruiki.social_learning --root $Lab status
uv run --python 3.13 python -B -m ruiki.social_learning --root $Lab list
```

Expected first-run: 2 original synthetic bundles, 2 pending suggestions;
0 approved, 0 trained. The list shows stable ID prefixes. For each candidate:

```powershell
# Replace ID with the ID displayed by list.
uv run --python 3.13 python -B -m ruiki.social_learning --root $Lab show ID
# Verify the actual viewer/host connection and quality before accepting.
uv run --python 3.13 python -B -m ruiki.social_learning --root $Lab review ID --accept --choice 1 --skill humor
# Or reject:
uv run --python 3.13 python -B -m ruiki.social_learning --root $Lab review ID --reject
```

For the second-demo example, choose a relevant skill (e.g. acknowledgment,
not humor). To export after independently reviewing at least two sessions,
choose a new directory:

```powershell
uv run --python 3.13 python -B -m ruiki.social_learning --root $Lab export --out "$Lab\export-001"
```

The demo validates mechanics only; the two rows are not a training dataset.
Keep demo results separate from real-source data by using a fresh lab root.

### Optional local model analysis

Only enable after checking that port 8080 really serves the intended
local model and that the source permits local model analysis. Disable
other inference requests for the duration of batch analysis; do not launch a
duplicate llama-server. The lab does not coordinate GPU scheduling with Mind.

```powershell
uv run --python 3.13 python -B -m ruiki.social_learning --root $Lab annotate-pending --port 8080 --model local --limit 10 --approve-local-context
```

Suggestions can be viewed with `show ID`; never accepted automatically.
To create an original draft based only on a skill and a generic original
scenario (not quoted creator speech):

```powershell
uv run --python 3.13 python -B -m ruiki.social_learning --root $Lab draft ID --skill humor --scenario "Hai đồng nghiệp tìm ra một lỗi lập trình nhỏ" --out "$Lab\draft-001.json" --approve-local-context
Get-Content "$Lab\draft-001.json" -Encoding UTF8
# Inspect and edit the draft independently before accepting:
uv run --python 3.13 python -B -m ruiki.social_learning --root $Lab review ID --accept --skill humor --draft "$Lab\draft-001.json"
```

Only a pending candidate can be reviewed. No silent re-approval.

### Import authorized source exports

Use a new private lab root; first register only after recording/chat permission
and terms of use (analysis AND training) were confirmed. Do not invent the
permission reference; keep evidence separately. No platform API integration
is included in SL-01.

```powershell
$Lab = 'L:\Ruiki\SocialLearning-Research'
uv run --python 3.13 python -B -m ruiki.social_learning --root $Lab init
# Replace the opaque example token with actual authorization evidence ID.
uv run --python 3.13 python -B -m ruiki.social_learning --root $Lab register creator01 --kind authorized --rights-ref evidence001 --confirm-permissions-and-anonymization
uv run --python 3.13 python -B -m ruiki.social_learning --root $Lab pack --source creator01 --session session01 --batch part01 --srt 'L:\Authorized\host.srt' --chat 'L:\Authorized\chat.jsonl' --language vi
uv run --python 3.13 python -B -m ruiki.social_learning --root $Lab watch --poll 5
```

`chat.jsonl` format (one UTF-8 JSON object per line, chronological, time relative
to the same recording; no user IDs or names):

```json
{"at_ms":1000,"text":"Hôm nay có thử màu tím không?"}
{"at_ms":3800,"text":"Màu đó hợp với nền tối đấy."}
```

UTF-8 SRT with non-overlapping segments for the host only. A known offset
can be specified via `--chat-offset-ms` (positive = add to chat timestamp).
Confirm clock alignment independently; negative or invalid times are rejected.
Split long recordings into chunks while preserving accurate relative time.
Keep the same session ID across all batches from the same livestream so
they cannot cross train/validation. New fully written bundle JSON files
in `inbox` are imported without intervention, but only approved sources
are accepted. Ctrl+C stops watcher. It does not affect R29.

## Research references (leads, not dependencies)

The canonical candidate registry lives on a different branch; do not allocate
new IDs in this historical R29 registry snapshot. These are local research
leads, not approved imports.

| Lead | Intended study | Status |
|---|---|---|
| [InteracVid](https://github.com/InteracVid/InteracVid) | Metadata-aware chat/response alignment and video segmentation; source README MIT, Gemini/OpenAI stages | STUDY; no code copied or executed, dataset rights not established |
| [WhisperX](https://github.com/m-bain/whisperX) | ASR, alignment, diarization on authorized recording | STUDY |
| [Data-Juicer](https://github.com/datajuicer/data-juicer) | Normalization, deduplication, quality gating | STUDY |
| [Distilabel](https://github.com/argilla-io/distilabel) | Synthetic dialogue and judge workflow | STUDY |
| [Argilla](https://github.com/argilla-io/argilla) | Review/annotation UI | STUDY |
| [LlamaFactory](https://github.com/hiyouga/LlamaFactory), [Unsloth](https://github.com/unslothai/unsloth) | Adapter-training comparison | STUDY |
| [Project AIRI](https://github.com/moeru-ai/airi) | Interaction patterns, runtime reference only | STUDY |

Consult the current terms and actual data permissions before authorizing
connectors. [Twitch EventSub chat documentation](https://dev.twitch.tv/docs/chat/send-receive-messages),
[YouTube developer policies](https://developers.google.com/youtube/terms/developer-policies/),
[YouTube trainability check](https://developers.google.com/youtube/data/video-trainability).
Platform API access and code license do not independently grant training rights.

## Next gates

- SL-02: creator-consented local audio export integration / speech-to-text
  and speaker-aware extraction; clock-aligned chat metadata. Live platform
  connector only through supported authorized APIs, no rate limit evasion.
- SL-03: review 100 samples, record precision of pair alignment, privacy
  failures, naturalness, distribution of discourse skills, and reviewer
  agreement. Split by source/session and avoid duplicate contexts.
- SL-04: expand to 1,000 qualified examples only if quality holds. Train a
  small adapter via explicitly selected supported training weights (do not
  assume an inference GGUF is trainable); check actual RTX 3060 8 GB VRAM.
- SL-05: separate same-model baseline versus adapter A/B on independent
  Vietnamese and technical cases. Zero new authority/format regressions;
  no model deployment or automatic training until owner approves.

No claim of improved model behavior until the real evaluation. No actual
Neuro-sama dialogue or creator recording has been collected or used.

## SL-01 development evidence

- Python 3.13.5: 16/16 focused tests passed, including source attestation,
  privacy/schema rejection, time matching, continuation, input dedup/conflict,
  independent scan failure, SRT packing, source revocation, held-out export,
  mock HTTP model suggestions/drafts, and human-review gates.
- Full unittest regression: 617 cases, 602 passed, 15 native/display skips,
  zero failures/errors (68.708 seconds).
- Live local-file watcher smoke: started with two synthetic bundles; atomically
  added a third after startup; it imported all three as pending, no approvals,
  then Ctrl+C/shutdown returned exit 0.
- No real creator data, real Qwen inference, physical Windows / NTFS test,
  speech recognition integration, live platform connector, training or measured
  improvement. Mock endpoints exercised contracts only.
