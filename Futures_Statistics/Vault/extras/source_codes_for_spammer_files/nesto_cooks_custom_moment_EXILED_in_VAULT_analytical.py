code = """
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
warnings.filterwarnings('ignore', message='invalid value encountered in subtract')
# Configure pandas to display all columns
pd.set_option('display.max_columns', None)
depths = [1,2,3,4,5,6,7,8,9,10,11,12,15,18,21,24]
levels = [60*1, 60*2, 60*3, 60*4, 60*5, 60*6, 60*7, 60*8, 60*9, 60*10, 60*12, 60*15, 60*18, 60*21, 60*24]

def nesto_train_range(df, start='Not Provided', end='Not provided', do_parallel=False):
    results = []
    print(f'Training for range: {start} - {end}')
    open_price = df["close"].iloc[0]
    levels = [60 * 1, 60 * 2, 60 * 3, 60 * 4, 60 * 5, 60 * 6, 60 * 7, 60 * 8, 60 * 9, 60 * 10, 60 * 12, 60 * 15,
              60 * 18, 60 * 21, 60 * 24]
    for level in levels:
        if level < len(df):
            pnl = (df["close"].iloc[level] - open_price)/open_price * 100
            results.append({'horizon': level, 'pnl_change': pnl})
    return pd.DataFrame(results)

def make_prediction(model: Grem.GremEditor, current_features, depth, method='kdtree'):
    if isinstance(current_features, pd.Series):
        expected_columns = set(model.features_df.columns) - {'unique_id'}
        if not set(current_features.index) == expected_columns:
            raise ValueError('current_features is a Series but does not match feature columns.')
    elif isinstance(current_features, pd.DataFrame):
        current_features["unique_id"] = -1
    else:
        try:
            expected_columns = set(model.features_df.columns) - {'unique_id'}
            current_features = pd.Series({col: current_features[col] for col in expected_columns})
            current_features["unique_id"] = -1
        except KeyError:
            error_string = f'current_features is not a DataFrame row and conversion failed.Features parsed were : {current_features}'
            raise ValueError(error_string)
    try:
        if method == 'lambda':
            similar_row = model.find_similar_features_by_lambda(current_features)
        elif method == 'column':
            print(type(current_features))
            print(current_features)
            similar_row = model.find_similar_features_with_column(current_features)
        elif method == 'kdtree':
            similar_row = model.find_similar_features_with_kdtree(current_features)
        else:
            print(f"{method}: Unsupported method. Choose from 'lambda', 'column', or 'kdtree'. Manually switching to kdtree.")
            similar_row = model.find_similar_features_with_kdtree(current_features)
    except Exception as e:
        raise ValueError(f'Error finding similar features: {e}. features df len = {len(model.features_df)}')
    if similar_row is None:
        # print('Error found at make_prediction')
        return None, 0
    feature_index = similar_row["unique_id"]
    param_rows = model.params_df[model.params_df["feature_index"] == feature_index]
    # print(f'Matched with feature index {feature_index}, row = {similar_row}')
    # Return PnLs for all horizons up to the specified depth
    param_rows = param_rows[param_rows["horizon"] <= (60 * depth)]
    pnls = param_rows["pnl_change"].tolist()
    horizons = param_rows["horizon"].tolist()
    return pnls, horizons,

def evaluate_trade(pnls, expected_profit_threshold, changing_threshold):
    if len(pnls) < 0:
        return None

    is_increasing = all(pnls[i] <= pnls[i + 1] + changing_threshold for i in range(len(pnls)-1)) and pnls[-1] > 0
    is_decreasing = all(pnls[i] >= pnls[i + 1] - changing_threshold for i in range(len(pnls)-1)) and pnls[-1] < 0
    expected_profit = pnls[-1]

    if expected_profit < expected_profit_threshold:
        return None  # Do not open a trade

    if is_increasing:
        return 'Long'
    elif is_decreasing:
        return 'Short'
    else:
        return None

def test_stoploss_support(test_df, model, look_back, cloz, at_least_profit_threshold, changing_threshold, depth, stoploss=None, normalized=False, debug_mode=False):
    if debug_mode : print(f"Received test_df with len of {len(test_df)}")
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
            eventual_price = test_df["close"].iloc[current_index + max_horizon]
            if trade_decision is not None:
                new_row = {}
                open_price = test_df["close"].iloc[current_index]
                new_row["open_price"] = open_price
                new_row["dir"] = trade_decision
                if trade_decision == 'Long':
                    new_row["stoploss"] = open_price - (expected_profit / stoploss) / 100 * open_price if stoploss is not None else None
                else:
                    new_row["stoploss"] = open_price + (expected_profit / stoploss) / 100 * open_price if stoploss is not None else None
                if cloz == 'targeted_approach':
                    if trade_decision == 'Long':

                        trade_net = 0

                        temp = expected_profit / 4
                        targets = [temp, temp * 2, temp * 3, temp * 4]
                        new_row["targets"] = targets

                        highest_reached_in_trade_duration = max(test_df["high"].iloc[current_index:current_index + max_horizon])
                        lowest_reached_in_trade_duration = min(test_df["low"].iloc[current_index:current_index + max_horizon])
                        if stoploss is not None:
                            if lowest_reached_in_trade_duration < new_row["stoploss"]:
                                trade_net = (new_row["stoploss"] - open_price) / open_price * 100
                                profits.append(trade_net)
                                new_row["close_on_eventual"] = 'No'
                                new_row["final_profit"] = trade_net
                                new_row["how_many_targets_hit"]=0
                                analytics.append(new_row)
                                current_index += max_horizon  # Move to the end of the trade
                                continue
                        counter =0
                        for target in targets:
                            if (highest_reached_in_trade_duration - open_price) / open_price * 100 >= target:
                                trade_net += target * 0.25
                                counter+=1

                        new_row["highest/lowest"] = highest_reached_in_trade_duration
                        new_row["how_many_targets_hit"] = counter
                        new_row["close_on_eventual"] = 'No'
                        if trade_net == 0:
                            trade_net = (eventual_price - open_price) / open_price * 100
                            new_row["close_on_eventual"] = 'Yes'

                        profits.append(trade_net)
                        new_row["final_profit"] = trade_net
                        analytics.append(new_row)
                        current_index += max_horizon  # Move to the end of the trade
                        continue

                    elif trade_decision == 'Short':
                        trade_net = 0
                        temp = expected_profit / 4
                        targets = [temp, temp * 2, temp * 3, temp * 4]
                        new_row["targets"] = targets
                        lowest_reached_in_trade_duration = min(test_df["low"].iloc[current_index:current_index + max_horizon])
                        highest_reached_in_trade_duration = max(test_df["low"].iloc[current_index:current_index + max_horizon])
                        if stoploss is not None:
                            if highest_reached_in_trade_duration > new_row["stoploss"]:
                                trade_net = (open_price - new_row["stoploss"]) / open_price * 100
                                profits.append(trade_net)
                                new_row["close_on_eventual"] = 'No'
                                new_row["final_profit"] = trade_net
                                new_row["how_many_targets_hit"] = 0
                                analytics.append(new_row)
                                current_index += max_horizon  # Move to the end of the trade
                                continue

                        new_row["highest/lowest"] = lowest_reached_in_trade_duration
                        counter = 0
                        for target in targets:
                            if (lowest_reached_in_trade_duration - open_price) / open_price * 100 <= target:
                                trade_net += abs(target * 0.25)
                                counter+=1
                        new_row["how_many_targets_hit"] = counter
                        new_row["close_on_eventual"] = 'No'
                        if trade_net == 0:
                            trade_net = (open_price - eventual_price) / open_price * 100
                            new_row["close_on_eventual"] = 'Yes'
                        profits.append(trade_net)
                        new_row["final_profit"] = trade_net
                        analytics.append(new_row)
                        current_index += max_horizon  # Move to the end of the trade
                        continue

                else:
                    if trade_decision == 'Long':
                        if cloz == 'on_exceeds':
                            lowest_reached_in_trade_duration = min(test_df["low"].iloc[current_index:current_index + max_horizon])
                            if stoploss is not None:
                                if lowest_reached_in_trade_duration < new_row["stoploss"]:
                                    trade_net = (new_row["stoploss"] - open_price) / open_price * 100
                                    profits.append(trade_net)
                                    new_row["close_on_eventual"] = 'No'
                                    new_row["final_profit"] = trade_net
                                    new_row["how_many_targets_hit"] = 0
                                    analytics.append(new_row)
                                    current_index += max_horizon  # Move to the end of the trade
                                    continue


                            highest_reached_in_trade_duration = max(
                                test_df["high"].iloc[current_index:current_index + max_horizon])
                            highest_reached_in_trade_duration = (
                                highest_reached_in_trade_duration - open_price) / open_price * 100
                            new_row["highest/lowest"] = highest_reached_in_trade_duration
                            if highest_reached_in_trade_duration >= at_least_profit_threshold:
                                profits.append(at_least_profit_threshold)
                                new_row["close_on_eventual"] = 'No'
                            else:
                                profits.append((eventual_price - open_price) / open_price * 100)
                                new_row["close_on_eventual"] = 'Yes'
                            new_row["final_profit"] = profits[-1]
                            analytics.append(new_row)
                            current_index += max_horizon  # Move to the end of the trade
                            continue
                        else:
                            profits.append((eventual_price - open_price) / open_price * 100)
                            new_row["close_on_eventual"] = 'Yes'
                            new_row["final_profit"] = profits[-1]
                            analytics.append(new_row)
                            current_index += max_horizon  # Move to the end of the trade
                            continue

                    elif trade_decision == 'Short':
                        if cloz == 'on_exceeds':
                            highest_reached_in_trade_duration = max(test_df["low"].iloc[current_index:current_index + max_horizon])
                            if stoploss is not None:
                                if highest_reached_in_trade_duration > new_row["stoploss"]:
                                    trade_net = (open_price - new_row["stoploss"]) / open_price * 100
                                    profits.append(trade_net)
                                    new_row["close_on_eventual"] = 'No'
                                    new_row["final_profit"] = trade_net
                                    new_row["how_many_targets_hit"] = 0
                                    analytics.append(new_row)
                                    current_index += max_horizon  # Move to the end of the trade
                                    continue

                            lowest_reached_in_trade_duration = min(
                                test_df["low"].iloc[current_index:current_index + max_horizon])
                            lowest_reached_in_trade_duration = (open_price - lowest_reached_in_trade_duration) / open_price * 100
                            new_row["highest/lowest"] = lowest_reached_in_trade_duration
                            if lowest_reached_in_trade_duration >= at_least_profit_threshold:
                                profits.append(at_least_profit_threshold)
                                new_row["close_on_eventual"] = 'No'
                            else:
                                profits.append((open_price - eventual_price) / open_price * 100)
                                new_row["close_on_eventual"] = 'Yes'
                            current_index += max_horizon
                            new_row["final_profit"] = profits[-1]
                            analytics.append(new_row)
                            continue
                        else:
                            profits.append((open_price - eventual_price) / open_price * 100)
                            new_row["close_on_eventual"] = 'Yes'
                            new_row["final_profit"] = profits[-1]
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
    if debug_mode: print(f'{analytics}')
    if debug_mode: print(f"To return object: {to_return}")
    return to_return

def test(test_df, model, look_back, cloz, at_least_profit_threshold, changing_threshold, depth, normalized=False, debug_mode=False):
    if debug_mode : print(f'Received test_df with len of {len(test_df)}')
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
            eventual_price = test_df["close"].iloc[current_index + max_horizon]
            if trade_decision is not None:
                new_row = {}
                open_price = test_df["close"].iloc[current_index]
                new_row["open_price"] = open_price
                new_row["dir"] = trade_decision
                if cloz == 'targeted_approach':
                    if trade_decision == 'Long':

                        trade_net = 0

                        temp = expected_profit / 4
                        targets = [temp, temp * 2, temp * 3, temp * 4]
                        new_row["targets"] = targets

                        highest_reached_in_trade_duration = max(test_df["high"].iloc[current_index:current_index + max_horizon])
                        counter =0
                        for target in targets:
                            if (highest_reached_in_trade_duration - open_price) / open_price * 100 >= target:
                                trade_net += target * 0.25
                                counter+=1
                        new_row["highest/lowest"] = highest_reached_in_trade_duration
                        new_row["how_many_targets_hit"] = counter
                        new_row["close_on_eventual"] = 'No'
                        if trade_net == 0:
                            trade_net = (eventual_price - open_price) / open_price * 100
                            new_row["close_on_eventual"] = 'Yes'

                        profits.append(trade_net)
                        new_row["final_profit"] = trade_net
                        analytics.append(new_row)
                        current_index += max_horizon  # Move to the end of the trade
                        continue

                    elif trade_decision == 'Short':
                        trade_net = 0
                        temp = expected_profit / 4
                        targets = [temp, temp * 2, temp * 3, temp * 4]
                        new_row["targets"] = targets
                        lowest_reached_in_trade_duration = min(test_df["low"].iloc[current_index:current_index + max_horizon])
                        new_row["highest/lowest"] = lowest_reached_in_trade_duration
                        counter = 0
                        for target in targets:
                            if (lowest_reached_in_trade_duration - open_price) / open_price * 100 <= target:
                                trade_net += abs(target * 0.25)
                                counter+=1
                        new_row["how_many_targets_hit"] = counter
                        new_row["close_on_eventual"] = 'No'
                        if trade_net == 0:
                            trade_net = (open_price - eventual_price) / open_price * 100
                            new_row["close_on_eventual"] = 'Yes'
                        profits.append(trade_net)
                        new_row["final_profit"] = trade_net
                        analytics.append(new_row)
                        current_index += max_horizon  # Move to the end of the trade
                        continue

                else:
                    if trade_decision == 'Long':
                        if cloz == 'on_exceeds':
                            highest_reached_in_trade_duration = max(
                                test_df["high"].iloc[current_index:current_index + max_horizon])
                            highest_reached_in_trade_duration = (
                                highest_reached_in_trade_duration - open_price) / open_price * 100
                            new_row["highest/lowest"] = highest_reached_in_trade_duration
                            if highest_reached_in_trade_duration >= at_least_profit_threshold:
                                profits.append(at_least_profit_threshold)
                                new_row["close_on_eventual"] = 'No'
                            else:
                                profits.append((eventual_price - open_price) / open_price * 100)
                                new_row["close_on_eventual"] = 'Yes'
                            new_row["final_profit"] = profits[-1]
                            analytics.append(new_row)
                            current_index += max_horizon  # Move to the end of the trade
                            continue
                        else:
                            profits.append((eventual_price - open_price) / open_price * 100)
                            new_row["close_on_eventual"] = 'Yes'
                            new_row["final_profit"] = profits[-1]
                            analytics.append(new_row)
                            current_index += max_horizon  # Move to the end of the trade
                            continue

                    elif trade_decision == 'Short':
                        if cloz == 'on_exceeds':
                            lowest_reached_in_trade_duration = min(
                                test_df["low"].iloc[current_index:current_index + max_horizon])
                            lowest_reached_in_trade_duration = (open_price - lowest_reached_in_trade_duration) / open_price * 100
                            new_row["highest/lowest"] = lowest_reached_in_trade_duration
                            if lowest_reached_in_trade_duration >= at_least_profit_threshold:
                                profits.append(at_least_profit_threshold)
                                new_row["close_on_eventual"] = 'No'
                            else:
                                profits.append((open_price - eventual_price) / open_price * 100)
                                new_row["close_on_eventual"] = 'Yes'
                            current_index += max_horizon
                            new_row["final_profit"] = profits[-1]
                            analytics.append(new_row)
                            continue
                        else:
                            profits.append((open_price - eventual_price) / open_price * 100)
                            new_row["close_on_eventual"] = 'Yes'
                            new_row["final_profit"] = profits[-1]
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
    if debug_mode: print(f'{analytics}')
    if debug_mode: print(f'To return object: {to_return}')
    return to_return
def test_with_stoploss(test_df, model, look_back, cloz, at_least_profit_threshold, changing_threshold, depth, stoploss: int = None, normalized=False, debug_mode=False, how_many_targets=4):
    if debug_mode : print(f'Received test_df with len of {len(test_df)}')
    if stoploss is None: return test(test_df, model, look_back, cloz, at_least_profit_threshold, changing_threshold, depth, normalized, debug_mode)
    total_trades = []
    position =None
    profits = list()
    targets_hit =[False] * how_many_targets
    for current_index in range(look_back, len(test_df)):
        current_price = test_df["close"].iloc[current_index]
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
                        if expected_profit < 0 : raise ValueError(f'Expected profit is negative: {expected_profit} while trade_Eval signaled Long')
                        position = {'direction': 'Long', 'open_price': test_df["close"].iloc[current_index], 'net':0, 'close_condition':cloz}
                        sl = -expected_profit / stoploss
                        position["stoploss"] = sl * position["open_price"] / 100 + position["open_price"]
                        if cloz == 'targeted_approach':
                            targets_hit = [False] * how_many_targets
                            targets = [at_least_profit_threshold / how_many_targets * i for i in range(1, how_many_targets + 1)]
                            position["targets"] = [target*position["open_price"]/100 + position["open_price"] for target in targets]
                        if debug_mode: print(f'---------Trade info : {position}')
                        continue

                    elif direction == 'Short':
                        if expected_profit > 0: raise ValueError(f'Expected profit is positive: {expected_profit} while trade_Eval signaled Short')
                        position = {'direction': 'Short', 'open_price': test_df["close"].iloc[current_index], 'net':0, 'close_condition':cloz}
                        sl = -expected_profit / stoploss
                        position["stoploss"] = position["open_price"] + sl * position["open_price"] / 100
                        if cloz == 'targeted_approach':
                            targets_hit = [False] * how_many_targets
                            targets = [at_least_profit_threshold / how_many_targets * i for i in range(1, how_many_targets + 1)]
                            position["targets"] = [position["open_price"] + target*position["open_price"]/100 for target in targets]
                        if debug_mode: print(f'---------Trade info : {position}')
                        continue
                    else: raise ValueError(f'unhandled direction: {direction}. I dont know how the f this occurred!')
                else:
                    position = None
                    continue
            else:
                continue

        else:
            if cloz == 'targeted_approach':
                if current_index > eventual_horizon:
                    if debug_mode: print(f'Trade reached eventual horizon, closing, total_net = {position["net"]} (extra profit on close not registered for targeted approach, but will be positive:))')
                    profits.append(position["net"])
                    position = None
                    continue
                if position["direction"] == 'Long':
                    if any(targets_hit) and current_price < position["open_price"]:
                        if debug_mode: print(f'Returns to open and closes after having at least one target, current_price: {current_price}, total_net:{position["net"]}')
                        profits.append(position["net"])
                        position = None
                        continue
                    if not any(targets_hit) and current_price < position["stoploss"]:
                        realizing = (current_price - position["open_price"]) / position["open_price"] * 100
                        if debug_mode: print(f'Stoploss hit at price {current_price} realized: {realizing}')
                        position["net"] += realizing
                        if debug_mode: print(f'Total net: {position["net"]}')
                        profits.append(position["net"])
                        position=None
                        continue
                    targets = position["targets"]
                    for i in range(len(targets)):
                        if current_price >= targets[i] and not targets_hit[i]:
                            realizing = (current_price-position["open_price"])/ position["open_price"] * 100 / how_many_targets
                            targets_hit[i] =True
                            if debug_mode: print(f'Target: {targets[i]} hit at price {current_price} realized: {realizing}')
                            position["net"]+=realizing
                            continue

                elif position["direction"] == 'Short':
                    if any(targets_hit) and current_price > position["open_price"]:
                        if debug_mode: print(f'Returns to open and closes after having at least one target, current_price: {current_price}, total_net:{position["net"]}')
                        profits.append(position["net"])
                        position = None
                        continue
                    if not any(targets_hit) and current_price > position["stoploss"]:
                        realizing = (position["open_price"] - current_price) / position["open_price"] * 100
                        if debug_mode: print(f'Stoploss hit at price {current_price} realized: {realizing}')
                        position["net"] += realizing
                        if debug_mode: print(f'Total net: {position["net"]}')
                        profits.append(position["net"])
                        position = None
                        continue
                    targets = position["targets"]
                    for i in range(targets):
                        if current_price >= targets[i] and not targets_hit[i]:
                            realizing = (position["open_price"] - current_price) / position["open_price"] * 100 / how_many_targets
                            targets_hit[i] = True
                            if debug_mode: print(f'Target: {targets[i]} hit at price {current_price} realized: {realizing}')
                            position["net"] += realizing
                            continue

            elif cloz == 'on_exceeds':
                if current_index > eventual_horizon:
                    realizing = (current_price - position["open_price"]) / position["open_price"] * 100 if position["direction"] == 'Long' else (position["open_price"] - current_price) / position["open_price"] * 100
                    position["net"] += realizing
                    profits.append(position["net"])
                    if debug_mode: print(f'Trade reached eventual horizon, closing, total_net = {position["net"]}')
                    profits.append(position["net"])
                    position = None
                    continue
                if position["direction"] == 'Long':
                    if current_price >= position["open_price"] + at_least_profit_threshold*position["open_price"]/100:
                        realizing = (current_price - position["open_price"]) / position["open_price"] * 100
                        if debug_mode: print(f'Exceeds at price {current_price} realized: {realizing}')
                        position["net"] += realizing
                        profits.append(position["net"])
                        if debug_mode: print(f'Total net: {position["net"]}')
                        position = None
                        continue
                    if current_price <= position["stoploss"]:
                        realizing = (current_price - position["open_price"]) / position["open_price"] * 100
                        if debug_mode: print(f'Hits stoploss at price {current_price} realized: {realizing}')
                        position["net"] += realizing
                        profits.append(position["net"])
                        if debug_mode: print(f'Total net: {position["net"]}')
                        position = None
                        continue
                elif position["direction"] == 'Short':
                    if current_price <= position["open_price"] - at_least_profit_threshold*position["open_price"]/100:
                        realizing = (position["open_price"] - current_price) / position["open_price"] * 100
                        if debug_mode: print(f'Exceeds at price {current_price} realized: {realizing}')
                        position["net"] += realizing
                        profits.append(position["net"])
                        if debug_mode: print(f'Total net: {position["net"]}')
                        position = None
                        continue
                    if current_price >= position["stoploss"]:
                        realizing = (position["open_price"] - current_price) / position["open_price"] * 100
                        if debug_mode: print(f'Hits stoploss at price {current_price} realized: {realizing}')
                        position["net"] += realizing
                        profits.append(position["net"])
                        if debug_mode: print(f'Total net: {position["net"]}')
                        position = None
                        continue
            elif cloz == 'on_eventual':
                if current_index > eventual_horizon:
                    realizing = (current_price - position["open_price"]) / position["open_price"] * 100 if position["direction"] == 'Long' else (position["open_price"] - current_price) / position["open_price"] * 100
                    position["net"] += realizing
                    profits.append(position["net"])
                    if debug_mode: print(f'Trade reached eventual horizon, closing, total_net = {position["net"]}')
                    position = None
                    continue

            else: raise ValueError(f'Shouldnt have ended up here, somethings f up. Got cloz = {cloz}')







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
    if debug_mode: print(f'To return object: {to_return}')
    return to_return

def main(start_date, end_date, n, mode, coins, test_start_date, test_end_date,NORMALIZED=False, columns_list=None, name='default'):
    if columns_list is None: exit('empty column list')
    if len(coins)>1:
        print(f'Set to test for {coins[0]} using data from all other coins : {', '.join(coins[1:])}')
    
    file_path = f'{name}.grem'
    analysis_interval = (n, mode)
    model = Grem.GremEditor()
    key_columns = ['rsi', 'adx', 'close_std', 'price_change_std', 'sma_50']
    parameter_columns = ["horizon"]
    reward_columns = ["pnl_change"]
    model.create(key_columns=key_columns, parameter_columns=parameter_columns, reward_columns=reward_columns)
    model.set_description('lacks description, ask developer')
    model.save(file_path=file_path)
    model.open(file_path=file_path)

    for coin in coins:
        egirl_plays_valorant_data = mdfc.get_ohlcv_data(coin, start_date, end_date)
        egirl_plays_valorant_df = pd.DataFrame(egirl_plays_valorant_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        egirl_plays_valorant_df = uiui.reverse_timestamp_conversion(egirl_plays_valorant_df)
        start_date, changed = uiui.check_and_update_start_date(egirl_plays_valorant_df, start_date)
        ranges = uiui.split_ranges(start_date, end_date, n, mode)

        for range_start, range_end in ranges:
            df = egirl_plays_valorant_df[(egirl_plays_valorant_df["timestamp"] >= range_start) & (egirl_plays_valorant_df["timestamp"] <= range_end)]
            df_for_features = df.copy()
            temp = uiui.split_ranges(range_start, range_end, 1, mode)
            df_for_features = df_for_features[(df_for_features["timestamp"] >= temp[0][0]) & (df_for_features["timestamp"] <= temp[len(temp) - 2][1])]
            print(f'Gonna use the following range for features: {temp[0][0]} - {temp[len(temp) - 2][1]}')

            features = ff.compute_features(df_for_features, key_columns=key_columns, normalize=NORMALIZED)
            idx = model.add_features_row(features)

            df_for_training = df.copy()
            train_range = temp[-1]
            df_for_training = df_for_training[(df_for_training["timestamp"] >= train_range[0]) & (df_for_training["timestamp"] <= train_range[1])]
            print(f'Gonna use the following range for training: {train_range[0]} - {train_range[1]}')
            trained_df = nesto_train_range(df_for_training, start=range_start, end=range_end)
            print(f'df received has len of {len(trained_df)}')
            for _, row in trained_df.iterrows():
                model.add_params_row(row=row, feature_index=idx)

    model.save(file_path=file_path)
    model.open(file_path=file_path)

    test_ohlcv_data = mdfc.get_ohlcv_data(coins[0], test_start_date, test_end_date)
    test_df = pd.DataFrame(test_ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

    # Test part
    at_least_profit_thresholds =[0.1, 0.5, 0.75, 1]
    changing_thresholds = [0.125]
    stoplosses = [None,1,2,3]
    close = ['on_exceeds', 'on_eventual', 'targeted_approach']
    look_backs = [180]
    results = []
    best_net = 0
    best_row = []
    depths_to_check = [1,3,5,7,10,12]


    total_iterations = len(columns_list) *len(stoplosses) * len(at_least_profit_thresholds) * len(changing_thresholds) * len(look_backs) * len(close) * len(depths_to_check) 
    pbar = tqdm(total=total_iterations, desc='Running backtests')

    for key_columns in columns_list:

        temp_df = pd.DataFrame(columns=key_columns)

        for coin in coins:
            egirl_plays_valorant_data = mdfc.get_ohlcv_data(coin, start_date, end_date)
            egirl_plays_valorant_df = pd.DataFrame(egirl_plays_valorant_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            egirl_plays_valorant_df = uiui.reverse_timestamp_conversion(egirl_plays_valorant_df)
            start_date, changed = uiui.check_and_update_start_date(egirl_plays_valorant_df, start_date)
            ranges = uiui.split_ranges(start_date, end_date, n, mode)
            for range_start, range_end in ranges:
                df_for_features = egirl_plays_valorant_df[(egirl_plays_valorant_df["timestamp"] >= range_start) & (egirl_plays_valorant_df["timestamp"] <= range_end)]
                temp = uiui.split_ranges(range_start, range_end, 1, mode)
                df_for_features = df_for_features[(df_for_features["timestamp"] >= temp[0][0]) & (df_for_features["timestamp"] <= temp[len(temp) - 2][1])]
                features = ff.compute_features(df_for_features, key_columns=key_columns, normalize=NORMALIZED)
                temp_df.loc[len(temp_df)] = features

        model.update_features_df(new_features_df=temp_df, file_path=file_path)
        model.save(file_path=file_path)
        model.open(file_path=file_path)

        for at_least_profit_threshold in at_least_profit_thresholds:
            for changing_threshold in changing_thresholds:
                for cloz in close:
                    for stoploss in stoplosses:
                        for depth in depths_to_check:
                            for look_back in look_backs:
                                response = test_stoploss_support(test_df=test_df, model=model, look_back=look_back,
                                                              cloz=cloz,
                                                              at_least_profit_threshold=at_least_profit_threshold,
                                                              changing_threshold=changing_threshold, depth=depth,
                                                              stoploss=stoploss, normalized=NORMALIZED,
                                                              debug_mode=False)
                                pbar.update(1)
                                results.append({
                                    'features_used': key_columns,
                                    'at_least_profit_threshold': at_least_profit_threshold,
                                    'changing_threshold': changing_threshold,
                                    'close_condition': cloz,
                                    'look_back': look_back,
                                    'depth': depth,
                                    'stoploss': stoploss,
                                    'net': response["net"],
                                    'cases_counter': response["cases_counter"],
                                    'win_rate': response["win_rate"],
                                    'avg_profit': response["avg_profit"],
                                    'max_profit': response["max_profit"],
                                    'max_drawdown': response["max_drawdown"],
                                    'mode_profit': response["most_frequent_profit"],
                                })
                                total_net = response["net"]
                                if total_net > best_net:
                                    best_net = total_net
                                    best_row = results[-1]
                                    print(f'New best net profit: {best_net} for row: {best_row}')

                                if len(results) % 100 == 0:
                                    results_df = pd.DataFrame(results)
                                    results_df.to_csv(f'output_{name}.csv')

    pbar.close()
    results_df = pd.DataFrame(results)
    print(results_df.sort_values(by='net', ascending=False).head(10))


# if __name__ == '__main__':
#     # TODO: SEE THIS:: SET FOR 1 DAY DON'T FORGET
#     start_date = '2024-01-01T00:00:00Z'
#     end_date = '2024-10-31T00:00:00Z'
#     test_start_date = '2024-11-01T00:00:00Z'
#     test_end_date = '2024-12-31T00:00:00Z'
#     n = 1
#     mode = 'day'
#     coins = ["APT/USDT"]  # l, 'BTC/USDT', 'ETH/USDT', 'SOL/USDT', 'KAS/USDT', 'BNB/USDT']
#     normalized = True
#     #TODO: EXECUTION, NAME AND COLUMNS ARE TO BE ADDED AS FOLOOWING
#     columns_list = []
#     name=''
#     main(start_date, end_date, n, mode, coins, test_start_date, test_end_date, NORMALIZED=normalized, columns_list=columns_list, name=name,)
"""
def get_code_function(): return code