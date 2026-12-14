import time
import pynvml
from pytorch_lightning.callbacks import Callback
import torch
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutLogging.TrainLoggers import \
    TXTLoggerTrainLoss


def get_gpu_utilization():
    # Requires `nvidia-smi` installed and accessible, or use pynvml
    try:
        pynvml.nvmlInit()
        handle = pynvml.nvmlDeviceGetHandleByIndex(0)
        util = pynvml.nvmlDeviceGetUtilizationRates(handle)
        return util.gpu
    except Exception:
        return -1

class GPUUsageLogger(Callback):

    def __init__(self, logger_obj: TXTLoggerTrainLoss):
        super().__init__()
        self.logger = logger_obj
    def on_train_epoch_start(self, trainer, pl_module):
        if torch.cuda.is_available():
            gpu_memory = torch.cuda.memory_reserved(0) / 1e9  # GB
            gpu_util = get_gpu_utilization()
            self.logger.just_log(f"\t\t[GPU Usage] Epoch {trainer.current_epoch} start: Mem reserved: {gpu_memory:.2f} GB, Utilization: {gpu_util}%")

    def on_train_epoch_end(self, trainer, pl_module):
        if torch.cuda.is_available():
            gpu_memory = torch.cuda.memory_reserved(0) / 1e9
            gpu_util = get_gpu_utilization()
            self.logger.just_log(f"\t\t[GPU Usage] Epoch {trainer.current_epoch} end: Mem reserved: {gpu_memory:.2f} GB, Utilization: {gpu_util}%")


class BatchSpeedLogger(Callback):

    def __init__(self, logger_obj: TXTLoggerTrainLoss):
        super().__init__()
        self.logger = logger_obj
    def on_train_batch_start(self, trainer, pl_module, batch, batch_idx, dataloader_idx=0):
        self.start_time = time.time()

    def on_train_batch_end(self, trainer, pl_module, outputs, batch, batch_idx, dataloader_idx=0):
        elapsed = time.time() - self.start_time
        batch_size = batch[0].size(0) if isinstance(batch, (tuple, list)) else len(batch)
        speed = batch_size / elapsed if elapsed > 0 else 0
        self.logger.just_log(f"\t\tBatch {batch_idx}: {speed:.2f} samples/sec, time: {elapsed:.3f}s")



class PrintDeviceCallback(Callback):
    def on_train_start(self, trainer, pl_module):
        if torch.cuda.is_available():
            device_index = pl_module.device.index if pl_module.device.index is not None else 0
            device_name = torch.cuda.get_device_name(device_index)
            print(f"\n[INFO] Training on device: {pl_module.device} - {device_name}")
        else:
            print("\n[INFO] Training on CPU")