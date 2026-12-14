import numpy as np
import pandas as pd
from Futures_Statistics.Wrappers import printc, show_framework_status
from ast import literal_eval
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
from Futures_Statistics.Services import UiUiTheAnalyser as uiui

import_filepath = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/NESTO_ADA_FEATURES_LONG_TEST_10K_1440_log_returns_macd_hist_stochk_atr_adx_mfi_XGBBOOSTED_WITH_ATTENTION_list_output.csv'
expected_columns = ['train_hours','fuel_hours','predictive_horizons','actual_pnls','trained_on','tested_on','model_window_size_12_free','model_window_size_12_restrained','model_window_size_18_free','model_window_size_18_restrained','model_window_size_24_free','model_window_size_24_restrained','model_window_size_36_free','model_window_size_36_restrained','model_window_size_48_free','model_window_size_48_restrained','model_window_size_72_free','model_window_size_72_restrained','model_window_size_84_free','model_window_size_84_restrained','model_window_size_96_free','model_window_size_96_restrained','model_window_size_108_free','model_window_size_108_restrained','model_window_size_120_free','model_window_size_120_restrained'
]
df = pd.read_csv(import_filepath, header=0, names=expected_columns)

for column in expected_columns:
    df = df[df[column] != column]
# drop all restrained columns
df = df.drop([col for col in df.columns if 'restrained' in col], axis=1)

printc(f'-------------------DEMO imported from csv-------------------\n{df.head()}\n\n{df.tail()}\n\n{df.info()}\n\n{df.describe()}\n-------------------DEMO END-------------------')
windows_sizes_used = [12, 18, 24, 36, 48, 72, 84, 96, 108, 120]
try:
    df['train_hours']=df['train_hours'].apply(lambda x: float(x))
    df['fuel_hours']=df['fuel_hours'].apply(lambda x: literal_eval(x))
    df['predictive_horizons']=df['predictive_horizons'].apply(lambda x: literal_eval(x))
    df['actual_pnls']=df['actual_pnls'].apply(lambda x: literal_eval(x))
except Exception as e:
    # print the errored row

    print(f'Error: {e}')
for window in windows_sizes_used:
    col_name = f'model_window_size_{window}_free'
    df[col_name]=df[col_name].apply(lambda x: literal_eval(x))
df['trained_on']=df['trained_on'].apply(lambda x: str(x))
df['tested_on']=df['tested_on'].apply(lambda x: str(x))

def classify_prediction(predictions):
    """
    Classifies a prediction list into one of the five categories: U, S, L, SS, SL
    """
    if isinstance(predictions, float) or isinstance(predictions, int):
        if predictions < -5:
            return 'SS'
        elif predictions < -2:
            return 'S'
        elif predictions > 5:
            return 'SL'
        elif predictions > 2:
            return 'L'
        else:
            return 'U'
    avg_pred = np.mean(predictions)
    sign_flips = np.sum(np.sign(predictions[:-1]) != np.sign(predictions[1:]))

    if sign_flips > 2:
        return 'U'  # Too wavy, undefined
    elif avg_pred < -2.5:
        return 'SS'
    elif avg_pred < -0.75:
        return 'S'
    elif avg_pred > 2.5:
        return 'SL'
    elif avg_pred > 0.75:
        return 'L'
    else:
        return 'U'

def compare_classifications(x,y):
    """
    Compares two classification strings and returns 1 if they are the same, 0 otherwise
    """
    if x == y: return 1
    if x == 'SS'  and y == 'S': return 1
    if x == 'SL'  and y == 'L': return 1
    return 0


def rank_classifications(x):
    values = {}
    values['U'] = 0
    values['S'] = -1
    values['L'] = 1
    values['SS'] = -2
    values['SL'] = 2
    return values[x]


def evaluate_models(df, window_sizes):
    """
    Evaluates all models' predictions in a dataframe.
    - Classifies predictions
    - Classifies actual PnLs
    - Generates 101010 win/loss sequences
    - Computes win rate for each model
    """
    results = {}

    for window in window_sizes:
        model_col = f'model_window_size_{window}_free'

        if model_col in df.columns:
            df[f'{model_col}_classified'] = df[model_col].apply(classify_prediction)
            df['actual_pnl_classified'] = df['actual_pnls'].apply(classify_prediction)

            # Generate binary win/loss string
            # df[f'{model_col}_win'] = (df[f'{model_col}_classified'] == df['actual_pnl_classified']).astype(int)
            df[f'{model_col}_win'] = df.apply(lambda x: compare_classifications(x[f'{model_col}_classified'], x['actual_pnl_classified']), axis=1)
            win_rate = df[f'{model_col}_win'].mean()

            results[model_col] = {'win_rate': win_rate}
            print(f'{model_col} Win Rate: {win_rate:.2%}')

    return results

