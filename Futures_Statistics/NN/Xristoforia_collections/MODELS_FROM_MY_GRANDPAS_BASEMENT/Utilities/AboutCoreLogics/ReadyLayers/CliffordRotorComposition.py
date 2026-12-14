import torch
from torch import nn


class CliffordRotorComposition(nn.Module):
    """Orthogonal transformation represented as a Clifford rotor.

    A Clifford rotor in n dimensions is an even element of the Clifford
    algebra Cl(n). Its action on R^n is a rotation. Every rotation in
    SO(n) can be written as a product of Givens rotations, and this
    factorization is what the layer implements.

    - Trainable: one angle per rotation plane (features // 2 angles)
    - Forward:  y = x · R  with R orthogonal, det(R) = +1
    - Inverse:  y = x · Rᵀ  (since RᵀR = I for rotations)
    - Minimal parameters for an orthogonal transformation
    """

    def __init__(self, features, bias=False):
        super().__init__()
        self.features = features
        n_planes = features // 2
        self.angles = nn.Parameter(torch.zeros(n_planes))
        if bias:
            self.bias = nn.Parameter(torch.zeros(features))
        else:
            self.bias = None

    def forward(self, x, inverse=False):
        R = self._build_rotation()
        W = R.t() if inverse else R
        out = x @ W
        if self.bias is not None:
            out = out + self.bias
        return out

    def _build_rotation(self):
        R = torch.eye(self.features, device=self.angles.device)
        for i in range(0, self.features, 2):
            if i + 1 < self.features:
                angle = self.angles[i // 2]
                cos_a = torch.cos(angle)
                sin_a = torch.sin(angle)
                R[i, i] = cos_a
                R[i, i + 1] = -sin_a
                R[i + 1, i] = sin_a
                R[i + 1, i + 1] = cos_a
        return R