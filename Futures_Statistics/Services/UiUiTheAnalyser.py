from Futures_Statistics.secrets_config import SECRETS
import warnings
from datetime import datetime
from datetime import timedelta
import ccxt
import pandas as pd
import numpy as np
from pandas.errors import SettingWithCopyWarning
from itertools import combinations

from scipy.stats import stats

from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
from Futures_Statistics.Wrappers import printc
from decimal import Decimal, ROUND_HALF_UP, ROUND_HALF_DOWN
from fuzzywuzzy import process



warnings.simplefilter(action='ignore', category=SettingWithCopyWarning)
warnings.simplefilter(action='ignore', category=FutureWarning)

"""IMPORTANT FOR ALMOST ALL PROGRAMS, THIS IS A COLLECTION OF HELPER FUNCTIONS"""

exchange_id = 'binance'
exchange_class = getattr(ccxt, exchange_id)
exchange = exchange_class({
    'enableRateLimit': True,  # required by the Manual
})
#bybit_api_nestor = bybit_Client.BybitClient(api_key=SECRETS["BYBIT_NESTOR_API_KEY"], api_secret=SECRETS["BYBIT_NESTOR_API_SECRET"])
def check_available_symbols_extended(exchange, search_Symbol=None):
    markets = exchange.load_markets()
    symbols = [symbol for symbol in markets]
    print(f"Available Spot Trading Pairs on {str(exchange)}: {len(symbols)}")
    if search_Symbol is not None:
        if search_Symbol in symbols:
            print(f"{search_Symbol} found in symbols")
        else:
            matches = process.extract(search_Symbol, symbols, limit=5)  # Returns top 3 matches with scores
            for match in matches:
                print(f"Match: {match[0]}, Similarity: {match[1]}%")
    return symbols

def generate_combinations(array, distance, n=None):
    """
    Generate all possible combinations of 5 from the profits array.
    Ensure that each combination is in ascending order and that the elements share a logical distance between them.

    Parameters:
    profits (list): List of profit values.
    distance (float): Logical distance between elements in a combination.
    n (int, optional): Number of combinations to return. If None, return all combinations.

    Returns:
    list: List of valid combinations.
    """
    valid_combinations = []

    for comb in combinations(array, 5):
        if all(comb[i] < comb[i + 1] and comb[i + 1] - comb[i] >= distance for i in range(4)):
            valid_combinations.append(comb)

    if n is not None:
        return valid_combinations[:n]

    return valid_combinations

def generate_combinations_GENERAL(array, distance, n=5):
    """
    Generate all possible combinations of 5 from the profits array.
    Ensure that each combination is in ascending order and that the elements share a logical distance between them.

    Parameters:
    profits (list): List of profit values.
    distance (float): Logical distance between elements in a combination.
    n (int, optional): How many

    Returns:
    list: List of valid combinations.
    """
    valid_combinations = []

    for comb in combinations(array, n):
        if all(comb[i] < comb[i + 1] and comb[i + 1] - comb[i] >= distance for i in range(n-1)):
            valid_combinations.append(comb)

    return valid_combinations

def generate_combinations_4(array, distance, n=None):
    """
    Generate all possible combinations of 5 from the profits array.
    Ensure that each combination is in ascending order and that the elements share a logical distance between them.

    Parameters:
    profits (list): List of profit values.
    distance (float): Logical distance between elements in a combination.
    n (int, optional): Number of combinations to return. If None, return all combinations.

    Returns:
    list: List of valid combinations.
    """
    valid_combinations = []

    for comb in combinations(array, 4):
        if all(comb[i] < comb[i + 1] and comb[i + 1] - comb[i] >= distance for i in range(3)):
            valid_combinations.append(comb)

    if n is not None:
        return valid_combinations[:n]

    return valid_combinations

def decomposeTarget(open_price, leverage, target, format, side='LONG'):
    """
    Decomposes a target to a price based on the given parameters.

    :param open_price: The opening price.
    :param leverage: The leverage used in trading.
    :param target: The ROI target percentage.
    :param format: The number of decimal places for formatting the price.
    :param side: The side of the trade, either 'LONG' or 'SHORT'.
    :return: The decomposed target price formatted to the specified accuracy.
    """

    if side == 'LONG':
            temp = (target / 100 / leverage) * open_price + open_price

            if format <= 0:
                temp = round(float(temp))
            else:
                # print(f"original target {temp} gets converted to {"{:.4f}".format(temp)} for {side}")
                format_string = "{:." + str(format) + "f}"
                temp = float(format_string.format(temp))

    elif side == 'SHORT':
        temp = (-target / 100 / leverage) * open_price + open_price
        if format <= 0:
            temp = round(float(temp))
        else:
                # print(
                #     f"original target {temp} gets converted to {"{:.4f}".format(temp)} for {side}")
                format_string = "{:." + str(format) + "f}"
                temp = float(format_string.format(temp))
    else:
                return None
    return temp

def reformat_price(price, format):
    if format <=0:
        return round(float(price))
    format_string = "{:." + str(format) + "f}"
    return (float(format_string.format(price)))
      
      
"""convert roi targets to prices"""
def decomposeTargets(open_price, leverage, targets, format, side='LONG'):
    response = list()
    if side == 'LONG':
        for target in targets:
            temp = (target / 100 / leverage) * open_price + open_price

            if format <=0:
                response.append(round(float(temp)))
            else:
                # print(f"original target {temp} gets converted to {"{:.4f}".format(temp)} for {side}")
                format_string = "{:." + str(format) + "f}"
                response.append(float(format_string.format(temp)))

        return response
    elif side == 'SHORT':
        for target in targets:
            temp = (-target / 100 / leverage) * open_price + open_price
            if format <=0:
                response.append(round(float(temp)))
            else:
                # print(
                #     f"original target {temp} gets converted to {"{:.4f}".format(temp)} for {side}")
                format_string = "{:." + str(format) + "f}"
                response.append(float(format_string.format(temp)))

        return response

def decomposeTarget_normal(open_price, leverage, targets, side='LONG'):
    print(f"open price used is {open_price}")
    response = list()
    if side == 'LONG':
        for target in targets:
            temp = (target / 100 / leverage) * open_price + open_price

            response.append(round(float(temp)))
        return response


    elif side == 'SHORT':
        for target in targets:
            temp = (-target / 100 / leverage) * open_price + open_price
            response.append(round(float(temp)))
        return response




    else:
        print("error in decomposing in target to prices...")
        return None

"""IS USED TO FETCH HISTORICAL DATA (CANDLES) """
def fetch_ohlcv(symbol, timeframe='1m', hours=2, limit=1000):
    since = datetime.now() - timedelta(hours=hours)
    since_timestamp = int(since.timestamp() * 1000)
    all_ohlcv = []

    while True:
        ohlcv = exchange.fetch_ohlcv(symbol, timeframe, since_timestamp, limit=limit)
        if not ohlcv:
            break
        all_ohlcv.extend(ohlcv)
        # Update the since_timestamp to the timestamp of the last fetched candle plus the timeframe
        since_timestamp = ohlcv[-1][0] + 1

        # Check if we have fetched more data than needed and trim the excess
        if len(all_ohlcv) >= hours * 60:  # Assuming '1m' timeframe, 60 candles per hour
            all_ohlcv = all_ohlcv[:hours * 60]
            break

    return all_ohlcv

""" SHOWS RETRACEMENT INDEX ON A SYMBOL """
# def retracement_index(symbol, past_hours=2, timeframe = '3m'):
#     # symbol = symbol.strip('USDT')
#     # symbol = symbol + '/' + 'USDT'
#     candles_data = fetch_ohlcv(symbol,timeframe, past_hours)
#     print("using {} candles, check if that coresponds to requested {}".format(len(candles_data),
#                                                                               f"{[past_hours]} hours expressed in timeframe: {timeframe}"))
#     n = len(candles_data)
#     Average_price_change_of_full_body_percent = 0
#     full_body = 0
#     Average_total_retracement_per_candle_percent = 0
#
#     for i in range(n):
#         candle = candles_data[i]
#         # print(candle)
#         timestamp, o, h, l, c, v = candle
#
#         # Calculate full body price change percentage
#         body_max = max(o, h, l, c)
#         body_min = min(o, h, l, c)
#         Average_price_change_of_full_body_percent += (body_max / body_min - 1) / n
#
#         # Calculate full body and total retracement
#         full_body = body_max - body_min
#         if full_body == 0:
#             Average_total_retracement_per_candle_percent += 1 / n
#         else:
#             Average_total_retracement_per_candle_percent += ((h - max(o, c)) + (min(o, c) - l)) / full_body / n
#
#     # Calculate retracement indices
#     Retracement_Hi_Index = Average_total_retracement_per_candle_percent / Average_price_change_of_full_body_percent
#     Retracement_Lo_Index = Average_total_retracement_per_candle_percent * Average_price_change_of_full_body_percent
#     print(f"coin {symbol} showed high retracement index : {Retracement_Hi_Index} and low retracement index {Retracement_Lo_Index}")
#     since = datetime.now() - timedelta(past_hours)
#     print("that from {} to {}".format(since.strftime('%Y-%m-%d %H:%M:%S'), datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
#
#     return Retracement_Hi_Index, Retracement_Lo_Index

