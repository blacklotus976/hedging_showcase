import warnings
import pandas as pd
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
import tqdm
from Futures_Statistics.Wrappers import printc, show_framework_status
show_framework_status()
import uuid
strategies= ['short_only', 'short_only_ema', 'full']
timeframes = ['1m', '15m', '30m', '1h']#, '2h', '4h', '6h']
coins = [
    # "BTC/USDT",
    "ETH/USDT",
    "SOL/USDT",
    "ADA/USDT",
    "LTC/USDT",
    "DOGE/USDT",
    "XRP/USDT",
    "YFI/USDT",
    # "PENGU/USDT",
    # "MEME/USDT",
    # "CHILLGUY/USDT",
    # "WIF/USDT",
    # "DOGS/USDT",
    # "MUBARAK/USDT",
    # "NOT/USDT",
    # "POPCAT/USDT",
    # "MELANIA/USDT",
    # "BRETT/USDT",
    # "AI16Z/USDT",
    # "FLOKI/USDT",
    # "MOODENG/USDT",
    # "GOAT/USDT",
    # "SONIC/USDT",
    # "VIRTUAL/USDT",
    # "TURBO/USDT",
    # "USUAL/USDT",
    # "BEAMX/USDT",
    # "PEPE/USDT",
    # "PONKE/USDT",
    # "ZK/USDT",
    # "KAIA/USDT",
    # "VINE/USDT",
    # "TST/USDT",
    # "TOKEN/USDT",
    # "CKB/USDT",
    # "AIXBT/USDT",
    # "POL/USDT",
    # "EIGEN/USDT"
]
cdata = {}
start_sate = '2025-01-01 00:00:00'
end_date = '2025-04-01 00:00:00'
# for coin in coins:
#     this_df = mdfc.get_ohlcv_data(coin=coin, start_date=start_sate, end_date=end_date)
#     cdata[coin] = this_df
targets = [None, 1,2,3,5]
stoplosses = [None, -1, -2, -4]

def short_strategy(df, lookback=3, use_ema_filter=False, ema_period=200):
    # Ensure the DataFrame has the necessary columns
    required_columns = ['open', 'high', 'low', 'close', 'volume']
    for col in required_columns:
        if col not in df.columns:
            raise ValueError(f"DataFrame must contain the column: {col}")

    # Calculate the EMA
    df['EMA'] = df['close'].ewm(span=ema_period, adjust=False).mean()

    # Initialize variables
    df['BullCount'] = 0
    df['ShortEntry'] = None
    df['ShortExit'] = None

    # Iterate through the DataFrame
    for i in range(1, len(df)):
        # Count consecutive closes above the previous high
        if df['close'].iloc[i] > df['high'].iloc[i - 1]:
            df['BullCount'].iloc[i] = df['BullCount'].iloc[i - 1] + 1
        else:
            df['BullCount'].iloc[i] = 0

        # Check for short entry condition
        if df['BullCount'].iloc[i] >= lookback:
            if not use_ema_filter or (use_ema_filter and df['close'].iloc[i] < df['EMA'].iloc[i]):
                df['ShortEntry'].iloc[i] = df['close'].iloc[i]  # Mark short entry

        # Check for exit condition
        if df['close'].iloc[i] < df['low'].iloc[i - 1]:
            df['ShortExit'].iloc[i] = df['close'].iloc[i]  # Mark short exit

    return df


