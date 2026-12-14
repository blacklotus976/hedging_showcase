import warnings

from datetime import datetime
from sklearn.preprocessing import MinMaxScaler

from statsmodels.tsa.arima.model import ARIMA
import numpy as np
import talib
import pandas as pd
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)
import requests
import tqdm
import pywt
from hurst import compute_Hc
from statsmodels.tsa.stattools import adfuller, kpss
from scipy.spatial.distance import mahalanobis
from sklearn.covariance import EmpiricalCovariance
from scipy.stats import norm
from arch import arch_model
from statsmodels.tsa.api import VAR
from Futures_Statistics.Services.EVA01.predictive_approaches.MonteCarlo import MonteCarloCollection_NOTEXECUTABLE as montecarloservice
from Futures_Statistics.Services.EVA01.predictive_approaches.GeometricBrownianMotion import GeometricBrownianMotionCollection_NOTEXECUTABLE as gbmservice
#TODO: MAKE THE HEDGE VARIATION TRY PREDICITNG THE HEDGE PARAMETERS TO BE COMPLETE
from statsmodels.tools.sm_exceptions import InterpolationWarning
warnings.simplefilter("ignore", category=InterpolationWarning)
warnings.simplefilter("ignore", category=UserWarning)

def get_meta_features(window_df, target, first_price, features_to_drop_or_ignore, normalized_features, return_usefull_indices=False):
    # print(f'incoming df: \n{window_df.head()}')
    last_price = window_df['close'].iloc[-1]
    this_samples_volatility = get_avg_vol(window_df[['high', 'low', 'close', 'open']])
    pct_changes_recreated = ((window_df['close'] - first_price) / first_price * 100).values.tolist()
    # print(f'pct changes are {pct_changes_recreated}')
    # mc_paths = montecarloservice.monte_carlo_simulation(S0=window_df['close'].iloc[-1], dt=1 / 24, T=1 / 24, N=500,
    #                                                     historical_returns=pct_changes_recreated[1:])
    # avg_price_prediction = np.mean(mc_paths[:, -1])
    # this_samples_mcprediction = (avg_price_prediction - first_price) / first_price * 100
    # this_samples_mcprediction = np.log(avg_price_prediction/first_price)


    gbm_paths = gbmservice.simulate_gbm(S0=window_df['close'].iloc[-1], mu=np.array(pct_changes_recreated).mean(),
                                        sigma=this_samples_volatility, dt=1 / 24, T=1 / 24, N=50)
    avg_gbm_prediction = np.mean(gbm_paths[:, -1])
    # this_samples_gbmprediction = (avg_gbm_prediction - first_price) / first_price * 100
    this_samples_gbmprediction = np.log(avg_gbm_prediction/last_price)
    # bs_pred = black_scholes_call_price(S=window_df['close'].iloc[-1], K=window_df['close'].iloc[-1], T=1 / 8760, r=0.001,
    #                                    sigma=this_samples_volatility)
    # this_samples_bs_pred = np.log(bs_pred/first_price)

    features_to_drop_or_ignore = features_to_drop_or_ignore + ['coin']
    this_df = window_df.drop(columns=features_to_drop_or_ignore).copy()
    log_sample_values = np.array(this_df[target].values.tolist())

    this_Samples_arima_pred = arima_forecast(log_sample_values)
    this_Samples_arima_pred = last_price*np.exp(this_Samples_arima_pred)
    this_Samples_arima_pred = np.log(this_Samples_arima_pred/last_price)
    required_columns = normalized_features + [target]
    # print("Available columns in this_df:", this_df.columns.tolist())
    # print("Required columns:", required_columns)

    this_Samples_var_pred = var_forecast(this_df[required_columns], target_column=target)
    # this_Samples_var_pred = first_price * np.exp(this_Samples_var_pred)
    # this_Samples_var_pred = np.log(this_Samples_var_pred / last_price)
    this_Samples_var_pred = np.log(first_price / last_price) + this_Samples_var_pred

    this_Samples_garch_pred = garch_forecast(log_sample_values)
    this_Samples_garch_pred = first_price * np.exp(this_Samples_garch_pred)
    this_Samples_garch_pred = np.log(this_Samples_garch_pred / last_price)


    this_Samples_fourier_pred = fourier_feature(log_sample_values)



    this_Samples_wavelet_pred = wavelet_feature(log_sample_values)




    # this_Samples_hurst_pred = hurst_exponent(log_sample_values)
    this_Samples_fractal_pred = fractal_dimension_katz(log_sample_values)



    this_Samples_stationarity_adf, this_Samples_stationarity_kpss = stationarity_tests(log_sample_values)


    this_Samples_mahalanobis = mahalanobis_distance(log_sample_values)

    this_Samples_taylor_pred = taylor_prediction(log_sample_values)
    this_Samples_taylor_pred = first_price * np.exp(this_Samples_taylor_pred)
    this_Samples_taylor_pred = np.log(this_Samples_taylor_pred / last_price)


    # this_Samples_kalman_pred = kalman_prediction(log_sample_values)
    this_Samples_kalman_pred = kalman_prediction_with_all_features(this_df, target_column=target)
    this_Samples_kalman_pred = first_price * np.exp(this_Samples_kalman_pred)
    this_Samples_kalman_pred = np.log(this_Samples_kalman_pred / last_price)


    list_to_Return = [this_samples_volatility, this_samples_gbmprediction, this_Samples_arima_pred, this_Samples_var_pred, this_Samples_garch_pred, this_Samples_fourier_pred, this_Samples_wavelet_pred, this_Samples_fractal_pred, this_Samples_stationarity_adf, this_Samples_mahalanobis, this_Samples_taylor_pred, this_Samples_kalman_pred]
    # print(f'returning::\n{list_to_Return}\nwhich match to:\n{get_manually_set_usefull_indices_to_names_dict()}')
    if not return_usefull_indices:
        return list_to_Return
    else:
        return [this_samples_volatility, this_samples_gbmprediction, this_Samples_arima_pred, this_Samples_var_pred, this_Samples_garch_pred, this_Samples_fourier_pred, this_Samples_wavelet_pred, this_Samples_fractal_pred, this_Samples_stationarity_adf, this_Samples_mahalanobis, this_Samples_taylor_pred, this_Samples_kalman_pred], [1,2,3,4,8,9]


