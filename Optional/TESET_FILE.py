from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
import pandas as pd
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
import tqdm
start_date = '2024-01-01 00:00:00'
end_date = '2025-10-01 00:00:00'
coins = ['BTC/USDT', 'ETH/USDT', 'SOL/USDT']
all_available_targets = [1,2,3,4,5,6,7,10,15,20,25,30]
all_available_days = [1,2,3,8,15]


generic_full_logs_df = pd.DataFrame(columns=['coin', 'open', 'close','max_pct', 'min_pct','days','final_move_pct', 'started', 'target', 'strikes', 'intristic_worth_long_short'])

pbar = tqdm.tqdm(total=len(all_available_days)*len(all_available_targets)*len(coins), desc='Iterating be patient deep[s')
for coin in coins:
    coin_data = mdfc.get_ohlcv_data(coin=coin, start_date=start_date, end_date=end_date)
    for day in all_available_days:
        for target in all_available_targets:
            start = coin_data['timestamp'].iloc[0]
            end = coin_data['timestamp'].iloc[-1]
            while start < end:
                this_start = start
                this_end = uiui.add_time(this_start, day, 'day')
                specific_data = coin_data[(coin_data['timestamp']>=this_start) & (coin_data['timestamp']<=this_end)]
                open = specific_data['open'].iloc[0]
                close = specific_data['close'].iloc[-1]
                max_pct = (max(specific_data['close']) - open )/ open *100
                min_pct = (min(specific_data['close']) - open )/ open *100
                final_pct = (close -open)/open *100
                strike_long, strike_short = [target*open/100 + open, open - target*open/100]
                intristics = [max(0, close - strike_long), max(0, strike_short - close)]
                this_new_obj = {
                    'coin':coin,
                    'open':open,
                    'close':close,
                    'max_pct':max_pct,
                    'min_pct':min_pct,
                    'days':day,
                    'final_move_pct':final_pct,
                    'started':this_start,
                    'target':target,
                    'strikes':[strike_long, strike_short],
                    'intristic_worth_long_short': intristics
                }
                generic_full_logs_df = uiui.append(generic_full_logs_df, this_new_obj)
                if len(generic_full_logs_df)>100:
                    generic_full_logs_df.to_csv('for_spyros_to_see_moves.csv', mode='a')
                    del generic_full_logs_df
                    generic_full_logs_df = pd.DataFrame(
                        columns=['coin', 'open', 'close', 'max_pct', 'min_pct', 'days', 'final_move_pct', 'started',
                                 'target', 'strikes', 'intristic_worth_long_short'])

                start = this_end
            pbar.update(1)

