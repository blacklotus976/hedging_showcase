import ast
from datetime import datetime
import pandas as pd
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
import tqdm
test_start_date = '2025-01-01 00:00:00'
test_end_date = '2025-05-01 00:00:00'

def simulate_obh(df, start_index, target_multiplier=1, takeouts=[0,35,35,30], stoploss_adjustment=None, print_statements=False):
    prices = df['close'].values
    open_price = float(prices[start_index])
    total_pnl = 0
    last_day_data = df.iloc[-60*24:]
    last_day_data['close'].apply(lambda x: float(x))
    try:
        last_day_data['pnl_change']= (last_day_data['close']-open_price)/open_price*100
    except Exception as e:
        print(last_day_data.head(10))
        print(e)
        return 0, start_index, -1, [None,None]
    highest_pnl = min(last_day_data['pnl_change'].max(),5) if last_day_data['pnl_change'].max() > 0 else 5
    lowest_pnl = max(last_day_data['pnl_change'].min(), -5) if last_day_data['pnl_change'].min() < 0 else -5
    long_targets = [highest_pnl * i * target_multiplier for i in range(1,5)]
    short_targets = [abs(lowest_pnl * i * target_multiplier) for i in range(1,5)]
    long_breakout = long_targets[0]
    short_breakout = short_targets[0]
    targets_hit = [False] * len(long_targets)
    broke_out = False
    side = 'undefined'
    if print_statements:
        print(f'\n\nOpen price: {open_price}, targets: {long_targets}, stoploss adjustment: {stoploss_adjustment}')
    for price_index in range(start_index, len(prices)):
        current_price = float(prices[price_index])
        long_current_pnl = (current_price - open_price) / open_price * 100
        short_current_pnl = (open_price - current_price) / open_price * 100
        if not broke_out:
            if long_current_pnl > long_breakout:
                side='LONG'
                broke_out = True
                total_pnl+=short_current_pnl
                if stoploss_adjustment is not None:
                    stop = long_breakout/stoploss_adjustment
                else:
                    stop = 0
                if print_statements:
                    print(f'LONG breakout at {long_current_pnl}%, stoploss set to {stop}. Logged the stop of other position with RoI: {short_current_pnl}%')
                continue
            if short_current_pnl > short_breakout:
                side='SHORT'
                broke_out = True
                total_pnl+=long_current_pnl
                if stoploss_adjustment is not None:
                    stop = short_breakout/stoploss_adjustment
                else:
                    stop = 0
                if print_statements:
                    print(f'SHORT breakout at {short_current_pnl}%, stoploss set to {stop}. Logged the stop of other position with RoI: {long_current_pnl}%')
                continue
            continue
        else:
            if side == 'LONG':
                if long_current_pnl<=stop:
                    remaining_amount = sum([takeouts[i] for i in range(len(long_targets)) if targets_hit[i] is False])
                    total_pnl+=long_current_pnl * remaining_amount/100
                    if print_statements: print(
                        f'STOP HIT, currently realising: {long_current_pnl * remaining_amount / 100} remaining active, remaining ammount was: {remaining_amount}')
                    if not any(targets_hit):
                        if print_statements:
                            print(f'STOPLOSS hit at {long_current_pnl}%, closing position. Total amount = {total_pnl}, one position lost {-short_targets[0]}%, the other stopped at {long_current_pnl}%')
                    else:
                        if print_statements:
                            print(f'Returned to STOP after having hit a least a target, total profit : {total_pnl}')
                    return total_pnl, price_index, price_index-start_index, [df['timestamp'].iloc[start_index], df['timestamp'].iloc[price_index]]

                for tarindex in range(1, len(long_targets)):
                    if long_current_pnl >= long_targets[tarindex] and targets_hit[tarindex] == False:
                        if tarindex == len(long_targets) - 1:
                            if print_statements:
                                print(f'LONG ACED. Total profit = {total_pnl}')
                            total_pnl += long_current_pnl*takeouts[tarindex]/100
                            return total_pnl, price_index, price_index-start_index, [df['timestamp'].iloc[start_index], df['timestamp'].iloc[price_index]]
                        targets_hit[tarindex] = True
                        total_pnl += long_current_pnl*takeouts[tarindex]/100
                        if print_statements:
                            print(f'LONG target {tarindex} hit at {long_current_pnl}%, securing profit of {long_current_pnl*takeouts[tarindex]/100}')
                        continue

                for tarindex in range(1, len(long_targets)-1):
                    if long_current_pnl <= long_targets[tarindex] and targets_hit[tarindex+1] == True:
                        #we close

                        remaining_long_takeouts = sum([takeouts[i] for i in range(len(short_targets)) if targets_hit[i] == False])
                        total_pnl += long_current_pnl * remaining_long_takeouts / 100
                        if print_statements:
                            print(f'Max target hit was {tarindex+1}, dropped below target {tarindex} and closed with total pnl of {total_pnl}')
                        return total_pnl, price_index, price_index-start_index, [df['timestamp'].iloc[start_index], df['timestamp'].iloc[price_index]]
            elif side == 'SHORT':
                if short_current_pnl<=stop:

                    remaining_amount = sum([takeouts[i] for i in range(len(takeouts)) if targets_hit[i] is False])
                    total_pnl += short_current_pnl * remaining_amount / 100
                    if print_statements: print(f'STOP HIT, currently realising: {short_current_pnl * remaining_amount / 100} remaining active, remaining ammount was: {remaining_amount}')
                    if not any(targets_hit):
                        if print_statements:
                            print(f'STOPLOSS hit at {short_current_pnl}%, closing position. Total amount = {total_pnl}, one position lost {-long_targets[0]}%, the other stopped at {short_current_pnl}%')
                    else:
                        if print_statements:
                            print(f'Returned to STOP after having hit a least a target, total profit : {total_pnl}')
                    return total_pnl, price_index, price_index-start_index, [df['timestamp'].iloc[start_index], df['timestamp'].iloc[price_index]]
                for tarindex in range(1, len(short_targets)):
                    if short_current_pnl >= short_targets[tarindex] and targets_hit[tarindex] == False:
                        if tarindex == len(short_targets) - 1:
                            total_pnl += short_current_pnl*takeouts[tarindex]/100
                            if print_statements:
                                print(f'SHORT ACED. Total profit = {total_pnl}')
                            return total_pnl, price_index, price_index-start_index, [df['timestamp'].iloc[start_index], df['timestamp'].iloc[price_index]]
                        targets_hit[tarindex] = True
                        total_pnl += short_current_pnl*takeouts[tarindex]/100
                        if print_statements:
                            print(f'SHORT target {tarindex} hit at {short_current_pnl}%, securing profit of {short_current_pnl*takeouts[tarindex]/100}')
                        continue


                for tarindex in range(1, len(short_targets)-1):
                    if short_current_pnl <= short_targets[tarindex] and targets_hit[tarindex+1] == True:
                        #we close
                        remaining_short_takeouts = sum([takeouts[i] for i in range(len(takeouts)) if targets_hit[i] == False])
                        total_pnl += short_current_pnl * remaining_short_takeouts / 100
                        if print_statements:
                            print(f'Max target hit was {tarindex+1}, dropped below target {tarindex} and closed with total pnl of {total_pnl}')
                        return total_pnl, price_index, price_index-start_index, [df['timestamp'].iloc[start_index], df['timestamp'].iloc[price_index]]
        continue

    return total_pnl, price_index, price_index-start_index, [df['timestamp'].iloc[start_index], df['timestamp'].iloc[price_index]]