def get_meta_features_hedge(window_df, first_price, return_usefull_indices=False):
    this_samples_volatility = get_avg_vol(window_df[['high', 'low', 'close', 'open']])
    log_sample_values = np.array(np.log( window_df['close']/first_price).values.tolist())
    this_Samples_fourier_pred = fourier_feature(log_sample_values)
    this_Samples_wavelet_pred = wavelet_feature(log_sample_values)
    this_Samples_fractal_pred = fractal_dimension_katz(log_sample_values)
    this_Samples_stationarity_adf, this_Samples_stationarity_kpss = stationarity_tests(log_sample_values)
    this_Samples_mahalanobis = mahalanobis_distance(log_sample_values)

    list_to_Return = [this_samples_volatility, this_Samples_fourier_pred, this_Samples_wavelet_pred, this_Samples_fractal_pred, this_Samples_stationarity_adf, this_Samples_mahalanobis]
    # print(f'returning::\n{list_to_Return}\nwhich match to:\n{get_manually_set_usefull_indices_to_names_dict()}')
    if not return_usefull_indices:
        return list_to_Return
    else:
        return [this_samples_volatility, this_Samples_fourier_pred, this_Samples_wavelet_pred, this_Samples_fractal_pred, this_Samples_stationarity_adf, this_Samples_mahalanobis], [1,2,3,4,5,6]


def get_manually_set_usefull_indices_to_names_dict():
    return {
        0:'samples_volatility',
        1:'samples_gbm_prediction',
        2:'samples_arima_prediction',
        3:'samples_var_prediction',
        4:'samples_garcharima_prediction',
        5:'samples_fourier',
        6:'samples_wavelet',
        7:'samples_fractal_dim',
        8:'samples_stationarity_level',
        9:'samples_mahalanobis_dist',
        10:'samples_taylor_prediction',
        11:'samples_kalman_prediction'
    }

def get_manually_set_usefull_indices_to_names_dict_hedge():
    return {
        0:'samples_volatility',
        1:'samples_fourier',
        2:'samples_wavelet',
        3:'samples_fractal_dim',
        4:'samples_stationarity_level',
        5:'samples_mahalanobis_dist',
    }


def black_scholes_call_price(S, K, T, r, sigma):
    """
    Compute European call option price using Black-Scholes formula.

    Parameters:
    - S: Current underlying price (float)
    - K: Strike price (float)
    - T: Time to maturity in years (float)
    - r: Risk-free interest rate (annual, decimal)
    - sigma: Volatility (annualized, decimal)

    Returns:
    - call_price: Theoretical call option price (float)
    """
    if T <= 0 or sigma <= 0:
        return max(S - K, 0)  # At expiry or zero volatility, intrinsic value

    d1 = (np.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)

    call_price = S * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
    return call_price


def calculate_avg_above_below_20_percent(values):
    """
    Calculate the average of values above the top 20% and below the bottom 20% of the distribution.

    :param values: List of numerical values.
    :return: Tuple containing (average_above_20, average_below_20).
    """
    if not values:
        raise ValueError("The input list is empty.")

    # Sort the values
    sorted_values = sorted(values)

    # Calculate the 20% thresholds
    n = len(sorted_values)
    top_20_index = int(n * 0.8)  # Start of the top 20%
    bottom_20_index = int(n * 0.2)  # End of the bottom 20%

    # Get the values above the top 20% and below the bottom 20%
    above_20 = sorted_values[top_20_index:]
    below_20 = sorted_values[:bottom_20_index]

    # Calculate the averages
    avg_above_20 = sum(above_20) / len(above_20) if above_20 else 0
    avg_below_20 = sum(below_20) / len(below_20) if below_20 else 0

    return avg_above_20, avg_below_20

def arima_forecast(sample):
    try:
        # Step 1: Scale the sample to [1, 1000]
        scaler = MinMaxScaler(feature_range=(1, 1000))
        scaled_sample = scaler.fit_transform(np.array(sample).reshape(-1, 1)).flatten()
        # print("ARIMA: Scaled Sample Min:", scaled_sample.min())
        # print("ARIMA: Scaled Sample Max:", scaled_sample.max())
        # Step 2: Fit ARIMA model on scaled data
        model = ARIMA(scaled_sample, order=(1, 1, 1))
        result = model.fit()
        forecast_scaled = result.forecast(steps=1)[0]

        # Step 3: Unscale the prediction back to the original scale
        forecast = scaler.inverse_transform([[forecast_scaled]])[0, 0]
    except Exception:
        forecast = sample[-1]
        warnings.warn("ARIMA model fitting failed, using last value as prediction.")
    return forecast
