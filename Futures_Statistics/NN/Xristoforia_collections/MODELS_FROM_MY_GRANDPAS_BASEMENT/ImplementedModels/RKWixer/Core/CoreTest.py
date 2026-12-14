import sys
# sys.stdout.reconfigure(line_buffering=True)  # Python 3.7+
import sys

import pytorch_lightning as pl
import numpy as np
import torch
from sklearn.preprocessing import StandardScaler

from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCallbacks.CallbacksCollection import \
    NaNDetectionCallback, NaNDetectorCallback, WeightsAndLossesCSVLogger

torch.autograd.set_detect_anomaly(True)
from torch import nn

from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.ImplementedModels.NormalTrainingWithHeavyDataset import \
    CustomArrayDataset, custom_collate
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.ImplementedModels.RKWixer.Core.RKWixerTSMixerWrappers import \
    CustomTSMixerModule, RKWixer
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutActivations import \
    ActivationsCollection

from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCoreLogics.HybridCoreDataClass import \
    HybridConfigDataClass, ScaleOptimizerConfig
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCoreLogics.StableMoEOptimizerforHybridMixerCore import \
    StableMoEScaleOptimizer
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.HyperCore import \
    UniversalLinear


# Create hybrid config for "original" mode (no splitting)
scale_cfg = ScaleOptimizerConfig(
    warmup_pct=0.0,                # no warmup – start immediately
    scale_lr_factor=5.0,          # logits learn 10x faster than rest
    entropy_lambda=0.1,
    diversity_lambda=0.1,          # encourage experts to be different
    budget_lambda=0.01,             # strong penalty for deviating from budget
    grad_clip=1.0
)

hybrid_config = HybridConfigDataClass(
    expert_list="all",          # use all registered architectural cores
    mode="original",            # full hidden_size for default mixer and each expert
    user_optimizer_wrapper=StableMoEScaleOptimizer,  # pass the class, not an instance
    scale_optimizer_cfg=scale_cfg
)
# hybrid_config = HybridConfigDataClass(
#     expert_list="all",   # includes all stable experts from registry
#     mode="split unequal",
#     fractions={
#         "GRU": 0.10,
#         "TFT_GRN": 0.10,
#         "NBEATS": 0.15,
#         "NHiTS": 0.15,
#         "TiDE": 0.15,
#         "Transformer": 0.15,
#         "xLSTM": 0.10,
#         "Default": 0.10,          # remainder – must sum to 1.0
#     }
# )
# Last training loss: 0.6307332515716553
# Last validation loss: 1.3177350759506226
# ----- 1. synthetic data -----
DATASET_NAME = 'electricity'#now doing elctricityhypercores, then we have solar all but base then we do the videos.
CONFIG_NAME = "full"
if DATASET_NAME == 'random':
    n_train, n_val = 100, 10
    seq_len, n_features = 10, 10
    output_dim = 1
    meta_dim = 10

    X_train = np.random.randn(n_train, seq_len, n_features).astype(np.float32)
    Y_train = np.random.randn(n_train, output_dim).astype(np.float32)     # single‑value target per sample
    MF_train = np.random.randn(n_train, meta_dim).astype(np.float32)

    X_val = np.random.randn(n_val, seq_len, n_features).astype(np.float32)
    Y_val = np.random.randn(n_val, output_dim).astype(np.float32)
    MF_val = np.random.randn(n_val, meta_dim).astype(np.float32)
elif DATASET_NAME == 'electricity':
    from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutDatasets.ELECTRICITY_TEST import prepare_electricity

    X_train, Y_train, MF_train, X_val, Y_val, MF_val = prepare_electricity(
        seq_len=24, target_col=0, n_features=10, meta_dim=10
    )
    seq_len = 24
    n_features = X_train.shape[2]  # should be 10
    output_dim = 1
    meta_dim = MF_train.shape[1]  # should be 10

elif DATASET_NAME == 'solar':
    from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutDatasets.SOLAR_TEST import prepare_solar

    X_train, Y_train, MF_train, X_val, Y_val, MF_val = prepare_solar(
        seq_len=24, target_col='OT', n_features=7, meta_dim=10
    )
    seq_len = 24
    n_features = X_train.shape[2]
    output_dim = 1
    meta_dim = MF_train.shape[1]

elif DATASET_NAME == 'traffic':
    from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutDatasets.TRAFFIC_TEST import prepare_traffic

    X_train, Y_train, MF_train, X_val, Y_val, MF_val = prepare_traffic(
        seq_len=24, target_col=0, n_features=10, meta_dim=10
    )
    seq_len = 24
    n_features = X_train.shape[2]
    output_dim = 1
    meta_dim = MF_train.shape[1]

scaler_y = StandardScaler()
Y_train = scaler_y.fit_transform(Y_train.reshape(-1, 1)).astype(np.float32).reshape(-1, 1)
Y_val = scaler_y.transform(Y_val.reshape(-1, 1)).astype(np.float32).reshape(-1, 1)

