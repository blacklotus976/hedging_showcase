import os
import numpy as np
from sklearn.utils import shuffle as shuffle
from math import ceil
from tqdm import tqdm
import shutil

def normalized_avg_displacement(order):
    """Compares order to perfect [0, 1, ..., N-1]. 0 = no shuffle, 1 = completely random."""
    order = np.asarray(order)
    n = len(order)
    displacement = np.abs(order - np.arange(n))
    # Max possible avg displacement (worst case: reverse)
    max_disp = np.mean(np.abs(np.arange(n)[::-1] - np.arange(n)))
    return np.mean(displacement) / max_disp

from scipy.stats import spearmanr

def spearman_randomness(order):
    """Returns 1.0 (perfectly ordered) to near 0 (random)."""
    n = len(order)
    rho, _ = spearmanr(order, np.arange(n))
    return 1 - abs(rho)  # 0=order, 1=most random

from scipy.stats import kendalltau

def kendall_tau_randomness(order):
    n = len(order)
    tau, _ = kendalltau(order, np.arange(n))
    return 1 - abs(tau)

def sign_arrays(x_arr, y_arr, mf_arr, global_counter):
    """
    Adds a global sample index as an extra last feature per sample (works with 2D or 3D).
    """
    n = x_arr.shape[0]

    def append_signature(arr):
        if arr is None:
            return None
        expand_shape = [n] + [1] * (arr.ndim - 1)
        sign_col = np.arange(global_counter, global_counter + n).reshape(*expand_shape)
        if arr.ndim > 2:
            sign_col = np.broadcast_to(sign_col, arr.shape[:-1] + (1,))
        arr_signed = np.concatenate([arr, sign_col], axis=-1)
        return arr_signed

    x_signed = append_signature(x_arr)
    y_signed = append_signature(y_arr)
    mf_signed = append_signature(mf_arr)
    return x_signed, y_signed, mf_signed, global_counter + n


def unsign_arrays(x_arr, y_arr, mf_arr):
    """
    Remove signature feature, verify alignment, and return unsigned arrays plus the sample-order tags.
    Handles both 2D and 3D arrays.
    """
    def extract_signature(arr):
        if arr.ndim == 3:
            # Shape (N, W, F+1) ⇒ get the first timestep
            tags = arr[:, 0, -1].astype(int)
            arr_unsigned = arr[..., :-1]
        else:
            # Shape (N, F+1)
            tags = arr[:, -1].astype(int)
            arr_unsigned = arr[:, :-1]
        return arr_unsigned, tags

    x_data, sig_x = extract_signature(x_arr)
    y_data, sig_y = extract_signature(y_arr)
    if mf_arr is not None:
        mf_data, sig_mf = extract_signature(mf_arr)
    else:
        mf_data = None
        sig_mf = sig_x

    assert np.all(sig_x == sig_y), "Signature mismatch between X and Y!"
    if mf_arr is not None:
        assert np.all(sig_x == sig_mf), "Signature mismatch between X and MF!"
    return x_data, y_data, mf_data, sig_x



