from Futures_Statistics.secrets_config import SECRETS
from Futures_Statistics.Clients.bybit_Client_hosted import BybitClient
from Futures_Statistics.Services.EVA01.predictive_approaches.MonteCarlo import MonteCarloCollection_NOTEXECUTABLE as mc

bybit_api_spy = BybitClient(api_key=SECRETS["BYBIT_SPY_API_KEY"], api_secret=SECRETS["BYBIT_SPY_API_SECRET"])
mc.liveTest_hours(bybit_api_spy,1,12)
