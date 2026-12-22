# R29 — Vietnamese language first (CP-03)

**EXPERIMENTAL. Real-model conversational acceptance pending.**

Baseline: R29 Glass correction at `a84c9051d3e8efd965c236cbb48c2147d8c06027`.
The owner observed that even after the latency fix, the same local model
repeated greetings, switched from ông to bạn/mình, and sounded like customer
support. The owner asked to prioritize language, not self-directed action.

## Implementation

- Host-owned, closed register state per volatile chat session. A strong
  familiar address cue such as "chào ông" selects tôi–ông in adaptive mode.
  Narrow explicit corrections such as "gọi tôi là bạn, xưng mình nhé" override
  inferred register. A fixed UI setting overrides inference, and a register
  setting change clears inferred session preference. A reset clears the state;
  failed/canceled turns do not commit it. Assistant text never sets it.
- Preserve diacritics and original text; avoid folding ống into ông. A bounded
  lexical cue set recognizes some informal, unaccented and Vietnamese/English
  mixed prompts. Cues are neither general language detection nor a complete
  semantic classifier. Ambiguous text stays with the model.
- Vietnamese social turns use a native Vietnamese profile prompt instead of
  appending a Vietnamese copy to the English persona. Short turn-specific
  guidance for greetings, check-ins, explicit joke requests and acknowledgments
  prioritizes direct speech and avoids unnecessary customer-support phrasing.
  Other topics stay open-ended. Exact formatting, translation and explicit
  response-language requests take precedence. No reply templates, regex
  rewriting of generated text, additional model invocation or automatic retry.
- English explicit host clock/lookup answers now reply in English; add narrow
  Vietnamese lookup shorthand. Clock and capability results remain honest.
- No UI implementation changes, no new dependencies, no weights/tuning
  downloads, no new permissions, no persistent user profiling, no learning
  from unreviewed chats. Existing technical generation, legacy routes,
  tool-blocking, worker isolation, context and token limits remain in place.
  Both register detection and actual model adherence have limitations:
  an LLM may still produce an inconsistent pronoun or unnatural sentence.

## Trial

`benchmarks/r29_language_cases.json`: 16 synthetic dialogues, 42 turns per arm.
Focus: casual Vietnamese, shorthand, humor, topic shifts, pronouns, diacritics,
mixed technical vocabulary, explicit language changes, exact output, correction,
disagreement, supportive tone, unavailable capabilities and close-of-chat.
These are original short tests, not copied character dialogue.

Launch Mind as before on 3091, use the existing Glass workspace on 3090.
After updating the branch, restart Mind; no frontend build or second model is
required if the existing build is running. Try a chat with default adaptive
address first. A fixed UI register can override adaptation.

Optional same-model trial using the independently verified local endpoint,
synthetic data only, with a new output directory. Run from the candidate checkout:

```powershell
$ModelHash = (Get-FileHash -Algorithm SHA256 'L:\Ruiki\R25\models\selected.gguf').Hash
uv run --python 3.13 python -B -m benchmarks.r29_language --port 8080 --model local --reported-model-sha256 $ModelHash --output-dir .\R29-Language-Trial --approve-local-context
```

For actual blind A/B, create a separate clean baseline worktree (optional;
does not change an existing checkout):

```powershell
git worktree add --detach ..\R29-LanguageBaseline a84c9051d3e8efd965c236cbb48c2147d8c06027
uv run --python 3.13 python -B -m benchmarks.r29_language --port 8080 --model local --baseline-dir ..\R29-LanguageBaseline --reported-model-sha256 $ModelHash --output-dir .\R29-Language-AB --approve-local-context
```

Use the exact GGUF actually served. Stop other inference requests during trial.
Compare blind-review.json before opening owner-key.json. The runner records
manual review prompts, actual responses, error codes, per-turn model-reported
tokens and client latency; it does not automatically score quality or measure
GPU utilization. Baseline and candidate use the same model/profile and isolated
sessions in separate code checkouts, with shuffled arm order per dialogue.
Review naturalness, register, language, context, factual correctness, exact
output and false execution claims. Proposed next gate: preference for candidate
on at least 60% of decisive paired cases; no new factual/format/authority
regressions; independently review failure patterns. No claim of human-equivalent
speech, self-learning, or knowledge improvement from prompts alone.

## Next decision

If the real GGUF still sounds stilted, compare a genuinely conversation-oriented
local model against the same 16-case trial before more prompt edits. Keep
Ruiki's identity separate from the model and freeze the rest of the system.
Only pursue model fine-tuning with a reviewed, licensed dataset, a training
and held-out evaluation split, and measured memory/compute constraints.

## Development evidence

Python 3.13.5 full regression: 601 tests, 586 passed, 15 native/display skips,
zero failures/errors (63.742 s). Includes ten new language/fixture contracts.
The paired runner also passed a four-turn A/B transport/isolation trial against
the locally saved baseline tree and candidate, using the same mock HTTP
endpoint. This validates wiring, not conversational quality or model token
savings. The browser prompt assertions were updated for the localized prompt;
the UI implementation was unchanged. No fresh browser or live GGUF trial in
this checkpoint.

## Independent observation pipeline

See [Social Learning Lab SL-01](social-learning-lab.md) for a separate
authorized local input/review/export research module. No change to Mind
or the Glass workspace; no automatic training or model promotion.
