from Futures_Statistics.secrets_config import SECRETS
from datetime import datetime
import warnings
import pandas as pd
from Futures_Statistics.Clients import MXC_Client as service
from Futures_Statistics.Wrappers import printc
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Services import MeiMeiLiveReport as meimei

console_logs = True
discord_logs = True
logger_discord = meimei.MeiMei_Informs(SECRETS["DISCORD_WEBHOOK_5"])
error_logger = meimei.MeiMei_Informs(SECRETS["DISCORD_WEBHOOK_2"])
actions_txt_filepath = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/liveRunningImplementations/actions_txt.txt'
actions_df = pd.DataFrame(columns=['coin', 'mode', 'side', 'order', 'price_of_order', 'amount', 'timestamp', 'on_account'])
positions_txt_filepath = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/liveRunningImplementations/positions_txt.txt'
positions_df = pd.DataFrame(columns=['coin', 'mode', 'case', 'net', 'on_account'])

LEVERAGE = 10
TRADING_VOLUME = 1
CONFIGURATIONS = {
    "accounts":
        [
            {
                'api_key':SECRETS["MEXC_HGV1_API_KEY"],
                'api_secret':SECRETS["MEXC_HGV1_SECRET_KEY"],
                'webToken':SECRETS["MEXC_WEB_TOKEN_4"],
                'running_configs':
                    [
                        {'id':0, 'coin': 'AVAX/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 5760, 'central_area': 10, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':1, 'coin': 'CRV/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 420, 'central_area': 10, 'mode': 'LIVE', 'minimum_amount_required_in_coin_units':0.1},
                        {'id':2, 'coin': 'CRV/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 420, 'central_area': 10, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':0.1},
                        {'id':3, 'coin': 'EIGEN/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 300, 'central_area': 40, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':4, 'coin': 'ENA/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 300, 'central_area': 5, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':5, 'coin': 'FET/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 300, 'central_area': 30, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':6, 'coin': 'INJ/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 420, 'central_area': 30, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':7, 'coin': 'IO/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 2880, 'central_area': 20, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':8, 'coin': 'LINK/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 3600, 'central_area': 20, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':9, 'coin': 'MEME/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 720, 'central_area': 30, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':10, 'coin': 'PENGU/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 720, 'central_area': 5, 'mode': 'LIVE', 'minimum_amount_required_in_coin_units':10},
                        {'id':11, 'coin': 'PENGU/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 720, 'central_area': 5, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units': 10},
                        {'id':12, 'coin': 'POPCAT/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 1440, 'central_area': 10, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':13, 'coin': 'SUI/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 660, 'central_area': 5, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':14, 'coin': 'TAO/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 360, 'central_area': 10, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':15, 'coin': 'ZIL/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 360, 'central_area': 30, 'mode': 'LIVE', 'minimum_amount_required_in_coin_units':10},
                        {'id':16, 'coin': 'ZIL/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 360, 'central_area': 30, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units': 10},

                    ],
                'running_configs_current_status':
                    [
                        {'id':0, 'coin': 'AVAX/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None },
                        {'id':1, 'coin': 'CRV/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':2, 'coin': 'CRV/USDT', 'status': 'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets': [None, None, None, None], 'short_targets': [None, None, None, None], 'open_price': None, 'active_roi':None, 'trading_volume': None },
                        {'id':3, 'coin': 'EIGEN/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':4, 'coin': 'ENA/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':5, 'coin': 'FET/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':6, 'coin': 'INJ/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':7, 'coin': 'IO/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':8, 'coin': 'LINK/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':9, 'coin': 'MEME/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':10, 'coin': 'PENGU/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':11, 'coin': 'PENGU/USDT', 'status': 'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets': [None, None, None, None],'short_targets': [None, None, None, None], 'open_price': None, 'active_roi':None, 'trading_volume': None },
                        {'id':12, 'coin': 'POPCAT/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':13, 'coin': 'SUI/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':14, 'coin': 'TAO/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':15, 'coin': 'ZIL/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':16, 'coin': 'ZIL/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None}

                    ],
            },
            {
                'api_key':SECRETS["MEXC_HGV1_API_KEY"],
                'api_secret':SECRETS["MEXC_HGV1_SECRET_KEY"],
                'webToken':SECRETS["MEXC_WEB_TOKEN_8"],
                'running_configs':
                    [
                        {'id':0, 'coin': 'AVAX/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 3600, 'central_area': 10, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':1, 'coin': 'CRV/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 600, 'central_area': 10, 'mode': 'LIVE', 'minimum_amount_required_in_coin_units':0.1},
                        {'id':2, 'coin': 'CRV/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 600, 'central_area': 10, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':0.1},
                        {'id':3, 'coin': 'EIGEN/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 300, 'central_area': 20, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':4, 'coin': 'ENA/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 600, 'central_area': 30, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':5, 'coin': 'FET/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 600, 'central_area': 30, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':6, 'coin': 'INJ/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 4320, 'central_area': 30, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':7, 'coin': 'IO/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 480, 'central_area': 40, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':8, 'coin': 'LINK/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 660, 'central_area': 30, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':9, 'coin': 'MEME/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 300, 'central_area': 40, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':10, 'coin': 'PENGU/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 360, 'central_area': 10, 'mode': 'LIVE', 'minimum_amount_required_in_coin_units':10},
                        {'id':11, 'coin': 'PENGU/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 360, 'central_area': 10, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units': 10},
                        {'id':12, 'coin': 'POPCAT/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 2880, 'central_area': 10, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':13, 'coin': 'SUI/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 660, 'central_area': 30, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':14, 'coin': 'TAO/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 2880, 'central_area': 40, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':15, 'coin': 'ZIL/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 5040, 'central_area': 30, 'mode': 'LIVE', 'minimum_amount_required_in_coin_units':10},
                        {'id':16, 'coin': 'ZIL/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 5040, 'central_area': 30, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units': 10},

                    ],
                'running_configs_current_status':
                    [
                        {'id':0, 'coin': 'AVAX/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':1, 'coin': 'CRV/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':2, 'coin': 'CRV/USDT', 'status': 'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets': [None, None, None, None], 'short_targets': [None, None, None, None], 'open_price': None, 'active_roi':None, 'trading_volume': None },
                        {'id':3, 'coin': 'EIGEN/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':4, 'coin': 'ENA/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':5, 'coin': 'FET/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':6, 'coin': 'INJ/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':7, 'coin': 'IO/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':8, 'coin': 'LINK/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':9, 'coin': 'MEME/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':10, 'coin': 'PENGU/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':11, 'coin': 'PENGU/USDT', 'status': 'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets': [None, None, None, None], 'short_targets': [None, None, None, None], 'open_price': None, 'active_roi':None, 'trading_volume': None },
                        {'id':12, 'coin': 'POPCAT/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':13, 'coin': 'SUI/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':14, 'coin': 'TAO/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':15, 'coin': 'ZIL/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':16, 'coin': 'ZIL/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None}

                    ],
            },

            {
                'api_key':SECRETS["MEXC_HGV1_API_KEY"],
                'api_secret':SECRETS["MEXC_HGV1_SECRET_KEY"],
                'webToken':SECRETS["MEXC_WEB_TOKEN_9"],
                'running_configs':
                    [
                        {'id':0, 'coin': 'AVAX/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 1440, 'central_area': 40, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':1, 'coin': 'CRV/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 2880, 'central_area': 40, 'mode': 'LIVE', 'minimum_amount_required_in_coin_units':0.1},
                        {'id':2, 'coin': 'CRV/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 2880, 'central_area': 40, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':0.1},
                        {'id':3, 'coin': 'EIGEN/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 300, 'central_area': 5, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':4, 'coin': 'ENA/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 660, 'central_area': 5, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':5, 'coin': 'FET/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 420, 'central_area': 20, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':6, 'coin': 'INJ/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 300, 'central_area': 30, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':7, 'coin': 'MEME/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 600, 'central_area': 40, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':8, 'coin': 'PENGU/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 600, 'central_area': 40, 'mode': 'LIVE', 'minimum_amount_required_in_coin_units':10},
                        {'id':9, 'coin': 'PENGU/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 600, 'central_area': 40, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units': 10},
                        {'id':10, 'coin': 'POPCAT/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 660, 'central_area': 5, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':11, 'coin': 'SUI/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 2880, 'central_area': 20, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':12, 'coin': 'TAO/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 1440, 'central_area': 30, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units':10},
                        {'id':13, 'coin': 'ZIL/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 1440, 'central_area': 10, 'mode': 'LIVE', 'minimum_amount_required_in_coin_units':10},
                        {'id':14, 'coin': 'ZIL/USDT', 'takeouts': [30, 30, 30, 10], 'look_back': 1440, 'central_area': 10, 'mode': 'SIMULATION', 'minimum_amount_required_in_coin_units': 10},

                    ],
                'running_configs_current_status':
                    [
                        {'id':0, 'coin': 'AVAX/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':1, 'coin': 'CRV/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':2, 'coin': 'CRV/USDT', 'status': 'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets': [None, None, None, None], 'short_targets': [None, None, None, None], 'open_price': None, 'active_roi':None, 'trading_volume': None },
                        {'id':3, 'coin': 'EIGEN/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':4, 'coin': 'ENA/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':5, 'coin': 'FET/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':6, 'coin': 'INJ/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':7, 'coin': 'MEME/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':8, 'coin': 'PENGU/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':9, 'coin': 'PENGU/USDT', 'status': 'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets': [None, None, None, None], 'short_targets': [None, None, None, None], 'open_price': None, 'active_roi':None, 'trading_volume': None },
                        {'id':10, 'coin': 'POPCAT/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':11, 'coin': 'SUI/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':12, 'coin': 'TAO/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':13, 'coin': 'ZIL/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None},
                        {'id':14, 'coin': 'ZIL/USDT', 'status':'not opened', 'long_targets_hit': [False, False, False, False], 'short_targets_hit': [False, False, False, False], 'long_targets':[None,None,None,None], 'short_targets':[None,None,None,None], 'open_price':None, 'active_roi':None, 'trading_volume': None}

                    ],
                                    },
         # {},
         # {},
        ]
}

def get_configs():return LEVERAGE, TRADING_VOLUME, CONFIGURATIONS

def append_to_file(filename, line):
    """
    Appends a line to a text file. If the file does not exist, it creates it.

    :param filename: Name of the file to append to (e.g., 'output.txt').
    :param line: A string to append to the file.
    """
    with open(filename, 'a') as file:  # Open in append mode ('a')
        file.write(line + '\n')  # Write the line followed by a newline character
def log_action(current_setup, side, order, price_of_order, amount, filepath=actions_txt_filepath, time=None, actions_df=actions_df):
    obj = {
        'coin' :current_setup.coin,
        'mode' :current_setup.mode,
        'side' :order,
        'order' :order,
        'price_of_order' :price_of_order,
        'amount' :amount,
        'timestamp' :time,
        'on_account': current_setup.acc_index,
    }
    actions_df = uiui.append(actions_df, obj)
    action_string = f'ACTION LOG FOR {current_setup.coin} [account:{current_setup.acc_index}] at time: {time} with MODE {current_setup.mode} TRIED TO {order} the SIDE {side} at PRICE {price_of_order} with TRADING AMOUNT {amount}'
    append_to_file(filename=filepath, line=action_string)
def log_position(current_setup, case, net, filepath=positions_txt_filepath, positions_df=positions_df):
    obj = {
        'coin': current_setup.coin,
        'mode': current_setup.mode,
        'case': case,
        'net' :net,
        'on_account': current_setup.acc_index
    }
    positions_df = uiui.append(positions_df, obj)
    position_string = f'POSITION LOG FOR {current_setup.coin} [account:{current_setup.acc_index}]: with MODE {current_setup.mode} resulted in cASE : {case} with total net: {net}'
    append_to_file(filename=filepath ,line=position_string)
def calculate_open_volume(minimum_amount_of_coin_units, current_coin_price, wanted_amount_in_usdt, desired_takeouts )->[bool, float, list]:
    # Check if the wanted amount in USDT is sufficient to open a position
    if wanted_amount_in_usdt < current_coin_price * minimum_amount_of_coin_units:
        return False, 0, desired_takeouts # Not enough USDT to open a position

    # Calculate the total volume in coin units that corresponds to the wanted USDT amount
    total_volume_in_coins = wanted_amount_in_usdt / current_coin_price
    # Round down to the nearest multiple of the minimum amount of coin units
    open_volume = (total_volume_in_coins // minimum_amount_of_coin_units) * minimum_amount_of_coin_units
    # Calculate actual takeouts based on the open volume and desired percentages
    actual_takeouts = []
    for percentage in desired_takeouts:
        takeout_amount = round(open_volume * (percentage / 100))
        actual_takeouts.append(takeout_amount)

    return True, open_volume, actual_takeouts
def custom_exit(message, current_setup=None):
    mssg = f'Custom Exit called, gonna show the current configuration (console logs), save the txts and csvs of logs (please retrieve them NESTO) and then exit\n\nExit message is: {message}'
    if current_setup is not None: mssg = f'Logs for: {current_setup.coin}\nOn Account: {current_setup.acc_index}\nWith config id: {current_setup.id}\n' + mssg
    print(f'You may use it to continue from where left of:\nConfiguration: {CONFIGURATIONS}')
    logger(mssg, color='red')
    actions_df.to_csv('actions_df.csv')
    positions_df.to_csv(f'positions_df.csv')
    exit(message)
def logger(mssg, current_setup=None, color='green'):
    if current_setup is not None: mssg = f'Logs for: {current_setup.coin}\nOn Account: {current_setup.acc_index}\nWith config id: {current_setup.id}\n' + mssg
    if console_logs:
        printc('\n ' +mssg, color=color)
    if discord_logs:
        if color == 'red':
            error_logger.send_message \
                (f'At: [{datetime.now().strftime("%d/%m/%Y, %H:%M:%S")}]:\nFrom nooh_central_v1\n```{mssg}```')
            logger_discord.send_message(f'```{mssg}```')
        else:
            logger_discord.send_message(f'At: [{datetime.now().strftime("%d/%m/%Y, %H:%M:%S")}]:\n```{mssg}```')
def client_caller(func_call, current_client):

    try:
        return func_call
    except Exception as e:
        try:
            demo_client = service.mexcClient(api_key=current_client.api_key, secret_key=current_client.secret_key, webToken=current_client.webToken)
            func_call = str(func_call).split('.')[-1]
            response = getattr(demo_client, func_call)()
        except Exception as e:
            mssg = f'ACHTUNG: Error in calling function {func_call} on client with configuration:\n\tAPI KEY: {current_client.api_key}\n\tAPI SECRET: {current_client.secret_key[0:len(current_client.secret_key ) /2 ] +'...(sensored)'}\n\tWebToken: {current_client.webToken}\nReason : {e}\nExiting, sorry...'
            logger(mssg, color='red')

            custom_exit(mssg)
def get_live_price(current_client, current_coin):
    response = client_caller(current_client.get_future_price(current_coin), current_client)
    if response[1]:
        return response[0]
    else:
        mssg = f'ACHTUNG: Error in getting live price!'

        df_with_last_prices = client_caller(
            current_client.get_last_prices(symbol=current_coin, timeframe='1m', how_many=5), current_client)
        new_last_timestamp = df_with_last_prices['timestamp'].iloc[-1]
        mssg += f'\nRequested Kline Data instead\n\tLast timestamp of available data found was {new_last_timestamp} vs current {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n'
        logger(mssg, color='red')
        warnings.warn(mssg)
        return df_with_last_prices['close'].iloc[-1]
def OPEN_HEDGE_POSITION(current_setup, current_price)->[bool ,int]:
    for side in ['LONG', 'SHORT']:
        response = client_caller(
            current_setup.client.open_market(coin=current_setup.current_coin, leverage=LEVERAGE, side=side, vol=current_setup.trading_vol,
                                       position_mode='Hedge'), current_setup.client)
        if response.success:
            orderId = response.extra['orderId']
            timestamp = response.extra['ts']
            mssg = f'{current_setup.coin}:\n\tOpened successfully!\n\tOrderId: {orderId}\n\tSide: {side}\n\tVolume: {current_setup.trading_vol}\n\tLeverage: {LEVERAGE}'
            logger(mssg, current_setup, color='blue')
            log_action(current_setup, order='OPEN', price_of_order=current_price,
                       amount=current_setup.trading_vol, time=timestamp, side=side)

        else:
            mssg = f'ACHTUNG: Position not opened for side: {side}!\n\tReason : {response.message}'
            logger(mssg,current_setup, color='red')
            warnings.warn(mssg)
            return False, 1 if side=='LONG' else 2
    return True ,0
def TERMINATE_HEDGE_POSITION(current_setup, case='not tracked', current_price=None )-> [bool ,int]:
    vol=current_setup.trading_amount
    for side in ['LONG', 'SHORT']:
        response = client_caller(
            current_setup.client.close_whole_position_market(coin=current_setup.coin, side=side.upper(), volume=vol,
                                                       position_mode='Hedge'), current_setup.client)
        if not response.success:
            mssg = f'ACHTUNG:\n\tPosition not closed!\n\tReason : {response.message}\n\tSOMEONE CHECK ON THIS IMMEDIATELY!!!'
            logger(mssg, current_setup, color='red')
            warnings.warn(mssg)
            return False, 1 if side=='LONG' else 2
        else:
            timestamp = response.extra['ts']
            log_action(current_setup, side=side, order='CLOSE', price_of_order=current_price, amount=vol, time=timestamp)


    last_hedge_position_response = client_caller(current_setup.client.last_position(n=2, symbol=current_setup.coin), current_setup.client)
    if not last_hedge_position_response.success:
        mssg = f'ACHTUNG:\n\tError in retrieving last hedge position info!\n\tReason : {last_hedge_position_response.message}\n\tProgram will not be terminated!\n\tA dev is kindly requested to take a look at this! (we are missing also the csv/txt logs)'
        logger(mssg, current_setup, color='red')
        warnings.warn(mssg)
        return True, 0
    else:
        if len(last_hedge_position_response.extra) == 2:
            mssg = f'Last hedge position info:\n'
            for x in last_hedge_position_response.extra:
                close_price = x['close']
                side = x['direction']
                open_price = x['open']
                opened_at = x['opened_at']
                total_actual_pnl = (close_price - open_price) / open_price * 100 if side == 'LONG' else \
                                                                                                                    (open_price - close_price) / open_price * 100
                log_position(current_setup, case=case, net=total_actual_pnl)
                mssg += f'\tSide: {side}\n\t\tRoI: {total_actual_pnl}\n\t\tOpen Price: {open_price}\n\t\tClose Price: {close_price}\n\t\tOpened At: {opened_at}\n'

            logger(mssg, current_setup, color='blue')
            return True, 0
        else:
            mssg = f'Last positions called successfully but did not return 2 results but {len(last_hedge_position_response.extra)}, program will not be terminated!\nAny dev should look at this, we are missing info (-the csv/txt logs)...'
            logger(mssg, current_setup, 'red')
            warnings.warn(mssg)
            return True, 0
def CLOSE_PARTIALLY(current_setup, current_side, volume_to_close, current_price=None) -> bool:
    response = client_caller(
        current_setup.client.close_market_by_volume(coin=current_setup.coin, side=current_side.upper(), vol=volume_to_close,
                                              position_mode='Hedge'), current_setup.client)

    if response.success:
        orderId = response.extra['orderId']
        mssg = f'Partially Closed Position\n\tOrderId: {orderId}\n\tSide: {current_side}\n\tClosed Volume: {volume_to_close}\n\tLeverage: {LEVERAGE}'
        logger(mssg,current_setup, color='blue')
        timestamp = response.extra['ts']
        log_action(current_setup, side=current_side, order='CLOSE',
                   price_of_order=current_price, amount=volume_to_close, time=timestamp)
        return True
    else:
        mssg = f'ACHTUNG: Position not closed side : {current_side}!\n\tReason : {response.message}'
        logger(mssg,current_setup, color='red')
        warnings.warn(mssg)
        return False
