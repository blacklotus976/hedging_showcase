import pandas as pd
import ccxt
import pandas_ta as ta


def fetch_data(symbol, timeframe='1m', limit=599):
    exchange = ccxt.huobi()
    ohlcv = exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
    df = pd.DataFrame(ohlcv, columns=['timestamp', 'Open', 'High', 'Low', 'Close', 'Volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df.set_index('timestamp', inplace=True)
    return df


def generate_signals(data):
    # Calculate MACD
    macd = ta.macd(data['Close'], fast=34, slow=144, signal=9)
    data['macd_red'] = macd['MACD_34_144_9']
    data['macd_signal_blue'] = macd['MACDS_34_144_9']

    # Calculate RSI
    data['rsi'] = ta.rsi(data['Close'], length=14)

    # Calculate Bollinger Bands
    bollinger = ta.bbands(data['Close'], length=20, std=2.0)
    data['upper_band'] = bollinger['BBU_20_2.0']
    data['middle_band'] = bollinger['BBM_20_2.0']
    data['lower_band'] = bollinger['BBL_20_2.0']

    # Calculate Donchian Channel
    data['upper_dc'] = data['High'].rolling(window=20).max()
    data['lower_dc'] = data['Low'].rolling(window=20).min()

    return data


def analyze_signals(data):
    signals = pd.DataFrame(index=data.index)

    # MACD signals
    signals['macd_buy'] = (data['macd_red'] > data['macd_signal_blue'])
    signals['macd_sell'] = (data['macd_red'] < data['macd_signal_blue'])

    # RSI signals
    signals['rsi_overbought'] = (data['rsi'] > 70)
    signals['rsi_oversold'] = (data['rsi'] < 30)
    signals['rsi_middle'] = (data['rsi'] > 30) & (data['rsi'] < 70)

    # Bollinger Bands signals
    signals['bollinger_buy'] = data['Close'] < data['lower_band']
    signals['bollinger_sell'] = data['Close'] > data['upper_band']
    signals["bollinger_middle_line_buy"] = (data['middle_band'] < data['Close'])
    signals["bollinger_middle_line_sell"] = (data['middle_band'] > data['Close'])

    # Donchian Channel signals
    signals['donchian_buy'] = data['Close'] > data['upper_dc']
    signals['donchian_sell'] = data['Close'] < data['lower_dc']
    signals['donchian_buy_middle'] = data['Close'] > data['upper_dc']
    signals['donchian_sell_middle'] = data['Close'] < data['lower_dc']

    # Print only the last row of the signals DataFrame
    print(signals.iloc[-1])

    return signals


# Example Usage
symbol = 'BTC/USDT'
data = fetch_data(symbol)
data = generate_signals(data)
print(data.tail())  # Display the last few rows of the processed data
signals = analyze_signals(data)
