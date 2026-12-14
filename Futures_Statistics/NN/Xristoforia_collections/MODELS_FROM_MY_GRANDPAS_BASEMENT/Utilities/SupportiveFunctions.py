import numpy as np
import pandas as pd
from collections import Counter
from tqdm import tqdm
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from numba import njit, prange

pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)



def compute_wave_pattern_features_abstract(values, threshold_pct=0.5, close_threshold=0, rounding=0.5, is_already_normed=False):
    """
    For each row in df, find all price waves in the next window_minutes.
    A wave is a price move away from start price by at least threshold_pct,
    then returning close to the start price.

    Returns:
    - most_common_wave_size: rounded most frequent wave size (%) in the window
    - wave_count: how many waves of that size occurred (trust measure)
    """
    n = len(values)
    most_common_wave_size = np.zeros(n)
    wave_count = np.zeros(n)

    for i in range(n):
        start_price = values[i]
        segment = values[i:]

        if len(segment) < 2:
            most_common_wave_size[i] = 0
            wave_count[i] = 0
            continue

        waves = []
        wave_active = False
        wave_max_move = 0

        for price in segment[1:]:
            pct_move = (price - start_price) / start_price * 100

            if not wave_active:
                if abs(pct_move) >= threshold_pct:
                    wave_active = True
                    wave_max_move = pct_move
            else:
                # Track max deviation
                if abs(pct_move) > abs(wave_max_move):
                    wave_max_move = pct_move

                # Check if price returned close to start (within half threshold)
                if abs(pct_move) <= close_threshold:
                    waves.append(abs(wave_max_move))
                    wave_active = False
                    wave_max_move = 0

        # Count last wave if still active
        if wave_active:
            waves.append(abs(wave_max_move))

        if len(waves) == 0:
            most_common_wave_size[i] = 0
            wave_count[i] = 0
            continue

        # Round waves to nearest 'rounding' percent (e.g., 0.5%)
        rounded_waves = [round(w / rounding) * rounding for w in waves]

        # Find most common wave size and its frequency
        counter = Counter(rounded_waves)
        common_wave_size, freq_count = counter.most_common(1)[0]

        most_common_wave_size[i] = common_wave_size
        wave_count[i] = freq_count

    biggest_wave_size = [x for x in most_common_wave_size]
    wave_count = [x for x in wave_count]

    available_options = [[biggest_wave_size[i], wave_count[i]] for i in range(len(wave_count)) if wave_count[i]>0]

    if len(available_options) == 0:
        return 0, 0
    biggest_wave = max([x[0] for x in available_options])
    # Find the index of the biggest wave size with frequency > 0
    only_Waves_list = [x[0] for x in available_options]
    idx = only_Waves_list.index(biggest_wave)
    return available_options[idx]

def compute_wave_pattern_features_abstract_pct_normed_vals(values, threshold_pct=0.5, close_threshold=0, rounding=0.5):

    n = len(values)
    most_common_wave_size = np.zeros(n)
    wave_count = np.zeros(n)

    for i in range(n):
        start_pct = values[i]
        segment = values[i:]

        if len(segment) < 2:
            most_common_wave_size[i] = 0
            wave_count[i] = 0
            continue

        waves = []
        wave_active = False
        wave_max_move = 0

        for pct in segment[1:]:

            pct_move = pct - start_pct
            if not wave_active:
                if abs(pct_move) >= threshold_pct:
                    wave_active = True
                    wave_max_move = pct_move
            else:
                # Track max deviation
                if abs(pct_move) > abs(wave_max_move):
                    wave_max_move = pct_move

                # Check if price returned close to start (within half threshold)
                if abs(pct_move) <= close_threshold:
                    waves.append(abs(wave_max_move))
                    wave_active = False
                    wave_max_move = 0

        # Count last wave if still active
        if wave_active:
            waves.append(abs(wave_max_move))

        if len(waves) == 0:
            most_common_wave_size[i] = 0
            wave_count[i] = 0
            continue

        # Round waves to nearest 'rounding' percent (e.g., 0.5%)
        rounded_waves = [round(w / rounding) * rounding for w in waves]

        # Find most common wave size and its frequency
        counter = Counter(rounded_waves)
        common_wave_size, freq_count = counter.most_common(1)[0]

        most_common_wave_size[i] = common_wave_size
        wave_count[i] = freq_count

    biggest_wave_size = [x for x in most_common_wave_size]
    wave_count = [x for x in wave_count]

    available_options = [[biggest_wave_size[i], wave_count[i]] for i in range(len(wave_count)) if wave_count[i]>0]

    if len(available_options) == 0:
        return 0, 0
    biggest_wave = max([x[0] for x in available_options])
    # Find the index of the biggest wave size with frequency > 0
    only_Waves_list = [x[0] for x in available_options]
    idx = only_Waves_list.index(biggest_wave)
    return available_options[idx]


