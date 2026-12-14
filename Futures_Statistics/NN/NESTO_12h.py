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
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)



ANH = ANH_backTest(fees=0)
# Suppress specific RuntimeWarning
warnings.filterwarnings("ignore", message="invalid value encountered in subtract")
# Configure pandas to display all columns
pd.set_option('display.max_columns', None)
depths = [1,2,3,4,5,6,7,8,9,10,11,12,15,18,21,24]
levels = [15*1, 15*2, 15*3, 15*4, 15*5, 15*6, 15*7, 15*8, 15*9, 15*10, 15*12, 15*15, 15*18, 15*21, 15*24]

#TODO: MOVE FUNCTIONS IN SEPERTE CLASS DECLARATION

def nesto_train_range(df, start='Not Provided', end='Not provided', do_parallel=False):
    results = []
    print(f"Training for range: {start} - {end}")
    open_price = df['close'].iloc[0]
    levels = [15 * 1, 15 * 2, 15 * 3, 15 * 4, 15 * 5, 15 * 6, 15 * 7, 15 * 8, 15 * 9, 15 * 10, 15 * 12, 15 * 15,
              15 * 18, 15 * 21, 15 * 24]
    for level in levels:
        if level < len(df):
            pnl = (df['close'].iloc[level] - open_price)/open_price * 100
            results.append({'horizon': level, 'pnl_change': pnl})
    return pd.DataFrame(results)

