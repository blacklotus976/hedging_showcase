import csv
import torch.nn.functional as F
import traceback
import warnings

import numpy as np
import pytorch_lightning as pl
import torch
from pytorch_lightning.callbacks import Callback


class WeightsAndLossesCSVLogger(Callback):
    def __init__(self, csv_path: str):
        self.csv_path = csv_path
        self.header_written = False
        self.file = None
        self.writer = None
        self._cached_modules = None   # lazy cache

    def _cache_modules(self, pl_module):
        """Scan once and store references to relevant modules."""
        cache = {
            'lwsawsl': [],
            'hybrid': [],
            'universal': [],
            'activations': []
        }
        for name, module in pl_module.named_modules():
            cls_name = module.__class__.__name__
            if cls_name == 'LWSAWSL':
                # Store name, expert_names list, and parallel_weights reference
                expert_names = list(module.experts.keys())
                cache['lwsawsl'].append((name, expert_names, module.parallel_weights))
            elif hasattr(module, 'mix_gate') and hasattr(module, 'experts'):
                expert_names = ['Default'] + list(module.experts.keys())
                cache['hybrid'].append((name, expert_names, module.mix_gate, module))
            elif cls_name == 'UniversalLinear' and hasattr(module, 'mix_logits'):
                expert_names = ['linear'] + module.expert_names
                cache['universal'].append((name, expert_names, module.mix_logits))
            elif cls_name == 'LinearCombinationActivators':
                # For activations, we need to call get_weights_dict – but that also loops.
                # We'll cache the module reference and call the method each epoch (lightweight)
                cache['activations'].append((name, module))
        self._cached_modules = cache

    def on_train_epoch_end(self, trainer, pl_module):
        epoch = trainer.current_epoch
        train_loss = trainer.callback_metrics.get('train_loss')
        val_loss = trainer.callback_metrics.get('val_loss')
        if train_loss is None or val_loss is None:
            return

        # Lazy cache initialisation on first epoch
        if self._cached_modules is None:
            self._cache_modules(pl_module)

        row = {
            'epoch': epoch,
            'train_loss': float(train_loss.item()),
            'val_loss': float(val_loss.item())
        }

        # 1. LWSAWSL
        for name, expert_names, weights_param in self._cached_modules['lwsawsl']:
            weights = torch.softmax(weights_param, dim=0).detach().cpu().numpy()
            for exp, w in zip(expert_names, weights):
                row[f"{name}_{exp}"] = float(w)

        # 2. HybridCoreMixer
        for name, expert_names, gate_param, module in self._cached_modules['hybrid']:
            gate_weights = torch.softmax(gate_param, dim=0).detach().cpu().numpy()
            for exp, w in zip(expert_names, gate_weights):
                row[f"{name}_gate_{exp}"] = float(w)

            if getattr(module, '_varying', False):
                hidden_sizes = [module._built_sizes.get(exp, 0) for exp in module._core_names]
                total_hidden = sum(hidden_sizes)
                ff_sizes = [module._built_ffs.get(exp, 0) for exp in module._core_names]
                total_ff = sum(ff_sizes)
                for exp, h in zip(module._core_names, hidden_sizes):
                    row[f"{name}_hidden_{exp}"] = h / total_hidden if total_hidden > 0 else 0.0
                for exp, f in zip(module._core_names, ff_sizes):
                    row[f"{name}_ff_{exp}"] = f / total_ff if total_ff > 0 else 0.0

        # 3. UniversalLinear
        for name, expert_names, logits_param in self._cached_modules['universal']:
            probs = torch.softmax(logits_param, dim=0).detach().cpu().numpy()
            for exp, p in zip(expert_names, probs):
                row[f"{name}_{exp}"] = float(p)

        # 4. Activations
        for name, module in self._cached_modules['activations']:
            act_weights = module.get_weights_dict()
            for act_name, w in act_weights.items():
                row[f"{name}_{act_name}"] = float(w)

        # Write CSV
        if not self.header_written:
            self.file = open(self.csv_path, 'w', newline='')
            self.writer = csv.DictWriter(self.file, fieldnames=row.keys())
            self.writer.writeheader()
            self.header_written = True
        self.writer.writerow(row)
        self.file.flush()

    def on_train_end(self, trainer, pl_module):
        if self.file:
            self.file.close()


