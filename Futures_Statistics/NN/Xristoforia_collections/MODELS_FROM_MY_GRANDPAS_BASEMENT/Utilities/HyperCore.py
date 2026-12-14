from typing import Optional

import torch
import torch.nn as nn
import torch.nn.functional as F
import math

from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCoreLogics.ReadyLayers.CliffordRotorComposition import \
    CliffordRotorComposition
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCoreLogics.ReadyLayers.GrassmannLinear import \
    GrassmannLinear
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCoreLogics.ReadyLayers.KoopmanLinear import \
    KoopmanLinear
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCoreLogics.ReadyLayers.LieMatrixExp import \
    LieExpLinear
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCoreLogics.ReadyLayers.StiefelLinear import \
    StiefelLinear
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCoreLogics.ReadyLayers.SymplecticLinear import \
    SymplecticLinear


class UniversalLinear(nn.Module):
    # Enabled experts by default.
    expert_names = ['polar', 'elliptic', 'hyperbolic', 'ode', 'clifrotcom',
                    'grassmann', 'koopman', 'lie', 'stiefel', 'sympletic']
    # Available but disabled by default (uncomment inside expert_names to enable):
    #   'rotsym', 'rotasym', 'lag', 'bool', 'rk6', 'cheby', 'poly',
    #   'kan', 'fourier', 'logexp', 'chaos', 'complex'

    def __init__(
        self,
        in_features: int,
        out_features: int,
        bias: bool = True,
        device=None,
        dtype=None,
        *,
        mode: str = 'global',           # 'global' or 'instance'
        global_mix_logits: Optional[torch.nn.Parameter] = None,
        chaos_dim: int = 8,
        fourier_extra: int = 32,
        filter_kernel_size: int = 5,
    ):
        super().__init__()
        self.in_features = in_features
        self.out_features = out_features
        self.mode = mode
        self.chaos_dim = chaos_dim
        # Toggle to enable per-parameter NaN/Inf sanity checks at forward time.
        self._debug = False

        # --- Inner plain linear: the only unconstrained matrix multiply. ---
        self.linear = nn.Linear(in_features, out_features, bias=bias,
                                device=device, dtype=dtype)

        # --- Geometric experts (structured classes) ---
        # `_geom_expert_names` = experts invoked as modules via getattr.
        # `_fallback_experts`  = experts that could not use their structured
        #                        class (dimension mismatch) and fell back to
        #                        nn.Linear.
        self._geom_expert_names = set()
        self._fallback_experts = set()

        # 1. Stiefel — works for any in/out.
        if 'stiefel' in self.expert_names:
            self.stiefel = StiefelLinear(in_features, out_features, bias=bias)
            self._geom_expert_names.add('stiefel')

        # 2. Grassmann — works for any in/out.
        if 'grassmann' in self.expert_names:
            self.grassmann = GrassmannLinear(in_features, out_features, bias=bias)
            self._geom_expert_names.add('grassmann')

        # 3. Symplectic — requires square and even dimensionality.
        if 'sympletic' in self.expert_names:
            if in_features == out_features and in_features % 2 == 0:
                self.sympletic = SymplecticLinear(in_features, bias=bias)
            else:
                self.sympletic = nn.Linear(in_features, out_features, bias=bias)
                self._fallback_experts.add('sympletic')
            self._geom_expert_names.add('sympletic')

        # 4. Clifford rotor composition — requires square.
        if 'clifrotcom' in self.expert_names:
            if in_features == out_features:
                self.clifrotcom = CliffordRotorComposition(in_features, bias=bias)
            else:
                self.clifrotcom = nn.Linear(in_features, out_features, bias=bias)
                self._fallback_experts.add('clifrotcom')
            self._geom_expert_names.add('clifrotcom')

        # 5. Koopman — works for any in/out.
        if 'koopman' in self.expert_names:
            self.koopman = KoopmanLinear(in_features, out_features, bias=bias)
            self._geom_expert_names.add('koopman')

        # 6. Lie exponential — requires square.
        if 'lie' in self.expert_names:
            if in_features == out_features:
                self.lie = LieExpLinear(in_features, bias=bias)
            else:
                self.lie = nn.Linear(in_features, out_features, bias=bias)
                self._fallback_experts.add('lie')
            self._geom_expert_names.add('lie')

        # --- Mixing gate over [linear] + expert_names ---
        num_experts = 1 + len(self.expert_names)
        if mode == 'global' and global_mix_logits is not None:
            assert global_mix_logits.numel() == num_experts, (
                f"global_mix_logits has {global_mix_logits.numel()} entries, "
                f"expected {num_experts}")
            self.mix_logits = global_mix_logits
        else:
            self.mix_logits = nn.Parameter(
                torch.zeros(num_experts, device=device, dtype=dtype))

        # --- Per-expert outer scale / bias ---
        # Skipped if the name was already declared manually (e.g. `complex_scale`).
        for name in self.expert_names:
            if not hasattr(self, f'{name}_scale'):
                self.register_parameter(
                    f'{name}_scale',
                    nn.Parameter(torch.ones(out_features, device=device, dtype=dtype)))
            if not hasattr(self, f'{name}_bias'):
                self.register_parameter(
                    f'{name}_bias',
                    nn.Parameter(torch.zeros(out_features, device=device, dtype=dtype)))

        # --- Fixed routing index (buffer, not trained) ---
        # Each output neuron j reads input feature route[j].
        route = torch.randint(0, in_features, (out_features,),
                              device=device, dtype=torch.long)
        self.register_buffer('route', route)

        # --- Expert-specific parameters ---
        # Allocated unconditionally. A parameter only participates in the
        # forward pass if its expert is listed in `expert_names`.
        self.poly_a = nn.Parameter(torch.ones(1))
        self.poly_n = nn.Parameter(torch.tensor(1.0))
        self.ell_radius = nn.Parameter(torch.tensor(1.0))
        self.ell_angle = nn.Parameter(torch.tensor(0.0))
        self.hyp_curvature = nn.Parameter(torch.tensor(1.0))
        self.ode_p = nn.Parameter(torch.zeros(in_features))

        n_pairs = (in_features + 1) // 2
        self.rot_sym_angles = nn.Parameter(torch.zeros(n_pairs))
        self.rot_asym_angles1 = nn.Parameter(torch.zeros(n_pairs))
        self.rot_asym_angles2 = nn.Parameter(torch.zeros(n_pairs))

        self.lag_kernel = nn.Parameter(torch.randn(filter_kernel_size) * 0.05)
        self.bool_alpha = nn.Parameter(torch.ones(in_features))
        self.bool_beta = nn.Parameter(torch.zeros(in_features))

        # complex_scale is manually declared here so the loop above skips it.
        self.complex_scale = nn.Parameter(torch.ones(out_features))
        self.complex_shift = nn.Parameter(torch.zeros(in_features // 2))

        self.logistic_r = nn.Parameter(torch.tensor(3.9))
        self.lorenz_s = nn.Parameter(torch.tensor(10.0))
        self.lorenz_rho = nn.Parameter(torch.tensor(28.0))
        self.lorenz_b = nn.Parameter(torch.tensor(8.0 / 3.0))

        try:
            from efficient_kan import KANLinear
            self.kan = KANLinear(in_features, out_features)
            self._kan_fallback = False
        except ImportError:
            self._kan_fallback = True
            self.kan_a = nn.Parameter(torch.randn(in_features) * 0.1)
            self.kan_b = nn.Parameter(torch.zeros(in_features))

        # Fourier frequencies are FIXED (buffer, not parameter).
        self.register_buffer(
            'fourier_W',
            torch.randn(in_features, fourier_extra // 2) * math.sqrt(2.0 / in_features))

        self.logexp_W = nn.Parameter(torch.randn(out_features, in_features) * 0.0)
        self.logexp_b = nn.Parameter(torch.zeros(out_features))
        self.rk6_coeff = nn.Parameter(torch.tensor(0.1))
        self.cheby_coeff = nn.Parameter(torch.tensor(0.1))

    # ------------------------------------------------------------------
    #  nn.Linear-compatible properties
    # ------------------------------------------------------------------
    @property
    def weight(self):
        return self.linear.weight

    @weight.setter
    def weight(self, value):
        self.linear.weight = value

    @property
    def bias(self):
        return self.linear.bias

    @bias.setter
    def bias(self, value):
        self.linear.bias = value

    # ------------------------------------------------------------------
    #  Helpers
    # ------------------------------------------------------------------
    def _expand(self, x):
        """Route input to out_features via fixed random index."""
        assert x.shape[1] == self.in_features, (
            f"UniversalLinear expected {self.in_features} features, "
            f"got {x.shape[1]}")
        return x[:, self.route]

    def _rotate_all_pairs(self, x, angles_even, angles_odd=None):
        """Out-of-place rotation of consecutive pairs (i, i+1)."""
        if angles_odd is None:
            angles_odd = angles_even
        if angles_even.dim() == 0:
            angles_even = angles_even.unsqueeze(0)
        if angles_odd.dim() == 0:
            angles_odd = angles_odd.unsqueeze(0)

        n = x.shape[1]
        n_pairs = n // 2
        if n_pairs == 0:
            return x

        even = x[:, 0: 2 * n_pairs: 2]
        odd = x[:, 1: 2 * n_pairs: 2]

        cos_even = torch.cos(angles_even).unsqueeze(0)
        sin_even = torch.sin(angles_even).unsqueeze(0)
        cos_odd = torch.cos(angles_odd).unsqueeze(0)
        sin_odd = torch.sin(angles_odd).unsqueeze(0)

        new_even = even * cos_even - odd * sin_odd
        new_odd = even * sin_even + odd * cos_odd

        interleaved = torch.stack([new_even, new_odd], dim=2).reshape(x.shape[0], 2 * n_pairs)
        if n % 2 == 1:
            interleaved = torch.cat([interleaved, x[:, -1:]], dim=1)
        return interleaved

    # ------------------------------------------------------------------
    #  Expert forward hooks (invoked only when name ∈ expert_names)
    # ------------------------------------------------------------------
    def _poly_forward(self, x):
        xr = self._expand(x)
        n = torch.clamp(self.poly_n, 0.5, 5.0)
        sign = torch.sign(xr).detach()
        out = self.poly_scale * (self.poly_a * sign * torch.pow(torch.abs(xr) + 1e-8, n)) + self.poly_bias
        return out

    def _polar_forward(self, x):
        norm = torch.norm(x, dim=-1, keepdim=True).clamp(min=1e-8)
        angles = []
        remaining = x
        cur_norm = norm.clone()
        for _ in range(self.in_features - 1):
            ratio = remaining[:, 0:1] / cur_norm
            ratio = torch.clamp(ratio, -1.0 + 1e-7, 1.0 - 1e-7)
            angles.append(torch.acos(ratio))
            remaining = remaining[:, 1:]
            cur_norm = cur_norm * torch.sin(angles[-1])
        r = norm.squeeze(-1)
        angles = torch.cat(angles, dim=-1) if angles else torch.zeros_like(r).unsqueeze(-1)
        polar = torch.cat([r.unsqueeze(-1), angles], dim=-1)
        xr = polar[:, self.route % polar.shape[-1]]
        return self.polar_scale * xr + self.polar_bias

    def _elliptic_forward(self, x):
        x_norm = torch.norm(x, dim=-1, keepdim=True).clamp(min=1e-8)
        x_ball = x / (x_norm + self.ell_radius)
        out = self._rotate_all_pairs(x_ball, self.ell_angle)
        xr = self._expand(out)
        return self.elliptic_scale * xr + self.elliptic_bias

    def _hyperbolic_forward(self, x):
        norm = torch.norm(x, dim=-1, keepdim=True).clamp(min=1e-8)
        x_hyp = x / (1 + self.hyp_curvature * norm)
        xr = self._expand(x_hyp)
        return self.hyperbolic_scale * xr + self.hyperbolic_bias

    def _ode_forward(self, x):
        dz = torch.tanh(x + self.ode_p)
        z1 = x + 0.1 * dz
        xr = self._expand(z1)
        return self.ode_scale * xr + self.ode_bias

    def _rotsym_forward(self, x):
        n_pairs = self.in_features // 2
        angles = self.rot_sym_angles[:n_pairs]
        out = self._rotate_all_pairs(x, angles)
        xr = self._expand(out)
        return self.rotsym_scale * xr + self.rotsym_bias

    def _rotasym_forward(self, x):
        n_pairs = self.in_features // 2
        ang1 = self.rot_asym_angles1[:n_pairs]
        ang2 = self.rot_asym_angles2[:n_pairs]
        out = self._rotate_all_pairs(x, ang1, ang2)
        xr = self._expand(out)
        return self.rotasym_scale * xr + self.rotasym_bias

    def _lag_forward(self, x):
        x_uns = x.unsqueeze(1)
        kernel = self.lag_kernel.view(1, 1, -1)
        pad = kernel.shape[-1] // 2
        x_conv = F.conv1d(x_uns, kernel, padding=pad).squeeze(1)
        xr = self._expand(x_conv)
        return self.lag_scale * xr + self.lag_bias

    def _bool_forward(self, x):
        gated = torch.sigmoid(self.bool_alpha * x - self.bool_beta)
        xr = self._expand(gated)
        return self.bool_scale * xr + self.bool_bias

    def _complex_forward(self, x):
        n_pair = self.in_features // 2
        if n_pair == 0:
            out = x
        else:
            even = x[:, 0:2 * n_pair:2]
            odd = x[:, 1:2 * n_pair:2]
            mag = torch.sqrt(even ** 2 + odd ** 2 + 1e-8)
            phase = torch.atan2(odd, even) + self.complex_shift[:n_pair].unsqueeze(0)
            new_even = mag * torch.cos(phase)
            new_odd = mag * torch.sin(phase)
            interleaved = torch.stack([new_even, new_odd], dim=2).reshape(x.shape[0], 2 * n_pair)
            if self.in_features % 2 == 1:
                interleaved = torch.cat([interleaved, x[:, -1:]], dim=1)
            out = interleaved
        xr = self._expand(out)
        return self.complex_scale * xr + self.complex_bias

    def _chaos_forward(self, x):
        r = torch.clamp(self.logistic_r, 3.6, 4.0)
        z = x[:, 0:1] * 0.5 + 0.5
        seq = []
        for _ in range(self.chaos_dim):
            z = r * z * (1 - z)
            z = torch.clamp(z, -1e3, 1e3)
            seq.append(z)
        log_series = torch.cat(seq, dim=-1)

        B = x.shape[0]
        l_state = torch.zeros(B, 3, device=x.device, dtype=x.dtype)
        available = min(self.in_features, 3)
        l_state[:, :available] = x[:, :available] * 0.1

        for _ in range(2):
            dx = self.lorenz_s * (l_state[:, 1] - l_state[:, 0])
            dy = l_state[:, 0] * (self.lorenz_rho - l_state[:, 2]) - l_state[:, 1]
            dz = l_state[:, 0] * l_state[:, 1] - self.lorenz_b * l_state[:, 2]
            step = 0.1 * torch.stack([dx, dy, dz], dim=-1)
            l_state = l_state + step
            l_state = torch.clamp(l_state, -1e3, 1e3)

        extra = torch.cat([log_series, l_state], dim=-1)
        combined = torch.cat([x, extra], dim=-1)
        xr = combined[:, self.route % combined.shape[-1]]
        return self.chaos_scale * xr + self.chaos_bias

    def _kan_forward(self, x):
        if not self._kan_fallback:
            return self.kan(x) + self.kan_bias
        out = torch.sigmoid(x * self.kan_a + self.kan_b)
        xr = self._expand(out)
        return self.kan_scale * xr + self.kan_bias

    def _fourier_forward(self, x):
        freq = self.fourier_W[:, 0]
        fourier = torch.cat([torch.sin(x * freq.unsqueeze(0)),
                             torch.cos(x * freq.unsqueeze(0))], dim=-1)
        xr = fourier[:, self.route % (2 * self.in_features)]
        return self.fourier_scale * xr + self.fourier_bias

    def _logexp_forward(self, x):
        eps = 1e-6
        x_safe = torch.clamp(x, min=eps)
        log_x = torch.log(x_safe)
        log_y = F.linear(log_x, self.logexp_W, self.logexp_b)
        log_y = torch.clamp(log_y, max=10.0, min=-10.0)
        y = torch.exp(log_y)
        return self.logexp_scale * y + self.logexp_bias

    def _rk6_forward(self, x):
        xr = self._expand(x)
        return self.rk6_scale * (xr + self.rk6_coeff * torch.sin(xr)) + self.rk6_bias

    def _cheby_forward(self, x):
        xr = self._expand(x)
        return self.cheby_scale * xr + self.cheby_bias

    # ------------------------------------------------------------------
    #  Debug utilities (only run when self._debug is True)
    # ------------------------------------------------------------------
    def _debug_check_tensor(self, label, tensor, threshold=1e4):
        if tensor is None or not isinstance(tensor, torch.Tensor):
            return
        nan_mask = torch.isnan(tensor)
        inf_mask = torch.isinf(tensor)
        if nan_mask.any() or inf_mask.any():
            raise RuntimeError(
                f"[DEBUG] {label} contains NaN/Inf. "
                f"NaN={nan_mask.sum().item()}, Inf={inf_mask.sum().item()}, "
                f"shape={tuple(tensor.shape)}")
        max_abs = tensor.abs().max().item()
        if max_abs > threshold:
            print(f"[WARNING] {label} max abs = {max_abs:.2f}")

    def _debug_check_parameters(self):
        for pname, param in self.named_parameters():
            if param.numel() == 0:
                continue
            self._debug_check_tensor(f"Parameter '{pname}' of {self._get_name()}", param)

    # ------------------------------------------------------------------
    #  Forward
    # ------------------------------------------------------------------
    def forward(self, x):
        original_shape = x.shape
        if x.dim() > 2:
            x = x.reshape(-1, self.in_features)

        if self._debug:
            self._debug_check_parameters()

        # 1. Plain linear
        experts = [self.linear(x)]

        # 2. Element-wise experts (name ∈ expert_names, name ∉ _geom_expert_names)
        callable_names = [n for n in self.expert_names if n not in self._geom_expert_names]
        for name in callable_names:
            experts.append(getattr(self, f'_{name}_forward')(x))

        # 3. Geometric experts (invoked as modules)
        for name in self.expert_names:
            if name in self._geom_expert_names:
                module = getattr(self, name, None)
                if module is not None:
                    experts.append(module(x))

        # Sanitise each expert output before mixing.
        safe_experts = []
        for name, out in zip(['linear'] + self.expert_names, experts):
            if torch.isnan(out).any() or torch.isinf(out).any():
                print(f"[WARNING] UniversalLinear expert '{name}' produced NaN/Inf "
                      f"(min={out.min().item():.3f}, max={out.max().item():.3f})")
            safe_experts.append(torch.nan_to_num(out, nan=0.0, posinf=1e6, neginf=-1e6))

        w = F.softmax(self.mix_logits, dim=0)
        y = sum(w[i] * safe_experts[i] for i in range(len(safe_experts)))

        # Restore leading dims.
        if len(original_shape) > 2:
            spatial_size = original_shape[:-1].numel()
            inferred_out = y.numel() // spatial_size
            if inferred_out != self.out_features:
                print(f"[UniversalLinear] out_features={self.out_features} "
                      f"but tensor has {inferred_out}; reshaping to inferred.")
                target_shape = list(original_shape[:-1]) + [inferred_out]
            else:
                target_shape = list(original_shape[:-1]) + [self.out_features]
            y = y.view(*target_shape)

        return y


# ======================================================================
#  Self test
# ======================================================================
if __name__ == '__main__':
    import sys
    torch.manual_seed(0)

    print("UniversalLinear — self test")
    print("=" * 60)

    # --- 1. Round-trip on multiple in/out shapes ---
    for (inf, outf) in [(8, 8), (8, 4), (4, 8), (6, 6), (7, 7), (16, 16)]:
        print(f"\n[shape] in={inf} out={outf}")
        layer = UniversalLinear(inf, outf)
        print(f"  experts enabled : {len(layer.expert_names)}")
        print(f"  fallback experts: {sorted(layer._fallback_experts) or 'none'}")

        # 2-D forward
        x = torch.randn(4, inf)
        y = layer(x)
        assert y.shape == (4, outf), f"2D shape {y.shape}"
        assert torch.isfinite(y).all(), "non-finite 2D output"
        print(f"  forward 2D -> {tuple(y.shape)}  OK")

        # 3-D forward
        x3 = torch.randn(2, 5, inf)
        y3 = layer(x3)
        assert y3.shape == (2, 5, outf), f"3D shape {y3.shape}"
        assert torch.isfinite(y3).all(), "non-finite 3D output"
        print(f"  forward 3D -> {tuple(y3.shape)}  OK")

        # Backward
        loss = y.pow(2).mean()
        loss.backward()
        n_with_grad = sum(1 for p in layer.parameters()
                          if p.grad is not None and p.grad.abs().sum().item() > 0)
        n_total = sum(1 for _ in layer.parameters())
        print(f"  backward   -> {n_with_grad}/{n_total} params got gradient")

        # Every enabled expert individually
        for name in layer.expert_names:
            if name in layer._geom_expert_names:
                out = getattr(layer, name)(x)
            else:
                out = getattr(layer, f'_{name}_forward')(x)
            assert torch.isfinite(out).all(), f"expert '{name}' non-finite"
            assert out.shape == (4, outf), f"expert '{name}' shape {out.shape}"
        print(f"  all {len(layer.expert_names)} experts produce finite output  OK")

    # --- 2. Structured-class wiring ---
    print("\n[structured modules] 8x8 (all specialists should be structured)")
    layer = UniversalLinear(8, 8)
    expected = {
        'sympletic': SymplecticLinear,
        'clifrotcom': CliffordRotorComposition,
        'lie': LieExpLinear,
        'stiefel': StiefelLinear,
        'grassmann': GrassmannLinear,
        'koopman': KoopmanLinear,
    }
    for name, cls in expected.items():
        actual = type(getattr(layer, name)).__name__
        ok = isinstance(getattr(layer, name), cls)
        print(f"  {name:<12} -> {actual:<28} {'OK' if ok else 'FAIL'}")
        assert ok, f"{name} is not {cls.__name__}"

    print("\n[fallback check] 7x7 (odd -> sympletic must fall back to Linear)")
    layer = UniversalLinear(7, 7)
    assert type(layer.sympletic).__name__ == 'Linear', "7x7 sympletic should be Linear"
    print(f"  sympletic  -> {type(layer.sympletic).__name__}  OK")
    print(f"  clifrotcom -> {type(layer.clifrotcom).__name__}  (7x7 square, structured)")
    print(f"  lie        -> {type(layer.lie).__name__}  (7x7 square, structured)")

    print("\n[fallback check] 8x4 (rectangular -> square-only experts must fall back)")
    layer = UniversalLinear(8, 4)
    for name in ['sympletic', 'clifrotcom', 'lie']:
        assert type(getattr(layer, name)).__name__ == 'Linear', \
            f"{name} should be Linear for 8x4"
    print(f"  sympletic / clifrotcom / lie all fell back to Linear  OK")

    # --- 3. NaN/Inf safety on every expert across many seeds ---
    print("\n[grad safety] running 5 seeds through full backward")
    for seed in range(5):
        torch.manual_seed(seed)
        layer = UniversalLinear(16, 16)
        x = torch.randn(8, 16)
        loss = layer(x).pow(2).mean()
        loss.backward()
        for pname, p in layer.named_parameters():
            if p.grad is not None:
                assert torch.isfinite(p.grad).all(), \
                    f"seed {seed}: non-finite grad in {pname}"
        print(f"  seed {seed}: all gradients finite  OK")

    # --- 4. Buffer / parameter split ---
    print("\n[parameter hygiene]")
    layer = UniversalLinear(8, 8)
    buffers = dict(layer.named_buffers())
    params = dict(layer.named_parameters())
    assert 'route' in buffers, "route must be a buffer"
    assert 'fourier_W' in buffers, "fourier_W must be a buffer"
    print(f"  buffers   : {sorted(buffers.keys())}")
    assert 'fourier_W' not in params, "fourier_W must not be a parameter"
    print(f"  route dtype: {buffers['route'].dtype}  (expected torch.int64)")
    assert buffers['route'].dtype == torch.long
    print(f"  params    : {len(params)} total")

    # --- 5. Shared gate via mode='global' ---
    print("\n[global gate sharing]")
    shared = nn.Parameter(torch.zeros(1 + len(UniversalLinear.expert_names)))
    a = UniversalLinear(8, 8, mode='global', global_mix_logits=shared)
    b = UniversalLinear(8, 8, mode='global', global_mix_logits=shared)
    assert a.mix_logits is b.mix_logits is shared, "global gate not shared"
    print("  two layers share the same mix_logits  OK")

    # --- 6. Global gate shape validation ---
    print("\n[global gate shape validation]")
    bad = nn.Parameter(torch.zeros(3))  # wrong size
    try:
        _ = UniversalLinear(8, 8, mode='global', global_mix_logits=bad)
        print("  FAIL: shape mismatch was not caught")
        sys.exit(1)
    except AssertionError:
        print("  shape mismatch correctly rejected  OK")

    print("\n" + "=" * 60)
    print("ALL CHECKS PASSED")