def var_forecast(this_df, target_column):
    try:
        target_index = this_df.columns.get_loc(target_column)

        # Ensure the input is a DataFrame with multiple columns
        if not isinstance(this_df, pd.DataFrame) or this_df.shape[1] < 2:
            raise ValueError("VAR model requires a DataFrame with at least two variables.")

        # Step 1: Scale the DataFrame to [1, 1000]
        scaler = MinMaxScaler(feature_range=(1, 1000))
        scaled_df = pd.DataFrame(scaler.fit_transform(this_df), columns=this_df.columns)

        # Step 2: Fit the VAR model on the scaled DataFrame
        model = VAR(scaled_df)
        result = model.fit(maxlags=1)
        forecast_scaled = result.forecast(y=scaled_df.values[-result.k_ar:], steps=1)[0]

        # Step 3: Unscale the prediction back to the original scale
        forecast = scaler.inverse_transform([forecast_scaled])[0]
        return forecast[target_index]  # Return the value for the target column
    except Exception as e:
        fallback_value = this_df[target_column].iloc[-1]  # Fallback to the last value of the target column
        warnings.warn(f'{e}')
        warnings.warn("VAR model fitting failed, using the last value as prediction.")
        return fallback_value


def garch_forecast(sample):
    try:
        # Step 1: Scale the sample to [1, 1000]
        scaler = MinMaxScaler(feature_range=(1, 1000))
        scaled_sample = scaler.fit_transform(np.array(sample).reshape(-1, 1)).flatten()
        # print("GARCH: Scaled Sample Min:", scaled_sample.min())
        # print("GARCH: Scaled Sample Max:", scaled_sample.max())
        # Step 2: Fit the GARCH model on the scaled sample
        am = arch_model(scaled_sample, vol='Garch', p=1, q=1, dist='normal', rescale=False)
        res = am.fit(disp='off')
        forecasts = res.forecast(horizon=1)
        var_pred = forecasts.variance.values[-1, 0]
        vol_pred_scaled = np.sqrt(var_pred)

        # Step 3: Unscale the prediction back to the original scale
        vol_pred = scaler.inverse_transform([[vol_pred_scaled]])[0, 0]
    except Exception:
        vol_pred = sample[-1]
        warnings.warn("GARCH model fitting failed, using last value as prediction.")
    return vol_pred

def fourier_feature(sample):
    fft_vals = np.fft.fft(sample - np.mean(sample))
    magnitudes = np.abs(fft_vals)
    magnitudes[0] = 0  # ignore zero freq
    return np.max(magnitudes)

def wavelet_feature(sample, wavelet='db4', level=3):
    coeffs = pywt.wavedec(sample, wavelet, level=level)
    detail_coeffs = coeffs[-1]
    energy = np.sum(np.square(detail_coeffs))
    return energy

def hurst_exponent(sample):
    try:
        H, c, data = compute_Hc(sample, kind='change', simplified=True)
    except Exception:
        H = 0.5
        warnings.warn("Hurst exponent calculation failed, using 0.5 as neutral as prediction.")
    return H

def fractal_dimension_katz(sample):
    L = np.sum(np.abs(np.diff(sample)))
    d = np.max(np.abs(sample - sample[0]))
    n = len(sample)
    if d == 0:
        return 0
    return np.log10(n) / (np.log10(n) + np.log10(L / d))

def stationarity_tests(sample):
    try:
        adf_stat = adfuller(sample, maxlag=1, autolag=None)[0]
    except Exception:
        adf_stat = sample[-1]
        warnings.warn("ADF test failed, using last value as prediction.")
    try:
        kpss_stat = kpss(sample, nlags="auto")[0]
    except Exception:
        kpss_stat = sample[-1]
        warnings.warn("KPSS test failed, using last value as prediction.")
    return adf_stat, kpss_stat

def mahalanobis_distance(sample):
    try:
        # Use all points except last as reference
        data = np.array(sample[:-1]).reshape(-1, 1)
        cov = EmpiricalCovariance().fit(data)

        last_sample = np.array([sample[-1]]).reshape(1, -1)


        dist = mahalanobis(last_sample.flatten(), cov.location_, cov.covariance_)
    except Exception as e:
        dist = 0
        warnings.warn(f'{e}')
        warnings.warn(f"Mahalanobis distance calculation failed, using 0 as prediction")
    return dist

def taylor_prediction(sample):
    if len(sample) < 3:
        return sample[-1]
    x_t, x_t1, x_t2 = sample[-1], sample[-2], sample[-3]
    first_derivative = x_t - x_t1
    second_derivative = x_t - 2*x_t1 + x_t2
    return x_t + first_derivative + 0.5 * second_derivative

class SimpleKalmanFilter:
    #TODO: SEND IT TO SEPARATE FILE
    def __init__(self, process_var=1e-5, meas_var=0.1**2):
        self.x_est_last = 0.0
        self.P_last = 1.0
        self.Q = process_var
        self.R = meas_var

    def update(self, measurement):
        x_temp_est = self.x_est_last
        P_temp = self.P_last + self.Q
        K = P_temp / (P_temp + self.R)
        x_est = x_temp_est + K * (measurement - x_temp_est)
        P = (1 - K) * P_temp
        self.x_est_last = x_est
        self.P_last = P
        return x_est

    def predict_next(self):
        return self.x_est_last


class MultiFeatureKalmanFilter:
    def __init__(self, num_features, process_var=1e-5, meas_var=0.1**2):
        self.num_features = num_features
        self.filters = [SimpleKalmanFilter(process_var, meas_var) for _ in range(num_features)]

    def update(self, row):
        for i, val in enumerate(row):
            self.filters[i].update(val)

    def predict_next(self):
        return np.array([kf.predict_next() for kf in self.filters])

