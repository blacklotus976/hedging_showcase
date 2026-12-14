from Futures_Statistics.secrets_config import SECRETS
import uuid
from Futures_Statistics.Tests.ForwardTesting.ANH_COLLECTION.F_ANH_COLLECTION import ANH_liveSimualator
from Futures_Statistics.Clients import bybit_Client_hosted as bybit_Client_hosted, MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Clients import MXC_Client

"""General Declarations"""

#Services
executable = ANH_liveSimualator(fees=0.0)
bybit_api_nestor = bybit_Client_hosted.BybitClient(api_key=SECRETS["BYBIT_NESTOR_API_KEY"], api_secret=SECRETS["BYBIT_NESTOR_API_SECRET"])
mexc_api = MXC_Client.mexcClient(SECRETS["MEXC_HOSTED_API_KEY"],SECRETS["MEXC_HOSTED_SECRET_KEY"])

#Parameters
coin='APT_USDT' #Coin to be traded, 'COIN_NAME'+''+'USDT' for Bybit, 'COIN_NAME'+'_'+'USDT' for MXC
api_to_use = mexc_api #API to be used for trading
duration_hours = 20 #Duration of the simulation in hours
leverage = 10 #Leverage to be used


targets = [0.25, 0.5, 0.75, 5.0, 5.25] #Targets to be used
takeouts = [10, 20, 30, 30, 10] #Takeouts to be used
Tvp_to_use = 4


"""Executable part"""
#Initializations (for db)
description = 'ENH_STATIC_5_SIMULATION from Future_Statistics/Tests/ForwardTesting/ANH_COLLECTION/F_ANH_COLLECTION/F_ANH_COLLECTION.py [COMMENT/NOTE] : NONE'
#generate a uuid in case the upload in db fails...
simex_unique_key = str(uuid.uuid4())
simex_id = mdfc.initialize_simex_with_retry('simulation', 'enh_static_5', 'simex_caches/f_enh_static_5', unique_key=simex_unique_key, description=description)
if simex_id: #if not none then go on with it
    print("simex succeeded")
    gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = executable.ENH_static_5(
        coin=coin, api=api_to_use, duration_in_hours=duration_hours, leverage=leverage,
        targets=targets, takeouts=takeouts, tvp=Tvp_to_use, print_statements=False, log_database=True,
        log_statements=True, simex_id=simex_id, request_time=1)
    mdfc.finalize_simex_with_retry(nett=net, gross=gross, total_trades=cases_counter,
                                   avg_pnl_per_trade=avg_profit_per_trade, avg_duration=avg_trade_duration,
                                   win_rate=win_rate, description=statistics, simex_id=simex_id)

else: #simex_id is none, we gonna use the unique_key
    print("simex failed, cached, going on with uuid")
    gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = executable.ENH_static_5(coin=coin, api=api_to_use, duration_in_hours=duration_hours, leverage=leverage,
                            targets=targets, takeouts=takeouts, tvp=Tvp_to_use,
                            print_statements=False, log_database=True, log_statements=True, unique_key=simex_unique_key, request_time=1)
    mdfc.finalize_simex_with_retry(nett=net, gross=gross, total_trades=cases_counter,
                                   avg_pnl_per_trade=avg_profit_per_trade, avg_duration=avg_trade_duration,
                                   win_rate=win_rate, description=statistics, unique_key=simex_unique_key, simex_id=None)