def get_models_predictions(df, window_sizes):
    """
    Returns a dictionary of model predictions for each window size
    """
    #check the columns 'df[f'{model_col}_classified']' and add their values to sum up to one value
    total_score = 0
    for window_size in window_sizes:
        model_col = f'model_window_size_{window_size}_free'
        total_score = total_score + rank_classifications(classify_prediction(df[model_col]))
    return total_score, classify_prediction(total_score)


# Add the 'prediction' column
df['actual_pnls_classified'] = df['actual_pnls'].apply(classify_prediction)
df['actual_pnls_avg'] = df['actual_pnls'].apply(np.mean)
df['prediction'] = df.apply(lambda row: get_models_predictions(row, windows_sizes_used), axis=1)

def get_avg_prediction(df, window_sizes):
    """
    Returns the average prediction by summing the corresponding elements of each list
    and then dividing by the number of window sizes.
    """
    total_predictions = [0] * 5  # Assuming each list has 5 values
    for window_size in window_sizes:
        model_col = f'model_window_size_{window_size}_free'
        predictions = df[model_col]
        for i in range(5):
            total_predictions[i] += predictions[i]
    avg_predictions = [x / len(window_sizes) for x in total_predictions]
    return avg_predictions

# Add the 'avg_prediction' column
df['avg_prediction'] = df.apply(lambda row: get_avg_prediction(row, windows_sizes_used), axis=1)
df['avg_prediction_classified'] = df['avg_prediction'].apply(classify_prediction)

# Drop all columns related to different models
columns_to_keep = ['actual_pnls', 'actual_pnls_classified', 'actual_pnls_avg', 'tested_on', 'prediction', 'avg_prediction', 'avg_prediction_classified']
df = df[columns_to_keep]


results = evaluate_models(df, windows_sizes_used)
printc(f'-------------------DF CONFIGURED-------------------\n{df.head()}\n\n{df.tail()}\n-------------------SHOW END-------------------')

printc(f'\n\n\n\n\n{df}', color='blue')
df.to_csv('results_for_mon_amie_bot.csv')
def check_win_rate(df, target=5, stoploss=-1):
    """
    Checks the win rate based on the prediction character and actual_pnls_avg.
    If the prediction is 'U', it is ignored.
    If the prediction is 'SS' or 'S' and actual_pnls_avg is negative, it is a win.
    If the prediction is 'SL' or 'L' and actual_pnls_avg is positive, it is a win.
    Otherwise, it is a loss.
    """
    net = 0
    won = 0
    total = 0
    all_trades = []

    for index, row in df.iterrows():
        prediction_char = row['prediction'][1]
        # prediction_char = row['avg_prediction_classified']
        actual_pnls_avg = row['actual_pnls_avg']

        if prediction_char in ['U', 'S', 'L']:
            continue

        if (prediction_char in ['SS', 'S'] and actual_pnls_avg < 0) or (prediction_char in ['SL', 'L'] and actual_pnls_avg > 0):
            if target is not None:
                if any(row['actual_pnls'][i] < -target and prediction_char in ['SS', 'S'] or row['actual_pnls'][i] > target and prediction_char in ['SL', 'L'] for i in range(5)):
                    this_net = target
                    net+=this_net
                else:
                    # net += abs(actual_pnls_avg)
                    this_net = abs(row['actual_pnls'][-1])
                    net += this_net
                # net += abs(actual_pnls_avg)
            else:
                this_net= abs(row['actual_pnls'][-1])
                net +=this_net

            won += 1
            printc(f'Case : {prediction_char} - {actual_pnls_avg}, Won!!! total net till now : {net}', color='blue')

        else:
            if any(row['actual_pnls'][i] > -stoploss and prediction_char in ['SS', 'S'] or row['actual_pnls'][i] < stoploss and prediction_char in ['SL', 'L'] for i in range(5)):
                this_net = -abs(stoploss)
                net+= this_net
            else:
                # net -= abs(actual_pnls_avg)
                this_net = -abs(row['actual_pnls'][-1])
                net += this_net
            printc(f'Case : {prediction_char} - {actual_pnls_avg}, Lost!!! total net till now : {net}', color='red')
        total += 1
        all_trades.append([prediction_char, this_net])

    win_rate = won / total if total > 0 else 0
    return net, net/total if total !=0 else 0, win_rate, total,all_trades

