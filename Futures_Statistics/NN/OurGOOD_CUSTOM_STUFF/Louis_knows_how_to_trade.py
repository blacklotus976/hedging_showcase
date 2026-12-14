import itertools
import warnings
from tqdm import tqdm
from Futures_Statistics.NN.OurGOOD_CUSTOM_STUFF.GREM_BREAD_AND_CAKE_FACTORIES import FEATURES as ff
import pandas as pd
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Wrappers import printc
from Futures_Statistics.random import G_R_E_M_editor as Grem
from scipy import stats
ANH = ANH_backTest(fees=0)
# Suppress specific RuntimeWarning
warnings.filterwarnings("ignore", message="invalid value encountered in subtract")
# Configure pandas to display all columns
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)

depths = [1,2,3,4,5,6,7,8,9,10,11,12]
levels = [30*1, 30*2, 30*3, 30*4, 30*5, 30*6, 30*7, 30*8, 30*9, 30*10, 30*11, 30*12]

# 0,1 are for features, 2,3,4 are for predictions
ANALYSIS_INTERVAL = (1, 'day', 1, 'hour', 6)
#0,1 are for how many snaphsots of features
SUB_ANALYSIS_INTERVAL = (1, 'hour')

#TODO: MOVE FUNCTIONS IN SEPERTE CLASS DECLARATION

def advanced_features_calculation(this_start, this_end, df, columns, sub_analysis_interval=SUB_ANALYSIS_INTERVAL,normalize_features=False, return_df=False):
    sub_analysis_n, sub_analysis_mode = sub_analysis_interval
    sub_ranges = uiui.split_ranges(this_start, this_end, sub_analysis_n, sub_analysis_mode)
    temp_df = pd.DataFrame(columns=columns)
    for sub_range_start, sub_range_end in sub_ranges:
        sub_df = df[(df['timestamp'] >= sub_range_start) & (df['timestamp'] <= sub_range_end)]
        features = ff.compute_features(sub_df, key_columns=columns, normalize=normalize_features,return_df=True)
        temp_df = uiui.append(temp_df, features)
    features_row = uiui.flatten(temp_df)
    if return_df:
        return temp_df
    return features_row.to_dict()
def lou_append_train(model, columns, df_for_features, whole_df, this_start, this_end, debug_statements=False, anaysis_interval=ANALYSIS_INTERVAL, sub_analysis_interval=SUB_ANALYSIS_INTERVAL, normalize_features=False):
    if columns!=model.get_key_columns():raise ValueError(f"Columns {columns} do not match model's key columns {model.get_key_columns()}")
    analysis_n, analysis_mode, prediction_n, prediction_mode, prediction_m = anaysis_interval
    sub_analysis_n, sub_analysis_mode = sub_analysis_interval
    sub_ranges = uiui.split_ranges(this_start, this_end, sub_analysis_n, sub_analysis_mode)
    temp_df = pd.DataFrame(columns=columns)
    for sub_range_start, sub_range_end in sub_ranges:


        sub_df = df_for_features[(df_for_features['timestamp'] >= sub_range_start) & (df_for_features['timestamp'] <= sub_range_end)]
        sub_range_start, checked = uiui.check_and_update_start_date(sub_df, sub_range_start)
        if debug_statements: printc(f"Sub range: {sub_range_start} - {sub_range_end} of general interval : {this_start}->{this_end}", color='yellow')

        features = ff.compute_features(sub_df, key_columns=columns, normalize=normalize_features, return_df=True)
        temp_df = uiui.append(temp_df, features)
    if debug_statements: printc(f"Features computed for range: {this_start} - {this_end}", color='yellow')
    if debug_statements: printc(f"Current df features is :\n____________________\n{temp_df.head()}\n____________________\nwith total length of {len(temp_df)} rows", color='yellow')
    features_row = uiui.flatten(temp_df)
    if debug_statements: printc(f"Flattened features row is :\n____________________\n{features_row}\n____________________", color='yellow')
    idx = model.add_features_row(features_row.to_dict())

    if debug_statements: printc(f"Features row {features_row} added to model with index: {idx}", color='yellow')
    open_price = whole_df[whole_df['timestamp'] == this_end]['close'].iloc[0]
    for i in range(1, prediction_m):
        next_timestamp = uiui.add_time(this_end, prediction_n*i, prediction_mode)
        next_price = whole_df[whole_df['timestamp'] == next_timestamp]['close'].iloc[0]
        if type(next_price) == pd.Series:
            next_price = next_price.iloc[0]
        pnl_change = (next_price - open_price)/open_price * 100
        model.add_params_row({'horizon': prediction_n*i, 'pnl_change': pnl_change}, feature_index=idx)
        if debug_statements: printc(f"Added params row for horizon {prediction_n*i} with pnl_change {pnl_change}", color='yellow')


