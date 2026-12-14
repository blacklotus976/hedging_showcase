# File: Utilities/AboutCoreLogics/xLSTMCoreExpert.py

import torch
from torch import nn
from pytorch_forecasting.models.xlstm import xLSTMTime


class xLSTMCoreExpert(nn.Module):
    def __init__(
        self,
        hidden_size: int,
        prediction_length: int,
        num_layers: int = 2,
        dropout: float = 0.1,
        xlstm_type: str = "slstm",
        decomposition_kernel: int = 25,
        input_projection_size: int = None,
        **kwargs
    ):
        super().__init__()

        # Make decomposition kernel not larger than the sequence length
        effective_kernel = min(decomposition_kernel, prediction_length)
        if effective_kernel < 2:
            effective_kernel = max(2, prediction_length)  # need at least 2

        self.model = xLSTMTime(
            input_size=hidden_size,
            hidden_size=hidden_size,
            output_size=hidden_size,
            xlstm_type=xlstm_type,
            num_layers=num_layers,
            dropout=dropout,
            decomposition_kernel=effective_kernel,
            input_projection_size=input_projection_size or hidden_size,
            **kwargs
        )

        # Patch InstanceNorm1d to handle sequence length = 1
        self.model.instance_norm = _SafeInstanceNorm1d(self.model.instance_norm)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x: (B, T, H)
        out_dict = self.model({"encoder_cont": x})
        # out_dict['prediction'] shape: (B, T, H, 1) -> squeeze last dim
        return out_dict["prediction"].squeeze(-1)


class _SafeInstanceNorm1d(nn.Module):
    """Wraps an InstanceNorm1d to skip if the spatial dimension is 1."""
    def __init__(self, norm_layer: nn.InstanceNorm1d):
        super().__init__()
        self.norm = norm_layer

    def forward(self, x):
        # x shape: (B, C, L)
        if x.shape[-1] <= 1:
            return x
        return self.norm(x)