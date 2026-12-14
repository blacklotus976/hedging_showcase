import itertools

import numpy as np
from tqdm import tqdm

from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import  ANH_backTest
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
import pandas as pd
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
import ccxt
from datetime import datetime, timedelta
util = utilities(ccxt.mexc())
'''PANDAS CONFIGURATION FOR SHOWING DATA'''
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)


"""GENERAL DECLARATIONS"""
COIN = 'APT/USDT'
start_date = '2024-12-01 00:00:00'
start_date_ccxt = '2024-12-25T02:00:00Z'
end_date = '2024-12-31 00:00:00'
end_date_ccxt = '2024-12-25T09:15:00Z'
timeframe = '1m'

TARGETS =  (1.0, 2.75, 3.0, 4.25, 5.0)
TAKEOUTS =  [10, 20, 30, 30, 10]
TVP = 4
ANH = ANH_backTest(fees=0)

# try:
#     ohlcv_data = mdfc.get_ohlcv_data(COIN, start_date, end_date)
#     df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
# except Exception as e:
#     exit(f"Unable to fetch data for {start_date} to {end_date}, error: {e}")
#
# gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.ENH_EEA_static_5( df=df.copy(), targets=(1.0, 1.5, 2.0, 2.5, 3.0), takeouts=[40, 20, 20, 10, 10], leverage=1, oh_level=[5, 10] , oh_takeouts=[75, 25], tvp=4,print_statements=True)
# # gross0, net0, cases_counter0, avg_profit_per_trade0, avg_trade_duration0, win_rate0, statistics0 = ANH.ENH_EEA_static_5_retrace2( df=df.copy(), targets= (1.0, 1.5, 2.0, 2.5, 3.0), takeouts=[40, 20, 20, 10, 10], leverage=1, oh_level=[5, 10], oh_takeouts=[75, 25], tvp=4,print_statements=False)
# print(f"STATIC:Gross: {gross}, Net: {net}, Cases: {cases_counter}, Avg Profit per Trade: {avg_profit_per_trade}, Win Rate: {win_rate}, Avg Trade Duration: {avg_trade_duration}, Statistics: {statistics}")



def test_best__hour_session(n, coin, start_date, end_date):
    session_profits = {}
    session_statistics = {}
    session_avg_profit_per_trade = {}
    session_extreme_cases = {}

    for start_hour in range(24):
        end_hour = (start_hour + n) % 24
        try:
            ohlcv_data_list = mdfc.get_ohlcv_data_extra_specialized_giorgoul_ask_me_what_it_does_i_cant_come_up_with_a_name(
                coin, start_date=start_date, end_date=end_date, start_hour=start_hour, end_hour=end_hour)
        except Exception as e:
            print(f"Unable to fetch data for session {start_hour}:00 to {end_hour}:00, error: {e}")
            continue

        total_net = 0
        total_cases = 0
        total_avg_profit_per_trade = 0
        total_extreme_cases = 0
        total_returns_to_open_long = 0
        total_returns_to_open_short = 0
        total_good_extreme = 0

        for df1 in ohlcv_data_list:
            gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.ENH_static_3__EXPERIMENTAL(
                df=df1.copy(), targets=TARGETS, takeouts=TAKEOUTS, leverage=1, termination_dividor=TVP,
                print_statements=False)
            total_net += net
            total_cases += cases_counter
            total_avg_profit_per_trade += avg_profit_per_trade
            total_extreme_cases += statistics['extreme']
            total_returns_to_open_long += statistics['returns to open after long ']
            total_returns_to_open_short += statistics['returns to open after short']
            total_good_extreme += statistics['good extreme']

        session_profits[f"{start_hour:02d}:00 to {end_hour}:00"] = total_net
        session_avg_profit_per_trade[f"{start_hour:02d}:00 to {end_hour}:00"] = total_avg_profit_per_trade / len(
            ohlcv_data_list) if ohlcv_data_list else 0
        session_extreme_cases[
            f"{start_hour:02d}:00 to {end_hour}:00"] = total_extreme_cases / total_cases if total_cases > 0 else 0
        session_statistics[f"{start_hour:02d}:00 to {end_hour}:00"] = (
                                                                                      total_returns_to_open_long + total_returns_to_open_short + total_good_extreme) / total_cases if total_cases > 0 else 0

        print(f"Session {start_hour:02d}:00 to {end_hour}:00, Net Profit: {total_net}")

    best_session = max(session_profits, key=session_profits.get)
    best_avg_profit_session = max(session_avg_profit_per_trade, key=session_avg_profit_per_trade.get)
    best_statistics_session = max(session_statistics, key=session_statistics.get)
    most_extreme_cases_session = max(session_extreme_cases, key=session_extreme_cases.get)

    print(f"Best session: {best_session}, Net Profit: {session_profits[best_session]}")
    print(
        f"Session with most average profit per trade: {best_avg_profit_session}, Average Profit per Trade: {session_avg_profit_per_trade[best_avg_profit_session]}")
    print(
        f"Session with best statistics: {best_statistics_session}, Statistics: {session_statistics[best_statistics_session]}")
    print(
        f"Session with most extreme cases: {most_extreme_cases_session}, Extreme Cases: {session_extreme_cases[most_extreme_cases_session]}")

    results_df = pd.DataFrame({
        'Session': list(session_profits.keys()),
        'Net Profit': list(session_profits.values()),
        'Average Profit per Trade': list(session_avg_profit_per_trade.values()),
        'Statistics': list(session_statistics.values()),
        'Extreme Cases': list(session_extreme_cases.values())
    })

    results_df.to_csv('session_results.csv', index=False)

    with open('session_results.txt', 'a') as f:
        f.write(f"Results for {start_date} to {end_date}\n")
        f.write(results_df.to_string(index=False))
        f.write("\n-----------\n")

    return {
        "best_session": best_session,
        "best_avg_profit_session": best_avg_profit_session,
        "best_statistics_session": best_statistics_session,
        "most_extreme_cases_session": most_extreme_cases_session
    }

