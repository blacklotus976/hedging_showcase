# FourierAttentionExpert.py
import torch
from torch import nn


class FourierAttentionExpert(nn.Module):
    """
    FEDformer‑style Fourier block (single‑head, complex linear transform on
    selected frequency modes).  Input / output shape: (batch, time, hidden_size).

    Parameters
    ----------
    hidden_size : int
        Number of features (must be divisible by 'n_heads' if >1).
    modes : int
        Number of frequency modes to preserve (capped to T//2+1).
    n_heads : int
        Number of heads (default 1). Asserts hidden_size % n_heads == 0.
    mode_select_method : str
        'random' or 'low' – how to pick frequency modes.
    """

    def __init__(self, hidden_size, modes=32, n_heads=1, mode_select_method='random'):
        super().__init__()
        self.hidden_size = hidden_size
        self.modes = modes
        self.n_heads = n_heads
        self.mode_select_method = mode_select_method


        assert hidden_size % n_heads == 0, (
            f"hidden_size ({hidden_size}) must be divisible by n_heads ({n_heads})"
        )
        head_dim = hidden_size // n_heads
        self.head_dim = head_dim  # <--- ADD THIS LINE
        self.weights1 = nn.Parameter(torch.randn(n_heads, head_dim, head_dim, modes))
        self.weights2 = nn.Parameter(torch.randn(n_heads, head_dim, head_dim, modes))
        self.post_scale = nn.Parameter(torch.ones(1, 1, hidden_size))

    def forward(self, x):
        B, T, H = x.shape
        # FFT expects time on last dim: (B, H, T)
        x_t = x.transpose(1, 2)
        X = torch.fft.rfft(x_t, dim=-1)  # (B, H, T//2+1)

        # Cap modes to available frequencies
        max_modes = X.shape[-1]
        modes = min(self.modes, max_modes)

        # Select modes
        if self.mode_select_method == 'random':
            idx = torch.randperm(max_modes, device=X.device)[:modes]
        else:  # 'low'
            idx = torch.arange(modes, device=X.device)
        X_sel = X.index_select(-1, idx)  # (B, H, modes)

        # Reshape for heads: (B, H, modes) -> (B, n_heads, head_dim, modes)
        X_sel = X_sel.reshape(B, self.n_heads, -1, modes)

        # Complex linear transform
        # out = X_sel·W  (complex)
        real = (X_sel.real @ self.weights1 - X_sel.imag @ self.weights2)
        imag = (X_sel.real @ self.weights2 + X_sel.imag @ self.weights1)
        out_sel = torch.complex(real, imag)  # (B, n_heads, head_dim, modes)

        # Fill full spectrum with zeros and insert transformed modes
        full = torch.zeros(
            B, self.n_heads, self.head_dim, max_modes,
            dtype=out_sel.dtype, device=X.device
        )
        full[:, :, :, idx] = out_sel
        full = full.reshape(B, H, max_modes)  # (B, H, max_modes)

        # Inverse FFT (specify output length T to handle odd/even)
        out_t = torch.fft.irfft(full, n=T, dim=-1)  # (B, H, T)
        out = out_t.transpose(1, 2)  # (B, T, H)

        # Learnable scaling (stabilises gradients)
        out = out * self.post_scale
        return out