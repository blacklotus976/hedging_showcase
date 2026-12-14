import os
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutTrainLoss.LCL import LinearCombinationofLosses
os.environ["CUDA_VISIBLE_DEVICES"] = "0"
import multiprocessing as mp
mp.set_start_method('spawn', force=True)
import torch
torch.backends.cuda.matmul.allow_tf32 = True  # Enable TF32 (default True)
torch.backends.cudnn.allow_tf32 = True
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.ImplementedModels.RKWixer.Core.RKWixerCallables import *
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCallbacks.CallbacksCollection import *
os.environ["CUDA_LAUNCH_BLOCKING"] = "1"
os.environ["CUDA_VERBOSE"] = "0"
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
import random
from pytorch_lightning.loggers import TensorBoardLogger
from torch.utils.data import ConcatDataset
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutActivations.ActivationsCollection import LinearCombinationActivators
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutLogging.TrainLoggers import *
import pandas as pd
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCallbacks.LossCallbacks import TrainLossLogger, TrainLossHistory
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities import ModelAnalysis as ma
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutTrainLoss import  TrainLossWeighting
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutShuffling import BigDataShuffler
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.ImplementedModels.RKWixer.Core.RKWixerTSMixerWrappers import *
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.ImplementedModels.NormalTrainingWithHeavyDataset import *
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.LightningModuleWrapper import LightningModuleWrapper
import torch
import numpy as np
torch.serialization.add_safe_globals([ 'numpy.core.multiarray._reconstruct' ])

def train_core(X_data,
               Y_data,
               scaling_method='minmax',
               Meta_Features=None,
               use_Shap=False,
               use_weighted_loss=True,
               custom_train_loss=None,
               avoid_scaling_y=False,
               use_ReduceLROnPlateau:str ='reduce_on_plateau',
               custom_optimizer:str ='ranger',
               verbose=False):
    X_data = np.array(X_data)
    n_samples, seq_len, n_features = np.array(X_data).shape
    if len(X_data) == 0 or len(Y_data) == 0:
        raise ValueError("X_data and Y_data must not be empty.")
    example_x = X_data[0]
    window_size = len(example_x)
    example_y = Y_data[0]
    output_chunk_length = len(example_y) - window_size
    data_for_model_obj = DataPreparation.prepare_timeseries_for_darts_models(X_data, Y_data, scaling_method=scaling_method, Meta_Features=Meta_Features, avoid_scaling_y=avoid_scaling_y)
    past_covariates = data_for_model_obj['past_covariates']
    train_series = data_for_model_obj['train_series']
    train_loss_logger = TrainLossLogger(verbose)


    # Initialize and train model
    if custom_train_loss is not None:
        if use_ReduceLROnPlateau != 'none' or custom_optimizer !='none':
            model = RKWixer(
                lr_scheduler_type=use_ReduceLROnPlateau,
                optimizer_type=custom_optimizer,
                input_chunk_length=seq_len,
                output_chunk_length=output_chunk_length,
                n_epochs=350,
                n_blocks=4,
                hidden_size=96,
                dropout=0.05,
                random_state=42,
                optimizer_kwargs={"lr": 0.0005},
                batch_size=32,
                pl_trainer_kwargs={"callbacks": [train_loss_logger]},
                loss_fn=custom_train_loss
            )
        else:
            model = TSMixerModel(
                input_chunk_length=seq_len,
                output_chunk_length=output_chunk_length,
                n_epochs=350,
                num_blocks=4,
                hidden_size=96,
                dropout=0.05,
                random_state=42,
                optimizer_kwargs={"lr": 0.0005},
                batch_size=32,
                pl_trainer_kwargs={"callbacks": [train_loss_logger]},
                loss_fn=custom_train_loss
            )
    else:
        if use_ReduceLROnPlateau != 'none' or custom_optimizer !='none':

            model = RKWixer(
                lr_scheduler_type=use_ReduceLROnPlateau,
                optimizer_type=custom_optimizer,
                input_chunk_length=seq_len,
                output_chunk_length=output_chunk_length,
                n_epochs=350,
                n_blocks=4,
                hidden_size=96,
                dropout=0.05,
                random_state=42,
                optimizer_kwargs={"lr": 0.0005},
                batch_size=32,
                pl_trainer_kwargs={"callbacks": [train_loss_logger]},
            )
        else:
            model = TSMixerModel(
                input_chunk_length=seq_len,
                output_chunk_length=output_chunk_length,
                n_epochs=350,
                num_blocks=4,
                hidden_size=96,
                dropout=0.05,
                random_state=42,
                optimizer_kwargs={"lr": 0.0005},
                batch_size=32,
                pl_trainer_kwargs={"callbacks": [train_loss_logger]},
            )

    if use_weighted_loss:
        bins = TrainLossWeighting.create_bins(Y_data=Y_data)
        sample_weights = TrainLossWeighting.compute_sample_weights(Y_data, bins)
        weight_series_list = create_weight_series_list(sample_weights, Y_data)

        model.fit(
            series=train_series,
            past_covariates=past_covariates,
            sample_weight=weight_series_list
        )
    else:
        model.fit(series=train_series, past_covariates=past_covariates)

    if use_Shap:
        ma.perform_shap_analysis()
    obj = {}
    obj['scaling_technique_used'] = scaling_method
    obj['comment']= f'Nothing special' if scaling_method != 'minmax_yeo_johnson' else 'Yeo-Johnson and MinMax scalers were used, first Yeo-Johnson then MinMax. In scalers\' list first yj then mm'
    if Meta_Features is not None:
        obj['meta_features_used'] = True
        obj['meta_features_scalers'] = data_for_model_obj['meta_features_scalers']
    obj['X_scalers'] = data_for_model_obj['X_scalers']
    obj['Y_scalers'] = data_for_model_obj['Y_scalers']
    return model, obj


def cleanup_stored_files(x_paths, y_paths, mf_paths=None):
    """
    Deletes scaled X, Y, MF files given their file paths.
    """
    print(f'gonna try deleting : {len(x_paths)} X, {len(y_paths)} Y, {len(mf_paths) if mf_paths else 0} MF files')

    for path in x_paths:
        try:
            print(f'removing {path}')
            os.remove(path)
        except Exception as e:
            print(f' error while removing {path}:\n\t{e}')
            pass

    for path in y_paths:
        try:
            print(f'removing {path}')
            os.remove(path)
        except Exception as e:
            print(f' error while removing {path}:\n\t{e}')
            pass

    if mf_paths is not None:
        for path in mf_paths:
            try:
                print(f'removing {path}')
                os.remove(path)
            except Exception as e:
                print(f' error while removing {path}:\n\t{e}')
                pass



def train_core_core(
        X_data,
        Y_data,
        Meta_Features=None,
        use_weighted_loss=False,
        custom_train_loss=None,
        use_ReduceLROnPlateau: str = 'reduce_on_plateau',
        custom_optimizer: str = 'ranger',
        n_epochs=350,
        activation:nn.Module=torch.nn.SiLU(),  # can be str or nn.Module,
        accelerator: str = 'gpu',
        batch_size=128,
        ff_size=512,
        hidden_size=256,
        call_fit=True,
        precision='32-true',
        use_lookahead=False,
        x_as_static=None,
        avoid_timeseries=False,
        using_entropy=False,
        ce_mask=[],
        unique_value_lists=[],
        frequencies_of_unique_values_lists=None,

        use_hybrid_mixer: bool = False,
        hybrid_mixer_expert_list: Optional[list] = None,   # list of strings / dicts
        use_custom_fc_hist: bool = False,
        custom_fc_hist_params: Optional[dict] = None,
        use_custom_fc_out: bool = False,
        custom_fc_out_params: Optional[dict] = None,
):

    if '16' in str(precision) and accelerator != 'gpu':
        raise ValueError("16-bit precision is only supported with GPU accelerator.")
    X_data = np.array(X_data)
    n_samples, seq_len, n_features = X_data.shape
    print(Meta_Features.shape if Meta_Features is not None else 'No meta features')
    if len(X_data) == 0 or len(Y_data) == 0:
        raise ValueError("X_data and Y_data must not be empty.")

    example_x = X_data[0]
    window_size = len(example_x)
    example_y = np.asarray(Y_data[0])
    if not avoid_timeseries:
        output_chunk_length = len(example_y) - window_size
    else:
        if len(example_y.shape) > 1:
            output_chunk_length = example_y.shape[0]
        else:
            output_chunk_length= 1
    if accelerator == 'gpu':
        X_data = np.array(X_data).astype(np.float32)
        Y_data = np.array(Y_data).astype(np.float32)


    train_loss_logger = TrainLossLogger(False)
    nan_Detector = NaNDetectorCallback()

    # Determine if activation is string or nn.Module (or None)
    activation_is_string = isinstance(activation, str) or activation is None

    if accelerator == 'gpu':
        print(f'Using GPU for training: {torch.cuda.get_device_name(0)}')

        pl_trainer_kwargs = {
            "callbacks": [train_loss_logger, nan_Detector],
            "accelerator": "gpu",
            # "devices": -1,
            "devices":-1,
            "precision": precision,  # preferred for GPU; '16-mixed' if AMP enabled/stable
            "deterministic": False,
            "enable_checkpointing": False,
            "gradient_clip_val": 0.5,
            "gradient_clip_algorithm": 'norm',
        }
    elif accelerator == 'cpu':
        print('Using CPU for training')
        pl_trainer_kwargs= {
            "callbacks": [train_loss_logger, nan_Detector],
            "accelerator": "cpu",
            "gradient_clip_val": 0.5,
            "gradient_clip_algorithm": 'norm',
            "precision": precision,
        }
    else:
        raise ValueError(f"Invalid accelerator: {accelerator}. Choose 'gpu' or 'cpu'.")

    model_kwargs = {
        'input_chunk_length': seq_len,
        'output_chunk_length': output_chunk_length,
        'n_epochs': n_epochs,
        'n_blocks': 4,
        'hidden_size': hidden_size,#256,#96,
        'dropout': 0.1,
        'random_state': 42,
        # 'optimizer_kwargs': {"lr": 0.0001},
        'batch_size': batch_size,#64,
        'pl_trainer_kwargs': pl_trainer_kwargs ,
        'loss_fn': custom_train_loss,
        'activation': activation if activation_is_string else 'ReLU',  # fallback string if not string
        'ff_size': ff_size, #512

    }
    # Build the full optimizer_kwargs structure
    opt_cfg = {
        "type": custom_optimizer,
        "params": {
            "lr": 0.0001,  # default, can be overridden by user
            "weight_decay": 1e-4,
            "eps": 1e-6,
        },
        "lookahead": {"use": use_lookahead, "k": 5, "alpha": 0.5},
        "scheduler": {
            "name": use_ReduceLROnPlateau,
            "mode": "min",
            "factor": 0.5,
            "patience": 10,
            "min_lr": 1e-12
        }
    }
    # Merge any user-supplied overrides (if they provide deeper keys)
    if 'optimizer_kwargs' in model_kwargs and isinstance(model_kwargs['optimizer_kwargs'], dict):
        user_opt = model_kwargs['optimizer_kwargs']
        if 'params' in user_opt:
            opt_cfg['params'].update(user_opt['params'])
        if 'lookahead' in user_opt:
            opt_cfg['lookahead'].update(user_opt['lookahead'])
        if 'scheduler' in user_opt:
            opt_cfg['scheduler'].update(user_opt['scheduler'])
        # global overrides like type
        if 'type' in user_opt:
            opt_cfg['type'] = user_opt['type']
        # the user might also pass ready instance, but we ignore for now.
    model_kwargs['optimizer_kwargs'] = opt_cfg

    if use_hybrid_mixer:
        model_kwargs['use_hybrid_mixer'] = True
        model_kwargs['further_hybrid_mixer_args'] = hybrid_mixer_expert_list

    if use_custom_fc_hist:
        model_kwargs['use_custom_fc_hist'] = True
        model_kwargs['custom_fc_hist_params'] = custom_fc_hist_params

    if use_custom_fc_out:
        model_kwargs['use_custom_fc_out'] = True
        model_kwargs['custom_fc_out_params'] = custom_fc_out_params



    print(model_kwargs['pl_trainer_kwargs'])
    print(f'activation is {"string" if activation_is_string else "nn.Module"}: {activation}')


    if custom_train_loss is not None:
        total_samples = X_data.shape[0]
        steps_per_epoch = int(np.ceil(total_samples / batch_size))
        try:
            custom_train_loss.set_steps_per_epoch(steps_per_epoch)
            print(f'Steps per epoch set to {steps_per_epoch} for custom train loss.')
            print(f'{custom_train_loss.steps_per_epoch} - {custom_train_loss.call_count}')
        except:
            printc(f'Custom train loss does not support set_steps_per_epoch method.', color='red')


    if using_entropy:
        model_kwargs.update({
            'use_cross_entropy': using_entropy,
            'unique_value_lists': unique_value_lists,
            'ce_mask': ce_mask,
        })
        if custom_train_loss is not None:
            flag = False
            try:
                from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutTrainLoss import \
                    HybridCEREG
                if isinstance(custom_train_loss, LinearCombinationofLosses):
                    for loss in custom_train_loss.list_of_losses:
                        if isinstance(loss, HybridCEREG.HybridLoss):
                            loss.set_ce_mask_and_values(ce_mask, unique_value_lists, frequency_lists=frequencies_of_unique_values_lists)
                            print("HybridLoss configured with CE mask and unique values:", loss)

                    for idx, name in enumerate(custom_train_loss.loss_names):
                        if name == 'HybridCEREGLoss':
                            custom_train_loss.list_of_losses[idx].set_ce_mask_and_values(ce_mask, unique_value_lists, frequency_lists=frequencies_of_unique_values_lists)
                            print(f'Set the ce and unique values list for loss: {name}')
                            flag = True
            except:
                raise ValueError('Custom train loss must support set_ce_mask_and_values method when using entropy.')

            if not flag:
                raise ValueError(f'Can\'t request using entropy: {using_entropy} when custom train loss doesn\'t have the HybridLoss in it.')
    # Select model class based on activation being string or not
    if activation_is_string:
        # Use the original TSMixer classes depending on scheduler or optimizer flags
        if use_ReduceLROnPlateau != 'none' or custom_optimizer != 'none':
            ModelClass = RKWixer
        else:
            ModelClass = TSMixerModel
    else:
        # Non-string activation means use custom class that supports activation modules
        ModelClass = RKWixer
        model_kwargs['activation'] = activation  # Here pass the nn.Module activation object

    # Instantiate the model
    # if ModelClass == TSMixerWithFlexibleLR:
    #     model_kwargs['use_reversible_instance_norm'] = False
        # model_kwargs['use_REVIN'] = True
        # model_kwargs['num_features']=  past_covariates[0].n_components +1 #n_features + (Meta_Features.shape[-1] if Meta_Features is not None else 0)
        # print(f'Added revin with num features set to : {model_kwargs["num_features"]}')


    model = ModelClass(**model_kwargs)
    print("Checking activation module in internal _TSMixerModule:")
    try:
        print(f"Internal activation module: {model.model.activation}")
    except Exception:
        print("Failed to access model.model.activation. It might be None or uninitialized yet.")

    if call_fit:
        if avoid_timeseries:
            if accelerator == 'gpu':
                print(f'Using GPU for training: {torch.cuda.get_device_name(0)}')
                dataloader_args = {
                    'batch_size': batch_size,
                    'shuffle': False,
                    'collate_fn': custom_collate,
                    'num_workers': 8,
                    'pin_memory': True,
                    'prefetch_factor': 2,
                    'drop_last': False,
                    'persistent_workers': True,
                }
            elif accelerator == 'cpu':
                print('Using CPU for training')
                dataloader_args = {
                    'batch_size': model.batch_size,
                    'shuffle': False,
                    'collate_fn': custom_collate,
                    'num_workers': 4,  # tune to your CPU cores
                    'pin_memory': False,
                    'prefetch_factor': 2,
                    'drop_last': False,
                    'persistent_workers': False,  # True,
                }
            else:
                raise ValueError(f"Invalid use_accelerator: {accelerator}. Choose 'gpu' or 'cpu'.")


            special_dataset, special_dataloader = prepare_train_dataset_and_dataloader_from_custom_samples(
                x_samples=X_data, y_samples=Y_data, mf_samples=Meta_Features, dataloader_args=dataloader_args, x_as_static=x_as_static)
        else:
            past_covariates, train_series = DataPreparation.prepare_timeseries_without_scaling_with_groupping_params(
                X_data, Y_data,
                Meta_Features=Meta_Features, groupping_params=x_as_static)

        # Fit the model
        args_for_trainer = pl_trainer_kwargs.copy()
        args_for_trainer['precision'] = precision
        this_trainer = Trainer(**args_for_trainer)
        if use_weighted_loss:
            bins = TrainLossWeighting.create_bins(Y_data=Y_data)
            sample_weights = TrainLossWeighting.compute_sample_weights(Y_data, bins)
            weight_series_list = create_weight_series_list(sample_weights, Y_data)
            if not avoid_timeseries:
                model.fit(series=train_series, past_covariates=past_covariates, sample_weight=weight_series_list, trainer=this_trainer)
            else:
                warnings.warn(f'There\'s gonna be a loss of the sample weights, because we are avoiding timeseries and our custom collate funcitons isn\'t upgraded to handle them yet...')
                model.fit_from_dataset(
                    train_dataset=special_dataset,
                    val_dataset=None,
                    trainer=this_trainer,
                    epochs=n_epochs,
                    verbose=True,
                    dataloader_kwargs=dataloader_args,
                )
        else:
            if not avoid_timeseries:
                model.fit(series=train_series, past_covariates=past_covariates, trainer=this_trainer)
            else:
                model.fit_from_dataset(
                    train_dataset=special_dataset,
                    val_dataset=None,
                    trainer=this_trainer,
                    epochs=n_epochs,
                    verbose=True,
                    dataloader_kwargs=dataloader_args,
                )




        print(f"Model activation attribute: {model.activation}")  # might be string fallback
        print("Model's internal activation modules:")
        def print_activation_modules(module, prefix=""):
            for name, child in module.named_children():
                if isinstance(child, (nn.ReLU, nn.GELU, nn.SiLU, nn.LeakyReLU, nn.ELU, nn.SELU, nn.PReLU)):
                    print(f"{prefix}{name}: {child}")
                else:
                    print_activation_modules(child, prefix + name + '.')

        print_activation_modules(model.model)

        print(f'activation method after model was created : {model.activation}')

    return model, pl_trainer_kwargs




