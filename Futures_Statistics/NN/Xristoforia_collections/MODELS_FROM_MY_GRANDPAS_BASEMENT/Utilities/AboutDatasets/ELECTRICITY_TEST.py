# data_electricity.py
import numpy as np
import pandas as pd
import os
import requests
import zipfile
from io import BytesIO

def prepare_electricity(seq_len=24, target_col=0, n_features=10, meta_dim=10):
    # ------------------------------------------------------------
    # 1. Download / load the electricity dataset
    # ------------------------------------------------------------
    data_path = "electricity.csv"
    if not os.path.exists(data_path):
        print("Downloading Electricity dataset (≈ 38 MB)...")
        url = "https://archive.ics.uci.edu/ml/machine-learning-databases/00321/LD2011_2014.txt.zip"
        response = requests.get(url, stream=True)
        with zipfile.ZipFile(BytesIO(response.content)) as z:
            # The zip contains one file: "LD2011_2014.txt"
            with z.open("LD2011_2014.txt") as f:
                df = pd.read_csv(f, sep=";", decimal=",", header=0, index_col=0)
        # Save as CSV for next time
        df.to_csv(data_path)
    else:
        df = pd.read_csv(data_path, index_col=0)

    # df shape: (140256, 370)   rows = time steps, columns = clients
    # Convert to numpy float32
    data = df.values.astype(np.float32).T   # (370, 140256)

    # ------------------------------------------------------------
    # 2. Same processing as before
    # ------------------------------------------------------------
    # Use first n_features as features, target is first column (target_col)
    features = data[:n_features, :].T  # (time, n_features)
    target = data[target_col, :]       # (time,)

    # Create datetime index (2011-01-01 00:00:00, 15-min intervals)
    n_steps = features.shape[0]
    start = pd.Timestamp('2011-01-01 00:00:00')
    date_range = pd.date_range(start, periods=n_steps, freq='15T')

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
        X.append(features[i:i+seq_len])
        Y.append(target[i+seq_len])
        MF.append(mf[i+seq_len])
    X = np.array(X, dtype=np.float32)
    Y = np.array(Y, dtype=np.float32).reshape(-1, 1)
    MF = np.array(MF, dtype=np.float32)

    # Train/val split (70/20) – remaining 10% for test
    n_total = len(X)
    n_train = int(0.7 * n_total)
    n_val = int(0.2 * n_total)
    X_train, X_val = X[:n_train], X[n_train:n_train+n_val]
    Y_train, Y_val = Y[:n_train], Y[n_train:n_train+n_val]
    MF_train, MF_val = MF[:n_train], MF[n_train:n_train+n_val]

    return X_train, Y_train, MF_train, X_val, Y_val, MF_val