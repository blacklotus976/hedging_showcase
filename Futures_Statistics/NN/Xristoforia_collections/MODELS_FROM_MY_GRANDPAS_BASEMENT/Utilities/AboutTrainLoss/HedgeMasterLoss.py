import collections

import torch
from torch.nn.modules.loss import _Loss

from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutTrainLoss.GenericLossesCollection import \
    all_losses_in_function_form


def calculate_loss_multiplier(y_true_val, y_pred_val, reward, over_pred_penalty, extreme_penalty):
    if y_true_val == 0 and y_pred_val == 0:
        return 1.0
    elif y_true_val > y_pred_val:
        if y_true_val < 2 * y_pred_val:
            return reward
        elif y_true_val < 3 * y_pred_val:
            return over_pred_penalty
        else:
            return extreme_penalty
    elif y_true_val < y_pred_val:
        return over_pred_penalty
    else:
        return reward

def calculate_loss_rate(y_true_val, y_pred_val):
    if y_true_val == 0 and y_pred_val == 0:
        return 0.0  # 0% loss
    elif y_true_val > y_pred_val:
        if y_true_val < 2 * y_pred_val:
            return -0.5  # -50% (reward, negative loss equivalent)
        elif y_true_val < 3 * y_pred_val:
            return 0.1   # 30% mild penalty
        else:
            return 1.0   # 100% strong penalty
    elif y_true_val < y_pred_val:
        return 0.3       # 30% mild penalty
    else:
        return -0.5      # -50% reward

