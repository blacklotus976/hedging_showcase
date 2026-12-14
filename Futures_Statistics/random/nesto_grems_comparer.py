import pandas as pd
from tqdm import tqdm
from ast import literal_eval
from Futures_Statistics.Services.KServices import nesto_cooks_temp_k_functions_collection as nctkfc
from Futures_Statistics.NN.OurGOOD_CUSTOM_STUFF.NOOH_CENTRAL import NESTO_COOKS_CUSTOM_MODEL_SPECIAL as narcist_nesto
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.random import G_R_E_M_editor as Grem
from Futures_Statistics.random import GREM_Stage2 as Grem2
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.NN.OurGOOD_CUSTOM_STUFF.GREM_BREAD_AND_CAKE_FACTORIES import FEATURES as ff, FEATURES_CORRELATION_TEST as f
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
end_date = '2024-10-31T00:00:00Z' #'2024-10-31T00:00:00Z'
test_start_date = '2024-11-01T00:00:00Z'
test_end_date = '2024-12-31T00:00:00Z'

n = 1
mode = 'day'
coin = 'ADA/USDT'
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

df_to_lose = pd.DataFrame()
used_first=True

configuration_used_in_csv = {
        'start_date': '2023-06-01 00:00:00',
        'end_date': '2025-01-31 00:00:00',
        'analysis_configuration': (1, 'day'),
        'model_type': 'simple',
        'model_attribute': 'predictive',
        'normalize_features': True,
        'debug_statements': False,
    }


at_least_profit_thresholds = [0.5, 1]
changing_thresholds = [0.125]
stoplosses = [3]
close = ['on_exceeds', 'on_eventual', 'targeted_approach']
look_backs = [180,360,960]
depths_to_check = [1,2,3,4,5,6,7,8]
counter = 0
all_possible_columns = ['close_mean', 'close_std', 'price_change_mean', 'price_change_std', 'sma_50', 'macd', 'rsi', 'atr', 'cmf', 'adx', 'vwap']

features_list = f.main(df=train_df, n=n, mode=mode, columns=all_possible_columns, do_plot=False)
results_list = []
features_list = [list(x) for x in features_list if len(list(x))>3]
part_1, part_2, part_3 = split_list_in_three(features_list)

total_combinations = len(at_least_profit_thresholds) * len(changing_thresholds) * len(stoplosses) * len(close) * len(look_backs) * len(depths_to_check) * len(part_1)
pbar = tqdm(total=total_combinations, desc='Running back tests')

