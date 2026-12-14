import pandas as pd
from tqdm import tqdm
from ast import literal_eval
from Futures_Statistics.NN.OurGOOD_CUSTOM_STUFF.GREM_BREAD_AND_CAKE_FACTORIES import NOOH_CENTRIC_GREM_FACTORY as factory
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.random import G_R_E_M_editor as Grem
from Futures_Statistics.random import GREM_Stage2 as Grem2
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.NN.OurGOOD_CUSTOM_STUFF.GREM_BREAD_AND_CAKE_FACTORIES import FEATURES_CORRELATION_TEST as f
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
ANH = ANH_backTest(fees=0)
large_df = pd.DataFrame(columns=['which_features_used', 'threshold', 'score_weights', 'familiarity', 'look_back', 'look_back', 'net', 'trades_counter', 'avg_profit_per_trade', 'win_rate'])

name='part_1'
def split_list_in_four(lst):
    # Calculate the length of each part
    part_length = len(lst) // 4

    # Split the list into four parts
    first_part = lst[:part_length]
    second_part = lst[part_length:2 * part_length]
    third_part = lst[2 * part_length:3 * part_length]
    fourth_part = lst[3 * part_length:]

    return first_part, second_part, third_part, fourth_part

def split_list_in_three(lst):
    # Calculate the length of each part
    part_length = len(lst) // 3

    # Split the list into three parts
    first_part = lst[:part_length]
    second_part = lst[part_length:2 * part_length]
    third_part = lst[2 * part_length:]

    return first_part, second_part, third_part


#declare to parameters and call cook
start_date = '2024-01-01T00:00:00Z'
end_date = '2024-11-30T00:00:00Z' #'2024-10-31T00:00:00Z'
# end_date = '2024-11-30T00:00:00Z' #'2024-10-31T00:00:00Z'
test_start_date = '2024-12-01T00:00:00Z'
test_end_date = '2025-01-31T00:00:00Z'

n = 1
mode = 'day'
coin = 'ADA/USDT'
name_grem = 'ada_general_jan24_nov24_base_1_day'

filepath = factory.cook(start_date=start_date, end_date=end_date, n=n, mode=mode, coin=coin, key_columns=['close_mean', 'close_std'], normalize_features=True, model_attribute='predictive', name=name_grem)
model = Grem.GremEditor()
model.open(file_path=filepath)
new_filepath = model.copy(original_path=filepath, new_path=f"{name}_copy_to_use.grem")
model.open(file_path=new_filepath)


