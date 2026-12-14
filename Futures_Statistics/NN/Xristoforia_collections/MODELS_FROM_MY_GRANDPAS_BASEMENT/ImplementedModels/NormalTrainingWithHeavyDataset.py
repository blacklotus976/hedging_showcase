import gc
import math
import os
import pickle
import shutil
# TODO: Adjust to log times for each operation
import time
import warnings
from collections import Counter
from typing import Tuple, List

import numpy as np
import pandas as pd
import psutil
import torch
from darts import TimeSeries
from darts.utils.data import TorchTrainingDataset
from torch.utils.data import Dataset, DataLoader, Subset, get_worker_info
from tqdm import tqdm
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import DataPreparation

class PreloadedMultiFeatureDataset(Dataset):
    def __init__(self, x_paths, y_paths, mf_paths=None, device='cpu', mem_limiter=0.6, transform=None):
        self.X = []
        self.Y = []
        self.transform = transform

        mem_total = psutil.virtual_memory().available if device == 'cpu' else torch.cuda.get_device_properties(0).total_memory
        mem_used = 0
        self.total_len = 0
        for idx in tqdm(range(len(x_paths)), desc="Loading dataset files"):
            x = np.load(x_paths[idx])         # shape: (n_samples, seq_len, n_feat)
            y = np.load(y_paths[idx])         # shape: (n_samples, seq_len, n_targets)
            mf = np.load(mf_paths[idx]) if mf_paths is not None else None  # shape: (n_samples, seq_len, n_mf)
            num_samples = x.shape[0]
            for i in range(num_samples):
                entry_x = x[i]
                entry_y = y[i]
                # Add mf features if present



                if mf is not None:
                    entry_mf = mf[i]
                    seq_len = entry_x.shape[0]
                    meta_repeated = np.repeat(entry_mf.reshape(1, -1), seq_len, axis=0)
                    entry_x = np.concatenate((entry_x, meta_repeated), axis=1)
                # Convert to tensor
                tx = torch.tensor(entry_x, dtype=torch.float32)
                ty = torch.tensor(entry_y, dtype=torch.float32)
                self.X.append(tx)
                self.Y.append(ty)
                mem_used += tx.element_size() * tx.numel() + ty.element_size() * ty.numel()
                self.total_len += num_samples
            # Diagnostics
            print(f"Loaded file {idx}: x shape {x.shape}, y shape {y.shape}, mf shape {mf.shape if mf is not None else 'None'}")
            # Check memory usage after the batch
            if mem_used > mem_total * mem_limiter:
                raise MemoryError(f"Memory usage ({mem_used/mem_total*100:.2f}%) exceeded {mem_limiter*100:.1f}% of device memory ({mem_total/(1024**2):.2f} MB)!")

        print(f"Final memory usage: {mem_used/(1024**2):.2f} MB ({mem_used/mem_total*100:.2f}%)")

    def __len__(self):
        return len(self.X)

    # def __getitem__(self, idx):
    #     x = self.X[idx]
    #     y = self.Y[idx]
    #     if self.transform:
    #         x = self.transform(x)
    #         y = self.transform(y)
    #     return x, y

    def __getitem__(self, idx):
        x = self.X[idx]  # shape (seq_len, features)
        y = self.Y[idx]  # shape (seq_len, targets)
        # Optionally define past_covariates, future_covariates as needed
        past_covs = x  # or some subset
        future_covs = None  # if applies

        return x, y, past_covs, future_covs, None, None, None  # fill with appropriate values

# def custom_collate(batch):
#     # batch is a list of samples; each sample is a tuple of tensors or lists
#     # Convert nested lists to tensors here if needed
#     batch_fixed = []
#     for sample in batch:
#         fixed_sample = []
#         for item in sample:
#             if isinstance(item, list):
#                 fixed_sample.append(torch.stack(item))
#             else:
#                 fixed_sample.append(item)
#         batch_fixed.append(tuple(fixed_sample))
#     # Use default collate from torch.utils.data to batch fixed samples
#     from torch.utils.data._utils.collate import default_collate
#     return default_collate(batch_fixed)
def custom_collate(batch):
    x1 = []
    x2 = []
    y = []
    for (x_lst, y_sample) in batch:
        x1.append(x_lst[0])  # time series tensor (seq_len, features)
        x2.append(x_lst[1])  # meta features tensor (meta_dim,)
        y.append(y_sample)   # target tensor

    x1_batch = torch.stack(x1)  # (batch_size, seq_len, features)
    x2_batch = torch.stack(x2)  # (batch_size, meta_dim)
    y_batch = torch.stack(y)    # (batch_size, ...)

    return [x1_batch, x2_batch], y_batch

