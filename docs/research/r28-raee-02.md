# RAEE-02 offline queue checkpoint

The queue is opt-in. Its task registry consists of the existing synthetic
batch experiment and its paired profile. The profile depends on a successful
batch. No user-provided task commands or model-generated code can run through
this registry.

From an interactive Windows session, use the existing Python and a dedicated,
trusted output directory:

    & $python -E -B -m ruiki.raee_r28 --output-dir $reports --queue --short-session

The short mode waits for one minute of native input inactivity and allows up
to two minutes for the session. Omit it to use the configured normal limits.
`--retry-budget` (0–2, default 1) counts additional attempts per task over the
lifetime of the checkpoint. Interrupted attempts count toward that budget.
Relaunch the same command to resume. A completed task is reused from the
checkpoint. A changed source digest or retry policy requires a new output
directory. Keep the existing directory for evidence. A stale lock after a
crash must be inspected before removal.

`raee-queue.json` is an atomic checkpoint and bounded evidence history. It
retains at most six attempts and is subject to the 512 KiB report cap.
`raee-latest.json` keeps fixed-size diagnostic counters and extrema for the
latest session. Multiple reasons can apply to the same sample. The idle
counter refers to the current Windows session. Disk admission checks both
the report and temporary volumes. A missing or invalid sample cannot admit
work. Use the diagnostics to distinguish idle threshold, CPU and RAM pressure,
disk shortage, and telemetry gaps.

Queued workers must enter a Windows Job Object before the approved workload
starts. The job applies a CPU rate hard cap, a total job commit-memory
limit and kill-on-close. If setup or assignment fails, the workload does
not start. The single-experiment compatibility path retains sampled limits.

Use `--gpu-max-temp-c 85` to require thermal telemetry and VRAM headroom on
NVIDIA hardware. The configured `--vram-gb` is a free-memory admission floor
when that option is active. The threshold uses the warmest device and the
smallest free VRAM reported. Missing telemetry blocks admission or cancels
queued work. This is a sampled gate for CPU-only synthetic experiments.

Press Ctrl+C or create an empty `raee.stop` in the output directory to stop.
Once the process exits, remove the marker only when ready to resume.
Successful collection is advisory and cannot activate candidate code.
The checkpoint history in the trusted report directory is not an independent
verifier. A generalized research registry, cross-session evidence retention,
physical-input cancellation acceptance, and endurance testing remain open.

Integration from local 3107176 and 51baaa6 retains the foreground mutex
before every admission sample. No promotion is authorized. Native Windows
3.13.18 ran 525 tests with 30 skips, including 14 passing RAEE tests.
The WCE FTS5 probe now closes its database on success and failure (7 WCE
tests passed). No sustained idle run is claimed.
