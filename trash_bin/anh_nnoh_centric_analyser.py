import ast
import uuid

import numpy as np
import re
import pandas as pd
from tqdm import tqdm
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
ANH = ANH_backTest()


def safe_parse(value):
    """Parse strings containing arrays, lists, or mixed data into real Python/numpy objects."""
    if pd.isna(value):
        return None
    if not isinstance(value, str):
        return value  # already parsed

    # Normalize whitespace
    text = value.strip()
    if text == "":
        return None

    # Step 1️⃣: detect if it looks like an array or list
    # Some cells might contain "array([1, 2])" without np.
    # Add 'np.' prefix before 'array(' so it can be evaluated safely.
    fixed = re.sub(r'(?<![A-Za-z0-9_.])array\s*\(', 'np.array(', text)

    # Step 2️⃣: try literal_eval first (if it’s a clean Python literal)
    try:
        return ast.literal_eval(fixed)
    except Exception:
        pass

    # Step 3️⃣: safely evaluate with numpy namespace
    try:
        parsed = eval(fixed, {'np': np})
    except Exception as e:
        print(f"⚠️ Could not parse value: {value[:60]} → {e}")
        return value

    # Step 4️⃣: recursively convert np.arrays to lists (if desired)
    def convert(item):
        if isinstance(item, np.ndarray):
            return item
        elif isinstance(item, list):
            return [convert(x) for x in item]
        elif isinstance(item, tuple):
            return tuple(convert(x) for x in item)
        else:
            return item

    return convert(parsed)


df = pd.read_csv("C:/Users/james/Downloads/fianl_.csv")

for col in ["all_predictions", "timeframes of fuels used for predictions"]:
    df[col] = df[col].apply(safe_parse)
    print(f'this col contains dtype {type(df[col].iloc[0])} and example value: {df[col].iloc[0]}')

agg_results_df = pd.DataFrame(columns=['session_net', 'session_avg', 'session_duration', 'all_cases', 'coin', 'tested_on', 'session_idx', 'type_of_analysis'])
results_df = pd.DataFrame(columns=['net', 'duration', 'case', 'coin', 'tested_on', 'session_idx', 'type_of_analysis'])
#AVG PREDICTIONS SECTION
all_coins = df['for_coin'].unique().tolist()
# for coin in all_coins:
#     coin_df = df[df['for_coin'] == coin]
#     all_range = [coin_df['tested_on'].iloc[0].split(' --> ')[0], coin_df['tested_on'].iloc[-1].split(' --> ')[1]]
#     this_coin_data = mdfc.get_ohlcv_data(coin=coin, start_date=all_range[0], end_date=all_range[1])
#     for id_row, row in tqdm(coin_df.iterrows(), total=len(coin_df)):
#         this_preds = row['all_predictions']
#         if not all(x is None for x in this_preds):
#             this_lookback = sum([x[0] for x in this_preds if x is not None])
#             this_central_area = sum([x[1] for x in this_preds if x is not None])
#         else:
#             print(f'skipping because of these_preds: {this_preds}')
#             continue
#
#         if this_lookback == 0 or this_central_area == 0:
#             print(f'skipping because of zero lookback or central area: lookback={this_lookback}, central_area={this_central_area}')
#             continue
#         this_trade_range = [row['tested_on'].split(' --> ')[0], row['tested_on'].split(' --> ')[1]]
#         specific_trade_data = this_coin_data[(this_coin_data['timestamp'] >= this_trade_range[0]) & (this_coin_data['timestamp'] <= this_trade_range[1])]
#         all_pnls, all_durations, all_cases = ANH.NOOH_auto_adjsuted_SUS_CENTRIC(df=specific_trade_data, how_many_targets=3,
#                                                                                         takeouts=[35,35,30],
#                                                                                         look_back=this_lookback,
#                                                                                         central_area=this_central_area,)
#         session_idx = f'{coin}_{row["tested_on"]}_{str(uuid.uuid4())[:8]}'
#         agg_results_df = uiui.append(agg_results_df, {'session_net': sum(all_pnls),
#                                                       'session_avg': np.mean(all_pnls) if all_pnls else 0,
#                                                       'session_duration': np.mean(all_durations) if all_durations else 0,
#                                                       'all_cases': all_cases,
#                                                       'coin': coin,
#                                                       'tested_on': row['tested_on'],
#                                                       'session_idx': session_idx,
#                                                       'type_of_analysis': 'AVG_PREDICTIONS'})
#         for pnl, duration, case in zip(all_pnls, all_durations, all_cases):
#             results_df = uiui.append(results_df, {'net': pnl,
#                                                   'duration': duration,
#                                                   'case': case,
#                                                   'coin': coin,
#                                                   'tested_on': row['tested_on'],
#                                                   'session_idx': session_idx,
#                                                   'type_of_analysis': 'AVG_PREDICTIONS'})
#
#
# #RESULTS
# for coin in all_coins:
#     print(f'Processing results for coin: {coin}')
#     total_net = agg_results_df[agg_results_df['coin'] == coin]['session_net'].sum()
#     avg_net = agg_results_df[agg_results_df['coin'] == coin]['session_net'].mean()
#     all_cases = sum(agg_results_df[agg_results_df['coin'] == coin]['all_cases'].tolist(), [])
#     unique_cases_and_counts_dict = {}
#     for case in all_cases:
#         if case not in unique_cases_and_counts_dict:
#             unique_cases_and_counts_dict[case] = 0
#         unique_cases_and_counts_dict[case] += 1
#     print(f'cases analysis: {unique_cases_and_counts_dict}')
#     print(f'Total net for {coin}: {total_net}, Average net per session: {avg_net}')






