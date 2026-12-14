from Futures_Statistics.secrets_config import SECRETS
import json
import time
import os
import warnings
from datetime import datetime

import mysql.connector
import pandas as pd
import ccxt
from tqdm import tqdm

from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Wrappers import  printc
util = utilities(ccxt.binance())
# Ensure the caches directory exists
os.makedirs('./Future_Statistics/Clients/caches', exist_ok=True)
os.makedirs('./Future_Statistics/Clients/caches/simex_caches', exist_ok=True)
general_folder = 'E:/special/stored_data'
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+

"""CONNECTION CONFIGURATION"""
# connection = mysql.connector.connect(
#     host=SECRETS["MYSQL_HOST_OLD"],
#     user=SECRETS["MYSQL_USER"],
#     password=SECRETS["MYSQL_PASSWORD"],
#     database="rkw"
# )
# cursor = connection.cursor()

db_config = {
   'host': SECRETS["MYSQL_HOST"],
   'user': SECRETS["MYSQL_USER"],
   'password': SECRETS["MYSQL_PASSWORD"],
   'database': "rkw",
   "connection_timeout": 2,
   'auth_plugin': "caching_sha2_password",
#    'use_pure': True
}

# db_config = {
#      'host': SECRETS["DO_MYSQL_HOST"],
#      'user': "doadmin",
#      'password': SECRETS["DO_MYSQL_PASSWORD"],
#      'database': "rkw",
#      "port": 25060,
#      "connection_timeout": 2,
#      'auth_plugin': "caching_sha2_password"
# }
def get_db_connection():
    return mysql.connector.connect(**db_config)
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+

#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+

#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+
# Ensure the caches directory exists
def cache_failed_insertion(type_id, insert_type, data):
    with open(f'./Futures_Statistics/Clients/caches/{type_id}_cache.txt', 'a') as f:
        f.write(json.dumps({'type': insert_type, 'data': data}) + '\n')
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+

#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+

#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+
#TODO : FIX THE DECORATORS SO THE MDFC COLELCTION WILL RUN ALWAYS SECURELY

# def check_for_duplicate_record(table, data):
#     """
#     Check if a record already exists in the specified table.
#
#     :param table: The name of the table to check.
#     :param data: A dictionary of column-value pairs to check for duplicates.
#     :return: True if a duplicate record exists, False otherwise.
#     """
#     query = f"SELECT COUNT(*) FROM {table} WHERE " + " AND ".join([f"{col} = %s" for col in data.keys()])
#     cursor.execute(query, tuple(data.values()))
#     result = cursor.fetchone()
#     return result[0] > 0
#
# def check_for_duplicates(table):
#     def decorator(func):
#         def wrapper(*args, **kwargs):
#             data = args[0] if args else kwargs
#             if not check_for_duplicate_record(table, data):
#                 return func(*args, **kwargs)
#             else:
#                 print(f"Duplicate record found in table {table}. Skipping insert.")
#         return wrapper
#     return decorator

def cache():
    def decorator(func):
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                print(f"Error: {e}")
                cache_failed_insertion(type_id=args[1], insert_type='ohlcv', data=args[2])
        return wrapper
    return decorator



def check_for_duplicate_ohlcv_record(table, timestamp, coin, connection=None, cursor=None):
    """
    Check if a record with the same timestamp and coin already exists in the specified table.

    :param table: The name of the table to check.
    :param timestamp: The timestamp of the record to check.
    :param coin: The coin of the record to check.
    :return: True if a duplicate record exists, False otherwise.
    """
    query = f"SELECT COUNT(*) FROM {table} WHERE timestamp = %s AND coin = %s"
    cursor.execute(query, (timestamp, coin))
    result = cursor.fetchone()
    return result[0] > 0

def check_for_duplicates_ohlcv(table):
    def decorator(func):
        def wrapper(*args, **kwargs):
            df = args[1]  # Assuming the second argument is the DataFrame
            for _, row in df.iterrows():
                if not check_for_duplicate_ohlcv_record(table, row['timestamp'], args[0]):
                    func(*args, **kwargs)
                else:
                    print(f"Duplicate record found for {row['timestamp']} and {args[0]}. Skipping insert.")
        return wrapper
    return decorator
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+

#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+

#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+
"""INSERT PARAMETERS INTO DATABASE FUNCTION"""
def insert_parameters_with_retry(simulation_id, type_id, params, retries=3, unique_key="fwkia"):
    for attempt in range(retries):
        try:
            connection = get_db_connection()
            cursor = connection.cursor()
            insert_param_query = """
                INSERT INTO simulationparametersindex (Id, typeId, Parameter, Value)
                VALUES (%s, %s, %s, %s)
            """
            for param, value in params.items():
                cursor.execute(insert_param_query, (simulation_id, type_id, param, str(value)))
            connection.commit()
            cursor.close()
            connection.close()
            return
        except mysql.connector.Error as err:
            print(f"Database error: {err}")
            time.sleep(1)  # Wait before retrying
    # If all retries fail, write to cache
    cache_failed_insertion(type_id=type_id, insert_type='parameters', data={
        'simulation_id': simulation_id,
        'type_id': type_id,
        'params': params,
        "uuid": unique_key
    })
def insert_parameters(simulation_id, type_id, params, connection=None, cursor=None):
    insert_param_query = """
        INSERT INTO simulationparametersindex (Id, typeId, Parameter, Value)
        VALUES (%s, %s, %s, %s)
    """
    for param, value in params.items():
        cursor.execute(insert_param_query, (simulation_id, type_id, param, str(value)))
    connection.commit()
