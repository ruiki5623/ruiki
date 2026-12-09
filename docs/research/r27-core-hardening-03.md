# R27 core hardening — checkpoint 03 (development only)

Resource & Runtime: use the existing 10 GiB available RAM / 5 GiB free VRAM
floors already used by the controlled D01 probe for the pinned 99-layer GPU
configuration. Share the exact guard and owned-child cleanup in desktop.py;
D01 imports them without changing thresholds or protocol. No installer change.
The desktop launch now checks pinned files, observed headroom and advisory
loopback port availability before Popen. Existing setup wait_ready performs
bounded readiness probing. On health failure or Ctrl+C, stop only the owned
child (terminate, bounded wait, kill if required); do not kill arbitrary PIDs.
Normal exit status preserved. The console output distinguishes file identity,
health and unmeasured model quality/offload.

Optional offline preflight:
```powershell
python -B -m ruiki.desktop --preflight --verify-baseline --check-resources --baseline "L:\Ruiki\R25"
```
The GPU headroom result is separate from offline host readiness; no inference
or download. Unknown resource readings block GPU launch but not offline tools.
No CPU fallback, new dependency, auto-install, PATH edit, admin requirement,
or new model calls. Advisory checks do not reserve resources; maximum observed
VRAM may be on a different device, port races and hostile endpoint identity
remain unresolved. No guarantee for abrupt process/console termination, full
process-tree cleanup, server-side cancellation, actual offload or peak usage.
Actual Windows lifecycle and resource measurements still require owner smoke.
No release merge, holdout access, acceptance or changed R25/R26 gates.

Five mocked regression tests cover unavailable headroom, busy port, health
failure, normal exit/interrupt and separate offline preflight. CI separate.
Next: persistent security blocker, typed postconditions and actual owner run.
