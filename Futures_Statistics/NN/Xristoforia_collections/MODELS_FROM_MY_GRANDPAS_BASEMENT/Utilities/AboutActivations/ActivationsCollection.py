import itertools
import warnings

import torch
import torch.nn as nn

def mandelbrot_fractal(x):
    # Classic quadratic Mandelbrot
    return x ** 2 + 0.355

def julia_fractal(x):
    # Julia set variant, parameter c fixed here
    c = 0.355 + 0.355j
    # Work in complex space simulated via 2D tensor pairs in your model as needed
    return x ** 2 + c.real  # simplified real part for demonstration

def burning_ship_fractal(x):
    # Burning ship fractal iteration simplified real form
    return (torch.abs(x) ** 2) - 1.75

def sierpinski_fractal(x):
    # Sierpinski fractal approximation
    return torch.abs(x * 2) % 2 - 1

def dragon_curve_fractal(x):
    # Simplified Dragon curve function (real-valued approximation)
    return x + torch.sin(x * 3.1415)

def tricorn_fractal(x):
    # The Mandelbrot variant with conjugation
    return torch.conj(x) ** 2 + 0.355  # note: torch.conj works on complex tensors

def phoenix_fractal(x, y):
    # Phoenix fractal simplified two-variable recurrence
    return x ** 2 + y * 0.5 + 0.355

# Example of adding them to a list
fractal_functions = [
    mandelbrot_fractal,
    julia_fractal,
    burning_ship_fractal,
    sierpinski_fractal,
    dragon_curve_fractal,
    tricorn_fractal,
    # The phoenix fractal requires 2D inputs, so include only if your inputs fit
]
class ProbabilisticFractalActivation(nn.Module):
    def __init__(self, fractal_functions_to_use=None, embed_dim=32):
        super().__init__()
        if fractal_functions_to_use is None:
            fractal_functions_to_use = fractal_functions
        self.fractal_functions = fractal_functions_to_use
        n = len(self.fractal_functions)
        self.weights = nn.Parameter(torch.randn(n))
        self.exponents = nn.Parameter(torch.rand(n) + 0.5)  # avoid zero

        # Extra layers for richer mapping
        self.embedding = nn.Sequential(
            nn.Linear(1, embed_dim),
            nn.ReLU(),  # classic piecewise linear activation
            nn.Linear(embed_dim, embed_dim),
            nn.GELU(),  # smooth nonlinear function
            nn.Linear(embed_dim, embed_dim),
            nn.SiLU(),  # aka Swish, smooth and non-monotonic
            nn.Linear(embed_dim, 1)
        )

    def forward(self, x):
        # Now supporting 3D input shape: (batch, dim1, dim2)
        batch, dim1, dim2 = x.shape
        x_flat = x.view(-1, 1)  # flatten all but last dim for fractal ops

        outputs = []
        for w, f, e in zip(self.weights, self.fractal_functions, self.exponents):
            x_transformed = torch.pow(torch.clamp(x_flat, min=1e-6), 1 / e)
            fractal_out = f(x_transformed)
            fractal_emb = self.embedding(fractal_out)
            outputs.append(w * fractal_emb)

        out = torch.stack(outputs).sum(dim=0)
        return out.view(batch, dim1, dim2)


class FourierActivation(nn.Module):
    def __init__(self, terms=5):
        super().__init__()
        self.A = nn.Parameter(torch.randn(terms))
        self.freq = nn.Parameter(torch.linspace(1.0, terms, terms))

    def forward(self, x):
        output = torch.zeros_like(x)
        for i in range(len(self.A)):
            output += self.A[i] * torch.sin(self.freq[i] * x)
        return output


# Sech² Sine Hyperbolic Soliton Activation
class Sech2SolitonActivation(nn.Module):
    def __init__(self):
        super().__init__()
        self.A = nn.Parameter(torch.tensor(1.0))
        self.B = nn.Parameter(torch.tensor(1.0))
        self.C = nn.Parameter(torch.tensor(0.0))
        self.D = nn.Parameter(torch.tensor(0.0))

    def forward(self, x):
        return self.A / (torch.cosh(self.B * (x - self.C)) ** 2) + self.D


