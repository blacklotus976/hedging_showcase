from Futures_Statistics.secrets_config import SECRETS
from Futures_Statistics.Clients import bybit_Client
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
bybit_api_nestor = bybit_Client.BybitClient(api_key=SECRETS["BYBIT_NESTOR_API_KEY"], api_secret=SECRETS["BYBIT_NESTOR_API_SECRET"])
bybit_api_spy = bybit_Client.BybitClient(api_key=SECRETS["BYBIT_SPY_API_KEY"], api_secret=SECRETS["BYBIT_SPY_API_SECRET"])

#logger = MeiMeiLiveReport.MeiMei_Informs(SECRETS["DISCORD_WEBHOOK_4"])


""" THIS FILE TESTS THE VTVC. USING NESTORS' API KEY BY DEFAULT, CHANGE IT ABOVE IF YOU WANT -- AND IN THE PARAMS BELOW IF YOU CHANGE THE VARIABLES' NAME"""
coin_list = ['TRX/USDT', 'XTZ/USDT', 'RLC/USDT','JST/USDT', 'RUNE/USDT','AUDIO/USDT', 'IDEX/USDT', 'PERP/USDT','1INCH/USDT', 'LINA/USDT', 'GTC/USDT', 'KLAY/USDT']
for coin in coin_list:
    print(f"coin {coin} has retracement index : {uiui.retracement_index_new(coin, 1, '1m')}")