class NaNDetectorCallback(Callback):
    '''
    A Callback to identify nan values in the training process,
     either because of slipped nans from training,
    or because of produced nan outputs (eg precision:16-mixed errors)
    '''
    def on_train_batch_end(self, trainer, pl_module, outputs, batch, batch_idx):
        if outputs and torch.isnan(outputs['loss']):
            raise ValueError(f'NaN detected in loss at batch {batch_idx}')
    def on_after_backward(self, trainer, pl_module):
        for name, param in pl_module.named_parameters():
            if param.grad is not None and torch.isnan(param.grad).any():
                raise ValueError(f'NaN detected in gradient of {name}')

class NaNDetectionCallback(Callback):
    '''
    A Callback to identify nan values in the training process,
     either because of slipped nans from training,
    or because of produced nan outputs (eg precision:16-mixed errors)
    +++ shows stack trace of appeared nan value???
    '''


    def on_train_batch_end(self, trainer, pl_module, outputs, batch, batch_idx):
        # Check if loss is NaN
        if outputs is not None and 'loss' in outputs:
            loss = outputs['loss']
            if torch.isnan(loss):
                tb = traceback.format_stack()
                print("NaN detected in loss at batch", batch_idx)
                print("Traceback (most recent calls last):")
                print("".join(tb))
                raise ValueError(f"NaN detected in loss at batch {batch_idx}")

    def on_after_backward(self, trainer, pl_module):
        # Check for NaN gradients in parameters with traceback
        for name, param in pl_module.named_parameters():
            if param.grad is not None and torch.isnan(param.grad).any():
                tb = traceback.format_stack()
                print(f"NaN detected in gradient of parameter '{name}'")
                print("Traceback (most recent calls last):")
                print("".join(tb))
                raise ValueError(f"NaN detected in gradient of parameter '{name}'")


class OptimizerInfoCallback(Callback):
    '''
    Shares info on the selected Optimizer and the LR Scheduler applied
    TODO: make it work for the LOOKAHEAD optimizer wrapper
    '''
    def on_train_start(self, trainer, pl_module):
        optimizers = trainer.optimizers
        for i, opt in enumerate(optimizers):
            if hasattr(opt, 'optimizer'):
                opt = opt.optimizer  # unwrap Lightning optimizer if needed
            print(f"[CALLBACK] Optimizer {i}: {opt.__class__.__name__}")
            for j, param_group in enumerate(opt.param_groups):
                lr = param_group['lr']
                eps = param_group.get('eps', 'N/A')
                print(f"  Param group {j} - LR: {lr}, Eps: {eps}")

    def on_train_epoch_start(self, trainer, pl_module):
        # Print current learning rate(s) at start of each epoch
        optimizers = trainer.optimizers
        for i, opt in enumerate(optimizers):
            if hasattr(opt, 'optimizer'):
                opt = opt.optimizer
            lrs = [pg['lr'] for pg in opt.param_groups]
            print(f"[CALLBACK] Epoch {trainer.current_epoch} - Optimizer {i} learning rates: {lrs}")
    # def on_before_optimizer_step(self, trainer, pl_module, optimizer, opt_idx):
    #     print(f"[CALLBACK] Before optimizer step on optimizer {opt_idx}: {optimizer.__class__.__name__}")



# Callback to update the dataset epoch automatically
class EpochUpdateCallback(pl.Callback):
    '''
    Tries to Update the epoch count in our dynamic Dataset
    Useful for our dynamic Dataset which accepts a formula to modulate data size depending on epochs
    '''
    def __init__(self, ignore_warning=False):
        '''
        Params:
        -ignore_warning:
            Set it to True to avoid throwing a warning about its usage
        '''
        super().__init__()
        if not ignore_warning:
            print(f'/Utilities/AboutCallbacks/CallbacksCollection.py:EpochUpdateCallback::\n\tWarning: You are initializing a Callback specific designed to work with our custom (data per epochs) Datasets.\nIf you know what you are doing you can initialize this Callback with __ignore_warning__ set to __True__.')
            warnings.warn('/Utilities/AboutCallbacks/CallbacksCollection.py:EpochUpdateCallback::\n\tWarning: You are initializing a Callback specific designed to work with our custom (data per epochs) Datasets.\nIf you know what you are doing you can initialize this Callback with __ignore_warning__ set to __True__.')
    def on_train_epoch_start(self, trainer, pl_module):
        # Access the current train DataLoader from the trainer
        dataloader = None

        # trainer.train_dataloader might be a list or CombinedLoader, handle accordingly if needed
        if hasattr(trainer, "train_dataloader"):
            dataloader = trainer.train_dataloader
            # If train_dataloader is callable (unlikely here), call it
            if callable(dataloader):
                dataloader = dataloader()

        # Ensure dataloader and dataset have the set_epoch method
        if dataloader is not None:
            dataset = getattr(dataloader, 'dataset', None)

            if dataset is not None and hasattr(dataset, 'set_epoch'):
                dataset.set_epoch(trainer.current_epoch)
                print(f'called set_epoch on dataset to {trainer.current_epoch}')


