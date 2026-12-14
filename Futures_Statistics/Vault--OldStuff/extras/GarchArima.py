import time
import warnings

# Suppress all warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import ccxt
from datetime import datetime, timedelta
from statsmodels.tsa.arima.model import ARIMA
from arch import arch_model


# Function to get historical data using ccxt
def get_crypto_data(exchange, symbol, timeframe, limit):
    since = exchange.parse8601((datetime.utcnow() - timedelta(minutes=limit)).isoformat())
    ohlcv = exchange.fetch_ohlcv(symbol, timeframe, since, limit)
    data = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    data['timestamp'] = pd.to_datetime(data['timestamp'], unit='ms')
    return data.set_index('timestamp')['close']


# Define the trading strategy
def trading_strategy(data, leverage, roi_target, stop_loss_factor):
    # Step 1: Fit ARIMA model to the data
    arima_order = (5, 1, 0)  # Adjust ARIMA parameters as needed
    arima_model = ARIMA(data, order=arima_order)
    arima_fit = arima_model.fit()

    # Step 2: Get ARIMA residuals
    residuals = arima_fit.resid

    # Step 3: Fit GARCH model to the residuals
    garch_model = arch_model(residuals, vol='Garch', p=1, q=1)
    garch_fit = garch_model.fit(disp='off')

    # Step 4: Forecast using ARIMA and GARCH models
    arima_forecast = arima_fit.forecast(steps=1)[0]
    garch_forecast = garch_fit.forecast(horizon=1)
    expected_volatility = np.sqrt(garch_forecast.variance.values[-1, :][0])

    # Step 5: Generate trading signal based on ARIMA forecast and volatility
    if arima_forecast > data[-1] + roi_target * data[-1]:
        signal = 'Buy'
        target_price = data[-1] + roi_target * data[-1]
        stop_loss_price = data[-1] - stop_loss_factor * expected_volatility
    elif arima_forecast < data[-1] - roi_target * data[-1]:
        signal = 'Sell'
        target_price = data[-1] - roi_target * data[-1]
        stop_loss_price = data[-1] + stop_loss_factor * expected_volatility
    else:
        signal = 'Hold'
        target_price = None
        stop_loss_price = None

    return signal, target_price, expected_volatility, stop_loss_price


# Main function
def main():
    symbol = 'BTC/USDT'
    timeframe = '1m'
    limit = 1000  # Number of candles to fetch
    leverage = 30  # Leverage for the trading strategy
    roi_target = 0.05  # ROI target (5%)
    stop_loss_factor = 1.5  # Multiplier for stop-loss based on volatility

    # Initialize ccxt exchange
    exchange = ccxt.binance()


    while True:
        time.sleep(30)
        # Get historical data
        data = get_crypto_data(exchange, symbol, timeframe, limit)

        # Apply trading strategy
        signal, target_price, expected_volatility, stop_loss_price = trading_strategy(data, leverage, roi_target,
                                                                                      stop_loss_factor)

        print(f"Trading Signal: {signal}")
        if target_price:
            print(f"Target Price: {target_price:.2f}")
        if stop_loss_price:
            print(f"Stop-Loss Price: {stop_loss_price:.2f}")
        print(f"Expected Volatility: {expected_volatility:.2f}")


if __name__ == "__main__":
    main()