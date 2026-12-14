import inspect
import os
import warnings
from array import array
from functools import wraps

import tqdm
from darts import TimeSeries
from darts.models.components.layer_norm_variants import RINorm
import numpy as np
from darts.logging import raise_log, raise_if
from darts.models import TSMixerModel, logger
from darts.models.components import layer_norm_variants
from darts.models.forecasting.pl_forecasting_module import PLForecastingModule #io_processor,
from darts.models.forecasting.torch_forecasting_model import pl_200_or_above, INIT_MODEL_NAME
from darts.models.forecasting.tsmixer_model import _TSMixerModule, _ConditionalMixerLayer, _time_to_feature, \
    ACTIVATIONS, NORMS, TimeBatchNorm2d, _FeatureMixing
from darts.utils.data.torch_datasets.utils import PLModuleInput, TorchTrainingBatch, TorchBatch
from pytorch_lightning.callbacks import TQDMProgressBar
from torch import nn
from torch.optim.lr_scheduler import ReduceLROnPlateau, CyclicLR
from torch.optim import AdamW, SGD, Adam
from pytorch_ranger import Ranger
import pytorch_lightning as pl
from collections.abc import Sequence
from typing import Any, Optional, Union
import torch
from torch.utils.data import DataLoader, Dataset

from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AUDIT_MODEL_CAPACITY import \
    audit_model_capacity
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCoreLogics.ComplexLayer import \
    RealToComplexToRealLayer
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCoreLogics.DimProjector import \
    DimProj
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCoreLogics.HybridCoreDataClass import \
    HybridConfigDataClass
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCoreLogics.SWIGLU import \
    SwiGLU
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCoreLogics.Uncertainty import \
    Uncertainty
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.HyperCore import \
    UniversalLinear
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.LookAheadOptimizerWrapper import Lookahead
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCoreLogics.HybridCoreMixer import HybridCoreMixer
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCoreLogics.LinearWeightedSumAndAdditiveWeightedSumOfLayers import LWSAWSL


from pytorch_lightning.callbacks import TQDMProgressBar

from pytorch_lightning.callbacks import TQDMProgressBar
from tqdm import tqdm

from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.deep_replace import \
    replace_linear_with_universal


class TrainingOnlyProgressBar(TQDMProgressBar):
    def init_validation_tqdm(self):
        # Return a disabled tqdm object – no output
        return tqdm(disable=True)

    # Optionally also disable sanity check bar if you want
    def init_sanity_tqdm(self):
        return tqdm(disable=True)


def io_processor(forward):
    """Decorator to apply reversible instance normalization on target features."""
    @wraps(forward)
    def forward_wrapper(self, x_in: PLModuleInput, *args, **kwargs):
        if not self.use_reversible_instance_norm:
            return forward(self, x_in, *args, **kwargs)
        past_features = x_in[0].clone()
        # Apply RIN only on first n_targets features (targets must be first)
        past_features[:, :, : self.n_targets] = self.rin(
            past_features[:, :, : self.n_targets]
        )
        out = forward(self, *((past_features, *x_in[1:]), *args), **kwargs)


        if isinstance(out, tuple):
            return self.rin.inverse(out[0]), *out[1:]
        else:
            return self.rin.inverse(out)
    return forward_wrapper