def insert_results_with_retry(type_id, gross, net, trades, avg_profit_per_trade, win_rate, average_duration, retries=3, unique_key="fwkia"):
    for attempt in range(retries):
        try:
            connection = get_db_connection()
            cursor = connection.cursor()
            insert_simulation_query = """
                INSERT INTO simulations (typeId, gross, nett, trades, avgprofitPerTrade, winRate, avgDuration)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(insert_simulation_query, (
                type_id, gross, net, trades, avg_profit_per_trade, win_rate, average_duration
            ))
            connection.commit()
            simulation_id = cursor.lastrowid
            cursor.close()
            connection.close()
            return simulation_id
        except mysql.connector.Error as err:
            print(f"Database error: {err}")
            time.sleep(1)  # Wait before retrying
    # If all retries fail, write to cache
    cache_failed_insertion(type_id=type_id, insert_type='results', data = {
        'type_id': type_id,
        'gross': gross,
        'net': net,
        'trades': trades,
        'avg_profit_per_trade': avg_profit_per_trade,
        'win_rate': win_rate,
        'average_duration': average_duration,
        "uuid": unique_key
    })
    return None
#@check_for_duplicates("simulations")
def insert_results(type_id, gross, net, trades, avg_profit_per_trade, win_rate, average_duration, connection=None, cursor=None):

    insert_simulation_query = """
        INSERT INTO simulations ( typeId, gross, nett, trades, avgprofitPerTrade, winRate, avgDuration)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """
    cursor.execute(insert_simulation_query, (
        type_id, gross, net, trades, avg_profit_per_trade, win_rate, average_duration
    ))
    connection.commit()
    #returns latest inserted id
    return cursor.lastrowid
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+

#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+

#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+
def get_ohlcv_data(coin, start_date=None, end_date=None, get_from_foldr=True):
    if not isinstance(start_date, str):
        start_date = str(start_date)
    if not isinstance(end_date, str):
        end_date = str(end_date)
    if 'T' in start_date:
        start_date = start_date.replace('T', ' ')
        start_date = start_date.replace('Z', '')
    if 'T' in end_date:
        end_date = end_date.replace('T', ' ')
        end_date = end_date.replace('Z', '')
    if not get_from_foldr:
        try:
            connection = get_db_connection()
            cursor = connection.cursor()
            if start_date is None or end_date is None:
                query = f"""
                        SELECT * FROM ohlcv_data WHERE coin = '{coin}'
                        ORDER BY timestamp ASC
                    """
            else:
                query = f"""
                    SELECT * FROM ohlcv_data
                    WHERE timestamp >= '{start_date}' AND timestamp <= '{end_date}' AND coin = '{coin}'
                    ORDER BY timestamp ASC
                """

            cursor.execute(query)
            data = cursor.fetchall()
            pbar = tqdm(total=len(data), desc="Fetching OHLCV data from database")
            df = pd.DataFrame(data, columns=['timestamp', 'coin', 'open', 'high', 'low', 'close', 'volume'])
            pbar.update(len(data))

            # Convert the 'timestamp' column to datetime objects
            df['timestamp'] = pd.to_datetime(df['timestamp'])

            # Convert the datetime objects to Unix timestamps in milliseconds
            df['timestamp'] = df['timestamp'].astype('int64') // 10 ** 6

            return df
        except Exception as e:
            printc(f'{e}', color='red')
            if get_from_foldr:
                try:
                    printc(f"Requesting from csv: {coin}", color='yellow')
                    data = pd.read_csv(f'{general_folder}/{coin.replace('/','_')}_ohlcv.csv')
                    df = pd.DataFrame(data, columns=['timestamp', 'coin', 'open', 'high', 'low', 'close', 'volume'])
                    df = df[(df['timestamp'] >= start_date) & (df['timestamp'] <= end_date)]
                    printc(f'in csv only {len(df)} rows where retrieved for this range. please check if that is correct', color='yellow')
                    df = df[~df.apply(lambda row: any(row == df.columns), axis=1)]
                    df.sort_values(by='timestamp', ascending=True)
                    return df
                except Exception as e:
                    printc(f'Error occurred while trying to fetch from csv{e}, going to try fetching them online', color='red')

            data, _ = util.fetch_ohlcv(symbol=coin, timeframe='1m', start_date=start_date.replace(' ', 'T') + 'Z', end_date=end_date.replace(' ', 'T') + 'Z')
            df = pd.DataFrame(data, columns=['timestamp', 'coin', 'open', 'high', 'low', 'close', 'volume'])
            df['timestamp'] = pd.to_datetime(df['timestamp']).dt.strftime('%Y-%m-%d %H:%M:%S')
            # Convert the 'timestamp' column to datetime objects
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            # Convert the datetime objects to Unix timestamps in milliseconds
            df['timestamp'] = df['timestamp'].astype('int64') // 10 ** 6
            path = f'{general_folder}/{coin.split('/')[0]}_USDT_ohlcv.csv'
            df = uiui.reverse_timestamp_conversion(df)
            df.to_csv(path, index=True, mode='a')
            return df
    else:
        if get_from_foldr:
            try:
                printc(f"Requesting from csv: {coin}", color='yellow')
                data = pd.read_csv(
                    f'{general_folder}/{coin.replace('/', '_')}_ohlcv.csv')
                df = pd.DataFrame(data, columns=['timestamp', 'coin', 'open', 'high', 'low', 'close', 'volume'])
                df = df[(df['timestamp'] >= start_date) & (df['timestamp'] <= end_date)]
                printc(f'in csv only {len(df)} rows where retrieved for this range. please check if that is correct',
                       color='yellow')
                df = df[~df.apply(lambda row: any(row == df.columns), axis=1)]
                df.sort_values(by='timestamp', ascending=True)
                return df
            except Exception as e:
                printc(f'Error occurred while trying to fetch from csv{e}, going to try fetching them online',
                       color='red')



def load_csv_with_timestamp(path, timestamp_col='timestamp'):
    """
    Load CSV and ensure timestamp_col exists as a datetime column,
    whether timestamp is saved as index or column.
    """
    try:
        df = pd.read_csv(path, index_col=0, parse_dates=True)
        if timestamp_col not in df.columns:
            df = df.reset_index()
    except Exception:
        df = pd.read_csv(path, parse_dates=[timestamp_col])
    df[timestamp_col] = pd.to_datetime(df[timestamp_col])
    return df


def get_coin_data_advanced(coin, start_date, end_date, aggregate_timeframe='1h', aggregate_from_back=False):
    if 'h' not in aggregate_timeframe and 'min' not in aggregate_timeframe:
        raise ValueError("aggregate_timeframe must be in format like '1h', '2h', '4h' or '30min'")
    if 'h' in aggregate_timeframe:
        request_timeframe = '1h'
    elif 'min' in aggregate_timeframe:
        request_timeframe = '1min'
    # 1. Load OHLCV data (assumed already hourly or resampled accordingly)
    df = get_ohlcv_data(coin, start_date, end_date, get_from_foldr=True)
    # print(f'Ohlcv formation: \n{df.head()}\n{df.tail()}')

    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df = df.set_index('timestamp').sort_index()


    # Aggregate OHLCV to 1H if needed (assuming input is 1min or other)
    df_agg = df.resample('1min').agg({
        'open': 'first',
        'high': 'max',
        'low': 'min',
        'close': 'last',
        'volume': 'sum'
    }).dropna(subset=['open'])

    df_agg = df_agg.reset_index()


    start = df_agg['timestamp'].iloc[0]
    end = df_agg['timestamp'].iloc[-1]

    # 2. Load and merge aggregated trades data
    trades_path = f'{general_folder}/Aggregated_Trades/{coin.replace("/", "")}_agg_timeframe_1min.csv'
    trades_data = load_csv_with_timestamp(trades_path)
    trades_data = trades_data.sort_values('timestamp')
    trades_data = trades_data[(trades_data['timestamp'] >= start) & (trades_data['timestamp'] <= end)]

    # Merge on timestamp
    df_agg.drop(columns=['open', 'high', 'low', 'close'], inplace=True, errors='ignore')
    df_agg = df_agg.merge(trades_data, on='timestamp', how='left', suffixes=('', '_trade'))
    df_agg['volume'] = df_agg['total_volume'].astype(float)
    df_agg.drop(columns=['total_volume',], inplace=True, errors='ignore')

    # print(f'Faze 1 (trades merged): \n{df_agg.head()}\n{df_agg.tail()}')


    # 3. Load and merge orderbook depth data
    obd_path = f'{general_folder}/Aggregated_OrderBookDepths/{coin.replace("/", "")}_obd_timeframe_1min.csv'
    orderbook_data = load_csv_with_timestamp(obd_path)
    orderbook_data = orderbook_data.sort_values('timestamp')
    orderbook_data = orderbook_data[(orderbook_data['timestamp'] >= start) & (orderbook_data['timestamp'] <= end)]

    orderbook_data = orderbook_data.set_index('timestamp')
    df_agg = df_agg.set_index('timestamp')

    df_agg = df_agg.merge(orderbook_data, left_index=True, right_index=True, how='left', suffixes=('', '_obd'))
    # df_agg = df_agg.reset_index().merge(orderbook_data.reset_index(), on='timestamp', how='left').set_index('timestamp')
    # print(f'Faze 2 (orderbook depth merged): \n{df_agg.head()}\n{df_agg.tail()}')


    # 4. Load and merge premium indices data
    premi_path = f'{general_folder}/Aggregated_PremiumIndices/{coin.replace("/", "")}_premi_timeframe_1min.csv'
    premium_indices_data = load_csv_with_timestamp(premi_path)
    premium_indices_data = premium_indices_data.sort_values('timestamp')
    premium_indices_data = premium_indices_data[(premium_indices_data['timestamp'] >= start) & (premium_indices_data['timestamp'] <= end)]

    # Rename premium OHLC columns to avoid collision
    premium_indices_data = premium_indices_data.rename(columns={
        'open': 'open_premium',
        'high': 'high_premium',
        'low': 'low_premium',
        'close': 'close_premium'
    })
    premium_indices_data = premium_indices_data.set_index('timestamp')
    df_agg = df_agg.merge(
        premium_indices_data.drop(
            columns=['volume', 'quote_volume', 'count', 'taker_buy_volume', 'taker_buy_quote_volume']),
        left_index=True, right_index=True, how='left', suffixes=('', '_premi')
    )

    # Scale premium prices by 100 (as per your original code)
    for col in ['open_premium', 'high_premium', 'low_premium', 'close_premium']:
        if col in df_agg.columns:
            df_agg[col] = df_agg[col].astype(float) * 100


    # 5. Load and merge special kline features (1m)
    kf_path = f'{general_folder}/ExtraFeatures/{coin.replace("/", "")}_klines_features_1m.csv'
    kf_data = load_csv_with_timestamp(kf_path)

    kf_data = kf_data.sort_values('timestamp')
    kf_data = kf_data[(kf_data['timestamp'] >= start) & (kf_data['timestamp'] <= end)]

    df_agg = df_agg.merge(
        kf_data.set_index('timestamp'),
        left_index=True,
        right_index=True,
        how='left',
        suffixes=('', '_kf')
    )

    # 6. Load and merge funding (8h)
    funding_path = f'{general_folder}/ExtraFeatures/{coin.replace("/", "")}_funding_8h.csv'
    fund_data = load_csv_with_timestamp(funding_path, timestamp_col='fundingTime')

    # fundingTime → timestamp
    fund_data = fund_data.rename(columns={'fundingTime': 'timestamp'})
    fund_data = fund_data.sort_values('timestamp')

    df_agg = df_agg.merge(
        fund_data.set_index('timestamp')[['fundingRate', 'markPrice']],
        left_index=True, right_index=True, how='left'
    )

    # forward fill because 8h → 480 x 1-min rows
    df_agg[['fundingRate', 'markPrice']] = df_agg[['fundingRate', 'markPrice']].ffill()

    # print(f'Faze 3 (premium indices merged): \n{df_agg.head()}\n{df_agg.tail()}')
    # rename the buy /sell volume to long short volume
    if 'buy_volume' in df_agg.columns and 'sell_volume' in df_agg.columns:
        df_agg.rename(columns={'buy_volume': 'long_volume', 'sell_volume': 'short_volume'}, inplace=True)
    # rename the buy/sell count to long./short
    if 'buy_count' in df_agg.columns and 'sell_count' in df_agg.columns:
        df_agg.rename(columns={'buy_count': 'long_count', 'sell_count': 'short_count'}, inplace=True)
    return aggregate_df_agg(df_agg, aggregate_timeframe, aggregate_from_back)


def aggregate_df_agg(df_agg, aggregate_timeframe='1h', aggregate_from_back=False,additional_aggs=None):
    """
    Resample and aggregate df_agg to the specified timeframe.

    Parameters:
    - df_agg: DataFrame indexed by 'timestamp' with columns:
        volume, trade_count, buy_volume, sell_volume, buy_count, sell_count,
        trade_imbalance, vwap, open, high, low, close,
        depth_mean_-5p ... depth_mean_5p, depth_imbalance,
        open_premium, high_premium, low_premium, close_premium
    - aggregate_timeframe: pandas offset alias string, e.g. '1H', '2H', '4H'
    - aggregate_from_back: bool, if True, aggregation windows align from the end

    Returns:
    - aggregated DataFrame resampled to aggregate_timeframe
    """
    df_agg = df_agg.copy()
    # --- Ensure datetime index ---
    if not isinstance(df_agg.index, pd.DatetimeIndex):
        if 'timestamp' in df_agg.columns:
            df_agg['timestamp'] = pd.to_datetime(df_agg['timestamp'])
            df_agg = df_agg.set_index('timestamp')
        else:
            raise ValueError("DataFrame must have a 'timestamp' column or a DatetimeIndex")



    # Define columns by type
    ohlc_cols = ['open', 'high', 'low', 'close']
    volume_cols = ['volume', 'trade_count', 'buy_volume', 'sell_volume', 'buy_count', 'sell_count']
    premium_cols = ['open_premium', 'high_premium', 'low_premium', 'close_premium']

    # Identify depth columns dynamically (those starting with 'depth_mean_' and 'depth_imbalance')
    depth_mean_cols = [col for col in df_agg.columns if col.startswith('depth_mean_')]
    depth_imbalance_col = 'depth_imbalance' if 'depth_imbalance' in df_agg.columns else None

    # Base aggregation dict
    agg_dict = {}

    # OHLC: open=first, high=max, low=min, close=last
    agg_dict.update({col: agg for col, agg in zip(ohlc_cols, ['first', 'max', 'min', 'last'])})

    # Volume and counts: sum
    for col in volume_cols:
        if col in df_agg.columns:
            agg_dict[col] = 'sum'

    # Premium OHLC: same as normal OHLC
    for col in premium_cols:
        if col in df_agg.columns:
            agg_dict[col] = 'mean'  # or 'first' if you prefer, mean smooths it

    # Depth mean columns: aggregate by mean (average liquidity in interval)
    for col in depth_mean_cols:
        agg_dict[col] = 'mean'

    if additional_aggs:
        if not isinstance(additional_aggs, dict):
            raise TypeError("additional_aggs must be a dictionary if provided")
        # Override or add to agg_dict with additional_aggs
        agg_dict.update(additional_aggs)
    # Depth imbalance: weighted average by sum of depth means (approximate)
    # We'll compute this after aggregation

    # trade_imbalance: recompute after aggregation from volumes
    # vwap: compute weighted average after aggregation

    # --- Custom aggregation rules for NEW FEATURES ---
    custom_aggs = {
        # kline_features
        'cvd': 'last',  # cumulative → take final value
        'net_volume': 'sum',  # additive
        'aggression_ratio': 'mean',  # average ratio
        'log_ret': 'sum',  # log returns are additive
        'hl_range': 'mean',
        'vol_logret_1h': 'mean',

        # funding
        'fundingRate': 'last',
        'markPrice': 'last',
    }

    # Insert into agg_dict only if columns present
    for col, rule in custom_aggs.items():
        if col in df_agg.columns:
            agg_dict[col] = rule


    # For any other columns, aggregate by mean
    other_cols = [col for col in df_agg.columns if col not in agg_dict and col != 'timestamp']
    for col in other_cols:
        agg_dict[col] = 'mean'

    # Perform resampling with origin control
    origin = 'end' if aggregate_from_back else 'start'
    df_resampled = df_agg.resample(aggregate_timeframe, origin=origin).agg(agg_dict)

    # Recompute trade imbalance
    if all(x in df_resampled.columns for x in ['buy_volume', 'sell_volume']):
        df_resampled['trade_imbalance'] = (
            df_resampled['buy_volume'] - df_resampled['sell_volume']
        ) / (df_resampled['volume'] + 1e-9)

    # Recompute depth imbalance as weighted average by sum of depth means
    if depth_imbalance_col and depth_mean_cols:
        # Sum of all depth means per row
        total_depth = df_resampled[depth_mean_cols].sum(axis=1) + 1e-9  # avoid div zero
        # Weighted sum of depth imbalance
        # Since depth_imbalance is a ratio, weighted average by total depth is appropriate
        # But pandas agg can't do this directly, so we approximate by mean here
        # For more accuracy, you would need raw data or weighted aggregation
        df_resampled[depth_imbalance_col] = df_resampled[depth_imbalance_col]  # keep as mean from agg

    # Recompute VWAP as volume-weighted average of VWAPs
    if 'vwap' in df_resampled.columns and 'volume' in df_resampled.columns:
        # Multiply vwap by volume per interval, sum over intervals, divide by total volume
        # Since we resampled, this is a weighted average of vwap values
        # But pandas agg applies lambda per group, here we do after aggregation:
        weighted_vwap = (df_resampled['vwap'] * df_resampled['volume']).sum()
        total_volume = df_resampled['volume'].sum()
        df_resampled['vwap'] = weighted_vwap / total_volume if total_volume > 0 else 0

    #rename the buy /sell volume to long short volume
    if 'buy_volume' in df_resampled.columns and 'sell_volume' in df_resampled.columns:
        df_resampled.rename(columns={'buy_volume': 'long_volume', 'sell_volume': 'short_volume'}, inplace=True)
    #rename the buy/sell count to long./short
    if 'buy_count' in df_resampled.columns and 'sell_count' in df_resampled.columns:
        df_resampled.rename(columns={'buy_count': 'long_count', 'sell_count': 'short_count'}, inplace=True)
    return df_resampled.reset_index()



#full ohlcv test
# start_date = '2025-01-01 00:00:00'
# end_date = '2025-02-10 00:00:00 '
# df = get_coin_data_advanced("ETH/USDT", start_date=start_date, end_date=end_date, aggregate_timeframe='1min')
# print(df.tail(20))
# df1 = aggregate_df_agg(df, aggregate_timeframe='3min', aggregate_from_back=False)
# print(df1.tail(20))
# df2 = aggregate_df_agg(df, aggregate_timeframe='3min', aggregate_from_back=True)
# print(df2.tail(20))

def get_ohlcv_data_extra_specialized_giorgoul_ask_me_what_it_does_i_cant_come_up_with_a_name(coin, start_date=None, end_date=None, start_hour=8, end_hour=20):
    connection = get_db_connection()
    cursor = connection.cursor()
    if start_date is None or end_date is None:
        query = f"""
                SELECT * FROM ohlcv_data WHERE coin = '{coin}'
                ORDER BY timestamp ASC
            """
    else:
        query = f"""
            SELECT * FROM ohlcv_data
            WHERE timestamp >= '{start_date}' AND timestamp <= '{end_date}' AND coin = '{coin}'
            ORDER BY timestamp ASC
        """
    cursor.execute(query)
    data = cursor.fetchall()
    df = pd.DataFrame(data, columns=['timestamp', 'coin', 'open', 'high', 'low', 'close', 'volume'])

    # Convert the 'timestamp' column to datetime objects
    df['timestamp'] = pd.to_datetime(df['timestamp'])

    # Filter the DataFrame for the specified hours
    if start_hour < end_hour:
        df = df[(df['timestamp'].dt.hour >= start_hour) & (df['timestamp'].dt.hour < end_hour)]
    else:
        df = df[(df['timestamp'].dt.hour >= start_hour) | (df['timestamp'].dt.hour < end_hour)]

    # Split the DataFrame into sessions
    df_list = []
    current_session = []
    for i in range(len(df)):
        if i > 0 and df['timestamp'].iloc[i].date() != df['timestamp'].iloc[i-1].date():
            if current_session:
                df_list.append(pd.DataFrame(current_session, columns=df.columns))
                current_session = []
        current_session.append(df.iloc[i])
    if current_session:
        df_list.append(pd.DataFrame(current_session, columns=df.columns))

    # Convert the datetime objects to Unix timestamps in milliseconds
    for df_day in df_list:
        df_day['timestamp'] = df_day['timestamp'].astype('int64') // 10 ** 6

    return df_list
# @check_for_duplicates_ohlcv("ohlcv_data")
def insert_ohlcv_data(coin, data, connection=None, cursor=None, batch_size=500):
    if connection is None:
        connection = get_db_connection()
        cursor = connection.cursor()

    df = pd.DataFrame(data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp']).dt.strftime('%Y-%m-%d %H:%M:%S')

    insert_query = """
        INSERT INTO ohlcv_data (coin, timestamp, o, h, l, c, v)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """

    data_to_insert = [
        (coin, str(row['timestamp']), row['open'], row['high'], row['low'], row['close'], row['volume'])
        for _, row in df.iterrows()
    ]


    for i in tqdm(range(0, len(data_to_insert), batch_size), desc="Inserting OHLCV data"):
        batch = data_to_insert[i:i + batch_size]
        cursor.executemany(insert_query, batch)
        connection.commit()
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+

#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+

#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+
def initialize_simex(type_id, alg_type_id, description=None, connection=None, cursor=None):
    if not (type_id == 'simulation' or type_id == 'execution'):
        raise ValueError("Error: /Futures_Statistics/Clients/MDFC/initialize_simexSimEx :: TypeId must be 'simulation' or 'execution'...")
    if connection is None:
        connection = get_db_connection()
        cursor = connection.cursor()
    else:
        if cursor is None: cursor = connection.cursor()
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    query = f"""INSERT INTO simex (type_id, alg_type_id, started_at, status, description)
        VALUES ('{type_id}', '{alg_type_id}', '{timestamp}', 'running', '{description}');
        """
    cursor.execute(query)
    connection.commit()
    # returns latest inserted id
    return cursor.lastrowid
def finalize_simex(simex_id, nett, gross, total_trades, avg_duration, avg_pnl_per_trade, win_rate, description=None, connection=None, cursor=None):
    if connection is None:
        connection = get_db_connection()
        cursor = connection.cursor()
    else:
        if cursor is None: cursor = connection.cursor()
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    if description is None:
        query = f"""
            UPDATE simex
            SET status = 'completed',
                nett = {nett},                
                avg_duration = {avg_duration}, 
                avg_pnl_per_trade = {avg_pnl_per_trade},
                win_rate = {win_rate}, 
                gross = {gross},
                trades = {total_trades},
                ended_at = {timestamp}
            WHERE id = {simex_id};"""
    else:
        query = f"""
            UPDATE simex
            SET status = 'completed',
                nett = {nett},                
                avg_duration = {avg_duration}, 
                avg_pnl_per_trade = {avg_pnl_per_trade},
                win_rate = {win_rate}, 
                gross = {gross},
                trades = {total_trades} ,
                description = {description}
            WHERE id = {simex_id};"""

    cursor.execute(query)
    connection.commit()
def insert_simex_trade(simex_id, pnl_without_fee, fee_applied, trade_type='normal', connection=None, cursor=None):
    if trade_type!='normal' :
        if trade_type!='hedge' :
            raise ValueError("Error: /Futures_Statistics/Clients/MDFC/insert_simex_trade :: Trade type must be 'normal' or 'hedge'...")
    if connection is None:
        connection = get_db_connection()
        cursor = connection.cursor()
    else:
        if cursor is None: cursor = connection.cursor()

    query = f"""
        INSERT INTO trades_simex (simex_id, trade_type, pnl_without_fee, fee_applied)
        VALUES ({simex_id}, '{trade_type}', {pnl_without_fee}, {fee_applied});
    """
    cursor.execute(query)
    connection.commit()
    return cursor.lastrowid
def insert_simex_trade_parameters(simex_trade_id, parameters, connection=None, cursor=None):
    if connection is None:
        connection = get_db_connection()
        cursor = connection.cursor()
    else:
        if cursor is None: cursor = connection.cursor()

    query = f"""
        INSERT INTO simex_trade_parameters (trade_id, param_name, param_value)
        VALUES (%s, %s, %s);
    """
    for param, value in parameters.items():
        cursor.execute(query, (simex_trade_id, param, str(value)))
    connection.commit()
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+

#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+

#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+
"""
   pass unique_key (uuid) for safety in caching...
   type_id must have simex_caches/ in front of it to be able to be used in the cache_failed_insertion function
   above rule is in Kraft from 28.11.24 -> if anything is updated in the caches directory or cache system in general please update the function accordingly
   it is used to determine the cache file name
