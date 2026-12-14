import torch
from torch import nn


class ShapeAdapter(nn.Module):
    def __init__(self, expert, target_seq_len, target_feat_dim, dummy_input):
        super().__init__()
        self.expert = expert
        self.target_seq_len = target_seq_len
        self.target_feat_dim = target_feat_dim

        # Determine expert's output shape
        with torch.no_grad():
            dummy_out = expert(dummy_input)
        self.expert_seq_len = dummy_out.shape[1]
        self.expert_feat_dim = dummy_out.shape[2]

        # Build adapters
        self.seq_adapter = None
        self.feat_adapter = None

        if target_seq_len is not None and self.expert_seq_len != target_seq_len:
            self.seq_adapter = nn.Linear(self.expert_seq_len, target_seq_len)
        if self.expert_feat_dim != target_feat_dim:
            self.feat_adapter = nn.Linear(self.expert_feat_dim, target_feat_dim)

    def forward(self, x):
        out = self.expert(x)                     # (B, S_exp, F_exp)
        if self.seq_adapter is not None:
            # Permute to (B, F_exp, S_exp) -> linear on seq dimension -> (B, F_exp, target_S)
            out = out.permute(0, 2, 1)
            out = self.seq_adapter(out)
            out = out.permute(0, 2, 1)           # (B, target_S, F_exp)
        if self.feat_adapter is not None:
            out = self.feat_adapter(out)         # (B, target_S, target_F)
        return out