for key_columns in part_1:
    if isinstance(key_columns, tuple):
        key_columns = list(key_columns)
    counter+=1
    filepath = narcist_nesto.nesto_cooks(start_date=start_date, end_date=end_date, analysis_n=n, analysis_mode=mode, coin=coin, key_columns=key_columns, normalized_features=normalize_features, model_attribute='predictive', train_df=train_df, name=name)
    stage1 = Grem.GremEditor()
    stage1.open(file_path=filepath)
    stage2_grem = Grem2.Stage2Grem()
    file_path_stage2 = stage2_grem.convert_to_lstm_with_horizon(grem_file_path=filepath, lstm_output_path=f"{name}_nesto_{counter}_tempo.keras")
    stage2_grem.load_model(file_path=file_path_stage2)

    for at_least_profit_threshold in at_least_profit_thresholds:
        for stoploss in stoplosses:
            for cloz in close:
                for look_back in look_backs:
                    for depth in depths_to_check:
                        # response_of_stage_1 = narcist_nesto.test_stoploss_support(test_df=test_df, model=stage1,
                        #                                                           look_back=look_back,
                        #                                                           depth=depth,
                        #                                                           stoploss=stoploss,
                        #                                                           cloz=cloz,
                        #                                                           changing_threshold=0.125,
                        #                                                           at_least_profit_threshold=at_least_profit_threshold,
                        #                                                           normalized=normalize_features)
                        configuration = {
                            'model' : 'stage1_predictive',
                            'COIN': 'ADA/USDT',
                            'KEY_COLUMNS': key_columns,
                            'CLOSE_CONDITION': cloz,
                            'AT_LEAST_PROFIT_THRESHOLD': at_least_profit_threshold,
                            'CHANGING_THRESHOLD':0.125,
                            'DEPTH': depth,
                            'LOOK_BACK': look_back,
                            'STOP_LOSS': stoploss,
                            'RESTRAIN_LSTM': True ,#if row['prediction_type'] == 'free' else False,
                            'debug_statements': False
                        }

                        general_configuration = uiui.add_dict(configuration_used_in_csv, configuration)
                        response_of_stage_1 = nctkfc.check_multiple_time_controls(general_configuration)
                        if used_first:
                            df_to_lose = response_of_stage_1
                            used_first = False
                        else:
                            df_to_lose = uiui.append(df_to_lose, response_of_stage_1)
                        # response_of_stage_1['which_features_used'] = key_columns
                        # response_of_stage_1['threshold'] = at_least_profit_threshold
                        # response_of_stage_1['changing_threshold'] = 0.125
                        # response_of_stage_1['stop-loss'] = stoploss
                        # response_of_stage_1['close_condition'] = cloz
                        # response_of_stage_1['look_back'] = look_back
                        # response_of_stage_1['depth'] = depth
                        # response_of_stage_1['model'] = 'stage1_predictive'
                        # response_of_stage_1['prediction_type'] = 'unsupported'
                        #
                        # results_list.append(response_of_stage_1)
                        # if response_of_stage_1['net'] > best_net:
                        #     best_net = response_of_stage_1['net']
                        #     print(f'Best net: {best_net}: with config: {results_list[-1]}')
                        #
                        #
                        # response_of_stage_2 = narcist_nesto.test_stoploss_support(test_df=test_df, model=stage2_grem, look_back=look_back, depth=depth, stoploss=stoploss, cloz=cloz, changing_threshold=0.125, at_least_profit_threshold=at_least_profit_threshold, normalized=normalize_features, stage_2_grem_restrain_prediction=False)
                        # response_of_stage_2['which_features_used'] = key_columns
                        # response_of_stage_2['threshold'] = at_least_profit_threshold
                        # response_of_stage_2['changing_threshold'] = 0.125
                        # response_of_stage_2['stop-loss'] = stoploss
                        # response_of_stage_2['close_condition'] = cloz
                        # response_of_stage_2['look_back'] = look_back
                        # response_of_stage_2['depth'] = depth
                        # response_of_stage_2['model'] = 'stage2_predictive'
                        # response_of_stage_2['prediction_type'] = 'free'
                        #
                        #
                        # results_list.append(response_of_stage_2)
                        # if response_of_stage_2['net'] > best_net:
                        #     best_net = response_of_stage_2['net']
                        #     print(f'Best net: {best_net}: with config: {results_list[-1]}')
                        #
                        #
                        # response_of_stage_3 = narcist_nesto.test_stoploss_support(test_df=test_df, model=stage2_grem,
                        #                                                           look_back=look_back,
                        #                                                           depth=depth,
                        #                                                           stoploss=stoploss,
                        #                                                           cloz=cloz,
                        #                                                           changing_threshold=0.125,
                        #                                                           at_least_profit_threshold=at_least_profit_threshold,
                        #                                                           normalized=normalize_features,
                        #                                                           stage_2_grem_restrain_prediction=True)
                        #
                        # response_of_stage_3['which_features_used'] = key_columns
                        # response_of_stage_3['threshold'] = at_least_profit_threshold
                        # response_of_stage_3['changing_threshold'] = 0.125
                        # response_of_stage_3['stop-loss'] = stoploss
                        # response_of_stage_3['close_condition'] = cloz
                        # response_of_stage_3['look_back'] = look_back
                        # response_of_stage_3['depth'] = depth
                        # response_of_stage_3['model'] = 'stage2_predictive'
                        # response_of_stage_3['prediction_type'] = 'restrained'
                        #
                        # results_list.append(response_of_stage_2)
                        # if response_of_stage_3['net'] > best_net:
                        #     best_net = response_of_stage_3['net']
                        #     print(f'Best net: {best_net}: with config: {results_list[-1]}')


                        pbar.update(1)
                        # print('did something')
                        if len(results_list) % 100 == 0:
                            results_df = pd.DataFrame(results_list)
                            results_df.to_csv('ada_kwnstantina_gamise_ta_1.csv')


pbar.close()
results_df = pd.DataFrame(results_list)
results_df.to_csv('ada_kwnstantina_gamise_ta_1.csv')