""" SHOWS RETRACEMENT INDEX ON A SYMBOL -- WITHOUT EXTRA PRINTS """
def retracement_index_nologs(symbol, past_hours=2, timeframe = '3m'):
    # symbol = symbol.strip('USDT')
    # symbol = symbol + '/' + 'USDT'
    candles_data = fetch_ohlcv(symbol,timeframe, past_hours)
    # print("using {} candles, check if that coresponds to requested {}".format(len(candles_data),
    #                                                                           f"{[past_hours]} hours expressed in timeframe: {timeframe}"))
    n = len(candles_data)
    Average_price_change_of_full_body_percent = 0
    full_body = 0
    Average_total_retracement_per_candle_percent = 0

    for i in range(n):
        candle = candles_data[i]
        # print(candle)
        timestamp, o, h, l, c, v = candle

        # Calculate full body price change percentage
        body_max = max(o, h, l, c)
        body_min = min(o, h, l, c)
        Average_price_change_of_full_body_percent += (body_max / body_min - 1) / n

        # Calculate full body and total retracement
        full_body = body_max - body_min
        if full_body == 0:
            Average_total_retracement_per_candle_percent += 1 / n
        else:
            Average_total_retracement_per_candle_percent += ((h - max(o, c)) + (min(o, c) - l)) / full_body / n

    # Calculate retracement indices
    Retracement_Hi_Index = Average_total_retracement_per_candle_percent / Average_price_change_of_full_body_percent
    Retracement_Lo_Index = Average_total_retracement_per_candle_percent * Average_price_change_of_full_body_percent
    print(f"coin {symbol} showed high retracement index : {Retracement_Hi_Index} the last {past_hours} hours -- based on timeframe {timeframe}")
    since = datetime.now() - timedelta(past_hours)
    #print("that from {} to {}".format(since.strftime('%Y-%m-%d %H:%M:%S'), datetime.now().strftime('%Y-%m-%d %H:%M:%S')))

    return Retracement_Hi_Index, Retracement_Lo_Index
def retracement_index_NEWEST(candles):
    Average_price_change_of_full_body_percent = 0
    full_body = 0
    Average_total_retracement_per_candle_percent = 0
    for i in range(len(candles)):
        o = candles['open'].iloc[i]
        h = candles['high'].iloc[i]
        l = candles['low'].iloc[i]
        c = candles['close'].iloc[i]

        # Calculate full body price change percentage
        body_max = max(o, h, l, c)
        body_min = min(o, h, l, c)
        Average_price_change_of_full_body_percent += (body_max / body_min - 1) / len(candles)
        # Calculate full body and total retracement
        full_body = body_max - body_min
        if full_body == 0:
            Average_total_retracement_per_candle_percent += 1 / len(candles)
        else:
            Average_total_retracement_per_candle_percent += ((h - max(o, c)) + (min(o, c) - l)) / full_body / len(candles)

    # Calculate retracement indices
    Retracement_Hi_Index = Average_total_retracement_per_candle_percent / Average_price_change_of_full_body_percent if Average_price_change_of_full_body_percent != 0 else 0
    Retracement_Lo_Index = Average_total_retracement_per_candle_percent * Average_price_change_of_full_body_percent if Average_price_change_of_full_body_percent != 0 else 0
    return Retracement_Hi_Index, Retracement_Lo_Index

""" SHOWS RETRACEMENT INDEX ON A SYMBOL -- WITHOUT ANY PRINT STATEMENTS I THINK """
def retracement_index(df):
    try:
        n = len(df)
        Average_price_change_of_full_body_percent = 0
        Average_total_retracement_per_candle_percent = 0
        for _,row in df.iterrows():


            # Calculate full body price change percentage

            body_max = max(row['open'], row['high'], row['low'], row['close'])
            body_min = min(row['open'], row['high'], row['low'], row['close'])
            Average_price_change_of_full_body_percent += (body_max / body_min - 1) / n
            # Calculate full body and total retracement
            full_body = body_max - body_min
            if full_body == 0:
                Average_total_retracement_per_candle_percent += 0 # 1 / n
            else:
                Average_total_retracement_per_candle_percent += ((row['high'] - max(row['open'], row['close'])) + (min(row['open'], row['close']) - row['low'])) / full_body / n

        try:
            Retracement_Hi_Index = Average_total_retracement_per_candle_percent / Average_price_change_of_full_body_percent
            Retracement_Lo_Index = Average_total_retracement_per_candle_percent * Average_price_change_of_full_body_percent
            return Retracement_Hi_Index, Retracement_Lo_Index, Average_total_retracement_per_candle_percent, Average_price_change_of_full_body_percent
        except ZeroDivisionError:
            return  0,0,0,0
    except Exception as e:
        warnings.warn(f"Error calculating retracement index: {e}")
        return 0, 0, 0, 0

""" SHOWS RETRACEMENT INDEX ON A SYMBOL -- CUSTOM LOGIC, IT APPROACHES THE TARGET EVALUATION METHOD -> IS NOT BASED ON STATISTICS LIKE THE PREVIOUS, IT BACKTESTS CANDLES """
def custom_retrace_index(coin, historical_data, targets, leverage):
    # print("in here")
    k = 0
    # print("\nnew targets check {}\n".format(targets))
    trades = 0
    left_over = False
    total_return = 0
    re_open = 0
    re_1 = 0
    re_2 = 0
    re_3 = 0
    extr = 0
    candles_counter = len(historical_data)
    total_score = 0
    empty_candles = 0
    real_targets = list()
    contra_real_targets = list()

    for i, candle in enumerate(historical_data):
        k = k + 1
        # print("checking candle {}".format(k))
        timestamp, o, h, l, c, v = candle  # Considering only the first 5 elements of the candle data

        if left_over == False:

            open_price = (o + c) / 2  # Assume we open hedge position at the middle of the candle

            trades = trades + 1

        else:
            empty_candles += 1

        highest_target_hit = -10  # Track the highest target hit in this candle

        # TODO: new take cases with both long and sort!!!!
        for j in range(len(targets) - 1, -1, -1):  # Start checking from the highest target
            target_price = (targets[j] / 100 / leverage) * open_price + open_price
            contra_target_price = (-targets[j] / 100 / leverage) * open_price + open_price

            real_targets.append(target_price)
            contra_real_targets.append(contra_target_price)
        for j in range(len(targets) - 1, -1, -1):  # Start checking from the highest target
            target_price = (targets[j] / 100 / leverage) * open_price + open_price
            contra_target_price = (-targets[j] / 100 / leverage) * open_price + open_price

            if h >= target_price or l <= contra_target_price:
                highest_target_hit = j
                if h >= target_price: pos = 'long'
                if l <= contra_target_price: pos = 'short'

                break  # Once a target is hit, no need to check further targets

        if highest_target_hit == -10:
            # No target hit, keep the same open price for the next candle
            left_over = True
            # print("skipped")
            continue

        left_over = False
        # Evaluate the retracement to previous targets
        if highest_target_hit == 4:  # Extreme case: 5th target is hit

            extr += 1

            continue
        elif (highest_target_hit == 3) and (
                (c < open_price * targets[2] / 100 / leverage + open_price and pos == 'long') or (
                c > open_price * -targets[2] / 100 / leverage + open_price and pos == 'short')):

            re_3 += 1

            continue

        elif highest_target_hit == 2 and (
                (c < open_price * targets[1] / 100 / leverage + open_price and pos == 'long') or (
                c > open_price * -targets[1] / 100 / leverage + open_price and pos == 'short')):

            re_2 += 1

            continue

        elif highest_target_hit == 1 and (
                (c < open_price * targets[0] / 100 / leverage + open_price and pos == 'long') or (
                c > open_price * -targets[0] / 100 / leverage + open_price and pos == 'short')):

            re_1 += 1

            continue

        elif highest_target_hit == 0 and ((pos == 'long' and c < open_price) or (pos == 'short' and c > open_price)):


            re_open += 1

            continue

        else:
            left_over = True
            continue


    frequency = [re_open, re_1, re_2, re_3, extr]
    #print(f"coin {coin} with targets {targets} had frequency of {frequency}")
    score = [re_open*5, re_1*4, re_2*1, re_3*1, extr*-20]
    return frequency, sum(sco for sco in score)

