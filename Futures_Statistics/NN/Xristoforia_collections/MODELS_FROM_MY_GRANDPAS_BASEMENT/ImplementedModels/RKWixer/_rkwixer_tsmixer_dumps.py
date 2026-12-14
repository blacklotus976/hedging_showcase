
def model_architecture(custom_train_loss=None,
                       use_ReduceLROnPlateau: str = 'reduce_on_plateau',
                       custom_optimizer: str = 'ranger',
                       n_epochs=350,
                       activation: nn.Module = torch.nn.SiLU(),  # can be str or nn.Module,
                       accelerator: str = 'gpu',
                       batch_size=128,
                       seq_len=350,
                       output_chunk_length=60,
                       use_lookahead: bool = True,
                       precision='32-true'
                       ):
    if '16' in str(precision) and accelerator != 'gpu':
        raise ValueError("16-bit precision is only supported with GPU accelerator.")
    print(f'use look ahead is {use_lookahead}')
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
            "devices": -1,
            "precision": precision,  # preferred for GPU; '16-mixed' if AMP enabled/stable
            "deterministic": False,
            "enable_checkpointing": False,
            # "gradient_clip_val": 0.5,
            # "gradient_clip_algorithm": 'norm',
        }
    elif accelerator == 'cpu':
        print('Using CPU for training')
        pl_trainer_kwargs = {
            "callbacks": [train_loss_logger, nan_Detector],
            "accelerator": "cpu",
            "precision": precision,
            # "gradient_clip_val": 0.5,
            # "gradient_clip_algorithm": 'norm',
        }
    else:
        raise ValueError(f"Invalid accelerator: {accelerator}. Choose 'gpu' or 'cpu'.")

    model_kwargs = {
        'input_chunk_length': seq_len,
        'output_chunk_length': output_chunk_length,
        'n_epochs': n_epochs,
        'n_blocks': 4,
        'hidden_size': 96,  # 96,
        'use_lookahead': use_lookahead,
        'dropout': 0.05,
        'random_state': 42,
        'optimizer_kwargs': {"lr": 0.00005},
        'batch_size': batch_size,  # 64,
        'pl_trainer_kwargs': pl_trainer_kwargs,
        'loss_fn': custom_train_loss,
        'activation': activation if activation_is_string else 'ReLU'  # fallback string if not string
    }
    print(model_kwargs['pl_trainer_kwargs'])
    if activation_is_string:
        # Use the original TSMixer classes depending on scheduler or optimizer flags
        if use_ReduceLROnPlateau != 'none' or custom_optimizer != 'none':
            ModelClass = RKWixer
            model_kwargs['optimizer_type'] = custom_optimizer
            model_kwargs['lr_scheduler_type'] = use_ReduceLROnPlateau
            # model_kwargs['use_lookahead'] = use_lookahead
        else:
            ModelClass = TSMixerModel
    else:
        # Non-string activation means use custom class that supports activation modules
        ModelClass = RKWixer
        model_kwargs['optimizer_type'] = custom_optimizer
        # model_kwargs['use_lookahead'] = use_lookahead
        model_kwargs['lr_scheduler_type'] = use_ReduceLROnPlateau
        model_kwargs['activation'] = activation  # Here pass the nn.Module activation object

    # Instantiate the model
    model = ModelClass(**model_kwargs)
    print("Checking activation module in internal _TSMixerModule:")
    try:
        print(f"Internal activation module: {model.model.activation}")
    except Exception:
        print("Failed to access model.model.activation. It might be None or uninitialized yet.")
    return model, pl_trainer_kwargs





class TrainerWrapper:
    def __init__(self, trainer: Trainer):
        # Store the original trainer
        object.__setattr__(self, '_trainer', trainer)

    def __getattribute__(self, name):
        if name == 'reset_train_dataloader':
            # Return the custom method on this wrapper
            return self.reset_train_dataloader
        else:
            # Forward all other attribute accesses to the wrapped Trainer
            _trainer = object.__getattribute__(self, '_trainer')
            return getattr(_trainer, name)

    def reset_train_dataloader(self):
        # Calls the internal Lightning method to reload the train dataloader
        # WARNING: uses private API and may break on future Lightning versions
        _trainer = object.__getattribute__(self, '_trainer')
        _trainer._call_and_handle_interrupt(_trainer._reload_train_dataloader)

