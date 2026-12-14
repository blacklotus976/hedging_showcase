import itertools
import os
from Futures_Statistics.Wrappers import printc, show_framework_status
from Futures_Statistics.random import G_R_E_M_editor as grem
from Futures_Statistics.Vault.extras.source_codes_for_spammer_files.nooh_centric_grem_LALALALALALALALALA import get_code_function
os.makedirs('nooh_centric_grem_kwnstantina', exist_ok=True)
show_framework_status(overwrite=True)

all_possible_columns = ['close_mean', 'close_std', 'price_change_mean', 'price_change_std', 'sma_50', 'macd', 'rsi', 'atr', 'cmf', 'adx', 'vwap']
all_possible_lists = list()
for feature_combo_size in range(5, 8):
    for key_columns in itertools.combinations(all_possible_columns, feature_combo_size):
        key_columns = list(key_columns)
        all_possible_lists.append(key_columns)

current_cores_available = 1
base_grem_filepath = "C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/OurGOOD_CUSTOM_STUFF/NOOH_CENTRAL/NOOH_CENTRAL_APT-USDT_2024-01-01T00-00-00Z_2024-10-31T00-00-00Z_1_x_day_multiple_train.grem"
model = grem.GremEditor()
model.open(file_path = base_grem_filepath)
default_config_example = """
# if __name__ == '__main__':
#     filepath = "C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/OurGOOD_CUSTOM_STUFF/NOOH_CENTRAL/NOOH_CENTRAL_APT-USDT_2024-01-01T00-00-00Z_2024-10-31T00-00-00Z_1_x_day_multiple_train.grem"
#     normalize_features = True
#     start_date = '2024-01-01T00:00:00Z'
#     end_date = '2024-10-31T00:00:00Z'  # '2024-10-31T00:00:00Z'
#     test_start_date = '2024-11-01 00:00:00'
#     test_end_date = '2025-01-31 00:00:00'
#     n = 1
#     mode = 'day'
#     coin = 'APT/USDT'
#     name = ''
#     columns =[]
#     main(filepath, coin, start_date, end_date, test_start_date, test_end_date, n, mode, name, columns, normalize_features)
"""

base_config = """
if __name__ == '__main__':
    normalize_features = True
    start_date = '2024-01-01T00:00:00Z'
    end_date = '2024-10-31T00:00:00Z'  # '2024-10-31T00:00:00Z'
    test_start_date = '2024-11-01 00:00:00'
    test_end_date = '2025-01-31 00:00:00'
    n = 1
    mode = 'day'
    coin = 'APT/USDT'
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

# Example usage

sublists = split_list_into_sublists(all_possible_lists)



configs = []
for i in range(current_cores_available):
    os.makedirs(f'kwnstantina_cooks_nooh_centric_{i + 1}/script_{i + 1}', exist_ok=True)
    path = model.copy(base_grem_filepath, f'/Futures_Statistics/Vault/kwnstantina_cooks_nooh_centric_{i + 1}/grem_{i+1}.grem')
    code = get_code_function()
    name =f'nooh_centric_kwn_{i}'
    current_columns = sublists[i]
    script_content =code + f"""
    \n    columns_list = {current_columns}\n    name='{name}'\n    file_path='{path}'\n    main(filepath, coin, start_date, end_date, test_start_date, test_end_date, n, mode, name, columns, normalize_features)

    """
    new_file = code + script_content



    with open(f'nesto_cooks_tester_general/script_{i + 1}/test_script_{i + 1}.py', 'w') as file:
        file.write(new_file)
    print("Script created successfully in the 'nesto_cooks_tester_general' folder.")