def train_core_memory_efficient(
    x_paths=None, y_paths=None, mf_paths=None, getting_folders_from_outside=False, paths=None,
    scaling_method='robust',
    use_weighted_loss=False,
    custom_train_loss=None,
    avoid_scaling_y=False,
    use_ReduceLROnPlateau='cyclic',
    custom_optimizer='adamw',
    batch_training_chunk_size=1,
    dedicated_epochs=50,
    verbose=False,
    activation:nn.Module=torch.nn.SiLU(),
    gpu_accelation_mode:str = 'custom_loop',
    custom_logger_name='name.csv',
    attempt_full_load_of_data:bool = True,
    fall_back_epochs_for_all_data: int = 25,
    logging_method: str = 'csv', # 'csv' or 'txt'
    use_accelerator: str = 'gpu',  # 'gpu' or 'cpu'
    batch_size=32,
    accumulate_grad_batches=1,
    ff_size=32,
    hidden_size=32,
    precision='bf16',
    use_lookahead=True,
    scale=True,
    avoid_timeseries=False,
    x_as_static=None,
    ask_to_continue_training=True,
    using_entropy=False,
    ce_mask=[],

    use_hybrid_mixer: bool = False,
    hybrid_mixer_expert_list: Optional[list] = None,   # list of strings / dicts
    use_custom_fc_hist: bool = False,
    custom_fc_hist_params: Optional[dict] = None,
    use_custom_fc_out: bool = False,
    custom_fc_out_params: Optional[dict] = None,


):
    if x_as_static is not None:
        x_as_static = list(x_as_static) if not isinstance(x_as_static, (list, tuple)) else x_as_static


    print(f'calling train with pair batch/hidden/ff: {batch_size}/{hidden_size}/{ff_size}')
    seed = 42
    pl.seed_everything(seed, workers=True)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    np.random.seed(seed)
    random.seed(seed)
    torch.use_deterministic_algorithms(False)
    # torch.set_default_dtype(torch.float32)

    """
    Memory-efficient train core:
    #TODO: Fill later
    """

    if custom_logger_name is not None:
        if '.csv' not in custom_logger_name and '.txt' not in custom_logger_name:
            raise ValueError("custom_logger_name must end with .csv or .txt")
        # if '.csv' in custom_logger_name:
        #     loggerCSV = DFLoggerTrainLoss(name=f'../../{custom_logger_name}')
        #TODO: fix logging activity
    else:
        custom_logger_name = 'train_log.csv'
    loggerCSV = DFLoggerTrainLoss(name=f'TSMixerTrainLogs/{custom_logger_name}')
    if gpu_accelation_mode not in ['custom_loop', '+=dedicated_epochs']:
        raise ValueError(f"Invalid gpu_accelaration_mode: {gpu_accelation_mode}. Choose 'custom_loop' or '+=dedicated_epochs'.")

    # ------------------------------------------------------------
    # 1) ALWAYS: Collect CE target unique values + frequencies
    # ------------------------------------------------------------
    if using_entropy:
        if not avoid_scaling_y:
            y_scaling_static = [i for i in range(len(ce_mask)) if ce_mask[i]]
            print(f'Y targets not to be scaled (CE targets): {y_scaling_static}')
        else:
            y_scaling_static = None
        total_num_targets = None
        unique_values_per_target = None
        freq_dict_per_target = None

        def process_y_file(y_path, total_num_targets, ce_mask, unique_values_per_target, freq_dict_per_target):
            y = np.load(y_path)
            ce_idx = 0
            for t in range(total_num_targets):
                if ce_mask[t]:
                    col = y[:, t]
                    for v in col:
                        unique_values_per_target[ce_idx].add(v)
                        freq_dict_per_target[ce_idx][v] = freq_dict_per_target[ce_idx].get(v, 0) + 1
                    ce_idx += 1
            del y

        # Case A: user provided folders of samples
        if getting_folders_from_outside:
            for folder in paths:
                print(f"[CE COLLECTION] Scanning folder: {folder}")
                all_y_paths = [
                    os.path.join(folder, f)
                    for f in os.listdir(folder)
                    if f.startswith('y_') and f.endswith('.npy')
                ]
                if not all_y_paths:
                    continue

                if total_num_targets is None:
                    sample = np.load(all_y_paths[0])
                    total_num_targets = sample.shape[-1]
                    if total_num_targets != len(ce_mask):
                        raise ValueError(
                            f"Length of ce_mask must match number of targets. Got: {total_num_targets} vs {len(ce_mask)}")
                    ce_targets = [i for i, m in enumerate(ce_mask) if m]
                    unique_values_per_target = [set() for _ in ce_targets]
                    freq_dict_per_target = [dict() for _ in ce_targets]

                for y_path in all_y_paths:
                    process_y_file(y_path, total_num_targets, ce_mask, unique_values_per_target, freq_dict_per_target)

        # Case B: using direct y_paths
        else:
            print("[CE COLLECTION] Using direct y_paths input.")
            if not y_paths:
                raise ValueError("y_paths is empty.")

            sample = np.load(y_paths[0])
            total_num_targets = sample.shape[-1]
            if total_num_targets != len(ce_mask):
                raise ValueError(
                    f"Length of ce_mask must match number of targets. Got: {total_num_targets} vs {len(ce_mask)}")
            ce_targets = [i for i, m in enumerate(ce_mask) if m]
            unique_values_per_target = [set() for _ in ce_targets]
            freq_dict_per_target = [dict() for _ in ce_targets]

            for y_path in y_paths:
                process_y_file(y_path, total_num_targets, ce_mask, unique_values_per_target, freq_dict_per_target)

        # convert to sorted lists
        unique_value_lists = [sorted(list(s)) for s in unique_values_per_target]
        frequency_lists = [
            [freq_dict_per_target[i][v] for v in unique_value_lists[i]]
            for i in range(len(unique_values_per_target))
        ]

        print("\nFinal CE Target Overview:")
        for i, (vals, freqs) in enumerate(zip(unique_value_lists, frequency_lists)):
            print(f"  CE Target {i}: {len(vals)} values")
            print(f"      Values: {vals}")
            print(f"      Frequencies: {freqs}")

    # ------------------------------------------------------------
    # 2) SCALING — COMPLETELY SEPARATE FROM CE COLLECTION
    # ------------------------------------------------------------

    x_scaler, y_scaler, mf_scaler = None, None, None

    if not getting_folders_from_outside:
        if scale:
            x_paths, x_scaler = DataPreparation.scale_data_train_tsmixert_core_memory_efficient_temp_till_its_moven_to_scaling_techniques(
                x_paths, scaling_method=scaling_method, x_as_static=x_as_static)
            if not avoid_scaling_y:
                print(f'SCALING AUCH Y TARGETS')
                y_paths, y_scaler = DataPreparation.scale_data_train_tsmixert_core_memory_efficient_temp_till_its_moven_to_scaling_techniques(
                    y_paths, scaling_method=scaling_method, x_as_static=y_scaling_static if using_entropy else None)
            # --- MF scaling ---
            if mf_paths is not None:
                mf_paths, mf_scaler = DataPreparation.scale_data_train_tsmixert_core_memory_efficient_temp_till_its_moven_to_scaling_techniques(
                    mf_paths, scaling_method=scaling_method)
    else:
        if paths is not None:
            if scale:
                for folder in paths:
                    print(f"Scaling data in folder: {folder}")
                    all_x_paths = []
                    all_y_paths = []
                    all_mf_paths = []

                    # Collect all npy files by type
                    for filename in os.listdir(folder):
                        file_path = os.path.join(folder, filename)
                        if filename.startswith('x_') and filename.endswith('.npy'):
                            all_x_paths.append(file_path)
                        elif filename.startswith('y_') and filename.endswith('.npy'):
                            all_y_paths.append(file_path)
                        elif filename.startswith('mf_') and filename.endswith('.npy'):
                            all_mf_paths.append(file_path)

                    all_x_paths, x_scaler = DataPreparation.scale_data_train_tsmixert_core_memory_efficient_temp_till_its_moven_to_scaling_techniques(
                        all_x_paths, scaling_method=scaling_method, scaler=x_scaler, x_as_static=x_as_static)
                    if not avoid_scaling_y:
                        print(f'SCALING AUCH Y TARGETS')
                        all_y_paths, y_scaler = DataPreparation.scale_data_train_tsmixert_core_memory_efficient_temp_till_its_moven_to_scaling_techniques(
                            all_y_paths, scaling_method=scaling_method, scaler=y_scaler, x_as_static=y_scaling_static if using_entropy else None)
                    # --- MF scaling ---
                    if all_mf_paths is not None:
                        all_mf_paths, mf_scaler = DataPreparation.scale_data_train_tsmixert_core_memory_efficient_temp_till_its_moven_to_scaling_techniques(
                            all_mf_paths, scaling_method=scaling_method, scaler=mf_scaler)

        else:
            raise ValueError("If getting_folders_from_outside is True, paths must be provided.")



    # --- Model setup ---
    # loggerTXT = TXTLoggerTrainLoss(log_path='../../A01.txt')

    if not isinstance(activation, str):
        try:
            activation_name = activation.name
        except:
            activation_name = activation.__class__.__name__
    else:
        activation_name = activation
    try:
        train_desc = (f'ModelName: TSMixer\nTotalBatchesOfSamples: {len(x_paths)}\nTotalSamplesInEachBatch: {len(np.load(x_paths[0]))}\nTrainLoss: {custom_train_loss.__class__.__name__ if custom_train_loss else "default"}\nActivation: {activation_name}\nDedicatedEpochsOnEachbatch: {dedicated_epochs}\nUseWeightedLoss: {use_weighted_loss}\nUseReduceLROnPlateau: {use_ReduceLROnPlateau}\nCustomOptimizer: {custom_optimizer}\nBatchTrainingChunkSize: {batch_training_chunk_size}\nUsingGPU: {torch.cuda.is_available()}\n\n')
    except:
        train_desc = 'oops'
    # loggerTXT.just_log(train_desc)
    # loggerTXT.new_train()
    loggerCSV.add_comment(train_desc)
    # Load first batch data to prepare initial fit
    # --- Load first batch and determine model hyperparams ---
    X0 = np.load(x_paths[0]) if not getting_folders_from_outside else np.load(os.path.join(paths[0], [f for f in os.listdir(paths[0]) if f.startswith('x_') and f.endswith('.npy')][0]))
    Y0 = np.load(y_paths[0]) if not getting_folders_from_outside else np.load(os.path.join(paths[0], [f for f in os.listdir(paths[0]) if f.startswith('y_') and f.endswith('.npy')][0]))
    if not getting_folders_from_outside:
        MF_first = np.load(mf_paths[0]) if mf_paths is not None else None
    else:
        try:
            MF_first = np.load(os.path.join(paths[0], [f for f in os.listdir(paths[0]) if f.startswith('mf_') and f.endswith('.npy')][0]))
        except Exception as e:
            print(f'MF files were not found in directory:\n\t{e}')
            MF_first=None
    print(f'First batch shapes: X: {X0.shape}, Y: {Y0.shape}, MF: {MF_first.shape if MF_first is not None else None}')

    # ce_unique_values = [
    #     unique_values_per_target[i]
    #     for i, is_ce in enumerate(ce_mask)
    #     if is_ce
    # ]

    # ----------------------------------------------------------------------
    # Validation helpers – place these right before the call to train_core_core
    # ----------------------------------------------------------------------
    def _validate_hybrid_expert_list(lst):
        if lst is None or isinstance(lst, str):  # "all" or None pass
            return
        for item in lst:
            if isinstance(item, str):
                continue
            if (isinstance(item, dict)
                    and 'module' in item
                    and issubclass(item['module'], nn.Module)):
                continue
            raise TypeError(f"Invalid hybrid expert entry: {item}")

    def _validate_fc_params(params, expected_in, expected_out):
        if params is None:
            return
        for name, cls in params.items():
            if not (isinstance(cls, type) and issubclass(cls, nn.Module)):
                raise TypeError(
                    f"fc expert '{name}' must be an nn.Module class, got {cls}"
                )
            # Try instantiation to catch signature mismatches early
            try:
                cls(expected_in, expected_out)
            except Exception as e:
                raise ValueError(
                    f"fc expert '{name}' cannot be instantiated with "
                    f"({expected_in}, {expected_out}): {e}"
                )

    # --- Run the checks ---
    _validate_hybrid_expert_list(hybrid_mixer_expert_list)

    if use_custom_fc_hist:
        in_len = X0.shape[1]
        if avoid_timeseries:
            out_len = Y0.shape[1]
        else:
            out_len = Y0.shape[1] - X0.shape[1]
        _validate_fc_params(custom_fc_hist_params, expected_in=in_len, expected_out=out_len)

    if use_custom_fc_out:
        # target_dim = output_dim * nr_params, but nr_params=1 unless likelihood is used
        # We'll infer output_dim from the first batch and set nr_params=1 (default)
        sample_output_dim = Y0.shape[-1] if len(Y0.shape) > 1 else 1
        _validate_fc_params(
            custom_fc_out_params,
            expected_in=hidden_size,  # hidden_size
            expected_out=sample_output_dim  # target_dim = output_dim * 1
        )
    # ----------------------------------------------------------------------

    model, pl_trainer_stuff = train_core_core(X_data=X0, Y_data=Y0, Meta_Features=MF_first, use_weighted_loss=use_weighted_loss, custom_train_loss=custom_train_loss, use_ReduceLROnPlateau=use_ReduceLROnPlateau, custom_optimizer=custom_optimizer, n_epochs=dedicated_epochs, activation=activation, accelerator=use_accelerator, batch_size=batch_size, ff_size=ff_size, hidden_size=hidden_size, call_fit=True if '16' not in str(precision) else False, precision=precision,use_lookahead=use_lookahead, x_as_static=x_as_static, avoid_timeseries=avoid_timeseries, using_entropy=using_entropy, ce_mask=ce_mask, unique_value_lists=unique_value_lists if using_entropy else None, frequencies_of_unique_values_lists=frequency_lists if using_entropy else None,
                                              use_hybrid_mixer=use_hybrid_mixer,
                                            hybrid_mixer_expert_list=hybrid_mixer_expert_list,  # list of strings / dicts
                                            use_custom_fc_hist=use_custom_fc_hist,
                                            custom_fc_hist_params=custom_fc_hist_params,
                                            use_custom_fc_out=use_custom_fc_out,
                                            custom_fc_out_params=custom_fc_out_params,
                                            )



    if attempt_full_load_of_data:
        # 2) call the function
        # 1) create dataset and dataloader
        print(f'Attempting to load all data to {use_accelerator} at once')
        if use_accelerator == 'gpu':
            print(f'Using GPU for training: {torch.cuda.get_device_name(0)}')
            dataloader_args = {
                'batch_size': model.batch_size,
                'shuffle': False,
                'collate_fn': model._batch_collate_fn if not avoid_timeseries else custom_collate,
                'num_workers': 8,
                'pin_memory': True,
                'prefetch_factor': 2,
                'drop_last': False,
                'persistent_workers': True,
            }
        elif use_accelerator == 'cpu':
            print('Using CPU for training')
            dataloader_args = {
                'batch_size': model.batch_size,
                'shuffle': False,
                'collate_fn': model._batch_collate_fn if not avoid_timeseries else custom_collate,
                'num_workers': 4,  # tune to your CPU cores
                'pin_memory': False,
                'prefetch_factor': 2,
                'drop_last': False,
                'persistent_workers': False,  # True,
            }
        else:
            raise ValueError(f"Invalid use_accelerator: {use_accelerator}. Choose 'gpu' or 'cpu'.")

        dataloader_args['pin_memory_device'] = 'cpu' if use_accelerator == 'cpu' else 'cuda'
        if avoid_timeseries:
            if getting_folders_from_outside:
                all_x_paths = []
                all_y_paths = []
                all_mf_paths = []
                for folder in paths:
                    for filename in os.listdir(folder):
                        file_path = os.path.join(folder, filename)
                        if filename.startswith('x_') and filename.endswith('.npy'):
                            all_x_paths.append(file_path)
                        elif filename.startswith('y_') and filename.endswith('.npy'):
                            all_y_paths.append(file_path)
                        elif filename.startswith('mf_') and filename.endswith('.npy'):
                            all_mf_paths.append(file_path)

                x_paths = all_x_paths
                y_paths = all_y_paths
                mf_paths = all_mf_paths

            train_dataset, train_dataloader, next_start_idx, total_samples_loaded, ratio_mem_used = prepare_train_dataset_and_dataloader_from_custom_samples_stored(
                x_samples_paths=x_paths,
                y_samples_paths=y_paths,
                mf_samples_paths=mf_paths,
                device_memory_to_account=torch.device('cuda' if use_accelerator == 'gpu' else 'cpu'),
                limiter=0.6,
                dataloader_args=dataloader_args,
                x_as_static=x_as_static,

            )
            print(f'GOT CUSTOM DATASET')

        else:
            if not getting_folders_from_outside:
                new_file_names_x, new_file_names_y, len_of_timeseries_objects = convert_train_data_to_timeseries(
                    x_paths, y_paths, mf_paths, convert_to_32=use_accelerator == 'gpu', save_to_new_folder=True)
                train_dataset, train_dataloader, end_idx, len_of_timeseries_objects = prepare_train_dataset_and_dataloader_from_stored_timeseries(
                    past_covariates_series_paths=new_file_names_x,
                    target_series_paths=new_file_names_y,
                    dataset_creation_function=model._build_train_dataset,
                    device_memory_to_account=torch.device('cuda' if use_accelerator == 'gpu' else 'cpu'),
                    limiter=0.6,
                    dataloader_args=dataloader_args,
                    dynamic_dataset=False,
                    torch_or_darts_dataset='darts'
                )
                print(f'GOT NORMAL TIMESERIES')

                if end_idx != -1:
                    raise ValueError(
                        f'Failed to load all data to {use_accelerator} due to insufficient memory. Gonna continue with custom loops...')

            else:
                all_datasets = []
                total_len = 0
                total_limiter = 0.75
                added_weight_till_now = 0
                # pbar_for_loading = TODO
                for folder in paths:
                    print(f'for folder : {folder}')
                    all_x_paths = []
                    all_y_paths = []
                    all_mf_paths = []

                    # Collect all npy files by type
                    for filename in os.listdir(folder):
                        file_path = os.path.join(folder, filename)
                        if filename.startswith('x_') and filename.endswith('.npy'):
                            all_x_paths.append(file_path)
                        elif filename.startswith('y_') and filename.endswith('.npy'):
                            all_y_paths.append(file_path)
                        elif filename.startswith('mf_') and filename.endswith('.npy'):
                            all_mf_paths.append(file_path)
                    print(f'detected: {len(all_x_paths)} X, {len(all_y_paths)} Y, {len(all_mf_paths)} MF files')

                    new_file_names_x, new_file_names_y, len_of_timeseries_objects = convert_train_data_to_timeseries(
                        all_x_paths, all_y_paths, all_mf_paths, convert_to_32=use_accelerator == 'gpu',
                        save_to_new_folder=True, grouping_params=x_as_static)
                    print(
                        f'allegedly converted to timeseries, now preparing dataset\n\tTotal space consumed:{added_weight_till_now} out of {total_limiter}\n\tNew file names: {new_file_names_x}...\n\tNew Y file names: {new_file_names_y}...')
                    if total_limiter - added_weight_till_now < 0.01:
                        raise ValueError(
                            f'Insufficient memory to load more data to {use_accelerator}. Stopping further loading.')
                    train_dataset, train_dataloader, end_idx, len_of_timeseries_objects, added_weight = prepare_train_dataset_and_dataloader_from_stored_timeseries(
                        past_covariates_series_paths=new_file_names_x,
                        target_series_paths=new_file_names_y,
                        dataset_creation_function=model._build_train_dataset,
                        device_memory_to_account=torch.device('cuda' if use_accelerator == 'gpu' else 'cpu'),
                        limiter=total_limiter - added_weight_till_now,
                        dataloader_args=dataloader_args,
                        dynamic_dataset=False,
                        torch_or_darts_dataset='darts'
                    )
                    print(f'GOT NORMAL TIMESERIES')

                    if end_idx != -1:
                        raise ValueError(
                            f'Failed to load all data to {use_accelerator} due to insufficient memory. Gonna continue with custom loops...')
                    added_weight_till_now += added_weight
                    print(f'total space consumed till now is {added_weight_till_now} out of {total_limiter}')
                    all_datasets.append(train_dataset)
                    total_len += len_of_timeseries_objects

        if getting_folders_from_outside and not avoid_timeseries:
            train_dataset = ConcatDataset(all_datasets)
            train_dataloader = DataLoader(train_dataset, **dataloader_args)

        start_time = time.time()
        if avoid_timeseries:
            total_samples = train_dataset.__len__()
        else:
            if getting_folders_from_outside:
                total_samples = total_len
            else:
                total_samples = len_of_timeseries_objects

        steps_per_epoch = int(np.ceil(total_samples / batch_size))
        try:
            custom_train_loss.set_steps_per_epoch(steps_per_epoch)
        except:
            printc(f'Custom train loss does not support set_steps_per_epoch method.', color='red')
        print(f'Steps per epoch set to {steps_per_epoch} for custom train loss because of total samples : {total_samples} and batch size: {model.batch_size}.')
        custom_train_loss.reset_call_count()
        trainer_kwargs = pl_trainer_stuff.copy()
        trainer_kwargs['precision'] = precision
        trainer_kwargs['max_epochs'] = 5

        if type(precision) != str:
            precision = str(precision)
        if '32' in precision or '64' in precision:
            print(f'With precision set to {precision}, we are gonna use normal darts functions')
            trainer_kwargs = pl_trainer_stuff.copy()
            trainer_kwargs['max_epochs'] = fall_back_epochs_for_all_data
            # usefull_callback = ProgressiveReloadCallback ()#EpochUpdateCallback()
            # if len(trainer_kwargs['callbacks']) >0:
            #     trainer_kwargs['callbacks'].append(usefull_callback)
            # else:
            #     trainer_kwargs['callbacks'] = [usefull_callback]

            pl_trainer = Trainer(**trainer_kwargs)
            # final_trainer = TrainerWrapper(pl_trainer)
            # final_trainer.reset_train_dataloader()
            print(f'Main train loop for {fall_back_epochs_for_all_data} epochs')
            # train_dataset.set_total_epochs(fall_back_epochs_for_all_data)
            # train_dataset.set_current_epoch(0)
            # if avoid_timeseries:
            #     dataset_to_use = train_dataset_no_timeseries
            # else:
            #     if getting_folders_from_outside:
            #         dataset_to_use = train_dataset_concated
            #     else:
            #         dataset_to_use = train_dataset

            dataset_to_use = train_dataset
            model.fit_from_dataset(
                train_dataset=dataset_to_use,
                val_dataset=None,
                trainer=pl_trainer,
                epochs=fall_back_epochs_for_all_data,
                verbose=True,
                dataloader_kwargs=dataloader_args,
            )
            end_time = time.time()
            print(activation.get_weights())
            print(f'Finished training on all data in {end_time - start_time:.2f} seconds.')
        elif '16' in precision:
            print(f'Darts functions don\'t support 16-bit precision, so we are gonna use custom training loop with autocast')
            start_time = time.time()
            # trainer_kwargs = pl_trainer_stuff.copy()
            # trainer_kwargs['precision'] = precision
            # trainer_kwargs['max_epochs'] = 5
            # trainer_kwargs['gradient_clip_val'] = 1
            #
            #
            # trainer_kwargs = pl_trainer_stuff.copy()
            # trainer_kwargs['max_epochs'] = fall_back_epochs_for_all_data
            print(f'Final fit on all data with custom loop')
            # nan_collbacl = NaNDetectionCallback()
            pl_trainer = Trainer(accelerator=use_accelerator, devices=1,
                                 precision=precision,
                                 max_epochs=5,
                                 enable_progress_bar=True, log_every_n_steps=50,
                                 detect_anomaly=False, )  # **trainer_kwargs)
            # if avoid_timeseries:
            #     dataset_to_use = train_dataset
            # else:
            #     if getting_folders_from_outside:
            #         dataset_to_use = all_datasets[0]
            #     else:
            #         dataset_to_use = train_dataset

            dataset_to_use = train_dataset

            model.fit_from_dataset(
                train_dataset=dataset_to_use,
                val_dataset=None,
                trainer=pl_trainer,
                epochs=fall_back_epochs_for_all_data,
                verbose=True,
                dataloader_kwargs=dataloader_args,
            )

            print(model.use_reversible_instance_norm)
            print(hasattr(model, 'use_reversible_instance_norm'))
            if hasattr(model, 'use_reversible_instance_norm'):
                print(model.use_reversible_instance_norm)

            model.model.train_criterion.reset_call_count()
            model.model.train_criterion.set_steps_per_epoch(steps_per_epoch)
            model1 = model.model
            model1 = LightningModuleWrapper(model1, overwrite=model.overwritten)
            # torch.compile(model1)
            pl_trainer = Trainer(accumulate_grad_batches=accumulate_grad_batches,
                                 accelerator=use_accelerator, devices=1,
                                 precision=precision,
                                 max_epochs=fall_back_epochs_for_all_data,
                                 enable_progress_bar=True, log_every_n_steps=50, )
            # callbacks=[nan_collbacl],)  # **trainer_kwargs)

            # train_dataset.set_total_epochs(fall_back_epochs_for_all_data)
            # train_dataset.set_current_epoch(0)
            dataloader_to_use = train_dataloader
            pl_trainer.fit(model1, dataloader_to_use)
            end_time = time.time()
            print(activation.get_weights())
            print(f'Finished training on all data in {end_time - start_time:.2f} seconds.')
            if ask_to_continue_training:
                response = input(f'Continue training? (YES/NO):')
                if response.strip().upper() == 'YES':
                    while True:
                        response = input(f'How many epochs: (integer):')
                        try:
                            extra_epochs = int(response.strip())
                            new_start_time = time.time()
                            #do something
                            pl_trainer.fit_loop.max_epochs+= extra_epochs
                            try:
                                model.model.train_criterion.set_new_total_epochs(pl_trainer.fit_loop.max_epochs)
                            except Exception as e:
                                print(f'TSMIXER: on continuing training more: {e}\nConsider using your TrainLoss through LCL to make this go away')
                            pl_trainer.fit(model1, dataloader_to_use,)
                            end_time = time.time()
                            print(f'Finished additional training on all data in {end_time - new_start_time:.2f} seconds.')
                        except Exception as e:
                            print(e)
                            break
                        response = input(f'Continue training? (YES/NO):')
                        if response.strip().upper() == 'NO':
                            break
        print(activation.get_weights())
        print(model.optimizer_kwargs)
        # cleanup_stored_files(x_paths, y_paths, mf_paths)
        obj = {
            'scaling_technique_used': scaling_method,
            'comment': f"Batch-trained model, robust scaling",
            'X_scaler': x_scaler,
            'Y_scaler': y_scaler,
            'MF_scaler': mf_scaler
        } if scale else {}
        if not using_entropy:
            return model, obj
        else:
            return model, obj, unique_value_lists #ce_unique_values

    #hard way...
    # --- Extract internal PyTorch Lightning Module ---
    pl_module = model.model

    # --- Instantiate PyTorch Lightning Trainer for subsequent incremental training ---

    logger = TensorBoardLogger("/TSMixerTrainLogs/tb_logs", name="my_model")
    loss_logger = TrainLossHistory(verbose) #IMPORTANT


    n_batches = len(x_paths)
    total_iterations = 20
    # --- Incremental training loop over remaining batches ---
    iteration = 0
    trainloss_batches = [float('inf')] * n_batches  # Initialize with large values

    if use_accelerator == 'gpu' and torch.cuda.is_available():

        print(f'Using GPU for training: {torch.cuda.get_device_name(0)}')
        print(f'Converting all to timeseries objects and moving to GPU')
        # --- Convert all batches to TimeSeries objects and move to GPU ---
        x_paths, y_paths = convert_train_data_to_timeseries(x_paths, y_paths, mf_paths)
        pl_module = LightningModuleWrapper(pl_module)  # Wrap it to ensure training_step is overridden
        def move_to_device(obj, device):
            """Recursively move tensors (and numpy arrays) in obj to device."""
            if torch.is_tensor(obj):
                return obj.to(device)
            elif isinstance(obj, np.ndarray):
                return torch.from_numpy(obj).float().to(device)
            elif isinstance(obj, (list, tuple)):
                return type(obj)(move_to_device(x, device) for x in obj)
            elif isinstance(obj, dict):
                return {k: move_to_device(v, device) for k, v in obj.items()}
            elif obj is None:
                return None
            else:
                return obj
        device = 'cuda'
        # --- Move model + criterion to device ---
        pl_module.to(device)
        try:
            activation.to(device)
        except Exception as e:
            print(e)

        if hasattr(pl_module, "criterion") and pl_module.criterion is not None:
            pl_module.criterion.to(device)
        if hasattr(pl_module, "train_criterion") and pl_module.train_criterion is not None:
            pl_module.train_criterion.to(device)
        if hasattr(pl_module, "val_criterion") and pl_module.val_criterion is not None:
            pl_module.val_criterion.to(device)
        # print(pl_module.named_parameters())
        # print("=== Checking model parameters ===")
        # for name, param in pl_module.named_parameters():
        #     print(name, param.device)
        #
        # print("=== Checking model buffers ===")
        # for name, buf in pl_module.named_buffers():
        #     print(name, buf.device)

        # --- Optimizer & scheduler only once ---
        opt_dict = pl_module.configure_optimizers()
        if isinstance(opt_dict, dict):
            optimizer = opt_dict["optimizer"]
            scheduler = opt_dict.get("lr_scheduler", None)
        else:
            optimizer = opt_dict
            scheduler = None

        if gpu_accelation_mode == 'custom_loop':

            compile_Start_time  = time.time()
            pl_module = torch.compile(pl_module)
            compile_time = time.time() - compile_Start_time
            print(f'Compilation took {compile_time:.2f} seconds')

            def load_pickles_to_gpu_chunk(x_paths, y_paths, device, start_idx=0, target_gpu_util=0.5):
                total_batches = len(x_paths)
                current_idx = start_idx

                max_mem = torch.cuda.get_device_properties(device).total_memory
                target_mem = max_mem * target_gpu_util

                loaded_past_covs = []
                loaded_train_series = []
                total_bytes = 0
                total_batches_loaded_this_time = 0

                while current_idx < total_batches:
                    past_cov_file_size = os.path.getsize(x_paths[current_idx])
                    train_series_file_size = os.path.getsize(y_paths[current_idx])
                    estimated_size = past_cov_file_size + train_series_file_size

                    if total_bytes + estimated_size > target_mem:
                        print(f"Reached target GPU memory usage of {target_mem} bytes (estimate): {total_bytes + estimated_size} bytes")
                        break

                    with open(x_paths[current_idx], 'rb') as fx, open(y_paths[current_idx], 'rb') as fy:
                        past_covariates = pickle.load(fx)  # loaded on CPU
                        train_series = pickle.load(fy)

                    loaded_past_covs.extend(past_covariates)
                    loaded_train_series.extend(train_series)

                    total_batches_loaded_this_time += 1


                    total_bytes += estimated_size
                    print(f'Another batch loaded, loaded till now: {total_batches_loaded_this_time}, total size: {total_bytes} bytes')
                    current_idx += 1

                    del past_covariates, train_series
                    gc.collect()

                return loaded_past_covs, loaded_train_series, current_idx

            # Example of training loop integrating above loader
            max_records = total_iterations * (n_batches + 1) + 1
            iter_log = torch.zeros(max_records, dtype=torch.int32, device=device)
            batch_start_log = torch.zeros(max_records, dtype=torch.int32, device=device)
            batch_end_log = torch.zeros(max_records, dtype=torch.int32, device=device)
            avg_loss_log = torch.full((max_records,), float('inf'), dtype=torch.float32, device=device)
            last_loss_log = torch.full((max_records,), float('inf'), dtype=torch.float32, device=device)
            train_time_log = torch.zeros(max_records, dtype=torch.float32, device=device)
            activation_weights_log = [None] * max_records

            device = torch.device('cuda')
            record_idx = 0
            iteration = 0
            max_records = total_iterations * (n_batches + 1) + 1
            all_time = time.time()
            while iteration < total_iterations:
                iteration += 1
                start_idx = 0
                this_iters_time = time.time()
                pbar = tqdm(total=n_batches, desc=f"Iteration {iteration} (Chunks may have different sizes)",
                            unit="batch")
                iteration_start_idx = record_idx

                while start_idx < n_batches:
                    load_start = time.time()
                    # 1. Load pickled timeseries chunk onto CPU
                    past_cov_cpu, train_series_cpu, next_idx = load_pickles_to_gpu_chunk(
                        x_paths, y_paths, device=device, start_idx=start_idx, target_gpu_util=0.5
                    )
                    start_batch = start_idx + 1
                    end_batch = next_idx
                    start_idx = next_idx
                    print(f"Loaded chunk batches {start_batch} to {end_batch} onto CPU")

                    # 2. Build Darts training dataset from chunk timeseries on CPU
                    train_dataset = model._build_train_dataset(
                        series=train_series_cpu,
                        past_covariates=past_cov_cpu,
                        future_covariates=None,
                        sample_weight=None,
                        max_samples_per_ts=None
                    )
                    train_dataloader = torch.utils.data.DataLoader(
                        train_dataset,
                        batch_size=model.batch_size,
                        shuffle=True,
                        collate_fn=model._batch_collate_fn,
                        num_workers=0,
                    )

                    def sanitize_batch(batch, idx):
                        """
                        Recursively sanitize batch elements (tensors, arrays, nested tuples or lists).
                        This replaces your previous sanitize_sample but adapted for batches.
                        """
                        allowed_types = (torch.Tensor, float, int, type(None), np.ndarray)
                        sanitized = []

                        for x in batch:
                            if isinstance(x, allowed_types):
                                if torch.is_tensor(x):
                                    sanitized.append(x.cpu())
                                elif isinstance(x, np.ndarray):
                                    sanitized.append(torch.tensor(x))
                                else:
                                    sanitized.append(x)
                            elif isinstance(x, (list, tuple)):
                                sanitized.append(tuple(sanitize_batch(x, idx)))
                            elif isinstance(x, dict):
                                # If batch element is dict, sanitize values recursively and keep keys
                                sanitized_dict = {k: sanitize_batch((v,), idx)[0] for k, v in x.items()}
                                sanitized.append(sanitized_dict)
                            else:
                                print(f"Skipping unsupported sample element of type {type(x)} in batch {idx}")
                        return tuple(sanitized)

                    # 3. Iterate dataset and save each sample tensor to disk
                    chunk_dir = f"chunk_{start_batch}_{end_batch}_samples"
                    os.makedirs(chunk_dir, exist_ok=True)
                    print(f"Saving {len(train_dataloader)} samples for current chunk to disk...")
                    all_types_with_idxs = []
                    for batch_idx, batch in tqdm(enumerate(train_dataloader), desc="Saving dataloader batches"):
                        if batch is None:
                            continue
                        batch_clean = sanitize_batch(batch, batch_idx)
                        all_types_with_idxs.append((type(batch_clean), batch_idx))
                        # Make sure all tensors are on CPU before saving
                        batch_cpu = tuple(x.cpu() if torch.is_tensor(x) else x for x in batch_clean)
                        torch.save(batch_cpu, os.path.join(chunk_dir, f"batch_{batch_idx}.pt"))

                    #print all unique types we stored and ho wmany of each using the count on idxs
                    # Extract types only from (type, idx) pairs
                    all_types = [t for t, idx in all_types_with_idxs]
                    # Count occurrences of each type
                    unique_types_counts = Counter(all_types)
                    # Print the counts
                    for t, count in unique_types_counts.items():
                        print(f"Type {t} stored {count} times")

                    print(f"Stored {len(train_dataset)} batches in {chunk_dir} with types: {dict(unique_types_counts)}")
                    load_time = time.time() - load_start
                    pbar.set_description(f"Iteration {iteration} | Chunk load time: {load_time:.2f}s")

                    # 4. Load saved samples from disk to GPU memory
                    print(f"Loading samples from {chunk_dir} into GPU memory...")
                    gpu_batches = []
                    sample_files = sorted([os.path.join(chunk_dir, f) for f in os.listdir(chunk_dir) if f.endswith('.pt')])
                    for fpath in tqdm(sample_files, desc="Loading batches to GPU"):
                        batch = torch.load(fpath, map_location=device)
                        gpu_batches.append(batch)
                        devices = [x.device for x in batch if torch.is_tensor(x)]
                        print(f"Loaded {os.path.basename(fpath)} with devices {devices}")

                    # 5. Delete the chunk directory to clear disk space
                    print(f"Deleting sample directory {chunk_dir} to free disk space...")
                    shutil.rmtree(chunk_dir)
                    print(f"Deleted directory {chunk_dir}")

                    # 6. Training loop on fully GPU-resident batches, no device moves
                    loss_sum = 0
                    loss_count = 0
                    start_time = time.time()
                    # pbar_train = tqdm(range(dedicated_epochs), desc=f"Training on chunk {start_batch}-{end_batch}", unit="epoch")
                    for epoch in range(dedicated_epochs):
                        for batch_idx, batch in enumerate(gpu_batches):
                            optimizer.zero_grad()
                            loss = pl_module.training_step(batch, batch_idx)
                            loss_detached = loss.detach()
                            loss_sum += loss_detached.item()
                            loss_count += 1
                            loss.backward()
                            optimizer.step()
                            if scheduler:
                                scheduler.step()
                        # pbar_train.set_postfix(loss=f"lastEpochsLoss: {loss_detached.item():.6f}")
                        # pbar_train.update(1)

                    iter_log[record_idx] = iteration
                    batch_start_log[record_idx] = start_batch
                    batch_end_log[record_idx] = end_batch
                    avg_loss_log[record_idx] = loss_sum / loss_count if loss_count > 0 else float('inf')
                    last_loss_log[record_idx] = loss_detached
                    train_time_log[record_idx] = time.time() - start_time

                    record_idx += 1
                    elapsed = time.time() - start_time
                    pbar.set_description(f"Iteration {iteration} | Last Chunk Time: {elapsed:.2f}s")
                    pbar.update(end_batch - start_batch + 1)

                    # Optional early stop condition
                    if torch.all(avg_loss_log[iteration_start_idx:record_idx] < 0.01):
                        print(f"Early stopping iteration {iteration} at chunk with losses below threshold")
                        break

                    # Cleanup GPU memory before next chunk
                    del gpu_batches
                    torch.cuda.empty_cache()
                    gc.collect()

                total_time = time.time()-this_iters_time
                pbar.set_description(f"Iteration {iteration} | Total Iter Time: {total_time:.2f}s")
                pbar.close()

            print("Training completed")

            # Save logs to DataFrame as before
            logged_iters = iter_log[:record_idx].cpu().numpy()
            logged_batch_starts = batch_start_log[:record_idx].cpu().numpy()
            logged_batch_ends = batch_end_log[:record_idx].cpu().numpy()
            batch_ranges = [f"{start}-{end}" for start, end in zip(logged_batch_starts, logged_batch_ends)]
            logged_avg_loss = avg_loss_log[:record_idx].cpu().numpy()
            logged_last_loss = last_loss_log[:record_idx].cpu().numpy()
            logged_times = train_time_log[:record_idx].cpu().numpy()
            filtered_activation_weights = [w for w in activation_weights_log[:record_idx] if w is not None]

            df_logs = pd.DataFrame({
                "iteration": logged_iters,
                "batch_start": logged_batch_starts,
                "batch_end": logged_batch_ends,
                "batch_range": batch_ranges,
                "avg_loss": logged_avg_loss,
                "last_loss": logged_last_loss,
                "train_time": logged_times,
                "activation_weights": pd.Series(
                    filtered_activation_weights + [None] * (len(logged_iters) - len(filtered_activation_weights)))
            })
            df_logs.to_csv(custom_logger_name, index=False)
            print(f"Training logs saved to {custom_logger_name}")

        elif gpu_accelation_mode == '+=dedicated_epochs':
            # Create trainer ONCE, keep alive across all iterations
            pl_trainer = pl.Trainer(
                max_epochs=dedicated_epochs,
                accelerator='cuda',
                devices=1,
                gradient_clip_val=1.0,
                precision="16-mixed",  # mixed precision for speedup
                deterministic=False,
                callbacks=[loss_logger],
                enable_checkpointing=False,
                logger=logger,
            )
            iteration = 0
            trainloss_batches = []
            while iteration < total_iterations:
                iteration += 1
                print(f"\nStarting training iteration {iteration}/{total_iterations}")
                pbar = tqdm(range(0, n_batches, batch_training_chunk_size),
                            desc=f"Batch-training TSMixer, iteration: {iteration}", unit="batch")
                for idx, start in enumerate(pbar):
                    # Load batch chunk
                    X_list, Y_list, MF_list = [], [], []
                    for i in range(start, min(start + batch_training_chunk_size, n_batches)):
                        X_list.append(np.load(x_paths[i]))
                        Y_list.append(np.load(y_paths[i]))
                        if mf_paths is not None:
                            MF_list.append(np.load(mf_paths[i]))
                    X_chunk = np.concatenate(X_list, axis=0)
                    Y_chunk = np.concatenate(Y_list, axis=0)
                    MF_chunk = np.concatenate(MF_list, axis=0) if (mf_paths is not None and len(MF_list) > 0) else None

                    past_covariates, train_series = DataPreparation.prepare_timeseries_without_scaling(
                        X_data=X_chunk, Y_data=Y_chunk, Meta_Features=MF_chunk)

                    train_dataset = model._build_train_dataset(
                        series=train_series,
                        past_covariates=past_covariates,
                        future_covariates=None,
                        sample_weight=None,
                        max_samples_per_ts=None
                    )

                    train_dataloader = DataLoader(
                        train_dataset,
                        batch_size=model.batch_size,
                        shuffle=False,
                        num_workers=0,
                        collate_fn=model._batch_collate_fn
                    )

                    if custom_train_loss is not None:
                        try:
                            total_samples = X_chunk.shape[0]
                            steps_per_epoch = int(np.ceil(total_samples / batch_size))
                            pl_module.train_criterion.set_steps_per_epoch(steps_per_epoch)
                        except Exception as e:
                            # loggerTXT.log_extr(f'Error setting steps_per_epoch: {e}')
                            print(f'Error setting steps_per_epoch: {e}')

                    start_time = time.time()
                    pl_trainer.fit_loop.max_epochs += dedicated_epochs
                    pl_trainer.fit(pl_module, train_dataloaders=train_dataloader, ckpt_path=None)
                    train_loss = pl_trainer.callback_metrics.get('train_loss')
                    avg_loss, last_loss = loss_logger.previous_sessions_avg_last[-1] if loss_logger.previous_sessions_avg_last else (None, None)

                    batch_index = start // batch_training_chunk_size
                    if batch_index < len(trainloss_batches):
                        trainloss_batches[batch_index] = train_loss.item() if train_loss is not None else float('inf')
                    else:
                        trainloss_batches.append(train_loss.item() if train_loss is not None else float('inf'))
                    # loggerTXT.log_extr(f'pass {iteration} out of {total_iterations}')
                    # loggerTXT.new_batch(start)
                    # loggerTXT.log_train_loss(epochs_used=dedicated_epochs, avg_loss=avg_loss, last_loss=train_loss)
                    # if isinstance(activation, LinearCombinationActivators):
                    #     loggerTXT.just_log(f'\t\tCurrent activation weights: {activation.get_weights()}')
                    #
                    # loggerTXT.just_log(f'Batch Train Time: {time.time() - start_time:.2f} seconds')
                    loggerCSV.add_row(iteration=iteration, batches=f'{start}-->{min(start + batch_training_chunk_size, n_batches)}', avg_loss=avg_loss, last_loss=last_loss, activation_weights=activation.get_weights() if isinstance(activation, LinearCombinationActivators) else None, train_time=time.time() - start_time)

                if all(loss < 0.01 for loss in trainloss_batches):
                    print(f"\nAll batches achieved train loss under 0.01 after {iteration} iterations.")
                    break
            else:
                print(f"\nReached max iterations ({total_iterations}) without all batches under 0.01 loss.")
    else:
        print(f'Using CPU for training, this will be slower than GPU.')
        # Calculate total number of samples across all batches
        while iteration < total_iterations:
            iteration += 1
            print(f"\nStarting training iteration {iteration}/{total_iterations}")
            pbar = tqdm(range(0, n_batches, batch_training_chunk_size),
                        desc=f"Batch-training TSMixer, iteration: {iteration}", unit="batch")

            for idx, start in enumerate(pbar):
                X_list, Y_list, MF_list = [], [], []
                for i in range(start, min(start + batch_training_chunk_size, n_batches)):
                    X_list.append(np.load(x_paths[i]))
                    Y_list.append(np.load(y_paths[i]))
                    if mf_paths is not None:
                        MF_list.append(np.load(mf_paths[i]))



                X_chunk = np.concatenate(X_list, axis=0)
                Y_chunk = np.concatenate(Y_list, axis=0)
                MF_chunk = np.concatenate(MF_list, axis=0) if mf_paths is not None and len(MF_list) > 0 else None



                past_covariates, train_series = DataPreparation.prepare_timeseries_without_scaling(
                    X_data=X_chunk, Y_data=Y_chunk, Meta_Features=MF_chunk)
                # loggerTXT.log_extr(
                #     mssg=f'X,Y,MG shape are: {X_chunk.shape}, {Y_chunk.shape}, {MF_chunk.shape if MF_chunk is not None else "None"}')

                train_dataset = model._build_train_dataset(
                    series=train_series,
                    past_covariates=past_covariates,
                    future_covariates=None,
                    sample_weight=None,
                    max_samples_per_ts=None
                )
                train_dataloader = DataLoader(
                    train_dataset,
                    batch_size=model.batch_size,
                    shuffle=False,
                    num_workers=0,
                    collate_fn=model._batch_collate_fn
                )


                # pl_trainer = pl.Trainer(
                #     max_epochs=dedicated_epochs,
                #     accelerator='auto',
                #     devices='auto',
                #     callbacks=[loss_logger],
                #     enable_checkpointing=False,
                #     logger=logger,
                # )
                # print_device_callback = PrintDeviceCallback()
                start_time = time.time()
                pl_trainer = pl.Trainer(
                    max_epochs=dedicated_epochs,
                    accelerator='cuda',
                    devices=1,
                    # precision='16-mixed',
                    callbacks=[loss_logger],#, print_device_callback],
                    enable_checkpointing=False,
                    logger=logger,
                )
                if custom_train_loss is not None:
                    try:
                        total_samples = X_chunk.shape[0]
                        steps_per_epoch = int(np.ceil(total_samples / batch_size))
                        # pl_module.train_criterion.reset_call_count()
                        pl_module.train_criterion.set_steps_per_epoch(steps_per_epoch)
                    except:
                        print("Error setting steps_per_epoch in custom train loss. Continuing without it.")
                        # loggerTXT.log_extr('Error setting steps_per_epoch in custom train loss. Continuing without it.')

                pl_trainer.fit(pl_module, train_dataloader)
                # Get last train loss for this batch
                train_loss = pl_trainer.callback_metrics.get('train_loss')
                avg_loss, last_loss = loss_logger.previous_sessions_avg_last[-1] if loss_logger.previous_sessions_avg_last else (None, None)

                # Update the train loss for current batch index
                # Assuming batches are processed sequentially and idx corresponds to batch index
                batch_index = start // batch_training_chunk_size
                # Keep trainloss_batches length consistent
                if batch_index < len(trainloss_batches):
                    trainloss_batches[batch_index] = train_loss.item() if train_loss is not None else float('inf')
                else:
                    # If batches processed in smaller chunks, append to list
                    trainloss_batches.append(train_loss.item() if train_loss is not None else float('inf'))

                # print(
                #     f"Training batch {start} completed. Last train loss: {train_loss:.6f}" if train_loss is not None else "No train_loss logged.")
                # loggerTXT.log_extr(f'pass {iteration} out of {total_iterations}')
                # loggerTXT.new_batch(start)
                # loggerTXT.log_train_loss(epochs_used=dedicated_epochs, avg_loss=avg_loss, last_loss=train_loss)
                # if isinstance(activation, LinearCombinationActivators):
                #     current_weights = activation.get_weights()
                #     # print(f"Current activation weights: {current_weights}")
                #     loggerTXT.just_log(f'\t\tCurrent activation weights: {current_weights}')
                # loggerTXT.just_log(f'Batch Train Time: {time.time() - start_time:.2f} seconds')
                loggerCSV.add_row(iteration=iteration, batches=f'{start}-->{min(start + batch_training_chunk_size, n_batches)}', avg_loss=avg_loss, last_loss=last_loss, activation_weights={'not logged yet':'not_logged_yet'}, train_time=time.time() - start_time)
            # After full iteration over all batches, check if all train losses < 0.01
            loggerCSV.add_row(iteration=iteration,
                              batches=f'{start}-->{min(start + batch_training_chunk_size, n_batches)}',
                              avg_loss=avg_loss, last_loss=last_loss,
                              activation_weights=activation.get_weights() if isinstance(activation, LinearCombinationActivators) else None,
                              train_time=0)

            if all(loss < 0.01 for loss in trainloss_batches):
                print(f"\nAll batches achieved train loss under 0.01 after {iteration} iterations.")
                break
        else:
            # Executed if while loop did NOT break (i.e., max iterations reached)
            print(f"\nReached max iterations ({total_iterations}) without all batches under 0.01 loss.")

    # Final summary of losses per batch
    loggerCSV.save_to_csv()
    print("Train loss on each batch after training:")
    for i, loss in enumerate(trainloss_batches):
        print(f"Batch {i}: {loss:.6f}")

    cleanup_stored_files(x_paths, y_paths, mf_paths)
    model.model = pl_module  # Ensure the model's internal PL module is set correctly
    obj = {
        'scaling_technique_used': scaling_method,
        'comment': f"Batch-trained model, robust scaling",
        'X_scaler': x_scaler,
        'Y_scaler': y_scaler,
        'MF_scaler': mf_scaler
    }
    return model, obj


