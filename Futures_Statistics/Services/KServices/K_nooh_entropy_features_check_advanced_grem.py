import itertools
import numpy as np
import pandas as pd
from tqdm import tqdm
from Futures_Statistics.NN.OurGOOD_CUSTOM_STUFF.GREM_BREAD_AND_CAKE_FACTORIES import NOOH_ENTROPY_GREM_FACTORY as factory
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.random import G_R_E_M_editor as Grem
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.NN.OurGOOD_CUSTOM_STUFF.GREM_BREAD_AND_CAKE_FACTORIES import FEATURES as ff
from Futures_Statistics.NN.OurGOOD_CUSTOM_STUFF.GREM_BREAD_AND_CAKE_FACTORIES import FEATURES_CORRELATION_TEST as f
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
from Futures_Statistics.Wrappers import printc
ANH = ANH_backTest(fees=0)
large_df = pd.DataFrame(columns=['how_many_features_used', 'which_features_used', 'threshold', 'score_weights', 'familiarity', 'look_back', 'look_back', 'net', 'trades_counter', 'avg_profit_per_trade', 'win_rate', 'model'])

#declare to parameters and call cook
start_date = '2024-01-01T00:00:00Z'
end_date = '2024-01-31T00:00:00Z' #'2024-10-31T00:00:00Z'
test_start_date = '2024-11-01 00:00:00'
test_end_date = '2024-12-31 00:00:00'
n = 1
mode = 'day'
coin = 'APT/USDT'
# 0,1 are for features, 2,3,4 are for predictions
#0,1 are for how many snaphsots of features
SUB_ANALYSIS_INTERVAL = (1, 'hour')
parallel_train = False
file_path_for_simple = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/Services/KServices/simple_xixi1.grem'
file_path_for_advanced = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/Services/KServices/advanced_xixi1.grem'
dummy_columns = ['close_mean', 'price_change_mean', 'sma_50', 'macd']
normalize_features = True
grem_simple = Grem.GremEditor()
parameter_columns = ['look_back', 'num_bins', 'taf', 'takeouts']
reward_columns = ['gross', 'net', 'avg_profit_per_trade', 'cases_counter', 'avg_trade_duration', 'statistics']
grem_simple.create(key_columns=dummy_columns, parameter_columns=parameter_columns, reward_columns=reward_columns)
grem_simple.save(file_path=file_path_for_simple)
grem_simple.open(file_path=file_path_for_simple)
grem_advanced = Grem.GremEditor()
grem_advanced.create(key_columns=dummy_columns, parameter_columns=parameter_columns, reward_columns=reward_columns)
grem_advanced.save(file_path=file_path_for_advanced)
grem_advanced.open(file_path=file_path_for_advanced)


#cook part!
train_data = mdfc.get_ohlcv_data(coin, start_date, end_date)
train_data = uiui.reverse_timestamp_conversion(train_data)
start_date, checked = uiui.check_and_update_start_date(train_data, start_date)
general_ranges = uiui.split_ranges(start_date, end_date, n, mode)


for range_start, range_end in general_ranges:
    printc(f"Training on range {range_start} to {range_end}", color='yellow')
    advanced_features = ff.advanced_features_calculation(this_start=range_start, this_end=range_end, df=train_data, columns=dummy_columns, sub_analysis_interval=SUB_ANALYSIS_INTERVAL, normalize_features=normalize_features, return_df=False)
    normal_features = ff.compute_features(train_data[(train_data['timestamp'] >= range_start) & (train_data['timestamp'] <= range_end)], dummy_columns, normalize=normalize_features)
    trained_df = factory.NOOH_ENTROPY_TRAIN_RANGE(df=train_data[(train_data['timestamp'] >= range_start) & (train_data['timestamp'] <= range_end)], start=range_start, end=range_end, do_parallel=True, cores=3)
    idx_for_simple = grem_simple.add_features_row(row=normal_features)
    idx_for_advanced = grem_advanced.add_features_row(row=advanced_features)
    for _, row in trained_df.iterrows():
        grem_simple.add_params_row(row=row, feature_index=idx_for_simple)
    for _, row in trained_df.iterrows():
        grem_advanced.add_params_row(row=row, feature_index=idx_for_advanced)

grem_simple.save(file_path=file_path_for_simple)
grem_advanced.save(file_path=file_path_for_advanced)
print(grem_advanced.features_df.head(5))

printc(f"Grems created succesfully !!!", color='green')
all_possible_columns = (['close_mean', 'close_std', 'price_change_mean', 'price_change_std','sma_50', 'macd', 'rsi', 'atr', 'boll_upper', 'boll_middle', 'boll_lower', 'obv',
                            'cmf', 'adx', 'mfi', 'vwap'])

columns_to_use_list = f.main(df=train_data, n=n, mode=mode, columns=all_possible_columns, do_plot=False)
best_net = 0
thresholds = [0, 5, 10, 15]
avg_pnl_and_net_weights = [[0.5, 0.5], [0.4, 0.6], [0.6, 0.4]]
familiarity_levels = [None, 70,80,90]
look_backs = [180, 360, 12*60, 24*60]
#TODO: fix the combinations of the features
# total_iterations = sum(
#         len(list(itertools.combinations(all_possible_columns, size))) * len(look_backs) * len(thresholds) * len(avg_pnl_and_net_weights) * len(familiarity_levels)
#         for size in range(5, 7)
#     )
total_iterations = len(look_backs) * len(thresholds) * len(avg_pnl_and_net_weights) * len(familiarity_levels) * len(columns_to_use_list) * 2
pbar = tqdm(total=total_iterations, desc="Running Back-tests")



