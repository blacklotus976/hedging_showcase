import numpy as np
import pandas as pd
from tensorflow.keras.layers import LSTM, Dense, Input, Dropout, Bidirectional, Attention
from sklearn.preprocessing import MinMaxScaler
from tensorflow.keras import Sequential, Model
import tensorflow as tf
import xgboost as xgb
from sklearn.utils import shuffle


class AttentionLayer(tf.keras.layers.Layer):
    def __init__(self):
        super(AttentionLayer, self).__init__()

    def call(self, inputs):
        query, value = inputs, inputs
        scores = tf.matmul(query, value, transpose_b=True)  # Self-attention
        scores = tf.nn.softmax(scores, axis=-1)
        return tf.matmul(scores, value)

def train_lstm_model(dfs, window_size, accepted_range=None, step=2, window_sizes=[12,18,24,36,48], debug_statements=False, epochs=30, batch_size=64, lr=0.0005):
    X_samples = []
    y_samples = []
    accepted = 0
    denied = 0
    min_len = min([len(df) for df in dfs])
    for df in (dfs):
        for i in range(window_size + 1, min_len - len(window_sizes) - 1, int(window_size / step)):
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

    x_scaler = MinMaxScaler(feature_range=(0, 1))
    y_scaler = MinMaxScaler(feature_range=(0, 1))
    X_data = x_scaler.fit_transform(X_data.reshape(-1, X_data.shape[2])).reshape(X_data.shape)
    y_data = y_scaler.fit_transform(y_data)

    # Define LSTM with Attention Model
    inputs = Input(shape=(window_size, X_data.shape[2]))
    lstm_out = Bidirectional(LSTM(64, return_sequences=True))(inputs)
    attention = AttentionLayer()(lstm_out)
    lstm_out2 = LSTM(32)(attention)
    drop = Dropout(0.2)(lstm_out2)
    output = Dense(1, activation='linear')(drop)

    model = Model(inputs, output)
    model.compile(optimizer='adam', loss='mse')
    model.fit(X_data, y_data, epochs=epochs, batch_size=batch_size, verbose=0)

    # Train XGBoost on LSTM predictions
    lstm_predictions = model.predict(X_data, verbose=0).flatten().reshape(-1, 1)
    xgb_model = xgb.XGBRegressor(objective='reg:squarederror', n_estimators=100, learning_rate=0.001)
    xgb_model.fit(lstm_predictions, y_data.ravel())  # XGBoost corrects LSTM predictions

    return model, x_scaler, y_scaler, xgb_model
def predict(df, model, xgb_model, XSCALER, YSCALER, window_size=24, debug_statements=False):


    # Drop unnecessary columns
    df = df.drop(columns=['coin', 'open', 'high', 'low', 'close', 'volume', 'timestamp'], errors='ignore')

    # Check if the first pct_change value is 0
    # if df['pct_change'].iloc[0] == 0:
    #     raise ValueError("Mismatch in pct_change values. The first pct_change value is 0.")

    # Drop the pct_change column for features
    # print('for predict we use fuel : \n{}'.format(df))
    features = df.values
    if len(features) < window_size:
        raise ValueError(f"Not enough data. Required: {window_size}, Available: {len(features)}")

    input_data = features[-window_size:].reshape((1, window_size, features.shape[1]))
    input_data = XSCALER.transform(input_data.reshape(-1, input_data.shape[2])).reshape(input_data.shape)

    if debug_statements:
        print(f'Using input: {input_data}')

    # Get LSTM Prediction (Scaled)
    lstm_pred_scaled = model.predict(input_data, verbose=0).flatten()[0]
    # print(f'LSTM prediction (scaled):', lstm_pred_scaled)
    # Inverse Transform LSTM Prediction
    lstm_pred_unscaled = YSCALER.inverse_transform(np.array([[lstm_pred_scaled]])).flatten()[0]
    # print(f'LSTM prediction (unscaled):', lstm_pred_unscaled)
    # XGBoost Correction (Uses Scaled LSTM Prediction)
    xgb_pred_scaled = xgb_model.predict(np.array([[lstm_pred_scaled]]))[0]
    # print(f'XGBoost prediction (scaled):', xgb_pred_scaled)
    # Inverse Transform XGBoost Prediction
    xgb_pred_unscaled = YSCALER.inverse_transform(np.array([[xgb_pred_scaled]])).flatten()[0]
    # print(f'XGBoost prediction (unscaled):', xgb_pred_unscaled)
    return lstm_pred_unscaled, xgb_pred_unscaled  # Return both LSTM and corrected XGBoost prediction

