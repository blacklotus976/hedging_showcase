import numpy as np
import pandas as pd
from scipy.fft import fft
from scipy.signal import get_window
import talib

def compute_session(df):
    """
    Returns numeric encoding of session:
    Asia = 0, Europe = 1, US = 2
    Based on UTC hour.
    """
    df = df.copy()
    hours = df.index.hour if isinstance(df.index, pd.DatetimeIndex) else df['timestamp'].dt.hour

    session = []
    for h in hours:
        if 0 <= h < 8:
            session.append(0)     # Asia
        elif 8 <= h < 16:
            session.append(1)     # Europe
        else:
            session.append(2)     # US

    df['session'] = session
    return df


def compute_bull_bear(df):
    df = df.copy()
    df['bull_bear'] = np.where(df['close'] >= df['open'], 1, -1)
    return df


def compute_time_sin_cos(df):
    df = df.copy()
    hours = df.index.hour if isinstance(df.index, pd.DatetimeIndex) else df['timestamp'].dt.hour
    df['hour_sin'] = np.sin(2 * np.pi * hours / 24)
    df['hour_cos'] = np.cos(2 * np.pi * hours / 24)
    return df


def compute_day_sin_cos(df):
    df = df.copy()
    days = df.index.dayofweek if isinstance(df.index, pd.DatetimeIndex) else df['timestamp'].dt.dayofweek
    df['dow_sin'] = np.sin(2 * np.pi * days / 7)
    df['dow_cos'] = np.cos(2 * np.pi * days / 7)
    df['dayofweek'] = days
    return df

def compute_month(df):
    df = df.copy()
    months = df.index.month if isinstance(df.index, pd.DatetimeIndex) else df['timestamp'].dt.month
    df['month'] = months
    return df

def compute_stoch(df, k_window=14, d_window=3):
    df = df.copy()
    high = df['high'].astype(float)
    low = df['low'].astype(float)
    close = df['close'].astype(float)

    k, d = talib.STOCH(high, low, close,
                       fastk_period=k_window, slowk_period=d_window,
                       slowd_period=d_window)
    df['stoch_k'] = k
    df['stoch_d'] = d
    return df


def compute_bollinger(df, window=20, num_std=2):
    df = df.copy()
    close = df['close']
    mid = close.rolling(window).mean()
    std = close.rolling(window).std()

    upper = mid + num_std * std
    lower = mid - num_std * std

    df['bol_upper'] = upper
    df['bol_middle'] = mid
    df['bol_lower'] = lower
    df['bol_b_percent'] = (close - lower) / (upper - lower)
    df['bol_width'] = (upper - lower) / mid
    return df


def compute_obv(df):
    df = df.copy()
    close = df['close'].values.astype(float)
    volume = df['volume'].values.astype(float)
    df['obv'] = talib.OBV(close, volume)
    return df


def compute_adx(df, window=14):
    df = df.copy()
    high = df['high'].astype(float)
    low = df['low'].astype(float)
    close = df['close'].astype(float)
    df['adx'] = talib.ADX(high, low, close, timeperiod=window)
    return df


def apply_fibonacci_levels_with_distance(df, window_size=20):
    fib_levels_ratios = [0.236, 0.382, 0.5, 0.618, 0.786]
    df = df.copy()
    df['fib_high'] = df['high'].rolling(window_size).max()
    df['fib_low'] = df['low'].rolling(window_size).min()

    def fib_levels_and_distances(row):
        high, low, close = row['fib_high'], row['fib_low'], row['close']
        diff = high - low if high > low else np.nan
        levels = {}
        for lvl in fib_levels_ratios:
            level_val = high - diff * lvl if diff and not np.isnan(diff) else np.nan
            levels[f'fib_{int(lvl*1000)}_level'] = level_val
            distance = abs(close - level_val) / diff if diff and not np.isnan(diff) else np.nan
            levels[f'fib_{int(lvl*1000)}_dist'] = distance
        return pd.Series(levels)

    fib_df = df.apply(fib_levels_and_distances, axis=1)
    df = pd.concat([df, fib_df], axis=1)
    df.drop(['fib_high', 'fib_low'], axis=1, inplace=True)
    return df

def compute_physical_vibrations(df, window_size=10):
    df = df.copy()
    df['log_return'] = np.log(df['close'] / df['close'].shift(1)).fillna(0)
    df['abs_log_return'] = df['log_return'].abs()
    df['vibration_volatility'] = df['abs_log_return'].rolling(window_size).std().fillna(0)
    df['vibration_range'] = ((df['high'] - df['low']) / df['close']).rolling(window_size).mean().fillna(0)
    df['vibration_roughness'] = df['close'].diff().abs().rolling(window_size).mean().fillna(0)
    return df