class CustomTrainer(Trainer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)  # Initialize base Trainer properly

    def reset_train_dataloader(self):
        # Use internal method to reload train dataloader
        self.fit_loop.setup_data()


class GPUDatasetWrapper(torch.utils.data.Dataset):
    def __init__(self, base_dataset, device):
        self.base_dataset = base_dataset
        self.device = device
        self.gpu_items_cache = {}  # for lazy caching

    def move_to_device(self,obj):
        """Recursively move tensors (and numpy arrays) in obj to device."""
        if torch.is_tensor(obj):
            return obj.to(self.device)
        elif isinstance(obj, np.ndarray):
            return torch.from_numpy(obj).float().to(self.device)
        elif isinstance(obj, (list, tuple)):
            return type(obj)(self.move_to_device(x) for x in obj)
        elif isinstance(obj, dict):
            return {k: self.move_to_device(v) for k, v in obj.items()}
        elif obj is None:
            return None
        else:
            return obj


    def move_everything_to_gpu(self):
        # Eagerly move all relevant attributes to GPU recursively
        for attr_name in dir(self.base_dataset):
            if attr_name.startswith('_'):
                continue  # skip private attrs
            attr = getattr(self.base_dataset, attr_name)
            if isinstance(attr, (list, tuple)):
                gpu_attr = []
                for x in tqdm(attr, desc=f'Moving {attr_name} to GPU'):
                    gpu_attr.append(self.move_to_device(x))
                # Preserve original type
                gpu_attr = tuple(gpu_attr) if isinstance(attr, tuple) else gpu_attr
                setattr(self.base_dataset, attr_name, gpu_attr)
            elif isinstance(attr, np.ndarray):
                setattr(self.base_dataset, attr_name, torch.tensor(attr, device=self.device))
        print("Finished eager moving attributes to GPU.")

    def check_device_of_attributes(self):
        gpu_attrs = set()
        cpu_attrs = set()
        for attr_name in dir(self.base_dataset):
            if attr_name.startswith('_'):
                continue
            attr = getattr(self.base_dataset, attr_name)

            def check_attr(x):
                if isinstance(x, torch.Tensor):
                    return 'gpu' if x.device.type == 'cuda' else 'cpu'
                if isinstance(x, (list, tuple)):
                    for elem in x:
                        device = check_attr(elem)
                        if device:
                            return device
                return None

            device_type = check_attr(attr)
            if device_type == 'gpu':
                gpu_attrs.add(attr_name)
            elif device_type == 'cpu':
                cpu_attrs.add(attr_name)
        print(f'GPU attributes: {gpu_attrs}')
        print(f'CPU attributes: {cpu_attrs}')

    def move_items_to_gpu_lazy(self, start_idx=0, end_idx=None):
        if end_idx is None:
            end_idx = len(self)
        for idx in tqdm(range(start_idx, end_idx), desc="Lazy moving items to GPU"):
            item = self.base_dataset[idx]
            gpu_item = self.move_to_device(item)
            self.gpu_items_cache[idx] = gpu_item


    def __len__(self):
        return len(self.base_dataset)


    def __getitem__(self, idx):
        if idx in self.gpu_items_cache:
            print(f'Returning --in gpu-- cached item for index {idx}:\n\ttype:{type(self.gpu_items_cache[idx])}')
            return self.gpu_items_cache[idx]
        item = self.base_dataset[idx]
        gpu_item = self.move_to_device(item)
        print(f'Returning --not in gpu-- item for index {idx}:\n\ttype:{type(gpu_item)}')
        return gpu_item



