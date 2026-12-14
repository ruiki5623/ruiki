# R28 — RAEE-01 experimental idle research supervisor

Status: implementation candidate; Windows owner-machine acceptance NOT_RUN.
Base: acb7c44e6d536ef2aece647e233b11862120ac27 (R27 product integration).
No R27 or main changes. No production claims.

## Scope

RAEE-01 autonomously waits for an idle window, runs the existing synthetic
batch snapshot experiment and paired profile (20 measured pairs per family),
then emits a review-only optimization proposal. It does not invent new code,
change the Core, train weights, access user data, use a model or network,
install dependencies, or promote a candidate. The fixture and reviewer are
not an independent owner-sealed holdout. The fixed exploratory latency
ceiling of +25% per family is a provisional policy, not release acceptance.
Results cannot prove general AI quality or real-world speedup.

The desktop/product and experimental worker remain separate. RAEE is not a
security sandbox: run only trusted, reviewed source. The child is deliberately
restricted to a fixed entry point and synthetic fixtures. The parent's
resource observations are not OS hard caps.

## Run in an interactive Windows user session

Use a separate checkout of research/r28-raee; do not overwrite an approved
R25/R27 installation. Use an existing Python 3.13. From the source root:

    $python = 'C:\path\to\Python313\python.exe'
    $reports = 'L:\Ruiki\R28\reports'
    New-Item -ItemType Directory -Path $reports -Force | Out-Null
    & $python -E -B -m unittest discover -s tests -p test_raee_r28.py -v
    & $python -E -B -m ruiki.raee_r28 --output-dir $reports --idle-minutes 15 --cpu-percent 60 --ram-gb 22 --vram-gb 6 --watch-minutes 480

No administrator, PATH change or model download is required. Keep the terminal
open; Ctrl+C stops it. Do not change PowerShell policy. No automatic startup,
sleep prevention or scheduled task is installed. A future launch must be
explicit; RAEE-01 performs at most one experiment per invocation, waiting no
more than eight hours (plus at most a two-minute worker and cleanup).

* Idle threshold: 15 minutes of input inactivity in the interactive session.
* CPU: 60% sampled system-load admission/cancellation, below-normal worker
  priority; not a 60% CPU quota.
* RAM: 22 GiB sampled worker working-set budget; at least 2 GiB physical
  memory available to the system; not a hard process memory limit.
* VRAM: 6 GiB requested policy recorded, no GPU workload or VRAM allocation
  requested by RAEE-01, no actual VRAM/temperature monitoring yet.
* Cancel on activity or unavailable/invalid telemetry observed during work.
  Sampling is approximate; short spikes and input immediately after the final
  sample may be missed. Other Windows sessions are not monitored.
* Fixed worker deadline: 120 seconds, with bounded child shutdown attempts.
  Interrupted temporary files from a terminated child may remain in the
  system temp directory; no automatic unrelated-file deletion.
* Output: raee-latest.json, atomically replaces only a recognized RAEE report.
  Keep any important baseline outside the report directory. A stale
  raee.lock after abnormal exit requires owner inspection before removal.

Exit 0 means the report is ready for review, not that its candidate passed.
REVIEW_CANDIDATE is advisory; REJECT means the evidence did not meet the
exploratory rule. Neither authorizes integration. No idle window or worker
failure returns 2. Ctrl+C returns 130.

## Owner-machine checks before expanding scope

1. Verify branch SHA and review the source; run the focused unit tests.
2. Use a new report folder and test with --idle-minutes 1, --watch-minutes 5.
   Observe whether the worker starts only after idle and produces a report.
3. Check cancellation using actual input while the worker is running; if
   the experiment finishes first, mark cancellation NOT_RUN rather than PASS.
4. Check CPU/RAM sampling, report replacement and stop behavior. Record
   Windows build, Python version and observed limits. Do not infer a hard cap.
5. Review SELECT reduction, paired timings, all semantic checks, and proposal.
   Any failed check blocks promotion; an independent holdout is still needed.

## Deferred RAEE stages

RAEE-02: owner-approved bounded task registry, anti-repeat checkpoint,
independent sealed evaluator, OS-enforced CPU/memory limits, temperature and
GPU telemetry with fail-closed policies.

RAEE-03: reviewed candidate generation in a disposable isolated checkout,
no credentials, no arbitrary network/code execution, bounded resources and
explicit authorization. Generated changes must be reviewed before execution;
candidate deployment requires owner approval and reversible rollback.

RAEE-04: constrained offline skill distillation with provenance, independent
evidence, privacy gates and regression measurements. No self-change to
permission, objective, verifier or acceptance policy.
