import pandas as pd
from Futures_Statistics.Wrappers import printc, show_framework_status
show_framework_status()
pd.set_option('display.max_rows', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)


def get_monthly_results(where=[50, 50]):
    results = {}
    filter = None
    results_df = pd.read_csv(
        'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/ADA_FUELED_QUICK_SOS.csv')

    condition = results_df['train_hours'] == '5000'
    results_df = results_df[condition]
    # print(results_df.head())
    # print(results_df.tail())
    # check if string numbers in rows can be converted to float
    results_df['actual_pnl'] = results_df['actual_pnl'].apply(lambda x: float(x))
    results_df['predicted_pnl'] = results_df['predicted_pnl'].apply(lambda x: float(x))
    results_df['train_hours'] = results_df['train_hours'].apply(lambda x: int(x))
    results_df['fuel_hours'] = results_df['fuel_hours'].apply(lambda x: int(x))
    results_df['predictive_horizon'] = results_df['predictive_horizon'].apply(lambda x: int(x))
    results_df['avg_prediction'] = results_df['avg_prediction'].apply(lambda x: float(x))
    results_df['open_price'] = results_df['open_price'].apply(lambda x: float(x))
    print(f"+++++++++++++++++++++++++++++++++++++++++++++")
    print(f'monthly : {where}')
    # print(results_df.head())

    months = ['[2024-01-01', '[2024-02-01', '[2024-03-01', '[2024-04-01', '[2024-05-01', '[2024-06-01', '[2024-07-01',
              '[2024-08-01', '[2024-09-01', '[2024-10-01', '[2024-11-01', '[2024-12-01', '[2025-01-01']

    for i in range(len(months)):

        if i == len(months)-1:
            # print(f' i is {i} month i is {months[i]}')
            condition = (results_df['predicted_on'] > months[i])
        else:
            # print(f' i is {i} month i is {months[i]} and month i+1 is {months[i + 1]}')
            condition = (results_df['predicted_on'] > months[i]) & (results_df['predicted_on'] < months[i + 1])

        df = results_df[condition]

        for (train_hours, fuel_hours, predictive_horizon), group in df.groupby(
                ['train_hours', 'fuel_hours', 'predictive_horizon']):
            if (fuel_hours, predictive_horizon) != tuple(where):
                # print('train hours type : ', type(train_hours), 'value: ', train_hours)
                # print('fuel hours type : ', type(fuel_hours), 'value: ', fuel_hours)
                # print('predictive horizon type : ', type(predictive_horizon), 'value: ', predictive_horizon)

                # print('continuing')
                continue

            # printc(
            #     f"for combination : (Train Hours, Fuel Hours, Predictive Horizon) : ({train_hours}, {fuel_hours}, {predictive_horizon}) on range : {months[i]} - {months[i + 1] if i != len(months) - 1 else 'end'}",
            #     color='cyan')

            total_net = 0
            cases = 0
            wins = 0
            total_won_net = []
            total_lost_net = []

            for _, row in group.iterrows():
                actual_pnl = float(row['actual_pnl'])
                # predicted_pnl = float(row['predicted_pnl'])
                predicted_pnl = (float(row['avg_prediction']) - float(row['open_price'])) / float(
                    row['open_price']) * 100

                if filter is not None:
                    if isinstance(filter, list):
                        if abs(predicted_pnl) < filter[0] or abs(predicted_pnl) > filter[1]:
                            continue
                    else:
                        if abs(predicted_pnl) < filter:
                            continue

                cases += 1

                if (actual_pnl > 0 and predicted_pnl > 0) or (actual_pnl < 0 and predicted_pnl < 0):
                    total_net += abs(actual_pnl)
                    total_won_net.append(abs(actual_pnl))
                    wins += 1
                else:
                    total_net -= abs(actual_pnl)
                    total_lost_net.append(-abs(actual_pnl))

            avg_profit = total_net / cases if cases != 0 else 0
            win_rate = wins / cases if cases != 0 else 0

            results[(months[i], train_hours, fuel_hours, predictive_horizon)] = {
                'total_net_profit': total_net,
                'avg_profit': avg_profit,
                'win_rate': win_rate,
                'total_trades': cases,
                'best_win': max(total_won_net) if total_won_net else 0,
                'avg_win': sum(total_won_net) / len(total_won_net) if total_won_net else 0,
                'worst_loss': min(total_lost_net) if total_lost_net else 0,
                'avg_loss': sum(total_lost_net) / len(total_lost_net) if total_lost_net else 0,
            }
            # printc(f'Total Net Profit: {total_net:.2f}', color='green')
            # printc(f'Average Profit Per Trade: {avg_profit:.2f}', color='green')
            # printc(f'Win Rate: {win_rate:.2f}\n\n', color='green')
            # printc(f'Mode: Normal\n\n', color='green')
    # print(results)
    lol = pd.DataFrame.from_dict(results, orient='index').reset_index()
    # print(lol.head())
    lol.columns = ['month_interval', 'train_hours', 'fuel_hours', 'predictive_horizon', 'total_net_profit',
                          'avg_profit', 'win_rate', 'total_trades', 'best_win', 'avg_win', 'worst_loss', 'avg_loss']

    # Print the results
    # print(lol)
    filtered_results = lol[
        (lol['fuel_hours'] == where[0]) & (lol['predictive_horizon'] == where[1])]
    print(filtered_results)