# @njit(parallel=True)
def count_predefined_waves(values, wave_bins=[0.5, 0.75, 1, 1.5, 2, 2.5, 3, 5], close_threshold=0, threshold_pct=0.5, target='close',  is_already_normed=False):
    """
    Detect sequential, non-overlapping waves in price data and count frequency of predefined wave sizes.

    Parameters:
    - df: pd.DataFrame with 'close' column
    - wave_bins: list of wave size bins (price units) to count frequencies
    - threshold_pct: minimum absolute move to start a wave

    Returns:
    - wave_bins: list of wave size bins (same as input) or None if bins empty
    - frequencies: list of counts of waves falling into each bin or total count if bins empty
    """
    if isinstance(values, pd.DataFrame):
        values = values[target].values.tolist()

    n = len(values)
    i = 0
    waves = []

    while i < n - 1:
        start_price = values[i]
        wave_active = False
        wave_max_move = 0
        j = i + 1

        while j < n:
            move = (values[j] - start_price)/start_price * 100

            if not wave_active:
                if abs(move) >= threshold_pct:
                    wave_active = True
                    wave_max_move = move
            else:
                if abs(move) > abs(wave_max_move):
                    wave_max_move = move

                if abs(move) <= close_threshold:
                    waves.append(abs(wave_max_move))
                    break
            j += 1

        if not wave_active:
            i += 1
        else:
            i = j

    if not wave_bins:  # Handle empty bins: return max wave and total waves count
        if not waves:
            return 0, 0
        return max(waves), len(waves)

    frequencies = [0] * len(wave_bins)
    for w in waves:
        closest_bin = min(wave_bins, key=lambda x: abs(x - w))
        frequencies[wave_bins.index(closest_bin)] += 1

    available_options = [[wave_bins[i], frequencies[i]] for i in range(len(frequencies)) if frequencies[i] > 0]

    if not available_options:
        return 0, 0

    biggest_wave = max([x[0] for x in available_options])
    only_Waves_list = [x[0] for x in available_options]
    idx = only_Waves_list.index(biggest_wave)
    return available_options[idx]

def count_predefined_waves_pct_norm_vals(values, wave_bins=[0.5, 0.75, 1, 1.5, 2, 2.5, 3, 5], close_threshold=0, threshold_pct=0.5, target='close',  is_already_normed=False):
    """
    Detect sequential, non-overlapping waves in price data and count frequency of predefined wave sizes.

    Parameters:
    - df: pd.DataFrame with 'close' column
    - wave_bins: list of wave size bins (%) to count frequencies
    - threshold_pct: minimum % move to start a wave

    Returns:
    - wave_bins: list of wave size bins (same as input)
    - frequencies: list of counts of waves falling into each bin
    """
    if isinstance(values, pd.DataFrame):
        values = values[target].values.tolist()
    n = len(values)
    i = 0
    waves = []

    while i < n - 1:
        start_pct = values[i]
        wave_active = False
        wave_max_move = 0
        j = i + 1

        while j < n:
            pct_move = values[j] - start_pct
            if not wave_active:
                # Start wave if price moves beyond threshold
                if abs(pct_move) >= threshold_pct:
                    wave_active = True
                    wave_max_move = pct_move
            else:
                # Track max deviation
                if abs(pct_move) > abs(wave_max_move):
                    wave_max_move = pct_move

                # Check if price returned close to start (within half threshold)
                if abs(pct_move) <= close_threshold:
                    # Wave ended
                    waves.append(abs(wave_max_move))
                    break
            j += 1

        if not wave_active:
            # No wave started, move forward by one
            i += 1
        else:
            # Wave ended at j, move i to j to avoid overlapping waves
            i = j

    # Assign each wave to closest bin
    frequencies = [0] * len(wave_bins)
    for w in waves:
        # Find closest bin
        closest_bin = min(wave_bins, key=lambda x: abs(x - w))
        frequencies[wave_bins.index(closest_bin)] += 1

    wave_bins = [x for x in wave_bins]
    frequencies = [x for x in frequencies]


    available_options = [[wave_bins[i], frequencies[i]] for i in range(len(frequencies)) if frequencies[i] > 0]
    if len(available_options) == 0:
        return 0, 0
    biggest_wave = max([x[0] for x in available_options])
    # Find the index of the biggest wave size with frequency > 0
    only_Waves_list = [x[0] for x in available_options]
    idx = only_Waves_list.index(biggest_wave)
    return available_options[idx]