""" CHECKS IF COIN IS LIVE AND MOVING, VOLUME/ACTIVITY!!! IS USED TO GRANT EXTRA 100 POINTS IN A COINS EVALUATION (WHEN WE SELECT ON WHICH COIN TO OPEN POSITION"""
""" WAS USED TO AVOID COINS LIKE LTC AND ADA, THAT FIT OUR CRITERIA BUT GO SLOWER THAN A COW WITH DOWN SYNROME"""
""" SHOULD WE RELY ON IT?"""
def check_coin_status(symbol):
    # Initialize the exchange (you can choose any exchange supported by ccxt)
    exchange = ccxt.binance()

    try:
        # Fetch ticker information for the symbol
        ticker = exchange.fetch_ticker(symbol)

        # Extract relevant information
        last_price = ticker['last']
        volume = ticker['quoteVolume']
        percent_change = ticker['percentage']

        # Determine status based on criteria
        if last_price > 0:
            status = "Live"
        else:
            status = "Not Live"

        if volume > 100000:  # Example threshold for significant trading volume
            status += ", Active with High Volume"
        else:
            status += ", Active with Low Volume"

        if abs(percent_change) > 1.0:  # Example threshold for significant movement
            status += ", Significant Movement"
        else:
            status += ", Not Much Movement"

        return status

    except Exception as e:
        print(f"Error fetching data: {e}")
        return "Error"

""" CHECKS THE AVERAGE UP AND DOWN MOVEMENT OF A COIN -> IS USED TO DETERMINE IF WE CAN HEDGE IT (AVG UP AND DOWN BEING CLOSE SHOWS RETRACEMENT)"""
def calculate_average_up_down(symbol, timeframe='1h', hours=24):
    # Initialize the exchange
    exchange = ccxt.binance()

    # Set the timeframe
    timeframe_seconds = exchange.parse_timeframe(timeframe) * 60  # Convert to seconds
    since = exchange.milliseconds() - (hours * 60 * 60 * 1000)  # Fetch data for the last `hours`

    # Fetch OHLCV data
    ohlcv = exchange.fetch_ohlcv(symbol, timeframe, since=since)

    # Convert data to a DataFrame
    df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')

    # Calculate Up Move and Down Move
    df['up_move'] = df['high'] - df['high'].shift(1)
    df['down_move'] = df['low'].shift(1) - df['low']
    df['up_move'] = df['up_move'].apply(lambda x: x if x > 0 else 0)
    df['down_move'] = df['down_move'].apply(lambda x: x if x > 0 else 0)

    # Calculate Average Up and Average Down
    average_up = df['up_move'].mean()
    average_down = df['down_move'].mean()

    return average_up, average_down, df

def calculate_average_up_down_dfloaded(df):
    # Convert data to a DataFrame
    # df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    # df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')

    # Calculate Up Move and Down Move
    df['up_move'] = df['high'] - df['high'].shift(1)
    df['down_move'] = df['low'].shift(1) - df['low']
    df['up_move'] = df['up_move'].apply(lambda x: x if x > 0 else 0)
    df['down_move'] = df['down_move'].apply(lambda x: x if x > 0 else 0)

    # Calculate Average Up and Average Down
    average_up = df['up_move'].mean()
    average_down = df['down_move'].mean()

    return average_up, average_down

def calculate_roi_indicators(candles, roi):
    k = 0
    trades = 0
    left_over = False
    sl = 0
    tp1 = 0
    tp2 = 0
    tp3 = 0
    tp4 = 0
    candles_counter = len(candles)
    total_score = 0
    empty_candles = 0
    real_targets = list()
    contra_real_targets = list()

    for i, candle in enumerate(candles):
        k = k + 1
        timestamp, o, h, l, c, v = candle

        if left_over == False:
            open_price = (o + c) / 2
            trades = trades + 1
        else:
            empty_candles += 1

        target_hit = False


        if h >= open_price + open_price*(roi) or l< open_price - open_price*(roi):
                target_hit = True
                if h >= open_price + open_price*(roi):
                    left_over = False

                    pos = 'long'
                    if c < open_price:
                        total_score -= 20
                    else:
                        total_score +=10
                if l <= open_price - open_price*(roi):
                    left_over = False

                    pos = 'short'
                    if c > open_price:
                        total_score -= 20
                    else:
                        total_score += 10

        if not target_hit:
            left_over = True
            continue



    if candles_counter == 0:
        print("Zero candles error")
        return 0,

    if total_score == 0 or trades - 1 == 0:
        return 0,

    return total_score

def calculate_drift(df, window=24):
    """
    Calculate the drift rate (average return) for the symbol.

    Args:
        symbol (str): The symbol to fetch data for (e.g., 'BTC/USDT').
        days (int): Number of days of historical data to use.

    Returns:
        float: The drift rate of the symbol.
    """

    # df = pd.DataFrame(candle_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    # df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    # df.set_index('timestamp', inplace=True)
    df['return'] = df['close'].pct_change()
    hourly_returns = df['return'].dropna()
    drift_rate = hourly_returns.mean() * window  # Annualize the drift rate (24 hours per day)
    return drift_rate

def get_volatility(symbol):
        """
        Calculate the annualized volatility of a symbol based on 1-hour OHLCV data from the past 30 days.

        Args:
            symbol (str): The symbol to fetch data for, in 'BASE/QUOTE' format (e.g., 'BTC/USDT').
            fetch_ohlcv_function (function): A function to fetch OHLCV data with parameters (symbol, timeframe, days).

        Returns:
            float: The annualized volatility of the symbol.
        """
        if '/' not in symbol:
            raise ValueError('Volatility function requires symbol in / format (e.g., BTC/USDT)')

        # Fetch OHLCV data for the past 30 days with 1-hour granularity
        ohlcv = fetch_ohlcv(symbol, '1h', hours=30*24)

        # Create DataFrame
        df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('timestamp', inplace=True)

        # Calculate percentage returns
        df['return'] = df['close'].pct_change()

        # Drop NaN values
        hourly_returns = df['return'].dropna()

        # Calculate the standard deviation of returns
        std_dev = hourly_returns.std()

        # Annualize the volatility (252 trading days * 24 hours per day)
        annualized_volatility = std_dev * np.sqrt(252 * 24)

        return annualized_volatility

"""BELOW ALL ARE PART OF STATISTICS"""
def calculate_volatility_candles(candles):
    """
    Calculate the annualized volatility from a list of candles.

    Args:
        candles (list of tuples): List where each tuple represents a candle in the format (timestamp, open, high, low, close, volume).

    Returns:
        float: The annualized volatility of the candles.
    """
    # Extract closing prices from the list of candles
    closes = [candle[4] for candle in candles]

    # Calculate returns
    returns = np.diff(closes) / closes[:-1]

    # Calculate standard deviation of returns
    std_dev = np.std(returns)

    # Calculate annualized volatility (assuming 252 trading days per year and 24 hours per day)
    annualized_volatility = std_dev * np.sqrt(252 * 24)

    return annualized_volatility

def calculate_drift_Stat(df):
    df['return'] = df['close'].pct_change()
    hourly_returns = df['return'].dropna()
    drift_rate = hourly_returns.mean() * 24
    return drift_rate

def calc_retracement_index(df):
    """
    Calculate retracement indices based on OHLCV data.

    Args:
        df (pd.DataFrame): DataFrame containing 'open', 'high', 'low', and 'close' columns.

    Returns:
        tuple: (Retracement_Hi_Index, Retracement_Lo_Index, Average_total_retracement_per_candle_percent, Average_price_change_of_full_body_percent)
    """
    n = len(df)
    Average_price_change_of_full_body_percent = 0.0
    Average_total_retracement_per_candle_percent = 0.0

    for i in range(n):
        o, h, l, c = df.iloc[i][['open', 'high', 'low', 'close']]
        body_max = max(o, h, l, c)
        body_min = min(o, h, l, c)
        Average_price_change_of_full_body_percent += (body_max / body_min - 1) / n
        full_body = body_max - body_min
        if full_body == 0:
            Average_total_retracement_per_candle_percent += 0.0
        else:
            Average_total_retracement_per_candle_percent += ((h - max(o, c)) + (min(o, c) - l)) / full_body / n

    try:
        Retracement_Hi_Index = Average_total_retracement_per_candle_percent / Average_price_change_of_full_body_percent
        Retracement_Lo_Index = Average_total_retracement_per_candle_percent * Average_price_change_of_full_body_percent
    except ZeroDivisionError:
        Retracement_Hi_Index = 0.0
        Retracement_Lo_Index = 0.0

    return (
    float(Retracement_Hi_Index), float(Retracement_Lo_Index), float(Average_total_retracement_per_candle_percent),
    float(Average_price_change_of_full_body_percent))

