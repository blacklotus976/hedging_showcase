import torch
import torch.nn as nn
import torch.nn.functional as F


class HybridLoss(nn.Module):

    def __init__(
        self,
        ce_mask=None,
        unique_value_lists=None,
        regression_loss=None,
        reduction='mean',
        focal_gamma=2.0,
        entropy_alpha=0.001,
        debug_statements=False
    ):
        super().__init__()


        self.debug_statements=debug_statements
        self.ce_mask = ce_mask
        self.unique_value_lists = unique_value_lists
        self.reduction = reduction

        # Loss modules
        self.reg_loss = regression_loss if regression_loss is not None else nn.MSELoss(reduction='none')
        print(f'using reg loss: {self.reg_loss}')
        self.ce_loss = nn.CrossEntropyLoss(reduction='none')

        # Focal loss parameters
        self.focal_gamma = focal_gamma

        # Entropy regularizer
        self.entropy_alpha = entropy_alpha

        # Optional
        self.class_weights = None
        self.frequency_lists = None

        # Build mapping value → class index
        self._build_value_maps()

    # ----------------------------------------------------------------------
    def _build_value_maps(self):


        """Build mapping for CE targets: raw value → class index."""
        if self.ce_mask is None or self.unique_value_lists is None:
            self.value_to_idx = None
            return

        self.value_to_idx = []
        ce_i = 0
        for is_ce in self.ce_mask:
            if is_ce:
                vals = self.unique_value_lists[ce_i]
                mapping = {float(v): i for i, v in enumerate(vals)}
                self.value_to_idx.append(mapping)
                ce_i += 1
            else:
                self.value_to_idx.append(None)

    # ----------------------------------------------------------------------
    def set_ce_mask_and_values(self, ce_mask, unique_value_lists, frequency_lists=None):
        """
        Update CE mask, unique values, AND OPTIONAL frequency lists.
        If frequencies are supplied → build class weights.
        """
        if frequency_lists is not None:
            if self.debug_statements:print(f'received frequency lists')
        self.ce_mask = ce_mask
        self.unique_value_lists = unique_value_lists
        self.frequency_lists = frequency_lists

        # Build mapping
        self._build_value_maps()

        # Optional: Build class weights
        if frequency_lists is not None:
            self.class_weights = []
            for freq_list in frequency_lists:
                f = torch.tensor(freq_list, dtype=torch.float32)
                f = torch.clamp(f, min=1.0)                       # avoid div/0
                w = 1.0 / f                                       # inverse frequency
                w = w / w.sum()                                   # normalize
                self.class_weights.append(w)
        else:
            self.class_weights = None
        if self.debug_statements:
            print(f"[HybridLoss] Updated CE mask, values, and frequencies.")
            print(f"  ce_mask            = {self.ce_mask}")
            print(f"  unique_value_lists = {self.unique_value_lists}")
            if frequency_lists is not None:
                print(f"  frequency_lists   = {self.frequency_lists}")
                print(f"  class_weights     = {[w.tolist() for w in self.class_weights]}")



    # ----------------------------------------------------------------------
    def _split_flat_prediction(self, pred):
        """Split network output into per-target tensors."""
        B, T, F = pred.shape
        pred_list = []

        pos = 0
        ce_i = 0

        for is_ce in self.ce_mask:
            if is_ce:
                n_classes = len(self.unique_value_lists[ce_i])
                pred_list.append(pred[:, :, pos:pos+n_classes])
                pos += n_classes
                ce_i += 1
            else:
                pred_list.append(pred[:, :, pos:pos+1])
                pos += 1

        return pred_list

    # ----------------------------------------------------------------------
    def forward(self, pred, true):

        # Convert flat tensor → list-of-target predictions
        if isinstance(pred, list):
            pred_list = pred
        else:
            pred_list = self._split_flat_prediction(pred)

        return self._compute_per_target_losses(pred_list, true)

    # ----------------------------------------------------------------------
    def _compute_per_target_losses(self, pred_list, true):
        """Compute CE + focal + entropy + regression."""
        B, T, N = true.shape

        ce_losses = []
        reg_preds = []
        reg_trues = []

        ce_i = 0

        for t in range(N):

            pred_t = pred_list[t]  # tensor for a single target
            true_t = true[..., t]  # (B,T)
            if self.debug_statements:print(f"[TRUE DEBUG] Raw true values sample (target {t}): {float(true_t[0].item())}")

            if self.ce_mask[t]:
                # -----------------------------------------------------
                # Convert raw values → class indices
                # -----------------------------------------------------
                mapping = self.value_to_idx[t]
                idx_true = torch.zeros_like(true_t, dtype=torch.long)

                for v, idx in mapping.items():
                    idx_true[true_t == v] = idx

                # reshape logits
                logits = pred_t.reshape(B * T, -1)
                # ============================================================
                # CE TARGET FULL DEBUG
                # ============================================================
                with torch.no_grad():
                    logits_cpu = logits.float().detach().cpu()
                    probs = torch.softmax(logits_cpu, dim=-1)

                    # Take first element for readability
                    lg = logits_cpu[0].numpy().tolist()
                    pr = probs[0].numpy().tolist()

                    pred_idx = int(torch.argmax(probs[0]).item())

                    # map index → actual class value
                    pred_value = None
                    for v, idx in mapping.items():
                        if idx == pred_idx:
                            pred_value = v
                            break

                    # get true value from idx_true
                    true_idx0 = int(idx_true.reshape(B * T)[0].item())
                    true_value = None
                    for v, idx in mapping.items():
                        if idx == true_idx0:
                            true_value = v
                            break
                    if self.debug_statements:
                        print("\n------ CE TARGET DEBUG ------")
                        print(f"\tTarget {t}")
                        print(f"\t\tTRUE value     = {true_value} (idx={true_idx0})")
                        print(f"\t\tLOGITS[0]      = {lg}")
                        print(f"\t\tPROBS[0]       = {pr}")
                        print(f"\t\tPRED idx       = {pred_idx}")
                        print(f"\t\tPRED value     = {pred_value}")
                        print("-------------------------------------------------\n")
                # ============================================================

                # -----------------------------------------------------
                # DEBUG SAFETY CAST
                # -----------------------------------------------------
                logits_debug = logits.float().detach().cpu()  # FIX
                if self.debug_statements:print(f"\t[LOGITS DEBUG] logits[0]: {logits_debug[0].numpy().tolist()}")

                target_idx = idx_true.reshape(B * T)

                # -----------------------------------------------------
                # Regular CE loss
                # -----------------------------------------------------
                if self.class_weights is not None:
                    if self.debug_statements:print(f'with weights')
                    w = self.class_weights[ce_i].to(logits.device)
                    if self.debug_statements:print(f"[WEIGHTS DEBUG] Target {t} weights: {w.tolist()}")

                    ce_loss = F.cross_entropy(
                        logits,
                        target_idx,
                        weight=w,
                        reduction='none'
                    )
                else:
                    ce_loss = self.ce_loss(logits, target_idx)

                    # ===== DEBUG: SHOW SOFTMAX PROBS =====
                    with torch.no_grad():
                        probs = torch.softmax(logits.float(), dim=-1)  # cast FIX
                        pred_idx = torch.argmax(probs, dim=-1)[0].item()

                        # reverse lookup index -> true value
                        pred_value = None
                        for v, idx in mapping.items():
                            if idx == pred_idx:
                                pred_value = v

                        true_idx = target_idx[0].item()
                        true_value = None
                        for v, idx in mapping.items():
                            if idx == true_idx:
                                true_value = v

                        if self.debug_statements:print(f"\t[CE DEBUG] Target {t}: probs={probs[0].cpu().numpy().tolist()} → true={true_value}")

                # -----------------------------------------------------
                # FOCAL LOSS
                # -----------------------------------------------------
                probs = F.softmax(logits.float(), dim=-1)  # FIX
                pt = probs[torch.arange(len(logits)), target_idx]
                focal_factor = (1 - pt) ** self.focal_gamma
                if self.debug_statements:print(f'ce loss is {ce_loss.mean().item()}, focal factor mean is {focal_factor.mean().item()}')

                ce_loss = ce_loss * focal_factor

                # -----------------------------------------------------
                # ENTROPY REGULARIZATION
                # -----------------------------------------------------
                entropy = -(probs * probs.log()).sum(dim=-1)
                ce_loss = ce_loss - self.entropy_alpha * entropy

                ce_losses.append(ce_loss.reshape(B, T))
                ce_i += 1


            else:

                reg_preds.append(pred_t.squeeze(-1))
                reg_trues.append(true_t)

        # Stack regression targets → (B,T,D)
        if reg_preds:
            reg_preds = torch.stack(reg_preds, dim=-1)
            reg_trues = torch.stack(reg_trues, dim=-1)

            reg_loss = self.reg_loss(reg_preds, reg_trues)
        else:
            reg_loss = torch.zeros((B, T), device=true.device)
        # ------------------------------------------------------------------
        # AGGREGATE
        # ------------------------------------------------------------------
        ce_total = torch.stack(ce_losses, dim=-1).mean(dim=-1) if ce_losses else torch.zeros((B, T), device=true.device)

        final = ce_total + reg_loss
        if self.debug_statements:
            print(f"[FINAL LOSS DEBUG] CE loss mean: {ce_total.mean().item()}, Reg loss mean: {reg_loss.mean().item()}, Final loss mean: {final.mean().item()}")

        if self.reduction == 'mean':
            return final.mean()
        else:
            return final.sum()
