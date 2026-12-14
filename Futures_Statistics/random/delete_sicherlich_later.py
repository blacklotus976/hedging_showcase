import pandas as pd
from tqdm import tqdm
from ast import literal_eval
from Futures_Statistics.NN.OurGOOD_CUSTOM_STUFF.GREM_BREAD_AND_CAKE_FACTORIES import FEATURES as ff, FEATURES_CORRELATION_TEST as f
from Futures_Statistics.NN.OurGOOD_CUSTOM_STUFF.NOOH_CENTRAL import NESTO_COOKS_CUSTOM_MODEL_SPECIAL as narcist_nesto
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.random import G_R_E_M_editor as Grem
from Futures_Statistics.random import GREM_Stage2 as Grem2
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Wrappers import printc, show_framework_status
show_framework_status()
printc(f'Futures_Statistics/Services/KServices/nesto_cooks_temp_k_functions_collection.py::Warning: This file uses slow calculation methods. Please be patient. It\'s a temporary solution till the original one starts working...', 'red')

def nesto_rolling_kwnstantina_TIME_LITERAL(start_date, end_date, update_interval, analysis_configuration, test_configuration, model_type='simple', model_attribute='predictive', normalize_features=True, debug_statements=False):
    key_columns = test_configuration['KEY_COLUMNS']
    coin = test_configuration['COIN']
    if 'T' in start_date: start_date = start_date.replace('T', ' ').split('Z')[0]
    if 'T' in end_date: end_date = end_date.replace('T', ' ').split('Z')[0]
    results_df = pd.DataFrame(columns=['train_range', 'test_range', 'net', 'cases_counter', 'win_rate', 'avg_profit', 'max_profit', 'max_drawdown', 'most_frequent_profit'])
    if model_type=='simple':
        n, mode = analysis_configuration
        static_n, static_mode, predictive_horizon_n, predictive_horizon_mode = update_interval
        if debug_statements: printc(f"Running nesto_rolling_kwnstantina from {start_date} to {end_date}, using always {static_n} x {static_mode} trained data as model memory [which are trained with in analysis configuration: {n} x {mode}, with predictive horizon {predictive_horizon_n} x {predictive_horizon_mode}", 'blue')
        current_train_start_date = start_date
        while current_train_start_date < end_date:
            current_train_end_date = uiui.add_time(current_train_start_date, static_n, static_mode)
            if debug_statements: printc(f"Training model from {current_train_start_date} to {current_train_end_date}", 'blue')
            current_test_start_date = current_train_end_date
            current_test_end_date = uiui.add_time(current_train_end_date, predictive_horizon_n, predictive_horizon_mode)
            if debug_statements: printc(f"Then gonna testing model from {current_test_start_date} to {current_test_end_date}", 'blue')

            if current_test_end_date > end_date:
                if current_train_end_date >= end_date:
                    if debug_statements: printc(f'Training range is out of the end date, gonna stop and return', 'blue')
                    return results_df
                else:
                    current_test_end_date = end_date

            filepath = narcist_nesto.nesto_cooks(start_date=current_train_start_date, end_date=current_train_end_date, coin=coin, key_columns=key_columns, analysis_n=n, analysis_mode=mode, model_attribute=model_attribute, normalized_features=normalize_features, debug_mode=False)
            model = Grem.GremEditor()
            model.open(file_path=filepath)

            test_data = mdfc.get_ohlcv_data(coin=coin, start_date=current_test_start_date, end_date=current_test_end_date, get_from_foldr=True)
            test_df = pd.DataFrame(test_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            test_df = uiui.reverse_timestamp_conversion(test_df)

            test_response = narcist_nesto.test_stoploss_support(test_df=test_df, model=model, cloz=test_configuration['CLOSE_CONDITION'], at_least_profit_threshold=test_configuration['AT_LEAST_PROFIT_THRESHOLD'], changing_threshold=test_configuration['CHANGING_THRESHOLD'], depth=test_configuration['DEPTH'], look_back=test_configuration['LOOK_BACK'], stoploss=test_configuration['STOP_LOSS'], normalized=normalize_features, debug_mode=False)
            new_row = {
                'train_range': f"[{current_train_start_date} --> {current_train_end_date}]",
                'test_range': f"[{current_test_start_date} --> {current_test_end_date}]",
                'net': test_response['net'],
                'cases_counter': test_response['cases_counter'],
                'win_rate': test_response['win_rate'],
                'avg_profit': test_response['avg_profit'],
                'max_profit': test_response['max_profit'],
                'max_drawdown': test_response['max_drawdown'],
                'most_frequent_profit': test_response['most_frequent_profit']
            }
            results_df = uiui.append(results_df, new_row)
            if debug_statements: printc(f"Range test completed", 'blue')
            current_train_start_date = uiui.add_time(current_train_start_date, predictive_horizon_n, predictive_horizon_mode)
            if debug_statements: printc(f'Next training range will be from {current_train_start_date}', 'blue')


    elif model_type=='advanced':
        printc(f"Advanced model type is not yet implemented. Please use the simple model type instead.", 'blue')
        exit()
    else:
        printc(f"Invalid model type: {model_type}. Please use 'simple' or 'advanced'.", 'red')
        exit()

def nesto_rolling_kwnstantina(start_date, end_date, update_interval, analysis_configuration, test_configuration, model_type='simple', model_attribute='predictive', normalize_features=True, debug_statements=False):


    key_columns = test_configuration['KEY_COLUMNS']
    coin = test_configuration['COIN']
    if 'T' in start_date: start_date = start_date.replace('T', ' ').split('Z')[0]
    if 'T' in end_date: end_date = end_date.replace('T', ' ').split('Z')[0]
    general_data = mdfc.get_ohlcv_data(start_date=start_date, end_date=end_date, coin=coin, get_from_foldr=True)
    genereal_data_df = pd.DataFrame(general_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    genereal_data_df = uiui.reverse_timestamp_conversion(genereal_data_df)
    results_df = pd.DataFrame(columns=['train_range', 'test_range', 'net', 'cases_counter', 'win_rate', 'avg_profit', 'max_profit', 'max_drawdown', 'most_frequent_profit'])
    if model_type=='simple':
        n, mode = analysis_configuration
        static_n, static_mode, predictive_horizon_n, predictive_horizon_mode = update_interval
        if debug_statements: printc(f"Running nesto_rolling_kwnstantina from {start_date} to {end_date}, using always {static_n} x {static_mode} trained data as model memory [which are trained with in analysis configuration: {n} x {mode}, with predictive horizon {predictive_horizon_n} x {predictive_horizon_mode} for coin: {coin}", 'blue')

        first_train_range = uiui.split_ranges(start_date, end_date, static_n, static_mode)[0]
        first_train_range_start, first_train_range_end = first_train_range
        if debug_statements: printc(f"First training range will be: [{first_train_range_start} --> {first_train_range_end}]", 'blue')
        filepath = narcist_nesto.nesto_cooks(start_date=first_train_range_start, end_date=first_train_range_end, coin=coin, key_columns=key_columns, analysis_n=n, analysis_mode=mode, model_attribute=model_attribute, normalized_features=normalize_features, debug_mode=debug_statements)

        model = Grem.GremEditor()
        model.open(file_path=filepath)

        test_ranges = uiui.split_ranges(first_train_range_end, end_date, predictive_horizon_n, predictive_horizon_mode)
        for test_range in test_ranges:
            test_start, test_end = test_range
            if debug_statements: printc(f"Testing range will be: [{test_start} --> {test_end}]", 'blue')
            test_df = genereal_data_df[(genereal_data_df['timestamp'] >= test_start) & (genereal_data_df['timestamp'] <= test_end)]
            test_response = narcist_nesto.test_stoploss_support(test_df=test_df, model=model, cloz=test_configuration['CLOSE_CONDITION'], at_least_profit_threshold=test_configuration['AT_LEAST_PROFIT_THRESHOLD'], changing_threshold=test_configuration['CHANGING_THRESHOLD'], depth=test_configuration['DEPTH'], look_back=test_configuration['LOOK_BACK'], stoploss=test_configuration['STOP_LOSS'], normalized=normalize_features, debug_mode=False)
            new_row = {
                'train_range': f"[{static_n} x {static_mode} before the test range]",
                'test_range': f"[{test_start} --> {test_end}]",
                'net': test_response['net'],
                'cases_counter': test_response['cases_counter'],
                'win_rate': test_response['win_rate'],
                'avg_profit': test_response['avg_profit'],
                'max_profit': test_response['max_profit'],
                'max_drawdown': test_response['max_drawdown'],
                'most_frequent_profit': test_response['most_frequent_profit']
            }
            results_df = uiui.append(results_df, new_row)
            if debug_statements: printc(f"Range test completed", 'blue')

            if test_end >= end_date:
                if debug_statements: printc(f'Kwnstantina finished, final test range reached, exiting and returning results', 'blue')
                return results_df
            else:
                if debug_statements: printc(f'Appending last testing range to the trained memory and going to the next test range', 'blue')
                rows_added = narcist_nesto.nesto_append_train(model=model, start_date=test_start, end_date=test_end, coin=coin, key_columns=key_columns, analysis_n=n, analysis_mode=mode, model_attribute=model_attribute, normalized_features=normalize_features, debug_mode=False)
                if debug_statements: printc(f"Rows added to the model: {rows_added}", 'blue')
                model.remove_oldest(n=rows_added)
                if debug_statements: printc(f"Oldest {rows_added} rows removed from the model", 'blue')
                if debug_statements: printc(f'\n================================================\n', 'dark_blue')

        return results_df


    elif model_type=='advanced':
        printc(f"Advanced model type is not yet implemented. Please use the simple model type instead.", 'blue')
        exit()
    else:
        printc(f"Invalid model type: {model_type}. Please use 'simple' or 'advanced'.", 'red')
        exit()


def nesto_rolling_kwnstantina_stage2(start_date, end_date, update_interval, analysis_configuration, test_configuration, model_type='simple', model_attribute='predictive', normalize_features=True, debug_statements=False):


    key_columns = test_configuration['KEY_COLUMNS']
    coin = test_configuration['COIN']
    if 'T' in start_date: start_date = start_date.replace('T', ' ').split('Z')[0]
    if 'T' in end_date: end_date = end_date.replace('T', ' ').split('Z')[0]
    general_data = mdfc.get_ohlcv_data(start_date=start_date, end_date=end_date, coin=coin, get_from_foldr=True)
    genereal_data_df = pd.DataFrame(general_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    genereal_data_df = uiui.reverse_timestamp_conversion(genereal_data_df)
    results_df = pd.DataFrame(columns=['train_range', 'test_range', 'net', 'cases_counter', 'win_rate', 'avg_profit', 'max_profit', 'max_drawdown', 'most_frequent_profit'])
    if model_type=='simple':
        n, mode = analysis_configuration
        static_n, static_mode, predictive_horizon_n, predictive_horizon_mode = update_interval
        if debug_statements: printc(f"Running nesto_rolling_kwnstantina from {start_date} to {end_date}, using always {static_n} x {static_mode} trained data as model memory [which are trained with in analysis configuration: {n} x {mode}, with predictive horizon {predictive_horizon_n} x {predictive_horizon_mode}", 'blue')

        first_train_range = uiui.split_ranges(start_date, end_date, static_n, static_mode)[0]
        first_train_range_start, first_train_range_end = first_train_range
        if debug_statements: printc(f"First training range will be: [{first_train_range_start} --> {first_train_range_end}]", 'blue')
        filepath = narcist_nesto.nesto_cooks(start_date=first_train_range_start, end_date=first_train_range_end, coin=coin, key_columns=key_columns, analysis_n=n, analysis_mode=mode, model_attribute=model_attribute, normalized_features=normalize_features, debug_mode=False)

        model = Grem.GremEditor()
        model.open(file_path=filepath)

        test_ranges = uiui.split_ranges(first_train_range_end, end_date, predictive_horizon_n, predictive_horizon_mode)
        for test_range in test_ranges:
            test_start, test_end = test_range
            if debug_statements: printc(f"Testing range will be: [{test_start} --> {test_end}]", 'blue')
            test_df = genereal_data_df[(genereal_data_df['timestamp'] >= test_start) & (genereal_data_df['timestamp'] <= test_end)]

            stage2_grem = Grem2.Stage2Grem()
            file_path_stage2 = stage2_grem.convert_to_lstm_with_horizon(grem_file_path=filepath, lstm_output_path=f"testaki.keras")
            stage2_grem.load_model(file_path=file_path_stage2)


            test_response = narcist_nesto.test_stoploss_support(test_df=test_df, model=stage2_grem, cloz=test_configuration['CLOSE_CONDITION'], at_least_profit_threshold=test_configuration['AT_LEAST_PROFIT_THRESHOLD'], changing_threshold=test_configuration['CHANGING_THRESHOLD'], depth=test_configuration['DEPTH'], look_back=test_configuration['LOOK_BACK'], stoploss=test_configuration['STOP_LOSS'], normalized=normalize_features, stage_2_grem_restrain_prediction=test_configuration['RESTRAIN_LSTM'], debug_mode=False)
            new_row = {
                'train_range': f"[{static_n} x {static_mode} before the test range]",
                'test_range': f"[{test_start} --> {test_end}]",
                'net': test_response['net'],
                'cases_counter': test_response['cases_counter'],
                'win_rate': test_response['win_rate'],
                'avg_profit': test_response['avg_profit'],
                'max_profit': test_response['max_profit'],
                'max_drawdown': test_response['max_drawdown'],
                'most_frequent_profit': test_response['most_frequent_profit']
            }
            results_df = uiui.append(results_df, new_row)
            if debug_statements: printc(f"Range test completed", 'blue')

            if test_end >= end_date:
                if debug_statements: printc(f'Kwnstantina finished, final test range reached, exiting and returning results', 'blue')
                return results_df
            else:
                if debug_statements: printc(f'Appending last testing range to the trained memory and going to the next test range', 'blue')
                rows_added = narcist_nesto.nesto_append_train(model=model, start_date=test_start, end_date=test_end, coin=coin, key_columns=key_columns, analysis_n=n, analysis_mode=mode, model_attribute=model_attribute, normalized_features=normalize_features, debug_mode=False)
                if debug_statements: printc(f"Rows added to the model: {rows_added}", 'blue')
                model.remove_oldest(n=rows_added)
                model.save(file_path=filepath)
                if debug_statements: printc(f"Oldest {rows_added} rows removed from the model", 'blue')
                if debug_statements: printc(f'\n================================================\n', 'dark_blue')

        return results_df


    elif model_type=='advanced':
        printc(f"Advanced model type is not yet implemented. Please use the simple model type instead.", 'blue')
        exit()
    else:
        printc(f"Invalid model type: {model_type}. Please use 'simple' or 'advanced'.", 'red')
        exit()

def evaluate_kwnstantina(results_df, weights=[0.3, 0.3, 0.3], debug_statements=False, configuration=None):
    if results_df.empty:
        printc(f"No results to evaluate", 'red')
        return
    if debug_statements: printc(f"Results evaluation started", 'blue')
    total_net = results_df['net'].sum()
    total_cases = results_df['cases_counter'].sum()

    logs_that_count = [x for x in results_df['win_rate'].values.tolist() if x is not None and x is not 0]
    total_win_rate = sum(logs_that_count) / len(logs_that_count)

    # avg_profit_that_counts = [x for x in results_df['avg_profit'].values.tolist() if x is not None and x is not 0]
    # total_avg_profit = sum(avg_profit_that_counts) / len(avg_profit_that_counts)
    total_avg_profit = total_net / total_cases if total_cases != 0 else 0
    score =  total_net*weights[0] + total_avg_profit*weights[1] + total_win_rate*weights[2]
    obj =  {'score': score, 'total_net': total_net, 'total_cases': total_cases, 'total_win_rate': total_win_rate, 'total_avg_profit': total_avg_profit}
    if configuration is not None :
        for key,value in configuration.items():
            obj[key] = value
    return obj

def check_multiple_time_controls(general_configuration):
    best_till_now=0
    large_list = []
    update_intervals = [
        # (2, 'day', 1, 'day'),
        # (3, 'day', 1, 'day'),
        # (1, 'week', 1, 'day'),
        # (2, 'week', 1, 'day'),
        # (3, 'week', 1, 'day'),
        # (1, 'month', 1, 'day'),
        # (2, 'month', 1, 'day'),
        # (10, 'month', 1, 'day'),
        #
        # (3, 'week', 1, 'week'),
        # (1, 'month', 1, 'week'),
        # (2, 'month', 1, 'week'),
        # (10, 'month', 1, 'week'),

        (3, 'month', 1, 'month'),
        (5, 'month', 1, 'month'),
        (7, 'month', 1, 'month'),
        (10, 'month', 1, 'month'),

        (3, 'month', 1, 'week'),
        (5, 'month', 1, 'week'),
        (7, 'month', 1, 'week'),
        (10, 'month', 1, 'week'),

        (12, 'month', 1, 'day'),
        (12, 'month', 1, 'week'),
        (12, 'month', 1, 'month'),
        (12, 'month', 2, 'month'),
        (12, 'month', 3, 'month'),
    ]
    pbar = tqdm(total=len(update_intervals), desc='Checking multiple time controls')
    if general_configuration['model']=='stage1_predictive':
        for update_interval in update_intervals:
            results_df = nesto_rolling_kwnstantina(start_date=general_configuration['start_date'], end_date=general_configuration['end_date'], update_interval=update_interval, analysis_configuration=general_configuration['analysis_configuration'], test_configuration=general_configuration, model_type=general_configuration['model_type'], model_attribute=general_configuration['model_attribute'], normalize_features=general_configuration['normalize_features'], debug_statements=general_configuration['debug_statements'])
            new_obj = general_configuration.copy()
            new_obj['update_interval'] = update_interval
            large_list.append(evaluate_kwnstantina(results_df, configuration=new_obj))
            if large_list[-1]['score'] > best_till_now:
                best_till_now = large_list[-1]['score']
                printc(f"New best configuration found: {new_obj}", 'green')
                printc(f"Score: {best_till_now}", 'green')
            pbar.update(1)
    elif general_configuration['model']=='stage2_predictive':
        for update_interval in update_intervals:
            results_df = nesto_rolling_kwnstantina_stage2(start_date=general_configuration['start_date'], end_date=general_configuration['end_date'], update_interval=update_interval, analysis_configuration=general_configuration['analysis_configuration'], test_configuration=general_configuration, model_type=general_configuration['model_type'], model_attribute=general_configuration['model_attribute'], normalize_features=general_configuration['normalize_features'], debug_statements=general_configuration['debug_statements'])
            new_obj = general_configuration.copy()
            new_obj['update_interval'] = update_interval
            large_list.append(evaluate_kwnstantina(results_df, configuration=new_obj))
            if large_list[-1]['score'] > best_till_now:
                best_till_now = large_list[-1]['score']
                printc(f"New best configuration found: {new_obj}", 'green')
                printc(f"Score: {best_till_now}", 'green')
            pbar.update(1)
    #make it dataframe and sort it based on score
    large_df = pd.DataFrame(large_list)
    large_df = large_df.sort_values(by='score', ascending=False)
    printc(f'For combination {general_configuration} we get sub-table :\n{large_df}', 'green')
    return large_df


def check_from_csv(filepath):
    configuration_used_in_csv = {
        'start_date': '2023-06-01 00:00:00',
        'end_date': '2025-01-31 00:00:00',
        'analysis_configuration': (1, 'day'),
        'model_type': 'simple',
        'model_attribute': 'predictive',
        'normalize_features': True,
        'debug_statements': False,
    }
    results_df = pd.read_csv(filepath)
    condition = ((results_df['model']=='stage2_predictive') & (results_df['win_rate'] > 50) & (results_df['net'] > 10) & (results_df['avg_profit'] > 0.25))
    results_df = results_df[condition]
    printc(f"Results filtered based on the condition are {len(results_df)}", 'green')
    is_first = True
    large_Df_all_combinations = pd.DataFrame()
    for index, row in results_df.iterrows():
        printc(f"Initial row before checks: {row}", 'green')
        configuration = {
            'COIN': 'ADA/USDT',
            'KEY_COLUMNS': literal_eval(row['which_features_used']),
            'CLOSE_CONDITION': row['close_condition'],
            'AT_LEAST_PROFIT_THRESHOLD': row['threshold'],
            'CHANGING_THRESHOLD': row['changing_threshold'],
            'DEPTH': row['depth'],
            'LOOK_BACK': row['look_back'],
            'STOP_LOSS': row['stop-loss'],
            'model': row['model'],
            'RESTRAIN_LSTM': True if row['prediction_type'] =='free' else False,
            'debug_statements': True
        }
        general_configuration = uiui.add_dict(configuration_used_in_csv, configuration)
        if is_first:
            large_Df_all_combinations = check_multiple_time_controls(general_configuration)
            is_first = False
        else:
            large_Df_all_combinations = uiui.append(large_Df_all_combinations, check_multiple_time_controls(general_configuration))


    large_Df_all_combinations = large_Df_all_combinations.sort_values(by='score', ascending=False)
    print(large_Df_all_combinations)
    large_Df_all_combinations.to_csv('yo_nesto_check_this_out.csv')


def check_lstm_accuracy():
    best_net = 0
    results_list = []
    start_date = '2022-12-01 00:00:00'
    end_date = '2024-06-01 00:00:00'
    train_df = mdfc.get_ohlcv_data(coin='ADA/USDT', start_date=start_date, end_date=end_date, get_from_foldr=True)
    train_df = uiui.re_reverse_timestamp_conversion(train_df)

    turn_thresholds = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
    stoplosses = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    depths = [1, 2, 3, 4, 5, 6, 7, 8]
    look_backs = [60, 120, 180, 240, 300, 360, 420, 480, 540, 600, 960]
    close_conditions = ['on_eventual', 'on_exceeds', 'targeted_approach']
    test_start_date = '2024-01-01 00:00:00'
    test_end_date = '2025-01-01 00:00:00'
    test_df = mdfc.get_ohlcv_data(coin='ADA/USDT', start_date=test_start_date, end_date=test_end_date, get_from_foldr=True)
    test_df = uiui.re_reverse_timestamp_conversion(test_df)

    path = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/random/ada_full_uncorrelated_excel.csv'
    initial_df = pd.read_csv(path)
    condition = ((initial_df['model']=='stage1_predictive') & (initial_df['win_rate'] > 65) & (initial_df['net'] > 20) & (initial_df['avg_profit'] > 0.45))
    initial_df = initial_df[condition]

    total_iterations = len(initial_df) * len(turn_thresholds) * len(stoplosses) * len(depths) * len(look_backs) * len(close_conditions)
    pbar = tqdm(total=total_iterations, desc='Checking LSTM accuracy')
    for index, row in initial_df.iterrows():
        current_features = literal_eval(row['which_features_used'])
        filepath = narcist_nesto.nesto_cooks(start_date=start_date, end_date=end_date, coin='ADA/USDT', key_columns=current_features, analysis_n=1, analysis_mode='day', model_attribute='predictive', normalized_features=True, debug_mode=False, train_df=train_df)
        model = Grem.GremEditor()
        model.open(file_path=filepath)
        for thresh in turn_thresholds:
            model.clean_grem_by_merging(similarity_threshold=thresh)
            model.save(file_path=filepath)
            stage_2 = Grem2.Stage2Grem()
            stage_2_file_path = stage_2.convert_to_lstm_with_horizon(grem_file_path=filepath, lstm_output_path=f"gojo2.keras")
            stage_2.load_model(file_path=stage_2_file_path)
            for close_condition in close_conditions:
                for look_back in look_backs:
                    for depth in depths:
                        for stop_loss in stoplosses:
                            test_response_free = narcist_nesto.test_stoploss_support(test_df=test_df, model=stage_2, cloz=close_condition, at_least_profit_threshold=0.5, changing_threshold=0.125, depth=depth, look_back=look_back, stoploss=stop_loss, normalized=True, stage_2_grem_restrain_prediction=False, debug_mode=False)
                            test_response_free = uiui.add_dict(test_response_free, {'close_condition': close_condition, 'look_back': look_back, 'depth': depth, 'stop-loss': stop_loss, 'restrained': False})
                            if test_response_free['net'] > best_net:
                                best_net = test_response_free['net']
                                printc(f"New best net found: {best_net}", 'green')
                                printc(f"Configuration: {test_response_free}", 'green')

                            test_response_restrained = narcist_nesto.test_stoploss_support(test_df=test_df, model=stage_2,
                                                                                     cloz=close_condition,
                                                                                     at_least_profit_threshold=0.5,
                                                                                     changing_threshold=0.125,
                                                                                     depth=depth, look_back=look_back,
                                                                                     stoploss=stop_loss,
                                                                                     normalized=True,
                                                                                     stage_2_grem_restrain_prediction=True,
                                                                                     debug_mode=False)
                            test_response_restrained = uiui.add_dict(test_response_restrained, {'close_condition': close_condition,
                                                                                    'look_back': look_back,
                                                                                    'depth': depth,
                                                                                    'stop-loss': stop_loss,
                                                                                    'restrained': True})

                            if test_response_restrained['net'] > best_net:
                                best_net = test_response_restrained['net']
                                printc(f"New best net found: {best_net}", 'green')
                                printc(f"Configuration: {test_response_restrained}", 'green')

                            results_list.append(test_response_free)
                            results_list.append(test_response_restrained)
                            if len(results_list) % 50 ==0:
                                df_to_Save = pd.DataFrame(results_list)
                                df_to_Save.to_csv('tsekarw_lstm_gia_statherotita_meta_apo_katharisma.csv')
                            pbar.update(1)



    df_to_Save = pd.DataFrame(results_list)
    df_to_Save.to_csv('tsekarw_lstm_gia_statherotita_meta_apo_katharisma.csv')
    pbar.close()
    return df_to_Save



if __name__ == "__main__":
    check_lstm_accuracy()
    exit()
    # start_date = '2023-01-01 00:00:00'
    # end_date = '2025-02-15 00:00:00'
    # analysis_configuration = (1, 'day')
    # update_interval = (10, 'month', 1, 'month')
    #
    #
    # configuration = {
    #     'COIN': 'APT/USDT',
    #     'KEY_COLUMNS':ff.get_available_features(),# ['close_mean', 'sma_50', 'rsi', 'adx'],
    #     'CLOSE_CONDITION': 'on_eventual',
    #     'AT_LEAST_PROFIT_THRESHOLD': 0.5,
    #     'CHANGING_THRESHOLD': 0.125,
    #     'DEPTH': 6,
    #     'LOOK_BACK': 360,
    #     'STOP_LOSS': 3,
    #     'RESTRAIN_LSTM': False
    # }
    #
    # configuration['start_date'] = start_date
    # configuration['end_date'] = end_date
    # configuration['analysis_configuration'] = analysis_configuration
    # configuration['model_type'] = 'simple'
    # configuration['model_attribute'] = 'predictive'
    # configuration['normalize_features'] = True
    # configuration['debug_statements'] = False
    # check_multiple_time_controls(configuration)
    # exit()
    check_from_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/random/ada_full_uncorrelated_excel.csv')
    exit()



    # results_df = nesto_rolling_kwnstantina(start_date=start_date, end_date=end_date, update_interval=update_interval, analysis_configuration=analysis_configuration, test_configuration=configuration, model_type='simple', model_attribute='predictive', normalize_features=True, debug_statements=True)
    results_df = nesto_rolling_kwnstantina_stage2(start_date=start_date, end_date=end_date, update_interval=update_interval,
                                           analysis_configuration=analysis_configuration,
                                           test_configuration=configuration, model_type='simple',
                                           model_attribute='predictive', normalize_features=True, debug_statements=True)

    printc(results_df, 'green')
    printc(f"Evaluation of kwnstantina: {evaluate_kwnstantina(results_df)}", 'green')