class PLForecastingModuleCustomOptimizer(PLForecastingModule):
    def __init__(self, overwritten=False,
                 use_cross_entropy=False,
                 unique_value_lists=None,
                 ce_mask=None,
                 hybrid_config: Optional[HybridConfigDataClass] = None,
                 n_epochs:int=100,
                 *args, **kwargs):
        self.overwritten = overwritten
        self.use_cross_entropy = use_cross_entropy
        self.unique_value_lists = unique_value_lists
        self.ce_mask = ce_mask
        self.hybrid_config = hybrid_config
        self.n_epochs = n_epochs

        self.val_epoch_loss_sum = 0.0
        self.val_epoch_batches = 0

        super().__init__(*args, **kwargs)
        # Assert and fix n_targets type
        if self.overwritten:
            train_sample_shape = kwargs['train_sample_shape']
            self.n_targets = list(
                train_sample_shape[-1] if train_sample_shape is not None else 1
            )[0]
            assert isinstance(self.n_targets, int), f"n_targets must be int, got {type(self.n_targets)}"
            if self.use_reversible_instance_norm:
                self.rin = RINorm(input_dim=self.n_targets)
        # print(f'pred n is: {self.pred_n}')
    def __getattr__(self, name):
        if name == "configure_optimizers":
            # Return your custom configure_optimizers method
            return self.configure_optimizers
        elif name == '_train_val_step':
            if self.overwritten:
                return self._train_val_step
            else:
                return super().__getattr__(name)
        elif name == '_process_input_batch':
            return self._process_input_batch
        elif name =='predict_step':
            if self.overwritten:
                return self.predict_step
            else:
                return super().__getattr__(name)
        # elif name == 'training_step':
        #     print(f'__getattr__ called for: {name}')
        #     if self.hybrid_config is not None:
        #         print(f'Overriding training_step with custom version for hybrid mixer support.')
        #         return self._custom_training_step
        #     else:
        #         return super().__getattr__(name)
        # elif name == 'on_after_backward':
        #     if self.hybrid_config is not None:
        #         print(f'Overriding on_after_backward with custom version for hybrid mixer support.')
        #         return self._custom_on_after_backward
        #     else:
        #         return super().__getattr__(name)
        # elif name == 'on_train_epoch_end':
        #     if self.hybrid_config is not None:
        #         print(f'Overriding on_train_epoch_end with custom version for hybrid mixer support.')
        #         return self._custom_on_train_epoch_end
        #     else:
        #          return super().__getattr__(name)
        return super().__getattr__(name)

    def __getattribute__(self, name):
        # Special case: avoid recursion for internal attributes
        if name in ('__dict__', '__class__'):
            return super().__getattribute__(name)

        # For the methods we want to potentially replace, get the base method first
        if name == 'training_step':
            base_method = super().__getattribute__('training_step')
            if super().__getattribute__('hybrid_config') is not None:
                # print(f'__getattribute__ called for: {name}, returning custom version for hybrid mixer support.')
                return super().__getattribute__('_custom_training_step')
            return base_method
        elif name == 'on_after_backward':

            base_method = super().__getattribute__('on_after_backward')
            # if super().__getattribute__('hybrid_config') is not None:
            #     # print(f'__getattribute__ called for: {name}, returning custom version for hybrid mixer support.')
            #     return super().__getattribute__('_custom_on_after_backward')
            return base_method
        elif name == 'on_train_epoch_end':
            base_method = super().__getattribute__('on_train_epoch_end')
            if super().__getattribute__('hybrid_config') is not None:
                # print(f'__getattribute__ called for: {name}, returning custom version for hybrid mixer support.')
                return super().__getattribute__('_custom_on_train_epoch_end')
            return base_method
        elif name == 'on_train_epoch_start':
            # print(f'__getattribute__ called for: {name}')
            base_method = super().__getattribute__('on_train_epoch_start')
            if super().__getattribute__('hybrid_config') is not None:
                # print(f'__getattribute__ called for: {name}, returning custom version for hybrid mixer support.')
                return super().__getattribute__('_custom_on_train_epoch_start')
            return base_method
        else:
            return super().__getattribute__(name)

    # def _custom_on_after_backward(self):
    #     if (self.hybrid_config is not None
    #             and self.hybrid_config.mode.endswith("varying")
    #             and hasattr(self, '_scale_optimizer')):
    #         self._scale_optimizer.clip_scale_grads()
    #         # Print gradient of core_logits
    #         mixer = self.conditional_mixer[0]
    #         if hasattr(mixer, '_core_logits') and mixer._core_logits.grad is not None:
    #             print(f"[GRAD] core_logits grad: {mixer._core_logits.grad.data.cpu().numpy()}")

    # def _custom_on_train_epoch_end(self):
    #     self._compute_metrics(self.train_metrics)
    #     if (self.hybrid_config is not None
    #             and self.hybrid_config.mode.endswith("varying")
    #             and hasattr(self, '_scale_optimizer')):
    #         epoch = self.trainer.current_epoch
    #         self._scale_optimizer.set_epoch(epoch)
    #         mixer = self.conditional_mixer[0]
    #         mixer.maybe_rebuild_cores(epoch)
    def _custom_on_train_epoch_start(self):
            mixer = self.conditional_mixer[0]
            epoch = self.trainer.current_epoch
            mixer.maybe_rebuild_cores(epoch)  # this will sample new sizes and resize
    # def _custom_on_train_epoch_end(self):
    #     self._compute_metrics(self.train_metrics)
    #     mixer = self.conditional_mixer[0]
    #
    #     # Only if we have sampled sizes from the mixer
    #     if hasattr(mixer, '_last_log_prob') and mixer._last_log_prob is not None:
    #         # Average loss over batches in this epoch
    #         avg_loss = self._epoch_loss_sum / max(1, self._epoch_batches)
    #         # Reward: we want to minimise loss → maximise negative loss
    #         reward = -avg_loss
    #
    #         # Baseline (EMA) to reduce variance
    #         if not hasattr(self, '_baseline'):
    #             self._baseline = reward
    #         else:
    #             self._baseline = 0.99 * self._baseline + 0.01 * reward
    #         advantage = reward - self._baseline
    #
    #         # Policy gradient loss: - advantage * log_prob
    #         # (negative sign because we want to maximise advantage)
    #         pg_loss = -advantage * mixer._last_log_prob
    #
    #         # Backpropagate into the categorical logits
    #         pg_loss.backward()
    #         with torch.no_grad():
    #             lr = 0.001  # or get from config
    #             mixer.hidden_cat_logits -= lr * mixer.hidden_cat_logits.grad
    #             mixer.ff_cat_logits -= lr * mixer.ff_cat_logits.grad
    #             mixer.hidden_cat_logits.grad.zero_()
    #             mixer.ff_cat_logits.grad.zero_()
    #         # Log the pg_loss for monitoring
    #         self.log("pg_loss", pg_loss.item(), prog_bar=True, sync_dist=True)
    #
    #         # Clear stored log prob to avoid reusing
    #         mixer._last_log_prob = None
    #
    #     # Reset accumulators
    #     self._epoch_loss_sum = 0.0
    #     self._epoch_batches = 0
    #
    #     # Note: we do NOT call mixer.maybe_rebuild_cores here,
    #     # because it is already called at the start of the next epoch.
    #     # However, if you still want to rebuild at epoch end, you can keep it,
    #     # but the sampling already happened inside maybe_rebuild_cores.
    #     # We'll rely on the fact that maybe_rebuild_cores is called
    #     # from the training loop (it is called at the beginning of next epoch).
    #     print(f"[DEBUG] pg_loss = {pg_loss.item():.4f}")

    # def _custom_on_train_epoch_end(self):
    #     self._compute_metrics(self.train_metrics)
    #     mixer = self.conditional_mixer[0]
    #
    #     # Only if we have sampled sizes from the mixer (i.e., not epoch 0)
    #     if hasattr(mixer, '_last_log_prob') and mixer._last_log_prob is not None:
    #         # Average loss over batches in this epoch
    #         # if hasattr(self, 'val_epoch_loss_sum') and self.val_epoch_loss_sum > 0:
    #         #     avg_loss = self.val_epoch_loss_sum / max(1, self.val_epoch_batches)
    #         # else:
    #         #     avg_loss = self._epoch_loss_sum / max(1, self._epoch_batches)
    #
    #
    #         if not (hasattr(self, 'val_epoch_loss_sum') and self.val_epoch_loss_sum > 0):
    #             # No validation loss available – skip policy update this epoch
    #             print("[WARN] No validation loss accumulated. Skipping policy update.")
    #             # Reset accumulators and return
    #             self._epoch_loss_sum = 0.0
    #             self._epoch_batches = 0
    #             self.val_epoch_loss_sum = 0.0
    #             self.val_epoch_batches = 0
    #             return
    #
    #         avg_loss = self.val_epoch_loss_sum / max(1, self.val_epoch_batches)
    #
    #         # Exponential moving average of loss
    #         if not hasattr(self, '_loss_ema'):
    #             self._loss_ema = avg_loss
    #         else:
    #             self._loss_ema = 0.95 * self._loss_ema + 0.05 * avg_loss
    #
    #         # Reward using smoothed loss
    #         # reward = -torch.log(self._loss_ema + 1e-6)
    #         reward = torch.exp(-self._loss_ema)
    #
    #         # --- Baseline (EMA) ---
    #         if not hasattr(self, '_baseline'):
    #             self._baseline = reward
    #         else:
    #             self._baseline = 0.99 * self._baseline + 0.01 * reward
    #         advantage = reward - self._baseline
    #
    #         # --- Optional: normalise advantage over recent history ---
    #         if not hasattr(self, '_reward_buffer'):
    #             self._reward_buffer = []
    #         self._reward_buffer.append(reward.item())
    #         if len(self._reward_buffer) > 20:
    #             self._reward_buffer.pop(0)
    #             reward_mean = np.mean(self._reward_buffer)
    #             reward_std = np.std(self._reward_buffer) + 1e-8
    #             advantage = (reward - reward_mean) / reward_std
    #
    #         # --- Entropy bonus (encourage exploration) ---
    #         dist_h = torch.distributions.Categorical(logits=mixer.hidden_cat_logits)
    #         dist_f = torch.distributions.Categorical(logits=mixer.ff_cat_logits)
    #         entropy = dist_h.entropy().mean() + dist_f.entropy().mean()
    #         entropy_coef = 0.1  # tune as needed
    #         entropy_bonus = entropy_coef * entropy
    #
    #         # Policy gradient loss (negative sign because we want to maximise advantage)
    #         pg_loss = -advantage * mixer._last_log_prob - entropy_bonus
    #
    #         # Use dedicated AdamW optimizer for the categorical logits
    #         self.policy_optimizer.zero_grad()
    #         pg_loss.backward()
    #         # Optional gradient clipping for stability
    #         torch.nn.utils.clip_grad_norm_([mixer.hidden_cat_logits, mixer.ff_cat_logits], 1.0)
    #         self.policy_optimizer.step()
    #
    #         # Logging
    #         self.log("pg_loss", pg_loss.item(), prog_bar=True, sync_dist=True)
    #         self.log("entropy", entropy.item(), prog_bar=False, sync_dist=True)
    #
    #         # Clear stored log prob to avoid reusing
    #         mixer._last_log_prob = None
    #
    #         # DEBUG print (optional)
    #         print(f"[DEBUG] pg_loss = {pg_loss.item():.4f}, avg_loss = {avg_loss.item():.4f}")
    #     else:
    #         # No policy update this epoch (e.g., epoch 0)
    #         print(f"[DEBUG] No policy update (no log_prob)")
    #
    #     # Reset accumulators for next epoch
    #     self._epoch_loss_sum = 0.0
    #     self._epoch_batches = 0
    #     self.val_epoch_loss_sum = 0.0
    #     self.val_epoch_batches = 0

    def _custom_on_train_epoch_end(self):
        self._compute_metrics(self.train_metrics)
        mixer = self.conditional_mixer[0]

        # Only if we have sampled sizes from the mixer (i.e., not epoch 0)
        if hasattr(mixer, '_last_log_prob') and mixer._last_log_prob is not None:
            # --- Accumulated validation loss for this epoch ---
            if not (hasattr(self, 'val_epoch_loss_sum') and self.val_epoch_loss_sum > 0):
                print("[WARN] No validation loss accumulated. Skipping policy update.")
                self._epoch_loss_sum = 0.0
                self._epoch_batches = 0
                self.val_epoch_loss_sum = 0.0
                self.val_epoch_batches = 0
                return

            current_val_loss = self.val_epoch_loss_sum / max(1, self.val_epoch_batches)

            # --- Use change in validation loss as advantage (forgets old absolute values) ---
            if not hasattr(self, '_prev_val_loss'):
                self._prev_val_loss = current_val_loss
                advantage = 0.0  # no update on first epoch
            else:
                # Delta loss: positive = improvement (loss decreased)
                delta_loss = self._prev_val_loss - current_val_loss
                # Relative improvement (normalised by previous loss)
                advantage = delta_loss / (self._prev_val_loss + 1e-8)
                self._prev_val_loss = current_val_loss

            # --- Reward: exponential of negative loss (range 0..1) ---
            # Using validation loss directly (not smoothed) for faster reaction
            reward = torch.exp(-current_val_loss)  # high reward when loss low

            # --- Optional: normalise advantage over recent history (still works) ---
            if not hasattr(self, '_advantage_buffer'):
                self._advantage_buffer = []
            self._advantage_buffer.append(advantage)
            if len(self._advantage_buffer) > 20:
                self._advantage_buffer.pop(0)
                adv_mean = np.mean(self._advantage_buffer)
                adv_std = np.std(self._advantage_buffer) + 1e-8
                advantage = (advantage - adv_mean) / adv_std

            # --- Entropy bonus (encourage exploration) ---
            dist_h = torch.distributions.Categorical(logits=mixer.hidden_cat_logits)
            dist_f = torch.distributions.Categorical(logits=mixer.ff_cat_logits)
            entropy = dist_h.entropy().mean() + dist_f.entropy().mean()
            entropy_coef = 0.1  # tune as needed
            entropy_bonus = entropy_coef * entropy

            # Policy gradient loss: -advantage * log_prob - entropy_bonus
            pg_loss = -advantage * mixer._last_log_prob - entropy_bonus

            # Use dedicated AdamW optimizer for categorical logits
            self.policy_optimizer.zero_grad()
            pg_loss.backward()
            torch.nn.utils.clip_grad_norm_([mixer.hidden_cat_logits, mixer.ff_cat_logits], 1.0)
            self.policy_optimizer.step()

            # Logging
            self.log("pg_loss", pg_loss.item(), prog_bar=True, sync_dist=True)
            self.log("entropy", entropy.item(), prog_bar=False, sync_dist=True)
            self.log("val_loss", current_val_loss, prog_bar=True, sync_dist=True)

            # Clear stored log prob
            mixer._last_log_prob = None

            print(
                f"[DEBUG] pg_loss = {pg_loss.item():.4f}, val_loss = {current_val_loss.item():.4f}, advantage = {advantage:.4f}")
        else:
            print(f"[DEBUG] No policy update (no log_prob)")

        # Reset accumulators for next epoch
        self._epoch_loss_sum = 0.0
        self._epoch_batches = 0
        self.val_epoch_loss_sum = 0.0
        self.val_epoch_batches = 0

    # def _custom_training_step(self, batch, batch_idx):
    #     loss = super().training_step(batch, batch_idx)
    #     if (self.hybrid_config is not None
    #             and self.hybrid_config.mode.endswith("varying")
    #             and hasattr(self, '_scale_optimizer')):
    #         mixer = self.conditional_mixer[0]
    #         if hasattr(mixer, '_cached_x_proj'):
    #             aux_loss = self._scale_optimizer.compute_aux_loss(mixer._cached_expert_raw_outputs)
    #             print(f"[AUX] aux_loss = {aux_loss.item():.4f}")
    #             loss = loss + aux_loss
    #             self.log("aux_loss", aux_loss, prog_bar=True)
    #     return loss
    def _custom_training_step(self, batch, batch_idx):
        loss = super().training_step(batch, batch_idx)  # main loss only
        # Accumulate for REINFORCE reward
        if not hasattr(self, '_epoch_loss_sum'):
            self._epoch_loss_sum = 0.0
            self._epoch_batches = 0
        self._epoch_loss_sum += loss.detach()
        self._epoch_batches += 1
        return loss


    def _compute_loss(self, output, target, criterion, sample_weight):
        loss = criterion(output, target)
        if sample_weight is not None:
            loss = (loss * sample_weight).mean()
        return loss

    def _produce_predict_output(self, x):
        """
        Override to handle CE multi-head output during prediction.
        Model(x) returns either:
          - tensor (normal regression)
          - list[tensor] (CE mode)
        """
        out = self(x)

        # -------------------------
        # CE mode: list → concat
        # -------------------------
        if self.use_cross_entropy:
            # out is list: [(B,T,h1), (B,T,h2), ...]
            out = torch.cat(out, dim=-1)
            return out  # no squeeze, no likelihood

        # -------------------------
        # Normal regression behavior
        # -------------------------
        if self.likelihood:
            if self.predict_likelihood_parameters:
                return self.likelihood.predict_likelihood_parameters(out)
            else:
                return self.likelihood.sample(out)
        else:
            return out.squeeze(dim=-1)

    def predict_step(self, batch, batch_idx: int, dataloader_idx: Optional[int] = None):
        """
        Custom predict_step for overwritten model version.
        Expected batch: (past_covariates, static_covariates)
        """


        # print(f'predict step got: {batch}')
        past_covariates, static_covariates, n_tensor, roll_tensor = batch

        # ========== FIX DEFAULTS ==========
        n = int(n_tensor.item())
        if n <= 0:
            n = self.output_chunk_length  # default

        roll_size = int(roll_tensor.item())
        if roll_size <= 0:
            roll_size = self.output_chunk_length  # default
        # ===================================

        if past_covariates is None:
            raise ValueError("past_covariates must be provided for prediction.")

        input_data_tuple = (
            None,  # past_target
            past_covariates,  # past_covariates
            None,  # historic_future_covariates
            None,  # future_covariates
            None,  # future taret placeholder?
            static_covariates,  # static_covariates
        )

        batch_prediction = self._get_batch_prediction(
            n,  # always preserved by Lightning
            input_data_tuple,
            roll_size=roll_size,
        )

        return batch_prediction, None, None



    def _get_batch_prediction(
            self, n: int, input_batch: tuple[Optional[torch.Tensor], ...], roll_size: int
    ) -> torch.Tensor:
        if n is None or n <= 0:
            n = self.output_chunk_length

        if roll_size is None or roll_size <= 0:
            roll_size = self.output_chunk_length
        # print("\n===== ENTER _get_batch_prediction =====")
        # print(f'got n ahead: {n}')

        (
            past_target,
            past_covariates,
            future_past_covariates,
            historic_future_covariates,
            future_covariates,
            static_covariates,
        ) = input_batch

        # print(f"past_covariates: {None if past_covariates is None else past_covariates.shape}")
        # print(f"static_covariates: {None if static_covariates is None else static_covariates.shape}")
        # print(f"future_covariates: {None if future_covariates is None else future_covariates.shape}")
        # print(f"future_past_covariates: {None if future_past_covariates is None else future_past_covariates.shape}")
        # print(
        #     f"historic_future_covariates: {None if historic_future_covariates is None else historic_future_covariates.shape}")

        # Initial processing
        input_past, input_future, input_static = self._process_input_batch((
            past_target,
            past_covariates,
            historic_future_covariates,
            (
                future_covariates[:, :roll_size, :]
                if future_covariates is not None
                else None
            ),
            static_covariates,
        ))

        # print("\n--- After _process_input_batch ---")
        # print(f"input_past: {input_past.shape}")
        # print(f"input_future: {None if input_future is None else input_future.shape}")
        # print(f"input_static: {None if input_static is None else input_static.shape}")

        # 🔥 IMPORTANT: print what is fed into the model for step 0
        # print("\n--- Step 0 (initial forward call) ---")
        out = self._produce_predict_output(
            x=(input_past, input_future, input_static)
        )[:, self.first_prediction_index:, :]

        # print(f"OUTPUT step 0: {out.shape}")

        batch_prediction = [out[:, :roll_size, :]]
        prediction_length = roll_size

        min_n = n if n >= self.output_chunk_length else self.output_chunk_length

        step = 1
        while prediction_length < min_n:

            # print(f"\n===== ROLLING STEP {step} =====")
            # print(f"Current prediction_length: {prediction_length}")

            # rolling logic unchanged...

            if prediction_length + self.output_chunk_length > min_n:
                spillover = prediction_length + self.output_chunk_length - min_n
                roll_size -= spillover
                prediction_length -= spillover
                batch_prediction[-1] = batch_prediction[-1][:, :roll_size, :]
                # print(f"Adjusted for spillover: new roll_size={roll_size}")

            # roll input_past
            input_past = torch.roll(input_past, -roll_size, 1)

            # update targets in input_past
            if self.input_chunk_length >= roll_size:
                input_past[:, -roll_size:, :self.n_targets] = out[:, :roll_size, :]
            else:
                input_past[:, :, :self.n_targets] = out[:, -self.input_chunk_length:, :]

            # update past covs
            if future_past_covariates is not None:
                left_past, right_past = (
                    prediction_length - roll_size,
                    prediction_length,
                )
                if self.input_chunk_length >= roll_size:
                    input_past[:, -roll_size:, self.n_targets:self.n_targets + future_past_covariates.shape[2]] = \
                        future_past_covariates[:, left_past:right_past, :]
                else:
                    input_past[:, :, self.n_targets:self.n_targets + future_past_covariates.shape[2]] = \
                        future_past_covariates[:, left_past:right_past, :]

            # update future covs
            if future_covariates is not None:
                left_future, right_future = (
                    prediction_length,
                    prediction_length + self.output_chunk_length,
                )
                input_future = future_covariates[:, left_future:right_future, :]

            # print("\n--- Before forward at rolling step ---")
            # print(f"input_past: {input_past.shape}")
            # print(f"input_future: {None if input_future is None else input_future.shape}")
            # print(f"input_static: {None if input_static is None else input_static.shape}")

            # 🔥 DEBUG: check static before forward
            # if input_static is None:
            #     print("🚨 ERROR: input_static IS NONE before forward! THIS CAUSES CRASH.")
            # else:
            #     print(f"input_static OK: {input_static.shape}")

            # forward model
            out = self._produce_predict_output(
                x=(input_past, input_future, input_static)
            )[:, self.first_prediction_index:, :]

            # print(f"OUTPUT step {step}: {out.shape}")

            batch_prediction.append(out)
            prediction_length += self.output_chunk_length
            step += 1

        # concat all and return
        batch_prediction = torch.cat(batch_prediction, dim=1)
        batch_prediction = batch_prediction[:, :n, :]
        # print("\n===== EXIT _get_batch_prediction =====\n")
        return batch_prediction





    def _process_input_batch(self, input_batch: TorchBatch) -> PLModuleInput:
        # print(f'called the custom proccess input batch with overwritten attribute')
        (
            past_target,
            past_covariates,
            historic_future_covariates,
            future_covariates,
            static_covariates,
        ) = input_batch
        # Normalize static_covariates shape: sometimes Lightning wraps it in a list/tuple
        if isinstance(static_covariates, (list, tuple)):
            static_covariates = static_covariates[0]

        # Ensure static covariates stay as they were provided from the dataset
        if static_covariates is not None and static_covariates.dim() == 2:
            # Expand to [B, 1, S] exactly like training
            static_covariates = static_covariates.unsqueeze(1)
        dim_comp = 2  # feature dimension

        if self.overwritten:
            # User chose to exclude past_targets entirely
            x_past = torch.cat(
                [tensor for tensor in [past_covariates, historic_future_covariates] if tensor is not None],
                dim=dim_comp,
            )

        else:
            # Normal behavior with past_target inclusion
            if past_target is None:
                batch_size = past_covariates.shape[0]
                seq_len = past_covariates.shape[1]
                device = past_covariates.device
                dtype = past_covariates.dtype
                past_target = torch.zeros(batch_size, seq_len, self.n_targets, device=device, dtype=dtype)
            x_past = torch.cat(
                [tensor for tensor in [past_target, past_covariates, historic_future_covariates] if tensor is not None],
                dim=dim_comp,
            )


        return x_past, future_covariates, static_covariates

    def _train_val_step(
        self,
        batch: TorchTrainingBatch,
        name: str,
        criterion,
        metrics,
    ) -> torch.Tensor:
        """performs a training or validation step"""
        try:
            (
                past_target,
                past_covariates,
                historic_future_covariates,
                future_covariates,
                static_covariates,
                sample_weight,
                future_target,
            ) = batch
        except:
            past_target = None
            past_covariates = batch[0][0]
            historic_future_covariates = None
            future_covariates = None
            static_covariates = batch[0][-1]
            future_target = batch[-1]
            sample_weight = None


        output = super()._produce_train_output(
            (
                past_target,
                past_covariates,
                historic_future_covariates,
                future_covariates,
                static_covariates,
            ),
        )
        loss = self._compute_loss(output, future_target, criterion, sample_weight) #super()._compute_loss(output, future_target, criterion, sample_weight)

        # ---- NEW: accumulate validation loss for policy reward ----
        if name == 'val':
            if not hasattr(self, 'val_epoch_loss_sum'):
                self.val_epoch_loss_sum = 0.0
                self.val_epoch_batches = 0
            self.val_epoch_loss_sum += loss.detach()
            self.val_epoch_batches += 1
        # ----------------------------------------------------------

        super().log(
            f"{name}_loss",
            loss,
            batch_size=past_target.shape[0] if past_target is not None else None,
            prog_bar=True,
            sync_dist=True,
        )
        super()._update_metrics(output, future_target, metrics)
        return loss

    @staticmethod
    def _build_optimizer(name, params, opt_kwargs):
        """
        Return an optimizer instance for the given name and parameter list.

        Parameters
        ----------
        name : str
            Optimizer identifier (e.g. 'adamw', 'ranger', 'muon').
        params : list of torch.nn.Parameter
            Parameters that this optimizer will update.
        opt_kwargs : dict
            The ``params`` sub‑dictionary of ``optimizer_kwargs``, containing
            all numeric hyperparameters (lr, weight_decay, etc.).

        Returns
        -------
        torch.optim.Optimizer
        """
        mssg = f"[_build_optimizer] DEBUG:\n\tname: {name}\n\topt_kwargs: {opt_kwargs}\n\tparams: {params}"
        print(mssg)

        name = name.strip().lower()
        lr = opt_kwargs.get('lr', 1e-4)
        eps = opt_kwargs.get('eps', 1e-6)

        if name == 'adamw':
            return AdamW(params, lr=lr, weight_decay=opt_kwargs.get('weight_decay', 1e-4), eps=eps)
        elif name == 'ranger':
            return Ranger(params, lr=lr,
                          betas=(opt_kwargs.get('beta1', 0.95), opt_kwargs.get('beta2', 0.999)),
                          weight_decay=opt_kwargs.get('weight_decay', 1e-4),
                          alpha=opt_kwargs.get('alpha', 0.5),
                          k=opt_kwargs.get('k', 6),
                          eps=eps)
        elif name in ('adam', 'none'):
            return Adam(params, lr=lr, eps=eps)
        elif name == 'sgd':
            return SGD(params, lr=lr, momentum=opt_kwargs.get('momentum', 0.9))
        elif name == 'muon':
            try:
                from muon import MuonWithAuxAdam
            except ImportError:
                raise ImportError(
                    "Muon optimizer not installed. Run: pip install git+https://github.com/KellerJordan/Muon"
                )
            mu_lr = opt_kwargs.get('muon_lr', 0.02)
            mu_momentum = opt_kwargs.get('muon_momentum', 0.95)
            mu_ns_steps = opt_kwargs.get('muon_ns_steps', 5)
            wd = opt_kwargs.get('weight_decay', 1e-2)

            # Split parameters for Muon internals: ≥2D → Muon, <2D → AdamW
            muon_params, adam_params = [], []
            for p in params:
                if p.ndim >= 2:
                    muon_params.append(p)
                else:
                    adam_params.append(p)

            param_groups = [
                {'params': muon_params, 'use_muon': True,
                 'lr': mu_lr, 'weight_decay': wd,
                 'momentum': mu_momentum, 'nesterov': True,
                 'ns_steps': mu_ns_steps},
                {'params': adam_params, 'use_muon': False,
                 'lr': lr, 'betas': (0.9, 0.95), 'weight_decay': 1e-4}
            ]
            return MuonWithAuxAdam(param_groups)
        else:
            raise ValueError(f"Unsupported optimizer name: {name}")

    def configure_optimizers(self):
        """
        Build and return the optimizer and (optionally) scheduler.

        The entire configuration is read from ``self.optimizer_kwargs``, which
        should have the following structure::

            {
                "type": "adamw",                # or "muon+adamw", "ranger", etc.
                "ready": None,                  # optional Optimizer instance or class
                "params": {                     # passed to the optimizer constructor
                    "lr": 1e-4,
                    "eps": 1e-6,
                    "weight_decay": 1e-4,
                    # ... more hyperparameters
                },
                "lookahead": {                  # optional Lookahead wrapper
                    "use": False,
                    "k": 5,
                    "alpha": 0.5
                },
                "scheduler": {                  # optional learning‑rate scheduler
                    "name": "reduce_on_plateau",
                    "mode": "min",
                    "factor": 0.5,
                    "patience": 10,
                    "min_lr": 1e-12,
                    # ... other scheduler‑specific keys
                }
            }
        """
        # ── 1. Extract configuration sections ────────────────────────────
        opt_cfg = self.optimizer_kwargs
        ready = opt_cfg.get('ready', None)
        opt_type = opt_cfg.get('type', 'adamw')
        params_dict = opt_cfg.get('params', {})
        lookahead_cfg = opt_cfg.get('lookahead', {})
        scheduler_cfg = opt_cfg.get('scheduler', {})

        # ── 2. Obtain base optimizer ─────────────────────────────────────
        if ready is not None:
            # 2a. Pre‑built instance or class
            if isinstance(ready, torch.optim.Optimizer):
                base_optimizer = ready
                print(f'[configure_optimizers] DEBUG: Using provided optimizer instance: {ready.__class__.__name__}')
            elif isinstance(ready, type) and issubclass(ready, torch.optim.Optimizer):
                try:
                    base_optimizer = ready(self.parameters(), **params_dict)
                    print(f'[configure_optimizers] DEBUG: Instantiated optimizer from class {ready.__name__} with params {params_dict}')
                except Exception as e:
                    sig = inspect.signature(ready.__init__)
                    sig_params = list(sig.parameters.values())[1:]  # skip self
                    required = [p.name for p in sig_params if p.default == inspect.Parameter.empty]
                    all_names = [p.name for p in sig_params]
                    msg = (
                        f"Cannot instantiate optimizer class '{ready.__name__}'.\n"
                        f"Required parameters: {required}\n"
                        f"All constructor parameters: {all_names}\n"
                        f"Provided params dict: {params_dict}\n"
                        f"Original error: {e}"
                    )
                    raise ValueError(msg)
            else:
                raise TypeError("'ready' must be an Optimizer instance or class.")
        else:
            print(f'[configure_optimizers] DEBUG: Building optimizer from type string: "{opt_type}" with params {params_dict}')
            # 2b. Build from string descriptor
            if not isinstance(opt_type, str):
                raise ValueError(f"'type' must be a string, got {type(opt_type)}")

            if '+' in opt_type:
                # Primary + fallback (e.g., "muon+adamw")
                primary_name, fallback_name = opt_type.split('+', 1)
                primary_name = primary_name.strip()
                fallback_name = fallback_name.strip()

                # Split parameters by dimensionality
                primary_params, fallback_params = [], []
                for p in self.parameters():
                    if p.requires_grad:
                        if p.ndim >= 2:
                            primary_params.append(p)
                        else:
                            fallback_params.append(p)

                # Try primary, fallback if it fails
                try:
                    primary_opt = self._build_optimizer(primary_name, primary_params, params_dict)
                    print(f"[Optimizer] Successfully built primary optimizer '{primary_name}' with {len(primary_params)} params.")
                except Exception as e:
                    print(f"[Optimizer] Primary '{primary_name}' failed ({e}). "
                          f"Falling back entirely to '{fallback_name}'.")
                    primary_opt = None

                # Build fallback with all params if primary failed
                fallback_params_all = primary_params + fallback_params
                fallback_opt = self._build_optimizer(
                    fallback_name,
                    fallback_params_all if primary_opt is None else fallback_params,
                    params_dict
                )

                if primary_opt is not None:
                    # Combine both optimizers via a simple wrapper
                    class MultiOptimizer(torch.optim.Optimizer):
                        def __init__(self, opt1, opt2):
                            self.opt1 = opt1
                            self.opt2 = opt2
                            super().__init__(
                                list(opt1.param_groups[0]['params']) +
                                list(opt2.param_groups[0]['params']), {}
                            )

                        @torch.no_grad()
                        def step(self, closure=None):
                            self.opt1.step(closure)
                            self.opt2.step(closure)

                        def zero_grad(self, set_to_none=False):
                            self.opt1.zero_grad(set_to_none)
                            self.opt2.zero_grad(set_to_none)

                    base_optimizer = MultiOptimizer(primary_opt, fallback_opt)
                else:
                    base_optimizer = fallback_opt
            else:
                # Single optimizer
                base_optimizer = self._build_optimizer(
                    opt_type.strip(), self.parameters(), params_dict
                )

        print(f'[configure_optimizers] DEBUG: Base optimizer ready: {base_optimizer.__class__.__name__}')





        # ── 3. Optional Lookahead wrapper ────────────────────────────────
        if lookahead_cfg.get('use', False):
            k = lookahead_cfg.get('k', 5)
            alpha = lookahead_cfg.get('alpha', 0.5)
            base_optimizer = Lookahead(base_optimizer, k=k, alpha=alpha)
            print(f'[configure_optimizers] DEBUG: Wrapped optimizer with Lookahead (k={k}, alpha={alpha})')

        # ── 5. If hybrid core uses varying sizes, wrap optimizer ──
        if self.hybrid_config is not None and self.hybrid_config.mode.endswith("varying") and self.hybrid_config.user_optimizer_wrapper is not None:
            mixer = self.conditional_mixer[0]  # HybridCoreMixer is inside a ModuleList
            wrapper_cls = self.hybrid_config.user_optimizer_wrapper
            scale_cfg = self.hybrid_config.scale_optimizer_cfg

            # self._scale_optimizer = wrapper_cls(
            #     base_optimizer=base_optimizer,
            #     core_logits=mixer._core_logits,  # <-- new
            #     ff_logits=mixer._ff_logits,
            #     gate_param=mixer.mix_gate,
            #     expert_getter=lambda: list(mixer.experts.values()),
            #     cfg=scale_cfg,
            #     total_epochs=self.n_epochs
            # )

            # mixer._scale_optimizer = self._scale_optimizer
            # # tell the wrapper how many total channels it may distribute
            # budget = mixer._total_hidden - mixer._default_hidden
            # self._scale_optimizer.set_budget_target(budget)
            #
            # base_optimizer = self._scale_optimizer
            # print("[configure_optimizers] Wrapped optimizer with StableMoEScaleOptimizer for varying capacity.")
            self._scale_optimizer = wrapper_cls(
                base_optimizer=base_optimizer,
                expert_getter=lambda: list(mixer.experts.values()),
                cfg=scale_cfg,
                total_epochs=self.n_epochs
            )
            mixer._scale_optimizer = self._scale_optimizer
            base_optimizer = self._scale_optimizer
            print("[configure_optimizers] Wrapped optimizer with StableMoEScaleOptimizer for varying capacity.")

            # ---- NEW: remove the categorical logits from the base optimizer ----
            # The real optimizer is inside the wrapper (if wrapper exists)
            real_optimizer = self._scale_optimizer.optimizer
            # For each param group, filter out the two logit parameters
            for group in real_optimizer.param_groups:
                new_params = []
                for p in group['params']:
                    if p is not mixer.hidden_cat_logits and p is not mixer.ff_cat_logits:
                        new_params.append(p)
                group['params'] = new_params
            # Also remove any state associated with those parameters
            for p in [mixer.hidden_cat_logits, mixer.ff_cat_logits]:
                if p in real_optimizer.state:
                    del real_optimizer.state[p]
            print("[configure_optimizers] Removed categorical logits from base optimizer.")
            # In configure_optimizers, after removing logits from real_optimizer:
            self.policy_optimizer = torch.optim.AdamW(
                [mixer.hidden_cat_logits, mixer.ff_cat_logits],
                lr=5e-6,  # more conservative
                weight_decay=0.0,
                betas=(0.9, 0.999)
            )


        # ── 4. Scheduler ─────────────────────────────────────────────────
        scheduler_name = scheduler_cfg.pop('name', None) if isinstance(scheduler_cfg, dict) else None
        if scheduler_name is None:
            print('[configure_optimizers] DEBUG: No scheduler configured.')
        else:
            if scheduler_name == 'reduce_on_plateau':
                scheduler = ReduceLROnPlateau(base_optimizer, **scheduler_cfg)
                print(f'[configure_optimizers] DEBUG: Scheduler configured: {scheduler_name}')
                return {
                    'optimizer': base_optimizer,
                    'lr_scheduler': {
                        'scheduler': scheduler,
                        'monitor': 'train_loss',
                        'interval': 'epoch',
                        'frequency': 1,
                        'reduce_on_plateau': True,
                        'strict': True,
                    }
                }
            elif scheduler_name == 'cyclic':
                print(f'[configure_optimizers] DEBUG: Scheduler configured: {scheduler_name}')
                scheduler = CyclicLR(base_optimizer, **scheduler_cfg)
                return {
                    'optimizer': base_optimizer,
                    'lr_scheduler': {
                        'scheduler': scheduler,
                        'interval': 'step',
                        'frequency': 1,
                    }
                }
            elif scheduler_name in (None, 'none'):
                return base_optimizer
            else:
                raise ValueError(f"Unsupported scheduler name: {scheduler_name}")