def analyze_coin_data(data, start_date_str, end_date_str):

    start_date = datetime.strptime(start_date_str, "%Y-%m-%d %H:%M:%S")
    end_date = datetime.strptime(end_date_str, "%Y-%m-%d %H:%M:%S")
    date_difference = end_date - start_date

    # Get the total number of days
    total_days = date_difference.days
    results = {}

    total_net = 0
    net_by_period = {'beginning': 0, 'middle': 0, 'end': 0}
    for pnl, range in data:
        trade_start_str = range[0]
        trade_end_str = range[1]
        trade_start = datetime.strptime(str(trade_start_str), "%Y-%m-%d %H:%M:%S")
        trade_end = datetime.strptime(str(trade_end_str), "%Y-%m-%d %H:%M:%S")

        # Check if the trade falls within the specified date range
        if trade_end < start_date or trade_start > end_date:
            continue

        total_net += pnl

        # Determine where the trade falls in the period
        if trade_end < start_date + (end_date - start_date) / 3:
            net_by_period['beginning'] += pnl
        elif trade_end > start_date + 2 * (end_date - start_date) / 3:
            net_by_period['end'] += pnl
        else:
            net_by_period['middle'] += pnl

    all_net = sum(x[0] for x in data)
    net_by_period['beginning'] = net_by_period['beginning'] / all_net * 100 if all_net !=0 else 0
    net_by_period['middle'] = net_by_period['middle'] / all_net * 100 if all_net != 0 else 0
    net_by_period['end'] = net_by_period['end'] / all_net * 100 if all_net != 0 else 0
    return net_by_period, total_days