def convert_train_data_to_timeseries(x_paths: list,
                                    y_paths: list,
                                    mf_paths: list = None,
                                    convert_to_32: bool = False,
                                    save_to_new_folder: bool = False,
                                    grouping_params: list = [27,26]
                                     )-> (list, list, int):
    """
    Convert .npy files of training data to pickled TimeSeries objects and delete original .npy files.
    Params:
    - x_paths: List of file paths to .npy files containing input features (past covariates)
    - y_paths: List of file paths to .npy files containing target values
    - mf_paths: Optional list of file paths to .npy files containing metadata features (if any)

    Returns:
    - new_file_names_x: List of file paths to pickled past covariates TimeSeries objects
    - new_file_names_y: List of file paths to pickled target TimeSeries objects

    """
    total_og_samples = 0
    if save_to_new_folder:
        new_dir_name = os.path.dirname(x_paths[0]) + '_timeseries_converted'
    total = 0
    n_batches = len(x_paths)
    new_file_names_x = list()
    new_file_names_y = list()
    for i in tqdm(range(n_batches), desc="Preprocessing and replacing batches"):
        # Load raw arrays fully into memory (avoid mmap to allow delete)
        X = np.load(x_paths[i])
        Y = np.load(y_paths[i])
        MF = np.load(mf_paths[i]) if mf_paths is not None else None
        if convert_to_32:
            X = X.astype(np.float32)
            Y = Y.astype(np.float32)
            if MF is not None:
                MF = MF.astype(np.float32)
        # Create TimeSeries objects (on CPU)
        total_og_samples += X.shape[0]
        if len(grouping_params) ==0:
            past_covariates, train_series = DataPreparation.prepare_timeseries_without_scaling(X, Y, MF)
        else:
            past_covariates, train_series = DataPreparation.prepare_timeseries_without_scaling_with_groupping_params(X, Y, MF, grouping_params)

        total+=len(past_covariates)
        if not save_to_new_folder:
            # Delete original .npy files completely
            if os.path.exists(x_paths[i]): os.remove(x_paths[i])
            if os.path.exists(y_paths[i]): os.remove(y_paths[i])
            if mf_paths is not None and os.path.exists(mf_paths[i]): os.remove(mf_paths[i])
            print(f'deleted {x_paths[i]}, {y_paths[i]} and {mf_paths[i] if mf_paths is not None else "no mf"}')
            # Save new pickle files with .pkl extension
            x_pkl_path = x_paths[i].replace('.npy', '') + '.pkl'
            y_pkl_path = y_paths[i].replace('.npy', '') + '.pkl'
            print(f'Saving converted timeseries to {x_pkl_path} and {y_pkl_path}')
            new_file_names_x.append(x_pkl_path)
            new_file_names_y.append(y_pkl_path)
            with open(x_pkl_path, 'wb') as f_x, open(y_pkl_path, 'wb') as f_y:
                pickle.dump(past_covariates, f_x)
                pickle.dump(train_series, f_y)
            print(f'Saved converted timeseries to {x_pkl_path} and {y_pkl_path}')
        else:
            os.makedirs(new_dir_name, exist_ok=True)
            x_pkl_path = os.path.join(new_dir_name, f'batch_{i}_X.pkl')
            y_pkl_path = os.path.join(new_dir_name, f'batch_{i}_Y.pkl')
            new_file_names_x.append(x_pkl_path)
            new_file_names_y.append(y_pkl_path)
            with open(x_pkl_path, 'wb') as f_x, open(y_pkl_path, 'wb') as f_y:
                pickle.dump(past_covariates, f_x)
                pickle.dump(train_series, f_y)

    print(f'total og samples are: {total_og_samples}, total converted samples are: {total}')
    return new_file_names_x, new_file_names_y, total


#TODO: adjust to accept also future covariates, sample_weights and max_samples_per_ts

def reindex_to_start(ts: TimeSeries, new_start):
    length = len(ts)
    freq = ts.freq_str
    new_index = pd.date_range(start=new_start, periods=length, freq=freq)
    values = ts.values(copy=True)
    return TimeSeries.from_times_and_values(new_index, values, columns=ts.columns)

