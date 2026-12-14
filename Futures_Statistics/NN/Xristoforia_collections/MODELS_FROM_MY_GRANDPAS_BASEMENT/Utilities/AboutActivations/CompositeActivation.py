import torch
import torch.nn as nn
import torch.nn.functional as F

class CompositeActivation(nn.Module):
    def __init__(self, activations=None):
        """
        Composite activation applying a sequence of activations.

        Parameters:
        - activations (list of nn.Module or None): List of activation modules to apply sequentially.
          If None, default sequence: SiLU -> GELU -> ReLU
        """
        super().__init__()
        if activations is None:
            self.activations = nn.ModuleList([
                nn.SiLU(),
                nn.GELU(),
                nn.ReLU()
            ])
        else:
            # Accept user-defined list of activation modules
            self.activations = nn.ModuleList(activations)

    def forward(self, x):
        for activation in self.activations:
            x = activation(x)
        return x

# # Example: create default composite activation
# composite_activation = CompositeActivation()
#
# # Forward example:
# # x = torch.randn(10, 20)
# # output = composite_activation(x)
