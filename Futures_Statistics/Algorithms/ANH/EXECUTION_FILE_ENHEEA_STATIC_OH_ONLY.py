from Futures_Statistics.secrets_config import SECRETS
import time
from datetime import datetime, timezone
import pandas as pd
from matplotlib import pyplot as plt
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
ANH_backtesting_service = ANH_backTest(fees=0)
import ccxt
util = utilities(ccxt.mexc())
from Futures_Statistics.Algorithms.ANH.ANH import ANH
from Futures_Statistics.Clients import MXC_Client


# Run the algorithm backtest version for both dataframes
COIN = 'APT_USDT'
TARGETS = (0.25, 1.0, 1.75, 2.5, 3.25)
TAKEOUTS = None
TVP = 4
OH_LEVEL=(4, 5)
OH_TAKEOUTS=[25, 75]


print("Giorgos wallet:")
service = ANH(fees=0)
api = MXC_Client.mexcClient(api_key=MXC_Client.api_key, secret_key=MXC_Client.secret_key,
                            webToken=SECRETS["MEXC_WEB_TOKEN_1"])
# '960450', 'enh_static_5', '1538.880581522825', '1465.680581522825', '1830', '0.8009183505589207', '80.76502732240436', '36240.62295081967', 'APT/USDT', '(0.5, 0.75, 1.0, 4.75, 5.25)', '[10, 20, 30, 30, 10]', '/4'
try:
    prices_logged, general_start_time, general_end_time = service.S_ELORIANNA_AUDI_S3_2009_BTW_REAL_NAME__ENHEEASTATIC5OHONLY_______IM_SO_F_COOKED_I_DONT___(
                                                               coin=COIN,
                                                               api=api, duration_in_hours=12,
                                                               amount_to_trade=10, leverage=10,
                                                               targets=TARGETS,
                                                               takeouts=None,
                                                               print_statements=True,
                                                               log_statements=False,
                                                               oh_level=OH_LEVEL,
                                                               oh_takeouts=OH_TAKEOUTS,
                                                               tvp=TVP)
except Exception as e:
    print(f"Error: {e}")
    # todo: watch logger ACHTUNG
    api = MXC_Client.mexcClient(api_key=MXC_Client.api_key, secret_key=MXC_Client.secret_key,
                                webToken=SECRETS["MEXC_WEB_TOKEN_1"])
    response_long = api.close_whole_position_market(coin=COIN, side='LONG')

    response_short = api.close_whole_position_market(coin=COIN, side='SHORT')
    exit()


start_date = datetime.fromtimestamp(general_start_time, tz=timezone.utc)
start_date = start_date.strftime('%Y-%m-%d %H:%M:%S %Z')
end_date = datetime.fromtimestamp(general_end_time, tz=timezone.utc)
end_date = end_date.strftime('%Y-%m-%d %H:%M:%S %Z')

# Fetch OHLCV data in 1m timeframe
COIN = 'COIN'
timeframe = '1m'
df, _ = util.fetch_ohlcv(COIN, timeframe, start_date, end_date)


df = pd.DataFrame(df, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
df['timestamp'] = pd.to_datetime(df['timestamp'], format="%Y-%m-%d %H:%M:%S")

# Convert prices_logged to DataFrame
df_logged = pd.DataFrame(prices_logged, columns=['close', 'timestamp'])
df_logged['timestamp'] = pd.to_datetime(df_logged['timestamp'], unit='s')
print(df_logged.head())

# Convert timestamp to Unix timestamp in seconds
df['timestamp'] = df['timestamp'].astype('int64') // 10**9
df_logged['timestamp'] = df_logged['timestamp'].astype('int64') // 10**9



gross_logged, net_logged, cases_counter_logged, avg_profit_per_trade_logged, avg_trade_duration_logged, win_rate_logged, statistics_logged = ANH_backtesting_service.ENH_EEA_static_5_OHONLY(df=df_logged.copy(), targets=TARGETS, takeouts=None, leverage=1, oh_level= OH_LEVEL, oh_takeouts=OH_TAKEOUTS, tvp=4, print_statements=False)

gross_online, net_online, cases_counter_online, avg_profit_per_trade_online, avg_trade_duration_online, win_rate_online, statistics_online = ANH_backtesting_service.ENH_EEA_static_5_OHONLY(df=df.copy(), targets=TARGETS, takeouts=None, leverage=1, oh_level= OH_LEVEL, oh_takeouts=OH_TAKEOUTS, tvp=4, print_statements=False)

# Compare the return statements
print("Logged Data Backtest Results:")
print(f"Gross: {gross_logged}, Net: {net_logged}, Cases Counter: {cases_counter_logged}, Avg Profit Per Trade: {avg_profit_per_trade_logged}, Avg Trade Duration: {avg_trade_duration_logged}, Win Rate: {win_rate_logged}, Statistics: {statistics_logged}")

print("Online Data Backtest Results:")
print(f"Gross: {gross_online}, Net: {net_online}, Cases Counter: {cases_counter_online}, Avg Profit Per Trade: {avg_profit_per_trade_online}, Avg Trade Duration: {avg_trade_duration_online}, Win Rate: {win_rate_online}, Statistics: {statistics_online}")

# Plot the price wave of the collected prices in the same plot as the requested prices
plt.figure(figsize=(14, 7))
plt.plot(df['timestamp'], df['close'], label='Online Prices')
plt.plot(df_logged['timestamp'], df_logged['close'], label='Logged Prices', linestyle='--')
plt.xlabel('Timestamp')
plt.ylabel('Price')
plt.title('Price Wave Comparison')
plt.legend()
plt.show()