df_of_all_trades = pd.DataFrame(columns=['coin', 'target_multiplier', 'stoploss_multiplier', 'net', 'duration', 'range', 'account_id'])
df_of_all_setups = pd.DataFrame(columns=['coin', 'net', 'duration', 'account_id'])
all_coins = [
    # "BTC/USDT",
    # "ETH/USDT",
    "SOL/USDT",
    "ADA/USDT",
    # "LTC/USDT",
    "DOGE/USDT",
    # "XRP/USDT",
    "YFI/USDT",
    "PENGU/USDT",
    "MEME/USDT",
    "CHILLGUY/USDT",
    "WIF/USDT",
    "DOGS/USDT",
    "MUBARAK/USDT",
    "NOT/USDT",
    "POPCAT/USDT",
    "MELANIA/USDT",
    "BRETT/USDT",
    "AI16Z/USDT",
    "FLOKI/USDT",
    "MOODENG/USDT",
    "GOAT/USDT",
    "SONIC/USDT",
    "VIRTUAL/USDT",
    "TURBO/USDT",
    "USUAL/USDT",
    "BEAMX/USDT",
    "PEPE/USDT",
    "PONKE/USDT",
    "ZK/USDT",
    "KAIA/USDT",
    "VINE/USDT",
    "TST/USDT",
    "TOKEN/USDT",
    "CKB/USDT",
    "AIXBT/USDT",
    "POL/USDT",
    "EIGEN/USDT"
]

# all_coins = [
#     "XRP/USDT",
#     "SOL/USDT",
#     "DOGE/USDT",
#     "ADA/USDT",
#     "TRX/USDT",
#     "SUI/USDT",
#     "LINK/USDT",
#     "AVAX/USDT",
#     "XLM/USDT",
#     "TON/USDT",
#     "HBAR/USDT",
#     "SHIB/USDT",
#     "BCH/USDT",
#     "DOT/USDT",
#     "LTC/USDT",
#
#     # "XMR/USDT",
#     "ALGO/USDT",  # Algorand
#     "CHZ/USDT",  # Chiliz
#     "SAND/USDT",  # The Sandbox
#     "AXS/USDT",  # Axie Infinity
#     "ICP/USDT",  # Internet Computer
#     "NEAR/USDT",  # Near Protocol
#     "ZIL/USDT",  # Zilliqa
#     "KSM/USDT",  # Kusama
#     "FLOKI/USDT",  # Floki Inu
#     "PUMP/USDT",  # Pump Coin
# ]

