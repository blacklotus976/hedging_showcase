import pandas as pd
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
import tqdm
test_start_date = '2025-01-01 00:00:00'
test_end_date = '2025-05-01 00:00:00'
def simulate_dummy_trading(df, start_index, target_multiplier=1, takeouts=[25,25,25,25], stoploss_threshold=1, side='LONG'):
    prices = df['close'].values
    open_price = float(prices[start_index])

    total_pnl = 0
    last_day_data = df.iloc[-60*24:]
    try:
        last_day_data['close'] = last_day_data['close'].apply(lambda x: float(x))
        last_day_data['pnl_change']= (last_day_data['close']-open_price)/open_price*100
    except Exception as e:
        print(last_day_data.head(10))
        exit(e)
    highest_pnl = min(last_day_data['pnl_change'].max(),5) if last_day_data['pnl_change'].max() > 0 else 5
    lowest_pnl = max(last_day_data['pnl_change'].min(), -5) if last_day_data['pnl_change'].min() < 0 else -5
    # print(f'last days range: {highest_pnl} - {lowest_pnl}')
    if side == 'LONG':
        these_targets = [highest_pnl * i * target_multiplier for i in range(1,5)]
    elif side == 'SHORT':
        these_targets = [abs(lowest_pnl * i * target_multiplier) for i in range(1,5)]
    # print(f'Targets: {these_targets}')
    targets_hit = [False] * len(these_targets)
    stoploss = highest_pnl / stoploss_threshold if side == 'LONG' else abs(lowest_pnl) / stoploss_threshold
    # print(f'Stoploss: {stoploss}')
    for price_index in range(start_index, len(prices)):
        current_price = float(prices[price_index])
        current_pnl = (current_price - open_price) / open_price * 100 if side == 'LONG' else (open_price - current_price) / open_price * 100
        if current_pnl <= -stoploss:
            total_pnl = current_pnl
            # print('stoploss hit')
            return total_pnl, price_index, price_index-start_index

        if current_pnl<0 and any(targets_hit):
            last_takeouts = sum([takeouts[i] for i in range(len(takeouts)) if targets_hit[i] == False])
            total_pnl+= current_pnl * last_takeouts/100
            print('returning to open')
            return total_pnl, price_index, price_index-start_index

        for tarindex, target in enumerate(these_targets):
            if current_pnl >= target and targets_hit[tarindex] == False:
                if tarindex == len(these_targets) - 1:
                    total_pnl += current_pnl*takeouts[tarindex]/100
                    print('hit last target')
                    return total_pnl, price_index, price_index-start_index
                targets_hit[tarindex] = True
                total_pnl += current_pnl*takeouts[tarindex]/100

    # print('out of range')
    return total_pnl, price_index, price_index-start_index

