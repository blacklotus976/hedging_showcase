from matplotlib import pyplot as plt
from contextlib import redirect_stdout
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
import numpy as np
from tqdm import tqdm
import itertools
import pandas as pd
from datetime import datetime, timedelta

output_file_logs = "krisreport_logs.txt"
output_file = "KrisReport.txt"

'''PANDAS CONFIGURATION FOR SHOWING DATA'''
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)

ANH = ANH_backTest(fees=0)

"""GENERAL DECLARATIONS"""
COIN = 'ETH/USDC'
start_date = '2023-08-31T00:00:00Z'
end_date = '2024-12-18T00:00:00Z'
timeframe = '1m'

TARGETS =  (1.0, 2.75, 3.0, 4.25, 5.0)
TAKEOUTS =  [10, 20, 30, 30, 10]
TVP = 4

def generate_month_ranges(start, end, mode='month', number=1):
    start_date = datetime.strptime(start, '%Y-%m-%dT%H:%M:%SZ')
    end_date = datetime.strptime(end, '%Y-%m-%dT%H:%M:%SZ')
    current_date = start_date
    ranges = []

    while current_date < end_date:
        range_start = current_date

        if mode == 'month':
            next_date = range_start + timedelta(days=32 * number)
            range_end = datetime(next_date.year, next_date.month, 1) - timedelta(seconds=1)
        elif mode == 'week':
            range_end = range_start + timedelta(weeks=number) - timedelta(seconds=1)
        elif mode == 'day':
            range_end = range_start + timedelta(days=number) - timedelta(seconds=1)
        else:
            raise ValueError("Invalid mode. Choose 'month', 'week', or 'day'.")

        range_end = min(range_end, end_date)
        ranges.append((range_start.isoformat() + 'Z', range_end.isoformat() + 'Z'))
        current_date = range_end + timedelta(seconds=1)

    db_formatted_ranges = []
    for range in ranges:
        start = range[0].replace('T', ' ').replace('59Z', '00').replace('Z', '')
        end = range[1].replace('T', ' ').replace('59Z', '00').replace('Z', '')
        db_formatted_ranges.append((start, end))
    return db_formatted_ranges



