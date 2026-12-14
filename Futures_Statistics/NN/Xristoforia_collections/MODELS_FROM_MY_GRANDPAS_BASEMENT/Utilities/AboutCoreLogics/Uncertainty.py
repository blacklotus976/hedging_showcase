import torch
from torch import nn


class Uncertainty(nn.Module):
    def __init__(self, hidden_size):
        super().__init__()
        # We process the mean and log-var in parallel
        # We use a slight expansion to capture correlations between risk and value
        self.encoder = nn.Linear(hidden_size, hidden_size * 2)
        # The "Fusion" layer: Projects [Mean, Log-Var] back to hidden_size
        # The model will learn to suppress features where Log-Var is high
        self.projection = nn.Linear(hidden_size * 2, hidden_size)

    def forward(self, x):

        # 1. Encode into Mean and Log-Var channels
        combined = self.encoder(x)
        mean, log_var = torch.chunk(combined, 2, dim=-1)

        # 2. Physics of risk:
        # By multiplying by exp(log_var), we create a "gate" where high variance
        # automatically shrinks the weight of the mean signal.
        risk_gate = torch.exp(-log_var)
        risk_adjusted_mean = mean * risk_gate

        # 3. Fusion: Merge back to the correct dimension
        return self.projection(torch.cat([risk_adjusted_mean, log_var], dim=-1))