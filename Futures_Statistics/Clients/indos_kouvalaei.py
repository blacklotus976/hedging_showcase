from Futures_Statistics.secrets_config import SECRETS
import hashlib
import json
import time
from curl_cffi import requests
from Futures_Statistics.Clients.ClientReturnTypes import BASIC_RESPONSE
class MXC_ACTION_CODES():
    OPEN_LONG = 1
    OPEN_SHORT = 3
    CLOSE_LONG = 4
    CLOSE_SHORT = 2
class MXC_TYPES():
    LIMIT_ORDER = 1
    MARKET_ORDER = 5
class OPEN_TYPES():
    CROSS = 2
    ISOLATED = 1
class POSITION_MODES():
    ONE_WAY = 2
    HEDGE = 1

class IndosMXCCLient():
    def __init__(self, WebToken):
        self.WebToken = WebToken
        print('IndosMXCCLient initialized')
        print("WebToken: ", WebToken)
        print(f"Reference side by using MXC_ACTION_CODES class...")
        print("Reference type by using MXC_TYPES class... ")
    def md5(self, value):
        return hashlib.md5(value.encode('utf-8')).hexdigest()
    def mexc_crypto(self, key, obj):
        date_now = str(int(time.time() * 1000))
        g = self.md5(key + date_now)[7:]
        s = json.dumps(obj, separators=(',', ':'))
        sign = self.md5(date_now + s + g)
        return {'time': date_now, 'sign': sign}
    def place_order(self, obj):
        url = 'https://futures.mexc.com/api/v1/private/order/create'
        signature = self.mexc_crypto(self.WebToken, obj)
        headers = {
            'Content-Type': 'application/json',
            'x-mxc-sign': signature['sign'],
            'x-mxc-nonce': signature['time'],
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36',
            'Authorization': self.WebToken
        }
        response = requests.post(url, headers=headers, json=obj)
        response = response.json()

        if response['success']:

            data = response['data']
            order_id = data['orderId']
            timestamp = data['ts']
            return BASIC_RESPONSE(True, f"Successfully executed order", {'orderId': order_id, 'timestamp': timestamp})
        else:
            return BASIC_RESPONSE(False, f"Failed to execute order: "+ response['message'])


# key = SECRETS["MEXC_WEB_TOKEN_5"]
# api = IndosMXCCLient(key)
# obj_open_long = {
#     "symbol": "APT_USDT",
#     "side": MXC_ACTION_CODES.CLOSE_SHORT,
#     "openType": 2,
#     "type": MXC_TYPES.MARKET_ORDER,
#     "vol": 1000,
#     "leverage": 1,
#     "positionMode": 1
# }
# response = api.place_order(obj_open_long)
# print(response.message)