import warnings
from ast import literal_eval
import os
import pandas as pd
import matplotlib.pyplot as plt
from fpdf import FPDF
from tqdm import tqdm
from Futures_Statistics.NN.OurGOOD_CUSTOM_STUFF.GREM_BREAD_AND_CAKE_FACTORIES import FEATURES as ff
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.random import G_R_E_M_editor as Grem
from Futures_Statistics.NN.OurGOOD_CUSTOM_STUFF.NOOH_CENTRAL import NESTO_COOKS_CUSTOM_MODEL_SPECIAL as narcist_nesto
from Futures_Statistics.Wrappers import  printc, show_framework_status
show_framework_status()

#TODO: GENERALIZE DEBUG TO WORK FOR ALL MODES, NOT JUST ROLLING TRAIN
'''PROGRAM DECLARATIONS--DON'T TOUCH NESTO'''
model = Grem.GremEditor()
printc(f"Starting")
warnings.filterwarnings("ignore", message="invalid value encountered in subtract")
pd.set_option('display.max_columns', None)
PARAMS_COLUMNS = ['horizon']
REWARD_COLUMNS = ['pnl_change']


def generate_pdf_report(ranges, results_df, configuration, name='consistency_check_report_nesto_Trador'):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)

    AT_LEAST_PROFIT_THRESHOLD = configuration['AT_LEAST_PROFIT_THRESHOLD']
    CHANGING_THRESHOLD = configuration['CHANGING_THRESHOLD']
    CLOSE_CONDITION = configuration['CLOSE_CONDITION']
    FEATURES_USED = configuration['FEATURES_USED']
    DEPTH = configuration['DEPTH']
    LOOK_BACK = configuration['LOOK_BACK']
    USING_EXTRA_TRAINED_MODEL = configuration['USING_EXTRA_TRAINED_MODEL']
    USING_ROLLING_TRAIN = configuration['USING_ROLLING_TRAIN']
    ROLLING_TRAIN_DEBUG = configuration['ROLLING_TRAIN_DEBUG']
    CUMULATIVE_TRAIN = configuration['CUMULATIVE_TRAIN']
    ANALYSIS_INTERVAL = configuration['ANALYSIS_INTERVAL']
    UPDATE_INTERVAL = configuration['UPDATE_INTERVAL']
    GENERAL_RANGE = configuration['GENERAL_RANGE']
    COIN = configuration['COIN']


    # Title
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(200, 10, txt="KWNSTNATINA CONSISTENCY CHECK CERTIFICATE", ln=True, align='C')
    pdf.set_font("Arial", 'I', 12)
    pdf.cell(200, 10, txt="ON NESTOR TRADING ON ECSTASY, GREM", ln=True, align='C')
    pdf.ln(10)

    # Parameters
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(200, 10, txt="Test Parameters:", ln=True)
    pdf.set_font("Arial", size=12)
    pdf.multi_cell(0, 10, txt=f"Features Used: {FEATURES_USED}")
    pdf.multi_cell(0, 10, txt=f"Parameter Columns: {PARAMS_COLUMNS}")
    pdf.multi_cell(0, 10, txt=f"Reward Columns: {REWARD_COLUMNS}")
    pdf.multi_cell(0, 10, txt=f"At Least Profit Threshold: {AT_LEAST_PROFIT_THRESHOLD}")
    pdf.multi_cell(0, 10, txt=f"Changing Threshold: {CHANGING_THRESHOLD}")
    pdf.multi_cell(0, 10, txt=f"Close Condition: {CLOSE_CONDITION}")
    pdf.multi_cell(0, 10, txt=f"Depth: {DEPTH}")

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




    pdf.output(f"{name}.pdf")
    printc(f"{name}.pdf saved at {os.path.abspath(f'{name}.pdf')}")

    # Delete the PNG images
    for image in ['net_pnl.png', 'cumulative_pnl.png', 'compounding_pnl.png']:
        if os.path.exists(image):
            os.remove(image)