#TODO: needs update-use newest cook
def lou_rebase_features(model, columns, df, analysis_configuration, sub_analysis_configuration, debug_statements=False):
    temp_df = pd.DataFrame()
    start_date = df['timestamp'].iloc[0]
    end_date = df['timestamp'].iloc[-1]
    analysis_n, analysis_mode, prediction_n, prediction_mode, prediction_m = analysis_configuration
    sub_analysis_n, sub_analysis_mode = sub_analysis_configuration
    train_ranges = uiui.split_ranges(start_date, end_date,  analysis_n, analysis_mode)
    for range_start, range_end in train_ranges:
        df_for_features = df[(df['timestamp'] >= range_start) & (df['timestamp'] <= range_end)]
        range_start, checked = uiui.check_and_update_start_date(df, range_start)
        sub_ranges = uiui.split_ranges(range_start, range_end, sub_analysis_n, sub_analysis_mode)
        temper_temp_df = pd.DataFrame()
        for sub_range_start, sub_range_end in sub_ranges:
            sub_df = df_for_features[
                (df_for_features['timestamp'] >= sub_range_start) & (df_for_features['timestamp'] <= sub_range_end)]
            sub_range_start, checked = uiui.check_and_update_start_date(df_for_features, sub_range_start)
            if debug_statements: printc(f"Sub range: {sub_range_start} - {sub_range_end}", color='yellow')
            features = ff.compute_features(sub_df, key_columns=columns, normalize=True)
            temper_temp_df[len(temp_df)] = features
        features_row = uiui.flatten(temp_df)
        temp_df[len(temp_df)] = features_row

    if debug_statements: printc(f"Model's memory is {len(model.features_df)} and aiming to replace with {len(temp_df)}", color='yellow')
    if len(model.features_df) == len(temp_df):
        model.update_features_df(new_features_df=temp_df)
    else:
        raise ValueError(f"Error at: LouModel/lou_rebase_features: Model's memory is {len(model.features_df)} and aiming to replace with {len(temp_df)}")
def louis_cooks(start_date, end_date, df, analysis_configuration, sub_analysis_configuration, coin, key_columns, normalize_features=False, file_path=None, debug_mode=False):
    name = f"LOUIS_COOKS_{coin}_{analysis_configuration}_{sub_analysis_configuration}"
    if file_path is None: file_path = f'{name}.grem'
    if debug_mode: printc(f"The model will be eventually saved at {file_path}", color='yellow')
    model = Grem.GremEditor()
    parameter_columns = ['horizon']
    reward_columns = ['pnl_change']
    model.create(key_columns=key_columns, parameter_columns=parameter_columns, reward_columns=reward_columns)
    description = f"Fill later"
    model.set_description(description)
    model.save(file_path=file_path)
    model.open(file_path=file_path)
    analysis_n, analysis_mode, prediction_n, prediction_mode, prediction_m = analysis_configuration

    df = uiui.reverse_timestamp_conversion(df)
    start_date, changed = uiui.check_and_update_start_date(df, start_date)
    train_ranges = uiui.split_ranges(start_date, end_date, analysis_n, analysis_mode)
    for range_start, range_end in train_ranges:
        df_for_features = df[(df['timestamp'] >= range_start) & (df['timestamp'] <= range_end)]
        if debug_mode:printc(f"Range: {range_start} - {range_end} // {len(df_for_features)} candles", color='yellow')

        # range_start, checked = uiui.check_and_update_start_date(df, range_start)
        # if checked:
        #     if debug_mode: printc(f"Range start veraendert!, {range_start}, {range_end}", color='yellow')
        #     if str(range_end) < str(range_start):
        #         if debug_mode: printc(f"Gonna skip range: {range_start} - {range_end} as it has no data", color='yellow')
        #         continue
        lou_append_train(model=model, columns=key_columns, df_for_features=df_for_features, whole_df=df, this_start=range_start, this_end=range_end, debug_statements=debug_mode, anaysis_interval=analysis_configuration, sub_analysis_interval=sub_analysis_configuration, normalize_features=normalize_features)

    model.save(file_path=file_path)
    return file_path


