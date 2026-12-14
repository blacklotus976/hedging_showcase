import ccxt
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
from scipy.spatial.distance import cosine
from fastdtw import fastdtw
from scipy.stats import pearsonr
import time

# For similarity calculation
def calculate_similarity(segment1, segment2):
    return np.linalg.norm(segment1 - segment2)


def predict_future_movements(similar_segments, time_series, prediction_horizon):
    future_movements = []

    for idx, (i, _) in enumerate(similar_segments):
        if i + prediction_horizon < len(time_series):
            future_movements.append(time_series[i + prediction_horizon] - time_series[i])

    return np.mean(future_movements)
def calculate_similarity_custom(segment1, segment2, method='euclidean'):
    if method == 'euclidean':
        return np.linalg.norm(segment1 - segment2)
    elif method == 'cosine':
        return cosine(segment1, segment2)
    elif method == 'dtw':
        distance, _ = fastdtw(segment1, segment2)
        return distance
    elif method == 'pearson':
        return 1 - pearsonr(segment1, segment2)[0]  # Invert to get distance-like measure
    else:
        raise ValueError("Unsupported similarity method")
def calculate_similarity(segment1, segment2, method='euclidean'):
    if method == 'euclidean':
        return np.linalg.norm(segment1 - segment2)
    elif method == 'cosine':
        return cosine(segment1, segment2)
    elif method == 'dtw':
        distance, _ = fastdtw(segment1, segment2)
        return distance
    elif method == 'pearson':
        return 1 - pearsonr(segment1, segment2)[0]  # Invert to get distance-like measure
    else:
        raise ValueError("Unsupported similarity method")

def find_self_similarity(time_series, window_size, current_segment):
    similarities = []
    n = len(time_series)
    current_segment_size = len(current_segment)

    for i in range(n - window_size - current_segment_size):
        past_segment = time_series[i:i + window_size]

        similarity = calculate_similarity(past_segment[-current_segment_size:], current_segment)
        similarities.append((i, similarity))

    similarities.sort(key=lambda x: x[1])

    return similarities


# Fetch historical data using ccxt
def fetch_data(exchange_name, symbol, timeframe, since):
    exchange_class = getattr(ccxt, exchange_name)
    exchange = exchange_class()

    ohlcv = exchange.fetch_ohlcv(symbol, timeframe, since=since)
    data = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    data['timestamp'] = pd.to_datetime(data['timestamp'], unit='ms')

    return data


def analyze_patterns_across_timeframes(exchange_name, symbol, timeframes, since, window_size, current_segment_size,
                                       prediction_horizon, similarity_method):
    all_similar_segments = []

    for timeframe in timeframes:
        data = fetch_data(exchange_name, symbol, timeframe, since)
        time_series = data['close'].values

        # Extract current pattern
        current_segment = time_series[-current_segment_size:]

        # Find similar patterns in the past data
        similar_segments = calculate_similarity(time_series, current_segment, method=similarity_method)

        for idx, (i, _) in enumerate(similar_segments):
            # Print the timeframe of the similar segment
            similar_start_time = data['timestamp'].iloc[i + window_size - current_segment_size]
            similar_end_time = data['timestamp'].iloc[i + window_size - 1]
            print(
                f'Similar Pattern {idx + 1} found in timeframe {timeframe} from {similar_start_time} to {similar_end_time}')

        all_similar_segments.extend(similar_segments)

    # Predict future movements based on all similar patterns
    return predict_future_movements(all_similar_segments, time_series, prediction_horizon)


# Main function
def main_alltogether():
    # Configuration
    exchange_name = 'binance'
    symbol = 'BTC/USDT'
    timeframe = '1m'
    since = int((datetime.utcnow() - timedelta(days=10)).timestamp() * 1000)
    window_size = 50
    current_segment_size = 50

    # Fetch data
    data = fetch_data(exchange_name, symbol, timeframe, since)
    time_series = data['close'].values

    # Extract current 10-minute pattern
    current_segment = time_series[-current_segment_size:]

    # Find similar patterns in the past data
    similar_segments = find_self_similarity(time_series, window_size, current_segment)

    # Plotting
    plt.plot(time_series, label='Time Series')
    for i, _ in similar_segments:
        plt.plot(range(i, i + window_size), time_series[i:i + window_size], label=f'Similar Segment {i}')
    plt.plot(range(len(time_series) - current_segment_size, len(time_series)), current_segment, label='Current Segment',
             linewidth=3, color='black')
    plt.legend()
    plt.show()

# Main function
def main2_in_differentgraphs():
    # Configuration
    exchange_name = 'binance'
    symbol = 'BTC/USDT'
    timeframe = '1m'
    since = int((datetime.utcnow() - timedelta(days=7)).timestamp() * 1000)
    window_size = 50
    current_segment_size = 10

    # Fetch data
    data = fetch_data(exchange_name, symbol, timeframe, since)
    time_series = data['close'].values

    # Extract current 10-minute pattern
    current_segment = time_series[-current_segment_size:]

    # Find similar patterns in the past data
    similar_segments = find_self_similarity(time_series, window_size, current_segment)

    # Plotting
    for idx, (i, _) in enumerate(similar_segments):
        plt.figure(idx)
        plt.plot(time_series, label='Time Series', color='blue')
        plt.plot(range(len(time_series) - current_segment_size, len(time_series)), current_segment,
                 label='Current Segment', linewidth=3, color='black')
        plt.plot(range(i + window_size - current_segment_size, i + window_size),
                 time_series[i + window_size - current_segment_size:i + window_size], label=f'Similar Segment {i}',
                 color='red')
        plt.legend()
        plt.title(f'Similar Pattern {idx + 1}')
        plt.show()

main2_in_differentgraphs()
