import warnings
import os
import ccxt
import pandas as pd
import matplotlib.pyplot as plt
from scipy.stats import stats
from fpdf import FPDF
import logging
from Futures_Statistics import Wrappers as wrp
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
logger = wrp.get_logger(location=location, colours=colors)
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
        logging.info(f"{name}.pdf saved at {os.path.abspath(f'{name}.pdf')}")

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

    logging.info("Configuration Selected (if different than what you expected, please check the code, and if that doesn't work go ask developer):")
    logging.info(f"\tFeatures Used: {FEATURES_USED}")
    logging.info(f"\tAnalysis Interval: {ANALYSIS_INTERVAL}")
    logging.info(f"\tGeneral Range: {GENERAL_RANGE}")

    if not USING_ROLLING_TRAIN[0]:
        logging.info(f"\tNOT USING ROLLING TRAINING")
        logging.info(f"\tUPDATE INTERVAL: {UPDATE_INTERVAL}")
        if not USING_EXTRA_TRAINED_MODEL[0]:
            logging.info(f"\tNOT USING EXTRA TRAINED MODEL")
            filepath = "Futures_Statistics/Services/KServices/little_test_model.grem"
            model.create(key_columns=FEATURES_USED, parameter_columns=PARAMS_COLUMNS, reward_columns=REWARD_COLUMNS)
            model.save(file_path=filepath)
            model.open(file_path=filepath)
        else:
            logging.info(f"\tUSING PRE-TRAINED MODEL: {USING_EXTRA_TRAINED_MODEL[1]}")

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
        logging.info(f"Fetching total data for {coin} from {ranges[0][0]} to {ranges[-1][1]}")
        total_data = mdfc.get_ohlcv_data(coin, ranges[0][0], ranges[-1][1])

        total_data = pd.DataFrame(total_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        total_data = uiui.reverse_timestamp_conversion(total_data)

        try:
            if USING_EXTRA_TRAINED_MODEL[0]:
                test_range = ranges[0]
                test_data = total_data[(total_data['timestamp'] >= test_range[0]) & (total_data['timestamp'] <= test_range[1])]
                logging.info(f"Testing model on {test_range[0]} --> {test_range[1]} (first interval also tested since this uses a pretrained model")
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
                results_df.to_csv(f'results_{name}.csv', index=False)

            for i in range(len(ranges) - 1):
                train_range = ranges[i]
                test_range = ranges[i + 1]

                train_data = total_data[(total_data['timestamp'] >= train_range[0]) & (total_data['timestamp'] <= train_range[1])]
                test_data = total_data[(total_data['timestamp'] >= test_range[0]) & (total_data['timestamp'] <= test_range[1])]

                if not CUMULATIVE_TRAIN:
                    model.erase_data()
                    logging.info(f"Starting TRAIN on {train_range[0]} --> {train_range[1]}")
                else:
                    logging.info(f"Continuing TRAIN on {train_range[0]} --> {train_range[1]}")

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

                logging.info(f"Testing model on {test_range[0]} --> {test_range[1]}")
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
                results_df.to_csv(f'results_{name}.csv', index=False)

            results_df.to_csv(f'results_{name}.csv', index=False)
            logging.info("Results saved to results.csv (cumulative/compounding results not included, if pdf production fails, figure them out on your own (greedy user))")
            generate_pdf_report(ranges, results_df, configuration=configuration, name=name)

        except Exception as e:
            logging.info(f"Error occurred: {e}")
            results_df.to_csv(f'results_{name}.csv', index=False)
            logging.info("Results saved to results.csv")
            user_input = input("An error occurred. Do you want to generate the PDF with the current results? ( (yes/ no) (equals to ((y/y/y) / n): ")
            if user_input.lower() == 'yes' :
                trimmed_ranges = ranges[:len(results_df) // 2 + 1]
                generate_pdf_report(trimmed_ranges, results_df, configuration=configuration, name=name)
            else:
                logging.info("Program ended without generating PDF.")

    else:
        logging.info(f"\tUSING ROLLING TRAINING (OMG WHO WAS THE GOD DEVELOPER WHO FIGURED OUT HOW TO PROGRAM IT I WONDER, OMG KWNSTANTINA SAVES US ALL AGAIN)")

        static_mode_of_model = USING_ROLLING_TRAIN[2]
        static_n_of_model = USING_ROLLING_TRAIN[1]
        static_mode_of_predictive_horizon = USING_ROLLING_TRAIN[4]
        static_n_of_predictive_horizon = USING_ROLLING_TRAIN[3]
        debug_statements = ROLLING_TRAIN_DEBUG
        logging.info(f"\tModel used for prediction data: always latest (before current test) {static_n_of_model} x {static_mode_of_model}")
        logging.info(f"\tPredictive horizon: {static_n_of_predictive_horizon} x {static_mode_of_predictive_horizon}")
        logging.info(f"\tDebug statements: {debug_statements}")
        general_start_date, general_end_date = GENERAL_RANGE
        initial_ranges = uiui.split_ranges(general_start_date, general_end_date, static_n_of_model, static_mode_of_model)
        initial_train_range = initial_ranges[0]

        logging.info(f"Initial rolling training range: {initial_train_range[0]} --> {initial_train_range[1]}")
        analysis_n, analysis_mode = ANALYSIS_INTERVAL

        file_path = factory.cook(start_date=initial_train_range[0].replace(' ','T')+'Z', end_date=initial_train_range[1].replace(' ','T')+'Z', n=analysis_n, mode=analysis_mode, coin=COIN, key_columns=FEATURES_USED, parallel_train=False)
        model.open(file_path=file_path)

        new_start_date = initial_train_range[1]
        GENERAL_RANGE = (new_start_date, general_end_date)
        general_start_date, general_end_date = GENERAL_RANGE

        test_ranges = uiui.split_ranges(general_start_date, general_end_date, static_n_of_predictive_horizon, static_mode_of_predictive_horizon)

        results_df = pd.DataFrame(columns=['net', 'avg_per_session', 'profit_mode', 'max_profit', 'max_drawdown', 'win_rate', 'path', 'data_mode'])

        try:
            for test_range in test_ranges:
                logging.info(f"\nTesting on: {test_range[0]} --> {test_range[1]}")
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
                results_df.to_csv(f'rolling_results_{name}.csv', index=False)

                sub_train_ranges = uiui.split_ranges(test_range[0], test_range[1], analysis_n, analysis_mode)
                new_rows_count = 0
                test_data = uiui.reverse_timestamp_conversion(test_data)
                if debug_statements: logging.debug(f"[DEBUG STATEMENTS FOR ROLLING TRAINING] MODEL'S MEMORY SIZE: {len(model.features_df)} BEFORE APPEND")
                skipped= False
                for sub_training_range in sub_train_ranges:
                    sub_train_data = test_data[(test_data['timestamp'] >= sub_training_range[0]) & (test_data['timestamp'] <= sub_training_range[1])]
                    features = ff.compute_features(df=sub_train_data, key_columns=FEATURES_USED)
                    idx = model.add_features_row(features)
                    new_rows_count += 1

                    df_for_train = sub_train_data.copy()
                    df_for_train['timestamp'] = pd.to_datetime(df_for_train['timestamp'])
                    df_for_train['timestamp'] = df_for_train['timestamp'].astype('int64') // 10 ** 6

                    trained_df = factory.NOOH_CENTRIC_TRAIN_RANGE(df=df_for_train, start=sub_training_range[0], end=sub_training_range[1], do_parallel=False)
                    if debug_statements: logging.debug(f"[DEBUG STATEMENTS FOR ROLLING TRAINING] Adding {len(trained_df)} new rows to model memory using {idx} as index")
                    # params_counter = 0
                    # for _, row in trained_df.iterrows():
                    #     model.add_params_row(row=row, feature_index=idx)
                    #     params_counter += 1
                    if debug_statements: logging.debug(f"[DEBUG STATEMENTS FOR ROLLING TRAINING] Sending {len(trained_df)} new params rows to model memory with idx {idx}")
                    rows_added = model.add_train(idx=idx, df=trained_df, use_concat=True)
                    model.save(file_path=file_path)
                    model.open(file_path=file_path)
                    if debug_statements: logging.debug(f"[DEBUG STATEMENTS FOR ROLLING TRAINING] Loop to add recorded  {rows_added} new rows to model memory using {idx} as index")
                    if debug_statements: logging.debug(f"[DEBUG STATEMENTS FOR ROLLING TRAINING] Last feature row added was {idx}. Params rows with that index: {len(model.params_df[model.params_df['feature_index'] == idx])}")
                model.save(file_path=file_path)
                if debug_statements: logging.debug(f"[DEBUG STATEMENTS FOR ROLLING TRAINING] Adding {new_rows_count} new rows to model memory, because test range that was just completed has {len(uiui.split_ranges(test_range[0], test_range[1], analysis_n, analysis_mode))} sub-training ranges")

                if debug_statements: logging.debug(f"[DEBUG STATEMENTS FOR ROLLING TRAINING] MODEL'S MEMORY SIZE: {len(model.features_df)} AFTER APPEND")
                if debug_statements: logging.debug(f"[DEBUG STATEMENTS FOR ROLLING TRAINING] Removing oldest {new_rows_count} rows from model memory")
                model.remove_oldest(new_rows_count)
                model.save(file_path=file_path)
                if debug_statements: logging.debug(f"[DEBUG STATEMENTS FOR ROLLING TRAINING] MODEL'S MEMORY SIZE: {len(model.features_df)} AFTER REMOVAL")
                if debug_statements: logging.debug(model.features_df)
                #get all unique ids and print how many params rows exist for each unique id
                unique_ids = model.features_df['unique_id']
                for id in unique_ids:
                    if debug_statements: logging.debug(f"[DEBUG STATEMENTS FOR ROLLING TRAINING] Unique ID: {id}, Params Rows: {len(model.get_params_for_idx(id))}")
                if debug_statements: logging.debug(f"[DEBUG STATEMENTS FOR ROLLING TRAINING] MODEL'S PARAMS MEMORY IS {len(model.params_df)}, WHICH EQUALS TO {len(model.params_df) / len(model.features_df)} PARAMS PER FEATURE ROW")
            results_df.to_csv(f'rolling_results_{name}.csv', index=False)
            logging.info("Results saved to rolling_results.csv")

            generate_pdf_report(test_ranges, results_df, configuration=configuration, name=name)

        except Exception as e:
            logging.info(f"Error occurred: {e}")
            # logging.info(model.params_df)
            results_df.to_csv(f'rolling_results_{name}.csv', index=False)
            logging.info("Results saved to rolling_results.csv")
            user_input = input("An error occurred. Do you want to generate the PDF with the current results? ( (yes/ no) (equals to ((y/y/y) / n): ")
            if user_input.lower() == 'yes' :
                trimmed_ranges = test_ranges[:len(results_df) // 2 + 1]
                generate_pdf_report(trimmed_ranges, results_df, configuration=configuration, name=name)
            else:
                logging.info("Program ended without generating PDF.")

if __name__ == "__main__":
    default_config_example = {
        'FEATURES_USED': ['close_mean'],
        'FAMILIARITY_THRESHOLD': None,
        'PNL_THRESHOLD': 0,
        'SCORE_WEIGHTS': [0.6, 0.4],
        'LOOK_BACK': 360,
        'USING_EXTRA_TRAINED_MODEL': (False, 'empty_data'),
        'USING_ROLLING_TRAIN': (True, 10, 'month', 2, 'month'),
        'ROLLING_TRAIN_DEBUG': True,
        'CUMULATIVE_TRAIN': False,
        'ANALYSIS_INTERVAL': (1, 'day'),
        'UPDATE_INTERVAL': (3, 'month'),
        'GENERAL_RANGE': ('2023-01-01T00:00:00Z', '2025-01-31T00:00:00Z'),
        'COIN': 'APT/USDT',
        'name': 'sos_1'
    }
    main(default_config_example)
    default_config_example = {
        'FEATURES_USED': ['close_mean'],
        'FAMILIARITY_THRESHOLD': None,
        'PNL_THRESHOLD': 0,
        'SCORE_WEIGHTS': [0.6, 0.4],
        'LOOK_BACK': 360,
        'USING_EXTRA_TRAINED_MODEL': (False, 'empty_data'),
        'USING_ROLLING_TRAIN': (False, 10, 'month', 2, 'month'),
        'ROLLING_TRAIN_DEBUG': True,
        'CUMULATIVE_TRAIN': True,
        'ANALYSIS_INTERVAL': (1, 'day'),
        'UPDATE_INTERVAL': (1, 'week'),
        'GENERAL_RANGE': ('2023-01-01T00:00:00Z', '2025-01-31T00:00:00Z'),
        'COIN': 'APT/USDT',
        'name': 'sos_2'
    }
    main(default_config_example)
    exit()
    #
    #
    # logging.warning(f"Pdf most likely produced. In this case you (the user) are responsible to store it somewhere safe and have a clue about its contents (nams dont help). Don't delete them they take time to produce!")
    # Define different intervals for testing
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


    # Parallel(n_jobs=2)(
    #     delayed(main)(config)
    #     for config in configs
    # )
    Parallel(n_jobs=4)(delayed(main)(config) for config in configs)


    # with ProcessPoolExecutor(max_workers=4) as executor:
    #     executor.map(main, configs)


    logging.warning(
        "Pdf most likely produced. In this case you (the user) are responsible to store it somewhere safe and have a clue about its contents (names don't help). Don't delete them they take time to produce!")