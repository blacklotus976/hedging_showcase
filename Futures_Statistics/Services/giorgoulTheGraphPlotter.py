import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
import matplotlib.dates as mdates
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from scipy.interpolate import make_interp_spline, UnivariateSpline
from scipy.signal import argrelextrema

"""PLOTS THE FAMOUS GRAPH WITH CASES AND TIME STAMPS"""
def plot_cases(data_timestamps, data_cases):
    # Convert the input data into a DataFrame
    data = {
        'timestamp': data_timestamps,
        'status': data_cases
    }

    df = pd.DataFrame(data)
    df['timestamp'] = pd.to_datetime(df['timestamp'], format='%H:%M:%S')

    # Plotting
    plt.figure(figsize=(10, 6))

    # Define the status labels for y-ticks
    status_labels = ['Returns to Open', 'Returns to First', 'Returns to Second', 'Returns to Third', 'Extreme']

    # Ensure that 'status' values are within the expected range for labels
    if df['status'].max() >= len(status_labels):
        raise ValueError(f"Status values should be between 0 and {len(status_labels) - 1}")

    # Plotting the data
    plt.plot(df['timestamp'], df['status'], marker='o', linestyle='-')

    # Setting the y-ticks to the custom labels
    plt.yticks(ticks=range(len(status_labels)), labels=status_labels)

    # Adding titles and labels
    plt.xlabel('Timestamp')
    plt.ylabel('Status')
    plt.title('Cases per Timestamp')
    plt.xticks(rotation=45)  # Rotate x-axis labels for better readability

    # Format the x-axis as time
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))

    # Show the plot
    plt.tight_layout()
    plt.show()



def plot_cases_SIBA(data_timestamps, data_cases):
    # Convert the input data into a DataFrame
    data = {
        'timestamp': data_timestamps,
        'status': data_cases
    }

    df = pd.DataFrame(data)
    df['timestamp'] = pd.to_datetime(df['timestamp'], format='%H:%M:%S')

    # Plotting
    plt.figure(figsize=(10, 6))

    # Define the status labels for y-ticks
    status_labels = ['StopLoss', 'Returns to open (Target1)', 'Returns to first (Target2)', 'Returns to second (Target3)', 'ACE']

    # Ensure that 'status' values are within the expected range for labels
    if df['status'].max() >= len(status_labels):
        raise ValueError(f"Status values should be between 0 and {len(status_labels) - 1}")

    # Plotting the data
    plt.plot(df['timestamp'], df['status'], marker='o', linestyle='-')

    # Setting the y-ticks to the custom labels
    plt.yticks(ticks=range(len(status_labels)), labels=status_labels)

    # Adding titles and labels
    plt.xlabel('Timestamp')
    plt.ylabel('Status')
    plt.title('Cases per Timestamp')
    plt.xticks(rotation=45)  # Rotate x-axis labels for better readability

    # Format the x-axis as time
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))

    # Show the plot
    plt.tight_layout()
    plt.show()

"""PLOTS THE PREVIOUS GRAPH BUT ALSO SHOWS THE TARGET THAT IT WAS REACHED IN EACH CASE -- HELPFULL TO SEE EXTREME CASES"""
def plot_cases_with_targets(data_timestamps, data_cases, data_targets):
    # Convert the input data into a DataFrame
    data = {
        'timestamp': data_timestamps,
        'status': data_cases,
        'targets': data_targets
    }

    df = pd.DataFrame(data)
    df['timestamp'] = pd.to_datetime(df['timestamp'], format='%H:%M:%S')

    # Mapping statuses to labels
    status_labels = ['Returns to Open', 'Returns to First', 'Returns to Second', 'Returns to Third', 'Extreme']

    # Create a figure
    fig = plt.figure(figsize=(12, 8))

    # Create 3D axes
    ax = fig.add_subplot(111, projection='3d')

    # Convert status labels to numeric values for plotting
    df['status_numeric'] = df['status']

    # Ensure that 'status' values are within the expected range for labels
    if df['status'].max() >= len(status_labels):
        raise ValueError(f"Status values should be between 0 and {len(status_labels) - 1}")

    # Plotting the data
    ax.plot(df['timestamp'].map(mdates.date2num), df['status_numeric'], df['targets'], marker='o', linestyle='-')

    # Setting the labels
    ax.set_xlabel('Timestamp')
    ax.set_ylabel('Status')
    ax.set_zlabel('Targets')

    # Setting the y-ticks to the custom labels
    ax.set_yticks(range(len(status_labels)))
    ax.set_yticklabels(status_labels)

    # Format the x-axis as time
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
    ax.xaxis.set_major_locator(mdates.AutoDateLocator())

    # Rotate x-axis labels for better readability
    plt.xticks(rotation=45)

    # Show the plot
    plt.tight_layout()
    plt.show()

def identify_boxes(prices, threshold=0.05):
    boxes = []
    start_idx = 0
    baseline_price = prices[0]

    for i in range(1, len(prices)):
        percent_change = abs((prices[i] - baseline_price) / baseline_price)
        if percent_change > threshold:
            boxes.append((start_idx, i, baseline_price))
            start_idx = i
            baseline_price = prices[i]

    boxes.append((start_idx, len(prices), baseline_price))
    return boxes
