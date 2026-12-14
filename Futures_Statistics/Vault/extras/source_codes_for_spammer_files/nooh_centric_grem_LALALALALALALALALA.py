code = """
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
def main(file_path, coin, start_date, end_date, test_start_date, test_end_date, n, mode, name=None, columns_list=None, normalize_features=False):
    
    
    model = Grem.GremEditor()
    model.open(file_path=file_path)
    
    
    best_net = 0
    thresholds = [0, 5, 10, 15]
    avg_pnl_and_net_weights = [[0.5, 0.5], [0.4, 0.6], [0.6, 0.4]]
    familiarity_levels = [None, 70,80,90]
    look_backs = [60, 120, 180, 360, 12*60, 24*60]
    total_iterations = len(columns_list) * len(look_backs) * len(thresholds) * len(avg_pnl_and_net_weights) * len(familiarity_levels)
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
    
    
    try:
        for key_columns in columns_list:
                temp_df = pd.DataFrame(columns=key_columns)
    
                #update features dataset
                for range_start, range_end in ranges:
    
    
                    df = train_df[(train_df['timestamp'] >= range_start) & (train_df['timestamp'] <= range_end)]
                    features = ff.compute_features(df.copy(), key_columns, normalize=normalize_features)
                    temp_df.loc[len(temp_df)] = features
    
    
                model.update_features_df(new_features_df=temp_df, file_path=file_path)
                model.save(file_path=file_path)
                model.open(file_path=file_path)
    
                for threshold in thresholds:
                    for weights in avg_pnl_and_net_weights:
                        for fam in familiarity_levels:
                            for look_back in look_backs:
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
                                    'win_rate': won_cases/cases_counter * 100 if cases_counter != 0 else 0,
                                }
    
                                if new_row['net'] > best_net:
                                    best_net = new_row['net']
                                    best_row = new_row
                                    print(f"New Best Net: {best_net}, Best Row: {best_row}")
                                large_df.loc[len(large_df)] = new_row
                                if len(large_df)%50==0: large_df.to_csv(f'{name}_grem_nooh_centric_output.csv')
                                pbar.update(1)
        pbar.close()
    except Exception as e:
        print(f"Error: {e}")
        pbar.close()
    
    print(f"This file produced a csv to analyse the grem model of parameters : start_date = {start_date}, end_date = {end_date}, n = {n}, mode = {mode}, coin = {coin}. CSV SAVED IN FILE : check code")
    
    
"""
def get_code_function(): return code