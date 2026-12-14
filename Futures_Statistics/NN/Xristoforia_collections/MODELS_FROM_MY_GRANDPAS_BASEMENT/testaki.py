import pandas as pd
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
import tqdm
def price_drop_strategy():
    coins_to_use = ['ADA/USDT',  'SOL/USDT' ,  'BNB/USDT', 'ETH/USDT', 'BTC/USDT', 'LTC/USDT', 'XRP/USDT', 'YFI/USDT', 'DOT/USDT', 'DOGE/USDT', 'BCH/USDT', 'TRX/USDT', 'LINK/USDT']
    start_date = '2024-01-01 00:00:00'
    end_date = '2025-10-01 00:00:00'
    df_generic = pd.DataFrame(columns=['coin', 'max_up_backtest', 'min_down_backtest', 'min_down_forwardtest', 'max_up_forwardtest', 'based_on_tf_back', 'ahead_tf', 'entry_price', 'final_pnl', 'backtest_range', 'forwardtest_range', 'parameters'])
    back_tfs = ['1 day', '1 hour', '4 hour', '6 hour', '12 hour', '3 day', '1 week', '2 week', '1 month']
    forward_tfs = ['1 day', '1 hour', '4 hour', '6 hour', '12 hour', '3 day', '1 week', '2 week', '1 month']
    pbar = tqdm.tqdm(total=len(coins_to_use) * len(back_tfs) * len(forward_tfs))
    for coin in coins_to_use:
        this_coin_data = mdfc.get_ohlcv_data(coin=coin, start_date=start_date, end_date=end_date)
        for back_tf in back_tfs:
            for ahead_tf in forward_tfs:
                mini_df = pd.DataFrame(columns=['coin', 'max_up_backtest', 'min_down_backtest', 'min_down_forwardtest', 'max_up_forwardtest', 'based_on_tf_back', 'ahead_tf', 'entry_price', 'final_pnl', 'backtest_range', 'forwardtest_range', 'parameters'])

                current_back_start = start_date
                current_start = uiui.add_time(current_back_start, n=float(back_tf.split(' ')[0]), mode=back_tf.split(' ')[1])
                current_end = uiui.add_time(current_start, n=float(ahead_tf.split(' ')[0]), mode=ahead_tf.split(' ')[1])

                while current_start < end_date:
                    this_data = this_coin_data[(this_coin_data['timestamp'] >= current_back_start) & (this_coin_data['timestamp'] <= current_end)]

                    entry_backtest_price = this_data['close'].iloc[0]
                    all_back_data = this_data[this_data['timestamp'] <= current_start]
                    min_down_backtest = ((all_back_data['low'].min() - entry_backtest_price) / entry_backtest_price) * 100
                    max_up_backtest = ((all_back_data['high'].max() - entry_backtest_price) / entry_backtest_price) * 100

                    entry_forward_price = this_data[this_data['timestamp'] == current_start]['close'].iloc[0]
                    all_forward_data = this_data[this_data['timestamp'] > current_start]
                    max_up_forwardtest = ((all_forward_data['high'].max() - entry_forward_price) / entry_forward_price) * 100
                    min_down_forwardtest = ((all_forward_data['low'].min() - entry_forward_price) / entry_forward_price) * 100
                    final_close_forwardtest = ((this_data['close'].iloc[-1] - entry_forward_price) / entry_forward_price) * 100
                    new_obj = {
                        'coin': coin,
                        'max_up_backtest': max_up_backtest,
                        'min_down_backtest': min_down_backtest,
                        'min_down_forwardtest': min_down_forwardtest,
                        'max_up_forwardtest': max_up_forwardtest,
                        'based_on_tf_back': back_tf,
                        'ahead_tf': ahead_tf,
                        'entry_price': entry_forward_price,
                        'final_pnl': final_close_forwardtest,
                        'parameters': f'Back TF: {back_tf}, Ahead TF: {ahead_tf}',
                        'backtest_range': f'{current_back_start} to {current_start}',
                        'forwardtest_range': f'{current_start} to {current_end}'
                    }
                    mini_df = uiui.append(mini_df, new_obj)

                    current_start = current_end
                    current_end = uiui.add_time(current_start, n=float(ahead_tf.split(' ')[0]), mode=ahead_tf.split(' ')[1])
                    current_back_start = uiui.subtract_time(current_start, n=float(back_tf.split(' ')[0]), mode=back_tf.split(' ')[1])
                    # print(f'{current_start}/{end_date}')
                print(f'combo: Coin: {coin}, Back TF: {back_tf}, Ahead TF: {ahead_tf} done. Un-controlled resulted to a sum of {mini_df["final_pnl"].sum()} PNL with total lost of {mini_df[mini_df["final_pnl"]<0]['final_pnl'].sum()} and total won {mini_df[mini_df["final_pnl"]>0]['final_pnl'].sum()} out of {len(mini_df)} trades.')
                df_generic = uiui.append(df_generic, mini_df)
                if len(df_generic) > 1000:
                    df_generic.to_csv('price_drop_strategy_results.csv', mode='a')
                pbar.update(1)

    pbar.close()
    df_generic.to_csv('price_drop_strategy_results.csv', mode='a')


price_drop_strategy()


['coin', 'max_up_backtest', 'min_down_backtest', 'min_down_forwardtest', 'max_up_forwardtest', 'based_on_tf_back', 'ahead_tf', 'entry_price', 'final_pnl', 'backtest_range', 'forwardtest_range', 'parameters']
['coin', 'max_up_backtest', 'min_down_backtest', 'min_down_forwardtest', 'max_up_forwardtest', 'based_on_tf_back', 'ahead_tf', 'entry_price', 'final_pnl', 'backtest_range', 'forwardtest_range']
