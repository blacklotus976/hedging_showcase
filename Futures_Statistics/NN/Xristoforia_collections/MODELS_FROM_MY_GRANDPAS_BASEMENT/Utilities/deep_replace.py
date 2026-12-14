from typing import Optional

import torch
from torch import nn

from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.HyperCore import \
    UniversalLinear


def replace_linear_with_universal(
    module: nn.Module,
    mode: str = 'global',
    global_mix_logits: Optional[nn.Parameter] = None,
    verbose: bool = False,
) -> None:
    """
    Recursively replace all nn.Linear submodules with UniversalLinear.
    """
    for name, child in module.named_children():
        if isinstance(child, nn.Linear):
            # Capture original arguments
            in_feat = child.in_features
            out_feat = child.out_features
            has_bias = child.bias is not None
            # Retrieve device and dtype from the weight tensor
            device = child.weight.device
            dtype = child.weight.dtype

            new_layer = UniversalLinear(
                in_features=in_feat,
                out_features=out_feat,
                bias=has_bias,
                device=device,
                dtype=dtype,
                mode=mode,
                global_mix_logits=global_mix_logits,
            )
            # Copy the original weight and bias if they exist
            with torch.no_grad():
                # The linear layer inside UniversalLinear already has its own parameters.
                # We can optionally copy the original weights into the `linear` submodule.
                new_layer.linear.weight.copy_(child.weight)
                if has_bias and child.bias is not None:
                    new_layer.linear.bias.copy_(child.bias)

            setattr(module, name, new_layer)
            if verbose:
                print(f"Replaced {name} (Linear) -> UniversalLinear (mode={mode})")
        else:
            replace_linear_with_universal(child, mode, global_mix_logits, verbose)