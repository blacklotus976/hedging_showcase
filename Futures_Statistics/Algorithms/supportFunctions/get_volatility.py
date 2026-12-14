import ccxt
import datetime
import time
import sys
def get_volatility(symbol, minutes):
    # Initialize the exchange
    exchange = ccxt.bybit()
    now = datetime.datetime.now()
    past_minutes = now - datetime.timedelta(minutes=minutes)

    # Convert 'since' timestamp to milliseconds
    since_ms = int(past_minutes.timestamp() * 1000)

    # Fetch OHLCV (Open, High, Low, Close, Volume) data
    # analysis:
    one_time_check = False

    high_list = list()
    low_list = list()
    for batch_candle_coounter in range(100):  # ORIGINALLY 100

        # ohlcv = exchange.fetch_ohlcv(coin_name, '30m', exchange.parse8601(start_date), exchange.milliseconds())

        time.sleep(0.1)
        ohlcv = exchange.fetch_ohlcv(symbol, '1m', exchange.parse8601(since_ms), limit=1000)
        #print("candles checked ={}".format(len(ohlcv)))
        for price in ohlcv:
            if one_time_check==False:
                first_price = float(price[4])
                one_time_check = True
            high_list.append(float(price[2]))
            low_list.append(float(price[3]))
    output_file = "C:/Users/gbakas/Desktop/nestor.txt"
    with open(output_file, "w") as output_file:
        #     # Redirect the standard output to the file
        sys.stdout = output_file
        for i in range(len(high_list)):
            print("higher {} and lower {}".format( (high_list[i]-first_price)/first_price * 100 , (low_list[i]-first_price)/first_price *100 ))
        print("===========================")
        high_percentages=list()
        low_percentages = list()
        for i in range(len(high_list)):
            high_percentages.append((high_list[i]-first_price)/first_price * 100)
            low_percentages.append((low_list[i]-first_price)/first_price * 100)

        print(high_percentages)
        print(low_percentages)
    return None

get_volatility("AEVO/USDT",20)
