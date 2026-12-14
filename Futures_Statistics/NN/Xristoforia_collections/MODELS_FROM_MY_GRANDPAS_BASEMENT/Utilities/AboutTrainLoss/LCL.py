import collections
import torch
from torch import nn
from torch.nn.modules.loss import _Loss

from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutTrainLoss import \
    HedgeMasterLoss, HeiligerSpyridonLoss, HybridCEREG
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutTrainLoss.GenericLossesCollection import *
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutTrainLoss.TradingTrainLoss import \
    TradingDirectionLoss

all_known_losses = {
    'MSE': torch.nn.MSELoss,
    'L1': torch.nn.L1Loss,
    'SmoothL1': torch.nn.SmoothL1Loss,
    'Huber': torch.nn.HuberLoss,
    'CrossEntropy': torch.nn.CrossEntropyLoss,
    'BCEWithLogits': torch.nn.BCEWithLogitsLoss,
    'NLL': torch.nn.NLLLoss,
    'PoissonNLL': torch.nn.PoissonNLLLoss,
    'KLDiv': torch.nn.KLDivLoss,
    'CTCLoss': torch.nn.CTCLoss,
    'HingeEmbedding': torch.nn.HingeEmbeddingLoss,
    'MultiLabelMargin': torch.nn.MultiLabelMarginLoss,
    'MultiLabelSoftMargin': torch.nn.MultiLabelSoftMarginLoss,
    'MultiMargin': torch.nn.MultiMarginLoss,
    'CosineEmbedding': torch.nn.CosineEmbeddingLoss,
    'TripletMargin': torch.nn.TripletMarginLoss,
    'TripletMarginWithDistanceLoss': torch.nn.TripletMarginWithDistanceLoss,
    'GaussianNLL': torch.nn.GaussianNLLLoss,
    'SoftMargin': torch.nn.SoftMarginLoss,
    'MarginRanking': torch.nn.MarginRankingLoss,
    'BCELoss': torch.nn.BCELoss,
    'RelativeAbsoluteErrorLoss': RelativeAbsoluteErrorLoss,
    'RelativeSquaredErrorLoss': RelativeSquaredErrorLoss,
    'LogCoshRelativeErrorLoss': LogCoshRelativeErrorLoss,
    'SymmetricMeanAbsolutePercentageError': SymmetricMeanAbsolutePercentageError,
    'HedgeMasterLoss': HedgeMasterLoss.HedgeMaster,
    'HeiligerSpyridon': HeiligerSpyridonLoss.HLS,
    'TradingDirectionLoss': TradingDirectionLoss,
    'HybridCEREGLoss': HybridCEREG.HybridLoss,
    # 'TradeMasterLoss': TradingDirectionLoss,  # Alias




}
def get_loss_from_string(name):
    if name in all_known_losses:
        return all_known_losses[name]
    else:
        raise ValueError(f"Unknown loss function: {name}")



