import torch
from torch import nn
import torch.nn.functional as F


class RangeGeometryLoss(nn.Module):
    """
    Unified loss for range-style regression targets.

    Expected order:
    [high, low, width, skew, time_in_inner, vol_ratio]

    All inputs assumed to be log / normalized.
    """

    def __init__(
        self,
        direction_penalty=3.0,
        coherence_penalty=2.0,
        width_penalty=1.0,
        reduction="mean"
    ):
        super().__init__()
        self.direction_penalty = direction_penalty
        self.coherence_penalty = coherence_penalty
        self.width_penalty = width_penalty
        self.reduction = reduction

        self.base_loss = nn.SmoothL1Loss(reduction="none")  # more stable than MSE

    def forward(self, y_pred, y_true):
        """
        y_pred, y_true: (B,T,6)
        """

        high_p, low_p, width_p, skew_p, inner_p, vol_p = torch.unbind(y_pred, dim=-1)
        high_t, low_t, width_t, skew_t, inner_t, vol_t = torch.unbind(y_true, dim=-1)

        # --------------------------------------------------
        # 1. Base magnitude loss (ALL targets, no sign logic)
        # --------------------------------------------------
        mag_loss = (
            self.base_loss(high_p, high_t) +
            self.base_loss(low_p, low_t) +
            self.base_loss(width_p, width_t) +
            self.base_loss(skew_p, skew_t) +
            self.base_loss(inner_p, inner_t) +
            self.base_loss(vol_p, vol_t)
        )

        # --------------------------------------------------
        # 2. Directional penalty (ONLY high & low)
        # --------------------------------------------------
        wrong_high = (torch.sign(high_p) != torch.sign(high_t)).float()
        wrong_low  = (torch.sign(low_p)  != torch.sign(low_t)).float()

        direction_loss = self.direction_penalty * (
            wrong_high * self.base_loss(high_p, high_t) +
            wrong_low  * self.base_loss(low_p, low_t)
        )

        # --------------------------------------------------
        # 3. Geometry coherence (soft, bounded)
        # --------------------------------------------------

        # High must be >= low
        incoherent = F.relu(low_p - high_p)  # >0 only if violated

        # Width consistency
        width_error = torch.abs((high_p - low_p) - width_p)

        geometry_loss = (
            self.coherence_penalty * incoherent +
            self.width_penalty * width_error
        )

        total = mag_loss + direction_loss + geometry_loss

        if self.reduction == "mean":
            return total.mean()
        return total.sum()