def kalman_prediction_with_all_features(df, target_column):
    """
    Use Kalman filter to predict the next row's target value (log_change).

    :param df: DataFrame containing all features.
    :param target_column: Name of the target column (e.g., 'log_change').
    :return: Predicted next value of the target column.
    """
    # Extract features and target index
    features = df.columns.tolist()
    target_index = features.index(target_column)
    feature_data = df.values

    # Scale the data
    scaler = MinMaxScaler(feature_range=(0, 1))
    scaled_data = scaler.fit_transform(feature_data)

    # Initialize Kalman filter for all features
    kf = MultiFeatureKalmanFilter(num_features=scaled_data.shape[1])

    # Train Kalman filter row by row
    for row in scaled_data:
        kf.update(row)

    # Predict the next row
    scaled_prediction = kf.predict_next()

    # Unscale the prediction
    unscaled_prediction = scaler.inverse_transform([scaled_prediction])[0]

    # Return the target value (log_change) by index
    return unscaled_prediction[target_index]

def kalman_prediction(sample):

    kf = SimpleKalmanFilter()
    for val in sample:
        kf.update(val)
    return kf.predict_next()

def get_avg_vol(ohlcv_df):
    log_hl = np.log(ohlcv_df['high'] / ohlcv_df['low'])
    log_co = np.log(ohlcv_df['close'] / ohlcv_df['open'])
    volatility = 0.5 * (log_hl ** 2) - (2 * np.log(2) - 1) * (log_co ** 2)
    avg_volatility = sum(volatility.values.tolist())/len(ohlcv_df)
    return avg_volatility
def add_features(df, colums, add_meta_features=True, show_progress=False, window=8):
    """
    Adds selected features to the DataFrame.
    """
    #print count of nan values in close
    if df['close'].isna().sum() > 0:
        print(f'Found {df["close"].isna().sum()} NaN values in close column')
    if df['high'].isna().sum() > 0:
        print(f'Found {df["high"].isna().sum()} NaN values in close column')
    if df['low'].isna().sum() > 0:
        print(f'Found {df["low"].isna().sum()} NaN values in close column')
    if df['open'].isna().sum() > 0:
        print(f'Found {df["open"].isna().sum()} NaN values in close column')
    # print(f'len of incoming df is {len(df)}')


    if 'volume_z' in colums:
        # Assuming df is your DataFrame
        df['volume_z'] = (df['volume'] - df['volume'].mean()) / df['volume'].std()
    macd, macd_signal, macd_hist = talib.MACD(df['close'], fastperiod=12, slowperiod=26, signalperiod=9)
    if 'macd' in colums:
        df['macd'] = macd
        # print(df['macd'].head(20).values.tolist())
        # print(df['macd'].tail(75).values.tolist())

    if 'macd_signal' in colums: df['macd_signal'] = macd_signal
    if 'macd_hist' in colums: df['macd_hist'] = macd_hist
    stoch_k, stock_d = talib.STOCH(df["high"], df["low"], df["close"])
    if 'stoch_k' in colums: df['stoch_k'] = stoch_k
    if 'stoch_d' in colums: df['stoch_d'] = stock_d
    bol_up, bol_mid, bol_low = talib.BBANDS(df['close'], timeperiod=20, nbdevup=2, nbdevdn=2)
    if 'bol_upper' in colums: df['bol_upper'] = bol_up
    if 'bol_middle' in colums: df['bol_middle'] = bol_mid
    if 'bol_lower' in colums: df['bol_lower'] = bol_low
    if 'bol_b_percent' in colums: df['bol_b_percent'] = (df['close'] - bol_low) / (bol_up - bol_low)
    # Bollinger Band Width (Width = Upper Band - lower Band)
    if 'bol_width' in colums: df['bol_width'] = bol_up - bol_low
    if 'cmf' in colums: df['cmf'] = talib.ADOSC(df["high"], df["low"], df["close"], df["volume"], fastperiod=3, slowperiod=10)
    if 'obv' in colums: df['obv'] = talib.OBV(df['close'], df['volume'])
    if 'rsi' in colums: df['rsi'] = talib.RSI(df['close'], timeperiod=14)
    if 'atr' in colums: df['atr'] = talib.ATR(df['high'], df['low'], df['close'], timeperiod=14)
    typical_price = (df['high'] + df['low'] + df['close']) / 3
    # if 'vwap' in colums: df['vwap'] = (typical_price * df['volume']).cumsum() / df['volume'].cumsum()
    if 'adx' in colums: df['adx'] = talib.ADX(df['high'], df['low'], df['close'], timeperiod=14)
    if 'mfi' in colums: df['mfi'] = talib.MFI(df['high'], df['low'], df['close'], df['volume'], timeperiod=14)

    if 'volatility' in colums:
        # --- Garman-Klass Volatility --- GarmanKlassVol
        log_hl = np.log(df['high'] / df['low'])
        log_co = np.log(df['close'] / df['open'])
        df['volatility'] = 0.5 * (log_hl ** 2) - (2 * np.log(2) - 1) * (log_co ** 2)
        df['volatility'] = df['volatility'] * 100
        # df['volatility'] = df['volatility'].rolling(window=window).mean()

    if 'shannon-entropy' in colums:
        df['log_return'] = np.log(df['close'] / df['close'].shift(1))
        def compute_shannon_entropy(series, bins=10):
            hist, _ = np.histogram(series, bins=bins, density=True)
            hist = hist[hist > 0]
            return -np.sum(hist * np.log(hist))
        df['shannon-entropy'] = df['log_return'].rolling(window=window).apply(compute_shannon_entropy, raw=False)
        df.drop(columns=['log_return'], inplace=True)

    if 'tsallis-entropy' in colums:
        df['log_return'] = np.log(df['close'] / df['close'].shift(1))
        def compute_tsallis_entropy(series, q=1.5, bins=10):
            hist, _ = np.histogram(series, bins=bins, density=True)
            hist = hist[hist > 0]
            return (1 - np.sum(hist ** q)) / (q - 1)

        df['tsallis-entropy'] = df['log_return'].rolling(window=window).apply(lambda x: compute_tsallis_entropy(x),
                                                                             raw=False)
        df.drop(columns=['log_return'], inplace=True)


    if 'high_close_pct_diff' in colums:
        def calculate_high_close_pct_diff(df):
            """
            Calculates the percentage difference between high and close for each row in the DataFrame.

            :param df: DataFrame containing 'high' and 'close' columns.
            :return: DataFrame with a new column 'high_close_pct_diff'.
            """
            df['high_close_pct_diff'] = ((df['high'] - df['close']) / df['close']) * 100
            return df
        df = calculate_high_close_pct_diff(df)

    if 'Lyapunov' in colums:
        def calculate_chaos_theory(df, column='close', lag=1):
            """
            Calculates a simplified Lyapunov exponent to measure chaos in the price series.

            :param df: DataFrame containing the price series.
            :param column: Column to calculate chaos theory on (default is 'close').
            :param lag: Lag to calculate the difference.
            :return: DataFrame with a new column 'chaos_theory'.
            """
            df['Lyapunov'] = np.log(np.abs(df[column] - df[column].shift(lag)))
            return df
        df = calculate_chaos_theory(df, lag=window)


    if 'attractor_distance' in colums or 'attraction_force' in colums:
        def calculate_attractor_distance_and_force(df, column='close', bins=10):
            """
            Calculates the distance to the closest attractor and the attraction force.

            :param df: DataFrame containing the price series.
            :param column: Column to calculate attractor distance and force on (default is 'close').
            :param bins: Number of bins to identify popular points (attractors).
            :return: DataFrame with new columns 'attractor_distance' and 'attraction_force'.
            """
            # Create a histogram to identify attractors
            hist, bin_edges = np.histogram(df[column], bins=bins)
            attractors = (bin_edges[:-1] + bin_edges[1:]) / 2  # Midpoints of bins

            # Calculate distance to the closest attractor
            if 'attractor_distance' in colums:
                df['attractor_distance'] = df[column].apply(lambda x: min(abs(x - attractor) for attractor in attractors))

            # Calculate attraction force (inverse of distance)
            if 'attractor_distance' and 'attraction_force':
                df['attraction_force'] = 1 / df['attractor_distance'].replace(0, np.nan)  # Avoid division by zero
                df['attraction_force'].fillna(0, inplace=True)  # Replace NaN with 0 for zero distances

            return df

        df = calculate_attractor_distance_and_force(df)

    if 'fgi_value' in colums:
        df = fetch_fgi_data(df['timestamp'].iloc[0], df['timestamp'].iloc[-1], df)
    if add_meta_features:
        df = add_time_features(df)
        # df = add_max_pct_change(df, window=window)
        # df = identify_market_structure(df, show_progress=show_progress)
        # df = add_candle_pattern_features(df)
    return df