class LinearCombinationofLosses(_Loss):
    def __init__(self, list_of_losses:list, params, reduction='mean', steps_per_epoch=1, dedicated_epochs=200, switch='auto', debug_statements=False, params_for_each_loss=[], extra_callables_per_loss_for_debugging_purposes={}, extra_debugger_functions=[], debug_every=0.1):
        super().__init__(reduction=reduction)
        self.list_of_losses = []
        self.loss_names = []
        self.original_names_of_losses = list_of_losses
        if all(isinstance(loss, str) for loss in list_of_losses):
            for idx, x in enumerate(list_of_losses):
                loss_class = get_loss_from_string(x)
                if len(params_for_each_loss) > idx:
                    params_for_this_loss = params_for_each_loss[idx]
                else:
                    params_for_this_loss = {}
                if params_for_this_loss != {}:
                    self.list_of_losses.append(loss_class(**params_for_this_loss))
                else:
                    self.list_of_losses.append(loss_class())
                self.loss_names.append(x)
        else:
            self.list_of_losses = list_of_losses
        self.weights = nn.Parameter(torch.zeros(len(self.list_of_losses)))
        self.switch = switch
        self.phases = params['phases']
        self.percentage_of_all_epochs_for_each_phase = params['percentage_of_all_epochs_for_each_phase']
        self.params_of_phases = params['params_of_phases']
        self.steps_per_epoch = steps_per_epoch
        self.call_count = 0
        self.current_epoch = 0
        self.dedicated_epochs = dedicated_epochs
        self.previous_state = 'initial'
        # self.bce_loss = torch.nn.BCEWithLogitsLoss()
        self.debug_statements = debug_statements
        if self.debug_statements:
            self.last_calls = 0
            self.extra_callables_per_loss_for_debugging_purposes = extra_callables_per_loss_for_debugging_purposes
            self.extra_debugging_functions = extra_debugger_functions
            self.debug_every = debug_every


    def set_new_total_epochs(self, value):
        self.dedicated_epochs = value
        print(f"[LCL] Set dedicated_epochs to {self.dedicated_epochs}")


    def set_steps_per_epoch(self, value):
        self.steps_per_epoch = value
        print(f"[LCL] Set steps_per_epoch to {self.steps_per_epoch}")

    def reset_call_count(self):
        self.call_count = 0
        self.current_epoch = 0
        print(f"[LCL] Reset call count and current epoch to [{self.call_count}, {self.current_epoch}]")

    def print_loss_weights(self):
        weights = torch.softmax(self.weights.detach(), dim=0)
        names = [getattr(loss, "name", loss.__class__.__name__) for loss in self.list_of_losses]
        weight_dict = {name: weight.item() for name, weight in zip(names, weights)}
        print("[LCL]: Current loss weights:")
        for name, weight in weight_dict.items():
            print(f"  {name}: {weight:.4f}")
        return weight_dict

    def forward(self, y_pred, y_true):
        is_list_pred = isinstance(y_pred, (list, tuple))
        if not is_list_pred:
            # Standard models: convert tensor to float
            y_pred = y_pred.float()

            # y_true is ALWAYS tensor
        y_true = y_true.float()
        # y_pred = y_pred.float()
        # y_true = y_true.float()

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

        if isinstance(y_pred, (list, tuple)):
            # find first tensor inside the list
            for p in y_pred:
                if isinstance(p, torch.Tensor):
                    device = p.device
                    dtype = p.dtype
                    break
            else:
                raise ValueError("y_pred list contains no tensors, cannot infer device/dtype.")
        else:
            device = y_pred.device
            dtype = y_pred.dtype

        reward = torch.tensor(reward, dtype=dtype, device=device)
        mild_penalty = torch.tensor(mild_penalty, dtype=dtype, device=device)
        strong_penalty = torch.tensor(strong_penalty, dtype=dtype, device=device)

        weights = torch.softmax(self.weights, dim=0)

        loss_values = []
        for loss in self.list_of_losses:
            # Use custom forward if exists and accepts additional phase params
            try:
                _loss = loss.sped_up_version(y_pred, y_true, reward, mild_penalty, strong_penalty)
                # print(f'Loss of type {getattr(loss, "name", loss.__class__.__name__)} is : {_loss}.')
            except Exception as e:
                # print(f'[LCL] sped up forward failed due to: {e}')
                if isinstance(loss, HybridCEREG.HybridLoss):
                    if not isinstance(y_pred, (list, tuple)):
                        raise ValueError(
                            "HybridLoss expects y_pred as LIST[per_target_tensor], "
                            f"but got tensor with shape={y_pred.shape}"
                        )
                    _loss = loss(y_pred, y_true)

                else:
                    # normal loss
                    _loss = loss(y_pred, y_true)
            loss_values.append(_loss)
        loss_values = torch.stack(loss_values)
        total_loss = (weights * loss_values).sum()

        if self.debug_statements:
            if self.current_epoch == self.dedicated_epochs - 1 or self.current_epoch%(int(self.debug_every*self.dedicated_epochs))==0:
                if self.last_calls == 0:
                    print(f'[LCL]: Printing Statistics for Last Epoch ')
                print(f'[LCL]: Weights of Losses so far:\n{self.print_loss_weights()}')
                for call in self.extra_debugging_functions:
                    print(f'[LCL]: Forward Call {self.last_calls + 1} out of {self.steps_per_epoch}')
                    try:
                        print(f'[LCL] About to call extra debugging function: {call}')
                        string = call(y_pred, y_true)
                        print(string)
                    except Exception as e:
                        print(f'[LCL] Error on debugging function: {call}\n\t{e}')
                for name in self.original_names_of_losses:
                    extra_callable = self.extra_callables_per_loss_for_debugging_purposes.get(name, None)
                    if extra_callable:
                        try:
                            print(f'[LCL] About to call extra callable for {name}')
                            extra_callable(y_pred, y_true)
                        except Exception as e:
                            print(f'[LCL] Error on callable function: {name}::{getattr(extra_callable, "name", extra_callable.__class__.__name__)}\n\t{e}')
                self.last_calls += 1
                if self.last_calls >= self.steps_per_epoch:
                    self.last_calls = 0
                    print(f'[LCL]: Finished printing statistics for epoch {self.current_epoch}.\n')



        if self.reduction == 'mean':
            return total_loss
        elif self.reduction == 'sum':
            return total_loss * y_pred.size(0)
        else:
            return total_loss