def main(mode, number):
    month_ranges = generate_month_ranges(start_date, end_date, mode=mode, number=number)
    print(month_ranges)

    total_results = {
        'net': 0,
        'gross': 0,
        'trades': 0,
        'avg_profit_per_trade': 0,
        'win_rate': 0,
        'count': 0,
        'average_duration': 0,
    }

    algorithms = [
        ANH.ENH_static_4,
        ANH.ENH_static_4__after_3rd_target_EEA_is_enabled__TOWARDS_1_ONLY,
        ANH.ENH_static_4__after_3rd_target_EEA_is_enabled,
        ANH.ENH_static_3,
        ANH.ENH_static_3__EXPERIMENTAL,
        ANH.ENH_static_5,
        ANH.ENH_static_5__after_3rd_target_EEA_is_enabled_TOWARDS_1_ONLY,
        ANH.ENH_static_5__after_3rd_target_EEA_is_enabled,
        ANH.ENH_static_5__after_4th_target_EEA_is_enabled,
        ANH.ENH_static_5__after_one_returns_to_open_EEA_is_enabled_for_other_position,
        ANH.ENHEEA_static_5
    ]

    algorithm_names = [
        "ENH_static_4",
        "ENH_static_4__after_3rd_target_EEA_is_enabled__TOWARDS_1_ONLY",
        "ENH_static_4__after_3rd_target_EEA_is_enabled",
        "ENH_static_3",
        "ENH_static_3__EXPERIMENTAL",
        "ENH_static_5",
        "ENH_static_5__after_3rd_target_EEA_is_enabled_TOWARDS_1_ONLY",
        "ENH_static_5__after_3rd_target_EEA_is_enabled",
        "ENH_static_5__after_4th_target_EEA_is_enabled",
        "ENH_static_5__after_one_returns_to_open_EEA_is_enabled_for_other_position",
        "ENHEEA_static_5"
    ]

    algorithm_results = {name: [] for name in algorithm_names}

    for start, end in month_ranges:
        print(f"Processing data for period: {start} to {end}")
        try:
            ohlcv_data = mdfc.get_ohlcv_data(COIN, start, end)
            df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        except Exception as e:
            print(f"Unable to fetch data for {start} to {end}, error: {e}")
            continue

        for algo, name in zip(algorithms, algorithm_names):
            with open(output_file_logs, 'w') as f:
                with redirect_stdout(f):
                    if name == "ENH_static_3__EXPERIMENTAL":
                        print_statement = True
                    else:
                        print_statement = False
                    if name == "ENHEEA_static_5":
                        gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = algo(
                            df=df.copy(), targets=TARGETS, takeouts=TAKEOUTS, leverage=1)
                    else:

                        gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = algo(
                            df=df.copy(), targets=TARGETS, takeouts=TAKEOUTS, leverage=1, termination_dividor=TVP,
                            print_statements=print_statement)

            total_results['net'] += net
            total_results['gross'] += gross
            total_results['trades'] += cases_counter
            total_results['avg_profit_per_trade'] += avg_profit_per_trade
            total_results['average_duration'] += avg_trade_duration
            total_results['win_rate'] += win_rate
            total_results['count'] += 1

            algorithm_results[name].append({
                'net': net,
                'gross': gross,
                'trades': cases_counter,
                'avg_profit_per_trade': avg_profit_per_trade,
                'win_rate': win_rate,
                'average_duration': avg_trade_duration,
            })

    if total_results['count'] > 0:
        total_results['avg_profit_per_trade'] /= total_results['count']
        total_results['win_rate'] /= total_results['count']
        total_results['average_duration'] /= total_results['count']

    with open(output_file, 'a') as f:
        f.write("\n=== Total Algorithm Comparison ===\n\n")
        for name, results in algorithm_results.items():
            total_net = sum(result['net'] for result in results)
            total_gross = sum(result['gross'] for result in results)
            total_trades = sum(result['trades'] for result in results)
            avg_profit_per_trade = sum(result['avg_profit_per_trade'] for result in results) / len(results)
            avg_duration = sum(result['average_duration'] for result in results) / len(results)
            win_rate = sum(result['win_rate'] for result in results) / len(results)

            f.write(f"Algorithm: {name}\n")
            f.write(f"Total Net: {total_net:.2f}, Total Gross: {total_gross:.2f}, Total Trades: {total_trades}\n")
            f.write(f"Win Rate: {win_rate:.2f}, Avg Profit Per Trade: {avg_profit_per_trade:.2f}\n")
            f.write(f"Average Trade Duration: {avg_duration:.2f}\n\n")

    plot_algorithm_comparison(algorithm_results)




def plot_algorithm_comparison(algorithm_results):
    plt.figure(figsize=(10, 6))
    for name, results in algorithm_results.items():
        net_profits = [result['net'] for result in results]
        plt.plot(net_profits, label=name)
    plt.xlabel('Time Period')
    plt.ylabel('Net Profits')
    plt.legend()
    plt.show()

def generate_combinations():
    combinations = []
    for combo in itertools.product([0, 1, 2, 3, 4, 5], repeat=5):
        if sum(combo) == 10:
            combinations.append([x * 10 for x in combo])
    return combinations

def test_combinations():
    best_combination = None
    max_net_profit = float('-inf')
    results = []

    combinations = generate_combinations()

    for takeouts in tqdm(combinations, desc="Testing combinations"):


        try:
            ohlcv_data = mdfc.get_ohlcv_data(COIN, start_date, end_date)
            df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        except Exception as e:
            print(f"Unable to fetch data for {start_date} to {end_date}, error: {e}")
            continue

        gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.ENH_static_3__EXPERIMENTAL(
            df=df.copy(), targets=TARGETS, takeouts=takeouts, leverage=1, termination_dividor=TVP,
            print_statements=False)

        results.append({
            'takeouts': takeouts,
            'net_profit': net,
            'gross_profit': gross,
            'trades': cases_counter,
            'avg_profit_per_trade': avg_profit_per_trade,
            'win_rate': win_rate,
            'avg_duration': avg_trade_duration

        })

        if net > max_net_profit:
            max_net_profit = net
            best_combination = takeouts

    # Save results to DataFrame and export to text file
    df_results = pd.DataFrame(results)
    df_results = df_results.sort_values(by='net_profit', ascending=False)
    df_results.to_csv('krisreport_logs.txt', index=False, sep='\t')
    print(df_results.head())

    print(f"Best TAKEOUTS combination: {best_combination} with Net Profit: {max_net_profit:.2f}")

if __name__ == '__main__':
    monthly_results = main(mode='month', number=24)
    # test_combinations()