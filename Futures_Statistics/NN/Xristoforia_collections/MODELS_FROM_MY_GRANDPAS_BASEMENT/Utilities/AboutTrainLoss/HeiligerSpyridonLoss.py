import torch
import torch.nn.functional as F
from torch.nn.modules.loss import _Loss

class HLS(_Loss):
    def __init__(self, reduction='mean', k=5, weights=[0.5, 0.5], mode='raw'):
        super().__init__(reduction=reduction)
        self.k = k  # sharpness for sigmoid penalties
        self.bce_loss = torch.nn.BCEWithLogitsLoss()
        self.weights = weights  # weights for combining losses
        if len(self.weights) != 2 or sum(self.weights) != 1:
            raise ValueError(f"HLS is a Loss strictly designed around 2 targets. Weights list must contain exactly two elements (that add up to 1) for first and second target losses.\nCause of error:\n\tlen:{len(self.weights)}\n\tsum:{sum(self.weights)}")
        self.mode = mode
        if self.mode not in ['raw', 'statistics', 'mix']:
            raise ValueError(f"Mode must be 'raw' or 'statistics' or 'mix'. Given: {self.mode}")
    def forward(self, y_pred, y_true):
        if self.mode == 'raw':
            return self._forward_raw(y_pred, y_true)
        elif self.mode == 'statistics':
            return self._forward_statistics(y_pred, y_true)
        elif self.mode == 'mix':
            return self._forward_mix(y_pred, y_true)


    def _forward_raw(self, y_pred, y_true):

            y_pred = y_pred.float()
            y_true = y_true.float()
            eps = 1e-8

            # Second target BCE loss with weighted mismatches
            y_pred_second_logits = y_pred[:, :, 1]
            y_true_second_binary = (y_true[:, :, 1] + 1) / 2
            # Calculate predicted signs after sigmoid threshold 0.5
            # Calculate predicted signs after sigmoid threshold 0.5
            y_pred_second_signs = torch.where(torch.sigmoid(y_pred_second_logits) >= 0.5, 1, -1)
            # Mismatch mask: 1 where mismatch (multiply -1), else 0
            mismatch_mask = (y_true[:, :, 1] * y_pred_second_signs) == -1
            # Match mask for no-entry zone cases: true second target == -1 AND predicted second target == -1
            no_entry_match_mask = (y_true[:, :, 1] * y_pred_second_signs > 0) & (y_true[:, :, 1] < 0)
            # Base penalty weights: mismatches weighted 1, matches weighted 0 (no penalty)
            penalty_weights = mismatch_mask.float()
            # Add extra 0.1 penalty only if:
            # - sample is in no-entry zone match
            # - AND first target prediction non-zero (or near non-zero; you can tune threshold)
            first_target_nonzero_mask = (y_pred[:, :, 0].abs() > 1e-6)  # threshold to consider near-zero as zero
            extra_penalty_mask = no_entry_match_mask & first_target_nonzero_mask
            penalty_weights += extra_penalty_mask.float() * 0.1
            # Clamp max to avoid exploding loss scale
            penalty_weights = penalty_weights.clamp(max=1.25)
            # Calculate binary cross entropy per sample without reduction for weighting
            loss_per_sample = self.bce_loss(y_pred_second_logits, y_true_second_binary)
            # Weight per-sample loss by penalty weights to emphasize mismatches
            second_loss = loss_per_sample * penalty_weights

            # First target smooth ratio penalty applied only on entry zone samples (second target == 1)
            y_pred_first = y_pred[:, :, 0]
            y_true_first = y_true[:, :, 0]
            entry_zone_mask = (y_true[:, :, 1] == 1) & (torch.sigmoid(y_pred_second_logits) >= 0.5)

            ratio = y_true_first / (y_pred_first + eps)
            # Over-prediction penalty (r < 1), mild penalty up to about 0.25
            over_pred_penalty = 0.3 * torch.sigmoid(self.k * (1 - ratio))

            # Reward zone (1 <= r < 1.5), zero penalty (implicitly)
            reward_zone = torch.sigmoid(self.k * (ratio - 1)) - torch.sigmoid(self.k * (ratio - 1.5))
            reward_penalty = -0.5 * reward_zone

            # Mild penalty zone (1.5 <= r < 3), penalty rises, max 0.5
            mild_zone = torch.sigmoid(self.k * (ratio - 1.5)) - torch.sigmoid(self.k * (ratio - 3))
            mild_penalty = 0.05 * mild_zone

            # Strong penalty zone (r >= 3), penalty max 1
            strong_zone = torch.sigmoid(self.k * (ratio - 3))
            strong_penalty = 1.0 * strong_zone

            # Total penalty sum, only where second target says entry zone
            penalty = (over_pred_penalty + reward_penalty + mild_penalty + strong_penalty) * entry_zone_mask.float()

            # Avoid empty tensor mean error if no entry zone samples present
            if penalty.sum() > 0:
                first_target_loss = penalty.sum() / entry_zone_mask.float().sum()
            else:
                first_target_loss = torch.tensor(0., device=y_pred.device)

            # Combine losses equally weighted (adjust weights if needed)
            combined_loss = self.weights[0] * first_target_loss + self.weights[1] * second_loss

            max_possible_loss = 1.0
            normalized_loss = combined_loss / max_possible_loss

            if torch.isnan(normalized_loss).any() or torch.isinf(normalized_loss).any():
                print("Warning: Loss NaN or Inf detected!")
                normalized_loss = torch.clamp(normalized_loss, max=1e6)

            if self.reduction == 'mean':
                return normalized_loss
            elif self.reduction == 'sum':
                return normalized_loss * y_pred.size(0)
            else:
                return normalized_loss

    def _forward_statistics(self, y_pred, y_true):
        y_pred = y_pred.float()
        y_true = y_true.float()
        eps = 1e-8

        # Second target BCE with weighted mismatch penalties as mean loss
        y_pred_second_logits = y_pred[:, :, 1]
        y_true_second_binary = (y_true[:, :, 1] + 1) / 2
        y_pred_second_signs = torch.where(torch.sigmoid(y_pred_second_logits) >= 0.5, 1, -1)
        mismatch_mask = (y_true[:, :, 1] * y_pred_second_signs) == -1
        no_entry_match_mask = (y_true[:, :, 1] * y_pred_second_signs > 0) & (y_true[:, :, 1] < 0)
        penalty_weights = mismatch_mask.float()
        first_target_nonzero_mask = (y_pred[:, :, 0].abs() > 1e-6)
        extra_penalty_mask = no_entry_match_mask & first_target_nonzero_mask
        penalty_weights += extra_penalty_mask.float() * 0.1
        penalty_weights = penalty_weights.clamp(max=1.25)
        loss_per_sample = self.bce_loss(y_pred_second_logits, y_true_second_binary)
        weighted_bce = loss_per_sample * penalty_weights
        second_loss_mean = weighted_bce.mean()

        # First target penalties by case categories with masks
        y_pred_first = y_pred[:, :, 0]
        y_true_first = y_true[:, :, 0]
        entry_zone_mask = (y_true[:, :, 1] == 1) & (torch.sigmoid(y_pred_second_logits) >= 0.5)
        ratio = y_true_first / (y_pred_first + eps)
        over_pred = 0.7 * torch.sigmoid(self.k * (1 - ratio))
        mild_penalty = 0.05 * (torch.sigmoid(self.k * (ratio - 1.5)) - torch.sigmoid(self.k * (ratio - 3)))
        strong_penalty = 1.0 * torch.sigmoid(self.k * (ratio - 3))
        penalty = (over_pred + mild_penalty + strong_penalty) * entry_zone_mask.float()

        # Assign discrete penalties according to statistics categories
        # Create masks for categories (example with simple thresholds)
        no_hedge_overpredict_mask = (ratio < 1) & entry_zone_mask
        returns_to_open_mask = (ratio >= 1) & (ratio < 1.5) & entry_zone_mask
        extreme_case_mask = ratio >= 3

        # Initialize penalty tensor and assign penalties by category
        penalty_tensor = torch.zeros_like(penalty)
        penalty_tensor += no_hedge_overpredict_mask.float() * 0.3
        penalty_tensor += returns_to_open_mask.float() * 0.05
        penalty_tensor += extreme_case_mask.float() * 1.0

        # For samples not categorized, fallback to smooth penalty computed
        uncategorized_mask = ~(no_hedge_overpredict_mask | returns_to_open_mask | extreme_case_mask) & entry_zone_mask
        penalty_tensor += uncategorized_mask.float() * penalty

        # Mean first target loss
        if entry_zone_mask.sum() > 0:
            first_target_loss = penalty_tensor.sum() / entry_zone_mask.float().sum()
        else:
            first_target_loss = torch.tensor(0., device=y_pred.device)

        # Combine losses with weights and normalize to keep scale moderate
        combined_loss = self.weights[0] * first_target_loss + self.weights[1] * second_loss_mean

        # Optional: normalize by maximum expected penalty (e.g. 1)
        max_possible_loss = 1.0
        normalized_loss = combined_loss / max_possible_loss

        # Check for NaNs/Infs
        if torch.isnan(normalized_loss).any() or torch.isinf(normalized_loss).any():
            print("Warning: Loss NaN or Inf detected!")
            normalized_loss = torch.clamp(normalized_loss, max=1e6)

        if self.reduction == 'mean':
            return normalized_loss
        elif self.reduction == 'sum':
            return normalized_loss * y_pred.size(0)
        else:
            return normalized_loss

    def _forward_mix(self, y_pred, y_true):
        y_pred = y_pred.float()
        y_true = y_true.float()
        eps = 1e-8

        # Second target weighted BCE loss (mean)
        y_pred_second_logits = y_pred[:, :, 1]
        y_true_second_binary = (y_true[:, :, 1] + 1) / 2
        y_pred_second_signs = torch.where(torch.sigmoid(y_pred_second_logits) >= 0.5, 1, -1)
        mismatch_mask = (y_true[:, :, 1] * y_pred_second_signs) == -1
        no_entry_match_mask = (y_true[:, :, 1] * y_pred_second_signs > 0) & (y_true[:, :, 1] < 0)
        penalty_weights = mismatch_mask.float()
        first_target_nonzero_mask = (y_pred[:, :, 0].abs() > 1e-6)
        extra_penalty_mask = no_entry_match_mask & first_target_nonzero_mask
        penalty_weights += extra_penalty_mask.float() * 0.05
        penalty_weights = penalty_weights.clamp(max=1.25)
        loss_per_sample = self.bce_loss(y_pred_second_logits, y_true_second_binary)
        weighted_bce = loss_per_sample * penalty_weights
        second_loss = weighted_bce.mean()
        # print(f'second loss is : {second_loss.item()}')

        # First target penalty computation
        y_pred_first = y_pred[:, :, 0]
        y_true_first = y_true[:, :, 0]
        entry_zone_mask = (y_true[:, :, 1] == 1) & (torch.sigmoid(y_pred_second_logits) >= 0.5)
        ratio = y_true_first / (y_pred_first + eps)

        # Define masks for penalty categories
        no_hedge_overpredict_mask = (ratio < 1) & entry_zone_mask
        returns_to_open_mask = (ratio >= 1) & (ratio < 1.5) & entry_zone_mask
        returns_to_first_mask = (ratio >= 1.5) & (ratio < 3) & entry_zone_mask
        extreme_case_mask = ratio >= 3

        # Counts for debugging
        count_no_hedge_overpredict = no_hedge_overpredict_mask.sum().item()
        count_returns_to_open = returns_to_open_mask.sum().item()
        count_returns_to_first = returns_to_first_mask.sum().item()
        count_extreme_case = extreme_case_mask.sum().item()

        # print(f'Counts - No Hedge Overpredict: {count_no_hedge_overpredict}')
        # print(f'Counts - Returns to Open: {count_returns_to_open}')
        # print(f'Counts - Returns to First: {count_returns_to_first}')
        # print(f'Counts - Extreme Cases: {count_extreme_case}')

        # Assign penalty scores
        penalty_tensor = torch.zeros_like(ratio)
        penalty_tensor += no_hedge_overpredict_mask.float() * 0.3
        penalty_tensor += returns_to_open_mask.float() * 0.0  # Zero penalty
        penalty_tensor += returns_to_first_mask.float() * 0.05  # Small penalty
        penalty_tensor += extreme_case_mask.float() * 1.0

        # For uncategorized samples in entry zone, optional fallback penalty
        uncategorized_mask = ~(
                    no_hedge_overpredict_mask | returns_to_open_mask | returns_to_first_mask | extreme_case_mask) & entry_zone_mask
        penalty_tensor += uncategorized_mask.float() * 0.05


        # Calculate first target loss as sum penalties / number of samples in entry zone
        total_entry_samples = entry_zone_mask.sum().item()
        if total_entry_samples > 0:
            first_target_loss = penalty_tensor.sum() / total_entry_samples
        else:
            first_target_loss = torch.tensor(0., device=y_pred.device)

        # print(f'First target loss: {first_target_loss.item()}')

        # Combine losses with weights
        combined_loss = self.weights[0] * first_target_loss + self.weights[1] * second_loss

        # Normalization (optional)
        normalized_loss = combined_loss

        # Sanity checks
        if torch.isnan(normalized_loss).any() or torch.isinf(normalized_loss).any():
            print("Warning: Loss NaN or Inf detected!")
            normalized_loss = torch.clamp(normalized_loss, max=1e6)

        if self.reduction == 'mean':
            return normalized_loss
        elif self.reduction == 'sum':
            return normalized_loss * y_pred.size(0)
        else:
            return normalized_loss

