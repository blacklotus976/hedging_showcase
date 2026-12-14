import torch
from torch import nn

class ComplexLinear(nn.Module):
    def __init__(self, in_features, out_features):
        super().__init__()
        self.real_weight = nn.Parameter(torch.randn(out_features, in_features) * 0.1)
        self.imag_weight = nn.Parameter(torch.randn(out_features, in_features) * 0.1)
        self.real_bias = nn.Parameter(torch.zeros(out_features))
        self.imag_bias = nn.Parameter(torch.zeros(out_features))

    def forward(self, z):
        real = z.real
        imag = z.imag
        out_real = (real @ self.real_weight.T) - (imag @ self.imag_weight.T) + self.real_bias
        out_imag = (real @ self.imag_weight.T) + (imag @ self.real_weight.T) + self.imag_bias
        return torch.complex(out_real, out_imag)

class RealToComplexToRealLayer(nn.Module):
    def __init__(self, hidden_size):
        super().__init__()
        self.real_proj = nn.Linear(hidden_size, hidden_size)
        self.imag_proj = nn.Linear(hidden_size, hidden_size)
        self.complex_linear = ComplexLinear(hidden_size, hidden_size)
        self.projection = nn.Linear(hidden_size * 2, hidden_size)

    def forward(self, x):
        real = self.real_proj(x)      # (..., H)
        imag = self.imag_proj(x)      # (..., H)
        z = torch.complex(real, imag) # (..., H)
        out = self.complex_linear(z)  # (..., H)
        mag = torch.abs(out)
        phase = torch.angle(out)
        combined = torch.cat([mag, phase], dim=-1)  # (..., 2H)
        return self.projection(combined)            # (..., H)