import itertools
import os
from Futures_Statistics.Wrappers import show_framework_status
# from Futures_Statistics.Vault.extras.source_codes_for_spammer_files.nesto_cooks_custom_moment_EXILED_in_VAULT_analytical import get_code_function
from Futures_Statistics.Vault.extras.source_codes_for_spammer_files.nesto_cooks_custom_moment_EXILED_in_VAULT_predictive import get_code_function

base_path = 'nesto_cooks_tester_general_apt_predictive'
os.makedirs(base_path, exist_ok=True)
show_framework_status(overwrite=True)

all_possible_columns = ['close_mean', 'close_std', 'price_change_mean', 'price_change_std', 'sma_50', 'macd', 'rsi', 'atr', 'cmf', 'adx', 'vwap']
all_possible_lists = list()
for feature_combo_size in range(5, 8):
    for key_columns in itertools.combinations(all_possible_columns, feature_combo_size):
        all_possible_lists.append(key_columns)

current_cores_available = 8

default_config_example = """
if __name__ == "__main__":
    # TODO: SEE THIS:: SET FOR 1 DAY DON'T FORGET
    start_date = '2024-01-01T00:00:00Z'
    end_date = '2024-10-31T00:00:00Z'
    test_start_date = '2024-11-01T00:00:00Z'
    test_end_date = '2024-12-31T00:00:00Z'
    n = 1
    mode = 'day'
    coins = ['APT/USDT']  # l, 'BTC/USDT', 'ETH/USDT', 'SOL/USDT', 'KAS/USDT', 'BNB/USDT']
    normalized = True
    #TODO: EXECUTION, NAME AND COLUMNS ARE TO BE ADDED AS FOLOOWING
    #columns_list = []
    #name=""
    #main(start_date, end_date, n, mode, coins, test_start_date, test_end_date, NORMALIZED=normalized, columns_list=columns_list, name=name,)
"""
def split_list_into_sublists(lst, num_sublists=16):
    # Calculate the size of each sublist
    sublist_size = len(lst) // num_sublists
    # Split the list into sublists
    sublists = [lst[i * sublist_size:(i + 1) * sublist_size] for i in range(num_sublists)]
    # If there are any remaining elements, add them to the last sublist
    remaining_elements = len(lst) % num_sublists
    if remaining_elements != 0:
        sublists[-1].extend(lst[-remaining_elements:])
    return sublists

sublists = split_list_into_sublists(all_possible_lists, current_cores_available)

configs = []
for i in range(current_cores_available):
    code = get_code_function()
    name =f'nesto_cooks_teil_{i + 1}_apt_predictive'
    current_columns = sublists[i]
    script_content =code + default_config_example + f"""
    \n    columns_list = {current_columns}\n    name='{name}'\n    main(start_date, end_date, n, mode, coins, test_start_date, test_end_date, NORMALIZED=normalized, columns_list=columns_list, name=name)

    """

    os.makedirs(f'{base_path}/script_{i + 1}', exist_ok=True)

    with open(f'{base_path}/script_{i + 1}/test_script_{i + 1}.py', 'w') as file:
        file.write(script_content)
    print(f"test_script_{i + 1} created successfully in the '{base_path}' folder.")