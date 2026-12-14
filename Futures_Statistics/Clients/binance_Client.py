import requests
import hashlib
import base64
import urllib

import json
import time
import hmac
import pymexc
from pymexc import futures
from mexcpy import MexcAPI
from urllib.parse import urlencode, quote
from collections import OrderedDict

#TODO: TEMP SOLUTION
def get_future_price(symbol):
    # Construct the URL
    url = f'https://fapi.binance.com/fapi/v1/ticker/24hr?symbol={symbol}'

    # Send GET request
    response = requests.get(url).json()
    response = response["lastPrice"]
    # {"symbol": "BTCUSDT", "priceChange": "1821.00", "priceChangePercent": "2.947", "weightedAvgPrice": "63262.80",
    #  "lastPrice": "63609.10", "lastQty": "0.022", "openPrice": "61788.10", "highPrice": "64547.90",
    #  "lowPrice": "61771.00", "volume": "249381.938", "quoteVolume": "15776600380.19", "openTime": 1714765200000,
    #  "closeTime": 1714851653079, "firstId": 4970099056, "lastId": 4973665777, "count": 3566707}


    return response

print(get_future_price('1000BONKUSDC'))