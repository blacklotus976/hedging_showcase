from Futures_Statistics.secrets_config import SECRETS
import datetime

import pandas as pd
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Clients import indos_kouvalaei as indos
from Futures_Statistics.Clients.ClientReturnTypes import BASIC_RESPONSE
import pymexc
import hmac
import time
import requests
import hashlib
from typing import Union, Literal
from urllib.parse import urlencode
from pymexc import futures
api_key =  SECRETS["MEXC_MAIN_API_KEY"]  #'<MEXC_OLD_API_KEY> '
secret_key = SECRETS["MEXC_MAIN_SECRET_KEY"] #SECRETS["MEXC_OLD_SECRET_KEY"]

api_key_spyrops = SECRETS["MEXC_SPYROPS_API_KEY"]
secret_key_spyrops = SECRETS["MEXC_SPYROPS_SECRET_KEY"]
import json



class mexcClient:
    """INITIALIZER-CONSTRUCTOR"""
    def __init__(self, api_key, secret_key, webToken=None):
        self.session = futures.HTTP(api_key, secret_key)
        self.requests = requests.Session()
        self.api_key=api_key
        self.secret_key=secret_key
        self.requests.headers.update({
            "Content-Type": "application/json",})
        self.base_url = "https://contract.mexc.com"
        self.webToken = webToken
        if self.webToken is not None:
            self.orders_client = indos.IndosMXCCLient(webToken)
        else:
            self.orders_client = None

    """UTIL FUNCTION TO SIGN THE REQUEST"""
    def sign(self, timestamp: str, param_string: str) -> str:
        """
        Generates a signature for an API request using HMAC SHA256 encryption.

        :param timestamp: A string representing the timestamp of the request.
        :type timestamp: str
        :param param_string: The parameter string to be signed.
        :type param_string: str

        :return: A hexadecimal string representing the signature of the request.
        :rtype: str
        """
        query_string = self.api_key + timestamp + param_string
        signature = hmac.new(self.secret_key.encode('utf-8'), query_string.encode('utf-8'), hashlib.sha256).hexdigest()
        return signature

    def call(self, method: Union[Literal["GET"], Literal["POST"], Literal["PUT"], Literal["DELETE"]], router: str,
             *args, **kwargs) -> dict:
        """
        Makes a request to the specified HTTP method and router using the provided arguments.

        :param method: A string that represents the HTTP method(GET, POST, PUT, or DELETE) to be used.
        :type method: str
        :param router: A string that represents the API endpoint to be called.
        :type router: str
        :param *args: Variable length argument list.
        :type *args: list
        :param **kwargs: Arbitrary keyword arguments.
        :type **kwargs: dict

        :return: A dictionary containing the JSON response of the request.
        """
        if not router.startswith("/"):
            router = f"/{router}"
        # clear None values
        kwargs = {k: v for k, v in kwargs.items() if v is not None}
        for variant in ('params', 'json'):
            if kwargs.get(variant):
                kwargs[variant] = {k: v for k, v in kwargs[variant].items() if v is not None}
                if self.api_key and self.secret_key:
                    # add signature
                    timestamp = str(int(time.time() * 1000))

                    kwargs['headers'] = {
                        "Request-Time": timestamp,
                        "Signature": self.sign(timestamp, **kwargs[variant])
                    }
        response = self.requests.request(method, f"{self.base_url}{router}", *args, **kwargs)
        return response.json()



    #TODO: UPDATE TO RETRIEVE STATS AS 'side' 'margin_left' and other stuff
    def check_open_positions(self, coin):
        response = futures.HTTP(self.api_key, self.secret_key).open_positions(coin)
        if response is None:
            return BASIC_RESPONSE(False, f"At:Futures_Statistics/Clients/MXC_Client/mexcClient/check_open_positions :: No response from server")
        if response['success']:
            data = response['data']
            to_return = list()
            #position type， 1 long 2 short
            for x in data:
                if x['positionType'] == 1:
                    side = 'LONG'
                elif x['positionType'] == 2:
                    side = 'SHORT'

                temp = {'side': side, 'positionId': x['positionId'], 'symbol': x['symbol']}
                to_return.append(temp)

            return BASIC_RESPONSE(True, f"At:Futures_Statistics/Clients/MXC_Client/mexcClient/check_open_positions :: Open positions retrieved successfully", [len(response['data']), to_return])
        else:
            return BASIC_RESPONSE(False, f"At:Futures_Statistics/Clients/MXC_Client/mexcClient/check_open_positions :: Failed to retrieve open positions: {response['message']}")
        #order direction 1open long,2close short,3open short 4 close long
        # side = response['side']
        # if side == 1:
        #     side = 'LONG'
        #
        # data = {}
        # print(response)

    #CURRENTLY BASED ON INDOS-KOUVALAEI. PROSOXI
    def open_market(self, coin, leverage, vol, side='LONG', openType='Cross', position_mode='Hedge') -> BASIC_RESPONSE:
        if self.orders_client is None:
            return BASIC_RESPONSE(False, "At:Futures_Statistics/Clients/MXC_Client/mexcClient/open_market :: Orders client is not initialized due to lack of WebToken")
        if openType == 'Cross':
            openType = indos.OPEN_TYPES.CROSS
        elif openType == 'Isolated':
            openType = indos.OPEN_TYPES.ISOLATED
        else:
            return BASIC_RESPONSE(False,f"At:Futures_Statistics/Clients/MXC_Client/mexcClient/open_market :: Invalid openType, only 'Cross' or 'Isolated' are allowed. Instead, {openType} was provided")
        # if ('_USDT' not in coin) or (coin.split('_')[0] == '') or (coin.split('_')[1] == '') or len(coin.split('_USDT'))!=1:
        #     return BASIC_RESPONSE(False,f"At:Futures_Statistics/Clients/MXC_Client/mexcClient/open_market :: Invalid coin, only 'COIN_NAME'+'_'+'USDT' are allowed. Instead, {coin} was provided")
        if side == 'LONG':
            side_to_use = indos.MXC_ACTION_CODES.OPEN_LONG
        elif side == 'SHORT':
            side_to_use = indos.MXC_ACTION_CODES.OPEN_SHORT
        else:
            return BASIC_RESPONSE(False,f"At:Futures_Statistics/Clients/MXC_Client/mexcClient/open_market :: Invalid side, only 'LONG' or 'SHORT' are allowed. Instead, {side} was provided")
        if position_mode == 'Hedge':
            position_mode = indos.POSITION_MODES.HEDGE
        elif position_mode == 'OneWay':
            position_mode = indos.POSITION_MODES.ONE_WAY
        else:
            return BASIC_RESPONSE(False,f"At:Futures_Statistics/Clients/MXC_Client/mexcClient/open_market :: Invalid position_mode, only 'Hedge' or 'OneWay' are allowed. Instead, {position_mode} was provided")
        obj = {
            "symbol": coin,
            "side": side_to_use,
            "openType": openType,
            "type": indos.MXC_TYPES.MARKET_ORDER,
            "vol": vol,
            "leverage": leverage,
            "positionMode": position_mode
        }
        response = self.orders_client.place_order(obj)
        if response.success:
            return BASIC_RESPONSE(response.success, response.message, response.extra)
        else:
            return BASIC_RESPONSE(False, f"At:Futures_Statistics/Clients/MXC_Client/mexcClient/open_market :: {response.message}")

    # TODO: REview: not sure if parameters should be the same as open_market..., a lot of comments here, to be cleared out
    def close_market_by_volume(self, coin, vol, side='LONG', position_mode='Hedge', positionId=None, openType='Cross') -> BASIC_RESPONSE:
        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
        # if openType == 'Cross':
        #     openType = indos.OPEN_TYPES.CROSS
        # elif openType == 'Isolated':
        #     openType = indos.OPEN_TYPES.ISOLATED
        # else:
        #     return BASIC_RESPONSE(False,f"At:Futures_Statistics/Clients/MXC_Client/mexcClient/open_market :: Invalid openType, only 'Cross' or 'Isolated' are allowed. Instead, {openType} was provided")
        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
        # if '_USDT' not in coin or (coin.split('_')[0] == '') or (coin.split('_')[1] == '') or coin.split('_USDT')!=1:
        #     return BASIC_RESPONSE(False,f"At:Futures_Statistics/Clients/MXC_Client/mexcClient/open_market :: Invalid coin, only 'COIN_NAME'+'_'+'USDT' are allowed. Instead, {coin} was provided")
        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
        if side == 'LONG':
            side = indos.MXC_ACTION_CODES.CLOSE_LONG
        elif side == 'SHORT':
            side = indos.MXC_ACTION_CODES.CLOSE_SHORT
        else:
            return BASIC_RESPONSE(False,f"At:Futures_Statistics/Clients/MXC_Client/mexcClient/close_market_by_volumne :: Invalid side, only 'LONG' or 'SHORT' are allowed. Instead, {side} was provided")
        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
        if position_mode == 'Hedge':
            position_mode = indos.POSITION_MODES.HEDGE
        elif position_mode == 'OneWay':
            position_mode = indos.POSITION_MODES.ONE_WAY
        else:
            return BASIC_RESPONSE(False,f"At:Futures_Statistics/Clients/MXC_Client/mexcClient/close_market_by_volumne :: Invalid position_mode, only 'Hedge' or 'OneWay' are allowed. Instead, {position_mode} was provided")
        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
        obj = {
            "symbol": coin,
            "side": side,
            #"openType": openType,
            "type": indos.MXC_TYPES.MARKET_ORDER,
            "vol": vol,
            "positionMode": position_mode
        }
        # it is recommended to fill in this parameter when closing a position
        if positionId is not None:
            obj['positionId'] = positionId
        response = self.orders_client.place_order(obj)
        if response.success:
            return response
        else:
            return BASIC_RESPONSE(False, f"At:Futures_Statistics/Clients/MXC_Client/mexcClient/close_market_by_volumne :: {response.message}")

    #TODO: GREAT ACHTUUNG, TO CLOSE COMPLETELY IT TRIES TO GET OPEN MARGIN, SHALL THIS FAIL IT CLOSES BY AN EXTREME AMOUNT OF 100K (any amount above that in the position closes it completely)
    # TODO: REview: not sure if parameters should be the same as open_market...
    def close_whole_position_market(self, coin, side='LONG', position_mode='Hedge', positionId=None, volume=10, openType='Cross') -> BASIC_RESPONSE:
        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
        # if openType == 'Cross':
        #     openType = indos.OPEN_TYPES.CROSS
        # elif openType == 'Isolated':
        #     openType = indos.OPEN_TYPES.ISOLATED
        # else:
        #     return BASIC_RESPONSE(False,f"At:Futures_Statistics/Clients/MXC_Client/mexcClient/open_market :: Invalid openType, only 'Cross' or 'Isolated' are allowed. Instead, {openType} was provided")
        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
        # if '_USDT' not in coin or (coin.split('_')[0] == '') or (coin.split('_')[1] == '') or coin.split('_USDT')!=1:
        #     return BASIC_RESPONSE(False,f"At:Futures_Statistics/Clients/MXC_Client/mexcClient/open_market :: Invalid coin, only 'COIN_NAME'+'_'+'USDT' are allowed. Instead, {coin} was provided")
        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
        if side == 'LONG':
            side = indos.MXC_ACTION_CODES.CLOSE_LONG
        elif side == 'SHORT':
            side = indos.MXC_ACTION_CODES.CLOSE_SHORT
        else:
            return BASIC_RESPONSE(False,f"At:Futures_Statistics/Clients/MXC_Client/mexcClient/close_whole_position_market :: Invalid side, only 'LONG' or 'SHORT' are allowed. Instead, {side} was provided")
        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
        if position_mode == 'Hedge':
            position_mode = indos.POSITION_MODES.HEDGE
        elif position_mode == 'OneWay':
            position_mode = indos.POSITION_MODES.ONE_WAY
        else:
            return BASIC_RESPONSE(False,f"At:Futures_Statistics/Clients/MXC_Client/mexcClient/close_whole_position_market :: Invalid position_mode, only 'Hedge' or 'OneWay' are allowed. Instead, {position_mode} was provided")
        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
        #TODO: RE -DO LATER, you can close whole by declaring more volume than in position
        # volume = self.see_wallet_on_symbol(coin)
        # if volume is None:

        obj = {
            "symbol": coin,
            "side": side,
            #"openType": openType,
            "type": indos.MXC_TYPES.MARKET_ORDER,
            "vol": volume,
            "positionMode": position_mode
        }
        # it is recommended to fill in this parameter when closing a position
        if positionId is not None:
            obj['positionId'] = positionId
        response = self.orders_client.place_order(obj)
        if response.success:
            return response
        else:
            return BASIC_RESPONSE(False, f"At:Futures_Statistics/Clients/MXC_Client/mexcClient/close_whole_position_market :: {response.message}")

    #TODO: CURRENTLY WORKS AS IT IS,______________________ TO BE RETHOUGHT IN THE FUTURE
    #TODO: CURRENTLY SET TO RETURN |__ONLY__LAST__ORDER__|, TO BE CHANGED TO RETURN ALL ORDERS (MODIFICATIONS IN ANH DEPENDENCY NEEDED)
    def last_order(self, symbol=None, states=None, category=None, start_time=None, end_time=None, side=None, page_num=1, page_size=20):

        response = futures.HTTP(self.api_key, self.secret_key).history_orders(
            symbol=symbol,
            states=states,
            category=category,
            start_time=start_time,
            end_time=end_time,
            side=side,
            page_num=page_num,
            page_size=page_size
        )

        if response is not None:
            data = response['data']
            order = data['resultList'][0]
            if order['side'] == 1:
                side = 'OPEN_LONG'
            elif order['side'] == 2:
                side = 'CLOSE_SHORT'
            elif order['side'] == 3:
                side = 'OPEN_SHORT'
            elif order['side'] == 4:
                side = 'CLOSE_LONG'
            temp = {'price_executed': order['price'], 'vol_executed': order['vol'], 'side': side,
                        'executed_at': datetime.datetime.fromtimestamp(order['updateTime'] / 1000).strftime(
                            '%Y-%m-%d %H:%M:%S')}

            return BASIC_RESPONSE(True,f"" ,temp)
        else:
            return BASIC_RESPONSE(False, f"At:Futures_Statistics/Clients/MXC_Client/mexcClient/last_order :: Failed to retrieve last order: {response['message']}")

    def history_orders(self, symbol=None, states=None, category=None, start_time=None, end_time=None, side=None, page_num=1,
                   page_size=20) -> dict:
        """
        ### Get all of the user's historical orders
        #### Required permissions: Trade reading permission

        Rate limit: 20 times / 2 seconds

        https://mexcdevelop.github.io/apidocs/contract_v1_en/#get-all-of-the-user-39-s-historical-orders

        :param symbol: The name of the contract. Returns all contract parameters if not specified.
        :type symbol: str
        :param states: The order state(s) to filter by. Multiple states can be separated by ','. Defaults to None.
        :type states: str
        :param category: The order category to filter by. Defaults to None.
        :type category: int
        :param start_time: The start time of the order history to retrieve. Defaults to None.
        :type start_time: int
        :param end_time: The end time of the order history to retrieve. Defaults to None.
        :type end_time: int
        :param side: The order direction to filter by. Defaults to None.
        :type side: int
        :param page_num: The current page number. Defaults to 1.
        :type page_num: int
        :param page_size: The page size. Defaults to 20. Maximum of 100.
        :type page_size: int

        :return: A dictionary containing all of the user's historical orders.
        :rtype: dict
        """
        # return self.call("GET", "api/v1/private/order/list/history_orders",
        #                     params = dict(
        #                             symbol = symbol,
        #                             states = states,
        #                             category = category,
        #                             start_time = start_time,
        #                             end_time = end_time,
        #                             side = side,
        #                             page_num = page_num,
        #                             page_size = page_size
        #                     ))

        response = futures.HTTP(self.api_key, self.secret_key).history_orders(
            symbol=symbol,
            states=states,
            category=category,
            start_time=start_time,
            end_time=end_time,
            side=side,
            page_num=page_num,
            page_size=page_size
        )

        if response is not None:
            data = response['data']
            orders = data['resultList']


            return orders
        else:
            return None
    def ANHUSE_last_orders(self, positionId, symbol=None, states=None, category=None, start_time=None, end_time=None, side=None, page_num_set_more_than_one_to_see_more_than_20_orders=1, orders_to_fetch_till_20=5):
        # response = self.call("GET", "api/v1/private/order/list/history_orders")
        # if response['success']:
        #     data = response['data']
        #     orders = data['resultList']
        #     return orders[0]
        # else:
        response = futures.HTTP(self.api_key, self.secret_key).history_orders(symbol=symbol, states=states, category=category, start_time=start_time, end_time=end_time, side=side, page_num=page_num_set_more_than_one_to_see_more_than_20_orders, page_size=orders_to_fetch_till_20)
        # print(response)
        list_to_return = list()
        if response['success']:
            data = response['data']
            orders = data['resultList']
            for order in orders:
                if order['side'] == 1:
                    side = 'OPEN_LONG'
                elif order['side'] == 2:
                    side = 'CLOSE_SHORT'
                elif order['side'] == 3:
                    side = 'OPEN_SHORT'
                elif order['side'] == 4:
                    side = 'CLOSE_LONG'
                if order['positionId']==positionId:
                    temp = {'price_executed': order['price'], 'vol_executed': order['vol'], 'side': side, 'executed_at': datetime.datetime.fromtimestamp(order['updateTime']/1000).strftime('%Y-%m-%d %H:%M:%S')}
                    list_to_return.append(temp)
            return BASIC_RESPONSE(True, f"Orders retrieved successfully!", list_to_return)


    """GETS CURRENT FUTURE PRICE ON SUPPORTED CURRENCY -- RATE LIMIT 10 TIMES PER 1 SECOND -- USE TIME.SLEEP(1)"""
    #TODO: THIS ALSO FAILS TO USE TRADITIONAL REQUESTS, TO BE RETHOUGHT LATER
    def get_future_price(self, symbol)->[float, bool]: #WORKS
        try:
            price= float(futures.HTTP(self.api_key, self.secret_key).index_price(symbol)['data']['indexPrice'])
            return price, True
            # response = self.call("GET", f"/api/v1/contract/index_price/{symbol}", symbol)

            # response = response['data']
            # return float(response['indexPrice'])
        except Exception as e:
            # print(e)
            return None, False

    def get_last_prices(self, symbol, how_many=10, timeframe='1m'):
        if timeframe == '1m':
            converted_timeframe = 'Min1'
        elif timeframe == '5m':
            converted_timeframe = 'Min5'
        elif timeframe == '15m':
            converted_timeframe = 'Min15'
        elif timeframe == '30m':
            converted_timeframe = 'Min30'
        elif timeframe == '1h':
            converted_timeframe = 'Min60'
        candles = self.session.kline(symbol=symbol, interval=converted_timeframe)
        dataframe_With_prices = pd.DataFrame(candles['data'])
        # print(f'Data retrieved: {dataframe_With_prices.columns}')
        dataframe_With_prices['timestamp'] = pd.to_datetime(dataframe_With_prices['time'], unit='s')
        sub_df =  dataframe_With_prices.tail(how_many)
        sub_df['volume'] = sub_df['vol']
        sub_df['timestamp'] = sub_df['timestamp'].dt.strftime('%Y-%m-%d %H:%M:%S')
        return sub_df.drop(columns=['time', 'vol', 'amount', 'realOpen',  'realClose', 'realHigh',  'realLow'])


    """SEE POSITIONS HISTORY"""
    #TODO: THIS ALSO FAILS TO USE TRADITIONAL REQUESTS, TO BE RETHOUGHT LATER
    def last_position(self, symbol=None, type=None, page_num=1, page_size=20):
        params = {
            "page_num": page_num,
            "page_size": page_size
        }
        if symbol:
            params["symbol"] = symbol
        if type:
            params["type"] = type
        try:
            response = self.call("GET", "/api/v1/private/position/list/history_positions", params=params)
            response = response['data'][0]
            coin = response['symbol']
            open = response['openAvgPrice']
            close = response['closeAvgPrice']
            positionId = response['positionId']
            return BASIC_RESPONSE(True, f"Position retrieved successfully!", {'coin':coin, 'open':open, 'close':close, 'positionId':positionId})
        except Exception as e:
            response = futures.HTTP(self.api_key, self.secret_key).history_positions(symbol=symbol, type=type, page_num=page_num, page_size=page_size)
            if response['success']:
                data = response['data'][0]
                # print(data)
                coin = data['symbol']
                open = data['openAvgPrice']
                close = data['closeAvgPrice']
                dir= 'long' if data['positionType']==1 else 'short'
                positionId = data['positionId']
                return BASIC_RESPONSE(True, f"Position retrieved successfully!", {'coin':coin, 'open':open, 'close':close, 'direction':dir, 'positionId':positionId})
            else:
                return BASIC_RESPONSE(False, f"At:Futures_Statistics/Clients/MXC_Client.py/mexcClient/last_position :: Failed to retrieve positions history: {response['message']}")

    def last_n_positions(self, n, symbol=None, type=None, page_num=1, page_size=20):
        params = {
            "page_num": page_num,
            "page_size": page_size
        }
        if symbol:
            params["symbol"] = symbol
        if type:
            params["type"] = type
        # try:
        #     response = self.call("GET", "/api/v1/private/position/list/history_positions", params=params)
        #     positions = response['data'][:n]
        #     result = []
        #     for position in positions:
        #         coin = position['symbol']
        #         open = position['openAvgPrice']
        #         close = position['closeAvgPrice']
        #         positionId = position['positionId']
        #         result.append({'coin': coin, 'open': open, 'close': close, 'positionId': positionId})
        #     return BASIC_RESPONSE(True, f"{n} positions retrieved successfully!", result)
        # except Exception as e:
        client = futures.HTTP(self.api_key, self.secret_key)
        # print(client.history_orders(symbol=symbol, page_num=page_num,  page_size=page_size))
        response = client.history_positions(symbol=symbol, page_num=page_num,  page_size=page_size)
        # print(response)
        if response['success']:
            # print(response)
            positions = response['data'][:n]
            result = []
            for position in positions:
                coin = position['symbol']
                open = position['openAvgPrice']
                close = position['closeAvgPrice']
                dir = 'long' if position['positionType'] == 1 else 'short'
                positionId = position['positionId']
                opened_at = datetime.datetime.fromtimestamp(position['createTime'] / 1000).strftime('%Y-%m-%d %H:%M:%S')
                pnl = position['realised']
                result.append(
                    {'coin': coin, 'pnl':pnl, 'open': open, 'close': close, 'direction': dir, 'positionId': positionId, 'opened_at': opened_at})
            return BASIC_RESPONSE(True, f"{n} positions retrieved successfully!", extra=result)
        else:
            return BASIC_RESPONSE(False,
                                    f"At:Futures_Statistics/Clients/MXC_Client.py/mexcClient/last_n_positions :: Failed to retrieve positions history: {response['message']}")
    """ACCESSES WHOLE WALLET -- REQUIRES SIGNATURE"""
    def see_wallet(self):
        response = self.call("GET", "api/v1/private/account/assets")
        if response['success']:
            return response
        else:
            response = futures.HTTP(self.api_key, self.secret_key).assets()
            print(response)

    """ACCESSES WALLET ON REQUESTED CURRENCY -- REQUIRES SIGNATURE"""
    def see_wallet_on_symbol(self, symbol):
        response = self.call("GET", f"api/v1/private/account/asset/{symbol}")
        if response:
            # print(response)
            if response['success']:
                data = response['data']
                amount = data['cashBalance']
                # print(float(amount))
            else:
                # print("custom call failed, switching to futures")
                response = futures.HTTP(self.api_key, self.secret_key).asset(symbol)
                # print(response)


    """ GETS/SETS LEVERAGE FOR A FUTURES TRADE PAIR -- BOTH RATE LIMIT 10 TIMES PER 1 SECOND"""
    def get_leverage(self, symbol):
        response =  self.call("GET", "api/v1/private/position/leverage",
                             params=dict(
                                 symbol=symbol
                             ))
        position_type = response['data'][0]['positionType']
        data = response['data'][0]
        return float(data['leverage'])#, int(position_type)
    """ SET LEVERAGE IS CURRENTLY UNSUPPORTED, PLEASE PROCEED TO DO SO MANUALLY"""
    def set_leverage(self, symbol, lev):
        current_lev, posType = self.get_leverage(symbol)
        response = self.call("POST", "api/v1/private/position/change_leverage",
                         params=dict(
                             positionId=None,
                             leverage= lev,
                             openType=2,
                             symbol=symbol,
                             positionType=posType
                         ))
        print(response)

    """ OPEN POSITION -- DIRECTIONS: 1=OPEN LONG, 2=CLOSE SHORT, 3=OPEN SHORT, 4=CLOSE LONG"""
    """NOTE:order direction 1 open long ,2close short,3open short ,4 close long"""
    #TODO: add different call for POST REQUESTS!!!

    # def open_market(self,
    #           symbol: str,
    #           vol: float,
    #           side: int) -> dict:
    #     time.sleep(1)
    #     return self.call("POST", "api/v1/private/order/submit",
    #                         # params = dict(
    #                         #         symbol = symbol,
    #                         #         price = 0.9,
    #                         #         vol = vol,
    #                         #         side = side,
    #                         #         type = 5,
    #                         #         openType = 2,
    #                         #         positionId = None,
    #                         #         leverage = None,
    #                         #         externalOid = None,
    #                         #         stopLossPrice = None,
    #                         #         takeProfitPrice = None,
    #                         #         positionMode = None,
    #                         #         reduceOnly = None
    #                         # ))
    #                      params={
    #                          "symbol": symbol,
    #                          "price": 0.9,
    #                          "vol": vol,
    #                          "side": side,
    #                          "type": 5,
    #                          "openType": 2,
    #                          "positionId": None,
    #                          "leverage": None,
    #                          "externalOid": None,
    #                          "stopLossPrice": None,
    #                          "takeProfitPrice": None,
    #                          "positionMode": None,
    #                          "reduceOnly": None
    #                      })

    def change_risk_level(self) -> dict:
        """
        ### Switch the risk level

        https://mexcdevelop.github.io/apidocs/contract_v1_en/#switch-the-risk-level

        :return: None
        :rtype: None
        """

        return self.call("POST", "api/v1/private/account/change_risk_level")

    def orderbook(self, symbol, limit):
        response = self.call("GET", f"api/v1/contract/depth_commits/{symbol}/{limit}")
        if response['code'] == 0 and response['data']:
            aggregated_bids = []
            aggregated_asks = []
            for snapshot in response['data']:
                aggregated_bids.extend(snapshot['bids'])
                aggregated_asks.extend(snapshot['asks'])

            # Sort and deduplicate
            aggregated_bids = sorted(set(tuple(bid) for bid in aggregated_bids), key=lambda x: x[0], reverse=True)
            aggregated_asks = sorted(set(tuple(ask) for ask in aggregated_asks), key=lambda x: x[0])

            # Get the timestamp from the response
            timestamp = int(datetime.datetime.now().timestamp() * 1000)

            return {
                'bids': aggregated_bids,
                'asks': aggregated_asks,
                'timestamp': timestamp,
                'datetime': datetime.datetime.utcfromtimestamp(timestamp / 1000).isoformat(),
                'nonce': response['data'][0]['version'] if response['data'] else None
            }
        else:
            timestamp = int(datetime.datetime.now().timestamp() * 1000)
            return {
                'bids': [],
                'asks': [],
                'timestamp': timestamp,
                'datetime': datetime.datetime.utcfromtimestamp(timestamp / 1000).isoformat(),
                'nonce': None
            }