def calc_wave(df):
    df['up_move'] = df['high'] - df['high'].shift(1)
    df['down_move'] = df['low'].shift(1) - df['low']
    df['up_move'] = df['up_move'].apply(lambda x: x if x > 0 else 0)
    df['down_move'] = df['down_move'].apply(lambda x: x if x > 0 else 0)
    average_up = df['up_move'].mean()
    average_down = df['down_move'].mean()
    return average_up, average_down

def calculate_moving_averages(df, sma_period=14, ema_period=14):
    df['SMA'] = df['close'].rolling(window=sma_period).mean()
    df['EMA'] = df['close'].ewm(span=ema_period, adjust=False).mean()
    return df[['SMA', 'EMA']]


def calculate_rsi(df, period=14):
    delta = df['close'].diff()
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)

    avg_gain = gain.rolling(window=period).mean()
    avg_loss = loss.rolling(window=period).mean()

    rs = avg_gain / avg_loss
    df['RSI'] = 100 - (100 / (1 + rs))
    return df['RSI'].iloc[-1]  # Return the latest RSI value

def calculate_macd(df, short_period=12, long_period=26, signal_period=9):
    df['EMA_short'] = df['close'].ewm(span=short_period, adjust=False).mean()
    df['EMA_long'] = df['close'].ewm(span=long_period, adjust=False).mean()
    df['MACD'] = df['EMA_short'] - df['EMA_long']
    df['MACD_signal'] = df['MACD'].ewm(span=signal_period, adjust=False).mean()
    return df[['MACD', 'MACD_signal']]

def calculate_bollinger_bands(df, period=20, num_std_dev=2):
    df['SMA'] = df['close'].rolling(window=period).mean()
    df['std_dev'] = df['close'].rolling(window=period).std()
    df['Bollinger_High'] = df['SMA'] + (df['std_dev'] * num_std_dev)
    df['Bollinger_Low'] = df['SMA'] - (df['std_dev'] * num_std_dev)
    return df[['Bollinger_High', 'Bollinger_Low']]

def calculate_fibonacci_retracement(df):
    max_price = df['high'].max()
    min_price = df['low'].min()
    diff = max_price - min_price

    levels = {
        '0.0%': max_price,
        '23.6%': max_price - 0.236 * diff,
        '38.2%': max_price - 0.382 * diff,
        '50.0%': max_price - 0.5 * diff,
        '61.8%': max_price - 0.618 * diff,
        '100.0%': min_price
    }

    return levels

def calculate_parabolic_sar(df, af=0.02, max_af=0.2):
    """
    Calculate Parabolic SAR (Stop and Reverse).

    Args:
        df (pd.DataFrame): DataFrame containing 'high' and 'low' columns.
        af (float): Acceleration factor.
        max_af (float): Maximum acceleration factor.

    Returns:
        pd.Series: Parabolic SAR values.
    """
    df=df.copy()
    df['SAR'] = 0.0
    df['SAR'] = df['low']  # Initialize SAR with the low values

    trend = 1  # 1 for uptrend, -1 for downtrend
    ep = df['high'][0]  # Extreme Point (highest high or lowest low)
    af_current = af
    sar_prev = df['SAR'][0]

    for i in range(1, len(df)):
        if trend == 1:
            df['SAR'][i] = sar_prev + af_current * (ep - sar_prev)
            if df['low'][i] < df['SAR'][i]:
                trend = -1
                df['SAR'][i] = ep
                ep = df['low'][i]
                af_current = af
            else:
                if df['high'][i] > ep:
                    ep = df['high'][i]
                    af_current = min(af_current + af, max_af)
        else:
            df['SAR'][i] = sar_prev + af_current * (ep - sar_prev)
            if df['high'][i] > df['SAR'][i]:
                trend = 1
                df['SAR'][i] = ep
                ep = df['high'][i]
                af_current = af
            else:
                if df['low'][i] < ep:
                    ep = df['low'][i]
                    af_current = min(af_current + af, max_af)

        sar_prev = df['SAR'][i]

    return df['SAR']

def calculate_adl(df):
    """
    Calculate Accumulation/Distribution Line (ADL).

    Args:
        df (pd.DataFrame): DataFrame containing 'high', 'low', 'close', and 'volume' columns.

    Returns:
        pd.Series: Accumulation/Distribution Line values.
    """
    df['ADL'] = ((df['close'] - df['low']) - (df['high'] - df['close'])) / (df['high'] - df['low']) * df['volume']
    df['ADL'] = df['ADL'].cumsum()
    return df['ADL']

def calculate_cmf(df, period=20):
    """
    Calculate Chaikin Money Flow (CMF).

    Args:
        df (pd.DataFrame): DataFrame containing 'high', 'low', 'close', and 'volume' columns.
        period (int): Period for CMF calculation.

    Returns:
        pd.Series: Chaikin Money Flow values.
    """
    df['MFV'] = ((df['close'] - df['low']) - (df['high'] - df['close'])) / (df['high'] - df['low']) * df['volume']
    df['CMF'] = df['MFV'].rolling(window=period).sum() / df['volume'].rolling(window=period).sum()
    return df['CMF']

def calculate_obv(df):
    """
    Calculate On-Balance Volume (OBV).

    Args:
        df (pd.DataFrame): DataFrame containing 'close' and 'volume' columns.

    Returns:
        pd.Series: On-Balance Volume values.
    """
    df['OBV'] = df['volume'].where(df['close'] > df['close'].shift(1), -df['volume'])
    df['OBV'] = df['OBV'].cumsum()
    return df['OBV']

def calculate_atr(df, period=14):
    """
    Calculate Average True Range (ATR).

    Args:
        df (pd.DataFrame): DataFrame containing 'high', 'low', and 'close' columns.
        period (int): Period for ATR calculation.

    Returns:
        pd.Series: Average True Range values.
    """
    # Suppress FutureWarnings temporarily
    with warnings.catch_warnings():
        warnings.simplefilter(action='ignore', category=FutureWarning)

        # Work with a copy of the DataFrame
        df = df.copy()

        # Calculate True Range (TR)
        df['prev_close'] = df['close'].shift(1)
        df.loc[:, 'TR'] = np.maximum(df['high'] - df['low'],
                                     np.maximum(np.abs(df['high'] - df['prev_close']),
                                                np.abs(df['low'] - df['prev_close'])))

        # Calculate ATR
        df.loc[:, 'ATR'] = df['TR'].rolling(window=period, min_periods=1).mean()

        # Drop the temporary columns
        df.drop(columns=['prev_close'], inplace=True)

        return df['ATR']

def calculate_roc(df, period=12):
    """
    Calculate Rate of Change (ROC).

    Args:
        df (pd.DataFrame): DataFrame containing 'close' column.
        period (int): Period for ROC calculation.

    Returns:
        pd.Series: Rate of Change values.
    """
    df['ROC'] = df['close'].pct_change(periods=period) * 100
    return df['ROC']

def calculate_cci(df, period=20):
    """
    Calculate Commodity Channel Index (CCI).

    Args:
        df (pd.DataFrame): DataFrame containing 'high', 'low', and 'close' columns.
        period (int): Period for CCI calculation.

    Returns:
        pd.Series: Commodity Channel Index values.
    """
    df['TP'] = (df['high'] + df['low'] + df['close']) / 3
    df['CCI'] = (df['TP'] - df['TP'].rolling(window=period).mean()) / (0.015 * df['TP'].rolling(window=period).std())
    return df['CCI']

def calculate_stochastic_oscillator(df, period=14, signal_period=3):
    """
    Calculate Stochastic Oscillator (%K and %D lines).

    Args:
        df (pd.DataFrame): DataFrame containing 'high', 'low', and 'close' columns.
        period (int): Period for %K calculation.
        signal_period (int): Period for %D calculation.

    Returns:
        pd.DataFrame: DataFrame with %K and %D lines.
    """
    df['lowest_low'] = df['low'].rolling(window=period).min()
    df['highest_high'] = df['high'].rolling(window=period).max()
    df['%K'] = 100 * ((df['close'] - df['lowest_low']) / (df['highest_high'] - df['lowest_low']))
    df['%D'] = df['%K'].rolling(window=signal_period).mean()

    return df[['%K', '%D']]