def identify_market_structure(df):
    # Ensure the DataFrame has the necessary columns
    required_columns = ['open', 'high', 'low', 'close', 'volume']
    for col in required_columns:
        if col not in df.columns:
            raise ValueError(f"DataFrame must contain the column: {col}")

    # Initialize columns for market structure
    df['HH'] = None  # higher high
    df['HL'] = None  # higher low
    df['LH'] = None  # lower high
    df['LL'] = None  # lower low
    df['Entry'] = None
    df['Exit'] = None

    # Iterate through the DataFrame to identify market structure
    for i in range(2, len(df)):
        # Identify higher high (HH)
        if df['high'].iloc[i] > df['high'].iloc[i - 1] and df['high'].iloc[i - 1] > df['high'].iloc[i - 2]:
            df['HH'].iloc[i] = df['high'].iloc[i]
            df['Entry'].iloc[i] = 'Long'  # Potential long entry

        # Identify higher low (HL)
        if df['low'].iloc[i] > df['low'].iloc[i - 1] and df['low'].iloc[i - 1] > df['low'].iloc[i - 2]:
            df['HL'].iloc[i] = df['low'].iloc[i]

        # Identify lower high (LH)
        if df['high'].iloc[i] < df['high'].iloc[i - 1] and df['high'].iloc[i - 1] < df['high'].iloc[i - 2]:
            df['LH'].iloc[i] = df['high'].iloc[i]
            df['Entry'].iloc[i] = 'Short'  # Potential short entry

        # Identify lower low (LL)
        if df['low'].iloc[i] < df['low'].iloc[i - 1] and df['low'].iloc[i - 1] < df['low'].iloc[i - 2]:
            df['LL'].iloc[i] = df['low'].iloc[i]

        # Exit conditions (example: exit on opposite signal)
        if df['Entry'].iloc[i] == 'Long' and df['LH'].iloc[i] is not None:
            df['Exit'].iloc[i] = 'Exit Long'
        elif df['Entry'].iloc[i] == 'Short' and df['HL'].iloc[i] is not None:
            df['Exit'].iloc[i] = 'Exit Short'

    return df