def add_max_pct_change(df, window=8):
    """
    Adds the maximum percentage change upwards and downwards from the current price
    for the last 5 hours as 'max_pct_change_up' and 'max_pct_change_down'.
    """
    # Ensure the DataFrame is sorted by timestamp
    df = df.sort_values(by='timestamp')

    # Calculate rolling maximum and minimum for the last 5 hours
    rolling_max = df['high'].rolling(window=window, min_periods=1).max()
    rolling_min = df['low'].rolling(window=window, min_periods=1).min()

    # Calculate percentage changes
    df['max_pct_change_up'] = ((rolling_max - df['close']) / df['close']) * 100
    df['max_pct_change_down'] = ((rolling_min - df['close']) / df['close']) * 100

    return df
def get_all_Available_Features():
    return ['macd', 'macd_signal', 'macd_hist', 'stoch_k', 'stoch_d', 'bol_upper', 'bol_middle', 'bol_lower', 'bol_b_percent', 'bol_width', 'cmf', 'obv', 'rsi', 'atr', 'vwap', 'adx', 'mfi']

def calculate_pct_change_and_anomalies(df, horizons = [12, 18, 24, 36, 48]):
    """
    Calculates percentage changes for different time horizons and detects anomaly thresholds.

    :param df: DataFrame containing 'close' prices.
    :return: Dictionary with pct_change columns added and anomaly thresholds printed.
    """

    anomaly_thresholds = {}

    for h in horizons:
        # df[f'pct_change_{h}'] = (df['close'].shift(-h) - df['close']) / df['close'] * 100
        df[f'pct_change_{h}'] = (df['close'] - df['close'].shift(h)) / df['close'].shift(h) * 100

        # Exclude NaN values from tail shift
        pct_changes = df[f'pct_change_{h}'].dropna()

        # Determine anomaly thresholds (exclude top & bottom 10%)
        lower_threshold, upper_threshold = np.percentile(pct_changes, [10, 90])
        anomaly_thresholds[h] = (lower_threshold, upper_threshold)

        print(f"For horizon {h} hours, normal pct_change range: {lower_threshold:.2f}% to {upper_threshold:.2f}%")
        df.drop(columns=[f'pct_change_{h}'], inplace=True)
    return anomaly_thresholds

def calculate_pct_change_and_anomalies_timeframes(df, timeframes = [1,2,3,4,5], window_size=75):
    """
    Calculates percentage changes for different time horizons and detects anomaly thresholds.

    :param df: DataFrame containing 'close' prices.
    :return: Dictionary with pct_change columns added and anomaly thresholds printed.
    """

    anomaly_thresholds = {}

    for timeframe in timeframes:
        if timeframe !=1:
            sub_df =  df[::timeframe].copy()
        else:
            sub_df = df.copy()
        # df[f'pct_change_{h}'] = (df['close'].shift(-h) - df['close']) / df['close'] * 100
        sub_df[f'pct_change'] = (sub_df['close'] - sub_df['close'].shift(window_size)) / sub_df['close'].shift(window_size) * 100
        # Exclude NaN values from tail shift
        pct_changes = sub_df[f'pct_change'].dropna()
        # Determine anomaly thresholds (exclude top & bottom 10%)
        lower_threshold, upper_threshold = np.percentile(pct_changes, [10, 90])
        anomaly_thresholds[timeframe] = (lower_threshold, upper_threshold)

        print(f"For timeframe : {timeframe}h(?), normal pct_change range: {lower_threshold:.2f}% to {upper_threshold:.2f}%")
        sub_df.drop(columns=[f'pct_change'], inplace=True)
    return anomaly_thresholds

