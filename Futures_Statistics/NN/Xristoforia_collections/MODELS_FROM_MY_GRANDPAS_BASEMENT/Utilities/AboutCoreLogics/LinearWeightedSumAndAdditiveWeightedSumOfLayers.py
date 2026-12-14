import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Optional, Dict, Any, List, Union, Tuple

from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCoreLogics.DimProjector import DimProj
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.LR import LAYERS_REGISTRY

"""
   Linear Weighted Sum of Adapted and Surviving Experts (LWSAWSL)
   ==============================================================

   A learnable ensemble of neural network “experts”. Each expert
   receives the **same input** `x` and produces an output; then
   a softmax‑weighted sum of those outputs is returned.

   The class can build experts from:
     * an explicit `expert_dict`,
     * or a list of `expert_names` (looked up in a registry),
     * or both.

   ------
   Shape notation used throughout this docstring
   ------
   * B : batch size
   * C : number of channels / features (called “feature dimension”)
   * L : time / sequence length (e.g., input_chunk_length)
   * T : output time length (e.g., output_chunk_length)
   * H : hidden size of the central mixer stack
   * F : past covariate features
   * S : static covariate features

   ------
   Where LWSAWSL is used in the RKWixer / TSMixer flow
   ------

   The classical TSMixer forward path (simplified):

       x_in = (x_past, x_future, x_static)
       # 1. Transpose: (B, L, C+past_cov)  →  (B, C+past_cov, L)
       x = _time_to_feature(x)

       # 2. fc_hist: (B, num_features, in_len) → (B, num_features, out_len)
       x = self.fc_hist(x)

       # 3. Transpose back: (B, num_features, out_len) → (B, out_len, num_features)
       x = _time_to_feature(x)

       # 4. Feature mixing → (B, T, hidden_size)
       x = self.feature_mixing_hist(x)
       ...

       # 5. Conditional mixer blocks → (B, T, hidden_size)
       for mixing_layer in self.conditional_mixer:
           x = mixing_layer(x, x_static=x_static)

       # 6. fc_out: (B, T, hidden_size) → (B, T, target_dim)
       x = self.fc_out(x)

   So **LWSAWSL** serves as:
     * `fc_hist`  – a “time‑to‑time” expert ensemble that projects
                    the input time length `in_len` to the output
                    time length `out_len` for every feature.
     * `fc_out`   – a “feature‑to‑feature” expert ensemble that
                    projects the hidden representation to the
                    final target dimension.

   ------
   Input / output shapes in practice
   ------

   **fc_hist** receives:
       x shape = (B, num_features, in_len)
   Expected output shape (after adaptation):
       (B, num_features, out_len)
   `target_shape` must be set to:
       (num_features, out_len)
   where `num_features` = past_cov_dim + (n_targets if not overwritten).

   **fc_out** receives:
       x shape = (B, T, hidden_size)
   Expected output shape (after adaptation):
       (B, T, target_dim)
   `target_shape` must be set to:
       (T, target_dim)
   with `target_dim = output_dim * nr_params`.

   ------
   How the adaptation works (inside `_adapt_experts_shapes`)
   ------
   1. A **dummy input** is taken:
        * `sample_input` if provided – exactly mimics the real input layout.
        * else a generic `(1, in_features, hidden_size)` tensor.
   2. For each expert:
        * Try a forward pass on the dummy.
        * If it fails, try swapping the last two axes (transpose) –
          this rescues layers that expect a different channel/time layout
          (e.g., `Conv1d` expects (B, C, L) but got (B, L, C)).
          If that works, the expert is wrapped in a `TransposeExpert`
          adapter that automatically transposes the input before
          the expert and transposes back afterwards.
        * If both fail, the expert is dropped.
   3. The output shape (excluding batch) is recorded as `(seq_len, feat_dim)`.
   4. A **reference shape** is determined:
        * `ref_seq_len` = target_shape[0] or the first surviving expert’s seq length.
        * `ref_feat_dim` = target_shape[1] (must be provided).
   5. For each surviving expert:
        * If its seq_len doesn’t match `ref_seq_len` → dropped.
        * If its feat_dim already matches `ref_feat_dim` → kept as is.
        * Otherwise, it is **wrapped with `DimProj`**, a small module that
          runs the expert and then applies a Linear projection to the
          target feature dimension. The wrapped expert is tested again;
          if it now produces the correct shape it is kept, otherwise dropped.

   After adaptation, `self.experts` is replaced with the curated
   `nn.ModuleDict` of experts (possibly wrapped with transposer
   and/or DimProj). The learnable `parallel_weights` are re‑initialised
   to match the new number of experts.

   ------
   Run‑time forward
   ------
   Every expert receives the **same input** `x`.
   Their outputs are combined with a softmax‑weighted sum:

       p = softmax(self.parallel_weights)
       out = Σ ( p_i · expert_i(x) )

   Because all experts now output the same shape (ensured by
   the adaptation), the sum is well‑defined.

   ------
   Pros and Cons of using DimProj to rescue experts
   ------
   **Pros:**
     * Maximum diversity – experts that would otherwise be
       discarded (e.g., activations without output projection)
       can be kept, allowing the gating to learn which
       transformations are useful.
     * Fully automatic – no manual shape alignment required.
     * Can save potentially powerful experts (e.g., `Conv1d`,
       `Attention`) that have the wrong feature dimension.

   **Cons:**
     * Introduces extra parameters (the Linear projection).
     * The projected expert may behave differently than the
       original (e.g., a plain `ReLU` wrapped with a Linear
       projection becomes essentially a linear layer).
     * Excessive wrapping can lead to a bloated model where
       many experts are just projections of near‑identity
       transformations.
     * Gating might have a harder time differentiating between
       many similar projected experts.

   For the user: start with the full registry, let the adaptation
   do its magic, then analyse the gating weights after some
   training. If too many projected experts get negligible weight,
   consider pruning them manually.

   ------
   Example run analysis (from the provided logs)
   ------
   Configuration:
     in_len = 10, out_len = 1
     hidden_size = 32
     output_dim = 1, nr_params = 1 → target_dim = 1
     num_features = 10

   **fc_hist** (input (1,10,10), target_shape=(10,1)):
     - 27 experts initialised.
     - All 27 survived the forward test (none required transpose).
     - 10 experts already had the correct feature dimension (1):
         Linear, SwiGLU, Uncertainty, Complex, Mobius, GLU_Gate,
         MLP_Basic, ImputePath, MomentumMix, Bilinear.
     - 17 experts needed DimProj to project from feature dim 10 → 1:
         Identity, ReLU, GELU, Tanh, Sigmoid, LeakyReLU, ELU, SELU,
         Softplus, Softmax, Dropout, LayerNorm, BatchNorm1d, Conv1d,
         Conv1dTime, Attention, SpikingLeaky.
     - All 27 remained after adaptation.

   **fc_out** (input (1,1,32), target_shape=(1,1)):
     - 27 experts initialised.
     - BatchNorm1d failed even with transposed input (needs
       sequence length > 1) → removed.
     - Conv1d required transpose adapter (because it expects
       (B, C, L) with C=hidden_size, but input was (B, 1, 32)).
       Transpose rescued it.
     - 26 survived the forward test.
     - 10 experts already had feature dimension 1:
         Linear, SwiGLU, Uncertainty, Complex, Mobius, GLU_Gate,
         MLP_Basic, ImputePath, MomentumMix, CustomOut.
     - 16 experts needed DimProj to project from 32 → 1:
         Identity, ReLU, GELU, Tanh, Sigmoid, LeakyReLU, ELU,
         SELU, Softplus, Softmax, Dropout, LayerNorm, Conv1d
         (already transposed), Conv1dTime, Attention, SpikingLeaky.
     - 26 experts remained after adaptation.

   This demonstrates that the adaptation is both robust and
   effective at keeping a diverse set of experts, while correctly
   dropping those fundamentally incompatible with the input shape.
   """



