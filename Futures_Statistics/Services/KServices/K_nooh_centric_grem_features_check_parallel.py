import itertools
import pandas as pd
from tqdm import tqdm
from Futures_Statistics.NN.OurGOOD_CUSTOM_STUFF.GREM_BREAD_AND_CAKE_FACTORIES import NOOH_CENTRIC_GREM_FACTORY as factory
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.random import G_R_E_M_editor as Grem
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.NN.OurGOOD_CUSTOM_STUFF.GREM_BREAD_AND_CAKE_FACTORIES import FEATURES as ff
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
ANH = ANH_backTest(fees=0)
large_df = pd.DataFrame(columns=['how_many_features_used', 'which_features_used', 'threshold', 'score_weights', 'familiarity', 'look_back', 'look_back', 'net', 'trades_counter', 'avg_profit_per_trade', 'win_rate'])

#declare to parameters and call cook
start_date = '2024-01-01T00:00:00Z'
end_date = '2024-10-31T00:00:00Z' #'2024-10-31T00:00:00Z'
test_start_date = '2024-11-01 00:00:00'
test_end_date = '2025-01-31 00:00:00'
n = 1
mode = 'day'
coin = 'APT/USDT'
# coins_to_use = [coin, 'BTC/USDT', 'ETH/USDT', 'BNB/USDT', 'ADA/USDT', 'SOL/USDT', 'XRP/USDT', 'DOT/USDT', 'DOGE/USDT']
coins_to_use = [coin]#, 'BTC/USDT', 'ETH/USDT', 'SOL/USDT', 'KAS/USDT', 'BNB/USDT']#, 'ADA/USDT']
normalize_features = True
parallel_train = True
file_path = factory.cook(start_date, end_date, n, mode, coin=coins_to_use, key_columns=['close_mean', 'sma_50', 'rsi', 'adx'], parallel_train=parallel_train, normalize_features=normalize_features)
all_possible_columns = (['close_mean', 'close_std', 'price_change_mean', 'price_change_std',
                            'sma_50', 'macd', 'rsi', 'atr', 'obv',
                            'cmf', 'adx', 'mfi', 'vwap']) #left out: williams_r, hilbert_transform,

model = Grem.GremEditor()
model.open(file_path=file_path)

best_net = 0
thresholds = [0, 5, 10, 15]
avg_pnl_and_net_weights = [[0.5, 0.5], [0.4, 0.6], [0.6, 0.4]]
familiarity_levels = [None,]
look_backs = [60, 120, 180, 360, 12*60, 24*60]
total_iterations = sum(
        len(list(itertools.combinations(all_possible_columns, size))) * len(look_backs) * len(thresholds) * len(avg_pnl_and_net_weights) * len(familiarity_levels)
        for size in range(4, 8)
    )
pbar = tqdm(total=total_iterations, desc="Running Back-tests")
train_data = mdfc.get_ohlcv_data(coin, start_date, end_date)
train_df = pd.DataFrame(train_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
train_df = uiui.reverse_timestamp_conversion(train_df)
print(train_df['timestamp'].iloc[0])

test_data = mdfc.get_ohlcv_data(coin, test_start_date, test_end_date)
test_df = pd.DataFrame(test_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
test_df = uiui.reverse_timestamp_conversion(test_df)

start_date, chcked = uiui.check_and_update_start_date(train_df, start_date)
ranges = uiui.split_ranges(start_date, end_date, n, mode)
from joblib import Parallel, delayed

# Define a function to run the tests
def run_test(key_columns, threshold, weights, fam, look_back):
    total_net, avg_profit_per_trade, cases_counter, win_rate, profits_list = factory.test(
        model=model, df=test_df, look_back=look_back, pnl_threshold=threshold,
        score_weights=weights, normalize_features=normalize_features)
    won_cases = sum([1 for x in profits_list if x > 0])
    new_row = {
        'how_many_features_used': len(key_columns),
        'which_features_used': key_columns,
        'threshold': threshold,
        'score_weights': weights,
        'familiarity': fam,
        'look_back': look_back,
        'net': sum(profits_list),
        'trades_counter': cases_counter,
        'avg_profit_per_trade': avg_profit_per_trade,
        'win_rate': won_cases / cases_counter * 100 if cases_counter != 0 else 0,
    }
    return new_row

# Parallelize the test part
try:
    for feature_combo_size in range(4, 8):
        for key_columns in itertools.combinations(all_possible_columns, feature_combo_size):
            key_columns = list(key_columns)

            temp_df = pd.DataFrame(columns=key_columns)

            # Update features dataset
            for range_start, range_end in ranges:
                df = train_df[(train_df['timestamp'] >= range_start) & (train_df['timestamp'] <= range_end)]
                features = ff.compute_features(df.copy(), key_columns, normalize=normalize_features)
                temp_df.loc[len(temp_df)] = features

            model.update_features_df(new_features_df=temp_df, file_path=file_path)
            model.save(file_path=file_path)
            model.open(file_path=file_path)

            results = Parallel(n_jobs=1)(delayed(run_test)(key_columns, threshold, weights, fam, look_back)
                                          for threshold in thresholds
                                          for weights in avg_pnl_and_net_weights
                                          for fam in familiarity_levels
                                          for look_back in look_backs)

            for new_row in results:
                if new_row['net'] > best_net:
                    best_net = new_row['net']
                    best_row = new_row
                    print(f"New Best Net: {best_net}, Best Row: {best_row}")
                large_df.loc[len(large_df)] = new_row
                if len(large_df) % 50 == 0:
                    large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/Services/KServices/K_nooh_centric_grem_features_check.csv')
                pbar.update(1)
    pbar.close()
except Exception as e:
    print(f"Error: {e}")
    pbar.close()