df_for_accounts_setup = pd.DataFrame(columns=['account_id', 'how_many_Accounts_used', 'sum_of_all_coins', 'max_win', 'max_loss', 'cases_of_setups'])
df_of_all_trades = pd.DataFrame(columns=['coin', 'side', 'target_multiplier', 'stoploss_multiplier', 'net', 'duration', 'account_id'])
df_of_all_setups = pd.DataFrame(columns=['coin', 'net', 'duration', 'account_id'])
all_coins = [
    "PENGU/USDT",
    "MEME/USDT",
    "CHILLGUY/USDT",
    "WIF/USDT",
    "DOGS/USDT",
    "MUBARAK/USDT",
    "NOT/USDT",
    "POPCAT/USDT",
    # "PNUT/USDT",
    "MELANIA/USDT",
    "BRETT/USDT",
    "AI16Z/USDT",
    "FLOKI/USDT",
    "1000BONK/USDT",
    "MOODENG/USDT",
    "GOAT/USDT",
    "SONIC/USDT",
    "VIRTUAL/USDT",
    "TURBO/USDT",
    "USUAL/USDT",
    "BEAMX/USDT",
    # "TRUMP/USDC",
    "PEPE/USDC",
    # "1000BONK/USDC",
    # "BOME/USDC",
    # "SHIB/USDC",
    # "ORDI/USDC",
    # "PNUT/USDC",
    "BOME/USDT",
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


# Account logic: 3 long, 3 short combos
# active_positions = 6
# hedge_setups = [
#     {'target_multiplier': 0.5, 'stoploss_threshold': 3, 'side': 'LONG'},
#     {'target_multiplier': 1.0, 'stoploss_threshold': 2, 'side': 'LONG'},
#     {'target_multiplier': 1.5, 'stoploss_threshold': 1.5, 'side': 'LONG'},
#     {'target_multiplier': 0.5, 'stoploss_threshold': 3, 'side': 'SHORT'},
#     {'target_multiplier': 1.0, 'stoploss_threshold': 2, 'side': 'SHORT'},
#     {'target_multiplier': 1.5, 'stoploss_threshold': 1.5, 'side': 'SHORT'},
# ]

hedge_setups_variants = {
    "10_accounts": [
        {'target_multiplier': 0.5, 'stoploss_threshold': 3.5, 'side': 'LONG'},
        {'target_multiplier': 0.75, 'stoploss_threshold': 3.0, 'side': 'LONG'},
        {'target_multiplier': 1.0, 'stoploss_threshold': 2.5, 'side': 'LONG'},
        {'target_multiplier': 1.25, 'stoploss_threshold': 2.0, 'side': 'LONG'},
        {'target_multiplier': 1.5, 'stoploss_threshold': 1.5, 'side': 'LONG'},

        {'target_multiplier': 0.5, 'stoploss_threshold': 3.5, 'side': 'SHORT'},
        {'target_multiplier': 0.75, 'stoploss_threshold': 3.0, 'side': 'SHORT'},
        {'target_multiplier': 1.0, 'stoploss_threshold': 2.5, 'side': 'SHORT'},
        {'target_multiplier': 1.25, 'stoploss_threshold': 2.0, 'side': 'SHORT'},
        {'target_multiplier': 1.5, 'stoploss_threshold': 1.5, 'side': 'SHORT'},
    ],

    "4_accounts": [
        {'target_multiplier': 1.0, 'stoploss_threshold': 2.5, 'side': 'LONG'},
        {'target_multiplier': 1.5, 'stoploss_threshold': 1.5, 'side': 'LONG'},
        {'target_multiplier': 1.0, 'stoploss_threshold': 2.5, 'side': 'SHORT'},
        {'target_multiplier': 1.5, 'stoploss_threshold': 1.5, 'side': 'SHORT'},
    ],

    "8_accounts": [
        {'target_multiplier': 0.5, 'stoploss_threshold': 3.5, 'side': 'LONG'},
        {'target_multiplier': 0.75, 'stoploss_threshold': 3.0, 'side': 'LONG'},
        {'target_multiplier': 1.0, 'stoploss_threshold': 2.5, 'side': 'LONG'},
        {'target_multiplier': 1.25, 'stoploss_threshold': 2.0, 'side': 'LONG'},

        {'target_multiplier': 0.5, 'stoploss_threshold': 3.5, 'side': 'SHORT'},
        {'target_multiplier': 0.75, 'stoploss_threshold': 3.0, 'side': 'SHORT'},
        {'target_multiplier': 1.0, 'stoploss_threshold': 2.5, 'side': 'SHORT'},
        {'target_multiplier': 1.25, 'stoploss_threshold': 2.0, 'side': 'SHORT'},
    ],

    "16_accounts": [
        {'target_multiplier': 0.25, 'stoploss_threshold': 4.0, 'side': 'LONG'},
        {'target_multiplier': 0.5, 'stoploss_threshold': 3.5, 'side': 'LONG'},
        {'target_multiplier': 0.75, 'stoploss_threshold': 3.0, 'side': 'LONG'},
        {'target_multiplier': 1.0, 'stoploss_threshold': 2.5, 'side': 'LONG'},
        {'target_multiplier': 1.25, 'stoploss_threshold': 2.0, 'side': 'LONG'},
        {'target_multiplier': 1.5, 'stoploss_threshold': 1.5, 'side': 'LONG'},
        {'target_multiplier': 1.75, 'stoploss_threshold': 1.25, 'side': 'LONG'},
        {'target_multiplier': 2.0, 'stoploss_threshold': 1.0, 'side': 'LONG'},

        {'target_multiplier': 0.25, 'stoploss_threshold': 4.0, 'side': 'SHORT'},
        {'target_multiplier': 0.5, 'stoploss_threshold': 3.5, 'side': 'SHORT'},
        {'target_multiplier': 0.75, 'stoploss_threshold': 3.0, 'side': 'SHORT'},
        {'target_multiplier': 1.0, 'stoploss_threshold': 2.5, 'side': 'SHORT'},
        {'target_multiplier': 1.25, 'stoploss_threshold': 2.0, 'side': 'SHORT'},
        {'target_multiplier': 1.5, 'stoploss_threshold': 1.5, 'side': 'SHORT'},
        {'target_multiplier': 1.75, 'stoploss_threshold': 1.25, 'side': 'SHORT'},
        {'target_multiplier': 2.0, 'stoploss_threshold': 1.0, 'side': 'SHORT'},
    ],

    "20_accounts": [
        {'target_multiplier': 0.25, 'stoploss_threshold': 4.0, 'side': 'LONG'},
        {'target_multiplier': 0.5, 'stoploss_threshold': 3.5, 'side': 'LONG'},
        {'target_multiplier': 0.75, 'stoploss_threshold': 3.0, 'side': 'LONG'},
        {'target_multiplier': 1.0, 'stoploss_threshold': 2.5, 'side': 'LONG'},
        {'target_multiplier': 1.25, 'stoploss_threshold': 2.0, 'side': 'LONG'},
        {'target_multiplier': 1.5, 'stoploss_threshold': 1.5, 'side': 'LONG'},
        {'target_multiplier': 1.75, 'stoploss_threshold': 1.25, 'side': 'LONG'},
        {'target_multiplier': 2.0, 'stoploss_threshold': 1.0, 'side': 'LONG'},
        {'target_multiplier': 2.25, 'stoploss_threshold': 0.85, 'side': 'LONG'},
        {'target_multiplier': 2.5, 'stoploss_threshold': 0.75, 'side': 'LONG'},

        {'target_multiplier': 0.25, 'stoploss_threshold': 4.0, 'side': 'SHORT'},
        {'target_multiplier': 0.5, 'stoploss_threshold': 3.5, 'side': 'SHORT'},
        {'target_multiplier': 0.75, 'stoploss_threshold': 3.0, 'side': 'SHORT'},
        {'target_multiplier': 1.0, 'stoploss_threshold': 2.5, 'side': 'SHORT'},
        {'target_multiplier': 1.25, 'stoploss_threshold': 2.0, 'side': 'SHORT'},
        {'target_multiplier': 1.5, 'stoploss_threshold': 1.5, 'side': 'SHORT'},
        {'target_multiplier': 1.75, 'stoploss_threshold': 1.25, 'side': 'SHORT'},
        {'target_multiplier': 2.0, 'stoploss_threshold': 1.0, 'side': 'SHORT'},
        {'target_multiplier': 2.25, 'stoploss_threshold': 0.85, 'side': 'SHORT'},
        {'target_multiplier': 2.5, 'stoploss_threshold': 0.75, 'side': 'SHORT'},
    ]
}



for hedge_setups in hedge_setups_variants.keys():
    how_many_accounts_used = int(hedge_setups.split('_')[0])
    these_accounts = hedge_setups_variants[hedge_setups]
    print(f'Starting variant of {how_many_accounts_used} accounts')
    all_sessions_pnls = []
    all_sessions_durations = []

    for coin in all_coins:

        this_df = mdfc.get_ohlcv_data(coin=coin, start_date=test_start_date, end_date=test_end_date)
        if len(this_df)<1440*25*3:
            print(f'Not enough data for {coin}')
            continue
        start_index = 60*24 +1


        print(f'Test start : {this_df['timestamp'].iloc[0]}')
        while start_index < len(this_df) - 1:
            current_end_indexes = []
            all_pnls = []
            durations = []
            for setup in these_accounts:

                total_pnl, end_index, total_duration = simulate_dummy_trading(
                    df=this_df,
                    start_index=start_index,
                    target_multiplier=setup['target_multiplier'],
                    stoploss_threshold=setup['stoploss_threshold'],
                    side=setup['side']
                )
                df_of_all_trades = uiui.append(df_of_all_trades, {
                    'coin':coin, 'side':setup['side'], 'target_multiplier':setup['target_multiplier'], 'stoploss_multiplier':setup['stoploss_threshold'], 'net':total_pnl, 'duration':total_duration, 'account_id':hedge_setups
                })
                print(f'\t\tThis trade was: {df_of_all_trades.iloc[-1]}')
                # print(f'trade result : {total_pnl}, status: {'WON' if total_pnl > 0 else 'LOST'}, duration: {total_duration} minutes')
                all_pnls.append(total_pnl)
                durations.append(total_duration)
                current_end_indexes.append(end_index)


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

        # total_trades = len(all_sessions_pnls)
        # net = sum(all_sessions_pnls)
        # avg_net = net / total_trades if total_trades > 0 else 0
        # win_rate = sum(1 for pnl in all_sessions_pnls if pnl > 0) / total_trades if total_trades > 0 else 0
        # avg_trade_duration = sum(all_sessions_durations) / total_trades if total_trades > 0 else 0
        #
        #
        #
        # print(f'Coin: {coin}, Net: {net:.2f}, Cases: {total_trades}, Avg Net: {avg_net:.2f}, '
        #       f'Win Rate: {win_rate:.2%}, Avg Trade Duration: {avg_trade_duration:.2f} minutes')
        # print(f'Teste end : {this_df['timestamp'].iloc[-1]}')


    df_for_accounts_setup = uiui.append(df_of_all_setups, {
        'account_id':hedge_setups, 'how_many_Accounts_used':how_many_accounts_used, 'sum_of_all_coins':sum(all_sessions_pnls), 'max_win':max(all_sessions_pnls), 'max_loss':min(all_sessions_pnls), 'cases_of_setups':len(all_sessions_pnls)
    })
    print(f'\n\n\nAccount: {hedge_setups} resulted:\n{df_for_accounts_setup.iloc[-1]}\n\n\n\n')

df_for_accounts_setup.to_csv('hedge_setups.csv', index=False)
df_of_all_trades.to_csv('all_trades.csv', index=False)
df_of_all_setups.to_csv('all_setups.csv', index=False)

unique_accounts = df_for_accounts_setup['account_id'].unique()
print(f'Unique accounts: {unique_accounts}')
#calculate net per account by suming all trades
df_per_account = df_of_all_trades.groupby('account_id')['net'].sum().reset_index()

print(f'Net per account:\n{df_per_account}')
import pandas as pd
fiile_path = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/Algorithms/all_trades_obh.csv'
df = pd.read_csv(fiile_path)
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







