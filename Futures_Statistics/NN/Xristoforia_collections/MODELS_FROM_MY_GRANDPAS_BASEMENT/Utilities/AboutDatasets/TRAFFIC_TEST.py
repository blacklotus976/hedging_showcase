# data_traffic.py
import numpy as np
import h5py
import pandas as pd


def prepare_traffic(seq_len=24, target_col=0, n_features=10, meta_dim=10):
    # Download METR-LA from https://drive.google.com/open?id=10FOTa6HXPqX8Pf5WRoRwcFnW9BrNZEIX
    # Place 'metr-la.h5' in the working directory
    with h5py.File('metr-la.h5', 'r') as f:
        data = f['df'][:]  # shape (34272, 207)

    # Use first n_features as features, target is first column
    features = data[:, :n_features]  # (time, n_features)
    target = data[:, target_col]  # (time,)

    # Date range for METR-LA: 2012-03-01 to 2012-06-30, 5-min intervals
    n_steps = features.shape[0]
    start = pd.Timestamp('2012-03-01 00:00:00')
    date_range = pd.date_range(start, periods=n_steps, freq='5T')

    # Meta features
    hour = date_range.hour.values / 24.0
    dayofweek = date_range.dayofweek.values / 7.0
    month = date_range.month.values / 12.0
    minute = date_range.minute.values / 60.0

    mf = np.column_stack([
        np.sin(2 * np.pi * hour),
        np.cos(2 * np.pi * hour),
        np.sin(2 * np.pi * dayofweek),
        np.cos(2 * np.pi * dayofweek),
        np.sin(2 * np.pi * month),
        np.cos(2 * np.pi * month),
        np.sin(2 * np.pi * minute),
        np.cos(2 * np.pi * minute),
        np.ones(n_steps),
        np.zeros(n_steps)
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