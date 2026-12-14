from Futures_Statistics.Tests.BackTesting import CustomTACollection
import pandas as pd
import numpy as np
import ccxt
import sqlite3
'''EXCHANGE TO OPERATE ON'''
EXCHANGE = 'binance'
'''EXCHANGE DECLARATION'''
exchange_class = getattr(ccxt, EXCHANGE )
exchange = exchange_class({
    'enableRateLimit': True,  # required by the Manual
})
#TODO:upload db after building it correctly
conn = sqlite3.connect("C:/Users/james/OneDrive/Υπολογιστής/Eloris/RKW.db")
excel_path = "C:/Users/james/Downloads/EUR-USD-Jan-Sep-2024.xlsx"
cursor = conn.cursor()

df = pd.read_excel(excel_path, skiprows=2)
#print(df.columns)
df['timestamp'] = pd.to_datetime(df['Gmt time'].astype(str) + ' ' + df['time'].astype(str), dayfirst=True)
ohlcv_data = df[['timestamp', 'Open', 'High', 'Low', 'Close', 'Volume (not reliable)']]
ohlcv_data.columns = ['timestamp', 'open', 'high', 'low', 'close', 'volume']
#print(ohlcv_data.head())

"""BJO TESTS"""
# df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
# profits = np.arange(0.01, 1, 0.005)
# losses = np.arange(0.01, 1, 0.005)
# volumes = np.arange(0.01,10,0.5)
# for i,profit in enumerate(profits):
#         for j,loss in enumerate(losses):
#
#             for volume in volumes:
#
#                 volume_spike = volume / 100 + 1
#                 print(f"COIN:EUR/USD  Target:{profit} LOSS:{loss} VOLUME SPIKE {volume_spike}")
#                 net, gross, trades, target, stoploss, avg_profit_per_trade, win_rate, long_win_rate, short_win_rate, leverage, average_duration = CustomTABackTesting.backtest_bjordum(start_date='not_used', df=df.copy(), profit=profit, loss=loss, volume_spike=volume_spike)
#                 cursor.execute("""
#                     INSERT INTO bjordum (
#                         coin, gross, net, trades, target, stoploss, avg_profit_per_trade, win_rate, long_win_rate, short_win_rate, start, end, timeframe_used, leverage, avg_duration, volume_spike
#                     ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
#                     """,
#                                ('EUR/USD', gross, net, trades, target, stoploss, avg_profit_per_trade, win_rate, long_win_rate,
#                                 short_win_rate, '2024-01-01T00:00:00Z', '2024-09-30T00:00:00Z', '1m', leverage, average_duration, volume_spike)
#                                )
#                 conn.commit()
"""ANH TESTS"""
# targets= [[5,10,15,20,25], [1,2,3,4,5], [2,4,6,8,10], [2.5,5,7.5,10,12.5], [10,25,50,75,100], [25,50,75,100,125], [5,10,15,20,25], [7.5,15,25,50,75]]
# takeouts = [[30,20,20,20,10], [20,20,20,20,20], [25,25,25,15,10], [ 30,30,20,10,10]]
# leverages = [10,20,30,40,50]
# # volume_windows = [5,10,15,20]
# # volume_spikes = [1.05, 1.1, 1.15, 1.2, 1.25, 1.3]
# # candles_required = [1,2,3,4,5]
#
#
#
# ANH = ANH_backTest(exchange, 3, 3, 'not implemented yet', 0.01)
# df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
# for target in targets:
#     for takeout in takeouts:
#         for lev in leverages:
#             # for volume_window in volume_windows:
#             #     for volume_spike in volume_spikes:
#             #         for candles in candles_required:
#                         print(f"\n\n\nCombination of EURO/USD, targets:{target}, takeouts:{takeout}, leverage:{lev}")
#                         print("Results for anh static 5")
#                         gross, net, cases_counter, avg_pnl_per_trade, win_rate, statistics = ANH.ENH_static_5(df=df.copy(), targets=target, takeouts=takeout, leverage=lev)#, volume_window=volume_window, volume_spike=volume_spike, candles_required_volume=candles)
#                         print(f"Results : gross:{gross}, net:{net}, total trades:{cases_counter}, avg pnl per trade:{avg_pnl_per_trade}, win rate:{win_rate}")
#                         print(f"STATISTICS:\n{statistics}")
#                         cursor.execute("""
#                                                                                     INSERT INTO ENH_static_noEEA(
#                                                                                         coin, start, end, gross, net, targets, takeouts, trades_executed, win_rate, avg_pnl_per_trade, avg_trade_duration, statistics, leverage
#                                                                                     ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
#                                                                                     """,
#                                        ('EUR/USD', '2024-01-01T00:00:00Z', '2024-09-30T00:00:00Z', gross, 0, str(target), str(takeout),
#                                         cases_counter, win_rate, avg_pnl_per_trade, 0, str(statistics), lev)
#                                        )
#                         conn.commit()
#                         print("==========================")
#                         print("Results for anh eea static 5")
#                         gross, net, cases_counter, avg_pnl_per_trade, win_rate, statistics = ANH.ENHEEA_static_5(df=df.copy(),
#                                                                                                               targets=target,
#                                                                                                               takeouts=takeout,
#                                                                                                               leverage=lev)  # , volume_window=volume_window, volume_spike=volume_spike, candles_required_volume=candles)
#                         print(
#                             f"Results : gross:{gross}, net:{net}, total trades:{cases_counter}, avg pnl per trade:{avg_pnl_per_trade}, win rate:{win_rate}")
#                         print(f"STATISTICS:\n{statistics}")
#                         cursor.execute("""
#                                                                                     INSERT INTO ENH_static(
#                                                                                         coin, start, end, gross, net, targets, takeouts, trades_executed, win_rate, avg_pnl_per_trade, avg_trade_duration, statistics, leverage
#                                                                                     ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
#                                                                                     """,
#                                        ('EUR/USD', '2024-01-01T00:00:00Z', '2024-09-30T00:00:00Z', gross, 0, str(target), str(takeout),
#                                         cases_counter, win_rate, avg_pnl_per_trade, 0, str(statistics), lev)
#                                        )
#                         conn.commit()
#