class HedgeMaster(_Loss):
    def __init__(self, params=None, num_targets=1, reduction='mean', steps_per_epoch=1, dedicated_epochs=200, switch='auto', debug_statements=False, direct_loss=False, instead_of_mse=''):
        super().__init__(reduction=reduction)
        self.num_targets = num_targets
        self.switch = switch
        if params is not None:
            self.phases = params['phases']
            self.percentage_of_all_epochs_for_each_phase = params['percentage_of_all_epochs_for_each_phase']
            self.params_of_phases = params['params_of_phases']
        self.steps_per_epoch = steps_per_epoch
        self.call_count = 0
        self.current_epoch = 0
        self.dedicated_epochs = dedicated_epochs
        self.previous_state = 'initial'
        self.bce_loss = torch.nn.BCEWithLogitsLoss()
        self.debug_statements = debug_statements
        self.last_calls = 0
        self.direct_loss = direct_loss
        try:
            self.replacement_for_mse = all_losses_in_function_form[instead_of_mse]
            self.original_replacement_string_for_name_property = instead_of_mse
        except:
            self.replacement_for_mse = None
            self.original_replacement_string_for_name_property = None

    @property
    def name(self):
        base_name = self.__class__.__name__
        suffix = f"_{self.original_replacement_string_for_name_property}" if self.original_replacement_string_for_name_property else ""
        direct_suffix = "_direct" if self.direct_loss else ""
        return f"{base_name}{suffix}{direct_suffix}"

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
        if self.switch == 'auto' and self.current_epoch >= self.dedicated_epochs:
            self.reset_call_count()
            epoch_now = self.call_count // self.steps_per_epoch
            if epoch_now != self.current_epoch:
                self.current_epoch = epoch_now
        self.call_count += 1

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



        device = y_pred.device
        dtype = y_pred.dtype
        reward = torch.tensor(reward, dtype=dtype, device=device)
        mild_penalty = torch.tensor(mild_penalty, dtype=dtype, device=device)
        strong_penalty = torch.tensor(strong_penalty, dtype=dtype, device=device)


        if self.num_targets == 1:

            # Vectorized scalar based multipliers
            cond_zero = (y_true == 0) & (y_pred == 0)
            cond_y_gt_pred = y_true > y_pred
            cond_y_lt_pred = y_true < y_pred

            multipliers = torch.ones_like(y_true) * reward
            multipliers = torch.where(cond_zero, torch.ones_like(y_true), multipliers)
            multipliers = torch.where(cond_y_gt_pred & (y_true < 2 * y_pred), reward, multipliers)
            multipliers = torch.where(cond_y_gt_pred & (y_true >= 2 * y_pred) & (y_true < 3 * y_pred), mild_penalty, multipliers)
            multipliers = torch.where(cond_y_gt_pred & (y_true >= 3 * y_pred), strong_penalty, multipliers)

        else:

            # Two target case

            # Extract logits for second target

            y_pred_second_logits = y_pred[:, :, 1]

            # Convert second target -1,1 to 0,1 for BCEWithLogitsLoss

            y_true_second_binary = (y_true[:, :, 1] + 1) / 2

            y_pred_second_signs = torch.where(torch.sigmoid(y_pred_second_logits) >= 0.5, 1, -1)

            # Classification loss for second target
            if self.direct_loss:
                pred_probs = torch.sigmoid(y_pred_second_logits)

                # Target is either 0 or 1 (transformed from -1 or 1)
                targets = y_true_second_binary

                # Binary cross entropy with fixed weights manually:
                # For mismatch: penalty 1.0; else 0 weight loss
                mismatch_mask = (y_true[:, :, 1] * y_pred_second_signs) == -1
                penalty_weights = mismatch_mask.float()

                # Additional 0.25 penalty if first target pred not zero
                penalty_weights += penalty_weights * (y_pred[:, :, 0] != 0).float() * 0.1

                # Clamp to max 1.25
                penalty_weights = penalty_weights.clamp(max=1.25)

                # Binary cross entropy formula:
                eps = 1e-7  # to avoid log(0)
                loss_per_sample = -(
                            targets * torch.log(pred_probs + eps) + (1 - targets) * torch.log(1 - pred_probs + eps))

                # Weighted average loss
                loss_second = (loss_per_sample * penalty_weights).mean()
            else:

                loss_second = self.bce_loss(y_pred_second_logits, y_true_second_binary)

            # Compute predicted signs as -1 or 1 for second target after sigmoid threshold 0.5



            if self.debug_statements:
                if self.current_epoch == self.dedicated_epochs - 1:
                    if self.last_calls == 0:
                        print(f'[Loss]: Printing Statistics for Last Epoch (HedgeMaster Special)')
                    print(f'[Loss]: Forward Call {self.last_calls+1} out of {self.steps_per_epoch}')
                    #debug:
                    # Compute product masks for second target
                    prod = y_true[:, :, 1] * y_pred_second_signs
                    negative_prod_mask = (prod == -1)
                    positive_prod_mask = (prod == 1)
                    # 1) Count negative product cases
                    neg_prod_count = negative_prod_mask.sum().item()
                    # 2) Of negative prod cases, count further penalized by first target prediction not zero
                    first_pred_not_zero_mask = (y_pred[:, :, 0] != 0)
                    neg_and_first_pred_not_zero = negative_prod_mask & first_pred_not_zero_mask
                    neg_penalty_count = neg_and_first_pred_not_zero.sum().item()

                    # 3) Count positive product cases
                    pos_prod_count = positive_prod_mask.sum().item()

                    # 4) Among positive product cases, categorize first target prediction cases
                    # Extract relevant true and pred values
                    y_true_first_pos = y_true[:, :, 0][positive_prod_mask]
                    y_pred_first_pos = y_pred[:, :, 0][positive_prod_mask]

                    # Counter for cases
                    case_counter = collections.Counter()

                    for t_val, p_val in zip(y_true_first_pos, y_pred_first_pos):
                        t = t_val.item()
                        p = p_val.item()
                        if t == 0 and p == 0:
                            case_counter['both_zero_multiplier'] += 1
                        elif t > p:
                            if t < 2 * p:
                                case_counter['under_pred_within_2x_reward_multiplier'] += 1
                            elif t < 3 * p:
                                case_counter['under_pred_mild_penalty_multiplier'] += 1
                            else:
                                case_counter['under_pred_strong_penalty_multiplier'] += 1
                        elif t < p:
                            case_counter['over_prediction_mild_penalty_multiplier'] += 1
                        else:
                            case_counter['equal_reward_multiplier'] += 1

                    print(f"Negative product (-1) cases (hedge mismatch): {neg_prod_count}")
                    print(f"  - Out of which, having non-zero first target pred (extra penalty): {neg_penalty_count}")
                    print(f"Positive product (+1) cases (hedge match): {pos_prod_count}")
                    # Count correct 'no entry' detections separately
                    no_entry_true_mask = (y_true[:, :, 1] == -1)
                    no_entry_pred_mask = (y_pred_second_signs == -1)
                    correct_no_entry_mask = no_entry_true_mask & no_entry_pred_mask
                    correct_no_entry_count = correct_no_entry_mask.sum().item()
                    print(f"Correct no entry (-1 * -1 = +1) detected cases: {correct_no_entry_count}")

                    print(f"First target categorized cases under positive second target product:")
                    for case, count in case_counter.items():
                        print(f"  {case}: {count}")
                    print(f'[Loss] -------------+-------------\n')
                    self.last_calls+=1

                #end of debug

            # Compute strong mask for mismatch (-1 product)

            prod_mismatch_mask = (y_true[:, :, 1] * y_pred_second_signs) == -1

            multipliers = torch.full_like(y_pred, mild_penalty)

            # Apply strong penalty on second target mismatch

            multipliers[:, :, 1] = torch.where(prod_mismatch_mask, strong_penalty, multipliers[:, :, 1])

            # Enforce mild penalty if mismatch happened AND first target prediction not zero

            y_pred_first = y_pred[:, :, 0]

            first_pred_not_zero_mask = (y_pred_first != 0)

            mild_penalty_mask = prod_mismatch_mask & first_pred_not_zero_mask

            multipliers[:, :, 1] = torch.where(mild_penalty_mask, mild_penalty, multipliers[:, :, 1])

            # First target handling (weighted MSE with conditional multipliers)

            y_true_first = y_true[:, :, 0]

            no_strong_mask = ~prod_mismatch_mask

            y_true_first_masked = y_true_first[no_strong_mask]

            y_pred_first_masked = y_pred_first[no_strong_mask]

            scalar_mults_list = [

                calculate_loss_rate(t.item(), p.item()) if self.direct_loss else calculate_loss_multiplier(t.item(), p.item(), reward.item(), mild_penalty.item(),
                                          strong_penalty.item())

                for t, p in zip(y_true_first_masked, y_pred_first_masked)

            ]


            scalar_mults = torch.tensor(scalar_mults_list, dtype=dtype, device=device)

            multipliers[:, :, 0][no_strong_mask] = scalar_mults

            # Penalize opposite directions on first target across all data

            sign_true_first = torch.sign(y_true_first)

            opposite_dir_mask = (sign_true_first != torch.sign(y_pred_first)) & (sign_true_first != 0) & (
                        torch.sign(y_pred_first) != 0)

            multipliers[:, :, 0][opposite_dir_mask] = strong_penalty

            if self.direct_loss:
                # Instead of weighted MSE, take average of scalar losses directly (no error term)
                weighted_error_first = scalar_mults.mean()
            else:
                # Original weighted squared error loss
                if self.replacement_for_mse:
                    weighted_error_first = self.replacement_for_mse(y_pred_first, y_true_first, reduction=self.reduction)* multipliers[:, :, 0]
                else:
                    weighted_error_first = ((y_pred_first - y_true_first) ** 2) * multipliers[:, :, 0]
                weighted_error_first = weighted_error_first.mean()
            # Combine final loss equally weighting regression and binary classification parts

            total_loss = 0.5 * weighted_error_first.mean() + 0.5 * loss_second

        if self.reduction == 'mean':

            return total_loss

        elif self.reduction == 'sum':

            return total_loss * y_pred.size(0)

        else:

            return total_loss

    def sped_up_version(self, y_pred, y_true, reward, mild_penalty, strong_penalty):
        # Cast tensors
        y_pred = y_pred.float()
        y_true = y_true.float()

        device = y_pred.device
        dtype = y_pred.dtype
        reward = torch.tensor(reward, dtype=dtype, device=device)
        mild_penalty = torch.tensor(mild_penalty, dtype=dtype, device=device)
        strong_penalty = torch.tensor(strong_penalty, dtype=dtype, device=device)

        if self.num_targets == 1:
            cond_zero = (y_true == 0) & (y_pred == 0)
            cond_y_gt_pred = y_true > y_pred
            cond_y_lt_pred = y_true < y_pred

            multipliers = torch.ones_like(y_true) * reward
            multipliers = torch.where(cond_zero, torch.ones_like(y_true), multipliers)
            multipliers = torch.where(cond_y_gt_pred & (y_true < 2 * y_pred), reward, multipliers)
            multipliers = torch.where(cond_y_gt_pred & (y_true >= 2 * y_pred) & (y_true < 3 * y_pred), mild_penalty,
                                      multipliers)
            multipliers = torch.where(cond_y_gt_pred & (y_true >= 3 * y_pred), strong_penalty, multipliers)
            multipliers = torch.where(cond_y_lt_pred, mild_penalty, multipliers)
            if self.replacement_for_mse:
                weighted_error = self.replacement_for_mse(y_pred, y_true, reduction=self.reduction) * multipliers
            else:
                weighted_error = ((y_pred - y_true) ** 2) * multipliers
            return weighted_error.mean()

        else:
            y_pred_second_logits = y_pred[:, :, 1]
            y_true_second_binary = (y_true[:, :, 1] + 1) / 2
            y_pred_second_signs = torch.where(torch.sigmoid(y_pred_second_logits) >= 0.5, 1, -1)

            if self.direct_loss:
                pred_probs = torch.sigmoid(y_pred_second_logits)
                targets = y_true_second_binary
                mismatch_mask = (y_true[:, :, 1] * y_pred_second_signs) == -1
                penalty_weights = mismatch_mask.float()
                penalty_weights += penalty_weights * (y_pred[:, :, 0] != 0).float() * 0.1
                penalty_weights = penalty_weights.clamp(max=1.25)
                eps = 1e-7
                loss_per_sample = -(
                            targets * torch.log(pred_probs + eps) + (1 - targets) * torch.log(1 - pred_probs + eps))
                loss_second = (loss_per_sample * penalty_weights).mean()
            else:
                loss_second = self.bce_loss(y_pred_second_logits, y_true_second_binary)

            prod_mismatch_mask = (y_true[:, :, 1] * y_pred_second_signs) == -1
            multipliers = torch.full_like(y_pred, mild_penalty)
            multipliers[:, :, 1] = torch.where(prod_mismatch_mask, strong_penalty, multipliers[:, :, 1])
            first_pred_not_zero_mask = (y_pred[:, :, 0] != 0)
            mild_penalty_mask = prod_mismatch_mask & first_pred_not_zero_mask
            multipliers[:, :, 1] = torch.where(mild_penalty_mask, mild_penalty, multipliers[:, :, 1])

            y_true_first = y_true[:, :, 0]
            y_pred_first = y_pred[:, :, 0]
            no_strong_mask = ~prod_mismatch_mask

            y_true_first_masked = y_true_first[no_strong_mask]
            y_pred_first_masked = y_pred_first[no_strong_mask]

            scalar_mults_list = [
                calculate_loss_rate(t.item(), p.item()) if self.direct_loss else calculate_loss_multiplier(
                    t.item(), p.item(), reward.item(), mild_penalty.item(), strong_penalty.item())
                for t, p in zip(y_true_first_masked, y_pred_first_masked)
            ]
            scalar_mults = torch.tensor(scalar_mults_list, dtype=dtype, device=device)
            multipliers[:, :, 0][no_strong_mask] = scalar_mults

            sign_true_first = torch.sign(y_true_first)
            opposite_dir_mask = (sign_true_first != torch.sign(y_pred_first)) & (sign_true_first != 0) & (
                        torch.sign(y_pred_first) != 0)
            multipliers[:, :, 0][opposite_dir_mask] = strong_penalty

            if self.direct_loss:
                weighted_error_first = scalar_mults.mean()
            else:
                if self.replacement_for_mse:
                    weighted_error_first = self.replacement_for_mse(y_pred_first, y_true_first, reduction=self.reduction) * multipliers[:, :, 0]
                else:
                    weighted_error_first = ((y_pred_first - y_true_first) ** 2) * multipliers[:, :, 0]
                weighted_error_first = weighted_error_first.mean()

            total_loss = 0.5 * weighted_error_first + 0.5 * loss_second
            return total_loss