def calculate_pct_change_and_anomalies_timeframes_logarithmic(df, timeframes = [1,2,3,4,5], window_size=75):
    """
    Calculates percentage changes for different time horizons and detects anomaly thresholds.

    :param df: DataFrame containing 'close' prices.
    :return: Dictionary with pct_change columns added and anomaly thresholds printed.
    """

    anomaly_thresholds = {}

    for timeframe in timeframes:
        if timeframe !=1:
            sub_df =  df[::timeframe].copy()
        else:
            sub_df = df.copy()
        # df[f'pct_change_{h}'] = (df['close'].shift(-h) - df['close']) / df['close'] * 100
        sub_df[f'log_change'] = np.log(sub_df['close']/sub_df['close'].shift(window_size))
        # Exclude NaN values from tail shift
        pct_changes = sub_df[f'log_change'].dropna()
        # Determine anomaly thresholds (exclude top & bottom 10%)
        lower_threshold, upper_threshold = np.percentile(pct_changes, [10, 90])
        anomaly_thresholds[timeframe] = (lower_threshold, upper_threshold)

        print(f"For timeframe : {timeframe}h(?), normal log_change range: {lower_threshold:.2f}% to {upper_threshold:.2f}%")
        sub_df.drop(columns=[f'log_change'], inplace=True)
    return anomaly_thresholds


def fetch_fgi_data(start_date_str, end_date_str, incoming_df=None):
    """
    Fetches Fear and Greed Index (FGI) data between start_date and end_date (both in 'yyyy-mm-dd hh:mm:ss' format).
    Adds the FGI value to the incoming DataFrame for each corresponding day.
    """
    url = 'https://api.alternative.me/fng/?limit=0'
    response = requests.get(url)
    if response.status_code != 200:
        raise Exception(f"API request failed with status code {response.status_code}")

    data = response.json()['data']

    # Convert provided strings to datetime objects
    start_dt = datetime.strptime(start_date_str, "%Y-%m-%d %H:%M:%S")
    end_dt = datetime.strptime(end_date_str, "%Y-%m-%d %H:%M:%S")

    # Create a dictionary to store FGI values by date
    fgi_by_date = {}
    for entry in data:
        ts = datetime.fromtimestamp(int(entry['timestamp']))
        if start_dt <= ts <= end_dt:
            date_str = ts.strftime('%Y-%m-%d')  # Extract date as string
            fgi_by_date[date_str] = int(entry['value'])

    # Add FGI values to the incoming DataFrame
    if incoming_df is not None:
        incoming_df['date'] = incoming_df['timestamp'].str.split(' ').str[0]  # Extract date from timestamp
        incoming_df['fgi_value'] = incoming_df['date'].map(fgi_by_date)  # Map FGI values to the DataFrame
        incoming_df.drop(columns=['date'], inplace=True)  # Drop the temporary date column

    return incoming_df

def add_time_features(df):
    """
    Adds time-based meta-features to the DataFrame:
    - 'hour': The hour of the day (0-23).
    - 'is_weekend': 1 if the timestamp falls on a weekend, 0 otherwise.
    - 'day_of_week': The day of the week (0=Monday, 6=Sunday).
    """
    # Extract hour from the timestamp
    # df['hour'] = df['timestamp'].str.split(' ').str[1].str.split(':').str[0].astype(int)
    df['hour'] = df['timestamp'].dt.hour

    # Determine if the date is a weekend
    # df['is_weekend'] = pd.to_datetime(df['timestamp']).dt.dayofweek.isin([5, 6]).astype(int)

    # Add the day of the week
    df['day_of_week'] = pd.to_datetime(df['timestamp']).dt.dayofweek
    # df['day_of_week'] = df['timestamp'].str.split(' ').str[0].apply(lambda x: datetime.strptime(x, '%Y-%m-%d').weekday())
    # df["is_asia_session"] = df["hour"].between(0, 8).astype(int)
    # df["is_eu_session"] = df["hour"].between(7, 16).astype(int)
    # df["is_us_session"] = df["hour"].between(13, 22).astype(int)

    return df


def calculate_next_time_features(timestamp, mode):
    """
    Calculate time features for the next period based on the given timestamp and mode.

    :param timestamp: A string representing the current timestamp (format: 'YYYY-MM-DD HH:MM:SS').
    :param mode: A string indicating the mode ('hour', 'minute', or 'month').
    :return: A dictionary containing the calculated time features for the next period.
    """
    # Convert the timestamp to a pandas datetime object
    current_time = pd.to_datetime(timestamp)

    # Increment the timestamp based on the mode
    if mode == 'hour':
        next_time = current_time + pd.Timedelta(hours=1)
    elif mode == 'minute':
        next_time = current_time + pd.Timedelta(minutes=1)
    elif mode == 'month':
        next_time = current_time + pd.DateOffset(months=1)
    else:
        raise ValueError("Invalid mode. Choose from 'hour', 'minute', or 'month'.")

    # Calculate time features
    time_features = {
        'hour': next_time.hour,
        'is_weekend': int(next_time.weekday() >= 5),  # 5 = Saturday, 6 = Sunday
        'day_of_week': next_time.weekday(),  # 0 = Monday, 6 = Sunday
        'is_asia_session': int(next_time.hour in range(0, 8)),
        'is_eu_session': int(next_time.hour in range(7, 16)),
        'is_us_session': int(next_time.hour in range(13, 22))
    }

    return time_features