def create_weight_series_list(sample_weights, Y_data):
    """
    Convert per-sample weights to a list of TimeSeries objects matching train_series.

    Parameters:
    - sample_weights: np.ndarray, shape (n_samples,)
    - Y_data: np.ndarray, shape (n_samples, seq_len, target_dim) or (n_samples, seq_len)

    Returns:
    - weight_series_list: list of TimeSeries, length n_samples
    """
    if not isinstance(Y_data, np.ndarray):
        Y_data = np.array(Y_data)
    n_samples = Y_data.shape[0]
    seq_len = Y_data.shape[1]
    target_dim = Y_data.shape[2] if Y_data.ndim == 3 else 1

    weight_series_list = []

    for i in range(n_samples):
        # Broadcast sample weight to full sequence length and target dim
        if target_dim == 1:
            weights_i = np.full((seq_len,), sample_weights[i])
        else:
            weights_i = np.full((seq_len, target_dim), sample_weights[i])
        ts = TimeSeries.from_values(weights_i)
        weight_series_list.append(ts)

    return weight_series_list





def decode_model_output(raw_pred, ce_mask, unique_value_lists, y_scaler=None):
    """
    raw_pred: nested list / np array / tensor-like containing ONE prediction.
              Expected shape something like [[[v1, v2, v3, ...]]]
    ce_mask: list[bool]  length = num_targets
    unique_value_lists: list[list] only for CE targets, in CE-order

    Returns final decoded targets:
      [reg_value, ce_value, reg_value, ...]
    """

    # print("\n=== decode_model_output DEBUG ===")
    # print("raw_pred type:", type(raw_pred))

    # ----------------------------------------------------------
    # (1) Convert everything to a Python list
    # ----------------------------------------------------------
    if isinstance(raw_pred, np.ndarray):
        x = raw_pred.tolist()
    elif hasattr(raw_pred, 'detach'):  # torch Tensor
        x = raw_pred.detach().cpu().tolist()
    else:
        x = raw_pred

    # print("initial as list:", x)

    # ----------------------------------------------------------
    # (2) Remove nesting until we get a 1D list
    # ----------------------------------------------------------
    while isinstance(x, (list, tuple)) and len(x) == 1:
        x = x[0]

    # print("flattened:", x)

    # Flatten fully if needed
    flat = []
    for item in x:
        if isinstance(item, (list, tuple)) and len(item) == 1:
            flat.append(item[0])
        else:
            flat.append(item)

    while any(isinstance(el, (list, tuple)) for el in flat):
        tmp = []
        for el in flat:
            if isinstance(el, (list, tuple)):
                tmp.extend(el)
            else:
                tmp.append(el)
        flat = tmp

    # print("fully flattened:", flat)

    # ----------------------------------------------------------
    # (3) Iterate through targets and decode CE/REG
    # ----------------------------------------------------------
    final_outputs = []
    pos = 0
    ce_i = 0

    for t, is_ce in enumerate(ce_mask):
        if is_ce:
            n_classes = len(unique_value_lists[ce_i])
            logits = flat[pos:pos + n_classes]

            print(f"[Target {t} CE] logits = {logits}")

            if len(logits) < n_classes:
                raise ValueError(
                    f"Not enough logits for CE target {t}: "
                    f"expected {n_classes}, got {len(logits)}"
                )

            # ------------------------------------------------------
            # Use real pytorch softmax
            # ------------------------------------------------------
            logits_tensor = torch.tensor(logits, dtype=torch.float32)
            probs_tensor = torch.softmax(logits_tensor, dim=0)
            probs = probs_tensor.cpu().numpy()

            idx = int(np.argmax(probs))
            chosen_value = unique_value_lists[ce_i][idx]

            print(f"[Target {t} CE] softmax probs = {probs.tolist()}")
            print(f"[Target {t} CE] selected index = {idx} → value = {chosen_value}")

            final_outputs.append(chosen_value)

            pos += n_classes
            ce_i += 1

        else:
            if pos >= len(flat):
                raise ValueError(
                    f"Not enough values for REG target {t}, pos={pos}"
                )

            reg_value = float(flat[pos])
            print(f"[Target {t} REG] value = {reg_value}")

            final_outputs.append(reg_value)
            pos += 1

    # print("=== decode_model_output DONE ===\n")
    if y_scaler is not None:
        reg_values = [final_outputs[i] for i in range(len(final_outputs)) if not ce_mask[i]]
        reg_values_unscaled = y_scaler.inverse_transform(np.array(reg_values))
        #give back the unscaled values into final outputs
        starting_idx = 0
        for idx,x in enumerate(final_outputs):
            if not ce_mask[idx]:
                final_outputs[idx] = reg_values_unscaled[starting_idx]
                starting_idx += 1


    return final_outputs

