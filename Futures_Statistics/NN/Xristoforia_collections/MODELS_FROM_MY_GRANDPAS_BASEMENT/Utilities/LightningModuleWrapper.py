import warnings
from darts.utils.data.torch_datasets.utils import PLModuleInput, TorchTrainingBatch, TorchBatch
import pytorch_lightning as pl
import torch

class LightningModuleWrapper(pl.LightningModule):
    def __init__(self, original_module, overwrite=False):
        super().__init__()
        # Save the original PL module instance
        # object.__setattr__(self, "_original", original_module)
        self._original = original_module
        self.overwritten = overwrite
    def training_step(self, train_batch, batch_idx):

        loss = self._train_val_step(
            batch=train_batch,
            name="train",
            criterion=self._original.train_criterion,
            metrics=self._original.train_metrics,
        )
        if isinstance(loss, torch.Tensor):
            try:
                self.log("train_loss", loss, on_step=False, on_epoch=True, prog_bar=True)
            except Exception as e:
                pass
        return loss

    def _train_val_step(
            self,
            batch: TorchTrainingBatch,
            name: str,
            criterion,
            metrics,
    ) -> torch.Tensor:
        """performs a training or validation step"""
        if not self.overwritten:
            (
                past_target,
                past_covariates,
                historic_future_covariates,
                future_covariates,
                static_covariates,
                sample_weight,
                future_target,
            ) = batch
        else:
            past_target = None
            past_covariates = batch[0][0]
            historic_future_covariates = None
            future_covariates = None
            static_covariates = batch[0][-1]
            future_target = batch[-1]
            sample_weight = None

        output = self._original._produce_train_output(
            (
                past_target,
                past_covariates,
                historic_future_covariates,
                future_covariates,
                static_covariates,
            ),
        )

        loss = self._original._compute_loss(output, future_target, criterion, sample_weight)
        try:
            self.log(
                f"{name}_loss",
                loss,
                batch_size=past_target.shape[0] if past_target is not None else None,
                prog_bar=True,
                sync_dist=True,
            )
        except Exception as e:
            warnings.warn(f'Log not supported in custom loops. This comes from the custom "_train_val_step" function in the "LightningModuleWrapper" Class')
        self._original._update_metrics(output, future_target, metrics)
        return loss

    def configure_optimizers(self):
        return self._original.configure_optimizers()


    def __getattribute__(self, name):
        # Always allow access to _original attribute
        if name == "_original":
            return object.__getattribute__(self, "_original")

        # Override training_step explicitly — return the wrapper's version
        if name == "training_step":
            return object.__getattribute__(self, "training_step")



        # First try to get the attribute from the wrapper itself (if you added any others)
        try:
            return object.__getattribute__(self, name)
        except AttributeError:
            # If not found on the wrapper, forward to original module transparently
            original = object.__getattribute__(self, "_original")
            return getattr(original, name)