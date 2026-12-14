import os
from datetime import datetime, timedelta
from Futures_Statistics.Tests.BackTesting.ANH_stuff.TesterFiles.NOOH import Nooh_cases_analysis
import numpy as np
from tqdm import tqdm
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
import pandas as pd
import matplotlib.pyplot as plt
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
import ccxt
output_folder = 'simulations_noo_hcentric_final'
os.makedirs(output_folder, exist_ok=True)



def generate_plots(coin, central_area, look_back, takeouts, profits_list, trade_durations, statistics, test_start_date, test_end_date):

    # Calculate cumulative and compounding PNL
    cumulative_pnl = np.cumsum(profits_list)
    compounding_pnl = calculate_compounding_pnl(profits_list)

    # Calculate average trade duration
    durations = [
        (datetime.strptime(end, '%Y-%m-%d %H:%M:%S') - datetime.strptime(start, '%Y-%m-%d %H:%M:%S')).total_seconds()
        for start, end in (d.split(' -> ') for d in trade_durations)
    ]
    avg_trade_duration = sum(durations) / len(durations) if durations else 0

    # Create x-axis for trade frequency
    start_date = datetime.strptime(test_start_date, '%Y-%m-%d %H:%M:%S')
    end_date = datetime.strptime(test_end_date, '%Y-%m-%d %H:%M:%S')
    x_axis = [start_date + timedelta(seconds=i) for i in range(0, int((end_date - start_date).total_seconds()), 3600)]
    active_trades = [0] * len(x_axis)
    for start, end in (d.split(' -> ') for d in trade_durations):
        start_time = datetime.strptime(start, '%Y-%m-%d %H:%M:%S')
        end_time = datetime.strptime(end, '%Y-%m-%d %H:%M:%S')
        for i, t in enumerate(x_axis):
            if start_time <= t <= end_time:
                active_trades[i] += 1

    # Create pie chart data
    pie_labels = list(statistics.keys())
    pie_values = list(statistics.values())

    # Plotting
    fig, axs = plt.subplots(3, 2, figsize=(15, 15))

    # Non-cumulative PNL
    axs[0, 0].plot(profits_list, label='RoI per Trade')
    axs[0, 0].set_title('RoI per Trade')
    axs[0, 0].set_xlabel('Trade Index')
    axs[0, 0].set_ylabel('PNL')
    axs[0, 0].legend()

    # Cumulative PNL
    axs[0, 1].plot(cumulative_pnl, label='Cumulative PNL', color='orange')
    axs[0, 1].set_title('Cumulative PNL')
    axs[0, 1].set_xlabel('Trade Index')
    axs[0, 1].set_ylabel('PNL')
    axs[0, 1].legend()


    # Trade Frequency
    axs[1, 1].bar(x_axis, active_trades, width=0.02, color='purple')
    axs[1, 1].set_title('Trade Frequency')
    axs[1, 1].set_xlabel('Time')
    axs[1, 1].set_ylabel('Active Trades')
    axs[1, 1].tick_params(axis='x', rotation=45)

    # Pie Chart
    axs[2, 0].pie(pie_values, labels=pie_labels, autopct='%1.1f%%', startangle=90)
    axs[2, 0].set_title('Case Distribution')



    # Save the plot
    plot_name = f"{coin.split('/')[0]}_{central_area}_{look_back}_{'_'.join(map(str, takeouts))}.png"
    plt.tight_layout()
    plt.savefig(os.path.join(output_folder, plot_name))
    plt.close()


# PANDAS CONFIGURATION FOR SHOWING DATA
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)
ANH = ANH_backTest(fees=0)



test_start_date = '2025-01-01 00:00:00'
test_end_date = '2025-04-01 00:00:00'
#read csv for combinations
input_df_path = ''
df_with_combos = pd.read_csv()
# test_obj = {'coin':'TIA/USDT', 'central area': 20, 'look_back': 540, 'takeouts': [30,30,30,10], 'using target': 4}
# df_with_combos = pd.DataFrame([test_obj])
pbar = tqdm(total=len(df_with_combos), desc="Processing combinations", unit="combination")
for _,row in df_with_combos.iterrows():
    pbar.update(1)
    #read the row
    takeouts = row['Takeouts']
    look_back = row['Lookback']
    central_area = row['Central']
    using_target = row['Targets']
    coin = row['Coin']
    #read the coin data
    coin_data_df = mdfc.get_ohlcv_data(coin, test_start_date, test_end_date)
    #run the function
    profits_list, statistics = ANH.NOOH_auto_adjsuted_SUS_CENTRIC_UPDATED(df=coin_data_df.copy(), how_many_targets=using_target, takeouts=takeouts,
                                                                    look_back=look_back, central_area=central_area)
    print(f'pnl found: {sum([x[0] for x in profits_list])}')
    pnls_list = [x[0] for x in profits_list]
    times_list = [x[1] for x in profits_list]
    row['extra_test_profits'] = sum(pnls_list)
    row['extra_statistics'] = statistics
    all_cases = sum(statistics.values())
    weights = [statistics[x] / all_cases * 100 for x in statistics.keys()]
    if len(weights) ==4:
        #generate the plots
        print(f'calling suggestions, please wait')
        response = Nooh_cases_analysis.caller(weights=weights)
        if len(response)==1:
            print(response)
            best_takeouts = response[0][0]
            best_switch_after = response[0][1]
            print(f'suggestions: {best_takeouts}, {best_switch_after}')
            profits_list, statistics = ANH.NOOH_auto_adjsuted_SUS_CENTRIC_UPDATED(df=coin_data_df.copy(),
                                                                                  how_many_targets=using_target,
                                                                                  takeouts=best_takeouts,
                                                                                  look_back=look_back,
                                                                                  central_area=central_area, switch_after=best_switch_after)
            row['dont_look_possible_pnl_update'] = sum([x[0] for x in profits_list])
            row['dont_look_suggested_takeouts'] = best_takeouts
            row['dont_look_suggested_switch_after'] = best_switch_after
            print('new best pnl:', sum([x[0] for x in profits_list]))

        else:
            print(f'got multiple suggestions (combination)')
            best_takeouts = []
            best_switch_after = []
            for x in response:
                best_takeouts.append(x[0])
                best_switch_after.append(x[1])
        row['dont_look_suggested_takeouts'] = best_takeouts
        row['dont_look_suggested_switch_after'] = best_switch_after
        row['dont_look_possible_pnl_update'] = 'not available'
        print(f'Finished, suggestions: {best_takeouts}, {best_switch_after}')
    else:
        row['dont_look_suggested_takeouts'] = 'not available'
        row['dont_look_suggested_switch_after'] = 'not available'
        row['dont_look_possible_pnl_update'] = 'not available'
    generate_plots(coin, central_area, look_back, takeouts, pnls_list, times_list, statistics, test_start_date, test_end_date)
pbar.close()
df_with_combos.to_csv(input_df_path, index=False)



