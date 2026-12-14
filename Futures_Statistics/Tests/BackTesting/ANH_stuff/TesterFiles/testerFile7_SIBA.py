from Futures_Statistics.secrets_config import SECRETS
from Futures_Statistics.Tests.BackTesting.ANH_stuff import ENHsharedTests
from Futures_Statistics.Clients import binance_Client, mexC_Client_old

""" THIS FILE IS USED TO RUN SIMULATIONS"""
"""HERE BLACKLOTOUS' API KEY IS BEING USED"""
bybit_api = bybit_Client.BybitClient(api_key=SECRETS["BYBIT_MAIN_API_KEY"], api_secret=SECRETS["BYBIT_MAIN_API_SECRET"])
bybit_api_spy = bybit_Client.BybitClient(api_key=SECRETS["BYBIT_SPY_API_KEY"], api_secret=SECRETS["BYBIT_SPY_API_SECRET"])
bybit_api_nestor = bybit_Client.BybitClient(api_key=SECRETS["BYBIT_NESTOR_API_KEY"], api_secret=SECRETS["BYBIT_NESTOR_API_SECRET"])
binapi = binance_Client
mexc_api = mexC_Client_old.MexCCLIENT_HOSTED(SECRETS["MEXC_HOSTED_API_KEY"],SECRETS["MEXC_HOSTED_SECRET_KEY"])
# ENHsharedTests.ENH_EEA_dynamic5(bybit_api, 'AEVOUSDT',20, 20*2*0.01, 7)
ENHsharedTests.ANH_signalIndicator(bybit_api_nestor, 'AEVOUSDT', 'AEVO/USDT', [75, 25, 0, 0], 30, fees=30 * 2 * 0.01, minD=10, minP=14, maxL=3, duration_hours=9)
