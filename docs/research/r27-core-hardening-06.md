# R27 core hardening — checkpoint 06 (development only)

Cognitive / Evidence: opt-in current-turn numeric lexical binding for shell
model proposals. The model prompt, old evaluator, default CLI and old
R25/R26 branches are unchanged. Check typed proposal goal, value, unit-labeled
literal and character span against a deliberately narrow whole-request grammar
before presenting confirmation. Never mine arbitrary numbers, infer units,
borrow history or convert units. If unsupported or mismatched, do not request
execution confirmation; ask for a complete canonical command. No extra model
call, dependency, retry, persistence or authority. Direct canonical commands
still bypass the model and need confirmation. Read-only chat is unchanged.

Example with an already-running trusted local model:

```powershell
python -B -m ruiki shell --adaptive --session --model-port 8080 --grounded-calculations
```

Supported examples: Tính RPM với 10 Hz, 2 xung/vòng; Calculate rpm with 10 Hz,
2 pulses/rev; Tính chiều dài sau khi nhân tỷ lệ: 7.5 mm, hệ số 3;
Calculate scaled length from 7.5 mm, factor 3. Decimal point only; unsupported
conversions and flexible natural language deliberately fail closed for typed
proposals. Source spans are lexical evidence, not proof of measurement or
intent. User must still confirm tachometer/uniform guards. Free-text answers
can still hallucinate; this is not a general semantic verification mechanism.
Model may choose a noncalculation reply even for a supported request.

Six synthetic regression tests: positive spans, wrong values/goal, ambiguity
and wrong units, no execution on unbound inputs, confirmation parity, legacy
and deterministic parity. No actual Qwen benchmark, holdout, release merge,
or adoption. Before broad rollout measure false rejections, source binding
accuracy and semantic route quality on frozen separate Vietnamese/English
development cases; retain manual review. Existing storage blocker remains.
