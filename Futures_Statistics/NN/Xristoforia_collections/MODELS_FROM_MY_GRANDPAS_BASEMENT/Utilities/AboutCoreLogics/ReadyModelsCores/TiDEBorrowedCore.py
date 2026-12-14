import torch
from torch import nn
from darts.models.forecasting.tide_model import _TideModule

class TiDECoreExpert(nn.Module):
    """
    Wraps Darts' TiDE internal module.
    Expects input shape: (batch, time, hidden_size).
    Output shape: (batch, time, hidden_size).
    """
    def __init__(
        self,
        hidden_size: int,
        prediction_length: int,
        num_encoder_layers: int = 2,
        num_decoder_layers: int = 2,
        dropout: float = 0.1,
        nr_params: int = 1,
        **kwargs
    ):
        super().__init__()
        # _TideModule expects many arguments.
        # We set covariate dims to 0 because we only feed the target sequence.
        self.module = _TideModule(
            input_dim=hidden_size,               # only target features
            output_dim=hidden_size,              # output same as input
            future_cov_dim=0,                    # no future covariates
            static_cov_dim=0,                    # no static covariates
            nr_params=nr_params,                         # single output per target
            num_encoder_layers=num_encoder_layers,
            num_decoder_layers=num_decoder_layers,
            decoder_output_dim=16,               # default from TiDEModel
            hidden_size=hidden_size,
            temporal_decoder_hidden=32,          # default from TiDEModel
            temporal_width_past=4,               # default from TiDEModel
            temporal_width_future=4,             # default from TiDEModel
            use_layer_norm=False,                # default
            dropout=dropout,
            temporal_hidden_size_past=None,      # will default to hidden_size
            temporal_hidden_size_future=None,
            input_chunk_length=prediction_length,
            output_chunk_length=prediction_length,
            **kwargs                             # forward any extra PLForecastingModule args
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x: (B, T, H)
        # _TideModule expects a tuple (x_past, x_future, x_static)
        out = self.module((x, None, None))
        # out shape: (B, T, H, nr_params) -> (B, T, H, 1)
        return out.squeeze(-1)