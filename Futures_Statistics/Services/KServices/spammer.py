import os
from Futures_Statistics.Wrappers import printc
# Create the folder named 'tester_general'
os.makedirs('tester_general', exist_ok=True)

# Define the content of the functions to be copied
code = """ 
import warnings
import os
import ccxt
import pandas as pd
import matplotlib.pyplot as plt
from scipy.stats import stats
from fpdf import FPDF
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
from Futures_Statistics.random import G_R_E_M_editor as Grem
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
from Futures_Statistics.NN.OurGOOD_CUSTOM_STUFF.GREM_BREAD_AND_CAKE_FACTORIES import NOOH_CENTRIC_GREM_FACTORY as factory
from Futures_Statistics.NN.OurGOOD_CUSTOM_STUFF.GREM_BREAD_AND_CAKE_FACTORIES import FEATURES as ff
#TODO: GENERALIZE DEBUG TO WORK FOR ALL MODES, NOT JUST ROLLING TRAIN
'''PROGRAM DECLARATIONS--DON'T TOUCH NESTO'''
model = Grem.GremEditor()
service = utilities(ccxt.binance())
ANH = ANH_backTest(fees=0)
warnings.filterwarnings("ignore", message="invalid value encountered in subtract")
pd.set_option('display.max_columns', None)
PARAMS_COLUMNS = ['look_back', 'central_area', 'takeouts']
REWARD_COLUMNS = ['gross', 'net', 'avg_profit_per_trade', 'cases_counter', 'avg_trade_duration', 'statistics']
location = 'Futures_Statistics/Services/KServices/K_nooh_centric_grem_consistency_check.py'
colors = {
    'DEBUG': 'green',
    'INFO': 'blue',
    'WARNING': 'dark_blue',
    'ERROR': 'red',
    'CRITICAL': 'purple'
}

# logger = wrp.get_logger_custom(location)
'''ALGO DECLARATIONS--TOUCH NESTO (IF YOU LIKE)'''
# FEATURES_USED = ['close_std', 'price_change_mean', 'sma_50', 'adx']
# FAMILIARITY_THRESHOLD = None
# PNL_THRESHOLD = 5
# SCORE_WEIGHTS = [0.5, 0.5]
# LOOK_BACK = 180
# # file_path, skipped_first = factory.cook(start_date='2021-01-01T00:00:00Z', end_date='2022-01-01T00:00:00Z', n=3, mode='day', coin='SOL/USDT', key_columns=FEATURES_USED, parallel_train=False)
# # USING_EXTRA_TRAINED_MODEL = (True, 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/Services/KServices/test_apt_pre_Trained.grem')#(False, 'empty_data')
# USING_EXTRA_TRAINED_MODEL = (False, 'empty_data')
# USING_ROLLING_TRAIN = (True, 2, 'week', 6, 'day', False)
# CUMULATIVE_TRAIN = False
# ANALYSIS_INTERVAL = (3, 'day')
# UPDATE_INTERVAL = (3, 'month')
# GENERAL_RANGE = ('2024-01-01T00:00:00Z', '2025-01-31T00:00:00Z')
# COIN = 'APT/USDT'

def generate_pdf_report(ranges, results_df, configuration, name='consistency_check_report'):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)

    FEATURES_USED = configuration['FEATURES_USED']
    FAMILIARITY_THRESHOLD = configuration['FAMILIARITY_THRESHOLD']
    PNL_THRESHOLD = configuration['PNL_THRESHOLD']
    SCORE_WEIGHTS = configuration['SCORE_WEIGHTS']
    LOOK_BACK = configuration['LOOK_BACK']
    USING_EXTRA_TRAINED_MODEL = configuration['USING_EXTRA_TRAINED_MODEL']
    USING_ROLLING_TRAIN = configuration['USING_ROLLING_TRAIN']
    ROLLING_TRAIN_DEBUG = configuration['ROLLING_TRAIN_DEBUG']
    CUMULATIVE_TRAIN = configuration['CUMULATIVE_TRAIN']
    ANALYSIS_INTERVAL = configuration['ANALYSIS_INTERVAL']
    UPDATE_INTERVAL = configuration['UPDATE_INTERVAL']
    GENERAL_RANGE = configuration['GENERAL_RANGE']
    COIN = configuration['COIN']

    try:
        # Title
        pdf.set_font("Arial", 'B', 16)
        pdf.cell(200, 10, txt="KWNSTNATINA CONSISTENCY CHECK CERTIFICATE", ln=True, align='C')
        pdf.set_font("Arial", 'I', 12)
        pdf.cell(200, 10, txt="ON NOOH_STATIC, GREM", ln=True, align='C')
        pdf.ln(10)

        # Parameters
        pdf.set_font("Arial", 'B', 12)
        pdf.cell(200, 10, txt="Test Parameters:", ln=True)
        pdf.set_font("Arial", size=12)
        pdf.multi_cell(0, 10, txt=f"Features Used: {FEATURES_USED}")
        pdf.multi_cell(0, 10, txt=f"Parameter Columns: {PARAMS_COLUMNS}")
        pdf.multi_cell(0, 10, txt=f"Reward Columns: {REWARD_COLUMNS}")
        pdf.multi_cell(0, 10, txt=f"Familiarity Threshold: {FAMILIARITY_THRESHOLD}")
        pdf.multi_cell(0, 10, txt=f"PNL Threshold: {PNL_THRESHOLD}")
        pdf.multi_cell(0, 10, txt=f"Score Weights: {SCORE_WEIGHTS}")
        pdf.multi_cell(0, 10, txt=f"Look Back: {LOOK_BACK}")
        pdf.multi_cell(0, 10, txt=f"Using Extra Trained Model: {USING_EXTRA_TRAINED_MODEL}")
        pdf.multi_cell(0, 10, txt=f"Cumulative Train: {CUMULATIVE_TRAIN}")
        pdf.multi_cell(0, 10, txt=f"Using Rolling Train: {USING_ROLLING_TRAIN}")
        pdf.multi_cell(0, 10, txt=f"Analysis Interval: {ANALYSIS_INTERVAL}")
        pdf.multi_cell(0, 10, txt=f"Update Interval: {UPDATE_INTERVAL}")
        pdf.multi_cell(0, 10, txt=f"General Range: {GENERAL_RANGE}")
        pdf.multi_cell(0, 10, txt=f"Coin: {COIN}")
        pdf.ln(10)

        # Results
        pdf.set_font("Arial", 'B', 12)
        pdf.cell(200, 10, txt="Results:", ln=True)
        pdf.set_font("Arial", size=12)
        for index, row in results_df.iterrows():
            pdf.multi_cell(0, 10, txt=f"Path: {row['path']}")
            pdf.multi_cell(0, 10, txt=f"Net: {row['net']}")
            pdf.multi_cell(0, 10, txt=f"Avg Per Session: {row['avg_per_session']}")
            pdf.multi_cell(0, 10, txt=f"Profit Mode: {row['profit_mode']}")
            pdf.multi_cell(0, 10, txt=f"Max Profit: {row['max_profit']}")
            pdf.multi_cell(0, 10, txt=f"Max Drawdown: {row['max_drawdown']}")
            pdf.multi_cell(0, 10, txt=f"Win Rate: {row['win_rate']}")
            pdf.multi_cell(0, 10, txt=f"Data Mode: {row['data_mode']}")
            pdf.ln(5)

        # Graphs for distinct results
        net_pnl_after_each_Session = results_df[results_df['data_mode'] == 'distinct']['net']
        plt.figure(figsize=(10, 6))
        plt.plot(net_pnl_after_each_Session, label='Net PNL')
        plt.title('Net PNL After Each Session')
        plt.xlabel('Month')
        plt.ylabel('Net PNL')
        plt.legend()
        plt.savefig('net_pnl.png')
        pdf.add_page()
        pdf.image('net_pnl.png', x=10, y=10, w=190)

        # Calculate cumulative results
        cumulative_results = []
        for i in range(len(ranges) - 1):
            test_range = ranges[i + 1]
            cumulative_net = results_df.loc[:i, 'net'].sum()
            cumulative_avg_per_session = results_df.loc[:i, 'avg_per_session'].mean()
            cumulative_max_profit = results_df.loc[:i, 'max_profit'].max()
            cumulative_max_drawdown = results_df.loc[:i, 'max_drawdown'].min()
            cumulative_win_rate = results_df.loc[:i, 'win_rate'].mean()

            path = f"train:[{ranges[0][0]}-->{ranges[i][1]}], test:[{test_range[0]}-->{test_range[1]}]"
            cumulative_results.append({
                'net': cumulative_net,
                'avg_per_session': cumulative_avg_per_session,
                'profit_mode': 'cumulative',
                'max_profit': cumulative_max_profit,
                'max_drawdown': cumulative_max_drawdown,
                'win_rate': cumulative_win_rate,
                'path': path,
                'data_mode': 'cumulative',
            })

        cumulative_df = pd.DataFrame(cumulative_results)

        # Graphs for cumulative results
        plt.figure(figsize=(10, 6))
        plt.plot(cumulative_df['net'], label='Cumulative PNL')
        plt.title('Cumulative PNL After Each Month')
        plt.xlabel('Month')
        plt.ylabel('Cumulative PNL')
        plt.legend()
        plt.savefig('cumulative_pnl.png')
        pdf.add_page()
        pdf.image('cumulative_pnl.png', x=10, y=10, w=190)

        plt.figure(figsize=(10, 6))
        plt.plot(cumulative_df['net'].cumsum(), label='Compounding PNL')
        plt.title('Compounding PNL After Each Month')
        plt.xlabel('Month')
        plt.ylabel('Compounding PNL')
        plt.legend()
        plt.savefig('compounding_pnl.png')
        pdf.add_page()
        pdf.image('compounding_pnl.png', x=10, y=10, w=190)

    except Exception as e:
        pdf.add_page()
        pdf.set_font("Arial", 'B', 12)
        pdf.cell(200, 10, txt="Error:", ln=True)
        pdf.set_font("Arial", size=12)
        pdf.multi_cell(0, 10, txt=f"An error occurred while generating the cumulative results: {str(e)}")
        pdf.multi_cell(0, 10, txt="Cumulative results are not included in this report.")
        pdf.ln(10)

    finally:
        pdf.output(f"{name}.pdf")

        # Delete the PNG images
        for image in ['net_pnl.png', 'cumulative_pnl.png', 'compounding_pnl.png']:
            if os.path.exists(image):
                os.remove(image)

def main(configuration, name=None, debug_statements=False):
    FEATURES_USED = configuration['FEATURES_USED']
    FAMILIARITY_THRESHOLD = configuration['FAMILIARITY_THRESHOLD']
    PNL_THRESHOLD = configuration['PNL_THRESHOLD']
    SCORE_WEIGHTS = configuration['SCORE_WEIGHTS']
    LOOK_BACK = configuration['LOOK_BACK']
    USING_EXTRA_TRAINED_MODEL = configuration['USING_EXTRA_TRAINED_MODEL']
    USING_ROLLING_TRAIN = configuration['USING_ROLLING_TRAIN']
    ROLLING_TRAIN_DEBUG = configuration['ROLLING_TRAIN_DEBUG']
    CUMULATIVE_TRAIN = configuration['CUMULATIVE_TRAIN']
    ANALYSIS_INTERVAL = configuration['ANALYSIS_INTERVAL']
    UPDATE_INTERVAL = configuration['UPDATE_INTERVAL']
    GENERAL_RANGE = configuration['GENERAL_RANGE']
    COIN = configuration['COIN']

    if name is None:
        if configuration['name'] is not None:
            name = configuration['name']
        else:
            name = f"too_lazy_to_program_accurate_name_generation_cant_expect_everything_from_kwnstantina_like_i_did_go_select_names_on_your_own"


    if not USING_ROLLING_TRAIN[0]:
        if not USING_EXTRA_TRAINED_MODEL[0]:
            filepath = "Futures_Statistics/Services/KServices/little_test_model.grem"
            model.create(key_columns=FEATURES_USED, parameter_columns=PARAMS_COLUMNS, reward_columns=REWARD_COLUMNS)
            model.save(file_path=filepath)
            model.open(file_path=filepath)
        else:

            filepath = USING_EXTRA_TRAINED_MODEL[1]
            model.open(file_path=filepath)
            if model.get_key_columns() != FEATURES_USED or model.get_parameter_columns() != PARAMS_COLUMNS or model.get_reward_columns() != REWARD_COLUMNS:
                raise ValueError("Model does not match the expected features, parameters, or rewards")

        start_date, end_date = GENERAL_RANGE
        n, mode = UPDATE_INTERVAL
        coin = COIN

        if USING_EXTRA_TRAINED_MODEL[0] and ANALYSIS_INTERVAL[0] == 1 and ANALYSIS_INTERVAL[1] == 'day':
            error_message = (f"Futures_Statistics/Services/KServices/K_nooh_centric_grem_consistency_check.py :: Error:"
                             f"\tUsing a pretrained model with analysis interval of {ANALYSIS_INTERVAL[0]} x {ANALYSIS_INTERVAL[1]} is not recommended"
                             f"\tCurrently due to error in cooking models, models with analysis intervals of 1 day or less are not supported"
                             f"\tTo resolve error, have the developer fix the factory [configure the error and cut dependency on skips_first] or"
                             f"\thave the developer update the current file [where this error originates from] to support skips_first, more about that one extra info."
                             f"\tIf you want to proceed with the current configuration, remove this error message and run the program again, but it will fail you, as i did her..."
                             f"\tResponsible developer for fixing the training and cutting dependency on skips_first (or to update temporarily this file to work around with skips_first): @giorgoul"
                             f"\t\tExtra Info: Upon training models with analysis interval of 1 day, the factory skips the first row of the data (to avoid strange errors), which causes the model to be trained on incomplete data."
                             f"\t\tTo fix this either make factory not use skips_first and fully function, or update the factory, to add models stats organized in the description as a json file, so anyone then can retrieve this info upon opening a model. This will allow opening of a pretraiend model to see the skips_first attribute and adjust. Currently this is possible only with manual checking...")
            raise UserWarning(error_message)

        results_df = pd.DataFrame(columns=['net', 'total_cases', 'avg_per_session', 'profit_mode', 'max_profit', 'max_drawdown', 'win_rate', 'metadata', 'path', 'data_mode'])

        ranges = uiui.split_ranges(start_date, end_date, n, mode)
        total_data = mdfc.get_ohlcv_data(coin, ranges[0][0], ranges[-1][1])

        total_data = pd.DataFrame(total_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        total_data = uiui.reverse_timestamp_conversion(total_data)

        try:
            if USING_EXTRA_TRAINED_MODEL[0]:
                test_range = ranges[0]
                test_data = total_data[(total_data['timestamp'] >= test_range[0]) & (total_data['timestamp'] <= test_range[1])]
                total_net, avg_profit_per_trade, cases_counter, win_rate, profits_list = factory.test(df=test_data, model=model,
                                                                                                      look_back=LOOK_BACK,
                                                                                                      familiarity_threshold=FAMILIARITY_THRESHOLD,
                                                                                                      pnl_threshold=PNL_THRESHOLD,
                                                                                                      score_weights=SCORE_WEIGHTS)
                max_profit = max(profits_list) if len(profits_list) > 0 else 0
                mode_profit = stats.mode(profits_list)[0] if len(profits_list) > 0 else 0
                max_drawdown = min(profits_list) if len(profits_list) > 0 else 0

                path = f"train:[using prev model], test:[{test_range[0]}-->{test_range[1]}]"
                index = len(results_df)
                results_df.loc[index] = {
                    'net': total_net,
                    'total_cases': cases_counter,
                    'avg_per_session': avg_profit_per_trade,
                    'profit_mode': mode_profit,
                    'max_profit': max_profit,
                    'max_drawdown': max_drawdown,
                    'win_rate': win_rate,
                    'path': path,
                    'data_mode': 'distinct',
                }
                results_df.to_csv('results.csv', index=False)

            for i in range(len(ranges) - 1):
                train_range = ranges[i]
                test_range = ranges[i + 1]

                train_data = total_data[(total_data['timestamp'] >= train_range[0]) & (total_data['timestamp'] <= train_range[1])]
                test_data = total_data[(total_data['timestamp'] >= test_range[0]) & (total_data['timestamp'] <= test_range[1])]

                if not CUMULATIVE_TRAIN:
                    model.erase_data()
                

                analysis_n, analysis_mode = ANALYSIS_INTERVAL

                sub_train_ranges = uiui.split_ranges(train_range[0], train_range[1], analysis_n, analysis_mode)
                for sub_training_range in sub_train_ranges:
                    sub_train_data = total_data[(total_data['timestamp'] >= sub_training_range[0]) & (total_data['timestamp'] <= sub_training_range[1])]
                    features = ff.compute_features(df=sub_train_data, key_columns=FEATURES_USED)
                    idx = model.add_features_row(features)

                    df_for_train = sub_train_data.copy()
                    df_for_train['timestamp'] = pd.to_datetime(df_for_train['timestamp'])
                    df_for_train['timestamp'] = df_for_train['timestamp'].astype('int64') // 10 ** 6

                    trained_df = factory.NOOH_CENTRIC_TRAIN_RANGE(df=df_for_train, start=sub_training_range[0], end=sub_training_range[1], do_parallel=False)
                    for _, row in trained_df.iterrows():
                        model.add_params_row(row=row, feature_index=idx)

                total_net, avg_profit_per_trade, cases_counter, win_rate, profits_list = factory.test(df=test_data, model=model, look_back=LOOK_BACK, familiarity_threshold=FAMILIARITY_THRESHOLD, pnl_threshold=PNL_THRESHOLD, score_weights=SCORE_WEIGHTS)
                max_profit = max(profits_list) if len(profits_list) > 0 else 0
                mode_profit = stats.mode(profits_list)[0] if len(profits_list) > 0 else 0
                max_drawdown = min(profits_list) if len(profits_list) > 0 else 0

                path = f"train:[{train_range[0] if not CUMULATIVE_TRAIN else ranges[0][0]}-->{train_range[1]}], test:[{test_range[0]}-->{test_range[1]}]"
                index = len(results_df)
                results_df.loc[index] = {
                    'net': total_net,
                    'avg_per_session': avg_profit_per_trade,
                    'profit_mode': mode_profit,
                    'max_profit': max_profit,
                    'max_drawdown': max_drawdown,
                    'win_rate': win_rate,
                    'path': path,
                    'data_mode': 'distinct',
                }
                results_df.to_csv('results.csv', index=False)

            results_df.to_csv('results.csv', index=False)
            generate_pdf_report(ranges, results_df, configuration=configuration, name=name)

        except Exception as e:
            results_df.to_csv('results.csv', index=False)
            user_input = input("An error occurred. Do you want to generate the PDF with the current results? ( (yes/  no) (equals to ((y/y/y) / n): ")
            if user_input.lower() == 'yes' :
                trimmed_ranges = ranges[:len(results_df) // 2 + 1]
                generate_pdf_report(trimmed_ranges, results_df, configuration=configuration, name=name)
            

    else:

        static_mode_of_model = USING_ROLLING_TRAIN[2]
        static_n_of_model = USING_ROLLING_TRAIN[1]
        static_mode_of_predictive_horizon = USING_ROLLING_TRAIN[4]
        static_n_of_predictive_horizon = USING_ROLLING_TRAIN[3]
        debug_statements = ROLLING_TRAIN_DEBUG
        general_start_date, general_end_date = GENERAL_RANGE
        initial_ranges = uiui.split_ranges(general_start_date, general_end_date, static_n_of_model, static_mode_of_model)
        initial_train_range = initial_ranges[0]

        analysis_n, analysis_mode = ANALYSIS_INTERVAL

        file_path, skipped_first = factory.cook(start_date=initial_train_range[0].replace(' ','T')+'Z', end_date=initial_train_range[1].replace(' ','T')+'Z', n=analysis_n, mode=analysis_mode, coin=COIN, key_columns=FEATURES_USED, parallel_train=False)
        model.open(file_path=file_path)

        new_start_date = initial_train_range[1]
        GENERAL_RANGE = (new_start_date, general_end_date)
        general_start_date, general_end_date = GENERAL_RANGE

        test_ranges = uiui.split_ranges(general_start_date, general_end_date, static_n_of_predictive_horizon, static_mode_of_predictive_horizon)

        results_df = pd.DataFrame(columns=['net', 'avg_per_session', 'profit_mode', 'max_profit', 'max_drawdown', 'win_rate', 'path', 'data_mode'])

        try:
            for test_range in test_ranges:
                test_data = mdfc.get_ohlcv_data(COIN, test_range[0], test_range[1])
                test_data = pd.DataFrame(test_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
                test_data = uiui.reverse_timestamp_conversion(test_data)

                total_net, avg_profit_per_trade, cases_counter, win_rate, profits_list = factory.test(
                    df=test_data, model=model, look_back=LOOK_BACK,
                    familiarity_threshold=FAMILIARITY_THRESHOLD, pnl_threshold=PNL_THRESHOLD, score_weights=SCORE_WEIGHTS
                )

                max_profit = max(profits_list) if len(profits_list) > 0 else 0
                mode_profit = stats.mode(profits_list)[0] if len(profits_list) > 0 else 0
                max_drawdown = min(profits_list) if len(profits_list) > 0 else 0

                path = f"train:[{initial_train_range[0]}-->{initial_train_range[1]}], test:[{test_range[0]}-->{test_range[1]}]"
                index = len(results_df)
                results_df.loc[index] = {
                    'net': total_net,
                    'avg_per_session': avg_profit_per_trade,
                    'profit_mode': mode_profit,
                    'max_profit': max_profit,
                    'max_drawdown': max_drawdown,
                    'win_rate': win_rate,
                    'path': path,
                    'data_mode': 'distinct',
                }
                results_df.to_csv('rolling_results.csv', index=False)

                sub_train_ranges = uiui.split_ranges(test_range[0], test_range[1], analysis_n, analysis_mode)
                new_rows_count = 0
                test_data = uiui.reverse_timestamp_conversion(test_data)
                skipped= False
                for sub_training_range in sub_train_ranges:
                    if skipped_first:
                        if not skipped:
                            skipped = True
                            continue
                    sub_train_data = test_data[(test_data['timestamp'] >= sub_training_range[0]) & (test_data['timestamp'] <= sub_training_range[1])]
                    features = ff.compute_features(df=sub_train_data, key_columns=FEATURES_USED)
                    idx = model.add_features_row(features)
                    new_rows_count += 1

                    df_for_train = sub_train_data.copy()
                    df_for_train['timestamp'] = pd.to_datetime(df_for_train['timestamp'])
                    df_for_train['timestamp'] = df_for_train['timestamp'].astype('int64') // 10 ** 6

                    trained_df = factory.NOOH_CENTRIC_TRAIN_RANGE(df=df_for_train, start=sub_training_range[0], end=sub_training_range[1], do_parallel=False)
                    # params_counter = 0
                    # for _, row in trained_df.iterrows():
                    #     model.add_params_row(row=row, feature_index=idx)
                    #     params_counter += 1
                    rows_added = model.add_train(idx=idx, df=trained_df, use_concat=True)
                    model.save(file_path=file_path)
                    model.open(file_path=file_path)
                model.save(file_path=file_path)

                model.remove_oldest(new_rows_count)
                model.save(file_path=file_path)
                #get all unique ids and print how many params rows exist for each unique id
                unique_ids = model.features_df['unique_id']
                
            results_df.to_csv('rolling_results.csv', index=False)

            generate_pdf_report(test_ranges, results_df, configuration=configuration, name=name)

        except Exception as e:
            results_df.to_csv('rolling_results.csv', index=False)
            user_input = input("An error occurred. Do you want to generate the PDF with the current results? ( (yes/ no) (equals to ((y/y/y) / n): ")
            if user_input.lower() == 'yes' :
                trimmed_ranges = test_ranges[:len(results_df) // 2 + 1]
                generate_pdf_report(trimmed_ranges, results_df, configuration=configuration, name=name)

"""
default_config_example = {
        'FEATURES_USED': ['close_std', 'price_change_mean', 'sma_50', 'adx'],
        'FAMILIARITY_THRESHOLD': 70,
        'PNL_THRESHOLD': 0,
        'SCORE_WEIGHTS': [0.4, 0.6],
        'LOOK_BACK': 90,
        'USING_EXTRA_TRAINED_MODEL': (False, 'empty_data'),
        'USING_ROLLING_TRAIN': (True, 7, 'month', 2, 'month'),
        'ROLLING_TRAIN_DEBUG': True,
        'CUMULATIVE_TRAIN': False,
        'ANALYSIS_INTERVAL': (1, 'day'),
        'UPDATE_INTERVAL': (3, 'month'),
        'GENERAL_RANGE': ('2023-01-01T00:00:00Z', '2025-01-31T00:00:00Z'),
        'COIN': 'APT/USDT',
        'name': 'combination_default'
    }
