# Target hardware and benchmark environment
Owner update: 2026-12-06. Declared primary experimental machine, not independently measured.

| Component | Target | Confidence |
|---|---|---|
| CPU | Intel Core i7, 11th generation | Owner confirmed; exact SKU unknown |
| GPU | NVIDIA GeForce RTX 3060 | Owner confirmed |
| GPU VRAM | 8 GB | Previously recorded profile; verify before testing |
| Installed system RAM (actual owner PC) | 48 GB | Owner confirmed 2026-12-06 |
| Reference RAM configuration | 64 GB | Optional upper/reference configuration, not installed on owner PC |
| Target RAM configuration | 32 GB | Owner-specified design and compatibility target; not yet demonstrated |
| OS | Windows | Previously recorded; verify version/build |
| Storage and driver | Not verified for this benchmark | Capture before execution |

Design direction: local-first, no mandatory paid API. The owner's experimental desktop has 48 GB installed. Ruiki should be designed and validated for a 32 GB total-system-RAM configuration (including OS and inference runtime). Report native 48 GB runs and constrained 32 GB tests separately, documenting how the limit is enforced; a process-only memory cap does not establish 32 GB system compatibility. A 64 GB reference configuration may be tested separately only when available. No measured minimum RAM claim yet. Begin with a small quantized GGUF model compatible with the verified VRAM budget; compare larger models or CPU/GPU offload only after measuring quality, peak memory, and latency. Do not treat 64 GB system RAM as 64 GB VRAM. Reserve host OS headroom; measure actual context/KV cache overhead and concurrent workloads rather than assume maximum model fit. Optional providers (REA, coding, research) remain lazy-loaded. Rust is adopted for measured hotspots, not presumed acceleration.

Before a real run, record exact CPU model, logical/physical core count, total and available RAM, GPU model and VRAM, driver version, OS build, Python/SQLite/FTS5, model and inference binary digests, context size, quantization, offload settings, and power configuration. Example read-only Windows PowerShell inventory:

```powershell
Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors
Get-CimInstance Win32_ComputerSystem | Select-Object TotalPhysicalMemory
Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,BuildNumber
nvidia-smi --query-gpu=name,memory.total,memory.free,driver_version --format=csv
```

Existing R3–R12 test timings are synthetic development-container measurements, not results on this desktop. No real-model inference or GPU measurements are claimed. The competitive protocol remains controlled same-model and native configurations under matched hardware/resource constraints.