#UNIQUE PREDICTIONS SECTION








unique_tf_used = df['timeframes of fuels used for predictions'].iloc[0]


for idx, tf in enumerate(unique_tf_used):
    print(f'ABOUT TIMEFRAME SET: {tf}')
    all_coins = df['for_coin'].unique().tolist()
    all_coins_modified = [x for x in all_coins if x in ['LTC/USDT',' LINK/USDT', 'SOL/USDT', 'ADA/USDT', 'DOT/USDT']]
    for coin in all_coins:
        coin_df = df[df['for_coin'] == coin]
        all_range = [coin_df['tested_on'].iloc[0].split(' --> ')[0], coin_df['tested_on'].iloc[-1].split(' --> ')[1]]
        this_coin_data = mdfc.get_ohlcv_data(coin=coin, start_date=all_range[0], end_date=all_range[1])

        for id_row, row in tqdm(coin_df.iterrows(), total=len(coin_df)):
            this_preds = row['all_predictions'][idx]
            if this_preds is not None:
                this_lookback = this_preds[0]
                this_central_area = this_preds[1]
            else:
                # print(f'skipping because of these_preds: {this_preds}')
                continue

            if this_lookback == 0 or this_central_area == 0:
                # print(f'skipping because of zero lookback or central area: lookback={this_lookback}, central_area={this_central_area}')
                continue

            if this_lookback < 90 or this_central_area >50:
                continue
            this_trade_range = [row['tested_on'].split(' --> ')[0], row['tested_on'].split(' --> ')[1]]
            specific_trade_data = this_coin_data[(this_coin_data['timestamp'] >= this_trade_range[0]) & (this_coin_data['timestamp'] <= this_trade_range[1])]
            # print(f'\tthis range: {this_trade_range}, data len: {len(specific_trade_data)}')
            all_pnls, all_durations, all_cases = ANH.NOOH_auto_adjsuted_SUS_CENTRIC(df=specific_trade_data, how_many_targets=3,
                                                                                            takeouts=[35,35,30],
                                                                                            look_back=this_lookback,
                                                                                            central_area=this_central_area,)

            # print(f"DEBUG {coin} {tf}: {len(all_cases)} cases this session ({len([x for x in all_cases if x == 'out of range'])} out of range) "
            #       f"with pnl sum {sum(all_pnls)} "
            #       f"(look_back={this_lookback}, central_area={this_central_area}, "
            #       f"range={this_trade_range[0]}→{this_trade_range[1]})")

            # print(f'\this session resulted to {len(all_cases)} {len(all_cases)} {len(all_durations)} cases')
            session_idx = f'{coin}_{row["tested_on"]}_{str(uuid.uuid4())[:8]}'
            agg_results_df = uiui.append(agg_results_df, {'session_net': sum(all_pnls),
                                                          'session_avg': np.mean(all_pnls) if all_pnls else 0,
                                                          'session_duration': np.mean(all_durations) if all_durations else 0,
                                                          'all_cases': all_cases,
                                                          'coin': coin,
                                                          'tested_on': row['tested_on'],
                                                          'session_idx': session_idx,
                                                          'type_of_analysis': f'UNIQUE_TF_{tf}'})
            for pnl, duration, case in zip(all_pnls, all_durations, all_cases):
                results_df = uiui.append(results_df, {'net': pnl,
                                                      'duration': duration,
                                                      'case': case,
                                                      'coin': coin,
                                                      'tested_on': row['tested_on'],
                                                      'session_idx': session_idx,
                                                      'type_of_analysis': f'UNIQUE_TF_{tf}'})


    #RESULTS
    for coin in all_coins:
        print(f'\tProcessing results for coin: {coin}')
        total_net = agg_results_df[agg_results_df['coin'] == coin]['session_net'].sum()
        avg_net = agg_results_df[agg_results_df['coin'] == coin]['session_net'].mean()
        all_cases = agg_results_df[agg_results_df['coin'] == coin]['all_cases']
        unique_session_cases = 0
        all_Cases1 = []
        for x in all_cases:
            all_Cases1.extend(x)
            # print(f'\t\t\textended {len(x)} cases total till now {len(all_Cases1)}')
            unique_session_cases+=1
        all_cases = all_Cases1
        unique_cases_and_counts_dict = {}
        for case in all_cases:
            if case not in unique_cases_and_counts_dict:
                unique_cases_and_counts_dict[case] = 0
            unique_cases_and_counts_dict[case] += 1
        print(f'\tcases analysis ({len(all_cases)} and  sessions: {unique_session_cases} or {len(agg_results_df[agg_results_df['coin'] == coin]['all_cases'])}): {unique_cases_and_counts_dict}')
        print(f'\tTotal net for {coin}: {total_net}, Average net per session: {avg_net}')