def frequency_features_enhanced(df, price_col='close', n_freq=5, window=None):
    df = df.copy()
    price_series = df[price_col].fillna(method='ffill').fillna(method='bfill').values
    if window:
        win = get_window(window, len(price_series))
        price_series = price_series * win
    fft_vals = fft(price_series)
    fft_magnitudes = np.abs(fft_vals)[1:n_freq+1]
    fft_phases = np.angle(fft_vals)[1:n_freq+1]
    for i in range(n_freq):
        df[f'fft_freq_{i+1}_mag'] = fft_magnitudes[i]
        df[f'fft_freq_{i+1}_phase'] = fft_phases[i]
    return df



# Using TA-Lib for RSI
def compute_rsi_talib(df, window_size=14):
    df = df.copy()
    close = df['close'].values.astype(float)
    rsi = talib.RSI(close, timeperiod=window_size)
    df['rsi'] = rsi
    return df

# Using TA-Lib for MACD
def compute_macd_talib(df, fast_period=12, slow_period=26, signal_period=9):
    df = df.copy()
    close = df['close'].values.astype(float)
    macd, macd_signal, macd_hist = talib.MACD(close, fastperiod=fast_period, slowperiod=slow_period, signalperiod=signal_period)
    df['macd'] = macd
    df['macd_signal'] = macd_signal
    df['macd_hist'] = macd_hist
    return df

# Using TA-Lib for ATR
def compute_atr_talib(df, window_size=14):
    df = df.copy()
    high = df['high'].values.astype(float)
    low = df['low'].values.astype(float)
    close = df['close'].values.astype(float)
    atr = talib.ATR(high, low, close, timeperiod=window_size)
    df['atr'] = atr
    return df

def get_features(df: pd.DataFrame, feature_names, window_size: int, is_first=False):
    supported_features = {
        'fibonacci': lambda df_: apply_fibonacci_levels_with_distance(df_, window_size=window_size),
        'vibrations': lambda df_: compute_physical_vibrations(df_, window_size=window_size),
        'frequency': frequency_features_enhanced,
        'rsi': lambda df_: compute_rsi_talib(df_, window_size=window_size),
        'macd': compute_macd_talib,
        'atr': lambda df_: compute_atr_talib(df_, window_size=window_size),
        'volatility': lambda df_: df_.assign(volatility=df_['close'].rolling(window_size).std().fillna(0)),

        # NEW FEATURES
        'session': compute_session,
        'bullbear': compute_bull_bear,
        'hourcycle': compute_time_sin_cos,
        'daycycle': compute_day_sin_cos,
        'stoch': compute_stoch,
        'bollinger': compute_bollinger,
        'obv': compute_obv,
        'adx': compute_adx,
        'month': compute_month,





    }

    df = df.copy()
    for feature in feature_names:
        f = feature.lower()
        if f in supported_features:
            # if f == 'frequency':
            #     df = supported_features[f](df, window='hann')
            # else:
            df = supported_features[f](df)
        else:
            print(f"Warning: Feature '{feature}' not supported.")
    if is_first:
        print(f'OneTime showcasing df to see features:\n{df.head(20)}\n{df.tail(20)}')
    return df


def circular_mean(angles):
    """Compute circular mean of angles in radians."""
    sin_sum = np.sum(np.sin(angles))
    cos_sum = np.sum(np.cos(angles))
    return np.arctan2(sin_sum, cos_sum)


def build_extra_features_agg_dict(df_columns):
    agg_dict = {}

    # Means
    mean_features = [
        'fib_', 'vibration_', 'rsi', 'macd', 'macd_signal', 'macd_hist', 'atr',
        'volatility', 'bol_upper', 'bol_middle', 'bol_lower',
        'bol_b_percent', 'bol_width', 'stoch_k', 'stoch_d',
        'obv', 'adx', 'month'
    ]

    for col in df_columns:
        if any(col.startswith(p) for p in mean_features):
            agg_dict[col] = 'mean'

    # Circular means
    circ_features = ['hour_sin', 'hour_cos', 'dow_sin', 'dow_cos']
    for col in df_columns:
        if col.startswith('fft_freq_') and col.endswith('_phase'):
            agg_dict[col] = circular_mean
        if col in circ_features:
            agg_dict[col] = circular_mean

    # Categorical → mode
    categorical_features = ['session', 'dayofweek', 'bull_bear']
    for col in df_columns:
        if col in categorical_features:
            agg_dict[col] = lambda x: x.mode().iloc[0] if len(x.mode()) > 0 else x.iloc[-1]

    return agg_dict