activation_to_use = ActivationsCollection.LinearCombinationActivators(activators=['gelu', 'leakyrelu', 'mish', 'hardswish'], chaos_variants_to_add=[], use_only_chaos=False)
activation_to_use._add_activator('gelu')
import torch
from torch import nn

class MyBilinearLayer(nn.Module):
    """Single bilinear transform, just to verify custom-layer injection."""
    def __init__(self, in_features, out_features):
        super().__init__()
        self.bilinear = nn.Bilinear(in_features, in_features, out_features)

    def forward(self, x):
        return self.bilinear(x, x)

class MyCustomOutputLayer(nn.Module):
    """A tiny MLP that respects in_features -> out_features."""
    def __init__(self, in_features, out_features):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(in_features, out_features),
            nn.Tanh()
        )

    def forward(self, x):
        return self.net(x)

class PrintGlobalMixLogitsCallback(pl.Callback):
    def on_train_epoch_start(self, trainer, pl_module):
        # Only print on main process (rank 0)
        if not trainer.is_global_zero:
            return
        epoch = trainer.current_epoch
        for name, mod in pl_module.named_modules():
            if isinstance(mod, UniversalLinear) and mod.mode == 'global':
                probs = torch.softmax(mod.mix_logits, dim=0)
                print(f"\n[Epoch {epoch}] UniversalLinear '{name}' mix probabilities:")
                experts = ['linear'] + mod.expert_names
                for exp, p in zip(experts, probs):
                    print(f"  {exp:12s}: {p.item():.4f}")
                break



model = RKWixer(
    input_chunk_length=seq_len,
    output_chunk_length=1,
    hidden_size=16,
    ff_size=16,
    n_blocks=1,
    dropout=0.2,
    n_epochs=50,                # tiny for testing
    activation=activation_to_use,  # test custom activation as nn.Module
    use_reversible_instance_norm=False,
    norm_type='LayerNorm'    ,
    optimizer_kwargs={
        "type": "adamw",
        "params": {"lr": 1e-3, "weight_decay": 1e-5},
        "lookahead": {"use": False},
        "scheduler": {"name": "none"}
    },
    # Hybrid mixer – request all available experts
    hybrid_core_config=hybrid_config,
    # LWSAWSL – custom expert dictionaries for fc_hist and fc_out
    use_custom_fc_hist=True,
    custom_fc_hist_params=['all', {
        'module': MyBilinearLayer,  # your custom class
        'nn_params': {'in_features': '__in_features', 'out_features': '__out_features'},
        'name': 'Bilinear'
    }],
    use_custom_fc_out=True,
    custom_fc_out_params=['all', {
        'module': MyCustomOutputLayer,
        'nn_params': {'in_features': '__in_features', 'out_features': '__out_features'},
        'name': 'CustomOut'
    }],

    batch_size=16,
    random_state=42,
    pl_trainer_kwargs={"accelerator": "cpu", "devices": 1, "precision": "bf16" if torch.cuda.is_bf16_supported() else "32", "callbacks": [WeightsAndLossesCSVLogger(csv_path=f"weights_{DATASET_NAME}_{CONFIG_NAME}.csv")],},
    # deep_layer_overwrite= {
    #     'mode': 'global',           # or 'instance'
    #     'verbose': True,
    # }
)



train_dataset = CustomArrayDataset(
    x_array=X_train, y_array=Y_train, mf_array=MF_train,
    set_for_predicting=False, x_as_static=None   # no static features in this test
)
val_dataset = CustomArrayDataset(
    x_array=X_val, y_array=Y_val, mf_array=MF_val,
    set_for_predicting=False, x_as_static=None
)

train_loader = torch.utils.data.DataLoader(train_dataset, batch_size=16, shuffle=True, collate_fn=custom_collate)
val_loader = torch.utils.data.DataLoader(val_dataset, batch_size=16, shuffle=False, collate_fn=custom_collate)

# ----- 4. train -----
from pytorch_lightning import Trainer

model.fit_from_dataset_custom(
    train_dataset=train_dataset,
    val_dataset=val_dataset,
    epochs=50,
    verbose=True,
    dataloader_kwargs={"batch_size": 16, "collate_fn": custom_collate},
)
print(activation_to_use.get_weights_dict())

print("✅ Training finished")

# ----- 5. predict with uncertainties -----
# Use a single test sample (just the first validation sample)
test_x = X_val[0:1]    # (1,10,10)
test_mf = MF_val[0:1]

predict_dataset = CustomArrayDataset(
    x_array=test_x, mf_array=test_mf, set_for_predicting=True, x_as_static=None
)
preds, mahal, entropies = model.predict(
    n=1, custom_dataset=predict_dataset, return_uncertainties=True
)

print("✅ Prediction returned")
print(f" Prediction shape: {preds.shape}")          # (1, output_chunk, output_dim) or (1, something)
print(f" Mahalanobis distance: {mahal}")           # scalar
print(f" Entropy (CE heads): {entropies}")          # None (since use_cross_entropy=False)

# ----- 6. verify no NaNs, model attributes -----
assert not np.isnan(preds).any(), "Predictions contain NaN"
assert mahal >= 0, "Negative Mahalanobis distance"
print("All sanity checks passed.")