class ProgressiveReloadCallback(pl.Callback):
    '''
    Tries to Update the epoch count in our dynamic Dataset
    Useful for our dynamic Dataset which accepts a formula to modulate data size depending on epochs
    '''
    def __init__(self, ignore_warning=False):
        '''
        Params:
        -ignore_warning:
            Set it to True to avoid throwing a warning about its usage
        '''
        super().__init__()
        if not ignore_warning:
            if not ignore_warning:
                print(
                    f'/Utilities/AboutCallbacks/CallbacksCollection.py:EpochUpdateCallback::\n\tWarning: You are initializing a Callback specific designed to work with our custom (data per epochs) Datasets.\nIf you know what you are doing you can initialize this Callback with __ignore_warning__ set to __True__.')
                warnings.warn(
                    '/Utilities/AboutCallbacks/CallbacksCollection.py:EpochUpdateCallback::\n\tWarning: You are initializing a Callback specific designed to work with our custom (data per epochs) Datasets.\nIf you know what you are doing you can initialize this Callback with __ignore_warning__ set to __True__.')

    def on_train_epoch_start(self, trainer, pl_module):
        epoch = trainer.current_epoch
        dataloader = trainer.train_dataloader
        if callable(dataloader):
            dataloader = dataloader()
        ds = getattr(dataloader, "dataset", None)

        if hasattr(ds, "last_fraction") and hasattr(ds, "set_epoch"):
            old_fraction = ds.last_fraction
            ds.set_epoch(epoch)
            if ds.last_fraction != old_fraction:
                # Dataset grew; reload dataloader
                print(f"Reloading dataloader at epoch {epoch}")
                trainer.reset_train_dataloader()




#####################THE FOLLOWING ARE UNDOCUMENTED, CAUTION IN USAGE ############################


class TrainLossLogger(pl.Callback):
    def __init__(self, verbose):
        super().__init__()
        self.train_losses = []
        self.val_losses = []
        self.learning_rates = []
        self.epoch_train_losses = []
        self.epoch_val_losses = []
        self.epoch = 0
        self.verbose = verbose

    def on_train_batch_end(self, trainer, pl_module, outputs, batch, batch_idx):
        # print(trainer.precision)
        loss = None
        if isinstance(outputs, dict) and 'loss' in outputs:
            loss = outputs['loss'].item()
        elif hasattr(outputs, 'item'):
            loss = outputs.item()
        if loss is not None:
            self.train_losses.append(loss)

        optimizers = trainer.optimizers
        if optimizers and len(optimizers) > 0:
            current_lr = optimizers[0].param_groups[0]['lr']
            self.learning_rates.append(current_lr)

    def on_validation_batch_end(self, trainer, pl_module, outputs, batch, batch_idx):
        val_loss = None
        if isinstance(outputs, dict) and 'loss' in outputs:
            val_loss = outputs['loss'].item()
        elif hasattr(outputs, 'item'):
            val_loss = outputs.item()
        if val_loss is not None:
            self.val_losses.append(val_loss)

    def on_train_epoch_end(self, trainer, pl_module):
        if self.train_losses:
            avg_train_loss = np.mean(self.train_losses)
            self.epoch_train_losses.append(avg_train_loss)
            if self.verbose: print(f"Epoch {self.epoch} - Average training loss: {avg_train_loss:.6f}")

        if self.val_losses:
            avg_val_loss = np.mean(self.val_losses)
            self.epoch_val_losses.append(avg_val_loss)
            if self.verbose: print(f"Epoch {self.epoch} - Average validation loss: {avg_val_loss:.6f}")

        self.train_losses = []
        self.val_losses = []
        self.epoch += 1

    def on_train_end(self, trainer, pl_module):
        print(f"Training completed over {self.epoch} epochs.")
        if self.epoch_train_losses:
            print(f"Minimum epoch training loss: {min(self.epoch_train_losses):.6f}")
            print(f"Final epoch training loss: {self.epoch_train_losses[-1]:.6f}")

        if self.epoch_val_losses:
            print(f"Minimum epoch validation loss: {min(self.epoch_val_losses):.6f}")
            print(f"Final epoch validation loss: {self.epoch_val_losses[-1]:.6f}")

        if self.learning_rates:
            print(f"Learning rate stats - min: {min(self.learning_rates):.6f}, max: {max(self.learning_rates):.6f}")