"""
def initialize_simex_with_retry(type_id, alg_type_id, cache_path, description=None, retries=3, unique_key=None):
    if 'simex_caches/' not in cache_path:
        raise ValueError("Error: /Futures_Statistics/Clients/MDFC/initialize_simex_with_retry :: cache_path must have 'simex_caches/' in front of it... from 28.11.24, if anyhting has changed in how caches work pelase update the function...")
    if unique_key is None: print("Warning: /Futures_Statistics/Clients/MDFC/initialize_simex_with_retry :: Unique key not provided, possible trouble in according cache.txt...")
    for attempt in range(retries):
        try:
            connection = get_db_connection()
            cursor = connection.cursor()
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            query = f"""INSERT INTO simex (type_id, alg_type_id, started_at, status, description)
                        VALUES ('{type_id}', '{alg_type_id}', '{timestamp}', 'running', '{description}');
                    """
            cursor.execute(query)
            connection.commit()
            simex_id = cursor.lastrowid
            cursor.close()
            connection.close()
            return simex_id
        except mysql.connector.Error as err:
            print(f"Database error: {err}")
            time.sleep(1)  # Wait before retrying
    # If all retries fail, write to cache
    cache_failed_insertion(type_id=cache_path, insert_type='initialize_simex', data={
        'alg_type_id': alg_type_id,
        'description': description,
        'unique_key': unique_key
    })
    return None
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+

#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+

#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+
"""