# api_key_hgv1 = SECRETS["MEXC_HGV1_API_KEY"]
# secret_key_hgv1 = SECRETS["MEXC_HGV1_SECRET_KEY"]
# web_token = SECRETS["MEXC_WEB_TOKEN_4"]
# api = mexcClient(api_key=api_key_hgv1, secret_key=secret_key_hgv1,webToken=web_token)
# print(api.get_last_prices(symbol='EIGEN_USDT', timeframe='1h', how_many=50))
# response = api.open_market('EIGEN_USDT',leverage=5,vol=1)
# response1 = api.open_market('EIGEN_USDT',leverage=5,vol=1, side='SHORT')
# response = api.close_whole_position_market(coin='EIGEN_USDT', side='LONG', volume=1)
# response1 = api.close_whole_position_market(coin='EIGEN_USDT', side='SHORT', volume=1)
# print(f'long open was {response.success} with mssg: {response.message} and open short was {response1.success} with mssg: {response1.message}')

# response = api.last_n_positions(2, symbol='APT_USDT')
# print(response.message)
# print(response.extra)
# response = api.last_n_positions(symbol='APT_USDT', n=2)
# if response.success:
#     print(response.extra)
# print(response.message)
# response = api.open_market('APT_USDT', 1, 1, 'SHORT')
#
#
# api = mexcClient(api_key, secret_key, webToken=SECRETS["MEXC_WEB_TOKEN_3"])
# response = api.open_market('APT_USDT', 1, 1, 'SHORT')
# if response.success:
#     print(response.extra)
# else:
#     print(response.message)
# time.sleep(1)
# response = api.close_market_by_volume('APT_USDT', 0, side='SHORT')
# if response.success:
#     print(response.extra)
# else:
#     print(response.message)
# response = api.last_n_positions(2, symbol='APT_USDT')
# if response.success:
#     print(response.extra[0])
#     print(response.extra[1])


