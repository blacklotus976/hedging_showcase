import itertools
import pandas as pd
from tqdm import tqdm
from Futures_Statistics.NN.OurGOOD_CUSTOM_STUFF.GREM_BREAD_AND_CAKE_FACTORIES import NOOH_CENTRIC_GREM_FACTORY as factory
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.random import G_R_E_M_editor as Grem
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.NN.OurGOOD_CUSTOM_STUFF.GREM_BREAD_AND_CAKE_FACTORIES import FEATURES as ff, FEATURES_CORRELATION_TEST as f
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
ANH = ANH_backTest(fees=0)
large_df = pd.DataFrame(columns=['how_many_features_used', 'which_features_used', 'threshold', 'score_weights', 'familiarity', 'look_back', 'look_back', 'net', 'trades_counter', 'avg_profit_per_trade', 'win_rate'])

#declare to parameters and call cook
start_date = '2024-01-01T00:00:00Z'
end_date = '2024-10-31T00:00:00Z' #'2024-10-31T00:00:00Z'
test_start_date = '2024-11-01 00:00:00'
test_end_date = '2025-01-31 00:00:00'
n = 2
model_attribute='predictive'
mode = 'day'
coin = 'APT/USDT'
# coins_to_use = [coin, 'BTC/USDT', 'ETH/USDT', 'BNB/USDT', 'ADA/USDT', 'SOL/USDT', 'XRP/USDT', 'DOT/USDT', 'DOGE/USDT']
coins_to_use = [coin]#, 'BTC/USDT', 'ETH/USDT', 'SOL/USDT', 'KAS/USDT', 'BNB/USDT']#, 'ADA/USDT']
normalize_features = True
parallel_train = False
predictive_grem_filepath = "C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/OurGOOD_CUSTOM_STUFF/NOOH_CENTRAL/predictive_test_1_year.grem"#factory.cook(start_date, end_date, n, mode, coin=coins_to_use, key_columns=['close_mean', 'sma_50', 'rsi', 'adx'], parallel_train=parallel_train, normalize_features=normalize_features, model_attribute='predictive',debug_mode=True, name='predictive_test_1_year')
# predictive_grem_filepath =
analytic_grem_filepath ="C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/OurGOOD_CUSTOM_STUFF/NOOH_CENTRAL/NOOH_CENTRAL_APT-USDT_2024-01-01T00-00-00Z_2024-10-31T00-00-00Z_2_x_day_multiple_train.grem"#= factory.cook(start_date, end_date, n, mode, coin=coins_to_use, key_columns=['close_mean', 'sma_50', 'rsi', 'adx'], parallel_train=parallel_train, normalize_features=normalize_features, model_attribute='analytic')


# filepath = factory.cook(start_date, end_date, n, mode, coin=coins_to_use, key_columns=['close_mean', 'sma_50', 'rsi', 'adx'], parallel_train=parallel_train, normalize_features=normalize_features)
# file_path = "C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/OurGOOD_CUSTOM_STUFF/NOOH_CENTRAL/NOOH_CENTRAL_APT-USDT_2024-01-01T00-00-00Z_2024-10-31T00-00-00Z_1_x_day_multiple_train.grem"
# all_possible_columns = (['close_mean', 'close_std', 'price_change_mean', 'price_change_std',
#                             'sma_50', 'ema_50', 'macd', 'macd_signal', 'rsi', 'stoch_k', 'stoch_d'
#                             , 'atr', 'boll_upper', 'boll_middle', 'boll_lower', 'obv', 'z_score',
#                             'cmf', 'adx', 'mfi', 'vwap']) #left out: williams_r, hilbert_transform,

all_possible_columns = (['close_mean', 'price_change_mean',
                            'sma_50', 'macd', 'rsi',
                            'atr',
                            'cmf', 'adx', 'vwap']) #left out: williams_r, hilbert_transform,
analytic_model = Grem.GremEditor()
analytic_model.open(file_path=analytic_grem_filepath)
predictive_model = Grem.GremEditor()
predictive_model.open(file_path=predictive_grem_filepath)

best_net = 0
thresholds = [0, 5, 10, 15]
avg_pnl_and_net_weights = [[0.5, 0.5], [0.4, 0.6], [0.6, 0.4]]
familiarity_levels = [None, 70,80,90]
look_backs = [180, 360, 960, 960+1440]
# total_iterations = sum(
#         len(list(itertools.combinations(all_possible_columns, size))) * len(look_backs) * len(thresholds) * len(avg_pnl_and_net_weights) * len(familiarity_levels)
#         for size in range(5, 7)
#     )