"""
def finalize_simex_with_retry(simex_id, nett, gross, total_trades, avg_duration, avg_pnl_per_trade, win_rate, description=None, retries=3, unique_key=None):
    for attempt in range(retries):
        try:
            connection = get_db_connection()
            cursor = connection.cursor()
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            if description is None:
                query = f"""
                    UPDATE simex
                    SET status = 'completed',
                        nett = {nett},
                        avg_duration = {avg_duration},
                        avg_pnl_per_trade = {avg_pnl_per_trade},
                        win_rate = {win_rate},
                        gross = {gross},
                        trades = {total_trades},
                        ended_at = '{timestamp}'
                    WHERE id = {simex_id};"""
            else:
                query = f"""
                    UPDATE simex
                    SET status = 'completed',
                        nett = {nett},
                        avg_duration = {avg_duration},
                        avg_pnl_per_trade = {avg_pnl_per_trade},
                        win_rate = {win_rate},
                        gross = {gross},
                        trades = {total_trades},
                        description = '{description}',
                        ended_at = '{timestamp}'
                    WHERE id = {simex_id};"""
            cursor.execute(query)
            connection.commit()
            cursor.close()
            connection.close()
            return
        except mysql.connector.Error as err:
            # print(f"Database error: {err}")
            time.sleep(1)  # Wait before retrying
    # If all retries fail, write to cache
    cache_failed_insertion(type_id=simex_id, insert_type='finalize_simex', data={
        'nett': nett,
        'gross': gross,
        'total_trades': total_trades,
        'avg_duration': avg_duration,
        'avg_pnl_per_trade': avg_pnl_per_trade,
        'win_rate': win_rate,
        'description': description,
        'simex_unique_key': unique_key,
    })
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+

#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+

#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+
"""
    pass simex_id (possible already uuid) AND an uuid in case the upload fails...
    in caching save both simex_unique key and trade_unique (if the code is forced to cache)