def evaluate_trade(pnls, changing_threshold=None):
    if len(pnls) == 0:
        return None

    if len(pnls) == 1: # = depth
        expected_profit = pnls[0]
        return "Long" if expected_profit > 0 else "Short"

    if len(pnls) > 1 and changing_threshold is None:
        printc(f"Error at: LouModel:evaluate_trade: depth is not 1 but changing_threshold is None, gonna return None", color='red')
        return None
    is_increasing = all(pnls[i] <= pnls[i + 1] + changing_threshold for i in range(len(pnls) - 1)) and pnls[-1] > 0
    is_decreasing = all(pnls[i] >= pnls[i + 1] - changing_threshold for i in range(len(pnls) - 1)) and pnls[-1] < 0


    if is_increasing:
        return "Long"
    elif is_decreasing:
        return "Short"
    else:
        #printc(f"Fact at LouModel:evaluate_trade: neither increasing nor decreasing, gonna return None", color='magenta')
        return None
def make_prediction(model: Grem.GremEditor, current_features: pd.DataFrame, depth, debug_mode=False):
    current_features['unique_id'] = -1
    similar_row = model.find_similar_features_for_advanced_memory(current_features=current_features.drop(columns=['unique_id']), method='euclidean', debug_statements=debug_mode)
    if similar_row is None:
        return None, 0
    if debug_mode: printc(f"Similar row is {similar_row}", color='yellow')
    # except Exception as e:
    #     raise ValueError(f"Error finding similar features: {e}. features df len = {len(model.features_df)}")
    if similar_row is None:
        return None, 0

    feature_index = similar_row['unique_id'].values[0]
    if debug_mode: printc(f"matched with feature index: {feature_index}", color='yellow')
    param_rows = model.params_df[model.params_df["feature_index"] == feature_index]
    param_rows = param_rows[param_rows['horizon'] <= (30 * depth)]
    pnls = param_rows['pnl_change'].tolist()
    horizons = param_rows['horizon'].tolist()
    return pnls, horizons

