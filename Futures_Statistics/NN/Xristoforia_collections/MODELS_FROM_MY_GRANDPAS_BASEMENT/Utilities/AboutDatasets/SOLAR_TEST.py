# data_solar.py (using ETTh1 from Darts)
import numpy as np
import pandas as pd
from darts.datasets import ETTh1Dataset


def prepare_solar(seq_len=24, target_col='OT', n_features=None, meta_dim=10):
    series = ETTh1Dataset().load()
    df = series.to_dataframe()  # columns: HUFL, HULL, MUFL, MULL, LUFL, LULL, OT
    # Use all 7 features as inputs, target = 'OT' (oil temperature)
    if n_features is None:
        n_features = df.shape[1] - 1  # exclude target? Actually include all as features
    features = df.drop(columns=[target_col]).values[:, :n_features]  # (time, n_features)
    target = df[target_col].values  # (time,)

    # Date range already in index
    date_range = df.index

    hour = date_range.hour.values / 24.0
    dayofweek = date_range.dayofweek.values / 7.0
    month = date_range.month.values / 12.0
    # ETTh1 is hourly, no minute info
    mf = np.column_stack([
        np.sin(2 * np.pi * hour),
        np.cos(2 * np.pi * hour),
        np.sin(2 * np.pi * dayofweek),
        np.cos(2 * np.pi * dayofweek),
        np.sin(2 * np.pi * month),
        np.cos(2 * np.pi * month),
        np.ones(len(features)),
        np.zeros(len(features)),
        np.zeros(len(features)),
        np.zeros(len(features))
    ])[:, :meta_dim]

    # Sliding windows
    X, Y, MF = [], [], []
    for i in range(len(features) - seq_len):
        X.append(features[i:i + seq_len])
        Y.append(target[i + seq_len])
        MF.append(mf[i + seq_len])
    X = np.array(X, dtype=np.float32)
    Y = np.array(Y, dtype=np.float32).reshape(-1, 1)
    MF = np.array(MF, dtype=np.float32)

    n_total = len(X)
    n_train = int(0.7 * n_total)
    n_val = int(0.2 * n_total)
    X_train, X_val = X[:n_train], X[n_train:n_train + n_val]
    Y_train, Y_val = Y[:n_train], Y[n_train:n_train + n_val]
    MF_train, MF_val = MF[:n_train], MF[n_train:n_train + n_val]

    return X_train, Y_train, MF_train, X_val, Y_val, MF_val