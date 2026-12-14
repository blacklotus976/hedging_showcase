import ccxt
import pandas as pd
import time
from datetime import datetime

# Set up Binance API
binance = ccxt.binance()

# Function to fetch historical data
def fetch_data(symbol, timeframe, limit=200):
    ohlcv = binance.fetch_ohlcv(symbol, timeframe, limit=limit)
    df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df.set_index('timestamp', inplace=True)
    return df

# Function to calculate RSI
def calculate_rsi(data, window=14):
    delta = data['close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=window).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    return rsi

# Function to calculate MACD
def calculate_macd(data, short_period=12, long_period=26, signal_period=9):
    exp1 = data['close'].ewm(span=short_period, adjust=False).mean()
    exp2 = data['close'].ewm(span=long_period, adjust=False).mean()
    macd = exp1 - exp2
    signal = macd.ewm(span=signal_period, adjust=False).mean()
    histogram = macd - signal
    return macd, signal, histogram

# Function to calculate Bollinger Bands
def calculate_bollinger_bands(data, window=20, num_std=2):
    sma = data['close'].rolling(window=window).mean()
    std = data['close'].rolling(window=window).std()
    upper_band = sma + num_std * std
    lower_band = sma - num_std * std
    return upper_band, lower_band

# Function to generate signals
def generate_signals(df):
    df['rsi'] = calculate_rsi(df)
    df['macd'], df['macd_signal'], df['macd_histogram'] = calculate_macd(df)
    df['upper_band'], df['lower_band'] = calculate_bollinger_bands(df)

    signals = []
    i = len(df) - 1  # Fetch the latest row index
    print(f"rsi->{df['rsi'].iloc[i]} -- macd->{df['macd_histogram'].iloc[i]} -- lower bb->{df['lower_band'].iloc[i]} -- upper bb->{df['upper_band'].iloc[i]} -- close->{df['close'].iloc[i]}")
    #TODO: DERIVATIVE MACD
    if df['rsi'].iloc[i] < 30 and df['macd_histogram'].iloc[i] > 0 and df['close'].iloc[i] < df['lower_band'].iloc[i]:
        signal = 'BUY'
        target = (df['upper_band'].iloc[i]+df['lower_band'].iloc[i])/2 * 4 / 5
        stoploss = df['lower_band'].iloc[i]
    elif df['rsi'].iloc[i] > 70 and df['macd_histogram'].iloc[i] < 0 and df['close'].iloc[i] > df['upper_band'].iloc[i]:
        signal = 'SELL'
        target = (df['upper_band'].iloc[i]+df['lower_band'].iloc[i])/2 * 4 / 5
        stoploss = df['upper_band'].iloc[i]
    else:
        signal = 'HOLD'
        target = None
        stoploss = None

    signals.append({
        'timestamp': df.index[i],
        'signal': signal,
        'target': target,
        'stoploss': stoploss
    })

    return signals

# Main loop to continuously fetch data and generate signals
ITERATOR = 0
COINS = ['TRX/USDT', 'XTZ/USDT', 'RLC/USDT','JST/USDT', 'RUNE/USDT','AUDIO/USDT', 'IDEX/USDT', 'PERP/USDT','1INCH/USDT', 'LINA/USDT', 'GTC/USDT',  'KLAY/USDT']
while True:

    # Fetch latest data
    print("=============================================================================================================\n")
    for coin in COINS:


        # Generate signals
        data = fetch_data(coin, '1m', 100)

        now = datetime.now()
        current_time = now.strftime("%H:%M:%S")

        print("\n"+current_time)
        print("checking coin: {}".format(coin))
        signals = generate_signals(data)
        print(signals)  # Print the current signal

    print("check ended, gonna wait a minute")
    print("=============================================================================================================\n")
    time.sleep(60)  # Sleep for 1 minute (adjust as needed for your timeframe)

