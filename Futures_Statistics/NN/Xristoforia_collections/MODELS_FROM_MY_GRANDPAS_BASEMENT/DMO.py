import io
import os
import pickle
import shutil
import sys
import types
import warnings
import zipfile

import joblib
import numpy as np
import torch.nn


from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.ImplementedModels.RKWixer.Core.RKWixerTSMixerWrappers import \
    RKWixer
from Futures_Statistics.Wrappers import printc
from Futures_Statistics.random import G_R_E_M_editor as grem
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.ImplementedModels.RKWixer import RKWixerApi
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutTrainLoss.TradingTrainLoss import TradingDirectionLoss
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutTrainLoss.HedgeTrainLoss import CustomLossDarts, CustomFocalLossDarts
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCallbacks.LossCallbacks import *
default_general_model_description = {
    'model_name': 'tsmixer',
    'memory_efficiency': True,
    'epochs': 350,
    'dedicated_epochs': 50,
    'batch_size': 64,
    'num_blocks':4,
    'hidden_size':96,
    'dropout':0.05,
    'random_state':42,
    'learning_rate': 0.0005,
    'custom_loss': None,
    'activation': None,
    'use_classification':False,
    'verbose': False,
    'TrainLossLoggerToUse':None,
    'classification_threshold': 0.5,
    'classification_mode': 'unique',

    # Optimizer – full nested dict; if None, built from simple params
    'optimizer_kwargs': None,
    # Hybrid mixer
    'use_hybrid_mixer': False,
    'hybrid_mixer_expert_list': None,
    # LWSAWSL
    'use_custom_fc_hist': False,
    'custom_fc_hist_params': None,
    'use_custom_fc_out': False,
    'custom_fc_out_params': None,

}

default_data_design = {
    'window_size': 350,
    'output_chunk_size': 60,
    'using_meta_features': False,
    'sequential_output':False,
    'scaling_method': 'robust',
    'scale_y_data': True,
    'step': 'custom',
    'normalize_per_sample': True,
    'show_data_analysis': False,
    'target_columns': ['close'],
    'request_features_names_in_order': True,
    'all_features': [],
    'log_normalizing_features': ['close', 'open', 'high', 'low', 'trade_count', 'long_count', 'short_count', 'vwap', 'volume', 'long_volume',
                                    'short_volume',],
    'pct_normalizing_features':['open_premium', 'high_premium', 'low_premium',
                                    'close_premium'],
    'features_to_drop':['timestamp'],
    'using_custom_targets':False,
    'custom_y_targets_func': None
}

ALL_MODELS = ['tsmixer', 'grem']
models_requiring_sequential_output = ['tsmixer', 'tft', 'nbeats', 'nhits']
import inspect




import torch, random

def reseed_all(seed: int = 42):
    """Reinitialize all RNGs (PyTorch, NumPy, Python, Lightning if available)."""
    try:
        import pytorch_lightning as pl
        pl.seed_everything(seed, workers=True)
    except Exception:
        pass  # it's fine if Lightning isn't installed

    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    np.random.seed(seed)
    random.seed(seed)

    # Make PyTorch nondeterministic if you prefer speed
    torch.use_deterministic_algorithms(False)
    print(f"🔁 Re-seeded all RNGs with seed={seed}")


