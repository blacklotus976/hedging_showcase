import itertools
import os
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from tqdm import tqdm
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
from Futures_Statistics.Services.KServices import K_GENERAL_FUNCTIONS as GF
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Services import UiUiTheAnalyser as uiui

def debug_dataframe(df, name="DataFrame"):
    print(f"Debugging {name}:")
    print(f"Shape: {df.shape}")
    print(f"Columns: {df.columns}")
    print(f"Head:\n{df.head()}")
    print(f"Tail:\n{df.tail()}")
    print(f"Info:\n{df.info()}")
    print("\n")

fees = 0
ANH = ANH_backTest(fees=fees)
look_backs = [60*2,60*3,60*4,60*5,60*6,60*7,60*8,60*9,60*10, 60*11, 60*12]
central_Areas = [80,60,50,40,30,20]
how_many_targets=3
takeouts = [[50,50,0],[50,40,10], [50,30,20],[40,30,30], [40,40,20], [40,30,30], [30,30,40], [30,40,30], [30,30,40], [20,20,60], [20,30,50], [20,40,40], [50,25,25]]

def get_best_custom_rows(temp_df):
    rows = list()
    acceptable_avg_pnls = [0.7, 0.6, 0.5, 0.4]
    for avg in acceptable_avg_pnls:
        row = temp_df[temp_df['avg_profit_per_trade'] >= avg].sort_values(by='net', ascending=False).head(1)
        if not row.empty:
            rows.append(row)
    return rows
def test_combinations(df, start='Not Provided', end='Not provided', do_parallel=False):
    results = []
    with tqdm(total=len(look_backs)*len(central_Areas)*len(takeouts), desc=f"Processing (sequential) Train for time interval {start}-->{end}") as pbar:
        for look_back in look_backs:
            for central_Area in central_Areas:
                for takeout in takeouts:

                    profits, cases_counter, statistics = ANH.NOOH_auto_adjsuted_SUS_CENTRIC(df=df.copy(),
                                                                                            how_many_targets=how_many_targets,
                                                                                            takeouts=takeout,
                                                                                            leverage=1,
                                                                                            print_statements=False,
                                                                                            look_back=look_back,
                                                                                            central_area=central_Area)
                    net=profits-cases_counter*fees
                    results.append({
                        'look_back': look_back,
                        'central_area': central_Area,
                        'takeout': takeout,
                        'gross': profits,
                        'net': net,
                        'cases_counter': cases_counter,
                        'avg_profit_per_trade': net/cases_counter if cases_counter != 0 else 0,
                        'avg_trade_duration': 'not logged yet',
                        'statistics': statistics,
                    })
                    pbar.update(1)
    results = pd.DataFrame(results)
    return results

