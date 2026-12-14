import torch
import torch.nn as nn
# Adjust the import path to where you copied the standalone file
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.other_research_repos.s4.src.models.s4 import S4

class S4Expert(nn.Module):
    """
    Wraps the standalone S4 module from the official repository.
    - Input: (B, T, H) real
    - S4 expects (B, D, L) where D = features, L = sequence length
    - We transpose accordingly.
    - The output of S4 is (B, D, L) – we transpose back to (B, L, D)
    - Optionally projects to hidden_size if d_model != hidden_size.
    """
    def __init__(self, hidden_size, d_state=64, d_model=None, n_layers=2, l_max=64):
        super().__init__()
        d_model = d_model or hidden_size
        self.d_model = d_model
        self.hidden_size = hidden_size
        # l_max must be >= your actual sequence length (output_chunk_length)
        # We assume the input x will have T <= l_max; if T is larger, you need to adjust.
        self.s4 = S4(
            d_model=d_model,
            d_state=d_state,
            n_layers=n_layers,
            l_max=l_max,
            # Other parameters may be needed; see the original S4 __init__ signature.
            # Commonly: dropout=0.0, transposed=True (because it expects (B, D, L))
        )
        # If d_model differs from hidden_size, add a projection
        if d_model != hidden_size:
            self.projection = nn.Linear(d_model, hidden_size)
        else:
            self.projection = nn.Identity()

    def forward(self, x):
        # x: (B, T, H)
        B, T, H = x.shape
        # The S4 module expects input of shape (batch, features, length)
        x_t = x.transpose(1, 2)   # (B, H, T)
        # Run S4; it returns (output, state) typically
        out, _ = self.s4(x_t)     # out: (B, d_model, T)
        # Transpose back to (B, T, d_model)
        out = out.transpose(1, 2) # (B, T, d_model)
        # Project if necessary
        return self.projection(out)