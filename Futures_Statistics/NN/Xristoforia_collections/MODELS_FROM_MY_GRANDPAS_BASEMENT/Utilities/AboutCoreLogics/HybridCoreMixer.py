#NOTE DONT DELTE CAUSE I WIL LFORGET
# Here are the two future updates you asked me to track:
#
# Learnable optimizer hyperparameters – make learning rate, momentum, weight decay, etc. nn.Parameter so the model can meta‑learn its own best values (instead of fixed config).
#
# Stateful experts with persistent hidden state – allow recurrent experts (GRU, LSTM) to keep and reuse the hidden state across batches for streaming / autoregressive use, rather than discarding it.
#

#TIDE NEEDS STATAIC AND FUTURE COVARTIATES. CURRENTLY ITS STATIC
#FEDFORMER APPRAIOCH MUST CHANGE TO REAL FEDFORMER

####OCMMENT OLD WORKING METHIOD :'
# def _capture_expert_scaling_blueprint(self, name, expert, hidden, ff):
#     blueprint = {
#         'param_dims': {},  # param_name -> list of (dim_idx, [(kind, multiplier)])
#         'attr_map': []  # (module_path, attr_name, kind, old_value)
#     }
#
#     # ---------- parameters ----------
#     for pname, param in expert.named_parameters():
#         dims = []
#         for dim_idx, sz in enumerate(param.shape):
#             info = []
#             # record MULTIPLIER if sz is a multiple of hidden (and >0)
#             if hidden > 0 and sz % hidden == 0 and sz // hidden > 0:
#                 info.append(('hidden', sz // hidden))
#             # also for ff, but only if ff != hidden (avoid double counting)
#             if ff > 0 and ff != hidden and sz % ff == 0 and sz // ff > 0:
#                 info.append(('ff', sz // ff))
#             if info:
#                 dims.append((dim_idx, info))
#         if dims:
#             blueprint['param_dims'][pname] = dims
#
#     # ---------- attributes ----------
#     # 2. Generic attribute detection
#     for path, module in expert.named_modules():
#         # Scan all plain integer attributes (skip dunder/methods/parameters/buffers)
#         for attr, val in module.__dict__.items():
#             if attr.startswith('_'):
#                 continue
#             if isinstance(val, int):
#                 if val == hidden:
#                     blueprint['attr_map'].append((path, attr, 'hidden'))
#                 elif val == ff and ff != hidden:
#                     blueprint['attr_map'].append((path, attr, 'ff'))
#
#         # Normalized_shape (tuple/list) – keep existing handling
#         if hasattr(module, 'normalized_shape'):
#             ns = module.normalized_shape
#             if isinstance(ns, (tuple, list)):
#                 for idx, d in enumerate(ns):
#                     if d == hidden:
#                         blueprint['attr_map'].append((path, 'normalized_shape', 'hidden', idx))
#                     elif d == ff:
#                         blueprint['attr_map'].append((path, 'normalized_shape', 'ff', idx))
#
#         # normalized_shape (tuple/list)
#         if hasattr(module, 'normalized_shape'):
#             ns = module.normalized_shape
#             if isinstance(ns, (tuple, list)):
#                 for idx, d in enumerate(ns):
#                     if d == hidden:
#                         blueprint['attr_map'].append((path, 'normalized_shape', 'hidden', idx))
#                     elif d == ff:
#                         blueprint['attr_map'].append((path, 'normalized_shape', 'ff', idx))
#
#     self._expert_scaling_blueprints[name] = blueprint
# I’ll keep them in mind. Now let’s go back to making the HybridCoreMixer expert list fully dynamic.
import math
import torch
import torch.nn as nn
import torch.nn.functional as F
from copy import deepcopy
from typing import Optional, List, Tuple, Dict
from darts.models.forecasting.tsmixer_model import _ConditionalMixerLayer


from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.ACR import ARCHITECTURAL_CORES_REGISTRY
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCoreLogics import HybridCoreDataClass
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.VariableTracer import \
    TracerInt
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.deep_replace import \
    replace_linear_with_universal


def _deepcopy_modules_in_dict(d):
    copied = {}
    for k, v in d.items():
        if isinstance(v, nn.Module):
            copied[k] = deepcopy(v)
        elif isinstance(v, dict):
            copied[k] = _deepcopy_modules_in_dict(v)
        else:
            copied[k] = v
    return copied


def _resize_tensor_data(old_tensor, new_shape):
    """
    Create a new tensor of `new_shape`, copying the top‑left
    overlapping region (truncation) and zero elsewhere (padding).
    No fancy indexing – guaranteed to match target shape.
    """
    new_t = torch.zeros(new_shape, dtype=old_tensor.dtype, device=old_tensor.device)
    # Determine the overlapping sizes for each dimension
    slices = []
    for old_sz, new_sz in zip(old_tensor.shape, new_shape):
        keep = min(old_sz, new_sz)
        slices.append(slice(0, keep))
    # Copy the common part
    new_t[tuple(slices)] = old_tensor[tuple(slices)]
    return new_t