def check_nan_inf(df):
    # Iterate through the DataFrame with index
    for row in range(df.shape[0]):
        for col in range(df.shape[1]):
            # Check for NaN values
            if pd.isna(df.iat[row, col]):
                print(f'NaN found at row {row}, column {df.columns[col]}')
            # Check for Inf and -Inf values
            if np.isinf(df.iat[row, col]):
                print(f'Inf found at row {row}, column {df.columns[col]}')

def predict_no_timeseries(
        df,
        model,
        window_size,
        scaler_obj,
        used_meta_features,
        columns_to_drop,
        meta_features_for_this_sample=None,
        output_chunk=1,
        using_entropy=False,
        ce_mask=None,
        unique_values_for_each_target=None,
        x_as_static=None,
    ):
    # try:
        # print(f'with output chunk: {output_chunk}')
        # Prepare input features
        x_scaler = scaler_obj['X_scaler']
        if used_meta_features:
            mf_scaler = scaler_obj['MF_scaler']
            meta_features_for_this_sample = np.array(meta_features_for_this_sample)


        df = df.iloc[-window_size:].copy()
        features_df = df.drop(columns=columns_to_drop, errors='ignore')

        features_names_as_are = features_df.columns.tolist()
        features_indices_as_are = list(range(len(features_names_as_are)))


        check_nan_inf(features_df)
        features = features_df.values.astype(np.float32)
        # features is a 2D numpy array of shape (T, F)


        if x_as_static is not None and len(x_as_static) > 0:
            if isinstance(x_as_static[0], str):
                # convert feature names to indices
                x_as_static_indices = []
                for feature_name in x_as_static:
                    if feature_name in features_names_as_are:
                        idx = features_names_as_are.index(feature_name)
                        x_as_static_indices.append(idx)
                        print(f'Feature name "{feature_name}" mapped to index {idx} as static.')
                    else:
                        print(f'Warning: feature name "{feature_name}" not found in features. Ignoring.')
                x_as_static = x_as_static_indices
            print(f'X as static: {x_as_static}')

            # dynamic columns = all except static
            dyn_cols = [i for i in range(features.shape[1]) if i not in x_as_static]
            print(f'Dyn cols: {dyn_cols}')
            static_cols = x_as_static

            # extract parts
            X_dyn = features[:, dyn_cols]
            X_static = features[:, static_cols] if len(static_cols) > 0 else None

            # --- SCALE ONLY DYNAMIC ---
            # IMPORTANT: scaler will flatten if needed,
            # but will return the correct shape (T, dyn_features)
            X_dyn_scaled = x_scaler.transform(X_dyn)

            # --- REASSEMBLE FULL MATRIX ---
            X_scaled = np.zeros_like(features, dtype=np.float32)

            # put dynamic back
            X_scaled[:, dyn_cols] = X_dyn_scaled

            # put static back (unmodified)
            if X_static is not None:
                X_scaled[:, static_cols] = X_static

            features_scaled = X_scaled

        else:
            # no static: scale entire matrix normally
            features_scaled = x_scaler.transform(features)

        try:
            if used_meta_features:
                meta_features_for_this_sample = meta_features_for_this_sample.astype(np.float32)
                if np.any(np.isnan(meta_features_for_this_sample)) or np.any(np.isinf(meta_features_for_this_sample)):
                    print(f"Warning: meta features contain NaN or Inf:\n{meta_features_for_this_sample}")
                    return None
                meta_scaled = mf_scaler.transform(meta_features_for_this_sample.reshape(1, -1))
            else:
                meta_scaled = None
        except Exception as e:
            print(e)
            return None

        if np.any(np.isnan(features_scaled)) or np.any(np.isinf(features_scaled)):
            print("Warning: features_scaled contains NaN or Inf")
            return None

        predict_dataset = CustomArrayDataset(x_array=[features_scaled], mf_array=[meta_scaled], set_for_predicting=True, x_as_static=x_as_static,)
        prediction = model.predict(n=output_chunk, custom_dataset=predict_dataset)
        #TODO: add unscale if y was scaled
        if using_entropy:
            prediction = decode_model_output(raw_pred=prediction,
                                              ce_mask=ce_mask,
                                              unique_value_lists=unique_values_for_each_target,
                                              y_scaler=scaler_obj.get('Y_scaler', None))
        # exit(f'final prediction is: {prediction}')
        return prediction

    # except Exception as e:
    #     print(f'Tsmixer.Predict_no_timeseries caught :{e}, returning None')
    #     return None




