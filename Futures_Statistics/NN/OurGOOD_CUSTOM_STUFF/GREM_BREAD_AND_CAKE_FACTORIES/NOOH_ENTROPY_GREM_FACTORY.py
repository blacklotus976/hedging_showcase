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
def NOOH_ENTROPY_TRAIN_RANGE(df, start='Not Provided', end='Not provided', do_parallel=False, cores=4):
    try:
        df = uiui.re_reverse_timestamp_conversion(df)
    except:
        pass
    fees = 0
    look_backs = [30, 60, 60 * 2, 60 * 3, 60 * 4, 60 * 5, 60 * 8, 60 * 10, 60 * 12, 60*24]
    entropied = [2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 15, 20, 25, 30, 35, 40, 45]
    target_adj_f = [0.5, 1, 1.5, 2, 2.5, 3, 4]
    how_many_targets = 3
    takeouts = [[50, 50, 0], [50, 40, 10], [50, 30, 20], [40, 30, 30], [40, 40, 20], [40, 30, 30], [30, 30, 40],
                [30, 40, 30], [30, 30, 40], [20, 20, 60], [20, 30, 50], [20, 40, 40], [50, 25, 25]]

    results = []

    def process_combination(look_back, entropy_factor, target_adjustment_factor, takeout):
        profits, cases_counter, statistics = ANH.NOOH_auto_adjusted_SUS_entropy(df=df.copy(),
                                                                                how_many_targets=how_many_targets,
                                                                                takeouts=takeout,
                                                                                leverage=1,
                                                                                print_statements=False,
                                                                                look_back=look_back,
                                                                                target_adjustment_factor=target_adjustment_factor,
                                                                                num_bins=entropy_factor)
        net = profits - cases_counter * fees
        return {
            'look_back': look_back,
            'num_bins': entropy_factor,
            'taf' : target_adjustment_factor,
            'takeouts': takeout,
            'gross': profits,
            'net': net,
            'cases_counter': cases_counter,
            'avg_profit_per_trade': net / cases_counter if cases_counter != 0 else 0,
            'avg_trade_duration': 'not logged yet',
            'statistics': statistics,
        }

    with tqdm(total=len(look_backs) * len(entropied) * len(takeouts) * len(target_adj_f),
              desc=f"Processing Train for time interval {start}-->{end} [df length of {len(df)}]") as pbar:
        if do_parallel:
            with concurrent.futures.ThreadPoolExecutor(max_workers=cores) as executor:
                futures = [executor.submit(process_combination, look_back, num_bins, taf, takeout)
                           for look_back in look_backs
                           for num_bins in entropied
                           for taf in target_adj_f
                           for takeout in takeouts]
                for future in concurrent.futures.as_completed(futures):
                    results.append(future.result())
                    pbar.update(1)
        else:
            for look_back in look_backs:
                for num_bins in entropied:
                    for taf in target_adj_f:
                        for takeout in takeouts:
                            results.append(process_combination(look_back, num_bins, taf, takeout))
                            pbar.update(1)
    results = pd.DataFrame(results)
    return results



def cook(start_date, end_date, n, mode, coin, key_columns=['close_mean', 'sma_50', 'rsi', 'adx'], normalize_features=False, parallel_train=False, debug_mode=False):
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

    name = f"NOOH_CENTRAL_{base_coin.replace('/', '-')}_{start_date.replace(':', '-')}_{end_date.replace(':', '-')}_{n}_x_{mode}_{'multiple_train' if multiple_train else 'single_train'}"
    file_path = f'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/OurGOOD_CUSTOM_STUFF/NOOH_ENTROPY/{name}.grem'
    model = Grem.GremEditor()
    parameter_columns = ['look_back', 'num_bins', 'taf', 'takeouts']
    reward_columns = ['gross', 'net', 'avg_profit_per_trade', 'cases_counter', 'avg_trade_duration', 'statistics']
    model.create(key_columns=key_columns, parameter_columns=parameter_columns, reward_columns=reward_columns)
    model.save(file_path=file_path)
    model.open(file_path=file_path)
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
                if debug_mode: printc(f"trying to split data for range {range_start}-->{range_end}", color='yellow')
                df = egirl_plays_valorant_df[(egirl_plays_valorant_df['timestamp'] >= range_start) & (egirl_plays_valorant_df['timestamp'] <= range_end)]
                df = uiui.re_reverse_timestamp_conversion(df)
                if debug_mode: printc(f"Data has been split for range {range_start}-->{range_end}, len = {len(df)}", color='yellow')
                features = ff.compute_features(df, key_columns=key_columns, normalize=normalize_features)
                features = {key: (0 if pd.isna(val) else val) for key, val in features.items()}
                idx = model.add_features_row(features)
                trained_df = NOOH_ENTROPY_TRAIN_RANGE(df, start=range_start, end=range_end, do_parallel=parallel_train)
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
        f"ITS DESIGNED FOR {coin}/USDT PAIR, TRAINED AT RANGE {start_date.replace(':', '-')} TO {end_date.replace(':', '-')}, TIME_INTERVAL->  (N x MODE) = {n} x {mode}. Currently holds {model.get_key_columns()} as insights, and has total {len(model.features_df)} features and {len(model.params_df)} parameters. TO UPDATE REPLACE THE features_df WITH ONE OF SIMILAR LEN!!!!. Used {len(list_of_coins)} for train, specifically : {list_of_coins} and finally tested on base coin {base_coin}")

    return file_path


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
        num_bins = int(params['num_bins']) if isinstance(params['num_bins'], (str, pd.Series)) else params[
            'num_bins']
        taf = int(params['taf']) if isinstance(params['taf'], (str, pd.Series)) else params[
            'taf']

        net, end_index = ANH.NOOH_auto_adjsuted_SUS_ENTROPY_ONE_SESSION(
            df=df,
            current_i=current_index,
            how_many_targets=how_many_Targets,
            takeouts=takeouts,
            look_back=look_back,
            num_bins=num_bins,
            taf=taf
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
        num_bins = int(params['num_bins']) if isinstance(params['num_bins'], (str, pd.Series)) else params[
            'num_bins']
        taf = int(params['taf']) if isinstance(params['taf'], (str, pd.Series)) else params[
            'taf']
        net, end_index = ANH.NOOH_auto_adjsuted_SUS_ENTROPY_ONE_SESSION(
            df=df,
            current_i=current_index,
            how_many_targets=how_many_Targets,
            takeouts=takeouts,
            look_back=look_back,
            num_bins=num_bins,
            taf=taf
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