def resize_expert_inplace(expert, new_hidden_size, new_ff_size=None,
                          old_hidden_size=None, old_ff_size=None,
                          registry_info=None):
    """
    Resize an expert module IN‑PLACE to new hidden/ff sizes.
    Works for any expert registered in ARCHITECTURAL_CORES_REGISTRY.

    - expert: the nn.Module to resize (must already be on the correct device)
    - new_hidden_size: target hidden size
    - new_ff_size: target feed‑forward size (if None, scaled proportionally)
    - old_hidden_size, old_ff_size: if not given, they are inferred from the expert's
      current parameters (e.g., first Linear layer out_features).
    - registry_info: optional dict with 'stateful', 'use_x_static' for this expert.
    """
    # 1. Determine current sizes if not provided
    if old_hidden_size is None:
        # Heuristic: find a parameter whose first dimension matches hidden size.
        # For GRU: weight_ih_l0 shape is (hidden_size*4, input_size) → hidden_size*4
        # For linear layers: weight shape (out_features, in_features) → out_features
        for p_name, p in expert.named_parameters():
            if p.dim() >= 2:
                # RNN specific
                if 'weight_ih_l' in p_name:
                    old_hidden_size = p.shape[0] // 4
                    break
                elif 'weight_hh_l' in p_name:
                    old_hidden_size = p.shape[0] // 4
                    break
                # Linear layer (out_features)
                elif 'weight' in p_name and p.dim() == 2:
                    old_hidden_size = p.shape[0]
                    break
        if old_hidden_size is None:
            raise RuntimeError("Could not infer old hidden size, please provide it explicitly.")
    if old_ff_size is None and new_ff_size is not None:
        # similar detection (e.g., second linear layer in a feed‑forward block)
        old_ff_size = old_hidden_size  # fallback

    if new_ff_size is None:
        scale = new_hidden_size / old_hidden_size
        new_ff_size = max(8, int(old_ff_size * scale))

    # 2. Build a temporary reference expert with the new sizes
    #    (we only need it to know the target shapes, so we put it on the same device and delete after)
    ref_device = next(expert.parameters()).device
    # To build the reference, we need the same registry entry.
    # We can look it up from the existing local registry or reconstruct it.
    # But since we have the expert object, we can get its name from self.experts keys.
    # This function should be used inside the HybridCoreMixer class, so we'll pass name and config.
    # For brevity, I'll assume we already have the entry dict (name -> info).
    # We'll implement it as a method of HybridCoreMixer later.

    # For now, let's continue with the manual shape adjustment.

    # 3. Resize every parameter in the original expert
    #    We need a mapping between current parameter names and target shapes.
    #    The target shapes are inferred from the new hidden/ff sizes and the architecture.
    #    This is the tricky part – we must know how each parameter scales.
    #    A robust way is to actually instantiate a tiny reference module using _make_entry,
    #    then iterate over its state_dict to get the target shapes.
    #    We'll do that inside a method of HybridCoreMixer.


