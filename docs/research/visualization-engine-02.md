# VIS-02 — Constrained cluster layout and browser QA

VIS-01 aeea3b7 passed run 48392456880. Product 74a8eeb remained unchanged
at start of this work; owner hardware testing remains outstanding.
This is an independent research checkpoint, not a product merge.

The cluster view uses fixed group anchors, a deterministic golden-angle
initialization and 64 bounded module relaxation sweeps. Only real AST
import edges induce spring forces, repulsion operates within each group.
Declaration nodes orbit their owning module with bounded offsets. No
fictitious nodes/edges; the old radial view remains selectable. The result
is a custom constrained force-inspired layout, not D3's solver. Visual
geometry, distance and ordering are not runtime or semantic metrics.
Group anchors and limits are design choices. No claims of optimal layout,
collision-free labels or aesthetics before review.

Focus mode clears conflicting search/group filters. Canvas records bounded
last 120 CPU draw-submission timings; these are not GPU timing or FPS.
No idle animation. Test-only Playwright 1.51.1 is installed in CI temp;
its Chromium and OS dependencies are NOT part of the exported HTML or
Ruiki product. Browser test blocks HTTP(S), checks counts, both layouts,
search, selection, focus, reset, zoom, mobile width, finite coordinates,
JS errors, and idle redraw. Produces screenshots and JSON measurements
for visual review. No absolute hardware threshold or owner GPU benchmark.
The CI environment may fail to install browser dependencies; fail the
research check rather than treating unrun browser tests as passed.
No modifications to main, product branch, baseline or acceptance criteria.
Rollback: use previous pinned VIS-01 export. No model inference.

## Browser CI runner checkpoint

[VIS-02 run 48634943321](https://github.com/ruiki5623/ruiki/actions/runs/48634943321)
passed the Python atlas tests and export, but `ubuntu-latest` resolved to
Ubuntu 26.04. Playwright 1.51.1 rejected that platform during dependency
installation, so browser assertions and screenshots were **not run** there.
Pin only the VIS research runner to `ubuntu-24.04`, for which the
[pinned Playwright dependency matrix](https://github.com/microsoft/playwright/blob/v1.51.1/packages/playwright-core/src/server/registry/nativeDeps.ts)
defines Chromium dependencies. Keep the Playwright version, test assertions,
export format and layout unchanged. Verify the new job and retained browser
evidence by commit. This environment adjustment is not a comparable timing
result or an owner-GPU benchmark. To undo the adjustment, revert its commit
without rewriting history; for a known prior export, use pinned VIS-01.

[Run 48636561231](https://github.com/ruiki5623/ruiki/actions/runs/48636561231)
then installed and started pinned Chromium, exposing a separate harness
failure: the redraw wait used Playwright's page-side string evaluation,
which the export's Content Security Policy correctly blocked. Poll the same
diagnostic draw counter from Node instead, keeping the 30-second deadline,
the browser assertions, network blocking and the export's security policy.
No `unsafe-eval`, CSP bypass, or layout change is required. The earlier red
runs remain recorded; use a subsequent run to verify the unchanged interaction
criteria on the repaired harness.