def train_tsmixer(dfs, window_size, columns_to_drop, normalizing_features, log_normalizing_features, pct_normalizing_features, wanted_validation_n=None, wanted_validation_mode='hour', accepted_range=None, step='custom', scaling_method='minmax', use_meta_features=True, show_data_analysis=False, debug_statements=True, output_chunk=1,show_shap_analysis=True, custom_y_targets_func=None, custom_y_targets=None):
    """
    Trains a TSMixer-based model.

    :param dfs: DataFrames containing market data.
    :param window_size: Number of past steps to use as input.
    :param columns_to_drop: Columns to drop from the DataFrame.
    :param non_normalzing_features: Features to keep as is.
    :param accepted_range: Range of acceptable values for the target variable.
    :param step: Step size for moving the window.

    :...
    :return: Trained model and scalers.
    """

    dataobj = DataPreparation.prepare_data(
        dfs=dfs,window_size=window_size,
        columns_to_drop=columns_to_drop,
        normalizing_features=normalizing_features,
        log_normalizing_features=log_normalizing_features,
        pct_normalizing_features=pct_normalizing_features,
        wanted_validation_n=wanted_validation_n,
        wanted_validation_mode=wanted_validation_mode,
        accepted_range=accepted_range,
        step=step,
        normalize_per_sample=True,
        use_meta_features=use_meta_features, show_data_analysis=show_data_analysis,
        debug_statements=debug_statements,
        target_column='close',
        output_chunk=output_chunk, request_features_names_in_order=True,
        request_copy_with_extended_targets=True,
        custom_y_targets=custom_y_targets,
        custom_y_targets_func=custom_y_targets_func,
    )

    X_DATA = dataobj['X_DATA']
    random_sample_example_id = int(len(dataobj['X_DATA']) / 2)
    X_DATA_NAMES = dataobj['features_names_ordered']
    Y_DATA = dataobj['Y_DATA_EXT']
    if use_meta_features:
        MF_DATA = dataobj['MF_DATA']
        MF_DATA_NAMES = dataobj['meta_features_ordered']
        len_of_mf_sample_is = len(MF_DATA[random_sample_example_id])
    else:
        MF_DATA = None
    len_of_x_sample_is = len(X_DATA[random_sample_example_id][0])

    for i in range(len_of_x_sample_is):
        try:
            print(f'X NAME: [{X_DATA_NAMES[i]}], VALUE: [{X_DATA[random_sample_example_id][0][i]}]')
        except IndexError:
            try:
                print(f'X NAME: [{X_DATA_NAMES[i]}], VALUE: [OUT OF RANGE - MISSING - TRAIN MISMATCH]')
            except IndexError:
                print(
                    f'X NAME: [OUT OF RANGE - MISSING - TRAIN MISMATCH], VALUE: [{X_DATA[random_sample_example_id][0][i]}]')
    if use_meta_features:
        for i in range(len_of_mf_sample_is):
            print(f'MF NAME: [{MF_DATA_NAMES[i]}], VALUE: [{MF_DATA[random_sample_example_id][i]}]')

    print(
        f'example is :\nX: {[random_sample_example_id][0]}\nY: {dataobj['Y_DATA'][random_sample_example_id]}\nY_EXT:  {dataobj['Y_DATA_EXT'][random_sample_example_id]}\nMF:  {dataobj['MF_DATA'][random_sample_example_id] if use_meta_features else 'not used'}')
    print(f'feature anmes:  {dataobj['features_names_ordered']}')
    if use_meta_features:
        print(f'meta features anmes : {dataobj['meta_features_ordered']}')

    n_samples, seq_len, n_features = np.array(X_DATA.shape)
    print(f'X shape is: \nn_samples: {n_samples}\nwindow_size: {seq_len}\nfeatures in each row: {n_features}')
    print(f'So x samples can be described as : {n_samples} * [{seq_len}x{n_features}]')
    ny_samples, yseq_len, y_targets = len(Y_DATA), len(Y_DATA[0]), len(Y_DATA[0][0]) if (isinstance(Y_DATA[0], list) or  isinstance(Y_DATA[0], tuple) or isinstance(Y_DATA[0], np.ndarray)) else 1
    print(f'Y shape is: \nn_samples: {ny_samples}\nwindow_size: {yseq_len}\ntargets in each row: {y_targets}')
    print(f'So y samples can be described as : {ny_samples} * [{yseq_len}x{y_targets}]')

    return train_core(X_DATA, Y_DATA, scaling_method=scaling_method, Meta_Features=MF_DATA, use_Shap=False)