# Differential PDE Soliton Activation (simplified nonlinear Schrödinger type)
class DifferentialPDESolitonActivation(nn.Module):
    def __init__(self):
        super().__init__()
        self.A = nn.Parameter(torch.tensor(1.0))
        self.B = nn.Parameter(torch.tensor(1.0))
        self.C = nn.Parameter(torch.tensor(0.0))
        self.omega = nn.Parameter(torch.tensor(1.0))
        self.phi = nn.Parameter(torch.tensor(0.0))

    def forward(self, x, t=None):
        if t is None:
            t = torch.zeros_like(x)
        arg = self.B * (x - self.C * t)
        # Real part of 1-soliton solution simplified
        soliton_wave = self.A * (1 / torch.cosh(arg)) * torch.cos(self.omega * t + self.phi)
        return soliton_wave


# Fourier + Sech² Soliton Activation
class FourierSech2SolitonActivation(nn.Module):
    def __init__(self, fourier_terms=3):
        super().__init__()
        self.soliton = Sech2SolitonActivation()
        self.fourier_A = nn.Parameter(torch.randn(fourier_terms))
        self.fourier_freq = nn.Parameter(torch.linspace(1.0, fourier_terms, fourier_terms))

    def forward(self, x):
        soliton_out = self.soliton(x)
        fourier = torch.zeros_like(x)
        for i in range(len(self.fourier_A)):
            fourier += self.fourier_A[i] * torch.sin(self.fourier_freq[i] * x)
        return soliton_out + fourier


# Fourier + Differential PDE Soliton Activation
class FourierDifferentialPDEActivation(nn.Module):
    def __init__(self, fourier_terms=3):
        super().__init__()
        self.soliton = DifferentialPDESolitonActivation()
        self.fourier_A = nn.Parameter(torch.randn(fourier_terms))
        self.fourier_freq = nn.Parameter(torch.linspace(1.0, fourier_terms, fourier_terms))

    def forward(self, x, t=None):
        soliton_out = self.soliton(x, t)
        fourier = torch.zeros_like(x)
        for i in range(len(self.fourier_A)):
            fourier += self.fourier_A[i] * torch.sin(self.fourier_freq[i] * x)
        return soliton_out + fourier




# Helper function to check if object is activation module or string key in map
def resolve_to_activator(act):
    if isinstance(act, str):
        key = act.lower()
        if key not in KNOWN_ACTIVATORS:
            raise ValueError(f"Unknown activator string '{act}'. Known: {list(KNOWN_ACTIVATORS.keys())}")
        return KNOWN_ACTIVATORS[key]
    elif isinstance(act, nn.Module):
        return act
    else:
        raise TypeError("Activation must be string key or nn.Module instance")


# 2. GetActivator class: returns nn.Module from string or instance
class GetActivator:
    def __init__(self, activator):
        self.activator = resolve_to_activator(activator)

    def get(self):
        # Return nn.Module instance of activator
        return self.activator


# Chaotic modulations from previous example
class LorenzChaos(nn.Module):
    def __init__(self, sigma=10, beta=8 / 3, rho=28, dt=0.01):
        super().__init__()
        self.register_buffer("state", torch.tensor([0.1, 1.0, 1.0], dtype=torch.float32))
        self.sigma = sigma
        self.beta = beta
        self.rho = rho
        self.dt = dt

    def lorenz(self, s):
        dx = self.sigma * (s[1] - s[0])
        dy = s[0] * (self.rho - s[2]) - s[1]
        dz = s[0] * s[1] - self.beta * s[2]
        return torch.stack([dx, dy, dz])

    def forward(self, x):
        s = self.state
        k1 = self.lorenz(s)
        k2 = self.lorenz(s + 0.5 * self.dt * k1)
        k3 = self.lorenz(s + 0.5 * self.dt * k2)
        k4 = self.lorenz(s + self.dt * k3)
        self.state += (self.dt / 6) * (k1 + 2 * k2 + 2 * k3 + k4)
        mod = torch.sigmoid(self.state[0])
        return mod


class LogisticChaos(nn.Module):
    def __init__(self, r=3.8, init=0.5):
        super().__init__()
        self.r = r
        self.register_buffer("state", torch.tensor(init, dtype=torch.float32))

    def forward(self, x):
        val = self.state
        self.state = self.r * val * (1 - val)
        return torch.clamp(self.state, 0, 1)


class HenonChaos(nn.Module):
    def __init__(self, a=1.4, b=0.3, init_x=0.1, init_y=0.3):
        super().__init__()
        self.a = a
        self.b = b
        self.register_buffer("state", torch.tensor([init_x, init_y], dtype=torch.float32))

    def forward(self, x):
        x_, y_ = self.state
        x_new = 1 - self.a * x_ ** 2 + y_
        y_new = self.b * x_
        self.state = torch.tensor([x_new, y_new], dtype=torch.float32)
        return torch.sigmoid(x_new)