def add_hedge_parameters_to_df(df, one_minute_df, timeframe=1):
    pbar=tqdm(total=len(df),desc='Adding hedge parameters')
    tds = []
    tdfs = []
    prds = []
    prdfs = []
    for _,row in df.iterrows():
        this_end = row['timestamp']
        this_start = uiui.subtract_time(timestamp=this_end, n=timeframe*60, mode='minute')
        df_for_parameters = one_minute_df[(one_minute_df['timestamp']>=this_start) & (one_minute_df['timestamp']<=this_end)]
        # print(f'len of df of parameters is {len(df_for_parameters)} and range is {this_start}->{this_end}')
        td, tdf = compute_wave_pattern_features_abstract(df_for_parameters['close'].values.tolist())
        prd,prdf = count_predefined_waves(df_for_parameters['close'].values.tolist())
        tds.append(td)
        tdfs.append(tdf)
        prds.append(prd)
        prdfs.append([prdf])
        pbar.update(1)
    pbar.close()

    df['theoretical_distance'] = tds
    df['theoretical_distance_freq'] = tdfs
    df['practical_distance'] = prds
    df['practical_distance_freq'] = [x[0] if type(x)==list else x for x in prdfs]
    return df


def assign_hedge_params_fast(df, minute_df, df_timeframe_str='1h', debug_statements=False, mode='practical'):
    df = df.copy()
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    minute_df = minute_df.copy()
    minute_df['timestamp'] = pd.to_datetime(minute_df['timestamp'])
    minute_df = add_hedge_parameters_to_minute_df(minute_df, mode=mode)
    _columns= ['theoretical_distance', 'theoretical_distance_freq',] if mode == 'theoretical' else ['practical_distance', 'practical_distance_freq',]
    df_tf_min = timeframe_to_minutes(df_timeframe_str)
    # If 1 min timeframe, direct merge_asof
    if df_tf_min == 1:
        merged = pd.merge_asof(
            df.sort_values('timestamp'),
            minute_df.sort_values('timestamp')[['timestamp'] + _columns],
            on='timestamp',
            direction='backward'
        )
        for col in _columns:
            df[col] = merged[col].values

        if mode == 'practical':
            # ['wave_length', 'ext_flag'],
            df['wave_length'] = df['practical_distance']
            df['ext_flag'] = df['practical_distance_freq'].apply(lambda x: 1 if x > 0 else -1)
        elif mode == 'theoretical':
            df['wave_length'] = df['theoretical_distance']
            df['ext_flag'] = df['theoretical_distance_freq'].apply(lambda x: 1 if x > 0 else -1)
        else:
            raise ValueError(f'Unsupported mode {mode}, use "practical" or "theoretical"')

        df = df.drop(columns=_columns)

        return df

    # Compute window start times for each df row
    df['window_start'] = df['timestamp'] - pd.to_timedelta(df_tf_min - 1, unit='min')

    # Create IntervalIndex for df windows
    intervals = pd.IntervalIndex.from_arrays(df['window_start'], df['timestamp'], closed='both')

    # Assign minute_df rows to df windows
    minute_df['window_idx'] = intervals.get_indexer(minute_df['timestamp'])



    def agg_hedge_params(group, mode=mode):
        # Find index of max theoretical_distance
        idx_max = group['theoretical_distance'].idxmax() if mode == 'theoretical' else group['practical_distance'].idxmax()

        if mode == 'theoretical':
            return pd.Series({
                'theoretical_distance': group.loc[idx_max, 'theoretical_distance'],
                'theoretical_distance_freq': group.loc[idx_max, 'theoretical_distance_freq'],
            })
        elif mode == 'practical':
            return pd.Series({
                'practical_distance': group.loc[idx_max, 'practical_distance'],
                'practical_distance_freq': group.loc[idx_max, 'practical_distance_freq'],
            })
        else:
            raise ValueError(f'Unsupported mode {mode}, use "practical" or "theoretical"')

    agg_params = minute_df.groupby('window_idx').apply(agg_hedge_params).reset_index()

    # Merge aggregated params back to df
    df = df.reset_index(drop=True)
    df = df.merge(agg_params, left_index=True, right_on='window_idx', how='left')
    df.drop(columns=['window_idx', 'window_start'], inplace=True)
    if debug_statements:
        print(f'DEBUG STATEMENTS:\n')
        print(f'incoming df had timeframe of {df_timeframe_str} which is {df_tf_min} minutes')
        print(f'assumed minute df had timeframe of 1 minute')
        print(f'gonna print the last row of the modified df rows and its equilevant of minute df [{df_timeframe_str}->{timeframe_to_minutes(df_timeframe_str)}] to manually check:\n')
        print(df[['theoretical_distance', 'theoretical_distance_freq', 'practical_distance', 'practical_distance_freq']].tail(1))
        print(minute_df[['theoretical_distance', 'theoretical_distance_freq', 'practical_distance', 'practical_distance_freq']].tail(timeframe_to_minutes(df_timeframe_str)))

    if mode == 'practical':
        # ['wave_length', 'ext_flag'],
        df['wave_length'] = df['practical_distance']
        df['ext_flag'] = df['practical_distance_freq'].apply(lambda x: 1 if x > 0 else -1)
    elif mode == 'theoretical':
        df['wave_length'] = df['theoretical_distance']
        df['ext_flag'] = df['theoretical_distance_freq'].apply(lambda x: 1 if x > 0 else -1)
    else:
        raise ValueError(f'Unsupported mode {mode}, use "practical" or "theoretical"')

    df = df.drop(columns=['theoretical_distance', 'theoretical_distance_freq'] if mode == 'theoretical' else [ 'practical_distance', 'practical_distance_freq'])
    return df