# all_coins = [
#     "SOL/USDT",
#     "ADA/USDT",
#     "LTC/USDT",
#     "DOGE/USDT",
#     "XRP/USDT",
#     "YFI/USDT",
#     "PENGU/USDT",
#     "MEME/USDT",
#     "CHILLGUY/USDT",
#     "WIF/USDT",
#     "DOGS/USDT",
#     "MUBARAK/USDT",
#     "NOT/USDT",
#     "POPCAT/USDT",
#     "MELANIA/USDT",
#     "BRETT/USDT",
#     "AI16Z/USDT",
#     # "FLOKI/USDT",
#     # "MOODENG/USDT",
#     # "GOAT/USDT",
#     # "SONIC/USDT",
#     # "VIRTUAL/USDT",
#     # "TURBO/USDT",
#     # "USUAL/USDT",
#     # "BEAMX/USDT",
#     "PEPE/USDT",
#     # "PONKE/USDT",
#     # "ZK/USDT",
#     # "KAIA/USDT",
#     # "VINE/USDT",
#     # "TST/USDT",
#     # "TOKEN/USDT",
#     # "CKB/USDT",
#     # "AIXBT/USDT",
#     # "POL/USDT",
#     # "EIGEN/USDT",
#     # "FLOKI/USDT",
#     # "CHZ/USDT",
#     # "LINK/USDT"
# ]

hedge_setups_variants = {
    # "10_accounts": [
    #     {'target_multiplier': 0.5, 'stoploss_threshold': 3.5},
    #     {'target_multiplier': 0.75, 'stoploss_threshold': 3.0},
    #     {'target_multiplier': 1.0, 'stoploss_threshold': 2.5},
    #     {'target_multiplier': 1.25, 'stoploss_threshold': 2.0},
    #     {'target_multiplier': 1.5, 'stoploss_threshold': 1.5},
    #     {'target_multiplier': 1.75, 'stoploss_threshold': 1.25},
    #     {'target_multiplier': 2.0, 'stoploss_threshold': 1.0},
    #     {'target_multiplier': 2.25, 'stoploss_threshold': 1},
    #     {'target_multiplier': 2.5, 'stoploss_threshold': 1},
    #     {'target_multiplier': 3, 'stoploss_threshold': 1},
    #
    #
    # ],

    "4_accounts": [
        {'target_multiplier': 1.0, 'stoploss_threshold': 2.5},
        {'target_multiplier': 1.5, 'stoploss_threshold': 1.5},
        {'target_multiplier': 1.0, 'stoploss_threshold': 2.5},
        {'target_multiplier': 1.5, 'stoploss_threshold': 1.5},
    ],

    "4_accounts_extremer_symmetrical":[
        {'target_multiplier': 3, 'stoploss_threshold': 3},
        {'target_multiplier': 2.5, 'stoploss_threshold': 2.5},
        {'target_multiplier': 2, 'stoploss_threshold': 2},
        {'target_multiplier': 1.5, 'stoploss_threshold': 1.5},
    ],

    "4_accounts_extremer_custom":[
            {'target_multiplier': 1.75, 'stoploss_threshold': 1.75},
            {'target_multiplier': 1.5, 'stoploss_threshold': 1.5},
            {'target_multiplier': 1.25, 'stoploss_threshold': 1.25},
            {'target_multiplier': 1, 'stoploss_threshold': 1},
        ],

    "21_extra_to_fill_space":[
            {'target_multiplier': 1, 'stoploss_threshold': 1},
            {'target_multiplier': 1.5, 'stoploss_threshold': 1},
            {'target_multiplier': 2, 'stoploss_threshold': 1},
            {'target_multiplier': 2.5, 'stoploss_threshold': 1},
            {'target_multiplier': 3, 'stoploss_threshold': 1},
            {'target_multiplier': 3.5, 'stoploss_threshold': 1},
            {'target_multiplier': 4, 'stoploss_threshold': 1},
            {'target_multiplier': 1, 'stoploss_threshold': 2},
            {'target_multiplier': 1.5, 'stoploss_threshold': 2},
            {'target_multiplier': 2, 'stoploss_threshold': 2},
            {'target_multiplier': 2.5, 'stoploss_threshold': 2},
            {'target_multiplier': 3, 'stoploss_threshold': 2},
            {'target_multiplier': 3.5, 'stoploss_threshold': 2},
            {'target_multiplier': 4, 'stoploss_threshold': 2},
            {'target_multiplier': 1, 'stoploss_threshold': 3},
            {'target_multiplier': 1.5, 'stoploss_threshold': 3},
            {'target_multiplier': 2, 'stoploss_threshold': 3},
            {'target_multiplier': 2.5, 'stoploss_threshold': 3},
            {'target_multiplier': 3, 'stoploss_threshold': 3},
            {'target_multiplier': 3.5, 'stoploss_threshold': 3},
            {'target_multiplier': 4, 'stoploss_threshold': 3},
        ],

    #
    # "8_accounts": [
    #     {'target_multiplier': 0.5, 'stoploss_threshold': 3.5},
    #     {'target_multiplier': 0.75, 'stoploss_threshold': 3.0},
    #     {'target_multiplier': 1.0, 'stoploss_threshold': 2.5},
    #     {'target_multiplier': 1.25, 'stoploss_threshold': 2.0},
    #     {'target_multiplier': 1.5, 'stoploss_threshold': 1.5},
    #     {'target_multiplier': 1.75, 'stoploss_threshold': 1.25},
    #     {'target_multiplier': 2.0, 'stoploss_threshold': 1.0},
    #     {'target_multiplier': 2.25, 'stoploss_threshold': 1},
    # ],
}