class AdaptiveMandelbrotActivation(nn.Module):
    def __init__(self, init_max_iter=30, bailout=4.0,
                 min_iter=10, max_iter_limit=100,
                 adapt_to_features=False):
        super().__init__()
        self.bailout = bailout
        self.min_iter = min_iter
        self.max_iter_limit = max_iter_limit
        self.adapt_to_features = adapt_to_features

        self.max_iter_param = nn.Parameter(torch.tensor(float(init_max_iter), requires_grad=True))

        self._initialized = False
        self.pairings = None
        self.pairing_weights = None

        self._last_feat = None  # Track last input feature size used

    def _initialize_pairings(self, feat):
        self.pairings = list(itertools.combinations(range(feat), 2))
        init_weights = torch.ones(len(self.pairings)) / len(self.pairings)
        self.pairing_weights = nn.Parameter(init_weights)
        self._initialized = True

    def forward(self, x):
        batch, dim1, dim2 = x.shape
        max_iter = int(torch.clamp(self.max_iter_param, self.min_iter, self.max_iter_limit).item())

        # Reinitialize pairings if feature dimension changed
        if not self._initialized or self._last_feat != dim2:
            self._initialize_pairings(dim2)
            self.pairing_weights.data = self.pairing_weights.data.to(x.device)
            self._last_feat = dim2
        if self.adapt_to_features:
            # Full N-dimensional fractal iteration using vectorized update
            z = torch.zeros_like(x)
            c = x.clone()

            outputs = torch.zeros(batch, dim1, device=x.device)

            for _ in range(max_iter):
                z = z ** 2 + c  # elementwise square + add
                mag_sq = torch.sum(z ** 2, dim=2)  # sum over last dim (dim2) per batch & dim1
                mask = (mag_sq < self.bailout).float()  # shape (batch, dim1)
                outputs += mask

            outputs /= max_iter
            fractal_output = outputs.mean(dim=1, keepdim=True)  # (batch, 1)
            return fractal_output.unsqueeze(-1).expand(batch, dim1, dim2)


        else:

            # Initialize pairing weights similarly on correct device if needed

            if not self._initialized:
                self._initialize_pairings(dim2)
                self.pairing_weights.data = self.pairing_weights.data.to(x.device)


            outputs = []

            for (i, j) in self.pairings:

                x_real = x[:, :, i]  # shape (batch, dim1)

                x_imag = x[:, :, j]  # shape (batch, dim1)

                # Create new zero tensors on the same device and dtype as input slices

                z_real = x_real.new_zeros(x_real.shape)

                z_imag = x_imag.new_zeros(x_imag.shape)

                c_real = x_real

                c_imag = x_imag

                output = x_real.new_zeros(x_real.shape)

                for _ in range(max_iter):
                    temp_real = z_real ** 2 - z_imag ** 2 + c_real

                    z_imag = 2 * z_real * z_imag + c_imag

                    z_real = temp_real

                    mag_sq = z_real ** 2 + z_imag ** 2

                    mask = (mag_sq < self.bailout).float()

                    output += mask

                outputs.append(output / max_iter)

            outputs_tensor = torch.stack(outputs).to(x.device)  # ensure device

            weights = torch.softmax(self.pairing_weights, dim=0)

            weighted_sum = (weights[:, None, None] * outputs_tensor).sum(dim=0)  # (batch, dim1)

            return weighted_sum.unsqueeze(-1).expand(x.size(0), x.size(1), x.size(2))

    @property
    def name(self):
        base_name = "mandelbrot"
        if self.adapt_to_features:
            base_name = "mandelbrot_adapted"
        return base_name
        
    



# Adaptive Logistic Map Activation
class AdaptiveLogisticChaos(nn.Module):
    def __init__(self, init_state=0.5):
        super().__init__()
        self.register_buffer("state", torch.tensor([init_state]))

    def forward(self, x):
        batch = x.size(0)
        input_feature = x.mean(dim=1)  # shape (batch, dim2)
        r = 3.75 + 0.25 * torch.tanh(input_feature)

        # Expand registered state to match r shape for computation
        s = self.state.expand_as(r)

        s = r * s * (1 - s)

        # Detach to prevent gradients through state
        # But DO NOT assign to self.state to avoid overwriting buffer
        s_detached = s.detach()

        chaotic_factor = torch.sigmoid(s_detached)
        if chaotic_factor.dim() == 2 and x.dim() == 3:
            chaotic_factor = chaotic_factor.unsqueeze(1)  # shape (batch, 1, dim2)

        if chaotic_factor.shape != x.shape:
            chaotic_factor = chaotic_factor.expand_as(x)

        return chaotic_factor