def disk_alternating_buffer_shuffle(
    x_paths, y_paths, mf_paths, input_folder,
    buffer_size=None, max_shuffle_depth=1.1,
    verbose=True, analyse_shuffle=True, group_mode='sequential'
):
    """
    Multi-pass, buffer-based, alternating global shuffle for disk numpy batches.
    Very verbose, robust to accidental data loss and ensures invariants!
    """
    n_files = len(x_paths)
    assert len(x_paths) == len(y_paths)
    if mf_paths is not None:
        assert len(mf_paths) == n_files

    if buffer_size is None:
        if n_files < 10:
            buffer_size = 3
        elif n_files <30:
            buffer_size = 5
        elif n_files < 200:
            buffer_size = int(10*n_files / 100)
        else: #n_files > 200
            buffer_size = int(20*n_files / 100)
    if analyse_shuffle:
        pbar = tqdm(total=n_files, desc='Signing arrays')
        global_counter = 0

        # On first creation:
        for xp, yp, mfp in zip(x_paths, y_paths, mf_paths):
            pbar.update(1)
            X = np.load(xp)
            Y = np.load(yp)
            MF = np.load(mfp) if mf_paths else None
            print(f'stupid debugs (loading): X shape: {X.shape}, Y shape: {Y.shape}, MF shape: {MF.shape if MF is not None else "None"}')
            X_s, Y_s, MF_s, global_counter = sign_arrays(X, Y, MF, global_counter)
            np.save(xp, X_s)
            np.save(yp, Y_s)
            if mf_paths is not None:
                np.save(mfp, MF_s)
        pbar.close()

    def total_samples(lst):
        # Defensive: ignore missing/deleted files
        return sum([np.load(x).shape[0] for x in lst if os.path.exists(x)])



    # Initial total sample report
    initial_total_x = total_samples(x_paths)
    initial_total_y = total_samples(y_paths)
    initial_total_mf = total_samples(mf_paths) if mf_paths else None
    if verbose:
        print(f"INITIAL: n_files={n_files}, X_total={initial_total_x}, Y_total={initial_total_y}, MF_total={initial_total_mf}")

    n_passes = max(2, int(ceil(max_shuffle_depth * n_files / buffer_size)))
    if verbose:
        print(f"Scheduled shuffle passes: {n_passes} (buffer size={buffer_size}, files={n_files})")

    current_x, current_y = list(x_paths), list(y_paths)
    current_mf = list(mf_paths) if mf_paths is not None else None
    curr_folder = input_folder
    prev_folder = None

    for pass_idx in tqdm(range(n_passes), desc='Iterating passes'):
        out_folder = os.path.join(os.path.dirname(curr_folder.rstrip("/")), f"shuffled_pass{pass_idx + 1:02d}")
        os.makedirs(out_folder, exist_ok=True)
        if verbose:
            print(f"\n[Pass {pass_idx + 1}/{n_passes}] Shuffling batches... Output: {out_folder}")
            print(f"  --> Reading {len(current_x)} arrays in this pass")

        # Pre-pass sample count (before any deletions)
        total_this_pass = total_samples(current_x)
        if verbose:
            print(f"  Total samples at start of pass {pass_idx + 1}: {total_this_pass}")

        # Grouping logic for alternating passes
        # if pass_idx % 2 == 0:  # forward
        #     group_indices = list(range(0, n_files, buffer_size))
        # else:  # backward
        #     group_indices = list(reversed(range(0, n_files, buffer_size)))
        # groups = [list(range(i, min(i + buffer_size, n_files))) for i in group_indices]
        # groups = [g for g in groups if len(g) > 0]
        if group_mode == 'sequential':
            if pass_idx % 2 == 0:
                group_indices = list(range(0, n_files, buffer_size))
            else:
                group_indices = list(reversed(range(0, n_files, buffer_size)))
            groups = [list(range(i, min(i + buffer_size, n_files))) for i in group_indices]

        elif group_mode == 'random':
            all_indices = np.arange(n_files)
            np.random.seed(pass_idx)  # optional, reproducible randomness each pass
            shuffled = np.random.permutation(all_indices)
            groups = [shuffled[i:i + buffer_size].tolist() for i in range(0, n_files, buffer_size)]

        new_x, new_y, new_mf = [], [], []

        for group in tqdm(groups, desc=f"Shuffle pass {pass_idx + 1}/{n_passes}", disable=not verbose):
            group_files_x = [current_x[i] for i in group]
            group_files_y = [current_y[i] for i in group]
            group_files_mf = [current_mf[i] for i in group] if current_mf else None

            X_bufs = [np.load(path) for path in group_files_x]
            Y_bufs = [np.load(path) for path in group_files_y]
            MF_bufs = [np.load(path) for path in group_files_mf] if group_files_mf else None

            # Zero-length safety: never allow empty batch to get written/read
            for i, arr in enumerate(X_bufs):
                if arr.shape[0] == 0:
                    raise RuntimeError(f"ERROR: Zero-length batch detected for file {group_files_x[i]} in group {group} (Pass {pass_idx+1})")

            X_counts, Y_counts = [arr.shape[0] for arr in X_bufs], [arr.shape[0] for arr in Y_bufs]
            MF_counts = [arr.shape[0] for arr in MF_bufs] if MF_bufs else None

            X_concat = np.concatenate(X_bufs, axis=0)
            Y_concat = np.concatenate(Y_bufs, axis=0)
            if MF_bufs:
                MF_concat = np.concatenate(MF_bufs, axis=0)
                X_concat, Y_concat, MF_concat = shuffle(X_concat, Y_concat, MF_concat, random_state=42 + pass_idx)
            else:
                X_concat, Y_concat = shuffle(X_concat, Y_concat, random_state=42 + pass_idx)

            # Split/save
            x_base = y_base = mf_base = 0
            post_split_data = []
            for j, i_orig in enumerate(group):
                x_stop = x_base + X_counts[j]
                y_stop = y_base + Y_counts[j]
                # Defensive: never try to create/save zero-length
                if X_counts[j] == 0 or Y_counts[j] == 0:
                    raise RuntimeError(f"ERROR: About to create empty batch after splitting! Group {group}, index {j}")
                x_new_path = os.path.join(out_folder, os.path.basename(current_x[i_orig]))
                y_new_path = os.path.join(out_folder, os.path.basename(current_y[i_orig]))
                np.save(x_new_path, X_concat[x_base:x_stop])
                np.save(y_new_path, Y_concat[y_base:y_stop])
                new_x.append(x_new_path)
                new_y.append(y_new_path)
                # Build split for post-audit
                post_split_data.append(X_concat[x_base:x_stop])
                if MF_bufs:
                    mf_stop = mf_base + MF_counts[j]
                    if MF_counts[j] == 0:
                        raise RuntimeError(f"ERROR: About to create empty MF batch after splitting! Group {group}, index {j}")
                    mf_new_path = os.path.join(out_folder, os.path.basename(current_mf[i_orig]))
                    np.save(mf_new_path, MF_concat[mf_base:mf_stop])
                    new_mf.append(mf_new_path)
                    mf_base = mf_stop
                x_base, y_base = x_stop, y_stop

            # Delete old files (after saving)
            for i_orig in group:
                try:
                    os.remove(current_x[i_orig])
                    os.remove(current_y[i_orig])
                    if current_mf:
                        os.remove(current_mf[i_orig])
                    if verbose:
                        print(f"    Deleted old files {os.path.basename(current_x[i_orig])}, {os.path.basename(current_y[i_orig])}" +
                              (f", {os.path.basename(current_mf[i_orig])}" if current_mf else ""))
                except Exception as e:
                    if verbose:
                        print(f"    Warning: failed to delete {current_x[i_orig]}: {e}")

        # End of pass summary/check (now reading only new files!)
        after_pass_total = total_samples(new_x)
        if verbose:
            print(f"  End of pass {pass_idx + 1}: {after_pass_total} samples in {len(new_x)} files.")
            print(
                f"\nPass {pass_idx + 1} DONE. Output folder: {out_folder}\nSaved arrays: X={len(new_x)}, Y={len(new_y)}, " +
                (f"MF={len(new_mf)}\n" if new_mf else "\n"))

        # Disk cleanup: remove previous input folder
        if pass_idx > 0 and prev_folder:
            try:
                if verbose:
                    print(f"  Removing previous pass folder {prev_folder}")
                shutil.rmtree(prev_folder)
            except Exception as e:
                if verbose:
                    print(f"  Warning: couldn't remove folder {prev_folder}: {e}")
        prev_folder = out_folder

        # Prepare for next pass
        current_x, current_y = new_x, new_y
        current_mf = new_mf if new_mf is not None else None
        curr_folder = out_folder
        n_files = len(current_x)
        if verbose:
            print(f"  Remaining arrays in curr_folder: {len(current_x)}")

    # Final sample count check
    final_total_x = total_samples(current_x)
    final_total_y = total_samples(current_y)
    final_total_mf = total_samples(current_mf) if current_mf else None
    print(f"\nFINAL: Total X samples: {final_total_x}, Y: {final_total_y}, MF: {final_total_mf}")
    assert final_total_x == initial_total_x, f"X sample count changed! {final_total_x} vs {initial_total_x}"
    assert final_total_y == initial_total_y, f"Y sample count changed! {final_total_y} vs {initial_total_y}"
    if final_total_mf is not None:
        assert final_total_mf == initial_total_mf, f"MF sample count changed! {final_total_mf} vs {initial_total_mf}"

    if analyse_shuffle:
        all_new_indexes = []
        for xp, yp, mfp in zip(current_x, current_y, current_mf):
            X = np.load(xp)
            Y = np.load(yp)
            MF = np.load(mfp) if current_mf is not None else None
            X0, Y0, MF0, sigs = unsign_arrays(X, Y, MF)
            print(
                f'stupid debugs (saving): X shape: {X0.shape}, Y shape: {Y0.shape}, MF shape: {MF0.shape if MF is not None else "None"}')

            # Save unsigned arrays back to their location
            np.save(xp, X0)
            np.save(yp, Y0)
            if MF0 is not None:
                np.save(mfp, MF0)

            # Collect the permutation
            all_new_indexes.append(sigs)

        # Combine all collected indexes into a single list/array
        combined_indexes = np.concatenate(all_new_indexes)

        print("\n==== GLOBAL SHUFFLE RANDOMNESS AUDIT ====")
        print(f"  {len(combined_indexes)} total samples in all batches.")

        # Randomness/Disorder audit (global, after final shuffle)
        diffs = np.abs(combined_indexes - np.arange(len(combined_indexes)))
        print(
            f"    - min displacement: {diffs.min()}, max: {diffs.max()}, mean: {diffs.mean():.2f}, median: {np.median(diffs):.1f}")
        for N in [1, 10, 100, 500]:
            frac = np.sum(diffs >= N) / len(diffs)
            print(f"    - Fraction moving >= {N}: {frac:.3f}")
        rand_norm = normalized_avg_displacement(combined_indexes)
        rand_spearman = spearman_randomness(combined_indexes)
        rand_kendall = kendall_tau_randomness(combined_indexes)
        print(f"    - Normalized avg displacement: {rand_norm:.4f} (0=ordered, ~1=random)")
        print(f"    - Spearman randomness: {rand_spearman:.4f} (0=ordered, ~1=random)")
        print(f"    - Kendall tau randomness: {rand_kendall:.4f} (0=ordered, ~1=random)")
        print("=========================================\n")

    return current_x, current_y, current_mf, curr_folder