def calculate_macd_histogram(df, short_period=12, long_period=26, signal_period=9):
    """
    Calculate MACD Histogram.

    Args:
        df (pd.DataFrame): DataFrame containing 'close' column.
        short_period (int): Short period for EMA.
        long_period (int): Long period for EMA.
        signal_period (int): Period for Signal Line.

    Returns:
        pd.Series: MACD Histogram values.
    """
    df = df.copy()  # Ensure we do not modify the original DataFrame

    # Calculate EMA values
    df['EMA_short'] = df['close'].ewm(span=short_period, adjust=False).mean()
    df['EMA_long'] = df['close'].ewm(span=long_period, adjust=False).mean()

    # Calculate MACD and Signal Line
    df['MACD'] = df['EMA_short'] - df['EMA_long']
    df['MACD_signal'] = df['MACD'].ewm(span=signal_period, adjust=False).mean()

    # Calculate MACD Histogram
    df['MACD_histogram'] = df['MACD'] - df['MACD_signal']

    # Return the MACD Histogram as a Series
    return df['MACD_histogram'].squeeze()  # .squeeze() ensures that it returns a Series if it's a single-column DataFrame

def calculate_adx(df, period=14):
    """
    Calculate Average Directional Index (ADX) and Directional Indicators (+DI, -DI).

    Args:
        df (pd.DataFrame): DataFrame containing 'high', 'low', and 'close' columns.
        period (int): Period for ADX calculation.

    Returns:
        pd.DataFrame: DataFrame with ADX, +DI, and -DI columns.
    """
    # Calculate True Range (TR)
    df['prev_close'] = df['close'].shift(1)
    df['TR'] = df[['high', 'low', 'prev_close']].apply(
        lambda x: max(x['high'] - x['low'],
                      abs(x['high'] - x['prev_close']),
                      abs(x['low'] - x['prev_close'])),
        axis=1
    )
    df.drop(columns='prev_close', inplace=True)

    # Calculate Average True Range (ATR)
    df['ATR'] = df['TR'].rolling(window=period).mean()

    # Calculate Directional Movements
    df['DM_plus'] = df['high'].diff().where(lambda x: x > 0, 0)
    df['DM_minus'] = df['low'].diff().where(lambda x: x < 0, 0).abs()

    # Smooth DM_plus and DM_minus
    df['DM_plus'] = df['DM_plus'].rolling(window=period).mean()
    df['DM_minus'] = df['DM_minus'].rolling(window=period).mean()

    # Calculate +DI and -DI
    df['+DI'] = 100 * (df['DM_plus'] / df['ATR'])
    df['-DI'] = 100 * (df['DM_minus'] / df['ATR'])

    # Calculate DX and ADX
    df['DX'] = (abs(df['+DI'] - df['-DI']) / abs(df['+DI'] + df['-DI'])) * 100
    df['ADX'] = df['DX'].rolling(window=period).mean()

    return df['ADX'].iloc[-1] if not df['ADX'].empty else None

def calculate_wma(df, period=14):
    """
    Calculate Weighted Moving Average (WMA).

    Args:
        df (pd.DataFrame): DataFrame containing 'close' column.
        period (int): Period for the WMA calculation.

    Returns:
        pd.Series: Weighted Moving Average values.
    """
    weights = np.arange(1, period + 1)
    df['WMA'] = df['close'].rolling(window=period).apply(lambda prices: np.dot(prices, weights) / weights.sum(), raw=True)
    return df[['WMA']].squeeze()

def calculate_avg_volume(candles):
    """
    Calculate the average volume from a list of candles.

    Args:
        candles (list of tuples): List where each tuple represents a candle in the format (timestamp, open, high, low, close, volume).

    Returns:
        float: The average volume of the candles.
    """
    # Extract volumes from the list of candles
    volumes = [candle[5] for candle in candles]

    # Calculate the average volume
    avg_volume = sum(volumes) / len(volumes) if volumes else 0

    return avg_volume

def calculate_ichimoku(df, tenkan_period=9, kijun_period=26, senkou_span_b_period=52):
    """
    Calculate Ichimoku Cloud indicators: Tenkan-sen, Kijun-sen, Senkou Span A, Senkou Span B.

    Args:
        df (pd.DataFrame): DataFrame containing 'high', 'low', and 'close' columns.
        tenkan_period (int): Period for Tenkan-sen calculation.
        kijun_period (int): Period for Kijun-sen calculation.
        senkou_span_b_period (int): Period for Senkou Span B calculation.

    Returns:
        pd.DataFrame: DataFrame with Ichimoku Cloud indicators.
    """
    df['Tenkan-sen'] = (df['high'].rolling(window=tenkan_period).max() + df['low'].rolling(window=tenkan_period).min()) / 2
    df['Kijun-sen'] = (df['high'].rolling(window=kijun_period).max() + df['low'].rolling(window=kijun_period).min()) / 2
    df['Senkou Span A'] = ((df['Tenkan-sen'] + df['Kijun-sen']) / 2).shift(kijun_period)
    df['Senkou Span B'] = ((df['high'].rolling(window=senkou_span_b_period).max() + df['low'].rolling(window=senkou_span_b_period).min()) / 2).shift(kijun_period)
    df['Chikou Span'] = df['close'].shift(-kijun_period)

    return df[['Tenkan-sen', 'Kijun-sen', 'Senkou Span A', 'Senkou Span B', 'Chikou Span']]

def statistics_dfloaded(df):
    # Calculate indicators
    average_volume = df['volume'].mean()
    volatility = calculate_volatility(df)
    retracement_indices = calc_retracement_index(df)
    drift_rate = calculate_drift(df)
    average_up, average_down = calc_wave(df)
    moving_averages = calculate_moving_averages(df)
    rsi = calculate_rsi(df)
    macd = calculate_macd(df)
    bollinger_bands = calculate_bollinger_bands(df)
    fibonacci_levels = calculate_fibonacci_retracement(df)
    parabolic_sar = calculate_parabolic_sar(df)
    adl = calculate_adl(df)
    cmf = calculate_cmf(df)
    obv = calculate_obv(df)
    atr = calculate_atr(df)
    roc = calculate_roc(df)
    cci = calculate_cci(df)
    macd_histogram = calculate_macd_histogram(df)
    wma = calculate_wma(df)
    ichimoku = calculate_ichimoku(df)


    results = {
        'average_volume': average_volume,
        'volatility': volatility,
        'retracement_indices': retracement_indices,
        'drift_rate': drift_rate,
        'average_up': average_up,
        'average_down': average_down,
        'moving_averages': moving_averages.iloc[-1].to_dict(),  # Latest values
        'rsi': rsi,
        'macd': macd.iloc[-1].to_dict(),  # Latest values
        'bollinger_bands': bollinger_bands.iloc[-1].to_dict(),  # Latest values
        'fibonacci_levels': fibonacci_levels,
        'parabolic_sar': parabolic_sar.iloc[-1],  # Latest value
        'Accumulation/Distribution Line': adl.iloc[-1],  # Latest value
        'Chaikin Money Flow': cmf.iloc[-1],  # Latest value
        'On-Balance Volume': obv.iloc[-1],  # Latest value
        'Average True Range': atr.iloc[-1],  # Latest value
        'Rate of Change': roc.iloc[-1],  # Latest value
        'Commodity Channel Index': cci.iloc[-1],  # Latest value
        'MACD Histogram': macd_histogram.iloc[-1],  # Latest value
        'Weighted Moving Average': wma.iloc[-1],  # Latest value
        'Ichimoku Cloud': ichimoku.iloc[-1].to_dict(),  # Latest values
    }

    return  results

