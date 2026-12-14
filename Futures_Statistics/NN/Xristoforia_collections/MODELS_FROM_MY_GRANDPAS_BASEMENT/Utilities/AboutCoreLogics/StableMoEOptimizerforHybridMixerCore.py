import torch
import torch.nn.functional as F
from torch.optim import Optimizer


class StableMoEScaleOptimizer(Optimizer):
    def __init__(self, base_optimizer, expert_getter, cfg, total_epochs):
        params = []
        for group in base_optimizer.param_groups:
            params.extend(group['params'])
        super().__init__(params, defaults={})
        self.optimizer = base_optimizer
        self.expert_getter = expert_getter
        self.cfg = cfg
        self.total_epochs = total_epochs
        self.current_epoch = 0
        self.warmup_epochs = int(self.cfg.warmup_pct * total_epochs)
        self._base_lrs = []
        for pg in self.optimizer.param_groups:
            self._base_lrs.append(pg.get('lr', None))

    def step(self, closure=None):
        self.optimizer.step(closure)

    def zero_grad(self, set_to_none=False):
        self.optimizer.zero_grad(set_to_none)

    def set_epoch(self, epoch):
        self.current_epoch = epoch
        lr_active = epoch >= self.warmup_epochs
        for pg, base_lr in zip(self.optimizer.param_groups, self._base_lrs):
            if base_lr is not None:
                pg['lr'] = (base_lr * self.cfg.scale_lr_factor) if lr_active else 0.0

    def update_expert_params(self, old_expert, new_expert):
        old_to_new = {}
        for (_, old_param), (_, new_param) in zip(
                old_expert.named_parameters(), new_expert.named_parameters()
        ):
            old_to_new[old_param] = new_param
            if old_param in self.optimizer.state:
                del self.optimizer.state[old_param]
        for group in self.optimizer.param_groups:
            new_params = []
            for param in group['params']:
                new_params.append(old_to_new.get(param, param))
            group['params'] = new_params

    def clear_param_state(self, params):
        for p in params:
            if p in self.optimizer.state:
                del self.optimizer.state[p]

    def clip_scale_grads(self):
        # No longer needed, but keep if you want to clip logit gradients later
        pass

# class StableMoEScaleOptimizer(Optimizer):
#     """
#     Wraps an existing optimizer to stabilise per‑core capacity learning.
#     Inherits from torch.optim.Optimizer to be compatible with Lightning.
#     """
#
#     def __init__(self, base_optimizer, core_logits, ff_logits, gate_param, expert_getter, cfg, total_epochs):
#         params = []
#         for group in base_optimizer.param_groups:
#             params.extend(group['params'])
#         super().__init__(params, defaults={})
#         self.optimizer = base_optimizer
#         self.core_logits = core_logits
#         self.ff_logits = ff_logits
#         self.gate_param = gate_param
#         self.expert_getter = expert_getter
#         self.cfg = cfg
#         self.total_epochs = total_epochs
#         self.current_epoch = 0
#         self._budget_target = None
#         self.warmup_epochs = int(self.cfg.warmup_pct * total_epochs)
#
#         # Store base LR for the group containing core_logits (identity check)
#         self._base_lrs = []
#         for pg in self.optimizer.param_groups:
#             found = any(p is self.core_logits for p in pg.get('params', []))
#             self._base_lrs.append(pg['lr'] if found else None)
#
#
#     def step(self, closure=None):
#         self.optimizer.step(closure)
#
#     def zero_grad(self, set_to_none=False):
#         self.optimizer.zero_grad(set_to_none)
#
#     def set_epoch(self, epoch):
#         self.current_epoch = epoch
#         lr_active = epoch >= self.warmup_epochs
#         for pg, base_lr in zip(self.optimizer.param_groups, self._base_lrs):
#             if base_lr is not None:
#                 pg['lr'] = (base_lr * self.cfg.scale_lr_factor) if lr_active else 0.0
#
#     def compute_aux_loss(self, expert_outputs):
#         loss = 0.0
#         gate_probs = F.softmax(self.gate_param, dim=0)
#         entropy = -(gate_probs * torch.log(gate_probs + 1e-9)).sum()
#         # loss -= self.cfg.entropy_lambda * entropy
#
#         # Diversity loss using cached outputs (already correctly sized)
#         # Diversity loss using cached outputs
#         if len(expert_outputs) > 1 and self.cfg.diversity_lambda > 0:
#             # Check if all outputs have the same hidden dimension
#             hidden_dims = [out.size(-1) for out in expert_outputs]
#             if len(set(hidden_dims)) == 1:
#                 sim = 0.0
#                 for i in range(len(expert_outputs)):
#                     for j in range(i + 1, len(expert_outputs)):
#                         sim += F.cosine_similarity(
#                             expert_outputs[i].reshape(expert_outputs[i].size(0), -1),
#                             expert_outputs[j].reshape(expert_outputs[j].size(0), -1),
#                             dim=1
#                         ).mean()
#                 loss += self.cfg.diversity_lambda * sim
#             # else: skip diversity loss when sizes differ
#
#         # Budget penalty (unchanged)
#         if self._budget_target is not None:
#             budget = self._budget_target
#             probs = F.softmax(self.core_logits, dim=0)
#             raw = probs * budget
#             nearest_mult = torch.round(raw / 4) * 4
#             l2_penalty = F.mse_loss(raw, nearest_mult) * 0.01
#             loss += l2_penalty
#             total_active = raw.sum()
#             loss += self.cfg.budget_lambda * (total_active - budget).pow(2)
#
#         return loss
#
#     def update_expert_params(self, old_expert, new_expert):
#         """
#         Replace all parameters belonging to old_expert with those from new_expert
#         in the base optimizer's param_groups, and remove stale momentum state.
#         """
#         # 1. Build mapping from old param tensor to new param tensor
#         old_to_new = {}
#         for (_, old_param), (_, new_param) in zip(
#                 old_expert.named_parameters(), new_expert.named_parameters()
#         ):
#             old_to_new[old_param] = new_param
#             # discard old momentum state (key is the old param tensor)
#             if old_param in self.optimizer.state:
#                 del self.optimizer.state[old_param]
#
#         # 2. Replace in every param group
#         for group in self.optimizer.param_groups:
#             new_params = []
#             for param in group['params']:
#                 new_params.append(old_to_new.get(param, param))
#             group['params'] = new_params
#
#     def clear_param_state(self, params):
#         """Remove Adam/optimizer state for the given parameters."""
#         for p in params:
#             if p in self.optimizer.state:
#                 del self.optimizer.state[p]
#
#
#     def clip_scale_grads(self):
#         if self.cfg.grad_clip > 0:
#             torch.nn.utils.clip_grad_norm_(self.core_logits, self.cfg.grad_clip)
#             torch.nn.utils.clip_grad_norm_(self.ff_logits, self.cfg.grad_clip)
#
#     def set_budget_target(self, target):
#         self._budget_target = float(target)
#
#     def get_current_desired_sizes(self):
#         if self._budget_target is None:
#             raise RuntimeError("Budget target not set. Call set_budget_target() first.")
#         budget = self._budget_target
#         sizes = []
#         for logit in self.scale_params:
#             frac = torch.sigmoid(logit).detach().item()
#             raw = frac * budget
#             sz = max(4, min(budget, int(round(raw / 4) * 4)))
#             sizes.append(sz)
#         return sizes