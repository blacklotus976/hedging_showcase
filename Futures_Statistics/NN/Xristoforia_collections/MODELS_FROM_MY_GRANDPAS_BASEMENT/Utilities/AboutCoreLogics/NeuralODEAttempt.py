import torch
from complexPyTorch.complexLayers import ComplexLinear
from torch import nn
from torchdiffeq import odeint
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCoreLogics.ComplexLayer import RealToComplexToRealLayer

class ExpressiveNeuralODEExpert(nn.Module):
    def __init__(self, hidden_size):
        super().__init__()

        # 1. Define the transformation pipeline
        # Each layer provides a unique "perspective" on the market state
        self.layers = nn.ModuleList([
            RealToComplexToRealLayer(hidden_size),  # Captures oscillations/cycles
            nn.Tanh(),  # Smooth regime switching
            nn.Linear(hidden_size, hidden_size),  # Structural transformation
            nn.LayerNorm(hidden_size),  # Stabilizes market volatility
            nn.LeakyReLU(0.1),  # Handles extreme 'fat-tail' events
            nn.Linear(hidden_size, hidden_size)  # Final integration projection
        ])

        # 2. Add Gates: One per layer, initialized to 1.0
        # sigmoid(gates) will allow the model to turn off any layer
        self.gates = nn.Parameter(torch.ones(len(self.layers)))

    def inner_forward(self, t, x):
        # We iterate through the pipeline, keeping the 'nesting' logic
        # but using the Delta-Gate to allow skipping
        for i, layer in enumerate(self.layers):
            # The Residual/Delta logic:
            # If gate is 0, transformed term is 0, so x stays x (Identity/Skip)
            # If gate is 1, x becomes the transformed output
            transformed = layer(x)
            # The Delta-Gate: x_new = x + gate * (layer(x) - x)
            # This 'nests' the transformation if active, 'erases' it if inactive
            x = x + torch.sigmoid(self.gates[i]) * (transformed - x)

        return x

    def forward(self, x):
        # We integrate the learned motion from time 0 to time 1
        t = torch.tensor([0.0, 1.0]).to(x.device)
        # odeint takes your 'forward' method as the derivative function
        # It calculates the 'path' the market state takes over this interval
        return odeint(self.inner_forward, x, t)[-1]