def identify_market_structure(df, show_progress=True):
    # Ensure the DataFrame has the necessary columns
    required_columns = ['open', 'high', 'low', 'close', 'volume']
    for col in required_columns:
        if col not in df.columns:
            raise ValueError(f"DataFrame must contain the column: {col}")

    # Initialize columns for market structure
    df['HH'] = 0  # higher high
    df['HL'] = 0  # higher low
    df['LH'] = 0  # lower high
    df['LL'] = 0  # lower low
    # df['Entry_Long'] = 0
    # df['Entry_Short'] = 0
    # df['Exit_Long'] = 0
    # df['Exit_Short'] = 0
    if show_progress: pbar = tqdm.tqdm(total=len(df), desc="Identifying Market Structure", unit="row")
    # Iterate through the DataFrame to identify market structure
    for i in range(2, len(df)):
        if show_progress: pbar.update(1)
        # Identify higher high (HH)
        if df['high'].iloc[i] > df['high'].iloc[i - 1] and df['high'].iloc[i - 1] > df['high'].iloc[i - 2]:
            df.iloc[i, df.columns.get_loc('HH')] = 1
            # df.iloc[i, df.columns.get_loc('Entry_Long')] = 1  # Potential long entry

        # Identify higher low (HL)
        if df['low'].iloc[i] > df['low'].iloc[i - 1] and df['low'].iloc[i - 1] > df['low'].iloc[i - 2]:
            df.iloc[i, df.columns.get_loc('HL')] = 1

        # Identify lower high (LH)
        if df['high'].iloc[i] < df['high'].iloc[i - 1] and df['high'].iloc[i - 1] < df['high'].iloc[i - 2]:
            df.iloc[i, df.columns.get_loc('LH')] = 1
            # df.iloc[i, df.columns.get_loc('Entry_Short')] = 1  # Potential short entry

        # Identify lower low (LL)
        if df['low'].iloc[i] < df['low'].iloc[i - 1] and df['low'].iloc[i - 1] < df['low'].iloc[i - 2]:
            df.iloc[i, df.columns.get_loc('LL')] = 1

        # Exit conditions (example: exit on opposite signal)
        # if df['Entry_Long'].iloc[i] == 1 and df['LH'].iloc[i] == 1:
        #     # df.iloc[i, df.columns.get_loc('Exit_Long')] = 1
        # elif df['Entry_Short'].iloc[i] == 1 and df['HL'].iloc[i] == 1:
        #     df.iloc[i, df.columns.get_loc('Exit_Short')] = 1
    if show_progress: pbar.close()
    return df