def main(configuration, name=None, debug_statements=False, do_pdf=True):

    #test_stuff
    AT_LEAST_PROFIT_THRESHOLD = configuration['AT_LEAST_PROFIT_THRESHOLD']
    CHANGING_THRESHOLD = configuration['CHANGING_THRESHOLD']
    CLOSE_CONDITION = configuration['CLOSE_CONDITION']
    FEATURES_USED = configuration['FEATURES_USED']
    DEPTH = configuration['DEPTH']
    LOOK_BACK = configuration['LOOK_BACK']
    STOP_LOSS = configuration['STOP-LOSS']
    
    #train_stuff
    MODEL_ATTRIBUTE = configuration['MODEL_ATTRIBUTE']
    NORMALIZED_FEATURES = configuration['NORMALIZED_FEATURES']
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

    if debug_statements: printc("Configuration Selected (if different than what you expected, please check the code, and if that doesn't work go ask developer):", color='green')
    if debug_statements: printc(f"\tFeatures Used: {FEATURES_USED}", color='green')
    if debug_statements: printc(f"\tAnalysis Interval: {ANALYSIS_INTERVAL}", color='green')
    if debug_statements: printc(f"\tGeneral Range: {GENERAL_RANGE}", color='green')

    if not USING_ROLLING_TRAIN[0]:

        if debug_statements: printc(f"\tNOT USING ROLLING TRAINING", color='green')
        if debug_statements: printc(f"\tUPDATE INTERVAL: {UPDATE_INTERVAL}", color='green')
        if not USING_EXTRA_TRAINED_MODEL[0]:
            if debug_statements: printc(f"\tNOT USING EXTRA TRAINED MODEL", color='green')
            if debug_statements: printc(f"\tCREATING NEW ONE BASED ON CONFIGURATION", color='green')

            name_grem=f'lil_Grem_Test_dont_pay_Attention.grem'
            file_path = f'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/OurGOOD_CUSTOM_STUFF/{name_grem}.grem'
            model = Grem.GremEditor()
            parameter_columns = ['horizon']
            reward_columns = ['pnl_change']
            model.create(key_columns=FEATURES_USED, parameter_columns=parameter_columns, reward_columns=reward_columns)
            description = 'not filled mi amigos'
            model.set_description(description)
            model.save(file_path=file_path)
            model.open(file_path=file_path)

        else:
            if debug_statements: printc(f"\tUSING PRE-TRAINED MODEL: {USING_EXTRA_TRAINED_MODEL[1]}")
            filepath = USING_EXTRA_TRAINED_MODEL[1]
            model = Grem.GremEditor()
            model.open(file_path=filepath)
            if model.get_key_columns() != FEATURES_USED or model.get_parameter_columns() != PARAMS_COLUMNS or model.get_reward_columns() != REWARD_COLUMNS:
                raise ValueError("Model does not match the expected features, parameters, or rewards")

        start_date, end_date = GENERAL_RANGE
        n, mode = UPDATE_INTERVAL
        coin = COIN

        # if USING_EXTRA_TRAINED_MODEL[0] and ANALYSIS_INTERVAL[0] == 1 and ANALYSIS_INTERVAL[1] == 'day':
        #     error_message = (f"Futures_Statistics/Services/KServices/K_nooh_centric_grem_consistency_check.py :: Error:"
        #                      f"\tUsing a pretrained model with analysis interval of {ANALYSIS_INTERVAL[0]} x {ANALYSIS_INTERVAL[1]} is not recommended"
        #                      f"\tCurrently due to error in cooking models, models with analysis intervals of 1 day or less are not supported"
        #                      f"\tTo resolve error, have the developer fix the factory [configure the error and cut dependency on skips_first] or"
        #                      f"\thave the developer update the current file [where this error originates from] to support skips_first, more about that one extra info."
        #                      f"\tIf you want to proceed with the current configuration, remove this error message and run the program again, but it will fail you, as i did her..."
        #                      f"\tResponsible developer for fixing the training and cutting dependency on skips_first (or to update temporarily this file to work around with skips_first): @giorgoul"
        #                      f"\t\tExtra Info: Upon training models with analysis interval of 1 day, the factory skips the first row of the data (to avoid strange errors), which causes the model to be trained on incomplete data."
        #                      f"\t\tTo fix this either make factory not use skips_first and fully function, or update the factory, to add models stats organized in the description as a json file, so anyone then can retrieve this info upon opening a model. This will allow opening of a pretraiend model to see the skips_first attribute and adjust. Currently this is possible only with manual checking...")
        #     raise UserWarning(error_message)

        if debug_statements: printc(f"Fetching total data for {coin} from {start_date} to {end_date}", color='green')
        results_df = pd.DataFrame(columns=['net', 'total_cases', 'avg_per_session', 'profit_mode', 'max_profit', 'max_drawdown', 'win_rate', 'metadata', 'path', 'data_mode'])
        total_data = mdfc.get_ohlcv_data(coin, start_date, end_date, get_from_foldr=True)

        total_data = pd.DataFrame(total_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        total_data = uiui.reverse_timestamp_conversion(total_data)
        start_date,_ = uiui.check_and_update_start_date(total_data, start_date)
        ranges = uiui.split_ranges(start_date, end_date, n, mode)
        if debug_statements: printc(f"Double-checking:Fetching total data for {coin} from {ranges[0][0]} to {ranges[-1][1]}", color='green')

        try:
            if USING_EXTRA_TRAINED_MODEL[0]:
                test_range = ranges[0]
                test_data = total_data[(total_data['timestamp'] >= test_range[0]) & (total_data['timestamp'] <= test_range[1])]
                if debug_statements: printc(f"Testing model on {test_range[0]} --> {test_range[1]} (first interval also tested since this uses a pretrained model", color='green')
                response = narcist_nesto.test_stoploss_support(test_df=test_data, model=model, look_back=LOOK_BACK, cloz=CLOSE_CONDITION, at_least_profit_threshold=AT_LEAST_PROFIT_THRESHOLD, changing_threshold=CHANGING_THRESHOLD, depth=DEPTH, normalized=NORMALIZED_FEATURES, stoploss=STOP_LOSS, debug_mode=False)

                path = f"train:[using prev model], test:[{test_range[0]}-->{test_range[1]}]"
                index = len(results_df)
                results_df.loc[index] = {
                    'net': response['net'],
                    'total_cases': response['cases_counter'],
                    'avg_per_session': response['avg_profit'],
                    'profit_mode': response['most_frequent_profit'],
                    'max_profit': response['max_profit'],
                    'max_drawdown': response['max_drawdown'],
                    'win_rate': response['win_rate'],
                    'path': path,
                    'data_mode': 'distinct',
                }
                results_df.to_csv(f'results_name_{name}.csv', index=False)

            for i in range(len(ranges) - 1):
                train_range = ranges[i]
                test_range = ranges[i + 1]
                # train_data = total_data[(total_data['timestamp'] >= train_range[0]) & (total_data['timestamp'] <= train_range[1])]
                # test_data = total_data[(total_data['timestamp'] >= test_range[0]) & (total_data['timestamp'] <= test_range[1])]

                if not CUMULATIVE_TRAIN:
                    model.erase_data()
                    if debug_statements: printc(f"Starting TRAIN on {train_range[0]} --> {train_range[1]}", color='green')
                else:
                    if debug_statements: printc(f"Continuing TRAIN on {train_range[0]} --> {train_range[1]}", color='green')

                analysis_n, analysis_mode = ANALYSIS_INTERVAL

                # sub_train_ranges = uiui.split_ranges(train_range[0], train_range[1], analysis_n, analysis_mode)
                # for sub_training_range in sub_train_ranges:
                    # sub_train_data = total_data[(total_data['timestamp'] >= sub_training_range[0]) & (total_data['timestamp'] <= sub_training_range[1])]
                rows_added = narcist_nesto.nesto_append_train(model=model, start_date=train_range[0], end_date=train_range[1], analysis_n=analysis_n, analysis_mode=analysis_mode, coin=COIN, key_columns=FEATURES_USED,debug_mode=debug_statements, model_attribute=MODEL_ATTRIBUTE)

                if debug_statements: printc(f"Testing model on {test_range[0]} --> {test_range[1]}", color='green')
                test_data = total_data[(total_data['timestamp'] >= test_range[0]) & (total_data['timestamp'] <= test_range[1])]
                response = narcist_nesto.test_stoploss_support(test_df=test_data, model=model, look_back=LOOK_BACK, cloz=CLOSE_CONDITION, at_least_profit_threshold=AT_LEAST_PROFIT_THRESHOLD, changing_threshold=CHANGING_THRESHOLD, depth=DEPTH, normalized=NORMALIZED_FEATURES, stoploss=STOP_LOSS,debug_mode=False)
                path = f"train:[{train_range[0] if not CUMULATIVE_TRAIN else ranges[0][0]}-->{train_range[1]}], test:[{test_range[0]}-->{test_range[1]}]"
                index = len(results_df)
                results_df.loc[index] = {
                    'net': response['net'],
                    'total_cases': response['cases_counter'],
                    'avg_per_session': response['avg_profit'],
                    'profit_mode': response['most_frequent_profit'],
                    'max_profit': response['max_profit'],
                    'max_drawdown': response['max_drawdown'],
                    'win_rate': response['win_rate'],
                    'path': path,
                    'data_mode': 'distinct'

                }
                results_df.to_csv(f'results_name_{name}.csv', index=False)

            results_df.to_csv(f'results_name_{name}.csv', index=False)
            if debug_statements: printc("Results saved to results.csv (cumulative/compounding results not included, if pdf production fails, figure them out on your own (greedy user))")
            generate_pdf_report(ranges, results_df, configuration=configuration, name=name)

        except Exception as e:
            if debug_statements: printc(f"Error occurred: {e}", color='red')
            results_df.to_csv(f'results_name_{name}.csv', index=False)
            if debug_statements: printc("Results saved to results.csv")
            user_input = input("An error occurred. Do you want to generate the PDF with the current results? ( (yes/ no) (equals to ((y/y/y) / n): ")
            if user_input.lower() == 'yes' :
                trimmed_ranges = ranges[:len(results_df) // 2 + 1]
                generate_pdf_report(trimmed_ranges, results_df, configuration=configuration, name=name)
            else:
                if debug_statements: printc("Program ended without generating PDF.")

    else:
        if debug_statements: printc(f"\tUSING ROLLING TRAINING (OMG WHO WAS THE GOD DEVELOPER WHO FIGURED OUT HOW TO PROGRAM IT I WONDER, OMG KWNSTANTINA SAVES US ALL AGAIN)", color='green')

        static_mode_of_model = USING_ROLLING_TRAIN[2]
        static_n_of_model = USING_ROLLING_TRAIN[1]
        static_mode_of_predictive_horizon = USING_ROLLING_TRAIN[4]
        static_n_of_predictive_horizon = USING_ROLLING_TRAIN[3]
        debug_statements = ROLLING_TRAIN_DEBUG
        if debug_statements: printc(f"\tModel used for prediction data: always latest (before current test) {static_n_of_model} x {static_mode_of_model}", color='green')
        if debug_statements: printc(f"\tPredictive horizon: {static_n_of_predictive_horizon} x {static_mode_of_predictive_horizon}", color='green')
        if debug_statements: printc(f"\tDebug statements: {debug_statements}", color='green')
        general_start_date, general_end_date = GENERAL_RANGE

        initial_ranges = uiui.split_ranges(general_start_date, general_end_date, static_n_of_model, static_mode_of_model)
        initial_train_range = initial_ranges[0]
        if debug_statements: printc(f"Initial rolling training range: {initial_train_range[0]} --> {initial_train_range[1]}", color='green')
        analysis_n, analysis_mode = ANALYSIS_INTERVAL

        file_path = narcist_nesto.nesto_cooks(start_date=initial_train_range[0].replace(' ','T')+'Z', end_date=initial_train_range[1].replace(' ','T')+'Z', analysis_n=analysis_n, analysis_mode=analysis_mode, coin=COIN, key_columns=FEATURES_USED,normalized_features=NORMALIZED_FEATURES, model_attribute=MODEL_ATTRIBUTE, debug_mode=debug_statements)
        model = Grem.GremEditor()
        model.open(file_path=file_path)

        new_start_date = initial_train_range[1]
        GENERAL_RANGE = (new_start_date, general_end_date)
        general_start_date, general_end_date = GENERAL_RANGE
        total_test_data = mdfc.get_ohlcv_data(COIN, general_start_date, general_end_date,get_from_foldr=True)
        total_test_df = pd.DataFrame(total_test_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        total_test_df = uiui.reverse_timestamp_conversion(total_test_df)
        general_start_date,_ = uiui.check_and_update_start_date(total_test_df, general_start_date)
        print(f'calling split ranges with {general_start_date} and {general_end_date}')
        test_ranges = uiui.split_ranges(general_start_date, general_end_date, static_n_of_predictive_horizon, static_mode_of_predictive_horizon)
        results_df = pd.DataFrame(columns=['net', 'avg_per_session', 'profit_mode', 'max_profit', 'max_drawdown', 'win_rate', 'path', 'data_mode'])

        # try:
        for test_range in test_ranges:
            if debug_statements: printc(f"\nTesting on: {test_range[0]} --> {test_range[1]}", color='green')
            # test_data = mdfc.get_ohlcv_data(COIN, test_range[0], test_range[1])
            # test_data = pd.DataFrame(test_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            test_data = total_test_df[(total_test_df['timestamp'] >= test_range[0]) & (total_test_df['timestamp'] <= test_range[1])]
            if debug_statements: printc(f"Df length of data sending for testing is {len(test_data)}", color='yellow')

            response = narcist_nesto.test_stoploss_support(test_df=test_data, model=model, look_back=LOOK_BACK, cloz=CLOSE_CONDITION, at_least_profit_threshold=AT_LEAST_PROFIT_THRESHOLD, changing_threshold=CHANGING_THRESHOLD, depth=DEPTH, normalized=NORMALIZED_FEATURES, stoploss=STOP_LOSS,debug_mode=False)
            path = f"train:[{initial_train_range[0]}-->{initial_train_range[1]}], test:[{test_range[0]}-->{test_range[1]}]"
            index = len(results_df)
            results_df.loc[index] = {
                'net': response['net'],
                'avg_per_session': response['avg_profit'],
                'profit_mode': response['most_frequent_profit'],
                'max_profit': response['max_profit'],
                'max_drawdown': response['max_drawdown'],
                'win_rate': response['win_rate'],
                'path': path,
                'data_mode': 'distinct',
            }
            results_df.to_csv(f'rolling_results_name_{name}.csv', index=False)
            if debug_statements: printc(f'Train completed successfully for {test_range[0]} --> {test_range[1]}', color='green')
            if test_range[1] != general_end_date and test_range[1].replace(' ','T')+'Z' != general_end_date:
                sub_train_ranges = uiui.split_ranges(test_range[0], test_range[1], analysis_n, analysis_mode)
                rows_added = 0
                # test_data = uiui.reverse_timestamp_conversion(test_data)
                if debug_statements: printc(f"[DEBUG STATEMENTS FOR ROLLING TRAINING] MODEL'S MEMORY SIZE: {len(model.features_df)} BEFORE APPEND", color='yellow')
                missed_trains = 0
                for sub_training_range in sub_train_ranges:
                    if debug_statements: printc(f"Calling sub sub train for {sub_training_range[0]} --> {sub_training_range[1]}", color='green')
                    sub_train_data = test_data[(test_data['timestamp'] >= sub_training_range[0]) & (test_data['timestamp'] <= sub_training_range[1])]
                    # try:
                    rows_added+= narcist_nesto.nesto_append_train(model=model, start_date=sub_training_range[0], end_date=sub_training_range[1], analysis_n=analysis_n, analysis_mode=analysis_mode, coin=COIN, key_columns=FEATURES_USED, debug_mode=debug_statements, model_attribute=MODEL_ATTRIBUTE)
                    # except Exception as e:
                    #     if debug_statements: printc(f"Error occurred during sub sub train: {e}", color='red')
                    #     missed_trains+=1
                    #     continue
                model.save(file_path=file_path)
                if missed_trains>0:
                    if debug_statements: printc(f"Range {test_range[0]} --> {test_range[1]} had {missed_trains} missed trains", color='red')
                if debug_statements: printc(f"Rows added: {rows_added}", color='green')
                if debug_statements: printc(f"Removing oldest {rows_added} rows", color='green')
                model.remove_oldest(n=rows_added)
                if debug_statements: printc(f"Models memory size after deletion: {len(model.features_df)}", color='green')

        if do_pdf: generate_pdf_report(test_ranges, results_df, configuration=configuration, name=name)
        return results_df


def process_configurations(csv_path):
    """
    Reads a CSV file of configurations and processes each row to call the main function.

    :param csv_path: Path to the CSV file containing configurations.
    :return: DataFrame with overall average profit of all sessions for each configuration.
    """
    best_score = 0
    configurations_df = pd.read_csv(csv_path)
    configurations_df = configurations_df[(configurations_df['avg_profit']> 0.25) & (configurations_df['win_rate'] > 65) & (configurations_df['cases_counter'] > 15)]
    results_list = []
    pbar = tqdm(total=len(configurations_df), desc='Running combinations')
    for index, row in configurations_df.iterrows():
        features_used = literal_eval(row['features_used'])
        if isinstance(features_used, tuple):
            features_used = list(features_used)
        configuration = {

            'FEATURES_USED': features_used,#literal_eval(row['features_used']),
            'AT_LEAST_PROFIT_THRESHOLD': row['at_least_profit_threshold'],
            'CHANGING_THRESHOLD': row['changing_threshold'],
            'CLOSE_CONDITION': row['close_condition'],
            'DEPTH': row['depth'],
            'LOOK_BACK': int(row['look_back']),
            'STOP-LOSS': row['stoploss'],

            'MODEL_ATTRIBUTE': 'predictive',
            'NORMALIZED_FEATURES': True,
            'USING_EXTRA_TRAINED_MODEL': (False, 'empty_data'),
            'USING_ROLLING_TRAIN': (False, 10, 'month', 2, 'month'),
            'ROLLING_TRAIN_DEBUG': True,
            'CUMULATIVE_TRAIN': True,
            'ANALYSIS_INTERVAL': (1, 'day'),
            'UPDATE_INTERVAL': (1, 'month'),
            'GENERAL_RANGE': ('2023-01-01T00:00:00Z', '2025-01-31T00:00:00Z'),
            'COIN': 'APT/USDT',
            'name': f'config_{index}'
        }
        print(configuration['FEATURES_USED'])

        # Call the main function with the configuration
        results_df = main(configuration, do_pdf=False, debug_statements=False)
        print(f"results df for configuration : \n{configuration}\nis:\n{results_df}")


        # Calculate the overall average profit
        avg_profit = sum(x for x in results_df['avg_per_session'].values().tolist()) / len(results_df) if results_df is not None else 0
        net = sum(x for x in results_df['net'].values().tolist()) if results_df is not None else 0

        score = avg_profit * 0.5 + net * 0.5



        # Append the result to the list
        results_list.append({
            'configuration_index': index,
            'score': score,
            'avg_profit': avg_profit,
            'net': net,
            'FEATURES_USED': row['features_used'].split(','),
            'AT_LEAST_PROFIT_THRESHOLD': row['at_least_profit_threshold'],
            'CHANGING_THRESHOLD': row['changing_threshold'],
            'CLOSE_CONDITION': row['close_condition'],
            'DEPTH': row['depth'],
            'LOOK_BACK': row['look_back'],
            'STOP-LOSS': row['stoploss'],
        })

        if score > best_score:
            best_score = score
            print(f"new best score found: {best_score} with results: {results_list[-1]}")
        pbar.update(1)
    # Create a DataFrame from the results list
    results_summary_df = pd.DataFrame(results_list)
    results_summary_df.to_csv('important1.csv', index=True)
    print(results_summary_df)
    return results_summary_df

if __name__ == "__main__":
    process_configurations(csv_path="C:/Users/james/Downloads/output_nesto_cooks_teil_8_apt_predictive.csv")
    exit()
    default_config_example = {
        #model test config
        # 'FEATURES_USED': ['close_mean', 'price_change_mean', 'price_change_std', 'macd', 'atr'],
        'FEATURES_USED': ff.get_available_features(),
        'AT_LEAST_PROFIT_THRESHOLD': 0.5,
        'CHANGING_THRESHOLD': 0.125,
        'CLOSE_CONDITION': 'on_eventual',
        'DEPTH':3,
        'LOOK_BACK': 360,
        'STOP-LOSS': 3,
        #model config
        'MODEL_ATTRIBUTE': 'predictive',
        'NORMALIZED_FEATURES': True,
        'USING_EXTRA_TRAINED_MODEL': (False, 'empty_data'),
        'USING_ROLLING_TRAIN': (False, 10, 'month', 2, 'month'),
        'ROLLING_TRAIN_DEBUG': True,
        'CUMULATIVE_TRAIN': True,
        'ANALYSIS_INTERVAL': (1, 'day'),
        'UPDATE_INTERVAL': (1, 'week'),
        'GENERAL_RANGE': ('2023-01-01T00:00:00Z', '2025-01-31T00:00:00Z'),
        'COIN': 'APT/USDT',
        'name': 'netor_trad_combination_default_lalalalala'
    }
    main(default_config_example)
    exit("test end")
    #
    #
    # if debug_statements: printc(f"Pdf most likely produced. In this case you (the user) are responsible to store it somewhere safe and have a clue about its contents (nams dont help). Don't delete them they take time to produce!")
    # Define different intervals for testing
