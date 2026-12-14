import torch
from torch.nn.modules.loss import _Loss


class RelativeAbsoluteErrorLoss(_Loss):
    def __init__(self, reduction='mean'):
        super().__init__(reduction=reduction)

    def forward(self, y_pred, y_true):
        epsilon = 1e-8
        rel_abs_err = torch.abs(y_pred - y_true) / (torch.abs(y_true) + epsilon)
        if self.reduction == 'mean':
            return rel_abs_err.mean()
        elif self.reduction == 'sum':
            return rel_abs_err.sum()
        else:
            return rel_abs_err

    def sped_up_version(self, y_pred, y_true, **kwargs):
        # Parameters not used here but accepted for consistency
        return self.forward(y_pred, y_true)


class RelativeSquaredErrorLoss(_Loss):
    def __init__(self, reduction='mean'):
        super().__init__(reduction=reduction)

    def forward(self, y_pred, y_true):
        epsilon = 1e-8
        diff = (y_pred - y_true) / (torch.abs(y_true) + epsilon)
        loss = diff ** 2
        if self.reduction == 'mean':
            return loss.mean()
        elif self.reduction == 'sum':
            return loss.sum()
        else:
            return loss

    def sped_up_version(self, y_pred, y_true, **kwargs):
        return self.forward(y_pred, y_true)


class LogCoshRelativeErrorLoss(_Loss):
    def __init__(self, reduction='mean'):
        super().__init__(reduction=reduction)

    def forward(self, y_pred, y_true):
        epsilon = 1e-8
        diff = (y_pred - y_true) / (torch.abs(y_true) + epsilon)
        log_cosh = torch.log(torch.cosh(diff))
        if self.reduction == 'mean':
            return log_cosh.mean()
        elif self.reduction == 'sum':
            return log_cosh.sum()
        else:
            return log_cosh

    def sped_up_version(self, y_pred, y_true, **kwargs):
        return self.forward(y_pred, y_true)


class SymmetricMeanAbsolutePercentageError(_Loss):
    def __init__(self, reduction='mean'):
        super().__init__(reduction=reduction)

    def forward(self, y_pred, y_true):
        epsilon = 1e-8
        numerator = torch.abs(y_pred - y_true)
        denominator = (torch.abs(y_pred) + torch.abs(y_true)) / 2 + epsilon
        smape = numerator / denominator
        if self.reduction == 'mean':
            return smape.mean()
        elif self.reduction == 'sum':
            return smape.sum()
        else:
            return smape

    def sped_up_version(self, y_pred, y_true, **kwargs):
        return self.forward(y_pred, y_true)





def relative_absolute_error_loss(y_pred, y_true, reduction='mean'):
    epsilon = 1e-8
    rel_abs_err = torch.abs(y_pred - y_true) / (torch.abs(y_true) + epsilon)
    if reduction == 'mean':
        return rel_abs_err.mean()
    elif reduction == 'sum':
        return rel_abs_err.sum()
    else:
        return rel_abs_err

def relative_squared_error_loss(y_pred, y_true, reduction='mean'):
    epsilon = 1e-8
    diff = (y_pred - y_true) / (torch.abs(y_true) + epsilon)
    loss = diff**2
    if reduction == 'mean':
        return loss.mean()
    elif reduction == 'sum':
        return loss.sum()
    else:
        return loss

def log_cosh_relative_error_loss(y_pred, y_true, reduction='mean'):
    epsilon = 1e-8
    diff = (y_pred - y_true) / (torch.abs(y_true) + epsilon)
    log_cosh = torch.log(torch.cosh(diff))
    if reduction == 'mean':
        return log_cosh.mean()
    elif reduction == 'sum':
        return log_cosh.sum()
    else:
        return log_cosh

def symmetric_mean_absolute_percentage_error(y_pred, y_true, reduction='mean'):
    epsilon = 1e-8
    numerator = torch.abs(y_pred - y_true)
    denominator = (torch.abs(y_pred) + torch.abs(y_true)) / 2 + epsilon
    smape = numerator / denominator
    if reduction == 'mean':
        return smape.mean()
    elif reduction == 'sum':
        return smape.sum()
    else:
        return smape

def mean_squared_logarithmic_error(y_pred, y_true, reduction='mean'):
    epsilon = 1e-8
    log_pred = torch.log(y_pred + 1 + epsilon)
    log_true = torch.log(y_true + 1 + epsilon)
    loss = (log_pred - log_true) ** 2
    if reduction == 'mean':
        return loss.mean()
    elif reduction == 'sum':
        return loss.sum()
    else:
        return loss

def huber_loss(y_pred, y_true, delta=1.0, reduction='mean'):
    error = y_pred - y_true
    abs_error = torch.abs(error)
    delta_tensor = torch.tensor(delta, dtype=abs_error.dtype, device=abs_error.device)

    quadratic = torch.min(abs_error, delta_tensor)
    linear = abs_error - quadratic
    loss = 0.5 * quadratic ** 2 + delta_tensor * linear

    if reduction == 'mean':
        return loss.mean()
    elif reduction == 'sum':
        return loss.sum()
    else:
        return loss

def log_cosh_loss(y_pred, y_true, reduction='mean'):
    diff = y_pred - y_true
    # log(cosh(x)) stable approx: x^2 / 2 for small x and linear for large x
    loss = torch.log(torch.cosh(diff + 1e-12))  # add epsilon for numerical stability
    if reduction == 'mean':
        return loss.mean()
    elif reduction == 'sum':
        return loss.sum()
    else:
        return loss

def quantile_loss(y_pred, y_true, quantile=0.5, reduction='mean'):
    # quantile in (0,1), 0.5 is median
    error = y_true - y_pred
    loss = torch.max((quantile - 1) * error, quantile * error)
    if reduction == 'mean':
        return loss.mean()
    elif reduction == 'sum':
        return loss.sum()
    else:
        return loss

def custom_smoothed_relative_loss(y_pred, y_true, alpha=1.0, epsilon=1e-8, reduction='mean'):
    """
    Example smooth relative loss that caps relative error impact:
    Similar to relative error but capped with smooth factor alpha.
    """
    abs_true = torch.abs(y_true)
    rel_error = torch.abs(y_pred - y_true) / (abs_true + epsilon)
    smoothed = torch.tanh(alpha * rel_error)  # scales linearly for small errors, caps at 1
    if reduction == 'mean':
        return smoothed.mean()
    elif reduction == 'sum':
        return smoothed.sum()
    else:
        return smoothed


all_losses_in_function_form = {
    'RelativeAbsoluteErrorLoss': relative_absolute_error_loss,
    'RelativeSquaredErrorLoss': relative_squared_error_loss,
    'LogCoshRelativeErrorLoss': log_cosh_relative_error_loss,
    'SymmetricMeanAbsolutePercentageError': symmetric_mean_absolute_percentage_error,

    'MeanSquaredLogarithmicError': mean_squared_logarithmic_error,
    'HuberLoss': huber_loss,
    'LogCoshLoss': log_cosh_loss,
    'QuantileLoss': quantile_loss,
    'CustomSmoothedRelativeLoss': custom_smoothed_relative_loss

}