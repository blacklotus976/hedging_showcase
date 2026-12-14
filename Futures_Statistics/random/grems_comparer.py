import numpy as np
import pandas as pd
from tqdm import tqdm

from Futures_Statistics.NN.OurGOOD_CUSTOM_STUFF.GREM_BREAD_AND_CAKE_FACTORIES import NOOH_CENTRIC_GREM_FACTORY as factory
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.random import G_R_E_M_editor as Grem
from Futures_Statistics.random import GREM_Stage2 as Grem2
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.NN.OurGOOD_CUSTOM_STUFF.GREM_BREAD_AND_CAKE_FACTORIES import FEATURES as ff
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
ANH = ANH_backTest(fees=0)
large_df = pd.DataFrame(columns=['which_features_used', 'threshold', 'score_weights', 'familiarity', 'look_back', 'look_back', 'net', 'trades_counter', 'avg_profit_per_trade', 'win_rate'])

#declare to parameters and call cook
start_date = '2024-01-01T00:00:00Z'
end_date = '2024-01-31T00:00:00Z' #'2024-10-31T00:00:00Z'
test_start_date = '2024-11-01 00:00:00'
test_end_date = '2025-01-31 00:00:00'
n = 3
mode = 'day'
coin = 'APT/USDT'
# coins_to_use = [coin, 'BTC/USDT', 'ETH/USDT', 'BNB/USDT', 'ADA/USDT', 'SOL/USDT', 'XRP/USDT', 'DOT/USDT', 'DOGE/USDT']
coins_to_use = [coin]#, 'BTC/USDT', 'ETH/USDT', 'SOL/USDT', 'KAS/USDT', 'BNB/USDT', 'ADA/USDT']
normalize_features = True
parallel_train = False
filepath, skipped_first = factory.cook(start_date, end_date, n, mode, coin=coins_to_use, key_columns=['close_mean', 'sma_50', 'rsi', 'adx'], parallel_train=parallel_train)
if skipped_first == True: exit("No data to train on")

# Step 1: Load Stage 2 GREM
stage2_grem = Grem2.Stage2Grem(grem_weights=[0.4,0.6])
# stage2_grem.load_grem_file(file_path=filepath)

# Step 2: Convert GREM to LSTM and train it
file_path_stage2 = stage2_grem.convert_to_lstm(grem_file_path=filepath, lstm_output_path="convertio_test.keras")

# Step 3: Load the trained LSTM model
stage2_grem.load_model(file_path=file_path_stage2)

# all_possible_columns = (['close_mean', 'close_std', 'price_change_mean', 'price_change_std',
#                             'sma_50', 'ema_50', 'macd', 'macd_signal', 'rsi', 'stoch_k', 'stoch_d'
#                             , 'atr', 'boll_upper', 'boll_middle', 'boll_lower', 'obv', 'z_score',
#                             'cmf', 'adx', 'mfi', 'vwap']) #left out: williams_r, hilbert_transform,

key_columns = ['close_mean', 'sma_50', 'rsi', 'adx']
model = Grem.GremEditor()
model.open(file_path=filepath)

best_net = 0
thresholds = [0, 5, 10, 15]
# avg_pnl_and_net_weights = [[0.5, 0.5], [0.4, 0.6], [0.6, 0.4]]
familiarity_levels = [None, 70,80,90]
look_backs = [60, 120, 180, 360, 12*60, 24*60]
total_iterations = len(look_backs) * len(thresholds)  * len(familiarity_levels) * 2 #* len(avg_pnl_and_net_weights)
pbar = tqdm(total=total_iterations, desc="Running Back-tests")


# Collect data for each coin
# coin_data = {}
# for c in coins_to_use:
#     coin_data[c] = mdfc.get_ohlcv_data(c, start_date, end_date)
#     coin_data[c] = uiui.reverse_timestamp_conversion(pd.DataFrame(coin_data[c], columns=['timestamp', 'open', 'high', 'low', 'close', 'volume']))
#

data = mdfc.get_ohlcv_data(coin, start_date, end_date)
# Compute correlations with the first coin
# base_coin = coins_to_use[0]
# base_coin_df = coin_data[base_coin]
# correlations = {}
# for c in coins_to_use[1:]:
#     correlations[c] = base_coin_df['close'].corr(coin_data[c]['close'])
#     print(f"Correlation of {c} with {base_coin}: {correlations[c]}")


ranges = uiui.split_ranges(start_date, end_date, n, mode)
total_train_data = mdfc.get_ohlcv_data(coin, ranges[0][0], ranges[-1][1])
total_train_data = uiui.reverse_timestamp_conversion(total_train_data)