class LWSAWSL(nn.Module):
    def __init__(
        self,
        in_features: int,
        out_features: int,
        hidden_size: int = None,
        expert_dict: Optional[Dict[str, nn.Module]] = None,
        expert_names: Optional[Union[List[Union[str, Dict[str, Any]]], str]] = None,
        registry: Optional[Dict[str, Any]] = None,
        debug_statements: bool = False,
        module_name: Optional[str] = None,
        target_shape: Optional[Tuple[Optional[int], int]] = None,   # (seq_len, feat_dim) ; seq_len=None means keep original
        sample_input: Optional[torch.Tensor] = None,  # <-- new
        **extra_cfg
    ):
        super().__init__()
        if registry is None:
            registry = LAYERS_REGISTRY

        self.in_features = in_features
        self.hidden_size = hidden_size or in_features
        self.target_seq_len = target_shape[0] if target_shape is not None else None
        self.target_feat_dim = target_shape[1] if target_shape is not None else None

        shared = {
            'in_features': in_features,
            'out_features': out_features,
            'hidden_size': self.hidden_size,
        }
        shared.update(extra_cfg)

        # Build experts (same as before)
        if expert_dict is not None:
            self.experts = nn.ModuleDict(expert_dict)
        else:
            if expert_names is None or expert_names == 'all':
                expert_names = list(registry.keys())
            elif isinstance(expert_names, str):
                expert_names = [expert_names]
            elif isinstance(expert_names, (list, tuple)):
                if 'all' in expert_names:
                    expanded = list(registry.keys())
                    for e in expert_names:
                        if isinstance(e, dict):
                            expanded.append(e)
                    expert_names = expanded
            built = {}
            for entry in expert_names:
                if isinstance(entry, str):
                    info = registry[entry]
                    try:
                        module = self._build_from_info(info, shared, entry)
                        built[entry] = module
                    except Exception as e:
                        print(f"Failed to build expert '{entry}': {e}")
                elif isinstance(entry, dict):
                    try:
                        name = entry.get('name', entry['module'].__name__)
                        module = self._build_from_dict(entry, shared, name)
                        built[name] = module
                    except Exception as e:
                        print(f"Failed to build custom expert '{name}': {e}")
                else:
                    raise ValueError(f"Invalid expert entry: {entry}")
            self.experts = nn.ModuleDict(built)
            if len(self.experts) == 0:
                raise ValueError("No valid experts were built. Check your expert_names and registry.")

        self.parallel_weights = nn.Parameter(torch.zeros(len(self.experts)))
        self.debug_statements = debug_statements
        self.label = f'LWSAWSL: {module_name}' if module_name else 'LWSAWSL'
        print(f"[LWSAWSL] Initialized {self.label} with {len(self.experts)} experts: {list(self.experts.keys())}")

        # Automatically adapt shapes using target_shape
        if target_shape is not None:
            self.sample_input = sample_input
            self._adapt_experts_shapes()

    def _get_dummy_input(self):
        """Create dummy input of shape (1, in_features, hidden_size)."""
        return torch.zeros(1, self.in_features, self.hidden_size)

    def _adapt_experts_shapes(self):
        dummy = self.sample_input if self.sample_input is not None else self._get_dummy_input()
        dummy = dummy.to(next(self.parameters()).device)
        # First, collect all experts that forward successfully
        valid = {}
        for name, expert in self.experts.items():
            print(f"\n[LWSAWSL] Testing expert '{name}'...")
            try:
                with torch.no_grad():
                    out = expert(dummy)
                shape = out.shape[1:]   # (seq_len, feat_dim)
                print(f"   output shape = {shape}")
                valid[name] = (expert, shape)
            except Exception as first_e:
                # Try transposing the input (swap last two dims)
                try:
                    with torch.no_grad():
                        out = expert(dummy.transpose(-1, -2))
                    shape = out.shape[1:]  # will be (feat_dim, seq_len) maybe swapped

                    # If we got something, wrap the expert with a transpose adapter
                    class TransposeExpert(nn.Module):
                        def __init__(self, expert):
                            super().__init__()
                            self.expert = expert

                        def forward(self, x):
                            return self.expert(x.transpose(-1, -2)).transpose(-1, -2)

                    wrapped = TransposeExpert(expert)
                    # Re‑compute output through the wrapped expert to get the correct shape
                    with torch.no_grad():
                        out = wrapped(dummy)
                    shape = out.shape[1:]
                    print(f"   🔄 Transposed input works. Wrapping with transpose adapter. Output shape = {shape}")
                    valid[name] = (wrapped, shape)
                except Exception as second_e:
                    print(f"   ❌ Forward failed even with transposed input: {second_e}. Removing.")
                    continue

        if not valid:
            raise RuntimeError("No expert survived the dummy forward test.")

        # Determine reference sequence length
        if self.target_seq_len is not None:
            ref_seq_len = self.target_seq_len
            print(f"\n[LWSAWSL] Using target_seq_len = {ref_seq_len} for {self.label}")
        else:
            # Use the first expert's sequence length as reference
            ref_seq_len = next(iter(valid.values()))[1][0]
            print(f"\n[LWSAWSL] Using reference seq_len from first expert: {ref_seq_len}")

        ref_feat_dim = self.target_feat_dim
        if ref_feat_dim is None:
            raise ValueError("target_feat_dim must be provided in target_shape")

        # Filter and adapt
        final_experts = {}
        for name, (expert, shape) in valid.items():
            # Enforce sequence length
            if shape[0] != ref_seq_len:
                print(f"   ❌ Sequence length mismatch: {shape[0]} != {ref_seq_len}. Removing '{name}'.")
                continue
            # Check feature dimension
            if shape[1] == ref_feat_dim:
                print(f"   ✅ Feature dim matches. Keeping '{name}'.")
                final_experts[name] = expert
                continue
            # Try DimProj
            print(f"   🔧 Feature dim mismatch: {shape[1]} -> {ref_feat_dim}. Applying DimProj.")
            try:
                dimproj = DimProj(expert, in_features=shape[1], out_features=ref_feat_dim)
                # Test wrapped expert
                with torch.no_grad():
                    out2 = dimproj(dummy)
                if out2.shape[1:] == (ref_seq_len, ref_feat_dim):
                    print(f"   ✅ DimProj successful. Wrapping '{name}'.")
                    final_experts[name] = dimproj
                else:
                    print(f"   ⚠️ DimProj produced shape {out2.shape[1:]}, expected ({ref_seq_len},{ref_feat_dim}). Removing.")
            except Exception as e:
                print(f"   ❌ DimProj failed: {e}. Removing.")

        self.experts = nn.ModuleDict(final_experts)
        self.parallel_weights = nn.Parameter(torch.zeros(len(self.experts)))
        print(f"\n[LWSAWSL] After adaptation, {len(self.experts)} experts remain: {list(self.experts.keys())}")

    # _build_from_info and _build_from_dict are unchanged (copy from your code)
    def _build_from_info(self, info, shared, name):

        cls = info['class']
        params_template = info.get('params', {})
        resolved = {}
        for k, v in params_template.items():
            if isinstance(v, str) and v.startswith('__'):
                cfg_key = v[2:]
                if cfg_key not in shared:
                    raise ValueError(f"Layer '{name}' requires config key '{cfg_key}' not provided.")
                resolved[k] = shared[cfg_key]
            else:
                resolved[k] = v
        module = cls(**resolved)
        if info.get('out_proj', False) and shared['out_features'] != shared['hidden_size']:
            module = nn.Sequential(module, nn.Linear(shared['hidden_size'], shared['out_features']))
        return module

    def _build_from_dict(self, entry, shared, name):
        module_cls = entry['module']
        nn_params = entry.get('nn_params', {})
        static_params = entry.get('static_params', {})
        out_proj = entry.get('out_proj', False)

        final_params = {}
        for pname, init_val in nn_params.items():
            if isinstance(init_val, str) and init_val.startswith('__'):
                cfg_key = init_val[2:]
                if cfg_key not in shared:
                    raise ValueError(f"Custom layer '{name}' references unknown config key '{cfg_key}'.")
                final_params[pname] = shared[cfg_key]
            else:
                final_params[pname] = init_val

        final_params.update(static_params)
        module = module_cls(**final_params)

        if out_proj and shared['out_features'] != shared['hidden_size']:
            module = nn.Sequential(module, nn.Linear(shared['hidden_size'], shared['out_features']))
        return module

    def forward(self, x):
        expert_outputs = [expert(x) for expert in self.experts.values()]
        expert_outputs = []
        for i, (name, expert) in enumerate(self.experts.items()):
            out = expert(x)

            # ---- register backward hook ----
            def make_hook(expert_name):
                def hook(grad):
                    if torch.isnan(grad).any() or torch.isinf(grad).any():
                        raise RuntimeError(f"NaN/Inf in gradient of expert '{expert_name}' output")
                    return grad

                return hook

            if out.requires_grad:
                out.register_hook(make_hook(name))
            # ---------------------------------
            expert_outputs.append(out)
        p_weights = F.softmax(self.parallel_weights, dim=0)
        weighted_sum = sum(w * out for w, out in zip(p_weights, expert_outputs))

        if self.debug_statements:
            names = list(self.experts.keys())
            p_w_str = ", ".join([f"{name}: {p_weights[i].item():.4f}" for i, name in enumerate(names)])
            print(f"\n[DEBUG] {self.label}")
            print(f"  -> Linear Weighted Sum Weights: [{p_w_str}]")
            print("-" * 50)
            print(f"[LWSAWSL] {self.label} output shape: {weighted_sum.shape}")
        return weighted_sum

    def print_weights(self):
        p_weights = F.softmax(self.parallel_weights, dim=0)
        names = list(self.experts.keys())
        p_w_str = ", ".join([f"{name}: {p_weights[i].item():.4f}" for i, name in enumerate(names)])
        print(f"\n[DEBUG] {self.label}")
        print(f"  -> Linear Weighted Sum Weights: [{p_w_str}]")
        print("-" * 50)