# position['entry_price'] = open_price
# position['entry_time'] = row['timestamp']
# position['target_price'] = open_price + target/100*open_price if dir == 'Long' else open_price - target/100*open_price
# position['stoploss_price'] = open_price - stoploss/100*open_price if dir == 'Long' else open_price + stoploss/100*open_price
def simulate_market_structure_trading_with_attributes(df, position, attributes):

    all_pnls_reached = []
    dir = position['dir']
    multiple_targets_closes_on_return_to_open = False
    total_pnl_secured = 0
    main_amount = 100
    remaining_main_amount = 100

    trailing_stoploss = attributes['trailing_stoploss']
    if trailing_stoploss is not None:
        trailing_stoploss_factor = trailing_stoploss
        trailing_stoplosses_hit = [False] * trailing_stoploss_factor
        total_losing_range = [position['entry_price'], position['stoploss_price']] if dir == 'Long' else [position['stoploss_price'], position['entry_price']]
        total_losing_range_combined = abs(total_losing_range[1] - total_losing_range[0])
        # Calculate the step size for DCA levels
        step_size = total_losing_range_combined / (trailing_stoploss_factor + 1)
        # Generate DCA levels
        if dir == 'Long':
            trailing_stoploss_levels = [total_losing_range[0] - (i * step_size) for i in range(1, trailing_stoploss_factor + 1)]
        else:  # For Short direction
            trailing_stoploss_levels = [total_losing_range[1] + (i * step_size) for i in range(1, trailing_stoploss_factor + 1)]
        # print("Trailing stoploss Levels:", trailing_stoploss_factor)
        # print(f'entry is {position['entry_price']} dir is :{dir} trailing stoplosses are : {trailing_stoploss_levels} and ultimate stoploss is : {position["stoploss_price"]}')


    multiple_targets = attributes['multiple_targets']
    if multiple_targets is not None:
        multiple_targets_factor = multiple_targets
        # Define the winning range based on direction
        total_winning_range = [position['entry_price'], position['target_price']] if dir == 'Long' else [
            position['target_price'], position['entry_price']]
        total_winning_range_combined = abs(total_winning_range[1] - total_winning_range[0])

        # Calculate the step size for target levels
        step_size = total_winning_range_combined / (multiple_targets_factor + 1)

        # Generate target levels
        if dir == 'Long':
            target_levels = [total_winning_range[0] + (i * step_size) for i in range(1, multiple_targets_factor + 1)]
        else:  # For Short direction
            target_levels = [total_winning_range[1] - (i * step_size) for i in range(1, multiple_targets_factor + 1)]

        # print("Target Levels:", target_levels)
        targets_hit = [False] * (len(target_levels)+1)

        # print(f'entry is {position['entry_price']} dir is : {dir} target levels are : {target_levels} and ultimate target is : {position["target_price"]}')

    for _, row in df.iterrows():
        current_price = row['close']
        current_pnl = (current_price - position['entry_price']) / position['entry_price'] * 100 if dir == 'Long' else (position['entry_price'] - current_price) / position['entry_price'] * 100
        all_pnls_reached.append(current_pnl)
        if position['dir'] == 'Long':
            #lets cover firstly the losing range
            if current_price < position['entry_price']:
                if multiple_targets_closes_on_return_to_open:

                    total_pnl_secured +=current_pnl * remaining_main_amount/main_amount
                    #close
                    this_obj = {}
                    this_obj['exit_price'] = current_price
                    this_obj['exit_time'] = row['timestamp']
                    this_obj['pnl'] = total_pnl_secured
                    this_obj['max_pnl_reached'] = max(all_pnls_reached)
                    this_obj['min_pnl_reached'] = min(all_pnls_reached)
                    this_obj['attributes'] = attributes
                    this_obj['comments'] = 'a target was hit, returns to entry'
                    
                    
                    return this_obj, _+1



                if trailing_stoploss is not None:
                    for j, sl in enumerate(trailing_stoploss_levels):
                        if current_price< sl and not trailing_stoplosses_hit[j]:
                            #trailing stoploss
                            trailing_stoplosses_hit[j] = True

                            portion = main_amount / (len(trailing_stoploss_levels) + 1)
                            total_pnl_secured += current_pnl * (portion / main_amount)
                            remaining_main_amount -= portion


                if current_price < position['stoploss_price']:
                    #close
                    total_pnl_secured+=current_pnl*remaining_main_amount/main_amount
                    this_obj = {}
                    this_obj['exit_price'] = current_price
                    this_obj['exit_time'] = row['timestamp']
                    this_obj['pnl'] = total_pnl_secured
                    this_obj['max_pnl_reached'] = max(all_pnls_reached)
                    this_obj['min_pnl_reached'] = min(all_pnls_reached)
                    this_obj['attributes'] = attributes
                    this_obj['comments'] = 'stoploss'
                     
                    return this_obj, _ + 1

                
            if current_price > position['entry_price']:


                if not multiple_targets:
                    if current_price > position['target_price']:

                        total_pnl_secured += (current_price - position['entry_price']) / position['entry_price'] * 100 *remaining_main_amount/main_amount

                        this_obj = {}
                        this_obj['exit_price'] = current_price
                        this_obj['exit_time'] = row['timestamp']
                        this_obj['pnl'] = total_pnl_secured
                        this_obj['max_pnl_reached'] = max(all_pnls_reached)
                        this_obj['min_pnl_reached'] = min(all_pnls_reached)
                        this_obj['attributes'] = attributes
                        this_obj['comments'] = 'target_hit'
                        
                        return this_obj, _+1

                else:
                    all_targets = target_levels + [position['target_price']]
                    for t, target_price in enumerate(all_targets):
                        if current_price > target_price:
                            if not targets_hit[t]:
                                targets_hit[t] = True
                                multiple_targets_closes_on_return_to_open=True
                                #if is last we close
                                if t == len(target_levels)-1:
                                    total_pnl_secured += (current_price - position['entry_price']) / position['entry_price'] * 100 * (remaining_main_amount/main_amount)
                                    this_obj = {}
                                    this_obj['exit_price'] = current_price
                                    this_obj['exit_time'] = row['timestamp']
                                    this_obj['pnl'] = total_pnl_secured
                                    this_obj['max_pnl_reached'] = max(all_pnls_reached)
                                    this_obj['min_pnl_reached'] = min(all_pnls_reached)
                                    this_obj['attributes'] = attributes
                                    this_obj['comments'] = 'target_hit'
                                    
                                    return this_obj, _+1
                                else:
                                    portion = (1 / (multiple_targets_factor + 1)) * main_amount
                                    total_pnl_secured += current_pnl * (portion / main_amount)
                                    remaining_main_amount -= portion



                    for t in range(len(all_targets)-1):
                        if current_price < all_targets[t] and targets_hit[t+1]:
                            #realize_remaining.
                            #close
                            total_pnl_secured += (current_price - position['entry_price']) / position['entry_price'] * 100 * remaining_main_amount/main_amount
                            this_obj = {}
                            this_obj['exit_price'] = current_price
                            this_obj['exit_time'] = row['timestamp']
                            this_obj['pnl'] = total_pnl_secured
                            this_obj['max_pnl_reached'] = max(all_pnls_reached)
                            this_obj['min_pnl_reached'] = min(all_pnls_reached)
                            this_obj['attributes'] = attributes
                            this_obj['comments'] = f'{t+1} target was hit, returns to previous'
                            
                            return this_obj, _+1

        else:# dir == 'Short':
            if current_price > position['entry_price']:
                if multiple_targets_closes_on_return_to_open:
                    total_pnl_secured += current_pnl * remaining_main_amount / main_amount
                     
                    return {
                        'exit_price': current_price,
                        'exit_time': row['timestamp'],
                        'pnl': total_pnl_secured,
                        'max_pnl_reached': max(all_pnls_reached),
                        'min_pnl_reached': min(all_pnls_reached),
                        'attributes': attributes,
                        'comments': 'a target was hit, returns to entry'
                    }, _ + 1

                if trailing_stoploss is not None:
                    for j, sl in enumerate(trailing_stoploss_levels):
                        if current_price > sl and not trailing_stoplosses_hit[j]:
                            trailing_stoplosses_hit[j] = True
                            portion = main_amount / (len(trailing_stoploss_levels) + 1)
                            total_pnl_secured += current_pnl * (portion / main_amount)
                            remaining_main_amount -= portion

                if current_price > position['stoploss_price']:
                    total_pnl_secured += current_pnl * remaining_main_amount / main_amount
                     
                    return {
                        'exit_price': current_price,
                        'exit_time': row['timestamp'],
                        'pnl': total_pnl_secured,
                        'max_pnl_reached': max(all_pnls_reached),
                        'min_pnl_reached': min(all_pnls_reached),
                        'attributes': attributes,
                        'comments': 'stoploss'
                    }, _ + 1

            elif current_price < position['entry_price']:
                if not multiple_targets:
                    if current_price < position['target_price']:
                        total_pnl_secured += current_pnl * remaining_main_amount / main_amount
                         
                        return {
                            'exit_price': current_price,
                            'exit_time': row['timestamp'],
                            'pnl': total_pnl_secured,
                            'max_pnl_reached': max(all_pnls_reached),
                            'min_pnl_reached': min(all_pnls_reached),
                            'attributes': attributes,
                            'comments': 'target_hit'
                        }, _ + 1
                else:
                    all_targets = target_levels + [position['target_price']]
                    for t, target_price in enumerate(all_targets):
                        if current_price < target_price:
                            if not targets_hit[t]:
                                targets_hit[t] = True
                                multiple_targets_closes_on_return_to_open = True
                                if t == len(all_targets) - 1:
                                    total_pnl_secured += current_pnl * remaining_main_amount / main_amount
                                     
                                    return {
                                        'exit_price': current_price,
                                        'exit_time': row['timestamp'],
                                        'pnl': total_pnl_secured,
                                        'max_pnl_reached': max(all_pnls_reached),
                                        'min_pnl_reached': min(all_pnls_reached),
                                        'attributes': attributes,
                                        'comments': 'target_hit'
                                    }, _ + 1
                                else:
                                    portion = (1 / (multiple_targets_factor + 1)) * main_amount
                                    total_pnl_secured += current_pnl * (portion / main_amount)
                                    remaining_main_amount -= portion

                    for t in range(len(all_targets) - 1):
                        if current_price > all_targets[t] and targets_hit[t + 1]:
                            total_pnl_secured += current_pnl * remaining_main_amount / main_amount
                             
                            return {
                                'exit_price': current_price,
                                'exit_time': row['timestamp'],
                                'pnl': total_pnl_secured,
                                'max_pnl_reached': max(all_pnls_reached),
                                'min_pnl_reached': min(all_pnls_reached),
                                'attributes': attributes,
                                'comments': f'{t+1} target was hit, returns to previous'
                            }, _ + 1

    this_obj = {}

    this_obj['exit_price'] = current_price
    this_obj['exit_time'] = row['timestamp']
    this_obj['pnl'] = total_pnl_secured
    this_obj['max_pnl_reached'] = max(all_pnls_reached)
    this_obj['min_pnl_reached'] = min(all_pnls_reached)
    this_obj['attributes'] = attributes
    this_obj['comments'] = 'end of data'
    
    return this_obj, _+1