def execute(mode, n, start_date, end_date, coin, folder_name, do_parallel=False, cumulative_train=False):
    innerer_dir = os.path.join(folder_name, "trained_results")
    os.makedirs(innerer_dir, exist_ok=True)
    dataframe_for_plots = pd.DataFrame()
    dataframe_for_CHF_and_look_back = pd.DataFrame()
    file_path = GF.create_text_file(folder_name)
    statistics_df = pd.DataFrame()
    with open(file_path, 'a') as f:
        f.write('==========================================\n')
        f.write(f"KWNSTANTINA SERVICE FOR NOOH CENTRIC, EXECUTED AT: {datetime.now()}\n")
        f.write(f"CALLED FOR COIN {coin}, FROM {start_date} TO {end_date}, WITH ANALYSIS INTERVAL {n} x {mode}\n")
        f.write(f"CUMULATIVE TRAIN IS SET TO {cumulative_train}\n")
        f.write('==========================================\n\n')

        f.write("GUIDE LINES:\n")
        f.write(f"Further explanation:\n")
        f.write(f"\t1) First section is test only.\n")
        f.write(f"\t2) From second till last section:\n")
        f.write(f"\t\t- First the expected results are presented (simulation based on combinations selected from previous section),\n")
        f.write(f"\t\t- Then the optimal trained results are presented.\n")
        f.write(f"\t\t- So to compare think that we had the first results while aiming for the second.\n")
        f.write(f"\t\t- Small statistics are presented for each section.\n\n")
        f.write(f"After the results section, some general statistics follow about the price waves during these time intervals.\n")
        f.write(f"Graphs are saved to a local folder, as they can't be added here...\n")
        f.write(f"You are kindly requested to not lose the current file, as it is rather difficult to recreate it...\n")
        f.write(f"==========================================\n\n")

        f.write(f"Parameters that were used for the backtesting each time:\n")
        f.write(f"\t- Targets Used: {how_many_targets}\n")
        f.write(f"\t- Look Back: {look_backs}\n")
        f.write(f"\t- Central Area Acceptance: {central_Areas}\n")
        f.write(
            f"\t- Takeouts: Too many takeouts to work with, can't declare them here, but always remember to ask the dev that provided this file if he used all possible or only a fraction.\n")
        f.write(f"==========================================\n\n")

        f.write(f"Below follow the results of each {n} x {mode} time interval:")

        # 1. Fetch the data
        ranges = uiui.generate_time_interval_ranges(start=start_date, end=end_date, number=n, mode=mode)
        if not cumulative_train:
            for idx, (range_start, range_end) in enumerate(ranges):
                ohlcv_data = mdfc.get_ohlcv_data(coin, range_start, range_end)
                df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
                # Calculate and append statistics for the initial range
                stats = uiui.calculate_indicators(df.copy())
                stats['range_start'] = range_start
                stats['range_end'] = range_end
                statistics_df = statistics_df._append(stats, ignore_index=True)
                if idx == 0:
                    # Train the initial range
                    results_df = test_combinations(df.copy(), start=range_start, end=range_end) #do_parallel
                    GF.save_pd_as_csv(df=results_df, folder_name=innerer_dir, name=f"trained_results_{range_start.replace(':','-')}_{range_end.replace(':','-')}")

                    best_net_row = results_df.loc[results_df['net'].idxmax()]
                    best_avg_pnl_row = results_df.loc[results_df['avg_profit_per_trade'].idxmax()]
                    best_combined_row = results_df.loc[results_df[['avg_profit_per_trade', 'net']].idxmax().max()]
                    best_custom_rows = get_best_custom_rows(results_df)

                    # Print and save the training results
                    f.write(f"\n==========================================\n")
                    f.write(f"Trained Results for Initial Range {range_start} to {range_end}:\n")
                    f.write(f"\tBest Net Row Results:\n")
                    f.write(f"\t\t[NET]: {best_net_row['net']}, [Avg_PnL]: {best_net_row['avg_profit_per_trade']}, [Cases Counter]: {best_net_row['cases_counter']}, [Statistics]: {best_net_row['statistics']}\n")
                    f.write(f"\tBest Avg PnL Row Results:\n")
                    f.write(f"\t\t[NET]: {best_avg_pnl_row['net']}, [Avg_PnL]: {best_avg_pnl_row['avg_profit_per_trade']}, [Cases Counter]: {best_avg_pnl_row['cases_counter']}, [Statistics]: {best_avg_pnl_row['statistics']}\n")
                    f.write(f"\tBest Combined Row Results:\n")
                    f.write(f"\t\t[NET]: {best_combined_row['net']}, [Avg_PnL]: {best_combined_row['avg_profit_per_trade']}, [Cases Counter]: {best_combined_row['cases_counter']}, [Statistics]: {best_combined_row['statistics']}\n")

                    counter=0
                    for x in best_custom_rows:
                        if x is not None:
                            counter+=1
                            f.write(f"\tBest custom row No.{counter}:\n")
                            f.write(f"\t\t[NET]: {x['net'].item()}, [Avg_PnL]: {x['avg_profit_per_trade'].item()}, [Cases Counter]: {x['cases_counter'].item()}, [Statistics]: {x['statistics'].item()}\n")
                else:
                    volatility_data = uiui.calculate_volatility(df.copy())
                    dataframe_for_CHF_and_look_back = dataframe_for_CHF_and_look_back._append({
                        'range_start': range_start,
                        'range_end': range_end,
                        'type': 'trained',
                        'mean_volatility': volatility_data['mean_volatility'],
                        'mode_volatility': volatility_data['mode_volatility'],
                        'highest_volatility': volatility_data['highest_volatility'],
                        'lowest_volatility': volatility_data['lowest_volatility'],
                    }, ignore_index=True)

                    # Test using the best rows from the previous range
                    f.write("\n==========================================\n")
                    f.write(f"Testing Best Results for Range {range_start} to {range_end} (__USING PREVIOUS BEST__):\n")
                    row_counter=0
                    for row in [best_net_row, best_avg_pnl_row, best_combined_row]:
                        # if row.name == best_combined_row.name: print(f"best combined row :{row}")
                        if row_counter==0: category ='best_net'
                        if row_counter==1: category = 'best_avg_pnl'
                        if row_counter==2: category = 'best_combined'


                        row_net = row['net'].item()
                        takeouts = row['takeout'].item() if type(row['takeout']) == pd.Series else row['takeout']
                        central_area = row['central_area'].item()
                        look_back = int(row['look_back'].item())


                        profits, cases_counter, statistics = ANH.NOOH_auto_adjsuted_SUS_CENTRIC(
                            df=df, how_many_targets=how_many_targets, takeouts=takeouts,
                            leverage=1, print_statements=False, look_back=look_back, central_area=central_area)
                        f.write(f"\tNet: {profits}, Avg_PnL: {profits/cases_counter if cases_counter!=0 else 0}, Cases Counter: {cases_counter}, Statistics: {statistics}\n")
                        if profits>=0:
                            f.write(f"\tCombinationsHoldFactor: {profits / row_net*100 if row_net!=0 else profits}%\n\n")
                            dataframe_for_CHF_and_look_back = dataframe_for_CHF_and_look_back._append({
                                'range_start': range_start,
                                'range_end': range_end,
                                'type': 'tested',
                                'category': category,
                                'CHF': profits / row_net * 100 if row_net != 0 else profits,
                            }, ignore_index=True)
                        else:
                            f.write(f"\tCombinationsHoldFactor: {(-row_net-profits)/row_net*100 if row_net!=0 else -profits}%\n\n")
                            dataframe_for_CHF_and_look_back = dataframe_for_CHF_and_look_back._append({
                                'range_start': range_start,
                                'range_end': range_end,
                                'type': 'tested',
                                'category': category,
                                'CHF': (-row_net-profits)/row_net*100 if row_net!=0 else -profits,
                            }, ignore_index=True)

                        # for plots--ignore
                        # Append the tested results to dataframe_for_plots

                        dataframe_for_plots = dataframe_for_plots._append({
                            'range_start': range_start,
                            'range_end': range_end,
                            'type': 'tested',
                            'category': category,
                            'profits': profits
                        }, ignore_index=True)
                        dataframe_for_CHF_and_look_back = dataframe_for_CHF_and_look_back._append({
                            'range_start': range_start,
                            'range_end': range_end,
                            'type': 'tested',
                            'category': category,
                            'look_back': look_back,
                        }, ignore_index=True)


                        row_counter+=1

                    for row in best_custom_rows:
                        row_net = row['net'].item()
                        takeouts = row['takeout'].item() if type(row['takeout']) == pd.Series else row['takeout']
                        central_area = row['central_area'].item()
                        look_back = int(row['look_back'].item())

                        profits, cases_counter, statistics = ANH.NOOH_auto_adjsuted_SUS_CENTRIC(
                            df=df, how_many_targets=how_many_targets, takeouts=takeouts,
                            leverage=1, print_statements=False, look_back=look_back, central_area=central_area)
                        f.write(
                            f"\tNet: {profits}, Avg_PnL: {profits / cases_counter if cases_counter != 0 else 0}, Cases Counter: {cases_counter}, Statistics: {statistics}\n")
                        if profits >= 0:
                            f.write(
                                f"\tCombinationsHoldFactor: {profits / row_net * 100 if row_net != 0 else profits}%\n\n")
                        else:
                            f.write(
                                f"\tCombinationsHoldFactor: {(-row_net - profits) / row_net * 100 if row_net != 0 else -profits}%\n\n")

                    # Train the current range
                    results_df = test_combinations(df, start=range_start, end=range_end)
                    GF.save_pd_as_csv(df=results_df, folder_name=innerer_dir,
                                      name=f"trained_results_{range_start.replace(':','-')}_{range_end.replace(':', '-')}")

                    best_net_row = results_df.loc[results_df['net'].idxmax()]
                    best_avg_pnl_row = results_df.loc[results_df['avg_profit_per_trade'].idxmax()]
                    best_combined_row = results_df.loc[results_df[['avg_profit_per_trade', 'net']].idxmax().max()]
                    best_custom_rows = get_best_custom_rows(results_df)

                    # for plots --ignore
                    # Append the trained results to dataframe_for_plots
                    dataframe_for_plots = dataframe_for_plots._append({
                        'range_start': range_start,
                        'range_end': range_end,
                        'type': 'trained',
                        'category': 'best_net',
                        'profits': best_net_row['net']
                    }, ignore_index=True)
                    dataframe_for_plots = dataframe_for_plots._append({
                        'range_start': range_start,
                        'range_end': range_end,
                        'type': 'trained',
                        'category': 'best_avg_pnl',
                        'profits': best_avg_pnl_row['net']
                    }, ignore_index=True)
                    dataframe_for_plots = dataframe_for_plots._append({
                        'range_start': range_start,
                        'range_end': range_end,
                        'type': 'trained',
                        'category': 'best_combined',
                        'profits': best_combined_row['net']
                    }, ignore_index=True)

                    dataframe_for_CHF_and_look_back = dataframe_for_CHF_and_look_back._append({
                        'range_start': range_start,
                        'range_end': range_end,
                        'type': 'trained',
                        'category': 'best_net',
                        'look_back': best_net_row['look_back'].item(),
                    }, ignore_index=True)
                    dataframe_for_CHF_and_look_back = dataframe_for_CHF_and_look_back._append({
                        'range_start': range_start,
                        'range_end': range_end,
                        'type': 'trained',
                        'category': 'best_avg_pnl',
                        'look_back': best_avg_pnl_row['look_back'].item(),
                    }, ignore_index=True)
                    dataframe_for_CHF_and_look_back = dataframe_for_CHF_and_look_back._append({
                        'range_start': range_start,
                        'range_end': range_end,
                        'type': 'trained',
                        'category': 'best_combined',
                        'look_back': best_combined_row['look_back'].item(),
                    }, ignore_index=True)

                    # Print and save the training results
                    f.write(f"\n==========================================\n")
                    f.write(f"Trained Results for Range {range_start} to {range_end}:\n")
                    f.write(f"\tBest Net Row Results:\n")
                    f.write(f"\t\t[NET]: {best_net_row['net']}, [Avg_PnL]: {best_net_row['avg_profit_per_trade']}, [Cases Counter]: {best_net_row['cases_counter']}, [Statistics]: {best_net_row['statistics']}\n")
                    f.write(f"\tBest Avg PnL Row Results:\n")
                    f.write(f"\t\t[NET]: {best_avg_pnl_row['net']}, [Avg_PnL]: {best_avg_pnl_row['avg_profit_per_trade']}, [Cases Counter]: {best_avg_pnl_row['cases_counter']}, [Statistics]: {best_avg_pnl_row['statistics']}\n")
                    f.write(f"\tBest Combined Row Results:\n")
                    f.write(f"\t\t[NET]: {best_combined_row['net']}, [Avg_PnL]: {best_combined_row['avg_profit_per_trade']}, [Cases Counter]: {best_combined_row['cases_counter']}, [Statistics]: {best_combined_row['statistics']}\n")




                    counter = 0
                    for x in best_custom_rows:
                        if x is not None:
                            counter += 1
                            f.write(f"\tBest custom row No.{counter} Results:\n")
                            f.write(f"\t\t[NET]: {x['net'].item()}, [Avg_PnL]: {x['avg_profit_per_trade'].item()}, [Cases Counter]: {x['cases_counter'].item()}, [Statistics]: {x['statistics'].item()}\n")
        else:
            general_start = ranges[0][0]
            for idx, (range_start, range_end) in enumerate(ranges):
                if idx == 0:
                    # Train the initial range
                    ohlcv_data = mdfc.get_ohlcv_data(coin, range_start, range_end)
                    df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
                    results_df = test_combinations(df.copy(), start=range_start, end=range_end)
                    GF.save_pd_as_csv(df=results_df, folder_name=innerer_dir,
                                      name=f"trained_results_{range_start.replace(':', '-')}_{range_end.replace(':', '-')}")

                    best_net_row = results_df.loc[results_df['net'].idxmax()]
                    best_avg_pnl_row = results_df.loc[results_df['avg_profit_per_trade'].idxmax()]
                    best_combined_row = results_df.loc[results_df[['avg_profit_per_trade', 'net']].idxmax().max()]
                    best_custom_rows = get_best_custom_rows(results_df)

                    # Print and save the training results
                    f.write(f"\n==========================================\n")
                    f.write(f"Trained Results for Initial Range {range_start} to {range_end}:\n")
                    f.write(f"\tBest Net Row Results:\n")
                    f.write(
                        f"\t\t[NET]: {best_net_row['net']}, [Avg_PnL]: {best_net_row['avg_profit_per_trade']}, [Cases Counter]: {best_net_row['cases_counter']}, [Statistics]: {best_net_row['statistics']}\n")
                    f.write(f"\tBest Avg PnL Row Results:\n")
                    f.write(
                        f"\t\t[NET]: {best_avg_pnl_row['net']}, [Avg_PnL]: {best_avg_pnl_row['avg_profit_per_trade']}, [Cases Counter]: {best_avg_pnl_row['cases_counter']}, [Statistics]: {best_avg_pnl_row['statistics']}\n")
                    f.write(f"\tBest Combined Row Results:\n")
                    f.write(
                        f"\t\t[NET]: {best_combined_row['net']}, [Avg_PnL]: {best_combined_row['avg_profit_per_trade']}, [Cases Counter]: {best_combined_row['cases_counter']}, [Statistics]: {best_combined_row['statistics']}\n")

                    counter = 0
                    for x in best_custom_rows:
                        if x is not None:
                            counter += 1
                            f.write(f"\tBest custom row No.{counter}:\n")
                            f.write(
                                f"\t\t[NET]: {x['net'].item()}, [Avg_PnL]: {x['avg_profit_per_trade'].item()}, [Cases Counter]: {x['cases_counter'].item()}, [Statistics]: {x['statistics'].item()}\n")
                else:
                    # Test using the best rows from the previous range
                    ohlcv_data = mdfc.get_ohlcv_data(coin, range_start, range_end)
                    df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
                    f.write("\n==========================================\n")
                    f.write(f"Testing Best Results for Range {range_start} to {range_end} (__USING PREVIOUS BEST__):\n")
                    row_counter = 0
                    for row in [best_net_row, best_avg_pnl_row, best_combined_row]:
                        if row_counter == 0: category = 'best_net'
                        if row_counter == 1: category = 'best_avg_pnl'
                        if row_counter == 2: category = 'best_combined'

                        row_net = row['net'].item()
                        takeouts = row['takeout'].item() if type(row['takeout']) == pd.Series else row['takeout']
                        central_area = row['central_area'].item()
                        look_back = int(row['look_back'].item())

                        profits, cases_counter, statistics = ANH.NOOH_auto_adjsuted_SUS_CENTRIC(
                            df=df, how_many_targets=how_many_targets, takeouts=takeouts,
                            leverage=1, print_statements=False, look_back=look_back, central_area=central_area)
                        f.write(
                            f"\tNet: {profits}, Avg_PnL: {profits / cases_counter if cases_counter != 0 else 0}, Cases Counter: {cases_counter}, Statistics: {statistics}\n")
                        if profits >= 0:
                            f.write(
                                f"\tCombinationsHoldFactor: {profits / row_net * 100 if row_net != 0 else profits}%\n\n")
                            dataframe_for_CHF_and_look_back = dataframe_for_CHF_and_look_back._append({
                                'range_start': range_start,
                                'range_end': range_end,
                                'type': 'tested',
                                'category': category,
                                'CHF': profits / row_net * 100 if row_net != 0 else profits,
                            }, ignore_index=True)
                        else:
                            f.write(
                                f"\tCombinationsHoldFactor: {(-row_net - profits) / row_net * 100 if row_net != 0 else -profits}%\n\n")
                            dataframe_for_CHF_and_look_back = dataframe_for_CHF_and_look_back._append({
                                'range_start': range_start,
                                'range_end': range_end,
                                'type': 'tested',
                                'category': category,
                                'CHF': (-row_net - profits) / row_net * 100 if row_net != 0 else -profits,
                            }, ignore_index=True)

                        # Append the tested results to dataframe_for_plots
                        dataframe_for_plots = dataframe_for_plots._append({
                            'range_start': range_start,
                            'range_end': range_end,
                            'type': 'tested',
                            'category': category,
                            'profits': profits
                        }, ignore_index=True)
                        dataframe_for_CHF_and_look_back = dataframe_for_CHF_and_look_back._append({
                            'range_start': range_start,
                            'range_end': range_end,
                            'type': 'tested',
                            'category': category,
                            'look_back': look_back,
                        }, ignore_index=True)

                        row_counter += 1

                    for row in best_custom_rows:
                        row_net = row['net'].item()
                        takeouts = row['takeout'].item() if type(row['takeout']) == pd.Series else row['takeout']
                        central_area = row['central_area'].item()
                        look_back = int(row['look_back'].item())

                        profits, cases_counter, statistics = ANH.NOOH_auto_adjsuted_SUS_CENTRIC(
                            df=df, how_many_targets=how_many_targets, takeouts=takeouts,
                            leverage=1, print_statements=False, look_back=look_back, central_area=central_area)
                        f.write(
                            f"\tNet: {profits}, Avg_PnL: {profits / cases_counter if cases_counter != 0 else 0}, Cases Counter: {cases_counter}, Statistics: {statistics}\n")
                        if profits >= 0:
                            f.write(
                                f"\tCombinationsHoldFactor: {profits / row_net * 100 if row_net != 0 else profits}%\n\n")
                        else:
                            f.write(
                                f"\tCombinationsHoldFactor: {(-row_net - profits) / row_net * 100 if row_net != 0 else -profits}%\n\n")

                    # Train the current range
                    results_df = test_combinations(df, start=range_start, end=range_end)
                    GF.save_pd_as_csv(df=results_df, folder_name=innerer_dir,
                                      name=f"trained_results_{range_start.replace(':', '-')}_{range_end.replace(':', '-')}")

                    best_net_row = results_df.loc[results_df['net'].idxmax()]
                    best_avg_pnl_row = results_df.loc[results_df['avg_profit_per_trade'].idxmax()]
                    best_combined_row = results_df.loc[results_df[['avg_profit_per_trade', 'net']].idxmax().max()]
                    best_custom_rows = get_best_custom_rows(results_df)

                    # Append the trained results to dataframe_for_plots
                    dataframe_for_plots = dataframe_for_plots._append({
                        'range_start': range_start,
                        'range_end': range_end,
                        'type': 'trained',
                        'category': 'best_net',
                        'profits': best_net_row['net']
                    }, ignore_index=True)
                    dataframe_for_plots = dataframe_for_plots._append({
                        'range_start': range_start,
                        'range_end': range_end,
                        'type': 'trained',
                        'category': 'best_avg_pnl',
                        'profits': best_avg_pnl_row['net']
                    }, ignore_index=True)
                    dataframe_for_plots = dataframe_for_plots._append({
                        'range_start': range_start,
                        'range_end': range_end,
                        'type': 'trained',
                        'category': 'best_combined',
                        'profits': best_combined_row['net']
                    }, ignore_index=True)

                    dataframe_for_CHF_and_look_back = dataframe_for_CHF_and_look_back._append({
                        'range_start': range_start,
                        'range_end': range_end,
                        'type': 'trained',
                        'category': 'best_net',
                        'look_back': best_net_row['look_back'].item(),
                    }, ignore_index=True)
                    dataframe_for_CHF_and_look_back = dataframe_for_CHF_and_look_back._append({
                        'range_start': range_start,
                        'range_end': range_end,
                        'type': 'trained',
                        'category': 'best_avg_pnl',
                        'look_back': best_avg_pnl_row['look_back'].item(),
                    }, ignore_index=True)
                    dataframe_for_CHF_and_look_back = dataframe_for_CHF_and_look_back._append({
                        'range_start': range_start,
                        'range_end': range_end,
                        'type': 'trained',
                        'category': 'best_combined',
                        'look_back': best_combined_row['look_back'].item(),
                    }, ignore_index=True)

                    # Print and save the training results
                    f.write(f"\n==========================================\n")
                    f.write(f"Trained Results for Range {range_start} to {range_end}:\n")
                    f.write(f"\tBest Net Row Results:\n")
                    f.write(
                        f"\t\t[NET]: {best_net_row['net']}, [Avg_PnL]: {best_net_row['avg_profit_per_trade']}, [Cases Counter]: {best_net_row['cases_counter']}, [Statistics]: {best_net_row['statistics']}\n")
                    f.write(f"\tBest Avg PnL Row Results:\n")
                    f.write(
                        f"\t\t[NET]: {best_avg_pnl_row['net']}, [Avg_PnL]: {best_avg_pnl_row['avg_profit_per_trade']}, [Cases Counter]: {best_avg_pnl_row['cases_counter']}, [Statistics]: {best_avg_pnl_row['statistics']}\n")
                    f.write(f"\tBest Combined Row Results:\n")
                    f.write(
                        f"\t\t[NET]: {best_combined_row['net']}, [Avg_PnL]: {best_combined_row['avg_profit_per_trade']}, [Cases Counter]: {best_combined_row['cases_counter']}, [Statistics]: {best_combined_row['statistics']}\n")

                    counter = 0
                    for x in best_custom_rows:
                        if x is not None:
                            counter += 1
                            f.write(f"\tBest custom row No.{counter} Results:\n")
                            f.write(
                                f"\t\t[NET]: {x['net'].item()}, [Avg_PnL]: {x['avg_profit_per_trade'].item()}, [Cases Counter]: {x['cases_counter'].item()}, [Statistics]: {x['statistics'].item()}\n")

                    # Retrain from general start to current range end
                    ohlcv_data = mdfc.get_ohlcv_data(coin, general_start, range_end)
                    df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
                    results_df = test_combinations(df.copy(), start=general_start, end=range_end)
                    GF.save_pd_as_csv(df=results_df, folder_name=innerer_dir,
                                      name=f"trained_results_{general_start.replace(':', '-')}_{range_end.replace(':', '-')}")

                    best_net_row = results_df.loc[results_df['net'].idxmax()]
                    best_avg_pnl_row = results_df.loc[results_df['avg_profit_per_trade'].idxmax()]
                    best_combined_row = results_df.loc[results_df[['avg_profit_per_trade', 'net']].idxmax().max()]
                    best_custom_rows = get_best_custom_rows(results_df)

                    # Print and save the retraining results
                    f.write(f"\n==========================================\n")
                    f.write(f"Retrained Results for General Range {general_start} to {range_end}:\n")
                    f.write(f"\tBest Net Row Results:\n")
                    f.write(
                        f"\t\t[NET]: {best_net_row['net']}, [Avg_PnL]: {best_net_row['avg_profit_per_trade']}, [Cases Counter]: {best_net_row['cases_counter']}, [Statistics]: {best_net_row['statistics']}\n")
                    f.write(f"\tBest Avg PnL Row Results:\n")
                    f.write(
                        f"\t\t[NET]: {best_avg_pnl_row['net']}, [Avg_PnL]: {best_avg_pnl_row['avg_profit_per_trade']}, [Cases Counter]: {best_avg_pnl_row['cases_counter']}, [Statistics]: {best_avg_pnl_row['statistics']}\n")
                    f.write(f"\tBest Combined Row Results:\n")
                    f.write(
                        f"\t\t[NET]: {best_combined_row['net']}, [Avg_PnL]: {best_combined_row['avg_profit_per_trade']}, [Cases Counter]: {best_combined_row['cases_counter']}, [Statistics]: {best_combined_row['statistics']}\n")

                    counter = 0
                    for x in best_custom_rows:
                        if x is not None:
                            counter += 1
                            f.write(f"\tBest custom row No.{counter}:\n")
                            f.write(
                                f"\t\t[NET]: {x['net'].item()}, [Avg_PnL]: {x['avg_profit_per_trade'].item()}, [Cases Counter]: {x['cases_counter'].item()}, [Statistics]: {x['statistics'].item()}\n")



        f.write(f"\n\n")
        f.write(f"==========================================\n")
        f.write(f"STATISTICS FOR THE TRAIN/TEST SECTIONS:\n")
        f.write('\tNot yet developed!\n')
        f.write(f"==========================================\n\n")
        f.write(f"STATISTICS ABOUT THE PRICE WAVE (PER {n} x {mode} time interval):\n")
        f.write('\tAdded in folder! (.csv format)\n')
        f.write(f"==========================================\n\n")
        f.write(f"This is the end of the Kwnstantina Service for NOOH Centric.\n")
        f.write(f"We hope you enjoyed the results and that they are useful to you.\n")
        f.write(f"Happy algo trading, good night, and sweet dreams<3!\n")
        GF.save_pd_as_csv(df=statistics_df, folder_name=folder_name, name='statistics')


        if cumulative_train is False:
            print(dataframe_for_plots)
            GF.save_pd_as_csv(df=dataframe_for_plots, folder_name=folder_name, name='USEFUL_REPORT')

            # Generate plots
            for category in ['best_net', 'best_avg_pnl', 'best_combined']:
                tested_data = dataframe_for_plots[
                    (dataframe_for_plots['type'] == 'tested') & (dataframe_for_plots['category'] == category)]
                trained_data = dataframe_for_plots[
                    (dataframe_for_plots['type'] == 'trained') & (dataframe_for_plots['category'] == category)]

                # Cumulative profits for tested and trained data
                tested_cumulative_profits = tested_data['profits'].cumsum()
                trained_cumulative_profits = trained_data['profits'].cumsum()

                # Trim the tested data to match the length of the trained data
                tested_cumulative_profits = tested_cumulative_profits[:len(trained_cumulative_profits)]
                tested_range_start = tested_data['range_start'][:len(trained_cumulative_profits)]
                x_axis = tested_data['range_start'][:len(trained_cumulative_profits)]
                x_axis = [x.split(' ')[0] for x in x_axis]

                # Save the cumulative profit graph
                # print(f"Saving cumulative profit graph for {category}...")
                # print(f"{x_axis}")
                # print(f"{tested_cumulative_profits}")
                # print(f"{trained_cumulative_profits}")
                GF.save_graph(
                    folder_name=folder_name,
                    graph_name=f'tested_vs_trained_cumulative_profits_{category}',
                    x_data=x_axis,
                    y_data_tested=tested_cumulative_profits,
                    y_data_trained=trained_cumulative_profits
                )

                # Non-cumulative profits for tested and trained data
                tested_profits = tested_data['profits']
                trained_profits = trained_data['profits']

                # Trim the tested data to match the length of the trained data
                tested_profits = tested_profits[:len(trained_profits)]
                tested_range_start = tested_data['range_start'][:len(trained_profits)]
                x_axis = tested_data['range_start'][:len(trained_profits)]
                x_axis = [x.split(' ')[0] for x in x_axis]

                # Save the non-cumulative profit graph
                # print(f"Saving non-cumulative profit graph for {category}...")
                # print(f"{x_axis}")
                # print(f"{tested_profits}")
                # print(f"{trained_profits}")
                GF.save_graph(
                    folder_name=folder_name,
                    graph_name=f'tested_vs_trained_non_cumulative_profits_{category}',
                    x_data=x_axis,
                    y_data_tested=tested_profits,
                    y_data_trained=trained_profits
                )


                #save the look back graphs (tested vs trained)

                tested_data = dataframe_for_CHF_and_look_back[
                    (dataframe_for_CHF_and_look_back['type'] == 'tested') & (dataframe_for_CHF_and_look_back['category'] == category)]
                trained_data = dataframe_for_CHF_and_look_back[
                    (dataframe_for_CHF_and_look_back['type'] == 'trained') & (dataframe_for_CHF_and_look_back['category'] == category)]
                tested_look_backs = tested_data['look_back'].dropna()
                trained_look_backs = trained_data['look_back']
                x_axis = tested_data['range_start'][:len(tested_look_backs)]
                x_axis = [x.split(' ')[0] for x in x_axis]


                print(x_axis)
                print(tested_look_backs)
                print(trained_look_backs)
                GF.save_graph(
                    folder_name=folder_name,
                    graph_name=f'tested_vs_trained_look_back_{category}',
                    x_data=x_axis,
                    y_data_tested=tested_look_backs,
                    y_data_trained=trained_look_backs
                )

                data =  dataframe_for_CHF_and_look_back[
                    (dataframe_for_CHF_and_look_back['type'] == 'tested') & (
                                dataframe_for_CHF_and_look_back['category'] == category)]
                CHF_values = data['CHF']
                x_axis = data['range_start']
                x_axis = [x.split(' ')[0] for x in x_axis]
                GF.save_graph_simpler(
                    folder_name=folder_name,
                    graph_name=f'CHF_{category}',
                    x_data=x_axis,
                    y_data=CHF_values
                )



                # Calculate percentage changes for look backs and volatility metrics
                dataframe_for_CHF_and_look_back['look_back_pct_change'] = dataframe_for_CHF_and_look_back[
                                                                              'look_back'].pct_change() * 100
                dataframe_for_CHF_and_look_back['mean_volatility_pct_change'] = dataframe_for_CHF_and_look_back[
                                                                                    'mean_volatility'].pct_change() * 100
                dataframe_for_CHF_and_look_back['mode_volatility_pct_change'] = dataframe_for_CHF_and_look_back[
                                                                                    'mode_volatility'].pct_change() * 100
                dataframe_for_CHF_and_look_back['highest_volatility_pct_change'] = dataframe_for_CHF_and_look_back[
                                                                                       'highest_volatility'].pct_change() * 100
                dataframe_for_CHF_and_look_back['lowest_volatility_pct_change'] = dataframe_for_CHF_and_look_back[
                                                                                      'lowest_volatility'].pct_change() * 100

                # Plot 1: Volatility metrics and look back metrics
                fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10), sharex=True)

                # Upper graph: Volatility metrics
                ax1.plot(dataframe_for_CHF_and_look_back['range_end'], dataframe_for_CHF_and_look_back['mean_volatility'],
                         label='Mean Volatility')
                ax1.plot(dataframe_for_CHF_and_look_back['range_end'], dataframe_for_CHF_and_look_back['mode_volatility'],
                         label='Mode Volatility')
                ax1.plot(dataframe_for_CHF_and_look_back['range_end'],
                         dataframe_for_CHF_and_look_back['highest_volatility'], label='Highest Volatility')
                ax1.plot(dataframe_for_CHF_and_look_back['range_end'], dataframe_for_CHF_and_look_back['lowest_volatility'],
                         label='Lowest Volatility')
                ax1.set_ylabel('Volatility')
                ax1.legend()
                ax1.set_title('Volatility Metrics Over Time')

                # Lower graph: Look back metrics
                ax2.plot(dataframe_for_CHF_and_look_back['range_end'], dataframe_for_CHF_and_look_back['look_back'],
                         label='Look Back')
                ax2.set_ylabel('Look Back')
                ax2.set_xlabel('Date')
                ax2.legend()
                ax2.set_title('Look Back Metrics Over Time')

                plt.tight_layout()
                plt.show()

                # Plot 2: Percentage changes of volatility metrics and look back metrics
                fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10), sharex=True)

                # Upper graph: Percentage changes of volatility metrics
                ax1.plot(dataframe_for_CHF_and_look_back['range_end'],
                         dataframe_for_CHF_and_look_back['mean_volatility_pct_change'], label='Mean Volatility % Change')
                ax1.plot(dataframe_for_CHF_and_look_back['range_end'],
                         dataframe_for_CHF_and_look_back['mode_volatility_pct_change'], label='Mode Volatility % Change')
                ax1.plot(dataframe_for_CHF_and_look_back['range_end'],
                         dataframe_for_CHF_and_look_back['highest_volatility_pct_change'],
                         label='Highest Volatility % Change')
                ax1.plot(dataframe_for_CHF_and_look_back['range_end'],
                         dataframe_for_CHF_and_look_back['lowest_volatility_pct_change'],
                         label='Lowest Volatility % Change')
                ax1.set_ylabel('Percentage Change (%)')
                ax1.legend()
                ax1.set_title('Percentage Changes of Volatility Metrics Over Time')

                # Lower graph: Percentage changes of look back metrics
                ax2.plot(dataframe_for_CHF_and_look_back['range_end'],
                         dataframe_for_CHF_and_look_back['look_back_pct_change'], label='Look Back % Change')
                ax2.set_ylabel('Percentage Change (%)')
                ax2.set_xlabel('Date')
                ax2.legend()
                ax2.set_title('Percentage Changes of Look Back Metrics Over Time')

                plt.tight_layout()
                plt.show()

                # Correlation Analysis
                correlation_results = {
                    'mean_volatility': dataframe_for_CHF_and_look_back['look_back_pct_change'].corr(
                        dataframe_for_CHF_and_look_back['mean_volatility_pct_change']),
                    'mode_volatility': dataframe_for_CHF_and_look_back['look_back_pct_change'].corr(
                        dataframe_for_CHF_and_look_back['mode_volatility_pct_change']),
                    'highest_volatility': dataframe_for_CHF_and_look_back['look_back_pct_change'].corr(
                        dataframe_for_CHF_and_look_back['highest_volatility_pct_change']),
                    'lowest_volatility': dataframe_for_CHF_and_look_back['look_back_pct_change'].corr(
                        dataframe_for_CHF_and_look_back['lowest_volatility_pct_change'])
                }

                # Print the correlation results
                print("Correlation Results:")
                for key, value in correlation_results.items():
                    print(f"Look Back % Change vs {key.replace('_', ' ').title()} % Change: {value}")

if __name__ == "__main__":
    mode = 'day'
    n = 1
    start_date = '2024-12-25T00:00:00Z'
    end_date = '2025-01-01T00:00:00Z'
    coin='APT/USDT'
    cumulative_train = False
    folder_name = GF.create_directory(name='NOOH_CENTRIC', coin=coin.replace('/',''), n=n, mode=mode, start_date=start_date.split('T')[0], end_date=end_date.split('T')[0], cumulative_train=cumulative_train)
    execute(mode=mode, n=n, start_date=start_date, end_date=end_date, coin=coin, folder_name=folder_name, do_parallel=False, cumulative_train=cumulative_train)

#TODO: fix cumulative train
#TODO: add graph for CombinationsHoldFactor (3 graphs)
#TODO: GIORGOUL, add parallel mode
#TODO: Selbstmord begehen???
#TODO: GIORGOUL, fix the statistics csv, currently we try getting a csv out of many dfs, resulting to failure
#TODO: add statistics for the train/test sections
#TODO: F PANDAS