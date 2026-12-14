import torch
import torch.nn as nn
from complexNN.nn import complexGelu

class ComplexGELUxpert(nn.Module):
    """
    Wraps complexGRU from the complexNN library:
      - Accepts real input (B, T, H)
      - Converts to complex: Real = Linear(H->H), Imag = Linear(H->H)
      - Processes through a complexGRU layer
      - Converts output back to real using magnitude & phase
      - Projects to the original hidden_size via Linear(2*H -> H)

    This structure closely follows the same design principles as NBEATS/NHiTS.
    """
    def __init__(self, hidden_size, num_layers=2, bidirectional=False):
        super().__init__()
        self.hidden_size = hidden_size

        # ---- Input projection to complex domain ----
        self.real_proj = nn.Linear(hidden_size, hidden_size)
        self.imag_proj = nn.Linear(hidden_size, hidden_size)

        # ---- Core complex GRU ----
        # The complexGRU from complexNN expects:
        #   input_size: number of input features (H)
        #   hidden_size: number of hidden units (H)
        #   num_layers: number of recurrent layers
        #   bias: whether to use bias (True by default)
        #   batch_first: expects input shape (batch, seq, features)
        #   bidirectional: use bidirectional RNN
        self.c_gru = complexGelu(
            input_size=hidden_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            bias=True,
            batch_first=True,
            bidirectional=bidirectional
        )

        # ---- Output projection back to real domain ----
        # The GRU's output is complex; we extract magnitude & phase.
        # Output dimension will be (batch, T, H) for magnitude and (batch, T, H) for phase.
        # We concatenate to (batch, T, 2*H) and then project back to (batch, T, H).
        self.projection = nn.Linear(hidden_size * 2, hidden_size)

    def forward(self, x):
        # x is (B, T, H), real-valued tensor

        # 1. Convert to complex representation
        real = self.real_proj(x)    # (B, T, H)
        imag = self.imag_proj(x)    # (B, T, H)
        z = torch.complex(real, imag)   # (B, T, H)

        # 2. Run complex GRU
        # The complexGRU returns two elements: (output, hidden_state)
        out_complex, _ = self.c_gru(z)   # out_complex: (B, T, H)

        # 3. Convert back to real domain
        mag = torch.abs(out_complex)      # (B, T, H)
        phase = torch.angle(out_complex)  # (B, T, H)
        combined = torch.cat([mag, phase], dim=-1)  # (B, T, 2*H)

        # 4. Project to final hidden_size
        out_real = self.projection(combined)  # (B, T, H)

        return out_real