def statistics(coin, start, end, timeframe):
    # Initialize the client
    exchange = ccxt.binance()  # Replace 'binance' with your preferred exchange if necessary
    util = utilities(exchange)

    # Fetch OHLCV data
    df, _ = util.fetch_ohlcv(coin, timeframe, start, end)
    print(f'returned {len(df)} candles, check if that corresponds to requested time interval {start}->{end} expressed in {timeframe}')

    # Calculate indicators
    average_volume = df['volume'].mean()
    volatility = calculate_volatility(df)
    retracement_indices = calc_retracement_index(df)
    drift_rate = calculate_drift(df)
    average_up, average_down = calc_wave(df)
    moving_averages = calculate_moving_averages(df)
    rsi = calculate_rsi(df)
    macd = calculate_macd(df)
    bollinger_bands = calculate_bollinger_bands(df)
    fibonacci_levels = calculate_fibonacci_retracement(df)
    parabolic_sar = calculate_parabolic_sar(df)
    adl = calculate_adl(df)
    cmf = calculate_cmf(df)
    obv = calculate_obv(df)
    atr = calculate_atr(df)
    roc = calculate_roc(df)
    cci = calculate_cci(df)
    macd_histogram = calculate_macd_histogram(df)
    wma = calculate_wma(df)
    ichimoku = calculate_ichimoku(df)

    info = {
        'coin': coin,
        'time_interval': f'{start}->{end}',
        'timeframe': timeframe,
    }
    results = {
        'average_volume': average_volume,
        'volatility': volatility,
        'retracement_indices': retracement_indices,
        'drift_rate': drift_rate,
        'average_up': average_up,
        'average_down': average_down,
        'moving_averages': moving_averages.iloc[-1].to_dict(),  # Latest values
        'rsi': rsi,
        'macd': macd.iloc[-1].to_dict(),  # Latest values
        'bollinger_bands': bollinger_bands.iloc[-1].to_dict(),  # Latest values
        'fibonacci_levels': fibonacci_levels,
        'parabolic_sar': parabolic_sar.iloc[-1],  # Latest value
        'Accumulation/Distribution Line': adl.iloc[-1],  # Latest value
        'Chaikin Money Flow': cmf.iloc[-1],  # Latest value
        'On-Balance Volume': obv.iloc[-1],  # Latest value
        'Average True Range': atr.iloc[-1],  # Latest value
        'Rate of Change': roc.iloc[-1],  # Latest value
        'Commodity Channel Index': cci.iloc[-1],  # Latest value
        'MACD Histogram': macd_histogram.iloc[-1],  # Latest value
        'Weighted Moving Average': wma.iloc[-1],  # Latest value
        'Ichimoku Cloud': ichimoku.iloc[-1].to_dict(),  # Latest values
    }

    return info, results

def print_statistics(info, results, exchange_name='binance'):
    """
    Prints the statistics in a formatted box with dynamic borders.

    Args:
        results (dict): Dictionary containing the statistical results.
        info (dict): Dictionary containing additional information such as coin, time interval, and timeframe.
        exchange_name (str): Name of the exchange used.
    """

    def get_max_length(data):
        """
        Calculate the maximum length of the text to ensure the border fits.
        """
        max_length = max(len(str(data)))
        if isinstance(data, dict):
            for sub_key, sub_value in data.items():
                max_length = max(max_length, len(str(sub_key)), len(str(sub_value)))
        return max_length

    # Collect all the text to determine the maximum length needed for the border
    max_length = max(
        len(f"Coin: {info['coin']}"),
        len(f"Time Interval: {info['time_interval']}"),
        len(f"Exchange Used: {exchange_name}"),
        len(f"Timeframe Used: {info['timeframe']}")
    )

    # Check each result item
    for key, value in results.items():
        if isinstance(value, dict):
            max_length = max(max_length, len(f"{key}:"))
            for sub_key, sub_value in value.items():
                max_length = max(max_length, len(f"  {sub_key}: {sub_value}"))
        else:
            max_length = max(max_length, len(f"{key}: {value}"))

    # Create the border
    border = "+" + "-" * (max_length + 2) + "+"

    def print_line(line):
        """Print a single line inside the box."""
        print(f"| {line:<{max_length}} |")


    # Print the top border
    print(border)

    # Print header information
    print_line(f"Coin: {info['coin']}")
    print_line(f"Time Interval: {info['time_interval']}")
    print_line(f"Exchange Used: {exchange_name}")
    print_line(f"Timeframe Used: {info['timeframe']}")

    # Print separator
    print(border)

    # Print each attribute
    for key, value in results.items():
        if isinstance(value, dict):
            print_line(f"{key}:")
            for sub_key, sub_value in value.items():
                print_line(f"  {sub_key}: {sub_value}")
        else:
            print_line(f"{key}: {value}")
        print(border)

# info, result = statistics('BTC/USDT', start='2024-06-01T00:00:00Z', end='2024-07-01T00:00:00Z', timeframe='1h')
# print_statistics(info, result)


# Example usage
# Assume `historical_candles` is a DataFrame with your historical candle data
# historical_candles = pd.DataFrame(data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
# roi_target = 0.05  # 5% ROI target
# score = calculate_roi_indicators(fetch_ohlcv('AEVO/USDT', '1m', 10), roi_target)
#
# # print(f"No retracement Position Indicator: {score}")
# print(f"retracement index = {retracement_index_new('AEVO/USDT',1,'1m')}")
# # #retracement_index('BTC/USDT',20, '15m')

def calculate_volatility(df):
    # Calculate returns
    df['return'] = df['close'].pct_change()

    # Calculate volatility (standard deviation of returns)
    df['volatility'] = df['return'].rolling(window=2).std()

    # Drop NaN values
    df = df.dropna(subset=['volatility'])

    # Calculate mean, highest, lowest, and mode of volatility
    mean_volatility = df['volatility'].mean()
    highest_volatility = df['volatility'].max()
    lowest_volatility = df['volatility'].min()
    mode_volatility = stats.mode(df['volatility'])[0]
    data = {
        'mean_volatility': mean_volatility,
        'highest_volatility': highest_volatility,
        'lowest_volatility': lowest_volatility,
        'mode_volatility': mode_volatility
    }
    return data

def calculate_indicators(df):
    # Replace these with your actual indicator functions
    return {
        'average_volume': df['volume'].mean(),
        'volatility': calculate_volatility(df),
        'retracement_indices': calc_retracement_index(df),
        'drift_rate': calculate_drift(df),
        'average_up': calculate_average_up_down_dfloaded(df)[0],
        'average_down': calculate_average_up_down_dfloaded(df)[1],
        'SMA': calculate_moving_averages(df).iloc[-1][0],
        'EMA': calculate_moving_averages(df).iloc[-1][1],
        'rsi': calculate_rsi(df),
        'MACD': calculate_macd(df),
        'FIbLevels': calculate_fibonacci_retracement(df),
        'Parabolic Sar': calculate_parabolic_sar(df).iloc[-1],
        'Accumulation/Distribution Line': calculate_adl(df).iloc[-1],
        'Chaikin Money Flow': calculate_cmf(df).iloc[-1],
        'On-Balance Volume': calculate_obv(df).iloc[-1],
        'Average True Range': calculate_atr(df).iloc[-1],
        'Rate of Change': calculate_roc(df).iloc[-1],
        'Commodity Channel Index': calculate_cci(df).iloc[-1],
        'MACD Histogram': calculate_macd_histogram(df).iloc[-1],
        'Weighted Moving Average': calculate_wma(df).iloc[-1],
        'Ichimoku Cloud': calculate_ichimoku(df).iloc[-1].to_dict(),
        'ADX': calculate_adx(df),
        'BB Bands': calculate_bollinger_bands(df).iloc[-1].to_dict()
    }

# def generate_time_interval_ranges(start, end, mode='month', number=1):
#     """
#     1)converts from TZ datetime string to DB (without TZ) datetime string
#     2)REQUIRES TZ DATETIME STRING
#     """
#     start_date = datetime.strptime(start, '%Y-%m-%dT%H:%M:%SZ')
#     end_date = datetime.strptime(end, '%Y-%m-%dT%H:%M:%SZ')
#     current_date = start_date
#     ranges = []
#     while current_date < end_date:
#         range_start = current_date
#         if mode == 'month':
#             next_date = range_start + timedelta(days=32 * number)
#             range_end = datetime(next_date.year, next_date.month, 1) - timedelta(seconds=1)
#         elif mode == 'week':
#             range_end = range_start + timedelta(weeks=number) - timedelta(seconds=1)
#         elif mode == 'day':
#             range_end = range_start + timedelta(days=number) - timedelta(seconds=1)
#         elif mode == 'hours':
#             range_end = range_start + timedelta(hours=number) - timedelta(seconds=1)
#         else:
#             raise ValueError("/UiUiTheAnalyser/generate_time_interval_ranges: Error: Invalid mode. Choose 'month', 'week', 'day', or 'hours'.")
#         range_end = min(range_end, end_date)
#         ranges.append((range_start.isoformat() + 'Z', range_end.isoformat() + 'Z'))
#         current_date = range_end + timedelta(seconds=1)
#
#     db_formatted_ranges = []
#     for range in ranges:
#         start = range[0].replace('T', ' ').replace('59Z', '00').replace('Z', '')
#         end = range[1].replace('T', ' ').replace('59Z', '00').replace('Z', '')
#         db_formatted_ranges.append((start, end))
#     return db_formatted_ranges

def check_available_symbols():
    exchange = ccxt.binance()
    markets = exchange.load_markets()
    spot_symbols = [symbol for symbol in markets if (markets[symbol]['spot'] and '/USDT' not in symbol and '/EUR' not in symbol and '/USDC' not in symbol and '/FDUSD' not in symbol and '/TUSD' not in symbol and '/USDS' not in symbol and '/BUSD' not in symbol)]
    print(f"Available Spot Trading Pairs on Binance: {len(spot_symbols)}")
    for symbol in spot_symbols:
        print(symbol)