total_test_data = mdfc.get_ohlcv_data(coin, test_start_date, test_end_date)
total_test_data = pd.DataFrame(total_test_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
total_test_data = uiui.reverse_timestamp_conversion(total_test_data)
# try:
# for feature_combo_size in range(5, 7):
# for key_columns in itertools.combinations(all_possible_columns, feature_combo_size):
for key_columns in columns_to_use_list:
    key_columns = list(key_columns)
    if len(key_columns)<2:  continue
    printc(f"Using columns: {key_columns}", color='green')

    temp_df = pd.DataFrame(columns=key_columns)

    #update features dataset

    df_to_replace_simple = pd.DataFrame(columns=key_columns)
    df_to_replace_advanced = pd.DataFrame(columns=key_columns)
    for range_start, range_end in general_ranges:
        advanced_features = ff.advanced_features_calculation(this_start=range_start, this_end=range_end,
                                                             df=train_data, columns=key_columns,
                                                             sub_analysis_interval=SUB_ANALYSIS_INTERVAL,
                                                             normalize_features=normalize_features,
                                                             return_df=False)
        df_to_replace_advanced = uiui.append(df_to_replace_advanced, advanced_features)
        normal_features = ff.compute_features(
            train_data[(train_data['timestamp'] >= range_start) & (train_data['timestamp'] <= range_end)],
            key_columns, normalize=normalize_features, return_df=True)
        df_to_replace_simple = uiui.append(df_to_replace_simple, normal_features)

    # fix-delete later.
    # grem_simple.params_df = grem_advanced.params_df
    # grem_simple.features_df = df_to_replace_simple
    # exit()


    grem_simple.update_features_df(new_features_df=df_to_replace_simple, file_path=file_path_for_simple)
    grem_simple.save(file_path=file_path_for_simple)
    grem_simple.open(file_path=file_path_for_simple)
    # printc(f"Simple grem updated succesfully !!!", color='green')
    # printc(f"Trying to update advanced grem, incoming = \n{df_to_replace_advanced}", color='green')
    grem_advanced.update_features_df(new_features_df=df_to_replace_advanced, file_path=file_path_for_advanced)
    grem_advanced.save(file_path=file_path_for_advanced)
    grem_advanced.open(file_path=file_path_for_advanced)

    for threshold in thresholds:
        for weights in avg_pnl_and_net_weights:
                for look_back in look_backs:

                    total_net, avg_profit_per_trade, cases_counter, win_rate, profits_list = factory.test(model=grem_simple, df=total_test_data, look_back=look_back, pnl_threshold=threshold, score_weights=weights, normalize_features=normalize_features)
                    won_cases = sum([1 for x in profits_list if x > 0])
                    new_row = {
                        'how_many_features_used': len(key_columns),
                        'which_features_used': key_columns,
                        'threshold': threshold,
                        'score_weights': weights,
                        'familiarity': 'notused',
                        'look_back': look_back,
                        'net': sum(profits_list),
                        'trades_counter': cases_counter,
                        'avg_profit_per_trade': avg_profit_per_trade,
                        'win_rate': won_cases / cases_counter * 100 if cases_counter != 0 else 0,
                        'model': 'simple'
                    }
                    if new_row['net'] > best_net:
                        best_net = new_row['net']
                        best_row = new_row
                        print(f"New Best Net: {best_net}, Best Row: {best_row}")

                    total_net, avg_profit_per_trade, cases_counter, win_rate, profits_list = factory.test_advanced(
                        model=grem_advanced, df=total_test_data, sub_analysis_interval=SUB_ANALYSIS_INTERVAL, look_back=look_back,
                        pnl_threshold=threshold, score_weights=weights, normalize_features=normalize_features)
                    won_cases = sum([1 for x in profits_list if x > 0])
                    new_row = {
                        'how_many_features_used': len(key_columns),
                        'which_features_used': key_columns,
                        'threshold': threshold,
                        'score_weights': weights,
                        'familiarity': 'notused',
                        'look_back': look_back,
                        'net': sum(profits_list),
                        'trades_counter': cases_counter,
                        'avg_profit_per_trade': avg_profit_per_trade,
                        'win_rate': won_cases / cases_counter * 100 if cases_counter != 0 else 0,
                        'model': 'advanced'
                    }
                    if new_row['net'] > best_net:
                        best_net = new_row['net']
                        best_row = new_row
                        print(f"New Best Net: {best_net}, Best Row: {best_row}")


                    large_df.loc[len(large_df)] = new_row
                    if len(large_df)%50==0: large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/Services/KServices/Kwnstantina_nooh_entropy_grem_features_check.csv')
                    pbar.update(2)
pbar.close()
# except Exception as e:
#     print(f"Error: {e}")
#     pbar.close()

print(f"This file produced a csv to analyse the grem model of parameters : start_date = {start_date}, end_date = {end_date}, n = {n}, mode = {mode}, coin = {coin}. CSV SAVED IN FILE : /Futures_Statistics/Services/KServices/Kwnstantina_nooh_entropy_grem_features_check.csv")