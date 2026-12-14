from Futures_Statistics.secrets_config import SECRETS
from Futures_Statistics.Clients import bybit_Client_hosted
import threading
import time
from datetime import datetime
bybit_api = bybit_Client.BybitClient(api_key=SECRETS["BYBIT_MAIN_API_KEY"], api_secret=SECRETS["BYBIT_MAIN_API_SECRET"])

coins=['AEVOUSDT']#,'ARUSDT','ICPUSDT','WIFUSDT','NEARUSDT','ONDOUSDT','TONUSDT','STXUSDT','1000XECUSDT','1000FLOKIUSDT','FTMUSDT','1000PEPEUSDT','SHIB1000USDT']
duration_minutes = 60
start_time=time.time()
duration_seconds = duration_minutes * 60

    # Run the loop
while time.time() - start_time < duration_seconds:
    price = float(bybit_api.get_future_price("AEVOUSDT"))
    print("{} -- {}".format(price, datetime.now().strftime("%H:%M:%S")))
    #print("prices at time {}".format(time.time()))
    # print("---------------------------------------------")
    # for coin in coins:
    #     price = float(bybit_api.get_future_price(coin))
    #     print("coin : {} || price : {}".format(coin,price))
    #
    # print("---------------------------------------------")