def predict(df,
            model,
            window_size,
            scaler_obj,
            used_meta_features,
            columns_to_drop,
            target_columns,
            output_chunk=1,
            meta_features_for_this_sample=None,
            x_as_static=[],
            custom_y_targets=False,
            using_entropy=False,
            ce_mask=None,
            unique_values_for_each_target=None):


    if custom_y_targets:
        return predict_no_timeseries(
            df=df,
            model=model,
            window_size=window_size,
            scaler_obj=scaler_obj,
            used_meta_features=used_meta_features,
            columns_to_drop=columns_to_drop,
            meta_features_for_this_sample=meta_features_for_this_sample,
            output_chunk=output_chunk,
            using_entropy=using_entropy,
            ce_mask=ce_mask,
            unique_values_for_each_target=unique_values_for_each_target,
            x_as_static=x_as_static,
        )

    try:
        # print(f'X sample received:\n{df}')
        x_scaler = scaler_obj['X_scaler']
        y_scaler = scaler_obj['Y_scaler']
        if used_meta_features:
            mf_scaler = scaler_obj['MF_scaler']
            meta_features_for_this_sample = np.array(meta_features_for_this_sample)

        df = df.iloc[-window_size:].copy()

        all_y_parameters = [df[target].values.tolist() for target in target_columns]
        y_ext_sample = []
        for k in range(len(all_y_parameters[0])):
            y_ext_sample.append([all_y_parameters[j][k] for j in range(len(all_y_parameters))])

        y_series = np.array(y_ext_sample)
        y_series = y_series.astype(np.float32)
        print(f'prepared y series in predict:\n{y_series}')
        features_df = df.drop(columns=columns_to_drop + target_columns, errors='ignore')
        check_nan_inf(features_df)

        # Scale X features
        features = features_df.values
        features = features.astype(np.float32)
        if x_as_static is not None and len(x_as_static) > 0:

            # dynamic columns = all except static
            dyn_cols = [i for i in range(features.shape[1]) if i not in x_as_static]
            static_cols = x_as_static

            # extract parts
            X_dyn = features[:, dyn_cols]
            X_static = features[:, static_cols] if len(static_cols) > 0 else None

            # --- SCALE ONLY DYNAMIC ---
            # IMPORTANT: scaler will flatten if needed,
            # but will return the correct shape (T, dyn_features)
            X_dyn_scaled = x_scaler.transform(X_dyn)

            # --- REASSEMBLE FULL MATRIX ---
            X_scaled = np.zeros_like(features, dtype=np.float32)

            # put dynamic back
            X_scaled[:, dyn_cols] = X_dyn_scaled

            # put static back (unmodified)
            if X_static is not None:
                X_scaled[:, static_cols] = X_static

            features_scaled = X_scaled

        else:
            # no static: scale entire matrix normally
            features_scaled = x_scaler.transform(features)

        # print(f'prepared x series in predict (after scale):\n{features_scaled}')

        # --- target scaling and padding logic ---
        if len(target_columns) == 1:
            # print(f'one target')
            # Single target
            y_series = y_series.flatten()  # shape: (window_size,)
            # Append dummy zeros *before* scaling to match scaler's expected input length
            dummy_zeros = np.zeros(output_chunk)
            extended_pct_changes = np.concatenate([y_series, dummy_zeros])  # shape: (window_size + output_chunk_length,)
            # print(f'extended y series : {extended_pct_changes}')
            if y_scaler is not None:
                extended_pct_changes_reshaped = extended_pct_changes.reshape(1,-1)  # shape: (1, window_size + output_chunk_length)
                extended_pct_changes_scaled = y_scaler.transform(extended_pct_changes_reshaped)  # shape: (1, window_size + output_chunk_length)
                # Reshape back to time series shape for model input
                scaled_input = extended_pct_changes_scaled.reshape(-1,1)  # (window_size + output_chunk_length, 1)
            else:
                scaled_input = extended_pct_changes
            scaled_input = scaled_input[:-output_chunk]
            # print(f'final scaled input: {scaled_input} and {len(scaled_input)}')

        else:
            # Multi target
            if y_scaler is not None:
                pct_changes_scaled = y_scaler.transform(y_series)
            else:
                pct_changes_scaled = y_series
            scaled_input = pct_changes_scaled



        # --- pad past_covariates to length window_size + output_chunk ---


        if used_meta_features:
            meta_features_for_this_sample = meta_features_for_this_sample.astype(np.float32)
            if any(np.isnan(x) for x in meta_features_for_this_sample):
                # print(f'Found nan in meta features: {meta_features_for_this_sample}')
                return None
            meta_scaled = mf_scaler.transform(meta_features_for_this_sample.reshape(1, -1))

        if np.any(np.isnan(features_scaled)) or np.any(np.isinf(features_scaled)):
            print("Warning: features_scaled contains NaN or Inf")
            return None
        if used_meta_features:
            if np.any(np.isnan(meta_features_for_this_sample)) or np.any(np.isinf(meta_features_for_this_sample)):
                print("Warning: meta features contain NaN or Inf")
                return None

        past_covariates, target_series = DataPreparation.prepare_timeseries_without_scaling_with_groupping_params_single_oh_im_single_f_couples(
                        X_sample=features_scaled, Y_sample=scaled_input, MF_sample=meta_scaled if used_meta_features else None, groupping_params=x_as_static)

        past_covariates = past_covariates.astype(np.float32)
        target_series = target_series.astype(np.float32)

        pred_scaled = model.predict(n=output_chunk, series=target_series, past_covariates=past_covariates, verbose=0)
        # print(f' prediction scaled: {pred_scaled}')
        pred_vals = pred_scaled.values()
        pred_vals = np.squeeze(pred_vals)
        # if pred_vals.ndim == 1:
        #     pred_vals = pred_vals.reshape(1, -1)
        if pred_vals.ndim == 1:
            pred_vals = pred_vals.reshape(-1, 1)

        full_scaled = np.vstack([scaled_input, pred_vals])
        # print(f' old y seris and new output scaled (len: {len(full_scaled)}) is {full_scaled}')
        if y_scaler is not None:
            # print(f'unscaling')
            # print(f"full_scaled shape: {full_scaled.shape}")
            # print(f"full_scaled min/max: {full_scaled.min()}/{full_scaled.max()}")
            # print(
            #     f"Before inverse transform, scaler center_ min/max: {np.min(y_scaler.center_)}, {np.max(y_scaler.center_)}")
            # print(f"Before inverse transform, scaler scale_ min/max: {np.min(y_scaler.scale_)}, {np.max(y_scaler.scale_)}")
            # print(f"full_scaled shape: {full_scaled.shape}")
            # print(f"full_scaled sample data:\n{full_scaled[:5]}")

            # if len(target_columns) == 1:
            #     full_scaled = np.array(full_scaled)
            #     # if full_scaled.ndim == 1:
            #     #     full_scaled = full_scaled.reshape(-1, 1)  # (time_steps, 1)
            #     full_scaled = [x[0] for x in full_scaled]
            #     print(f'sending {full_scaled} for inverse transform')
            #     full_scaled = np.array(full_scaled)

                # full_scaled = np.array(full_scaled).reshape(-1, 1)  # shape (110, 1)
            # print(f"full_scaled shape before processing: {full_scaled.shape}")

            # Ensure full_scaled is numpy array with shape (110,) or (110,1)
            full_scaled = np.array(full_scaled)
            if full_scaled.ndim == 2 and full_scaled.shape[1] == 1:
                full_scaled = full_scaled.squeeze(axis=1)  # from (110,1) -> (110,)

            # print(f"full_scaled shape after squeeze: {full_scaled.shape}")
            # print("Center shape:", y_scaler.center_.shape)
            # print("Scale shape:", y_scaler.scale_.shape)
            # full_scaled = full_scaled.reshape(1, -1, 1)


            full_unscaled= y_scaler.inverse_transform(full_scaled)


        else:
            # print('no y scaler, skipping unscale')
            full_unscaled = full_scaled
        # print(f' full unscaled shape:{full_scaled.shape}')
        # Optionally return just the forecasted chunk instead of full sequence
        # e.g. return full_unscaled[-output_chunk:]
        if len(target_columns) == 1:
            # print(full_scaled.shape)
            if full_scaled.ndim==2:
                full_unscaled = full_scaled[0]
            elif full_scaled.ndim==3:
                full_unscaled = [x[0] for x in full_unscaled]
            else:
                full_unscaled = full_unscaled[-output_chunk:]
        else:
            full_unscaled = full_unscaled[-output_chunk:]
        # print(f'unscaled prediction (len: {len(full_unscaled)}) : {full_unscaled}')
        return full_unscaled
    except Exception as e:
        print(f'Tsmixer.Predict caught :{e}, returning None')
        return None

