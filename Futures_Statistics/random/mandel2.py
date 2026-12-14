import ccxt
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from scipy.spatial.distance import cosine
from fastdtw import fastdtw
from scipy.stats import pearsonr
import time

# For similarity calculation
def calculate_similarity(segment1, segment2):
    return np.linalg.norm(segment1 - segment2)


def predict_future_movements(similar_segments, time_series, prediction_horizon):
    predictions = []

    # Iterate over each similar pattern
    for segment in similar_segments:
        i = segment['index']
        similarity = segment['similarity']

        # Calculate future movements for this pattern
        future_movements = []
        for j in range(prediction_horizon):
            if i + j + 1 < len(time_series):
                future_movements.append(time_series[i + j + 1] - time_series[i + j])

        # Calculate the mean value of future movements
        mean_movement = np.mean(future_movements)

        # Weight the mean movement by similarity
        weighted_movement = mean_movement * similarity
        predictions.append(weighted_movement)

    # Calculate the combined predicted movement
    if predictions:
        combined_prediction = np.sum(predictions) / len(predictions)
    else:
        combined_prediction = 0.0  # Default prediction if no patterns found

    return combined_prediction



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


def prediction():
    # Configuration
    exchange_name = 'binance'
    symbol = 'BTC/USDT'
    timeframes = ['1m', '5m', '15m', '30m', '1h', '4h']  # Add the timeframes you want to check
    since = int((datetime.utcnow() - timedelta(days=7)).timestamp() * 1000)
    window_size = 50
    current_segment_size = 10
    similarity_method = 'euclidean'
    prediction_horizon = 5

    all_similar_segments = []  # To store all similar patterns across different timeframes

    for timeframe in timeframes:
        # Fetch data
        data = fetch_data(exchange_name, symbol, timeframe, since)
        time_series = data['close'].values

        # Extract current 10-minute pattern
        current_segment = time_series[-current_segment_size:]

        # Find similar patterns in the past data
        similar_segments = find_self_similarity(time_series, window_size, current_segment)

        # Append similar segments along with their timeframe to the list
        all_similar_segments.extend([(i, similarity, timeframe) for i, similarity in similar_segments])

    # Get the most similar pattern
    most_similar_pattern = min(all_similar_segments, key=lambda x: x[1])

    # Get the top 5 most similar patterns
    top_similar_patterns = sorted(all_similar_segments, key=lambda x: x[1])[:5]

    # Print information about the top 5 similar patterns
    print("Top 5 Similar Patterns:")
    for idx, (i, similarity, timeframe) in enumerate(top_similar_patterns):
        data = fetch_data(exchange_name, symbol, timeframe, since)
        similar_start_time = data['timestamp'].iloc[i + window_size - current_segment_size]
        similar_end_time = data['timestamp'].iloc[i + window_size - 1]
        print(f"Similar Pattern {idx + 1}: Timeframe: {timeframe}, Start Time: {similar_start_time}, End Time: {similar_end_time}, Similarity: {similarity:.8f}")

    # Predict future movement based on all similar patterns
    predicted_movement_all = predict_future_movements(all_similar_segments, time_series, prediction_horizon)
    print(f'Predicted future movement based on all similar patterns: {predicted_movement_all:.8f}')

    # Predict future movement based on the most similar pattern
    predicted_movement_most_similar = predict_future_movements([most_similar_pattern], time_series, prediction_horizon)
    print(f'Predicted future movement based on the most similar pattern: {predicted_movement_most_similar:.8f}')

    # Predict future movement based on the top 5 similar patterns
    predicted_movement_top_5 = predict_future_movements(top_similar_patterns, time_series, prediction_horizon)
    print(f'Predicted future movement based on the top 5 similar patterns: {predicted_movement_top_5:.8f}')

    # Wait for 5 minutes
    print('\nWaiting for 5 minutes...')
    time.sleep(300)  # Wait for 5 minutes

    # Fetch new live price
    latest_price = fetch_data(exchange_name, symbol, timeframe, since)['close'].iloc[-1]
    print(f'Latest Price: {latest_price:.8f}')

    # Calculate prediction accuracy
    if predicted_movement_all != 0:
        accuracy_all_similar = (latest_price - time_series[-1]) / predicted_movement_all * 100
        print(f'Prediction accuracy based on all similar patterns: {accuracy_all_similar:.2f}%')

    if predicted_movement_most_similar != 0:
        accuracy_most_similar = (latest_price - time_series[-1]) / predicted_movement_most_similar * 100
        print(f'Prediction accuracy based on the most similar pattern: {accuracy_most_similar:.2f}%')

    if predicted_movement_top_5 != 0:
        accuracy_top_5 = (latest_price - time_series[-1]) / predicted_movement_top_5 * 100
        print(f'Prediction accuracy based on the top 5 similar patterns: {accuracy_top_5:.2f}%')

    print("=" * 80)  # Separator between different timeframes


if __name__ == "__main__":
    prediction()