def configurations_analysis(symbol, threshold, timeframe, past_hours):
    data = uiui.fetch_ohlcv(symbol, timeframe, hours=past_hours)
    high_prices = np.array([candle[2] for candle in data])
    low_prices = np.array([candle[3] for candle in data])

    # Create x-axis indices (each high and low of a candle is a unit apart)
    x = np.arange(len(data) * 2)

    # Combine high and low prices for plotting
    prices = np.empty(len(data) * 2)
    prices[::2] = high_prices
    prices[1::2] = low_prices

    # Create a smooth curve using UnivariateSpline with a larger smoothing factor
    spline = UnivariateSpline(x, prices, s=10)

    # Fine x-axis for smooth curve
    x_smooth = np.linspace(x.min(), x.max(), len(x) * 10)
    prices_smooth = spline(x_smooth)

    # Identify trading ranges (boxes)
    boxes = identify_boxes(prices_smooth, threshold=threshold)

    # Plotting the smoothed high and low prices
    plt.figure(figsize=(10, 6))
    plt.plot(x_smooth, prices_smooth, linestyle='-', color='blue', label='Smoothed High and Low Prices')

    # Plot the red boxes (zones) and print the number of candles in each box
    for start_idx, end_idx, baseline_price in boxes:
        num_candles = end_idx - start_idx
        print(f"Box from index {start_idx} to {end_idx} (total {num_candles} candles)")

        # Find highest and lowest prices within the box
        box_high = np.max(prices_smooth[start_idx:end_idx])
        box_low = np.min(prices_smooth[start_idx:end_idx])
        avg_price = np.mean(prices_smooth[start_idx:end_idx])

        # Plot upper and lower limit lines for the box duration
        plt.plot(x_smooth[start_idx:end_idx], np.full_like(x_smooth[start_idx:end_idx], box_high),
                 color='black', linestyle='-', linewidth=2)
        plt.plot(x_smooth[start_idx:end_idx], np.full_like(x_smooth[start_idx:end_idx], box_low),
                 color='black', linestyle='-', linewidth=2)

        # Plot horizontal line at the average price of the box
        plt.plot(x_smooth[start_idx:end_idx], np.full_like(x_smooth[start_idx:end_idx], avg_price),
                 color='black', linestyle='-', linewidth=2)

        # Calculate and display percentage distances from the average price
        percent_diff_high = ((box_high - avg_price) / avg_price) * 100
        percent_diff_low = ((box_low - avg_price) / avg_price) * 100

        plt.text(x_smooth[end_idx - 1], box_high, f'{percent_diff_high:.2f}%', color='black', fontsize=8)
        plt.text(x_smooth[end_idx - 1], box_low, f'{percent_diff_low:.2f}%', color='black', fontsize=8)

    # Other plot settings
    plt.title('Smoothed High and Low Prices with Trading Zones')
    plt.xlabel('Candle Index')
    plt.ylabel('Price')
    plt.legend()
    plt.grid(True)
    plt.tight_layout()

    # Show plot
    plt.show()
def configurations_analysis_apokliis(symbol, timeframe, past_hours):
    data = uiui.fetch_ohlcv(symbol, timeframe, hours=past_hours)

    high_prices = np.array([candle[2] for candle in data])
    low_prices = np.array([candle[3] for candle in data])

    # Create x-axis indices (each high and low of a candle is a unit apart)
    x = np.arange(len(data) * 2)

    # Combine high and low prices for plotting
    prices = np.empty(len(data) * 2)
    prices[::2] = high_prices
    prices[1::2] = low_prices

    # Create a smooth curve using UnivariateSpline with a larger smoothing factor
    spline = UnivariateSpline(x, prices, s=10)

    # Fine x-axis for smooth curve
    x_smooth = np.linspace(x.min(), x.max(), len(x) * 10)
    prices_smooth = spline(x_smooth)

    # Identify local maxima and minima in the smoothed prices
    local_maxima_indices = argrelextrema(prices_smooth, np.greater)[0]
    local_minima_indices = argrelextrema(prices_smooth, np.less)[0]

    # Calculate the overall average price
    average_price = np.mean(prices_smooth)

    # Plotting the smoothed high and low prices
    plt.figure(figsize=(10, 6))
    plt.plot(x_smooth, prices_smooth, linestyle='-', color='blue', label='Smoothed High and Low Prices')

    # Plotting local maxima and minima
    plt.scatter(x_smooth[local_maxima_indices], prices_smooth[local_maxima_indices], color='green', marker='^',
                label='Local Maxima')
    plt.scatter(x_smooth[local_minima_indices], prices_smooth[local_minima_indices], color='red', marker='v',
                label='Local Minima')

    # Plot the average price line
    plt.axhline(average_price, color='black', linestyle='--', label='Average Price')

    # Calculate and display percentage distances
    for idx in local_maxima_indices:
        percent_distance = ((prices_smooth[idx] - average_price) / average_price) * 100
        plt.text(x_smooth[idx], prices_smooth[idx], f'{percent_distance:.2f}%', color='green', fontsize=8)

    for idx in local_minima_indices:
        percent_distance = ((prices_smooth[idx] - average_price) / average_price) * 100
        plt.text(x_smooth[idx], prices_smooth[idx], f'{percent_distance:.2f}%', color='red', fontsize=8)

    # Other plot settings
    plt.title('Smoothed High and Low Prices with Local Extrema')
    plt.xlabel('Candle Index')
    plt.ylabel('Price')
    plt.legend()
    plt.grid(True)
    plt.tight_layout()

    # Show plot
    plt.show()



#
# configurations_analysis('BTC/USDT', 0.05, '1h',100)