# Adaptive Henon Map Activation
class AdaptiveHenonChaos(nn.Module):
    def __init__(self, a=1.4, b=0.3, init_x=0.1, init_y=0.3):
        super().__init__()
        self.a = a
        self.b = b
        self.register_buffer("state", torch.tensor([init_x, init_y]))

    def forward(self, x):
        x_, y_ = self.state
        # Optionally modulate parameters by input mean:
        input_feature = x.mean(dim=1) if x.dim() > 1 else x
        a_mod = self.a + 0.1 * torch.tanh(input_feature).mean()
        b_mod = self.b + 0.05 * torch.tanh(input_feature).mean()

        x_new = 1 - a_mod * x_ ** 2 + y_
        y_new = b_mod * x_
        self.state = torch.tensor([x_new, y_new], dtype=torch.float32).detach()

        chaotic_factor = torch.sigmoid(x_new)
        # Unsqueeze at dim=1 only if tensor has 2 dims (batch, features)
        if chaotic_factor.dim() == 2 and x.dim() == 3:
            # print("chaotic_factor has 2 dims, unsqueezing at dim=1")
            chaotic_factor = chaotic_factor.unsqueeze(1)  # shape (batch, 1, features)

        # Now expand if needed to match x shape
        if chaotic_factor.shape != x.shape:
            # print("Expanding chaotic_factor to match x shape")
            chaotic_factor = chaotic_factor.expand_as(x)
        # print("chaotic_factor shape:", chaotic_factor.shape)
        return chaotic_factor


# Adaptive Lorenz Attractor Activation
class AdaptiveLorenzChaos(nn.Module):
    def __init__(self, sigma=10, beta=8 / 3, rho=28, dt=0.01):
        super().__init__()
        self.register_buffer("state", torch.tensor([0.1, 1.0, 1.0], dtype=torch.float32))
        self.sigma = sigma
        self.beta = beta
        self.rho = rho
        self.dt = dt

    def lorenz_deriv(self, s):
        dx = self.sigma * (s[1] - s[0])
        dy = s[0] * (self.rho - s[2]) - s[1]
        dz = s[0] * s[1] - self.beta * s[2]
        return torch.stack([dx, dy, dz])

    def forward(self, x):
        s = self.state
        input_feature = x.mean(dim=1) if x.dim() > 1 else x
        rho_mod = self.rho + 5 * torch.tanh(input_feature).mean()

        k1 = self.lorenz_deriv(s)
        k2 = self.lorenz_deriv(s + 0.5 * self.dt * k1)
        k3 = self.lorenz_deriv(s + 0.5 * self.dt * k2)
        k4 = self.lorenz_deriv(s + self.dt * k3)

        s_next = s + (self.dt / 6) * (k1 + 2 * k2 + 2 * k3 + k4)
        s_next[2] = rho_mod  # only modulate rho

        self.state = s_next.detach()
        chaotic_factor = torch.sigmoid(s_next[0])
        # Unsqueeze at dim=1 only if tensor has 2 dims (batch, features)
        if chaotic_factor.dim() == 2 and x.dim() == 3:
            # print("chaotic_factor has 2 dims, unsqueezing at dim=1")
            chaotic_factor = chaotic_factor.unsqueeze(1)  # shape (batch, 1, features)

        # Now expand if needed to match x shape
        if chaotic_factor.shape != x.shape:
            # print("Expanding chaotic_factor to match x shape")
            chaotic_factor = chaotic_factor.expand_as(x)
        # print("chaotic_factor shape:", chaotic_factor.shape)
        return chaotic_factor