class ContinuousTrainLossLogger(pl.Callback):
    def __init__(self):
        super().__init__()
        self.reset()

    def reset(self):
        self.train_losses = []
        self.val_losses = []
        self.learning_rates = []
        self.epoch_train_losses = []
        self.epoch_val_losses = []
        self.epoch = 0
        self.fit_called = False  # Track if fit() was called

    def on_fit_start(self, trainer, pl_module):
        # Called once at the start of every fit() invocation
        if self.fit_called:
            # Reset if this is a new fit session, not the first
            self.reset()
        self.fit_called = True

    def on_train_batch_end(self, trainer, pl_module, outputs, batch, batch_idx):
        loss = None
        if isinstance(outputs, dict) and 'loss' in outputs:
            loss = outputs['loss'].item()
        elif hasattr(outputs, 'item'):
            loss = outputs.item()
        if loss is not None:
            self.train_losses.append(loss)

        optimizers = trainer.optimizers
        if optimizers and len(optimizers) > 0:
            current_lr = optimizers[0].param_groups[0]['lr']
            self.learning_rates.append(current_lr)

    def on_validation_batch_end(self, trainer, pl_module, outputs, batch, batch_idx):
        val_loss = None
        if isinstance(outputs, dict) and 'loss' in outputs:
            val_loss = outputs['loss'].item()
        elif hasattr(outputs, 'item'):
            val_loss = outputs.item()
        if val_loss is not None:
            self.val_losses.append(val_loss)

    def on_train_epoch_end(self, trainer, pl_module):
        if self.train_losses:
            avg_train_loss = np.mean(self.train_losses)
            self.epoch_train_losses.append(avg_train_loss)
            print(f"Epoch {self.epoch} - Average training loss: {avg_train_loss:.6f}")

        if self.val_losses:
            avg_val_loss = np.mean(self.val_losses)
            self.epoch_val_losses.append(avg_val_loss)
            print(f"Epoch {self.epoch} - Average validation loss: {avg_val_loss:.6f}")

        self.train_losses = []
        self.val_losses = []
        self.epoch += 1

    def on_train_end(self, trainer, pl_module):
        print(f"Training completed over {self.epoch} epochs.")
        if self.epoch_train_losses:
            print(f"Minimum epoch training loss: {min(self.epoch_train_losses):.6f}")
            print(f"Final epoch training loss: {self.epoch_train_losses[-1]:.6f}")

        if self.epoch_val_losses:
            print(f"Minimum epoch validation loss: {min(self.epoch_val_losses):.6f}")
            print(f"Final epoch validation loss: {self.epoch_val_losses[-1]:.6f}")

        if self.learning_rates:
            print(f"Learning rate stats - min: {min(self.learning_rates):.6f}, max: {max(self.learning_rates):.6f}")


class TrainLossHistory(pl.Callback):
    def __init__(self, verbose):
        super().__init__()
        self.all_fit_epoch_losses = []  # list of lists to hold losses per fit
        self.verbose = verbose
        self.previous_sessions_avg_last = []

    def on_train_epoch_end(self, trainer, pl_module):
        loss = trainer.callback_metrics.get("train_loss")
        if loss is not None:
            loss_val = loss.cpu().item()
            # Append loss for current fit (initialize list if first epoch)
            if not hasattr(self, "current_fit_losses"):
                self.current_fit_losses = []
            self.current_fit_losses.append(loss_val)
            if self.verbose: print(f"Epoch {trainer.current_epoch}: train_loss={loss_val:.6f}")

    def on_fit_end(self, trainer, pl_module):
        # When a .fit() call ends, finalize current fit's losses
        if hasattr(self, "current_fit_losses"):
            avg_loss = sum(self.current_fit_losses) / len(self.current_fit_losses)
            last_loss = self.current_fit_losses[-1]
            if self.verbose: print(f"Fit ended. Average train loss: {avg_loss:.6f}, Last train loss: {last_loss:.6f}")
            self.all_fit_epoch_losses.append(self.current_fit_losses)
            self.previous_sessions_avg_last.append((avg_loss, last_loss))
            del self.current_fit_losses



