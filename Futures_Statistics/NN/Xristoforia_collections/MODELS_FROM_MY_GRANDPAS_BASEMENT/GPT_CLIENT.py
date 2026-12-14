import numpy as np
import pandas as pd
from Futures_Statistics.Wrappers import printc
from sklearn.preprocessing import MinMaxScaler
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset
import tqdm
#TODO:
# 1) TEST AND REMOVE DEPENDENCY FROM FUTURE_STATISTICS Wrappers module
# 2) Add error catching in logical error cases, such as train and fuel mismatch and other stuff, this is supposed to be user friendly
class TransformerModel(nn.Module):
    def __init__(self, input_dim, output_dim, d_model=64, nhead=4, num_layers=2, dropout=0.1):
        super(TransformerModel, self).__init__()
        self.embedding = nn.Linear(input_dim, d_model)
        self.positional_encoding = nn.Parameter(torch.zeros(1, 500, d_model))  # Max seq length
        self.transformer = nn.Transformer(d_model=d_model, nhead=nhead, num_encoder_layers=num_layers, dropout=dropout)
        self.fc = nn.Linear(d_model, output_dim)  # Output dimension is now 5

    def forward(self, src):
        src = self.embedding(src) + self.positional_encoding[:, :src.size(1), :]
        output = self.transformer.encoder(src)
        output = self.fc(output[:, -1, :])  # Take last output
        return output

