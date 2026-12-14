import os
import shutil
from datetime import datetime

import matplotlib.pyplot as plt
import pandas as pd
from tqdm import tqdm

from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest


def create_directory(name, coin, n, mode, start_date, end_date, cumulative_train=False):
    if not cumulative_train:
        folder_name = f"KWNSTANTINA_{name}__{coin}__{n}__x__{mode}__{start_date}__{end_date}"
    else:
        folder_name = f"KWNSTANTINA_{name}__{coin}__{n}__x__{mode}__{start_date}__{end_date}__CUMULATIVE_TRAIN"
    if not os.path.exists(folder_name):
        os.makedirs(folder_name)
    return folder_name

def create_text_file(folder_name):
    file_path = os.path.join(folder_name, "kwnstantina_report.txt")
    with open(file_path, 'w') as f:
        f.write(f"Initialized at {datetime.now()}\n")
    return file_path

def save_graph(folder_name, graph_name, x_data, y_data_tested, y_data_trained):
    plt.figure()
    plt.plot(x_data, y_data_tested, label='Tested')
    plt.plot(x_data, y_data_trained, label='Trained')
    plt.title(graph_name)
    plt.xlabel('Range Start')
    plt.ylabel('Cumulative Profits')
    plt.legend()
    plt.savefig(os.path.join(folder_name, f"{graph_name}.png"))
    plt.close()

def save_graph_simpler(folder_name, graph_name, x_data, y_data):
    plt.figure()
    plt.plot(x_data, y_data)
    plt.title(graph_name)
    plt.xlabel('Range Start')
    plt.ylabel('CHF%')
    plt.legend()
    plt.savefig(os.path.join(folder_name, f"{graph_name}.png"))
    plt.close()


def zip_directory(folder_name):
    shutil.make_archive(folder_name, 'zip', folder_name)

def save_pd_as_csv(df, folder_name, name):
    df.to_csv(os.path.join(folder_name, f"{name}.csv"), index=False)