def prepare_train_dataset_and_dataloader_from_stored_timeseries(past_covariates_series_paths: list,
                                                                target_series_paths: list,
                                                                dataset_creation_function,
                                                                dataloader_args: dict,
                                                                device_memory_to_account: torch.device = torch.device('cpu'),
                                                                limiter: float = 0.5,
                                                                start_idx=0,
                                                                dynamic_dataset: bool = False,
                                                                torch_or_darts_dataset: str = 'darts',
                                                                dynamic_data_feed_formula=None,
                                                                attempt_combined_trainseries=False,
                                                                ) -> (Dataset, DataLoader, int, int):

    '''
    Params:
    - past_covariates_series_paths: List of pickled past covariates time series (list of TimeSeries) paths
    - target_series_paths: List of pickled target time series (list of TimeSeries) paths
    - dataset creation function: function that takes loaded past_covariates and target_series lists and returns a Dataset,
        usually something like : 'model._build_train_dataset'
    - device_memory_to_account: 'cpu' or 'cuda' for training device
    - limiter: Fraction of device memory to use (0 < limiter <= 1)
    - start_idx: Index to start loading from (for resuming)
    - dataloader_args: Dictionary of extra DataLoader arguments (batch_size, shuffle, collate_fn, num_workers, sampler, batch_sampler, drop_last, timeout, worker_init_fn, prefetch_factor, persistent_workers, pin_memory_device, pin_memory, generator)



    Returns:
        Either:
            - The train dataset created from all timeseries if they fit in memory, -1
        Or:
            - The train dataset with all the timeseries that could fit up to the limiter (limiter) used for device memory,
              end_idx to know where to continue from upon recalling
        +Len of Timeseries for caclaualting steps per epoch
    '''

    total_len = 0
    if limiter <= 0 or limiter > 1:
        warnings.warn("ImplementedModels::NormalTrainingWithHeavyDataset::prepare_train_dataset_from_stored_timeseries::\n\tLimiter should be in (0, 1], setting to 0.5")
        limiter = 0.5
    if device_memory_to_account not in ['cpu', 'cuda']:
        warnings.warn("ImplementedModels::NormalTrainingWithHeavyDataset::prepare_train_dataset_from_stored_timeseries::\n\tDevice should be 'cpu' or 'cuda', setting to 'cpu'")
        device = 'cpu'
    if len(past_covariates_series_paths) != len(target_series_paths):
        raise ValueError("ImplementedModels::NormalTrainingWithHeavyDataset::prepare_train_dataset_from_stored_timeseries::\n\tLength of past_covariates_series_path and target_series_path must be equal")

    total_batches = len(past_covariates_series_paths)
    current_idx = start_idx
    max_mem = torch.cuda.get_device_properties(device_memory_to_account).total_memory if device_memory_to_account == torch.device('cuda') else psutil.virtual_memory().available
    target_mem = max_mem * limiter
    all_loaded = False
    loaded_past_covs = []
    loaded_train_series = []
    total_bytes = 0
    total_batches_loaded_this_time = 0

    while current_idx < total_batches:
        past_cov_file_size = os.path.getsize(past_covariates_series_paths[current_idx])
        train_series_file_size = os.path.getsize(target_series_paths[current_idx])

        estimated_size = past_cov_file_size + train_series_file_size
        if total_bytes + estimated_size > target_mem:
            print(f"Reached target {device_memory_to_account} memory usage of {target_mem} bytes (estimate): {total_bytes + estimated_size} bytes")
            break
        with open(past_covariates_series_paths[current_idx], 'rb') as fx, open(target_series_paths[current_idx], 'rb') as fy:
            past_covariates = pickle.load(fx)
            train_series = pickle.load(fy)

        # if attempt_combined_trainseries:
        #     loaded_past_covs.append(past_covariates)
        #     loaded_train_series.append(train_series)
        # else:
        loaded_past_covs.extend(past_covariates)
        loaded_train_series.extend(train_series)
        total_batches_loaded_this_time += 1
        total_bytes += estimated_size
        total_len += len(train_series)
        print(f'Another batch loaded, loaded till now: {total_batches_loaded_this_time}, total size: {total_bytes} bytes')
        current_idx += 1
        del past_covariates, train_series
        gc.collect()

    if current_idx == total_batches:
        print(f"All batches loaded into {device_memory_to_account} memory")
        all_loaded = True
    else:
        print(f"Loaded {total_batches_loaded_this_time} batches into {device_memory_to_account} memory, stopping to avoid exceeding {limiter*100}% of {device_memory_to_account} memory")

    if attempt_combined_trainseries:
        # Concatenate all past_covariates series iteratively
        concatenated_past_covs = loaded_past_covs[0]
        for ts in loaded_past_covs[1:]:
            new_start = concatenated_past_covs.end_time() + pd.Timedelta(concatenated_past_covs.freq_str)
            ts_reindexed = reindex_to_start(ts, new_start)
            concatenated_past_covs = concatenated_past_covs.append(ts_reindexed)

        # Concatenate all target series iteratively
        concatenated_train_series = loaded_train_series[0]
        for ts in loaded_train_series[1:]:
            new_start = concatenated_train_series.end_time() + pd.Timedelta(concatenated_train_series.freq_str)
            ts_reindexed = reindex_to_start(ts, new_start)
            concatenated_train_series = concatenated_train_series.append(ts_reindexed)

        # Assign back to loaded variables
        loaded_past_covs = concatenated_past_covs
        loaded_train_series = concatenated_train_series

        print(f'Combined all loaded timeseries into single TimeSeries:')
        print(f'  Past covariates length: {len(loaded_past_covs)}')
        print(f'  Target series length: {len(loaded_train_series)}')


    train_dataset = dataset_creation_function(
        series=loaded_train_series,
        past_covariates=loaded_past_covs,
        future_covariates=None,
        sample_weight=None,
        max_samples_per_ts=None
    )

    if dynamic_dataset:
        if torch_or_darts_dataset == 'darts':
            train_dataset = ProgressiveSequentialDatasetWrapper(train_dataset, total_epochs=1)  # must be fixed later

        #     train_dataset = ProgressiveDatasetWrapper(train_dataset, total_epochs=1) #must be fixed later
        # # elif torch_or_darts_dataset == 'torch':
        #     train_dataset = ProgressiveDataset(train_dataset, total_epochs=1) #must be fixed later
        else:
            raise ValueError("torch_or_darts_dataset must be either 'darts' or 'torch'")


    def worker_init_fn(worker_id):
        worker_info = torch.utils.data.get_worker_info()
        dataset = worker_info.dataset  # your dataset instance in this worker

        # Force dataset indices update here to current epoch or other shared state
        # You may store epoch in a shared variable accessible here
        current_epoch = dataset.current_epoch  # or get from external shared state

        dataset.set_epoch(current_epoch)

    batch_size = dataloader_args.get('batch_size', 32)
    shuffle = dataloader_args.get('shuffle', True)
    collate_fn = dataloader_args.get('collate_fn', None)
    num_workers = dataloader_args.get('num_workers', 0)
    sampler =  dataloader_args.get('sampler', None) #DynamicRandomSampler(train_dataset) if dynamic_dataset else
    print(f'Gonna use sampler: {sampler} of type: {type(sampler)}')
    batch_sampler = dataloader_args.get('batch_sampler', None)
    drop_last = dataloader_args.get('drop_last', False)
    timeout = dataloader_args.get('timeout', 0)
    worker_init_fn_xmpl = worker_init_fn if dynamic_dataset else dataloader_args.get('worker_init_fn', None)
    prefetch_factor = dataloader_args.get('prefetch_factor', 2)
    persistent_workers = dataloader_args.get('persistent_workers', False)
    pin_memory = dataloader_args.get('pin_memory', False)
    pin_memory_device = dataloader_args.get('pin_memory_device', 'False')
    generator = dataloader_args.get('generator', None)



    train_dataloader = DataLoader(
        train_dataset,
        batch_size=batch_size,
        shuffle=shuffle if not dynamic_dataset else False,
        collate_fn=collate_fn,
        num_workers=num_workers,
        batch_sampler=batch_sampler,
        drop_last=drop_last,
        timeout=timeout,
        worker_init_fn=worker_init_fn_xmpl,
        prefetch_factor=prefetch_factor,
        persistent_workers=persistent_workers,
        pin_memory=pin_memory,
        pin_memory_device=pin_memory_device,
        generator=generator,
        sampler=sampler,

    )
    if dynamic_dataset:
        warnings.warn("Using dynamic dataset, make sure to call set_epoch(epoch) on the dataset at each epoch start. CALL BACK REQUIRED")
    print(f'total samples in dataset: {len(train_dataset)}, total batches in dataloader: {len(train_dataloader)}')
    return train_dataset, train_dataloader, current_idx if not all_loaded else -1, total_len, total_bytes/target_mem