# 3. Class to get chaotic activator: gets an activator + chaos type and returns combined custom chaotic activator
class CustomChaoticActivator(nn.Module):
    def __init__(self, base_activator, chaos_type):
        super().__init__()
        self.base_activator = resolve_to_activator(base_activator)

        chaos_map = {
            "lorenz_multiplier": LorenzChaos,
            "logistic_multiplier": LogisticChaos,
            "henon_multiplier": HenonChaos,
            "adaptive_lorenz": AdaptiveLorenzChaos,
            "adaptive_logistic": AdaptiveLogisticChaos,
            "adaptive_henon": AdaptiveHenonChaos,
            "adaptive_mandelbrot": AdaptiveMandelbrotActivation,
        }
        if chaos_type.lower() not in chaos_map:
            raise ValueError(f"Unknown chaos_type '{chaos_type}'. Must be one of {list(chaos_map.keys())}")
        self.chaos = chaos_map[chaos_type.lower()]()

    def forward(self, x):
        chaos_mod = self.chaos(x)
        base_out = self.base_activator(x)
        return base_out * chaos_mod

    @property
    def name(self):
        base_name = self.base_activator.__class__.__name__.replace("Module", "").replace("Activation", "").lower()
        return f"{base_name}_{type(self.chaos).__name__.replace('Chaos', '').lower()}"


class GetChaoticActivator:
    def __init__(self, activator, chaos_type):
        self.custom_chaos = CustomChaoticActivator(activator, chaos_type)

    def get(self):
        return self.custom_chaos



# 4. Class for linear combination of activators with learnable weights
import torch.cuda.amp as amp
class LinearCombinationActivators(nn.Module):
    def __init__(self, activators, chaos_variants_to_add=[], use_only_chaos=False):

        super().__init__()
        self.activators = nn.ModuleList()
        if len(activators)==0:
            raise ValueError("Activators list cannot be empty")

        for act in activators:
            if isinstance(act, str) or isinstance(act, nn.Module):
                if chaos_variants_to_add:
                    for chaos in chaos_variants_to_add:
                        chaotic_act = CustomChaoticActivator(act, chaos)
                        self.activators.append(chaotic_act)
                    if use_only_chaos:
                        continue

                self.activators.append(resolve_to_activator(act))
            else:
                raise TypeError(f"Activator must be string or nn.Module, got {type(act)}")

        # Learnable weights initialized equally (will be altered by training)
        self.weights = nn.Parameter(torch.ones(len(self.activators)))
        
    def _add_activator(self, activator):
        self.activators.append(resolve_to_activator(activator))
        self.weights = nn.Parameter(torch.ones(len(self.activators)))
        warnings.warn("Added new activator, reinitialized weights to equal values.")

    def forward(self, x):
        outs = [act(x) for act in self.activators]
        weights = torch.softmax(self.weights, dim=0)
        combined = sum(w * out for w, out in zip(weights, outs))
        return combined

    # def forward(self, x):
    #     outs = []
    #     for act in self.activators:
    #         out = act(x)
    #         # ensure output matches x dtype to prevent mismatch on summation
    #         if out.dtype != x.dtype:
    #             out = out.to(x.dtype)
    #         outs.append(out)
    #     weights = torch.softmax(self.weights, dim=0)
    #     combined = sum(w * out for w, out in zip(weights, outs))
    #     return combined


    # def forward(self, x, analytic_debugging=False):
    #     valid_outs = []
    #     valid_weights = []
    #     if torch.isnan(x).any():
    #         print(f"Warning: NaN detected in input tensor x:{x}")
    #
    #     for i, act in enumerate(self.activators):
    #         # with amp.autocast(enabled=False):  # Disable FP16 in activators
    #         if analytic_debugging:
    #             print(f'Activation: {getattr(act, "name", act.__class__.__name__)}, Weight before softmax: {self.weights[i].item():.4f}')
    #             print(f'\tInput before activation: {x}')
    #
    #         out = act(x)
    #         if analytic_debugging:
    #             print(f'\tOutput after activation: {out}')
    #         if torch.isnan(out).any():
    #             print(f"Warning: NaN detected in activator ({getattr(act, "name", act.__class__.__name__)}), excluding it from combination")
    #             continue
    #         if out.dtype != x.dtype:
    #             out = out.to(x.dtype)
    #         valid_outs.append(out)
    #         valid_weights.append(self.weights[i])
    #
    #     if not valid_outs:
    #         raise RuntimeError("All activators returned NaN outputs!")
    #
    #     weights = torch.softmax(torch.stack([w.to(x.dtype) for w in self.weights]), dim=0)
    #     combined = sum(w * out for w, out in zip(weights, valid_outs))
    #     # print(f'Linear Comb passed')
    #     return combined

    # def forward(self, x):
    #     outs = []
    #     weights = torch.softmax(self.weights, dim=0)
    #     for act, w in zip(self.activators, weights):
    #         out = act(x)
    #         name = getattr(act, "name", act.__class__.__name__)
    #         print(f"\t[ACTIVATION_LOGS]:\n\t\tactivator: {name}, weight: {w.item():.4f}")
    #         outs.append(w * out)
    #     combined = sum(outs)
    #     return combined

    @property
    def name(self):
        inner_names = "__".join(
            getattr(act, "name", act.__class__.__name__.replace("Module", "").replace("Activation", "").lower())
            for act in self.activators
        )
        return f"linear:{inner_names}"

    def get_weights(self, to_cpu=False):
        weights = torch.softmax(self.weights, dim=0)
        if to_cpu:
            weights = weights.detach().cpu()  # one CPU transfer, not N item() calls
        names = [
            getattr(act, "name", act.__class__.__name__.replace("Module", "").replace("Activation", "").lower())
            for act in self.activators
        ]
        return {names[i]: float(weights[i]) for i in range(len(names))}

    def get_weights_dict(self):
        weights = torch.softmax(self.weights, dim=0).detach().cpu()
        names = [
            getattr(act, "name", act.__class__.__name__.replace("Module", "").replace("Activation", "").lower())
            for act in self.activators
        ]
        return {names[i]: float(weights[i]) for i in range(len(names))}


