# TFTGRNExpert.py  (in AboutCoreLogics/)

import torch
from torch import nn
from darts.models.forecasting.tft_model import _GatedResidualNetwork

class TFTGRNExpert(nn.Module):
    """
    Wraps Darts' TFT Gated Residual Network.
    Expects input shape: (batch, time, hidden_size).
    Uses static covariates if provided.
    """
    def __init__(self, hidden_size, static_cov_dim=0, dropout=0.1):
        super().__init__()
        # static_cov_dim is the total number of static features (flattened).
        # _GatedResidualNetwork expects context_size = that number.
        self.static_cov_dim = static_cov_dim
        self.grn = _GatedResidualNetwork(
            input_size=hidden_size,
            context_size=static_cov_dim if static_cov_dim > 0 else None,
            hidden_size=hidden_size,
            dropout=dropout,
            output_size=hidden_size
        )
        self.use_x_static = static_cov_dim > 0

    def forward(self, x, x_static=None):
        if self.use_x_static and x_static is not None:
            # x_static from the mixer is already (B, T, static_cov_dim).
            # The GRN can accept context of shape (B, T, context_size).
            return self.grn(x, x_static)
        else:
            return self.grn(x)