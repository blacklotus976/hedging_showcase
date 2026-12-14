import warnings
from Futures_Statistics.Wrappers import printc
import numpy as np
import pandas as pd
from tqdm import tqdm
import concurrent.futures

from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.random import G_R_E_M_editor as Grem
from Futures_Statistics.NN.OurGOOD_CUSTOM_STUFF.GREM_BREAD_AND_CAKE_FACTORIES import FEATURES as ff
ANH = ANH_backTest(fees=0)
warnings.filterwarnings("ignore", message="invalid value encountered in subtract")
# pd.set_option('display.max_columns', None)


#TODO: GIORGOUL DO THAT PARALLEL [WATCH OUT, SOMETIMES PARALLEL MISMATCHES RESULTS AND PARAMETERS]
def NOOH_CENTRIC_TRAIN_RANGE(df, start='Not Provided', end='Not provided', do_parallel=False, cores=4):
    try:
        df = uiui.re_reverse_timestamp_conversion(df)
    except:
        pass
    fees = 0
    look_backs = [30, 45, 60, 90, 60 * 2, 60 * 3, 60 * 4, 60 * 5, 60 * 6, 60 * 7, 60 * 8, 60 * 9, 60 * 10, 60 * 11, 60 * 12]
    central_Areas = [80, 75, 70, 65, 60, 55, 50, 45, 40, 35, 30, 25, 20, 15, 10, 5]
    how_many_targets = 3
    takeouts = [[50, 50, 0], [50, 40, 10], [50, 30, 20], [40, 30, 30], [40, 40, 20], [40, 30, 30], [30, 30, 40],
                [30, 40, 30], [30, 30, 40], [20, 20, 60], [20, 30, 50], [20, 40, 40], [50, 25, 25]]

    results = []

    def process_combination(look_back, central_Area, takeout):
        profits, cases_counter, statistics = ANH.NOOH_auto_adjsuted_SUS_CENTRIC(df=df.copy(),
                                                                                how_many_targets=how_many_targets,
                                                                                takeouts=takeout,
                                                                                leverage=1,
                                                                                print_statements=False,
                                                                                look_back=look_back,
                                                                                central_area=central_Area)
        net = profits - cases_counter * fees
        return {
            'look_back': look_back,
            'central_area': central_Area,
            'takeouts': takeout,
            'gross': profits,
            'net': net,
            'cases_counter': cases_counter,
            'avg_profit_per_trade': net / cases_counter if cases_counter != 0 else 0,
            'avg_trade_duration': 'not logged yet',
            'statistics': statistics,
        }

    with tqdm(total=len(look_backs) * len(central_Areas) * len(takeouts),
              desc=f"Processing Train for time interval {start}-->{end} [df length of {len(df)}]") as pbar:
        if do_parallel:
            with concurrent.futures.ThreadPoolExecutor(max_workers=cores) as executor:
                futures = [executor.submit(process_combination, look_back, central_Area, takeout)
                           for look_back in look_backs
                           for central_Area in central_Areas
                           for takeout in takeouts]
                for future in concurrent.futures.as_completed(futures):
                    results.append(future.result())
                    pbar.update(1)
        else:
            for look_back in look_backs:
                for central_Area in central_Areas:
                    for takeout in takeouts:
                        results.append(process_combination(look_back, central_Area, takeout))
                        pbar.update(1)
    results = pd.DataFrame(results)
    return results


