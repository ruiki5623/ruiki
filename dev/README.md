# WCE-01 — Windows compatibility evidence (development only)

Run from a development checkout, never the product archive. No installation,
elevation, model startup, microphone recording, screen capture or modification.
Native inventory uses fixed Windows PowerShell source and does not register hotkeys.
A missing language is a dependency finding, not a general verdict about Windows.

On the target Windows PC (PowerShell):

    py -3.13 -B dev/wce_r28.py --native --gui --resources | Set-Content -Encoding utf8 wce-target.json

On the test host, use the target JSON generated above:

    python -B dev/wce_r28.py --compare wce-target.json --language vi-VN

The tool reports host differences, primitive dependencies, predicted core
compatibility, conditional features, incompatible dependencies and unknowns.
Architecture aliases (AMD64/x86_64, ARM64/AArch64) are normalized separately
from OS and exact Python version. Neither a matching OS/build nor a successful symbol or language inventory
proves an end-to-end feature. No percentage or release PASS is calculated.
The resource probe is optional and does not start inference.

Run synthetic tests with:

    python -B -m unittest dev.test_wce_r28 -v

The development tree is marked export-ignore; CI checks the source-only archive
does not contain it. Do not distribute WCE or its audit in the official product.
