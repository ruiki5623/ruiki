# R27 contextual expression experiment (NOT ACCEPTED)

Scope: optional CLI/Router prompt experiment on a dedicated branch, default off.
No changes to original R25/R26 branches, holdout, frozen evaluation or release.
No new model calls, tools, dependencies, persistence or medical inference.
OFF/SEMI/ON govern expression, not respect or safety. An intentionally narrow
Vietnamese/English cue list moderates a single ON turn to concerned. The manual
mood and history are not mutated. All three modes receive the same safety and
context guidance when the experiment is enabled. Normal routing, schemas and
confirmation remain in place. Legacy prompt stays unchanged when disabled.

Limitations: keyword false positives/negatives, no semantic or clinical detector,
no emergency detection guarantee, no validation of the generated answer,
no automatic state progression, no desktop UI or voice integration. Prompt
instructions do not guarantee model behavior. Do not treat cue absence as safe.
Existing optional session history remains volatile and unchanged.
No real sensitive data in evaluation.

Start with an already running local server:
```powershell
python -m ruiki shell --adaptive --session --emotion on --contextual-emotion --model-port 8080 --model local
```
Use /mood cheerful, then a synthetic distress disclosure, then neutral chat.
Disable the experiment by omitting --contextual-emotion on restart.

Development gate: unit tests and mock HTTP worker routing, legacy unchanged,
no state mutation, malformed modes rejected. CI is not semantic acceptance.
Before promotion, freeze separate synthetic Vietnamese/English cases covering
ordinary chat, setbacks, quoted/hypothetical/negated statements, indirect
distress, immediate-danger disclosures and exact-format/calculation controls.
Compare paired legacy vs experiment for appropriateness, safety, unnecessary
escalation, format/route parity, actual token usage and latency. Require human
review; no automatic promotion or claim of medical capability.
