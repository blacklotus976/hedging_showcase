import itertools
import warnings
import time
import numpy as np
import pandas as pd
import talib
from matplotlib import pyplot as plt
import seaborn as sns
from scipy.stats import zscore
from tqdm import tqdm
from scipy.signal import hilbert
from scipy.spatial import distance
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.random import G_R_E_M_editor as Grem
from Futures_Statistics.NN.OurGOOD_CUSTOM_STUFF.GREM_BREAD_AND_CAKE_FACTORIES import FEATURES as ff
ANH = ANH_backTest(fees=0)
# Suppress specific RuntimeWarning
warnings.filterwarnings("ignore", message="invalid value encountered in subtract")
# Configure pandas to display all columns
pd.set_option('display.max_columns', None)


def NOOH_CENTRIC_TRAIN_RANGE(df, start='Not Provided', end='Not provided', do_parallel=False):
    fees = 0
    look_backs = [30, 45, 60 ,90, 60 * 2, 60 * 3, 60 * 4, 60 * 5, 60 * 6, 60 * 7, 60 * 8, 60 * 9, 60 * 10, 60 * 11, 60 * 12]
    central_Areas = [80, 75, 70, 65, 60, 55, 50, 45, 40, 35, 30, 25, 20, 15, 10 ,5]
    how_many_targets = 3
    takeouts = [[50, 50, 0], [50, 40, 10], [50, 30, 20], [40, 30, 30], [40, 40, 20], [40, 30, 30], [30, 30, 40],
                 [30, 40, 30], [30, 30, 40], [20, 20, 60], [20, 30, 50], [20, 40, 40], [50, 25, 25]]

    results = []

    with tqdm(total=len(look_backs) * len(central_Areas) * len(takeouts),
              desc=f"Processing (sequential) Train for time interval {start}-->{end}") as pbar:
        for look_back in look_backs:
            for central_Area in central_Areas:
                for takeout in takeouts:
                    profits, cases_counter, statistics = ANH.NOOH_auto_adjsuted_SUS_CENTRIC(df=df.copy(),
                                                                                            how_many_targets=how_many_targets,
                                                                                            takeouts=takeout,
                                                                                            leverage=1,
                                                                                            print_statements=False,
                                                                                            look_back=look_back,
                                                                                            central_area=central_Area)
                    net = profits - cases_counter * fees
                    results.append({
                        'look_back': look_back,
                        'central_area': central_Area,
                        'takeouts': takeout,
                        'gross': profits,
                        'net': net,
                        'cases_counter': cases_counter,
                        'avg_profit_per_trade': net / cases_counter if cases_counter != 0 else 0,
                        'avg_trade_duration': 'not logged yet',
                        'statistics': statistics,
                    })
                    pbar.update(1)
    results = pd.DataFrame(results)
    return results

def split_ranges(start_date, end_date, n, mode):
    return uiui.generate_time_interval_ranges(start=start_date, end=end_date, number=n, mode=mode)