class CustomGPTModel():
    def __init__(self, X_FEATURES, Y_TARGET, loss_function='MSE', debug_statements=False):
        '''
        Initializes the CustomGPTModel object.
        :param X_FEATURES: The features to use for training and prediction.
        :param Y_TARGET: The target variable to predict.
        :param loss_function: The loss function to use during training. Default is Mean Squared Error (MSE).
        :param debug_statements: Whether to print debug statements during training and prediction.
        Note: For more information on the model used, refer to the TransformerModel class (one class above the one you are currently viewing).
        '''
        self.X_FEATURES = X_FEATURES
        self.Y_TARGET = Y_TARGET
        self.MODEL = None
        self.X_SCALER = None
        self.Y_SCALER = None
        if loss_function == 'MSE':
            self.criterion = nn.MSELoss()
        elif loss_function == 'BCE':
            self.criterion = nn.BCELoss()
        elif loss_function == 'CrossEntropy':
            self.criterion = nn.CrossEntropyLoss()
        elif loss_function == 'L1':
            self.criterion = nn.L1Loss()
        elif loss_function == 'Hinge':
            self.criterion = nn.HingeEmbeddingLoss()
        elif loss_function == 'Huber':
            self.criterion = nn.HuberLoss()
        else:
            warning_str = 'Invalid loss function. Defaulting to Mean Squared Error (MSE). \nAvailable loss functions:\n\t MSE,\n\tBCE,\n\tCrossEntropy,\n\tL1,\n\tHinge,\n\tHuber\nIn case you need to use another one, go change the code...'
            printc(warning_str, 'yellow')
            UserWarning(warning_str)
            self.criterion = nn.MSELoss()
        self.debug_statements = debug_statements
    def train(self, TRAIN_SET, batch_size=64, epochs=15, lr=0.0005):
        '''
        Trains the model on the provided dataset.
        :param TRAIN_SET: The dataset to train on. This can be a pandas DataFrame or a tuple of numpy arrays.
        :param batch_size: The batch size to use during training.
        :param epochs: The number of epochs to train the model.
        :param lr: The learning rate to use during training.
        :return: The trained model, the feature scaler, and the target scaler.
        Note: auto-saves m(model, x_scaler, y_scaler) in the object's memory
        '''
        if self.debug_statements: printc(f'At: GPT_CLIENT/CustomGPTModel/train(): Warning: GPT Model Train started. This wille ventually overwritte the object\'s current model with the new one. Same about the scalers.', 'yellow')
        if isinstance(TRAIN_SET, pd.DataFrame):
            X_DATA = TRAIN_SET[self.X_FEATURES].values
            Y_DATA = TRAIN_SET[self.Y_TARGET].values
        elif isinstance(TRAIN_SET, tuple):
            X_DATA = TRAIN_SET[0]
            Y_DATA = TRAIN_SET[1]
        else:
            error_str = 'At: GPT_CLIENT/CustomGPTModel/train(): TRAIN_SET must be a pandas DataFrame or a tuple. Received : {}. Please review function documentation on how to pass the TRAIN_SET correctly'.format(type(TRAIN_SET))
            printc(error_str, 'red')
            raise ValueError(error_str)

        # Initialize scalers
        x_scaler = MinMaxScaler(feature_range=(0, 1))
        y_scaler = MinMaxScaler(feature_range=(0, 1))
        # Convert to numpy arrays
        X_data = np.array(X_DATA)
        y_data = np.array(Y_DATA)
        # Scale inputs and targets
        X_data = x_scaler.fit_transform(X_data.reshape(-1, X_data.shape[-1])).reshape(X_data.shape)
        y_data = y_scaler.fit_transform(y_data.reshape(-1, y_data.shape[-1])).reshape(y_data.shape)
        # Convert to torch tensors
        X_tensor = torch.tensor(X_data, dtype=torch.float32)
        y_tensor = torch.tensor(y_data, dtype=torch.float32)
        # Create DataLoader
        dataset = TensorDataset(X_tensor, y_tensor)
        dataloader = DataLoader(dataset, batch_size=batch_size, shuffle=True)
        # Define Transformer model
        input_dim = X_tensor.shape[2]
        output_dim = y_tensor.shape[1]
        model = TransformerModel(input_dim=input_dim, output_dim=output_dim)
        optimizer = optim.Adam(model.parameters(), lr=lr)
        # Training loop
        if self.debug_statements: pbar = tqdm.tqdm(range(epochs), desc='Training GPT model')
        for epoch in range(epochs):
            for batch_X, batch_y in dataloader:
                optimizer.zero_grad()
                predictions = model(batch_X)
                loss = self.criterion(predictions, batch_y)
                loss.backward()
                optimizer.step()
            if self.debug_statements: pbar.update(1)
        if self.debug_statements: pbar.close()
        self.MODEL = model
        self.X_SCALER = x_scaler
        self.Y_SCALER = y_scaler
        if self.debug_statements: printc(f'At: GPT_CLIENT/CustomGPTModel/train(): Training complete. Model, features scaler and target scaler saved.', 'green')
        return model, x_scaler, y_scaler
    def predict(self, FUEL_SET, model, window_size: int, feature_scaler=None, target_scaler=None, seen_values=None)->tuple:
        '''
        Predicts the next value in the sequence using the trained model.
        :param FUEL_SET: The dataset to predict on. This can be a pandas DataFrame or a tuple of numpy arrays.
        :param model: The trained model to use for prediction.
        :param window_size: The number of previous values to use for prediction.
        :param feature_scaler: The scaler object used to scale the features during training.
        :param target_scaler: The scaler object used to scale the targets during training.
        :param seen_values: The list of seen values (usually used in the train before).
        :return: The predicted value and the most similar value from the seen_values. If seen_values is None, predicted value and None are returned.
        '''
        if seen_values is not None and isinstance(seen_values, pd.DataFrame):
            seen_values = seen_values['pct_change'].values.tolist()

        if isinstance(FUEL_SET, pd.DataFrame):
            X_DATA = FUEL_SET[self.X_FEATURES].values[-window_size:]
        else:
            X_DATA = FUEL_SET
        # else:
        #     error_str = 'At: GPT_CLIENT/CustomGPTModel/train(): TRAIN_SET must be a pandas DataFrame or a tuple. Received : {}. Please review function documentation on how to pass the TRAIN_SET correctly'.format(
        #         type(TRAIN_SET))
        #     printc(error_str, 'red')
        #     raise ValueError(error_str)
        features_np = np.array(X_DATA)

        # Scale features before passing them to the model
        if feature_scaler is not None:
            if self.debug_statements:
                warn = f'At: GPT_CLIENT/CustomGPTModel/predict(): Warning: Parametric Feature scaler is not None. Not gonna use the one saved from lat train. Be aware that the Features will be scaled with custom scaler.'
                printc(warn, 'yellow')
            features_np = feature_scaler.transform(features_np)
        else:
            features_np = self.X_SCALER.transform(features_np)
        features = torch.tensor(features_np, dtype=torch.float32).unsqueeze(0)

        # Get the model's predictions
        predictions = model(features).detach().numpy().flatten()

        if self.debug_statements:
            printc(f'At: GPT_CLIENT/CustomGPTModel/predict(): Info: \n\tPredicted (scaled): {predictions}', color='blue')

        # Ensure the predictions are a 2D array before inverse transforming
        predictions = predictions.reshape(-1, 1)

        if target_scaler is not None:
            if self.debug_statements:
                warn = f'At: GPT_CLIENT/CustomGPTModel/predict(): Warning: Parametric Target scaler is not None. Not gonna use the one saved from lat train. Be aware that the predictions will be inverse transformed with custom scaler.'
                printc(warn, 'yellow')
            predictions = target_scaler.inverse_transform(predictions).flatten()
        else:
            predictions = self.Y_SCALER.inverse_transform(predictions.reshape(1, -1)).flatten()
        if self.debug_statements:
            print(f'At: GPT_CLIENT/CustomGPTModel/predict(): Info: \n\tPredicted (inverse-transformed): {predictions}')

        if seen_values is not None:
            info = 'At: GPT_CLIENT/CustomGPTModel/predict(): Info: \n\tPredictions are being compared to the seen_values, since a structure with seen train was provided.'
            printc(info, 'blue')
            def find_most_similar(predictions, seen_values):
                similarities = [np.abs(seen_values - pred).min() for pred in predictions]
                most_similar = [similarities[np.argmin(np.abs(seen_values - pred))] for pred in predictions]
                return most_similar

            most_similar = find_most_similar(predictions, seen_values)
            return predictions, most_similar
        return predictions, None