def add_candle_pattern_features(df):
    #check if there are nans in ohlc :
    if df[['open', 'high', 'low', 'close']].isnull().values.any():
        raise ValueError("DataFrame contains NaN values in OHLC columns. Please clean the data before adding candle pattern features.")
    x= df.copy()
    x['bear_candle'] = (x['close'] < x['open']).astype(int)
    x['bull_candle'] = (x['close'] > x['open']).astype(int)
    # Bear and bull strength (body size if bearish/bullish else 0)
    # x['bear_strength'] = np.where(x['bear_candle'] == 1, x['open'] - x['close'], 0)
    # x['bull_strength'] = np.where(x['bull_candle'] == 1, x['close'] - x['open'], 0)
    # Candle body absolute size
    x['candle_body'] = (x['close'] - x['open']).abs()
    # Candle direction: +1 bull, -1 bear, 0 doji (close == open)
    x['candle_direction'] = np.where(x['close'] > x['open'], 1,
                                      np.where(x['close'] < x['open'], -1, 0))
    # Time features - assuming df.index is datetime
    # x['h_to_delete'] = x['timestamp'].str.split(' ').str[1].str.split(':').str[0].astype(int)
    # Assuming x is your DataFrame with a datetime 'timestamp' column
    x['h_to_delete'] = x['timestamp'].dt.hour
    x['dow_to_delete'] = x['timestamp'].dt.dayofweek

    x['hour_sin'] = np.sin(2 * np.pi * x['h_to_delete'] / 24)
    x['hour_cos'] = np.cos(2 * np.pi * x['h_to_delete'] / 24)
    x['dow_sin'] = np.sin(2 * np.pi * x['dow_to_delete'] / 7)
    x['dow_cos'] = np.cos(2 * np.pi * x['dow_to_delete'] / 7)
    x.drop(columns=['dow_to_delete', 'h_to_delete'], inplace=True)





    x['CDL2CROWS'] = talib.CDL2CROWS(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDL3BLACKCROWS'] = talib.CDL3BLACKCROWS(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDL3INSIDE'] = talib.CDL3INSIDE(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDL3OUTSIDE'] = talib.CDL3OUTSIDE(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDL3STARSINSOUTH'] = talib.CDL3STARSINSOUTH(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDL3WHITESOLDIERS'] = talib.CDL3WHITESOLDIERS(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLABANDONEDBABY'] = talib.CDLABANDONEDBABY(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLADVANCEBLOCK'] = talib.CDLADVANCEBLOCK(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLBELTHOLD'] = talib.CDLBELTHOLD(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLBREAKAWAY'] = talib.CDLBREAKAWAY(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLCLOSINGMARUBOZU'] = talib.CDLCLOSINGMARUBOZU(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLCONCEALBABYSWALL'] = talib.CDLCONCEALBABYSWALL(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLCOUNTERATTACK'] = talib.CDLCOUNTERATTACK(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLDARKCLOUDCOVER'] = talib.CDLDARKCLOUDCOVER(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLDOJISTAR'] = talib.CDLDOJISTAR(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLDRAGONFLYDOJI'] = talib.CDLDRAGONFLYDOJI(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLENGULFING'] = talib.CDLENGULFING(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLEVENINGDOJISTAR'] = talib.CDLEVENINGDOJISTAR(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLEVENINGSTAR'] = talib.CDLEVENINGSTAR(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLGAPSIDESIDEWHITE'] = talib.CDLGAPSIDESIDEWHITE(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLGRAVESTONEDOJI'] = talib.CDLGRAVESTONEDOJI(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLHANGINGMAN'] = talib.CDLHANGINGMAN(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLHARAMICROSS'] = talib.CDLHARAMICROSS(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLHIGHWAVE'] = talib.CDLHIGHWAVE(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLHIKKAKE'] = talib.CDLHIKKAKE(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLHIKKAKEMOD'] = talib.CDLHIKKAKEMOD(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLHOMINGPIGEON'] = talib.CDLHOMINGPIGEON(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLIDENTICAL3CROWS'] = talib.CDLIDENTICAL3CROWS(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLINVERTEDHAMMER'] = talib.CDLINVERTEDHAMMER(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLKICKING'] = talib.CDLKICKING(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLKICKINGBYLENGTH'] = talib.CDLKICKINGBYLENGTH(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLLADDERBOTTOM'] = talib.CDLLADDERBOTTOM(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLLONGLEGGEDDOJI'] = talib.CDLLONGLEGGEDDOJI(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLLONGLINE'] = talib.CDLLONGLINE(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLMARUBOZU'] = talib.CDLMARUBOZU(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLMATCHINGLOW'] = talib.CDLMATCHINGLOW(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLMATHOLD'] = talib.CDLMATHOLD(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLMORNINGDOJISTAR'] = talib.CDLMORNINGDOJISTAR(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLMORNINGSTAR'] = talib.CDLMORNINGSTAR(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLONNECK'] = talib.CDLONNECK(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLPIERCING'] = talib.CDLPIERCING(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLRICKSHAWMAN'] = talib.CDLRICKSHAWMAN(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLRISEFALL3METHODS'] = talib.CDLRISEFALL3METHODS(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLSEPARATINGLINES'] = talib.CDLSEPARATINGLINES(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLSHOOTINGSTAR'] = talib.CDLSHOOTINGSTAR(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLSHORTLINE'] = talib.CDLSHORTLINE(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLSPINNINGTOP'] = talib.CDLSPINNINGTOP(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLSTALLEDPATTERN'] = talib.CDLSTALLEDPATTERN(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLSTICKSANDWICH'] = talib.CDLSTICKSANDWICH(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLTASUKIGAP'] = talib.CDLTASUKIGAP(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLTHRUSTING'] = talib.CDLTHRUSTING(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLTRISTAR'] = talib.CDLTRISTAR(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLUNIQUE3RIVER'] = talib.CDLUNIQUE3RIVER(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLUPSIDEGAP2CROWS'] = talib.CDLUPSIDEGAP2CROWS(x['open'], x['high'], x['low'], x['close']) / 100
    x['CDLXSIDEGAP3METHODS'] = talib.CDLXSIDEGAP3METHODS(x['open'], x['high'], x['low'], x['close']) / 100
    return x

#EXAMPLE --- KEEP ALWAYS IN COMMENTS AFTER TESTING --- IMPORTATION FROM OTHER MODULES WILL LEAD TO CYCLICAL IMPORTATIONS AND MISUSES
# from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
# start_date = '2025-01-01 00:00:00'
# end_date = '2025-01-07 00:00:00'
# ohlcv_data = mdfc.get_ohlcv_data(coin='BTC/USDT', start_date=start_date, end_date=end_date)
# ohlcv_data = ohlcv_data[ohlcv_data['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] == '00')]
# add_candle_pattern_features(ohlcv_data)


coins = {
    'BTC/USDT': 0,
    'DOGE/USDT': 1,
    'ETH/USDT': 2,
    'XRP/USDT': 3,
    'ADA/USDT': 4,
    'SOL/USDT': 5,
    'LTC/USDT': 6,
    'YFI/USDT': 7,
    'BNB/USDT': 8,      # Binance Coin
    'DOT/USDT': 9,      # Polkadot
    'LINK/USDT': 10,    # Chainlink
    'MATIC/USDT': 11,   # Polygon
    'AVAX/USDT': 12,    # Avalanche
    'UNI/USDT': 13,     # Uniswap
    'FIL/USDT': 14,     # Filecoin
    'ATOM/USDT': 15,    # Cosmos
    'XLM/USDT': 16,     # Stellar Lumens
    'TRX/USDT': 17,     # Tron
    'HT/USDT': 18,      # Huobi Token
    'ALGO/USDT': 19,    # Algorand
    'SAND/USDT': 20,    # The Sandbox
    'MANA/USDT': 21,    # Decentraland
    'CHZ/USDT': 22,     # Chiliz
    'NEAR/USDT': 23,    # NEAR Protocol
    'HBAR/USDT': 24,    # Hedera Hashgraph
    'ZIL/USDT': 25,     # Zilliqa
    'BCH/USDT':26,
}



def get_coins_index(coin):
    #search a dictionary that matches coins to numbers and return the number

    if coin in coins:
        return coins[coin]
    else:
        raise ValueError(f"Coin {coin} not found in the dictionary.")

def get_coin_from_index(index):
    #search a dictionary that matches coins to numbers and return the number

    for coin, idx in coins.items():
        if idx == index:
            return coin

# print(fetch_fgi_data('2022-10-01 00:00:00', '2023-10-02 23:59:59').head(100))