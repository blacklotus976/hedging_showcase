import torch
from torch import nn

class SymplecticLinear(nn.Module):
    """Symplectic matrix via Cayley transform of a Hamiltonian generator.

    - W = (I + S)^{-1} (I - S)  where S is Hamiltonian:
        S = [[P, Q], [R, -P^T]]   with Q = Q^T, R = R^T
    - W satisfies W^T J W = J.
    - Inverse: W^{-1} = J^{-1} W^T J.
    """
    def __init__(self, features, bias=False):
        super().__init__()
        assert features % 2 == 0, "features must be even"
        self.features = features
        d = features // 2
        self.P = nn.Parameter(torch.zeros(d, d))   # free
        self.Q = nn.Parameter(torch.zeros(d, d))   # symmetrized
        self.R = nn.Parameter(torch.zeros(d, d))   # symmetrized
        if bias:
            self.bias = nn.Parameter(torch.zeros(features))
        else:
            self.bias = None

    def _build_W(self, device, dtype):
        d = self.features // 2
        P = self.P
        Q = self.Q + self.Q.t()
        R = self.R + self.R.t()
        S = torch.zeros(self.features, self.features, device=device, dtype=dtype)
        S[:d, :d] = P
        S[d:, d:] = -P.t()
        S[:d, d:] = Q
        S[d:, :d] = R
        I = torch.eye(self.features, device=device, dtype=dtype)
        W = torch.linalg.solve(I + S, I - S)
        return W

    def _J(self, device, dtype):
        d = self.features // 2
        J = torch.zeros(self.features, self.features, device=device, dtype=dtype)
        J[:d, d:] = torch.eye(d, device=device, dtype=dtype)
        J[d:, :d] = -torch.eye(d, device=device, dtype=dtype)
        return J

    def forward(self, x, inverse=False):
        W = self._build_W(x.device, x.dtype)
        if inverse:
            J = self._J(x.device, x.dtype)
            W = torch.linalg.solve(J, W.t() @ J)
        out = x @ W.t()
        if self.bias is not None:
            out = out + self.bias
        return out