class GetLinearCombinationOfActivators:
    def __init__(self, activators):
        # will handle strings or nn.Module inside
        self.combination = LinearCombinationActivators(activators)

    def get(self):
        return self.combination


# 1. Global map of known standard activations (instances to call/use)
KNOWN_ACTIVATORS = {
    "gelu": nn.GELU(),
    "relu": nn.ReLU(),
    "silu": nn.SiLU(),
    "sigmoid": nn.Sigmoid(),
    "tanh": nn.Tanh(),
    "leakyrelu": nn.LeakyReLU(),
    "prelu": nn.PReLU(),
    "elu": nn.ELU(),
    "selu": nn.SELU(),
    "hardtanh": nn.Hardtanh(),
    "softplus": nn.Softplus(),
    "softsign": nn.Softsign(),
    "tanhshrink": nn.Tanhshrink(),
    "rrelu": nn.RReLU(),
    "hardsigmoid": nn.Hardsigmoid(),
    "hardswish": nn.Hardswish(),
    "mish": nn.Mish(),

    "Mandelbrot": AdaptiveMandelbrotActivation(),
    "HenonStandalone": AdaptiveHenonChaos(),
    "LogisticStandalone": AdaptiveLogisticChaos(),
    "LorenzStandalone": AdaptiveLorenzChaos(),

    # "fourier": FourierActivation(),
    # "sech2soliton": Sech2SolitonActivation(),
    # "differentialpdesoliton": DifferentialPDESolitonActivation(),
    # "fouriersech2soliton": FourierSech2SolitonActivation(),
    # "fourierdifferentialpdesoliton": FourierDifferentialPDEActivation(),
    # Add more if needed
}

all_known_activators = list(KNOWN_ACTIVATORS.keys())
all_known_activators_plus_chaotic_variables = 'SPECIAL'
all_known_only_chaos = 'SPECIAL_CHAOS_ONLY'

# --------------- Example simple usage -----------------

if __name__ == "__main__":
    # Pure activator
    # ga = GetActivator("gelu").get()
    # print(f"Plain gelu: {ga}")
    #
    # # Custom chaotic activator
    # cca = GetChaoticActivator("silu", "lorenz").get()
    # print(f"Custom chaotic activator: {cca.name}")
    #
    # # Linear combination (using 1 string, 1 chaotic, 1 nn.Module)
    # combo_getter = GetLinearCombinationOfActivators([
    #     "relu",
    #     cca,
    #     nn.SiLU()
    # ])
    # combo = combo_getter.get()
    #
    # x = torch.randn(3, 4)
    # y = combo(x)
    # print(f"Linear combo output shape: {y.shape}")
    # print(f"Linear combo name: {combo.name}")
    # print(f"Linear combo weights: {combo.get_weights()}")

    combo = LinearCombinationActivators(activators=['gelu', 'silu'], chaos_variants_to_add=['lorenz', 'logistic'], use_only_chaos=True)
    print("Combo name:", combo.name)
    print("Combo weights (str):", combo.get_weights())
    print("Combo weights (dict):", combo.get_weights_dict())
