import time

import pandas as pd
import sqlite3
import ast
from datetime import timedelta
import json
import numpy as np
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities as util
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
import ccxt

exchange = 'binance'
exchange_class = getattr(ccxt, exchange)
exchange = exchange_class({
        'enableRateLimit': True,
    })
service = util(exchange)

from datetime import datetime, timedelta


def get_last_close_price(df):
    """
    Get the close price of the last OHLCV in the DataFrame.

    Parameters:
    - df (pd.DataFrame): The DataFrame containing OHLCV data with 'close' column.

    Returns:
    - float: The close price of the last OHLCV.
    """
    if not df.empty:
        return df['close'].iloc[-1]
    else:
        raise ValueError("DataFrame is empty")





def add_two_hours(date_str, date_format='%Y-%m-%dT%H:%M:%SZ'):
    """
    Add two hours to a given date string.

    Parameters:
    - date_str (str): The input date string.
    - date_format (str): The format of the input date string.

    Returns:
    - str: The new date string with two hours added.
    """
    # Parse the date string into a datetime object
    date_dt = datetime.strptime(date_str, date_format)

    # Add two hours
    new_date_dt = date_dt + timedelta(hours=2)

    # Format the new datetime object back into a string
    return new_date_dt.strftime(date_format)





def to_serializable(value):
    """ Convert non-serializable values to a JSON-serializable format. """
    if isinstance(value, pd.DataFrame):
        return value.to_dict(orient='records')
    elif isinstance(value, pd.Series):
        return value.tolist()
    elif value is None:
        return 'nan'
    elif isinstance(value, (list, dict, int, float, str, bool)):
        return value
    else:
        return str(value)  # Fallback for other types

from datetime import timedelta


def fetch_and_store_data_for_day(coin, start_date, end_date, db_path):
    # Fetch the OHLCV data for the entire day
    timeframe = '1m'
    data_retrieved=False
    while not data_retrieved:
        try:
            df, _ = service.fetch_ohlcv(coin, timeframe, start_date, end_date)
            print(f"Data fetched {len(_)} candles")
            data_retrieved=True
        except Exception as e:
            print(f"found error + {e}")
            time.sleep(20)



    # Ensure the DataFrame index is datetime
    if not pd.api.types.is_datetime64_any_dtype(df.index):
        df.index = pd.to_datetime(df['timestamp'], unit='ms')
        df = df.drop(columns='timestamp')  # Drop the timestamp column if it's now the index

    # Split data into 60-minute intervals and calculate indicators
    interval_minutes = 60
    start_dt = df.index[0]
    end_dt = df.index[-1]
    interval_duration = timedelta(minutes=interval_minutes)

    print(f"Start DateTime: {start_dt}")
    print(f"End DateTime: {end_dt}")

    # Initialize dictionaries to store aggregated indicator values
    aggregated_indicators = {
        'retracement': [],
        'average_up': [],
        'average_down': [],
        'drift_rate': [],
        'annualized_volatility': [],
        'sma': [],
        'ema': [],
        'rsi': [],
        'macd': [],
        'fib_lvl':[],
        'par_sar': [],
        'adl': [],
        'obv': [],
        'atr': [],
        'roc': [],
        'cci': [],
        'adx': [],
        'wma': [],
        'ichimoku': [],
        'bb_bands': [],
        'chaikin_mf':[]
    }

    intervals_processed = 0

    while start_dt < end_dt:
        interval_end = start_dt + interval_duration
        if interval_end > end_dt:
            interval_end = end_dt

        interval_df = df[(df.index >= start_dt) & (df.index < interval_end)].copy()

        print(f"Processing Interval: {start_dt} to {interval_end}")
        print(f"Number of rows in this interval: {len(interval_df)}")

        if not interval_df.empty and len(interval_df) >= 2:
            indicators = uiui.calculate_indicators(interval_df)
            #print(indicators['BB Bands'], indicators['Chaikin Money Flow'], indicators['FIbLevels'])
            print("Indicators retrieved")

            #map with db columns
            for key, value in indicators.items():
                db_key = {
                    'retracement_indices': 'retracement',
                    'average_up': 'average_up',
                    'average_down': 'average_down',
                    'drift_rate': 'drift_rate',
                    'annualized_volatility': 'annualized_volatility',
                    'SMA': 'sma',
                    'EMA' : 'ema',
                    'rsi': 'rsi',
                    'MACD': 'macd',
                    'BB Bands': 'bb_bands',
                    'FIbLevels': 'fib_lvl',
                    'Parabolic Sar': 'par_sar',
                    'Accumulation/Distribution Line': 'adl',
                    'Chaikin Money Flow': 'chaikin_mf',
                    'On-Balance Volume': 'obv',
                    'Average True Range': 'atr',
                    'Rate of Change': 'roc',
                    'Commodity Channel Index': 'cci',
                    'Weighted Moving Average': 'wma',
                    'Ichimoku Cloud': 'ichimoku',
                    'ADX':'adx',
                    'BB Bands': 'bb_bands'
                }
                if db_key.get(key) in aggregated_indicators:
                    aggregated_indicators[db_key.get(key)].append(to_serializable(value))

            intervals_processed += 1

        start_dt = interval_end

    print(f"Total intervals processed: {intervals_processed}")
    annualized_volatility = uiui.calculate_volatility(df)
    extra_df, extra_list = service.fetch_ohlcv(coin, '5m', end_date, add_two_hours(end_date))
    close = get_last_close_price(df)

    highest_price = extra_df['high'].max()
    lowest_price = extra_df['low'].min()

    high = ((highest_price - close) / close) * 100
    low = ((lowest_price - close) / close) * 100
    after_2_hours = str([float(high),float(low)])
    start_price = df['open'].iloc[0]
    end_price = close
    #find highest lowest and calc diff



    # Convert lists to JSON-encoded strings
    aggregated_indicators_json = {k: json.dumps(v) for k, v in aggregated_indicators.items()}

    # Store in SQLite database

    print("Starting processing DB upload")
    if aggregated_indicators_json.get('chaikin_mf') is None or aggregated_indicators_json.get('bb_bands') is None or aggregated_indicators_json.get('fib_lvl') is None: print("fib, bb or chaikin failed again")
    #print(f"adx : {aggregated_indicators_json.get('adx')}, bb-bands: {aggregated_indicators_json.get('bb_bands')}")

    # Adjusted INSERT statement to match updated db_key mapping
    # Adjusted INSERT statement to match updated db_key mapping and table schema
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO data (
            coin, date, start_price, end_price, retracement, avg_up, avg_down, drift_rate, annualized_volatility, sma, ema, rsi, macd,
            fib_lvl, par_sar, adl, obv, atr, roc, cci, adx, wma, ichimoku, bb_bands, chaikin_mf, after_2_hours
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        coin,
        start_date,
        start_price,
        end_price,
        aggregated_indicators_json.get('retracement', '[]'),
        aggregated_indicators_json.get('average_up', '[]'),
        aggregated_indicators_json.get('average_down', '[]'),
        aggregated_indicators_json.get('drift_rate', 'nan'),
        annualized_volatility,
        aggregated_indicators_json.get('sma', '[]'),
        aggregated_indicators_json.get('ema', '[]'),
        aggregated_indicators_json.get('rsi', '[]'),
        aggregated_indicators_json.get('macd', '[]'),
        aggregated_indicators_json.get('fib_lvl', '[]'),
        aggregated_indicators_json.get('par_sar', '[]'),
        aggregated_indicators_json.get('adl', '[]'),
        aggregated_indicators_json.get('obv', '[]'),
        aggregated_indicators_json.get('atr', '[]'),
        aggregated_indicators_json.get('roc', '[]'),
        aggregated_indicators_json.get('cci', '[]'),
        aggregated_indicators_json.get('adx', '[]'),
        aggregated_indicators_json.get('wma', '[]'),
        aggregated_indicators_json.get('ichimoku', '[]'),
        aggregated_indicators_json.get('bb_bands', '[]'),
        aggregated_indicators_json.get('chaikin_mf', '[]'),
        after_2_hours
    ))
    conn.commit()
    conn.close()


    print("Finished")