coin_analysis_data = {coin: [] for coin in all_coins}
coin_ranges = {coin: [] for coin in all_coins}


for hedge_setups in hedge_setups_variants.keys():
    how_many_accounts_used = int(hedge_setups.split('_')[0])
    these_accounts = hedge_setups_variants[hedge_setups]
    print(f'Starting variant of {how_many_accounts_used} accounts')
    all_sessions_pnls = []
    all_sessions_durations = []

    for coin in all_coins:
        broke=False
        this_df = mdfc.get_ohlcv_data(coin=coin, start_date=test_start_date, end_date=test_end_date)
        coin_ranges[coin] = [this_df['timestamp'].iloc[0], this_df['timestamp'].iloc[-1]]
        print(f'Update coin range of {coin}: {coin_ranges[coin]}')

        for _,row in this_df.iterrows():
            for coloumn in this_df.columns:
                if row[coloumn] == coloumn:
                    print(f'dropping row {this_df.iloc[_]}')
                    this_df.drop(_)

        # if len(this_df)<1440*25*3:
        #     print(f'Not enough data for {coin}')
        #     continue
        start_index = 60*24 +1


        print(f'Test start : {this_df['timestamp'].iloc[0]}')
        while start_index < len(this_df) - 1:
            current_end_indexes = []
            all_pnls = []
            durations = []
            for setup in these_accounts:

                total_pnl, end_index, total_duration, trade_range = simulate_obh(
                    df=this_df,
                    start_index=start_index,
                    target_multiplier=setup['target_multiplier'],
                    stoploss_adjustment=setup['stoploss_threshold'],
                    print_statements=False
                )
                if total_duration ==-1:
                    broke=True
                df_of_all_trades = uiui.append(df_of_all_trades, {
                    'coin':coin, 'target_multiplier':setup['target_multiplier'], 'stoploss_multiplier':setup['stoploss_threshold'], 'net':total_pnl, 'duration':total_duration, 'account_id':hedge_setups, 'range':trade_range
                })
                # coin_analysis_data[coin].append([total_pnl, trade_range])
                print(f'\t\tThis trade was: {df_of_all_trades.iloc[-1]}')
                # print(f'trade result : {total_pnl}, status: {'WON' if total_pnl > 0 else 'LOST'}, duration: {total_duration} minutes')
                all_pnls.append(total_pnl)
                durations.append(total_duration)
                current_end_indexes.append(end_index)
            if broke:
                break

            this_setup_net = sum(all_pnls[-how_many_accounts_used:])
            this_setup_duration = sum(durations[-how_many_accounts_used:])
            df_of_all_setups = uiui.append(df_of_all_setups, {
                'coin':coin, 'net':this_setup_net, 'duration':this_setup_duration, 'account_id':hedge_setups
            })
            print(f'\tThis setup was: {df_of_all_setups.iloc[-1]}')
            # print(f'\n\nThis setups net was: {this_setup_net}\n\n')
            all_sessions_pnls.append(this_setup_net)
            all_sessions_durations.append(this_setup_duration)
            if not current_end_indexes:
                break
            start_index = max(current_end_indexes) + 1

        total_trades = len(all_sessions_pnls)
        net = sum(all_sessions_pnls)
        avg_net = net / total_trades if total_trades > 0 else 0
        win_rate = sum(1 for pnl in all_sessions_pnls if pnl > 0) / total_trades if total_trades > 0 else 0
        avg_trade_duration = sum(all_sessions_durations) / total_trades if total_trades > 0 else 0



        print(f'Coin: {coin}, Net: {net:.2f}, Cases: {total_trades}, Avg Net: {avg_net:.2f}, '
              f'Win Rate: {win_rate:.2%}, Avg Trade Duration: {avg_trade_duration:.2f} minutes on account: {hedge_setups}')
        print(f'Teste end : {this_df['timestamp'].iloc[-1]}')




    df_for_accounts_setup = uiui.append(df_of_all_setups, {
        'account_id':hedge_setups, 'how_many_Accounts_used':how_many_accounts_used, 'sum_of_all_coins':sum(all_sessions_pnls), 'max_win':max(all_sessions_pnls), 'max_loss':min(all_sessions_pnls), 'cases_of_setups':len(all_sessions_pnls)
    })
    print(f'\n\n\nAccount: {hedge_setups} resulted:\n{df_for_accounts_setup.iloc[-1]}\n\n\n\n')