general_df = mdfc.get_ohlcv_data(coin, start_date, end_date, get_from_foldr=True)
train_df = pd.DataFrame(general_df, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
normalize_features = True

test_data = mdfc.get_ohlcv_data(coin, test_start_date, test_end_date, get_from_foldr=True)
test_df = pd.DataFrame(test_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
test_df = uiui.reverse_timestamp_conversion(test_df)

best_net = 0
# get params from csv
# csv_path='C:/Users/james/Downloads/output_nesto_cooks_teil_8_apt_predictive.csv'
# configurations_df = pd.read_csv(csv_path)
# configurations_df = configurations_df[(configurations_df['avg_profit']> 0.25) & (configurations_df['win_rate'] > 65) & (configurations_df['cases_counter'] > 15)]
# print(configurations_df)
# results_list = []
# pbar = tqdm(total=len(configurations_df), desc='Running combinations')
# for index, row in configurations_df.iterrows():
#     print(f"Current row:\n{row}")
#     features_used = literal_eval(row['features_used'])
#     if isinstance(features_used, tuple):
#         features_used = list(features_used)
#     configuration = {
#         'FEATURES_USED': features_used,#literal_eval(row['features_used']),
#         'AT_LEAST_PROFIT_THRESHOLD': row['at_least_profit_threshold'],
#         'CHANGING_THRESHOLD': row['changing_threshold'],
#         'CLOSE_CONDITION': row['close_condition'],
#         'DEPTH': row['depth'],
#         'LOOK_BACK': int(row['look_back']),
#         'STOP-LOSS': row['stoploss'],
#         'MODEL_ATTRIBUTE': 'predictive',
#         'NORMALIZED_FEATURES': True,
#     }
#     print(f"Current configuration:\n{configuration}")
#     current_depth = configuration['DEPTH']
#     #fix up the stage 1 model
#     filepath = narcist_nesto.nesto_cooks(start_date=start_date, end_date=end_date, analysis_n=n, analysis_mode=mode, coin=coin, key_columns=configuration['FEATURES_USED'], normalized_features=configuration['NORMALIZED_FEATURES'], model_attribute=configuration['MODEL_ATTRIBUTE'])
#     stage1 = Grem.GremEditor()
#     stage1.open(file_path=filepath)
#
#     #fix up the stage 2 model
#     stage2_grem = Grem2.Stage2Grem()
#     file_path_stage2 = stage2_grem.convert_to_lstm_with_horizon(grem_file_path=filepath, lstm_output_path=f"nesto_{current_depth}_tempo.keras")
#     stage2_grem.load_model(file_path=file_path_stage2)
#
#     response_of_stage_1 = narcist_nesto.test_stoploss_support(test_df=test_df, model=stage1, look_back=configuration['LOOK_BACK'], depth=configuration['DEPTH'], stoploss=configuration['STOP-LOSS'], cloz=configuration['CLOSE_CONDITION'], changing_threshold=configuration['CHANGING_THRESHOLD'], at_least_profit_threshold=configuration['AT_LEAST_PROFIT_THRESHOLD'], normalized=normalize_features)
#     print(response_of_stage_1)
#     results_list.append(response_of_stage_1.add({'model': 'stage1_predictive', 'prediction_type': 'unsupported'}))
#     if response_of_stage_1['net'] > best_net:
#         best_net = response_of_stage_1['net']
#         print(f'Best net: {best_net}: with config: {results_list[-1]}')
#
#
#     response_of_stage_2 = narcist_nesto.test_stoploss_support(test_df=test_df, model=stage2_grem, look_back=configuration['LOOK_BACK'], depth=configuration['DEPTH'], stoploss=configuration['STOP-LOSS'], cloz=configuration['CLOSE_CONDITION'], changing_threshold=configuration['CHANGING_THRESHOLD'], at_least_profit_threshold=configuration['AT_LEAST_PROFIT_THRESHOLD'], normalized=normalize_features, stage_2_grem_restrain_prediction=False)
#     print(response_of_stage_2)
#     results_list.append(response_of_stage_2.add({'model': 'stage2_predictive', 'prediction_type': 'free'}))
#     if response_of_stage_1['net'] > best_net:
#         best_net = response_of_stage_1['net']
#         print(f'Best net: {best_net}: with config: {results_list[-1]}')
#
#
#     response_of_stage_3 = narcist_nesto.test_stoploss_support(test_df=test_df, model=stage2_grem,
#                                                               look_back=configuration['LOOK_BACK'],
#                                                               depth=configuration['DEPTH'],
#                                                               stoploss=configuration['STOP-LOSS'],
#                                                               cloz=configuration['CLOSE_CONDITION'],
#                                                               changing_threshold=configuration['CHANGING_THRESHOLD'],
#                                                               at_least_profit_threshold=configuration[
#                                                                   'AT_LEAST_PROFIT_THRESHOLD'],
#                                                               normalized=normalize_features,
#                                                               stage_2_grem_restrain_prediction=True)
#     print(response_of_stage_3)
#     results_list.append(response_of_stage_3.add({'model': 'stage2_predictive', 'prediction_type': 'restrained'}))
#     if response_of_stage_1['net'] > best_net:
#         best_net = response_of_stage_1['net']
#         print(f'Best net: {best_net}: with config: {results_list[-1]}')
#     # print('passed a true')
#     pbar.add(1)

#+-+-+-+-+-+-+-+-+-+





thresholds = [0, 5, 10, 15]
avg_pnl_and_net_weights = [[0.5, 0.5], [0.4, 0.6], [0.6, 0.4]]
look_backs = [180, 360, 960]
counter = 0
all_possible_columns = ['close_mean', 'close_std', 'price_change_mean', 'price_change_std', 'sma_50', 'macd', 'rsi', 'atr', 'cmf', 'adx', 'vwap']
features_list = f.main(df=train_df, n=n, mode=mode, columns=all_possible_columns, do_plot=False)

results_list = []
features_list = [list(x) for x in features_list if len(list(x))>3]
part_1, part_2, part_3 = split_list_in_three(features_list)

part_1 = [['vwap', 'rsi'], ['macd', 'adx']]
total_iterations = len(part_1)*len(look_backs)*len(avg_pnl_and_net_weights)*len(thresholds)

pbar = tqdm(total=total_iterations, desc='Running nachos')
for key_columns in part_1:
        factory.rebase_features_df(filepath=filepath, start_date=start_date, end_date=end_date, n=n, mode=mode, coin=coin, key_columns=key_columns, normalize_features=normalize_features, model_attribute='predictive')

        for weights in avg_pnl_and_net_weights:
            # stage2_model = Grem2.Stage2Grem(grem_weights=)
            # stage2_filepath = stage2_model.convert_to_lstm(grem_file_path=filepath,
            #                                                lstm_output_path='test_nooh_centric.keras')
            # stage2_model.load_model(stage2_filepath)

            for threshold in thresholds:
                    for look_back in look_backs:

                        #TODO: UPDATE TEST TO CHECK GREM CLASSIFICATION (STAGE)
                        total_net, avg_profit_per_trade, cases_counter, win_rate, profits_list = factory.test(
                            model=model, df=test_df, look_back=look_back, pnl_threshold=threshold,
                            score_weights=weights, normalize_features=normalize_features)
                        won_cases = sum([1 for x in profits_list if x > 0])
                        new_row = {
                            'how_many_features_used': len(key_columns),
                            'which_features_used': key_columns,
                            'threshold': threshold,
                            'score_weights': weights,
                            'look_back': look_back,
                            'net': sum(profits_list),
                            'trades_counter': cases_counter,
                            'avg_profit_per_trade': avg_profit_per_trade,
                            'win_rate': won_cases/cases_counter * 100 if cases_counter != 0 else 0,
                            'model_attribute': 'stage1_predictive'
                        }

                        if new_row['net'] > best_net:
                            best_net = new_row['net']
                            best_row = new_row
                            print(f"New Best Net: {best_net}, Best Row: {best_row}")
                        large_df.loc[len(large_df)] = new_row

                        if counter % 10 == 0:
                            large_df.to_csv(f'ada_nooh_centric_gamhse_ta.csv')
                        counter+=1
                        pbar.update(1)



pbar.close()
results_df = pd.DataFrame(results_list)
results_df.to_csv('ada_kwnstantina_gamise_ta_1.csv')
