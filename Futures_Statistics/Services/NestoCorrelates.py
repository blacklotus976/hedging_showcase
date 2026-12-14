import time

import UiUiTheAnalyser as uiui
from scipy.stats import pearsonr
import pandas as pd
import numpy as np
import ccxt
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
from datetime import datetime
from datetime import timedelta

exchange = ccxt.binance()  # Replace 'binance' with your preferred exchange if necessary
util = utilities(exchange)


# Function to convert OHLCV list to DataFrame
def convert_to_dataframe_ohlcv(ohlcv_list):
    df = pd.DataFrame(ohlcv_list, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    return df


# Function to convert a list of high values to DataFrame with synthetic timestamps
def convert_to_dataframe(data_list):
    timestamps = pd.date_range(start='2024-05-05', periods=len(data_list), freq='D')
    df = pd.DataFrame({'timestamp': timestamps, 'high': data_list})
    return df


# Function to calculate the correlation
def calculate_correlation(data1, data2):
    merged_data = pd.merge(data1, data2, on='timestamp', suffixes=('_coin1', '_coin2'))
    correlation = merged_data[['high_coin1', 'high_coin2']].corr().iloc[0, 1]
    return correlation


def main():
    base = 'AEVO/USDT'
    binance_futures_coins = [
        "BTC", "ETH", "BCH", "XRP", "EOS", "LTC", "TRX", "ETC", "LINK", "XLM",
        "ADA", "XMR", "DASH", "ZEC", "XTZ", "BNB", "ATOM", "ONT", "IOTA", "BAT",
        "VET", "NEO", "QTUM", "IOST", "THETA", "ALGO", "ZIL", "KAVA", "DGB",
        "NANO", "OMG", "DOGE", "SXP", "VTHO", "CHZ", "BAND", "RLC", "MKR",
        "MANA", "AVA", "RVN", "HBAR", "STORJ", "COMP", "BAL", "LEND", "KNC",
        "YFI", "SRM", "ICX", "STMX", "CVC", "BUSD", "AAVE", "FIL", "RSR",
        "OCEAN", "SUSHI", "SAND", "UNI", "YFII", "JST", "CRV", "RUNE", "FET",
        "CTSI", "AUDIO", "AKRO", "PNT", "REN", "BTS", "CHR", "BZRX", "WAVES",
        "COCOS", "TOMO", "DIA", "EGLD", "SOL", "IDEX", "RIF", "TRB", "HNT",
        "STPT", "MDX", "GRT", "ALPHA", "LIT", "COTI", "KEEP", "AXS", "BOND",
        "MLN", "DEXE", "PHA", "UFT", "FOR", "SUPER", "CFX", "EPS", "AUTO",
        "TKO", "PUNDIX", "TLM", "PERP", "1INCH", "BAKE", "MIR", "BEL", "SKL",
        "GLM", "C98", "FLOW", "LINA", "QUICK", "MINA", "FARM", "MASK", "NU",
        "ATA", "GTC", "ERN", "KLAY", "ARPA", "MDT"
    ]



    aevo_retrace = []
    for i in range(1, 5):
        high, low = uiui.retracement_index_new(base, 24 * i, '1m')
        aevo_retrace.append(high)

    # Convert base coin data to DataFrame
    base_df = convert_to_dataframe(aevo_retrace)
    result = list()
    for coin in binance_futures_coins:
        coin=coin+'/USDT'
        print(f"Fetching retracement data for {base} and {coin}")  # Debug print

        coin_retrace = []
        for i in range(1, 30):
            high, low = uiui.retracement_index_new(coin, 24 * i, '1m')
            coin_retrace.append(high)

        # Convert comparison coin data to DataFrame
        coin_df = convert_to_dataframe(coin_retrace)

        # print(f"Data for {base}:\n", base_df.head())  # Debug print to check data
        # print(f"Data for {coin}:\n", coin_df.head())  # Debug print to check data

        # Calculate correlation
        correlation = calculate_correlation(base_df, coin_df)
        print(f"The retracement correlation between {base} and {coin} is: {correlation}")
        if correlation > 0.55: result.append([coin, correlation])

    print(result)


def main_correl(start_date='2024-09-01T00:00:00Z', base='BTC/USDT',end_date=None):
    #base = 'BTC/USDT'
    binance_futures_coins = [
        "AEVO", "ETH", "BCH", "XRP", "EOS", "LTC", "TRX", "ETC", "LINK", "XLM",
        "ADA", "XMR", "DASH", "ZEC", "XTZ", "BNB", "ATOM", "ONT", "IOTA", "BAT",
        "VET", "NEO", "QTUM", "IOST", "THETA", "ALGO", "ZIL", "KAVA", "DGB",
        "NANO", "OMG", "DOGE", "SXP", "VTHO", "CHZ", "BAND", "RLC", "MKR",
        "MANA", "AVA", "RVN", "HBAR", "STORJ", "COMP", "BAL", "LEND", "KNC",
        "YFI", "SRM", "ICX", "STMX", "CVC", "BUSD", "AAVE", "FIL", "RSR",
        "OCEAN", "SUSHI", "SAND", "UNI", "YFII", "JST", "CRV", "RUNE", "FET",
        "CTSI", "AUDIO", "AKRO", "PNT", "REN", "BTS", "CHR", "BZRX", "WAVES",
        "COCOS", "TOMO", "DIA", "EGLD", "SOL", "IDEX", "RIF", "TRB", "HNT",
        "STPT", "MDX", "GRT", "ALPHA", "LIT", "COTI", "KEEP", "AXS", "BOND",
        "MLN", "DEXE", "PHA", "UFT", "FOR", "SUPER", "CFX", "EPS", "AUTO",
        "TKO", "PUNDIX", "TLM", "PERP", "1INCH", "BAKE", "MIR", "BEL", "SKL",
        "GLM", "C98", "FLOW", "LINA", "QUICK", "MINA", "FARM", "MASK", "NU",
        "ATA", "GTC", "ERN", "KLAY", "ARPA", "MDT"
    ]

    # Initialize exchange and utility objects
    EXCHANGE = 'binance'
    exchange_class = getattr(ccxt, EXCHANGE)
    exchange = exchange_class({'enableRateLimit': True})
    util = utilities(exchange)

    # Handle end_date if not provided
    if end_date is None:
        end_date = datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%S')
        date_obj = datetime.strptime(end_date, '%Y-%m-%dT%H:%M:%S')
        end_date = date_obj.strftime('%Y-%m-%dT%H:%M') + ':00Z'

    # Fetch BTC data
    btc_df,_ = util.fetch_ohlcv(base, '1m', start_date, end_date)
    btc_df = btc_df['close']
    if btc_df is None:
        print("Failed to fetch BTC data.")
        return

    # Dictionary to store correlations
    correlations = {}

    # Fetch data for each coin and calculate correlation
    for coin in binance_futures_coins:
        coin = coin +'/USDT'
        try:
            coin_df ,_ = util.fetch_ohlcv(coin, '1m', start_date, end_date)
        except Exception as e:
            print(f"Failed to fetch data for {coin}, skipping it...")
            continue
        coin_df = coin_df['close']
        if coin_df is None:
            continue

        # Align BTC and coin data
        combined_df = pd.concat([btc_df, coin_df], axis=1)
        combined_df.columns = ['BTC_close', 'coin_close']
        combined_df.dropna(inplace=True)  # Remove rows with missing values

        # Calculate daily returns
        combined_df['BTC_return'] = combined_df['BTC_close'].pct_change()
        combined_df['coin_return'] = combined_df['coin_close'].pct_change()
        combined_df.dropna(inplace=True)  # Remove rows with missing values

        # Calculate correlation
        correlation = combined_df['BTC_return'].corr(combined_df['coin_return'])
        correlations[coin] = correlation
        print(f"{base}/{coin} correlation: {correlation:.4f}")

    # Print correlations in descending order
    sorted_correlations = sorted(correlations.items(), key=lambda x: x[1], reverse=True)
    for coin, corr in sorted_correlations:
        print(f"{coin}: {corr:.4f}")


def main1(SYMBOL):
    base = 'AEVO/USDT'

    aevo_retrace = []
    for i in range(1, 5):
        high, low = uiui.retracement_index_new(base, 24 * i, '1m')
        aevo_retrace.append(high)

    # Convert base coin data to DataFrame
    base_df = convert_to_dataframe(aevo_retrace)
    result = list()


    print(f"Fetching retracement data for {base} and {SYMBOL}")  # Debug print

    coin_retrace = []
    for i in range(1, 5):
           high, low = uiui.retracement_index_new(SYMBOL, 24 * i, '1m')
           coin_retrace.append(high)

        # Convert comparison coin data to DataFrame
    coin_df = convert_to_dataframe(coin_retrace)

        # print(f"Data for {base}:\n", base_df.head())  # Debug print to check data
        # print(f"Data for {coin}:\n", coin_df.head())  # Debug print to check data

        # Calculate correlation
    correlation = calculate_correlation(base_df, coin_df)
    print(f"The retracement correlation between {base} and {SYMBOL} is: {correlation}")
    if correlation > 0.55: result.append([SYMBOL, correlation])

    print(result)


# main1('1000BONKUSDC')


def printstart():
    print(f"starting side logs to ensure absence of errors (through user's manual checking)\n-----------------------------------------------------------------")

def printend():
    print(f"end of side logs)\n-----------------------------------------------------------------")
def printg(comment):
    print(f"|\t\t{comment}")
def fetch_and_process_statistics(df, interval_minutes, coin, timeframe, total_mins):
    """
    Processes the data for each sub-interval.

    Args:
        df (DataFrame): DataFrame containing the OHLCV data.
        interval_minutes (int): Duration of each sub-interval in minutes.
        coin (str): The trading pair symbol.
        timeframe (str): Timeframe used for fetching data.
        total_mins (int): Total number of minutes for percentage completion.

    Returns:
        List of dictionaries: Each dictionary contains statistics for a sub-interval.
    """
    printstart()

    # Ensure the DataFrame index is datetime
    if not pd.api.types.is_datetime64_any_dtype(df.index):
        printg("Index is not datetime, converting...")
        df.index = pd.to_datetime(df['timestamp'], unit='ms')
        df = df.drop(columns='timestamp')  # Drop the timestamp column if it's now the index

    # Print initial debug information
    # print(f"Initial DataFrame length: {len(df)}")
    # print(f"Start datetime: {df.index[0]}")
    # print(f"End datetime: {df.index[-1]}")

    stats_list = []
    start_dt = df.index[0]
    end_dt = df.index[-1]
    interval_duration = timedelta(minutes=interval_minutes)

    # Calculate total number of intervals
    total_intervals = (end_dt - start_dt) // interval_duration + 1
    #print(f"Total number of intervals: {total_intervals}")

    while start_dt < end_dt:
        interval_end = start_dt + interval_duration
        if interval_end > end_dt:
            interval_end = end_dt

        # Debug information for current interval
        printg(f"Processing interval from {start_dt} to {interval_end}")
        interval_df = df[(df.index >= start_dt) & (df.index < interval_end)].copy()

        # Debug information about interval_df
        # print(f"Interval DataFrame length: {len(interval_df)}")
        # print(f"Interval DataFrame columns: {interval_df.columns.tolist()}")
        # print(f"Interval DataFrame index range: {interval_df.index.min()} to {interval_df.index.max()}")

        sub_interval_len = len(interval_df)
        percentage_of_total = (sub_interval_len / len(df)) * 100
        percentage_of_interval = (interval_minutes / total_mins) * 100
        completion_percentage = ((start_dt - df.index[0]) / (end_dt - df.index[0])) * 100

        # Print debug information for each interval
        printg(f"Sub-interval len: {sub_interval_len}, {percentage_of_total:.2f}% of total data ({len(df)}), "
              f"interval minutes {interval_minutes} ({percentage_of_interval:.2f}% of total minutes)")
        printg(f"Completion {completion_percentage:.2f}%")

        if not interval_df.empty and len(interval_df) >= 2:
            interval_df['return'] = interval_df['close'].pct_change()

            #stats = uiui.statistics_dfloaded(interval_df)

            stats = {
                'average_volume': interval_df['volume'].mean(),
                'volatility': uiui.calculate_volatility(interval_df),
                'retracement_indices': uiui.calc_retracement_index(interval_df),
                'drift_rate': uiui.calculate_drift(interval_df),
                'average_up': uiui.calculate_average_up_down_dfloaded(interval_df)[0],
                'average_down': uiui.calculate_average_up_down_dfloaded(interval_df)[1],


                'Moving Averages': uiui.calculate_moving_averages(interval_df).iloc[-1].to_dict(),
                'rsi': uiui.calculate_rsi(interval_df),
                'MACD': uiui.calculate_macd(interval_df),
                'BB Bands': uiui.calculate_bollinger_bands(interval_df).iloc[-1].to_dict(),
                'FIbLevels': uiui.calculate_fibonacci_retracement(interval_df),
                'Parabolic Sar': uiui.calculate_parabolic_sar(interval_df).iloc[-1],
                'Accumulation/Distribution Line': uiui.calculate_adl(interval_df).iloc[-1],
                'Chaikin Money Flow':uiui.calculate_cmf(interval_df).iloc[-1],
                'On-Balance Volume':uiui.calculate_obv(interval_df).iloc[-1],
                'Average True Range': uiui.calculate_atr(interval_df).iloc[-1],
                'Rate of Change': uiui.calculate_roc(interval_df).iloc[-1],
                'Commodity Channel Index': uiui.calculate_cci(interval_df).iloc[-1],
                'MACD Hostpgram': uiui.calculate_macd_histogram(interval_df).iloc[-1],
                'Weighted Moving Average': uiui.calculate_wma(interval_df).iloc[-1],
                'Ichimoku Cloud': uiui.calculate_ichimoku(interval_df).iloc[-1].to_dict()

            }

            stats_list.append(stats)
        else:
            printg("Warning: Interval DataFrame is empty or has fewer than 2 rows.")

        start_dt = interval_end
        #print(f"Moving to next interval. Next start datetime: {start_dt}")

    printg(f"Length of returning data intervals: {len(stats_list)}")
    printend()
    return stats_list


def process_statistic(stat):
    """
    Convert a statistic to a numpy array, handling different data types and removing NaNs.

    Args:
        stat (any): The statistic value which could be a single value, list, or dictionary.

    Returns:
        np.ndarray: A numpy array of the processed statistic.
    """
    if isinstance(stat, (int, float)):
        return np.array([stat])
    elif isinstance(stat, (list, tuple, np.ndarray)):
        # Convert to numpy array and handle non-numeric types
        return np.array([item if isinstance(item, (int, float)) else np.nan for item in stat])
    elif isinstance(stat, dict):
        # Flatten dictionary values into a list
        flattened = [value for value in stat.values()]
        return np.array([item if isinstance(item, (int, float)) else np.nan for item in flattened])
    else:
        return np.array([])


def correlate_statistics(stats1, stats2):
    """
    Correlates the statistics of two lists of dictionaries.

    Args:
        stats1 (List of dicts): List of statistics for coin 1.
        stats2 (List of dicts): List of statistics for coin 2.

    Returns:
        dict: Dictionary of correlation results with messages.
    """
    correlation_results = {}

    if len(stats1) != len(stats2):
        raise ValueError("The number of statistics entries does not match for both coins.")

    # Extract the keys from the first dictionary in stats1
    keys = stats1[0].keys()

    for key in keys:
        values1 = [process_statistic(s[key]) for s in stats1]
        values2 = [process_statistic(s[key]) for s in stats2]

        # Concatenate lists into a single array per statistic
        values1 = np.concatenate(values1)
        values2 = np.concatenate(values2)

        # Remove NaNs
        valid_indices = ~np.isnan(values1) & ~np.isnan(values2)
        cleaned_values1 = values1[valid_indices]
        cleaned_values2 = values2[valid_indices]

        # Determine correlation result with messages
        if len(cleaned_values1) <= 1 or len(cleaned_values2) <= 1:
            correlation_results[key] = "Not enough data to calculate correlation"
        elif np.all(np.isnan(cleaned_values1)) or np.all(np.isnan(cleaned_values2)):
            correlation_results[key] = "All data points are NaN"
        else:
            try:
                correlation, _ = pearsonr(cleaned_values1, cleaned_values2)
                correlation_results[key] = f"Correlation: {correlation:.2f}"
            except Exception as e:
                correlation_results[key] = f"Error calculating correlation: {e}"

    return correlation_results



def fetch_and_compare_statistics(coin1, start1, end1, timeframe1, coin2, start2, end2, timeframe2, interval_minutes, total_mins):
    """
    Fetches and compares statistics for two coins over specified intervals.

    Args:
        coin1 (str): The first trading pair symbol.
        start1 (str): Start date for the first coin.
        end1 (str): End date for the first coin.
        timeframe1 (str): Timeframe for the first coin.
        coin2 (str): The second trading pair symbol.
        start2 (str): Start date for the second coin.
        end2 (str): End date for the second coin.
        timeframe2 (str): Timeframe for the second coin.
        interval_minutes (int): Duration of each sub-interval in minutes.

    Returns:
        dict: Dictionary with results and correlation.
    """
    start = time.time()
    print("started data collection")
    df1, _ = util.fetch_ohlcv(coin1, timeframe1, start1, end1)
    df2, _ = util.fetch_ohlcv(coin2, timeframe2, start2, end2)
    print(f"both datas successfully requested and retrieved after {time.time()-start} seconds, lens {len(df1)} and {len(df2)}")
    if len(df1) != len(df2):
        if len(df1)-len(df2) == 1:
            df1 = df1.drop(df1.index[-1])
        elif len(df2) - len(df1) == 1:
            df2 = df2.drop(df2.index[-1])
        else:
            raise ValueError("dataframes retrieved unequal, correction failed")

    if df1.empty or df2.empty:
        raise ValueError("Failed to fetch data for one or both coins.")
    if len(df1) != len(df2):
        raise ValueError("dataframes retrieved unequal, correction failed")

    print('starting analyzing different statistics on time intervals')
    start = time.time()
    stats1 = fetch_and_process_statistics(df1, interval_minutes, coin1, timeframe1, total_mins)
    stats2 = fetch_and_process_statistics(df2, interval_minutes, coin2, timeframe2, total_mins)
    print(f"process finished successfully after {time.time() - start} seconds, starting correlation analysis")
    start = time.time()
    correlation_results = correlate_statistics(stats1, stats2)

    results = {
        'coin1': {
            'info': {
                'coin': coin1,
                'time_interval': f"{start1} to {end1}",
                'timeframe': timeframe1
            },
            'results': stats1
        },
        'coin2': {
            'info': {
                'coin': coin2,
                'time_interval': f"{start2} to {end2}",
                'timeframe': timeframe2
            },
            'results': stats2
        },
        'correlation_results': correlation_results
    }
    print(f"Correl anal finished after {time.time() - start} seconds, data returned proceed to view")
    return results


def NestoHardCorrelates(coin1, coin2):
    results = fetch_and_compare_statistics(
        coin1='BTC/USDT', start1='2024-01-01T00:00:00Z', end1='2024-07-01T00:00:00Z', timeframe1='5m',
        coin2='ETH/USDT', start2='2024-01-01T00:00:00Z', end2='2024-07-01T00:00:00Z', timeframe2='5m',
        interval_minutes=120, total_mins=24*60*30*7
    )
    print("\nCorrelation Results:")
    for key, value in results['correlation_results'].items():
        print(f"Correlation between {key} of {coin1} and {coin2}: {value}")


def runMe():
    x = compile("NestoHardCorrelates('BTC', 'ETH')", 'runMe', 'exec')
    exec(x)


# runMe()
main_correl(start_date='2024-08-01T00:00:00Z', base='SOL/USDT', end_date=None)