#TODO: look back derives from analysis_configuration
def test(test_df, model, look_back, cloz, at_least_profit_threshold, sub_analysis_interval, changing_threshold=None, depth=1, normalize_features=False, debug_mode=False):
    sub_analysis_n = sub_analysis_interval[0]
    sub_analysis_mode = sub_analysis_interval[1]
    current_index = look_back
    profits = []
    while current_index < len(test_df):

        # Extract features for the current window
        this_start = test_df['timestamp'].iloc[current_index - look_back]
        this_end = test_df['timestamp'].iloc[current_index+1]
        if debug_mode: printc(f"Current looking back: {this_start} - {this_end}", color='yellow')
        current_features = advanced_features_calculation(this_start=str(this_start), this_end=str(this_end), df=test_df, columns=model.key_columns, sub_analysis_interval=sub_analysis_interval, normalize_features=normalize_features,return_df=True)
        if debug_mode: printc(f"Features computed for range: {this_start} - {this_end}: {current_features}", color='yellow')

        # Get PnLs and horizons for the given depth
        pnls, horizons = make_prediction(model, current_features, depth=depth)
        if pnls is not None and len(pnls) > 0:
            trade_decision = evaluate_trade(
                pnls,
                changing_threshold
            )
            expected_profit = float(pnls[-1])
            max_horizon = int(horizons[-1])
            if current_index + max_horizon >= len(test_df):
                break
            eventual_price = test_df['close'].iloc[current_index + max_horizon]
            if trade_decision is not None:
                open_price = test_df['close'].iloc[current_index]
                if cloz == 'targeted_approach':
                    if trade_decision == 'Long':
                        trade_net = 0

                        temp = expected_profit / 4
                        targets = [temp, temp * 2, temp * 3, temp * 4]
                        highest_reached_in_trade_duration = max(test_df['high'].iloc[current_index:current_index + max_horizon])
                        for target in targets:
                            if (highest_reached_in_trade_duration - open_price) / open_price * 100 >= target:
                                trade_net += target * 0.25

                        if trade_net == 0:
                            trade_net = (eventual_price - open_price) / open_price * 100

                        profits.append(trade_net)
                        current_index += max_horizon  # Move to the end of the trade
                        continue

                    elif trade_decision == 'Short':
                        trade_net = 0
                        # if expected_profit < 0:
                        temp = expected_profit / 4
                        targets = [temp, temp * 2, temp * 3, temp * 4]
                        lowest_reached_in_trade_duration = min(test_df['low'].iloc[current_index:current_index + max_horizon])
                        for target in targets:
                            if (lowest_reached_in_trade_duration - open_price) / open_price * 100 <= target:
                                trade_net += abs(target * 0.25)

                        if trade_net == 0:
                            trade_net = (open_price - eventual_price) / open_price * 100
                        profits.append(trade_net)
                        current_index += max_horizon  # Move to the end of the trade
                        continue
                        # else:
                        #     temp = expected_profit / 4
                        #     targets = [temp, temp * 2, temp * 3, temp * 4]
                        #     lowest_reached_in_trade_duration = min(
                        #         test_df['low'].iloc[current_index:current_index + max_horizon])
                        #     for target in targets:
                        #         if (open_price - lowest_reached_in_trade_duration) / open_price * 100 >= target:
                        #             trade_net += abs(target * 0.25)
                        #
                        #     if trade_net == 0:
                        #         trade_net = (open_price - eventual_price) / open_price * 100
                        #     profits.append(trade_net)
                        #     current_index += max_horizon  # Move to the end of the trade
                        #     continue


                else:
                    if trade_decision == 'Long':
                        if cloz == 'on_exceeds':
                            highest_reached_in_trade_duration = max(
                                test_df['high'].iloc[current_index:current_index + max_horizon])
                            highest_reached_in_trade_duration = (
                                                                            highest_reached_in_trade_duration - open_price) / open_price * 100
                            if highest_reached_in_trade_duration >= at_least_profit_threshold:
                                profits.append(at_least_profit_threshold)
                            else:
                                profits.append((eventual_price - open_price) / open_price * 100)
                            current_index += max_horizon  # Move to the end of the trade
                            continue
                        else:
                            profits.append((eventual_price - open_price) / open_price * 100)
                            current_index += max_horizon  # Move to the end of the trade
                            continue

                    elif trade_decision == 'Short':
                        if cloz == 'on_exceeds':
                            lowest_reached_in_trade_duration = min(
                                test_df['low'].iloc[current_index:current_index + max_horizon])
                            lowest_reached_in_trade_duration = (open_price - lowest_reached_in_trade_duration) / open_price * 100
                            if lowest_reached_in_trade_duration >= at_least_profit_threshold:
                                profits.append(at_least_profit_threshold)
                            else:
                                profits.append((open_price - eventual_price) / open_price * 100)
                            current_index += max_horizon
                            continue
                        else:
                            profits.append((open_price - eventual_price) / open_price * 100)
                            current_index += max_horizon
                            continue


            else:
                current_index += int(look_back / 3)
                continue
        else:
            if debug_mode: printc(f"Error at: LouModel:test: pnls is None or len(pnls) == 0", color='red')
            if debug_mode: printc(f"maybe its because of df ending and not being able to keep up with the normal range.", color='red')
            if debug_mode: printc(f"Last range was {this_start} - {this_end} and current_index is {test_df['timestamp'].iloc[current_index]}", color='red')
            current_index += int(look_back / 24)
            continue
    total_net = sum(profits)
    total_cases = len(profits)


    to_return = {
        'net': total_net,
        'cases_counter': total_cases,
        'win_rate': len([p for p in profits if p > 0]) / total_cases * 100 if total_cases > 0 else 0,
        'avg_profit': total_net / total_cases if total_cases > 0 else 0,
        'max_profit': max(profits) if profits else 0,
        'max_drawdown': min(profits) if profits else 0,
        'most_frequent_profit': stats.mode(profits)[0] if profits else 0,#mode(profits)[0] if len(profits) > 0 else 0,
        'extra': profits,
    }
    return to_return



