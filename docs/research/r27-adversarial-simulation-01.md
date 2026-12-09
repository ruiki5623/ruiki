# R27 adversarial simulation 01 (development)

The owner asked to run everything feasible without their local machine.
Baseline language evaluator 760f5c8 passed Windows/Ubuntu CI. ChatGPT sandbox
Python 3.13.5 could not resolve github.com; no llama-server or nvidia-smi in
PATH. No live model evaluation. Independently reproduced the old lexical
predicate accepting 5V in 15V, MCU-1 in MCU-17, 5V in 12.5V, and ESP32 in
ESP32-S3. These are lexical failures even before semantic review.

Add conservative complete-token boundaries to fact_candidates. This rejects
partial alphanumeric, compound identifier, signed or decimal values. Ordinary
terminal punctuation remains supported. Deliberately fail closed on ambiguous
adjacency; the explicit /fact command remains available. Exact complete
substring is still not proof of entailment, correct key assignment, polarity,
or physical truth. Owner confirmation remains required. No change to ordinary
chat, R25/E02, frozen language fixtures, model, dependency or storage.

Three test methods: ten rejected and six accepted lexical fixtures;
600 seeded state operations checked against an independent current-value
dictionary and memory bounds; real shell -> subprocess worker -> HTTP loopback
fixture server -> parent validation (six scripted model replies). Verify
truncated response and tool-call rejection, retaining user utterance after
failure, embedded JSON remaining non-executable, rejecting partial quote,
confirmed learning, preserving independently declared slots, and explicit
calculation refusal without confirmation. The fake model returns authored
responses, not real Qwen/GPT inference; tests measure host behavior only.
No claims about model language quality or real performance.
