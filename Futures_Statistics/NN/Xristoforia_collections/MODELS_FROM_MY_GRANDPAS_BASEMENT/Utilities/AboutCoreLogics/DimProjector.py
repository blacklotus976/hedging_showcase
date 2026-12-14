from torch import nn


class DimProj(nn.Module):
    def __init__(self, expert, in_features, out_features):
        super().__init__()
        self.expert = expert
        self.projection = nn.Linear(in_features, out_features)

    def forward(self, x):
        # 1. Run the expert (returns hidden_size)
        out = self.expert(x)
        # 2. Project to target output dimension
        return self.projection(out)