def get_all_data_from_NNDB():
    db_path = 'C:/Users/james/Desktop/data_for_NN.db'
    conn = sqlite3.connect(db_path)

    query = "SELECT retracement, avg_up, avg_down, drift_rate, annualized_volatility, rsi, adl, obv, adx, chaikin_mf, after_2_hours FROM data "
    # cursor = conn.cursor()
    # rows = cursor.execute(query).fetchall()
    # #print(rows)
    df = pd.read_sql_query(query, conn)

    conn.close()



    # Prepare feature matrix X
    X = df[['retracement', 'avg_up', 'avg_down', 'drift_rate', 'annualized_volatility', 'rsi', 'adl', 'obv', 'adx', 'chaikin_mf']]
    y = df['after_2_hours']

    return X, y


# cryptocurrencies = ['BTC/USDT', 'ETH/USDT']#, 'AEVO/USDT', 'SOL/USDT', 'XRP/USDT', 'MYRO/USDT']
#
# # Define the date range
# start_date = '2023-01-01T00:00:00Z'
# end_date = '2024-08-01T00:00:00Z'
#
# # Define the database path
# db_path = 'C:/Users/james/Desktop/data_for_NN.db'
#
# # Loop over each cryptocurrency and process data
# for symbol in cryptocurrencies:
#     current_start_date = start_date
#     while current_start_date < end_date:
#         conn = sqlite3.connect(db_path)
#         cursor = conn.cursor()
#         next_day = (datetime.fromisoformat(current_start_date.replace('Z', '+00:00')) + timedelta(days=1)).isoformat().replace('+00:00', 'Z')
#         fetch_and_store_data_for_day(symbol, current_start_date, next_day, db_path)
#         current_start_date = next_day
#         time.sleep(5)  # Respect rate limits
#
# print("Data fetching and storing complete.")


