# VIS-01 — Static source atlas

Baseline 813ae30, CI 48387034920 success. Separate research branch; no merge.
Research leads: D3 force simulation and hierarchical edge bundling
(https://d3js.org/d3-force/simulation and https://observablehq.com/@d3/hierarchical-edge-bundling),
uPlot Canvas time-series (https://github.com/leeoniya/uPlot),
HyperFrames frame QA (https://github.com/heygen-com/hyperframes).
No external code or library imported. VIS-01 uses a deterministic radial
group layout and cubic curves with group control points, **not** a faithful
implementation of D3 force simulation or hierarchical edge bundling.
Basalt telemetry is not integrated here. Altair source remains unidentified.

The scene is derived from AST for ruiki/*.py and ruiki/providers/*.py:
module declarations, direct class methods and in-package import references.
Category assignment is authored, not runtime inference. Conditional imports
are included; import paths can refer to a package and submodule, not proof
of loaded modules. No data about users, LLM tokens, live calls or evidence
is exported; only source names/relative paths/line numbers and counts.
File and scene bounds reject excess rather than silently truncating data.
Source hash includes relative file names and content hashes. Not a git
attestation. Source must be trusted checkout; no race-free filesystem
containment claim. Export only to new file. No network, no CDN, no animation
loop when idle. Canvas draws on interaction/resize, pixel ratio capped at 2.
Index displays at most 100 matching rows and discloses total. Scope filter,
selection, zoom/pan and module/neighbor view are experimental.
No measured runtime overhead or UX improvement yet.

Run from checkout: python -B -m ruiki.source_atlas --output Ruiki-Source-Atlas.html
Open the exported file in a browser. CI builds HTML as artifact on this
branch. Python fixture and real checkout tests; visual/interaction and
performance tests still required. No changes to product runtime, R25/R26,
holdout or production release. Next: visual QA and measured render budget,
then bounded host snapshot/telemetry adapter if accepted.