# api.open_market('APT_USDT', 1, 1, 'SHORT')
# time.sleep(5)
# api.close_market_by_volume('APT_USDT', 1, side='SHORT')
# response = api.ANHUSE_last_orders(positionId=622945261817562624, symbol='APT_USDT', orders_to_fetch_till_20=5)
# response = api.check_open_positions('APT_USDT')
# print(response.success)
# print(response.extra)
# print(response.message)
# print(response.extra)

# print(response.success)
# response = api.check_open_positions('APT_USDT')
# print(response.extra[1])
# positionId = response.extra[1]['data'][0]['positionId']
#
# response2 = api.check_open_positions('APT_USDT')
# print(response2.extra)
# # print(response2.extra)
# response3=api.close_market_by_volume('APT_USDT', 1, side='LONG', positionId=604388014)
# print(response3.success)
# print(response3.message)

# response = api.last_order('APT_USDT')
# print(response.extra)
# api = mexcClient(api_key, secret_key)
# print(api.get_future_price('APT_USDT'))
#
# response = api.close_whole_position_market('APT_USDT', side='LONG')
# print(response.success)
# print(api.last_order('APT_USDT'))
# response = (api.last_position('APT_USDT'))
# if response.success:
#     print(response.extra)

# response3= api.last_n_positions(2, symbol='APT_USDT')
# if response3.success:
#     print(response3.extra)
# last_position_id = response3.extra[0]['positionId']
# one_before_last_position_id = response3.extra[1]['positionId']
# response2 = (api.ANHUSE_last_orders(positionId=one_before_last_position_id, symbol='APT_USDT', orders_to_fetch_till_20=5))
# if response2.success:
#     print(response2.extra)
# response2 = (api.ANHUSE_last_orders(positionId=last_position_id, symbol='APT_USDT', orders_to_fetch_till_20=5))
# if response2.success:
#     print(response2.extra)




# api.see_wallet()
# api.see_wallet_on_symbol('USDT')