class DescriptiveModelObject:
    def __init__(self, model_description: dict = default_general_model_description, data_design: dict = default_data_design):
        for key, value in model_description.items():
            setattr(self, key, value)
        for key, value in data_design.items():
            setattr(self, key,value)
        self.perform_incoming_init_params_validity()



    def __getattr__(self, name):
        if name not in self.__dict__:
            mssg1 = f"This attribute '{name}' is not yet initialized."
            print(mssg1)
            if name == 'model':
                raise AttributeError(
                    mssg1 + f'\n\tExtra Info: The self.store_model has not yet been called, usually this happens after training. Please check your code flow/order...')
            elif name == 'scaling_obj':
                raise AttributeError(
                    mssg1 + f'\n\tExtra Info: The self.store_model has not yet been called, usually this happens after Data Preparation, if the self.scaling_method is not \'none\' (currently: {self.scaling_method}). Please check your code flow/order...')
            elif '_sample' in name:
                raise AttributeError(
                    mssg1 + f"\n\tExtra Info: Sample/s for prediction has not yet been configured, please check your code flow/order.")
            else:
                raise AttributeError(mssg1 + f'\n\tExtra Info: Please check your code flow/order...')
        else:
            return self.__dict__[name]  # Access the attribute directly

    def _check_attribute_exists(self, name):
        return name in self.__dict__

    def perform_incoming_init_params_validity(self):
        # existing model
        if self.model_name.lower() not in ALL_MODELS:
            raise ValueError(
                f'DMO Error: Attempted DMO init for model: {self.model_name} but it isn\'t found in available models: {ALL_MODELS}. Please use one of them.')
        if self.model_name in models_requiring_sequential_output and not self.sequential_output:
            if not self.using_custom_targets:
                warnings.warn(f'DMO Warning: Model: {self.model_name} is listed in the {models_requiring_sequential_output}, that means it requires sequential output. Gonna correct it automatically. Just letting you know.')
                self.sequential_output=True
            else:
                printc(f'DMO Warning: Model: {self.model_name} is listed in the {models_requiring_sequential_output}, that means it requires sequential output. User has selected using_custom_targets. Pray it works...')

        # classification: how many targets and scale
        if self.use_classification:
            if len(self.target_columns) > 1:
                raise ValueError(
                    f'DMO Error: Multiple target columns aren\'t supported (yet) for classification train.')
            if self.scale_y_data:
                warnings.warn(
                    f'DMO Warning: Model set to classification train and scale of y data was requested. Switching scale_y_data to False, since this disrupts the classification method.\n'
                    f'If you really want to scale and classify, use \'DMO.scale_y_data = True\' somewhere after the initialization before the calls, or overwrite this line (the one that raises theis warning).')
                self.scale_y_data = False



        if self.custom_loss is not None:
            if not (isinstance(self.custom_loss, CustomLossDarts) or isinstance(self.custom_loss, TradingDirectionLoss) or isinstance(self.custom_loss, CustomFocalLossDarts)):
                warnings.warn(f'DMO Warning: Custom Train Loss specified, not one of our own, not sure if it will work...')
        else:
            print(f'trying with None loss')


        # train loss logger warnings:
        if self.TrainLossLoggerToUse is not None:
            if not (isinstance(self.TrainLossLoggerToUse, ContinuousTrainLossLogger) or isinstance(
                    self.TrainLossLoggerToUse, TrainLossLogger) or isinstance(self.TrainLossLoggerToUse,
                                                                                              TrainLossHistory)):
                warnings.warn(
                    f'DMO Warning: Train Loss Logger specified [{self.TrainLossLoggerToUse}] is not an yof the built ins, run will continue, but errors may rise. If you need to use your own make sure to make them simialar to ours.')
        else:
            print(f'DMO Info: No Train Loss Logger specified, will use none.')
        # scalers errors:
        if self.scaling_method.lower() not in ['robust', 'minmax', 'yeo-johnson', 'standard', 'none']:
            raise ValueError(
                f"DMO Error: User specified scaling_method: {self.scaling_method}, while available at the moment are only: ['robust', 'minmax', 'yeo-johnson', 'standard', 'none']")



    def store_groupping_params(self, x_as_static: list):
        self.x_as_static = x_as_static if isinstance(x_as_static, list) or isinstance(x_as_static, tuple) or isinstance(x_as_static, np.ndarray) else [x_as_static] if not isinstance(x_as_static, dict) else x_as_static.values()
        print(f'Groupping params stored successfully: X_as_static: {self.x_as_static}')

    def access_groupping_params(self):
        # print(f'accessing groupping params: {self.groupping_params}')
        return [x for x in list(self.x_as_static)]

    def store_model(self, model):
        self.model=model
        print(f'Model stored successfully: {type(self.model)}')

    def store_scaling_obj(self, scaling_obj: dict):
        self.scaling_obj  = scaling_obj
        print(f'Scaling_obj stored successfully: {(self.scaling_obj)}')

    def store_predictions_samples(self, x_sample, mf_sample=None):
        self.x_sample = x_sample
        if self.using_meta_features:
            self.mf_sample = mf_sample

    def store_predictions_samples_for_batch_predicting(self, x_samples, mf_samples=None):
        self.x_samples = x_samples
        if self.using_meta_features:
            self.mf_samples = mf_samples

    def predict(self):
        if self.model_name.lower() == 'tsmixer':
            return RKWixerApi.predict(df=self.x_sample,
                                   model=self.model,
                                   window_size=self.window_size,
                                   scaler_obj=self.scaling_obj,
                                   used_meta_features=self.using_meta_features,
                                   columns_to_drop=self.features_to_drop,
                                   output_chunk=self.output_chunk_size,
                                   target_columns=self.target_columns,
                                   meta_features_for_this_sample=self.mf_sample,
                                   x_as_static=self.x_as_static,
                                   custom_y_targets=self.using_custom_targets,
                                   using_entropy=self.using_entropy,
                                   ce_mask=self.ce_mask,
                                   unique_values_for_each_target=self.unique_values_for_each_target
                                   )
        elif self.model_name.lower() == 'grem':
            return grem.predict(df=self.x_sample,
                                   model=self.model,
                                   window_size=self.window_size,
                                   scaler_obj=self.scaling_obj,
                                   used_meta_features=self.using_meta_features,
                                   columns_to_drop=self.features_to_drop,
                                   output_chunk=self.output_chunk_size,
                                   target_columns=self.target_columns,
                                   meta_features_for_this_sample=self.mf_sample,
                                   groupping_params=self.groupping_params
                                   )



    @staticmethod
    def print_params_and_values():
        frame = inspect.currentframe().f_back  # caller's frame
        args, _, _, values = inspect.getargvalues(frame)
        print("Function parameters and their current values:")
        for arg in args:
            print(f"  {arg} = {values[arg]!r}")

    def predict_batch(self, batch_size=32, parallel=False, total_parallel=8):
        # print(f'calling predict batch with these params:\n')
        # self.print_params_and_values()
        if self.model_name.lower() == 'tsmixer':
            if not parallel:
                return RKWixerApi.predict_batch(
                    dfs=self.x_samples,
                    model=self.model,
                    window_size=self.window_size,
                    scaler_obj=self.scaling_obj,
                    used_meta_features=self.using_meta_features,
                    target_columns=self.target_columns,
                    columns_to_drop=self.features_to_drop,
                    meta_features=self.mf_samples,
                    output_chunk_length=self.output_chunk_size,
                    batch_size=batch_size,
                    x_as_static=self.x_as_static,
                    custom_y_targets=self.using_custom_targets,
                    using_entropy=self.using_entropy,
                    ce_mask=self.ce_mask,
                    unique_values_for_each_target=self.unique_values_for_each_target
                )
            else:
                return RKWixerApi.predict_batch(
                    dfs=self.x_samples,
                    model=self.model,
                    window_size=self.window_size,
                    scaler_obj=self.scaling_obj,
                    used_meta_features=self.using_meta_features,
                    target_columns=self.target_columns,
                    columns_to_drop=self.features_to_drop,
                    meta_features=self.mf_samples,
                    output_chunk_length=self.output_chunk_size,
                    batch_size=batch_size,
                    x_as_static=self.x_as_static,
                    parallel=True,
                    total_parallel=total_parallel,
                    custom_y_targets=self.using_custom_targets,
                    using_entropy=self.using_entropy,
                    ce_mask=self.ce_mask,
                    unique_values_for_each_target=self.unique_values_for_each_target
                )
        if self.model_name.lower() == 'grem':
            if not parallel:
                return grem.predict_batch(
                    dfs=self.x_samples,
                    model=self.model,
                    window_size=self.window_size,
                    scaler_obj=self.scaling_obj,
                    used_meta_features=self.using_meta_features,
                    target_columns=self.target_columns,
                    columns_to_drop=self.features_to_drop,
                    meta_features=self.mf_samples,
                    output_chunk_length=self.output_chunk_size,
                    batch_size=batch_size,
                    groupping_params=self.groupping_params
                )
            else:
                return grem.predict_batch(
                    dfs=self.x_samples,
                    model=self.model,
                    window_size=self.window_size,
                    scaler_obj=self.scaling_obj,
                    used_meta_features=self.using_meta_features,
                    target_columns=self.target_columns,
                    columns_to_drop=self.features_to_drop,
                    meta_features=self.mf_samples,
                    output_chunk_length=self.output_chunk_size,
                    batch_size=batch_size,
                    groupping_params=self.groupping_params,
                    parallel=True,
                    total_parallel=total_parallel
                )
        else:
            raise NotImplementedError(f'DMO Error: predict_batch: batch predicting not implemented for model: {self.model_name}')

    def train(self, dfs, batch_dir=None, origina_folder_with_dfs_to_erase=None, data_parallelism=False):
        if not (isinstance(dfs, tuple) or isinstance(dfs, list) or isinstance(dfs, np.ndarray)):
            raise ValueError(f'DMO Error: train: incoming parameter dfs must be list/tuple/array')
        if self.memory_efficiency:
            if not isinstance(dfs[0], str):
                raise ValueError(f'DMO Error: train: user ahs set memory_efficiency to {self.memory_efficiency}, dfs parameter is expected to have the locations/filepaths of the stored samples')
            if self.model_name.lower() == 'tsmixer':
                response, x_as_static = RKWixerApi.train_tsmixer_memory_efficient(
                    df_file_paths=dfs,
                    target_columns=self.target_columns,
                    window_size=self.window_size,
                    columns_to_drop=self.features_to_drop,
                    normalizing_features=self.log_normalizing_features+self.pct_normalizing_features,
                    log_normalizing_features=self.log_normalizing_features,
                    pct_normalizing_features=self.pct_normalizing_features,
                    normalize_per_sample=self.normalize_per_sample,
                    wanted_validation=None,
                    step=self.step,
                    output_chunk=self.output_chunk_size,
                    scaling_method=self.scaling_method,
                    show_data_analysis=self.show_data_analysis,
                    use_meta_features=self.using_meta_features,
                    batch_dir=batch_dir if batch_dir is not None else "D:/processed_batches", #./
                    origina_folder_with_dfs_to_erase=origina_folder_with_dfs_to_erase if origina_folder_with_dfs_to_erase is not None else "D:/train_batches", #./
                    sequential_output=self.sequential_output,
                    custom_loss=self.custom_loss,
                    avoid_scaling_y=not self.scale_y_data,
                    dedicated_epochs=self.dedicated_epochs,
                    activation=self.activation if self.activation is not None else torch.nn.SiLU(),
                    data_parallelism=data_parallelism,
                    custom_y_targets=self.using_custom_targets,
                    custom_y_targets_func=self.custom_y_targets_func,
                    special_forward_values_for_custom_targets=self.special_forward_values_for_custom_targets if self._check_attribute_exists('special_forward_values_for_custom_targets') else None,
                    using_entropy=self.using_entropy,
                    ce_mask=self.ce_mask,
                    custom_pre_normalize_mf_function=self.custom_pre_normalize_mf_function,
                    group_data_columns=self.group_data_columns,
                    special_meta_features_function=self.meta_features_function if self.meta_features_function else None,

                    # --- new ---
                    use_hybrid_mixer=self.use_hybrid_mixer,
                    hybrid_mixer_expert_list=self.hybrid_mixer_expert_list,
                    use_custom_fc_hist=self.use_custom_fc_hist,
                    custom_fc_hist_params=self.custom_fc_hist_params,
                    use_custom_fc_out=self.use_custom_fc_out,
                    custom_fc_out_params=self.custom_fc_out_params,
                )
                if self.using_entropy:
                    model, scaling_obj, unique_values_for_each_target = response
                    self.unique_values_for_each_target = unique_values_for_each_target
                else:
                    model, scaling_obj = response
                self.store_groupping_params(x_as_static)
                self.store_model(model)
                self.store_scaling_obj(scaling_obj)

            elif self.model_name.lower() == 'grem':
                (model, scaling_obj), x_as_static = grem.train_grem_memory_efficient(
                    df_file_paths=dfs,
                    target_columns=self.target_columns,
                    window_size=self.window_size,
                    columns_to_drop=self.features_to_drop,
                    normalizing_features=self.log_normalizing_features + self.pct_normalizing_features,
                    log_normalizing_features=self.log_normalizing_features,
                    pct_normalizing_features=self.pct_normalizing_features,
                    normalize_per_sample=self.normalize_per_sample,
                    wanted_validation=None,
                    step=self.step,
                    output_chunk=self.output_chunk_size,
                    scaling_method=self.scaling_method,
                    show_data_analysis=self.show_data_analysis,
                    use_meta_features=self.using_meta_features,
                    batch_dir=batch_dir if batch_dir is not None else "D:/processed_batches",  # ./
                    origina_folder_with_dfs_to_erase=origina_folder_with_dfs_to_erase if origina_folder_with_dfs_to_erase is not None else "D:/train_batches",
                    # ./
                    sequential_output=self.sequential_output,
                    avoid_scaling_y=not self.scale_y_data,
                    data_parallelism=data_parallelism,
                )
                self.store_groupping_params(groupping_params)
                self.store_model(model)
                self.store_scaling_obj(scaling_obj)



    def store_model_offline(self, path: str, name: str):
        if not path.endswith('/'):
            raise ValueError(f'DMO Error: path must end with / to indicate folder, got: {path}')

        # Store the Darts model
        if self.model_name.lower() == 'tsmixer':
            model_name = f'{self.model_name}__{name}.pth'
            self.model.save(os.path.join(path, model_name))
            print(f'Saved model to {path}')
        else:
            raise NotImplementedError(f'DMO Error: store_model_offline not implemented for model: {self.model_name}')

        # Store scalers directly as attributes
        self.scaling_obj['X_scaler'] = self.scaling_obj.get('X_scaler')
        self.scaling_obj['Y_scaler'] = self.scaling_obj.get('Y_scaler')
        if self.using_meta_features:
            self.scaling_obj['MF_scaler'] = self.scaling_obj.get('MF_scaler')

        # Filter and serialize each attribute safely
        attributes_dict = {}
        for attr, value in self.__dict__.items():

            try:
                if attr == 'model':
                    print(f'skipped attribute: {attr}with value {value}')
                    continue
                # Attempt to pickle each attribute to test serialization
                pickle.dumps(value)
                attributes_dict[attr] = value  # Add to dict if serializable
            except Exception as e:
                print(f'Warning: Could not serialize attribute {attr} ({type(value)}): {e}')

        # Save the successfully serialized attributes avoiding interruption
        with open(os.path.join(path, f'{name}_attributes.pkl'), 'wb') as f:
            pickle.dump(attributes_dict, f)
        print(f'Saved class attributes to {path}')



    @staticmethod
    def load_model_and_scalers(path: str, name: str):


        attributes_path = os.path.join(path, f'{name}_attributes.pkl')
        # Load the attributes from pickle (stored as a dict)
        with open(attributes_path, 'rb') as f:
            attributes = pickle.load(f)
        print(f'Loaded class attributes from {path}')
        # Extract necessary parameters for the DescriptiveModelObject
        model_description = {key: attributes[key] for key in default_general_model_description.keys() if
                             key in attributes}
        data_design = {key: attributes[key] for key in default_data_design.keys() if key in attributes}
        # Create a new DescriptiveModelObject instance with the extracted parameters
        dmo_instance = DescriptiveModelObject(model_description=model_description, data_design=data_design)

        # Attempt to load the Darts model if it's a TSMixer
        if dmo_instance.model_name.lower() == 'tsmixer':
            model_name = f'{dmo_instance.model_name}__{name}.pth'
            model_path = os.path.join(path, model_name)

            try:
                if not os.path.exists(model_path):
                    raise FileNotFoundError(f'DMO Error: Model file not found: {model_path}')
                print(f'DMO INIT: LOADING FROM PATH: {model_path}')

                try:
                    # Try once without shims, in case your runtime already matches the pickle
                    dmo_instance.model = RKWixer.load(model_path, strict=False)
                    print(f'Loaded model from {model_path}')

                except Exception as e:
                    print(f"Initial model load failed with error: {e}")
                    # hotfix for legacy NumPy RNG
                    import sys, types, numpy.random as npr
                    fake_mt = types.ModuleType("numpy.random._mt19937");
                    fake_mt.MT19937 = getattr(npr, "MT19937", npr.PCG64)
                    sys.modules["numpy.random._mt19937"] = fake_mt
                    fake_bg = types.ModuleType("numpy.random.bit_generator")

                    class _DummyBitGenerator:
                        def __init__(self, *a, **k): pass

                        def __setstate__(self, *a, **k): pass

                        def __getstate__(self): return {}

                    fake_bg.BitGenerator = _DummyBitGenerator
                    sys.modules["numpy.random.bit_generator"] = fake_bg
                    dmo_instance.model = RKWixer.load(model_path, strict=False)



            except Exception as e:
                raise ValueError(f"Initial model load failed with error: {e}")

        # Update any remaining attributes not in model_description or data_design
        for key, value in attributes.items():
            if key != 'model':  # Skip the model attribute
                dmo_instance.__dict__[key] = value
                print(f'Added attribute {key} with value: {value} to DMO instance.')

        if dmo_instance.group_data_columns is not None and len(dmo_instance.group_data_columns) > 0:
            if None in dmo_instance.x_as_static:
                dmo_instance.x_as_static = []
        print(f'Scalers and model loaded successfully.')
        print(f'about x scaler: {dmo_instance.scaling_obj["X_scaler"]}')
        print(f'about y scaler: {dmo_instance.scaling_obj["Y_scaler"]}')
        if dmo_instance.using_meta_features:
            print(f'about mf scaler: {dmo_instance.scaling_obj["MF_scaler"]}')
        return dmo_instance





