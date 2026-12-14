import ccxt
import datetime
import time
import sys
def fetch_historical_data(symbol, timeframe, days):
    # Initialize the exchange
    exchange = ccxt.bybit()
    now = datetime.datetime.now()
    past_days = now - datetime.timedelta(days=days)

    # Convert 'since' timestamp to milliseconds
    since_ms = int(past_days.timestamp() * 1000)

    # Fetch OHLCV (Open, High, Low, Close, Volume) data
    # analysis:
    open_list = list()
    close_list = list()
    high_list = list()
    low_list = list()
    for batch_candle_coounter in range(100):  # ORIGINALLY 100

        # ohlcv = exchange.fetch_ohlcv(coin_name, '30m', exchange.parse8601(start_date), exchange.milliseconds())

        time.sleep(0.1)
        ohlcv = exchange.fetch_ohlcv(symbol, timeframe, exchange.parse8601(since_ms), limit=1000)
        print("candles checked ={}".format(len(ohlcv)))
        for price in ohlcv:
            close_list.append(float(price[4]))
            open_list.append(float(price[1]))
            high_list.append(float(price[2]))
            low_list.append(float(price[3]))


    #print(close_list)
    output_file = "C:/Users/gbakas/Desktop/nonos.txt"
    with open(output_file, "w") as output_file:
    #     # Redirect the standard output to the file
            sys.stdout = output_file
            print("open -- close -- high -- low")
            for i in range(len(close_list)):
                print("{} -- {} -- {} -- {}".format(open_list[i],close_list[i],high_list[i],low_list[i]))
    return None

fetch_historical_data('AEVO/USDT','3m',5)