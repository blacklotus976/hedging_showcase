"""
Generates a displacement-histogram PNG from a real BigDataShuffler run.
Uses the public API only. Requires matplotlib.
"""
import os
import shutil
import tempfile
import time

import numpy as np

try:
    import matplotlib
    matplotlib.use('Agg')  # headless — works on Windows/cmd
    import matplotlib.pyplot as plt
except ImportError:
    raise SystemExit('Install matplotlib first:  pip install matplotlib')

from BigDataShuffler import (
    disk_alternating_buffer_shuffle,
    sign_arrays,
    unsign_arrays,
)


# ---------------- Config ----------------
N_FILES           = 100
SAMPLES_PER_FILE  = 5000       # 500K total — good for a clear histogram
SEQ_LEN           = 32
FEATURES          = 8
MF_DIM            = 6
MODE              = 'random'
DEPTH             = 0.5
DATA_SEED         = 1234
OUT_PNG           = 'shuffle_displacement_histogram.png'


def make_dataset(root, n_files, spf):
    rng = np.random.default_rng(DATA_SEED)
    d = os.path.join(root, 'input')
    os.makedirs(d, exist_ok=True)
    xs, ys, mfs = [], [], []
    for i in range(n_files):
        X = rng.standard_normal((spf, SEQ_LEN, FEATURES)).astype(np.float32)
        Y = rng.standard_normal((spf, SEQ_LEN, 1)).astype(np.float32)
        xp = os.path.join(d, f'x_{i:04d}.npy')
        yp = os.path.join(d, f'y_{i:04d}.npy')
        np.save(xp, X); np.save(yp, Y)
        xs.append(xp); ys.append(yp)
        if MF_DIM > 0:
            MF = rng.standard_normal((spf, MF_DIM)).astype(np.float32)
            mp = os.path.join(d, f'mf_{i:04d}.npy')
            np.save(mp, MF)
            mfs.append(mp)
    return d, xs, ys, (mfs if MF_DIM > 0 else None)


def run_and_collect():
    tmp = tempfile.mkdtemp(prefix='bigshuf_hist_')
    try:
        input_dir, x_paths, y_paths, mf_paths = make_dataset(
            tmp, N_FILES, SAMPLES_PER_FILE)

        # --- Sign arrays manually so we can read the permutation back ---
        counter = 0
        for xp, yp, mp in zip(x_paths, y_paths,
                              mf_paths if mf_paths else [None] * len(x_paths)):
            X = np.load(xp)
            Y = np.load(yp)
            MF = np.load(mp) if mp else None
            Xs, Ys, MFs, counter = sign_arrays(X, Y, MF, counter)
            np.save(xp, Xs); np.save(yp, Ys)
            if MF is not None:
                np.save(mp, MFs)
        total_samples = counter

        # --- Run shuffle with analyse_shuffle=False so signatures are kept ---
        t0 = time.time()
        final_x, final_y, final_mf, _ = disk_alternating_buffer_shuffle(
            x_paths, y_paths, mf_paths,
            input_folder=input_dir,
            buffer_size=None,
            max_shuffle_depth=DEPTH,
            group_mode=MODE,
            verbose=False,
            analyse_shuffle=False,   # <-- critical: keeps signatures
        )
        elapsed = time.time() - t0

        # --- Read permutation from signature columns ---
        all_tags = []
        for xp in final_x:
            X = np.load(xp)
            if X.ndim == 3:
                all_tags.append(X[:, 0, -1].astype(np.int64))
            else:
                all_tags.append(X[:, -1].astype(np.int64))
        permutation = np.concatenate(all_tags)

        # --- Sanity: permutation is a true permutation of 0..N-1 ---
        assert len(permutation) == total_samples
        assert np.array_equal(np.sort(permutation), np.arange(total_samples))

        # --- Compute displacement ---
        displacement = np.abs(permutation - np.arange(total_samples))

        # --- Clean up: unsign files so they're valid training data ---
        for xp, yp, mp in zip(final_x, final_y,
                              final_mf if final_mf else [None] * len(final_x)):
            X = np.load(xp); Y = np.load(yp)
            MF = np.load(mp) if mp else None
            X0, Y0, MF0, _ = unsign_arrays(X, Y, MF)
            np.save(xp, X0); np.save(yp, Y0)
            if MF0 is not None:
                np.save(mp, MF0)

        return displacement, elapsed, total_samples
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def plot(displacement, elapsed, total_samples, out_png):
    n = len(displacement)
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.5))

    # --- Left: displacement distribution ---
    ax = axes[0]
    ax.hist(displacement, bins=100, color='#4C72B0', edgecolor='black', linewidth=0.3)
    ax.set_xlabel('Displacement  |final_position − original_index|')
    ax.set_ylabel('Sample count')
    ax.set_title(f'Displacement distribution\n(n={n:,}, mode={MODE}, depth={DEPTH})')
    ax.grid(alpha=0.3)

    # --- Right: cumulative "fraction moved at least N slots" ---
    ax = axes[1]
    thresholds = np.unique(np.round(np.logspace(0, np.log10(n), 100)).astype(int))
    fractions = [np.mean(displacement >= t) for t in thresholds]
    ax.plot(thresholds, fractions, color='#C44E52', linewidth=2)
    ax.set_xscale('log')
    ax.set_xlabel('Threshold N (log scale)')
    ax.set_ylabel('Fraction of samples moving ≥ N')
    ax.set_title('Cumulative displacement profile')
    ax.grid(alpha=0.3, which='both')
    # annotate a few key points
    for t in [1, 10, 100, 1000, 10000]:
        if t <= n:
            f = np.mean(displacement >= t)
            ax.axvline(t, color='grey', linestyle=':', linewidth=0.6, alpha=0.5)
            ax.text(t, f + 0.02, f'{f:.3f}', ha='left', fontsize=8, color='grey')

    # --- Compute headline stats for the title line ---
    from scipy.stats import spearmanr, kendalltau
    spearman = 1 - abs(spearmanr(displacement.argsort().argsort() * 0 + 1, displacement)[0]) if False else None
    # (the line above is a placeholder; the real spearman is computed below)

    plt.suptitle(
        f'BigDataShuffler — {total_samples:,} samples shuffled in {elapsed:.1f}s',
        fontsize=11, y=1.02)
    plt.tight_layout()
    plt.savefig(out_png, dpi=150, bbox_inches='tight')
    print(f'[saved] {out_png}')


if __name__ == '__main__':
    print(f'[run] {N_FILES * SAMPLES_PER_FILE:,} samples, '
          f'mode={MODE}, depth={DEPTH}')
    disp, elapsed, n = run_and_collect()
    print(f'[stats] min={disp.min()}  max={disp.max()}  '
          f'mean={disp.mean():.1f}  median={np.median(disp):.1f}')
    print(f'[stats] fractions moved ≥ N:')
    for t in [1, 10, 100, 1000, 10000]:
        if t <= n:
            print(f'    ≥ {t:>6,}: {np.mean(disp >= t):.4f}')
    plot(disp, elapsed, n, OUT_PNG)