def generate_time_interval_ranges(start, end, mode='month', number=1):
    """
    1) Converts from TZ datetime string to DB (without TZ) datetime string
    2) REQUIRES TZ DATETIME STRING
    """
    start_date = datetime.strptime(start, '%Y-%m-%dT%H:%M:%SZ')
    end_date = datetime.strptime(end, '%Y-%m-%dT%H:%M:%SZ')
    current_date = start_date
    ranges = []

    while current_date < end_date:
        range_start = current_date
        if mode == 'month':
            next_date = range_start + timedelta(days=32 * number)
            range_end = datetime(next_date.year, next_date.month, 1) - timedelta(seconds=1)
        elif mode == 'week':
            range_end = range_start + timedelta(weeks=number) - timedelta(seconds=1)
        elif mode == 'day':
            range_end = range_start + timedelta(days=number) - timedelta(seconds=1)
        elif mode == 'hour':
            range_end = range_start + timedelta(hours=number) - timedelta(seconds=1)
        elif mode == 'minute':
            range_end = range_start + timedelta(minutes=number) - timedelta(seconds=1)
        else:
            raise ValueError(
                "/UiUiTheAnalyser/generate_time_interval_ranges: Error: Invalid mode. Choose 'month', 'week', 'day', 'hour', or 'minute'.")
        range_end = min(range_end, end_date)
        ranges.append((range_start.isoformat() + 'Z', range_end.isoformat() + 'Z'))
        current_date = range_end + timedelta(seconds=1)

    db_formatted_ranges = []
    for range in ranges:
        start = range[0].replace('T', ' ').replace('59Z', '00').replace('Z', '')
        end = range[1].replace('T', ' ').replace('59Z', '00').replace('Z', '')
        db_formatted_ranges.append((start, end))

    return db_formatted_ranges
def split_ranges(start_date, end_date, n, mode):
    if not 'T' in str(start_date):
        start_date = str(start_date).replace(' ', 'T') + 'Z'
    if not 'T' in str(end_date):
        end_date = str(end_date).replace(' ', 'T') + 'Z'
    if end_date < start_date: raise ValueError(f"End date is before start date: [{start_date}] > [{end_date}]")
    # if not ':' in start_date:
    #     second_part = start_date.split(' ')[1]
    #     second_part.replace('-', ':')
    #     start_date = start_date.split(' ')[0] + ' ' + second_part
    # if not ':' in end_date:
    #     second_part = end_date.split(' ')[1]
    #     second_part.replace('-', ':')
    #     end_date = end_date.split(' ')[0] + ' ' + second_part
    return generate_time_interval_ranges(start=start_date, end=end_date, number=n, mode=mode)
    #re do all : to - in the time string
    # response = [(x[0].replace(':', '-'), x[1].replace(':', '-')) for x in response]
    # return response

def split_range_23(start, end):
    """
    Splits a date range into two parts: the first two-thirds and the last third.

    :param start: The start date as a string in the format 'yyyy-mm-dd hh:mm:ss'.
    :param end: The end date as a string in the format 'yyyy-mm-dd hh:mm:ss'.
    :return: A tuple containing two date ranges.
    """
    if 'T' in start:
        start = start.replace('T', ' ').split('Z')[0]
    if 'T' in end:
        end = end.replace('T', ' ').split('Z')[0]
    start_date = datetime.strptime(start, '%Y-%m-%d %H:%M:%S')
    end_date = datetime.strptime(end, '%Y-%m-%d %H:%M:%S')

    total_duration = end_date - start_date
    two_thirds_duration = total_duration * 2 / 3

    first_end_date = start_date + two_thirds_duration
    first_range = (start_date.strftime('%Y-%m-%d %H:%M:%S'), first_end_date.strftime('%Y-%m-%d %H:%M:%S'))
    second_range = (first_end_date.strftime('%Y-%m-%d %H:%M:%S'), end_date.strftime('%Y-%m-%d %H:%M:%S'))

    return first_range, second_range

def reverse_timestamp_conversion(df):
    '''
    SEPCIALIZED FOR CONVERSION FROM TIMESTAMPS THE MDFC RETURNS!!!--NOT DESINGED FOR GENERIC USE
    '''
    if df['timestamp'].dtype == 'int64':
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        # df['timestamp'] = df['timestamp'].astype(str).str.replace(':', '-')
    return df

def re_reverse_timestamp_conversion(df):
    # df['timestamp'] = df['timestamp'].astype(str)
    # hours_part = df['timestamp'].str.split(' ').str[1]
    # hours_part = hours_part.str.replace('-', ':')
    # df['timestamp'] = df['timestamp'].str.split(' ').str[0] + ' ' + hours_part
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df['timestamp'] = df['timestamp'].astype('int64') // 10 ** 6
    return df

def add_time(timestamp, n, mode):
    dt = datetime.strptime(timestamp, '%Y-%m-%d %H:%M:%S')
    if mode == 'hour':
        dt += timedelta(hours=n)
    elif mode == 'minute':
        dt += timedelta(minutes=n)
    elif mode == 'day':
        dt += timedelta(days=n)
    elif mode == 'month':
        dt += timedelta(days=30*n)  # Approximation
    elif mode == 'week':
        dt += timedelta(weeks=n)
    else:
        raise ValueError("Unsupported mode. Choose from 'hour', 'minute', 'day', 'month', or 'week'.")
    return dt.strftime('%Y-%m-%d %H:%M:%S')

def subtract_time(timestamp, n, mode):
    n=int(n)
    return_ts = False
    if isinstance(timestamp, pd.Timestamp):
        timestamp = str(timestamp)
        return_ts = True
    dt = datetime.strptime(timestamp, '%Y-%m-%d %H:%M:%S')
    if mode == 'hour':
        dt -= timedelta(hours=n)
    elif mode == 'minute':
        dt -= timedelta(minutes=n)
    elif mode == 'day':
        dt -= timedelta(days=n)
    elif mode == 'month':
        dt -= timedelta(days=30*n)  # Approximation
    elif mode == 'week':
        dt -= timedelta(weeks=n)
    else:
        raise ValueError("Unsupported mode. Choose from 'hour', 'minute', 'day', 'month', or 'week'.")
    if return_ts: return dt
    return dt.strftime('%Y-%m-%d %H:%M:%S')

import re

def parse_timeframe(tf):
    """
    Convert a timeframe like '1h', '20min', '30d', '5m' into seconds.
    Returns the number of seconds represented by the timeframe.
    """

    tf = tf.strip().lower()

    # extract number
    m = re.match(r"([0-9]*\.?[0-9]+)\s*([a-z]+)", tf)
    if not m:
        raise ValueError(f"Invalid timeframe format: '{tf}'")

    value = float(m.group(1))
    unit = m.group(2)

    # canonical units → seconds
    multipliers = {
        # seconds
        "s": 1, "sec": 1, "secs": 1, "second": 1, "seconds": 1,

        # minutes
        "m": 60, "min": 60, "mins": 60, "minute": 60, "minutes": 60,

        # hours
        "h": 3600, "hr": 3600, "hrs": 3600, "hour": 3600, "hours": 3600,

        # days
        "d": 86400, "day": 86400, "days": 86400,

        # weeks
        "w": 604800, "week": 604800, "weeks": 604800,

        # months (approx 30 days)
        "mo": 2592000, "month": 2592000, "months": 2592000,

        # years (approx 365 days)
        "y": 31536000, "yr": 31536000, "yrs": 31536000,
        "year": 31536000, "years": 31536000,
    }

    if unit not in multipliers:
        raise ValueError(f"Unknown unit '{unit}' in timeframe '{tf}'")

    return value * multipliers[unit]


def find_largest_timeframe(timeframes):
    """
    Given a list of timeframe strings, return the *largest* one.
    """
    if not timeframes:
        raise ValueError("Empty timeframe list")

    tf_seconds = [(tf, parse_timeframe(tf)) for tf in timeframes]

    # choose max by seconds
    largest = max(tf_seconds, key=lambda x: x[1])[0]
    return largest

import re