def train_tsmixer_hedge(dfs, target_columns, window_size, columns_to_drop, normalizing_features, log_normalizing_features, pct_normalizing_features, wanted_validation=None, step='custom', output_chunk=1, scaling_method='minmax',show_data_analysis=False, use_meta_features=True):
    """
    Trains a TSMixer-based model.

    :param dfs: DataFrames containing market data.
    :param window_size: Number of past steps to use as input.
    :param columns_to_drop: Columns to drop from the DataFrame.
    :param non_normalzing_features: Features to keep as is.
    :param accepted_range: Range of acceptable values for the target variable.
    :param step: Step size for moving the window.

    :...
    :return: Trained model and scalers.
    """
    dataobj = DataPreparation.prepare_data_hedge(
        dfs=dfs, window_size=window_size,
        columns_to_drop=columns_to_drop,
        normalizing_features=normalizing_features,
        log_normalizing_features=log_normalizing_features,
        pct_normalizing_features=pct_normalizing_features,
        wanted_validation=wanted_validation,
        step=step,
        normalize_per_sample=True,
        use_meta_features=use_meta_features, show_data_analysis=show_data_analysis, #show_data_analysis,
        debug_statements=True,
        target_columns=target_columns,
        output_chunk=output_chunk, request_features_names_in_order=True,
        request_copy_with_extended_targets=True,)

    X_DATA  = dataobj['X_DATA']
    random_sample_example_id = int(len(dataobj['X_DATA']) / 2)
    X_DATA_NAMES = dataobj['features_names_ordered']
    Y_DATA = dataobj['Y_DATA']
    MF_DATA = dataobj['MF_DATA']
    MF_DATA_NAMES = dataobj['meta_features_ordered']
    len_of_x_sample_is = len(X_DATA[random_sample_example_id][0])
    len_of_mf_sample_is = len(MF_DATA[random_sample_example_id])
    for i in range(len_of_x_sample_is):
        try:
            print(f'X NAME: [{X_DATA_NAMES[i]}], VALUE: [{X_DATA[random_sample_example_id][0][i]}]')
        except IndexError:
            try:
                print(f'X NAME: [{X_DATA_NAMES[i]}], VALUE: [OUT OF RANGE - MISSING - TRAIN MISMATCH]')
            except IndexError:
                print(f'X NAME: [OUT OF RANGE - MISSING - TRAIN MISMATCH], VALUE: [{X_DATA[random_sample_example_id][0][i]}]')
    for i in range(len_of_mf_sample_is):
        print(f'MF NAME: [{MF_DATA_NAMES[i]}], VALUE: [{MF_DATA[random_sample_example_id][i]}]')


    print(f'example is :\nX: {[random_sample_example_id][0]}\nY: {dataobj['Y_DATA'][random_sample_example_id]}\nMF:  {dataobj['MF_DATA'][random_sample_example_id]}')
    print(f'feature anmes:  {dataobj['features_names_ordered']}')
    print(f'meta features anmes : {dataobj['meta_features_ordered']}')
    print(f'output_chunk is {output_chunk}')
    n_samples, seq_len, n_features = np.array(X_DATA).shape
    print(f'X shape is: \nn_samples: {n_samples}\nwindow_size: {seq_len}\nfeatures in each row: {n_features}')
    print(f'So x samples can be described as : {n_samples} * [{seq_len}x{n_features}]')
    ny_samples, yseq_len, y_targets = len(Y_DATA), len(Y_DATA[0]), len(Y_DATA[0][0]) if (
            isinstance(Y_DATA[0][0], list) or isinstance(Y_DATA[0][0], tuple) or isinstance(Y_DATA[0][0],
                                                                                            np.ndarray)) else 1
    print(f'Y shape is: \nn_samples: {ny_samples}\nwindow_size: {yseq_len}\ntargets in each row: {y_targets}')
    print(f'So y samples can be described as : {ny_samples} * [{yseq_len}x{y_targets}]')


    # if use_meta_features:
    #     X_DATA, Y_DATA, MF_DATA = DataPreparation.SmOtE(X_DATA, Y_DATA, MF_DATA)
    # else:
    #     X_DATA, Y_DATA = DataPreparation.SmOtE(X_DATA, Y_DATA)
    if use_meta_features:
        X_DATA, Y_DATA, MF_DATA = DataPreparation.SmOtE_with_PCA_augmentation(X_DATA, Y_DATA, MF_DATA)
    else:
        X_DATA, Y_DATA = DataPreparation.SmOtE_with_PCA_augmentation(X_DATA, Y_DATA)
    custom_loss = HedgeTrainLoss.CustomLossDarts()
    return train_core(X_DATA, Y_DATA, scaling_method=scaling_method, Meta_Features=MF_DATA, use_Shap=False, custom_train_loss=custom_loss, avoid_scaling_y=False)