def predict_parallel(df,
            model,
            window_size,
            scaler_obj,
            used_meta_features,
            columns_to_drop,
            target_columns,
            output_chunk=1,
            meta_features_for_this_sample=None,
            groupping_params=[],
            total_parallel=8,
            custom_y_targets=False,
             using_entropy=False,
             ce_mask=None,
             unique_values_for_each_target=None
             ):
    printc(f'parallel predict is to be replaced with normal predict!', 'yellow')
# try:
    # print(f'X sample received:\n{df}')
    x_scaler = scaler_obj['X_scaler']
    y_scaler = scaler_obj['Y_scaler']
    if used_meta_features:
        mf_scaler = scaler_obj['MF_scaler']
        meta_features_for_this_sample = np.array(meta_features_for_this_sample)

    df = df.iloc[-window_size:].copy()
    target_columns =target_columns + [f'{col}_{df_id}' for df_id in range(total_parallel - 1) for col in
                                               target_columns]
    all_y_parameters = [df[target].values.tolist() for target in target_columns]
    y_ext_sample = []
    for k in range(len(all_y_parameters[0])):
        y_ext_sample.append([all_y_parameters[j][k] for j in range(len(all_y_parameters))])

    y_series = np.array(y_ext_sample)
    y_series = y_series.astype(np.float32)
    # print(f'prepared y series in predict:\n{y_series}')
    features_df = df.drop(columns=columns_to_drop + target_columns, errors='ignore')


    # Scale X features
    features = features_df.values
    features_scaled = x_scaler.transform(features)
    features_scaled = features_scaled.astype(np.float32)
    # print(f'prepared x series in predict (after scale):\n{features_scaled}')

    # --- target scaling and padding logic ---
    if len(target_columns) == 1:
        # print(f'one target')
        # Single target
        y_series = y_series.flatten()  # shape: (window_size,)
        # Append dummy zeros *before* scaling to match scaler's expected input length
        dummy_zeros = np.zeros(output_chunk)
        extended_pct_changes = np.concatenate([y_series, dummy_zeros])  # shape: (window_size + output_chunk_length,)
        # print(f'extended y series : {extended_pct_changes}')
        if y_scaler is not None:
            extended_pct_changes_reshaped = extended_pct_changes.reshape(1,-1)  # shape: (1, window_size + output_chunk_length)
            extended_pct_changes_scaled = y_scaler.transform(extended_pct_changes_reshaped)  # shape: (1, window_size + output_chunk_length)
            # Reshape back to time series shape for model input
            scaled_input = extended_pct_changes_scaled.reshape(-1,1)  # (window_size + output_chunk_length, 1)
        else:
            scaled_input = extended_pct_changes
        scaled_input = scaled_input[:-output_chunk]
        # print(f'final scaled input: {scaled_input} and {len(scaled_input)}')

    else:
        # Multi target
        if y_scaler is not None:
            pct_changes_scaled = y_scaler.transform(y_series)
        else:
            pct_changes_scaled = y_series
        scaled_input = pct_changes_scaled



    # --- pad past_covariates to length window_size + output_chunk ---


    if used_meta_features:
        meta_features_for_this_sample = meta_features_for_this_sample.astype(np.float32)
        if any(np.isnan(x) for x in meta_features_for_this_sample):
            # print(f'Found nan in meta features: {meta_features_for_this_sample}')
            return None
        meta_scaled = mf_scaler.transform(meta_features_for_this_sample.reshape(1, -1))

    if np.any(np.isnan(features_scaled)) or np.any(np.isinf(features_scaled)):
        print("Warning: features_scaled contains NaN or Inf")
        return None
    if used_meta_features:
        if np.any(np.isnan(meta_features_for_this_sample)) or np.any(np.isinf(meta_features_for_this_sample)):
            print("Warning: meta features contain NaN or Inf")
            return None

    past_covariates, target_series = DataPreparation.prepare_timeseries_without_scaling_with_groupping_params_single_oh_im_single_f_couples(
                    X_sample=features_scaled, Y_sample=scaled_input, MF_sample=meta_scaled if used_meta_features else None, groupping_params=groupping_params)

    past_covariates = past_covariates.astype(np.float32)
    target_series = target_series.astype(np.float32)

    pred_scaled = model.predict(n=output_chunk, series=target_series, past_covariates=past_covariates, verbose=0)
    # print(f' prediction scaled: {pred_scaled}')
    pred_vals = pred_scaled.values()
    pred_vals = np.squeeze(pred_vals)
    # if pred_vals.ndim == 1:
    #     pred_vals = pred_vals.reshape(1, -1)
    if pred_vals.ndim == 1:
        pred_vals = pred_vals.reshape(-1, 1)

    full_scaled = np.vstack([scaled_input, pred_vals])
    # print(f' old y seris and new output scaled (len: {len(full_scaled)}) is {full_scaled}')
    if y_scaler is not None:
        # print(f'unscaling')
        # print(f"full_scaled shape: {full_scaled.shape}")
        # print(f"full_scaled min/max: {full_scaled.min()}/{full_scaled.max()}")
        # print(
        #     f"Before inverse transform, scaler center_ min/max: {np.min(y_scaler.center_)}, {np.max(y_scaler.center_)}")
        # print(f"Before inverse transform, scaler scale_ min/max: {np.min(y_scaler.scale_)}, {np.max(y_scaler.scale_)}")
        # print(f"full_scaled shape: {full_scaled.shape}")
        # print(f"full_scaled sample data:\n{full_scaled[:5]}")

        # if len(target_columns) == 1:
        #     full_scaled = np.array(full_scaled)
        #     # if full_scaled.ndim == 1:
        #     #     full_scaled = full_scaled.reshape(-1, 1)  # (time_steps, 1)
        #     full_scaled = [x[0] for x in full_scaled]
        #     print(f'sending {full_scaled} for inverse transform')
        #     full_scaled = np.array(full_scaled)

            # full_scaled = np.array(full_scaled).reshape(-1, 1)  # shape (110, 1)
        # print(f"full_scaled shape before processing: {full_scaled.shape}")

        # Ensure full_scaled is numpy array with shape (110,) or (110,1)
        full_scaled = np.array(full_scaled)
        if full_scaled.ndim == 2 and full_scaled.shape[1] == 1:
            full_scaled = full_scaled.squeeze(axis=1)  # from (110,1) -> (110,)

        # print(f"full_scaled shape after squeeze: {full_scaled.shape}")
        # print("Center shape:", y_scaler.center_.shape)
        # print("Scale shape:", y_scaler.scale_.shape)
        # full_scaled = full_scaled.reshape(1, -1, 1)


        full_unscaled= y_scaler.inverse_transform(full_scaled)


    else:
        full_unscaled = full_scaled
    # print(f' full unscaled shape:{full_scaled.shape}')
    # Optionally return just the forecasted chunk instead of full sequence
    # e.g. return full_unscaled[-output_chunk:]
    if len(target_columns) == 1:
        # print(full_scaled.shape)
        if full_scaled.ndim==2:
            full_unscaled = full_scaled[0]
        elif full_scaled.ndim==3:
            full_unscaled = [x[0] for x in full_unscaled]
        else:
            full_unscaled = full_unscaled[-output_chunk:]
    else:
        full_unscaled = full_unscaled[-output_chunk:]
    # print(f'unscaled prediction (len: {len(full_unscaled)}) : {full_unscaled}')
    print(f'special debug to confirm what we are returning...\n{full_unscaled}')
    exit()
    return full_unscaled
    # except Exception as e:
    #     print(f'Tsmixer.Predict caught :{e}, returning None')
    #     return None



