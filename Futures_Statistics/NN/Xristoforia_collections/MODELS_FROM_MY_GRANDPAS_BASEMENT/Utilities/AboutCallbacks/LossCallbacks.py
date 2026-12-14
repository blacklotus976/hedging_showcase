import numpy as np
import pytorch_lightning as pl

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




