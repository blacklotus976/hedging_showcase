import numpy as np
import pandas as pd
from sklearn.metrics import mean_squared_error
from sklearn.model_selection import train_test_split
from tensorflow.keras import Sequential
import tensorflow as tf
import os
from tensorflow.keras.layers import LSTM, Dense
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
import ccxt

def load_model(filepath):
    if os.path.exists(filepath):
        model = tf.keras.models.load_model(filepath)
        print(f"[MODEL] Loaded model from '{filepath}'")
        return model
    else:
        print(f"[ERROR] No model found at '{filepath}'")
        return None

exchange = ccxt.binance()
util = utilities(exchange)
# Fetch and prepare training data



df_train, _ = util.fetch_ohlcv('BTC/USDT', '1m', "2024-04-01T00:00:00Z", "2024-08-01T23:59:00Z")
df_train = df_train.drop(columns=['timestamp'])
df_train = df_train.astype(np.float32)

# Prepare training data
timesteps = 300  # Number of time steps (5 hours of 1m data)
n_features = df_train.shape[1]  # Number of features

# Create sequences for training
X_train = []
y_train = []

for i in range(timesteps, len(df_train) - 60):
    X_train.append(df_train.iloc[i - timesteps:i].values)
    y_train.append(df_train['close'].iloc[i + 60])

X_train = np.array(X_train)
y_train = np.array(y_train)

# Split data into training and validation sets
X_train, X_val, y_train, y_val = train_test_split(X_train, y_train, test_size=0.2, random_state=42)

# Define the LSTM model
model = Sequential()
model.add(LSTM(50, activation='relu', input_shape=(timesteps, n_features)))
model.add(Dense(1))  # Output layer for single continuous value
model.compile(optimizer='adam', loss='mean_squared_error', metrics=['mean_squared_error'])

# Train the model
history = model.fit(X_train, y_train, epochs=50, batch_size=32, validation_data=(X_val, y_val), verbose=1)

# Save the trained model
model.save('lstm_model.h5')
print("Model saved as 'lstm_model.h5'")




timesteps = 300  # Number of time steps (5 hours of 1m data)
# Fetch and prepare backtest data
df_backtest, _ = util.fetch_ohlcv('BTC/USDT', '1m', "2023-11-01T00:00:00Z", "2023-11-02T00:00:00Z")
df_backtest = df_backtest.drop(columns=['timestamp'])
df_backtest = df_backtest.astype(np.float32)

# Check for NaNs in DataFrame
if df_backtest.isnull().values.any():
    print("NaNs found in df_backtest")
    df_backtest = df_backtest.dropna()  # Handle NaNs appropriately

# Prepare data for backtesting
X_backtest = []
y_backtest_actual = []

for i in range(timesteps, len(df_backtest) - 60):
    X_backtest.append(df_backtest.iloc[i - timesteps:i].values)
    y_backtest_actual.append(df_backtest['close'].iloc[i + 60])

X_backtest = np.array(X_backtest)
y_backtest_actual = np.array(y_backtest_actual)

# Load the trained model
#model = load_model('lstm_model.h5')

# Predict with the backtest data
y_backtest_pred = model.predict(X_backtest)

# Check for NaNs in predictions
if np.any(np.isnan(y_backtest_pred)):
    print("NaNs found in model predictions")

# Evaluate predictions
if not np.any(np.isnan(y_backtest_pred)) and not np.any(np.isnan(y_backtest_actual)):
    mse = mean_squared_error(y_backtest_actual, y_backtest_pred)
    print(f"Mean Squared Error (MSE) on Backtest Data: {mse:.4f}")

    # Print detailed prediction results and PnL
    print("Backtest Detailed Results:")
    for i in range(5):  # Adjust range for more or fewer entries
        entry_price = df_backtest['close'].iloc[timesteps + i]  # Price at the end of 5-hour period
        predicted_price = y_backtest_pred[i][0]
        actual_price = y_backtest_actual[i]

        # Calculate PnL
        if predicted_price > entry_price:  # Long position
            pnl = ((actual_price - entry_price) / entry_price) * 100
        else:  # Short position
            pnl = ((entry_price - actual_price) / entry_price) * 100

        # Print results
        print(
            f"Entry Price: {entry_price:.2f}, Predicted Price: {predicted_price:.2f}, Actual Price: {actual_price:.2f}, PnL: {pnl:.2f}%")
else:
    if np.any(np.isnan(y_backtest_pred)):
        print("NaNs found in model predictions")
    else:
        print("Cannot compute MSE or PnL due to NaNs in actual values.")

#model.save('lstm_model.h5')