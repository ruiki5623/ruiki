"""Conservative local inference resource planning for Ruiki.

Reference plan for the R25 balanced baseline, not detected host capacity.
No model downloads, GPU probing, or runtime changes.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class LocalAIProfile:
    model_id: str = "Qwen3.5-4B"
    quantization: str = "Q4_K_M"
    vram_total_mib: int = 8192
    vram_reserve_mib: int = 1536
    context_tokens: int = 2048
    max_parallel_requests: int = 1
    cpu_auxiliary_services: bool = True
    allow_cpu_offload: bool = False

    def validate(self) -> None:
        if self.vram_total_mib <= 0 or self.vram_reserve_mib < 1024:
            raise ValueError("Insufficient VRAM reserve")
        if self.vram_reserve_mib >= self.vram_total_mib:
            raise ValueError("VRAM reserve must be below total VRAM")
        if not 512 <= self.context_tokens <= 8192:
            raise ValueError("Context must remain within conservative limits")
        if self.max_parallel_requests != 1:
            raise ValueError("This profile permits one concurrent inference request")

    @property
    def model_and_cache_budget_mib(self) -> int:
        self.validate()
        return self.vram_total_mib - self.vram_reserve_mib


DEFAULT_BALANCED_PROFILE = LocalAIProfile()