def split_timeframe(tf):
    """
    Split timeframe string into (number, normalized_unit).
    Supports s, sec, seconds; m, min, minutes; h, hour, d, day, w, week, mo, month, y, year.
    """
    tf = tf.strip().lower()

    # Extract number + unit
    match = re.match(r"([\d\.]+)\s*([a-zA-Z]+)", tf)
    if not match:
        raise ValueError(f"Invalid timeframe format: {tf}")

    n = float(match.group(1))
    u = match.group(2)

    # Normalize common variations
    unit_map = {
        "s": "second", "sec": "second", "secs": "second", "second": "second", "seconds": "second",
        "m": "minute", "min": "minute", "mins": "minute", "minute": "minute", "minutes": "minute",
        "h": "hour", "hr": "hour", "hrs": "hour", "hour": "hour", "hours": "hour",
        "d": "day", "day": "day", "days": "day",
        "w": "week", "wk": "week", "week": "week", "weeks": "week",
        "mo": "month", "mon": "month", "month": "month", "months": "month",
        "y": "year", "yr": "year", "yrs": "year", "year": "year", "years": "year"
    }

    if u not in unit_map:
        raise ValueError(f"Unknown unit: {u}")

    return n, unit_map[u]


def timeframe_to_hours(tf):
    n, unit = split_timeframe(tf)

    conv = {
        "second": 1 / 3600,
        "minute": 1 / 60,
        "hour": 1,
        "day": 24,
        "week": 24 * 7,
        "month": 24 * 30,
        "year": 24 * 365,
    }

    return n * conv[unit]


def convert_timeframe(tf, target_unit):
    """
    Convert any timeframe to a target unit:
    target_unit ∈ {"s","m","h","d","w","mo","y"}
    """
    # Normalize target unit
    tmap = {
        "s": "second",
        "m": "minute",
        "h": "hour",
        "d": "day",
        "w": "week",
        "mo": "month",
        "y": "year",
        "min": "minute",
    }

    if target_unit not in tmap:
        raise ValueError(f"Invalid target unit: {target_unit}")

    target = tmap[target_unit]

    # 1️⃣ Convert input → hours
    hours = timeframe_to_hours(tf)

    # 2️⃣ Convert hours → target unit
    hour_to_unit = {
        "second": 3600,
        "minute": 60,
        "hour": 1,
        "day": 1 / 24,
        "week": 1 / (24 * 7),
        "month": 1 / (24 * 30),
        "year": 1 / (24 * 365),
    }

    return hours * hour_to_unit[target]

def load_npz_to_df(path):
    print(f'type:{type(path)} and path: {path}')
    if path.endswith('.csv'):
        df = pd.read_csv(path)
    elif path.endswith('.npz'):
        arr = np.load(path)
        df = pd.DataFrame(arr['data'], columns=arr['columns'])
    else:
        raise ValueError(f"Unknown file type: {path}")
    #nake timestmap calumn datetime object
    if 'timestamp' in df.columns:
        df['timestamp'] = pd.to_datetime(df['timestamp'])
    else:
        warnings.warn(f"No 'timestamp' column found in {path}.")
    return df


def add_dict(dict1: dict, dict2: dict):
    """
    Merges two dictionaries into one, combining all values from both.

    Args:
    dict1 (dict): The first dictionary.
    dict2 (dict): The second dictionary.

    Returns:
    dict: A new dictionary containing all values from both input dictionaries.
    """
    merged_dict = dict1.copy()  # Start with a copy of the first dictionary
    merged_dict.update(dict2)   # Update with the second dictionary
    return merged_dict

def flatten(df):
    flattened_row = {col: df[col].tolist() for col in df.columns}
    return pd.DataFrame([flattened_row])

def get_time_difference(start, end):
    #calculate the time diffrence from start to end expressed in hours and minutes
    if not isinstance(start, str):
        start = str(start)
    if not isinstance(end, str):
        end = str(end)
    start_dt = datetime.strptime(start, '%Y-%m-%d %H:%M:%S')
    end_dt = datetime.strptime(end, '%Y-%m-%d %H:%M:%S')
    time_difference = end_dt - start_dt
    hours, remainder = divmod(time_difference.total_seconds(), 3600)
    minutes, seconds = divmod(remainder, 60)
    return f'Diff is {int(hours)} hours, {int(minutes)}'

# def concat_csv_files(filepaths, output_filepath):
#     """
#     Concatenates multiple CSV files into a single dataframe and saves it as a new CSV file.
#
#     Args:
#     filepaths (list): List of CSV file paths to concatenate.
#     output_filepath (str): The file path to save the concatenated CSV.
#
#     Returns:
#     str: The location of the saved CSV file.
#     """
#     large_df = pd.DataFrame()
#     for filepath in filepaths:
#         df = pd.read_csv(filepath)
#         print(df.head())
#         large_df = append(large_df, df)
#
#
#     large_df.to_csv(output_filepath, index=True)
#     return output_filepath


def concat_csv_files(filepaths, output_filepath):
    """
    Concatenates multiple CSV files into a single dataframe and saves it as a new CSV file.

    Args:
    filepaths (list): List of CSV file paths to concatenate.
    output_filepath (str): The file path to save the concatenated CSV.

    Returns:
    str: The location of the saved CSV file.
    """
    dataframes = []
    for filepath in filepaths:
        df = pd.read_csv(filepath)
        dataframes.append(df)

    concatenated_df = pd.concat(dataframes, ignore_index=True)
    concatenated_df.to_csv(output_filepath, index=False)

    return output_filepath

def convert_to_minutes(n, mode):
    """
    Converts the given time duration to minutes.

    :param n: The number of units.
    :param mode: The mode of time ('day', 'hour', 'week', 'month', 'minute').
    :return: The time duration in minutes.
    """
    mode_to_minutes = {
        'minute': 1,
        'hour': 60,
        'day': 60 * 24,
        'week': 60 * 24 * 7,
        'month': 60 * 24 * 30
    }

    if mode not in mode_to_minutes:
        raise ValueError(f"Invalid mode: {mode}. Choose from 'day', 'hour', 'week', 'month', 'minute'.")

    return n * mode_to_minutes[mode]

def append(df,other):
    if isinstance(other, pd.DataFrame):
        # if list(df.columns) == list(other.columns):
        if sorted(df.columns) == sorted(other.columns):
            return pd.concat([df, other], ignore_index=True)
        else:
            printc(f"Columns do not match between DataFrames. {list(df.columns)} != {list(other.columns)}", color='red')
            raise ValueError("Columns do not match between DataFrames.")
    elif isinstance(other, pd.Series):
        if list(df.columns) == list(other.index):
            return pd.concat([df, other.to_frame().T], ignore_index=True)
        else:
            raise ValueError("Columns do not match between DataFrame and Series.")
    elif isinstance(other, dict):
        return pd.concat([df, pd.DataFrame([other])], ignore_index=True)
    else:
        raise TypeError("Unsupported type for append. Only DataFrame and Series are supported.")

def check_and_update_start_date(df, start_date):
    """
    start_date <> first df timestamp
    """
    # Convert start_date to datetime
    if 'T' in start_date:start_date = start_date.replace('T', ' ').split('Z')[0]
    changed = False
    # Get the timestamp of the first row
    first_timestamp = str(df['timestamp'].iloc[0])
    # Ensure the timestamp is a string before evaluating
    # if isinstance(first_timestamp, (int, float)):
    #     first_timestamp = str(first_timestamp)
    # Compare the timestamps
    if first_timestamp != start_date:
        printc(f"First found timestamp is actually {first_timestamp}, not {start_date}, gonna start form there...", color='red')
        start_date = str(first_timestamp)
        changed = True
    return start_date, changed


#  # Replace 'binance' with your preferred exchange if necessary
# util = utilities(exchange)
# df1, _ = util.fetch_ohlcv('BTC/USDT', '1m', '2024-08-18T02:00:00Z', '2024-08-18T11:00:00Z')
# #data = pd.DataFrame(data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
# print(f"indicators : {calculate_indicators(df1)}")


# info, result = statistics('AEVO/USDT', start='2024-08-18T02:00:00Z', end='2024-08-18T11:00:00Z', timeframe='1m')
# print_statistics(info, result)
# profits = np.arange(0.25, 5.5, 0.25)
# targets = generate_combinations(profits, 0.24, n=4)
# print(targets)









# list_of_paths= []
# path1='C:/Users/james/PycharmProjects/hedging/Futures_Statistics/random/ada_crazy_nesto_analytic_predictive_clean_features_part_1.csv'
# list_of_paths.append(path1)
# path2='C:/Users/james/PycharmProjects/hedging/Futures_Statistics/random/ada_crazy_nesto_analytic_predictive_clean_features_part_2.csv'
# list_of_paths.append(path2)
# path3='C:/Users/james/PycharmProjects/hedging/Futures_Statistics/random/ada_crazy_nesto_analytic_predictive_clean_features_part_3.csv'
# list_of_paths.append(path3)
# complete_csv = concat_csv_files(list_of_paths, 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/random/ada_full_uncorrelated_excel.csv')
