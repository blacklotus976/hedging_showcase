import pandas as pd
from tqdm import tqdm
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest




def NOOH_CENTRIC_TRAIN_RANGE(df, start='Not Provided', end='Not provided', do_parallel=False):
    fees = 0
    ANH = ANH_backTest(fees=fees)
    look_backs = [60 * 2, 60 * 3, 60 * 4, 60 * 5, 60 * 6, 60 * 7, 60 * 8, 60 * 9, 60 * 10, 60 * 11, 60 * 12]
    central_Areas = [80, 60, 50, 40, 30, 20]
    how_many_targets = 3
    takeouts = [[50, 50, 0], [50, 40, 10], [50, 30, 20], [40, 30, 30], [40, 40, 20], [40, 30, 30], [30, 30, 40],
                [30, 40, 30], [30, 30, 40], [20, 20, 60], [20, 30, 50], [20, 40, 40], [50, 25, 25]]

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