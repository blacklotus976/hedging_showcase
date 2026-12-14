from ast import literal_eval
from itertools import combinations
import pandas as pd
pd.set_option('display.max_rows', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)
import numpy as np
from tqdm import tqdm
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Wrappers import show_framework_status, printc

show_framework_status()

models = ['lstmatt', 'nkfssm', 'TiDE', 'TiDE_XGB', 'TSMixer', 'TSMixer_XGB', 'XGBoost', 'lstmattxgb', 'TransGPT', 'TransGPT_XGB']
classifications =['_normal_classified', '_strict_classified', '_avg_classified']

# Load the CSV file
df = pd.read_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/collected_results/GROUP_A.csv')
df['actual_pnls'] = df['actual_pnls'].apply(lambda x: literal_eval(x))

# Initialize the results DataFrame
results_df = pd.DataFrame(columns=['combination', 'classification', 'cases', 'net', 'avg_net', 'win_rate', 'max_profit', 'min_drawdown', 'stoploss', 'target', 'custom_score'])

def add(characters: list) -> str:
    if len(characters) == 2:
        if 'U' in characters:
            # if 'L' in characters:
            #     return 'L'
            # elif 'S' in characters:
            #     return 'S'
            # elif 'SL' in characters:
            #     return 'L'
            # elif 'SS' in characters:
            #     return 'S'
            return 'pass'
        elif 'S' in characters and 'L' in characters:
            return 'pass'
        elif 'SS' in characters and 'SL' in characters:
            return 'pass'
        elif 'S' in characters and 'SL' in characters:
            return 'pass'
        elif 'L' in characters and 'SS' in characters:
            return 'pass'
        elif 'L' in characters and 'SL' in characters:
            return 'L'
        elif 'S' in characters and 'SS' in characters:
            return 'S'
    elif len(characters) == 3:
        if 'U' in characters:
            if characters.count('U')>1:
                return 'pass'
            characters.remove('U')
            return add(characters)
        elif characters.count('SS') + characters.count('S') > characters.count('SL') + characters.count('L'):
            return 'S'
        else:
            return 'L'
    elif len(characters) == 4:
        if 'U' in characters:
            if characters.count('U')>1:
                return 'pass'
            characters.remove('U')
            return add(characters)
        elif characters.count('SS') + characters.count('S') > characters.count('SL') + characters.count('L'):
            return 'S'
        else:
            return 'L'
    elif len(characters) == 5:
        if 'U' in characters:
            if characters.count('U')>2:
                return 'pass'
            characters.remove('U')
            return add(characters)
        elif characters.count('SS') + characters.count('S') > characters.count('SL') + characters.count('L'):
            return 'S'
        else:
            return 'L'
    return 'U'

stoplosses = [None, 0.5,1,1.5,2,3,5]
targets = [None,1,2,3,4,5]
total_iterations = sum(1 for _ in combinations(models, 2)) * len(classifications) * len(stoplosses) * len(targets)
for r in range(3, len(models) + 1):
    total_iterations += sum(1 for _ in combinations(models, r)) * len(classifications) * len(stoplosses) * len(targets)

with tqdm(total=total_iterations, desc='Processing combinations') as pbar:
    for r in range(2, len(models) + 1):
        for combo in combinations(models, r):
            for classification in classifications:
                for stoploss in stoplosses:
                    for target in targets:
                        current_combo = [f'{model}{classification}' for model in combo]
                        nets = []

                        for _, row in df.iterrows():
                            characters = [row[col] for col in current_combo]
                            direction = add(characters)
                            actual_pnls = row['actual_pnls']
                            last_pnl = actual_pnls[-1]
                            if direction == 'pass' or direction == 'U':
                                continue
                            if direction == 'L' and last_pnl >= 0:
                                net = abs(last_pnl)
                            elif direction == 'S' and last_pnl <= 0:
                                net = abs(last_pnl)
                            elif direction == 'L' and last_pnl <= 0:
                                net = -abs(last_pnl)
                            elif direction == 'S' and last_pnl >= 0:
                                net = -abs(last_pnl)
                            else:
                                raise ValueError(f"Unexpected direction: {direction} with last_pnl: {last_pnl}")


                            if stoploss is not None:
                                if net <- stoploss:
                                    net = -stoploss
                            if target is not None:
                                if net > target:
                                    net = target
                            nets.append(net)
                            # printc(f'[DEBUG STATEMENTS]: COMBINATION [{combo}] on classification method [{classification}] Won/Lost [{net}]% because of {direction} with {characters} and actual pnl: {actual_pnls[-1]}', color='yellow')

                        total_net = np.sum(nets)
                        cases = len(nets)
                        avg_net = total_net / cases if cases > 0 else 0
                        win_rate = len([x for x in nets if x > 0]) / cases if cases > 0 else 0
                        max_profit = max(nets) if nets else 0
                        min_drawdown = min(nets) if nets else 0
                        dict_obj = {
                            'combination': combo,
                            'cases': cases,
                            'classification': classification,
                            'net': total_net,
                            'avg_net': avg_net,
                            'win_rate': win_rate,
                            'max_profit': max_profit,
                            'min_drawdown': min_drawdown,
                            'stoploss': stoploss,
                            'target': target
                        }
                        results_df = uiui.append(results_df, dict_obj)
                        pbar.update(1)
printc(f'{results_df}', color='purple')
print('\n')
printc('----------------------REPORT START----------------------', color='green')
printc(f'Continuing to show top results based on NET', color='green')
printc(f'{results_df.sort_values(by="net", ascending=False).head(10)}', color='blue')
printc(f'Continuing to show top results based on AVG NET', color='green')
printc(f'{results_df.sort_values(by="avg_net", ascending=False).head(10)}', color='blue')
printc(f'Continuing to show top results based on WIN RATE', color='green')
printc(f'{results_df.sort_values(by="win_rate", ascending=False).head(10)}', color='blue')
printc(f'Continuing to show top results based on Custom Score [net, avg, winrate] = [0.35, 0.35, 0.3]', color='green')
results_df['custom_score'] = 0.2 * results_df['net'] + 0.3 * results_df['avg_net'] + 0.5 * results_df['win_rate']
printc(f'{results_df.sort_values(by="custom_score", ascending=False).head(10)}', color='blue')
printc('-----------------------REPORT END-----------------------', color='green')