"""
def insert_simex_trade_with_retry(simex_id, pnl_without_fee, fee_applied, algorithm, trade_type='normal', retries=3, simex_unique_key=None, trade_uniqie_key=None):
    for attempt in range(retries):
        try:
            connection = get_db_connection()
            cursor = connection.cursor()
            query = f"""
                INSERT INTO trades_simex (simex_id, trade_type, pnl_without_fee, fee_applied)
                VALUES ({simex_id}, '{trade_type}', {pnl_without_fee}, {fee_applied});
            """
            cursor.execute(query)
            connection.commit()
            trade_id = cursor.lastrowid
            cursor.close()
            connection.close()
            return trade_id
        except mysql.connector.Error as err:
            # print(f"Database error: {err}")
            time.sleep(1)  # Wait before retrying
    # If all retries fail, write to cache
    cache_failed_insertion(type_id=algorithm, insert_type='insert_simex_trade', data={
        'pnl_without_fee': pnl_without_fee,
        'fee_applied': fee_applied,
        'trade_type': trade_type,
        'simex_unique_key': simex_unique_key,
        'trade_unique_key': trade_uniqie_key
    })
    return None
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+

#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+

#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+
"""
    pass simex_id (possible already uuid) AND an uuid in case the upload fails...
    in caching save both simex_unique key and trade_unique (if the code is forced to cache)
