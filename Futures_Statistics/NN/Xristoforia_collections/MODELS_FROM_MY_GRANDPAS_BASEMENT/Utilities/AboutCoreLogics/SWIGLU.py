import torch
import torch.nn as nn
import torch.nn.functional as F


class SwiGLU(nn.Module):
    def __init__(self, in_features, out_features):
        super().__init__()
        # W1 and W2 are two separate linear projections
        self.w1 = nn.Linear(in_features, out_features)
        self.w2 = nn.Linear(in_features, out_features)

    def forward(self, x):
        # 1. Gate Path: SiLU(x * W1)
        # 2. Information Path: (x * W2)
        # 3. Multiply them to 'gate' the information
        return F.silu(self.w1(x)) * self.w2(x)