class HybridCoreMixer(nn.Module):
    def __init__(self, input_dim, future_cov_dim, static_cov_dim, hidden_size,
                 num_blocks, prediction_length, nr_params,
                 config: HybridCoreDataClass = None,
                 debug_statements=False,
                 _deep_replace_config=None,
                 **kwargs):
        super().__init__()
        if config is None:
            config = HybridCoreDataClass()
        self.config = config
        self.debug_statements = debug_statements
        mode = config.mode
        self._varying = mode.endswith("varying")

        self._expert_fractions: Dict[str, float] = {}
        self._remove_cores = set()
        self._total_hidden = hidden_size
        self._original_ff = kwargs.get('ff_size', 256)
        self._deep_replace_config = _deep_replace_config

        # ---- 1. Parse fractions for split unequal ----
        if mode in ("split unequal", "split unequal varying"):
            default_frac = self._handle_unequal(config.fractions)
        else:
            default_frac = None

        # ---- 2. Expert list ----
        expert_list = config.expert_list
        if expert_list is None or expert_list == 'all':
            expert_list = list(ARCHITECTURAL_CORES_REGISTRY.keys())
            if 'NeuralODE' in expert_list:
                expert_list.remove('NeuralODE')
            if 'FOURIER_ATTN' in expert_list:
                expert_list.remove('FOURIER_ATTN')
            if 'xLSTM' in expert_list:
                expert_list.remove('xLSTM')

        final_expert_names = []
        for entry in expert_list:
            name = entry if isinstance(entry, str) else entry.get('name', '')
            if name in self._remove_cores:
                continue
            if mode.startswith("split unequal") and name not in self._expert_fractions:
                continue
            final_expert_names.append(name)

        print(f"[DEBUG] final_expert_names: {final_expert_names}, len={len(final_expert_names)}")
        # ---- 3. Compute default mixer size ----
        if mode == "original":
            default_hidden = hidden_size
            default_ff = self._original_ff
        else:
            if mode.startswith("split even"):
                n_cores = len(final_expert_names)
                def_frac = 1.0 / (n_cores + 1)
            else:  # split unequal
                if default_frac is None:
                    assigned = sum(self._expert_fractions.values())
                    def_frac = self._expert_fractions.get("Default", 1.0 - assigned)
                else:
                    def_frac = default_frac
            default_hidden = max(8, int(hidden_size * def_frac))
            default_ff = max(8, int(self._original_ff * def_frac))
        self._default_hidden = default_hidden
        self._default_ff = default_ff

        # ---- 4. Build default mixer ----
        self.cfg = {
            'input_dim': input_dim,
            'future_cov_dim': future_cov_dim,
            'static_cov_dim': static_cov_dim,
            'hidden_size': default_hidden,
            'num_blocks': num_blocks,
            'prediction_length': prediction_length,
            'ff_size': default_ff,
            'activation': kwargs.get('activation', 'ReLU'),
            'dropout': kwargs.get('dropout', 0.1),
            'norm_type': kwargs.get('norm_type', 'LayerNorm'),
            'normalize_before': kwargs.get('normalize_before', False),
            'nr_params': kwargs.get('nr_params', 1),
        }
        self.mixer_kwargs = kwargs
        input_dim_block = default_hidden * (1 + int(future_cov_dim > 0))
        mixer_layers = nn.ModuleList()
        for _ in range(num_blocks):
            layer = _ConditionalMixerLayer(
                input_dim=input_dim_block,
                output_dim=default_hidden,
                sequence_length=prediction_length,
                static_cov_dim=static_cov_dim,
                **kwargs,
            )
            mixer_layers.append(layer)
            input_dim_block = default_hidden
        self.default_mixer = mixer_layers
        self.input_proj = nn.Linear(hidden_size * (1 + int(future_cov_dim > 0)), default_hidden)

        # ---- 5. Build experts (populate _built_sizes) ----
        self._local_registry = {}
        self.experts = nn.ModuleDict()
        self._core_names = final_expert_names
        self._built_sizes: Dict[str, int] = {}
        self._built_ffs: Dict[str, int] = {}
        self._expert_scaling_blueprints: Dict[str, dict] = {}
        self._prev_desired_sizes: Dict[str, float] = {}
        self._rebuild_cooldown = 0
        self._rebuild_patience = 1
        self._size_stability_counter: Dict[str, int] = {}

        total_core_budget = hidden_size - default_hidden
        self._total_budget = total_core_budget
        if 'varying' in mode:
            self.allowed_hidden = torch.arange(4, self._total_budget + 1, 4)
            self._total_ff_budget = max(0, self._original_ff - self._default_ff)
            self.allowed_ff = torch.arange(2, self._total_ff_budget + 1, 2)

            # Logits for each expert over these allowed sizes (num_experts, num_options)
            self.hidden_cat_logits = nn.Parameter(torch.zeros(len(self._core_names), len(self.allowed_hidden)))
            self.ff_cat_logits = nn.Parameter(torch.zeros(len(self._core_names), len(self.allowed_ff)))


        for idx, name in enumerate(final_expert_names):
            if mode == "original":
                h = hidden_size
                f = self._original_ff
            elif mode.startswith("split even"):
                n = len(final_expert_names)
                frac = 1.0 / (n + 1)
                h = max(4, int(hidden_size * frac))
                f = max(2, int(self._original_ff * frac))
            elif mode.startswith("split unequal"):
                frac = self._expert_fractions.get(name, 0.0)
                h = max(2, int(hidden_size * frac))
                f = max(2, int(self._original_ff * frac))
            else:  # varying
                # # if mode == "split even varying":
                # #     init_frac = 1.0 / (len(final_expert_names) + 1)
                # # else:  # split unequal varying
                # #     init_frac = self._expert_fractions.get(name, 0.0)
                # # h = max(2, int(total_core_budget * init_frac))
                # # f = max(2, int(self._original_ff * init_frac))
                # h = max(4, total_core_budget)  # allow at least 4 neurons
                # f = max(2, self._total_ff_budget)
                # For split even varying, start with equal sizes
                num_experts = len(final_expert_names)
                # Hidden
                base_h = total_core_budget // num_experts
                rem_h = total_core_budget - base_h * num_experts
                h = base_h + (1 if idx < rem_h else 0)
                h = max(4, h)  # ensure at least 4
                # FF
                base_f = self._total_ff_budget // num_experts
                rem_f = self._total_ff_budget - base_f * num_experts
                f = base_f + (1 if idx < rem_f else 0)
                f = max(2, f)

            entry = self._make_entry(name, h, f)
            _, core = self._build_expert(entry)
            self.experts[name] = core
            self._capture_expert_scaling_blueprint(name, core, h, f)
            self._built_sizes[name] = h
            self._built_ffs[name] = f
            self._size_stability_counter[name] = 0


        self.mix_gate = nn.Parameter(torch.zeros(len(self.experts) + 1))

        # ---- 6. Create projections (ONLY for needed modes, after experts are built) ----
        default_input_dim = hidden_size * (1 + int(future_cov_dim > 0))
        default_output_dim = default_hidden * (1 + int(future_cov_dim > 0))

        if mode == "original":
            self.down_proj = None
            self.up_proj = None
            self.expert_in_projs = None
            self.expert_out_projs = None

        elif mode == "split even":  # non‑varying
            self.down_proj = nn.Linear(default_input_dim, default_output_dim)
            self.up_proj = nn.Linear(default_hidden, hidden_size)
            self.expert_in_projs = None
            self.expert_out_projs = None

        elif mode == "split even varying":
            # Shared down/up for default mixer (fixed sizes)
            self.down_proj = nn.Linear(default_input_dim, default_output_dim)
            self.up_proj = nn.Linear(default_hidden, hidden_size)
            # Per‑expert projections (initialised with current hidden sizes)
            self.expert_in_projs = nn.ModuleDict()
            self.expert_out_projs = nn.ModuleDict()
            for name in final_expert_names:
                h = self._built_sizes[name]
                self.expert_in_projs[name] = nn.Linear(default_input_dim, h)
                self.expert_out_projs[name] = nn.Linear(h, hidden_size)

        elif mode == "split unequal":  # non‑varying
            self.down_proj = nn.Linear(default_input_dim, default_output_dim)
            self.up_proj = nn.Linear(default_hidden, hidden_size)
            self.expert_in_projs = nn.ModuleDict()
            self.expert_out_projs = nn.ModuleDict()
            for name in final_expert_names:
                h = self._built_sizes[name]
                self.expert_in_projs[name] = nn.Linear(default_input_dim, h)
                self.expert_out_projs[name] = nn.Linear(h, hidden_size)

        elif mode == "split unequal varying":
            raise NotImplementedError("split unequal varying mode is not yet implemented")

        else:
            raise ValueError(f"Unknown mode: {mode}")

        if debug_statements:
            print(f"[HybridCoreMixer] Initialized mode={mode}, cores={list(self.experts.keys())}")

        self._last_log_prob = None

    def _capture_expert_scaling_blueprint(self, name, expert, hidden, ff):
        blueprint = {'param_dims': {}, 'attr_map': []}

        # ---------- Build dummy expert (offsets to keep parity) ----------
        dummy_hidden = hidden * 3  # any odd multiplier, keeps parity
        dummy_ff = ff * 5 if ff != hidden else dummy_hidden + 1
        # Ensure they remain different
        if dummy_hidden == dummy_ff:
            dummy_ff += 2

        dummy_entry = self._make_entry(name, dummy_hidden, dummy_ff)
        _, dummy_expert = self._build_expert(dummy_entry)

        # ---------- 1. Parameter dimensions (diff) ----------
        real_params = dict(expert.named_parameters())
        dummy_params = dict(dummy_expert.named_parameters())

        for pname, real_param in real_params.items():
            if pname not in dummy_params:
                continue
            dummy_shape = dummy_params[pname].shape
            real_shape = real_param.shape

            dims = []
            for dim_idx, (rsz, dsz) in enumerate(zip(real_shape, dummy_shape)):
                if rsz == dsz:
                    continue
                info = []
                if hidden > 0 and rsz % hidden == 0 and dsz % dummy_hidden == 0:
                    mult = rsz // hidden
                    if mult * dummy_hidden == dsz:
                        info.append(('hidden', mult))
                if ff != hidden and ff > 0 and rsz % ff == 0 and dsz % dummy_ff == 0:
                    mult = rsz // ff
                    if mult * dummy_ff == dsz:
                        info.append(('ff', mult))
                if info:
                    dims.append((dim_idx, info))
            if dims:
                blueprint['param_dims'][pname] = dims

        # ---------- 2. Attributes (scalar & tuple/list) – diff-based ----------
        for path, real_mod in expert.named_modules():
            dummy_mod = dummy_expert.get_submodule(path) if path else dummy_expert

            # --- Scalar attributes ---
            for attr, real_val in real_mod.__dict__.items():
                if attr.startswith('_'):
                    continue
                if not isinstance(real_val, int):
                    continue
                dummy_val = getattr(dummy_mod, attr, None)
                if not isinstance(dummy_val, int) or real_val == dummy_val:
                    continue

                kind = None
                mult = 1
                # check hidden dependency
                if hidden > 0 and real_val % hidden == 0 and dummy_val % dummy_hidden == 0:
                    m = real_val // hidden
                    if m * dummy_hidden == dummy_val:
                        kind = 'hidden'
                        mult = m
                # check ff dependency (only if not already hidden and ff differs)
                if kind is None and ff != hidden and ff > 0 and real_val % ff == 0 and dummy_val % dummy_ff == 0:
                    m = real_val // ff
                    if m * dummy_ff == dummy_val:
                        kind = 'ff'
                        mult = m
                if kind is not None:
                    blueprint['attr_map'].append((path, attr, kind, mult))

            # --- Tuple/list attributes ---
            # --- Tuple/list attributes (safe scan) ---
            # --- Scalar attributes (safe getattr) ---
            # --- Tuple/list attributes (safe getattr) ---
            for attr in dir(real_mod):
                if attr.startswith('_'):
                    continue
                try:
                    real_val = getattr(real_mod, attr)
                except Exception:
                    continue
                if not isinstance(real_val, (tuple, list)):
                    continue
                try:
                    dummy_val = getattr(dummy_mod, attr)
                except Exception:
                    continue
                if not isinstance(dummy_val, (tuple, list)) or len(real_val) != len(dummy_val):
                    continue
                for idx, (r, d) in enumerate(zip(real_val, dummy_val)):
                    if not isinstance(r, int) or not isinstance(d, int) or r == d:
                        continue
                    kind = None
                    mult = 1
                    if hidden > 0 and r % hidden == 0 and d % dummy_hidden == 0 and (r // hidden) * dummy_hidden == d:
                        kind = 'hidden'
                        mult = r // hidden
                    if kind is None and ff != hidden and ff > 0 and r % ff == 0 and d % dummy_ff == 0 and (
                            r // ff) * dummy_ff == d:
                        kind = 'ff'
                        mult = r // ff
                    if kind is not None:
                        blueprint['attr_map'].append((path, attr, kind, idx, mult))

        # Clean up dummy expert
        del dummy_expert
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

        self._expert_scaling_blueprints[name] = blueprint


    def _make_entry(self, name, hidden_size, ff_size):
        info = ARCHITECTURAL_CORES_REGISTRY[name]
        params = dict(info['params'])
        for k, v in params.items():
            if isinstance(v, str):
                if v == 'hidden_size':
                    params[k] = hidden_size
                elif v == 'ff_size':
                    params[k] = ff_size
                elif v == 'input_size':
                    params[k] = hidden_size
                elif v in self.cfg:
                    params[k] = self.cfg[v]
        if name in ['GRU', 'LSTM']:
            print(
                f"[DEBUG] {name} resolved: input_size={params.get('input_size')}, hidden_size={params.get('hidden_size')}")
        return {'class': info['class'], 'params': params, 'name': name}



    def _inv_sigmoid(self, x):
        x = max(min(x, 0.9999), 0.0001)
        return math.log(x / (1 - x))

    def _handle_unequal(self, fractions):
        """Returns the fraction for the default mixer."""
        if fractions is None:
            raise ValueError("Unequal mode requires fractions dict")
        assigned = sum(v for k, v in fractions.items() if k != "Default")
        default_frac = fractions.get("Default", 1.0 - assigned)
        for name, frac in fractions.items():
            if frac == 0:
                self._remove_cores.add(name)
            elif name != "Default":
                self._expert_fractions[name] = frac
        if "Default" not in fractions and self.config.mode.startswith("split unequal"):
            raise ValueError(
                "For split unequal mode, you must include 'Default' in fractions dict. Set to 0 if you don't want it.")

        return default_frac  # FIX: return default fraction

    def forward(self, x, x_static=None):
        # print(f'mode is {self.config.mode}')
        # print(f'varying is set to {self._varying}')
        if self.config.mode == "original":
            # ----- Original mode: exactly as before -----
            out_default = x
            for layer in self.default_mixer:
                out_default = layer(out_default, x_static=x_static)
            x_expert = self.input_proj(x)
            if self._varying:
                self._cached_x_proj = x_expert.detach()
            # Experts
            expert_outputs = []
            for idx, (name, expert) in enumerate(self.experts.items()):
                out = self._dispatch_forward(expert, x_expert, x_static=x_static)
                expert_outputs.append(out)
            # Weighted sum
            weights = F.softmax(self.mix_gate, dim=0)
            all_outputs = [out_default] + expert_outputs
            return sum(w * o for w, o in zip(weights, all_outputs))


        elif self.config.mode.startswith("split even") and self.config.mode == "split even" and not self._varying:
            # Split even (and even varying – but varying handled elsewhere)
            x_default = self.down_proj(x)
            x_expert = self.input_proj(x)
            if self._varying:
                self._cached_x_proj = x_expert.detach()
            # Default mixer
            out_default = x_default
            for layer in self.default_mixer:
                out_default = layer(out_default, x_static=x_static)
            # Experts (all same hidden size)
            expert_outputs = []
            for idx, (name, expert) in enumerate(self.experts.items()):
                out = self._dispatch_forward(expert, x_expert, x_static=x_static)
                if self._varying and self._total_budget > 0:
                    frac = torch.sigmoid(self._core_logits[idx])
                    desired = max(4, min(self._total_budget, int(frac * self._total_budget)))
                    actual = out.size(-1)
                    if actual != desired:
                        idx_range = torch.arange(actual, device=out.device).float()
                        mask = torch.sigmoid(10.0 * (desired - idx_range))
                        out = out * mask
                expert_outputs.append(out)
            weights = F.softmax(self.mix_gate, dim=0)
            all_outputs = [out_default] + expert_outputs
            final_out = sum(w * o for w, o in zip(weights, all_outputs))
            final_out = self.up_proj(final_out)
            return final_out

        elif self.config.mode.startswith("split unequal") and not self._varying:
            # Split unequal (non‑varying)
            # Default mixer path
            x_default = self.down_proj(x)
            out_default = x_default
            for layer in self.default_mixer:
                out_default = layer(out_default, x_static=x_static)
            out_default = self.up_proj(out_default)  # to final hidden_size

            # Expert paths (each with its own input/output projections)
            expert_outputs = []
            for name, expert in self.experts.items():
                x_in = self.expert_in_projs[name](x)
                out = self._dispatch_forward(expert, x_in, x_static=x_static)
                out = self.expert_out_projs[name](out)
                expert_outputs.append(out)

            weights = F.softmax(self.mix_gate, dim=0)
            all_outputs = [out_default] + expert_outputs
            return sum(w * o for w, o in zip(weights, all_outputs))

            # ----- Varying modes (split even varying and split unequal varying) -----


        elif self.config.mode.endswith("varying"):

            if not self._varying:
                raise RuntimeError("Mode ends with 'varying' but _varying is False")

            # Default mixer path (fixed size)

            x_default = self.down_proj(x)

            out_default = x_default

            for layer in self.default_mixer:
                out_default = layer(out_default, x_static=x_static)

            out_default = self.up_proj(out_default)

            # Experts are already physically resized at epoch start.

            # No masking – just use them as is.

            expert_outputs = []

            for name, expert in self.experts.items():
                # Input projection to current hidden size

                x_in = self.expert_in_projs[name](x)

                out = self._dispatch_forward(expert, x_in, x_static=x_static)

                # Output projection back to total hidden size

                out = self.expert_out_projs[name](out)

                expert_outputs.append(out)

            weights = F.softmax(self.mix_gate, dim=0)

            all_outputs = [out_default] + expert_outputs

            return sum(w * o for w, o in zip(weights, all_outputs))

        else:
            # Other modes (varying, etc.) – not yet implemented
            raise NotImplementedError(f"Mode {self.config.mode} not implemented in forward.")

        # # ----- Split modes (even, unequal, varying) -----
        # # Down‑project for default mixer
        # x_default = self.down_proj(x)
        # x_expert = self.input_proj(x)
        #
        # if self._varying:
        #     self._cached_x_proj = x_expert.detach()
        #
        # # Default mixer
        # out_default = x_default
        # for layer in self.default_mixer:
        #     out_default = layer(out_default, x_static=x_static)
        #
        # # Experts
        # expert_outputs = []
        # for idx, (name, expert) in enumerate(self.experts.items()):
        #     out = self._dispatch_forward(expert, x_expert, x_static=x_static)
        #     if self._varying and self._total_budget > 0:
        #         frac = torch.sigmoid(self._core_size_logits[idx])
        #         desired = max(4, min(self._total_budget, int(frac * self._total_budget)))
        #         actual = out.size(-1)
        #         if actual != desired:
        #             idx_range = torch.arange(actual, device=out.device).float()
        #             mask = torch.sigmoid(10.0 * (desired - idx_range))
        #             out = out * mask
        #     expert_outputs.append(out)
        #
        # # Weighted sum
        # weights = F.softmax(self.mix_gate, dim=0)
        # all_outputs = [out_default] + expert_outputs
        # final_out = sum(w * o for w, o in zip(weights, all_outputs))
        #
        # # Up‑project to original hidden size
        # final_out = self.up_proj(final_out)
        # return final_out

    def _compute_allocation(self, probs, budget, min_size=0, multiple=2):
        """Return list of sizes (multiples of `multiple`) summing exactly to `budget`."""
        n = len(probs)
        # initial round down
        # sizes = [max(0, int(r.item() // multiple) * multiple) for r in (probs * budget)]
        # total = sum(sizes)
        # remaining = budget - total
        # # distribute remaining units to experts with largest fractional parts
        # fractions = [(r.item() / multiple) % 1 for r in (probs * budget)]
        # order = sorted(range(n), key=lambda i: fractions[i], reverse=True)
        # for i in range(remaining // multiple):
        #     sizes[order[i % n]] += multiple
        # # clip to zero
        # sizes = [max(min_size, s) for s in sizes]
        # # safety: ensure sum doesn't exceed budget (can happen if min_size > 0)
        # while sum(sizes) > budget:
        #     sizes[-1] = max(0, sizes[-1] - multiple)
        sizes = [max(min_size, int(r.item() // multiple) * multiple) for r in (probs * budget)]
        return sizes

    def get_desired_sizes(self):
        if not self._varying:
            return [self._built_sizes[name] for name in self._core_names], [self._built_ffs[name] for name in
                                                                            self._core_names]

        hidden_probs = F.softmax(self._core_logits, dim=0)
        ff_probs = F.softmax(self._ff_logits, dim=0)

        hidden_sizes = self._compute_allocation(hidden_probs, self._total_budget, min_size=4, multiple=4)
        ff_sizes = self._compute_allocation(ff_probs, self._total_ff_budget, min_size=2, multiple=2)

        self._desired_hidden_sizes = hidden_sizes
        self._desired_ff_sizes = ff_sizes

        return hidden_sizes, ff_sizes  # now returns tuple

    def sample_sizes(self):
        # Sample hidden sizes
        dist_h = torch.distributions.Categorical(logits=self.hidden_cat_logits)
        idx_h = dist_h.sample()
        raw_h = self.allowed_hidden[idx_h].float()
        # Normalise to total budget
        raw_h = raw_h * (self._total_budget / raw_h.sum())
        # Round to multiples of 4
        raw_h = (raw_h / 4).round() * 4
        # Clamp to valid range
        raw_h = torch.clamp(raw_h, min=4, max=self._total_budget)
        total = raw_h.sum().round().int().item()
        diff = self._total_budget - total
        if diff != 0:
            # Adjust the first expert, but avoid going below min
            raw_h[0] += diff
            raw_h = torch.clamp(raw_h, min=4, max=self._total_budget)  # final safeguard
        sampled_h = raw_h.to(torch.int)

        # Sample FF sizes
        dist_f = torch.distributions.Categorical(logits=self.ff_cat_logits)
        idx_f = dist_f.sample()
        raw_f = self.allowed_ff[idx_f].float()
        raw_f = raw_f * (self._total_ff_budget / raw_f.sum())
        raw_f = (raw_f / 2).round() * 2
        raw_f = torch.clamp(raw_f, min=2, max=self._total_ff_budget)
        total_f = raw_f.sum().round().int().item()
        diff_f = self._total_ff_budget - total_f
        if diff_f != 0:
            raw_f[0] += diff_f
            raw_f = torch.clamp(raw_f, min=2, max=self._total_ff_budget)
        sampled_f = raw_f.to(torch.int)

        log_prob_h = dist_h.log_prob(idx_h).sum()
        log_prob_f = dist_f.log_prob(idx_f).sum()
        return sampled_h, sampled_f, log_prob_h + log_prob_f

    def maybe_rebuild_cores(self, epoch, rebuild_patience=1, rebuild_cooldown=0, min_change=2):
        # if not self._varying:
        #     return False
        # if self._rebuild_cooldown > 0:
        #     self._rebuild_cooldown -= 1
        #     return False
        #
        # desired_hidden, desired_ff = self.get_desired_sizes()
        # print(f"\n[Epoch {epoch:3d}] Hidden budget: {self._total_budget:4d} | FF budget: {self._total_ff_budget:4d}")
        # print("  Expert       Hidden   FF")
        # print("  ----------   ------   ---")
        # for name, h, f in zip(self._core_names, desired_hidden, desired_ff):
        #     print(f"  {name:10s}   {h:4d}     {f:4d}")
        # print(f"  Sum hidden: {sum(desired_hidden):4d} | Sum FF: {sum(desired_ff):4d}\n")
        #
        #
        # to_resize = {}
        # for idx, name in enumerate(self._core_names):
        #     new_h = desired_hidden[idx]
        #     new_f = desired_ff[idx]
        #     old_h = self._built_sizes.get(name, 0)
        #     old_f = self._built_ffs.get(name, 0)
        #     if (new_h != old_h or new_f != old_f) and (
        #             abs(new_h - old_h) >= min_change or abs(new_f - old_f) >= min_change):
        #         stability = self._size_stability_counter.get(name, 0) + 1
        #         self._size_stability_counter[name] = stability
        #         if stability >= rebuild_patience:
        #             to_resize[name] = (new_h, new_f)
        #             self._size_stability_counter[name] = 0
        # if to_resize:
        #     for name, (new_h, new_f) in to_resize.items():
        #         self._resize_core(name, new_h, new_f)
        #     self._rebuild_cooldown = rebuild_cooldown
        #     return True
        # return False
        if not self._varying:
            return False

        if epoch == 0:
            # Keep the initially built even sizes – do nothing
            self._last_log_prob = None
            return False

        new_h, new_f, log_prob = self.sample_sizes()
        self._last_log_prob = log_prob

        # --- PRINT ALLOCATION ---
        print(f"\n[Epoch {epoch:3d}] Hidden budget: {self._total_budget:4d} | FF budget: {self._total_ff_budget:4d}")
        print("  Expert       Hidden   FF")
        print("  ----------   ------   ---")
        for i, name in enumerate(self._core_names):
            h = new_h[i].item()
            f = new_f[i].item()
            print(f"  {name:10s}   {h:4d}     {f:4d}")
        print(f"  Sum hidden: {new_h.sum().item():4d} | Sum FF: {new_f.sum().item():4d}\n")
        # --- end print ---

        to_resize = {}
        for i, name in enumerate(self._core_names):
            h = new_h[i].item()
            f = new_f[i].item()
            if h != self._built_sizes[name] or f != self._built_ffs[name]:
                to_resize[name] = (h, f)
        for name, (h, f) in to_resize.items():
            self._resize_core(name, h, f)
        return True

    def _resize_core(self, name, new_hidden, new_ff):

        if new_hidden < 4 or new_ff < 2:
            # Keep old expert – just update bookkeeping to avoid repeated attempts
            self._built_sizes[name] = max(self._built_sizes.get(name, 0), 4)
            self._built_ffs[name] = max(self._built_ffs.get(name, 0), 2)
            return

        old_expert = self.experts[name]
        old_hidden = self._built_sizes[name]
        old_ff = self._built_ffs[name]

        # Compute new feed‑forward size
        if new_ff is None:
            scale_ff = new_hidden / old_hidden
            new_ff = max(8, int(old_ff * scale_ff))

        # ---- Build a brand‑new expert with the target sizes ----
        entry = self._make_entry(name, new_hidden, new_ff)
        _, new_expert = self._build_expert(entry)
        new_expert.to(next(old_expert.parameters()).device)

        # ---- Transfer all parameters (resized) from old to new ----
        old_state = old_expert.state_dict()
        new_state = new_expert.state_dict()
        for key in old_state:
            if key in new_state:
                new_state[key] = _resize_tensor_data(old_state[key], new_state[key].shape)
        new_expert.load_state_dict(new_state)

        # ---- Transfer dispatch metadata ----
        self._local_registry[new_expert] = self._local_registry.pop(old_expert)

        # ---- Replace the expert ----
        self.experts[name] = new_expert
        if hasattr(self, '_scale_optimizer'):
            self._scale_optimizer.update_expert_params(old_expert, new_expert)

        # ---- Resize the input/output projections (in‑place) ----
        default_input_dim = self._total_hidden * (1 + int(self.cfg.get('future_cov_dim', 0) > 0))

        # Collect the parameters whose optimizer state must be cleared
        proj_params = []

        if self.expert_in_projs is not None and name in self.expert_in_projs:
            in_proj = self.expert_in_projs[name]
            in_proj.weight.data = _resize_tensor_data(in_proj.weight.data, (new_hidden, default_input_dim))
            if in_proj.bias is not None:
                in_proj.bias.data = _resize_tensor_data(in_proj.bias.data, (new_hidden,))
            proj_params.extend([in_proj.weight, in_proj.bias] if in_proj.bias is not None else [in_proj.weight])

        if self.expert_out_projs is not None and name in self.expert_out_projs:
            out_proj = self.expert_out_projs[name]
            out_proj.weight.data = _resize_tensor_data(out_proj.weight.data, (self._total_hidden, new_hidden))
            proj_params.append(out_proj.weight)  # bias stays, no resize needed

        # Clear stale optimizer states for projections
        if proj_params and hasattr(self, '_scale_optimizer'):
            self._scale_optimizer.clear_param_state(proj_params)

        # After building new_expert and before replacing:
        if hasattr(self, '_deep_replace_config'):
             replace_linear_with_universal(
                new_expert,
                mode=self._deep_replace_config['mode'],
                global_mix_logits=self._deep_replace_config.get('global_logits'),
                verbose=False
            )


        # ---- Bookkeeping ----
        self._built_sizes[name] = new_hidden
        self._built_ffs[name] = new_ff

        # Clean up old expert
        del old_expert
        if torch.cuda.is_available():
            torch.cuda.empty_cache()



    # _build_expert, _dispatch_forward, print_activation... unchanged

    def _build_expert(self, entry, scale_fraction=None):
        # ----- Case 1: string (expert name from registry) -----
        if isinstance(entry, str):
            if entry not in ARCHITECTURAL_CORES_REGISTRY:
                raise ValueError(f"Unknown expert string '{entry}'")
            info = ARCHITECTURAL_CORES_REGISTRY[entry]
            cls = info['class']
            params_template = info['params']
            resolved_params = {}
            for k, v in params_template.items():
                if isinstance(v, str) and v in self.cfg:
                    resolved_params[k] = self.cfg[v]
                else:
                    resolved_params[k] = v
            if scale_fraction is not None and scale_fraction > 0:
                if 'hidden_size' in resolved_params:
                    resolved_params['hidden_size'] = max(8, int(resolved_params['hidden_size'] * scale_fraction))
                if 'ff_size' in resolved_params and isinstance(resolved_params['ff_size'], (int, float)):
                    resolved_params['ff_size'] = max(8, int(resolved_params['ff_size'] * scale_fraction))
            resolved_params = _deepcopy_modules_in_dict(resolved_params)
            expert = cls(**resolved_params)
            setattr(expert, '_no_activation_override', True)
            self._local_registry[expert] = {
                'stateful': info.get('stateful', False),
                'use_x_static': info.get('use_x_static', False)
            }
            return entry, expert

        # ----- Case 2: dict from _make_entry (contains 'class') -----
        if isinstance(entry, dict) and 'class' in entry:
            cls = entry['class']
            params = entry.get('params', {}).copy()
            if scale_fraction is not None and scale_fraction > 0:
                if 'hidden_size' in params:
                    params['hidden_size'] = max(8, int(params['hidden_size'] * scale_fraction))
                if 'ff_size' in params and isinstance(params['ff_size'], (int, float)):
                    params['ff_size'] = max(8, int(params['ff_size'] * scale_fraction))
            params = _deepcopy_modules_in_dict(params)
            expert = cls(**params)
            setattr(expert, '_no_activation_override', True)
            # Copy stateful/use_x_static from original registry info if available
            name = entry.get('name', cls.__name__)
            if name in ARCHITECTURAL_CORES_REGISTRY:
                info = ARCHITECTURAL_CORES_REGISTRY[name]
                self._local_registry[expert] = {
                    'stateful': info.get('stateful', False),
                    'use_x_static': info.get('use_x_static', False)
                }
            else:
                self._local_registry[expert] = {'stateful': False, 'use_x_static': False}
            return name, expert

        # ----- Case 3: dict with 'module' (user‑defined custom expert) -----
        if isinstance(entry, dict) and 'module' in entry:
            module_cls = entry['module']
            name = entry.get('name', module_cls.__name__)
            nn_params = entry.get('nn_params', {})
            static_params = entry.get('static_params', {})
            stateful = entry.get('stateful', False)
            use_x_static = entry.get('use_x_static', False)

            final_params = {}
            for pname, init_val in nn_params.items():
                if isinstance(init_val, str) and init_val.startswith('__'):
                    cfg_key = init_val[2:]
                    if cfg_key in self.cfg:
                        final_params[pname] = self.cfg[cfg_key]
                    else:
                        raise ValueError(f"Placeholder '{init_val}' refers to unknown cfg key '{cfg_key}'")
                elif isinstance(init_val, (int, float, bool, str)):
                    final_params[pname] = init_val
                else:
                    param_name = f"custom_{name}_{pname}"
                    setattr(self, param_name, nn.Parameter(torch.tensor(init_val, dtype=torch.float32)))
                    final_params[pname] = getattr(self, param_name)

            final_params.update(static_params)

            if scale_fraction is not None and scale_fraction > 0:
                if 'hidden_size' in final_params and isinstance(final_params['hidden_size'], (int, float)):
                    final_params['hidden_size'] = max(8, int(final_params['hidden_size'] * scale_fraction))
                if 'ff_size' in final_params and isinstance(final_params['ff_size'], (int, float)):
                    final_params['ff_size'] = max(8, int(final_params['ff_size'] * scale_fraction))

            final_params = _deepcopy_modules_in_dict(final_params)
            expert = module_cls(**final_params)
            setattr(expert, '_no_activation_override', True)

            self._local_registry[expert] = {
                'stateful': stateful,
                'use_x_static': use_x_static
            }
            return name, expert

        # ----- Fallback: print the problematic entry and raise -----
        print(f"[ERROR] _build_expert received unexpected entry type: {type(entry)}")
        print(f"Entry content: {entry}")
        raise ValueError(f"Invalid expert description: {entry}")



    def _dispatch_forward(self, expert, x, x_static=None):
        meta = self._local_registry.get(expert, {})
        if meta.get('stateful'):
            if meta.get('use_x_static'):
                out, _ = expert(x, x_static)
            else:
                out, _ = expert(x)
        else:
            if meta.get('use_x_static'):
                out = expert(x, x_static)
            else:
                out = expert(x)
        return out

    def print_activation_and_gate_weights(self):
        """Print gate weights and per‑expert activation parameters after training."""
        # 1. Gate weights
        gate_weights = F.softmax(self.mix_gate, dim=0).detach().cpu()
        names = ['Default'] + list(self.experts.keys())
        print("\n========== HYBRID MIXER GATE WEIGHTS ==========")
        for name, w in zip(names, gate_weights):
            print(f"  {name:<20s}: {w.item():.4f}")
        print("=================================================\n")

        # 2. Per‑expert activation parameters
        print("========== EXPERT ACTIVATION PARAMETERS ==========")
        for name, expert in self.experts.items():
            activation = None

            # Try known paths
            # NBEATS / NHiTS
            if hasattr(expert, 'block') and hasattr(expert.block, 'activation'):
                activation = expert.block.activation
            # Transformer (expert.module.transformer.encoder/decoder layers)
            elif hasattr(expert, 'module') and hasattr(expert.module, 'transformer'):
                t = expert.module.transformer
                for layer in (t.encoder.layers + t.decoder.layers):
                    if hasattr(layer, 'activation'):
                        activation = layer.activation
                        break
            # PatchTST (expert.model.encoder.layers)
            elif hasattr(expert, 'model') and hasattr(expert.model, 'encoder'):
                for layer in expert.model.encoder.layers:
                    if hasattr(layer, 'activation'):
                        activation = layer.activation
                        break
            # TiDE (expert.module) – TiDE does not expose activation, skip
            # xLSTM (expert.model) – xLSTMTime has no single activation
            # Generic scan over all submodules
            else:
                for child in expert.modules():
                    if hasattr(child, 'activation') and isinstance(child.activation, nn.Module):
                        activation = child.activation
                        break

            # Print found activation and its parameters
            if activation is not None:
                print(f"Expert '{name}' – Activation: {type(activation).__name__}")
                params = list(activation.named_parameters())
                if params:
                    for pname, p in params:
                        print(f"   {pname}: {p.detach().cpu().numpy()}")
                else:
                    print("   (no learnable parameters)")
            else:
                print(f"Expert '{name}' – No activation found (or not an nn.Module)")
        print("=================================================\n")

