# MobiusLayer.py  (place in AboutCoreLogics/)

import torch
from torch import nn

class RealToComplexToMobiusToReal(nn.Module):
    def __init__(self, hidden_size):
        super().__init__()
        self.real_proj = nn.Linear(hidden_size, hidden_size)
        self.imag_proj = nn.Linear(hidden_size, hidden_size)
        # Möbius parameters (complex scalars)
        self.a_real = nn.Parameter(torch.ones(1))
        self.a_imag = nn.Parameter(torch.zeros(1))
        self.b_real = nn.Parameter(torch.zeros(1))
        self.b_imag = nn.Parameter(torch.zeros(1))
        self.c_real = nn.Parameter(torch.zeros(1))
        self.c_imag = nn.Parameter(torch.zeros(1))
        self.d_real = nn.Parameter(torch.ones(1))
        self.d_imag = nn.Parameter(torch.zeros(1))
        self.eps = 1e-6
        self.projection = nn.Linear(hidden_size * 2, hidden_size)

    def forward(self, x):
        real = self.real_proj(x)
        imag = self.imag_proj(x)
        z = torch.complex(real, imag)   # (..., H)

        a = torch.complex(self.a_real, self.a_imag)
        b = torch.complex(self.b_real, self.b_imag)
        c = torch.complex(self.c_real, self.c_imag)
        d = torch.complex(self.d_real, self.d_imag)

        numerator = a * z + b
        denominator = c * z + d
        denominator = denominator + self.eps * (denominator.abs() == 0)
        out = numerator / denominator

        mag = torch.abs(out)      # (..., H)
        phase = torch.angle(out)  # (..., H)
        combined = torch.cat([mag, phase], dim=-1)  # (..., 2H)
        return self.projection(combined)            # (..., H)