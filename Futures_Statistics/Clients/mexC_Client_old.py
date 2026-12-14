from Futures_Statistics.secrets_config import SECRETS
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

# Your MexC API credentials
api_key = SECRETS["MEXC_HOSTED_API_KEY"]
secret_key = SECRETS["MEXC_HOSTED_SECRET_KEY"]

class MexCCLIENT_HOSTED():
    def __init__(self, api_key, api_secret):
        self.api_key = api_key
        self.api_secret = api_secret
        self.session = futures.HTTP(api_key=api_key, api_secret=secret_key)

    def get_future_price(self, symbol):
        try:
            response = self.session.ticker(symbol)
            #response = self.session.fair_price(symbol)
            #print(response)
            response = response['data']

            return response['lastPrice']
        except Exception as e:
            print("Error occurred while fetching futures price:", e)
            return None

    def get_wallet_balance_on_symbol(self, symbol):
        try:
            response = self.session.asset(symbol)
            # response = self.session.asset(symbol)
            return response
        except Exception as e:
            print("Error occurred while fetching wallet balance for {}: {}".format(symbol, e))
            return None

    def get_wallet_balance(self):
        try:
            response = self.session.asset()
            return response
        except Exception as e:
            print("Error occurred while fetching wallet balance for {}: {}".format( e))
            return None


def ping_server():
    url = 'https://contract.mexc.com/api/v1/contract/ping'
    response = requests.get(url)
    if response.status_code == 200:
        data = response.json().get('data')
        return data
    else:
        print("Failed to ping server.")
        return None


#TODO: THIS PRIVATE SHOULD BE THE LAST TO USE OFFICIALLY, FOR SECURITY REASONS
class MexcPrivate():

    def __init__(self, api_key, api_secret):
        self.api_key = api_key
        self.api_secret = api_secret
        self.session = requests.Session()
        self.server_time = None  # Initialize server_time attribute

    def print_login_request(self):
        req_time = str(int(time.time() * 1000))

        signature = self.sign(req_time)

        payload = {
            "channel": "rs.login",
            "data": "success",
            "ts": req_time,
            "method": "login",
            "param": {
                "apiKey": api_key,
                "reqTime": req_time,
                "signature": signature
            }
        }

        login_url = 'https://contract.mexc.com/api/v1/private/rs/login'

        request_info = {
            'url': login_url,
            'method': 'POST',
            'headers': {'Content-Type': 'application/json'},
            'json': payload
        }

        print("Request Info:")
        print(json.dumps(request_info, indent=4))
    def login(self):
        req_time =self.generate_req_time()

        signature = self.sign(req_time)

        payload = {
            "channel": "rs.login",
            "data": "success",
            "ts": req_time,
            "method": "login",
            "param": {
                "apiKey": self.api_key,
                "reqTime": req_time,
                "signature": signature
            }
        }

        payload = {
            "channel": "rs.login",
            "data": "success",
            "ts": "1587442022003",
            "method": "login",
            "param": {
                "apiKey": "apiKey",
                "reqTime": "reqTime",
                "signature": "signature"
            }
        }

        login_url = 'https://contract.mexc.com/api/v1/private/rs/login'

        response = self.session.post(login_url, json=payload)
        print(response)
        print("Login response:", response.text)

        if response.status_code == 200:
            try:
                self.server_time = int(response.json().get('data', {}).get('ts'))  # Set server time after login
                return True
            except:
                print("not too well after all")
        else:
            print("Failed to log in:", response.text)
            return False

    def generate_req_time(self):
        # Get the current time in seconds
        current_time_seconds = time.time()

        # Convert seconds to milliseconds
        req_time_milliseconds = int(current_time_seconds * 1000)

        return str(req_time_milliseconds)
    def sign(self, req_time):
        str_to_sign = f"{self.api_key}{req_time}"
        signature = hmac.new(self.api_secret.encode(), str_to_sign.encode(), hashlib.sha256).hexdigest()
        return signature
    def generate_headers(self):
        headers = {
            'Content-Type': 'application/json',
            'ACCESS-KEY': self.api_key,
            'ACCESS-SIGN': '',  # This will be filled later when needed
            'ACCESS-TIMESTAMP': str(self.server_time),  # Use server time here
            'ACCEPT': 'application/json',
        }
        return headers

    def get_future_price(self, symbol):
        url = f'https://contract.mexc.com/api/v1/contract/fair_price/{symbol}'
        response = self.session.get(url, headers=self.generate_headers())
        if response.status_code == 200:
            response_data = response.json()
            fair_price = response_data.get('data', {}).get('fairPrice')
            if fair_price is not None:
                return fair_price
            else:
                print("Failed to get fair price from response data.")
                return None
        else:
            print("Failed to get future price.")
            return None

    def get_wallet_info(self):
        url = 'https://contract.mexc.com/api/v1/private/account/assets'
        response = self.session.get(url, headers=self.generate_headers())
        if response.status_code == 200:
            return response.json()['data']
        else:
            print("Failed to get wallet information:", response.text)
            return None


class MexcPublic():
    def get_future_price(symbol):
            url = f'https://contract.mexc.com/api/v1/contract/fair_price/{symbol}'
            response = requests.get(url)
            if response.status_code == 200:
                response = response.json()
                data = response['data']
                return data['fairPrice']
            else:
                print("Failed to get future price.")
                return None

#TODO: BELOW FOLLOW TESTS IN FORM OF MAIN
def main():
    myClient= MexcPublic
    server_time = ping_server()
    if server_time:
        print("Server time:", server_time)
        future_price = myClient.get_future_price('AEVO_USDT')
        if future_price:
            print("Future price:", future_price)

def main2():

    client = MexcPrivate(api_key, secret_key)
    client.print_login_request()
    if client.login():
        future_price = client.get_future_price('AEVO_USDT')
        if future_price:
            print("Future price:", future_price)
        wallet_info = client.get_wallet_info()
        if wallet_info:
            print("Wallet Information:")
            print(json.dumps(wallet_info, indent=4))

def main3():
    client = MexCCLIENT_HOSTED(api_key,secret_key)
    print(client.get_future_price('AEVO_USDT'))
# main3()




