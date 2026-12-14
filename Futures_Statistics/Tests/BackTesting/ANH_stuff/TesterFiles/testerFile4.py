from Futures_Statistics.secrets_config import SECRETS
from Futures_Statistics.Tests.BackTesting.ANH_stuff import ENHsharedTests
import time
from datetime import datetime
""" THIS FILE IS USED TO RUN SIMULATIONS"""
"""HERE BLACKLOTOUS' API KEY IS BEING USED"""
bybit_api = bybit_Client.BybitClient(api_key=SECRETS["BYBIT_MAIN_API_KEY"], api_secret=SECRETS["BYBIT_MAIN_API_SECRET"])

duration_hours = 8
duration_seconds = duration_hours * 60 * 60
start_time = time.time()
while time.time() - start_time < duration_seconds:
    now = datetime.now()
    current_time = now.strftime("%H:%M:%S")
    print("first session opened at {}".format(current_time))
    ENHsharedTests.ENH_EEA_dynamic5_session(bybit_api, 'AEVOUSDT', 20, 20 * 2 * 0.01, 7)
    print("\n\nSESSION END -- graphs are avoided for the CONTINUITY\n\n")