total_test_data = mdfc.get_ohlcv_data(coin, test_start_date, test_end_date)
total_test_data = pd.DataFrame(total_test_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
try:
    for threshold in thresholds:
        # for weights in avg_pnl_and_net_weights:
            for fam in familiarity_levels:
                for look_back in look_backs:
                    #grem prediction
                    current_index = look_back
                    cases_counter = 0
                    won_cases = 0
                    profits_list = []
                    while current_index < len(total_test_data) -1:
                        temp_df_for_features = total_test_data[current_index - look_back:current_index]
                        current_features = ff.compute_features(temp_df_for_features, key_columns)

                        best_row, familiarity = model.make_prediction(current_features=current_features, method="kdtree", weights=[0.4,0.6])
                        if best_row['net'] < threshold:
                            current_index += 1
                            continue
                        if fam is not None and familiarity < fam:
                            current_index += 1
                            continue

                        params = best_row.to_dict()
                        takeouts = eval(params['takeouts']) if isinstance(params['takeouts'], str) else params['takeouts']
                        look_back = int(params['look_back']) if isinstance(params['look_back'], (str, pd.Series)) else params['look_back']
                        central_area = int(params['central_area']) if isinstance(params['central_area'], (str, pd.Series)) else params['central_area']
                        net, end_index = ANH.NOOH_auto_adjsuted_SUS_CENTRIC_ONE_SESSION(
                            df=total_test_data,
                            current_i=current_index,
                            how_many_targets=3,
                            takeouts=takeouts,
                            look_back=look_back,
                            central_area=central_area,
                        )
                        if net == 0:
                            break  # Stop if no profit (0 profit indicates df end
                        current_index = end_index
                        cases_counter += 1
                        if net > 0: won_cases += 1
                        profits_list.append(net)

                    avg_profit_per_trade = np.mean(profits_list) if profits_list else 0
                    new_row = {
                        'which_features_used': key_columns,
                        'threshold': threshold,
                        'score_weights': [0.4,0.6],
                        'familiarity': fam,
                        'look_back': look_back,
                        'net': sum(profits_list),
                        'trades_counter': cases_counter,
                        'avg_profit_per_trade': avg_profit_per_trade,
                        'win_rate': won_cases/cases_counter * 100 if cases_counter != 0 else 0,
                        "model": "grem",
                    }

                    if new_row['net'] > best_net:
                        best_net = new_row['net']
                        best_row = new_row
                        print(f"New Best Net: {best_net}, Best Row: {best_row}")
                    large_df.loc[len(large_df)] = new_row



                    #lstm prediction
                    current_index = look_back
                    cases_counter = 0
                    won_cases = 0
                    profits_list = []
                    while current_index < len(total_test_data) - 1:
                        temp_df_for_features = total_test_data[current_index - look_back:current_index]
                        current_features = ff.compute_features(temp_df_for_features, key_columns)

                        best_row = stage2_grem.predict(current_features)
                        print(f"lstm prediction [debug]:{best_row}")
                        # if best_row['net'] < threshold:
                        #     current_index += 1
                        #     continue


                        # params = best_row.to_dict()
                        takeouts = eval(params['takeouts']) if isinstance(params['takeouts'], str) else params[
                            'takeouts']
                        look_back = int(params['look_back']) if isinstance(params['look_back'], (str, pd.Series)) else \
                        params['look_back']
                        central_area = int(params['central_area']) if isinstance(params['central_area'],
                                                                                 (str, pd.Series)) else params[
                            'central_area']
                        net, end_index = ANH.NOOH_auto_adjsuted_SUS_CENTRIC_ONE_SESSION(
                            df=total_test_data,
                            current_i=current_index,
                            how_many_targets=3,
                            takeouts=takeouts,
                            look_back=look_back,
                            central_area=central_area,
                        )
                        if net == 0:
                            break  # Stop if no profit (0 profit indicates df end
                        current_index = end_index
                        cases_counter += 1
                        if net > 0: won_cases += 1
                        profits_list.append(net)

                    avg_profit_per_trade = np.mean(profits_list) if profits_list else 0
                    new_row = {
                        'which_features_used': key_columns,
                        'threshold': threshold,
                        'score_weights': [0.4, 0.6],
                        'familiarity': fam,
                        'look_back': look_back,
                        'net': sum(profits_list),
                        'trades_counter': cases_counter,
                        'avg_profit_per_trade': avg_profit_per_trade,
                        'win_rate': won_cases / cases_counter * 100 if cases_counter != 0 else 0,
                        "model": "grem_stage_2",
                    }

                    if new_row['net'] > best_net:
                        best_net = new_row['net']
                        best_row = new_row
                        print(f"New Best Net: {best_net}, Best Row: {best_row}")
                    large_df.loc[len(large_df)] = new_row







                    large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/Services/KServices/K_nooh_centric_grem_features_check.csv')
                    pbar.update(2)
    pbar.close()
except Exception as e:
    print(f"Error: {e}")
    pbar.close()

print(f"This file produced a csv to analyse the grem model of parameters : start_date = {start_date}, end_date = {end_date}, n = {n}, mode = {mode}, coin = {coin}. CSV SAVED IN FILE : /Futures_Statistics/Services/KServices/K_nooh_centric_grem_features_check.csv")