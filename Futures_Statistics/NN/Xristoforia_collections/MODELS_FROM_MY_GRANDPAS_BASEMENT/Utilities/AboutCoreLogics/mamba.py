
from mamba_ssm import Mamba
from torch import nn


class MambaExpert(nn.Module):
    def __init__(self, hidden_size, d_state=16, d_conv=4, expand=2):
        super().__init__()
        self.mamba = Mamba(
            d_model=hidden_size,
            d_state=d_state,
            d_conv=d_conv,
            expand=expand
        )
    def forward(self, x):
        # x: (B, T, H)
        return self.mamba(x)   # already (B, T, H)