class _TSMixerModuleCustomOptimizer(PLForecastingModuleCustomOptimizer):
    def __init__(
        self,
        input_dim: int,
        output_dim: int,
        past_cov_dim: int,
        future_cov_dim: int,
        static_cov_dim: int,
        nr_params: int,
        hidden_size: int,
        ff_size: int,
        num_blocks: int,
        activation: str,
        dropout: float,
        norm_type: Union[str, nn.Module],
        normalize_before: bool,
        n_epochs: int,
        optimizer_kwargs=None,
        overwritten=False,

        use_cross_entropy=False,
        unique_value_lists=None,
        ce_mask=None,
        use_custom_fc_hist=False,
        custom_fc_hist_params=None,
        use_custom_fc_out=False,
        custom_fc_out_params=None,
        hybrid_core_config: Optional[HybridConfigDataClass] = None,
        _deep_replace_config=None,

        **kwargs,
    ) -> None:
        """
        Initializes the RKWixer module for use within a Darts forecasting model.

        Parameters
        ----------
        input_dim
            Number of input target features.
        output_dim
            Number of output target features.
        past_cov_dim
            Number of past covariate features.
        future_cov_dim
            Number of future covariate features.
        static_cov_dim
            Number of static covariate features (number of target features
            (or 1 if global static covariates) * number of static covariate features).
        nr_params
            The number of parameters of the likelihood (or 1 if no likelihood is used).
        hidden_size
           Hidden state size of the RKWixer.
        ff_size
            Dimension of the feedforward network internal to the module.
        num_blocks
            Number of mixer blocks.
        activation
            Activation function to use.
        dropout
            Dropout rate for regularization.
        norm_type
            Type of normalization to use.
        normalize_before
            Whether to apply normalization before or after mixing.
        """
        super().__init__(overwritten=overwritten, use_cross_entropy=use_cross_entropy, unique_value_lists=unique_value_lists, ce_mask=ce_mask, hybrid_config=hybrid_core_config, n_epochs=n_epochs, **kwargs)
        self.overwritten = overwritten
        self.input_dim = input_dim
        self.output_dim = output_dim
        self.future_cov_dim = future_cov_dim
        self.static_cov_dim = static_cov_dim
        self.nr_params = nr_params
        self.optimizer_kwargs = optimizer_kwargs


        if activation not in ACTIVATIONS:
            raise_log(
                ValueError(
                    f"Invalid `activation={activation}`. Must be on of {ACTIVATIONS}."
                ),
                logger=logger,
            )
        activation = getattr(nn, activation)()

        if isinstance(norm_type, str):
            if norm_type not in NORMS:
                raise_log(
                    ValueError(
                        f"Invalid `norm_type={norm_type}`. Must be on of {NORMS}."
                    ),
                    logger=logger,
                )
            if norm_type == "TimeBatchNorm2d":
                norm_type = TimeBatchNorm2d
            else:
                norm_type = getattr(layer_norm_variants, norm_type)
        else:
            norm_type = norm_type

        mixer_params = {
            "ff_size": ff_size,
            "activation": activation,
            "dropout": dropout,
            "norm_type": norm_type,
            "normalize_before": normalize_before,
        }

        in_len = self.input_chunk_length
        out_len = self.output_chunk_length

        if not use_custom_fc_hist:
            self.fc_hist = nn.Linear(in_len, out_len)
        else:
            # custom_fc_hist_params can be:
            #   None / []  → use all registry layers
            #   str        → use that single name (or 'all')
            #   list/tuple → each element is either a string (registry) or a dict (custom module)
            if isinstance(custom_fc_hist_params, (list, tuple)):
                names = custom_fc_hist_params if len(custom_fc_hist_params) > 0 else 'all'
            else:
                names = custom_fc_hist_params if custom_fc_hist_params else 'all'

            num_features = past_cov_dim
            if not self.overwritten:
                num_features += self.n_targets

            # Create dummy input matching real layout: (B, features, time) = (1, num_features, in_len)
            dummy_hist = torch.zeros(1, num_features, in_len)
            self.fc_hist = LWSAWSL(
                in_features=in_len,
                out_features=out_len,
                expert_names=names,
                dropout=dropout,
                module_name="FC_HIST_ENCODER_at__TSMixerModuleCustomOptimizer_level_",
                debug_statements=True,
                hidden_size=num_features,
                target_shape=(num_features, out_len),  # ✅ (features, time) as expected
                sample_input=dummy_hist
            )


        input_dim = past_cov_dim
        if not self.overwritten:
            input_dim += self.n_targets  # include targets in input dim
        self.feature_mixing_hist = _FeatureMixing(
            sequence_length=self.output_chunk_length,
            input_dim=input_dim + future_cov_dim,
            output_dim=hidden_size,
            **mixer_params,
        )
        if future_cov_dim:
            self.feature_mixing_future = _FeatureMixing(
                sequence_length=self.output_chunk_length,
                input_dim=future_cov_dim,
                output_dim=hidden_size,
                **mixer_params,
            )
        else:
            self.feature_mixing_future = None
        self.conditional_mixer = self._build_mixer(
            prediction_length=self.output_chunk_length,
            num_blocks=num_blocks,
            hidden_size=hidden_size,
            future_cov_dim=future_cov_dim,
            static_cov_dim=static_cov_dim,
            hybrid_core_config=hybrid_core_config,
            nr_params=nr_params,
            _deep_replace_config=_deep_replace_config,
            **mixer_params,
        )
        if not use_custom_fc_out:
            self.fc_out = nn.Linear(hidden_size, output_dim * nr_params)
        else:
            target_dim = output_dim * nr_params
            if isinstance(custom_fc_out_params, (list, tuple)):
                names = custom_fc_out_params if len(custom_fc_out_params) > 0 else 'all'
            else:
                names = custom_fc_out_params if custom_fc_out_params else 'all'

            dummy_out = torch.zeros(1, self.output_chunk_length, hidden_size)  # (B, T, H)

            self.fc_out = LWSAWSL(
                in_features=hidden_size,
                out_features=target_dim,
                expert_names=names,
                dropout=dropout,
                module_name="FC_OUT_REGRESSION_at__TSMixerModuleCustomOptimizer_level_",
                debug_statements=True,
                target_shape=(self.output_chunk_length, target_dim),  # ✅ (time, features) as expected by the rest of the code
                sample_input=dummy_out,
            )

    #############OLD BUILD MIXER (BEFORE HYBRID)#############
    # @staticmethod
    # def _build_mixer(
    #     prediction_length: int,
    #     num_blocks: int,
    #     hidden_size: int,
    #     future_cov_dim: int,
    #     static_cov_dim: int,
    #     use_hybrid_mixer: bool,
    #     further_hybrid_mixer_params: Optional[dict] = None,
    #     **kwargs,
    # ) -> nn.ModuleList:
    #     """Build the mixer blocks for the model."""
    #     # the first block takes `x` consisting of concatenated features with size `hidden_size`:
    #     # - historic features
    #     # - optional future features
    #     input_dim_block = hidden_size * (1 + int(future_cov_dim > 0))
    #
    #     mixer_layers = nn.ModuleList()
    #     for _ in range(num_blocks):
    #         layer = _ConditionalMixerLayer(
    #             input_dim=input_dim_block,
    #             output_dim=hidden_size,
    #             sequence_length=prediction_length,
    #             static_cov_dim=static_cov_dim,
    #             **kwargs,
    #         )
    #         mixer_layers.append(layer)
    #         # after the first block, `x` consists of previous block output with size `hidden_size`
    #         input_dim_block = hidden_size
    #     return mixer_layers
    @staticmethod
    def _build_mixer(
            prediction_length: int,
            num_blocks: int,
            hidden_size: int,
            future_cov_dim: int,
            static_cov_dim: int,
            hybrid_core_config: Optional[HybridConfigDataClass] = None,
            nr_params: int = 1,
            _deep_replace_config=None,
            **kwargs,
    ) -> nn.ModuleList:
        """Build the mixer blocks for the model."""

        # 1. If using Hybrid, we return a ModuleList containing just our one Hybrid block
        if hybrid_core_config is not None:
            hybrid_block = HybridCoreMixer(
                input_dim=hidden_size * (1 + int(future_cov_dim > 0)),
                future_cov_dim=future_cov_dim,
                static_cov_dim=static_cov_dim,
                hidden_size=hidden_size,
                num_blocks=num_blocks,
                prediction_length=prediction_length,
                debug_statements=True,
                nr_params=nr_params,
                config=hybrid_core_config,
                _deep_replace_config=_deep_replace_config,
                **kwargs
            )
            return nn.ModuleList([hybrid_block])

        # 2. Standard TSMixer stack
        input_dim_block = hidden_size * (1 + int(future_cov_dim > 0))
        mixer_layers = nn.ModuleList()
        for _ in range(num_blocks):
            layer = _ConditionalMixerLayer(
                input_dim=input_dim_block,
                output_dim=hidden_size,
                sequence_length=prediction_length,
                static_cov_dim=static_cov_dim,
                **kwargs,
            )
            mixer_layers.append(layer)
            input_dim_block = hidden_size
        return mixer_layers

