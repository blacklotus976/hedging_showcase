import pandas as pd
from Futures_Statistics.Wrappers import printc, show_framework_status
show_framework_status()
pd.set_option('display.max_rows', None)
# # pd.set_option('display.max_columns', None)
# # pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
# # pd.set_option('display.max_colwidth', None)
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



print(f"++++++++NOOH SUS RESULTS++++++++")
# results_df = pd.read_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/DOGE_UPDATED_LSTM.csv')
# results_df['train_hours'] = 2000
# 'train_hours': train_hours,
#                 'fuel_hours': fuel_hour,
#                 'predictive_horizon': predictive_horizon,
#                 'actual_pnl': actual_pnl,
#                 'predicted_pnl': predicted_pnl,
#                 'fueled_on': f'[{fuel_range_start} -> {fuel_range_end}]',
#                 'predicted_on': f'[{predictive_range_start} -> {predictive_range_end}]',
#                 'trained_on': train_range,
#                 'actual_price_on_trade_end': eventual_price,
#                 'predicted_price_on_trade_end': predicted_eventual_price,
#                 'min_trade_range': min(actual_prices),
#                 'max_trade_range': max(actual_prices),
#                 'open_price': open_price,
#                 'avg_prediction': sum(predicted_prices) / len(predicted_prices) if predicted_prices is not None else 0
# column_names = ['train_hours', 'fuel_hours', 'predictive_horizon', 'actual_pnl', 'predicted_pnl', 'fueled_on', 'predicted_on', 'trained_on', 'actual_price_on_trade_end', 'predicted_price_on_trade_end', 'min_trade_range', 'max_trade_range', 'open_price', 'avg_prediction']

# Read the CSV file and assign the column names
# results_df = pd.read_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/ADA_LSTM_OHLCV_FOR_C.csv')
# results_df.columns.names = ['train_hours', 'fuel_hours', 'predictive_horizon', 'actual_pnl', 'predicted_pnl', 'fueled_on', 'predicted_on', 'trained_on', 'actual_price_on_trade_end', 'predicted_price_on_trade_end', 'min_trade_range', 'max_trade_range', 'open_price', 'avg_prediction']

# Define the correct column names
column_names = [
    'train_hours', 'fuel_hours', 'predictive_horizon', 'actual_pnl', 'predicted_pnl',
    'fueled_on', 'predicted_on', 'trained_on', 'actual_price_on_trade_end',
    'predicted_price_on_trade_end', 'min_trade_range', 'max_trade_range',
    'open_price', 'avg_prediction'
]

# Read the CSV file into a DataFrame and set the column names
results_df = pd.read_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/ULTRA_ADA_FEATURES_LSTM_CORRECTO.csv', header=None, names=column_names)

# Filter the DataFrame for train_hours == 5000
#limit the rows to those having value trainhours == 5000
condition = results_df['train_hours'] == '2000'
filter = None
results_df = results_df[condition]
# print(results_df.head())
# print(results_df.tail())
# #check if string numbers in rows can be converted to float
results_df['actual_pnl'].apply(lambda x: float(x))
results_df['predicted_pnl'].apply(lambda x: float(x))
results_df['train_hours'].apply(lambda x: int(x))
results_df['fuel_hours'].apply(lambda x: int(x))
results_df['predictive_horizon'].apply(lambda x: int(x))
results_df['avg_prediction'].apply(lambda x: float(x))
results_df['open_price'].apply(lambda x: float(x))
print(f"+++++++++++++++++++++++++++++++++++++++++++++")
# exit()
# condition =

results = {}


for (train_hours, fuel_hours, predictive_horizon), group in results_df.groupby(['train_hours', 'fuel_hours', 'predictive_horizon']):
    # printc(f"for combination : (Train Hours, Fuel Hours, Predictive Horizon) : ({train_hours}, {fuel_hours}, {predictive_horizon})", color='cyan')

    # Calculate total net profit and wins
    total_net = 0
    cases = 0
    wins = 0
    total_won_net = []
    total_lost_net = []
    for _, row in group.iterrows():
        actual_pnl = float(row['actual_pnl'])
        # predicted_pnl = float(row['predicted_pnl'])
        predicted_pnl = (float(row['avg_prediction']) - float(row['open_price'])) / float(row['open_price']) * 100

        if filter is not None:
            if type(filter) == list:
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
    mode='normal'

    # results[(train_hours, fuel_hours, predictive_horizon, mode)] = {
    results[(train_hours, fuel_hours, predictive_horizon)] = {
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



    # for _, row in group.iterrows():
    #     predicted_pnl_avg = (row['predicted_pnl'] - row['open_price'])/ row['open_price'] * 100
    #     actual_pnl = row['actual_pnl']
    #     if filter is not None:
    #         if type(filter) == list:
    #             if abs(predicted_pnl_avg) < filter[0] or abs(predicted_pnl_avg) > filter[1]:
    #                 continue
    #         if abs(predicted_pnl_avg) < filter:
    #             continue
    #     cases += 1
    #
    #     if (actual_pnl > 0 and predicted_pnl_avg > 0) or (actual_pnl < 0 and predicted_pnl_avg < 0):
    #         total_net += abs(actual_pnl)
    #         total_won_net.append(abs(actual_pnl))
    #         wins += 1
    #     else:
    #         total_net -= abs(actual_pnl)
    #         total_lost_net.append(-abs(actual_pnl))
    #
    # avg_profit = total_net / cases if cases != 0 else 0
    # win_rate = wins / cases if cases != 0 else 0
    # mode='average'
    # results[(train_hours, fuel_hours, predictive_horizon, mode)] = {
    #     'total_net_profit': total_net,
    #     'avg_profit': avg_profit,
    #     'win_rate': win_rate,
    #     'total_trades': cases,
    #     'best_win': max(total_won_net) if total_won_net else 0,
    #     'avg_win': sum(total_won_net) / len(total_won_net) if total_won_net else 0,
    #     'worst_loss': min(total_lost_net) if total_lost_net else 0,
    #     'avg_loss': sum(total_lost_net) / len(total_lost_net) if total_lost_net else 0,
    # }
    # printc(f'Total Net Profit: {total_net:.2f}', color='green')
    # printc(f'Average Profit Per Trade: {avg_profit:.2f}', color='green')
    # printc(f'Win Rate: {win_rate:.2f}\n\n', color='green')
    # printc(f'Mode: Average\n\n', color='green')

# Convert results to a DataFrame for better readability
results_df1 = pd.DataFrame.from_dict(results, orient='index').reset_index()
results_df1.columns = ['train_hours', 'fuel_hours', 'predictive_horizon', 'total_net_profit', 'avg_profit', 'win_rate', 'total_trades', 'best_win', 'avg_win', 'worst_loss', 'avg_loss']#, 'mode']
print(results_df1.head())
# Print the results
print(results_df1.sort_values(by=['total_net_profit', 'avg_profit'], ascending=[False, False]))