def check_uniform_by_chunks(df, columns, range_for_hedge):
    # Create group index based on sequential chunks of range_for_hedge rows
    df = df.reset_index(drop=True)
    df['group_idx'] = (df.index // range_for_hedge).astype(int)

    # Check uniformity per group for all specified columns
    for _, group in df.groupby('group_idx'):
        for col in columns:
            if group[col].nunique() > 1:
                return False
    return True


def assign_hedge_params_fast_real(df, minute_df, df_timeframe_str='1h', range_for_hedge=60, debug_statements=False, mode='practical',wave_bins=[]):
    df = df.copy()
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    minute_df = minute_df.copy()
    minute_df['timestamp'] = pd.to_datetime(minute_df['timestamp'])

    df_tf_min = timeframe_to_minutes(df_timeframe_str)

    # Always recompute hedge params on the full raw minute_df with given large window size
    minute_df = add_hedge_parameters_to_minute_df(minute_df, mode=mode, n=range_for_hedge*df_tf_min,wave_bins=wave_bins)
    # Aggregate results to df by grouping minute_df rows into windows of size n=range_for_hedge*df_tf_min
    # Assign window index to each minute_df row - simple integer division of row indices suffices if sorted
    minute_df = minute_df.sort_values('timestamp').reset_index(drop=True)
    # Compute window start and end for each row in df
    df['window_start'] = df['timestamp'] - pd.to_timedelta(df_tf_min - 1, unit='min')

    intervals = pd.IntervalIndex.from_arrays(df['window_start'], df['timestamp'], closed='both')

    # Assign each minute df row to interval index of df windows
    minute_df['window_idx'] = intervals.get_indexer(minute_df['timestamp'])

    # Drop minute rows not inside any window (-1)
    minute_df = minute_df[minute_df['window_idx'] != -1]

    # Define aggregation function to find max wave_length per window
    def agg_hedge_params(group):
        if mode == 'practical':
            max_wave_length = group['practical_distance'].max()
        elif mode == 'theoretical':
            max_wave_length = group['theoretical_distance'].max()
        else:
            raise ValueError(f'Unsupported mode {mode}')
        ext_flag = 1 if max_wave_length > 0 else -1
        return pd.Series({'wave_length': max_wave_length, 'ext_flag': ext_flag})

    # Group by window_idx and aggregate max wave_length and ext_flag
    agg_params = minute_df.groupby('window_idx').apply(agg_hedge_params).reset_index()

    # Map aggregated max wave length and flag back on df rows
    df = df.reset_index(drop=True)
    df = df.merge(agg_params, left_index=True, right_on='window_idx', how='left')
    df = df.drop(columns=['window_idx', 'window_start'])

    df['group_idx'] = (df.index // range_for_hedge).astype(int)
    df['wave_length'] = df.groupby('group_idx')['wave_length'].transform('max')
    df['ext_flag'] = df.groupby('group_idx')['ext_flag'].transform('max')
    df = df.drop(columns=['group_idx'])
    check_passed = check_uniform_by_chunks(df, ['wave_length', 'ext_flag'], range_for_hedge)
    print(f"Uniformity check: {check_passed}")


    if debug_statements:
        print(
            f'DEBUG: Assigned hedge parameters with timestamp IntervalIndex grouping for {len(df)} rows, timeframe {df_timeframe_str}')
        print(df[['timestamp', 'wave_length', 'ext_flag']].tail(10))
    return df



def timeframe_to_minutes(tf_str):
    tf_str = tf_str.lower().strip()
    if tf_str.endswith('h'):
        return int(tf_str[:-1]) * 60
    elif tf_str.endswith('min'):
        return int(tf_str[:-3])
    else:
        raise ValueError(f"Unsupported timeframe format: {tf_str}")


# @njit(parallel=True)
def add_hedge_parameters_to_minute_df(df_minute, n=60, mode='practical',wave_bins=[]):
    """
    For each consecutive block of n rows in df_minute,
    compute hedge parameters and assign them to all rows in that block.

    Parameters:
    - df_minute: pandas DataFrame with at least 'timestamp' and 'close' columns.
    - n: window size in rows (e.g., 60 for 60 minutes).

    Returns:
    - df_minute with added columns:
      'theoretical_distance', 'theoretical_distance_freq',
      'practical_distance', 'practical_distance_freq'
    """
    # Prepare lists to hold results for each row
    theoretical_distances = np.empty(len(df_minute))
    theoretical_distances.fill(np.nan)
    theoretical_distance_freqs = np.empty(len(df_minute))
    theoretical_distance_freqs.fill(np.nan)
    practical_distances = np.empty(len(df_minute))
    practical_distances.fill(np.nan)
    practical_distance_freqs = np.empty(len(df_minute))
    practical_distance_freqs.fill(np.nan)

    pbar = tqdm(total=len(df_minute), desc=f'Adding hedge parameters with window size {n}')

    # Process in non-overlapping windows of size n
    for start_idx in range(0, len(df_minute), n): #prange(0, len(df_minute), n):
        end_idx = min(start_idx + n, len(df_minute))
        window_df = df_minute.iloc[start_idx:end_idx]
        close_prices = window_df['close'].values.tolist()

        # Compute hedge parameters on this window
        if mode=='theoretical':
            td, tdf = compute_wave_pattern_features_abstract(close_prices)
            theoretical_distances[start_idx:end_idx] = td
            theoretical_distance_freqs[start_idx:end_idx] = tdf
        elif mode == 'practical':
            prd, prdf = count_predefined_waves(close_prices, wave_bins=wave_bins)
            practical_distances[start_idx:end_idx] = prd
            practical_distance_freqs[start_idx:end_idx] = prdf if not isinstance(prdf, list) else prdf[0]
        else:
            raise ValueError(f'Unsupported mode {mode}, use "practical" or "theoretical"')




        pbar.update(end_idx - start_idx)

    pbar.close()

    # Add columns to df_minute
    df_minute = df_minute.copy()
    if mode=='theoretical':
        df_minute['theoretical_distance'] = theoretical_distances
        df_minute['theoretical_distance_freq'] = theoretical_distance_freqs
    elif mode == 'practical':
        df_minute['practical_distance'] = practical_distances
        df_minute['practical_distance_freq'] = practical_distance_freqs
    else:
        raise ValueError(f'Unsupported mode {mode}, use "practical" or "theoretical"')
    return df_minute


def get_calculate_wave_length_and_flag_agg_dict():
    return {
        'wave_length': 'first',
        'ext_flag': 'first',
    }
def calculate_wave_length_and_flag(df, horizon=60, target='close', threshold_pct=0.5, close_threshold=0):
    n = len(df)
    wave_lengths = []
    ext_flags = []

    for start_idx in range(0, n, horizon):
        end_idx = min(start_idx + horizon, n)
        slice_df = df.iloc[start_idx:end_idx]
        values = slice_df[target].tolist()

        biggest_wave, freq = count_predefined_waves(
            values,
            wave_bins=[],
            threshold_pct=0,  # capture full wave length regardless of threshold here
            close_threshold=close_threshold,
            target=target,
        )
        print(f'Got biggest wave of {biggest_wave} with freq {freq} in slice {start_idx}->{end_idx}')

        if biggest_wave < threshold_pct:
            ext_flag = -1
            wave_length = 0
        else:
            ext_flag = 1
            wave_length = biggest_wave

        wave_lengths.extend([wave_length] * (end_idx - start_idx))
        ext_flags.extend([ext_flag] * (end_idx - start_idx))

    result_df = df.copy()
    result_df['wave_length'] = wave_lengths
    result_df['ext_flag'] = ext_flags
    return result_df





from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
# startddDT',
    # 'UNI/USDT',
    # 'FIL/USDT',
    # 'ATOM/USDT',
    # 'XLM/USDT',
    # 'TRX/USDT',
    # 'ALGO/USDT',
    # 'SAND/USDT',
    # 'MANA/USDT',
    # 'CHZ/USDT',
# ]
#
#
# timeframes_to_test_ahead = ['2h', '4h', '8h', '24h'] #'1h',
#
# large_df = pd.DataFrame(columns=['coin', 'timeframe_ahead', 'gross', 'total_trades', 'avg_gross', 'win_rate', 'case_id'])
# large_df_of_all_sessions = pd.DataFrame(columns=['case_id', 'range', 'net', 'trades', 'win_rate', 'theoretical_distance', 'theoretical_d_freq', 'practical_distance', 'practical_d_freq'])
#
# large_df_of_all_sessions = pd.DataFrame(columns=['coin', 'range', 'timeframe_ahead', 'theoretical_distance', 'theoretical_d_freq', 'practical_distance', 'practical_d_freq'])
#
# generic_pbar = tqdm.tqdm(total=len(timeframes_to_test_ahead)*len(coins_to_use), desc='Coins and Timeframes progress bar')
# for timeframe in timeframes_to_test_ahead:
#     for coin in coins_to_use:
#         df = mdfc.get_ohlcv_data(coin=coin, start_date=start_date, end_date=end_date)
#
#         current_iterator = 0
#         step = int(timeframe.split('h')[0]) * 60
#         mini_pbar = tqdm.tqdm(total=len(df)/step, desc='Mini Progress bar for dfs')
#         while current_iterator < len(df)-step:
#             subset_df = df.iloc[current_iterator:current_iterator + step]
#             if len(subset_df)<step:
#                 current_iterator+=step
#                 continue
#             subset_df = subset_df.reset_index(drop=True)
#             td, tdf = compute_wave_pattern_features_abstract(values=subset_df['close'].values.tolist(), threshold_pct=0.5,rounding=0.5)
#             pd1, pdf = count_predefined_waves(values=subset_df['close'].values.tolist())
#             total_range = f'{subset_df['timestamp'].iloc[0]} -> {subset_df['timestamp'].iloc[-1]}'
#             this_obj = {
#                 'coin':coin,
#                 'range':total_range,
#                 'timeframe_ahead':timeframe,
#                 'theoretical_distance':td,
#                 'theoretical_d_freq':tdf,
#                 'practical_distance':pd1,
#                 'practical_d_freq':pdf,
#             }
#             # print(f'Appending object: {this_obj}')
#             large_df_of_all_sessions = uiui.append(large_df_of_all_sessions, this_obj)
#             current_iterator+=step
#             mini_pbar.update(1)
#
#         mini_pbar.close()
#         generic_pbar.update(1)
#
# generic_pbar.close()
# large_df_of_all_sessions.to_csv('collected_theoretical_and_practical_distances_for_hedge_test.csv', mode='a')
# exit()


# from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
# ANH = ANH_backTest()
# from ast import literal_eval
# large_df_of_all_sessions = pd.read_csv('collected_theoretical_and_practical_distances_for_hedge_test.csv')
#
# unique_coins = large_df_of_all_sessions['coin'].unique()
# coin_data = {}
#
# unique_timeframes = large_df_of_all_sessions['timeframe_ahead'].unique()
# for coin in unique_coins:
#     all_nets_theoretical = []
#     all_nets_practical = []
#     all_cases_theoretical = []
#     all_cases_practical = []
#     tralalero_tralala = large_df_of_all_sessions[(large_df_of_all_sessions['coin']==coin) & (large_df_of_all_sessions['timeframe_ahead']=='8h')]
#     pbar=tqdm.tqdm(desc=f'processing rows for coin {coin}', total=len(tralalero_tralala))
#     coin_data[coin] = mdfc.get_ohlcv_data(coin=coin,
#                                           start_date=large_df_of_all_sessions['range'].iloc[0].split(' -> ')[0],
#                                           end_date=large_df_of_all_sessions['range'].iloc[-1].split(' -> ')[1],
#                                           add_trades_logs_if_available=False)
#
#     for _,row in tralalero_tralala.iterrows():
#         coin= row['coin']
#         timeframe = row['timeframe_ahead']
#         range1 = row['range']
#         start_date = range1.split(' -> ')[0]
#         end_date = range1.split(' -> ')[1]
#         print(row)
#         try:
#             td = eval(row['theoretical_distance'])
#             tdf = eval(row['theoretical_d_freq'])
#             prd = eval(row['practical_distance'])
#             prdf = eval(row['practical_d_freq'])
#         except Exception as e:
#             td = float(row['theoretical_distance'])
#             tdf = int(row['theoretical_d_freq'])
#             prd = float(row['practical_distance'])
#             prdf = int(row['practical_d_freq'])
#         # print(td, tdf, prd, prdf)
#         # print(type(td), type(tdf), type(prd), type(prdf))
#         ohlcv_data = coin_data[coin]
#         ohlcv_data = ohlcv_data[(ohlcv_data['timestamp']>=start_date) &(ohlcv_data['timestamp']<=end_date)]
#         ohlcv_data.reset_index(drop=True)
#         if tdf != 0:
#             this_nets = []
#             this_cases = []
#             targets = [i*float(td) for i in [1,2,3]]
#             where_iteration = 0
#
#             for j in range(int(tdf)):
#                 net, where_iteration, case = ANH.NOOH_express(df=ohlcv_data, takeouts=[50,25,25], targets=targets, start_index=where_iteration)
#                 this_nets.append(net)
#                 this_cases.append(case)
#                 if case == 'out of range': break
#
#             all_nets_theoretical.append(sum(this_nets))
#             all_cases_theoretical.append(this_cases)
#             # print(f'Theoretical last: {this_nets}, {this_cases}')
#
#         else:
#             all_nets_theoretical.append(0)
#             all_cases_theoretical.append(['nothing happened here'])
#
#
#
#         if prdf!=0:
#             this_nets = []
#             this_cases = []
#             targets = [i * float(prd) for i in [1, 2, 3]]
#             where_iteration = 0
#             for j in range(int(prdf)):
#                 net, where_iteration, case = ANH.NOOH_express(df=ohlcv_data, takeouts=[50, 25, 25], targets=targets,
#                                                               start_index=where_iteration)
#                 this_nets.append(net)
#                 this_cases.append(case)
#                 if case == 'out of range': break
#
#             all_nets_practical.append(sum(this_nets))
#             all_cases_practical.append(this_cases)
#             # print(f'Practical last: {this_nets}, {this_cases}')
#         else:
#             all_nets_practical.append(0)
#             all_cases_practical.append(['nothing happened here'])
#
#
#
#
#         pbar.update(1)
#
#     pbar.close()
#     tralalero_tralala['theoretical net'] = all_nets_theoretical
#     tralalero_tralala['practical net'] = all_nets_practical
#     tralalero_tralala['theoretical cases'] = all_cases_theoretical
#     tralalero_tralala['practical_cases'] = all_cases_practical
#     tralalero_tralala.to_csv(f'collected_theoretical_and_practical_distances_for_hedge_test_3_targets_set_takeouts_50_25_25_{coin.replace('/','_')}_8h.csv')
#     print(f' sum of this coin on this timeframe = : {tralalero_tralala['practical net'].sum()} avg: {tralalero_tralala['practical net'].sum()/len(tralalero_tralala[tralalero_tralala['practical_d_freq']>0])}')
# exit()