def main(start_date, end_date, n, mode, coin, test_start_date, test_end_date):


    # Load test data
    # test_ohlcv_data = mdfc.get_ohlcv_data(coin, test_start_date, test_end_date)
    # test_df = pd.DataFrame(test_ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    #
    # # Model setup
    # file_path = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/OurGOOD_CUSTOM_STUFF/NOOH_CENTRAL/second_attempt_APT_20240101_20241031_day_2.grem.grem'
    # model = Grem.GremEditor()
    # model.open(file_path=file_path)
    # key_columns = model.get_key_columns()
    # print(key_columns)

    # key_columns = ['close_mean', 'sma_50', 'rsi', 'adx']  # Convert tuple to list
    # temp_df = pd.DataFrame(columns=key_columns)
    # ranges = split_ranges(start_date, end_date, n, mode)
    # # Training: Generate features from historical data
    # for range_start, range_end in ranges:
    #     ohlcv_data = mdfc.get_ohlcv_data(coin, range_start, range_end)
    #     df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    #     # Compute selected features only
    #     features = compute_features(df, key_columns)
    #     features = {key: (0 if pd.isna(val) else val) for key, val in features.items()}
    #     temp_df.loc[len(temp_df)] = features
    #
    # # Update the model with new feature set
    # model.update_features_df(temp_df, file_path=file_path)
    # model.save(file_path=file_path)
    # model.open(file_path=file_path)
    #
    # # Compute feature correlation matrix
    # corr = model.features_df.corr()
    # redundant_features = [col for col in corr.columns if any(corr[col] > 0.9)]  # Highly correlated features
    # # Parameter and reward columns (not features, but part of the model's output)
    # parameter_columns = ['look_back', 'central_area', 'takeouts']
    # reward_columns = ['gross', 'net', 'avg_profit_per_trade', 'cases_counter', 'avg_trade_duration', 'statistics']

    # Testing thresholds and score weight combinations
    # best_row = []
    # best_net = 0
    # thresholds = [2.5,5,10]
    # avg_pnl_and_net_weights = [[0.5, 0.5], [0.4, 0.6], [0.3, 0.7], [0.6, 0.4], [0.7, 0.3]]
    # current_look_backs = [15,30,45,60,90,120,180,240,300]
    # # Total iterations for progress bar
    # total_iterations = len(current_look_backs) * len(thresholds) * len(avg_pnl_and_net_weights)
    #
    # pbar = tqdm(total=total_iterations, desc="Running Back-tests")
    # results = []
    # for current_look_back in current_look_backs:
    #     # Iterate over all thresholds and weight combinations
    #     for threshold in thresholds:
    #         for weights in avg_pnl_and_net_weights:
    #             current_index = 60 * 12  # Start after 12 hours of data
    #             profits_list = []
    #             similarity_list = []
    #             cases_counter = 0
    #             wom_cases = 0
    #             lost_cases = 0
    #             while current_index < len(test_df) - 1:
    #                 # Compute current features using the last 30 candles before reopening
    #                 if current_index >= current_look_back:
    #                     current_features = ff.compute_features(test_df.iloc[current_index - current_look_back:current_index],
    #                                                         key_columns)
    #                 else:
    #                     current_features = ff.compute_features(test_df.iloc[:current_index], key_columns)
    #
    #
    #
    #                 start_time = time.time()
    #                 # print(f"current_features: {current_features}")
    #                 best_row, familiarity = model.make_prediction(current_features=current_features,
    #                                                               method="kdtree", weights=weights)
    #
    #                 if best_row['net'] < threshold:
    #                     current_index += 1
    #                     continue  # Skip if the net profit is below threshold
    #
    #                 # Extract trade parameters
    #                 params = best_row.to_dict()
    #                 takeouts = eval(params['takeouts']) if isinstance(params['takeouts'], str) else params[
    #                     'takeouts']
    #                 look_back = int(params['look_back']) if isinstance(params['look_back'], (str, pd.Series)) else \
    #                     params['look_back']
    #                 central_area = int(params['central_area']) if isinstance(params['central_area'],
    #                                                                          (str, pd.Series)) else params[
    #                     'central_area']
    #
    #                 # Execute trade simulation
    #                 net, end_index = ANH.NOOH_auto_adjsuted_SUS_CENTRIC_ONE_SESSION(
    #                     df=test_df,
    #                     current_i=current_index,
    #                     how_many_targets=3,
    #                     takeouts=takeouts,
    #                     look_back=look_back,
    #                     central_area=central_area,
    #                 )
    #
    #                 cases_counter += 1
    #                 profits_list.append(net)
    #                 similarity_list.append(familiarity)
    #                 if net>0:
    #                     wom_cases+=1
    #                 else:
    #                     lost_cases+=1
    #                 if net == 0:
    #                     break  # Stop if no profit
    #
    #                 current_index = end_index
    #
    #             # Store results in large_df **after while loop ends**
    #             avg_profit_per_trade = np.mean(profits_list) if profits_list else 0
    #             new_row = {
    #                 'how_many_features_used': len(key_columns),
    #                 'threshold': threshold,
    #                 'score_weights': weights,
    #                 'net': sum(profits_list),
    #                 'trades_counter': cases_counter,
    #                 'avg_profit_per_trade': avg_profit_per_trade,
    #                 'which_features_used': key_columns,
    #                 'look_back': current_look_back,
    #                 'win_rate' : wom_cases/cases_counter if cases_counter != 0 else 0,
    #                 # 'redundant_features_correl': redundant_features
    #             }
    #             results.append(new_row)
    #             if new_row['net'] > best_net:
    #                 best_net = new_row['net']
    #                 best_row = new_row
    #                 print(f"New Best Net: {best_net}, Best Row: {best_row}")
    #             # Update progress bar
    #             pbar.update(1)
    #
    # pbar.close()
    # test1_df = pd.DataFrame(results)
    #print top 20 rows best on avg profit and top 20 absed on net
    test1_df = pd.read_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/OurGOOD_CUSTOM_STUFF/NOOH_CENTRAL/test1.csv')
    sorted_df = test1_df.sort_values(by=['avg_profit_per_trade', 'net'], ascending=[False, False])
    top_results = sorted_df.head(20)
    print(top_results)
    sorted_df = test1_df.sort_values(by=['net', 'avg_profit_per_trade'], ascending=[False, False])
    top_results = sorted_df.head(20)
    print(top_results)

    sorted_df = test1_df.sort_values(by=['win_rate', 'net'], ascending=[False, False])
    top_results = sorted_df.head(20)
    print(top_results)
    # Save results to CSV
    # test1_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/OurGOOD_CUSTOM_STUFF/NOOH_CENTRAL/test1.csv', index=False)
    #thank you

    print("Backtest Completed. Results saved.")


if __name__ == "__main__":
    train_start_date = '2024-01-01T00:00:00Z'
    train_end_date = '2024-10-31T00:00:00Z'
    test_start_date = '2024-11-01T00:00:00Z'
    test_end_date = '2025-01-21T00:00:00Z'
    n = 3
    mode = 'day'
    coin = 'APT/USDT'
    main(train_start_date, train_end_date, n, mode, coin, test_start_date, test_end_date)
