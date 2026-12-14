import tensorflow as tf
import torch
from torch.nn.modules.loss import _Loss

import math

def stable_sigmoid(x):
    if x >= 0:
        z = math.exp(-x)
        return 1 / (1 + z)
    else:
        z = math.exp(x)
        return z / (1 + z)

# def calculate_loss_multiplier(y_true_val, y_pred_val, reward, over_pred_penalty, extreme_penalty):
#     """
#     Smooth scalar loss multiplier based on relative position of prediction to true value.
#     Uses sigmoid functions for smooth transitions instead of hard thresholds.
#     """
#     # Handle exact zero-zero case
#     if y_true_val == 0 and y_pred_val == 0:
#         return 1.0
#
#     # Prevent division by zero
#     epsilon = 1e-8
#
#     if y_true_val > y_pred_val:
#         # Under-prediction: ratio > 1 (true is greater than pred)
#         ratio = y_true_val / (y_pred_val + epsilon)  # ratio >= 1
#
#         # Sigmoid-based smooth transition for multiplier from reward to extreme_penalty:
#         # centered at ratio=2.5 with slope adjusted to control sharpness.
#         # This means:
#         # - Around ratio ~2   multiplier ~ reward
#         # - Around ratio ~3   multiplier ~ extreme_penalty
#         # ramping smoothly in-between.
#         center = 2.5
#         slope = 10.0  # increase for sharper transition, decrease for smoother
#
#         sigmoid_val = stable_sigmoid(slope * (ratio - center))  # ~0 at ratio=center-0.5, ~1 at center+0.5
#
#         # Linearly interpolate multiplier between reward and extreme_penalty based on sigmoid_val
#         multiplier = reward + sigmoid_val * (extreme_penalty - reward)
#
#         # Add slight base penalty if ratio in moderate under-prediction zone (between 1 and 2)
#         # using another sigmoid to smoothly boost multiplier from reward to over_pred_penalty + reward in this range.
#         lower_center = 1.5
#         lower_slope = 15.0
#
#         lower_sigmoid = stable_sigmoid(lower_slope * (ratio - lower_center))
#
#         # Combine effect: between 1 and 2 ratio, multiplier moves from reward to (over_pred_penalty + reward)
#         # and beyond about 2.5 scales toward extreme_penalty
#         base_mult = reward + lower_sigmoid * over_pred_penalty
#
#         # Final multiplier is the max of base_mult and ramp to extreme penalty
#         multiplier = max(multiplier, base_mult)
#
#         return multiplier
#
#     elif y_true_val < y_pred_val:
#         # Over-prediction penalty is constant (can be softened similarly if desired)
#         return over_pred_penalty
#
#     else:
#         # Exact match (non-zero)
#         return reward


def calculate_loss_multiplier(y_true_val, y_pred_val, reward, over_pred_penalty, extreme_penalty):
    """
    Scalar version: y_true_val and y_pred_val are floats (single values).
    """
    loss_multiplier = 1.0  # default

    if y_true_val == 0 and y_pred_val == 0:
        loss_multiplier = 1.0
    elif y_true_val > y_pred_val:
        if y_true_val < 2 * y_pred_val:
            loss_multiplier = reward
        elif y_true_val < 3 * y_pred_val:
            loss_multiplier = over_pred_penalty
        elif y_true_val >= 3 * y_pred_val:
            loss_multiplier = extreme_penalty
    elif y_true_val < y_pred_val:
        loss_multiplier = over_pred_penalty
    else:
        loss_multiplier = reward

    return loss_multiplier

def calculate_loss_multiplier_batch_tf(y_true, y_pred, reward, over_pred_penalty, extreme_penalty):
    """
    Vectorized wrapper for batches in TF.
    y_true, y_pred shape: (batch_size, ...) (can be scalar or sequences)
    Uses only the first value of each sample to compute multiplier.
    Returns tensor of shape (batch_size,).
    """
    batch_size = tf.shape(y_true)[0]

    # Extract first value per sample
    if len(y_true.shape) > 1:
        y_true_vals = y_true[:, 0]
        y_pred_vals = y_pred[:, 0]
    else:
        y_true_vals = y_true
        y_pred_vals = y_pred

    # Convert to numpy for scalar function application (only if eager)
    # Otherwise use tf.py_function (slower)
    def scalar_wrapper(y_true_np, y_pred_np):
        return calculate_loss_multiplier(float(y_true_np), float(y_pred_np), reward, over_pred_penalty, extreme_penalty)

    # Map scalar_wrapper over batch
    multipliers = tf.vectorized_map(
        lambda x: tf.py_function(func=scalar_wrapper, inp=[x[0], x[1]], Tout=tf.float32),
        (y_true_vals, y_pred_vals)
    )

    return tf.reshape(multipliers, [batch_size])


def custom_loss_tf(y_true, y_pred, reward, over_pred_penalty, extreme_penalty):
    abs_error = tf.abs(y_pred - y_true)
    multipliers = calculate_loss_multiplier_batch_tf(y_true, y_pred, reward, over_pred_penalty, extreme_penalty)

    # Broadcast multipliers to y_true shape if needed
    if len(y_true.shape) > 1:
        multipliers = tf.expand_dims(multipliers, axis=1)
        multipliers = tf.broadcast_to(multipliers, tf.shape(y_true))

    weighted_error = abs_error * multipliers
    return tf.reduce_mean(weighted_error)


