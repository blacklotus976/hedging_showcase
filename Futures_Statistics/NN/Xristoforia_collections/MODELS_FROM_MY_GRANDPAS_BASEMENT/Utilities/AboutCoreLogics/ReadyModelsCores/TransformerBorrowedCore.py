import torch
from torch import nn
from darts.models.forecasting.transformer_model import _TransformerModule


class DummyActivation(nn.Module):
    def forward(self, x):
        exit(
            "I am the Transformer custom activation!\nIf you see this message this means that Transformer is perfectly capable of using passed down Activators, without falling victim to overwrites or wrong injections!\nNow be a good boy and go set the 'TEST_ACTIVATION_PASS' param to False in the REGISTRY (where you set it to True like a curious thing yourself)")
        return torch.relu(x)


class TransformerCoreExpert(nn.Module):
    def __init__(
        self,
        hidden_size: int,
        prediction_length: int,
        d_model: int = None,
        dim_feedforward: int = 256,
        nhead: int = 4,
        num_encoder_layers: int = 2,
        num_decoder_layers: int = 2,
        dropout: float = 0.1,
        activation = "relu",
        nr_params: int = 1,
        TEST_ACTIVATION_PASS: bool = False,   # just a dummy param to test if custom activations are properly injected and not overwritten by Darts
        **kwargs
    ):
        super().__init__()
        d_model = d_model or hidden_size

        custom_activation_module = None
        if isinstance(activation, nn.Module):
            custom_activation_module = activation
            activation = "relu"            # dummy string for Darts

        self.module = _TransformerModule(
            input_size=hidden_size,
            output_size=hidden_size,
            d_model=d_model,
            dim_feedforward=dim_feedforward,
            activation=activation,         # always a valid string
            nhead=nhead,
            num_encoder_layers=num_encoder_layers,
            num_decoder_layers=num_decoder_layers,
            dropout=dropout,
            nr_params=nr_params,
            input_chunk_length=prediction_length,
            output_chunk_length=prediction_length,
            **kwargs
        )

        # Inject custom activation into every encoder/decoder layer
        if custom_activation_module is not None:
            for layer in self.module.transformer.encoder.layers:
                layer.activation = custom_activation_module   # or custom_activation_module for real use
            for layer in self.module.transformer.decoder.layers:
                layer.activation = custom_activation_module
            print(f"✅ Transformer: injected custom activation into encoder & decoder layers. : {custom_activation_module}")
        if TEST_ACTIVATION_PASS:
            for layer in self.module.transformer.encoder.layers:
                layer.activation = DummyActivation()   # or custom_activation_module for real use
            for layer in self.module.transformer.decoder.layers:
                layer.activation = DummyActivation()
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.module((x, None, None)).squeeze(-1)