# get_monthly_results([50,50])
# exit()
column_names=['train_hours', 'fuel_hours', 'parameters_used', 'pnl', 'predicted_pnl', 'tested_on', 'trained_on', 'mode']
import_filepath = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/ADA_HEDGE_CORRECT_with_net_for_filters_chapter2.csv'
results_df = pd.read_csv(import_filepath, header=None, names=column_names, index_col=False)
print(results_df.head())
condition = results_df['train_hours'] == '1000'
results_df = results_df[condition]
# results_df.to_csv(import_filepath)

#TODO: USE CONDITION, NOW CSVS ARE FAULTED HENCE THE SPECIAL RESAVE
filter = None
results_df['train_hours'].apply(lambda x: float(x))
results_df['fuel_hours'].apply(lambda x: float(x))
results_df['parameters_used'].apply(lambda x: str(x))
results_df['pnl'].apply(lambda x: float(x))
# results_df['predicted_pnl'].apply(lambda x: float(x))
results = {}


for (train_hours, fuel_hours, mode), group in results_df.groupby(['train_hours', 'fuel_hours', 'mode']):
    printc(f"for combination : (Train Hours, Fuel Hours, Mode) : ({train_hours}, {fuel_hours}, {mode})", color='cyan')

    total_net = 0
    cases = 0
    wins = 0
    total_won_net = []
    total_lost_net = []
    for _, row in group.iterrows():
        pnl = float(row['pnl'])

        # use only when predicted pnl available
        predicted_pnl = float(row['predicted_pnl'])
        if filter is not None:
            if isinstance(filter, list):
                if predicted_pnl < filter[0] or predicted_pnl > filter[1]:
                    continue
            else:
                if predicted_pnl < filter:
                    continue

        cases += 1
        total_net += pnl
        if pnl>0:
            total_won_net.append(pnl)
            wins += 1
        else:
            total_lost_net.append(pnl)

    avg_profit = total_net / cases if cases != 0 else 0
    win_rate = wins / cases if cases != 0 else 0

    results[(train_hours, fuel_hours, mode)] = {
        'total_net_profit': total_net,
        'avg_profit': avg_profit,
        'win_rate': win_rate,
        'total_trades': cases,
        'best_win': max(total_won_net) if total_won_net else 0,
        'avg_win': sum(total_won_net) / len(total_won_net) if total_won_net else 0,
        'worst_loss': min(total_lost_net) if total_lost_net else 0,
        'avg_loss': sum(total_lost_net) / len(total_lost_net) if total_lost_net else 0,
    }
    printc(f'Total Net Profit: {total_net:.2f}', color='green')
    printc(f'Average Profit Per Trade: {avg_profit:.2f}', color='green')
    printc(f'Win Rate: {win_rate:.2f}\n\n', color='green')
    printc(f'Mode: Normal\n\n', color='green')


results_df1 = pd.DataFrame.from_dict(results, orient='index').reset_index()
results_df1.columns = ['train_hours', 'fuel_hours', 'mode', 'total_net_profit', 'avg_profit', 'win_rate', 'total_trades', 'best_win', 'avg_win', 'worst_loss', 'avg_loss']
print(results_df1.sort_values(by=['total_net_profit', 'avg_profit'], ascending=[False, False]))



