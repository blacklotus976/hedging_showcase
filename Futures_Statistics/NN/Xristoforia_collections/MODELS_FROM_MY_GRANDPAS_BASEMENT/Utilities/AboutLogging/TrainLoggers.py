import os
import pandas as pd

class DFLoggerTrainLoss:
    def __init__(self, name: str):
        self.name = name
        if '.csv' not in self.name:
            self.name += '.csv'
        self.data = pd.DataFrame(columns=["iteration", "batches", "avg_loss", "last_loss", "activation_weights", "batch_train_time"])
        self.comment = ''

    def add_comment(self, comment: str):
        """Add an initial description of what we are doing."""
        self.comment += f'\n{comment}'

    def add_row(self, iteration: int, batches: str, avg_loss: float, last_loss: float, activation_weights: dict, train_time:float):
        """Add a row to the DataFrame."""
        new_row = {
            "iteration": iteration,
            "batches": batches,
            "avg_loss": avg_loss,
            "last_loss": last_loss,
            "activation_weights": activation_weights,
            "batch_train_time": train_time
        }
        self.data = pd.concat([self.data, pd.DataFrame([new_row])], ignore_index=True)

    def save_to_csv(self):
        """Save the DataFrame to a CSV file with the comment at the top."""
        with open(self.name, 'w') as f:
            # Write the comment as a giant comment block
            if self.comment:
                for line in self.comment.splitlines():
                    f.write(f"# {line}\n")
            # Write the DataFrame to the file
            self.data.to_csv(f, index=False)
        print(f'saved to {self.name}')

class TXTLoggerTrainLoss:
    def __init__(self, log_path):
        self.log_path = log_path
        # Create the file if it doesn't exist
        if not os.path.exists(self.log_path):
            with open(self.log_path, 'w') as f:
                f.write('')  # just create the file

    def new_train(self):
        with open(self.log_path, 'a') as f:
            f.write('\n--- New Training Session ---\n')
    def log_extr(self, mssg:str):
        with open(self.log_path, 'a') as f:
            f.write(f'\n--- {mssg} ---\n')

    def just_log(self, mssg:str):
        with open(self.log_path, 'a') as f:
            f.write(f'\n{mssg}\n')
    def new_batch(self, batch_number):
        with open(self.log_path, 'a') as f:
            f.write(f'    Batch {batch_number}\n')

    def log_train_loss(self, epochs_used, avg_loss, last_loss):
        with open(self.log_path, 'a') as f:
            f.write(f'        Epochs: {epochs_used}, Avg Loss: {f'{avg_loss:.6f}' if avg_loss is not None else 'Unavailable (gpu calls)'}, Last Loss: {f'{last_loss:.6f}' if last_loss is not None else 'Unavailable (gpu calls)'}\n')


