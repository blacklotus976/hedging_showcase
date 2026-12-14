from Futures_Statistics.Algorithms.TimeSeriesTrading import TimeSeriesClient as client
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Algorithms.TimeSeriesTrading import ArimaParameterOptimizer as APO
optimizer = APO.ARIMAParameterOptimizer(max_p=5, max_q=5)
import pandas as pd


example_start = '2023-07-18T00:00:00Z'
example_end = '2024-07-18T00:00:00Z'

p_example = 1
q_example = 1
service = client.TimeSeriesClient(p_example,q_example)

"""PLEASE SELECT WHAT YOU NEED TO RUN AND COMMENT OUT THE REST"""
"""ONCE DECIDED TYPE IN THE END THE NAME OF THE FUNCTION YOU WANT TO RUN, PLUS THE PARAMETERS YOU WANT"""
"""NOTES IT SUPPORTS ONLY MINUTES FOR NOW, IF YOU FEEL LIKE IT OPEN NEW BRANCH AND GO MESS WITH THE CODE
   IT CAN DO IT FOR HOURS AND EVEN DAYS BUT I DON'T HAVE TIME TO ADD IT IN THE TEST"""
def TEST_ARIMA_ONCE(coin='BTC/USDT', hours_to_look=10, forecast_in_future_minutes=30):
    ohlcv = uiui.fetch_ohlcv(coin, timeframe='1m', hours=hours_to_look)
    data = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    data = data['close']
    optimizer.check_stationarity(data)
    p, q = optimizer.find_optimal_parameters(data)
    print(f"Found best q {q} and best p {p}")
    service.arima(ohlcv, coin, 'min', forecast=forecast_in_future_minutes, mode='all')


def TEST_ARIMA_FOR_CONTINUOUS_TIME_INTERVAL(coin='BTC/USDT', start=example_start, end=example_end, gap=30, data_feed=10*60):
    service.arima_backTest(coin, gap=gap, since=start, data_minutes=data_feed)

"""TYPE HERE ONE OF ABOVE FUNCTIONS YOU WONNA CHECK. AS EXAMPLE I HAVE THE FIRST."""
TEST_ARIMA_ONCE('MYRO/USDT', 1, 5)