class CustomArrayDataset(Dataset):

    def __init__(self, x_array, y_array=None, mf_array=None,
                 x_as_static=None, set_for_predicting=False):

        self.y_array = y_array
        self.set_for_predicting = set_for_predicting

        if self.y_array is None and not self.set_for_predicting:
            raise ValueError("CustomArrayDataset:: No y provided and not prediction mode.")

        self.mf_array = mf_array
        self.x_array = []

        # ============================================================
        # CASE 1 ─ Meta Features exist
        # ============================================================
        if self.mf_array is not None:

            if len(x_array) != len(mf_array):
                raise ValueError("Length of x_array and mf_array must match.")

            # ============================================================
            # TRAINING MODE → STRICT GLOBAL VALIDATION
            # ============================================================
            if not self.set_for_predicting:

                if x_as_static is None or len(x_as_static) == 0:
                    valid_x_as_static = None
                else:
                    n_features_x = x_array[0].shape[1]
                    valid_x_as_static = []

                    # ------ STRICT CHECK ------
                    for col_idx in x_as_static:

                        # 1) Bounds check
                        if not (0 <= col_idx < n_features_x):
                            raise ValueError(
                                f"[Dataset] ERROR: x_as_static index {col_idx} "
                                f"is outside feature dimension {n_features_x}."
                            )

                        # 2) Check staticness in ALL samples
                        for s_idx, x_s in enumerate(x_array):
                            col = x_s[:, col_idx]
                            if not np.allclose(col, col[0], atol=1e-6):
                                # STRICT FAIL
                                raise ValueError(
                                    f"[Dataset] ERROR: Column {col_idx} is NOT static "
                                    f"in sample {s_idx}. Cannot treat as static."
                                )

                        # Passed → static in all samples
                        valid_x_as_static.append(col_idx)

                    if len(valid_x_as_static) == 0:
                        valid_x_as_static = None

            # ============================================================
            # PREDICTION MODE → assume training verified x_as_static
            # ============================================================
            else:
                valid_x_as_static = x_as_static

            # ============================================================
            # PER-SAMPLE PROCESSING
            # ============================================================
            for i, x in enumerate(x_array):

                # -------- Clean MF to 1D array --------
                mf = np.asarray(self.mf_array[i], dtype=np.float32)
                if mf.ndim != 1:
                    mf = mf.reshape(-1)

                # -------- Extract static X→MF --------
                if valid_x_as_static is not None and len(valid_x_as_static) > 0:
                    static_vals = []

                    for col_idx in valid_x_as_static:

                        if col_idx >= x.shape[1]:
                            raise ValueError(
                                f"[Dataset] ERROR: static column {col_idx} larger than feature dimension {x.shape[1]}."
                            )

                        col = x[:, col_idx]

                        # In prediction: ensure static
                        if self.set_for_predicting:
                            if not np.allclose(col, col[0], atol=1e-6):
                                print(
                                    f"[Predict] WARNING: x_as_static col {col_idx} "
                                    f"not constant → Skipping this static feature."
                                )
                                continue

                        static_vals.append(col[0])

                    # Append static X columns to MF
                    if len(static_vals) > 0:
                        static_vals = np.array(static_vals, dtype=np.float32)
                        mf = np.concatenate([mf, static_vals], axis=0)

                    # Remove static columns from X (sorted order)
                    cols_sorted = sorted(valid_x_as_static)
                    x = np.delete(x, cols_sorted, axis=1)

                # -------- Store final sample --------
                self.x_array.append([x, mf])

        # ============================================================
        # CASE 2 ─ No MF → only X provided
        # ============================================================
        else:
            self.x_array = x_array

        # ---------------- DEBUG OUTPUT ----------------
        print(f"DATASET EXAMPLE X shape {self.x_array[0][0].shape}")
        print(f"DATASET EXAMPLE MF shape {self.x_array[0][1].shape}")
        if not self.set_for_predicting:
            print(f"DATASET EXAMPLE Y shape {self.y_array[0].shape}")





    def __len__(self):
        return len(self.x_array)

    def __getitem__(self, index):
        x_sample = self.x_array[index]  # e.g. [X_data, MF_data]

        x_converted = []
        for part in x_sample:
            if isinstance(part, torch.Tensor):
                x_converted.append(part.float())
            else:
                x_converted.append(torch.tensor(part, dtype=torch.float32))

        if self.set_for_predicting:
            # ---- FIX: make it explicit (past_covariates, static_covariates)
            past_cov = x_converted[0].unsqueeze(0)  # (1, L, F)
            static_cov = x_converted[1].unsqueeze(0) if len(x_converted) > 1 else None
            # print(
                # f"Dataset returning (predict): past_cov={past_cov.shape}, static_cov={None if static_cov is None else static_cov.shape}")
            return (past_cov, static_cov)

        else:
            y_sample = self.y_array[index]
            y_converted = torch.tensor(y_sample, dtype=torch.float32)

            # If target is 1D, reshape into (output_chunk_length, n_targets)
            if y_converted.dim() == 1:
                y_converted = y_converted.unsqueeze(0)
                
            # print(f'Dataset returning (train): x={ [part.shape for part in x_converted] }, y={y_converted.shape}')
            return x_converted, y_converted


