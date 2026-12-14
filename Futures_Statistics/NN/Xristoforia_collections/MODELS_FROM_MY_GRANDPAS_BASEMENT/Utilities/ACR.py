from torch import nn

from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCoreLogics.NeuralODEAttempt import \
    ExpressiveNeuralODEExpert
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCoreLogics.ReadyModelsCores.FEDFormerCoreApproach import \
    FourierAttentionExpert
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCoreLogics.ReadyModelsCores.NHitsBorrowedPoolingModule import \
    NHiTSExpert
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCoreLogics.ReadyModelsCores.NbeatsBorrowedTrendBlock import \
    NBEATSExpert
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCoreLogics.ReadyModelsCores.TFTBorrowedGatedResidualNetwork import \
    TFTGRNExpert
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCoreLogics.ReadyModelsCores.TiDEBorrowedCore import \
    TiDECoreExpert
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCoreLogics.ReadyModelsCores.TransformerBorrowedCore import \
    TransformerCoreExpert
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCoreLogics.ReadyModelsCores.xLSTM import \
    xLSTMCoreExpert


ARCHITECTURAL_CORES_REGISTRY = {
    'GRU': {
        'class': nn.GRU,
        'params': {
            'input_size': 'hidden_size',
            'hidden_size': 'hidden_size',
            'batch_first': True,
            'num_layers': 1,          # could be made configurable, keep fixed for now
        },
        'stateful': True,
        'use_x_static': False
    },
    'NeuralODE': {
        'class': ExpressiveNeuralODEExpert,
        'params': {
            'hidden_size': 'hidden_size'
        },
        'stateful': False,
        'use_x_static': False
    },
    'TFT_GRN': {
        'class': TFTGRNExpert,
        'params': {
            'hidden_size': 'hidden_size',
            'dropout': 'dropout',
            'static_cov_dim': 'static_cov_dim',   # ← now dynamic, from cfg
        },
        'stateful': False,
        'use_x_static': True   # always True, expert decides based on dimension
    },
    'NBEATS': {
        'class': NBEATSExpert,
        'params': {
            'hidden_size': 'hidden_size',
            'prediction_length': 'prediction_length',
            'activation': 'activation',
            'dropout': 'dropout',
            # sensible fixed defaults
            'g_type': 'GENERIC',
            'num_layers': 'num_blocks',   # use num_blocks for layers to encourage deeper variants
            'layer_width': 'ff_size',     # use ff_size for layer width to encourage wider variants
            'expansion_coefficient_dim': 5,
            'TEST_ACTIVATION_PASS':False
        },
        'stateful': False,
        'use_x_static': False
    },
    'NHiTS': {
        'class': NHiTSExpert,
        'params': {
            'hidden_size': 'hidden_size',
            'prediction_length': 'prediction_length',
            'activation': 'activation',
            'dropout': 'dropout',
            'pooling_kernel_size': 2,
            'n_freq_downsample': 1,
            'num_layers': 'num_blocks',   # use num_blocks for layers to encourage deeper variants
            'layer_width': 'ff_size',     # use ff_size for layer width to encourage wider variants
            'MaxPool1d': True,
            'TEST_ACTIVATION_PASS':False
        },
        'stateful': False,
        'use_x_static': False
    },
    'FOURIER_ATTN': {
        'class': FourierAttentionExpert,
        'params': {
            'hidden_size': 'hidden_size',       # pulled from cfg
            'modes': 32,                        # fixed, but can be made cfg‑ref later
            'n_heads': 1,                       # single head by default
            'mode_select_method': 'random',     # could be a string literal
        },
        'stateful': False,
        'use_x_static': False
    },
    # 'ComplexGRU': {
    #     'class': ComplexGRUExpert,
    #     'params': {
    #         'hidden_size': 'hidden_size',
    #         'num_layers': 2,
    #         'bidirectional': True
    #     },
    #     'stateful': False,
    #     'use_x_static': False
    # },
    # 'S4': {
    #     'class': S4Expert,
    #     'params': {
    #         'hidden_size': 'hidden_size',
    #         'd_state': 64,
    #         'd_model': 'hidden_size',    # same size
    #         'n_layers': 2,
    #         'l_max': 'prediction_length' # important: sequence length
    #     },
    #     'stateful': False,
    #     'use_x_static': False
    # },
    # 'GRUD': {
    #     'class': GRUDWrapper,
    #     'params': {
    #         'input_size': 'hidden_size',
    #         'hidden_size': 'hidden_size',
    #         'X_mean': None,          # user MUST supply this if needed, or compute from data
    #     },
    #     'stateful': False,           # GRU_D outputs one final state, could be True if you adapt it
    #     'use_x_static': False
    # },
    # 'PatchTST': {
    #     'class': PatchTSTCoreExpert,
    #     'params': {
    #         'hidden_size': 'hidden_size',
    #         'prediction_length': 'prediction_length',
    #         'dropout': 'dropout',
    #         'activation': 'activation',   # will be resolved to nn.Module or string
    #         'nhead': 4,
    #         'dim_feedforward': 128,
    #         'num_encoder_layers': 2,
    #         'norm_first': False,
    #         'scaling': 'mean',
    #     },
    #     'stateful': False,
    #     'use_x_static': False
    # },
    'TiDE': {
        'class': TiDECoreExpert,
        'params': {
            'hidden_size': 'hidden_size',
            'prediction_length': 'prediction_length',
            'dropout': 'dropout',
            'num_encoder_layers': 2,
            'num_decoder_layers': 2,
            'nr_params': 'nr_params',  # pass through from mixer cfg to allow meta-learning of output distribution if desired
        },
        'stateful': False,
        'use_x_static': False
    },
    'Transformer': {
        'class': TransformerCoreExpert,
        'params': {
            'hidden_size': 'hidden_size',
            'prediction_length': 'prediction_length',
            'dropout': 'dropout',
            'activation': 'activation',
            'd_model': 'hidden_size',
            'dim_feedforward': 'ff_size',  # use mixer's ff_size
            'nhead': 4,
            'num_encoder_layers': 'num_blocks',  # follow mixer depth
            'num_decoder_layers': 'num_blocks',
            'TEST_ACTIVATION_PASS': False           # special flag to test if custom activation is properly passed through
        },
        'stateful': False,
        'use_x_static': False
    },
    'xLSTM': {
        'class': xLSTMCoreExpert,
        'params': {
            'hidden_size': 'hidden_size',            # → cfg['hidden_size']
            'prediction_length': 'prediction_length', # → cfg['prediction_length']
            'dropout': 'dropout',                     # → cfg['dropout']
            'num_layers': 'num_blocks',               # → cfg['num_blocks'] (if you want layers=blocks)
            'xlstm_type': 'slstm',                    # literal value, not in cfg → kept as is
        },
        'stateful': False,
        'use_x_static': False
    },
}
# Remove None entries
ARCHITECTURAL_CORES_REGISTRY = {k: v for k, v in ARCHITECTURAL_CORES_REGISTRY.items() if v is not None}