def simulate_market_structure_trading(df, comb_id, target=None, stoploss=None, attributes=None):
    all_trades_stats = pd.DataFrame(columns=['entry_price', 'exit_price', 'pnl', 'entry_time', 'exit_time', 'max_pnl_reached', 'min_pnl_reached', 'attributes', 'comments', 'comb_id'])
    total_pnls = []
    in_position = False
    dir=None
    open_price = None
    entry_candle = None
    iterator = 0

    # for _, row in df.iterrows():
    while iterator<len(df)-1:
        iterator+=1
        _=iterator
        row = df.iloc[iterator]
        if not in_position:
            if row['Entry'] == 'Long' or row['Entry'] == 'Short':
                in_position=True
                dir=row['Entry']
                open_price = row['close']
                entry_candle = _
                this_obj = {}
                this_obj['comb_id'] = comb_id
                this_trades_pnls = []
                this_obj['entry_price']= open_price
                this_obj['entry_time'] = row['timestamp']

                if target is not None and stoploss is not None:
                    position = {}
                    position['entry_price'] = open_price
                    position['entry_time'] = row['timestamp']
                    position['target_price'] = open_price + target/100*open_price if dir == 'Long' else open_price - target/100*open_price
                    position['stoploss_price'] = open_price + stoploss/100*open_price if dir == 'Long' else open_price - stoploss/100*open_price
                    position['dir'] = dir
                    # print(f'\tcalling other function with df from {_+1} to {len(df)-1}')
                    response, end_index = simulate_market_structure_trading_with_attributes(df[_+1:].reset_index(drop=True), position, attributes)
                    #response is {exit price, exit time, pnl, max pnl reached, min pnl reached}
                    this_obj['exit_price'] = response['exit_price']

                    this_obj['pnl'] = response['pnl']
                    this_obj['max_pnl_reached'] = response['max_pnl_reached']
                    this_obj['min_pnl_reached'] = response['min_pnl_reached']
                    this_obj['attributes'] = response['attributes']
                    this_obj['comments'] = response['comments']

                    iterator =_+ end_index
                    this_obj['exit_time'] = response['exit_time']

                    all_trades_stats = uiui.append(all_trades_stats, this_obj)
                    in_position = False
                    dir = None
                    open_price = None
                    total_pnls.append((response['pnl'],iterator))
                    # print(f'other function returned with end_index : {end_index} (because: {response['comments']}) and current iterator is : {_}')

                continue
        else:
            current_pnl = (row['close']-open_price)/open_price*100 if dir=='Long' else (open_price - row['close'])/open_price*100
            this_trades_pnls.append(current_pnl)
            if stoploss is not None:
                if current_pnl< stoploss:
                    in_position = False
                    dir=None
                    open_price=None
                    total_pnls.append((current_pnl, _-entry_candle))

                    this_obj['exit_price'] = row['close']
                    this_obj['exit_time'] = row['timestamp']
                    this_obj['pnl'] = current_pnl
                    this_obj['max_pnl_reached'] = max(this_trades_pnls)
                    this_obj['min_pnl_reached'] = min(this_trades_pnls)

                    all_trades_stats = uiui.append(all_trades_stats, this_obj)

                    continue
            else:
                if row['Exit'] == f'Exit {dir}':
                    in_position = False
                    dir = None
                    open_price = None
                    total_pnls.append((current_pnl, _ - entry_candle))

                    this_obj['exit_price'] = row['close']
                    this_obj['exit_time'] = row['timestamp']
                    this_obj['pnl'] = current_pnl
                    this_obj['max_pnl_reached'] = max(this_trades_pnls)
                    this_obj['min_pnl_reached'] = min(this_trades_pnls)

                    all_trades_stats = uiui.append(all_trades_stats, this_obj)

                    continue

            if target is not None:
                if current_pnl > target:
                    in_position = False
                    dir = None
                    open_price = None
                    total_pnls.append((current_pnl, _ - entry_candle))

                    this_obj['exit_price'] = row['close']
                    this_obj['exit_time'] = row['timestamp']
                    this_obj['pnl'] = current_pnl
                    this_obj['max_pnl_reached'] = max(this_trades_pnls)
                    this_obj['min_pnl_reached'] = min(this_trades_pnls)

                    all_trades_stats = uiui.append(all_trades_stats, this_obj)

                    continue
            else:
                if row['Exit'] == f'Exit {dir}':
                    in_position = False
                    dir = None
                    open_price = None
                    total_pnls.append((current_pnl, _ - entry_candle))

                    this_obj['exit_price'] = row['close']
                    this_obj['exit_time'] = row['timestamp']
                    this_obj['pnl'] = current_pnl
                    this_obj['max_pnl_reached'] = max(this_trades_pnls)
                    this_obj['min_pnl_reached'] = min(this_trades_pnls)

                    all_trades_stats = uiui.append(all_trades_stats, this_obj)

                    continue

    return total_pnls, all_trades_stats