intervals = [
        (True, 12, 'month', 1, 'month'),
        (True, 12, 'month', 2, 'month'),
        (True, 12, 'month', 3, 'month'),
        (True, 12, 'month', 4, 'month'),

        (True, 10, 'month', 1, 'month'),
        (True, 10, 'month', 2, 'month'),
        (True, 10, 'month', 3, 'month'),
        (True, 10, 'month', 4, 'month'),

        (True, 7, 'month', 1, 'month'),
        (True, 7, 'month', 2, 'month'),
        (True, 7, 'month', 3, 'month'),
        (True, 7, 'month', 4, 'month'),

        (True, 3, 'month', 1, 'month'),
        (True, 3, 'month', 3, 'week'),
        (True, 3, 'month', 2, 'week'),
        (True, 3, 'month', 1, 'week'),

        (True, 1, 'month', 1, 'week'),
        (True, 1, 'month', 4, 'day'),
        (True, 1, 'month', 2, 'day'),
        (True, 1, 'month', 1, 'day')
    ]

# Create configurations for each interval

configs = []
for i, interval in enumerate(intervals):
    config = default_config_example.copy()
    config['USING_ROLLING_TRAIN'] = interval
    config['name'] = f"combination_{i + 1}"
    configs.append(config)
    script_content = f"""
    \nif __name__ == "__main__":
        configuration = {config}
        main(configuration)
    """
    new_file = code + script_content
    
    os.makedirs(f'tester_general/script_{i+1}', exist_ok=True)

    with open(f'tester_general/script_{i+1}/test_script_{i+1}.py', 'w') as file:
        file.write(new_file)
    print("Script created successfully in the 'tester_general' folder.")