grouped = df_of_all_trades.groupby(['coin', 'target_multiplier', 'stoploss_multiplier'])
for (coin, target_multiplier, stoploss_multiplier), group in grouped:
    for index, row in group.iterrows():
        coin_analysis_data[coin].append([row['net'], row['range']])


unique_accounts = df_of_all_trades['account_id'].unique()
print(f'Unique accounts: {unique_accounts}')
#calculate net per account by suming all trades
df_per_account = df_of_all_trades.groupby('account_id')['net'].sum().reset_index()
print(f'Net per account:\n{df_per_account}')

# df_of_all_trades.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/Algorithms/all_trades_obh.csv')
# fiile_path = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/Algorithms/all_trades_obh.csv'
#
# df = pd.read_csv(fiile_path)
df = df_of_all_trades
unique_accounts = df['account_id'].unique()
print(f'Unique accounts: {unique_accounts}')

pnl_per_account = df.groupby('account_id')['net'].sum().reset_index()
print(pnl_per_account)

max_pnl_per_account = df.groupby('account_id')['net'].max().reset_index()
print(max_pnl_per_account)

min_pnl_per_account = df.groupby('account_id')['net'].min().reset_index()
print(min_pnl_per_account)

avg_pnl_per_account = df.groupby('account_id')['net'].mean().reset_index()
print(avg_pnl_per_account)

win_rate_per_account = df.groupby('account_id')['net'].apply(lambda x: (x > 0).sum() / len(x)).reset_index(name='win_rate')
print(win_rate_per_account)

avg_win_per_account = df[df['net'] > 0].groupby('account_id')['net'].mean().reset_index(name='avg_win')
print(avg_win_per_account)

avg_loss_per_account = df[df['net'] < 0].groupby('account_id')['net'].mean().reset_index(name='avg_loss')
print(avg_loss_per_account)