def prepare_train_dataset_and_dataloader_from_custom_samples_stored(
        x_samples_paths: List[str],
        y_samples_paths: List[str],
        dataloader_args: dict,
        mf_samples_paths: List[str]=None,
        device_memory_to_account: torch.device = torch.device('cpu'),
        limiter: float = 0.5,
        start_idx: int = 0,
        x_as_static=None,
) -> Tuple[Dataset, DataLoader, int, int, float]:
    print(f'prepare_train_dataset_and_dataloader_from_custom_samples_stored called with device : {device_memory_to_account}')
    '''
    Load numpy x,y samples from disk into memory up to device memory limits,
    create Dataset and DataLoader.

    Params:
    - x_samples_paths: list of file paths storing numpy arrays of (X_data, MF_data) tuples/lists
    - y_samples_paths: list of file paths storing numpy arrays (targets)
    - dataset_creation_function: function taking loaded x_samples and y_samples lists returning Dataset
    - dataloader_args: dictionary of DataLoader kwargs

    Returns:
    - train_dataset (Dataset)
    - train_dataloader (DataLoader)
    - next_start_idx (int): index to continue loading from on next call (-1 means all loaded)
    - total_samples_loaded (int): total number of samples loaded
    - ratio_mem_used (float): fraction of device memory capacity used (estimate)
    '''

    if limiter <= 0 or limiter > 1:
        limiter = 0.5

    if device_memory_to_account not in ['cpu', 'cuda']:
        device_memory_to_account = 'cpu'

    total_batches = len(x_samples_paths)
    current_idx = start_idx
    # max_mem = torch.cuda.get_device_properties(
    #     device_memory_to_account).total_memory if device_memory_to_account == 'cuda' else torch.cuda.memory_allocated(
    #     device_memory_to_account) if device_memory_to_account == 'cpu' else 0
    if isinstance(device_memory_to_account, torch.device) and device_memory_to_account.type == 'cuda':
        max_mem = torch.cuda.get_device_properties(device_memory_to_account).total_memory
    else:
        import psutil
        max_mem = psutil.virtual_memory().available

    if max_mem == 0:
        import psutil
        max_mem = psutil.virtual_memory().available

    target_mem = max_mem * limiter

    loaded_x = []
    loaded_y = []
    used_mf = False
    if mf_samples_paths is not None:
        used_mf = True
    if used_mf:
        loaded_mf = []
    total_bytes = 0
    total_samples_loaded = 0

    while current_idx < total_batches:
        x_size = os.path.getsize(x_samples_paths[current_idx])
        y_size = os.path.getsize(y_samples_paths[current_idx])
        if used_mf:
            mf_size = os.path.getsize(mf_samples_paths[current_idx])
        estimated_size = x_size + y_size
        if used_mf: estimated_size+=mf_size

        if total_bytes + estimated_size > target_mem:
            break

        with open(x_samples_paths[current_idx], 'rb') as fx, open(y_samples_paths[current_idx], 'rb') as fy:
            x_data = np.load(fx, allow_pickle=True)
            y_data = np.load(fy, allow_pickle=True)
        if used_mf:
            with open(mf_samples_paths[current_idx], 'rb') as fmf:
                mf_data = np.load(fmf, allow_pickle=True)

        loaded_x.extend(x_data)
        loaded_y.extend(y_data)
        if used_mf:
            loaded_mf.extend(mf_data)

        total_bytes += estimated_size
        total_samples_loaded += len(y_data)
        current_idx += 1

        gc.collect()

    if current_idx == total_batches:
        next_start_idx = -1
    else:
        next_start_idx = current_idx

    from torch.utils.data import Dataset



    train_dataset = CustomArrayDataset(loaded_x, loaded_y, mf_array=loaded_mf if used_mf else None, x_as_static=x_as_static)

    train_dataloader = DataLoader(
        train_dataset,
        **dataloader_args
    )
    ratio_mem_used = total_bytes / target_mem
    return train_dataset, train_dataloader, next_start_idx, total_samples_loaded, ratio_mem_used