#TODO: build support for kwnstantina
def cook(start_date, end_date, n, mode, coin, key_columns=['close_mean', 'sma_50', 'rsi', 'adx'], normalize_features=False, parallel_train=False, debug_mode=False, model_attribute='analytic', name=None):
    if type(coin) == str:
        list_of_coins = [coin]
        base_coin = coin
        multiple_train=False
    elif type(coin) == list:
        list_of_coins = coin
        base_coin = coin[0]
        multiple_train=True
    else:
        raise ValueError("Coin must be either string or list of strings")

    if name is None : name = f"NOOH_CENTRAL_{base_coin.replace('/', '-')}_{start_date.replace(':', '-')}_{end_date.replace(':', '-')}_{n}_x_{mode}_{'multiple_train' if multiple_train else 'single_train'}"
    file_path = f'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/OurGOOD_CUSTOM_STUFF/NOOH_CENTRAL/{name}.grem'
    model = Grem.GremEditor()
    parameter_columns = ['look_back', 'central_area', 'takeouts']
    reward_columns = ['gross', 'net', 'avg_profit_per_trade', 'cases_counter', 'avg_trade_duration', 'statistics']
    model.create(key_columns=key_columns, parameter_columns=parameter_columns, reward_columns=reward_columns)
    model.save(file_path=file_path)
    model.open(file_path=file_path)
    general_used_skip_first = False
    for current_coin in list_of_coins:
        if debug_mode: printc(f"Currently for coin : {current_coin}", color='yellow')
        egirl_plays_valorant_data = mdfc.get_ohlcv_data(current_coin, start_date, end_date)
        egirl_plays_valorant_df = pd.DataFrame(egirl_plays_valorant_data,
                                               columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        egirl_plays_valorant_df = uiui.reverse_timestamp_conversion(egirl_plays_valorant_df)
        start_date, changed = uiui.check_and_update_start_date(egirl_plays_valorant_df, start_date)

        if debug_mode: printc(f"Data for {current_coin} has been fetched, len = {len(egirl_plays_valorant_data)}", color='yellow')
        if debug_mode: printc(f"general timeframe format in df is : {egirl_plays_valorant_df['timestamp'].iloc[0]}",
                              color='yellow')
        if debug_mode: printc(f"example of some rows : {egirl_plays_valorant_df.head(5)}", color='yellow')

        ranges = uiui.split_ranges(start_date, end_date, n, mode)
        try:
            for range_start, range_end in ranges:
                if model_attribute == 'predictive':
                    if debug_mode: printc(f"trying to split data for range {range_start}-->{range_end}", color='yellow')
                    # df = egirl_plays_valorant_df[(egirl_plays_valorant_df['timestamp'] >= range_start) & (egirl_plays_valorant_df['timestamp'] <= range_end)]
                    # df = uiui.re_reverse_timestamp_conversion(df)
                    features_and_train_range = uiui.split_range_23(range_start, range_end)
                    feature_start_date, feature_end_date = features_and_train_range[0]
                    train_start_date, train_end_date = features_and_train_range[1]
                    df_for_features = egirl_plays_valorant_df[(egirl_plays_valorant_df['timestamp'] >= feature_start_date) & (egirl_plays_valorant_df['timestamp'] <= feature_end_date)]
                    if debug_mode: printc(f"Data has been split for range {feature_start_date}-->{feature_end_date}, len = {len(df_for_features)}, for features calculation", color='yellow')
                    features = ff.compute_features(df_for_features, key_columns=key_columns, normalize=normalize_features)
                    features = {key: (0 if pd.isna(val) else val) for key, val in features.items()}
                    idx = model.add_features_row(features)
                    df_for_training = egirl_plays_valorant_df[(egirl_plays_valorant_df['timestamp'] >= train_start_date) & (egirl_plays_valorant_df['timestamp'] <= train_end_date)]
                    if debug_mode: printc(f"Data has been split for range {train_start_date}-->{train_end_date}, len = {len(df_for_training)}, for training", color='yellow')
                    trained_df = NOOH_CENTRIC_TRAIN_RANGE(df_for_training, start=train_start_date, end=train_end_date, do_parallel=parallel_train)
                    for _, row in trained_df.iterrows():
                        model.add_params_row(row=row, feature_index=idx)
                else:
                    if debug_mode: printc(f"trying to split data for range {range_start}-->{range_end}", color='yellow')
                    df = egirl_plays_valorant_df[(egirl_plays_valorant_df['timestamp'] >= range_start) & (egirl_plays_valorant_df['timestamp'] <= range_end)]
                    df = uiui.re_reverse_timestamp_conversion(df)
                    if debug_mode: printc(f"Data has been split for range {range_start}-->{range_end}, len = {len(df)}", color='yellow')
                    features = ff.compute_features(df, key_columns=key_columns, normalize=normalize_features)
                    features = {key: (0 if pd.isna(val) else val) for key, val in features.items()}
                    idx = model.add_features_row(features)
                    trained_df = NOOH_CENTRIC_TRAIN_RANGE(df, start=range_start, end=range_end, do_parallel=parallel_train)
                    for _, row in trained_df.iterrows():
                        model.add_params_row(row=row, feature_index=idx)
        except Exception as e:
            printc(f"Error '{e}' occured", color='red')
            exit("Manual error review/handle needed")
            # used_skip_first=True
            # general_used_skip_first = True
            # print(f"Error occured at {range_start}-->{range_end} with error {e}, gonna try resolve by using skip first")
            # try:
            #     skip_firsts =True
            #     for range_start, range_end in ranges:
            #         if skip_firsts:
            #             skip_firsts = False
            #             continue
            #         df = egirl_plays_valorant_df[(egirl_plays_valorant_df['timestamp'] >= range_start) & (
            #                     egirl_plays_valorant_df['timestamp'] <= range_end)]
            #         df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            #         df['timestamp'] = df['timestamp'].astype('int64') // 10 ** 6
            #         features = ff.compute_features(df, key_columns=key_columns)
            #         features = {key: (0 if pd.isna(val) else val) for key, val in features.items()}
            #         idx = model.add_features_row(features)
            #         trained_df = NOOH_CENTRIC_TRAIN_RANGE(df, start=range_start, end=range_end, do_parallel=parallel_train)
            #         for _, row in trained_df.iterrows():
            #             model.add_params_row(row=row, feature_index=idx)
            #     model.set_description(f"ITS DESIGNED FOR {coin}/USDT PAIR, TRAINED AT RANGE {start_date} TO {end_date}, TIME_INTERVAL->  (N x MODE) = {n} x {mode}. Currently holds {model.get_key_columns()} as insights, and has total {len(model.features_df)} features and {len(model.params_df)} parameters. TO UPDATE REPLACE THE features_df WITH ONE OF SIMILAR LEN!!!!. Current used_skip_first is {used_skip_first}")
            #
            # except Exception as e:
            #     print(f"Error occured at {range_start}-->{range_end} with error {e}, gonna try resolve by using skip first [FAILED]. Extra insights :df timestamp example = {df['timestamp'].iloc[0]}")
            #     exit("Manual error review/handle needed")
    model.save(file_path=file_path)
    model.set_description(
        f"ITS DESIGNED FOR {coin}/USDT PAIR, TRAINED AT RANGE {start_date.replace(':', '-')} TO {end_date.replace(':', '-')}, TIME_INTERVAL->  (N x MODE) = {n} x {mode}. Currently holds {model.get_key_columns()} as insights, and has total {len(model.features_df)} features and {len(model.params_df)} parameters. TO UPDATE REPLACE THE features_df WITH ONE OF SIMILAR LEN!!!!. Current used_skip_first is {general_used_skip_first}. Used {len(list_of_coins)} for train, specifically : {list_of_coins} and finally tested on base coin {base_coin}")

    return file_path


def rebase_features_df(filepath, start_date, end_date, n, mode, coin, key_columns, normalize_features=False, debug_mode=False, model_attribute='analytic'):
    if type(coin) == str:
        list_of_coins = [coin]
    elif type(coin) == list:
        list_of_coins = coin
    else:
        raise ValueError("Coin must be either string or list of strings")

    df_to_replace = pd.DataFrame(columns=key_columns)
    first_time=True
    model = Grem.GremEditor()
    model.open(file_path=filepath)
    for current_coin in list_of_coins:
        if debug_mode: printc(f"Currently for coin : {current_coin}", color='yellow')
        egirl_plays_valorant_data = mdfc.get_ohlcv_data(current_coin, start_date, end_date)
        egirl_plays_valorant_df = pd.DataFrame(egirl_plays_valorant_data,
                                               columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        egirl_plays_valorant_df = uiui.reverse_timestamp_conversion(egirl_plays_valorant_df)
        start_date, changed = uiui.check_and_update_start_date(egirl_plays_valorant_df, start_date)

        if debug_mode: printc(f"Data for {current_coin} has been fetched, len = {len(egirl_plays_valorant_data)}", color='yellow')
        if debug_mode: printc(f"general timeframe format in df is : {egirl_plays_valorant_df['timestamp'].iloc[0]}",
                              color='yellow')
        if debug_mode: printc(f"example of some rows : {egirl_plays_valorant_df.head(5)}", color='yellow')

        ranges = uiui.split_ranges(start_date, end_date, n, mode)
        try:
            for range_start, range_end in ranges:
                if model_attribute == 'predictive':
                    if debug_mode: printc(f"trying to split data for range {range_start}-->{range_end}", color='yellow')
                    # df = egirl_plays_valorant_df[(egirl_plays_valorant_df['timestamp'] >= range_start) & (egirl_plays_valorant_df['timestamp'] <= range_end)]
                    # df = uiui.re_reverse_timestamp_conversion(df)
                    features_and_train_range = uiui.split_range_23(range_start, range_end)
                    feature_start_date, feature_end_date = features_and_train_range[0]
                    #TODO: FIX 2/3 SPLIT!!!
                    # feature_train_range = uiui.split_ranges(range_start, range_end, 8, 'hour')
                    # feature_start_date = feature_train_range[0][0]
                    # feature_end_date = feature_train_range[len(feature_train_range)-2][-1]
                    df_for_features = egirl_plays_valorant_df[(egirl_plays_valorant_df['timestamp'] >= feature_start_date) & (egirl_plays_valorant_df['timestamp'] <= feature_end_date)]
                    if debug_mode: printc(f"Data has been split for range {feature_start_date}-->{feature_end_date}, len = {len(df_for_features)}, for features calculation", color='yellow')
                    features = ff.compute_features(df_for_features, key_columns=key_columns, normalize=normalize_features, return_df=True)
                    df_to_replace = uiui.append(df_to_replace, features)
                    if debug_mode: printc(f"Features recorded", color='yellow')

                else:
                    if debug_mode: printc(f"trying to split data for range {range_start}-->{range_end}", color='yellow')
                    df = egirl_plays_valorant_df[(egirl_plays_valorant_df['timestamp'] >= range_start) & (egirl_plays_valorant_df['timestamp'] <= range_end)]
                    df = uiui.re_reverse_timestamp_conversion(df)
                    if debug_mode: printc(f"Data has been split for range {range_start}-->{range_end}, len = {len(df)}", color='yellow')
                    features = ff.compute_features(df, key_columns=key_columns, normalize=normalize_features, return_df=True)
                    if first_time: df_to_replace = features
                    else: df_to_replace = uiui.append(df_to_replace, features)
        except Exception as e:
            printc(f"Error '{e}' occured", color='red')
            exit("Manual error review/handle needed")
            # used_skip_first=True
            # general_used_skip_first = True
            # print(f"Error occured at {range_start}-->{range_end} with error {e}, gonna try resolve by using skip first")
            # try:
            #     skip_firsts =True
            #     for range_start, range_end in ranges:
            #         if skip_firsts:
            #             skip_firsts = False
            #             continue
            #         df = egirl_plays_valorant_df[(egirl_plays_valorant_df['timestamp'] >= range_start) & (
            #                     egirl_plays_valorant_df['timestamp'] <= range_end)]
            #         df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            #         df['timestamp'] = df['timestamp'].astype('int64') // 10 ** 6
            #         features = ff.compute_features(df, key_columns=key_columns)
            #         features = {key: (0 if pd.isna(val) else val) for key, val in features.items()}
            #         idx = model.add_features_row(features)
            #         trained_df = NOOH_CENTRIC_TRAIN_RANGE(df, start=range_start, end=range_end, do_parallel=parallel_train)
            #         for _, row in trained_df.iterrows():
            #             model.add_params_row(row=row, feature_index=idx)
            #     model.set_description(f"ITS DESIGNED FOR {coin}/USDT PAIR, TRAINED AT RANGE {start_date} TO {end_date}, TIME_INTERVAL->  (N x MODE) = {n} x {mode}. Currently holds {model.get_key_columns()} as insights, and has total {len(model.features_df)} features and {len(model.params_df)} parameters. TO UPDATE REPLACE THE features_df WITH ONE OF SIMILAR LEN!!!!. Current used_skip_first is {used_skip_first}")
            #
            # except Exception as e:
            #     print(f"Error occured at {range_start}-->{range_end} with error {e}, gonna try resolve by using skip first [FAILED]. Extra insights :df timestamp example = {df['timestamp'].iloc[0]}")
            #     exit("Manual error review/handle needed")

    model.update_features_df(new_features_df=df_to_replace, file_path=filepath)
    model.save(file_path=filepath)


def test(model, df, look_back=180, familiarity_threshold=None, pnl_threshold=0, score_weights=[0.5,0.5], how_many_Targets=3, normalize_features=False):
    current_index = look_back
    cases_counter = 0
    won_cases = 0
    profits_list = []
    while current_index < len(df) - 1:
        temp_df_for_features = df[current_index - look_back:current_index]
        current_features = ff.compute_features(temp_df_for_features, model.get_key_columns(), normalize=normalize_features, return_df=True)

        best_row, familiarity = model.make_prediction(current_features=current_features, method="kdtree",
                                                      weights=score_weights)
        if best_row is None:
            current_index += 1
            print(f"Best row is None at index {current_index}. Stats: len od features df = {len(model.features_df)}, len of params df = {len(model.params_df)}")
            continue

        if best_row['net'] < pnl_threshold:
            current_index += 1
            continue
        if familiarity_threshold is not None and familiarity < familiarity_threshold:
            current_index += 1
            continue

        params = best_row.to_dict()
        takeouts = eval(params['takeouts']) if isinstance(params['takeouts'], str) else params['takeouts']
        look_back = int(params['look_back']) if isinstance(params['look_back'], (str, pd.Series)) else params[
            'look_back']
        central_area = int(params['central_area']) if isinstance(params['central_area'], (str, pd.Series)) else params[
            'central_area']
        net, end_index = ANH.NOOH_auto_adjsuted_SUS_CENTRIC_ONE_SESSION(
            df=df,
            current_i=current_index,
            how_many_targets=how_many_Targets,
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

    total_net = sum(profits_list)
    avg_profit_per_trade = np.mean(profits_list) if profits_list else 0
    win_rate = won_cases / cases_counter * 100 if cases_counter != 0 else 0
    return total_net, avg_profit_per_trade, cases_counter, win_rate, profits_list


def test_advanced(model, df, sub_analysis_interval, look_back=180, pnl_threshold=0, score_weights=[0.5,0.5], how_many_Targets=3, normalize_features=False):
    current_index = look_back
    cases_counter = 0
    won_cases = 0
    profits_list = []
    while current_index < len(df) - 1:
        temp_df_for_features = df[current_index - look_back:current_index]
        temp_df_for_features = uiui.reverse_timestamp_conversion(temp_df_for_features)

        current_features = ff.advanced_features_calculation(this_start=temp_df_for_features['timestamp'].iloc[0], this_end=temp_df_for_features['timestamp'].iloc[-1], df=df, sub_analysis_interval=sub_analysis_interval, columns=model.get_key_columns(), normalize_features=normalize_features, return_df=True)

        best_row = model.make_prediction_advanced(current_features=current_features, method="euclidean",
                                                      weights=score_weights)
        if best_row is None:
            current_index += 1#int(look_back/3)
            #print(f"Best row is None at index {current_index}. Stats: len od features df = {len(model.features_df)}, len of params df = {len(model.params_df)}")
            continue

        if best_row['net'] < pnl_threshold:
            current_index += 1#int(look_back/3)
            continue

        params = best_row.to_dict()
        takeouts = eval(params['takeouts']) if isinstance(params['takeouts'], str) else params['takeouts']
        look_back = int(params['look_back']) if isinstance(params['look_back'], (str, pd.Series)) else params[
            'look_back']
        central_area = int(params['central_area']) if isinstance(params['central_area'], (str, pd.Series)) else params[
            'central_area']
        net, end_index = ANH.NOOH_auto_adjsuted_SUS_CENTRIC_ONE_SESSION(
            df=df,
            current_i=current_index,
            how_many_targets=how_many_Targets,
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

    total_net = sum(profits_list)
    avg_profit_per_trade = np.mean(profits_list) if profits_list else 0
    win_rate = won_cases / cases_counter * 100 if cases_counter != 0 else 0
    return total_net, avg_profit_per_trade, cases_counter, win_rate, profits_list

#example call
# if __name__ == "__main__":
#     start_date = '2024-01-01T00:00:00Z'
#     end_date = '2024-10-31T00:00:00Z'
#     n = 1
#     mode = 'day'
#     coin = 'APT/USDT'
#     cook(start_date, end_date, n, mode, coin, key_columns=['close_mean', 'sma_50', 'rsi', 'adx'])