total_trades_per_account = df.groupby('account_id')['net'].count().reset_index()
print(total_trades_per_account)

summary = df.groupby(['account_id', 'coin']).agg(
    total_net=('net', 'sum'),
    avg_net=('net', 'mean'),
    trades_count=('net', 'count'),
    win_rate=('net', lambda x: (x > 0).sum() / len(x)),
    avg_win=('net', lambda x: x[x > 0].mean() if (x > 0).any() else 0),
    avg_loss=('net', lambda x: x[x < 0].mean() if (x < 0).any() else 0)
).reset_index()
print(summary)



summary_by_combo = df.groupby(['coin', 'target_multiplier', 'stoploss_multiplier']).agg(
    total_net=('net', 'sum'),
    avg_net=('net', 'mean'),
    trades_count=('net', 'count'),
    win_rate=('net', lambda x: (x > 0).sum() / len(x)),
    avg_win=('net', lambda x: x[x > 0].mean() if (x > 0).any() else 0),
    avg_loss=('net', lambda x: x[x < 0].mean() if (x < 0).any() else 0),

).reset_index()

print(coin_ranges)

# print(summary_by_combo.head(5))
net_by_periods = []
total_days = []
consequtive_losses = []
consequtive_wins = []
max_win = []
max_loss = []

def max_consecutive_losses(pnls):
    max_losses = 0
    current_losses = 0

    for pnl in pnls:
        if pnl < 0:  # Check if the PnL is a loss
            current_losses += 1
            max_losses = max(max_losses, current_losses)  # Update max if current streak is longer
        else:
            current_losses = 0  # Reset the count if there's a profit

    return max_losses

def max_consecutive_wins(pnls):
    max_losses = 0
    current_losses = 0

    for pnl in pnls:
        if pnl > 0:  # Check if the PnL is a loss
            current_losses += 1
            max_losses = max(max_losses, current_losses)  # Update max if current streak is longer
        else:
            current_losses = 0  # Reset the count if there's a profit

    return max_losses

for _, row in summary_by_combo.iterrows():
    coin = row['coin']
    start_date = coin_ranges[coin][0]
    end_date = coin_ranges[coin][1]

    # Filter the original DataFrame for the current group
    filtered_data = df[
        (df['coin'] == coin) &
        (df['target_multiplier'] == row['target_multiplier']) &
        (df['stoploss_multiplier'] == row['stoploss_multiplier'])]
    # Prepare the data for analyze_coin_data
    # print(filtered_data.head(5))


    trade_data = [(row['net'], ast.literal_eval(row['range']) if isinstance((row['range']),str) else row['range']) for _, row in filtered_data.iterrows()]
    # print(trade_data)
    if None in [x[1] for x in trade_data]:
        net_by_period, total = {'beginning': 0, 'middle': 0, 'end': 0}, None
    else:
        # Call analyze_coin_data with the prepared data and the date range
        net_by_period, total = analyze_coin_data(trade_data, start_date, end_date)

    # Append the result to the list
    net_by_periods.append(net_by_period)
    total_days.append(total)
    consequtive_losses.append(max_consecutive_losses([x[0] for x in trade_data]))
    consequtive_wins.append(max_consecutive_wins([x[0] for x in trade_data]))
    max_win.append(max([x[0] for x in trade_data]))
    max_loss.append(min(x[0] for x in trade_data))

# Add the net_by_period results as a new column to the summary DataFrame
summary_by_combo['net_by_period'] = net_by_periods
summary_by_combo['total_days'] = total_days
summary_by_combo['max_win'] = max_win
summary_by_combo['max_drawdown']=max_loss
summary_by_combo['consequtive_wins']=consequtive_wins
summary_by_combo['consequtive_losses']=consequtive_losses



print(summary_by_combo)
summary_by_combo.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/Algorithms/final_report_maybe.csv')
df_of_all_trades.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/Algorithms/final_report_maybe_Trades.csv')