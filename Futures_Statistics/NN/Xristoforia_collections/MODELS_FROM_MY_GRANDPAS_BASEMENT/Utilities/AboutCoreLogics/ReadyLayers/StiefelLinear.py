import torch
import torch.nn as nn
from torch.nn.utils.parametrizations import orthogonal


class StiefelLinear(nn.Module):
    """Stiefel‑constrained linear layer that works for any in/out dimensions.

    - If out <= in:  y = x @ W + b   with W^T W = I_out   (down‑projection)
    - If out >  in:  y = x @ V^T + b  with V^T V = I_in   (up‑projection)
    """

    def __init__(self, in_features, out_features, bias=True):
        super().__init__()
        self.in_features = in_features
        self.out_features = out_features

        small_dim = min(in_features, out_features)
        large_dim = max(in_features, out_features)

        # V is always of shape (large_dim, small_dim) and has orthonormal columns.
        self.V = nn.Parameter(torch.empty(large_dim, small_dim))
        nn.init.orthogonal_(self.V)
        # Maintain orthonormality via parametrization
        orthogonal(self, "V")

        if bias:
            self.bias = nn.Parameter(torch.zeros(out_features))
        else:
            self.bias = None

        self._up = (out_features > in_features)  # flag for which multiplication to use

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x shape: (batch, in_features)
        if self._up:
            # V^T is (small_dim, large_dim) = (in_features, out_features)   (since large=out, small=in)
            W = self.V.T
        else:
            # V is (large_dim, small_dim) = (in_features, out_features)     (since large=in, small=out)
            W = self.V

        out = x @ W
        if self.bias is not None:
            out = out + self.bias
        return out