def prepare_train_dataset_and_dataloader_from_custom_samples(
        x_samples,
        y_samples,
        dataloader_args: dict,
        mf_samples=None,
        x_as_static=None

) -> Tuple[Dataset, DataLoader]:

    train_dataset = CustomArrayDataset(x_array=x_samples, y_array=y_samples, mf_array=mf_samples if mf_samples is not None else None, x_as_static=x_as_static)
    train_dataloader = DataLoader(
        train_dataset,
        **dataloader_args
    )
    return train_dataset, train_dataloader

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

def transfer_dataloader_in_gpu_for_custom_train_loops(dataloader: DataLoader,
                                                      device: torch.device = torch.device('cuda'),
                                                      ):
    """
    Params:
    - dataloader: DataLoader to transfer to GPU memory
    - device: torch.device, should be 'cuda' for GPU transfer
    """

    if device == torch.device('cpu'):
         raise ValueError("Device must be 'cuda' for GPU transfer")


    chunk_dir = f"chunk_samples"
    os.makedirs(chunk_dir, exist_ok=True)
    print(f"Saving {len(dataloader)} samples for current chunk to disk...")
    all_types_with_idxs = []
    for batch_idx, batch in tqdm(enumerate(dataloader), desc="Saving dataloader batches"):
        if batch is None:
            continue
        batch_clean = sanitize_batch(batch, batch_idx)
        all_types_with_idxs.append((type(batch_clean), batch_idx))
        # Make sure all tensors are on CPU before saving
        batch_cpu = tuple(x.cpu() if torch.is_tensor(x) else x for x in batch_clean)
        torch.save(batch_cpu, os.path.join(chunk_dir, f"batch_{batch_idx}.pt"))

    all_types = [t for t, idx in all_types_with_idxs]
    # Count occurrences of each type
    unique_types_counts = Counter(all_types)
    # Print the counts
    print(f'Statistics of saved/stored items of Dataloader:')
    for t, count in unique_types_counts.items():
        print(f"\tType {t} stored {count} times")
    print(f"Stored {len(dataloader)} batches in {chunk_dir} with types: {dict(unique_types_counts)}")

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

    print(f"All {len(gpu_batches)} batches loaded into GPU memory")

    return


