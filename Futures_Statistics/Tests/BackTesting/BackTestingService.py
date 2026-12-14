import ccxt
import time
from datetime import datetime, timedelta
import pandas as pd
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)
import sqlite3
import yfinance as yf
from tqdm import tqdm

from ib_insync import *



class utilities():
    def __init__(self, exchange=None):
        self.exchange = exchange

        if type(exchange) == type(str):
            exchange_class = getattr(ccxt, self.exchange)
            self.exchange = exchange_class({
                'enableRateLimit': True,  # required by the Manual
            })

    def convert_months_to_start_date(self, past_months):
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=30 * past_months)
        return start_date.strftime('%Y-%m-%d')

    def fetch_ohlcv(self, symbol, timeframe, start_date, end_date, limit=1000, max_candles=None):
        if self.exchange is None:
            raise ValueError('Exchange is not set and required for CryptoData')

        """
        Fetch OHLCV data from an exchange using ccxt.

        Parameters:
        - symbol: str, trading pair symbol (e.g., 'BTC/USDT')
        - timeframe: str, time frame for the candles (e.g., '1m', '3m', '1h', etc.)
        - start_date: str, start date in 'YYYY-MM-DDTHH:MM:SSZ' format
        - end_date: str, end date in 'YYYY-MM-DDTHH:MM:SSZ' format
        - limit: int, maximum number of candles per fetch

        Returns:
        - df: pandas DataFrame, collected OHLCV data
        """
        is_first=True
        # Determine the number of candles to fetch based on the timeframe
        if timeframe.endswith('m'):
            minutes = int(timeframe[:-1])
            candle_count = (pd.to_datetime(end_date) - pd.to_datetime(start_date)).total_seconds() / (60 * minutes)
        elif timeframe.endswith('h'):
            hours = int(timeframe[:-1])
            candle_count = (pd.to_datetime(end_date) - pd.to_datetime(start_date)).total_seconds() / (3600 * hours)
        elif timeframe.endswith('d'):
            days = int(timeframe[:-1])
            candle_count = (pd.to_datetime(end_date) - pd.to_datetime(start_date)).total_seconds() / (86400 * days)
        else:
            raise ValueError(f"Unsupported timeframe: {timeframe}")

        # Convert dates to milliseconds
        start_timestamp = self.exchange.parse8601(start_date)
        all_ohlcv = []
        since = start_timestamp
        fetched_candles = 0
        with tqdm(total=candle_count-1 , desc="Fetching OHLCV data") as pbar:

            while fetched_candles < candle_count:
                if max_candles is not None:
                    if max_candles >= 0:
                        if len(all_ohlcv) > max_candles:
                            return pd.DataFrame(all_ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close',
                                                                    'volume']), all_ohlcv
                # Calculate how many candles are needed from the current `since` timestamp
                candles_needed = int(candle_count - fetched_candles)
                candles_to_fetch = min(candles_needed, limit)
                try:
                    ohlcv = self.exchange.fetch_ohlcv(symbol, timeframe, since, candles_to_fetch if candles_to_fetch > 0 else limit)
                except Exception as e:
                    print(f'fetch_ohlcv::\n\t{e}')
                    continue
                if len(ohlcv) == 0:
                    break


                candles_fetched = len(ohlcv)
                fetched_candles += candles_fetched
                pbar.update(candles_fetched)
                since = ohlcv[-1][0]
                # Avoid rate limits
                time.sleep(0.5)
                all_ohlcv.extend(ohlcv)
                # If we fetch less than 'candles_to_fetch' candles, break the loop
                if candles_fetched < candles_to_fetch:
                    break
                time.sleep(1)

        # Create DataFrame
        df = pd.DataFrame(all_ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        if df is None or all_ohlcv is None:
            exit("error with exchange or symbol name")

        return df, all_ohlcv

    import time
    import pandas as pd
    from tqdm import tqdm

    def fetch_trades(self, symbol, start_date, end_date,
                                   request_timeframe='1h',
                                   custom_limit=1000):
        """
        Fetch trades by stepping through time range in increments of request_timeframe,
        fetching up to custom_limit trades per step, then aggregate to aggregate_timeframe.

        Note: This does NOT paginate within each window. If more than custom_limit trades
        occur in a window, some trades will be missed.

        Parameters:
        - symbol: str, trading pair symbol, e.g., 'BTC/USDT'
        - start_date: str, ISO8601 start date, e.g., '2023-01-01T00:00:00Z'
        - end_date: str, ISO8601 end date
        - aggregate_timeframe: str, pandas resample timeframe, e.g., '1H', '5T'
        - request_timeframe: str, fetch window size, e.g., '1h', '15m'
        - custom_limit: int, max trades per request (max 1000 for Binance)

        Returns:
        - pandas DataFrame aggregated to aggregate_timeframe
        """

        timeframe_ms_map = {
            '1m': 60 * 1000,
            '5m': 5 * 60 * 1000,
            '10m': 10*60*1000,
            '15m': 15 * 60 * 1000,
            '30m': 30 * 60 * 1000,
            '1h': 60 * 60 * 1000,
            '4h': 4 * 60 * 60 * 1000,
            '1d': 24 * 60 * 60 * 1000,
        }

        if request_timeframe not in timeframe_ms_map:
            try:
                if 'm' in request_timeframe:
                    num = int(request_timeframe.split('m')[0])
                    step_ms = num * 60 *1000
                elif 'h' in request_timeframe:
                    num = int(request_timeframe.split('h')[0])
                    step_ms = num * 60 * 60 * 1000
                elif 'd' in request_timeframe:
                    num = int(request_timeframe.split('d')[0])
                    step_ms = num *24 * 60 * 60 * 1000
                else : raise ValueError(f"Unsupported mode, try only 'h', 'm' or 'd'")
            except Exception as e:
                raise ValueError(f"Unsupported request_timeframe: {request_timeframe}./nMore on this: {e}")
        else:
            step_ms = timeframe_ms_map[request_timeframe]

        start_ts = self.exchange.parse8601(start_date)
        end_ts = self.exchange.parse8601(end_date)

        total_steps = int((end_ts - start_ts) // step_ms) + 1

        all_trades = []
        current_ts = start_ts

        pbar = tqdm(total=total_steps, desc=f"Fetching trades for {symbol}", unit="step")

        while current_ts < end_ts:
            # Calculate how many requests needed for this step
            requests_needed = (custom_limit // 1000) + (1 if custom_limit % 1000 != 0 else 0)
            since = current_ts
            trades_fetched = 0

            for _ in range(requests_needed):
                limit = min(1000, custom_limit - trades_fetched)  # max 1000 per request

                try:
                    trades = self.exchange.fetch_trades(symbol, since=since, limit=limit)
                except Exception as e:
                    print(f"Error fetching trades: {e}, retrying in 1s...")
                    time.sleep(1)
                    continue

                if not trades:
                    break

                all_trades.extend(trades)
                trades_fetched += len(trades)

                last_ts = trades[-1]['timestamp']
                since = last_ts + 1  # move since forward to avoid duplicates

                # If fewer trades than requested, no more trades available
                if len(trades) < limit:
                    break

                time.sleep(0.1)  # Respect rate limits

            current_ts += step_ms
            pbar.update(1)
            time.sleep(0.1)  # Additional delay if needed

        pbar.close()

        if not all_trades:
            print("No trades fetched.")
            return pd.DataFrame()

        df = pd.DataFrame(all_trades)
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('timestamp', inplace=True)
        return df

    @staticmethod
    def aggregate_trades(df,aggregate_timeframe='1h'):
        df['timestamp'] = pd.to_datetime(df['timestamp'])#, unit='ms')
        df.set_index('timestamp', inplace=True)

        # Determine taker side from 'info' if available, else fallback to 'side'
        if 'isBuyerMaker' in df['info'].iloc[0]:
            df['is_buyer_maker'] = df['info'].apply(lambda x: x.get('isBuyerMaker', None))
            df['taker_side'] = df['is_buyer_maker'].apply(lambda x: 'buy' if x is False else 'sell')
        else:
            df['taker_side'] = df['side']

        # Aggregate features per requested timeframe
        buy_volume = df.loc[df['taker_side'] == 'buy', 'amount'].resample(aggregate_timeframe).sum()
        sell_volume = df.loc[df['taker_side'] == 'sell', 'amount'].resample(aggregate_timeframe).sum()
        total_volume = df['amount'].resample(aggregate_timeframe).sum()
        trade_count = df['amount'].resample(aggregate_timeframe).count()
        buy_count = df.loc[df['taker_side'] == 'buy', 'amount'].resample(aggregate_timeframe).count()
        sell_count = df.loc[df['taker_side'] == 'sell', 'amount'].resample(aggregate_timeframe).count()

        vwap = (df['price'] * df['amount']).resample(aggregate_timeframe).sum() / total_volume

        price_ohlc = df['price'].resample(aggregate_timeframe).ohlc()

        imbalance = (buy_volume - sell_volume) / (total_volume + 1e-9)

        aggregated = pd.DataFrame({
            'total_volume': total_volume,
            'trade_count': trade_count,
            'buy_volume': buy_volume,
            'sell_volume': sell_volume,
            'buy_count': buy_count,
            'sell_count': sell_count,
            'trade_imbalance': imbalance,
            'vwap': vwap,
        }).join(price_ohlc)

        return aggregated

    def fetch_Yohlcv(self, symbol, timeframe, start_date, end_date, limit=1000):
        """
        Fetch OHLCV data from yfinance, breaking down into multiple requests to handle rate limits.

        Parameters:
        - symbol: str, stock/forex pair symbol (e.g., 'AAPL', 'EURUSD=X')
        - timeframe: str, time frame for the candles (e.g., '1m', '5m', '1h', '1d', etc.)
        - start_date: str, start date in 'YYYY-MM-DD' format
        - end_date: str, end date in 'YYYY-MM-DD' format
        - limit: int, maximum number of candles per fetch (optional, but handled internally by yfinance)

        Returns:
        - df: pandas DataFrame, collected OHLCV data with timestamps
        """

        # Convert the yfinance timeframe string format
        if timeframe == '1m':
            interval = '1m'
            max_duration = pd.Timedelta(days=7)  # Max 7 days for 1m data
        elif timeframe == '5m':
            interval = '5m'
            max_duration = pd.Timedelta(days=60)  # 60 days is safe for 5m
        elif timeframe == '15m':
            interval = '15m'
            max_duration = pd.Timedelta(days=60)
        elif timeframe == '30m':
            interval = '30m'
            max_duration = pd.Timedelta(days=60)
        elif timeframe == '1h':
            interval = '1h'
            max_duration = pd.Timedelta(days=730)  # 2 years for hourly data
        elif timeframe == '1d':
            interval = '1d'
            max_duration = pd.Timedelta(days=3650)  # 10 years for daily data
        else:
            raise ValueError(f"Unsupported timeframe: {timeframe}")

        # Convert string dates to pandas timestamps
        start_date = pd.to_datetime(start_date)
        end_date = pd.to_datetime(end_date)

        all_ohlcv = []  # List to accumulate data
        current_date = start_date

        # Fetch data in chunks until we reach the end date
        while current_date < end_date:
            next_chunk_end = min(current_date + max_duration, end_date)

            # Fetch the data chunk from yfinance
            df = yf.download(symbol, start=current_date, end=next_chunk_end, interval=interval)

            if df.empty:
                print(f"No data found for the period {current_date} to {next_chunk_end}")
                break

            # Reset index to get the timestamp as a column
            df = df.reset_index()

            # Rename columns to match the expected OHLCV format
            df = df.rename(columns={'Datetime': 'timestamp', 'Open': 'open', 'High': 'high',
                                    'Low': 'low', 'Close': 'close', 'Volume': 'volume'})

            # Ensure only required columns are returned
            df = df[['timestamp', 'open', 'high', 'low', 'close', 'volume']]

            # Append the data to the all_ohlcv list
            all_ohlcv.append(df)

            # Update current date for the next chunk
            current_date = next_chunk_end

            # Avoid rate limits
            time.sleep(0.5)

        # Combine all data chunks into a single DataFrame
        if all_ohlcv:
            final_df = pd.concat(all_ohlcv, ignore_index=True)
        else:
            final_df = pd.DataFrame(columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

        # Return the combined DataFrame
        return final_df

    def fetch_ohlcv_loadDB(self, symbol, timeframe, start_date, end_date, sql_path="C:/Users/james/OneDrive/Υπολογιστής/Eloris/RKW.db", limit=1000):
        try:
            conn = sqlite3.connect(sql_path)
            cursor = conn.cursor()
        except Exception as e:
            print(f"SQL Connection Error: {e}")
            return None
        try:
            # Fetch OHLCV data
            ohlcv_data, _ = self.fetch_ohlcv(symbol, timeframe, start_date, end_date)
        except Exception as e:
            print(f"Error fetching data for {symbol}: {e}")
            return None

        # Convert to pandas DataFrame
        df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        # df['timestamp'].astype(int)
        df['timestamp'] = pd.to_datetime(df['timestamp']).dt.strftime('%Y-%m-%d %H:%M:%S')

        # Insert data into the SQLite table
        for _, row in df.iterrows():
            cursor.execute('''
            INSERT INTO candle_data (coin, timeframe, open, high, low, close, volume, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (symbol, timeframe, row['open'], row['high'], row['low'], row['close'], row['volume'],
                  str(row['timestamp'])))
        # Commit after each coin's data is inserted
        conn.commit()
        conn.close()
        return ohlcv_data, _

    def fetch_ohlcv_from_db(self, symbol, timeframe, start_date, end_date,
                            sql_path="C:/Users/james/OneDrive/Υπολογιστής/Eloris/RKW.db"):
        """
        Fetch OHLCV data from SQLite database.

        Args:
            symbol (str): The symbol (coin) to fetch data for (e.g., 'BTCUSDT').
            timeframe (str): The timeframe for the data (e.g., '1m', '1h').
            start_date (str): The start date for the data fetch (format: 'YYYY-MM-DD HH:MM:SS').
            end_date (str): The end date for the data fetch (format: 'YYYY-MM-DD HH:MM:SS').
            sql_path (str): The path to the SQLite database.

        Returns:
            pd.DataFrame: A DataFrame containing the OHLCV data, or None if an error occurs.
        """

        try:
            # Connect to the SQLite database
            conn = sqlite3.connect(sql_path)
            cursor = conn.cursor()
        except Exception as e:
            print(f"SQL Connection Error: {e}")
            return None

        try:
            # Fetch data for the given symbol, timeframe, and date range
            query = f"""
                SELECT timestamp, open, high, low, close, volume
                FROM candle_data
                WHERE coin = ?
                AND timeframe = ?
                AND timestamp BETWEEN ? AND ?
                ORDER BY timestamp ASC
            """

            cursor.execute(query, (symbol, timeframe, start_date, end_date))
            data = cursor.fetchall()

            # If no data is found, return None
            if len(data) == 0:
                print(f"No data found for {symbol} from {start_date} to {end_date}.")
                return None

            # Convert the fetched data into a pandas DataFrame
            df = pd.DataFrame(data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

            # Convert 'timestamp' to datetime format
            df['timestamp'] = pd.to_datetime(df['timestamp'])

            # Close the connection to the database
            conn.close()

            return df

        except Exception as e:
            print(f"Error fetching data for {symbol}: {e}")
            return None

# util.startLoop()  # uncomment this line when in a notebook

# ib = IB()
# ib.connect('127.0.0.1', 7497, clientId=1)
#
# contract = Forex('EURUSD')
# bars = ib.reqHistoricalData(
#     contract, endDateTime='', durationStr='30 D',
#     barSizeSetting='1 hour', whatToShow='MIDPOINT', useRTH=True)
#
# # convert to pandas dataframe (pandas needs to be installed):
# df = util.df(bars)
# print(df)

# service = utilities(ccxt.binance())
# df = pd.read_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/Clients/stored_data/BTC_USDT_trades.csv')
# ag_df = utilities.aggregate_trades(df, '1h')
# print(ag_df.tail(20))
# ag_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/Clients/stored_data/BTC_USDT_aggr_trades.csv')
# trades_df, aggregated_df = service.fetch_and_aggregate_trades(symbol='BTC/USDT', request_timeframe='1m', start_date="2025-01-01T00:00:00Z", end_date="2025-01-07T00:00:00Z")
# trades_df.to_csv('collected_trades_1000_every_1m.csv')
# aggregated_df.to_csv('collected_trades_1000_every_1m_aggregated_to_1h.csv')
# df = service.fetch_Yohlcv(symbol='AAPL', timeframe='1m', start_date='2024-01-01', end_date='2024-09-20', limit=1000)

# coins = ['BTC/USDT']#, 'ETH/USDT', 'SOL/USDT']
# for coin in coins:
#     path1 = f'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/Clients/stored_data/{coin.split('/')[0]}_USDT_trades.csv'
#     trades_df, aggregated_df = service.fetch_and_aggregate_trades(symbol=coin, request_timeframe='1h', start_date="2020-12-01T00:00:00Z", end_date="2025-03-31T00:00:00Z")
#     trades_df.to_csv(path1, index=True)

# EXCHANGE = 'binance'
# '''EXCHANGE DECLARATION'''
# exchange_class = getattr(ccxt, EXCHANGE)
# exchange = exchange_class({
#     'enableRateLimit': True,  # required by the Manual
# })
# service = utilities(exchange)
# start_date = "2024-08-01T00:00:00Z"
# end_date = "2024-08-25T00:00:00Z"
# data, _ = service.fetch_ohlcv(symbol='BTC/USDT', timeframe='1m', start_date=start_date, end_date=end_date)
# print(data.tail(10))

exchange = ccxt.binance()  # Replace with your exchange

util = utilities(exchange)
list = ['HYPE/USDT',
'AI/USDT',
'XAI/USDT',
'MANTA/USDT',
'ALT/USDT',
'JUP/USDT',
'PYTH/USDT',
'RONIN/USDT',
'DYM/USDT',
'PIXEL/USDT',
'STRK/USDT',
'PORTAL/USDT',
'PDA/USDT',
'AXL/USDT',
'WIF/USDT',
'METIS/USDT',
'AEVO/USDT',
'BOME/USDT',
'ETHFI/USDT',
'ENA/USDT',
'W/USDT',
'TNSR/USDT',
'SAGA/USDT',
'TAO/USDT',
'OMNI/USDT',
'REZ/USDT',
'BB/USDT',
'NOT/USDT',
'IO/USDT',
'ZK/USDT',
'LISTA/USDT',
'ZRO/USDT',
'G/USDT',
'BANANA/USDT',
'RENDER/USDT',
'TON/USDT',
'DOGS/USDT',
'EURI/USDT',
'SLF/USDT',
'POL/USDT',
'NEIRO/USDT',
'TURBO/USDT',
'1MBABYDOGE/USDT',
'CATI/USDT',
'HMSTR/USDT',
'EIGEN/USDT',
'SCR/USDT',
'BNSOL/USDT',
'LUMIA/USDT',
'KAIA/USDT',
'COW/USDT',
'CETUS/USDT',
'PNUT/USDT',
'ACT/USDT',
'USUAL/USDT',
'THE/USDT',
'ACX/USDT',
'ORCA/USDT',
'MOVE/USDT',
'ME/USDT',
'VELODROME/USDT',
'VANA/USDT',
'1000CAT/USDT',
'PENGU/USDT',
'BIO/USDT',
'D/USDT',
'AIXBT/USDT',
'CGPT/USDT',
'COOKIE/USDT',
'S/USDT',
'SOLV/USDT',
'TRUMP/USDT',
'ANIME/USDT',
'BERA/USDT',
'1000CHEEMS/USDT',
'TST/USDT',
'LAYER/USDT',
'HEI/USDT',
'KAITO/USDT',
'SHELL/USDT',
'RED/USDT',
'GPS/USDT',
'EPIC/USDT',
'BMT/USDT',
'FORM/USDT',
'XUSD/USDT',
'NIL/USDT',
'PARTI/USDT',
'MUBARAK/USDT',
'TUT/USDT',
'BROCCOLI714/USDT',
'BANANAS31/USDT',
'GUN/USDT',
'BABY/USDT',
'ONDO/USDT',
'BIGTIME/USDT',
'VIRTUAL/USDT',
'KERNEL/USDT',
'WCT/USDT',
'HYPER/USDT',
'INIT/USDT',
'SIGN/USDT',
'STO/USDT',
'SYRUP/USDT',
'KMNO/USDT',
'SXT/USDT',
'NXPC/USDT',
'AWE/USDT',
'HAEDAL/USDT',
'USD1/USDT',
'HUMA/USDT',
'A/USDT',
'SOPH/USDT',
'RESOLV/USDT',
'HOME/USDT',
'SPK/USDT',
'NEWT/USDT',
'SAHARA/USDT',
'LA/USDT',
'ERA/USDT',
'C/USDT',
'TREE/USDT',
'A2Z/USDT',
'TOWNS/USDT',
'PROVE/USDT',
'BFUSD/USDT',
'PLUME/USDT',
'DOLO/USDT',
'MITO/USDT',
'WLFI/USDT',
'SOMI/USDT',
'OPEN/USDT',
'USDE/USDT',
'LINEA/USDT',
'HOLO/USDT',
'PUMP/USDT',
'AVNT/USDT',
'ZKC/USDT',
'SKY/USDT',
'BARD/USDT',
'0G/USDT',
'HEMI/USDT',
'XPL/USDT',
'MIRA/USDT',
'FF/USDT',
'EDEN/USDT',
'NOM/USDT',
'2Z/USDT',
'MORPHO/USDT',
'ASTER/USDT',
'WAL/USDT',
'EUL/USDT',
'ENSO/USDT',
'YB/USDT',
'ZBT/USDT',
'TURTLE/USDT',
'GIGGLE/USDT',
'F/USDT',
'KITE/USDT',
'MMT/USDT',
'SAPIEN/USDT',
'ALLO/USDT',
'BANK/USDT',
'MET/USDT',
'AT/USDT',
'KGST/USDT',
'BREV/USDT',
'币安人生/USDT',
'ZKP/USDT',
'U/USDT',
'FRAX/USDT',
'FOGO/USDT']
symbols = list
starting_date = "2024-01-01T00:00:00Z"
results = []
# for symbol in tqdm(symbols):
#     df, _ = util.fetch_ohlcv(symbol=symbol, timeframe='1m', start_date=starting_date, end_date="2025-12-31T00:00:00Z", max_candles=30*24*60)
#     if df is None or len(df)==0:
#         print(f'No data for {symbol}, skipping...')
#         continue
#
#     first_timestamp = pd.to_datetime(df['timestamp'].iloc[0], unit='ms').isoformat()
#
#     # Check if the first date in the OHLCV data is greater than the starting_date
#     if first_timestamp < starting_date:
#         print(f'Skipping {symbol} as it started trading before the specified start date. {first_timestamp} < {starting_date}')
#         continue
#
#     print(f'retrieved {len(df)} candles for {symbol}')
#     results.append((symbol, df))

# final_csv_results = []
# all_trigger_targets = [0.5,1.5,2]
# all_real_targets =[1,2,3,4,5,6,7,8,9,10,12,15,17,20,25]
# how_many_targets = [1,2,3,4,5]
# pbar = tqdm(total=len(all_trigger_targets)*len(all_real_targets)*len(how_many_targets)*len(symbols)*2, desc="Backtesting progress")
# debugs = True
# for x in symbols:
#     df, _ = util.fetch_ohlcv(symbol=x, timeframe='1m', start_date=starting_date,
#                              end_date="2025-12-31T00:00:00Z", max_candles=30 * 24 * 60)
#     print(f"Symbol: {x}")
#     print(f'Starting price: {df["close"].iloc[0]} - max up: {((df["close"].max() - df["close"].iloc[0]) / df["close"].iloc[0]) * 100:.2f}% - max down: {((df["close"].min() - df["close"].iloc[0]) / df["close"].iloc[0]) * 100:.2f}%')
#
#     for trigger in all_trigger_targets:
#         for final_target in all_real_targets:
#             for targets_count in how_many_targets:
#                 for stop_at_eq in [True, False]:
#                     if final_target <= trigger:
#                         pbar.update(1)
#                         continue
#                     dir='none'
#                     total = 0
#                     targets = [trigger +i*(final_target - trigger) / targets_count for i in range(1, targets_count+1)]
#                     if targets[0] <= trigger:
#                         pbar.update(1)
#                         continue
#                     targets_hit = [False]*targets_count
#                     open_price = df["close"].iloc[0]
#                     if debugs: print(f'simulations tarting with open price: {open_price} - targets: {targets} - stop_at_eq: {stop_at_eq}')
#                     for price in df['close'].values:
#                         change_pct = ((price - open_price) / open_price) * 100
#                         if dir == 'none':
#                             if change_pct > trigger:
#                                 dir = 'up'
#                                 total+= -change_pct
#                                 if debugs: print(f'chose side {dir} at change_pct {change_pct} with total {total} at price : {price}')
#                             elif change_pct < -trigger:
#                                 dir = 'down'
#                                 total+= change_pct
#                                 if debugs: print(f'chose side {dir} at change_pct {change_pct} with total {total} at price : {price}')
#                         else:
#                             if dir == 'up':
#
#                                 if change_pct < trigger:
#                                     if not any(targets_hit):
#                                         if stop_at_eq:
#                                             remaining = len([t for t in targets_hit if not t])
#                                             total += change_pct * remaining / targets_count
#                                             new_obj = {
#                                                 'coin':x,
#                                                 'trigger':trigger,
#                                                 'final_target':final_target,
#                                                 'targets_count':targets_count,
#                                                 'total_return':total,
#                                                 'stop_at_eq':stop_at_eq
#                                             }
#
#                                             if debugs : print(f'Hit stoploss at change_pct {change_pct}. Targets not hit: {remaining}, got : {change_pct * remaining / targets_count} clsoed with total: {total} at price : {price}')
#                                             break
#                                     else:
#                                         remaining = len([t for t in targets_hit if not t])
#                                         total += change_pct * remaining / targets_count
#                                         new_obj = {
#                                             'coin': x,
#                                             'trigger': trigger,
#                                             'final_target': final_target,
#                                             'targets_count': targets_count,
#                                             'total_return': total,
#                                             'stop_at_eq': stop_at_eq
#                                         }
#
#                                         if debugs: print(
#                                             f'Hit EQ at change_pct {change_pct}. Targets not hit: {remaining}, got : {change_pct * remaining / targets_count} clsoed with total: {total} at price : {price}')
#                                         break
#
#                                 for idx, target in enumerate(targets):
#                                     if not targets_hit[idx] and change_pct > target:
#                                         targets_hit[idx]=True
#                                         total += change_pct / targets_count
#                                         if idx == len(targets_hit):
#                                             new_obj = {
#                                                 'coin': x,
#                                                 'trigger': trigger,
#                                                 'final_target': final_target,
#                                                 'targets_count': targets_count,
#                                                 'total_return': total,
#                                                 'stop_at_eq': stop_at_eq
#                                             }
#                                             if debugs: print(f'Hit final target at change_pct {change_pct}, assumed {change_pct / targets_count} with total {total} at price : {price}')
#                                             break
#                                         else:
#                                             if debugs: print(
#                                                 f'Hit {idx}th target at change_pct {change_pct}, assumed {change_pct / targets_count} with total {total} at price : {price}')
#                             if dir == 'down':
#
#                                 if change_pct > -trigger:
#                                     if not any(targets_hit):
#                                         if stop_at_eq:
#                                             remaining = len([t for t in targets_hit if not t])
#                                             total += -change_pct * remaining / targets_count
#                                             new_obj = {
#                                                 'coin': x,
#                                                 'trigger': trigger,
#                                                 'final_target': final_target,
#                                                 'targets_count': targets_count,
#                                                 'total_return': total,
#                                                 'stop_at_eq': stop_at_eq
#                                             }
#
#                                             if debugs: print(f'Hit stoploss at change_pct {change_pct}. Targets not hit: {remaining}, got : {-change_pct * remaining / targets_count} clsoed with total: {total} at price : {price}')
#                                             break
#                                     else:
#                                         remaining = len([t for t in targets_hit if not t])
#                                         total += -change_pct * remaining / targets_count
#                                         new_obj = {
#                                             'coin': x,
#                                             'trigger': trigger,
#                                             'final_target': final_target,
#                                             'targets_count': targets_count,
#                                             'total_return': total,
#                                             'stop_at_eq': stop_at_eq
#                                         }
#
#                                         if debugs: print(
#                                             f'Hit EQ at change_pct {change_pct}. Targets not hit: {remaining}, got : {-change_pct * remaining / targets_count} clsoed with total: {total} at price : {price}')
#                                         break
#                                 for idx, target in enumerate(targets):
#                                     if not targets_hit[idx] and change_pct < -target:
#                                         targets_hit[idx]=True
#                                         total += -change_pct / targets_count
#                                         if debugs: print(
#                                             f'Hit {idx}th target at change_pct {change_pct}, assumed {-change_pct / targets_count} with total {total} at price : {price}')
#                                         if idx == len(targets_hit)-1:
#                                             new_obj = {
#                                                 'coin': x,
#                                                 'trigger': trigger,
#                                                 'final_target': final_target,
#                                                 'targets_count': targets_count,
#                                                 'total_return': total,
#                                                 'stop_at_eq': stop_at_eq
#                                             }
#                                             if debugs: print(f'Hit final target at change_pct {change_pct}, assumed {-change_pct / targets_count} with total {total} at price : {price}')
#                                             break
#
#
#
#                     remaining = len([t for t in targets_hit if not t])
#                     if dir != 'none':
#                        if remaining >0:
#                             if dir == 'up':
#                                  total += change_pct * remaining / targets_count
#                             else:
#                                  total += -change_pct * remaining / targets_count
#                             if debugs: print(f'End of data reached with open positions. Targets not hit: {remaining}, got : {(-change_pct if dir=="down" else change_pct) * remaining / targets_count} closed with total: {total} at price : {price}')
#
#                     else:
#                         total = 0
#                         if debugs: print(f'No position was opened during the simulation.')
#
#                     new_obj = {
#                         'coin': x,
#                         'trigger': trigger,
#                         'final_target': final_target,
#                         'targets_count': targets_count,
#                         'total_return': total,
#                         'stop_at_eq': stop_at_eq
#                     }
#                     print(new_obj)
#                     final_csv_results.append(new_obj)
#                     pbar.update(1)
#
# final_df = pd.DataFrame(final_csv_results)
# print(final_df)
# final_df.to_csv('new_launch_hedge_test.csv')


