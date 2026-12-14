from Futures_Statistics.secrets_config import SECRETS
from Futures_Statistics.Clients import bybit_Client, mexC_Client_old
from Futures_Statistics.Algorithms.mainAlgorithms import SIBEN
bybit_api = bybit_Client.BybitClient(api_key=SECRETS["BYBIT_MAIN_API_KEY"], api_secret=SECRETS["BYBIT_MAIN_API_SECRET"])
bybit_api_spy = bybit_Client.BybitClient(api_key=SECRETS["BYBIT_SPY_API_KEY"], api_secret=SECRETS["BYBIT_SPY_API_SECRET"])
mexc_api = mexC_Client_old.MexCCLIENT_HOSTED(SECRETS["MEXC_HOSTED_API_KEY"],SECRETS["MEXC_HOSTED_SECRET_KEY"])
bybit_api_nestor = bybit_Client.BybitClient(api_key=SECRETS["BYBIT_NESTOR_API_KEY"], api_secret=SECRETS["BYBIT_NESTOR_API_SECRET"])

SIBEN.SIBEN(bybit_api, 'MYROUSDT', 'MYRO/USDT',20, target_calculation='ENH_normal', fees=20*0.01*2, minP=5, minD=3, duration_hours=8, request_time=0.75)