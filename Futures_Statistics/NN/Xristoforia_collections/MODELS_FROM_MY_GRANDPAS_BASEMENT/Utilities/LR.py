import torch
import torch.nn as nn

# Import your custom layers (adjust paths as needed)
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCoreLogics.ComplexLayer import RealToComplexToRealLayer
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCoreLogics.MoebiusLayer import RealToComplexToMobiusToReal
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCoreLogics.Uncertainty import Uncertainty
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCoreLogics.SWIGLU import SwiGLU


# ----- Custom layers defined locally (Conv1d, MultiheadAttention, Spiking) -----
class Conv1dTimeExpert(nn.Module):
    def __init__(self, hidden_size):
        super().__init__()
        self.conv = nn.Conv1d(hidden_size, hidden_size, kernel_size=3, dilation=2, padding='same')
    def forward(self, x):
        x = x.transpose(1, 2)
        x = self.conv(x)
        return x.transpose(1, 2)

class MultiheadAttentionWrapper(nn.Module):
    def __init__(self, embed_dim, num_heads=4, batch_first=True):
        super().__init__()
        # Find a valid num_heads that divides embed_dim
        if embed_dim % num_heads != 0:
            valid = num_heads
            while valid > 1 and embed_dim % valid != 0:
                valid -= 1
            if embed_dim % valid != 0:
                valid = 1
            print(f"⚠️  Attention: adjusted num_heads from {num_heads} to {valid} (embed_dim={embed_dim})")
            num_heads = valid
        self.attn = nn.MultiheadAttention(embed_dim, num_heads, batch_first=batch_first)

    def forward(self, x):
        return self.attn(x, x, x)[0]

class GLUGate(nn.Module):
    """Gated Linear Unit: Linear(in, 2*out) + GLU"""
    def __init__(self, in_features, out_features):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(in_features, 2 * out_features),
            nn.GLU(dim=-1)
        )
    def forward(self, x):
        return self.net(x)

class MLPBasic(nn.Module):
    """in -> 2*in -> GELU -> out"""
    def __init__(self, in_features, out_features):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(in_features, in_features * 2),
            nn.GELU(),
            nn.Linear(in_features * 2, out_features)
        )
    def forward(self, x):
        return self.net(x)

class ImputePath(nn.Module):
    """in -> GELU -> out"""
    def __init__(self, in_features, out_features):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(in_features, in_features),
            nn.GELU(),
            nn.Linear(in_features, out_features)
        )
    def forward(self, x):
        return self.net(x)

class MomentumMix(nn.Module):
    """Linear + Tanh"""
    def __init__(self, in_features, out_features):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(in_features, out_features),
            nn.Tanh()
        )
    def forward(self, x):
        return self.net(x)

try:
    import snntorch as snn
    from snntorch import surrogate
    HAS_SNN = True
except ImportError:
    HAS_SNN = False

class ResettableSpikingLeaky(nn.Module):
    def __init__(self, hidden_size):
        super().__init__()
        self.neuron = snn.Leaky(beta=0.9, spike_grad=surrogate.fast_sigmoid())
        self.register_buffer('_dummy', torch.tensor(0.))
    def forward(self, x):
        mem = torch.zeros_like(x[..., 0])
        spk, mem = self.neuron(x, mem)
        return spk.detach()


# ============================================================================
# Layer Registry
# ============================================================================
LAYERS_REGISTRY = {
    # --- Standard NN layers ---
    'Linear': {
        'class': nn.Linear,
        'params': {'in_features': '__in_features', 'out_features': '__out_features'}
    },
    'Identity': {
        'class': nn.Identity,
        'params': {}
    },
    'ReLU':     {'class': nn.ReLU,    'params': {}},
    'GELU':     {'class': nn.GELU,    'params': {}},
    'Tanh':     {'class': nn.Tanh,    'params': {}},
    'Sigmoid':  {'class': nn.Sigmoid, 'params': {}},
    'LeakyReLU':{'class': nn.LeakyReLU, 'params': {'negative_slope': 0.01}},
    'ELU':      {'class': nn.ELU,     'params': {}},
    'SELU':     {'class': nn.SELU,    'params': {}},
    'Softplus': {'class': nn.Softplus,'params': {}},
    'Softmax':  {'class': nn.Softmax, 'params': {'dim': -1}},
    # 'BiLinear':{
    #     'class': nn.Bilinear,
    #     'params': {'in1_features': '__in_features', 'in2_features': '__in_features', 'out_features': '__out_features'}
    # },
    'Dropout': {
        'class': nn.Dropout,
        'params': {'p': '__dropout'}
    },
    'LayerNorm': {
        'class': nn.LayerNorm,
        'params': {'normalized_shape': '__hidden_size'}
    },
    'BatchNorm1d': {
        'class': nn.BatchNorm1d,
        'params': {'num_features': '__hidden_size'}
    },

    # --- Convolutional (1D) ---
    'Conv1d': {
        'class': nn.Conv1d,
        'params': {
            'in_channels': '__hidden_size',
            'out_channels': '__hidden_size',
            'kernel_size': 3,
            'padding': 'same'
        }
    },
    'Conv1dTime': {   # your custom Conv1d that transposes
        'class': Conv1dTimeExpert,
        'params': {'hidden_size': '__hidden_size'}
    },

    # --- Attention wrapper ---
    'Attention': {
        'class': MultiheadAttentionWrapper,
        'params': {'embed_dim': '__hidden_size', 'num_heads': 4, 'batch_first': True}
    },

    # --- Custom advanced layers ---
    'SwiGLU': {
        'class': SwiGLU,
        'params': {'in_features': '__in_features', 'out_features': '__out_features'}
    },
    'Uncertainty': {
        'class': Uncertainty,
        'params': {'hidden_size': '__hidden_size'},
        # Uncertainty always outputs hidden_size; if out_features differs, LWSAWSL will append a Linear
        'out_proj': True
    },
    'Complex': {
        'class': RealToComplexToRealLayer,
        'params': {'hidden_size': '__hidden_size'},
        'out_proj': True
    },
    'Mobius': {
        'class': RealToComplexToMobiusToReal,
        'params': {'hidden_size': '__hidden_size'},
        'out_proj': True
    },
    'SpikingLeaky': {
        'class': ResettableSpikingLeaky,
        'params': {'hidden_size': '__hidden_size'}
    },

    # --- Compound layers (Sequential combos) ---
    'GLU_Gate': {
        'class': GLUGate,
        'params': {'in_features': '__in_features', 'out_features': '__out_features'}
    },
    'MLP_Basic': {
        'class': MLPBasic,
        'params': {'in_features': '__in_features', 'out_features': '__out_features'}
    },
    'ImputePath': {
        'class': ImputePath,
        'params': {'in_features': '__in_features', 'out_features': '__out_features'}
    },
    'MomentumMix': {
        'class': MomentumMix,
        'params': {'in_features': '__in_features', 'out_features': '__out_features'}
    },
}

# Clean up None entries
LAYERS_REGISTRY = {k: v for k, v in LAYERS_REGISTRY.items() if v is not None}