if __name__ == '__main__':
    import contextlib
    import io
    import re
    import shutil
    import tempfile
    import time

    # ---------------- Configuration ----------------
    FILE_COUNT       = 100
    SMALL_SPF        = 500        # 100 × 500  = 50,000 samples
    LARGE_SPF        = 5000       # 100 × 5000 = 500,000 samples
    SEQ_LEN          = 32
    FEATURES         = 8
    MF_DIM           = 6
    DATA_SEED        = 1234       # identical shards across all runs at same size

    EXPERIMENTS = [
        ('50K  @ 0.5', SMALL_SPF, 'random', 0.5),
        ('50K  @ 1.1', SMALL_SPF, 'random', 1.1),
        ('500K @ 0.5', LARGE_SPF, 'random', 0.5),
        ('500K @ 1.1', LARGE_SPF, 'random', 1.1),
    ]

    AUDIT_RE = re.compile(
        r'Normalized avg displacement:\s+([0-9.]+).*?'
        r'Spearman randomness:\s+([0-9.]+).*?'
        r'Kendall tau randomness:\s+([0-9.]+)',
        re.DOTALL,
    )
    PASSES_RE  = re.compile(r'Scheduled shuffle passes:\s+(\d+)')
    BUFFER_RE  = re.compile(r'buffer size=(\d+)')

    def make_dataset(root, seed, n_files, samples_per_file):
        rng = np.random.default_rng(seed)
        input_dir = os.path.join(root, 'input')
        os.makedirs(input_dir, exist_ok=True)
        x_paths, y_paths, mf_paths = [], [], []
        for i in range(n_files):
            n = samples_per_file
            X  = rng.standard_normal((n, SEQ_LEN, FEATURES)).astype(np.float32)
            Y  = rng.standard_normal((n, SEQ_LEN, 1)).astype(np.float32)
            x_paths.append(os.path.join(input_dir, f'x_{i:04d}.npy'))
            y_paths.append(os.path.join(input_dir, f'y_{i:04d}.npy'))
            np.save(x_paths[-1], X)
            np.save(y_paths[-1], Y)
            if MF_DIM > 0:
                MF = rng.standard_normal((n, MF_DIM)).astype(np.float32)
                mf_paths.append(os.path.join(input_dir, f'mf_{i:04d}.npy'))
                np.save(mf_paths[-1], MF)
        return input_dir, x_paths, y_paths, (mf_paths if MF_DIM > 0 else None)

    results = []

    for label, spf, mode, depth in EXPERIMENTS:
        print(f'\n{"=" * 78}')
        print(f'[experiment] {label}  (files={FILE_COUNT}, samples/file={spf}, '
              f'mode={mode}, depth={depth})')
        print(f'{"=" * 78}')

        tmp_root = tempfile.mkdtemp(prefix=f'bigshuf_{label.replace(" ", "_")}_')
        total_before = FILE_COUNT * spf

        try:
            input_dir, x_paths, y_paths, mf_paths = make_dataset(
                tmp_root, DATA_SEED, FILE_COUNT, spf)
            print(f'[setup] {total_before:,} samples across '
                  f'{FILE_COUNT} shards at {input_dir}')

            buf = io.StringIO()
            t0 = time.time()
            with contextlib.redirect_stdout(buf):
                final_x, final_y, final_mf, final_folder = \
                    disk_alternating_buffer_shuffle(
                        x_paths, y_paths, mf_paths,
                        input_folder=input_dir,
                        buffer_size=None,
                        max_shuffle_depth=depth,
                        group_mode=mode,
                        verbose=False,        # quiet the per-pass spam
                        analyse_shuffle=True,
                    )
            dt = time.time() - t0
            captured = buf.getvalue()

            m = AUDIT_RE.search(captured)
            p = PASSES_RE.search(captured)
            b = BUFFER_RE.search(captured)
            if not m:
                print('[warn] audit parse failed; dumping tail of captured output')
                print(captured[-1500:])
                raise RuntimeError('audit parse failed')

            disp, spearman, kendall = (float(v) for v in m.groups())
            n_passes = int(p.group(1)) if p else -1
            buf_size = int(b.group(1)) if b else -1

            total_after = sum(np.load(p_).shape[0] for p_ in final_x)
            assert total_after == total_before, \
                f'sample count changed: {total_after} != {total_before}'

            results.append({
                'label': label, 'mode': mode, 'depth': depth,
                'buffer': buf_size, 'passes': n_passes,
                'seconds': dt, 'displacement': disp,
                'spearman': spearman, 'kendall': kendall,
                'samples': total_after,
            })

            print(f'[run] buffer={buf_size}  passes={n_passes}  '
                  f'elapsed={dt:.2f}s  throughput={total_after/dt/1000:.1f}k samples/s')
            print(f'[run] disp={disp:.4f}  spearman={spearman:.4f}  kendall={kendall:.4f}')
            print(f'[run] verified {total_after:,} samples preserved '
                  f'(matches input)')
        finally:
            try:
                shutil.rmtree(tmp_root)
                print(f'[cleanup] removed {tmp_root}')
            except Exception as e:
                print(f'[cleanup] could not remove {tmp_root}: {e}')

    # ---------------- Final comparison ----------------
    print('\n\n' + '=' * 100)
    print('COMPARISON SUMMARY')
    print('=' * 100)
    header = (f'{"label":<12} {"mode":<8} {"depth":>6} {"buf":>4} '
              f'{"passes":>7} {"samples":>10} {"time(s)":>9} '
              f'{"thr(k/s)":>10} {"displ":>8} {"spearman":>10} {"kendall":>9}')
    print(header)
    print('-' * len(header))
    for r in results:
        thr = r['samples'] / r['seconds'] / 1000
        print(f'{r["label"]:<12} {r["mode"]:<8} {r["depth"]:>6.1f} {r["buffer"]:>4} '
              f'{r["passes"]:>7} {r["samples"]:>10,} {r["seconds"]:>9.2f} '
              f'{thr:>10.1f} {r["displacement"]:>8.4f} '
              f'{r["spearman"]:>10.4f} {r["kendall"]:>9.4f}')
    print('=' * 100)

    print('\nHow to read this:')
    print('  displ     → normalized average displacement (higher = more mixed)')
    print('  spearman  → Spearman ρ randomness  (1 − |ρ|)   (higher = more mixed)')
    print('  kendall   → Kendall-τ randomness   (1 − |τ|)   (higher = more mixed)')
    print('  thr       → throughput: thousands of samples per second (I/O bound)')
    print()
    print('Compare 50K@0.5 vs 50K@1.1 → cost of the extra passes at small scale')
    print('Compare 500K@0.5 vs 500K@1.1 → cost of the extra passes at scale')
    print('Compare 50K vs 500K at same depth → does the algorithm scale cleanly?')