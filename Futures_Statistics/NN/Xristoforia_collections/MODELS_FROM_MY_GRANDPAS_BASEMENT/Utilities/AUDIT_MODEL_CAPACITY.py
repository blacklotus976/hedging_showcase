import torch.nn as nn
from torch.utils.data import Dataset

def audit_model_capacity(
    model: nn.Module,
    train_dataset: Dataset,
    *,
    extra_params: int = 0,
    verbose: bool = True,
    trace: bool = False,          # ← NEW: print every parameter
) -> dict:
    """
    ╔══════════════════════════════════════════════════════════════════════╗
    ║              DATASET‑VS‑MODEL CAPACITY AUDIT                         ║
    ║                                                                      ║
    ║  References:                                                         ║
    ║    • Widrow's Rule (1987):  training samples ≥ 10 × weights          ║
    ║      Morgan & Bourlard, NIPS 1990, pp.630‑637                        ║
    ║    • Google ML Guide:  "at least an order of magnitude more          ║
    ║      examples than trainable parameters"                             ║
    ║      developers.google.com/machine-learning/data-prep/...            ║
    ║    • Chinchilla Scaling Law (Hoffmann et al., 2022):                 ║
    ║      compute‑optimal at ≈ 20 tokens/parameter                        ║
    ║      DeepMind, arXiv:2203.15556                                      ║
    ║    • Baum–Haussler Bound (1989):  sample complexity                  ║
    ║      O(W/ε · log N/ε) for threshold networks                         ║
    ║      Neural Computation, vol.1, pp.151‑160                           ║
    ║                                                                      ║
    ║  Risk thresholds:                                                    ║
    ║    ratio < 1×   → CRITICAL  (memorisation virtually guaranteed)      ║
    ║    ratio < 5×   → HIGH      (severe overfitting likely)              ║
    ║    ratio < 10×  → MODERATE  (below Widrow minimum)                   ║
    ║    ratio < 20×  → ACCEPTABLE (above Widrow, below Chinchilla)       ║
    ║    ratio ≥ 20×  → SAFE (Chinchilla‑optimal territory)                ║
    ╚══════════════════════════════════════════════════════════════════════╝
    """

    total_params = 0
    if trace:
        print("-" * 80)
        print("TRACE: Trainable parameters")
        print("-" * 80)

    for name, p in model.named_parameters():
        if p.requires_grad:
            total_params += p.numel()
            if trace:
                print(f"  [✓] {name:<60s} | size: {p.numel():>8,}")

    total_params += extra_params
    if trace and extra_params > 0:
        print(f"  [➕] extra_params                          | size: {extra_params:>8,}")
    if trace:
        print("-" * 80)

    n_samples = len(train_dataset)

    if total_params == 0:
        ratio = float("inf")
    else:
        ratio = n_samples / total_params

    # 3. Determine risk level
    if ratio < 1.0:
        level, emoji = "CRITICAL", "🔴"
    elif ratio < 5.0:
        level, emoji = "HIGH",     "🟠"
    elif ratio < 10.0:
        level, emoji = "MODERATE", "🟡"
    elif ratio < 20.0:
        level, emoji = "ACCEPTABLE", "🟢"
    else:
        level, emoji = "SAFE",     "🟢🟢"

    # 4. Build message
    lines = [
        "=" * 70,
        f"{emoji}  OVERFITTING RISK AUDIT — {level}",
        "=" * 70,
        f"  Trainable parameters : {total_params:>12,}",
        f"  Training samples     : {n_samples:>12,}",
        f"  Ratio (samples/param): {ratio:>11.1f}x",
        "-" * 70,
    ]

    if ratio < 1.0:
        lines += [
            "⛔ CRITICAL – More parameters than training samples.",
            "   The model can trivially memorise every sample.",
            "   Widrow (1987) requires ≥ 10×; you have < 1×.",
            "   → Collect more data OR drastically shrink the model.",
        ]
    elif ratio < 5.0:
        lines += [
            "🟠 HIGH RISK – Samples are under 5× parameters.",
            "   Overfitting is very likely without strong regularisation.",
            "   → Strong weight decay (≥ 1e-3), high dropout (≥ 0.3),",
            "     early stopping, and data augmentation are essential.",
        ]
    elif ratio < 10.0:
        lines += [
            "🟡 MODERATE RISK – Below Widrow's 10× minimum.",
            "   Generalisation may suffer; regularisation is advisable.",
            "   → Consider reducing model capacity or adding dropout.",
        ]
    elif ratio < 20.0:
        lines += [
            "🟢 ACCEPTABLE – Above Widrow (10×), below Chinchilla (20×).",
            "   Generalisation should be adequate with standard practices.",
        ]
    else:
        lines += [
            "🟢🟢 SAFE ZONE – Ratio exceeds Chinchilla's 20×.",
            "   Dataset size is ample relative to model capacity.",
            "   You can confidently scale the model further.",
        ]

    lines += [
        "-" * 70,
        "References:",
        "  [1] Widrow (1987), via Morgan & Bourlard, NIPS 1990",
        "  [2] Google ML Guide – developers.google.com/machine-learning",
        "  [3] Hoffmann et al. (2022), arXiv:2203.15556 (Chinchilla)",
        "  [4] Baum & Haussler (1989), Neural Computation 1:151-160",
        "=" * 70,
    ]

    msg = "\n".join(lines)
    if verbose:
        print(msg)

    return {
        "trainable_params": total_params,
        "train_samples": n_samples,
        "ratio": ratio,
        "risk_level": level,
    }