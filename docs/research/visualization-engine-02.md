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
