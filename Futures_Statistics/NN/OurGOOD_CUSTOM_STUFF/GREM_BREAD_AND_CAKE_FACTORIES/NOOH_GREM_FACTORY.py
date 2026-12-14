import itertools
import warnings
from scipy.stats import stats
import numpy as np
import pandas as pd
from tqdm import tqdm
import concurrent.futures
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.NN.OurGOOD_CUSTOM_STUFF.GREM_BREAD_AND_CAKE_FACTORIES import FEATURES as ff
from Futures_Statistics.random import G_R_E_M_editor as Grem
ANH = ANH_backTest(fees=0)
warnings.filterwarnings("ignore", message="invalid value encountered in subtract")
warnings.filterwarnings("ignore", message="DeprecationWarning")

# pd.set_option('display.max_columns', None)


#TODO: GIORGOUL DO THAT PARALLEL [WATCH OUT, SOMETIMES PARALLEL MISMATCHES RESULTS AND PARAMETERS]
def NOOH_RANGE(df, start='Not Provided', end='Not provided', do_parallel=False):
    fees = 0
    profits = np.arange(0.5, 10, 0.75)
    targets = uiui.generate_combinations_GENERAL(profits, 0.75, n=3)
    how_many_targets = 3
    takeouts = [[50, 50, 0], [50, 40, 10], [50, 30, 20], [40, 30, 30], [40, 40, 20], [40, 30, 30], [30, 30, 40],
                [30, 40, 30], [30, 30, 40], [20, 20, 60], [20, 30, 50], [20, 40, 40], [50, 25, 25]]
    leverages = [1]#,2,5,7,10,15,20,25,30,40,50,100]
    results = []

    def process_combination(targets, takeout, lev):
        profits, avg_pnl, win_rate = ANH.NOOH(df=df.copy(), targets=targets, takeouts=takeout)
        return {
            'leverage': lev,
            'targets': targets,
            'takeouts': takeout,
            'net': profits,
            'avg_profit_per_trade': avg_pnl,
            'win_rate': win_rate*100,
        }

    with tqdm(total=len(targets) * len(takeouts)* len(leverages),
              desc=f"Processing Train for time interval {start}-->{end} [df length of {len(df)}]") as pbar:
        if do_parallel:
            with concurrent.futures.ThreadPoolExecutor(max_workers=16) as executor:
                futures = [executor.submit(process_combination, target, takeout, lev)
                           for target in targets
                           for takeout in takeouts
                           for lev in leverages]
                for future in concurrent.futures.as_completed(futures):
                    results.append(future.result())
                    pbar.update(1)
        else:
            for target in targets:
                    for takeout in takeouts:
                        for lev in leverages:
                            results.append(process_combination(target, takeout, lev))
                            pbar.update(1)
    results = pd.DataFrame(results)
    return results
def split_ranges(start_date, end_date, n, mode):
    return uiui.generate_time_interval_ranges(start=start_date, end=end_date, number=n, mode=mode)