def predict_batch(
        dfs,  # list of input DataFrames (fuel dfs)
        model,
        window_size,
        scaler_obj,
        used_meta_features,
        target_columns,
        columns_to_drop,
        meta_features=None,  # list of meta features arrays or None
        output_chunk_length=60,
        batch_size=32,
        x_as_static=None,
        parallel=False,
        total_parallel=8,
        custom_y_targets=False,
        using_entropy=False,
        ce_mask=None,
        unique_values_for_each_target=None
):
    """
    Batch predict on multiple fuel dfs.

    Parameters:
    - dfs: list of pandas DataFrames, each input sample.
    - meta_features_for_this_sample: list of meta feature arrays corresponding to dfs, or None if not used.
    - batch_size: how many samples to process per batch.

    Returns:
    - list of predicted arrays (each of length output_chunk_length)
    """
    if used_meta_features and meta_features is None:
        raise ValueError("Meta features are used but no meta features provided.")

    results = []
    total = len(dfs)
    for start_idx in tqdm(range(0, total, batch_size), desc="Batch Predicting"):
        end_idx = min(start_idx + batch_size, total)
        batch_dfs = dfs[start_idx:end_idx]
        batch_meta = None
        if used_meta_features:
            batch_meta = meta_features[start_idx:end_idx]

        # Process each sample in batch
        batch_preds = []
        for idx, df in enumerate(batch_dfs):
            # Prepare meta features for this sample if used
            meta_feat = batch_meta[idx] if used_meta_features else None

            # Call your single predict function (adjusted to accept df and meta_feat)
            if not parallel:
                pred = predict(
                    df=df,
                    model=model,
                    window_size=window_size,
                    scaler_obj=scaler_obj,
                    target_columns=target_columns,
                    used_meta_features=used_meta_features,
                    columns_to_drop=columns_to_drop,
                    meta_features_for_this_sample=meta_feat,
                    output_chunk=output_chunk_length,
                    x_as_static=x_as_static,
                    custom_y_targets=custom_y_targets,
                    using_entropy=using_entropy,
                    ce_mask=ce_mask,
                    unique_values_for_each_target=unique_values_for_each_target
                )
            else:
                pred = predict_parallel(
                    df=df,
                    model=model,
                    window_size=window_size,
                    scaler_obj=scaler_obj,
                    target_columns=target_columns,
                    used_meta_features=used_meta_features,
                    columns_to_drop=columns_to_drop,
                    meta_features_for_this_sample=meta_feat,
                    output_chunk=output_chunk_length,
                    groupping_params=x_as_static,
                    total_parallel=total_parallel,
                    custom_y_targets=custom_y_targets
                )
            batch_preds.append(pred)

        results.extend(batch_preds)

    return results