def calculate_loss_multiplier_batch_torch(y_true, y_pred, reward, over_pred_penalty, extreme_penalty):
    """
    Vectorized wrapper for batches in PyTorch.
    y_true, y_pred shape: (batch_size, ...) (can be scalar or sequences)
    Uses only the first value of each sample to compute multiplier.
    Returns tensor of shape (batch_size,).
    """
    batch_size = y_true.shape[0]

    # Extract first scalar value per sample
    if y_true.dim() == 1:
        # shape (batch_size,)
        y_true_vals = y_true
        y_pred_vals = y_pred
    elif y_true.dim() == 2:
        # shape (batch_size, N)
        y_true_vals = y_true[:, 0]
        y_pred_vals = y_pred[:, 0]
    elif y_true.dim() >= 3:
        # shape (batch_size, seq_len, N) or more dims
        y_true_vals = y_true[:, 0, 0]
        y_pred_vals = y_pred[:, 0, 0]
    else:
        raise ValueError(f"Unexpected y_true dimension: {y_true.dim()}")

    multipliers = torch.empty(batch_size, dtype=torch.float32, device=y_true.device)

    for i in range(batch_size):
        multipliers[i] = calculate_loss_multiplier(
            float(y_true_vals[i].item()),
            float(y_pred_vals[i].item()),
            reward,
            over_pred_penalty,
            extreme_penalty
        )

    return multipliers


class CustomLossDarts(_Loss):  # Inherit from _Loss for proper reduction handling
    def __init__(self, reward=1, over_pred_penalty=1.3, extreme_penalty=2, reduction='mean'):
        super().__init__(reduction=reduction)
        self.over_pred_penalty = over_pred_penalty
        self.extreme_penalty = extreme_penalty
        self.reward = reward
        self.reduction = reduction

    def forward(self, y_pred, y_true):
        abs_error = torch.abs(y_pred - y_true)

        multipliers = calculate_loss_multiplier_batch_torch(y_true, y_pred, self.reward, self.over_pred_penalty, self.extreme_penalty)


        if y_true.dim() == 1:
            # scalar per sample, no unsqueeze needed
            pass
        elif y_true.dim() == 2:
            multipliers = multipliers.unsqueeze(1).expand_as(y_true)
        elif y_true.dim() == 3:
            multipliers = multipliers.unsqueeze(1).unsqueeze(2).expand_as(y_true)
        else:
            raise ValueError(f"Unexpected y_true dim: {y_true.dim()}")

        weighted_error = abs_error * multipliers

        # with torch.no_grad():
        #     # Compute per-sample loss by averaging over all other dims
        #     if y_true.dim() == 1:
        #         per_sample_loss = weighted_error
        #     else:
        #         per_sample_loss = weighted_error.view(weighted_error.size(0), -1).mean(dim=1)
        #
        #     # Also get mean multiplier per sample (averaged over dims)
        #     if multipliers.dim() == 1:
        #         per_sample_multiplier = multipliers
        #     else:
        #         per_sample_multiplier = multipliers.view(multipliers.size(0), -1).mean(dim=1)
        #
        #     print(f"\tBatch size: {y_true.size(0)}")
        #     print(f"\tPer-sample weighted losses: {per_sample_loss.cpu().numpy()}")
        #     print(f"\tPer-sample loss multipliers: {per_sample_multiplier.cpu().numpy()}")
        #     print(f"\tMean weighted loss in batch: {per_sample_loss.mean().item()}")
        #
        #     topk = min(3, per_sample_loss.size(0))
        #     top_loss_vals, top_loss_idxs = torch.topk(per_sample_loss, topk)
        #     top_mult_vals, top_mult_idxs = torch.topk(per_sample_multiplier, topk)
        #
        #     print(f"\tTop {topk} losses: {top_loss_vals.cpu().numpy()} at indices {top_loss_idxs.cpu().numpy()}")
        #     print(f"\tTop {topk} multipliers: {top_mult_vals.cpu().numpy()} at indices {top_mult_idxs.cpu().numpy()}")

        # Correct reduction logic
        if self.reduction == "mean":
            return weighted_error.mean()
        elif self.reduction == "sum":
            return weighted_error.sum()
        else:  # 'none'
            return weighted_error


        # # Use _Loss's internal reduction method
        # return self._reduce(weighted_error)

class CustomFocalLossDarts(_Loss):
    def __init__(
        self,
        reward=1,
        over_pred_penalty=1.25,
        extreme_penalty=1.75,
        focal_gamma=1.5,             # Focal exponent; 1=no focal, >1 is focal
        reduction='mean'
    ):
        super().__init__(reduction=reduction)
        self.reward = reward
        self.over_pred_penalty = over_pred_penalty
        self.extreme_penalty = extreme_penalty
        self.focal_gamma = focal_gamma
        self.reduction = reduction

    def forward(self, y_pred, y_true):
        abs_error = torch.abs(y_pred - y_true)

        # Calculate per-sample penalty multipliers (write or import your logic!)
        multipliers = calculate_loss_multiplier_batch_torch(
            y_true, y_pred, self.reward, self.over_pred_penalty, self.extreme_penalty
        )

        # Expand multipliers to match target shape
        # (your code here should handle 1D, 2D, 3D y_true already)

        if y_true.dim() == 1:
            pass
        elif y_true.dim() == 2:
            multipliers = multipliers.unsqueeze(1).expand_as(y_true)
        elif y_true.dim() == 3:
            multipliers = multipliers.unsqueeze(1).unsqueeze(2).expand_as(y_true)
        else:
            raise ValueError(f"Unexpected y_true dim: {y_true.dim()}")

        # Focal weight: error ** gamma (gamma > 1 focuses on hard samples)
        focal_weight = abs_error.pow(self.focal_gamma)
        weighted_error = focal_weight * multipliers

        # Normal reduction
        if self.reduction == "mean":
            return weighted_error.mean()
        elif self.reduction == "sum":
            return weighted_error.sum()
        else:
            return weighted_error