train_data = mdfc.get_ohlcv_data(coin, start_date, end_date)
train_df = pd.DataFrame(train_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
train_df = uiui.reverse_timestamp_conversion(train_df)
print(train_df['timestamp'].iloc[0])

all_columns = f.main(df=train_df, n=n, mode=mode, columns = all_possible_columns, do_plot=False)
total_iterations = len(all_columns)* len(look_backs) * len(thresholds) * len(avg_pnl_and_net_weights) * len(familiarity_levels)
pbar = tqdm(total=total_iterations, desc="Running Back-tests")
test_data = mdfc.get_ohlcv_data(coin, test_start_date, test_end_date)
test_df = pd.DataFrame(test_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
test_df = uiui.reverse_timestamp_conversion(test_df)

start_date, chcked = uiui.check_and_update_start_date(train_df, start_date)
ranges = uiui.split_ranges(start_date, end_date, n, mode)


# try:
# for feature_combo_size in range(5, 7):
#     for key_columns in itertools.combinations(all_possible_columns, feature_combo_size):
#         key_columns = list(key_columns)
for key_columns in all_columns:
        temp_df = pd.DataFrame(columns=key_columns)

        #update features dataset
        for range_start, range_end in ranges:
            df = train_df[(train_df['timestamp'] >= range_start) & (train_df['timestamp'] <= range_end)]
            features = ff.compute_features(df.copy(), key_columns, normalize=normalize_features)
            temp_df.loc[len(temp_df)] = features
        analytic_model.update_features_df(new_features_df=temp_df, file_path=analytic_grem_filepath)
        analytic_model.save(file_path=analytic_grem_filepath)
        analytic_model.open(file_path=analytic_grem_filepath)

        temp_df1 = pd.DataFrame(columns=key_columns)
        for range_start, range_end in ranges:
            features_and_train_range = uiui.split_range_23(range_start, range_end)
            feature_start_date, feature_end_date = features_and_train_range[0]
            df_for_features = train_df[(train_df['timestamp'] >= feature_start_date) & (train_df['timestamp'] <= feature_end_date)]
            features = ff.compute_features(df_for_features, key_columns=key_columns, normalize=normalize_features)
            temp_df1.loc[len(temp_df1)] = features
        predictive_model.update_features_df(new_features_df=temp_df1, file_path=predictive_grem_filepath)
        predictive_model.save(file_path=predictive_grem_filepath)
        predictive_model.open(file_path=predictive_grem_filepath)


        for threshold in thresholds:
            for weights in avg_pnl_and_net_weights:
                for fam in familiarity_levels:
                    for look_back in look_backs:

                        #analytic test
                        total_net, avg_profit_per_trade, cases_counter, win_rate, profits_list = factory.test(
                            model=analytic_model, df=test_df, look_back=look_back, pnl_threshold=threshold,
                            score_weights=weights, normalize_features=normalize_features)
                        won_cases = sum([1 for x in profits_list if x > 0])
                        new_row = {
                            'how_many_features_used': len(key_columns),
                            'which_features_used': key_columns,
                            'threshold': threshold,
                            'score_weights': weights,
                            'familiarity': fam,
                            'look_back': look_back,
                            'net': sum(profits_list),
                            'trades_counter': cases_counter,
                            'avg_profit_per_trade': avg_profit_per_trade,
                            'win_rate': won_cases/cases_counter * 100 if cases_counter != 0 else 0,
                            'model_attribute': 'analytic'
                        }

                        if new_row['net'] > best_net:
                            best_net = new_row['net']
                            best_row = new_row
                            print(f"New Best Net: {best_net}, Best Row: {best_row}")
                        large_df.loc[len(large_df)] = new_row

                        total_net, avg_profit_per_trade, cases_counter, win_rate, profits_list = factory.test(
                            model=predictive_model, df=test_df, look_back=look_back, pnl_threshold=threshold,
                            score_weights=weights, normalize_features=normalize_features)
                        won_cases = sum([1 for x in profits_list if x > 0])
                        new_row = {
                            'how_many_features_used': len(key_columns),
                            'which_features_used': key_columns,
                            'threshold': threshold,
                            'score_weights': weights,
                            'familiarity': fam,
                            'look_back': look_back,
                            'net': sum(profits_list),
                            'trades_counter': cases_counter,
                            'avg_profit_per_trade': avg_profit_per_trade,
                            'win_rate': won_cases / cases_counter * 100 if cases_counter != 0 else 0,
                            'model_attribute': 'predictive'
                        }

                        if new_row['net'] > best_net:
                            best_net = new_row['net']
                            best_row = new_row
                            print(f"New Best Net: {best_net}, Best Row: {best_row}")
                        large_df.loc[len(large_df)] = new_row


                        if len(large_df)%50==0: large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/Services/KServices/K_nooh_centric_grem_features_check_newest.csv')
                        pbar.update(1)
pbar.close()
# except Exception as e:
#     print(f"Error: {e}")
#     pbar.close()

print(f"This file produced a csv to analyse the grem model of parameters : start_date = {start_date}, end_date = {end_date}, n = {n}, mode = {mode}, coin = {coin}. CSV SAVED IN FILE : /Futures_Statistics/Services/KServices/K_nooh_centric_grem_features_check_newest.csv")