def train_tsmixer_hedge_memory_efficient(df_file_paths, target_columns, window_size, columns_to_drop, normalizing_features, log_normalizing_features, pct_normalizing_features, wanted_validation=None, step='custom', output_chunk=1, scaling_method='minmax',show_data_analysis=False, use_meta_features=True, batch_dir="./processed_batches", origina_folder_with_dfs_to_erase = "./train_batches", sequential_output=True):
    """
        Loads and processes each data chunk (df) separately from disk, extracts samples, saves X,Y,MF to .npy,
        and keeps track of their locations for later training.
        """
    os.makedirs(batch_dir, exist_ok=True)
    total_samples = 0
    # These will store file paths for each chunk's prepared data (not arrays!)
    x_paths, y_paths, mf_paths = [], [], []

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
        dataobj = DataPreparation.prepare_data_hedge(
            dfs=[df],  # still expects a list!
            window_size=window_size,
            columns_to_drop=columns_to_drop,
            normalizing_features=normalizing_features,
            log_normalizing_features=log_normalizing_features,
            pct_normalizing_features=pct_normalizing_features,
            wanted_validation=wanted_validation,
            step=step,
            normalize_per_sample=True,
            use_meta_features=use_meta_features,
            show_data_analysis=show_data_analysis,
            debug_statements=(file_idx == 0),  # Only print for first chunk?
            target_columns=target_columns,
            output_chunk=output_chunk,
            request_features_names_in_order=(file_idx == 0),
            request_extended_targets=sequential_output,
        )
        if dataobj['NOT_EMPTY']:
            del df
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

    # Remove the folder and ALL its contents (files and subfolders)
    if os.path.exists(origina_folder_with_dfs_to_erase):
        shutil.rmtree(origina_folder_with_dfs_to_erase)
        print(f"Removed/Cleaned training folder {origina_folder_with_dfs_to_erase}")
    else:
        print(f"Folder {origina_folder_with_dfs_to_erase} does not exist")
    print(f"\nPrepared {len(x_paths)} batches; ready for streaming training!")

    ## --- SHUFFLE PART ---
    print(f'TOTAL SAMPLES ARE : {total_samples}, split into {len(x_paths)} batches.')
    if len(x_paths) > 1:
        x_paths, y_paths, mf_paths, batch_dir = BigDataShuffler.disk_alternating_buffer_shuffle(
            x_paths=x_paths, y_paths=y_paths, mf_paths=mf_paths,
            input_folder=batch_dir, group_mode='random', max_shuffle_depth=1.1
        )
    custom_loss = HedgeTrainLoss.CustomLossDarts()
    return train_core_memory_efficient(x_paths=x_paths, y_paths=y_paths, mf_paths=mf_paths, scaling_method=scaling_method,
                      custom_train_loss=custom_loss, avoid_scaling_y=False)

