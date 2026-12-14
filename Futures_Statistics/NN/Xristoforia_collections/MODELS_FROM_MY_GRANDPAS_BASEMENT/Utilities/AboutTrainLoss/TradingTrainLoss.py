import warnings

import torch
from torch.nn.modules.loss import _Loss

#TODO: update to allow user to have more than 3 params in each phase, making it more dynamic
params_example ={
    'phases':3, #['warmup', 'medium', 'harsh']
    'percentage_of_all_epochs_for_each_phase': [0.25, 0.5, 0.25], # 25% for warmup, 50% for medium, 25% for harsh
    'params_of_phases': [
        (1.0, 1, 1), # warmup_params: (reward, mild_penalty, strong_penalty)
        (0.9, 1.1, 1.5), # medium_params: (reward, mild_penalty, strong_penalty)
        (0.75, 1.5, 2.0) # harsh_params: (reward, mild_penalty, strong_penalty)
    ],
}
class TradingDirectionLoss(_Loss):
    #TODO: add logging services for all epochs in dfs to later showcase the larning progress better
    """
    Custom loss penalizing predictions that go in opposite direction to actuals much more,
    and applying reward/mild penalty based on closeness to actual within ±25% range.
    """
    def __init__(self, params, reduction='mean', steps_per_epoch=1, dedicated_epochs=200, switch='auto'):
        """
        params: dict containing 'phases', 'percentage_of_all_epochs_for_each_phase', 'params_of_phases'
        reduction: 'mean' or 'sum'
        steps_per_epoch: number of steps per epoch
        dedicated_epochs: total epochs for training
        switch: 'auto' to automatically switch params based on current epoch, or 'manual' to set manually
        """
        super().__init__(reduction=reduction)
        if switch not in ['auto', 'manual']:
            raise ValueError("switch must be either 'auto' or 'manual'")
        self.switch = switch
        self.phases = params['phases']
        self.percentage_of_all_epochs_for_each_phase = params['percentage_of_all_epochs_for_each_phase']
        self.params_of_phases = params['params_of_phases']

        if len(self.percentage_of_all_epochs_for_each_phase) != self.phases or self.phases != len(self.params_of_phases):
            raise ValueError("Mismatch between number of phases and provided percentages/params")

        self.steps_per_epoch = steps_per_epoch
        self.call_count = 0
        self.current_epoch = 0
        self.dedicated_epochs = dedicated_epochs
        self.previous_state='initial'




    def set_steps_per_epoch(self, value):
        self.steps_per_epoch = value
        print(f"[Loss] Set steps_per_epoch to {self.steps_per_epoch}")

    def reset_call_count(self):
        self.call_count = 0
        self.current_epoch = 0
        print(f"[Loss] Reset call count and current epoch to [{self.call_count}, {self.current_epoch}]")

    def forward(self, y_pred, y_true):

        y_pred = y_pred.float()
        y_true = y_true.float()


        epoch_now = self.call_count // self.steps_per_epoch
        if epoch_now != self.current_epoch:
            self.current_epoch = epoch_now

        if self.switch == 'auto':
            if self.current_epoch >= self.dedicated_epochs:
                self.reset_call_count()
                epoch_now = self.call_count // self.steps_per_epoch
                if epoch_now != self.current_epoch:
                    self.current_epoch = epoch_now




        self.call_count += 1

        # Determine current phase
        warmup_end = int(self.dedicated_epochs * 0.1)
        medium_end = int(self.dedicated_epochs * 0.4)
        if self.current_epoch < warmup_end:
            reward, mild_penalty, strong_penalty = self.params_of_phases[0]
            current_state = 'warmup'
        elif self.current_epoch < medium_end:
            reward, mild_penalty, strong_penalty = self.params_of_phases[1]
            current_state = 'medium'
        else:
            reward, mild_penalty, strong_penalty = self.params_of_phases[2]
            current_state = 'harsh'

        if current_state != self.previous_state:
            print(f"[Loss] Epoch {self.current_epoch}: Switching to {current_state} params: reward={reward}, mild_penalty={mild_penalty}, strong_penalty={strong_penalty}")
            self.previous_state = current_state
        # Move scalars to GPU once
        device = y_pred.device
        dtype = y_pred.dtype
        reward = torch.tensor(reward, dtype=dtype, device=device)
        mild_penalty = torch.tensor(mild_penalty, dtype=dtype, device=device)
        strong_penalty = torch.tensor(strong_penalty, dtype=dtype, device=device)

        # Core loss
        squared_error = (y_pred - y_true) ** 2
        sign_true = torch.sign(y_true)
        sign_pred = torch.sign(y_pred)
        opposite_direction = (sign_true != sign_pred) & (sign_true != 0) & (sign_pred != 0)

        abs_true = torch.abs(y_true)
        abs_pred = torch.abs(y_pred)
        smaller = torch.min(abs_true, abs_pred)
        larger = torch.max(abs_true, abs_pred)

        ratio = torch.where(
            larger > 0,
            smaller / larger,
            torch.ones_like(smaller, device=device)  # ✅ fix
        )
        close_mask = ratio >= 0.75

        multipliers = torch.full_like(squared_error, reward, device=device)  # ✅ fix
        multipliers = torch.where(~close_mask & ~opposite_direction, mild_penalty, multipliers)
        multipliers = torch.where(opposite_direction, strong_penalty, multipliers)

        weighted_error = squared_error * multipliers
        if self.reduction == 'mean':
            return weighted_error.mean()
        elif self.reduction == 'sum':
            return weighted_error.sum()
        else:
            return weighted_error

# def __init__(self, wu_reward=1.0, wu_mild_penalty=1, wu_strong_penalty=1, m_reward=0.9, m_mild_penalty=1.1, m_strong_penalty=1.5, h_reward=0.75, h_mild_penalty=1.5, h_strong_penalty=2.0, reduction='mean', steps_per_epoch=1, dedicated_epochs=200):
  #       """
  #       reward: multiplier for good (close) predictions in same direction
  #       mild_penalty: multiplier for somewhat far predictions in same direction
  #       strong_penalty: multiplier when prediction and actual differ in sign (opposite direction)
  #       """
  #       super().__init__(reduction=reduction)
  #
  #       self.warmup_params = wu_reward, wu_mild_penalty, wu_strong_penalty
  #       self.medium_params = m_reward, m_mild_penalty, m_strong_penalty
  #       self.harsh_params = h_reward, h_mild_penalty, h_strong_penalty
  #       self.steps_per_epoch = steps_per_epoch
  #       self.call_count = 0
  #       self.reset_call_count_flag=False
  #       self.current_epoch = 0
  #       self.warmup_epochs = int(dedicated_epochs * 0.25)  # 10% of epochs for warmup
  #       self.medium_epochs = int(dedicated_epochs * 0.5)  # 20% of epochs for medium params
  #       self.dedicated_epochs = dedicated_epochs  # Total epochs for training


