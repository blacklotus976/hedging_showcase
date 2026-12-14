import numpy as np
from sklearn.preprocessing import MinMaxScaler
import xgboost as xgb
import torch
import torch.nn as nn
import torch.optim as optim
from sklearn.utils import shuffle

class TSMixerBlock(nn.Module):
    def __init__(self, seq_len, num_features, hidden_dim):
        super(TSMixerBlock, self).__init__()
        self.temporal_mlp = nn.Sequential(
            nn.Linear(seq_len, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, seq_len)
        )
        self.feature_mlp = nn.Sequential(
            nn.Linear(num_features, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, num_features)
        )

    def forward(self, x):
        x = x + self.temporal_mlp(x.transpose(1, 2)).transpose(1, 2)  # Temporal mixing
        x = x + self.feature_mlp(x)  # Feature mixing
        return x

class TSMixer(nn.Module):
    def __init__(self, seq_len, num_features, hidden_dim=64, num_layers=4):
        super(TSMixer, self).__init__()
        self.mixers = nn.Sequential(*[TSMixerBlock(seq_len, num_features, hidden_dim) for _ in range(num_layers)])
        self.fc_out = nn.Linear(num_features, 1)  # Predicting next % change

    def forward(self, x):
        x = self.mixers(x)
        return self.fc_out(x[:, -1, :])  # Predict on the last time step

def train_tsmixer_model(dfs, window_size, window_sizes=[12,18,24,36,48], accepted_range=None, epochs=30, lr=0.0005):
    """
    Trains an LSTM model on percentage moves of close prices using a sliding window approach with Attention.
    """
    X_samples = []
    y_samples = []
    accepted = 0
    denied = 0

    min_len = min([len(df) for df in dfs])
    for df in (dfs):
        for i in range(window_size + 1, min_len - len(window_sizes) - 1, int(window_size / 2)):
            window_df = df.iloc[i - window_size - 1:i]
            first_price = window_df['close'].iloc[0]

            first_row = window_df.iloc[0]
            # Normalize all features with the value of the first row
            for column in window_df.columns:
                if column not in ['coin', 'open', 'high', 'low', 'volume', 'timestamp', 'close']:
                    window_df[column] = (window_df[column] - first_row[column]) / first_row[column] * 100

            window_df['pct_change'] = (window_df['close'] - first_price) / first_price * 100

            if accepted_range is not None:
                if any(x > accepted_range[-1] or x < accepted_range[0] for x in window_df['pct_change'].values.tolist()):
                    denied += 1
                    continue
            else:
                accepted += 1
            window_df = window_df.drop(window_df.index[0])

            x_sample_df = window_df.drop(columns=['coin', 'open', 'high', 'low', 'volume', 'timestamp', 'close'])
            X_samples.append(x_sample_df.values)

            if window_size == window_sizes[0]:
                y_samples.append((df['close'].iloc[i] - first_price) / first_price * 100)
            elif window_size == window_sizes[1]:
                y_samples.append((df['close'].iloc[i + 1] - first_price) / first_price * 100)
            elif window_size == window_sizes[2]:
                y_samples.append((df['close'].iloc[i + 2] - first_price) / first_price * 100)
            elif window_size == window_sizes[3]:
                y_samples.append((df['close'].iloc[i + 3] - first_price) / first_price * 100)
            elif window_size == window_sizes[4]:
                y_samples.append((df['close'].iloc[i + 4] - first_price) / first_price * 100)

    X_data = np.array(X_samples)
    y_data = np.array(y_samples).reshape(-1, 1)
    X_data, y_data = shuffle(X_data, y_data, random_state=42)

    X_scaler = MinMaxScaler(feature_range=(0, 1))
    Y_scaler = MinMaxScaler(feature_range=(0, 1))
    X_data = X_scaler.fit_transform(X_data.reshape(-1, X_data.shape[2])).reshape(X_data.shape)
    y_data = Y_scaler.fit_transform(y_data)

    X_data, y_data = torch.tensor(X_data, dtype=torch.float32), torch.tensor(y_data, dtype=torch.float32)

    model = TSMixer(window_size, X_data.shape[2])
    optimizer = optim.Adam(model.parameters(), lr=lr)
    loss_fn = nn.MSELoss()

    for epoch in range(epochs):
        model.train()
        optimizer.zero_grad()
        output = model(X_data)
        loss = loss_fn(output, y_data)
        loss.backward()
        optimizer.step()
        if epoch % 5 == 0:
            print(f'Epoch {epoch}, Loss: {loss.item()}')

    tft_predictions = model(X_data).detach().numpy().flatten().reshape(-1, 1)
    xgb_model = xgb.XGBRegressor(objective='reg:squarederror', n_estimators=100, learning_rate=0.001)
    xgb_model.fit(tft_predictions, y_data.numpy().ravel())

    return model, X_scaler, Y_scaler, xgb_model


def predict_tsmixer(model, xgb_model, X_input, y_scaler):
    X_input = torch.tensor(X_input, dtype=torch.float32)
    tide_pred = model(X_input).detach().numpy().flatten()[0]
    tide_pred_unscaled = y_scaler.inverse_transform(np.array([[tide_pred]])).flatten()[0]

    xgb_pred = xgb_model.predict(np.array([[tide_pred]]))[0]
    xgb_pred_unscaled = y_scaler.inverse_transform(np.array([[xgb_pred]])).flatten()[0]

    return tide_pred_unscaled, xgb_pred_unscaled

def predict(df, model, xgb_model, XSCALER, YSCALER, window_size=24, debug_statements=False):
    df = df.drop(columns=['coin', 'open', 'high', 'low', 'close', 'volume', 'timestamp'], errors='ignore')
    features = df.values
    if len(features) < window_size:
        raise ValueError(f"Not enough data to create a window of size {window_size}. Available data size: {len(features)}")

    input_data = features[-window_size:].reshape((1, window_size, features.shape[1]))
    input_data = XSCALER.transform(input_data.reshape(-1, input_data.shape[2])).reshape(input_data.shape)

    if debug_statements:
        print(f'Using input: {input_data}')

    tide_pred_unscaled,   = predict_tsmixer(model, xgb_model, input_data, YSCALER)

    if debug_statements:
        print(f'TiDE prediction (unscaled): {tide_pred_unscaled}')
        print(f'XGBoost prediction (unscaled): {xgb_pred_unscaled}')

    return tide_pred_unscaled, xgb_pred_unscaled