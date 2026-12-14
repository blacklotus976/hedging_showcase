from dataclasses import dataclass, field
from typing import Optional, Dict, Union, Callable

@dataclass
class ScaleOptimizerConfig:
    warmup_pct: float = 0.1
    scale_lr_factor: float = 0.01
    entropy_lambda: float = 0.01
    diversity_lambda: float = 0.001
    budget_lambda: float = 0.01
    grad_clip: float = 1.0

@dataclass
class HybridConfigDataClass:
    expert_list: Union[str, list, dict] = "all"
    mode: str = "original"
    fractions: Optional[Dict[str, float]] = None

    # Optimizer wrapper config
    scale_optimizer_cfg: Optional[ScaleOptimizerConfig] = None
    user_optimizer_wrapper: Optional[Callable] = None

    def __post_init__(self):
        valid_modes = ("original", "split even", "split unequal",
                       "split even varying", "split unequal varying")
        if self.mode not in valid_modes:
            raise ValueError(f"Unknown mode: {self.mode}")

        # For varying modes, ensure we have a wrapper config
        if self.mode.endswith("varying"):
            if self.scale_optimizer_cfg is None and self.user_optimizer_wrapper is None:
                # Default to built‑in StableMoEScaleOptimizer with default config
                self.scale_optimizer_cfg = ScaleOptimizerConfig()
                print("[HybridConfigDataClass] No optimizer wrapper provided for varying mode. "
                      "Using default StableMoEScaleOptimizer with default ScaleOptimizerConfig.")

        # Validate unequal split fractions
        if self.mode.startswith("split unequal"):
            if self.fractions is None:
                raise ValueError("Unequal split modes require a 'fractions' dict.")
            total = sum(v for k, v in self.fractions.items() if k != "Default")
            if total > 1.0:
                raise ValueError(f"Sum of expert fractions ({total}) exceeds 1.0")
            if "Default" in self.fractions:
                total += self.fractions["Default"]
                if abs(total - 1.0) > 1e-6:
                    raise ValueError(f"Sum of all fractions (including Default) must be 1.0, got {total}")