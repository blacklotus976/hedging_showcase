from datetime import datetime, timedelta
import time
import seaborn as sns
import ccxt
import pandas as pd
import numpy as np
from matplotlib import pyplot as plt
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
import sqlite3
from Futures_Statistics.Wrappers import printf
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc

#TODO:upload db after building it correctly
# conn = sqlite3.connect("C:/Users/james/OneDrive/Υπολογιστής/Eloris/RKW.db")
# cursor = conn.cursor()

#set the exchange for the tests ran int his page
EXCHANGE = 'binance'
exchange_class = getattr(ccxt, EXCHANGE)
exchange = exchange_class({
    'enableRateLimit': True,  # required by the Manual
})
util = utilities(exchange)

#TODO: transfer to all ta combinations, this ain't something that special
def detect_head_and_shoulders(df, tolerance=0.02, min_head_height=0.03):
    """
    Detects the Head and Shoulders pattern in OHLC data.

    :param df: DataFrame containing 'high', 'low', and 'close' prices.
    :param tolerance: Float, the percentage tolerance for shoulder height similarity.
    :param min_head_height: Float, the minimum percentage height difference between the head and the shoulders.
    :return: DataFrame with 'head_and_shoulders' column (boolean) indicating pattern occurrence.
    """
    df['head_and_shoulders'] = False

    for i in range(2, len(df) - 3):  # Ensure we have enough data for the pattern
        # Extract potential shoulder, head, and right shoulder points
        left_shoulder_high = df['high'].iloc[i - 2]
        head_high = df['high'].iloc[i]
        right_shoulder_high = df['high'].iloc[i + 2]

        left_low = df['low'].iloc[i - 2]  # Neckline on left side
        right_low = df['low'].iloc[i + 2]  # Neckline on right side

        # Ensure head is significantly higher than the shoulders
        if head_high > left_shoulder_high and head_high > right_shoulder_high:
            shoulder_diff = abs(left_shoulder_high - right_shoulder_high) / head_high
            head_neck_diff = (head_high - max(left_low, right_low)) / head_high

            # Validate shoulder symmetry and minimum head-neck difference
            if shoulder_diff < tolerance and head_neck_diff > min_head_height:
                # Check price drops below neckline after right shoulder (confirmation)
                post_right_prices = df['close'].iloc[i + 2:i + 5]
                neckline = max(left_low, right_low)  # Taking the higher of the two lows

                if all(price < neckline for price in post_right_prices):
                    df.at[df.index[i], 'head_and_shoulders'] = True

    return df

#TODO: transfer to all ta combinations, this ain't something that special
def detect_triangle(df, tolerance=0.02):
    """
    Detects Ascending, Descending, and Symmetrical Triangles in OHLC data.

    :param df: DataFrame containing 'high' and 'low' prices.
    :param tolerance: Float, the percentage tolerance for defining converging lines.
    :return: DataFrame with boolean columns indicating pattern occurrence.
    """
    # Initialize columns
    df['ascending_triangle'] = False
    df['descending_triangle'] = False
    df['symmetrical_triangle'] = False

    for i in range(3, len(df) - 3):  # Ensure enough data for pattern detection
        highs = df['high'].iloc[i - 3:i + 1]
        lows = df['low'].iloc[i - 3:i + 1]

        # Check for ascending triangle (higher lows, flat highs)
        if np.isclose(highs.max(), highs.min(), atol=tolerance * highs.max()) and lows.is_monotonic_increasing:
            df.at[df.index[i], 'ascending_triangle'] = True

        # Check for descending triangle (lower highs, flat lows)
        elif np.isclose(lows.max(), lows.min(), atol=tolerance * lows.max()) and highs.is_monotonic_decreasing:
            df.at[df.index[i], 'descending_triangle'] = True

        # Check for symmetrical triangle (lower highs, higher lows)
        elif highs.is_monotonic_decreasing and lows.is_monotonic_increasing:
            df.at[df.index[i], 'symmetrical_triangle'] = True

    return df

#TODO: transfer to all ta combinations, this ain't something that special
def detect_double_top_bottom(df, tolerance=0.02):
    """
    Detects Double Top and Double Bottom patterns in OHLC data.

    :param df: DataFrame containing 'high' and 'low' prices.
    :param tolerance: Float, the percentage tolerance for defining equal tops/bottoms.
    :return: DataFrame with 'double_top_bottom' column (boolean) indicating pattern occurrence.
    """
    df['double_top_bottom'] = False

    for i in range(3, len(df) - 3):  # Enough data required for double top/bottom
        high1 = df['high'].iloc[i - 2]
        high2 = df['high'].iloc[i]
        low1 = df['low'].iloc[i - 2]
        low2 = df['low'].iloc[i]

        # Detect Double Top (two similar highs with a dip in between)
        if np.isclose(high1, high2, atol=tolerance * high1) and df['low'].iloc[i - 1] < min(high1, high2):
            df.at[df.index[i], 'double_top_bottom'] = 'double_top'

        # Detect Double Bottom (two similar lows with a peak in between)
        elif np.isclose(low1, low2, atol=tolerance * low1) and df['high'].iloc[i - 1] > max(low1, low2):
            df.at[df.index[i], 'double_top_bottom'] = 'double_bottom'

    return df

#TODO: transfer to all ta combinations, this ain't something that special
def detect_bollinger_bands(df, window=20, std_dev=2):
    df['middle_band'] = df['close'].rolling(window=window).mean()
    df['upper_band'] = df['middle_band'] + df['close'].rolling(window=window).std() * std_dev
    df['lower_band'] = df['middle_band'] - df['close'].rolling(window=window).std() * std_dev

    df['touch_upper_band'] = df['close'] >= df['upper_band']
    df['touch_lower_band'] = df['close'] <= df['lower_band']

    return df

#TODO: transfer to all ta combinations, this ain't something that special
def detect_rsi(df, window=14):
    delta = df['close'].diff(1)
    up, down = delta.copy(), delta.copy()
    up[up < 0] = 0
    down[down > 0] = 0
    roll_up = up.ewm(com=window - 1, adjust=False).mean()
    roll_down = down.ewm(com=window - 1, adjust=False).mean().abs()
    RS = roll_up / roll_down
    RSI = 100.0 - (100.0 / (1.0 + RS))
    df['rsi'] = RSI

    return df

#TODO: transfer to all ta combinations, this ain't something that special
def detect_macd(df, fast_window=12, slow_window=26, signal_window=9):
    df['ema_fast'] = df['close'].ewm(span=fast_window, adjust=False).mean()
    df['ema_slow'] = df['close'].ewm(span=slow_window, adjust=False).mean()
    df['macd'] = df['ema_fast'] - df['ema_slow']
    df['signal'] = df['macd'].ewm(span=signal_window, adjust=False).mean()
    df['macd_crossover'] = df['macd'] > df['signal']

    return df

#TODO: mikrh fwkia special, to be acounted for first deployment
def detect_sma(df, short_window=50, long_window=200):
    """
    Detects SMA crossovers.

    :param df: DataFrame containing 'close' prices.
    :param short_window: Integer, the period for the short-term SMA (default is 50).
    :param long_window: Integer, the period for the long-term SMA (default is 200).
    :return: DataFrame with 'short_sma', 'long_sma', 'bullish_crossover', 'bearish_crossover'.
    """
    df['short_sma'] = df['close'].rolling(window=short_window).mean()
    df['long_sma'] = df['close'].rolling(window=long_window).mean()

    # Detect bullish crossover (50 SMA crosses above 200 SMA)
    df['bullish_crossover'] = (df['short_sma'] > df['long_sma']) & (df['short_sma'].shift(1) <= df['long_sma'].shift(1))

    # Detect bearish crossover (50 SMA crosses below 200 SMA)
    df['bearish_crossover'] = (df['short_sma'] < df['long_sma']) & (df['short_sma'].shift(1) >= df['long_sma'].shift(1))

    return df

#TODO: transfer to all ta combinations, this ain't something that special
def detect_flags(df, tolerance=0.02):
    """
    Detects Flag and Pennant patterns in OHLC data.

    :param df: DataFrame containing 'high', 'low', and 'close' prices.
    :param tolerance: Float, the percentage tolerance for flag pattern lines.
    :return: DataFrame with 'flag_pattern' column (boolean) indicating pattern occurrence.
    """
    df['flag_pattern'] = False

    for i in range(3, len(df) - 3):  # Enough data for flag/pennant detection
        highs = df['high'].iloc[i - 3:i + 1]
        lows = df['low'].iloc[i - 3:i + 1]
        closes = df['close'].iloc[i - 3:i + 1]

        # Detect Bull Flag (downward sloping channel after an upward price move)
        if closes.is_monotonic_increasing and highs.is_monotonic_decreasing and lows.is_monotonic_decreasing:
            df.at[df.index[i], 'flag_pattern'] = 'bull_flag'

        # Detect Bear Flag (upward sloping channel after a downward price move)
        elif closes.is_monotonic_decreasing and highs.is_monotonic_increasing and lows.is_monotonic_increasing:
            df.at[df.index[i], 'flag_pattern'] = 'bear_flag'

    return df


"""bjordum key levels, side algorithm found on TradingView. meant to be analysed much later"""
def  calculate_bjorgum_key_levels(df, left=20, right=15, n_piv=4, atr_len=30, mult=0.5, per=5, mode='normal'):
    # Calculate ATR
    atr = df['high'].rolling(atr_len).max() - df['low'].rolling(atr_len).min()
    atr = atr.rolling(atr_len).mean()

    # Calculate Pivot Points
    pivot_high = df['high'].rolling(left).max().rolling(right).min()
    pivot_low = df['low'].rolling(left).min().rolling(right).max()

    # Calculate Zones
    band = np.minimum(atr * mult, df['close'] * per / 100)
    high_zone = pivot_high + band
    low_zone = pivot_low - band

    # Initialize arrays to store signals
    bullish_signals = np.zeros(len(df))
    bearish_signals = np.zeros(len(df))

    # Logic to generate bullish/bearish signals
    for i in range(len(df)):
        if i < left + right:
            continue
        # Bullish signal: Price crosses above the high zone
        if df['close'].iloc[i] > high_zone.iloc[i] and df['close'].iloc[i-1] < high_zone.iloc[i-1]:
            bullish_signals[i] = 1
        # Bearish signal: Price crosses below the low zone
        if df['close'].iloc[i] < low_zone.iloc[i] and df['close'].iloc[i-1] > low_zone.iloc[i-1]:
            bearish_signals[i] = 1

    # Add signals to DataFrame
    if mode == 'reversed':
        df['bearish_crossover'] = bearish_signals
        df['bullish_crossover'] = bullish_signals
    else:
        df['bearish_crossover'] = bullish_signals
        df['bullish_crossover'] = bearish_signals

    return df

"""MAIN BJORDUM ALGORITHM. SLOW AND ACCURATE. HIGH PRIORITY"""
def detect_bjordum(df, short_window=50, long_window=200, volume_spike=1.2):
    """
    Detect entry signals based on the Bjørndal method.
    :param df: DataFrame containing OHLCV data (timestamp, open, high, low, close, volume).
    :param short_window: The short-term lookback window for signal calculations.
    :param long_window: The long-term lookback window for signal calculations.
    :return: DataFrame with 'bullish_signal' and 'bearish_signal' columns indicating trade entry points.
    """

    # Define Bjordum-specific conditions:

    # Condition 1: Moving averages for price trend (similar to the SMA method)
    df['short_ma'] = df['close'].rolling(window=short_window).mean()
    df['long_ma'] = df['close'].rolling(window=long_window).mean()

    # Condition 2: Volume condition (Volume spike indicates potential trade opportunities)
    df['volume_ma'] = df['volume'].rolling(window=short_window).mean()
    volume_spike = df['volume'] > (df['volume_ma'] * volume_spike)  # 1.5 prev 50% higher than average volume

    # Condition 3: Price deviation from the long-term moving average (as an indicator of reversals)
    df['price_deviation'] = (df['close'] - df['long_ma']) / df['long_ma'] * 100

    # Setting thresholds for overbought/oversold conditions using the deviation
    # Here, we assume that 2% deviation might indicate a potential reversal.
    overbought_condition = df['price_deviation'] > 2#1
    oversold_condition = df['price_deviation'] < -2#-1

    # Detecting bullish (long) signals:
    # A bullish signal is generated when the price crosses above the long-term moving average after being oversold
    df['bullish_crossover'] = (
            (df['short_ma'] > df['long_ma']) &  # Short-term trend above long-term trend
            oversold_condition &  # Price is oversold
            volume_spike  # Volume spike confirms potential reversal
    )

    # Detecting bearish (short) signals:
    # A bearish signal is generated when the price crosses below the long-term moving average after being overbought
    df['bearish_crossover'] = (
            (df['short_ma'] < df['long_ma']) &  # Short-term trend below long-term trend
            overbought_condition &  # Price is overbought
            volume_spike  # Volume spike confirms potential reversal
    )

    return df

"""ATF ALGORITH, MEDIUM TO HIGH PRIORITY"""
def adaptive_trend_finder_strategy(df):
    """
    Generate bullish and bearish signals based on OHLCV data.

    Parameters:
    df (pd.DataFrame): DataFrame containing OHLCV price data.

    Returns:
    pd.DataFrame: DataFrame with added upper_line, lower_line, bullish, and bearish signals.
    """
    # Ensure the DataFrame has the necessary OHLCV columns
    required_columns = ['open', 'high', 'low', 'close', 'volume']
    if not all(col in df.columns for col in required_columns):
        raise ValueError(f"DataFrame must contain the following columns: {required_columns}")

    # Calculate the moving averages for trend lines (using a simple moving average for demonstration)
    df['upper_line'] = df['close'].rolling(window=10).mean() + df['close'].rolling(window=10).std() * 2  # Upper band
    df['lower_line'] = df['close'].rolling(window=10).mean() - df['close'].rolling(window=10).std() * 2  # Lower band

    # Initialize bullish and bearish signals columns
    df['bullish_crossover'] = 0
    df['bearish_crossover'] = 0

    # Bullish signal: Price crosses above the upper line
    df.loc[df['close'] > df['upper_line'], 'bullish_crossover'] = 1

    # Bearish signal: Price crosses below the lower line
    df.loc[df['close'] < df['lower_line'], 'bearish_crossover'] = 1

    return df

"""LMF ALGORITHM, side algorithm found on TradingView. meant to be analysed much later"""
def laguerre_filter(series, gamma):
    l0 = (1 - gamma) * series + gamma * series.shift(1)
    l1 = -gamma * l0 + l0.shift(1) + gamma * l0.shift(1)
    l2 = -gamma * l1 + l1.shift(1) + gamma * l1.shift(1)
    l3 = -gamma * l2 + l2.shift(1) + gamma * l2.shift(1)
    return (l0 + 2 * l1 + 2 * l2 + l3) / 6
def laguerre_multi_filter(df):
    # Use average of high, low, and close as source
    df['hlc3'] = (df['high'] + df['low'] + df['close']) / 3

    # Define gamma values for the filters
    gammas = [0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95]

    # Calculate all 18 Laguerre filters
    for i, gamma in enumerate(gammas):
        df[f'laguerre_{i + 1}'] = laguerre_filter(df['hlc3'], gamma)

    # Calculate the average Laguerre filter (for Band Mode)
    df['avg_laguerre'] = df[[f'laguerre_{i + 1}' for i in range(18)]].mean(axis=1)

    # Compute Laguerre True Range (LTR) for Band Mode
    df['tr'] = df['high'] - df['low']
    for i, gamma in enumerate(gammas):
        df[f'laguerre_tr_{i + 1}'] = laguerre_filter(df['tr'], gamma)

    df['avg_laguerre_tr'] = df[[f'laguerre_tr_{i + 1}' for i in range(18)]].mean(axis=1)

    # Band calculations
    golden_mean = 1.618
    df['upper_band1'] = df['avg_laguerre'] + df['avg_laguerre_tr'] * golden_mean
    df['lower_band1'] = df['avg_laguerre'] - df['avg_laguerre_tr'] * golden_mean
    df['upper_band2'] = df['avg_laguerre'] + 2 * df['avg_laguerre_tr'] * golden_mean
    df['lower_band2'] = df['avg_laguerre'] - 2 * df['avg_laguerre_tr'] * golden_mean

    # Generate Bullish/Bearish signals based on average filter direction
    df['signal'] = np.where(df['avg_laguerre'] > df['avg_laguerre'].shift(1), 'bullish', 'bearish')

    # Create 'bullish' and 'bearish' columns with binary values
    df['bullish_crossover'] = np.where(df['signal'] == 'bullish', 1, 0)
    df['bearish_crossover'] = np.where(df['signal'] == 'bearish', 1, 0)

    return df