# print(torch.cuda.get_device_properties(torch.device('cuda')).total_memory)
# print(psutil.virtual_memory().available)
#old scraps of gpu train, check them later:
# if torch.cuda.is_available():
    #     print(f'Using GPU for training: {torch.cuda.get_device_name(0)}')
    #     # Create a single Trainer once for all training
    #     gpu_logger = GPUUsageLogger(loggerTXT)
    #     speed_logger = BatchSpeedLogger(loggerTXT)
    #     pl_trainer = pl.Trainer(
    #         max_epochs=dedicated_epochs,
    #         accelerator='cuda',
    #         devices=1,
    #         gradient_clip_val=1.0,
    #         precision=32,  # start safe, try 16 later
    #         deterministic=False,  # match CPU logic
    #         # precision='16-mixed',  # optional for speedup
    #         callbacks=[loss_logger, PrintDeviceCallback(), gpu_logger, speed_logger],
    #         enable_checkpointing=False,
    #         logger=logger,
    #     )
    #
    #     iteration = 0
    #     trainloss_batches = []
    #
    #     while iteration < total_iterations:
    #         iteration += 1
    #         print(f"\nStarting training iteration {iteration}/{total_iterations}")
    #         pbar = tqdm(range(0, n_batches, batch_training_chunk_size),
    #                     desc=f"Batch-training TSMixer, iteration: {iteration}", unit="batch")
    #
    #         for idx, start in enumerate(pbar):
    #             # Load and concatenate chunk of batches exactly as before
    #             X_list, Y_list, MF_list = [], [], []
    #             for i in range(start, min(start + batch_training_chunk_size, n_batches)):
    #                 X_list.append(np.load(x_paths[i]))
    #                 Y_list.append(np.load(y_paths[i]))
    #                 if mf_paths is not None:
    #                     MF_list.append(np.load(mf_paths[i]))
    #
    #             X_chunk = np.concatenate(X_list, axis=0)
    #             Y_chunk = np.concatenate(Y_list, axis=0)
    #             MF_chunk = np.concatenate(MF_list, axis=0) if (mf_paths is not None and len(MF_list) > 0) else None
    #
    #             past_covariates, train_series = DataPreparation.prepare_timeseries_without_scaling(
    #                 X_data=X_chunk, Y_data=Y_chunk, Meta_Features=MF_chunk)
    #
    #             train_dataset = model._build_train_dataset(
    #                 series=train_series,
    #                 past_covariates=past_covariates,
    #                 future_covariates=None,
    #                 sample_weight=None,
    #                 max_samples_per_ts=None
    #             )
    #
    #             train_dataloader = DataLoader(
    #                 train_dataset,
    #                 batch_size=model.batch_size,
    #                 shuffle=False,
    #                 num_workers=0,
    #                 collate_fn=model._batch_collate_fn  # Use your existing collate fn here
    #             )
    #
    #             # If needed, update steps per epoch in custom loss
    #             if custom_train_loss is not None:
    #                 try:
    #                     total_samples = X_chunk.shape[0]
    #                     steps_per_epoch = int(np.ceil(total_samples / 32))
    #                     pl_module.train_criterion.set_steps_per_epoch(steps_per_epoch)
    #                 except Exception as e:
    #                     print("Error setting steps_per_epoch in custom train loss. Continuing without it.")
    #                     loggerTXT.log_extr('Error setting steps_per_epoch in custom train loss. Continuing without it.')
    #
    #             start_time = time.time()
    #
    #             # Run training for this chunk ONLY; trainer max_epochs governs total epochs per call
    #             pl_trainer.fit(pl_module, train_dataloader)
    #
    #             train_loss = pl_trainer.callback_metrics.get('train_loss')
    #             avg_loss, last_loss = loss_logger.previous_sessions_avg_last[
    #                 -1] if loss_logger.previous_sessions_avg_last else (None, None)
    #
    #             batch_index = start // batch_training_chunk_size
    #             if batch_index < len(trainloss_batches):
    #                 trainloss_batches[batch_index] = train_loss.item() if train_loss is not None else float('inf')
    #             else:
    #                 trainloss_batches.append(train_loss.item() if train_loss is not None else float('inf'))
    #
    #             loggerTXT.log_extr(f'pass {iteration} out of {total_iterations}')
    #             loggerTXT.new_batch(start)
    #             loggerTXT.log_train_loss(epochs_used=dedicated_epochs, avg_loss=avg_loss, last_loss=train_loss)
    #
    #             if isinstance(activation, LinearCombinationActivators):
    #                 current_weights = activation.get_weights()
    #                 loggerTXT.just_log(f'\t\tCurrent activation weights: {current_weights}')
    #
    #             loggerTXT.just_log(f'Batch Train Time: {time.time() - start_time:.2f} seconds')
    #
    #         # Break early if all batches have train loss under 0.01
    #         if all(loss < 0.01 for loss in trainloss_batches):
    #             print(f"\nAll batches achieved train loss under 0.01 after {iteration} iterations.")
    #             break
    #     else:
    #         print(f"\nReached max iterations ({total_iterations}) without all batches under 0.01 loss.")
    # if torch.cuda.is_available():
    #     print(f'Using GPU for training: {torch.cuda.get_device_name(0)}')
    #     torch.set_float32_matmul_precision("high")  # enable tensor cores
    #     gpu_logger = GPUUsageLogger(loggerTXT)
    #     speed_logger = BatchSpeedLogger(loggerTXT)
    #
    #     # Create trainer ONCE, keep alive across all iterations
    #     pl_trainer = pl.Trainer(
    #         max_epochs=dedicated_epochs,
    #         accelerator='cuda',
    #         devices=1,
    #         gradient_clip_val=1.0,
    #         precision="16-mixed",  # mixed precision for speedup
    #         deterministic=False,
    #         callbacks=[loss_logger, PrintDeviceCallback(), gpu_logger, speed_logger],
    #         enable_checkpointing=False,
    #         logger=logger,
    #     )
    #
    #     iteration = 0
    #     trainloss_batches = []
    #
    #     while iteration < total_iterations:
    #         iteration += 1
    #         print(f"\nStarting training iteration {iteration}/{total_iterations}")
    #         pbar = tqdm(range(0, n_batches, batch_training_chunk_size),
    #                     desc=f"Batch-training TSMixer, iteration: {iteration}", unit="batch")
    #
    #         for idx, start in enumerate(pbar):
    #             # Load batch chunk
    #             X_list, Y_list, MF_list = [], [], []
    #             for i in range(start, min(start + batch_training_chunk_size, n_batches)):
    #                 X_list.append(np.load(x_paths[i]))
    #                 Y_list.append(np.load(y_paths[i]))
    #                 if mf_paths is not None:
    #                     MF_list.append(np.load(mf_paths[i]))
    #
    #             X_chunk = np.concatenate(X_list, axis=0)
    #             Y_chunk = np.concatenate(Y_list, axis=0)
    #             MF_chunk = np.concatenate(MF_list, axis=0) if (mf_paths is not None and len(MF_list) > 0) else None
    #
    #             past_covariates, train_series = DataPreparation.prepare_timeseries_without_scaling(
    #                 X_data=X_chunk, Y_data=Y_chunk, Meta_Features=MF_chunk)
    #
    #             train_dataset = model._build_train_dataset(
    #                 series=train_series,
    #                 past_covariates=past_covariates,
    #                 future_covariates=None,
    #                 sample_weight=None,
    #                 max_samples_per_ts=None
    #             )
    #
    #             train_dataloader = DataLoader(
    #                 train_dataset,
    #                 batch_size=model.batch_size,
    #                 shuffle=False,
    #                 num_workers=0,
    #                 collate_fn=model._batch_collate_fn
    #             )
    #
    #             if custom_train_loss is not None:
    #                 try:
    #                     total_samples = X_chunk.shape[0]
    #                     steps_per_epoch = int(np.ceil(total_samples / 32))
    #                     pl_module.train_criterion.set_steps_per_epoch(steps_per_epoch)
    #                 except Exception as e:
    #                     loggerTXT.log_extr(f'Error setting steps_per_epoch: {e}')
    #
    #             start_time = time.time()
    #
    #             # ✅ Key change: keep the trainer, but pass ckpt_path=None
    #
    #             pl_trainer.fit_loop.max_epochs += dedicated_epochs
    #             pl_trainer.fit(pl_module, train_dataloaders=train_dataloader, ckpt_path=None)
    #
    #             train_loss = pl_trainer.callback_metrics.get('train_loss')
    #             avg_loss, last_loss = loss_logger.previous_sessions_avg_last[
    #                 -1] if loss_logger.previous_sessions_avg_last else (None, None)
    #
    #             batch_index = start // batch_training_chunk_size
    #             if batch_index < len(trainloss_batches):
    #                 trainloss_batches[batch_index] = train_loss.item() if train_loss is not None else float('inf')
    #             else:
    #                 trainloss_batches.append(train_loss.item() if train_loss is not None else float('inf'))
    #
    #             loggerTXT.log_extr(f'pass {iteration} out of {total_iterations}')
    #             loggerTXT.new_batch(start)
    #             loggerTXT.log_train_loss(epochs_used=dedicated_epochs, avg_loss=avg_loss, last_loss=train_loss)
    #
    #             if isinstance(activation, LinearCombinationActivators):
    #                 loggerTXT.just_log(f'\t\tCurrent activation weights: {activation.get_weights()}')
    #
    #             loggerTXT.just_log(f'Batch Train Time: {time.time() - start_time:.2f} seconds')
    #
    #         if all(loss < 0.01 for loss in trainloss_batches):
    #             print(f"\nAll batches achieved train loss under 0.01 after {iteration} iterations.")
    #             break
    #     else:
    #         print(f"\nReached max iterations ({total_iterations}) without all batches under 0.01 loss.")