class CustomTSMixerModule(_TSMixerModuleCustomOptimizer): #_TSMixerModule):
    def __init__(
            self,
            input_dim: int,
            output_dim: int,
            past_cov_dim: int,
            future_cov_dim: int,
            static_cov_dim: int,
            nr_params: int,
            hidden_size: int,
            ff_size: int,
            num_blocks: int,
            activation: Union[str, nn.Module],
            dropout: float,
            norm_type: Union[str, nn.Module],
            normalize_before: bool,
            n_epochs: int,
            optimizer_kwargs=None,
            overwritten=False,

            use_cross_entropy=False,
            unique_value_lists=None,
            ce_mask=None,
            use_custom_fc_hist=False,
            custom_fc_hist_params=None,
            use_custom_fc_out=False,
            custom_fc_out_params=None,
            hybrid_core_config:Optional[HybridConfigDataClass] = None,
            _deep_replace_config=None,
            **kwargs,
    ):
        if not use_custom_fc_out:
            if custom_fc_out_params is not None:
                print(f'Custom fc_out params provided but use_custom_fc_out is False. Ignoring custom_fc_out_params.')
                custom_fc_out_params = None
        from darts.models.forecasting.tsmixer_model import (
            _FeatureMixing,
            ACTIVATIONS,
            NORMS,
            logger,
            raise_log
        )
        # Validate and prepare activation module for internal usage
        if isinstance(activation, str):
            if activation not in ACTIVATIONS:
                raise raise_log(
                    ValueError(f"Invalid `activation={activation}`. Must be one of {ACTIVATIONS}."),
                    logger=logger,
                )
            activation_module = getattr(nn, activation)()
            activation_str_for_base = activation
        elif isinstance(activation, nn.Module):
            activation_module = activation
            # Base class expects string, fallback to a known string for validation
            activation_str_for_base = 'ReLU'
        else:
            raise ValueError("activation must be str or nn.Module")

        # Validate and resolve norm_type
        if isinstance(norm_type, str):
            from darts.models.forecasting.tsmixer_model import TimeBatchNorm2d, layer_norm_variants
            if norm_type not in NORMS:
                raise raise_log(
                    ValueError(f"Invalid `norm_type={norm_type}`. Must be one of {NORMS}."),
                    logger=logger,
                )
            if norm_type == "TimeBatchNorm2d":
                norm_type_resolved = TimeBatchNorm2d
            else:
                norm_type_resolved = getattr(layer_norm_variants, norm_type)
        else:
            norm_type_resolved = norm_type

        self.n_targets = output_dim
        # Call base __init__ first before assigning any modules
        super().__init__(
            input_dim=input_dim,
            output_dim=output_dim,
            past_cov_dim=past_cov_dim,
            future_cov_dim=future_cov_dim,
            static_cov_dim=static_cov_dim,
            nr_params=nr_params,
            hidden_size=hidden_size,
            ff_size=ff_size,
            num_blocks=num_blocks,
            activation=activation_str_for_base,  # Fallback string for base class validation
            dropout=dropout,
            norm_type=norm_type_resolved,
            normalize_before=normalize_before,
            optimizer_kwargs=optimizer_kwargs,
            overwritten=overwritten,

            use_cross_entropy=use_cross_entropy,
            unique_value_lists=unique_value_lists,
            ce_mask=ce_mask,
            use_custom_fc_out=use_custom_fc_out,
            custom_fc_out_params=custom_fc_out_params,
            use_custom_fc_hist=use_custom_fc_hist,
            custom_fc_hist_params=custom_fc_hist_params,

            hybrid_core_config=hybrid_core_config,

            n_epochs=n_epochs,
            _deep_replace_config=_deep_replace_config,


            **kwargs,
        )
        self.overwritten = overwritten

        # -----------------------------------------
        # NEW: store CE configuration
        # -----------------------------------------
        self.use_cross_entropy = use_cross_entropy
        self.unique_value_lists = unique_value_lists
        self.ce_mask = ce_mask
        self.output_dim = output_dim  # number of targets

        # Store actual activation for internal usage and display
        self._actual_activation_module = activation_module
        self.activation = activation_str_for_base if isinstance(activation, str) else getattr(activation, "custom_class_name", activation.__class__.__name__) # activation.__class__.__name__

        mixer_params = {
            "ff_size": ff_size,
            "activation": activation_module,
            "dropout": dropout,
            "norm_type": norm_type_resolved,
            "normalize_before": normalize_before,
        }

        # Use imported _FeatureMixing directly for initialization
        in_len = self.input_chunk_length
        out_len = self.output_chunk_length
        if not use_custom_fc_hist:
            self.fc_hist = nn.Linear(in_len, out_len)
        else:
            # custom_fc_hist_params can be:
            #   None / []  → use all registry layers
            #   str        → use that single name (or 'all')
            #   list/tuple → each element is either a string (registry) or a dict (custom module)
            if isinstance(custom_fc_hist_params, (list, tuple)):
                names = custom_fc_hist_params if len(custom_fc_hist_params) > 0 else 'all'
            else:
                names = custom_fc_hist_params if custom_fc_hist_params else 'all'

            num_features = past_cov_dim
            if not self.overwritten:
                num_features += self.n_targets

            # Create dummy input matching real layout: (B, features, time) = (1, num_features, in_len)
            dummy_hist = torch.zeros(1, num_features, in_len)
            self.fc_hist = LWSAWSL(
                in_features=in_len,
                out_features=out_len,
                expert_names=names,
                dropout=dropout,
                module_name="FC_HIST_ENCODER_at__CustomTSMixerModule_level_",
                debug_statements=True,
                hidden_size=num_features,
                target_shape=(num_features, out_len),  # ✅ (features, time) as expected
                sample_input=dummy_hist
            )


        input_dim = past_cov_dim
        if not self.overwritten:
            input_dim += self.n_targets  # include targets in input dim
        self.feature_mixing_hist = _FeatureMixing(
            sequence_length=self.output_chunk_length,
            input_dim=input_dim+future_cov_dim,
            output_dim=hidden_size,
            **mixer_params,
        )

        if future_cov_dim:
            self.feature_mixing_future = _FeatureMixing(
                sequence_length=self.output_chunk_length,
                input_dim=future_cov_dim,
                output_dim=hidden_size,
                **mixer_params,
            )
        else:
            self.feature_mixing_future = None

        self.conditional_mixer = self._build_mixer(
            prediction_length=self.output_chunk_length,
            num_blocks=num_blocks,
            hidden_size=hidden_size,
            future_cov_dim=future_cov_dim,
            static_cov_dim=static_cov_dim,
            hybrid_core_config=hybrid_core_config,
            nr_params=nr_params,
            _deep_replace_config=_deep_replace_config,
            **mixer_params,
        )

        if self.use_cross_entropy:
            if not use_custom_fc_out:
                # -----------------------------------------
                # NEW: Build per-target output heads
                # -----------------------------------------
                self.output_heads = nn.ModuleList()

                ce_list_index = 0

                for t in range(self.output_dim):
                    # Classification head
                    if self.use_cross_entropy and self.ce_mask[t]:
                        num_classes = len(self.unique_value_lists[ce_list_index])
                        head = nn.Linear(hidden_size, num_classes)
                        ce_list_index += 1

                    # Regression head
                    else:
                        head = nn.Linear(hidden_size, 1)

                    self.output_heads.append(head)
                    # print(f'Debug logs in CustomTSMixerModule: Created output head for target {t} with output size {head.out_features}')
            else:
                raise ValueError(f'RKWixer: use_custom_fc_out=True is not supported when use_cross_entropy=True. Please set use_custom_fc_out=False to use cross-entropy classification heads.'
                                 f'Shall the user insist on this combination, implement it yourself, I (the lazy dev) can\'t support it yet.')

        else:
            if not use_custom_fc_out:
                self.fc_out = nn.Linear(hidden_size, output_dim * nr_params)
            else:
                target_dim = output_dim * nr_params
                if isinstance(custom_fc_out_params, (list, tuple)):
                    names = custom_fc_out_params if len(custom_fc_out_params) > 0 else 'all'
                else:
                    names = custom_fc_out_params if custom_fc_out_params else 'all'

                dummy_out = torch.zeros(1, self.output_chunk_length, hidden_size)  # (B, T, H)
                self.fc_out = LWSAWSL(
                    in_features=hidden_size,
                    out_features=target_dim,
                    expert_names=names,
                    dropout=dropout,
                    module_name="FC_OUT_REGRESSION_at__CustomTSMixerModule_level_",
                    debug_statements=True,
                    target_shape=(self.output_chunk_length, target_dim),
                    sample_input=dummy_out,
                )


        # Optionally replace activations recursively...
        self._replace_activations(self, activation_module)
        self.register_buffer('latent_mean', None, persistent=True)
        self.register_buffer('latent_inv_cov', None, persistent=True)

    # ----------------------------------------------------------------
    # Feature extraction (everything up to the mixer output)
    # ----------------------------------------------------------------
    def _forward_features(self, x_in: PLModuleInput) -> torch.Tensor:
        x, x_future, x_static = x_in
        x = _time_to_feature(x)
        x = self.fc_hist(x)
        x = _time_to_feature(x)
        x = self.feature_mixing_hist(x)
        if self.future_cov_dim:
            x_future = self.feature_mixing_future(x_future)
            x = torch.cat([x, x_future], dim=-1)
        if self.static_cov_dim:
            x_static = x_static.reshape(x_static.shape[0], 1, -1)
            x_static = x_static.repeat(1, self.output_chunk_length, 1)
        for mixing_layer in self.conditional_mixer:
            x = mixing_layer(x, x_static=x_static)
        return x

    def extract_latent(self, x_in: PLModuleInput) -> torch.Tensor:
        """Return the latent vector after the mixer, shape (B, T, hidden_size)."""
        return self._forward_features(x_in)

    def _replace_activations(self, module, new_activation):
        if getattr(module, '_no_activation_override', False):
            return
        for name, child in module.named_children():
            if hasattr(child, 'activation') and isinstance(child.activation, nn.Module):
                setattr(child, 'activation', new_activation)
            else:
                self._replace_activations(child, new_activation)

    @staticmethod
    def _build_mixer(
            prediction_length: int,
            num_blocks: int,
            hidden_size: int,
            future_cov_dim: int,
            static_cov_dim: int,
            further_hybrid_mixer_params: Optional[dict] = None,
            nr_params: int = 1,
            hybrid_core_config: Optional[HybridConfigDataClass] = None,
            _deep_replace_config=None,
            **kwargs,
    ) -> nn.ModuleList:
        """Build the mixer blocks for the model."""

        # 1. If using Hybrid, we return a ModuleList containing just our one Hybrid block
        if hybrid_core_config is not None:
            hybrid_block = HybridCoreMixer(
                input_dim=hidden_size * (1 + int(future_cov_dim > 0)),
                future_cov_dim=future_cov_dim,
                static_cov_dim=static_cov_dim,
                hidden_size=hidden_size,
                num_blocks=num_blocks,
                prediction_length=prediction_length,

                debug_statements=True,
                nr_params=nr_params,
                config=hybrid_core_config,
                _deep_replace_config=_deep_replace_config,
                **kwargs
            )
            return nn.ModuleList([hybrid_block])

        # 2. Standard TSMixer stack
        input_dim_block = hidden_size * (1 + int(future_cov_dim > 0))
        mixer_layers = nn.ModuleList()
        for _ in range(num_blocks):
            layer = _ConditionalMixerLayer(
                input_dim=input_dim_block,
                output_dim=hidden_size,
                sequence_length=prediction_length,
                static_cov_dim=static_cov_dim,
                **kwargs,
            )
            mixer_layers.append(layer)
            input_dim_block = hidden_size
        return mixer_layers

        # ----------------------------------------------------------------
        # Train latent statistics and Mahalanobis distance
        # ----------------------------------------------------------------

    @torch.no_grad()
    def compute_latent_stats(self, dataloader, device=None):
        if device is None:
            device = next(self.parameters()).device
        self.to(device)
        self.eval()
        latents = []
        for batch in tqdm.tqdm(dataloader):
            # Extract past and static
            if isinstance(batch, (tuple, list)):
                if len(batch) == 4:
                    past, statics, _, _ = batch  # custom dataset
                elif len(batch) == 2:
                    past, statics = batch
                else:
                    past, statics = batch[0], batch[1]
            else:
                raise TypeError(f"Unexpected batch type: {type(batch)}")

            # Convert to lists if they are not already
            if not isinstance(past, (list, tuple)):
                past = [past]
            if statics is not None and not isinstance(statics, (list, tuple)):
                statics = [statics] * len(past) if statics is not None else [None] * len(past)
            elif statics is None:
                statics = [None] * len(past)

            # Process each sample individually
            for p, s in zip(past, statics):
                if p is None:
                    continue
                # Ensure p is 3D (B, T, F) – but here each is a single sample
                if p.dim() == 2:
                    p = p.unsqueeze(0)  # (1, T, F)
                # Ensure static is 3D (B, 1, S)
                if s is not None:
                    if s.dim() == 1:
                        s = s.unsqueeze(0).unsqueeze(0)  # (1, 1, S)
                    elif s.dim() == 2:
                        s = s.unsqueeze(1)  # (B, 1, S)
                # Move to device
                p = p.to(device)
                s = s.to(device) if s is not None else None
                x_in = (p, None, s)
                latent = self.extract_latent(x_in)  # (1, T, H)
                latents.append(latent.reshape(-1, latent.shape[-1]))  # flatten time

        latents = torch.cat(latents, dim=0)
        mean = latents.mean(dim=0)
        cov = (latents - mean).T @ (latents - mean) / (latents.shape[0] - 1)
        cov += torch.eye(cov.shape[0], device=cov.device, dtype=cov.dtype) * 1e-6
        inv_cov = torch.linalg.inv(cov)
        self.latent_mean = mean
        self.latent_inv_cov = inv_cov
    def mahalanobis_distance(self, latent_single_sample: torch.Tensor) -> torch.Tensor:
        """
        latent_single_sample: (T, H) – latent of one test sample over time.
        Returns the total squared Mahalanobis distance (sum over T).
        """
        if self.latent_mean is None or self.latent_inv_cov is None:
            raise RuntimeError("Latent statistics not computed. Call compute_latent_stats first.")
        T, H = latent_single_sample.shape
        # Move stats to correct device
        mean = self.latent_mean.to(latent_single_sample.device)
        inv_cov = self.latent_inv_cov.to(latent_single_sample.device)

        centered = latent_single_sample - mean.unsqueeze(0)  # (T, H)
        d = centered @ inv_cov  # (T, H)
        squared_dist = (d * centered).sum(dim=-1)  # (T,)
        return squared_dist.sum()  # scalar total distance

    @io_processor
    def forward(self, x_in: PLModuleInput) -> torch.Tensor:
        # x_hist contains the historical time series data and the historical
        """RKWixer model forward pass.

        Parameters
        ----------
        x_in
            comes as Tuple `(x_past, x_future, x_static)` where `x_past` is the input/past chunk and
            `x_future` is the output/future chunk. Input dimensions are `(batch_size, time_steps,
            components)`.

        Returns
        -------
        torch.torch.Tensor
            The output  Tensor of shape `(batch_size, output_chunk_length, output_dim, nr_params)`.
        """
        # B: batch size
        # L: input chunk length
        # T: output chunk length
        # C: target components
        # P: past cov features
        # F: future cov features
        # S: static cov features
        # H = C + P + F: historic features
        # H_S: hidden Size
        # N_P: likelihood parameters

        # `x`: (B, L, H), `x_future`: (B, T, F), `x_static`: (B, C or 1, S)
        # x = self._forward_features(x_in)  # latent
        x, x_future, x_static = x_in

        # swap feature and time dimensions (B, L, H) -> (B, H, L)
        x = _time_to_feature(x)


        # linear transformations to horizon (B, H, L) -> (B, H, T)
        x = self.fc_hist(x)

        # (B, H, T) -> (B, T, H)
        x = _time_to_feature(x)

        # feature mixing for historical features (B, T, H) -> (B, T, H_S)
        x = self.feature_mixing_hist(x)
        # print(f"Before hybrid: x mean={x.mean().item():.6f}, std={x.std().item():.6f}")


        if self.future_cov_dim:
            # feature mixing for future features (B, T, F) -> (B, T, H_S)
            x_future = self.feature_mixing_future(x_future)
            # (B, T, H_S) + (B, T, H_S) -> (B, T, 2*H_S)
            x = torch.cat([x, x_future], dim=-1)

        if self.static_cov_dim:
            # (B, C, S) -> (B, 1, C * S)
            x_static = x_static.reshape(x_static.shape[0], 1, -1)
            # repeat to match horizon (B, 1, C * S) -> (B, T, C * S)
            x_static = x_static.repeat(1, self.output_chunk_length, 1)

        for mixing_layer in self.conditional_mixer:
            # conditional mixer layers with static covariates (B, T, 2 * H_S), (B, T, C * S) -> (B, T, H_S)
            x = mixing_layer(x, x_static=x_static)

        # linear transformation to generate the forecast (B, T, H_S) -> (B, T, C * N_P)

        if self.use_cross_entropy:
            # -----------------------------------------
            # NEW: apply multi-head output
            # -----------------------------------------
            outputs = []
            for t, head in enumerate(self.output_heads):
                pred_t = head(x)  # shape (B, T, num_outputs)
                outputs.append(pred_t)
            # Return list of tensors, one per target
            return outputs
        else:

            x = self.fc_out(x)

            # (B, T, C * N_P) -> (B, T, C, N_P)
            x = x.view(-1, self.output_chunk_length, self.output_dim, self.nr_params)

        return x