# # Example usage
# if __name__ == '__main__':
#     start_date = datetime(2023, 1, 1)
#     end_date = datetime(2024, 12, 25)
#     current_date = start_date
#
#     while current_date <= end_date:
#         month_start = current_date.replace(day=1)
#         next_month = month_start + timedelta(days=32)
#         month_end = next_month.replace(day=1) - timedelta(seconds=1)
#         test_best__hour_session(6, COIN, month_start.strftime('%Y-%m-%d %H:%M:%S'), month_end.strftime('%Y-%m-%d %H:%M:%S'))
#         current_date = next_month

#
# #
try:
    ohlcv_data = mdfc.get_ohlcv_data(COIN, start_date, end_date)
    df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
except Exception as e:
    exit(f"Unable to fetch data for {start_date} to {end_date}, error: {e}")


oh_takeouts = [[50, 50], [25, 75], [75, 25]]
oh_levels = np.arange(2, 10, 1)
oh_levels = uiui.generate_combinations_GENERAL(oh_levels, 0.99, n=2)


results = []
profits = np.arange(0.25, 5.5, 0.75)
targets = uiui.generate_combinations(profits, 0.49)
def generate_combinations_takeouts():
    combinations = []
    for combo in itertools.product([1, 2, 3, 4], repeat=5):
        if sum(combo) == 10.0:
            combinations.append(tuple(x * 10 for x in combo))
    return combinations

takeouts = generate_combinations_takeouts()


tvd = [3, 4, 5]
counter = 0
total_iterations =  len(targets) * len(takeouts) * len(tvd)
best_net = 0
best_row = []
# with tqdm(total=total_iterations, desc="Processing Combinations") as pbar:
#     for target_combo in targets:
#         for tvp in tvd:
#             # for oh_level_combo in oh_levels:
#             #     for oh_takeout_combo in oh_takeouts:
#                     for takeout in takeouts:
#                         gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics     = ANH.ENH_static_5(
#                             df=df.copy(), targets=target_combo, takeouts=takeout, leverage=1, termination_dividor=tvp, print_statements=False)
#                         results.append({
#                             'targets': target_combo,
#                             # 'oh_level': oh_level_combo,
#                             # 'oh_takeouts': oh_takeout_combo,
#                             'takeouts': takeout,
#                             'tvp': tvp,
#                             'gross': gross,
#                             'net': net,
#                             'cases_counter': cases_counter,
#                             'avg_profit_per_trade': avg_profit_per_trade,
#                             'avg_trade_duration': avg_trade_duration,
#                             'win_rate': win_rate,
#                             'statistics': statistics,
#                             # 'inner': inner,
#                             # 'outer': outer
#                         })
#                         pbar.update(1)
#                         if net > best_net:
#                             best_net = net
#                             best_row = results[-1]
#                             print(f"Best Net: {best_net} till now from row : {best_row}")
#
# results_df = pd.DataFrame(results)
#
# # Save the entire DataFrame to a CSV file
# results_df.to_csv('simulation_results3.csv', index=False)
#
# # Save the entire DataFrame to a text file
# with open('simulation_results3.txt', 'w') as f:
#     f.write(results_df.to_string(index=False))

# Print top 20 simulations based on net profit
# top_20_net = results_df.nlargest(20, 'net')
# print("Top 20 Simulations Based on Net Profit:")
# print(top_20_net[['targets', 'takeouts', 'net']])
#
# # Print top 20 simulations based on average profit per trade
# top_20_avg_pnl = results_df.nlargest(20, 'avg_profit_per_trade')
# print("Top 20 Simulations Based on Average Profit Per Trade:")
# print(top_20_avg_pnl[['targets', 'takeouts', 'avg_profit_per_trade']])
#

# def sort_and_get_top_results(results_df, top_n=20):
#     # Sort the DataFrame by 'avg_profit_per_trade' and then by 'net'
#
#
#     return top_results
#
#
# # Example usageargets                   takeouts             oh_level oh_takeouts  gross        net          cases_counter  avg_profit_per_trade  avg_trade_duration  win_rate statistics
results_df = pd.read_csv('simulation_results3.csv')
sorted_df = results_df.sort_values(by=['avg_profit_per_trade', 'net'], ascending=[False, False])
top_results = sorted_df.head(20)
print("Top Simulations Based on Average Profit Per Trade and Net Profit:")
print(top_results)



results_df = pd.read_csv('simulation_results3.csv')
sorted_df = results_df.sort_values(by=['net', 'avg_profit_per_trade'], ascending=[False, False])
top_results = sorted_df.head(20)
print("Top Simulations Based on Average Profit Per Trade and Net Profit:")
print(top_results)