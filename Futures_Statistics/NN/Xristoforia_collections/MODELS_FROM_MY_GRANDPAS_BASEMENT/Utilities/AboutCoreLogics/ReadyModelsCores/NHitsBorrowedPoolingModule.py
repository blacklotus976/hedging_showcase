# NHiTSExpert.py
import torch
from torch import nn
from darts.models.forecasting.nhits import _Block as NHiTSBlock

class DummyActivation(nn.Module):
    def forward(self, x):
        exit("I am the NHits custom activation!\nIf you see this message this means that NHits is perfectly capable of using passed down Activators, witohut falling victim to overwrites or wrong injections!\nNow be a good boy and go set the 'TEST_ACTIVATION_PASS' param to False in the REGISTRY (where you set it to True like a curious thing yourself)")
        # return torch.relu(x)   # or any function

class NHiTSExpert(nn.Module):
    """
    Wraps a single Darts N‑HiTS block.
    Flattens (B,T,H) -> (B, T*H), obtains backcast, unflattens.
    """
    def __init__(
        self,
        hidden_size,
        prediction_length,                     # T
        pooling_kernel_size=2,
        n_freq_downsample=1,
        num_layers=2,
        layer_width=512,
        dropout=0.1,
        activation='ReLU',
        MaxPool1d=True,
        TEST_ACTIVATION_PASS=False
    ):
        super().__init__()
        in_len = prediction_length * hidden_size
        if isinstance(activation, nn.Module):
            # dummy string for Darts block
            activation_module = activation
            activation = 'ReLU'
        else: activation_module = None
        self.block = NHiTSBlock(
            input_chunk_length=in_len,
            output_chunk_length=1,              # minimal, ignored
            num_layers=num_layers,
            layer_width=layer_width,
            nr_params=1,
            pooling_kernel_size=pooling_kernel_size,
            n_freq_downsample=n_freq_downsample,
            batch_norm=False,
            dropout=dropout,
            activation=activation,
            MaxPool1d=MaxPool1d,

        )
        self.hidden_size = hidden_size
        self.pred_len = prediction_length
        if activation_module is not None:
            # 1. Grab the original activation instance (still the Darts ReLU)
            old_act = self.block.activation
            # 2. Replace all occurrences in the Sequential
            new_layers = []
            for layer in self.block.layers:
                if layer is old_act:
                    new_layers.append(activation_module)  # or activation_module for real use
                else:
                    new_layers.append(layer)
            self.block.layers = nn.Sequential(*new_layers)

            # Optionally update the attribute (not strictly needed but consistent)
            self.block.activation = activation_module
            print(f'✅ NHitsBorrowedPoolingModule.py: NHITSCore : Using custom activation module: {activation_module}')
        if TEST_ACTIVATION_PASS:
            print("⚠️ NHitsBorrowedPoolingModule.py : NHITSCore : TEST_ACTIVATION_PASS is True, the dummy activation will be triggered on forward!")
            old_act = self.block.activation
            # 2. Replace all occurrences in the Sequential
            new_layers = []
            for layer in self.block.layers:
                if layer is old_act:
                    new_layers.append(DummyActivation())  # or activation_module for real use
                else:
                    new_layers.append(layer)
            self.block.layers = nn.Sequential(*new_layers)
            # Optionally update the attribute (not strictly needed but consistent)
            self.block.activation = DummyActivation()

    def forward(self, x):
        B, T, H = x.shape
        x_flat = x.reshape(B, T * H)
        x_hat, _ = self.block(x_flat)
        return x_hat.reshape(B, T, H)