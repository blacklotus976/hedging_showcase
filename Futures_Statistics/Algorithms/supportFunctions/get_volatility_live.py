from Futures_Statistics.secrets_config import SECRETS
import ccxt
import datetime
import time
import sys
from Futures_Statistics.Clients import bybit_Client_hosted
bybit_api_nestor = bybit_Client.BybitClient(api_key=SECRETS["BYBIT_NESTOR_API_KEY"], api_secret=SECRETS["BYBIT_NESTOR_API_SECRET"])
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
    start_time = time.time()  # time at now
    duration = minutes
    duration_seconds = duration * 60


    # Run the loop
    while time.time() - start_time < duration_seconds:
        price = bybit_api_nestor.get_future_price(symbol)
        if one_time_check==False:
                first_price = float(price[4])
                one_time_check = True
        high_list.append(float(price))
        print((price-first_price)/first_price * 100)



    return None

get_volatility("AEVO/USDT",20)