net, avg, winrate, cases, all_cases = check_win_rate(df)
printc(f'Net: {net:.2f}, Avg: {avg:.2f}, Win Rate: {winrate:.2%}, allover  {cases} total cases', color='green')

import matplotlib.pyplot as plt
import numpy as np

def calculate_compounding_returns(actual_pnls, threshold):
    """
    Calculate compounding returns every 'threshold' trades
    """
    compounding_returns = [100]
    for i in range(0, len(actual_pnls), threshold):
        compounding_returns.append(compounding_returns[-1] * (1 + sum(actual_pnls[i:i+threshold])))
    return compounding_returns


def calculate_compounding_returns_special(actual_pnls, threshold, initial_bet=100, increase_rate=0.05, target=5):
    """
    Calculate compounding returns with a special case:
    - The bet stays the same and is supported by an external bank.
    - Every batch that has a total net above five, the bet increases by 5%.
    """
    compounding_returns = [initial_bet]
    current_bet = initial_bet

    for i in range(0, len(actual_pnls), threshold):
        batch_pnls = actual_pnls[i:i + threshold]
        batch_net = sum(batch_pnls)

        if batch_net > target:
            current_bet *= (1 + increase_rate)

        compounding_returns.append(compounding_returns[-1] + current_bet * batch_net)

    return compounding_returns

# Sample data for demonstration
# Replace these with your actual data
trades = [x[0] for x in all_cases]
actual_pnls = [x[1] for x in all_cases]
cumulative_pnls = np.cumsum(actual_pnls)
#every x trades
threshold = 10

# Calculate compounding returns
# initial_investment = 100
# compounding_returns = [initial_investment]
# for i in range(0, len(actual_pnls), threshold):
#     compounding_returns.append(compounding_returns[-1] * (1 + sum(actual_pnls[i:i+threshold])))
special_combounding = calculate_compounding_returns_special(actual_pnls, threshold=threshold, initial_bet=100, increase_rate=0.05, target=5)
# Create the figure and subplots
fig, axs = plt.subplots(4, 1, figsize=(12, 18))

# Upper plot: Directions in each trade with arrows
for i, trade in enumerate(trades):
    if trade == 'L':
        axs[0].arrow(i, 0, 0, 1, head_width=0.3, head_length=0.1, fc='green', ec='green')
    elif trade == 'SL':
        axs[0].arrow(i, 0, 0, 2, head_width=0.3, head_length=0.1, fc='green', ec='green')
    elif trade == 'S':
        axs[0].arrow(i, 0, 0, -1, head_width=0.3, head_length=0.1, fc='red', ec='red')
    elif trade == 'SS':
        axs[0].arrow(i, 0, 0, -2, head_width=0.3, head_length=0.1, fc='red', ec='red')
axs[0].set_title('Trade Directions')
axs[0].set_xlim(-1, len(trades))
axs[0].set_ylim(-3, 3)
axs[0].set_yticks([])

# Middle plot: Cumulative PnL
axs[1].plot(cumulative_pnls, marker='o')
axs[1].set_title('Cumulative PnL')
axs[1].set_ylabel('Cumulative PnL')
axs[1].set_xlabel('Trade Number')

# Third plot: Height of each PnL
axs[2].bar(range(len(actual_pnls)), actual_pnls, color=['green' if x > 0 else 'red' for x in actual_pnls])
axs[2].set_title('Height of Each PnL')
axs[2].set_ylabel('PnL')
axs[2].set_xlabel('Trade Number')

# Fourth plot: Compounding Returns
axs[3].plot(special_combounding, marker='o')
axs[3].set_title('Compounding Returns')
axs[3].set_ylabel('Compounding Returns')
axs[3].set_xlabel(f'Batch Number (every {threshold} trades) --custom compounding')

# Adjust layout
plt.tight_layout()
plt.show()