from Futures_Statistics.secrets_config import SECRETS
from Futures_Statistics.Tests.BackTesting.ANH_stuff import ENHsharedTests
from Futures_Statistics.Clients import bybit_Client

""" THIS FILE IS USED TO RUN SIMULATIONS"""
"""HERE BLACKLOTOUS' API KEY IS BEING USED"""
bybit_api_spy = bybit_Client.BybitClient(api_key=SECRETS["BYBIT_SPY_API_KEY"], api_secret=SECRETS["BYBIT_SPY_API_SECRET"])
ENHsharedTests.ENH_EEA_dynamic5(bybit_api_spy, 'MYROUSDT', 20, 2 * 2 * 0.01 * 20, 8)
#ENHsharedTests.ENH_EEA_dynamic5(bybit_api_spy, 'AEVOUSDT',20, 20*2*0.01, 4)
#ENHsharedTests.ENH_EEA_dynamic5_updated(bybit_api, 'AEVOUSDT',20,  20*2*0.01*2, 10)
#ENHsharedTests.ANH_signalIndicator(bybit_api_spy, 'AEVOUSDT','AEVO/USDT', [75, 25, 0, 0], 20,  fees=20*2*0.01, minD=1.5, minP=3, maxL=3, duration_hours=10)



# duration_seconds = 10 * 60 * 60
# start_time = time.time()
# run = True
# while run:
#     if not (time.time() - start_time < duration_seconds) :
#         run = False
#         break
#     ENHsharedTests.ANH_signalIndicator_sessions(bybit_api_spy,'AEVOUSDT','AEVO/USDT',[75, 25, 0, 0], 20,  fees=20*2*0.01, minD=1.5, minP=3, maxL=3)