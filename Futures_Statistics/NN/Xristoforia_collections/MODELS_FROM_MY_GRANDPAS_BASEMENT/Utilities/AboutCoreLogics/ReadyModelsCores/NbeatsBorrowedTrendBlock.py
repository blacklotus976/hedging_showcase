# NBEATSExpert.py
import torch
from torch import nn
from darts.models.forecasting.nbeats import _Block as NBEATSBlock, _GType
class DummyActivation(nn.Module):
    def forward(self, x):
        exit(
            "I am the NBeats custom activation!\nIf you see this message this means that NBeats is perfectly capable of using passed down Activators, without falling victim to overwrites or wrong injections!\nNow be a good boy and go set the 'TEST_ACTIVATION_PASS' param to False in the REGISTRY (where you set it to True like a curious thing yourself)")

        return torch.relu(x)   # or any function


class NBEATSExpert(nn.Module):
    def __init__(
        self,
        hidden_size,
        prediction_length,
        g_type='GENERIC',
        num_layers=4,
        layer_width=256,
        expansion_coefficient_dim=5,
        dropout=0.1,
        activation='ReLU',
        TEST_ACTIVATION_PASS=False
    ):
        super().__init__()

        # If activation is an nn.Module, use a dummy string for Darts _Block
        # and then replace the block's activation attribute.
        custom_activation_module = None
        if isinstance(activation, nn.Module):
            custom_activation_module = activation
            activation_str = 'ReLU'          # any valid string from ACTIVATIONS
        else:
            activation_str = activation

        in_len = prediction_length * hidden_size
        self.block = NBEATSBlock(
            num_layers=num_layers,
            layer_width=layer_width,
            nr_params=1,
            expansion_coefficient_dim=expansion_coefficient_dim,
            input_chunk_length=in_len,
            target_length=1,
            g_type=getattr(_GType, g_type.upper()),
            batch_norm=False,
            dropout=dropout,
            activation=activation_str,       # always a valid string
        )

        # Overwrite the block's activation with our custom module
        if custom_activation_module is not None:
            self.block.activation = custom_activation_module
            print(f'✅NBEATS :  Using custom activation module: {custom_activation_module}')
        if TEST_ACTIVATION_PASS:
            print("⚠️ NbeatsBorrowedTrendBlock.py : NBEATSExpert : TEST_ACTIVATION_PASS is True, the dummy activation will be triggered on forward!")
            self.block.activation = DummyActivation()
        self.hidden_size = hidden_size
        self.pred_len = prediction_length

    def forward(self, x):
        B, T, H = x.shape
        x_flat = x.reshape(B, T * H)
        x_hat, _ = self.block(x_flat)
        return x_hat.reshape(B, T, H)