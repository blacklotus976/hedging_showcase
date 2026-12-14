import ccxt
import pandas as pd
import matplotlib.pyplot as plt
import pmdarima as pm
from Futures_Statistics.Services import UiUiTheAnalyser as uiui

# Initialize the exchange
exchange = ccxt.binance()

# Fetch BTC/USDT 1-minute candlestick data
# ohlcv = exchange.fetch_ohlcv('BTC/USDT', timeframe='1m', limit=1000)
ohlcv = uiui.fetch_ohlcv('BTC/USDT', timeframe='1m', hours=12)
# Convert to DataFrame
df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
df.set_index('timestamp', inplace=True)

# We'll use the 'close' prices for ARIMA modeling
data = df['close']

#Fit ARIMA model
model = pm.auto_arima(data, start_p=1, start_q=1,
                      test='adf',       # use adftest to find optimal 'd'
                      max_p=3, max_q=3, # maximum p and q
                      m=1,              # frequency of series
                      d=None,           # let model determine 'd'
                      seasonal=False,   # No Seasonality
                      start_P=0,
                      D=0,
                      trace=True,
                      error_action='ignore',
                      suppress_warnings=True,
                      stepwise=True)

# Example parameter tuning
# model = pm.auto_arima(data, start_p=1, start_q=1,
#                       test='adf',       # use adftest to find optimal 'd'
#                       max_p=3, max_q=3, # maximum p and q
#                       m=1440,           # frequency of series for daily seasonality
#                       d=None,           # let model determine 'd'
#                       seasonal=True,    # Enable Seasonality
#                       start_P=0,
#                       D=0,
#                       trace=True,
#                       error_action='ignore',
#                       suppress_warnings=True,
#                       stepwise=True)

# Print model summary
print(model.summary())




model.plot_diagnostics(figsize=(7,5))
plt.show()

# Forecast
n_periods = 30
fc, confint = model.predict(n_periods=n_periods, return_conf_int=True)
index_of_fc = pd.date_range(start=data.index[-1], periods=n_periods+1, freq='T')[1:]

# make series for plotting purpose
fc_series = pd.Series(fc, index=index_of_fc)
lower_series = pd.Series(confint[:, 0], index=index_of_fc)
upper_series = pd.Series(confint[:, 1], index=index_of_fc)

# Plot
plt.figure(figsize=(10,5))
plt.plot(data, label='Observed')
plt.plot(fc_series, color='darkgreen', label='Forecast')
plt.fill_between(lower_series.index,
                 lower_series,
                 upper_series,
                 color='k', alpha=.15)
plt.legend()
plt.title("BTC/USDT Price Forecast for Next 10 Minutes")
plt.show()

# Print the price estimation for the next 10 minutes
print("Price Estimation for the Next 10 Minutes:")
for i, (time, price) in enumerate(fc_series.items()):
    print(f"Minute {i+1} ({time}): {price:.2f} USD")