def _get_runs_folder(work_dir, model_name):
    return os.path.join(work_dir, model_name)

class RKWixer(TSMixerModel):
    def __init__(self,
                 n_blocks=None,
                 hidden_size=None,
                 ff_size=None,
                 dropout=None,
                 output_chunk_shift=0,
                 activation=None,  # can be str or nn.Module,
                 use_reversible_instance_norm=False,
                 use_cross_entropy: bool = False,
                 unique_value_lists=None,
                 ce_mask=None,

                 optimizer_kwargs=None,
                 use_custom_fc_hist=False,
                 custom_fc_hist_params=None,
                 use_custom_fc_out=False,
                 custom_fc_out_params=None,

                 hybrid_core_config: Optional[HybridConfigDataClass] = None,
                 deep_layer_overwrite: Optional[dict] = None,
                 norm_type='LayerNorm',
                 *args,
                 **kwargs):
        self.hybrid_core_config = hybrid_core_config
        self.deep_layer_overwrite = deep_layer_overwrite or {}

        print(kwargs)
        if optimizer_kwargs is None:
            optimizer_kwargs = {
                "type": "adamw",
                "params": {"lr": 1e-4, "weight_decay": 1e-4, "eps": 1e-6},
                "lookahead": {"use": False},
                "scheduler": {"name": "reduce_on_plateau", "mode": "min", "factor": 0.5, "patience": 10,
                              "min_lr": 1e-12}
            }
        self.optimizer_kwargs = optimizer_kwargs


        # -----------------------------------------
        # NEW CROSS ENTROPY CONFIG
        # -----------------------------------------
        self.use_cross_entropy = use_cross_entropy
        self.unique_value_lists = unique_value_lists
        self.ce_mask = ce_mask

        print(f'RKWixer init: use_cross_entropy={self.use_cross_entropy}, unique_value_lists={self.unique_value_lists}, ce_mask={self.ce_mask}')
        # Validate CE configuration
        if self.use_cross_entropy:

            if self.unique_value_lists is None:
                raise ValueError(
                    "unique_value_lists must be provided when use_cross_entropy=True"
                )

            # If mask provided
            if self.ce_mask is not None:

                if not any(self.ce_mask):
                    raise ValueError(
                        "ce_mask cannot be all False when use_cross_entropy=True"
                    )

                if len([x for x in self.ce_mask if x]) != len(self.unique_value_lists):
                    raise ValueError(
                        "TRUE ce_mask length must match unique_value_lists length"
                        "(one CE-mask entry per CE-classified target)"
                        f". Got ce_mask length {len([x for x in self.ce_mask if x])} and "
                        f"unique_value_lists length {len(self.unique_value_lists)}."
                    )

            # If mask missing → assume all unique_value_lists correspond to CE targets
            else:
                self.ce_mask = [True] * len(self.unique_value_lists)
        # -----------------------------------------


        # Save activation parameter to distinguish later in _build_tsmixer_module
        self._user_activation = activation

        # Build model kwargs dict with model params
        model_kwargs = kwargs.pop('model_kwargs', {})
        model_kwargs['output_chunk_shift'] = output_chunk_shift

        # Assign activation string fallback for base constructor
        if activation is None:
            model_kwargs['activation'] = 'ReLU'
        elif isinstance(activation, str):
            model_kwargs['activation'] = activation
        elif isinstance(activation, nn.Module):
            # Fallback needed because base expects a string key
            model_kwargs['activation'] = 'ReLU'
        else:
            raise ValueError("activation must be str, nn.Module, or None")

        kwargs['model_kwargs'] = model_kwargs
        kwargs['use_reversible_instance_norm'] = use_reversible_instance_norm

        self.use_custom_fc_hist = use_custom_fc_hist
        self.custom_fc_hist_params = custom_fc_hist_params
        self.use_custom_fc_out = use_custom_fc_out
        self.custom_fc_out_params = custom_fc_out_params
        self.norm_type = norm_type

        print(f'printing kwargs in RKWixer init: {kwargs}')
        super().__init__(hidden_size=hidden_size, num_blocks=n_blocks, dropout=dropout, ff_size=ff_size, norm_type=norm_type, *args, **kwargs)

        self.lr = self.optimizer_kwargs.get('lr', 0.0005)
        self.use_reversible_instance_norm=use_reversible_instance_norm

        #TODO: CREATE A DESCRIPTIVE OBJ!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!

    def fit_from_dataset(
            self,
            train_dataset,
            val_dataset=None,
            trainer=None,
            verbose=None,
            epochs=0,
            dataloader_kwargs=None,
            load_best=False,
    ):
        def is_darts_dataset(ds):
            try:
                sample = ds[0]
                # Check if sample structure resembles Darts' expected input-output:
                # sample is tuple or list, last element (future_target) has shape matching output_chunk_length
                if not isinstance(sample, (list, tuple)):
                    return False
                # Usually future_target is last, check shape if possible
                future_target = sample[-1]
                if not hasattr(future_target, "shape"):
                    return False
                # Check if shape[0] corresponds to output_chunk_length expected by the model
                expected_out_len = self.output_chunk_length if hasattr(self, "output_chunk_length") else None
                if expected_out_len is None:
                    # fallback: assume Darts dataset if other conditions passed
                    return True
                return future_target.shape[0] == expected_out_len
            except Exception:
                return False

        if is_darts_dataset(train_dataset):
            try:
                return super().fit_from_dataset(
                    train_dataset=train_dataset,
                    val_dataset=val_dataset,
                    trainer=trainer,
                    verbose=verbose,
                    epochs=epochs,
                    dataloader_kwargs=dataloader_kwargs,
                    load_best=load_best,
                )
            except Exception as e:
                warnings.warn(f"[RKWixer]::\n\tFailed original Darts fit_from_dataset with error:\n\t\t{e}.\nFalling back to custom. [EXTRA TRY]")
                return self.fit_from_dataset_custom(
                    train_dataset=train_dataset,
                    val_dataset=val_dataset,
                    trainer=trainer,
                    verbose=verbose,
                    epochs=epochs,
                    dataloader_kwargs=dataloader_kwargs,
                    load_best=load_best,
                )
        else:
            return self.fit_from_dataset_custom(
                train_dataset=train_dataset,
                val_dataset=val_dataset,
                trainer=trainer,
                verbose=verbose,
                epochs=epochs,
                dataloader_kwargs=dataloader_kwargs,
                load_best=load_best,
            )


    def fit_from_dataset_custom(
            self,
            train_dataset,
            val_dataset=None,
            random_valdataset_pct=0.0,
            trainer=None,
            verbose=None,
            epochs=0,
            dataloader_kwargs=None,
            load_best=False,
    ):

        # ---------- Split / merge validation dataset ----------
        if random_valdataset_pct > 0:
            n_train = len(train_dataset)
            n_val = int(n_train * random_valdataset_pct)
            if n_val == 0:
                n_val = 1  # at least one sample
            indices = torch.randperm(n_train).tolist()
            train_subset = torch.utils.data.Subset(train_dataset, indices[:-n_val])
            val_subset = torch.utils.data.Subset(train_dataset, indices[-n_val:])
            train_dataset = train_subset
            if val_dataset is not None:
                val_dataset = torch.utils.data.ConcatDataset([val_subset, val_dataset])
            else:
                val_dataset = val_subset
        elif val_dataset is not None:
            pass  # use as provided

        # ---------- (Optional) shape check ----------
        # if val_dataset is not None:
        #     val_sample = val_dataset[0]
        #     # val_sample is typically a tuple (x, mf) – take x
        #     val_x = np.asarray(val_sample[0])  # safe even if it's already an array
        #
        #     if hasattr(self, 'train_sample'):
        #         train_x_sample = self.train_sample[0] if isinstance(self.train_sample, tuple) else self.train_sample
        #         train_x = np.asarray(train_x_sample[0]) if isinstance(train_x_sample, (tuple, list)) else np.asarray(
        #             train_x_sample)
        #
        #         val_feat_dim = val_x.shape[-1] if val_x.ndim >= 2 else val_x.shape[0]
        #         train_feat_dim = train_x.shape[-1] if train_x.ndim >= 2 else train_x.shape[0]
        #
        #         if val_feat_dim != train_feat_dim:
        #             raise ValueError(
        #                 f"Validation dataset feature dimension {val_feat_dim} does not match "
        #                 f"training feature dimension {train_feat_dim}."
        #             )



        # Setup trainer, model, data loaders skipping Darts sequential checks
        trainer, model, train_loader, val_loader = self._setup_for_train_custom(
            train_dataset=train_dataset,
            val_dataset=val_dataset,
            trainer=trainer,
            verbose=verbose,
            epochs=epochs,
            dataloader_kwargs=dataloader_kwargs,
            load_best=load_best,
        )
        # Fit model via Lightning trainer on model.model
        # ─── AUDIT ─────────────────────────────────────────────────
        audit_model_capacity(model, train_dataset, trace=True)  # trace=True prints every parameter
        # ───────────────────────────────────────────────────────────
        trainer.fit(model, train_dataloaders=train_loader, val_dataloaders=val_loader)
        # print("\nRaw mix_gate (before softmax):", model.conditional_mixer.mix_gate.data)
        try:
            print("\n" + "=" * 60)
            print("LEARNED WEIGHTS AFTER TRAINING")
            print("=" * 60)

            # 1. fc_hist weights
            if hasattr(model, 'fc_hist'):
                if hasattr(model.fc_hist, 'parallel_weights'):  # LWSAWSL
                    print("\n[fc_hist] Linear Weighted Sum weights (after softmax):")
                    p_weights = torch.softmax(model.fc_hist.parallel_weights, dim=0)
                    for name, w in zip(model.fc_hist.experts.keys(), p_weights):
                        print(f"   {name}: {w.item():.4f}")
                    # Also print raw weights (optional)
                    print(f"[fc_hist] Raw parallel_weights: {model.fc_hist.parallel_weights.data.cpu().numpy()}")
                elif isinstance(model.fc_hist, nn.Linear):
                    print("\n[fc_hist] Plain Linear layer (no learnable expert weights).")
                else:
                    print("\n[fc_hist] Unknown type – skipping weights print.")

            # 2. fc_out weights
            if hasattr(model, 'fc_out'):
                if hasattr(model.fc_out, 'parallel_weights'):  # LWSAWSL
                    print("\n[fc_out] Linear Weighted Sum weights (after softmax):")
                    p_weights = torch.softmax(model.fc_out.parallel_weights, dim=0)
                    for name, w in zip(model.fc_out.experts.keys(), p_weights):
                        print(f"   {name}: {w.item():.4f}")
                    print(f"[fc_out] Raw parallel_weights: {model.fc_out.parallel_weights.data.cpu().numpy()}")
                elif isinstance(model.fc_out, nn.Linear):
                    print("\n[fc_out] Plain Linear layer (no learnable expert weights).")
                else:
                    print("\n[fc_out] Unknown type – skipping weights print.")

            # 3. HybridCoreMixer mix_gate weights (if used)
            if hasattr(model, 'conditional_mixer') and len(model.conditional_mixer) > 0:
                mixer = model.conditional_mixer[0]
                if hasattr(mixer, 'print_activation_and_gate_weights'):
                    mixer.print_activation_and_gate_weights()
                if hasattr(mixer, 'mix_gate'):
                    print("\n[HybridCoreMixer] Gate weights (softmax applied):")
                    weights = torch.softmax(mixer.mix_gate, dim=0)
                    names = ['Default'] + list(mixer.experts.keys())
                    for name, w in zip(names, weights):
                        print(f"   {name}: {w.item():.4f}")
                    # Also print raw gate logits
                    print(f"[HybridCoreMixer] Raw mix_gate: {mixer.mix_gate.data.cpu().numpy()}")

            print("=" * 60 + "\n")
            # 4. HybridCoreMixer final hidden sizes (actual vs desired)
            if hasattr(model, 'conditional_mixer') and len(model.conditional_mixer) > 0:
                mixer = model.conditional_mixer[0]
                if hasattr(mixer, '_built_sizes') and mixer._built_sizes:
                    print("\n[HCM] Final expert hidden sizes (actual):")
                    for name, sz in mixer._built_sizes.items():
                        print(f"   {name}: {sz}")
                    print(f"   Default mixer hidden size: {mixer._default_hidden}")
                    print(f"   Total hidden size (RKWixer): {mixer._total_hidden}")
                    print(f"   Total budget for experts: {mixer._total_budget}")
                    if mixer._varying and hasattr(mixer, '_core_names'):
                        desired = mixer.get_desired_sizes()
                        print("   Desired hidden sizes (from logits, rounded to multiples of 4):")
                        for name, sz in zip(mixer._core_names, desired):
                            print(f"      {name}: {sz}")
                    # Optional: print raw sigmoid fractions
                    if mixer._varying and hasattr(mixer, '_core_size_logits'):
                        print("   Raw sigmoid fractions (desired / budget):")
                        for idx, logit in enumerate(mixer._core_size_logits):
                            frac = torch.sigmoid(logit).item()
                            print(f"      {mixer._core_names[idx]}: {frac:.3f}")
        except: pass


        self.last_train_loss = trainer.callback_metrics.get('train_loss', None)
        self.last_val_loss = trainer.callback_metrics.get('val_loss', None)

        print(f'Last training loss: {self.last_train_loss}')
        print(f'Last validation loss: {self.last_val_loss}')
        # ---------- Compute latent statistics for Mahalanobis ----------
        device = next(model.parameters()).device
        # model.compute_latent_stats(train_loader, device=device)


        self.model = model
        self.trainer = trainer
        self.n_targets = self.model.output_dim
        return self

    def _setup_for_train_custom(
            self,
            train_dataset,
            val_dataset=None,
            trainer=None,
            verbose=None,
            epochs=0,
            dataloader_kwargs=None,
            load_best=False,
    ):

        if self.model is None:
                train_sample = train_dataset[0]  # (x_sample, y_sample)
                x_sample, y_sample = train_sample
            # try:
                y_data = np.asarray(y_sample)


                # For output dim
                if y_data.ndim == 1:
                    output_dim = y_data.shape[0]
                else:
                    output_dim = y_data.shape[1]

                self.train_sample = train_sample
                self.output_dim = output_dim

                self.model = self._init_model(trainer)
            # except Exception as e:
            #     raise RuntimeError(f"Failed to initialize model in custom setup_for_train: {e}\n\nX sample was:\n {x_sample} \n\n and y sample was:\n{y_sample}")


        # Skip all sequence dimensionality checks
        # Simply prepare DataLoader
        dataloader_kwargs = dict(
            {
                "batch_size": self.batch_size,
                "shuffle": True,
                "pin_memory": True,
                "drop_last": False,
            },
            **(dataloader_kwargs or dict()),
        )

        train_loader = DataLoader(train_dataset, **dataloader_kwargs)

        val_loader = None
        if val_dataset is not None:
            val_loader = DataLoader(val_dataset, shuffle=False, pin_memory=True, drop_last=False)



        # Setup Lightning Trainer
        train_num_epochs = epochs if epochs > 0 else self.n_epochs
        trainer = self._setup_trainer(trainer, self.model, verbose, train_num_epochs)
        # Remove any existing progress bar callbacks and add our simple one
        # Return prepared components
        if verbose:
            trainer.callbacks = [cb for cb in trainer.callbacks
                                 if not isinstance(cb, (TQDMProgressBar, pl.callbacks.RichProgressBar))]

            trainer.callbacks.append(TrainingOnlyProgressBar(refresh_rate=1))
            trainer.enable_progress_bar = True
        return trainer, self.model, train_loader, val_loader

    def predict(
            self,
            n: int,
            series: Optional[Union[TimeSeries, Sequence[TimeSeries]]] = None,
            past_covariates: Optional[Union[TimeSeries, Sequence[TimeSeries]]] = None,
            future_covariates: Optional[Union[TimeSeries, Sequence[TimeSeries]]] = None,
            trainer: Optional[pl.Trainer] = None,
            batch_size: Optional[int] = None,
            verbose: Optional[bool] = None,
            n_jobs: int = 1,
            roll_size: Optional[int] = None,
            num_samples: int = 1,
            dataloader_kwargs: Optional[dict[str, Any]] = None,
            mc_dropout: bool = False,
            predict_likelihood_parameters: bool = False,
            show_warnings: bool = True,
            random_state: Optional[int] = None,
            *,
            custom_dataset: Optional[Dataset] = None,
            custom_batch_size: Optional[int] = None,
    ) -> Union[TimeSeries, Sequence[TimeSeries]]:
        """
        Flexible predict to dispatch to original Darts predict OR custom dataset prediction depending on self.overwritten.

        When self.overwritten is True:
            - Use custom_dataset input (e.g., CustomArrayDataset) to predict.
            - Ignore series & covariates inputs since dataset encodes all.
            - Use custom_batch_size instead of batch_size.
        Otherwise:
            - Call super().predict() with original series & covariates interface.
        """

        if getattr(self, "overwritten", False):
            return self.custom_predict(n=n,
                                       dataset=custom_dataset,
                                       batch_size=batch_size if custom_batch_size is None else custom_batch_size,
                                       verbose=verbose if verbose is not None else False,
                                       dataloader_kwargs=dataloader_kwargs,
                                       trainer=trainer,
                                       roll_size=roll_size,
                                       )

        else:
            # Not overwritten: call original darts predict()
            return super().predict(
                n=n,
                series=series,
                past_covariates=past_covariates,
                future_covariates=future_covariates,
                trainer=trainer,
                batch_size=batch_size,
                verbose=verbose,
                n_jobs=n_jobs,
                roll_size=roll_size,
                num_samples=num_samples,
                dataloader_kwargs=dataloader_kwargs,
                mc_dropout=mc_dropout,
                predict_likelihood_parameters=predict_likelihood_parameters,
                show_warnings=show_warnings,
                random_state=random_state,
            )

    def custom_predict(self, n:int, dataset: Dataset, batch_size: int = None, verbose: bool = False,
                       dataloader_kwargs: dict = None, trainer=None, roll_size=None,  return_uncertainties=False):
        """
        Custom prediction path compatible with overwritten TSMixer (no TimeSeries objects).
        Dataset returns tuples: (past_covariates, static_covariates)
        """
        self.pred_n = n
        if dataset is None:
            raise ValueError("For overwritten model, provide 'custom_dataset' to predict()")

        # Setup trainer
        self.trainer = self._setup_trainer(
            trainer=trainer,
            model=self.model,
            verbose=verbose,
            epochs=self.n_epochs
        )

        # Simple dataloader setup
        dataloader_kwargs = dict(
            {
                "batch_size": batch_size or 1,
                "pin_memory": True,
                "drop_last": False,
                "shuffle": False,
            },
            **(dataloader_kwargs or {})
        )

        # ✅ Minimal collate that stacks (past_covariates, static_covariates)
        def collate_inputs(batch):
            # batch: list of tuples [(past_cov, static_cov), ...]
            past_list = [item[0] for item in batch if item[0] is not None]
            statics_list = [item[1] for item in batch if item[1] is not None]

            past_covariates = torch.cat(past_list, dim=0)  # (B, L, F)
            static_covariates = torch.cat(statics_list, dim=0) if statics_list else None
            # print(f'Custom collate output: past_covariates shape: {past_covariates.shape}, static_covariates shape: {static_covariates.shape if static_covariates is not None else None}')
            roll_val = -1 if roll_size is None else roll_size
            return (past_covariates, static_covariates, torch.tensor([n]), torch.tensor([roll_val]))


        pred_loader = DataLoader(dataset, collate_fn=collate_inputs, **dataloader_kwargs)
        # print(">>> prediction-time model output layer =", self.model.fc_out)
        # print(">>> n_targets =", self.n_targets)


        out = self.trainer.predict(model=self.model, dataloaders=pred_loader)

        predictions = []
        for batch_pred in out:
            if isinstance(batch_pred, (list, tuple)):
                pred_tensor = batch_pred[0]
            else:
                pred_tensor = batch_pred
            predictions.append(pred_tensor.detach().cpu().numpy())

        predictions = np.concatenate(predictions, axis=0)
        if not return_uncertainties:
            return predictions

            # ---------- Compute Mahalanobis & entropy ----------
        self.model.eval()
        all_mahalanobis = []
        all_entropies_per_head = []  # list of lists per head

        with torch.no_grad():
            for batch in pred_loader:
                past, statics, _, _ = batch  # our custom collate returns 4 elements
                x_in = (past, None, statics)
                latent = self.model.extract_latent(x_in)  # (B, T, H)

                # Mahalanobis distance per sample in batch
                for i in range(latent.shape[0]):
                    dist = self.model.mahalanobis_distance(latent[i])  # scalar sum over time
                    all_mahalanobis.append(dist.item())

                if self.model.use_cross_entropy:
                    logits_list = self.model(x_in)  # list of (B, T, num_classes)
                    for h_idx, logi in enumerate(logits_list):
                        probs = torch.softmax(logi, dim=-1)
                        ent = -torch.sum(probs * torch.log(probs + 1e-10), dim=-1)  # (B, T)
                        sample_ent = ent.sum(dim=-1)  # sum over time → scalar per sample
                        if len(all_entropies_per_head) <= h_idx:
                            all_entropies_per_head.append([])
                        all_entropies_per_head[h_idx].extend(sample_ent.cpu().tolist())

        mahalanobis = np.array(all_mahalanobis)
        entropies = [np.array(h) for h in all_entropies_per_head] if all_entropies_per_head else None
        return predictions, mahalanobis, entropies


    def _create_model(self, train_sample):
        using_normal_tsmixer_behaviour=True
        try:
            (
                past_target,
                past_covariates,
                historic_future_covariates,
                future_covariates,
                static_covariates,
                future_target,
            ) = train_sample
        except:
            past_target = None
            past_covariates = train_sample[0][0]
            historic_future_covariates = None
            future_covariates = None
            static_covariates = train_sample[0][-1]
            future_target = train_sample[-1]
            using_normal_tsmixer_behaviour=False

        if using_normal_tsmixer_behaviour:
            input_dim = past_target.shape[1]
            output_dim = future_target.shape[1]

            static_cov_dim = (
                static_covariates.shape[0] * static_covariates.shape[1]
                if static_covariates is not None
                else 0
            )
            future_cov_dim = future_covariates.shape[1] if future_covariates is not None else 0
            past_cov_dim = past_covariates.shape[1] if past_covariates is not None else 0
            nr_params = 1 if self.likelihood is None else self.likelihood.num_parameters

            pl_params = dict(self.pl_module_params)
            # Remove optimizer_kwargs from pl_params if present to avoid duplicates
            pl_params.pop('optimizer_kwargs', None)
            # pl_params.pop('use_reversible_instance_norm', None)
        else:
            past_cov_dim = past_covariates.shape[1] if past_covariates is not None else None
            # print(f'[RKWixer]::\nUsing overwritten model::\n\tDetected past_cov_dim={past_cov_dim}')
            output_dim = future_target.shape[1] if len(future_target.shape) > 1 else 1
            # print(f'[RKWixer]::\nUsing overwritten model::\n\tDetected output_dim={output_dim} because of {future_target.shape}')
            # Supply zeros or sensible defaults if needed
            if past_cov_dim is None:
                raise RuntimeError("[RKWixer]::\nUsing overwritten model::\n\tpast_covariates (input features) must be provided")

            # Handle static covariates shape safely
            if static_covariates is not None:
                if static_covariates is not None:
                    if len(static_covariates.shape) == 1:
                        static_cov_dim = static_covariates.shape[0]  # 1D array length
                    elif len(static_covariates.shape) == 2:
                        static_cov_dim = static_covariates.shape[0] * static_covariates.shape[1]  # flatten shape
                    else:
                        raise ValueError(f"Unexpected static_covariates shape: {static_covariates.shape}")
                else:
                    static_cov_dim = 0

            else :
                static_cov_dim = 0
            input_dim = past_cov_dim
            future_cov_dim = 0

        nr_params = 1 if self.likelihood is None else self.likelihood.num_parameters

        pl_params = dict(self.pl_module_params)
        # Remove optimizer_kwargs from pl_params if present to avoid duplicates
        pl_params.pop('optimizer_kwargs', None)
        # pl_params.pop('use_reversible_instance_norm', None)
        model = CustomTSMixerModule(
            input_dim=input_dim,
            output_dim=output_dim,
            past_cov_dim=past_cov_dim,
            future_cov_dim=future_cov_dim,
            static_cov_dim=static_cov_dim,
            nr_params=nr_params,
            hidden_size=self.hidden_size,
            ff_size=self.ff_size,
            num_blocks=self.num_blocks,
            activation=self._user_activation,  # can be string or nn.Module
            dropout=self.dropout,
            norm_type=self.norm_type,
            normalize_before=self.normalize_before,
            optimizer_kwargs=self.optimizer_kwargs,
            overwritten=not using_normal_tsmixer_behaviour,
            n_epochs=self.n_epochs,
            use_cross_entropy=self.use_cross_entropy,
            unique_value_lists=self.unique_value_lists,
            ce_mask=self.ce_mask,
            hybrid_core_config=self.hybrid_core_config,

            use_custom_fc_hist=self.use_custom_fc_hist,
            custom_fc_hist_params=self.custom_fc_hist_params,
            use_custom_fc_out=self.use_custom_fc_out,
            custom_fc_out_params=self.custom_fc_out_params,
            _deep_replace_config=self.deep_layer_overwrite,


            **pl_params,
        )
        self.overwritten = not using_normal_tsmixer_behaviour
        if self.deep_layer_overwrite:
            target_cls = self.deep_layer_overwrite.get('target', nn.Linear)
            replacement_cls = self.deep_layer_overwrite.get('replacement', UniversalLinear)
            mode = self.deep_layer_overwrite.get('mode', 'global')
            if target_cls is nn.Linear and replacement_cls is UniversalLinear:
                # Create a global logits parameter if mode=='global'
                global_logits = None
                if mode == 'global':
                    # Count total number of Linear layers? Not necessary – we can share one parameter.
                    num_experts = 1 + len(UniversalLinear.expert_names)  # 1 (linear) + 16 = 17
                    global_logits = nn.Parameter(torch.zeros(num_experts))
                replace_linear_with_universal(model, mode=mode, global_mix_logits=global_logits, verbose=True)
                # ---- FIX SHAPE MISMATCHES ----
                for name, module in model.named_modules():
                    if isinstance(module, UniversalLinear):
                        linear_out, linear_in = module.linear.weight.shape
                        if linear_out != module.out_features or linear_in != module.in_features:
                            # The internal linear layer has wrong shape – rebuild it correctly
                            correct_out = module.out_features
                            correct_in = module.in_features
                            old_bias = module.linear.bias is not None
                            device = module.linear.weight.device
                            dtype = module.linear.weight.dtype
                            # Create a new linear layer with the right dimensions
                            new_linear = nn.Linear(correct_in, correct_out, bias=old_bias, device=device, dtype=dtype)
                            # Copy whatever data fits (top‑left crop)
                            with torch.no_grad():
                                out_copy = min(linear_out, correct_out)
                                in_copy = min(linear_in, correct_in)
                                new_linear.weight[:out_copy, :in_copy] = module.linear.weight[:out_copy, :in_copy]
                                if old_bias:
                                    new_bias = min(linear_out, correct_out)
                                    new_linear.bias[:new_bias] = module.linear.bias[:new_bias]
                            # Replace the inner linear layer
                            module.linear = new_linear
                            # Also resize per‑expert scale/bias that depend on out_features
                            for ename in module.expert_names:
                                scale_param = getattr(module, f'{ename}_scale')
                                bias_param = getattr(module, f'{ename}_bias')
                                old_len = scale_param.shape[0]
                                new_scale = torch.ones(correct_out, device=device, dtype=dtype)
                                new_bias = torch.zeros(correct_out, device=device, dtype=dtype)
                                copy_len = min(old_len, correct_out)
                                new_scale[:copy_len] = scale_param[:copy_len]
                                new_bias[:copy_len] = bias_param[:copy_len]
                                setattr(module, f'{ename}_scale', nn.Parameter(new_scale))
                                setattr(module, f'{ename}_bias', nn.Parameter(new_bias))
                            # Update the route buffer as well (random indices within correct in_features)
                            module.route = torch.randint(0, correct_in, (correct_out,), device=device)
        def initialize_weights(m):
            if isinstance(m, nn.Linear):
                nn.init.xavier_uniform_(m.weight)
                if m.bias is not None:
                    nn.init.zeros_(m.bias)
            elif isinstance(m, UniversalLinear):
                nn.init.xavier_uniform_(m.linear.weight)
                if m.linear.bias is not None:
                    nn.init.zeros_(m.linear.bias)

        model.apply(initialize_weights)
        # print("DEBUG at training:")
        # print("past_covariates shape:", past_covariates.shape)
        # print("static_covariates shape:", None if static_covariates is None else static_covariates.shape)
        # print("future_target shape:", future_target.shape)
        # print("→ computed output_dim:", output_dim)

        return model

    def _init_model(self, trainer: Optional[pl.Trainer] = None) -> PLForecastingModule:
        if hasattr(self, "model") and self.model is not None:
            print(f'init model recalled, returning existing!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!')
            return self.model
        """Initializes model and trainer based on examples of input/output tensors (to get the sizes right):"""
        raise_if(
            self.pl_module_params is None,
            "`pl_module_params` must be extracted in __init__ method of `TorchForecastingModel` subclass after "
            "calling `super.__init__(...)`. Do this with `self._extract_pl_module_params(**self.model_params).`",
        )

        # self.pl_module_params["train_sample_shape"] = [
        #     variate.shape if variate is not None else None
        #     for variate in self.train_sample
        # ]

        def get_shape(x):
            if isinstance(x, (list, tuple)):
                return tuple(get_shape(i) for i in x)
            else:
                return getattr(x, 'shape', None)

        self.pl_module_params["train_sample_shape"] = [
            get_shape(variate) if variate is not None else None
            for variate in self.train_sample
        ]
        # the tensors have shape (chunk_length, nr_dimensions)
        model = self._create_model(self.train_sample)
        self._module_name = model.__class__.__name__


        precision = None
        if isinstance(self.train_sample[0], list) or isinstance(self.train_sample[0], np.ndarray) or isinstance(self.train_sample[0], tuple):
            dtype = self.train_sample[0][0].dtype
        else:
            dtype = self.train_sample[0].dtype
        dtype = np.dtype(dtype.numpy_dtype) if hasattr(dtype, 'numpy_dtype') else np.float32
        if np.issubdtype(dtype, np.float32):
            logger.info("Time series values are 32-bits; casting model to float32.")
            precision = "32" if not pl_200_or_above else "32-true"
        elif np.issubdtype(dtype, np.float64):
            logger.info("Time series values are 64-bits; casting model to float64.")
            precision = "64" if not pl_200_or_above else "64-true"
        else:
            raise_log(
                ValueError(
                    f"Invalid time series data type `{dtype}`. Cast your data to `np.float32` "
                    f"or `np.float64`, e.g. with `TimeSeries.astype(np.float32)`."
                ),
                logger,
            )
        self.trainer_params["precision"] = precision

        # we need to save the initialized TorchForecastingModel as PyTorch-Lightning only saves module checkpoints
        if self.save_checkpoints:
            self.save(
                os.path.join(
                    _get_runs_folder(self.work_dir, self.model_name), INIT_MODEL_NAME
                )
            )
        return model

    def _build_tsmixer_module(self):
        if isinstance(self._user_activation, (str, type(None))):
            return super()._build_tsmixer_module()
        elif isinstance(self._user_activation, nn.Module):
            act = self._user_activation
            module = _TSMixerModule(
                input_dim=self.input_chunk_length,
                output_dim=self.output_chunk_length,
                past_cov_dim=getattr(self, '_past_cov_dim', 0),
                future_cov_dim=getattr(self, '_future_cov_dim', 0),
                static_cov_dim=getattr(self, '_static_cov_dim', 0),
                nr_params=getattr(self, 'nr_params', 1),
                hidden_size=self.hidden_size,
                ff_size=self.ff_size,
                num_blocks=self.num_blocks,
                activation=act,
                dropout=self.dropout,
                norm_type=self.norm_type,
                normalize_before=self.normalize_before
            )
            return module
        else:
            raise ValueError("Invalid activation type")