def HedgeMasterStatisticsFN(y_pred, y_true) -> str:
    out_str = ''
    prod = y_true[:, :, 1] * torch.where(torch.sigmoid(y_pred[:, :, 1]) >= 0.5, 1, -1)
    negative_prod_mask = (prod == -1)
    positive_prod_mask = (prod == 1)
    neg_prod_count = negative_prod_mask.sum().item()
    first_pred_not_zero_mask = (y_pred[:, :, 0] != 0)
    neg_and_first_pred_not_zero = negative_prod_mask & first_pred_not_zero_mask
    neg_penalty_count = neg_and_first_pred_not_zero.sum().item()
    pos_prod_count = positive_prod_mask.sum().item()

    entry_zone_mask = (positive_prod_mask) & (torch.sigmoid(y_pred[:, :, 1]) >= 0.5)
    y_true_first_pos = y_true[:, :, 0][entry_zone_mask]
    y_pred_first_pos = y_pred[:, :, 0][entry_zone_mask]

    case_counter = collections.Counter()

    for t_val, p_val in zip(y_true_first_pos, y_pred_first_pos):
        t = t_val.item()
        p = p_val.item()
        if t == 0 and p == 0:
            case_counter['no hedge'] += 1
        elif t > p:
            if t < 2 * p:
                case_counter['returns to open'] += 1
            elif t < 3 * p:
                case_counter['returns to first'] += 1
            else:
                case_counter['extreme case'] += 1
        elif t < p:
            case_counter['no hedge overpredict'] += 1
        else:
            case_counter['returns to open'] += 1

    out_str += '\t======================== HedgeMaster Case Statistics ========================\n'
    out_str += f"\t\tNegative product (-1) cases (hedge mismatch): {neg_prod_count}\n"
    out_str += f"\t\t  - Out of which, having non-zero first target pred (extra penalty): {neg_penalty_count}\n"
    out_str += f"\t\tPositive product (+1) cases (hedge match): {pos_prod_count}\n"

    no_entry_true_mask = (y_true[:, :, 1] == -1)
    no_entry_pred_mask = torch.where(torch.sigmoid(y_pred[:, :, 1]) >= 0.5, 1, -1) == -1
    correct_no_entry_mask = no_entry_true_mask & no_entry_pred_mask
    correct_no_entry_count = correct_no_entry_mask.sum().item()
    out_str += f"\t\tCorrect no entry (-1 * -1 = +1) detected cases: {correct_no_entry_count}\n"
    out_str += f"\t\tFirst target categorized cases under positive second target product:\n"

    for case, count in case_counter.items():
        out_str += f"\t\t\t  {case}: {count}\n"

    out_str += '\t================================== End ===================================\n'
    return out_str