def max_consecutive_wins(list1):
    max_wins = 0
    current_wins = 0

    for result in list1:
        if result >0 :
            current_wins += 1  # Increment current win streak
            max_wins = max(max_wins, current_wins)  # Update max wins if current streak is greater
        else:
            current_wins = 0  # Reset current win streak on loss
    return max_wins

def max_consecutive_losses(list1):
    max_losses = 0
    current_losses = 0

    for result in list1:
        if result <0 :
            current_losses += 1  # Increment current win streak
            max_losses = max(max_losses, current_losses)  # Update max wins if current streak is greater
        else:
            current_losses = 0  # Reset current win streak on loss
    return max_losses



attributes_list = [{'trailing_stoploss': 1, 'multiple_targets': None},{'trailing_stoploss': 2, 'multiple_targets': None},{'trailing_stoploss': 3, 'multiple_targets': None},{'trailing_stoploss': 4, 'multiple_targets': None},{'trailing_stoploss': None, 'multiple_targets': None},{'trailing_stoploss': None, 'multiple_targets': 1},{'trailing_stoploss': None, 'multiple_targets': 2},{'trailing_stoploss': None, 'multiple_targets': 3},{'trailing_stoploss': None, 'multiple_targets': 4},{'trailing_stoploss': 1, 'multiple_targets': 1},{'trailing_stoploss': 1, 'multiple_targets': 2},{'trailing_stoploss': 1, 'multiple_targets': 3},{'trailing_stoploss': 1, 'multiple_targets': 4},{'trailing_stoploss': 2, 'multiple_targets': 1},{'trailing_stoploss': 3, 'multiple_targets': 1},{'trailing_stoploss': 4, 'multiple_targets': 1},{'trailing_stoploss': 2, 'multiple_targets': 2},{'trailing_stoploss': 2, 'multiple_targets': 3},{'trailing_stoploss': 2, 'multiple_targets': 4},{'trailing_stoploss': 3, 'multiple_targets': 2},{'trailing_stoploss': 4, 'multiple_targets': 2},{'trailing_stoploss': 3, 'multiple_targets': 3},{'trailing_stoploss': 3, 'multiple_targets': 4},{'trailing_stoploss': 4, 'multiple_targets': 3},{'trailing_stoploss': 4, 'multiple_targets': 4},]
#split the attributes_list in 2 sublists
attributes_list1 = attributes_list[:len(attributes_list)//2]
attributes_list2 = attributes_list[len(attributes_list)//2:]
total_iterations = len(coins)*len(targets)*len(stoplosses)*len(timeframes)*len(attributes_list1)
pbar = tqdm.tqdm(total=total_iterations, desc='running tests')
results_df = pd.DataFrame(columns=['coin', 'timeframe', 'strategy', 'stoploss', 'target', 'net', 'avg_net', 'win_rate', 'trades', 'max_win', 'avg_win', 'min_win', 'max_loss', 'avg_loss', 'min_loss', 'con_wins', 'con_losses', 'avg_duration', 'max_duration', 'min_duration', 'lowest_pnl_reached_in_trades_associated', 'max_pnl_reached_in_trades_associated'])
all_trades_df = pd.DataFrame(columns=['entry_price', 'exit_price', 'pnl', 'entry_time', 'exit_time', 'max_pnl_reached', 'min_pnl_reached','attributes', 'comments', 'comb_id'])

for timeframe in timeframes:
    for coin in coins:
        df_to_use = mdfc.get_ohlcv_data(coin=coin, start_date=start_sate, end_date=end_date).reset_index(drop=True)
        # df_to_use = cdata[coin]
        if timeframe == '1m':
            pass
        elif timeframe == '15m':
            allowed_for_15_minutes = ['00', '15', '30', '45']
            df_to_use = df_to_use[
                df_to_use['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] in allowed_for_15_minutes)]
        elif timeframe == '30m':
            allowed_for_30_minutes = ['00', '30']
            df_to_use = df_to_use[
                df_to_use['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] in allowed_for_30_minutes)]
        elif timeframe == '1h':
            df_to_use = df_to_use[df_to_use['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] == '00')]
        elif timeframe == '2h':
            allowed_for_2_hours = ['02', '00', '04', '06', '08', '10', '12', '14', '16', '18', '20', '22']
            df_to_use = df_to_use[df_to_use['timestamp'].apply(
                lambda x: (x.split(' ')[1]).split(':')[0] in allowed_for_2_hours and (x.split(' ')[1]).split(':')[
                    1] == '00')]
        elif timeframe == '4h':
            allowed_for_4_hours = ['00', '04', '08', '12', '16', '20']
            df_to_use = df_to_use[df_to_use['timestamp'].apply(
                lambda x: (x.split(' ')[1]).split(':')[0] in allowed_for_4_hours and (x.split(' ')[1]).split(':')[
                    1] == '00')]
        elif timeframe == '6h':
            allowed_for_6_hours = ['00', '06', '12', '18']
            df_to_use = df_to_use[df_to_use['timestamp'].apply(
                lambda x: (x.split(' ')[1]).split(':')[0] in allowed_for_6_hours and (x.split(' ')[1]).split(':')[
                    1] == '00')]
        else:
            raise ValueError(f'strange timeframe: {timeframe}')
        for target in targets:
            for stoploss in stoplosses:
                # if stoploss is None or target is None : continue
                for attributes in attributes_list1:
                    for strategy in strategies:
                        # ['short_only', 'short_only_ema', 'full']
                        # if strategy == 'short_only':
                        #     result = ...
                        # elif strategy == 'short_only_ema':
                        #     result = ...
                        if strategy == 'full':
                            this_comb_id = uuid.uuid4()
                            df_to_use = identify_market_structure(df_to_use)
                            result, trades = simulate_market_structure_trading(df_to_use, this_comb_id, target, stoploss, attributes=attributes)
                            lowest_pnl_reached_in_trades_associated = trades['min_pnl_reached'].min()
                            max_pnl_reached_in_trades_associated = trades['max_pnl_reached'].max()
                            all_trades_df = uiui.append(all_trades_df, trades)
                            # all_trades_df.to_csv('all_trades_df.csv', mode='a')
                            # print(result)
                            if len(result) == 0:
                                # result = [[0,0]]
                                pbar.update(1)
                                continue
                            # print(sum(x[0] for x in result))

                        else: continue

                        obj = {
                        'coin':coin,
                        'timeframe':timeframe,
                        'strategy':strategy,
                        'stoploss':stoploss,
                        'target':target,
                        'net': sum([x[0] for x in result]),
                        'avg_net': sum([x[0] for x in result]) / len(result) if len(result) !=0 else 0,
                        'win_rate': sum([1 for x in result if x[0]>0]) / len(result) * 100 if len(result) !=0 else 0,
                        'trades':len(result),
                        'max_win': max([x[0] for x in result]) if len([x[0] for x in result])>0 else 'unregistered',
                        'avg_win': sum([x[0] for x in result if x[0]>0 ]) / sum([1 for x in result if x[0] >0]) if sum([1 for x in result if x[0] >0]) !=0 else 0,
                        'min_win': min([x[0] for x in result if x[0]>0 ]) if len([x[0] for x in result if x[0]>0 ])>0 else 'unregistered',
                        'max_loss': min([x[0] for x in result]) if len([x[0] for x in result])>0 else 'unregistered',
                        'avg_loss': sum([x[0] for x in result if x[0] < 0]) / sum([1 for x in result if x[0] < 0]) if sum([1 for x in result if x[0] <0]) != 0 else 0,
                        'min_loss':  max([x[0] for x in result if x[0] < 0]) if len([x[0] for x in result if x[0] < 0])>0 else 'unregistered',
                        'con_wins': max_consecutive_wins([x[0] for x in result]),
                        'con_losses' : max_consecutive_losses([x[0] for x in result]),
                        'avg_duration': sum(x[1] for x in result) / len(result) if len(result) !=0 else 0,
                        'max_duration': max(x[1] for x in result) if len([x[1] for x in result])>0 else 'unregistered',
                        'min_duration': min(x[1] for x in result) if len([x[1] for x in result])>0 else 'unregistered',
                        'lowest_pnl_reached_in_trades_associated': lowest_pnl_reached_in_trades_associated,
                        'max_pnl_reached_in_trades_associated': max_pnl_reached_in_trades_associated,
                        'comb_id':this_comb_id,
                        'attributes':attributes,
                        }
                        #append the new obj to a csv
                        results_df = uiui.append(results_df, obj)
                        print(f'added obj: {obj}')
                        # print(results_df.tail(5))
                        # results_df.to_csv('candle_theory_results.csv', mode='a')
                        pbar.update(1)

                        if len(results_df)>=25:
                            results_df.to_csv('candle_theory_results.csv', mode='a')
                            all_trades_df.to_csv('all_trades_df.csv', mode='a')
                            results_df = pd.DataFrame(columns=['coin', 'timeframe', 'strategy', 'stoploss', 'target', 'net', 'avg_net', 'win_rate', 'trades', 'max_win', 'avg_win', 'min_win', 'max_loss', 'avg_loss', 'min_loss', 'con_wins', 'con_losses', 'avg_duration', 'max_duration', 'min_duration','lowest_pnl_reached_in_trades_associated','max_pnl_reached_in_trades_associated'])
                            all_trades_df = pd.DataFrame(columns=['entry_price', 'exit_price', 'pnl', 'entry_time', 'exit_time', 'max_pnl_reached', 'min_pnl_reached','attributes','comments','comb_id'])

results_df.to_csv('candle_theory_results.csv', mode='a')
all_trades_df.to_csv('all_trades_df.csv', mode='a')
# results_df.to_csv('candle_theory_results.csv')
# all_trades_df.to_csv('all_trades_df.csv')
