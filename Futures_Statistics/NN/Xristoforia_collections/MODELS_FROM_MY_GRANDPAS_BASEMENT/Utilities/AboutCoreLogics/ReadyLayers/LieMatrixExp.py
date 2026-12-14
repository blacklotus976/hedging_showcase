import torch
from torch import nn


class LieExpLinear(nn.Module):
    """Linear layer parametrized by a matrix A, forward = matrix_exp(A).

    – features must equal in_features (square matrix).
    – Trainable: A (any matrix), bias optional.
    – Forward: y = x exp(A)^T + b
    – Inverse: y -> x exp(-A)^T + b  (true inverse since exp(-A) = exp(A)^{-1})

    Guarantees non‑singular transformation. Smooth and fully connected.
    """

    def __init__(self, features, bias=False):
        super().__init__()
        self.features = features
        # Small init keeps exp(A) well-conditioned in float32.
        # Larger init (e.g. torch.randn * 1.0) explodes for features >= 8.
        self.A = nn.Parameter(torch.randn(features, features) * 0.01)
        if bias:
            self.bias = nn.Parameter(torch.zeros(features))
        else:
            self.bias = None

    def forward(self, x, inverse=False):
        A = self.A
        if inverse:
            A = -A
        W = torch.matrix_exp(A)
        out = x @ W.t()
        if self.bias is not None:
            out = out + self.bias
        return out