import pandas as pd
from Futures_Statistics.random import G_R_E_M_editor as Grem
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import GPT_CLIENT as gpt_client
from Futures_Statistics.Wrappers import show_framework_status, printc
import warnings
show_framework_status()
class NavlomenosNestoBot():
    def __init__(self, features_columns=None, target_columns=None, debug_statements=False, models_to_skip=None):
        self.available_models = ['lstm_attentioned_xgboosted', 'lstm', 'xgboost', 'transformer_gpt', 'grem']

        self.grem_model = None
        self.gpt_model = None
        self.features_columns = self.change_features_columns(features_columns)
        self.target_columns = self.change_target_columns(target_columns)
        self.debug_statements = debug_statements
        self.warning_memory = list()
        self.error_memory = list()
        if self.debug_statements:
            debug_confirmation_string = '''
                        ______________________________________
              ______    |N.Nesto says: 			             |
              |  N |    | I was initiated with debug_state-  |
              | N  |    | set to TRUE. That means I'm gonna  |
            \--------/  | YAP about everything you tell me to|
             [(>--<)]   | do! Some find it informative some  |
              \____/    | nerve wrrecking. Mpouhaha!!!	     |
               |XX|     | *(Secret: Go to ye's X to find     |
               $$$$     | truth about sholmo people (ingame))|
	                    --------------------------------------
            '''
            printc(f'{debug_confirmation_string}', 'purple')
        if models_to_skip is not None:
            for x in models_to_skip:
                if x not in self.available_models:
                    warning_string = f'At: NavlomenosNestoBot.__init__(): {x} is not a valid model. Are you drunk or something? A typo you say? Get lost...Skipping it.'
                    self.warning_memory.append(warning_string)
                    if self.debug_statements:
                        printc(f'{warning_string}', 'red')
                else:
                    if debug_statements:
                        printc(f'At: NavlomenosNestoBot.__init__(): Removing model {x} from the pending train list', 'green')
                    self.available_models.remove(x)
            self.trained_models = [False] * len(self.available_models)

    def help(self):
        help_string = '''
        NavlomenosNestoBot is a bot that can train and predict with various models. 
        You can train models with the train() method and predict with the predict() method. 
        You can also save and load models with the save() and load() methods. 
        The models that are available are:
        - lstm_attentioned_xgboosted
        - lstm
        - xgboost
        - transformer_gpt
        - grem
        '''
        printc(f'{help_string}', 'green')

    def save(self, path):
        pass
    def change_features_columns(self, features_columns) -> bool:
        try:
            if isinstance(features_columns, list) or isinstance(features_columns, tuple):
                #check that all values of the list are strings
                for value in features_columns:
                    if not isinstance(value, str):
                        warning_string = 'At:NavlomenosNestoBot.change_features_columns() all values of the list must be strings'
                        if self.debug_statements: printc(f'{warning_string}', 'red')
                        self.warning_memory.append(warning_string)
                        warnings.warn(warning_string, Warning)
                        return False

                self.features_columns = features_columns
                if self.debug_statements: printc(f'Features columns successfully changed to {self.features_columns}',
                                                 'green')
                return True
            elif isinstance(features_columns, str):
                self.features_columns = [features_columns]
                if self.debug_statements: printc(f'Features columns successfully changed to {self.features_columns}',
                                                 'green')
                return True
            else:
                warning_string = 'At:NavlomenosNestoBot.change_features_columns(): incoming features_columns must be a list or a string'
                if self.debug_statements: printc(f'{warning_string}', 'red')
                warnings.warn(warning_string, Warning)
                self.warning_memory.append(warning_string)
                return False

        except Exception as e:
            error_string = f'At:NavlomenosNestoBot.change_features_columns(): Error:: {e}'
            if self.debug_statements: printc(f'{error_string}', 'red')
            self.error_memory.append(error_string)
            warnings.warn(error_string, Warning)
            return False
    def change_target_columns(self, target_columns) -> bool:
        try:
            if isinstance(target_columns, list) or isinstance(target_columns, tuple):
                # check that all values of the list are strings
                for value in target_columns:
                    if not isinstance(value, str):
                        warning_string = 'At:NavlomenosNestoBot.change_target_columns_columns() all values of the list must be strings'
                        if self.debug_statements: printc(f'{warning_string}', 'red')
                        self.warning_memory.append(warning_string)
                        warnings.warn(warning_string, Warning)
                        return False

                self.features_columns = target_columns
                if self.debug_statements: printc(f'Target columns successfully changed to {self.target_columns}',
                                                 'green')
                return True
            elif isinstance(target_columns, str):
                self.features_columns = [target_columns]
                if self.debug_statements: printc(f'Target columns successfully changed to {self.features_columns}',
                                                 'green')
                return True
            else:
                warning_string = 'At:NavlomenosNestoBot.change_target_columns(): incoming target columns must be a list or a string'
                if self.debug_statements: printc(f'{warning_string}', 'red')
                warnings.warn(warning_string, Warning)
                self.warning_memory.append(warning_string)
                return False

        except Exception as e:
            error_string = f'At:NavlomenosNestoBot.change_target_columns(): Error:: {e}'
            if self.debug_statements: printc(f'{error_string}', 'red')
            self.error_memory.append(error_string)
            warnings.warn(error_string, Warning)
            return False

    def train(self, data)->bool:
        if isinstance(data, pd.DataFrame):
            if self.features_columns and self.target_columns:
                X_Data = data[self.features_columns].values
                y_Data = data[self.target_columns].values
            else:
                error_string = 'Please provide features_columns and target_column'
                if self.debug_statements: printc(f'{error_string}', 'red')
                self.error_memory.append(error_string)
                warnings.warn(error_string, Warning)
                return False
        elif isinstance(data, tuple) or isinstance(data, list):
            if self.debug_statements: printc(f'At: NavlomenosNestoBot.train(): Incoming data is a list/tuple. Gonna assume first part is X_data and second Y_data', 'green')
            if len(data) == 2:
                X_Data = data[0]
                y_Data = data[1]
            else:
                error_string = 'At: NavlomenosNestoBot.train(): Incoming data is a list/tuple. Assumed first part is X_data and second Y_data. But the length of the list/tuple is not 2. What\'s up boss?'
                if self.debug_statements: printc(f'{error_string}', 'red')
                self.error_memory.append(error_string)
                warnings.warn(error_string, Warning)
                return False

        #1) Train the grem model
        if 'grem' in self.available_models:
            TRAIN_GREM = True
            if not isinstance(data, pd.DataFrame):
                warning_string = 'At: NavlomenosNestoBot.train(): Warning. Grem Model is compatible only with pd.DataFrame. You are using raw data. Skipping this model!'
                if self.debug_statements: printc(f'{warning_string}', 'yellow')
                self.warning_memory.append(warning_string)
                if isinstance(data, (list, tuple)) and len(data) == 2:
                    X_data, y_data = data
                    # Check if X_data is a 2D array
                    if isinstance(X_data, (list, tuple)) and all(isinstance(row, (list, tuple)) for row in X_data):
                        num_features = len(X_data[0])
                        feature_columns = [f'feature_{i}' for i in range(num_features)]
                        self.change_features_columns(feature_columns)

                        # Create DataFrame for features
                        features_df = pd.DataFrame(X_data, columns=feature_columns)

                        # Check if y_data is a 2D array or a 1D array
                        if isinstance(y_data[0], (list, tuple)):
                            num_targets = len(y_data[0])
                            target_columns = [f'target_{i}' for i in range(num_targets)]
                        else:
                            target_columns = ['target']
                        self.change_target_columns(target_columns)
                        # Create DataFrame for targets
                        targets_df = pd.DataFrame(y_data, columns=target_columns)
                        data = features_df + targets_df


                    else:
                        warning_string = 'At: NavlomenosNestoBot.train(): X_data is not a 2D array. Skipping Grem model training.'
                        if self.debug_statements:
                            printc(f'{warning_string}', 'yellow')
                        self.warning_memory.append(warning_string)
                        TRAIN_GREM = False
                else:
                    warning_string = 'At: NavlomenosNestoBot.train(): Data format not recognized. Skipping Grem model training.'
                    if self.debug_statements:
                        printc(f'{warning_string}', 'yellow')
                    self.warning_memory.append(warning_string)
                    TRAIN_GREM = False

            if TRAIN_GREM:
                self.debug_statements: printc(f'At: NavlomenosNestoBot.train(): Training the Grem model', 'yellow')
                grem = Grem.GremEditor()
                fake_reward_columns = 'omg_we_are_using_reward_columns'
                data[fake_reward_columns] = 0
                grem.create(key_columns=data[self.features_columns], parameter_columns=data[self.target_columns], reward_columns=fake_reward_columns)
                #train grem part:
                for i in range(len(data)):
                    index = grem.add_features_row(data[self.features_columns].iloc[i])
                    grem.add_params_row(data[self.target_columns].iloc[i], index)
                self.trained_models[self.available_models.index('grem')] = True


    def predict(self, incoming_features)->(bool, pd.DataFrame or list or tuple or float):
        #first check avaiaoble models
        if len(self.available_models) == 0:
            error_string = 'At: NavlomenosNestoBot.predict(): So you firstly remove all the models from the pending train list and then you expect predictions? What\'s up with that? You hit your head really hard or were you born this way?'
            warnings.warn(error_string, Warning)
            self.error_memory.append(error_string)
            return False, None
        else:
            if len(self.available_models) == len(self.trained_models):
                pass
            else:
                error_string = ('At: NavlomenosNestoBot.predict(): You have not trained all the models yet. What\'s up with that? You expect me to predict with untrained models? You think I\'m a magician or something?\nRethinking...\nNo actually wait, that could be an internal error, check previous logs to see if all models trained succesfully. \nSorry for rushing to call you stupid, but ya know...I\'m a bot... Plus you don\'t seem like the brightest mind. Elsewise you wouldn\'t be using me... Sad self roast?')
                warnings.warn(error_string, Warning)
                self.error_memory.append(error_string)
                return False, None


        if isinstance(incoming_features, pd.Series):
            #convert to pd.Dataframe
            incoming_features = incoming_features.to_frame().T
        if isinstance(incoming_features, pd.DataFrame):
            if self.features_columns:
                incoming_columns = incoming_features.columns
                if incoming_columns != self.features_columns:
                    error_string = f'At: NavlomenosNestoBot.predict(): incoming_features columns do not match the features_columns. Expected: {self.features_columns} but got {incoming_columns}. You sure you got that right mate?'
                    warnings.warn(error_string, Warning)
                    self.error_memory.append(error_string)
                    return False, None
                else:
                    pass
            else:
                warning_string= 'At: NavlomenosNestoBot.predict(): You train me on data without features_columns, then pass data in a df type. Couldn\'t you have gone with DFs al along? Was it that hard? Seriosuly?. I\'m gonna assume you know what you are doing and try to get values out of it. But I\'m gonna warn you that you might get unexpected results... Stupid Programmer...'
                warnings.warn(warning_string, Warning)
                self.warning_memory.append(warning_string)
                x_Data = incoming_features.values
                #check dimensions pass
        if isinstance(incoming_features, list) or isinstance(incoming_features, tuple):

            if self.features_columns:
                error_string = f'At: NavlomenosNestoBot.predict(): You train me on DataFrames and then pass raw lists/tuples as prediction_fuel?. What\'s up with that? Expected: {self.features_columns} but got raw data. I\'m gonna assume you know what you are doing and and assume you simplified it correctly. But I\'m gonna warn you that you might get unexpected results... Stupid Programmer...'
                warnings.warn(error_string, Warning)
                self.warning_memory.append(error_string)
                #try getting values out of it and check dimensions
                return False, None
            else:
                pass
                #try cheking dimensions mismatch and then proceed