def nesto_cooks(start_date, end_date, analysis_n, analysis_mode, coins, key_columns, normalized_features=False, debug_mode=False):
    name = f"NESTO_COOKS_{analysis_n}_{analysis_mode}_{'_'.join([coin.replace('/', '') for coin in coins])}"
    file_path = f'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/OurGOOD_CUSTOM_STUFF/{name}.grem'
    model = Grem.GremEditor()
    parameter_columns = ['horizon']
    reward_columns = ['pnl_change']
    model.create(key_columns=key_columns, parameter_columns=parameter_columns, reward_columns=reward_columns)
    description = f"NESTO_COOKS_{analysis_n}_{analysis_mode}_{'_'.join(coins)} model trained on {start_date} - {end_date} data. Key columns: {key_columns} with normalization: {normalized_features}"
    model.set_description(description)
    model.save(file_path=file_path)
    model.open(file_path=file_path)

    for coin in coins:
        printc(f"Training for {coin}...", color='yellow')
        egirl_plays_valorant_data = mdfc.get_ohlcv_data(coin, start_date, end_date)
        egirl_plays_valorant_df = pd.DataFrame(egirl_plays_valorant_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        egirl_plays_valorant_df = uiui.reverse_timestamp_conversion(egirl_plays_valorant_df)
        ranges = uiui.split_ranges(start_date, end_date, analysis_n, analysis_mode)

        for range_start, range_end in ranges:
            df = egirl_plays_valorant_df[(egirl_plays_valorant_df['timestamp'] >= range_start) & (egirl_plays_valorant_df['timestamp'] <= range_end)]
            df_for_features = df.copy()
            temp = uiui.split_ranges(range_start, range_end, 1, analysis_mode)
            df_for_features = df_for_features[(df_for_features['timestamp'] >= temp[0][0]) & (df_for_features['timestamp'] <= temp[len(temp) - 2][1])]
            if debug_mode: print(f"Gonna use the following range for features: {temp[0][0]} - {temp[len(temp) - 2][1]}")

            features = ff.compute_features(df_for_features, key_columns=key_columns, normalize=normalized_features)
            idx = model.add_features_row(features)

            df_for_training = df.copy()
            train_range = temp[-1]
            df_for_training = df_for_training[(df_for_training['timestamp'] >= train_range[0]) & (df_for_training['timestamp'] <= train_range[1])]
            if debug_mode: print(f"Gonna use the following range for training: {train_range[0]} - {train_range[1]}")
            trained_df = nesto_train_range(df_for_training, start=range_start, end=range_end)
            if debug_mode: print(f"(trained) df received has len of {len(trained_df)}")
            for _, row in trained_df.iterrows():
                model.add_params_row(row=row, feature_index=idx)

    model.save(file_path=file_path)
    return file_path

def make_prediction(model: Grem.GremEditor, current_features, depth, method="kdtree"):
    if isinstance(current_features, pd.Series):
        expected_columns = set(model.features_df.columns) - {'unique_id'}
        if not set(current_features.index) == expected_columns:
            raise ValueError("current_features is a Series but does not match feature columns.")
    elif isinstance(current_features, pd.DataFrame):
        current_features['unique_id'] = -1
    else:
        try:
            expected_columns = set(model.features_df.columns) - {'unique_id'}
            current_features = pd.Series({col: current_features[col] for col in expected_columns})
            current_features['unique_id'] = -1
        except KeyError:
            error_string = f"current_features is not a DataFrame row and conversion failed.\nFeatures parsed were : {current_features}"
            raise ValueError(error_string)
    try:
        if method == "lambda":
            similar_row = model.find_similar_features_by_lambda(current_features)
        elif method == "column":
            print(type(current_features))
            print(current_features)
            similar_row = model.find_similar_features_with_column(current_features)
        elif method == "kdtree":
            similar_row = model.find_similar_features_with_kdtree(current_features)
        else:
            printc(f"{method}: Unsupported method. Choose from 'lambda', 'column', or 'kdtree'. Manually switching to kdtree.", color='red')
            similar_row = model.find_similar_features_with_kdtree(current_features)
    except Exception as e:
        raise ValueError(f"Error finding similar features: {e}. features df len = {len(model.features_df)}")
    if similar_row is None:
        # printc("Error found at make_prediction", color='red')
        return None, 0
    feature_index = similar_row['unique_id']
    param_rows = model.params_df[model.params_df["feature_index"] == feature_index]
    # printc(f"Matched with feature index {feature_index}, row = {similar_row}", color='yellow')
    # Return PnLs for all horizons up to the specified depth
    param_rows = param_rows[param_rows['horizon'] <= (15 * depth)]
    pnls = param_rows['pnl_change'].tolist()
    horizons = param_rows['horizon'].tolist()
    return pnls, horizons,

def nesto_append_train(model, start_date, end_date, analysis_n, analysis_mode, coin, key_columns, normalized_features=False, debug_mode=False):

    if 'T' not in start_date: start_date = start_date.replace(' ', 'T')+'Z'
    if 'T' not in end_date: end_date = end_date.replace(' ', 'T')+'Z'


    egirl_plays_valorant_data = mdfc.get_ohlcv_data(coin, start_date, end_date)
    egirl_plays_valorant_df = pd.DataFrame(egirl_plays_valorant_data,
                                           columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

    egirl_plays_valorant_df = uiui.reverse_timestamp_conversion(egirl_plays_valorant_df)
    ranges = uiui.split_ranges(start_date, end_date, analysis_n, analysis_mode)

    for range_start, range_end in ranges:
        df = egirl_plays_valorant_df[
            (egirl_plays_valorant_df['timestamp'] >= range_start) & (egirl_plays_valorant_df['timestamp'] <= range_end)]
        df_for_features = df.copy()
        temp = uiui.split_ranges(range_start, range_end, 1, analysis_mode)
        df_for_features = df_for_features[
            (df_for_features['timestamp'] >= temp[0][0]) & (df_for_features['timestamp'] <= temp[len(temp) - 2][1])]
        if debug_mode: print(f"Gonna use the following range for features: {temp[0][0]} - {temp[len(temp) - 2][1]}, which is {len(df_for_features)} candles long")

        features = ff.compute_features(df_for_features, key_columns=key_columns, normalize=normalized_features)
        idx = model.add_features_row(features)

        df_for_training = df.copy()
        train_range = temp[-1]
        df_for_training = df_for_training[
            (df_for_training['timestamp'] >= train_range[0]) & (df_for_training['timestamp'] <= train_range[1])]
        if debug_mode: print(f"Gonna use the following range for training: {train_range[0]} - {train_range[1]}")
        trained_df = nesto_train_range(df_for_training, start=range_start, end=range_end)
        if debug_mode: print(f"df received has len of {len(trained_df)}")
        for _, row in trained_df.iterrows():
            model.add_params_row(row=row, feature_index=idx)

def evaluate_trade(pnls, expected_profit_threshold, changing_threshold):
    if len(pnls) < 0:
        return None

    is_increasing = all(pnls[i] <= pnls[i + 1] + changing_threshold for i in range(len(pnls)-1)) and pnls[-1] > 0
    is_decreasing = all(pnls[i] >= pnls[i + 1] - changing_threshold for i in range(len(pnls)-1)) and pnls[-1] < 0
    expected_profit = pnls[-1]

    if expected_profit < expected_profit_threshold:
        return None  # Do not open a trade

    if is_increasing:
        return "Long"
    elif is_decreasing:
        return "Short"
    else:
        return None

def test(test_df, model, look_back, cloz, at_least_profit_threshold, changing_threshold, depth, normalized=False, debug_mode=False):
    if debug_mode : printc(f"Received test_df with len of {len(test_df)}", color='yellow')
    current_index = look_back
    profits = []
    predis = []
    none_trades = 0
    analytics = []
    while current_index < len(test_df):

        # Extract features for the current window
        current_features = ff.compute_features(
            test_df.iloc[current_index - look_back:current_index],
            key_columns=model.key_columns,
            normalize=normalized,
            return_df=True
        )
        # Get PnLs and horizons for the given depth
        pnls, horizons = make_prediction(model, current_features, depth=depth)
        predis.append([pnls, horizons])
        if pnls is not None and len(pnls) > 0:
            trade_decision = evaluate_trade(
                pnls,
                at_least_profit_threshold,
                changing_threshold
            )
            expected_profit = float(pnls[-1])
            max_horizon = int(horizons[-1])
            if current_index + max_horizon >= len(test_df):
                break
            eventual_price = test_df['close'].iloc[current_index + max_horizon]
            if trade_decision is not None:
                new_row = {}
                open_price = test_df['close'].iloc[current_index]
                new_row['open_price'] = open_price
                new_row['dir'] = trade_decision
                if cloz == 'targeted_approach':
                    if trade_decision == 'Long':

                        trade_net = 0

                        temp = expected_profit / 4
                        targets = [temp, temp * 2, temp * 3, temp * 4]
                        new_row['targets'] = targets

                        highest_reached_in_trade_duration = max(test_df['high'].iloc[current_index:current_index + max_horizon])
                        counter =0
                        for target in targets:
                            if (highest_reached_in_trade_duration - open_price) / open_price * 100 >= target:
                                trade_net += target * 0.25
                                counter+=1
                        new_row['highest/lowest'] = highest_reached_in_trade_duration
                        new_row['how_many_targets_hit'] = counter
                        new_row['close_on_eventual'] = 'No'
                        if trade_net == 0:
                            trade_net = (eventual_price - open_price) / open_price * 100
                            new_row['close_on_eventual'] = 'Yes'

                        profits.append(trade_net)
                        new_row['final_profit'] = trade_net
                        analytics.append(new_row)
                        current_index += max_horizon  # Move to the end of the trade
                        continue

                    elif trade_decision == 'Short':
                        trade_net = 0
                        temp = expected_profit / 4
                        targets = [temp, temp * 2, temp * 3, temp * 4]
                        new_row['targets'] = targets
                        lowest_reached_in_trade_duration = min(test_df['low'].iloc[current_index:current_index + max_horizon])
                        new_row['highest/lowest'] = lowest_reached_in_trade_duration
                        counter = 0
                        for target in targets:
                            if (lowest_reached_in_trade_duration - open_price) / open_price * 100 <= target:
                                trade_net += abs(target * 0.25)
                                counter+=1
                        new_row['how_many_targets_hit'] = counter
                        new_row['close_on_eventual'] = 'No'
                        if trade_net == 0:
                            trade_net = (open_price - eventual_price) / open_price * 100
                            new_row['close_on_eventual'] = 'Yes'
                        profits.append(trade_net)
                        new_row['final_profit'] = trade_net
                        analytics.append(new_row)
                        current_index += max_horizon  # Move to the end of the trade
                        continue

                else:
                    if trade_decision == 'Long':
                        if cloz == 'on_exceeds':
                            highest_reached_in_trade_duration = max(
                                test_df['high'].iloc[current_index:current_index + max_horizon])
                            highest_reached_in_trade_duration = (
                                highest_reached_in_trade_duration - open_price) / open_price * 100
                            new_row['highest/lowest'] = highest_reached_in_trade_duration
                            if highest_reached_in_trade_duration >= at_least_profit_threshold:
                                profits.append(at_least_profit_threshold)
                                new_row['close_on_eventual'] = 'No'
                            else:
                                profits.append((eventual_price - open_price) / open_price * 100)
                                new_row['close_on_eventual'] = 'Yes'
                            new_row['final_profit'] = profits[-1]
                            analytics.append(new_row)
                            current_index += max_horizon  # Move to the end of the trade
                            continue
                        else:
                            profits.append((eventual_price - open_price) / open_price * 100)
                            new_row['close_on_eventual'] = 'Yes'
                            new_row['final_profit'] = profits[-1]
                            analytics.append(new_row)
                            current_index += max_horizon  # Move to the end of the trade
                            continue

                    elif trade_decision == 'Short':
                        if cloz == 'on_exceeds':
                            lowest_reached_in_trade_duration = min(
                                test_df['low'].iloc[current_index:current_index + max_horizon])
                            lowest_reached_in_trade_duration = (open_price - lowest_reached_in_trade_duration) / open_price * 100
                            new_row['highest/lowest'] = lowest_reached_in_trade_duration
                            if lowest_reached_in_trade_duration >= at_least_profit_threshold:
                                profits.append(at_least_profit_threshold)
                                new_row['close_on_eventual'] = 'No'
                            else:
                                profits.append((open_price - eventual_price) / open_price * 100)
                                new_row['close_on_eventual'] = 'Yes'
                            current_index += max_horizon
                            new_row['final_profit'] = profits[-1]
                            analytics.append(new_row)
                            continue
                        else:
                            profits.append((open_price - eventual_price) / open_price * 100)
                            new_row['close_on_eventual'] = 'Yes'
                            new_row['final_profit'] = profits[-1]
                            analytics.append(new_row)
                            current_index += max_horizon
                            continue

            none_trades += 1
            current_index += max_horizon  # Move to the end of the trade
        else:
            current_index += int(look_back / 3)

    total_net = sum(profits)
    total_cases = len(profits)
    analytics = pd.DataFrame(analytics)
    to_return = {
        'net': total_net,
        'cases_counter': total_cases,
        'win_rate': len([p for p in profits if p > 0]) / total_cases * 100 if total_cases > 0 else 0,
        'avg_profit': total_net / total_cases if total_cases > 0 else 0,
        'max_profit': max(profits) if profits else 0,
        'max_drawdown': min(profits) if profits else 0,
        'most_frequent_profit': stats.mode(profits)[0] if profits else 0,
    }
    if debug_mode: to_return.update({
        'extra': profits,
        'none_trades': none_trades,
        'predictions_snaphsots': [predis[0], predis[-1]],
        'analytics': analytics
    })
    if debug_mode: printc(f'{analytics}', color='yellow')
    if debug_mode: printc(f"To return object: {to_return}", color='yellow')
    return to_return
def test_with_stoploss(test_df, model, look_back, cloz, at_least_profit_threshold, changing_threshold, depth, stoploss: int = None, normalized=False, debug_mode=False, how_many_targets=4):
    if debug_mode : printc(f"Received test_df with len of {len(test_df)}", color='yellow')
    if stoploss is None: return test(test_df, model, look_back, cloz, at_least_profit_threshold, changing_threshold, depth, normalized, debug_mode)
    total_trades = []
    position =None
    profits = list()
    targets_hit =[False] * how_many_targets
    for current_index in range(look_back, len(test_df)):
        current_price = test_df['close'].iloc[current_index]
        if position is None: #open trade
            current_features = ff.compute_features(
                test_df.iloc[current_index - look_back:current_index],
                key_columns=model.key_columns,
                normalize=normalized,
                return_df=True
            )
            pnls, horizons = make_prediction(model, current_features, depth=depth)
            max_horizon = int(horizons[-1])
            expected_profit = float(pnls[-1])
            eventual_horizon = current_index + max_horizon
            if pnls is not None and len(pnls) > 0:
                direction = evaluate_trade(pnls, at_least_profit_threshold, changing_threshold)
                if direction is not None:
                    if direction == 'Long':
                        if expected_profit < 0 : raise ValueError(f"Expected profit is negative: {expected_profit} while trade_Eval signaled Long")
                        position = {'direction': 'Long', 'open_price': test_df['close'].iloc[current_index], 'net':0, 'close_condition':cloz}
                        sl = -expected_profit / stoploss
                        position['stoploss'] = sl * position['open_price'] / 100 + position['open_price']
                        if cloz == 'targeted_approach':
                            targets_hit = [False] * how_many_targets
                            targets = [at_least_profit_threshold / how_many_targets * i for i in range(1, how_many_targets + 1)]
                            position['targets'] = [target*position['open_price']/100 + position['open_price'] for target in targets]
                        if debug_mode: printc(f"\n---------\nTrade info : {position}", color='blue')
                        continue

                    elif direction == 'Short':
                        if expected_profit > 0: raise ValueError(f"Expected profit is positive: {expected_profit} while trade_Eval signaled Short")
                        position = {'direction': 'Short', 'open_price': test_df['close'].iloc[current_index], 'net':0, 'close_condition':cloz}
                        sl = -expected_profit / stoploss
                        position['stoploss'] = position['open_price'] + sl * position['open_price'] / 100
                        if cloz == 'targeted_approach':
                            targets_hit = [False] * how_many_targets
                            targets = [at_least_profit_threshold / how_many_targets * i for i in range(1, how_many_targets + 1)]
                            position['targets'] = [position['open_price'] + target*position['open_price']/100 for target in targets]
                        if debug_mode: printc(f"\n---------\nTrade info : {position}", color='blue')
                        continue
                    else: raise ValueError(f"unhandled direction: {direction}. I don't know how the f this occurred!")
                else:
                    position = None
                    continue
            else:
                continue

        else:
            if cloz == 'targeted_approach':
                if current_index > eventual_horizon:
                    if debug_mode: printc(f"Trade reached eventual horizon, closing, total_net = {position['net']} (extra profit on close not registered for targeted approach, but will be positive:))", color='blue')
                    profits.append(position['net'])
                    position = None
                    continue
                if position['direction'] == 'Long':
                    if any(targets_hit) and current_price < position['open_price']:
                        if debug_mode: printc(f"Returns to open and closes after having at least one target, current_price: {current_price}, total_net:{position['net']}", color='blue')
                        profits.append(position['net'])
                        position = None
                        continue
                    if not any(targets_hit) and current_price < position['stoploss']:
                        realizing = (current_price - position['open_price']) / position['open_price'] * 100
                        if debug_mode: printc(f"Stoploss hit at price {current_price} realized: {realizing}", color='blue')
                        position['net'] += realizing
                        if debug_mode: printc(f"Total net: {position['net']}", color='blue')
                        profits.append(position['net'])
                        position=None
                        continue
                    targets = position['targets']
                    for i in range(len(targets)):
                        if current_price >= targets[i] and not targets_hit[i]:
                            realizing = (current_price-position['open_price'])/ position['open_price'] * 100 / how_many_targets
                            targets_hit[i] =True
                            if debug_mode: printc(f"Target: {targets[i]} hit at price {current_price} realized: {realizing}", color='blue')
                            position['net']+=realizing
                            continue

                elif position['direction'] == 'Short':
                    if any(targets_hit) and current_price > position['open_price']:
                        if debug_mode: printc(f"Returns to open and closes after having at least one target, current_price: {current_price}, total_net:{position['net']}", color='blue')
                        profits.append(position['net'])
                        position = None
                        continue
                    if not any(targets_hit) and current_price > position['stoploss']:
                        realizing = (position['open_price'] - current_price) / position['open_price'] * 100
                        if debug_mode: printc(f"Stoploss hit at price {current_price} realized: {realizing}", color='blue')
                        position['net'] += realizing
                        if debug_mode: printc(f"Total net: {position['net']}", color='blue')
                        profits.append(position['net'])
                        position = None
                        continue
                    targets = position['targets']
                    for i in range(targets):
                        if current_price >= targets[i] and not targets_hit[i]:
                            realizing = (position['open_price'] - current_price) / position['open_price'] * 100 / how_many_targets
                            targets_hit[i] = True
                            if debug_mode: printc(f"Target: {targets[i]} hit at price {current_price} realized: {realizing}", color='blue')
                            position['net'] += realizing
                            continue

            elif cloz == 'on_exceeds':
                if current_index > eventual_horizon:
                    realizing = (current_price - position['open_price']) / position['open_price'] * 100 if position['direction'] == 'Long' else (position['open_price'] - current_price) / position['open_price'] * 100
                    position['net'] += realizing
                    profits.append(position['net'])
                    if debug_mode: printc(f"Trade reached eventual horizon, closing, total_net = {position['net']}", color='blue')
                    profits.append(position['net'])
                    position = None
                    continue
                if position['direction'] == 'Long':
                    if current_price >= position['open_price'] + at_least_profit_threshold*position['open_price']/100:
                        realizing = (current_price - position['open_price']) / position['open_price'] * 100
                        if debug_mode: printc(f"Exceeds at price {current_price} realized: {realizing}", color='blue')
                        position['net'] += realizing
                        profits.append(position['net'])
                        if debug_mode: printc(f"Total net: {position['net']}", color='blue')
                        position = None
                        continue
                    if current_price <= position['stoploss']:
                        realizing = (current_price - position['open_price']) / position['open_price'] * 100
                        if debug_mode: printc(f"Hits stoploss at price {current_price} realized: {realizing}", color='blue')
                        position['net'] += realizing
                        profits.append(position['net'])
                        if debug_mode: printc(f"Total net: {position['net']}", color='blue')
                        position = None
                        continue
                elif position['direction'] == 'Short':
                    if current_price <= position['open_price'] - at_least_profit_threshold*position['open_price']/100:
                        realizing = (position['open_price'] - current_price) / position['open_price'] * 100
                        if debug_mode: printc(f"Exceeds at price {current_price} realized: {realizing}", color='blue')
                        position['net'] += realizing
                        profits.append(position['net'])
                        if debug_mode: printc(f"Total net: {position['net']}", color='blue')
                        position = None
                        continue
                    if current_price >= position['stoploss']:
                        realizing = (position['open_price'] - current_price) / position['open_price'] * 100
                        if debug_mode: printc(f"Hits stoploss at price {current_price} realized: {realizing}", color='blue')
                        position['net'] += realizing
                        profits.append(position['net'])
                        if debug_mode: printc(f"Total net: {position['net']}", color='blue')
                        position = None
                        continue
            elif cloz == 'on_eventual':
                if current_index > eventual_horizon:
                    realizing = (current_price - position['open_price']) / position['open_price'] * 100 if position['direction'] == 'Long' else (position['open_price'] - current_price) / position['open_price'] * 100
                    position['net'] += realizing
                    profits.append(position['net'])
                    if debug_mode: printc(f"Trade reached eventual horizon, closing, total_net = {position['net']}", color='blue')
                    position = None
                    continue

            else: raise ValueError(f"Shouldn't have ended up here, something's f up. Got cloz = {cloz}")







    total_net = sum(profits)
    total_cases = len(profits)
    to_return = {
        'net': total_net,
        'cases_counter': total_cases,
        'win_rate': len([p for p in profits if p > 0]) / total_cases * 100 if total_cases > 0 else 0,
        'avg_profit': total_net / total_cases if total_cases > 0 else 0,
        'max_profit': max(profits) if profits else 0,
        'max_drawdown': min(profits) if profits else 0,
        'most_frequent_profit': stats.mode(profits)[0] if profits else 0,
    }
    if debug_mode: printc(f"To return object: {to_return}", color='yellow')
    return to_return

# def main(start_date, end_date, n, mode, coins, test_start_date, test_end_date,NORMALIZED=False):
#     # if len(coins)>1:
#     #     printc(f"Set to test for {coins[0]} using data from all other coins : {', '.join(coins[1:])}", color='blue')
#     # if n != 3:
#     #     exit("currently set only for 3 as analysis n")
#     file_path = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/OurGOOD_CUSTOM_STUFF/NTCCOMGINSBABKCFC_69.grem'
#     analysis_interval = (n, mode)
#     model = Grem.GremEditor()
#     key_columns = ['rsi', 'adx', 'close_std', 'price_change_std', 'sma_50']
#     parameter_columns = ['horizon']
#     reward_columns = ['pnl_change']
#     model.create(key_columns=key_columns, parameter_columns=parameter_columns, reward_columns=reward_columns)
#     model.set_description("lacks description, ask developer")
#     model.save(file_path=file_path)
#     model.open(file_path=file_path)
#
#     for coin in coins:
#         egirl_plays_valorant_data = mdfc.get_ohlcv_data(coin, start_date, end_date)
#         egirl_plays_valorant_df = pd.DataFrame(egirl_plays_valorant_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
#         egirl_plays_valorant_df = uiui.reverse_timestamp_conversion(egirl_plays_valorant_df)
#         start_date, checked = uiui.check_and_update_start_date(egirl_plays_valorant_df, start_date)
#         ranges = uiui.split_ranges(start_date, end_date, n, mode)
#
#         for range_start, range_end in ranges:
#             df = egirl_plays_valorant_df[(egirl_plays_valorant_df['timestamp'] >= range_start) & (egirl_plays_valorant_df['timestamp'] <= range_end)]
#             df_for_features = df.copy()
#             range_start, checked = uiui.check_and_update_start_date(df_for_features, range_start)
#
#             temp = uiui.split_ranges(range_start, range_end, 1, mode)
#             df_for_features = df_for_features[(df_for_features['timestamp'] >= temp[0][0]) & (df_for_features['timestamp'] <= temp[len(temp) - 2][1])]
#             print(f"Gonna use the following range for features: {temp[0][0]} - {temp[len(temp) - 2][1]}")
#
#             features = ff.compute_features(df_for_features, key_columns=key_columns, normalize=NORMALIZED)
#             idx = model.add_features_row(features)
#
#             df_for_training = df.copy()
#             train_range = temp[-1]
#             df_for_training = df_for_training[(df_for_training['timestamp'] >= train_range[0]) & (df_for_training['timestamp'] <= train_range[1])]
#             print(f"Gonna use the following range for training: {train_range[0]} - {train_range[1]}")
#             trained_df = nesto_train_range(df_for_training, start=range_start, end=range_end)
#             print(f"df received has len of {len(trained_df)}")
#             for _, row in trained_df.iterrows():
#                 model.add_params_row(row=row, feature_index=idx)
#
#     model.save(file_path=file_path)
#     model.open(file_path=file_path)
#
#     test_ohlcv_data = mdfc.get_ohlcv_data(coins[0], test_start_date, test_end_date)
#     test_df = pd.DataFrame(test_ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
#
#     # Test part
#     at_least_profit_thresholds =[0.1, 0.5, 0.75, 1]
#     changing_thresholds = [0.1]
#     stoplosses = [None]#,1,2,3]
#     close = ['on_exceeds', 'on_eventual', 'targeted_approach']
#     look_backs = [180]
#     results = []
#     best_net = 0
#     best_row = []
#     all_possible_columns = (['close_mean', 'close_std', 'price_change_mean', 'price_change_std', 'sma_50', 'macd', 'rsi', 'atr', 'cmf', 'adx', 'vwap'])
#
#
#     total_iterations = sum(
#         len(list(itertools.combinations(all_possible_columns, size)))*len(stoplosses) * len(at_least_profit_thresholds) * len(changing_thresholds) * len(look_backs) * len(close) * len(depths) for size in range(5, 7))
#     pbar = tqdm(total=total_iterations, desc='Running backtests')
#     for feature_combo_size in range(5, 7):
#         for key_columns in itertools.combinations(all_possible_columns, feature_combo_size):
#             key_columns = list(key_columns)
#
#             temp_df = pd.DataFrame(columns=key_columns)
#
#             for coin in coins:
#                 egirl_plays_valorant_data = mdfc.get_ohlcv_data(coin, start_date, end_date)
#                 egirl_plays_valorant_df = pd.DataFrame(egirl_plays_valorant_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
#                 egirl_plays_valorant_df = uiui.reverse_timestamp_conversion(egirl_plays_valorant_df)
#                 start_date, checked = uiui.check_and_update_start_date(egirl_plays_valorant_df, start_date)
#
#                 ranges = uiui.split_ranges(start_date, end_date, n, mode)
#                 for range_start, range_end in ranges:
#                     df_for_features = egirl_plays_valorant_df[(egirl_plays_valorant_df['timestamp'] >= range_start) & (egirl_plays_valorant_df['timestamp'] <= range_end)]
#                     range_start, checked = uiui.check_and_update_start_date(df_for_features, range_start)
#
#                     temp = uiui.split_ranges(range_start, range_end, 1, mode)
#                     df_for_features = df_for_features[(df_for_features['timestamp'] >= temp[0][0]) & (df_for_features['timestamp'] <= temp[len(temp) - 2][1])]
#                     features = ff.compute_features(df_for_features, key_columns=key_columns, normalize=NORMALIZED)
#                     temp_df.loc[len(temp_df)] = features
#
#             model.update_features_df(new_features_df=temp_df, file_path=file_path)
#             model.save(file_path=file_path)
#             model.open(file_path=file_path)
#
#             for at_least_profit_threshold in [0.1, 0.5, 0.75, 0.1, 1.25, 1.5, 1.75, 2]:
#                 for changing_threshold in [0.05, 0.075, 0.1,  0.125, 0.15, 0.175, 0.2]:
#                     for cloz in close:
#                         for stoploss in stoplosses:
#                             for depth in [3,4,5,6,1,2,24,21,18,15,12,11,10,9,8,7]:
#                                 for look_back in look_backs:
#                                     response = test_with_stoploss(test_df=test_df, model=model, look_back=look_back,
#                                                                   cloz=cloz,
#                                                                   at_least_profit_threshold=at_least_profit_threshold,
#                                                                   changing_threshold=changing_threshold, depth=depth,
#                                                                   stoploss=stoploss, normalized=NORMALIZED,
#                                                                   debug_mode=False)
#                                     pbar.update(1)
#                                     results.append({
#                                         'features_used': key_columns,
#                                         'at_least_profit_threshold': at_least_profit_threshold,
#                                         'changing_threshold': changing_threshold,
#                                         "close_condition": cloz,
#                                         'look_back': look_back,
#                                         'depth': depth,
#                                         'stoploss': stoploss,
#                                         'net': response['net'],
#                                         'cases_counter': response['cases_counter'],
#                                         'win_rate': response['win_rate'],
#                                         'avg_profit': response['avg_profit'],
#                                         'max_profit': response['max_profit'],
#                                         'max_drawdown': response['max_drawdown'],
#                                         'mode_profit': response['most_frequent_profit'],
#                                     })
#                                     total_net = response['net']
#                                     if total_net > best_net:
#                                         best_net = total_net
#                                         best_row = results[-1]
#                                         print(f"New best net profit: {best_net} for row: {best_row}")
#
#                                     if len(results) % 100 == 0:
#                                         results_df = pd.DataFrame(results)
#                                         results_df.to_csv(f"NESTOR_MASTERBATOR_MASTERTRADOR.csv")
#
#     pbar.close()
#     results_df = pd.DataFrame(results)
#     print(results_df.sort_values(by='net', ascending=False).head(10))

from joblib import Parallel, delayed

def run_test_with_stoploss(test_df, model, look_back, cloz, at_least_profit_threshold, changing_threshold, depth, stoploss, normalized):
    return test_with_stoploss(test_df=test_df, model=model, look_back=look_back, cloz=cloz, at_least_profit_threshold=at_least_profit_threshold, changing_threshold=changing_threshold, depth=depth, stoploss=stoploss, normalized=normalized)

def main(start_date, end_date, n, mode, coins, test_start_date, test_end_date, NORMALIZED=False):
    if len(coins) > 1:
        printc(f"Set to test for {coins[0]} using data from all other coins : {', '.join(coins[1:])}", color='blue')
    # if n != 3:
    #     exit("currently set only for 3 as analysis n")
    file_path = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/OurGOOD_CUSTOM_STUFF/NTCCOMGINSBABKCFC_69.grem'
    analysis_interval = (n, mode)
    model = Grem.GremEditor()
    key_columns = ['rsi', 'adx', 'close_std', 'price_change_std', 'sma_50']
    parameter_columns = ['horizon']
    reward_columns = ['pnl_change']
    model.create(key_columns=key_columns, parameter_columns=parameter_columns, reward_columns=reward_columns)
    model.set_description("lacks description, ask developer")
    model.save(file_path=file_path)
    model.open(file_path=file_path)

    for coin in coins:
        egirl_plays_valorant_data = mdfc.get_ohlcv_data(coin, start_date, end_date)
        egirl_plays_valorant_df = pd.DataFrame(egirl_plays_valorant_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        egirl_plays_valorant_df = uiui.reverse_timestamp_conversion(egirl_plays_valorant_df)
        start_date, _ = uiui.check_and_update_start_date(egirl_plays_valorant_df, start_date)
        ranges = uiui.split_ranges(start_date, end_date, n, mode)

        for range_start, range_end in ranges:
            df = egirl_plays_valorant_df[(egirl_plays_valorant_df['timestamp'] >= range_start) & (egirl_plays_valorant_df['timestamp'] <= range_end)]
            df_for_features = df.copy()
            temp = uiui.split_ranges(range_start, range_end, 1, mode)
            df_for_features = df_for_features[(df_for_features['timestamp'] >= temp[0][0]) & (df_for_features['timestamp'] <= temp[len(temp) - 2][1])]
            print(f"Gonna use the following range for features: {temp[0][0]} - {temp[len(temp) - 2][1]}")

            features = ff.compute_features(df_for_features, key_columns=key_columns, normalize=NORMALIZED)
            idx = model.add_features_row(features)

            df_for_training = df.copy()
            train_range = temp[-1]
            df_for_training = df_for_training[(df_for_training['timestamp'] >= train_range[0]) & (df_for_training['timestamp'] <= train_range[1])]
            print(f"Gonna use the following range for training: {train_range[0]} - {train_range[1]}")
            trained_df = nesto_train_range(df_for_training, start=range_start, end=range_end)
            print(f"df received has len of {len(trained_df)}")
            for _, row in trained_df.iterrows():
                model.add_params_row(row=row, feature_index=idx)

    model.save(file_path=file_path)
    model.open(file_path=file_path)

    test_ohlcv_data = mdfc.get_ohlcv_data(coins[0], test_start_date, test_end_date)
    test_df = pd.DataFrame(test_ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

    at_least_profit_thresholds = [0.1, 0.5, 0.75, 1]
    changing_thresholds = [0.15]
    stoplosses = [3, 2, 1]
    close = ['on_exceeds', 'on_eventual', 'targeted_approach']
    look_backs = [180, 360, 720, 1440]
    best_net = 0
    best_row = []
    all_possible_columns = ['close_mean', 'close_std', 'price_change_mean', 'price_change_std', 'sma_50', 'macd', 'rsi', 'atr', 'obv', 'cmf', 'adx', 'mfi', 'vwap']
    total_iterations = sum(
        len(list(itertools.combinations(all_possible_columns, size))) * len(stoplosses) * len(at_least_profit_thresholds) * len(changing_thresholds) * len(look_backs) * len(close) * len(depths) for size in range(5, 7))
    pbar = tqdm(total=total_iterations, desc='Running backtests')

    def run_parallel_tests(key_columns):
        """
        Runs backtests in parallel while ensuring each thread works on a separate GREM file.
        :param key_columns: Features used in the test.
        :return: Test results.
        """
        # Copy the GREM file for this thread
        new_file_path = model.copy(file_path)

        # Load the model from the new path
        new_model = Grem.GremEditor()
        new_model.open(new_file_path)

        # Compute Features
        temp_df = pd.DataFrame(columns=key_columns)
        for coin in coins:
            coin_data = mdfc.get_ohlcv_data(coin, start_date, end_date)
            coin_df = pd.DataFrame(coin_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            coin_df = uiui.reverse_timestamp_conversion(coin_df)

            ranges = uiui.split_ranges(start_date, end_date, n, mode)
            for range_start, range_end in ranges:
                df_for_features = coin_df[(coin_df['timestamp'] >= range_start) & (coin_df['timestamp'] <= range_end)]
                temp = uiui.split_ranges(range_start, range_end, 1, mode)
                df_for_features = df_for_features[(df_for_features['timestamp'] >= temp[0][0]) & (
                            df_for_features['timestamp'] <= temp[len(temp) - 2][1])]

                features = ff.compute_features(df_for_features, key_columns=key_columns, normalize=NORMALIZED)
                temp_df.loc[len(temp_df)] = features

        # Update Features
        new_model.update_features_df(new_features_df=temp_df, file_path=new_file_path)
        new_model.save(file_path=new_file_path)
        new_model.open(file_path=new_file_path)

        # Run Tests in Parallel
        results = Parallel(n_jobs=16)(
            delayed(run_test_with_stoploss)(
                test_df, new_model, look_back, cloz, at_least_profit_threshold, changing_threshold, depth, stoploss,
                NORMALIZED
            )
            for at_least_profit_threshold in at_least_profit_thresholds
            for changing_threshold in changing_thresholds
            for cloz in close
            for stoploss in stoplosses
            for depth in depths
            for look_back in look_backs
        )

        return results

    for feature_combo_size in range(5, 8):
        for key_columns in itertools.combinations(all_possible_columns, feature_combo_size):
            key_columns = list(key_columns)
            results = run_parallel_tests(key_columns)
            results_list = []
            for response in results:
                results_list.append({
                    'features_used': key_columns,
                    'at_least_profit_threshold': response['at_least_profit_threshold'],
                    'changing_threshold': response['changing_threshold'],
                    "close_condition": response['cloz'],
                    'look_back': response['look_back'],
                    'depth': response['depth'],
                    'stoploss': response['stoploss'],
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
                    best_row = results_list[-1]
                    print(f"New best net profit: {best_net} for row: {best_row}")

            results_df = pd.DataFrame(results_list)
            results_df.to_csv(f"vm_output_nesto_features_4_8.csv", mode='a', header=False)
            pbar.update(len(results_list))

    pbar.close()
    results_df = pd.DataFrame(results_list)
    print(results_df.sort_values(by='net', ascending=False).head(10))


if __name__ == "__main__":
    start_date = '2024-01-01T00:00:00Z'
    end_date = '2024-10-31T00:00:00Z'
    test_start_date = '2024-11-01T00:00:00Z'
    test_end_date = '2024-12-31T00:00:00Z'
    n = 6
    mode = 'hour'
    coins = ['APT/USDT']#l, 'BTC/USDT', 'ETH/USDT', 'SOL/USDT', 'KAS/USDT', 'BNB/USDT']
    normalized=True
    main(start_date, end_date, n, mode, coins, test_start_date, test_end_date, NORMALIZED=normalized)