# File: Utilities/AboutCoreLogics/PatchTSTCoreExpert.py

import torch
from torch import nn
from gluonts.torch.model.patch_tst import PatchTSTModel
class DummyActivation(nn.Module):
    def forward(self, x):
        print("I am the PatcHTST custom activation!")
        return torch.relu(x)   # or any function
class PatchTSTCoreExpert(nn.Module):
    def __init__(
        self,
        hidden_size: int,
        prediction_length: int,
        patch_len: int = 8,
        stride: int = 4,
        d_model: int = None,
        nhead: int = 4,
        dim_feedforward: int = 128,
        dropout: float = 0.1,
        activation = "relu",                # str or nn.Module
        norm_first: bool = False,
        num_encoder_layers: int = 2,
        scaling: str = "mean",
        **kwargs
    ):
        super().__init__()
        d_model = d_model or hidden_size
        context_length = prediction_length   # our input sequence length

        # ----- Adaptive patch & stride -----
        if context_length < patch_len:
            # Shrink patch_len to fit the sequence; set stride=1 so we still have one patch
            patch_len = context_length
            stride = 1
            # When patch_len == context_length, padding is not needed.
            # But the original code uses padding_patch="end" and adds stride padding.
            # We override padding to "none" for this edge case to avoid errors.
            padding_patch = "none"
        else:
            padding_patch = "end"

        # ----- Activation trick -----
        custom_activation = None
        if isinstance(activation, nn.Module):
            custom_activation = activation
            activation = "relu"            # dummy string for validation

        # ----- Build PatchTSTModel -----
        self.model = PatchTSTModel(
            prediction_length=prediction_length,
            context_length=context_length,
            patch_len=patch_len,
            stride=stride,
            padding_patch=padding_patch,
            d_model=d_model,
            nhead=nhead,
            dim_feedforward=dim_feedforward,
            dropout=dropout,
            activation=activation,
            norm_first=norm_first,
            num_encoder_layers=num_encoder_layers,
            num_feat_dynamic_real=hidden_size,   # required by gluonts
            scaling=scaling,
        )

        # ----- Inject custom activation into encoder layers -----
        if custom_activation is not None:
            for layer in self.model.encoder.layers:
                layer.activation = DummyActivation()
            print("✅ PatchTST: injected custom activation module into all encoder layers.")

        self.output_proj = nn.Identity() if d_model == hidden_size else nn.Linear(d_model, hidden_size)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        B, T, H = x.shape
        past_observed_values = torch.ones(B, T, 1, device=x.device, dtype=x.dtype)
        mean_output, _, _ = self.model(x, past_observed_values)
        return self.output_proj(mean_output)