"""IT'S SUPPOSED TO CHECK THE ABOVE ALGORITHMS, THE ONES THAT WILL BE TRANSFERED. SO :"""
#TODO: TRANSFER IT WITH THE PATTERNS IT BACK TESTS
def backtest_pattern(start_date, end_date=None, coin='BTCUSDT', coin1='BTC/USDT', timeframe='1m', leverage=20,
                     pattern_type='head_and_shoulders'):
    """
    Backtest function for technical patterns such as triangles, double tops, and flags.
    - Fetch all data at once and iterate over it to detect patterns.
    - Simulate trades based on detected patterns and calculate PnL.

    :param start_date: Starting date for the backtest (UTC format 'YYYY-MM-DDT00:00:00Z').
    :param end_date: End date for the backtest (if not provided, uses current date).
    :param coin: Symbol for trading (default is 'BTCUSDT').
    :param coin1: Symbol for OHLCV data (default is 'BTC/USDT').
    :param timeframe: Timeframe for OHLCV data (default is '1m').
    :param leverage: Leverage to apply on trades (default is 20).
    :param pattern_type: Pattern type to backtest ('head_and_shoulders', 'triangle', etc.).
    """
    total_pnl = 0
    pnl_per_trade = []
    cumulative_pnl = []
    hours_since_start = []

    stop_loss_cases = 0
    target_hit_cases = 0
    full_profit_cases = 0

    # Initialize exchange and utility objects
    EXCHANGE = 'binance'
    exchange_class = getattr(ccxt, EXCHANGE)
    exchange = exchange_class({
        'enableRateLimit': True,  # required by the Manual
    })

    util = utilities(exchange)

    # Handle end_date if not provided
    if end_date is None:
        end_date = datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%S')
        date_obj = datetime.strptime(end_date, '%Y-%m-%dT%H:%M:%S')
        end_date = date_obj.strftime('%Y-%m-%dT%H:%M') + ':00Z'

    # Fetch OHLCV data for the full range
    starter = time.time()
    print(f"Trying to request data from {start_date} till {end_date} on timeframe {timeframe}...")
    try:
        ohlcv_data, _ = util.fetch_ohlcv(coin1, timeframe, start_date, end_date)
    except Exception as e:
        exit(f"Unable to fetch data, error:\n{e}")
    print(f"Data fetched after {time.time() - starter} seconds and starting backtesting")

    # Convert OHLCV data into a DataFrame
    df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df.set_index('timestamp', inplace=True)

    # Detect patterns based on the pattern_type
    if pattern_type == 'head_and_shoulders':
        df = detect_head_and_shoulders(df, tolerance=0.01)
    elif pattern_type == 'triangle':
        df = detect_triangle(df)
    elif pattern_type == 'double_top':
        df = detect_double_top_bottom(df)
    elif pattern_type == 'flag':
        df = detect_flags(df)
    else:
        raise ValueError(f"Unsupported pattern type: {pattern_type}")

    # Define pattern columns based on the pattern_type
    if pattern_type == 'triangle':
        pattern_columns = ['ascending_triangle', 'descending_triangle', 'symmetrical_triangle']
    else:
        pattern_columns = [f"{pattern_type}_pattern"]

    # Check if any of the expected pattern columns are in the DataFrame
    for column in pattern_columns:
        if column not in df.columns:
            raise ValueError(f"Pattern column '{column}' not found in DataFrame columns: {df.columns}")

    # Variables to track trade status
    trade_active = False
    entry_price = None
    stop_loss = None
    target_price = None
    trade_open_time = None

    # Iterate over the DataFrame (full dataset)
    for i in range(len(df)):
        if not trade_active:

            # If no trade is active, check if any pattern is detected
            for column in pattern_columns:
                if df[column].iloc[i]:
                    print(f"Current Pnl : {total_pnl}%")
                    print(f"{column.replace('_', ' ').capitalize()} detected on {df.index[i]}")

                    # Enter a new trade
                    entry_price = df['close'].iloc[i]
                    stop_loss = df['low'].iloc[i]  # Stop-loss at the lowest point of the pattern
                    target_price = entry_price * 0.97  # Example: 3% below entry price
                    trade_active = True
                    trade_open_time = df.index[i]
                    break  # Exit loop after detecting the pattern

        if trade_active:
            # If a trade is active, simulate the trade by tracking PnL
            current_price = df['close'].iloc[i]

            # Check for stop-loss hit
            if current_price <= stop_loss:
                trade_pnl = ((entry_price - stop_loss) / entry_price) * leverage * 100
                stop_loss_cases += 1
                print(f"Stop-loss hit on {df.index[i]} with PnL: {trade_pnl}%")
                trade_active = False  # Close the trade
                total_pnl += trade_pnl
                pnl_per_trade.append(trade_pnl)
                cumulative_pnl.append(total_pnl)
                hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                continue  # Move to next row

            # Check for target hit
            elif current_price <= target_price:
                trade_pnl = ((entry_price - target_price) / entry_price) * leverage * 100
                target_hit_cases += 1
                print(f"Target hit on {df.index[i]} with PnL: {trade_pnl}%")
                trade_active = False  # Close the trade
                total_pnl += trade_pnl
                pnl_per_trade.append(trade_pnl)
                cumulative_pnl.append(total_pnl)
                hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                continue  # Move to next row

            # If no stop-loss or target hit, hold the trade
            if i == len(df) - 1:  # End of data, close at last available price
                trade_pnl = ((entry_price - current_price) / entry_price) * leverage * 100
                print(f"Trade closed at last price on {df.index[i]} with PnL: {trade_pnl}%")
                total_pnl += trade_pnl
                pnl_per_trade.append(trade_pnl)
                cumulative_pnl.append(total_pnl)
                hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                trade_active = False  # Close the trade

    # Plot cumulative PnL over time
    plt.figure(figsize=(10, 6))
    plt.plot(hours_since_start, cumulative_pnl, marker='o')
    plt.title(f'Cumulative PnL Over Time -- Pattern: {pattern_type.replace("_", " ").capitalize()} -- Period: {start_date}')
    plt.xlabel('Hours Since Start')
    plt.ylabel('Cumulative PnL (%)')
    plt.grid(True)
    plt.show()

    return total_pnl