def reverse_timestamp_conversion(df):
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    return df
def cook(start_date, end_date, n, mode, coin, key_columns=['close_mean', 'sma_50', 'rsi', 'adx'], parallel_train=False):
    used_skip_first = False


    name = f"NOOH_{coin.replace('/','-')}_{start_date.replace(':','-')}_{end_date.replace(':','-')}_{n}_x_{mode}"
    file_path = f'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/OurGOOD_CUSTOM_STUFF/NOOH/{name}.grem'
    model = Grem.GremEditor()
    parameter_columns = ['targets', 'takeouts', 'leverage']
    reward_columns = ['net', 'avg_profit_per_trade', 'win_rate']
    model.create(key_columns=key_columns, parameter_columns=parameter_columns, reward_columns=reward_columns)
    model.set_description(f"ITS DESIGNED FOR {coin}/USDT PAIR, TRAINED AT RANGE {start_date.replace(':','-')} TO {end_date.replace(':','-')}, TIME_INTERVAL->  (N x MODE) = {n} x {mode}. Currently holds {model.get_key_columns()} as insights, and has total {len(model.features_df)} features and {len(model.params_df)} parameters. TO UPDATE REPLACE THE features_df WITH ONE OF SIMILAR LEN!!!!. Current used_skip_first is {used_skip_first}")
    model.save(file_path=file_path)
    model.open(file_path=file_path)
    egirl_plays_valorant_data = mdfc.get_ohlcv_data(coin, start_date, end_date)
    egirl_plays_valorant_df = pd.DataFrame(egirl_plays_valorant_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    egirl_plays_valorant_df = reverse_timestamp_conversion(egirl_plays_valorant_df)
    ranges = split_ranges(start_date, end_date, n, mode)
    try:
        for range_start, range_end in ranges:
            df = egirl_plays_valorant_df[(egirl_plays_valorant_df['timestamp'] >= range_start) & (egirl_plays_valorant_df['timestamp'] <= range_end)]
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df['timestamp'] = df['timestamp'].astype('int64') // 10 ** 6
            features = ff.compute_features(df, key_columns=key_columns)
            features = {key: (0 if pd.isna(val) else val) for key, val in features.items()}
            idx = model.add_features_row(features)
            trained_df = NOOH_RANGE(df, start=range_start, end=range_end, do_parallel=parallel_train)
            for _, row in trained_df.iterrows():
                model.add_params_row(row=row, feature_index=idx)
    except Exception as e:
        used_skip_first=True
        print(f"Error occured at {range_start}-->{range_end} with error {e}, gonna try resolve by using skip first")
        try:
            skip_firsts =True
            for range_start, range_end in ranges:
                if skip_firsts:
                    skip_firsts = False
                    continue
                df = egirl_plays_valorant_df[(egirl_plays_valorant_df['timestamp'] >= range_start) & (
                            egirl_plays_valorant_df['timestamp'] <= range_end)]
                df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
                df['timestamp'] = df['timestamp'].astype('int64') // 10 ** 6
                features = ff.compute_features(df, key_columns=key_columns)
                features = {key: (0 if pd.isna(val) else val) for key, val in features.items()}
                idx = model.add_features_row(features)
                trained_df = NOOH_RANGE(df, start=range_start, end=range_end, do_parallel=parallel_train)
                for _, row in trained_df.iterrows():
                    model.add_params_row(row=row, feature_index=idx)
            model.set_description(f"ITS DESIGNED FOR {coin}/USDT PAIR, TRAINED AT RANGE {start_date} TO {end_date}, TIME_INTERVAL->  (N x MODE) = {n} x {mode}. Currently holds {model.get_key_columns()} as insights, and has total {len(model.features_df)} features and {len(model.params_df)} parameters. TO UPDATE REPLACE THE features_df WITH ONE OF SIMILAR LEN!!!!. Current used_skip_first is {used_skip_first}")

        except Exception as e:
            print(f"Error occured at {range_start}-->{range_end} with error {e}, gonna try resolve by using skip first [FAILED]")
            exit("Manual error review/handle needed")
    model.save(file_path=file_path)
    return file_path, used_skip_first


def test(model, df, look_back=180, familiarity_threshold=None, pnl_threshold=0, score_weights=[0.5,0.5], how_many_Targets=3):
    current_index = look_back
    cases_counter = 0
    won_cases = 0
    profits_list = []
    while current_index < len(df) - 1:
        temp_df_for_features = df[current_index - look_back:current_index]
        current_features = ff.compute_features(temp_df_for_features, model.get_key_columns())

        best_row, familiarity = model.make_prediction(current_features=current_features, method="kdtree",
                                                      weights=score_weights)
        if best_row['net'] < pnl_threshold:
            current_index += 1
            continue
        if familiarity_threshold is not None and familiarity < familiarity_threshold:
            current_index += 1
            continue

        params = best_row.to_dict()
        takeouts = eval(params['takeouts']) if isinstance(params['takeouts'], str) else params['takeouts']
        targets = eval(params['targets']) if isinstance(params['targets'], str) else params['targets']
        leverage = eval(params['leverage']) if isinstance(params['leverage'], str) else params['leverage']


        net, end_index = ANH.NOOH_ONE_SESSION(
            df=df,
            current_i=current_index,
            targets=targets,
            takeouts=takeouts,
        )
        net=net*leverage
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


def mini_kwnstantina_glykoula_paragei_proxeiro_csv_gia_na_doume_statistikes_BASED_KWNSTANTINA_KOUBALAEI_TI_ZWWH_MOU(model_path, start_date='2024-01-01T00:00:00Z', end_date='2024-10-31T00:00:00Z', n=1, mode='day', coin='APT/USDT', test_start_date='2024-11-01T00:00:00Z', test_end_date='2024-11-30T00:00:00Z'):
    large_df = pd.DataFrame(
        columns=['how_many_features_used',
                 'which_features_used',
                 'threshold',
                 'score_weights',
                 'familiarity',
                 'look_back',
                 'net',
                 'max_profit',
                 'max_drawdown',
                 'profit_mode',
                 'trades_counter',
                 'avg_profit_per_trade',
                 'win_rate'])

    all_possible_columns = (['close_std', 'price_change_mean',
                             'sma_50', 'macd', 'rsi', 'atr', 'obv',
                             'cmf', 'adx', 'mfi', 'vwap'])
    skipped_first = False
    model = Grem.GremEditor()
    model.open(file_path=model_path)

    best_net = 0
    thresholds = [0, 5, 10]
    avg_pnl_and_net_weights = [[0.5, 0.5], [0.4, 0.6],[0.6, 0.4]]
    familiarity_levels = [None, 90, 80, 70]
    look_backs = [180, 60, 6*60, 12*60, 24*60]
    total_iterations = sum(
        len(list(itertools.combinations(all_possible_columns, size))) * len(look_backs) * len(thresholds) * len(
            avg_pnl_and_net_weights) * len(familiarity_levels)
        for size in range(4,6)
    )
    pbar = tqdm(total=total_iterations, desc="Running Back-tests")

    ranges = split_ranges(start_date, end_date, n, mode)
    total_train_data = mdfc.get_ohlcv_data(coin, ranges[0][0], ranges[-1][1])
    total_train_data = reverse_timestamp_conversion(total_train_data)

    total_test_data = mdfc.get_ohlcv_data(coin, test_start_date, test_end_date)
    total_test_data = pd.DataFrame(total_test_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

    for feature_combo_size in range(4,6):
        for key_columns in itertools.combinations(all_possible_columns, feature_combo_size):
            key_columns = list(key_columns)

            temp_df = pd.DataFrame(columns=key_columns)
            skips_first = True
            # update features dataset
            for range_start, range_end in ranges:
                if skipped_first:
                    if skip_firsts:
                        skip_firsts = False
                        continue

                df = total_train_data[
                    (total_train_data['timestamp'] >= range_start) & (total_train_data['timestamp'] <= range_end)]
                features = ff.compute_features(df.copy(), key_columns)
                temp_df.loc[len(temp_df)] = features

            model.update_features_df(new_features_df=temp_df, file_path=model_path)
            model.save(file_path=model_path)
            model.open(file_path=model_path)

            for threshold in thresholds:
                for weights in avg_pnl_and_net_weights:
                    for fam in familiarity_levels:
                        for look_back in look_backs:
                            current_index = look_back
                            cases_counter = 0
                            won_cases = 0
                            profits_list = []
                            while current_index < len(total_test_data) - 1:
                                temp_df_for_features = total_test_data[current_index - look_back:current_index]
                                current_features = ff.compute_features(temp_df_for_features, key_columns)

                                best_row, familiarity = model.make_prediction(current_features=current_features,
                                                                              method="kdtree", weights=weights)
                                if best_row['net'] < threshold:
                                    current_index += 1
                                    continue
                                if fam is not None and familiarity < fam:
                                    current_index += 1
                                    continue

                                params = best_row.to_dict()
                                takeouts = eval(params['takeouts']) if isinstance(params['takeouts'], str) else params['takeouts']
                                targets = eval(params['targets']) if isinstance(params['targets'], str) else params['targets']
                                leverage = eval(params['leverage']) if isinstance(params['leverage'], str) else  params['leverage']


                                net, end_index = ANH.NOOH_ONE_SESSION(
                                    df=total_test_data,
                                    current_i=current_index,
                                    targets=targets,
                                    takeouts=takeouts,
                                )
                                net = net * leverage
                                if net == 0:
                                    break  # Stop if no profit (0 profit indicates df end
                                current_index = end_index
                                cases_counter += 1
                                if net > 0: won_cases += 1
                                profits_list.append(net)

                            avg_profit_per_trade = np.mean(profits_list) if profits_list else 0
                            new_row = {
                                'how_many_features_used': len(key_columns),
                                'which_features_used': key_columns,
                                'threshold': threshold,
                                'score_weights': weights,
                                'familiarity': fam,
                                'look_back': look_back,
                                'net': sum(profits_list),
                                'max_profit': max(profits_list) if profits_list else 0,
                                'max_drawdown': min(profits_list) if profits_list else 0,
                                'profit_mode': stats.mode(profits_list)[0] if profits_list else 0,
                                'trades_counter': cases_counter,
                                'avg_profit_per_trade': avg_profit_per_trade,
                                'win_rate': won_cases / cases_counter * 100 if cases_counter != 0 else 0,
                            }

                            if new_row['net'] > best_net:
                                best_net = new_row['net']
                                best_row = new_row
                                print(f"New Best Net: {best_net}, Best Row: {best_row}")
                            large_df.loc[len(large_df)] = new_row
                            if len(large_df) % 100 == 0:
                                large_df.to_csv(
                                    'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/Services/KServices/Kwnstantina_nooh_grem_features_check.csv')
                            pbar.update(1)
    pbar.close()

    print(
        f"This file produced a csv to analyse the grem model of parameters : start_date = {start_date}, end_date = {end_date}, n = {n}, mode = {mode}, coin = {coin}. CSV SAVED IN FILE : /Futures_Statistics/Services/KServices/K_nooh_centric_grem_features_check.csv")
#example call
if __name__ == "__main__":
    start_date = '2024-01-01T00:00:00Z'
    end_date = '2024-10-31T00:00:00Z'
    n = 3
    mode = 'day'
    coin = 'APT/USDT'
    filepath = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/OurGOOD_CUSTOM_STUFF/NOOH/NOOH_APT-USDT_2024-01-01T00-00-00Z_2024-10-31T00-00-00Z_3_x_day.grem'
    skipped_first = False
    # filepath, skipped_first = cook(start_date, end_date, n, mode, coin, key_columns=['close_mean', 'sma_50', 'rsi', 'adx'])
    print(filepath, skipped_first)
    mini_kwnstantina_glykoula_paragei_proxeiro_csv_gia_na_doume_statistikes_BASED_KWNSTANTINA_KOUBALAEI_TI_ZWWH_MOU(model_path=filepath, start_date=start_date, end_date=end_date, n=3, mode='day', coin='APT/USDT', test_start_date='2024-11-01T00:00:00Z', test_end_date='2024-11-30T00:00:00Z')