def main(start_date, end_date, analysis_configuration, sub_analysis_configuration, coin, test_start_date, test_end_date, normalize_features=False):

    train_data = mdfc.get_ohlcv_data(coin, start_date, end_date)
    train_df = pd.DataFrame(train_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    file_path = 'LouLoModelo.grem'
    key_columns = ['close_mean', 'price_change_mean', 'sma_50', 'macd', 'rsi', 'atr', 'cmf', 'adx', 'mfi']
    # file_path = louis_cooks(start_date, end_date, train_df, analysis_configuration, sub_analysis_configuration, coin, key_columns, file_path=file_path, normalize_features=normalize_features)
    # model = Grem.GremEditor()
    # model.open(file_path=file_path)
    # print(model.features_df.head(10))
    # print(model.params_df.head(10))
    # exit()

    test_ohlcv_data = mdfc.get_ohlcv_data(coin, test_start_date, test_end_date)
    test_df = pd.DataFrame(test_ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    test_df = uiui.reverse_timestamp_conversion(test_df)
    # test_cloz = 'on_eventual'
    # test_at_least_profit_threshold = 0.25
    # test_changing_threshold = 0.05
    # test_look_back = uiui.convert_to_minutes(n=analysis_configuration[0], mode=analysis_configuration[1])
    # print(test_look_back)
    # response = test(test_df=test_df, model=model, look_back=test_look_back, cloz=test_cloz, at_least_profit_threshold=test_at_least_profit_threshold, changing_threshold=test_changing_threshold, depth=1, sub_analysis_interval=sub_analysis_configuration, normalize_features=normalize_features)
    # print(response)
    # exit()
    # Test part
    at_least_profit_thresholds = [0.5, 0.75, 1, 0.25, 1.5, 2]
    changing_thresholds = [0.1, 0.075, 0.1, 0.05, 0.125, 0.15, 0.175, 0.2]
    close = ['on_exceeds', 'on_eventual', 'targeted_approach']
    look_backs = [1440, 720, 360, 180]


    results = []
    best_net = 0
    best_row = []
    all_possible_columns = (['close_mean', 'price_change_mean', 'sma_50', 'macd', 'rsi', 'atr', 'cmf', 'adx', 'vwap'])

    total_iterations = sum(
        len(list(itertools.combinations(all_possible_columns, size))) * len(at_least_profit_thresholds) * len(changing_thresholds) * len(look_backs) * len(close) * len(depths) for size in range(3,4))
    pbar = tqdm(total=total_iterations, desc='Running backtests')
    for feature_combo_size in range(3, 4):
        for key_columns in itertools.combinations(all_possible_columns, feature_combo_size):
            key_columns = list(key_columns)
            print('rebasing louModel')
            # lou_rebase_features(model=model, columns=key_columns, df=train_df, analysis_configuration=analysis_configuration, sub_analysis_configuration=sub_analysis_configuration)
            file_path = louis_cooks(start_date, end_date, train_df, analysis_configuration, sub_analysis_configuration,
                                    coin, key_columns, file_path=file_path, normalize_features=normalize_features)
            model = Grem.GremEditor()
            model.open(file_path=file_path)

            for at_least_profit_threshold in at_least_profit_thresholds:
                for changing_threshold in changing_thresholds:
                    for cloz in close:
                        for depth in [6,5,4,7,8,9,10,11,12,1,2,3]:
                            for look_back in look_backs:
                                response = test(test_df=test_df, model=model, look_back=look_back, cloz=cloz,
                                                at_least_profit_threshold=at_least_profit_threshold,
                                                changing_threshold=changing_threshold, depth=depth,
                                                sub_analysis_interval=sub_analysis_configuration,
                                                normalize_features=normalize_features)

                                pbar.update(1)
                                results.append({
                                    'features_used': key_columns,
                                    'at_least_profit_threshold': at_least_profit_threshold,
                                    'changing_threshold': changing_threshold,
                                    "close_condition": cloz,
                                    'look_back': look_back,
                                    'depth': depth,
                                    'net': response['net'],
                                    'cases_counter': response['cases_counter'],
                                    'win_rate': response['win_rate'],
                                    'avg_profit': response['avg_profit'],
                                    'max_profit': response['max_profit'],
                                    'max_drawdown': response['max_drawdown'],
                                    'mode_profit': response['most_frequent_profit'],
                                })
                                total_net = response['net']
                                if total_net > best_net:
                                    best_net = total_net
                                    best_row = results[-1]
                                    print(f"New best net profit: {best_net} for row: {best_row}")

                                if len(results) % 100 == 0:
                                    results_df = pd.DataFrame(results)
                                    results_df.to_csv(f"LOUIS_LOULEVEI.csv")

    pbar.close()
    results_df = pd.DataFrame(results)
    print(results_df.sort_values(by='net', ascending=False).head(10))


if __name__ == "__main__":
    start_date = '2024-01-01T00:00:00Z'
    end_date = '2024-10-31T00:00:00Z'
    test_start_date = '2024-11-01T00:00:00Z'
    test_end_date = '2024-12-31T00:00:00Z'
    coins = ['APT/USDT']
    main(start_date, end_date, analysis_configuration=ANALYSIS_INTERVAL, sub_analysis_configuration=SUB_ANALYSIS_INTERVAL, coin=coins[0], test_start_date=test_start_date, test_end_date=test_end_date, normalize_features=True)