def train_tsmixer_memory_efficient(df_file_paths, target_columns, window_size, columns_to_drop, normalizing_features, log_normalizing_features, pct_normalizing_features, normalize_per_sample, wanted_validation=None, step='custom', output_chunk=1, scaling_method='minmax',show_data_analysis=False, use_meta_features=True, batch_dir="./processed_batches", origina_folder_with_dfs_to_erase = "./train_batches", sequential_output=True, custom_loss=None, activation:nn.Module=torch.nn.SiLU(), avoid_scaling_y=False,dedicated_epochs =50, keep_a_copy=False, copy_target_dir='C:/Users/james/PycharmProjects/hedging/copy/', data_parallelism=False, custom_y_targets=False, custom_y_targets_func=None, special_forward_values_for_custom_targets=None, using_entropy=False,ce_mask=[], group_data_columns=[], custom_pre_normalize_mf_function=None, special_meta_features_function=None,
# --------------------- NEW / ADDED ---------------------
    use_hybrid_mixer: bool = False,
    hybrid_mixer_expert_list: Optional[list] = None,
    use_custom_fc_hist: bool = False,
    custom_fc_hist_params: Optional[dict] = None,
    use_custom_fc_out: bool = False,
    custom_fc_out_params: Optional[dict] = None
                                   ):
    """
        Loads and processes each data chunk (df) separately from disk, extracts samples, saves X,Y,MF to .npy,
        and keeps track of their locations for later training.
    """
    os.makedirs(batch_dir, exist_ok=True)
    total_samples = 0
    # These will store file paths for each chunk's prepared data (not arrays!)
    x_paths, y_paths, mf_paths = [], [], []
    #TODO: groupped data param should be passed
    group_folder_map = {}
    grouped_data_flag_set = False
    grouped_data_flag = False

    if not data_parallelism:
        print(f"Processing {len(df_file_paths)} df files:")
        for file_idx, file_path in enumerate(tqdm(df_file_paths, desc="Processing DataFrames (one at a time)")):
            # Load DataFrame (supports CSV or NPZ)
            if file_path.endswith('.csv'):
                df = pd.read_csv(file_path)
            elif file_path.endswith('.npz'):
                arr = np.load(file_path)
                df = pd.DataFrame(arr['data'], columns=arr['columns'])
            else:
                raise ValueError(f"Unknown file type: {file_path}")

            # Prepare data (should create X_DATA, Y_DATA, MF_DATA dict)
            dataobj = DataPreparation.prepare_data(
                dfs=[df],  # still expects a list!
                window_size=window_size,
                columns_to_drop=columns_to_drop,
                normalizing_features=normalizing_features,
                log_normalizing_features=log_normalizing_features,
                pct_normalizing_features=pct_normalizing_features,
                normalize_per_sample=normalize_per_sample,
                wanted_validation=wanted_validation,
                step=step,
                use_meta_features=use_meta_features,
                show_data_analysis=show_data_analysis,
                debug_statements=(file_idx == 0),  # Only print for first chunk?
                target_columns=target_columns,
                output_chunk=output_chunk,
                request_features_names_in_order=(file_idx == 0),
                request_copy_with_extended_targets=sequential_output,
                grouping_columns=group_data_columns,
                custom_y_targets=custom_y_targets,
                custom_y_targets_func=custom_y_targets_func,
                special_forward_values_for_custom_targets=special_forward_values_for_custom_targets,
                custom_pre_normalize_mf_function=custom_pre_normalize_mf_function,
                special_meta_features_function=special_meta_features_function,
            )
            if dataobj['NOT_EMPTY']:
                del df
                # Store each group in its own folder
                if dataobj['returning grouped data']:
                    if not grouped_data_flag_set:
                        grouped_data_flag = True
                        grouped_data_flag_set = True
                    grouped_data = dataobj['grouped_data']
                    for group_key, subdict in grouped_data.items():
                        # Group folder for this key
                        group_folder = os.path.join(batch_dir, group_key)
                        os.makedirs(group_folder, exist_ok=True)
                        # Save X, Y, MF arrays
                        x_path = os.path.join(group_folder, f"x_{file_idx:04d}.npy")
                        y_path = os.path.join(group_folder, f"y_{file_idx:04d}.npy")
                        np.save(x_path, np.array(subdict['X_DATA']))
                        np.save(y_path, np.array(subdict['Y_DATA']))
                        # Track samples per group for later conversion
                        if group_key not in group_folder_map:
                            group_folder_map[os.path.join(batch_dir, group_key)] = {'x': [], 'y': [], 'mf': []}
                        group_folder_map[os.path.join(batch_dir, group_key)]['x'].append(x_path)
                        group_folder_map[os.path.join(batch_dir, group_key)]['y'].append(y_path)
                        total_samples += len(subdict['X_DATA'])
                        if use_meta_features and len(subdict['MF_DATA']) > 0:
                            mf_path = os.path.join(group_folder, f"mf_{file_idx:04d}.npy")
                            np.save(mf_path, np.array(subdict['MF_DATA']))
                            group_folder_map[os.path.join(batch_dir, group_key)]['mf'].append(mf_path)
                        print(f'Folder: {group_key} has {len(subdict["X_DATA"])} samples in chunk {file_idx}.')




                else:
                    if not grouped_data_flag_set:
                        grouped_data_flag = False
                        grouped_data_flag_set = True
                    X_DATA = np.array(dataobj['X_DATA'])
                    total_samples += X_DATA.shape[0]
                    Y_DATA = np.array(dataobj['Y_DATA'])
                    MF_DATA = np.array(dataobj['MF_DATA']) if 'MF_DATA' in dataobj else None
                    # Save this chunk to disk for later streaming (RAM safe!)
                    x_path = os.path.join(batch_dir, f"x_{file_idx:04d}.npy")
                    y_path = os.path.join(batch_dir, f"y_{file_idx:04d}.npy")
                    np.save(x_path, X_DATA)
                    np.save(y_path, Y_DATA)
                    x_paths.append(x_path)
                    y_paths.append(y_path)
                    if use_meta_features and MF_DATA is not None:
                        mf_path = os.path.join(batch_dir, f"mf_{file_idx:04d}.npy")
                        np.save(mf_path, MF_DATA)
                        mf_paths.append(mf_path)
                    elif use_meta_features:
                        print(f"[Warning] MF_DATA missing for chunk {file_idx}")

            else:
                continue

        # You now have all your X, Y, MF samples stored on disk, locs in x_paths, y_paths, mf_paths.
        # or whatever your folder is called

        print(f'TOTAL SAMPLES ARE : {total_samples}, split into {len(group_folder_map)} batches.')

        # Remove the folder and ALL its contents (files and subfolders)
        if os.path.exists(origina_folder_with_dfs_to_erase):
            shutil.rmtree(origina_folder_with_dfs_to_erase)
            print(f"Removed/Cleaned training folder {origina_folder_with_dfs_to_erase}")
        else:
            print(f"Folder {origina_folder_with_dfs_to_erase} does not exist")

        if 'X_STATIC_INDICES' in dataobj :
            x_static_indices = dataobj['X_STATIC_INDICES']
            x_static_indices = x_static_indices if isinstance(x_static_indices, list) or isinstance(x_static_indices, tuple) or isinstance(x_static_indices, np.ndarray) else [x_static_indices] if not isinstance(x_static_indices, dict) else [x for x in x_static_indices.values()]
        else: x_static_indices = None
        if grouped_data_flag:
            # Keep a copy logic (per group folder)
            if keep_a_copy and copy_target_dir is not None:
                os.makedirs(copy_target_dir, exist_ok=True)
                for group_key in group_folder_map:
                    for arrpath in group_folder_map[group_key]['x']:
                        shutil.copy2(arrpath, os.path.join(copy_target_dir, os.path.basename(arrpath)))
                    for arrpath in group_folder_map[group_key]['y']:
                        shutil.copy2(arrpath, os.path.join(copy_target_dir, os.path.basename(arrpath)))
                    for arrpath in group_folder_map[group_key]['mf']:
                        shutil.copy2(arrpath, os.path.join(copy_target_dir, os.path.basename(arrpath)))
                print("Copy finished.")



            print(f"All folders with data currently: {list(group_folder_map.keys())}")
            return train_core_memory_efficient(getting_folders_from_outside=True,
                                               paths=[x for x in group_folder_map.keys()],
                                               scaling_method=scaling_method,
                                               custom_train_loss=custom_loss,
                                               avoid_scaling_y=avoid_scaling_y,
                                               dedicated_epochs=dedicated_epochs,
                                               activation=activation,
                                               x_as_static=x_static_indices,
                                               avoid_timeseries=custom_y_targets,
                                               using_entropy=using_entropy,
                                               ce_mask=ce_mask,

                                               # --- new ---
                                               use_hybrid_mixer=use_hybrid_mixer,
                                               hybrid_mixer_expert_list=hybrid_mixer_expert_list,
                                               use_custom_fc_hist=use_custom_fc_hist,
                                               custom_fc_hist_params=custom_fc_hist_params,
                                               use_custom_fc_out=use_custom_fc_out,
                                               custom_fc_out_params=custom_fc_out_params,
                                               ), x_static_indices





        else:
            ## --- SHUFFLE PART ---
            print(f'TOTAL SAMPLES ARE : {total_samples}, split into {len(x_paths)} batches.')
            if len(x_paths) > 1:
                x_paths, y_paths, mf_paths, batch_dir = BigDataShuffler.disk_alternating_buffer_shuffle(
                    x_paths=x_paths, y_paths=y_paths, mf_paths=mf_paths,
                    input_folder=batch_dir, group_mode='random', max_shuffle_depth=1.1
                )

            ###KEEP A COPY OPTIONALLY ########
            if keep_a_copy and copy_target_dir is not None:
                os.makedirs(copy_target_dir, exist_ok=True)
                print(f"Copying batch files to {copy_target_dir}")
                for x_f, y_f in zip(x_paths, y_paths):
                    shutil.copy2(x_f, os.path.join(copy_target_dir, os.path.basename(x_f)))
                    shutil.copy2(y_f, os.path.join(copy_target_dir, os.path.basename(y_f)))
                if use_meta_features and mf_paths:
                    for mf_f in mf_paths:
                        shutil.copy2(mf_f, os.path.join(copy_target_dir, os.path.basename(mf_f)))
                print("Copy finished.")


            return train_core_memory_efficient(x_paths=x_paths, y_paths=y_paths, mf_paths=mf_paths, scaling_method=scaling_method,
                              custom_train_loss=custom_loss, avoid_scaling_y=avoid_scaling_y,dedicated_epochs=dedicated_epochs, activation=activation, x_as_static=x_static_indices,
                                               avoid_timeseries=custom_y_targets,
                                               using_entropy=using_entropy,
                                               ce_mask=ce_mask,
                                               # --- new ---
                                               use_hybrid_mixer=use_hybrid_mixer,
                                               hybrid_mixer_expert_list=hybrid_mixer_expert_list,
                                               use_custom_fc_hist=use_custom_fc_hist,
                                               custom_fc_hist_params=custom_fc_hist_params,
                                               use_custom_fc_out=use_custom_fc_out,
                                               custom_fc_out_params=custom_fc_out_params,

                                               ), x_static_indices

    else:
        #{coin.replace('/', '-')}_{timeframe}tf_{str(current_timestamp) BTC-USDT_1min_something_something
        print(f"Data parallelism mode active. Processing {len(df_file_paths)} df files:")
        #load all file names
        # Initialize an empty dictionary
        timeframe_dict = {}
        # loop through each filename in the list
        general_storage_path_of_filenames = str(df_file_paths[0]).split('/')[:-1]
        temp = ''
        for part in general_storage_path_of_filenames:
            temp+= part + '/'
        general_storage_path_of_filenames = temp
        print(f'General storage path is {general_storage_path_of_filenames}')
        for fp in df_file_paths:
            if  general_storage_path_of_filenames not in str(fp):
                raise ValueError(f'All files must be in the same general path, but {general_storage_path_of_filenames} not in {str(fp)}')
        temp_filenames = [str(fp).split('/')[-1] for fp in df_file_paths]
        for filename in temp_filenames:
            # Split the filename to extract the timeframe
            parts = filename.split('_')
            if len(parts) > 1:
                timeframe = parts[1]  # This should hold the timeframe (e.g., '1min', '5min', etc.)
                # Add the filename to the appropriate timeframe in the dictionary
                if timeframe not in timeframe_dict:
                    timeframe_dict[timeframe] = []
                timeframe_dict[timeframe].append(filename)

        # Print the resulting dictionary

        print(timeframe_dict)
        first_time = True
        iterator = 0
        for key in tqdm(timeframe_dict, desc='Processing parallel samples per timeframe (one at a time)'):
            descriptive_iterator = f'batch_{key}_{iterator:04d}'
            iterator+=1
            this_list = timeframe_dict[key]
            new_list = []
            for list_key in this_list:
                full_path = general_storage_path_of_filenames + list_key
                new_list.append(full_path)

            print(f'Gonna creating samples from origin: {new_list}')
            data_frames = []
            for file_idx, file_path in enumerate(tqdm(new_list, desc="Loading DataFrames")):
                # Load DataFrame (supports CSV or NPZ)
                if file_path.endswith('.csv'):
                    df = pd.read_csv(file_path)
                elif file_path.endswith('.npz'):
                    arr = np.load(file_path)
                    df = pd.DataFrame(arr['data'], columns=arr['columns'])
                else:
                    raise ValueError(f"Unknown file type: {file_path}")
                data_frames.append(df)

            # Prepare data (should create X_DATA, Y_DATA, MF_DATA dict)
            dataobj = DataPreparation.prepare_data_parallel(
                dfs=data_frames,
                window_size=window_size,
                columns_to_drop=columns_to_drop,
                normalizing_features=normalizing_features,
                log_normalizing_features=log_normalizing_features,
                pct_normalizing_features=pct_normalizing_features,
                normalize_per_sample=normalize_per_sample,
                wanted_validation=wanted_validation,
                step=step,
                use_meta_features=use_meta_features,
                show_data_analysis=show_data_analysis,
                debug_statements=first_time,  # Only print for first chunk?
                target_columns=target_columns,
                output_chunk=output_chunk,
                request_features_names_in_order=first_time,
                request_copy_with_extended_targets=sequential_output,
                grouping_columns=group_data_columns,
                custom_y_targets=custom_y_targets,
                custom_y_targets_func=custom_y_targets_func,
                special_forward_values_for_custom_targets=special_forward_values_for_custom_targets
            )
            if dataobj['NOT_EMPTY']:
                del data_frames



                # Store each group in its own folder
                if dataobj['returning grouped data']:
                    if not grouped_data_flag_set:
                        grouped_data_flag = True
                        grouped_data_flag_set = True
                    grouped_data = dataobj['grouped_data']
                    for group_key, subdict in grouped_data.items():
                        # Group folder for this key
                        group_folder = os.path.join(batch_dir, group_key)
                        os.makedirs(group_folder, exist_ok=True)
                        # Save X, Y, MF arrays
                        x_path = os.path.join(group_folder, f"x_{descriptive_iterator}.npy")
                        y_path = os.path.join(group_folder, f"y_{descriptive_iterator}.npy")
                        np.save(x_path, np.array(subdict['X_DATA']))
                        np.save(y_path, np.array(subdict['Y_DATA']))
                        # Track samples per group for later conversion
                        if group_key not in group_folder_map:
                            group_folder_map[os.path.join(batch_dir, group_key)] = {'x': [], 'y': [], 'mf': []}
                        group_folder_map[os.path.join(batch_dir, group_key)]['x'].append(x_path)
                        group_folder_map[os.path.join(batch_dir, group_key)]['y'].append(y_path)
                        total_samples += len(subdict['X_DATA'])
                        if use_meta_features and len(subdict['MF_DATA']) > 0:
                            mf_path = os.path.join(group_folder, f"mf_{descriptive_iterator}.npy")
                            np.save(mf_path, np.array(subdict['MF_DATA']))
                            group_folder_map[os.path.join(batch_dir, group_key)]['mf'].append(mf_path)
                        print(f'Folder: {group_key} has {len(subdict["X_DATA"])} samples in chunk {descriptive_iterator}.')
                        if first_time:
                            if 'X_STATIC_INDICES' in dataobj:
                                x_static_indices = dataobj['X_STATIC_INDICES']
                                x_static_indices = x_static_indices if isinstance(x_static_indices, list) or isinstance(
                                    x_static_indices, tuple) or isinstance(x_static_indices, np.ndarray) else [
                                    x_static_indices] if not isinstance(x_static_indices, dict) else [x for x in
                                                                                                      x_static_indices.values()]
                            else:
                                x_static_indices = None
                            first_time = False
                            print(f'Example X,Y,MF:\nX:{subdict["X_DATA"][0]}\nY:{subdict["Y_DATA"][0]}\nMF:{subdict["MF_DATA"][0] if "MF_DATA" in subdict else "No MF"}')




                else:
                    if not grouped_data_flag_set:
                        grouped_data_flag = False
                        grouped_data_flag_set = True
                    X_DATA = np.array(dataobj['X_DATA'])
                    total_samples += X_DATA.shape[0]
                    Y_DATA = np.array(dataobj['Y_DATA'])
                    MF_DATA = np.array(dataobj['MF_DATA']) if 'MF_DATA' in dataobj else None
                    # Save this chunk to disk for later streaming (RAM safe!)
                    x_path = os.path.join(batch_dir, f"x_{descriptive_iterator}.npy")
                    y_path = os.path.join(batch_dir, f"y_{descriptive_iterator}.npy")
                    np.save(x_path, X_DATA)
                    np.save(y_path, Y_DATA)
                    x_paths.append(x_path)
                    y_paths.append(y_path)
                    if use_meta_features and MF_DATA is not None:
                        mf_path = os.path.join(batch_dir, f"mf_{descriptive_iterator}.npy")
                        np.save(mf_path, MF_DATA)
                        mf_paths.append(mf_path)
                    elif use_meta_features:
                        print(f"[Warning] MF_DATA missing for chunk {descriptive_iterator}")
                    if first_time:
                        if 'X_STATIC_INDICES' in dataobj:
                            x_static_indices = dataobj['X_STATIC_INDICES']
                            x_static_indices = x_static_indices if isinstance(x_static_indices, list) or isinstance(
                                x_static_indices, tuple) or isinstance(x_static_indices, np.ndarray) else [
                                x_static_indices] if not isinstance(x_static_indices, dict) else [x for x in
                                                                                                  x_static_indices.values()]
                        else:
                            x_static_indices = None

                        first_time = False
                        print(
                            f'Example X,Y,MF:\nX:{X_DATA[0]}\nY:{Y_DATA[0]}\nMF:{MF_DATA[0] if MF_DATA  else "No MF"}')

            else:
                continue

        return train_core_memory_efficient(getting_folders_from_outside=True,
                                           paths=[x for x in group_folder_map.keys()],
                                           scaling_method=scaling_method,
                                           custom_train_loss=custom_loss,
                                           avoid_scaling_y=avoid_scaling_y,
                                           dedicated_epochs=dedicated_epochs,
                                           activation=activation,
                                           x_as_static=x_static_indices,
                                          avoid_timeseries=custom_y_targets,
                                               using_entropy=using_entropy,
                                               ce_mask=ce_mask,
                                           # --- new ---
                                           use_hybrid_mixer=use_hybrid_mixer,
                                           hybrid_mixer_expert_list=hybrid_mixer_expert_list,
                                           use_custom_fc_hist=use_custom_fc_hist,
                                           custom_fc_hist_params=custom_fc_hist_params,
                                           use_custom_fc_out=use_custom_fc_out,
                                           custom_fc_out_params=custom_fc_out_params,

                                           ), x_static_indices

# if __name__ == '__main__':
#     # stored_loc = 'C:/Users/james/PycharmProjects/hedging/copy/'
#     # x_paths = [os.path.join(stored_loc, f) for f in os.listdir(stored_loc) if f.startswith('x_') and f.endswith('.npy')]
#     # x_paths = [x for (index, x) in enumerate(x_paths) if index <  len(x_paths)]
#     #
#     # y_paths = [os.path.join(stored_loc, f) for f in os.listdir(stored_loc) if f.startswith('y_') and f.endswith('.npy')]
#     # y_paths = [x for (index, x) in enumerate(y_paths) if index < len(y_paths)]
#     #
#     # mf_paths = [os.path.join(stored_loc, f) for f in os.listdir(stored_loc) if f.startswith('mf_') and f.endswith('.npy')]
#     # mf_paths = [x for (index, x) in enumerate(mf_paths) if index < len(mf_paths)]
#     params_ = {
#         'phases': 3,  # ['warmup', 'medium', 'harsh']
#         'percentage_of_all_epochs_for_each_phase': [0.3, 0.3, 0.4],  # 25% for warmup, 50% for medium, 25% for harsh
#         'params_of_phases': [
#             (1.0, 1, 1),  # warmup_params: (reward, mild_penalty, strong_penalty)
#             (0.9, 1.1, 1.3),  # medium_params: (reward, mild_penalty, strong_penalty)
#             (0.75, 1.5, 2.0)  # harsh_params: (reward, mild_penalty, strong_penalty)
#         ],
#     }
#     train_loss = TradingDirectionLoss(dedicated_epochs=40000, params=params_, switch='auto')
#     chaos_variants = ["lorenz_multiplier",
#                       "logistic_multiplier",
#                       "henon_multiplier",]
#                       # "adaptive_lorenz",
#                       # "adaptive_logistic",
#                       # "adaptive_henon", ]
#     # "adaptive_mandelbrot",]
#     activation_to_use = ActivationsCollection.LinearCombinationActivators(activators=['gelu', 'leakyrelu', 'mish'],
#                                                                           chaos_variants_to_add=[],
#                                                                           use_only_chaos=False)
#     # activation_to_use._add_activator(ActivationsCollection.AdaptiveMandelbrotActivation(adapt_to_features=False))
#     # activation_to_use._add_activator(ActivationsCollection.AdaptiveMandelbrotActivation(adapt_to_features=True))
#     # activation_to_use._add_activator(ActivationsCollection.AdaptiveHenonChaos())
#     # activation_to_use._add_activator(ActivationsCollection.AdaptiveLorenzChaos())
#     # activation_to_use._add_activator(ActivationsCollection.AdaptiveLogisticChaos())
#     # activation_to_use._add_activator(ActivationsCollection.ProbabilisticFractalActivation())
#     # activation_to_use._add_activator('gelu')
#     print(activation_to_use.name)
#
#     # base_folder = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/processed_batches/'
#     base_folder = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/trading_test_mfe_storage/trains/processed_batches'
#     future_keys_folders = [os.path.join(base_folder, d) for d in os.listdir(base_folder) if os.path.isdir(os.path.join(base_folder, d))]
#     print(f'Folders found: {future_keys_folders}')
#     train_core_memory_efficient(getting_folders_from_outside=True, paths=future_keys_folders, custom_train_loss=train_loss,
#                                 activation=activation_to_use, scale=False, grouping_params=[27])
#     # train_core_memory_efficient(x_paths=x_paths, y_paths=y_paths, mf_paths=mf_paths, custom_train_loss=train_loss,
#     #                             activation=GELU(), scale=False)