"""
def insert_simex_trade_parameters_with_retry(simex_trade_id, parameters, retries=3, simex_unique_key=None, trade_unique_key=None):
    for attempt in range(retries):
        try:
            connection = get_db_connection()
            cursor = connection.cursor()
            query = f"""
                INSERT INTO simex_trade_parameters (trade_id, param_name, param_value)
                VALUES (%s, %s, %s);
            """
            for param, value in parameters.items():
                cursor.execute(query, (simex_trade_id, param, str(value)))
            connection.commit()
            cursor.close()
            connection.close()
            return
        except mysql.connector.Error as err:
            print(f"Database error: {err}")
            time.sleep(1)  # Wait before retrying
    # If all retries fail, write to cache
    cache_failed_insertion(type_id=simex_trade_id, insert_type='insert_simex_trade_parameters', data={
        'parameters': parameters,
        'simex_unique_key': simex_unique_key,
        'trade_unique_key': trade_unique_key
    })
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+

#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+
#+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+-=-+
def check_timestep(csv_path):
    """Check for gaps in the time steps in a CSV file."""
    try:
        # Load the CSV file
        df = pd.read_csv(csv_path)
        df['timestamp'] = pd.to_datetime(df['timestamp'])  # Ensure timestamp is in datetime format
        df.set_index('timestamp', inplace=True)

        # Create a datetime index at 1-minute frequency
        expected_index = pd.date_range(start=df.index.min(), end=df.index.max(), freq='1T')

        # Find missing time steps
        missing_times = expected_index[~expected_index.isin(df.index)]

        if len(missing_times) > 0:
            print(f"Missing time steps found in {csv_path}:\n{missing_times}")
            return False
        else:
            print(f"No missing time steps in {csv_path}.")
            return True

    except Exception as e:
        print(f"Error checking timesteps: {e}")
        return False


# coins = ['DOGE/USDT', 'MATIC/USDT', 'DOT/USDT', 'LINK/USDT', 'BCH/USDT', 'TRX/USDT']
# start_dates = ['2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z','2023-01-01T00:00:00Z','2023-01-01T00:00:00Z','2023-01-01T00:00:00Z','2023-01-01T00:00:00Z',]
# end_date = '2025-10-10T23:59:59Z'
# generic_path = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/Clients/stored_data/'

# dates = ['2023-01-01 00:00:00',]# '2025-10-11 13:07:00',  '2025-10-11 13:07:00', '2025-10-10 17:37:00', '2025-10-11 13:07:00', '2025-10-11 13:06:00']
# coins = ['BNB/USDT']#, 'BTC/USDT', 'ETH/USDT', 'DOGE/USDT', 'SOL/USDT', 'XRP/USDT'] #WTI/USD
# generic_path = 'E:/special/stored_data/'
# end_date = '2026-04-27 00:00:00'
# if len(dates) != len(coins):
#     raise ValueError("Error: /Futures_Statistics/Clients/MDFC/test_db :: coins and start_dates must have the same length...")
# for cid, COIN in enumerate(coins):
#     this_path = generic_path + COIN.split('/')[0] + '_USDT_ohlcv.csv'
#     start_date = dates[cid]
#     timeframe = '1m'
#     EXCHANGE = 'binance'
#     exchange_class = getattr(ccxt, EXCHANGE)
#     exchange = exchange_class({
#         'enableRateLimit': True,
#     })
#     util = utilities(exchange)
#     try:
#         print("Fetching data")
#         ohlcv_data, _ = util.fetch_ohlcv(COIN, timeframe, start_date, end_date)
#         ohlcv_data['coin'] = ''
#         print(f"fetched:\n{ohlcv_data.head(5)}\n\n{ohlcv_data.tail(5)}\n,\n loading to csv...)")
#         try:
#             load_existing_df = pd.read_csv(this_path,  index_col=0)
#             next_index = load_existing_df.index.max() + 1
#             ohlcv_data.index = range(next_index, next_index + len(ohlcv_data))
#             combined_df = pd.concat([load_existing_df, ohlcv_data], ignore_index=False)
#             combined_df.drop_duplicates(subset=['timestamp'], keep='last', inplace=True)
#             combined_df.to_csv(this_path)
#         except:
#             ohlcv_data.index = range(len(ohlcv_data))
#             ohlcv_data.to_csv(this_path)
#
#     except Exception as e:
#         exit(f"Unable to fetch data, error:\n{e}")
# """GENERAL DECLARATIONS"""

























#example:
# net = 4.5
# gross = 5.2
# trades = 25
# target = 10
# stoploss = 2.1
# avg_profit_per_trade = 0.18
# win_rate = 0.6
# long_win_rate = 0.65
# short_win_rate = 0.55
# leverage = 1.5
# average_duration = 30  # in minutes
# start_date = "01/01/2024"
# end_date = "31/12/2024"
# simulation_id = insert_results('bjordum', gross, net, trades, avg_profit_per_trade, win_rate,average_duration)
# print("latest record {}".format(simulation_id))
#
# params = {
#     "Loss": stoploss, #or stoploss
#     "Target": target, #or target
#     "Start": start_date,
#     "End": end_date,
#     "Leverage": leverage,
#     "LongWindow": 50,
#     "ShortWindow": 10,
#     "VolumeSpike": 50/100 +1,
# }
# insert_parameters(simulation_id, 'bjordum', params)

#
# with open(f'./Future_Statistics/Clients/caches/simex_caches/f_enh_static_5_cache.txt', 'a') as f:
#         f.write(json.dumps({'type': 'la', 'data': 'lal'}) + '\n')
#
#
#





# import requests
# import pandas as pd
# from datetime import datetime, timedelta
# from tqdm import tqdm
# import time
#
# api_key = SECRETS["TWELVEDATA_API_KEY"]
# symbol = "XAG/USD"
# interval = "1min"
# max_bars = 5000  # max bars per request
#
# start_date = datetime.strptime("2023-01-01", "%Y-%m-%d")
# end_date = datetime.strptime("2025-06-10", "%Y-%m-%d")
#
# delta = timedelta(minutes=max_bars)  # ~3.47 days per request
#
# all_data = []
# missing_ranges = []
#
# max_requests_per_minute = 8
# requests_made = 0
# minute_window_start = time.time()
#
# total_requests = ((end_date - start_date) // delta) + 1
# current_start = start_date
#
# with tqdm(total=total_requests, desc="Downloading data") as pbar:
#     while current_start < end_date:
#         time.sleep(60/7)
#         current_end = min(current_start + delta, end_date)
#         url = (
#             f"https://api.twelvedata.com/time_series?"
#             f"symbol={symbol}&interval={interval}&start_date={current_start.strftime('%Y-%m-%d %H:%M:%S')}"
#             f"&end_date={current_end.strftime('%Y-%m-%d %H:%M:%S')}&apikey={api_key}&format=JSON"
#         )
#
#         # Rate limit control: wait if 8 requests already made in current minute
#         elapsed = time.time() - minute_window_start
#         if requests_made >= max_requests_per_minute:
#             if elapsed < 60:
#                 sleep_time = 60 - elapsed
#                 print(f"Rate limit reached: sleeping for {sleep_time:.1f} seconds...")
#                 time.sleep(sleep_time)
#             # reset counter and timer after sleep
#             requests_made = 0
#             minute_window_start = time.time()
#
#         success = False
#         retries = 0
#         max_retries = 10  # retry more times to ensure no gaps
#
#         while not success and retries < max_retries:
#             try:
#                 response = requests.get(url, timeout=30)
#                 response.raise_for_status()
#                 data_json = response.json()
#
#                 if "values" in data_json:
#                     chunk_df = pd.DataFrame(data_json["values"])
#                     all_data.append(chunk_df)
#                     success = True
#                 else:
#                     message = data_json.get('message', '')
#                     if "run out of API credits" in message.lower():
#                         # Rate limit hit: wait for next minute and retry
#                         elapsed = time.time() - minute_window_start
#                         if elapsed < 60:
#                             sleep_time = 60 - elapsed
#                             print(f"API credit limit hit: sleeping for {sleep_time:.1f} seconds before retry...")
#                             time.sleep(sleep_time)
#                         # reset counter and timer after sleep
#                         requests_made = 0
#                         minute_window_start = time.time()
#                         retries += 1
#                     else:
#                         print(f"Warning: No data for range {current_start} to {current_end} - {message}")
#                         retries += 1
#                         time.sleep(2)
#             except Exception as e:
#                 print(f"Error fetching data for range {current_start} to {current_end}: {e}")
#                 retries += 1
#                 time.sleep(2)
#
#         if not success:
#             missing_ranges.append((current_start, current_end))
#             print(f"Failed to download data for range {current_start} to {current_end} after {max_retries} retries.")
#
#         current_start = current_end + timedelta(minutes=1)  # avoid overlap
#         requests_made += 1
#         pbar.update(1)
#
# if all_data:
#     full_df = pd.concat(all_data)
#     full_df['datetime'] = pd.to_datetime(full_df['datetime'])
#     full_df = full_df.sort_values('datetime').reset_index(drop=True)
#     full_df.to_csv("USOIL_1min_2023_2025.csv", index=False)
#     print("Saved full data to USOIL_1min_2023_2025.csv")
# else:
#     print("No data downloaded.")
#
# if missing_ranges:
#     print("\nMissing data ranges due to errors or no data:")
#     for start, end in missing_ranges:
#         print(f"{start} to {end}")








def scan_csv_timestamps(folder_path):
    results = []
    for root, dirs, files in os.walk(folder_path):
        for file in files:
            if file.endswith('.csv'):
                print(f'for file: {file}')
                file_path = os.path.join(root, file)
                try:
                    # Read the CSV file
                    df = pd.read_csv(file_path)

                    # Check if 'timestamp' column exists
                    if 'timestamp' in df.columns:
                        # Convert 'timestamp' to datetime
                        df['timestamp'] = pd.to_datetime(df['timestamp'])

                        # Check for duplicates and handle them
                        if df['timestamp'].duplicated().any():
                            print(f"Duplicate timestamps found in {file_path}. Removing duplicates.")
                            df = df[~df['timestamp'].duplicated(keep='first')]  # Keep the first occurrence

                        # Get first and last timestamps
                        first_timestamp = df['timestamp'].min()
                        last_timestamp = df['timestamp'].max()


                        results.append({
                            'file': file_path,
                            'first_timestamp': first_timestamp,
                            'last_timestamp': last_timestamp,
                        })
                    else:
                        print(f"'timestamp' column not found in {file_path}")
                except Exception as e:
                    print(f"Error processing {file_path}: {e}")

    return results

# Example usage
# folder_path = 'E:/special/stored_data'  # Replace with your folder path
# timestamps_info = scan_csv_timestamps(folder_path)
# # Print results
# for info in timestamps_info:
#     print(f"File: {info['file']}")
#     print(f"First Timestamp: {info['first_timestamp']}")
#     print(f"Last Timestamp: {info['last_timestamp']}")