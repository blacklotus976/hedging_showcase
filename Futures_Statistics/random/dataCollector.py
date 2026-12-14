import time
import pandas as pd
from Futures_Statistics.Tests.BackTesting import BackTestingService
import ccxt
exchange = 'binance'
exchange_class = getattr(ccxt, exchange)
exchange = exchange_class({
    'enableRateLimit': True,  # required by the Manual
})
service = BackTestingService.utilities(exchange)
nesto_file = "dataCollector_result.txt"
'''PANDAS CONFIGURATION FOR SHOWING DATA'''
pd.set_option('display.max_rows', None)  # Show all rows
pd.set_option('display.max_columns', None)  # Show all columns
pd.set_option('display.width', None)  # Ensure that each row will be displayed fully
pd.set_option('display.colheader_justify', 'left')  # Left-align column headers
pd.set_option('display.precision', 7)  # Set precision for floating-point numbers

def create_trade_log_file(filename, comment):
    # Create or overwrite the log file with the header
    with open(filename, 'w') as file:
        file.write("Comment: "+comment+'\n\n\n')
        file.write("timestamp | open | high | low | close | volume\n")
        file.write("----------------------------------------------------------------------------------------\n")
def show_ohlcv(filename, timestamp, open_, high, low, close, volume):
    with open(filename, 'a') as file:
        file.write(f"{timestamp} | {open_} | {high} | {low} | {close} | {volume}\n")

#-----------------------------------------------------------------
"""THESE BELOW YOU CAN ADJUST"""
#-----------------------------------------------------------------

SYMBOL = 'MYRO/USDT'
TIMEFRAME = '1m'
START = '2024-05-05T00:00:00Z'
END = '2024-05-05T05:00:00Z'


create_trade_log_file(nesto_file, comment='__')
start = time.time()
panda_data, data = service.fetch_ohlcv(symbol=SYMBOL, timeframe=TIMEFRAME, start_date=START, end_date=END)
print(f"raw panda view:\n {panda_data}\n\n\n\n")
print(f"collected requested data after {time.time()-start} seconds")
print(f"collected {len(data)} candles check that if corresponds to your requested hours expressed in timeframe of {TIMEFRAME}")
print("starting pretty view in txt file, please be patient...")
start = time.time()
for candle in data:
    t, o, h, l, c, v = candle
    show_ohlcv(nesto_file, t, o, h, l, c, v)

print(f"Task ended after {time.time()-start} seconds, you can now view your .txt")


