from torch.utils.data import Sampler
import torch
from darts.utils.data import TorchTrainingDataset
from torch.utils.data import Dataset, DataLoader, Subset, get_worker_info

class DynamicRandomSampler(Sampler):
    def __init__(self, dataset, seed=None):
        self.dataset = dataset
        self.seed = seed

    def __iter__(self):
        length = len(self.dataset)  # Query current length every epoch/iteration
        indices = np.random.permutation(length)
        return iter(indices)

    def __len__(self):
        return len(self.dataset)

    def set_epoch(self, epoch):
        if self.seed is not None:
            self.seed = (self.seed + epoch) % 2 ** 32


class ProgressiveDataset(Dataset):
    def __init__(self, full_dataset, total_epochs=10000):
        self.full_dataset = full_dataset
        self.total_epochs = total_epochs
        self.current_epoch = 0
        self.update_subset()

    def set_total_epochs(self, total_epochs):
        self.total_epochs = total_epochs
    def set_current_epoch(self, current_epoch):
        self.current_epoch = current_epoch

    def update_subset(self):
        # Calculate increment step for progressive exposure (10% per 10% epochs)
        fraction = min(1.0, (self.current_epoch / self.total_epochs))
        fraction = round(fraction * 10) / 10  # round to nearest 10%
        subset_size = int(len(self.full_dataset) * fraction)
        self.indices = np.random.choice(len(self.full_dataset), max(subset_size, 1), replace=False)
        self.subset = Subset(self.full_dataset, self.indices)

    def __len__(self):
        return len(self.subset)

    def __getitem__(self, idx):
        return self.subset[idx]

    def set_epoch(self, epoch):
        self.current_epoch = epoch
        self.update_subset()

class ProgressiveDartsTrainingDataset(TorchTrainingDataset):
    def __init__(self, *args, total_epochs=10000, **kwargs):
        super().__init__(*args, **kwargs)  # args typically include series, input_chunk_length, output_chunk_length, etc.
        self.total_epochs = total_epochs
        self.current_epoch = 0
        self.update_subset()

    def update_subset(self):
        fraction = min(1.0, self.current_epoch / self.total_epochs)
        # Round fraction to next 10%
        fraction = (int(fraction * 10) + 1) / 10 if fraction > 0 else 0.1
        subset_size = int(len(self) * fraction)
        subset_size = max(subset_size, 1)  # at least 1 sample
        indices = np.random.choice(len(self), subset_size, replace=False)
        self.subset = Subset(self, indices)

    def __len__(self):
        return len(self.subset)

    def __getitem__(self, idx):
        return self.subset[idx]

    def set_epoch(self, epoch):
        self.current_epoch = epoch
        self.update_subset()

class ProgressiveDartsTrainingDatasetWrapper(TorchTrainingDataset):
    def __init__(self, base_dataset: TorchTrainingDataset, total_epochs=10000):
        # Use composition: wrap a full TorchTrainingDataset instance
        self.base_dataset = base_dataset
        self.total_epochs = total_epochs
        self.current_epoch = 0
        self.update_subset()

    def update_subset(self):

        fraction = min(1.0, self.current_epoch / self.total_epochs)
        # Round fraction to next 10%
        fraction = (int(fraction * 10) + 1) / 10 if fraction > 0 else 0.1
        subset_size = int(len(self.base_dataset) * fraction)
        subset_size = max(subset_size, 1)  # at least one sample
        indices = np.random.choice(len(self.base_dataset), subset_size, replace=False)
        self.subset = Subset(self.base_dataset, indices)
        print(f'Updated subset to {len(self.subset)} samples for epoch {self.current_epoch}/{self.total_epochs} ({fraction*100:.1f}%)')

    def __len__(self):
        return len(self.subset)

    def __getitem__(self, idx):
        return self.subset[idx]

    def set_epoch(self, epoch):
        self.current_epoch = epoch
        self.update_subset()

class ProgressiveDatasetWrapper(TorchTrainingDataset):
    def __init__(self, base_dataset, total_epochs=0):
        self.base_dataset = base_dataset
        self.total_epochs = total_epochs
        self.current_epoch = 0
        self.allowed_indices = np.arange(len(base_dataset))
        self.update_allowed_indices()

    def set_total_epochs(self, total_epochs):
        self.total_epochs = total_epochs
        self.update_allowed_indices()

    def set_current_epoch(self, current_epoch):
        self.current_epoch = current_epoch
    def update_allowed_indices(self):
        fraction = min(1.0, (self.current_epoch / self.total_epochs))
        # Round fraction to nearest 10%
        fraction = ((int(fraction * 10) + 1) / 10) if fraction > 0 else 0.1
        subset_size = int(len(self.base_dataset) * fraction)
        # Sample randomly without replacement new allowed indices
        self.allowed_indices = np.random.choice(
            len(self.base_dataset), subset_size, replace=False)
        print(f'Updated allowed indices to {len(self.allowed_indices)} samples for epoch {self.current_epoch}/{self.total_epochs} ({fraction*100:.1f}%)')


    def set_epoch(self, epoch):
        self.current_epoch = epoch
        self.update_allowed_indices()

    def __len__(self):
        return len(self.allowed_indices)

    def __getitem__(self, idx):
        # Map idx through allowed indices mask
        data_idx = self.allowed_indices[idx]
        return self.base_dataset[data_idx]

class ProgressiveSequentialDatasetWrapper(TorchTrainingDataset):
    def __init__(self, base_dataset, total_epochs):
        self.base_dataset = base_dataset
        self.total_epochs = total_epochs
        self.current_epoch = 0
        self.last_fraction = 0
        self.indices = self._get_indices(allowed_fraction=0.1)

    def set_total_epochs(self, total_epochs):
        self.total_epochs = total_epochs

    def set_current_epoch(self, current_epoch):
        self.current_epoch = current_epoch

    def _get_indices(self, allowed_fraction):
        allowed_size = max(1, int(len(self.base_dataset) * allowed_fraction))
        return list(range(allowed_size))

    def set_epoch(self, epoch):
        self.current_epoch = epoch
        fraction = min(1.0, (epoch / self.total_epochs))
        fraction = (int(fraction * 10) + 1) / 10  # nearest 10%
        if fraction != self.last_fraction:
            self.indices = self._get_indices(fraction)
            self.last_fraction = fraction
            print(f"Updated indices size to {len(self.indices)} for epoch {epoch}/{self.total_epochs}")
        else:
            print(f"No update needed at epoch {epoch}, fraction still {fraction}")

    def __len__(self):
        return len(self.indices)

    def __getitem__(self, idx):
        base_idx = self.indices[idx]
        return self.base_dataset[base_idx]

    def __iter__(self):
        worker_info = get_worker_info()
        total_length = len(self.indices)
        if worker_info is None:
            iter_start = 0
            iter_end = total_length
        else:
            per_worker = int(math.ceil(total_length / worker_info.num_workers))
            worker_id = worker_info.id
            iter_start = worker_id * per_worker
            iter_end = min(iter_start + per_worker, total_length)

        for idx in range(iter_start, iter_end):
            yield self.base_dataset[self.indices[idx]]
