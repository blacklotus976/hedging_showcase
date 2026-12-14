import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.nn.utils.parametrizations import orthogonal


class GrassmannLinear(nn.Module):
    """Rank-r linear map parametrized by two Grassmannian points and r singular values.

    W = U_out · diag(softplus(s)) · U_in^T

    - U_in  : (in_features,  r)  orthonormal columns, spans a point in Gr(r, in_features)
    - U_out : (out_features, r)  orthonormal columns, spans a point in Gr(r, out_features)
    - s     : (r,)               log-scales; softplus(s) gives positive singular values

    This is the canonical decomposition of a rank-r matrix. The subspaces
    (the "essential" degrees of freedom) live on the Grassmannian; the
    singular values scale each direction. The layer is therefore a
    Grassmannian-parametrized linear map.
    """

    def __init__(self, in_features, out_features, bias=True):
        super().__init__()
        r = min(in_features, out_features)
        self.in_features = in_features
        self.out_features = out_features
        self.rank = r

        U_in_init = torch.empty(in_features, r)
        U_out_init = torch.empty(out_features, r)
        nn.init.orthogonal_(U_in_init)
        nn.init.orthogonal_(U_out_init)

        self.U_in = nn.Parameter(U_in_init)
        self.U_out = nn.Parameter(U_out_init)
        orthogonal(self, "U_in")
        orthogonal(self, "U_out")

        # log-scales for the r singular values, softplus gives positives
        self.log_s = nn.Parameter(torch.zeros(r))

        if bias:
            self.bias = nn.Parameter(torch.zeros(out_features))
        else:
            self.bias = None

    def forward(self, x):
        S = F.softplus(self.log_s)              # (r,)
        W = (self.U_out * S.unsqueeze(0)) @ self.U_in.t()
        out = x @ W.t()
        if self.bias is not None:
            out = out + self.bias
        return out