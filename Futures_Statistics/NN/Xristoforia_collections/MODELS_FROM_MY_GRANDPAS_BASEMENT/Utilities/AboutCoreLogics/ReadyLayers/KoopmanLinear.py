import torch
from torch import nn


class KoopmanLinear(nn.Module):
    """Koopman‑inspired layer: lift → linear dynamics → project.

    Always maps from in_features to out_features.
    """

    def __init__(self, in_features, out_features, lifting_dim=None, bias=True):
        super().__init__()
        if lifting_dim is None:
            lifting_dim = max(in_features, out_features) * 2
        self.in_features = in_features
        self.out_features = out_features
        self.lifting = nn.Linear(in_features, lifting_dim, bias=False)
        self.K = nn.Linear(lifting_dim, lifting_dim, bias=False)
        self.projection = nn.Linear(lifting_dim, out_features, bias=bias)

    def forward(self, x):
        lifted = self.lifting(x)
        evolved = self.K(lifted)
        return self.projection(evolved)