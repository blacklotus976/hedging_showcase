import torch.nn as nn
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.other_research_repos.GRU_D.GRUD import GRUD

class GRUDWrapper(nn.Module):
    def __init__(self, input_size, hidden_size, X_mean):
        super().__init__()
        # By setting hidden_size to the target dimension,
        # the output of the forward pass will naturally match the MoE requirement.
        self.grud = GRUD(input_size=input_size,
                         cell_size=hidden_size,
                         hidden_size=hidden_size,
                         X_mean=X_mean,
                         output_last=True) # Return only the final state

    def forward(self, x):
        # NOTE: You MUST ensure your x is reshaped to [Batch, 4, Step, Spatial]
        # before calling this, as the original GRU_D expects this 4-channel format.
        return self.grud(x)