"""MAIN BACKTEST FUNCTION FOR SMA"""
#TODO: RUN IT FOR ALL PARAMETER COMBINATIONS
def backtest_sma(start_date, end_date=None, coin1='BTC/USDT', timeframe='1m', leverage=20, profit=2, loss=2,
                 short_window=50, long_window=200, df=None):
    total_pnl = 0
    pnl_per_trade = []
    cumulative_pnl = []
    hours_since_start = []

    stop_loss_cases = 0
    target_hit_cases = 0

    trade_durations = []

    long_wins = 0
    short_wins = 0
    long_losses = 0
    short_losses = 0

    if df is None:
        EXCHANGE = 'binance'
        exchange_class = getattr(ccxt, EXCHANGE)
        exchange = exchange_class({
            'enableRateLimit': True,
        })

        util = utilities(exchange)

        if end_date is None:
            end_date = datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%S')
            date_obj = datetime.strptime(end_date, '%Y-%m-%dT%H:%M:%S')
            end_date = date_obj.strftime('%Y-%m-%dT%H:%M') + ':00Z'

        starter = time.time()
        print(f"Trying to request data from {start_date} till {end_date} on timeframe {timeframe}...")
        try:
            ohlcv_data, _ = util.fetch_ohlcv(coin1, timeframe, start_date, end_date)
        except Exception as e:
            exit(f"Unable to fetch data, error:\n{e}")
        print(f"Data fetched after {time.time() - starter} seconds and starting backtesting")

        df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

    #============================END IF=======================================#
    df = pd.DataFrame(df, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df.set_index('timestamp', inplace=True)
    df = detect_sma(df, short_window=short_window, long_window=long_window)

    trade_active = False
    entry_price = None
    stop_loss = None
    target_price = None
    trade_open_time = None
    is_long_trade = None

    for i in range(len(df)):
        if not trade_active:
            if df['bullish_crossover'].iloc[i]:
                entry_price = df['close'].iloc[i]
                stop_loss = entry_price * (1 - loss / 100)
                target_price = entry_price * (1 + profit / 100)
                trade_open_time = df.index[i]
                is_long_trade = True
                trade_active = True
            elif df['bearish_crossover'].iloc[i]:
                entry_price = df['close'].iloc[i]
                stop_loss = entry_price * (1 + loss / 100)
                target_price = entry_price * (1 - profit / 100)
                trade_open_time = df.index[i]
                is_long_trade = False
                trade_active = True

        if trade_active:
            current_price = df['close'].iloc[i]

            if is_long_trade and current_price <= stop_loss:
                trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                stop_loss_cases += 1
                long_losses += 1
                trade_active = False
                total_pnl += trade_pnl
                pnl_per_trade.append(trade_pnl)
                cumulative_pnl.append(total_pnl)
                hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                trade_durations.append((df.index[i] - trade_open_time).total_seconds() / 60)

            elif not is_long_trade and current_price >= stop_loss:
                trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                stop_loss_cases += 1
                short_losses += 1
                trade_active = False
                total_pnl += trade_pnl
                pnl_per_trade.append(trade_pnl)
                cumulative_pnl.append(total_pnl)
                hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                trade_durations.append((df.index[i] - trade_open_time).total_seconds() / 60)

            elif is_long_trade and current_price >= target_price:
                trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                target_hit_cases += 1
                long_wins += 1
                trade_active = False
                total_pnl += trade_pnl
                pnl_per_trade.append(trade_pnl)
                cumulative_pnl.append(total_pnl)
                hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                trade_durations.append((df.index[i] - trade_open_time).total_seconds() / 60)

            elif not is_long_trade and current_price <= target_price:
                trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                target_hit_cases += 1
                short_wins += 1
                trade_active = False
                total_pnl += trade_pnl
                pnl_per_trade.append(trade_pnl)
                cumulative_pnl.append(total_pnl)
                hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                trade_durations.append((df.index[i] - trade_open_time).total_seconds() / 60)

            if i == len(df) - 1:
                trade_pnl = ((entry_price - current_price) / entry_price) * leverage * 100
                total_pnl += trade_pnl
                pnl_per_trade.append(trade_pnl)
                cumulative_pnl.append(total_pnl)
                hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                trade_active = False
                trade_durations.append((df.index[i] - trade_open_time).total_seconds() / 60)

    total_trades = target_hit_cases + stop_loss_cases
    win_rate = (target_hit_cases / total_trades) * 100 if total_trades > 0 else 0
    loss_rate = (stop_loss_cases / total_trades) * 100 if total_trades > 0 else 0
    total_fees = leverage * total_trades * 2 * 0.01

    if len(trade_durations) > 0:
        average_duration = sum(trade_durations) / len(trade_durations)
    else:
        average_duration = 0

    net = total_pnl - total_trades * leverage * 2 * 0.01
    gross = total_pnl
    trades = total_trades
    target = profit
    stoploss = loss
    avg_profit_per_trade = net / total_trades if total_trades != 0 else 0
    win_rate = win_rate
    long_win_rate = long_wins
    short_win_rate = short_wins
    leverage = leverage
    average_duration = average_duration

    return net, gross, trades, target, stoploss, avg_profit_per_trade, win_rate, long_win_rate, short_win_rate, leverage, average_duration


"""MAIN BACKTEST FUNCTION FOR SMA, COMBINED WITH  BB, RSI, MACD"""
def backtest_sma_bb_rsi_macd(start_date, end_date=None, coin='BTCUSDT', coin1='BTC/USDT', timeframe='1m', leverage=20, profit=2, loss=2,
                 short_window=50, long_window=200, df=None):
    """
    Backtest function for SMA crossover strategy.
    - Fetch all data at once and iterate over it to detect SMA crossovers.
    - Simulate trades based on detected crossovers and calculate PnL.

    :param start_date: Starting date for the backtest (UTC format 'YYYY-MM-DDT00:00:00Z').
    :param end_date: End date for the backtest (if not provided, uses current date).
    :param coin: Symbol for trading (default is 'BTCUSDT').
    :param coin1: Symbol for OHLCV data (default is 'BTC/USDT').
    :param timeframe: Timeframe for OHLCV data (default is '1m').
    :param leverage: Leverage to apply on trades (default is 20).
    :param short_window: Period for the short-term SMA (default is 50).
    :param long_window: Period for the long-term SMA (default is 200).
    """
    total_pnl = 0
    pnl_per_trade = []
    cumulative_pnl = []
    hours_since_start = []

    stop_loss_cases = 0
    target_hit_cases = 0

    # New statistics tracking variables
    long_wins = 0
    short_wins = 0
    long_losses = 0
    short_losses = 0

    if df is None:
        # Initialize exchange and utility objects
        EXCHANGE = 'binance'
        exchange_class = getattr(ccxt, EXCHANGE)
        exchange = exchange_class({
            'enableRateLimit': True,  # required by the Manual
        })

        util = utilities(exchange)

        # Handle end_date if not provided
        if end_date is None:
            end_date = datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%S')
            date_obj = datetime.strptime(end_date, '%Y-%m-%dT%H:%M:%S')
            end_date = date_obj.strftime('%Y-%m-%dT%H:%M') + ':00Z'

        # Fetch OHLCV data for the full range
        starter = time.time()
        print(f"Trying to request data from {start_date} till {end_date} on timeframe {timeframe}...")
        try:
            ohlcv_data, _ = util.fetch_ohlcv(coin1, timeframe, start_date, end_date)
        except Exception as e:
            exit(f"Unable to fetch data, error:\n{e}")
        print(f"Data fetched after {time.time() - starter} seconds and starting backtesting")

        # Convert OHLCV data into a DataFrame
        df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('timestamp', inplace=True)

        # Detect SMA crossovers
        df = detect_sma(df, short_window=short_window, long_window=long_window)
        df = detect_bollinger_bands(df)
        df = detect_rsi(df)
        df = detect_macd(df)

        # Combine signals
        df['combined_bullish'] = (
                    df['bullish_crossover'] & df['touch_lower_band'] & (df['rsi'] < 30) & df['macd_crossover'])
        df['combined_bearish'] = (
                    df['bearish_crossover'] & df['touch_upper_band'] & (df['rsi'] > 70) & ~df['macd_crossover'])

        # Variables to track trade status
        trade_active = False
        entry_price = None
        stop_loss = None
        target_price = None
        trade_open_time = None
        is_long_trade = None

        # Iterate over the DataFrame (full dataset)
        for i in range(len(df)):
            # Print current PnL before checking for a new trade
            if not trade_active:
                # Check for bullish crossover to open a long trade
                if df['combined_bullish'].iloc[i]:
                    print(f"Bullish crossover detected on {df.index[i]}")

                    # Enter a new long trade
                    entry_price = df['close'].iloc[i]
                    stop_loss = entry_price * (1 - (loss / 100))  # Stop-loss based on loss percentage
                    target_price = entry_price * (1 + (profit / 100))  # Target based on profit percentage
                    trade_active = True
                    is_long_trade = True
                    trade_open_time = df.index[i]
                    print(f"Current PnL: {total_pnl:.2f}%")
                    print(f"Entered long trade at {entry_price} on {trade_open_time} with stop-loss at {stop_loss} and target at {target_price}")

                # Check for bearish crossover to open a short trade
                elif df['combined_bearish'].iloc[i]:
                    print(f"Bearish crossover detected on {df.index[i]}")

                    # Enter a new short trade
                    entry_price = df['close'].iloc[i]
                    stop_loss = entry_price * (1 + (loss / 100))  # Stop-loss above entry price for short trade
                    target_price = entry_price * (1 - (profit / 100))  # Profit target below entry price for short trade
                    trade_active = True
                    is_long_trade = False
                    trade_open_time = df.index[i]

                    print(f"Entered short trade at {entry_price} on {trade_open_time} with stop-loss at {stop_loss} and target at {target_price}")

            if trade_active:
                # Simulate the trade by tracking PnL
                current_price = df['close'].iloc[i]

                # Check for stop-loss hit (based on whether it's a long or short trade)
                if is_long_trade and current_price <= stop_loss:
                    trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                    stop_loss_cases += 1
                    print(f"Stop-loss hit for long trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    long_losses += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                elif not is_long_trade and current_price >= stop_loss:
                    trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                    stop_loss_cases += 1
                    print(f"Stop-loss hit for short trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    short_losses += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                # Check for target hit
                elif is_long_trade and current_price >= target_price:
                    trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                    target_hit_cases += 1
                    print(f"Target hit for long trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    long_wins += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                elif not is_long_trade and current_price <= target_price:
                    trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                    target_hit_cases += 1
                    print(f"Target hit for short trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    short_wins += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                # If no stop-loss or target hit, close the trade at the end of data
                if i == len(df) - 1:
                    trade_pnl = ((entry_price - current_price) / entry_price) * leverage * 100
                    print(f"Trade closed at last price {current_price} on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                    trade_active = False  # Close the trade

        # Statistics summary
        total_trades = target_hit_cases + stop_loss_cases
        win_rate = (target_hit_cases / total_trades) * 100 if total_trades > 0 else 0
        loss_rate = (stop_loss_cases / total_trades) * 100 if total_trades > 0 else 0
        total_fees = leverage * total_trades * 2 * 0.01

        print("\nStatistics: using params: profit = {profit} loss = {loss}")
        print(f"Total PNL: {total_pnl:.2f}%. Total trades: {total_trades}. Total Fees: {total_fees:.2f}%")
        print(f"Win rate: {win_rate:.2f}%. Loss rate: {loss_rate:.2f}%")
        print(f"Long trades won: {long_wins}. Long trades lost: {long_losses}.")
        print(f"Short trades won: {short_wins}. Short trades lost: {short_losses}.")

        # Plot cumulative PnL over time
        plt.figure(figsize=(10, 6))
        plt.plot(hours_since_start, cumulative_pnl, marker='o')
        plt.title(f'Cumulative PnL Over Time -- SMA Strategy -- Period: {start_date}')
        plt.xlabel('Hours Since Start')
        plt.ylabel('Cumulative PnL (%)')
        plt.grid(True)
        plt.show()

        return total_pnl
    else:
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('timestamp', inplace=True)

        # Detect SMA crossovers
        df = detect_sma(df, short_window=short_window, long_window=long_window)

        # Variables to track trade status
        trade_active = False
        entry_price = None
        stop_loss = None
        target_price = None
        trade_open_time = None
        is_long_trade = None

        # Iterate over the DataFrame (full dataset)
        for i in range(len(df)):
            # Print current PnL before checking for a new trade
            if not trade_active:
                # Check for bullish crossover to open a long trade
                if df['bullish_crossover'].iloc[i]:
                    #print(f"Bullish crossover detected on {df.index[i]}")

                    # Enter a new long trade
                    entry_price = df['close'].iloc[i]
                    stop_loss = entry_price * (1 - (loss / 100))  # Stop-loss based on loss percentage
                    target_price = entry_price * (1 + (profit / 100))  # Target based on profit percentage
                    trade_active = True
                    is_long_trade = True
                    trade_open_time = df.index[i]
                    #print(f"Current PnL: {total_pnl:.2f}%")
                    #print(
                        #f"Entered long trade at {entry_price} on {trade_open_time} with stop-loss at {stop_loss} and target at {target_price}")

                # Check for bearish crossover to open a short trade
                elif df['bearish_crossover'].iloc[i]:
                    #print(f"Bearish crossover detected on {df.index[i]}")

                    # Enter a new short trade
                    entry_price = df['close'].iloc[i]
                    stop_loss = entry_price * (1 + (loss / 100))  # Stop-loss above entry price for short trade
                    target_price = entry_price * (1 - (profit / 100))  # Profit target below entry price for short trade
                    trade_active = True
                    is_long_trade = False
                    trade_open_time = df.index[i]

                    #print(
                        #f"Entered short trade at {entry_price} on {trade_open_time} with stop-loss at {stop_loss} and target at {target_price}")

            if trade_active:
                # Simulate the trade by tracking PnL
                current_price = df['close'].iloc[i]

                # Check for stop-loss hit (based on whether it's a long or short trade)
                if is_long_trade and current_price <= stop_loss:
                    trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                    stop_loss_cases += 1
                    #print(f"Stop-loss hit for long trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    long_losses += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                elif not is_long_trade and current_price >= stop_loss:
                    trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                    stop_loss_cases += 1
                    #print(f"Stop-loss hit for short trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    short_losses += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                # Check for target hit
                elif is_long_trade and current_price >= target_price:
                    trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                    target_hit_cases += 1
                    #print(f"Target hit for long trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    long_wins += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                elif not is_long_trade and current_price <= target_price:
                    trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                    target_hit_cases += 1
                    #print(f"Target hit for short trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    short_wins += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                # If no stop-loss or target hit, close the trade at the end of data
                if i == len(df) - 1:
                    trade_pnl = ((entry_price - current_price) / entry_price) * leverage * 100
                    #print(f"Trade closed at last price {current_price} on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                    trade_active = False  # Close the trade

        # Statistics summary
        total_trades = target_hit_cases + stop_loss_cases
        win_rate = (target_hit_cases / total_trades) * 100 if total_trades > 0 else 0
        loss_rate = (stop_loss_cases / total_trades) * 100 if total_trades > 0 else 0
        total_fees = leverage * total_trades * 2 * 0.01

        print(f"\nStatistics: using pre-defined df and params: profit = {profit} loss = {loss}")
        print(f"Total PNL: {total_pnl:.2f}%. Total trades: {total_trades}. Total Fees: {total_fees:.2f}%")
        print(f"Win rate: {win_rate:.2f}%. Loss rate: {loss_rate:.2f}%")
        print(f"Long trades won: {long_wins}. Long trades lost: {long_losses}.")
        print(f"Short trades won: {short_wins}. Short trades lost: {short_losses}.")



        return total_pnl


"""STATISTICAL ARBITRAGE BACKTESTER. TO BE MOVED AND ANALYSED LATER, LOW PRIORITY"""
def backtest_statistical_arbitrage(start_date, coin1='BTC/USDT', coin2='ETH/USDT', timeframe='1h', leverage=10, end_date=None):
    counter = 0

    current_date = datetime.strptime(start_date, '%Y-%m-%dT%H:%M:%SZ')
    if end_date is None:
        end_date = datetime.utcnow()
    else:
        end_date = datetime.strptime(end_date, '%Y-%m-%dT%H:%M:%SZ')

    pnl_per_trade = []
    cumulative_pnl = []
    hours_since_start = []

    total_score = 0
    trades_executed = 0
    trades_successful = 0
    trades_failed = 0

    exchange = ccxt.binance()
    exchange1 = ccxt.mexc()
    exchange2 = ccxt.bybit()
    util = utilities(exchange)
    util1 = utilities(exchange1)
    util2 = utilities(exchange2)

    while current_date < end_date:
        # Fetch past data for both coins
        past_start = current_date - timedelta(hours=24 * 7)  # Fetch data from the last week
        past_end = current_date
        try:
            if counter % 3 == 0:
                _, past_data_coin1 = util.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'), past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                _, past_data_coin2 = util.fetch_ohlcv(coin2, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'), past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
            elif counter % 3 == 1:
                _, past_data_coin1 = util1.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'), past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                _, past_data_coin2 = util1.fetch_ohlcv(coin2, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'), past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
            else:
                _, past_data_coin1 = util2.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'), past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                _, past_data_coin2 = util2.fetch_ohlcv(coin2, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'), past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))

            counter += 1
        except Exception as e:
            time.sleep(5)
            continue

        df_coin1 = pd.DataFrame(past_data_coin1, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df_coin1['timestamp'] = pd.to_datetime(df_coin1['timestamp'], unit='ms')
        df_coin1.set_index('timestamp', inplace=True)

        df_coin2 = pd.DataFrame(past_data_coin2, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df_coin2['timestamp'] = pd.to_datetime(df_coin2['timestamp'], unit='ms')
        df_coin2.set_index('timestamp', inplace=True)

        # Calculate the rolling correlation between the two coins
        rolling_correlation = df_coin1['close'].rolling(window=24).corr(df_coin2['close'])

        # Identify divergence from the mean correlation
        mean_corr = rolling_correlation.mean()
        current_corr = rolling_correlation.iloc[-1]
        trade_open = False

        if abs(current_corr - mean_corr) > 0.01: # Threshold for divergence
            print(f"Current PNL: {total_score}")
            print(f"Identified potential arbitrage opportunity at {current_date}")
            print(f"Correlation Divergence: {current_corr:.2f} (Mean: {mean_corr:.2f})")

            # Simulate opening positions
            entry_price_coin1 = df_coin1['close'].iloc[-1]
            entry_price_coin2 = df_coin2['close'].iloc[-1]
            print(f"Opening positions: {coin1} at {entry_price_coin1} and {coin2} at {entry_price_coin2}")

            direction_coin1 = 'long' if current_corr > mean_corr else 'short'
            direction_coin2 = 'short' if current_corr > mean_corr else 'long'
            print(f"Position: {coin1} {direction_coin1}, {coin2} {direction_coin2}")

            trade_open = True

            while trade_open and current_date < end_date:
                period_end = current_date + timedelta(hours=1)  # Check on an hourly basis

                if counter % 3 == 0:
                    _, future_data_coin1 = util.fetch_ohlcv(coin1, timeframe,
                                                            current_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                                            period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                    _, future_data_coin2 = util.fetch_ohlcv(coin2, timeframe,
                                                            current_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                                            period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                elif counter % 3 == 1:
                    _, future_data_coin1 = util1.fetch_ohlcv(coin1, timeframe,
                                                             current_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                                             period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                    _, future_data_coin2 = util1.fetch_ohlcv(coin2, timeframe,
                                                             current_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                                             period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                else:
                    _, future_data_coin1 = util2.fetch_ohlcv(coin1, timeframe,
                                                             current_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                                             period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                    _, future_data_coin2 = util2.fetch_ohlcv(coin2, timeframe,
                                                             current_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                                             period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))

                counter += 1

                close_price_coin1 = future_data_coin1[-1][4]
                close_price_coin2 = future_data_coin2[-1][4]

                # Recalculate rolling correlation with the latest data
                new_data_coin1 = pd.DataFrame(future_data_coin1,
                                              columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
                new_data_coin1['timestamp'] = pd.to_datetime(new_data_coin1['timestamp'], unit='ms')
                new_data_coin1.set_index('timestamp', inplace=True)

                new_data_coin2 = pd.DataFrame(future_data_coin2,
                                              columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
                new_data_coin2['timestamp'] = pd.to_datetime(new_data_coin2['timestamp'], unit='ms')
                new_data_coin2.set_index('timestamp', inplace=True)

                df_coin1 = pd.concat([df_coin1, new_data_coin1])
                df_coin2 = pd.concat([df_coin2, new_data_coin2])

                rolling_correlation = df_coin1['close'].rolling(window=24).corr(df_coin2['close'])
                current_corr = rolling_correlation.iloc[-1]

                pnl_coin1 = (close_price_coin1 - entry_price_coin1) / entry_price_coin1 * 100 * leverage
                pnl_coin2 = (close_price_coin2 - entry_price_coin2) / entry_price_coin2 * 100 * leverage

                if direction_coin1 == 'short':
                    pnl_coin1 = -pnl_coin1
                if direction_coin2 == 'short':
                    pnl_coin2 = -pnl_coin2

                total_pnl = pnl_coin1 + pnl_coin2

                # Check if the correlation has reconverged
                if abs(current_corr - mean_corr) < 0.01:  # Reconvergence threshold
                    print(f"Trade closed due to reconvergence at {period_end}. P&L: {total_pnl:.2f}%")
                    trade_open = False

                current_date = period_end

            total_score += total_pnl
            pnl_per_trade.append(total_pnl)
            cumulative_pnl.append(total_score)
            hours_since_start.append((current_date - datetime.strptime(start_date, '%Y-%m-%dT%H:%M:%SZ')).total_seconds() / 3600)

            if total_pnl > 0:
                trades_successful += 1
            else:
                trades_failed += 1

            trades_executed += 1

        # Move to the next hour if no trade was opened
        if not trade_open:
            current_date += timedelta(hours=1)

    # Print final results
    print(f"\nBacktest completed from {start_date} to {end_date.strftime('%Y-%m-%dT%H:%M:%SZ')}")
    print(f"Total PNL: {total_score:.2f}%")
    print(f"Trades Executed: {trades_executed}")
    print(f"Successful Trades: {trades_successful} ({trades_successful / trades_executed * 100:.2f}%)")
    print(f"Failed Trades: {trades_failed} ({trades_failed / trades_executed * 100:.2f}%)")

    # Plot cumulative PNL
    plt.figure(figsize=(10, 6))
    plt.plot(hours_since_start, cumulative_pnl)
    plt.title(f'Cumulative PNL Over Time -- {coin1} vs {coin2}')
    plt.xlabel('Hours Since Start')
    plt.ylabel('Cumulative PNL (%)')
    plt.grid(True)
    plt.show()

    # Plot PNL per trade
    plt.figure(figsize=(10, 6))
    plt.plot(pnl_per_trade, marker='o')
    plt.axhline(y=0, color='r', linestyle='--')
    plt.title(f'Trade PNLs -- {coin1} vs {coin2}')
    plt.xlabel('Trade Number')
    plt.ylabel('PNL (%)')
    plt.grid(True)
    plt.show()

    # Density plot of PNL
    plt.figure(figsize=(10, 6))
    sns.kdeplot(pnl_per_trade, fill=True)
    plt.axvline(x=0, color='r', linestyle='--')
    plt.title(f'Density Plot of Trade PNLs -- {coin1} vs {coin2}')
    plt.xlabel('PNL (%)')
    plt.ylabel('Density')
    plt.grid(True)
    plt.show()


"""BJORDUM MAIN BACK TESTER, BUILD SUCCESSFULLY, ONLY THE PART WITH PRE-EXISTENT DF"""
def backtest_bjordum(start_date, end_date=None, coin='BTCUSDT', coin1='BTC/USDT', timeframe='1m', leverage=20, profit=2, loss=2,
                 short_window=50, long_window=200, df=None, volume_spike=1.2):
    """
    Backtest function for SMA crossover strategy.
    - Fetch all data at once and iterate over it to detect SMA crossovers.
    - Simulate trades based on detected crossovers and calculate PnL.

    :param start_date: Starting date for the backtest (UTC format 'YYYY-MM-DDT00:00:00Z').
    :param end_date: End date for the backtest (if not provided, uses current date).
    :param coin: Symbol for trading (default is 'BTCUSDT').
    :param coin1: Symbol for OHLCV data (default is 'BTC/USDT').
    :param timeframe: Timeframe for OHLCV data (default is '1m').
    :param leverage: Leverage to apply on trades (default is 20).
    :param short_window: Period for the short-term SMA (default is 50).
    :param long_window: Period for the long-term SMA (default is 200).
    """
    total_pnl = 0
    pnl_per_trade = []
    cumulative_pnl = []
    hours_since_start = []

    stop_loss_cases = 0
    target_hit_cases = 0

    trade_durations = []

    # New statistics tracking variables
    long_wins = 0
    short_wins = 0
    long_losses = 0
    short_losses = 0

    if df is None:
        # Initialize exchange and utility objects
        EXCHANGE = 'binance'
        exchange_class = getattr(ccxt, EXCHANGE)
        exchange = exchange_class({
            'enableRateLimit': True,  # required by the Manual
        })

        util = utilities(exchange)

        # Handle end_date if not provided
        if end_date is None:
            end_date = datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%S')
            date_obj = datetime.strptime(end_date, '%Y-%m-%dT%H:%M:%S')
            end_date = date_obj.strftime('%Y-%m-%dT%H:%M') + ':00Z'

        # Fetch OHLCV data for the full range
        starter = time.time()
        print(f"Trying to request data from {start_date} till {end_date} on timeframe {timeframe}...")
        try:
            ohlcv_data, _ = util.fetch_ohlcv(coin1, timeframe, start_date, end_date)
        except Exception as e:
            exit(f"Unable to fetch data, error:\n{e}")
        print(f"Data fetched after {time.time() - starter} seconds and starting backtesting")

        # Convert OHLCV data into a DataFrame
        df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('timestamp', inplace=True)

        # Detect SMA crossovers

        df = detect_bjordum(df=df, volume_spike=volume_spike)

        # Variables to track trade status
        trade_active = False
        entry_price = None
        stop_loss = None
        target_price = None
        trade_open_time = None
        is_long_trade = None

        # Iterate over the DataFrame (full dataset)
        for i in range(len(df)):
            # Print current PnL before checking for a new trade
            if not trade_active:
                # Check for bullish crossover to open a long trade
                if df['bullish_crossover'].iloc[i]:
                    print(f"Bullish crossover detected on {df.index[i]}")

                    # Enter a new long trade
                    entry_price = df['close'].iloc[i]
                    stop_loss = entry_price * (1 - (loss / 100))  # Stop-loss based on loss percentage
                    target_price = entry_price * (1 + (profit / 100))  # Target based on profit percentage
                    trade_active = True
                    is_long_trade = True
                    trade_open_time = df.index[i]
                    print(f"Current PnL: {total_pnl:.2f}%")
                    print(f"Entered long trade at {entry_price} on {trade_open_time} with stop-loss at {stop_loss} and target at {target_price}")

                # Check for bearish crossover to open a short trade
                elif df['bearish_crossover'].iloc[i]:
                    print(f"Bearish crossover detected on {df.index[i]}")

                    # Enter a new short trade
                    entry_price = df['close'].iloc[i]
                    stop_loss = entry_price * (1 + (loss / 100))  # Stop-loss above entry price for short trade
                    target_price = entry_price * (1 - (profit / 100))  # Profit target below entry price for short trade
                    trade_active = True
                    is_long_trade = False
                    trade_open_time = df.index[i]

                    print(f"Entered short trade at {entry_price} on {trade_open_time} with stop-loss at {stop_loss} and target at {target_price}")

            if trade_active:
                # Simulate the trade by tracking PnL
                current_price = df['close'].iloc[i]

                # Check for stop-loss hit (based on whether it's a long or short trade)
                if is_long_trade and current_price <= stop_loss:
                    trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                    stop_loss_cases += 1
                    print(f"Stop-loss hit for long trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    long_losses += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                elif not is_long_trade and current_price >= stop_loss:
                    trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                    stop_loss_cases += 1
                    print(f"Stop-loss hit for short trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    short_losses += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                # Check for target hit
                elif is_long_trade and current_price >= target_price:
                    trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                    target_hit_cases += 1
                    print(f"Target hit for long trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    long_wins += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                elif not is_long_trade and current_price <= target_price:
                    trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                    target_hit_cases += 1
                    print(f"Target hit for short trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    short_wins += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                # If no stop-loss or target hit, close the trade at the end of data
                if i == len(df) - 1:
                    trade_pnl = ((entry_price - current_price) / entry_price) * leverage * 100
                    print(f"Trade closed at last price {current_price} on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                    trade_active = False  # Close the trade

        # Statistics summary
        total_trades = target_hit_cases + stop_loss_cases
        win_rate = (target_hit_cases / total_trades) * 100 if total_trades > 0 else 0
        loss_rate = (stop_loss_cases / total_trades) * 100 if total_trades > 0 else 0
        total_fees = leverage * total_trades * 2 * 0.01

        print("\nStatistics: using params: profit = {profit} loss = {loss}")
        print(f"Total PNL: {total_pnl:.2f}%. Total trades: {total_trades}. Total Fees: {total_fees:.2f}%")
        print(f"Win rate: {win_rate:.2f}%. Loss rate: {loss_rate:.2f}%")
        print(f"Long trades won: {long_wins}. Long trades lost: {long_losses}.")
        print(f"Short trades won: {short_wins}. Short trades lost: {short_losses}.")

        # Plot cumulative PnL over time
        plt.figure(figsize=(10, 6))
        plt.plot(hours_since_start, cumulative_pnl, marker='o')
        plt.title(f'Cumulative PnL Over Time -- SMA Strategy -- Period: {start_date}')
        plt.xlabel('Hours Since Start')
        plt.ylabel('Cumulative PnL (%)')
        plt.grid(True)
        plt.show()

        return total_pnl - total_trades*leverage*2*0.01
    else:
        #print("running with reselected df...")
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('timestamp', inplace=True)

        # Detect SMA crossovers
        df = detect_bjordum(df=df, volume_spike=volume_spike)

        # Variables to track trade status
        trade_active = False
        entry_price = None
        stop_loss = None
        target_price = None
        trade_open_time = None
        is_long_trade = None

        # Iterate over the DataFrame (full dataset)
        for i in range(len(df)):
            # Print current PnL before checking for a new trade
            if not trade_active:
                # Check for bullish crossover to open a long trade
                if df['bullish_crossover'].iloc[i]:
                    #print(f"Bullish crossover detected on {df.index[i]}")

                    # Enter a new long trade
                    entry_price = df['close'].iloc[i]
                    stop_loss = entry_price * (1 - (loss / 100))  # Stop-loss based on loss percentage
                    target_price = entry_price * (1 + (profit / 100))  # Target based on profit percentage
                    trade_active = True
                    is_long_trade = True
                    trade_open_time = df.index[i]
                    trade_open_time = df.index[i]
                    #print(f"Current PnL: {total_pnl:.2f}%")
                    #print(
                        #f"Entered long trade at {entry_price} on {trade_open_time} with stop-loss at {stop_loss} and target at {target_price}")

                # Check for bearish crossover to open a short trade
                elif df['bearish_crossover'].iloc[i]:
                    #print(f"Bearish crossover detected on {df.index[i]}")

                    # Enter a new short trade
                    entry_price = df['close'].iloc[i]
                    stop_loss = entry_price * (1 + (loss / 100))  # Stop-loss above entry price for short trade
                    target_price = entry_price * (1 - (profit / 100))  # Profit target below entry price for short trade
                    trade_active = True
                    is_long_trade = False
                    trade_open_time = df.index[i]
                    trade_open_time = df.index[i]

                    #print(
                        #f"Entered short trade at {entry_price} on {trade_open_time} with stop-loss at {stop_loss} and target at {target_price}")

            if trade_active:
                # Simulate the trade by tracking PnL
                current_price = df['close'].iloc[i]

                # Check for stop-loss hit (based on whether it's a long or short trade)
                if is_long_trade and current_price <= stop_loss:
                    trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                    stop_loss_cases += 1
                    #print(f"Stop-loss hit for long trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    long_losses += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                    trade_close_time = df.index[i]
                    trade_duration = (trade_close_time - trade_open_time).total_seconds() / 60
                    trade_durations.append(trade_duration)

                elif not is_long_trade and current_price >= stop_loss:
                    trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                    stop_loss_cases += 1
                    #print(f"Stop-loss hit for short trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    short_losses += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                    trade_close_time = df.index[i]
                    trade_duration = (trade_close_time - trade_open_time).total_seconds() / 60
                    trade_durations.append(trade_duration)

                # Check for target hit
                elif is_long_trade and current_price >= target_price:
                    trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                    target_hit_cases += 1
                    #print(f"Target hit for long trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    long_wins += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                    trade_close_time = df.index[i]
                    trade_duration = (trade_close_time - trade_open_time).total_seconds() / 60
                    trade_durations.append(trade_duration)

                elif not is_long_trade and current_price <= target_price:
                    trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                    target_hit_cases += 1
                    #print(f"Target hit for short trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    short_wins += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                    trade_close_time = df.index[i]
                    trade_duration = (trade_close_time - trade_open_time).total_seconds() / 60
                    trade_durations.append(trade_duration)

                # If no stop-loss or target hit, close the trade at the end of data
                if i == len(df) - 1:
                    trade_pnl = ((entry_price - current_price) / entry_price) * leverage * 100
                    #print(f"Trade closed at last price {current_price} on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                    trade_active = False  # Close the trade

                    trade_close_time = df.index[i]
                    trade_duration = (trade_close_time - trade_open_time).total_seconds() / 60
                    trade_durations.append(trade_duration)

        # Statistics summary
        total_trades = target_hit_cases + stop_loss_cases
        win_rate = (target_hit_cases / total_trades) * 100 if total_trades > 0 else 0
        loss_rate = (stop_loss_cases / total_trades) * 100 if total_trades > 0 else 0
        total_fees = leverage * total_trades * 2 * 0.01

        if len(trade_durations) > 0:
            average_duration = sum(trade_durations) / len(trade_durations)
            #print(f"Average trade duration: {average_duration:.2f} minutes")
        else:
            average_duration = 0
            #print("No trades were made, so average trade duration is 0")


        # print(f"\nStatistics: using pre-defined df and params: profit = {profit} loss = {loss}")
        # print(f"Total PNL: {total_pnl:.2f}%. Total trades: {total_trades}. Total Fees: {total_fees:.2f}%")
        # print(f"Win rate: {win_rate:.2f}%. Loss rate: {loss_rate:.2f}%")
        # print(f"Long trades won: {long_wins}. Long trades lost: {long_losses}.")
        # print(f"Short trades won: {short_wins}. Short trades lost: {short_losses}.")


        net = total_pnl - total_trades*leverage*2*0.01
        gross = total_pnl
        trades = total_trades
        target = profit
        stoploss = loss
        if total_trades!=0:
            avg_profit_per_trade = net/total_trades
        else:
            avg_profit_per_trade = 0
        win_rate = win_rate
        long_win_rate = long_wins
        short_win_rate = short_wins
        leverage = leverage
        average_duration = average_duration

        return net, gross, trades, target, stoploss, avg_profit_per_trade, win_rate, long_win_rate, short_win_rate, leverage, average_duration

"""LMF MAIN BACK TESTER, BUILD SUCCESSFULLY, ONLY THE PART WITH PRE-EXISTENT DF"""
def backtest_lmf(start_date, end_date=None, coin='BTCUSDT', coin1='BTC/USDT', timeframe='1m', leverage=20, profit=2, loss=2,
                 short_window=50, long_window=200, df=None):
    """
    Backtest function for SMA crossover strategy.
    - Fetch all data at once and iterate over it to detect SMA crossovers.
    - Simulate trades based on detected crossovers and calculate PnL.

    :param start_date: Starting date for the backtest (UTC format 'YYYY-MM-DDT00:00:00Z').
    :param end_date: End date for the backtest (if not provided, uses current date).
    :param coin: Symbol for trading (default is 'BTCUSDT').
    :param coin1: Symbol for OHLCV data (default is 'BTC/USDT').
    :param timeframe: Timeframe for OHLCV data (default is '1m').
    :param leverage: Leverage to apply on trades (default is 20).
    :param short_window: Period for the short-term SMA (default is 50).
    :param long_window: Period for the long-term SMA (default is 200).
    """
    total_pnl = 0
    pnl_per_trade = []
    cumulative_pnl = []
    hours_since_start = []

    stop_loss_cases = 0
    target_hit_cases = 0

    trade_durations = []

    # New statistics tracking variables
    long_wins = 0
    short_wins = 0
    long_losses = 0
    short_losses = 0

    if df is None:
        # Initialize exchange and utility objects
        EXCHANGE = 'binance'
        exchange_class = getattr(ccxt, EXCHANGE)
        exchange = exchange_class({
            'enableRateLimit': True,  # required by the Manual
        })

        util = utilities(exchange)

        # Handle end_date if not provided
        if end_date is None:
            end_date = datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%S')
            date_obj = datetime.strptime(end_date, '%Y-%m-%dT%H:%M:%S')
            end_date = date_obj.strftime('%Y-%m-%dT%H:%M') + ':00Z'

        # Fetch OHLCV data for the full range
        starter = time.time()
        print(f"Trying to request data from {start_date} till {end_date} on timeframe {timeframe}...")
        try:
            ohlcv_data, _ = util.fetch_ohlcv(coin1, timeframe, start_date, end_date)
        except Exception as e:
            exit(f"Unable to fetch data, error:\n{e}")
        print(f"Data fetched after {time.time() - starter} seconds and starting backtesting")

        # Convert OHLCV data into a DataFrame
        df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('timestamp', inplace=True)

        # Detect SMA crossovers

        df = laguerre_multi_filter(df)

        # Variables to track trade status
        trade_active = False
        entry_price = None
        stop_loss = None
        target_price = None
        trade_open_time = None
        is_long_trade = None

        # Iterate over the DataFrame (full dataset)
        for i in range(len(df)):
            # Print current PnL before checking for a new trade
            if not trade_active:
                # Check for bullish crossover to open a long trade
                if df['bullish_crossover'].iloc[i]:
                    print(f"Bullish crossover detected on {df.index[i]}")

                    # Enter a new long trade
                    entry_price = df['close'].iloc[i]
                    stop_loss = entry_price * (1 - (loss / 100))  # Stop-loss based on loss percentage
                    target_price = entry_price * (1 + (profit / 100))  # Target based on profit percentage
                    trade_active = True
                    is_long_trade = True
                    trade_open_time = df.index[i]
                    print(f"Current PnL: {total_pnl:.2f}%")
                    print(
                        f"Entered long trade at {entry_price} on {trade_open_time} with stop-loss at {stop_loss} and target at {target_price}")

                # Check for bearish crossover to open a short trade
                elif df['bearish_crossover'].iloc[i]:
                    print(f"Bearish crossover detected on {df.index[i]}")

                    # Enter a new short trade
                    entry_price = df['close'].iloc[i]
                    stop_loss = entry_price * (1 + (loss / 100))  # Stop-loss above entry price for short trade
                    target_price = entry_price * (1 - (profit / 100))  # Profit target below entry price for short trade
                    trade_active = True
                    is_long_trade = False
                    trade_open_time = df.index[i]

                    print(
                        f"Entered short trade at {entry_price} on {trade_open_time} with stop-loss at {stop_loss} and target at {target_price}")

            if trade_active:
                # Simulate the trade by tracking PnL
                current_price = df['close'].iloc[i]

                # Check for stop-loss hit (based on whether it's a long or short trade)
                if is_long_trade and current_price <= stop_loss:
                    trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                    stop_loss_cases += 1
                    print(f"Stop-loss hit for long trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    long_losses += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                elif not is_long_trade and current_price >= stop_loss:
                    trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                    stop_loss_cases += 1
                    print(f"Stop-loss hit for short trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    short_losses += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                # Check for target hit
                elif is_long_trade and current_price >= target_price:
                    trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                    target_hit_cases += 1
                    print(f"Target hit for long trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    long_wins += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                elif not is_long_trade and current_price <= target_price:
                    trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                    target_hit_cases += 1
                    print(f"Target hit for short trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    short_wins += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                # If no stop-loss or target hit, close the trade at the end of data
                if i == len(df) - 1:
                    trade_pnl = ((entry_price - current_price) / entry_price) * leverage * 100
                    print(f"Trade closed at last price {current_price} on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                    trade_active = False  # Close the trade

        # Statistics summary
        total_trades = target_hit_cases + stop_loss_cases
        win_rate = (target_hit_cases / total_trades) * 100 if total_trades > 0 else 0
        loss_rate = (stop_loss_cases / total_trades) * 100 if total_trades > 0 else 0
        total_fees = leverage * total_trades * 2 * 0.01

        print("\nStatistics: using params: profit = {profit} loss = {loss}")
        print(f"Total PNL: {total_pnl:.2f}%. Total trades: {total_trades}. Total Fees: {total_fees:.2f}%")
        print(f"Win rate: {win_rate:.2f}%. Loss rate: {loss_rate:.2f}%")
        print(f"Long trades won: {long_wins}. Long trades lost: {long_losses}.")
        print(f"Short trades won: {short_wins}. Short trades lost: {short_losses}.")

        # Plot cumulative PnL over time
        plt.figure(figsize=(10, 6))
        plt.plot(hours_since_start, cumulative_pnl, marker='o')
        plt.title(f'Cumulative PnL Over Time -- SMA Strategy -- Period: {start_date}')
        plt.xlabel('Hours Since Start')
        plt.ylabel('Cumulative PnL (%)')
        plt.grid(True)
        plt.show()

        return total_pnl - total_trades * leverage * 2 * 0.01
    else:
        print("running iwth reselected df...")
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('timestamp', inplace=True)

        # Detect SMA crossovers
        df = laguerre_multi_filter(df)

        # Variables to track trade status
        trade_active = False
        entry_price = None
        stop_loss = None
        target_price = None
        trade_open_time = None
        is_long_trade = None

        # Iterate over the DataFrame (full dataset)
        for i in range(len(df)):
            # Print current PnL before checking for a new trade
            if not trade_active:
                # Check for bullish crossover to open a long trade
                if df['bullish_crossover'].iloc[i]:
                    # print(f"Bullish crossover detected on {df.index[i]}")

                    # Enter a new long trade
                    entry_price = df['close'].iloc[i]
                    stop_loss = entry_price * (1 - (loss / 100))  # Stop-loss based on loss percentage
                    target_price = entry_price * (1 + (profit / 100))  # Target based on profit percentage
                    trade_active = True
                    is_long_trade = True
                    trade_open_time = df.index[i]
                    trade_open_time = df.index[i]
                    # print(f"Current PnL: {total_pnl:.2f}%")
                    # print(
                    # f"Entered long trade at {entry_price} on {trade_open_time} with stop-loss at {stop_loss} and target at {target_price}")

                # Check for bearish crossover to open a short trade
                elif df['bearish_crossover'].iloc[i]:
                    # print(f"Bearish crossover detected on {df.index[i]}")

                    # Enter a new short trade
                    entry_price = df['close'].iloc[i]
                    stop_loss = entry_price * (1 + (loss / 100))  # Stop-loss above entry price for short trade
                    target_price = entry_price * (1 - (profit / 100))  # Profit target below entry price for short trade
                    trade_active = True
                    is_long_trade = False
                    trade_open_time = df.index[i]
                    trade_open_time = df.index[i]

                    # print(
                    # f"Entered short trade at {entry_price} on {trade_open_time} with stop-loss at {stop_loss} and target at {target_price}")

            if trade_active:
                # Simulate the trade by tracking PnL
                current_price = df['close'].iloc[i]

                # Check for stop-loss hit (based on whether it's a long or short trade)
                if is_long_trade and current_price <= stop_loss:
                    trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                    stop_loss_cases += 1
                    # print(f"Stop-loss hit for long trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    long_losses += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                    trade_close_time = df.index[i]
                    trade_duration = (trade_close_time - trade_open_time).total_seconds() / 60
                    trade_durations.append(trade_duration)

                elif not is_long_trade and current_price >= stop_loss:
                    trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                    stop_loss_cases += 1
                    # print(f"Stop-loss hit for short trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    short_losses += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                    trade_close_time = df.index[i]
                    trade_duration = (trade_close_time - trade_open_time).total_seconds() / 60
                    trade_durations.append(trade_duration)

                # Check for target hit
                elif is_long_trade and current_price >= target_price:
                    trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                    target_hit_cases += 1
                    # print(f"Target hit for long trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    long_wins += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                    trade_close_time = df.index[i]
                    trade_duration = (trade_close_time - trade_open_time).total_seconds() / 60
                    trade_durations.append(trade_duration)

                elif not is_long_trade and current_price <= target_price:
                    trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                    target_hit_cases += 1
                    # print(f"Target hit for short trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    short_wins += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                    trade_close_time = df.index[i]
                    trade_duration = (trade_close_time - trade_open_time).total_seconds() / 60
                    trade_durations.append(trade_duration)

                # If no stop-loss or target hit, close the trade at the end of data
                if i == len(df) - 1:
                    trade_pnl = ((entry_price - current_price) / entry_price) * leverage * 100
                    # print(f"Trade closed at last price {current_price} on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                    trade_active = False  # Close the trade

                    trade_close_time = df.index[i]
                    trade_duration = (trade_close_time - trade_open_time).total_seconds() / 60
                    trade_durations.append(trade_duration)

        # Statistics summary
        total_trades = target_hit_cases + stop_loss_cases
        win_rate = (target_hit_cases / total_trades) * 100 if total_trades > 0 else 0
        loss_rate = (stop_loss_cases / total_trades) * 100 if total_trades > 0 else 0
        total_fees = leverage * total_trades * 2 * 0.01

        if len(trade_durations) > 0:
            average_duration = sum(trade_durations) / len(trade_durations)
            print(f"Average trade duration: {average_duration:.2f} minutes")
        else:
            average_duration = 0
            print("No trades were made, so average trade duration is 0")

        print(f"\nStatistics: using pre-defined df and params: profit = {profit} loss = {loss}")
        print(f"Total PNL: {total_pnl:.2f}%. Total trades: {total_trades}. Total Fees: {total_fees:.2f}%")
        print(f"Win rate: {win_rate:.2f}%. Loss rate: {loss_rate:.2f}%")
        print(f"Long trades won: {long_wins}. Long trades lost: {long_losses}.")
        print(f"Short trades won: {short_wins}. Short trades lost: {short_losses}.")

        net = total_pnl - total_trades * leverage * 2 * 0.01
        gross = total_pnl
        trades = total_trades
        target = profit
        stoploss = loss
        avg_profit_per_trade = net / total_trades
        win_rate = win_rate
        long_win_rate = long_wins
        short_win_rate = short_wins
        leverage = leverage
        average_duration = average_duration

        return net, gross, trades, target, stoploss, avg_profit_per_trade, win_rate, long_win_rate, short_win_rate, leverage, average_duration

"""ATF MAIN BACK TESTER, BUILD SUCCESSFULLY, ONLY THE PART WITH PRE-EXISTENT DF"""
def backtest_atf(start_date, end_date=None, coin='BTCUSDT', coin1='BTC/USDT', timeframe='1m', leverage=20, profit=2, loss=2,
                 short_window=50, long_window=200, df=None):
    """
    Backtest function for SMA crossover strategy.
    - Fetch all data at once and iterate over it to detect SMA crossovers.
    - Simulate trades based on detected crossovers and calculate PnL.

    :param start_date: Starting date for the backtest (UTC format 'YYYY-MM-DDT00:00:00Z').
    :param end_date: End date for the backtest (if not provided, uses current date).
    :param coin: Symbol for trading (default is 'BTCUSDT').
    :param coin1: Symbol for OHLCV data (default is 'BTC/USDT').
    :param timeframe: Timeframe for OHLCV data (default is '1m').
    :param leverage: Leverage to apply on trades (default is 20).
    :param short_window: Period for the short-term SMA (default is 50).
    :param long_window: Period for the long-term SMA (default is 200).
    """
    total_pnl = 0
    pnl_per_trade = []
    cumulative_pnl = []
    hours_since_start = []

    stop_loss_cases = 0
    target_hit_cases = 0

    trade_durations = []

    # New statistics tracking variables
    long_wins = 0
    short_wins = 0
    long_losses = 0
    short_losses = 0

    if df is None:
        # Initialize exchange and utility objects
        EXCHANGE = 'binance'
        exchange_class = getattr(ccxt, EXCHANGE)
        exchange = exchange_class({
            'enableRateLimit': True,  # required by the Manual
        })

        util = utilities(exchange)

        # Handle end_date if not provided
        if end_date is None:
            end_date = datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%S')
            date_obj = datetime.strptime(end_date, '%Y-%m-%dT%H:%M:%S')
            end_date = date_obj.strftime('%Y-%m-%dT%H:%M') + ':00Z'

        # Fetch OHLCV data for the full range
        starter = time.time()
        print(f"Trying to request data from {start_date} till {end_date} on timeframe {timeframe}...")
        try:
            ohlcv_data, _ = util.fetch_ohlcv(coin1, timeframe, start_date, end_date)
        except Exception as e:
            exit(f"Unable to fetch data, error:\n{e}")
        print(f"Data fetched after {time.time() - starter} seconds and starting backtesting")

        # Convert OHLCV data into a DataFrame
        df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('timestamp', inplace=True)

        # Detect SMA crossovers

        df = adaptive_trend_finder_strategy(df)

        # Variables to track trade status
        trade_active = False
        entry_price = None
        stop_loss = None
        target_price = None
        trade_open_time = None
        is_long_trade = None

        # Iterate over the DataFrame (full dataset)
        for i in range(len(df)):
            # Print current PnL before checking for a new trade
            if not trade_active:
                # Check for bullish crossover to open a long trade
                if df['bullish_crossover'].iloc[i]:
                    print(f"Bullish crossover detected on {df.index[i]}")

                    # Enter a new long trade
                    entry_price = df['close'].iloc[i]
                    stop_loss = entry_price * (1 - (loss / 100))  # Stop-loss based on loss percentage
                    target_price = entry_price * (1 + (profit / 100))  # Target based on profit percentage
                    trade_active = True
                    is_long_trade = True
                    trade_open_time = df.index[i]
                    print(f"Current PnL: {total_pnl:.2f}%")
                    print(
                        f"Entered long trade at {entry_price} on {trade_open_time} with stop-loss at {stop_loss} and target at {target_price}")

                # Check for bearish crossover to open a short trade
                elif df['bearish_crossover'].iloc[i]:
                    print(f"Bearish crossover detected on {df.index[i]}")

                    # Enter a new short trade
                    entry_price = df['close'].iloc[i]
                    stop_loss = entry_price * (1 + (loss / 100))  # Stop-loss above entry price for short trade
                    target_price = entry_price * (1 - (profit / 100))  # Profit target below entry price for short trade
                    trade_active = True
                    is_long_trade = False
                    trade_open_time = df.index[i]

                    print(
                        f"Entered short trade at {entry_price} on {trade_open_time} with stop-loss at {stop_loss} and target at {target_price}")

            if trade_active:
                # Simulate the trade by tracking PnL
                current_price = df['close'].iloc[i]

                # Check for stop-loss hit (based on whether it's a long or short trade)
                if is_long_trade and current_price <= stop_loss:
                    trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                    stop_loss_cases += 1
                    print(f"Stop-loss hit for long trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    long_losses += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                elif not is_long_trade and current_price >= stop_loss:
                    trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                    stop_loss_cases += 1
                    print(f"Stop-loss hit for short trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    short_losses += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                # Check for target hit
                elif is_long_trade and current_price >= target_price:
                    trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                    target_hit_cases += 1
                    print(f"Target hit for long trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    long_wins += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                elif not is_long_trade and current_price <= target_price:
                    trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                    target_hit_cases += 1
                    print(f"Target hit for short trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    short_wins += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                # If no stop-loss or target hit, close the trade at the end of data
                if i == len(df) - 1:
                    trade_pnl = ((entry_price - current_price) / entry_price) * leverage * 100
                    print(f"Trade closed at last price {current_price} on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                    trade_active = False  # Close the trade

        # Statistics summary
        total_trades = target_hit_cases + stop_loss_cases
        win_rate = (target_hit_cases / total_trades) * 100 if total_trades > 0 else 0
        loss_rate = (stop_loss_cases / total_trades) * 100 if total_trades > 0 else 0
        total_fees = leverage * total_trades * 2 * 0.01

        print("\nStatistics: using params: profit = {profit} loss = {loss}")
        print(f"Total PNL: {total_pnl:.2f}%. Total trades: {total_trades}. Total Fees: {total_fees:.2f}%")
        print(f"Win rate: {win_rate:.2f}%. Loss rate: {loss_rate:.2f}%")
        print(f"Long trades won: {long_wins}. Long trades lost: {long_losses}.")
        print(f"Short trades won: {short_wins}. Short trades lost: {short_losses}.")

        # Plot cumulative PnL over time
        plt.figure(figsize=(10, 6))
        plt.plot(hours_since_start, cumulative_pnl, marker='o')
        plt.title(f'Cumulative PnL Over Time -- SMA Strategy -- Period: {start_date}')
        plt.xlabel('Hours Since Start')
        plt.ylabel('Cumulative PnL (%)')
        plt.grid(True)
        plt.show()

        return total_pnl - total_trades * leverage * 2 * 0.01
    else:
        print("running iwth reselected df...")
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('timestamp', inplace=True)

        # Detect SMA crossovers
        df = adaptive_trend_finder_strategy(df)

        # Variables to track trade status
        trade_active = False
        entry_price = None
        stop_loss = None
        target_price = None
        trade_open_time = None
        is_long_trade = None

        # Iterate over the DataFrame (full dataset)
        for i in range(len(df)):
            # Print current PnL before checking for a new trade
            if not trade_active:
                # Check for bullish crossover to open a long trade
                if df['bullish_crossover'].iloc[i]:
                    # print(f"Bullish crossover detected on {df.index[i]}")

                    # Enter a new long trade
                    entry_price = df['close'].iloc[i]
                    stop_loss = entry_price * (1 - (loss / 100))  # Stop-loss based on loss percentage
                    target_price = entry_price * (1 + (profit / 100))  # Target based on profit percentage
                    trade_active = True
                    is_long_trade = True
                    trade_open_time = df.index[i]
                    trade_open_time = df.index[i]
                    # print(f"Current PnL: {total_pnl:.2f}%")
                    # print(
                    # f"Entered long trade at {entry_price} on {trade_open_time} with stop-loss at {stop_loss} and target at {target_price}")

                # Check for bearish crossover to open a short trade
                elif df['bearish_crossover'].iloc[i]:
                    # print(f"Bearish crossover detected on {df.index[i]}")

                    # Enter a new short trade
                    entry_price = df['close'].iloc[i]
                    stop_loss = entry_price * (1 + (loss / 100))  # Stop-loss above entry price for short trade
                    target_price = entry_price * (1 - (profit / 100))  # Profit target below entry price for short trade
                    trade_active = True
                    is_long_trade = False
                    trade_open_time = df.index[i]
                    trade_open_time = df.index[i]

                    # print(
                    # f"Entered short trade at {entry_price} on {trade_open_time} with stop-loss at {stop_loss} and target at {target_price}")

            if trade_active:
                # Simulate the trade by tracking PnL
                current_price = df['close'].iloc[i]

                # Check for stop-loss hit (based on whether it's a long or short trade)
                if is_long_trade and current_price <= stop_loss:
                    trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                    stop_loss_cases += 1
                    # print(f"Stop-loss hit for long trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    long_losses += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                    trade_close_time = df.index[i]
                    trade_duration = (trade_close_time - trade_open_time).total_seconds() / 60
                    trade_durations.append(trade_duration)

                elif not is_long_trade and current_price >= stop_loss:
                    trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                    stop_loss_cases += 1
                    # print(f"Stop-loss hit for short trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    short_losses += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                    trade_close_time = df.index[i]
                    trade_duration = (trade_close_time - trade_open_time).total_seconds() / 60
                    trade_durations.append(trade_duration)

                # Check for target hit
                elif is_long_trade and current_price >= target_price:
                    trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                    target_hit_cases += 1
                    # print(f"Target hit for long trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    long_wins += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                    trade_close_time = df.index[i]
                    trade_duration = (trade_close_time - trade_open_time).total_seconds() / 60
                    trade_durations.append(trade_duration)

                elif not is_long_trade and current_price <= target_price:
                    trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                    target_hit_cases += 1
                    # print(f"Target hit for short trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    short_wins += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                    trade_close_time = df.index[i]
                    trade_duration = (trade_close_time - trade_open_time).total_seconds() / 60
                    trade_durations.append(trade_duration)

                # If no stop-loss or target hit, close the trade at the end of data
                if i == len(df) - 1:
                    trade_pnl = ((entry_price - current_price) / entry_price) * leverage * 100
                    # print(f"Trade closed at last price {current_price} on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                    trade_active = False  # Close the trade

                    trade_close_time = df.index[i]
                    trade_duration = (trade_close_time - trade_open_time).total_seconds() / 60
                    trade_durations.append(trade_duration)

        # Statistics summary
        total_trades = target_hit_cases + stop_loss_cases
        win_rate = (target_hit_cases / total_trades) * 100 if total_trades > 0 else 0
        loss_rate = (stop_loss_cases / total_trades) * 100 if total_trades > 0 else 0
        total_fees = leverage * total_trades * 2 * 0.01

        if len(trade_durations) > 0:
            average_duration = sum(trade_durations) / len(trade_durations)
            print(f"Average trade duration: {average_duration:.2f} minutes")
        else:
            average_duration = 0
            print("No trades were made, so average trade duration is 0")

        print(f"\nStatistics: using pre-defined df and params: profit = {profit} loss = {loss}")
        print(f"Total PNL: {total_pnl:.2f}%. Total trades: {total_trades}. Total Fees: {total_fees:.2f}%")
        print(f"Win rate: {win_rate:.2f}%. Loss rate: {loss_rate:.2f}%")
        print(f"Long trades won: {long_wins}. Long trades lost: {long_losses}.")
        print(f"Short trades won: {short_wins}. Short trades lost: {short_losses}.")

        net = total_pnl - total_trades * leverage * 2 * 0.01
        gross = total_pnl
        trades = total_trades
        target = profit
        stoploss = loss
        avg_profit_per_trade = net / total_trades
        win_rate = win_rate
        long_win_rate = long_wins
        short_win_rate = short_wins
        leverage = leverage
        average_duration = average_duration

        return net, gross, trades, target, stoploss, avg_profit_per_trade, win_rate, long_win_rate, short_win_rate, leverage, average_duration

"""BJORDUM KEY LEVELS, MAIN BACK TESTER, BUILD SUCCESSFULLY, ONLY THE PART WITH PRE-EXISTENT DF"""
def backtest_bjordum_key_levels(start_date, end_date=None, coin='BTCUSDT', coin1='BTC/USDT', timeframe='1m', leverage=20, profit=2, loss=2,
                 short_window=50, long_window=200, df=None, mode='normal'):
    """
    Backtest function for SMA crossover strategy.
    - Fetch all data at once and iterate over it to detect SMA crossovers.
    - Simulate trades based on detected crossovers and calculate PnL.

    :param start_date: Starting date for the backtest (UTC format 'YYYY-MM-DDT00:00:00Z').
    :param end_date: End date for the backtest (if not provided, uses current date).
    :param coin: Symbol for trading (default is 'BTCUSDT').
    :param coin1: Symbol for OHLCV data (default is 'BTC/USDT').
    :param timeframe: Timeframe for OHLCV data (default is '1m').
    :param leverage: Leverage to apply on trades (default is 20).
    :param short_window: Period for the short-term SMA (default is 50).
    :param long_window: Period for the long-term SMA (default is 200).
    """
    total_pnl = 0
    pnl_per_trade = []
    cumulative_pnl = []
    hours_since_start = []

    stop_loss_cases = 0
    target_hit_cases = 0

    trade_durations = []

    # New statistics tracking variables
    long_wins = 0
    short_wins = 0
    long_losses = 0
    short_losses = 0

    if df is None:
        # Initialize exchange and utility objects
        EXCHANGE = 'binance'
        exchange_class = getattr(ccxt, EXCHANGE)
        exchange = exchange_class({
            'enableRateLimit': True,  # required by the Manual
        })

        util = utilities(exchange)

        # Handle end_date if not provided
        if end_date is None:
            end_date = datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%S')
            date_obj = datetime.strptime(end_date, '%Y-%m-%dT%H:%M:%S')
            end_date = date_obj.strftime('%Y-%m-%dT%H:%M') + ':00Z'

        # Fetch OHLCV data for the full range
        starter = time.time()
        print(f"Trying to request data from {start_date} till {end_date} on timeframe {timeframe}...")
        try:
            ohlcv_data, _ = util.fetch_ohlcv(coin1, timeframe, start_date, end_date)
        except Exception as e:
            exit(f"Unable to fetch data, error:\n{e}")
        print(f"Data fetched after {time.time() - starter} seconds and starting backtesting")

        # Convert OHLCV data into a DataFrame
        df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('timestamp', inplace=True)

        # Detect SMA crossovers

        df = calculate_bjorgum_key_levels(df)

        # Variables to track trade status
        trade_active = False
        entry_price = None
        stop_loss = None
        target_price = None
        trade_open_time = None
        is_long_trade = None

        # Iterate over the DataFrame (full dataset)
        for i in range(len(df)):
            # Print current PnL before checking for a new trade
            if not trade_active:
                # Check for bullish crossover to open a long trade
                if df['bullish_crossover'].iloc[i]:
                    print(f"Bullish crossover detected on {df.index[i]}")

                    # Enter a new long trade
                    entry_price = df['close'].iloc[i]
                    stop_loss = entry_price * (1 - (loss / 100))  # Stop-loss based on loss percentage
                    target_price = entry_price * (1 + (profit / 100))  # Target based on profit percentage
                    trade_active = True
                    is_long_trade = True
                    trade_open_time = df.index[i]
                    print(f"Current PnL: {total_pnl:.2f}%")
                    print(
                        f"Entered long trade at {entry_price} on {trade_open_time} with stop-loss at {stop_loss} and target at {target_price}")

                # Check for bearish crossover to open a short trade
                elif df['bearish_crossover'].iloc[i]:
                    print(f"Bearish crossover detected on {df.index[i]}")

                    # Enter a new short trade
                    entry_price = df['close'].iloc[i]
                    stop_loss = entry_price * (1 + (loss / 100))  # Stop-loss above entry price for short trade
                    target_price = entry_price * (1 - (profit / 100))  # Profit target below entry price for short trade
                    trade_active = True
                    is_long_trade = False
                    trade_open_time = df.index[i]

                    print(
                        f"Entered short trade at {entry_price} on {trade_open_time} with stop-loss at {stop_loss} and target at {target_price}")

            if trade_active:
                # Simulate the trade by tracking PnL
                current_price = df['close'].iloc[i]

                # Check for stop-loss hit (based on whether it's a long or short trade)
                if is_long_trade and current_price <= stop_loss:
                    trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                    stop_loss_cases += 1
                    print(f"Stop-loss hit for long trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    long_losses += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                elif not is_long_trade and current_price >= stop_loss:
                    trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                    stop_loss_cases += 1
                    print(f"Stop-loss hit for short trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    short_losses += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                # Check for target hit
                elif is_long_trade and current_price >= target_price:
                    trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                    target_hit_cases += 1
                    print(f"Target hit for long trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    long_wins += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                elif not is_long_trade and current_price <= target_price:
                    trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                    target_hit_cases += 1
                    print(f"Target hit for short trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    short_wins += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                # If no stop-loss or target hit, close the trade at the end of data
                if i == len(df) - 1:
                    trade_pnl = ((entry_price - current_price) / entry_price) * leverage * 100
                    print(f"Trade closed at last price {current_price} on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                    trade_active = False  # Close the trade

        # Statistics summary
        total_trades = target_hit_cases + stop_loss_cases
        win_rate = (target_hit_cases / total_trades) * 100 if total_trades > 0 else 0
        loss_rate = (stop_loss_cases / total_trades) * 100 if total_trades > 0 else 0
        total_fees = leverage * total_trades * 2 * 0.01

        print("\nStatistics: using params: profit = {profit} loss = {loss}")
        print(f"Total PNL: {total_pnl:.2f}%. Total trades: {total_trades}. Total Fees: {total_fees:.2f}%")
        print(f"Win rate: {win_rate:.2f}%. Loss rate: {loss_rate:.2f}%")
        print(f"Long trades won: {long_wins}. Long trades lost: {long_losses}.")
        print(f"Short trades won: {short_wins}. Short trades lost: {short_losses}.")

        # Plot cumulative PnL over time
        plt.figure(figsize=(10, 6))
        plt.plot(hours_since_start, cumulative_pnl, marker='o')
        plt.title(f'Cumulative PnL Over Time -- SMA Strategy -- Period: {start_date}')
        plt.xlabel('Hours Since Start')
        plt.ylabel('Cumulative PnL (%)')
        plt.grid(True)
        plt.show()

        return total_pnl - total_trades * leverage * 2 * 0.01
    else:
        print("running iwth reselected df...")
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('timestamp', inplace=True)

        # Detect SMA crossovers
        df = calculate_bjorgum_key_levels(df)

        # Variables to track trade status
        trade_active = False
        entry_price = None
        stop_loss = None
        target_price = None
        trade_open_time = None
        is_long_trade = None

        # Iterate over the DataFrame (full dataset)
        for i in range(len(df)):
            # Print current PnL before checking for a new trade
            if not trade_active:
                # Check for bullish crossover to open a long trade
                if df['bullish_crossover'].iloc[i]:
                    # print(f"Bullish crossover detected on {df.index[i]}")

                    # Enter a new long trade
                    entry_price = df['close'].iloc[i]
                    stop_loss = entry_price * (1 - (loss / 100))  # Stop-loss based on loss percentage
                    target_price = entry_price * (1 + (profit / 100))  # Target based on profit percentage
                    trade_active = True
                    is_long_trade = True
                    trade_open_time = df.index[i]
                    trade_open_time = df.index[i]
                    # print(f"Current PnL: {total_pnl:.2f}%")
                    # print(
                    # f"Entered long trade at {entry_price} on {trade_open_time} with stop-loss at {stop_loss} and target at {target_price}")

                # Check for bearish crossover to open a short trade
                elif df['bearish_crossover'].iloc[i]:
                    # print(f"Bearish crossover detected on {df.index[i]}")

                    # Enter a new short trade
                    entry_price = df['close'].iloc[i]
                    stop_loss = entry_price * (1 + (loss / 100))  # Stop-loss above entry price for short trade
                    target_price = entry_price * (1 - (profit / 100))  # Profit target below entry price for short trade
                    trade_active = True
                    is_long_trade = False
                    trade_open_time = df.index[i]
                    trade_open_time = df.index[i]

                    # print(
                    # f"Entered short trade at {entry_price} on {trade_open_time} with stop-loss at {stop_loss} and target at {target_price}")

            if trade_active:
                # Simulate the trade by tracking PnL
                current_price = df['close'].iloc[i]

                # Check for stop-loss hit (based on whether it's a long or short trade)
                if is_long_trade and current_price <= stop_loss:
                    trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                    stop_loss_cases += 1
                    # print(f"Stop-loss hit for long trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    long_losses += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                    trade_close_time = df.index[i]
                    trade_duration = (trade_close_time - trade_open_time).total_seconds() / 60
                    trade_durations.append(trade_duration)

                elif not is_long_trade and current_price >= stop_loss:
                    trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                    stop_loss_cases += 1
                    # print(f"Stop-loss hit for short trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    short_losses += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                    trade_close_time = df.index[i]
                    trade_duration = (trade_close_time - trade_open_time).total_seconds() / 60
                    trade_durations.append(trade_duration)

                # Check for target hit
                elif is_long_trade and current_price >= target_price:
                    trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                    target_hit_cases += 1
                    # print(f"Target hit for long trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    long_wins += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                    trade_close_time = df.index[i]
                    trade_duration = (trade_close_time - trade_open_time).total_seconds() / 60
                    trade_durations.append(trade_duration)

                elif not is_long_trade and current_price <= target_price:
                    trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                    target_hit_cases += 1
                    # print(f"Target hit for short trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    short_wins += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                    trade_close_time = df.index[i]
                    trade_duration = (trade_close_time - trade_open_time).total_seconds() / 60
                    trade_durations.append(trade_duration)

                # If no stop-loss or target hit, close the trade at the end of data
                if i == len(df) - 1:
                    trade_pnl = ((entry_price - current_price) / entry_price) * leverage * 100
                    # print(f"Trade closed at last price {current_price} on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                    trade_active = False  # Close the trade

                    trade_close_time = df.index[i]
                    trade_duration = (trade_close_time - trade_open_time).total_seconds() / 60
                    trade_durations.append(trade_duration)

        # Statistics summary
        total_trades = target_hit_cases + stop_loss_cases
        win_rate = (target_hit_cases / total_trades) * 100 if total_trades > 0 else 0
        loss_rate = (stop_loss_cases / total_trades) * 100 if total_trades > 0 else 0
        total_fees = leverage * total_trades * 2 * 0.01

        if len(trade_durations) > 0:
            average_duration = sum(trade_durations) / len(trade_durations)
            print(f"Average trade duration: {average_duration:.2f} minutes")
        else:
            average_duration = 0
            print("No trades were made, so average trade duration is 0")

        print(f"\nStatistics: using pre-defined df and params: profit = {profit} loss = {loss}")
        print(f"Total PNL: {total_pnl:.2f}%. Total trades: {total_trades}. Total Fees: {total_fees:.2f}%")
        print(f"Win rate: {win_rate:.2f}%. Loss rate: {loss_rate:.2f}%")
        print(f"Long trades won: {long_wins}. Long trades lost: {long_losses}.")
        print(f"Short trades won: {short_wins}. Short trades lost: {short_losses}.")

        net = total_pnl - total_trades * leverage * 2 * 0.01
        gross = total_pnl
        trades = total_trades
        target = profit
        stoploss = loss
        avg_profit_per_trade = net / total_trades
        win_rate = win_rate
        long_win_rate = long_wins
        short_win_rate = short_wins
        leverage = leverage
        average_duration = average_duration

        return net, gross, trades, target, stoploss, avg_profit_per_trade, win_rate, long_win_rate, short_win_rate, leverage, average_duration

"""BJORDUM KEY LEVELS, ATF, LMF COMBINED, MAIN BACK TESTER, BUILD SUCCESSFULLY, ONLY THE PART WITH PRE-EXISTENT DF"""
def backtest_kl_lmf_atf(start_date, end_date=None, coin='BTCUSDT', coin1='BTC/USDT', timeframe='1m', leverage=20, profit=2, loss=2,
                 short_window=50, long_window=200, df=None, mode='normal'):
    """
    Backtest function for SMA crossover strategy.
    - Fetch all data at once and iterate over it to detect SMA crossovers.
    - Simulate trades based on detected crossovers and calculate PnL.

    :param start_date: Starting date for the backtest (UTC format 'YYYY-MM-DDT00:00:00Z').
    :param end_date: End date for the backtest (if not provided, uses current date).
    :param coin: Symbol for trading (default is 'BTCUSDT').
    :param coin1: Symbol for OHLCV data (default is 'BTC/USDT').
    :param timeframe: Timeframe for OHLCV data (default is '1m').
    :param leverage: Leverage to apply on trades (default is 20).
    :param short_window: Period for the short-term SMA (default is 50).
    :param long_window: Period for the long-term SMA (default is 200).
    """
    total_pnl = 0
    pnl_per_trade = []
    cumulative_pnl = []
    hours_since_start = []

    stop_loss_cases = 0
    target_hit_cases = 0

    trade_durations = []

    # New statistics tracking variables
    long_wins = 0
    short_wins = 0
    long_losses = 0
    short_losses = 0

    if df is None:
        # Initialize exchange and utility objects
        EXCHANGE = 'binance'
        exchange_class = getattr(ccxt, EXCHANGE)
        exchange = exchange_class({
            'enableRateLimit': True,  # required by the Manual
        })

        util = utilities(exchange)

        # Handle end_date if not provided
        if end_date is None:
            end_date = datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%S')
            date_obj = datetime.strptime(end_date, '%Y-%m-%dT%H:%M:%S')
            end_date = date_obj.strftime('%Y-%m-%dT%H:%M') + ':00Z'

        # Fetch OHLCV data for the full range
        starter = time.time()
        print(f"Trying to request data from {start_date} till {end_date} on timeframe {timeframe}...")
        try:
            ohlcv_data, _ = util.fetch_ohlcv(coin1, timeframe, start_date, end_date)
        except Exception as e:
            exit(f"Unable to fetch data, error:\n{e}")
        print(f"Data fetched after {time.time() - starter} seconds and starting backtesting")

        # Convert OHLCV data into a DataFrame
        df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('timestamp', inplace=True)

        # Detect SMA crossovers
        lmf = laguerre_multi_filter(df.copy())
        bjo_kl = calculate_bjorgum_key_levels(df.copy())
        atf = adaptive_trend_finder_strategy(df.copy())

        # Variables to track trade status
        trade_active = False
        entry_price = None
        stop_loss = None
        target_price = None
        trade_open_time = None
        is_long_trade = None

        # Iterate over the DataFrame (full dataset)
        for i in range(len(df)):
            # Print current PnL before checking for a new trade
            if not trade_active:
                # Check for bullish crossover to open a long trade
                if atf['bullish_crossover'].iloc[i] and lmf['bullish_crossover'].iloc[i] and bjo_kl['bullish_crossover'].iloc[i]:
                    print(f"Bullish crossover detected on {df.index[i]}")

                    # Enter a new long trade
                    entry_price = df['close'].iloc[i]
                    stop_loss = entry_price * (1 - (loss / 100))  # Stop-loss based on loss percentage
                    target_price = entry_price * (1 + (profit / 100))  # Target based on profit percentage
                    trade_active = True
                    is_long_trade = True
                    trade_open_time = df.index[i]
                    print(f"Current PnL: {total_pnl:.2f}%")
                    print(
                        f"Entered long trade at {entry_price} on {trade_open_time} with stop-loss at {stop_loss} and target at {target_price}")

                # Check for bearish crossover to open a short trade
                elif atf['bearish_crossover'].iloc[i] and lmf['bearish_crossover'].iloc[i] and bjo_kl['bearish_crossover'].iloc[i]:
                    print(f"Bearish crossover detected on {df.index[i]}")

                    # Enter a new short trade
                    entry_price = df['close'].iloc[i]
                    stop_loss = entry_price * (1 + (loss / 100))  # Stop-loss above entry price for short trade
                    target_price = entry_price * (1 - (profit / 100))  # Profit target below entry price for short trade
                    trade_active = True
                    is_long_trade = False
                    trade_open_time = df.index[i]

                    print(
                        f"Entered short trade at {entry_price} on {trade_open_time} with stop-loss at {stop_loss} and target at {target_price}")

            if trade_active:
                # Simulate the trade by tracking PnL
                current_price = df['close'].iloc[i]

                # Check for stop-loss hit (based on whether it's a long or short trade)
                if is_long_trade and current_price <= stop_loss:
                    trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                    stop_loss_cases += 1
                    print(f"Stop-loss hit for long trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    long_losses += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                elif not is_long_trade and current_price >= stop_loss:
                    trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                    stop_loss_cases += 1
                    print(f"Stop-loss hit for short trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    short_losses += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                # Check for target hit
                elif is_long_trade and current_price >= target_price:
                    trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                    target_hit_cases += 1
                    print(f"Target hit for long trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    long_wins += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                elif not is_long_trade and current_price <= target_price:
                    trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                    target_hit_cases += 1
                    print(f"Target hit for short trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    short_wins += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                # If no stop-loss or target hit, close the trade at the end of data
                if i == len(df) - 1:
                    trade_pnl = ((entry_price - current_price) / entry_price) * leverage * 100
                    print(f"Trade closed at last price {current_price} on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                    trade_active = False  # Close the trade

        # Statistics summary
        total_trades = target_hit_cases + stop_loss_cases
        win_rate = (target_hit_cases / total_trades) * 100 if total_trades > 0 else 0
        loss_rate = (stop_loss_cases / total_trades) * 100 if total_trades > 0 else 0
        total_fees = leverage * total_trades * 2 * 0.01

        print("\nStatistics: using params: profit = {profit} loss = {loss}")
        print(f"Total PNL: {total_pnl:.2f}%. Total trades: {total_trades}. Total Fees: {total_fees:.2f}%")
        print(f"Win rate: {win_rate:.2f}%. Loss rate: {loss_rate:.2f}%")
        print(f"Long trades won: {long_wins}. Long trades lost: {long_losses}.")
        print(f"Short trades won: {short_wins}. Short trades lost: {short_losses}.")

        # Plot cumulative PnL over time
        plt.figure(figsize=(10, 6))
        plt.plot(hours_since_start, cumulative_pnl, marker='o')
        plt.title(f'Cumulative PnL Over Time -- SMA Strategy -- Period: {start_date}')
        plt.xlabel('Hours Since Start')
        plt.ylabel('Cumulative PnL (%)')
        plt.grid(True)
        plt.show()

        return total_pnl - total_trades * leverage * 2 * 0.01
    else:
        print("running iwth reselected df...")
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('timestamp', inplace=True)

        # Detect SMA crossovers
        lmf = laguerre_multi_filter(df.copy())
        bjo_kl = calculate_bjorgum_key_levels(df.copy())
        atf = adaptive_trend_finder_strategy(df.copy())

        # Variables to track trade status
        trade_active = False
        entry_price = None
        stop_loss = None
        target_price = None
        trade_open_time = None
        is_long_trade = None

        # Iterate over the DataFrame (full dataset)
        for i in range(len(df)):
            # Print current PnL before checking for a new trade
            if not trade_active:
                # Check for bullish crossover to open a long trade
                if atf['bullish_crossover'].iloc[i] and lmf['bullish_crossover'].iloc[i] and bjo_kl['bullish_crossover'].iloc[i]:
                    # print(f"Bullish crossover detected on {df.index[i]}")

                    # Enter a new long trade
                    entry_price = df['close'].iloc[i]
                    stop_loss = entry_price * (1 - (loss / 100))  # Stop-loss based on loss percentage
                    target_price = entry_price * (1 + (profit / 100))  # Target based on profit percentage
                    trade_active = True
                    is_long_trade = True
                    trade_open_time = df.index[i]
                    trade_open_time = df.index[i]
                    # print(f"Current PnL: {total_pnl:.2f}%")
                    # print(
                    # f"Entered long trade at {entry_price} on {trade_open_time} with stop-loss at {stop_loss} and target at {target_price}")

                # Check for bearish crossover to open a short trade
                elif atf['bearish_crossover'].iloc[i] and lmf['bearish_crossover'].iloc[i] and bjo_kl['bearish_crossover'].iloc[i]:
                    # print(f"Bearish crossover detected on {df.index[i]}")

                    # Enter a new short trade
                    entry_price = df['close'].iloc[i]
                    stop_loss = entry_price * (1 + (loss / 100))  # Stop-loss above entry price for short trade
                    target_price = entry_price * (1 - (profit / 100))  # Profit target below entry price for short trade
                    trade_active = True
                    is_long_trade = False
                    trade_open_time = df.index[i]
                    trade_open_time = df.index[i]

                    # print(
                    # f"Entered short trade at {entry_price} on {trade_open_time} with stop-loss at {stop_loss} and target at {target_price}")

            if trade_active:
                # Simulate the trade by tracking PnL
                current_price = df['close'].iloc[i]

                # Check for stop-loss hit (based on whether it's a long or short trade)
                if is_long_trade and current_price <= stop_loss:
                    trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                    stop_loss_cases += 1
                    # print(f"Stop-loss hit for long trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    long_losses += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                    trade_close_time = df.index[i]
                    trade_duration = (trade_close_time - trade_open_time).total_seconds() / 60
                    trade_durations.append(trade_duration)

                elif not is_long_trade and current_price >= stop_loss:
                    trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                    stop_loss_cases += 1
                    # print(f"Stop-loss hit for short trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    short_losses += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                    trade_close_time = df.index[i]
                    trade_duration = (trade_close_time - trade_open_time).total_seconds() / 60
                    trade_durations.append(trade_duration)

                # Check for target hit
                elif is_long_trade and current_price >= target_price:
                    trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                    target_hit_cases += 1
                    # print(f"Target hit for long trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    long_wins += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                    trade_close_time = df.index[i]
                    trade_duration = (trade_close_time - trade_open_time).total_seconds() / 60
                    trade_durations.append(trade_duration)

                elif not is_long_trade and current_price <= target_price:
                    trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                    target_hit_cases += 1
                    # print(f"Target hit for short trade on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    short_wins += 1
                    trade_active = False  # Close the trade
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)

                    trade_close_time = df.index[i]
                    trade_duration = (trade_close_time - trade_open_time).total_seconds() / 60
                    trade_durations.append(trade_duration)

                # If no stop-loss or target hit, close the trade at the end of data
                if i == len(df) - 1:
                    trade_pnl = ((entry_price - current_price) / entry_price) * leverage * 100
                    # print(f"Trade closed at last price {current_price} on {df.index[i]} with PnL: {trade_pnl:.2f}%")
                    total_pnl += trade_pnl
                    pnl_per_trade.append(trade_pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                    trade_active = False  # Close the trade

                    trade_close_time = df.index[i]
                    trade_duration = (trade_close_time - trade_open_time).total_seconds() / 60
                    trade_durations.append(trade_duration)

        # Statistics summary
        total_trades = target_hit_cases + stop_loss_cases
        win_rate = (target_hit_cases / total_trades) * 100 if total_trades > 0 else 0
        loss_rate = (stop_loss_cases / total_trades) * 100 if total_trades > 0 else 0
        total_fees = leverage * total_trades * 2 * 0.01

        if len(trade_durations) > 0:
            average_duration = sum(trade_durations) / len(trade_durations)
            print(f"Average trade duration: {average_duration:.2f} minutes")
        else:
            average_duration = 0
            print("No trades were made, so average trade duration is 0")

        print(f"\nStatistics: using pre-defined df and params: profit = {profit} loss = {loss}")
        print(f"Total PNL: {total_pnl:.2f}%. Total trades: {total_trades}. Total Fees: {total_fees:.2f}%")
        print(f"Win rate: {win_rate:.2f}%. Loss rate: {loss_rate:.2f}%")
        print(f"Long trades won: {long_wins}. Long trades lost: {long_losses}.")
        print(f"Short trades won: {short_wins}. Short trades lost: {short_losses}.")

        net = total_pnl - total_trades * leverage * 2 * 0.01
        gross = total_pnl
        trades = total_trades
        target = profit
        stoploss = loss
        avg_profit_per_trade =  (net / total_trades) if total_trades>0 else 0
        win_rate = win_rate
        long_win_rate = long_wins
        short_win_rate = short_wins
        leverage = leverage
        average_duration = average_duration

        return net, gross, trades, target, stoploss, avg_profit_per_trade, win_rate, long_win_rate, short_win_rate, leverage, average_duration

"""SAME AS ABOVE BUT PRINTS ALIGNMENT STATS"""
def backtest_kl_lmf_atf_with_alignment_stats(start_date, end_date=None, coin='BTCUSDT', coin1='BTC/USDT',
                                             timeframe='1m', leverage=20, profit=2, loss=2,
                                             short_window=50, long_window=200, df=None, mode='normal'):
    """
    Backtest function for SMA crossover strategy with detailed alignment statistics.

    Iterates the DataFrame 3 times (once for each strategy), tracks trades separately for each strategy,
    and records if the trade is aligned with other strategies at that point.
    """

    # Initialize result counters for different alignment cases
    alignment_stats = {
        '000': {'wins': 0, 'losses': 0, 'total_trades': 0},  # None align
        '001': {'wins': 0, 'losses': 0, 'total_trades': 0},  # Only bjo_kl aligns
        '010': {'wins': 0, 'losses': 0, 'total_trades': 0},  # Only atf aligns
        '011': {'wins': 0, 'losses': 0, 'total_trades': 0},  # atf + bjo_kl
        '100': {'wins': 0, 'losses': 0, 'total_trades': 0},  # Only lmf aligns
        '101': {'wins': 0, 'losses': 0, 'total_trades': 0},  # lmf + bjo_kl
        '110': {'wins': 0, 'losses': 0, 'total_trades': 0},  # lmf + atf
        '111': {'wins': 0, 'losses': 0, 'total_trades': 0},  # All align
    }

    total_pnl = 0
    trade_durations = []

    if df is None:
        # Fetch the data as before (same code block as before)
        pass

    # Detect crossovers for all strategies
    lmf = laguerre_multi_filter(df.copy())
    bjo_kl = calculate_bjorgum_key_levels(df.copy())
    atf = adaptive_trend_finder_strategy(df.copy())

    # Variables to track trade status
    trade_active = False
    entry_price = None
    stop_loss = None
    target_price = None
    trade_open_time = None
    is_long_trade = None

    # A helper function to determine the alignment key based on the strategy signals
    def get_alignment_key(lmf_signal, atf_signal, bjo_kl_signal):
        return f"{int(lmf_signal)}{int(atf_signal)}{int(bjo_kl_signal)}"

    # Iterate over the DataFrame three times (one for each strategy)

    # 1. Loop through for LMF trades
    for i in range(len(df)):
        lmf_bull = lmf['bullish_crossover'].iloc[i]
        lmf_bear = lmf['bearish_crossover'].iloc[i]

        if not trade_active:
            # Check for bullish or bearish crossover in LMF
            if lmf_bull:
                entry_price = df['close'].iloc[i]
                stop_loss = entry_price * (1 - (loss / 100))
                target_price = entry_price * (1 + (profit / 100))
                trade_active = True
                is_long_trade = True
                trade_open_time = df.index[i]

                # Check alignment with ATF and BJO_KL
                alignment_key = get_alignment_key(True, atf['bullish_crossover'].iloc[i],
                                                  bjo_kl['bullish_crossover'].iloc[i])
                alignment = alignment_key

            elif lmf_bear:
                entry_price = df['close'].iloc[i]
                stop_loss = entry_price * (1 + (loss / 100))
                target_price = entry_price * (1 - (profit / 100))
                trade_active = True
                is_long_trade = False
                trade_open_time = df.index[i]

                # Check alignment with ATF and BJO_KL
                alignment_key = get_alignment_key(False, atf['bearish_crossover'].iloc[i],
                                                  bjo_kl['bearish_crossover'].iloc[i])
                alignment = alignment_key

        # Simulate trade
        if trade_active:
            current_price = df['close'].iloc[i]
            if is_long_trade and current_price <= stop_loss:  # Stop loss for long
                trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                alignment_stats[alignment]['losses'] += 1
                alignment_stats[alignment]['total_trades'] += 1
                total_pnl += trade_pnl
                trade_active = False
            elif is_long_trade and current_price >= target_price:  # Target hit for long
                trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                alignment_stats[alignment]['wins'] += 1
                alignment_stats[alignment]['total_trades'] += 1
                total_pnl += trade_pnl
                trade_active = False
            elif not is_long_trade and current_price >= stop_loss:  # Stop loss for short
                trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                alignment_stats[alignment]['losses'] += 1
                alignment_stats[alignment]['total_trades'] += 1
                total_pnl += trade_pnl
                trade_active = False
            elif not is_long_trade and current_price <= target_price:  # Target hit for short
                trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                alignment_stats[alignment]['wins'] += 1
                alignment_stats[alignment]['total_trades'] += 1
                total_pnl += trade_pnl
                trade_active = False

    # 2. Loop through for ATF trades (same logic as LMF but with ATF signals)
    for i in range(len(df)):
        atf_bull = atf['bullish_crossover'].iloc[i]
        atf_bear = atf['bearish_crossover'].iloc[i]

        if not trade_active:
            # Check for bullish or bearish crossover in ATF
            if atf_bull:
                entry_price = df['close'].iloc[i]
                stop_loss = entry_price * (1 - (loss / 100))
                target_price = entry_price * (1 + (profit / 100))
                trade_active = True
                is_long_trade = True
                trade_open_time = df.index[i]

                # Check alignment with LMF and BJO_KL
                alignment_key = get_alignment_key(lmf['bullish_crossover'].iloc[i], True,
                                                  bjo_kl['bullish_crossover'].iloc[i])
                alignment = alignment_key

            elif atf_bear:
                entry_price = df['close'].iloc[i]
                stop_loss = entry_price * (1 + (loss / 100))
                target_price = entry_price * (1 - (profit / 100))
                trade_active = True
                is_long_trade = False
                trade_open_time = df.index[i]

                # Check alignment with LMF and BJO_KL
                alignment_key = get_alignment_key(lmf['bearish_crossover'].iloc[i], False,
                                                  bjo_kl['bearish_crossover'].iloc[i])
                alignment = alignment_key

        if trade_active:
            current_price = df['close'].iloc[i]
            if is_long_trade and current_price <= stop_loss:  # Stop loss for long
                trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                alignment_stats[alignment]['losses'] += 1
                alignment_stats[alignment]['total_trades'] += 1
                total_pnl += trade_pnl
                trade_active = False
            elif is_long_trade and current_price >= target_price:  # Target hit for long
                trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                alignment_stats[alignment]['wins'] += 1
                alignment_stats[alignment]['total_trades'] += 1
                total_pnl += trade_pnl
                trade_active = False
            elif not is_long_trade and current_price >= stop_loss:  # Stop loss for short
                trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                alignment_stats[alignment]['losses'] += 1
                alignment_stats[alignment]['total_trades'] += 1
                total_pnl += trade_pnl
                trade_active = False
            elif not is_long_trade and current_price <= target_price:  # Target hit for short
                trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                alignment_stats[alignment]['wins'] += 1
                alignment_stats[alignment]['total_trades'] += 1
                total_pnl += trade_pnl
                trade_active = False

    # 3. Loop through for BJO_KL trades (same logic as LMF and ATF but with BJO_KL signals)
    for i in range(len(df)):
        bjo_kl_bull = bjo_kl['bullish_crossover'].iloc[i]
        bjo_kl_bear = bjo_kl['bearish_crossover'].iloc[i]

        if not trade_active:
            # Check for bullish or bearish crossover in BJO_KL
            if bjo_kl_bull:
                entry_price = df['close'].iloc[i]
                stop_loss = entry_price * (1 - (loss / 100))
                target_price = entry_price * (1 + (profit / 100))
                trade_active = True
                is_long_trade = True
                trade_open_time = df.index[i]

                # Check alignment with LMF and ATF
                alignment_key = get_alignment_key(lmf['bullish_crossover'].iloc[i], atf['bullish_crossover'].iloc[i],
                                                  True)
                alignment = alignment_key

            elif bjo_kl_bear:
                entry_price = df['close'].iloc[i]
                stop_loss = entry_price * (1 + (loss / 100))
                target_price = entry_price * (1 - (profit / 100))
                trade_active = True
                is_long_trade = False
                trade_open_time = df.index[i]

                # Check alignment with LMF and ATF
                alignment_key = get_alignment_key(lmf['bearish_crossover'].iloc[i], atf['bearish_crossover'].iloc[i],
                                                  False)
                alignment = alignment_key

        if trade_active:
            current_price = df['close'].iloc[i]
            if is_long_trade and current_price <= stop_loss:  # Stop loss for long
                trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                alignment_stats[alignment]['losses'] += 1
                alignment_stats[alignment]['total_trades'] += 1
                total_pnl += trade_pnl
                trade_active = False
            elif is_long_trade and current_price >= target_price:  # Target hit for long
                trade_pnl = (current_price - entry_price) / entry_price * 100 * leverage
                alignment_stats[alignment]['wins'] += 1
                alignment_stats[alignment]['total_trades'] += 1
                total_pnl += trade_pnl
                trade_active = False
            elif not is_long_trade and current_price >= stop_loss:  # Stop loss for short
                trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                alignment_stats[alignment]['losses'] += 1
                alignment_stats[alignment]['total_trades'] += 1
                total_pnl += trade_pnl
                trade_active = False
            elif not is_long_trade and current_price <= target_price:  # Target hit for short
                trade_pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                alignment_stats[alignment]['wins'] += 1
                alignment_stats[alignment]['total_trades'] += 1
                total_pnl += trade_pnl
                trade_active = False

    # Print or return the alignment stats
    for key, stats in alignment_stats.items():
        print(f"Alignment {key}:")
        print(f"  Total Trades: {stats['total_trades']}")
        print(f"  Wins: {stats['wins']}")
        print(f"  Losses: {stats['losses']}")
        print(f"  Win Rate: {stats['wins'] / stats['total_trades'] * 100:.2f}%\n" if stats[
                                                                                         'total_trades'] > 0 else "  No trades executed\n")

    return alignment_stats


#TODO: REVEIW DIFFERENCES BETWEEN RSI METHODS
# def detect_rsi_strategy(df, rsi_period=14, overbought=70, oversold=30):
#     df['rsi'] = ta.momentum.RSIIndicator(df['close'], window=rsi_period).rsi()
#     df['rsi_signal'] = 0
#     df.loc[df['rsi'] > overbought, 'rsi_signal'] = -1  # Sell signal
#     df.loc[df['rsi'] < oversold, 'rsi_signal'] = 1    # Buy signal
#     return df


#works 04.11.24
def detect_rsi_strategy(df, rsi_period=14, overbought=70, oversold=30):
    # Calculate price changes
    delta = df['close'].diff()

    # Separate gains and losses
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)

    # Calculate the average gain and average loss
    avg_gain = gain.rolling(window=rsi_period, min_periods=1).mean()
    avg_loss = loss.rolling(window=rsi_period, min_periods=1).mean()

    # Calculate the RS (Relative Strength)
    rs = avg_gain / avg_loss

    # Calculate the RSI (Relative Strength Index)
    rsi = 100 - (100 / (1 + rs))

    df['rsi'] = rsi
    df['rsi_signal'] = 0
    df.loc[df['rsi'] > overbought, 'rsi_signal'] = -1  # Sell signal
    df.loc[df['rsi'] < oversold, 'rsi_signal'] = 1    # Buy signal

    return df

#works 04.11.24
def backtest_rsi_strategy(df, leverage=20, profit=2, loss=2, rsi_period=14, overbought=70, oversold=30):
    total_pnl = 0
    pnl_per_trade = []
    cumulative_pnl = []
    hours_since_start = []
    stop_loss_cases = 0
    target_hit_cases = 0
    trade_durations = []
    long_wins = 0
    short_wins = 0
    long_losses = 0
    short_losses = 0

    trade_active = False
    entry_price = None
    stop_loss = None
    target_price = None
    trade_open_time = None
    is_long_trade = None

    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df.set_index('timestamp', inplace=True)

    df = detect_rsi_strategy(df, rsi_period=rsi_period, overbought=overbought, oversold=oversold)

    for i in range(len(df)):
        if not trade_active:
            if df['rsi_signal'].iloc[i] == 1:  # Buy signal

                trade_active = True
                entry_price = df['close'].iloc[i]
                stop_loss = entry_price * (1 - loss / 100)
                target_price = entry_price * (1 + profit / 100)
                trade_open_time = df.index[i]
                is_long_trade = True
                # print(f"opening long at {entry_price}")
            elif df['rsi_signal'].iloc[i] == -1:  # Sell signal
                trade_active = True
                entry_price = df['close'].iloc[i]
                stop_loss = entry_price * (1 + loss / 100)
                target_price = entry_price * (1 - profit / 100)
                trade_open_time = df.index[i]
                is_long_trade = False
                # print(f"opening long at {entry_price}")

        if trade_active:
            if is_long_trade:
                if df['close'].iloc[i] >= target_price:
                    trade_active = False
                    pnl = (target_price - entry_price)/entry_price * 100 * leverage
                    total_pnl += pnl
                    pnl_per_trade.append(pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                    trade_durations.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                    target_hit_cases += 1
                    long_wins += 1
                    # print(f"\ttarget hit, closed at {target_price}, total pnl : {pnl}")
                elif df['close'].iloc[i] <= stop_loss:
                    trade_active = False
                    pnl = (stop_loss - entry_price) / entry_price * 100 * leverage
                    total_pnl += pnl
                    pnl_per_trade.append(pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                    trade_durations.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                    stop_loss_cases += 1
                    long_losses += 1
                    # print(f"\tstop-loss hit, closed at {stop_loss}, total pnl : {pnl}")
            else:
                if df['close'].iloc[i] <= target_price:
                    trade_active = False
                    pnl = (entry_price - target_price) / entry_price * 100 * leverage
                    total_pnl += pnl
                    pnl_per_trade.append(pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                    trade_durations.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                    target_hit_cases += 1
                    short_wins += 1
                    # print(f"\ttarget hit, closed at {target_price}, total pnl : {pnl}")
                elif df['close'].iloc[i] >= stop_loss:
                    trade_active = False
                    pnl = (entry_price - stop_loss)/ entry_price * 100  * leverage
                    total_pnl += pnl
                    pnl_per_trade.append(pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                    trade_durations.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                    stop_loss_cases += 1
                    short_losses += 1
                    # print(f"\tstop-loss hit, closed at {stop_loss}, total pnl : {pnl}")

    total_trades = target_hit_cases + stop_loss_cases
    win_rate = (target_hit_cases / total_trades) * 100 if total_trades > 0 else 0
    loss_rate = (stop_loss_cases / total_trades) * 100 if total_trades > 0 else 0
    total_fees = leverage * total_trades * 2 * 0.01

    if len(trade_durations) > 0:
        average_duration = sum(trade_durations) / len(trade_durations)
    else:
        average_duration = 0

    net = total_pnl - total_fees
    gross = total_pnl
    avg_profit_per_trade = net / total_trades if total_trades > 0 else 0

    return net, gross, total_trades, profit, loss, avg_profit_per_trade, win_rate, long_wins, short_wins, leverage, average_duration

#strange nesto --not wroking --inverse signals
# def detect_nesto_went_crazy_strategy(df, rsi_overbought=70, rsi_oversold=30, macd_signal_period=9, num_std =2):
#     # Calculate RSI
#     def calculate_rsi(data, window=14):
#         delta = data['close'].diff()
#         gain = (delta.where(delta > 0, 0)).rolling(window=window).mean()
#         loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
#         rs = gain / loss
#         rsi = 100 - (100 / (1 + rs))
#         return rsi
#
#     # Calculate MACD
#     def calculate_macd(data, short_period=12, long_period=26, signal_period=macd_signal_period):
#         exp1 = data['close'].ewm(span=short_period, adjust=False).mean()
#         exp2 = data['close'].ewm(span=long_period, adjust=False).mean()
#         macd = exp1 - exp2
#         signal = macd.ewm(span=signal_period, adjust=False).mean()
#         histogram = macd - signal
#         return macd, signal, histogram
#
#     # Calculate Bollinger Bands
#     def calculate_bollinger_bands(data, window=20, num_std=num_std):
#         sma = data['close'].rolling(window=window).mean()
#         std = data['close'].rolling(window=window).std()
#         upper_band = sma + num_std * std
#         lower_band = sma - num_std * std
#         return upper_band, lower_band
#
#     # Generate signals
#     df['rsi'] = calculate_rsi(df)
#     df['macd'], df['macd_signal'], df['macd_histogram'] = calculate_macd(df)
#     df['upper_band'], df['lower_band'] = calculate_bollinger_bands(df)
#
#     df['nesto_signal'] = 'HOLD'
#     df['target'] = None
#     df['stoploss'] = None
#
#     for i in range(len(df)):
#         if df['rsi'].iloc[i] < rsi_oversold and df['macd_histogram'].iloc[i] > 0 and df['close'].iloc[i] < df['lower_band'].iloc[i]:
#             df.at[df.index[i], 'nesto_signal'] = 'BUY'
#             df.at[df.index[i], 'target'] = (df['upper_band'].iloc[i] + df['lower_band'].iloc[i]) / 2 * 4 / 5
#             df.at[df.index[i], 'stoploss'] = df['lower_band'].iloc[i]
#         elif df['rsi'].iloc[i] > rsi_overbought and df['macd_histogram'].iloc[i] < 0 and df['close'].iloc[i] > df['upper_band'].iloc[i]:
#             df.at[df.index[i], 'nesto_signal'] = 'SELL'
#             df.at[df.index[i], 'target'] = (df['upper_band'].iloc[i] + df['lower_band'].iloc[i]) / 2 * 4 / 5
#             df.at[df.index[i], 'stoploss'] = df['upper_band'].iloc[i]
#
#     return df

def detect_nesto_went_crazy_strategy(df, rsi_overbought=70, rsi_oversold=30, macd_signal_period=9, macd_long_period=26, macd_short_period=12, bb_window=20, num_std =2):
    # Calculate RSI
    def calculate_rsi(data, window=14):
        delta = data['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=window).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi

    # Calculate MACD
    def calculate_macd(data, short_period=macd_short_period, long_period=macd_long_period, signal_period=macd_signal_period):
        exp1 = data['close'].ewm(span=short_period, adjust=False).mean()
        exp2 = data['close'].ewm(span=long_period, adjust=False).mean()
        macd = exp1 - exp2
        signal = macd.ewm(span=signal_period, adjust=False).mean()
        histogram = macd - signal
        return macd, signal, histogram

    # Calculate Bollinger Bands
    def calculate_bollinger_bands(data, window=bb_window, num_std=num_std):
        sma = data['close'].rolling(window=window).mean()
        std = data['close'].rolling(window=window).std()
        upper_band = sma + num_std * std
        lower_band = sma - num_std * std
        return upper_band, lower_band

    # Generate signals
    df['rsi'] = calculate_rsi(df)
    df['macd'], df['macd_signal'], df['macd_histogram'] = calculate_macd(df)
    df['upper_band'], df['lower_band'] = calculate_bollinger_bands(df)

    df['nesto_signal'] = 'HOLD'
    for i in range(len(df)):
        if df['rsi'].iloc[i] < rsi_oversold and df['macd_histogram'].iloc[i] > 0 and df['close'].iloc[i] < df['lower_band'].iloc[i]:
            df.at[df.index[i], 'nesto_signal'] = 'BUY'
        elif df['rsi'].iloc[i] > rsi_overbought and df['macd_histogram'].iloc[i] < 0 and df['close'].iloc[i] > df['upper_band'].iloc[i]:
            df.at[df.index[i], 'nesto_signal'] = 'SELL'
    return df


def backtest_nesto_went_crazy_strategy(df, leverage=20, profit=2, loss=2, rsi_overbought=70, macd_signal_period=9, macd_long_period=26, macd_short_period=12, bb_window=20, num_std =2):

    rsi_oversold = 100 -rsi_overbought
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df.set_index('timestamp', inplace=True)
    df = detect_nesto_went_crazy_strategy(df=df, rsi_overbought=rsi_overbought, rsi_oversold=rsi_oversold, macd_signal_period=macd_signal_period, macd_long_period=macd_long_period, macd_short_period=macd_short_period, bb_window=bb_window, num_std =num_std)

    total_pnl = 0
    pnl_per_trade = []
    cumulative_pnl = []
    hours_since_start = []
    stop_loss_cases = 0
    target_hit_cases = 0
    trade_durations = []
    long_wins = 0
    short_wins = 0
    long_losses = 0
    short_losses = 0

    trade_active = False
    entry_price = None
    stop_loss = None
    target_price = None
    trade_open_time = None
    is_long_trade = None

    for i in range(len(df)):
        if not trade_active:
            if df['nesto_signal'].iloc[i] == 'BUY':
                entry_price = df['close'].iloc[i]
                stop_loss = entry_price * (1 - loss / 100)
                target_price = entry_price * (1 + profit / 100)
                trade_open_time = df.index[i]
                is_long_trade = True
                trade_active = True
                # print("open long at ", entry_price)
            elif df['nesto_signal'].iloc[i] == 'SELL':
                entry_price = df['close'].iloc[i]
                stop_loss = entry_price * (1 + loss / 100)
                target_price = entry_price * (1 - profit / 100)
                trade_open_time = df.index[i]
                is_long_trade = False
                trade_active = True
                # print("open short at ", entry_price)

        if trade_active:
            if is_long_trade:
                if df['close'].iloc[i] >= target_price:
                    pnl = (target_price - entry_price)/entry_price * 100 * leverage
                    total_pnl += pnl
                    pnl_per_trade.append(pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                    trade_durations.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                    target_hit_cases += 1
                    long_wins += 1
                    trade_active = False
                    # print(f"\thit target, closed at {target_price}, total pnl : {pnl}")
                elif df['close'].iloc[i] <= stop_loss:
                    pnl = (stop_loss - entry_price)/ entry_price * 100 * leverage
                    total_pnl += pnl
                    pnl_per_trade.append(pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                    trade_durations.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                    stop_loss_cases += 1
                    long_losses += 1
                    trade_active = False
                    # print(f"\thit stoploss, closed at {stop_loss}, total pnl : {pnl}")
            else:
                if df['close'].iloc[i] <= target_price:
                    pnl = (entry_price - target_price)/ entry_price * 100 * leverage
                    total_pnl += pnl
                    pnl_per_trade.append(pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                    trade_durations.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                    target_hit_cases += 1
                    short_wins += 1
                    trade_active = False
                    # print(f"\thit target, closed at {target_price}, total pnl : {pnl}")
                elif df['close'].iloc[i] >= stop_loss:
                    pnl = (entry_price - stop_loss)/entry_price* 100 * leverage
                    total_pnl += pnl
                    pnl_per_trade.append(pnl)
                    cumulative_pnl.append(total_pnl)
                    hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                    trade_durations.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                    stop_loss_cases += 1
                    short_losses += 1
                    trade_active = False
                    # print(f"\thit stoploss, closed at {stop_loss}, total pnl : {pnl}")

    total_trades = target_hit_cases + stop_loss_cases
    win_rate = (target_hit_cases / total_trades) * 100 if total_trades > 0 else 0
    loss_rate = (stop_loss_cases / total_trades) * 100 if total_trades > 0 else 0
    total_fees = leverage * total_trades * 2 * 0.01

    if len(trade_durations) > 0:
        average_duration = sum(trade_durations) / len(trade_durations)
    else:
        average_duration = 0

    net = total_pnl - total_fees
    gross = total_pnl
    avg_profit_per_trade = net / total_trades if total_trades > 0 else 0

    return net, gross, total_trades, profit, loss, avg_profit_per_trade, win_rate, long_wins, short_wins, leverage, average_duration

# db_start_date = '2021-01-01 00:00:00'
# db_end_date = '2021-10-31 00:00:00'
# timeframe = '1m'
# df=mdfc.get_ohlcv_data('BTC/USDT', db_start_date, db_end_date)
# df = pd.DataFrame(df, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
# starter = time.time()
# net, gross, trades, profit, loss, avg_profit_per_trade, win_rate, long_wins, short_wins, leverage, average_duration = backtest_nesto_went_crazy_strategy(df, leverage =20, profit=2, loss=2,rsi_oversold=30, macd_signal_period=9, num_std =2)
# print(f"finished after {time.time() - starter} seconds")
# printf("net is {net} gorss is {gross} trades is {trades} stoploss is {loss} avg_profit_per_trade is {avg_profit_per_trade} win_rate is {win_rate} long_win_rate is {long_wins} short_win_rate is {short_wins} leverage is {leverage} average_duration is {average_duration}")
#
# #


# backtest_statistical_arbitrage(start_date='2024-01-01T00:00:00Z', coin1='BTC/USDT', coin2='ETH/USDT',
#                                    timeframe='1m', leverage=20)
#backtest_statistical_arbitrage(start_date='2024-01-01T00:00:00Z', coin1='BTC/USDT', coin2='LTC/USDT',
                                #   timeframe='1m', leverage=20)

#backtest_pattern(start_date='2024-01-01T00:00:00Z', end_date='2024-09-05T00:00:00Z',pattern_type='flag')
# EXCHANGE = 'binance'
# exchange_class = getattr(ccxt, EXCHANGE)
# exchange = exchange_class({
#     'enableRateLimit': True,
# })
# print("Started")
# util = utilities(exchange)


# db_start_date = '2021-01-01 00:00:00'
# db_end_date = '2021-10-31 00:00:00'
# timeframe = '1m'
# df=mdfc.get_ohlcv_data('BTC/USDT', db_start_date, db_end_date)
# df = pd.DataFrame(df, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
# starter = time.time()
# net, gross, trades, target, stoploss, avg_profit_per_trade, win_rate, long_win_rate, short_win_rate, leverage, average_duration = backtest_sma(start_date='not_used', df=df, profit=2, loss=2, leverage=20, short_window=50, long_window=200)
# print(f"finished after {time.time() - starter} seconds")
# printf("net is {net} gorss is {gross} trades is {trades} stoploss is {stoploss} avg_profit_per_trade is {avg_profit_per_trade} win_rate is {win_rate} long_win_rate is {long_win_rate} short_win_rate is {short_win_rate} leverage is {leverage} average_duration is {average_duration}")



# backtest_pattern(start_date='2023-08-01T00:00:00Z', pattern_type='double_top')
# backtest_pattern(start_date='2023-08-01T00:00:00Z', pattern_type='flag')

# backtest_bjordum(start_date='2024-04-01T00:00:00Z', end_date='2024-09-17T00:00:00Z', coin1='AEVO/USDT')
# backtest_bjordum(start_date='2024-04-01T00:00:00Z', end_date='2024-09-17T00:00:00Z', coin1='BTC/USDT')
# backtest_bjordum(start_date='2024-04-01T00:00:00Z', end_date='2024-09-17T00:00:00Z', coin1='SOL/USDT')




# Initialize exchange and utility objects
# EXCHANGE = 'binance'
# exchange_class = getattr(ccxt, EXCHANGE)
# exchange = exchange_class({
#     'enableRateLimit': True,  # required by the Manual
# })
#
# util = utilities(exchange)
# start_date = '2024-01-01T00:00:00Z'
# # start_date = '2024-09-01T00:00:00Z'--j
# end_date = '2024-09-17T00:00:00Z'
# timeframe='1m'
# # Fetch OHLCV data for the full range
#
# coin_list = ['BTC/USDT']#,'ETH/USDT','SOL/USDT','XRP/USDT', 'DOGE/USDT', 'SHIB/USDT','LTC/USDT']
# for coin in coin_list:
#     # coin = coin + "/USDT"
#     starter = time.time()
#     print(f"\n\n\n FOR COIN {coin}")
#     print(f"Trying to request data from {start_date} till {end_date} on timeframe {timeframe}...")
#     try:
#         ohlcv_data, _ = util.fetch_ohlcv(coin, timeframe, start_date, end_date)
#     except Exception as e:
#         exit(f"Unable to fetch data, error:\n{e}")
#     #print(f"Data fetched after {time.time() - starter} seconds and starting backtesting")
#     # Convert OHLCV data into a DataFrame
#     df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
#
#     profits = np.arange(0.25, 5, 0.25)  # Profit range from 0.1 to 10 with step 0.1
#     losses = np.arange(0.25, 5, 0.25)   # Loss range from 0.1 to 10 with step 0.1
#     results_atf = np.zeros((len(profits), len(losses)))
#     results_lmf= np.zeros((len(profits), len(losses)))
#     results_bjo= np.zeros((len(profits), len(losses)))
#     results_bjo_kl= np.zeros((len(profits), len(losses)))
#     for i,profit in enumerate(profits):
#         for j,loss in enumerate(losses):
#             print(f"FOR PROFIT {profit} and LOSS {loss}")
#             print("\tadaptive trend filter algorithm result:")
#             results_atf[i,j] = backtest_atf(start_date='not_needed',df=df.copy(), profit=profit, loss=loss)
#             print("\n\n")
#             print("\tlaguerre_multi_filter algorithm result:")
#             results_lmf[i,j]=backtest_lmf(start_date='not_needed',df=df.copy(), profit=profit, loss=loss)
#             print("\n\n")
#             print("\tBjordum algorithm result:")
#             results_bjo[i,j]=backtest_bjordum(start_date='not_needed',df=df.copy(), profit=profit, loss=loss)
#             print("\n\n")
#             print("\tBjordum KeyLevels result:")
#             results_bjo_kl[i,j]=backtest_bjordum_key_levels(start_date='not_needed',df=df.copy(), profit=profit, loss=loss)
#             print("\n===================================================\n")
#
#     # Create a heatmap of the results (2D graph)
#     fig, ax = plt.subplots(figsize=(12, 8))
#     # Use a diverging color map to show the extremes
#     cmap = plt.get_cmap('coolwarm')
#     # Plot the heatmap
#     heatmap = ax.imshow(results_atf.T, cmap=cmap, extent=[profits.min(), profits.max(), losses.min(), losses.max()], origin='lower')
#     # Add a color bar to show the scale
#     cbar = plt.colorbar(heatmap)
#     cbar.set_label('Total PnL (%)')
#     ax.set_xlabel('Profit %')
#     ax.set_ylabel('Loss %')
#     ax.set_title('Heatmap of PnL for Profit and Loss Combinations-ATF')
#     plt.show()
#
#     # Create a heatmap of the results (2D graph)
#     fig, ax = plt.subplots(figsize=(12, 8))
#     # Use a diverging color map to show the extremes
#     cmap = plt.get_cmap('coolwarm')
#     # Plot the heatmap
#     heatmap = ax.imshow(results_lmf.T, cmap=cmap, extent=[profits.min(), profits.max(), losses.min(), losses.max()],
#                         origin='lower')
#     # Add a color bar to show the scale
#     cbar = plt.colorbar(heatmap)
#     cbar.set_label('Total PnL (%)')
#     ax.set_xlabel('Profit %')
#     ax.set_ylabel('Loss %')
#     ax.set_title('Heatmap of PnL for Profit and Loss Combinations_LMF')
#     plt.show()
#
#     # Create a heatmap of the results (2D graph)
#     fig, ax = plt.subplots(figsize=(12, 8))
#     # Use a diverging color map to show the extremes
#     cmap = plt.get_cmap('coolwarm')
#     # Plot the heatmap
#     heatmap = ax.imshow(results_bjo.T, cmap=cmap, extent=[profits.min(), profits.max(), losses.min(), losses.max()],
#                         origin='lower')
#     # Add a color bar to show the scale
#     cbar = plt.colorbar(heatmap)
#     cbar.set_label('Total PnL (%)')
#     ax.set_xlabel('Profit %')
#     ax.set_ylabel('Loss %')
#     ax.set_title('Heatmap of PnL for Profit and Loss Combinations-Bjo')
#     plt.show()
#
#     # Create a heatmap of the results (2D graph)
#     fig, ax = plt.subplots(figsize=(12, 8))
#     # Use a diverging color map to show the extremes
#     cmap = plt.get_cmap('coolwarm')
#     # Plot the heatmap
#     heatmap = ax.imshow(results_bjo_kl.T, cmap=cmap, extent=[profits.min(), profits.max(), losses.min(), losses.max()],
#                         origin='lower')
#     # Add a color bar to show the scale
#     cbar = plt.colorbar(heatmap)
#     cbar.set_label('Total PnL (%)')
#     ax.set_xlabel('Profit %')
#     ax.set_ylabel('Loss %')
#     ax.set_title('Heatmap of PnL for Profit and Loss Combinations-Bjo-KL')
#     plt.show()

    # print('\n\n')
    # print("\tBjordum KeyLeveles result:")
    # backtest_bjordum_key_levels(start_date='not_needed',df=df.copy(), mode='reversed')










# # Initialize exchange and utility objects
# EXCHANGE = 'binance'
# exchange_class = getattr(ccxt, EXCHANGE)
# exchange = exchange_class({
#     'enableRateLimit': True,  # required by the Manual
# })
#
# util = utilities(exchange)
# coin='ETH/USDT'
# start_date = '2024-01-01T00:00:00Z'
# # start_date = '2024-09-01T00:00:00Z'
# end_date = '2024-09-05T00:00:00Z'
# timeframe='1m'
# # Fetch OHLCV data for the full range
# starter = time.time()
# print(f"Trying to request data from {start_date} till {end_date} on timeframe {timeframe}...")
# try:
#     ohlcv_data, _ = util.fetch_ohlcv(coin, timeframe, start_date, end_date)
# except Exception as e:
#     exit(f"Unable to fetch data, error:\n{e}")
# print(f"Data fetched after {time.time() - starter} seconds and starting backtesting")
# # Convert OHLCV data into a DataFrame
# df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
# # profits = [0.25, 0.5, 0.75, 1.25, 1.5, 1.75, 2.25, 2.5, 2.75, 3.25]
# # losses = [0.25, 0.5, 0.75, 1.25, 1.5, 1.75, 2.25, 2.5, 2.75, 3.25]
# # profits = [1,2,3,4,5]
# # losses = [1,2,3,4,5]
# # print(f"COIN: {coin} from {start_date} till {end_date}")
# # for profit in profits:
# #     for loss in losses:
# #         print(f"\nusing profit={profit} and loss={loss}")
# #         backtest_sma(start_date='not_needed',df=df.copy(), profit=profit, loss=loss)
#
# profits = np.arange(0.1, 10.1, 0.1)  # Profit range from 0.1 to 10 with step 0.1
# losses = np.arange(0.1, 10.1, 0.1)   # Loss range from 0.1 to 10 with step 0.1
#
# # Placeholder for the backtest results
# results = np.zeros((len(profits), len(losses)))
#
# # Perform backtesting for each profit and loss combination
# for i, profit in enumerate(profits):
#     for j, loss in enumerate(losses):
#         print(f"\nBacktesting with profit={profit} and loss={loss}")
#         result = backtest_sma(start_date='not_needed', df=df.copy(), profit=profit, loss=loss)
#         results[i, j] = result  # Store the result (total PnL)
#
# # Generate 3D graph of profits, losses, and results (PnL)
# fig = plt.figure(figsize=(10, 7))
# ax = fig.add_subplot(111, projection='3d')
#
# # Create meshgrid for profits and losses
# X, Y = np.meshgrid(profits, losses)
# Z = results
#
# # Plot the surface
# ax.plot_surface(X, Y, Z.T, cmap='viridis')
#
# ax.set_xlabel('Profit %')
# ax.set_ylabel('Loss %')
# ax.set_zlabel('PnL (%)')
# ax.set_title('3D Backtest Results: Profit vs Loss vs PnL')
#
# plt.show()
# # Create a heatmap of the results (2D graph)
# fig, ax = plt.subplots(figsize=(12, 8))
#
# # Use a diverging color map to show the extremes
# cmap = plt.get_cmap('coolwarm')
#
# # Plot the heatmap
# heatmap = ax.imshow(results.T, cmap=cmap, extent=[profits.min(), profits.max(), losses.min(), losses.max()], origin='lower')
#
# # Add a color bar to show the scale
# cbar = plt.colorbar(heatmap)
# cbar.set_label('Total PnL (%)')
#
# ax.set_xlabel('Profit %')
# ax.set_ylabel('Loss %')
# ax.set_title('Heatmap of PnL for Profit and Loss Combinations')
#
# plt.show()


# target_values = np.arange(1, 5.5, 0.5)
# loss_values = np.arange(1, 5.5, 0.5)
#
# # Initialize a DataFrame to store the results
# # results = pd.DataFrame(columns=['target', 'loss', 'net', 'avg_profit_per_trade'])
# results = pd.DataFrame(columns=['rsi_overload', 'num_std', 'macd_period', 'net', 'avg_profit_per_trade'])
#
# db_start_date = '2024-10-01 00:00:00'
# db_end_date = '2024-10-31 00:00:00'
# timeframe = '1m'
# df = mdfc.get_ohlcv_data('BTC/USDT', db_start_date, db_end_date)
# df = pd.DataFrame(df, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
#
# # Loop through the target and loss values
# # for target in target_values:
# #     for loss in loss_values:
#
#
# for rsi_overload in range(10, 50, 5):
#     for macd_signal_period in range(5, 15, 2):
#         for num_std in range(2, 10, 2):
#             target = 4.5
#             loss = 3.5
#             print(f"FOR RSI_OVERLOAD {rsi_overload} and MACD_SIGNAL_PERIOD {macd_signal_period} and NUM_STD {num_std}")
#             net, gross, trades, profit, loss, avg_profit_per_trade, win_rate, long_wins, short_wins, leverage, average_duration = backtest_nesto_went_crazy_strategy(
#                 df.copy(), leverage=20, profit=target, loss=loss, rsi_oversold=30, macd_signal_period=macd_signal_period, num_std=num_std)
#             printf(
#                 f"net is {net} gross is {gross} trades is {trades} stoploss is {loss} avg_profit_per_trade is {avg_profit_per_trade} win_rate is {win_rate} long_win_rate is {long_wins} short_win_rate is {short_wins} leverage is {leverage} average_duration is {average_duration}")
#
#             # Append the results to the DataFrame using pd.concat
#             new_row = pd.DataFrame(
#                 {'rsi_overload': [rsi_overload], 'num_std': [num_std], 'macd_period': [macd_signal_period],
#                  'net': [net], 'avg_profit_per_trade': [avg_profit_per_trade]})
#             results = pd.concat([results, new_row], ignore_index=True)
#
#
# # Pivot the results for heatmap
# net_pivot = results.pivot(index='rsi_overload', columns='num_std', values='net')
# avg_pnl_pivot = results.pivot(index='rsi_overload', columns='num_std', values='avg_profit_per_trade')
#
#
#
#
# # Plot heatmaps
# plt.figure(figsize=(12, 6))
# sns.heatmap(net_pivot, annot=True, fmt=".2f", cmap="coolwarm")
# plt.title('Net Profit Heatmap')
# plt.show()
#
# plt.figure(figsize=(12, 6))
# sns.heatmap(avg_pnl_pivot, annot=True, fmt=".2f", cmap="coolwarm")
# plt.title('Average Profit per Trade Heatmap')
# plt.show()
#
# # Print top 20 combinations for best net
# top_net = results.nlargest(20, 'net')
# print("Top 20 combinations for best net:")
# print(top_net)
#
# # Print top 20 combinations for best average profit per trade
# top_avg_pnl = results.nlargest(20, 'avg_profit_per_trade')
# print("Top 20 combinations for best average profit per trade:")
# print(top_avg_pnl)

# # Pivot the results for heatmap
# net_pivot = results.pivot(index='loss', columns='target', values='net')
# avg_pnl_pivot = results.pivot(index='loss', columns='target', values='avg_profit_per_trade')
#
#
# # Plot heatmaps
# plt.figure(figsize=(12, 6))
# sns.heatmap(net_pivot, annot=True, fmt=".2f", cmap="coolwarm")
# plt.title('Net Profit Heatmap')
# plt.show()
#
# plt.figure(figsize=(12, 6))
# sns.heatmap(avg_pnl_pivot, annot=True, fmt=".2f", cmap="coolwarm")
# plt.title('Average Profit per Trade Heatmap')
# plt.show()
#
# # Print top 20 combinations for best net
# top_net = results.nlargest(20, 'net')
# print("Top 20 combinations for best net:")
# print(top_net)
#
# # Print top 20 combinations for best average profit per trade
# top_avg_pnl = results.nlargest(20, 'avg_profit_per_trade')
# print("Top 20 combinations for best average profit per trade:")
# print(top_avg_pnl)