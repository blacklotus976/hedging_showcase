# ReadMe

### A PyTorch research lab for non-stationary time series.
### Built and battle-tested on live crypto futures, 2023–2025 (NO CLAIM OF SUCCESS!).

![status](https://img.shields.io/badge/status-research-blue)
![python](https://img.shields.io/badge/python-3.10+-blue)
![pytorch](https://img.shields.io/badge/pytorch-2.x-orange)

---

> ## ⚠️ Read This First
>
> **Do not clone and run this repo.**
>
> This is a 1.5-year research lab (**2-3 BC (Before `Claude`)**), not a product. It contains hardcoded paths,
> MySQL imports, abandoned experiments, and dead code that I never got around
> to deleting. It is not a starting point for anything.
>
> **What it *is*:** a working lab where a handful of pieces are genuinely
> worth your time. This README is the map. It points at ~20 files that show
> what I actually know how to do, and tells you which 400 files to ignore.
>
>

---

## What's worth a look

| # | Piece | What it demonstrates | Where |
|---|-------|----------------------|-------|
| 1 | **`BigDataShuffler.py`** | Multi-pass disk shuffle with **published randomness audits** (Spearman / Kendall / displacement) | [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutShuffling/BigDataShuffler.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutShuffling/BigDataShuffler.py) |
| 2 | **Master RNN** (`RKWixerTSMixerWrappers.py` + `HybridCEREG.py`) | One network, **joint CrossEntropy + regression heads**, learned loss ensemble, and a hybrid loss that **accepts any pre-existing regression loss** | [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/ImplementedModels/RKWixer/Core/RKWixerTSMixerWrappers.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/ImplementedModels/RKWixer/Core/RKWixerTSMixerWrappers.py) · [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutTrainLoss/HybridCEREG.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutTrainLoss/HybridCEREG.py) |
| 3 | **Learnable-Capacity MoE** (`HybridCoreMixer.py`) | Experts that **resize themselves** during training via REINFORCE against val-loss deltas | [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutCoreLogics/HybridCoreMixer.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutCoreLogics/HybridCoreMixer.py) |
| 4 | **Universal Layers** (`LinearWeightedSumAndAdditiveWeightedSumOfLayers.py`, `HyperCore.py`) | Auto-adapting layer ensembles; drop-in replacement for `nn.Linear` with 17 expert transforms | [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutCoreLogics/LinearWeightedSumAndAdditiveWeightedSumOfLayers.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutCoreLogics/LinearWeightedSumAndAdditiveWeightedSumOfLayers.py) · [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/HyperCore.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/HyperCore.py) |
| 5 | **Data Pipeline** (`DataPreparation.py`, `RobustScaler.py`, `SmOOOter.py`) | Windowed sampling, per-sample normalization, streaming partial-fit scalers, regression oversampler | [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/DataPreparation.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/DataPreparation.py) · [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/ScalersCollection/RobustScaler.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/ScalersCollection/RobustScaler.py) · [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/SmOOOter.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/SmOOOter.py) |
| 6 | **Math Layer Zoo** (`SymplecticLinear`, `StiefelLinear`, `GrassmannLinear`, `KoopmanLinear`, `LieMatrixExp`, `CliffordRotorComposition`, `MoebiusLayer`, `ComplexLayer`, `CGRU`) | Structure-preserving transforms from differential geometry and complex analysis | [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutCoreLogics/ReadyLayers/`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutCoreLogics/ReadyLayers/) + [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutCoreLogics/MoebiusLayer.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutCoreLogics/MoebiusLayer.py) · [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutCoreLogics/ComplexLayer.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutCoreLogics/ComplexLayer.py) · [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutCoreLogics/CGRU.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutCoreLogics/CGRU.py) |
| 7 | **Generic API** (`DMO.py`) | Single object that orchestrates prep → train → save → predict | [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/DMO.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/DMO.py) |
| 8 | **Training Engine** (`NormalTrainingWithHeavyDataset.py`) | GPU-resident batch streaming under a hard memory limit | [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/ImplementedModels/NormalTrainingWithHeavyDataset.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/ImplementedModels/NormalTrainingWithHeavyDataset.py) |
| 9 | **Loss Toolkit** (`HedgeMasterLoss`,  `TradingTrainLoss`, `LCL`) | Phased losses, learnable loss weighting, multi-target trading objectives | [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutTrainLoss/HedgeMasterLoss.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutTrainLoss/HedgeMasterLoss.py) · [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutTrainLoss/TradingTrainLoss.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutTrainLoss/TradingTrainLoss.py) · [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutTrainLoss/LCL.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutTrainLoss/LCL.py) |
| 10 | **Capacity Auditor** (`AUDIT_MODEL_CAPACITY.py`) | Overfitting-risk report citing Widrow (1987), Baum-Haussler (1989), Chinchilla (2022) | [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AUDIT_MODEL_CAPACITY.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AUDIT_MODEL_CAPACITY.py) |

---
<details open>
<summary><h2>1. <code>BigDataShuffler.py</code> — self-auditing disk shuffle</h2></summary>

> 📁 **Where:** [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutShuffling/BigDataShuffler.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutShuffling/BigDataShuffler.py) · [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutShuffling/BigDataShuffler_histogram.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutShuffling/BigDataShuffler_histogram.py)

### The problem

You have `N` `.npy` shards on disk, each containing thousands of training
samples. You need them globally shuffled, but:

- The dataset doesn't fit in RAM.
- Loading everything into memory to shuffle doubles peak usage.
- **After shuffling, how do you know the shuffle actually happened?**
- **How do you know no sample was silently lost or duplicated?**

This module answers all four.

---

### How to call it

```python
from BigDataShuffler import disk_alternating_buffer_shuffle

x_paths, y_paths, mf_paths, final_folder = disk_alternating_buffer_shuffle(
    x_paths, y_paths, mf_paths,
    input_folder="./processed_batches",
    buffer_size=None,          # None → auto-scale by n_files
    max_shuffle_depth=0.5,     # empirically tuned — see results
    group_mode="random",       # re-partitions files every pass
    verbose=True,
    analyse_shuffle=True,      # enables signature tracking + audit
)
```

---

### The algorithm

Multi-pass, buffer-grouped, **re-partitioned** shuffle:

1. Files are partitioned into **groups of `buffer_size`**.
2. Each group's samples are loaded, concatenated, shuffled with a seeded RNG,
   and split back into the same file sizes.
3. Files are written to a **fresh output folder**; the previous pass's folder
   is deleted *only after* the new folder is verified.
4. Between passes, the file list is **re-partitioned from scratch**
   (`np.random.permutation(n_files)` with a per-pass seed).

A sample in file `i` can reach any file in its current group in one pass.
Because the grouping changes every pass, the reachable set grows
**multiplicatively**: after `k` passes it's roughly `min(N, B^k)`. At
`N=100, B=10`, three passes is enough to saturate the whole dataset.

### Parameters

| Parameter | Meaning | Default |
|-----------|---------|---------|
| `buffer_size` | Files mixed per group | auto: 3 if `N<10`, 5 if `N<30`, 10% if `N<200`, 20% otherwise |
| `max_shuffle_depth` | Passes = `ceil(depth × n_files / buffer_size)` | `0.5` |
| `group_mode` | Re-partitions files between passes | `"random"` |
| `analyse_shuffle` | Enables signature + audit | `True` |

---

### The two verification layers

#### Layer 1 — signature integrity

Every sample is stamped with a **global index** appended as an extra feature
column before the first pass, and read back after the last:

- **No sample lost** — count assert before vs after
- **No sample duplicated** — count + uniqueness
- **X / Y / MF alignment preserved** — all three arrays must share the same tag

#### Layer 2 — randomness audit

Three complementary statistics on the recovered index permutation:

| Statistic | Range | What it measures |
|-----------|-------|------------------|
| Normalized average displacement | 0 = ordered, ~1 = random | Spatial |
| Spearman ρ randomness `1−\|ρ\|` | 0 = ordered, ~1 = random | Rank |
| Kendall-τ randomness `1−\|τ\|` | 0 = ordered, ~1 = random | Order pairs |

Three independent measures. If all three agree the shuffle is strong, you
have strong evidence.

---

### What other frameworks provide

This is a **disk-shuffling utility**, not a streaming data loader. It solves
one specific problem: shards are already written to disk, they don't fit in
RAM, and you want the shuffle **physically materialised** and **verifiable**.

| | BigDataShuffler | `tf.data.Dataset.shuffle` | WebDataset | HF `IterableDataset.shuffle` | PyTorch `DataLoader(shuffle=True)` | Data Forager |
|---|---|---|---|---|---|---|
| Shuffle mechanism | Multi-pass rewrite of `.npy` shards | In-memory buffer | Shard-order + per-shard buffer | In-memory buffer | In-memory index | Byte-offset index + `seek()` |
| Handles larger-than-RAM | ✅ | ✅ (approximate) | ✅ (approximate) | ✅ (approximate) | ❌ | ✅ |
| Physically rewrites shards on disk | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| Stamps samples with a global index | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| Asserts no sample lost/duplicated | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| Publishes randomness statistics | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |

**Documented limitations of other frameworks:**

- **TensorFlow**: *"For perfect shuffling, a buffer size greater than or equal
  to the full size of the dataset is required"* — which causes OOM for large
  datasets. The shuffle is an in-memory buffer, not a disk rewrite.
- **WebDataset**: `shardshuffle=True` shuffles the *visiting order* of shards;
  `.shuffle(n)` shuffles samples within a shard using a buffer. It does not
  rewrite tar files on disk.
- **HuggingFace**: `.shuffle(buffer_size=N)` is documented as *"fast
  approximate shuffling"* — shard order + in-memory buffer.
- **PyTorch**: `shuffle=True` uses an in-memory index; cannot shuffle a dataset
  that doesn't fit in RAM.
- **Data Forager**: builds a byte-offset index for O(1) random access via
  `seek()`. True random access without a buffer, but it does not rewrite shards
  — it indexes them.

---

### Measured results

Four runs. Same 100 files each time, same data seed (shards are byte-identical
across runs at the same scale). Only sample volume and pass depth vary.

| Run | Samples | Depth | Time (s) | Throughput (k/s) | Displacement | Spearman | Kendall |
|-----|--------:|:-----:|---------:|:----------------:|:------------:|:--------:|:-------:|
| 50K @ 0.5 | 50,000 | 0.5 | 2.91 | 17.2 | 0.6655 | 0.9973 | 0.9982 |
| 50K @ 1.1 | 50,000 | 1.1 | 5.93 | 8.4 | 0.6661 | 0.9991 | 0.9994 |
| 500K @ 0.5 | 500,000 | 0.5 | 24.66 | 20.3 | 0.6647 | 0.9957 | 0.9971 |
| 500K @ 1.1 | 500,000 | 1.1 | 71.44 | 7.0 | 0.6674 | 0.9985 | 0.9990 |

All four runs reach Spearman ≥ 0.9957 — the shuffle is strong in every
configuration. Going from `depth=0.5` to `depth=1.1` costs ~2–3× the
runtime for a ~0.3% improvement in Spearman. Not a useful trade, which is
why `0.5` is the default.

### Displacement distribution

![shuffle displacement histogram](./docs/shuffle_displacement_histogram.png)

find it near the code file!!!!!!!!!!!!

Histogram of `|final_position − original_index|` across every sample in the
500K run (depth 0.5). For a uniformly random permutation of `n` items, the
analytical distribution of this displacement is linear decreasing from `2/n`
at `d = 0` down to `0` at `d = n − 1`, with expected mean `n/3`.

Measured against theory on the 500K run:

| Quantity | Theory (n = 500,000) | Measured |
|----------|---------------------:|---------:|
| Expected mean displacement | ≈ 166,667 | 166,163 |
| Expected median displacement | ≈ 146,446 | 145,575 |
| Fraction moving ≥ 10,000 | ≈ 0.96 | 0.9599 |

Every statistic matches theory within noise — the shuffle is
indistinguishable from a true random permutation on this dataset.



### Running the benchmark

```bash
py BigDataShuffler.py              # 4-run comparison table
py BigDataShuffler_histogram.py    # regenerates the histogram above
```

</details>
</details>

---

<details>
<summary><h2>2. Data Pipeline</h2></summary>

> 📁 **Where:** [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/DataPreparation.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/DataPreparation.py) · [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/ScalersCollection/RobustScaler.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/ScalersCollection/RobustScaler.py) · [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/SmOOOter.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/SmOOOter.py)

Three files, one pipeline. Turn raw feature DataFrames into shuffled, scaled, optionally-augmented training shards. Handles datasets that don't fit in RAM.

| File | Role | Input |
|------|------|-------|
| `DataPreparation.py` | Window sampling, per-sample normalization, custom target extraction | In-memory DataFrames |
| `SmOOOter.py` | Synthetic-sample generation for imbalanced regression targets | Pandas DataFrame (flattened sequence) |
| `RobustScaler.py` | Streaming robust scaling across shard files | `.npy` file paths on disk |

`BigDataShuffler.py` (covered in section 1) handles the shuffle stage between preparation and scaling.

---

### `DataPreparation.prepare_data()`

**Signature:**

```python
prepare_data(
    dfs, window_size, columns_to_drop,
    normalizing_features, log_normalizing_features, pct_normalizing_features,
    target_columns=[],
    output_chunk=1,
    step='custom',
    normalize_per_sample=True,
    use_meta_features=True,
    wanted_validation=None,
    custom_y_targets=False,
    custom_y_targets_func=None,
    special_forward_values_for_custom_targets=None,
    special_meta_features_function=None,
    grouping_columns=['timeframe', 'coin'],
    request_features_names_in_order=True,
    request_copy_with_extended_targets=False,
    show_data_analysis=False,
    debug_statements=True,
)
```

**What it does.** Slides a window across each input DataFrame. For each position `i`, extracts a past window of `window_size` rows (model input) and a future chunk of `output_chunk` rows (target). Step size defaults to `max(5, window_size // 10)`.

**Normalization semantics.** Each window is normalized against its own first row, not against any global statistic. Log-normalized features become `log(price / first_price)`. Pct-normalized features become `(price - first_price) / first_price * 100`. Every window starts at zero. No look-ahead bias is possible.

**Custom target hook.** When `custom_y_targets=True`, the pipeline calls `custom_y_targets_func(future_df, past_df)` and uses the returned list as the target vector. This is what enables mixed classification + regression targets — return a flat list with continuous values and integer class labels, and the model's `ce_mask` decides which head handles which.

**Extended targets.** `request_copy_with_extended_targets=True` concatenates the past window's target column values onto the front of the future target chunk. For `window_size=120`, `output_chunk=30`, the target becomes 150 values long: 120 past targets + 30 future targets. This is the standard setup for seq2seq models that reconstruct the entire input-output sequence.

**Parameter reference:**

| Parameter | Type | What it controls |
|-----------|------|------------------|
| `dfs` | `list[pd.DataFrame]` | Input DataFrames |
| `window_size` | `int` | Past timesteps per sample |
| `output_chunk` | `int` | Future timesteps per target |
| `columns_to_drop` | `list[str]` | Columns excluded from X |
| `normalizing_features` | `list[str]` | Every feature that should be normalized |
| `log_normalizing_features` | `list[str]` | Subset normalized as `log(x / x[0])` |
| `pct_normalizing_features` | `list[str]` | Subset normalized as `(x − x[0]) / x[0] * 100` |
| `target_columns` | `list[str]` | Columns to extract as Y (when not using custom targets) |
| `step` | `int` or `'custom'` | Window stride. `'custom'` = `max(5, window_size // 10)` |
| `normalize_per_sample` | `bool` | Per-window normalization on/off |
| `use_meta_features` | `bool` | Enables meta-feature extraction |
| `wanted_validation` | `float` or `None` | Fraction of samples held out as validation tail |
| `custom_y_targets` | `bool` | Enables the custom target function hook |
| `custom_y_targets_func` | `Callable` | `(future_df, past_df) → list` |
| `special_forward_values_for_custom_targets` | `dict` | `{'n_ahead': int, 'm_ahead': str}` |
| `special_meta_features_function` | `Callable` | Custom meta-feature extractor |
| `grouping_columns` | `list[str]` | Columns used to split samples into groups |
| `request_features_names_in_order` | `bool` | Return feature-name list alongside X |
| `request_copy_with_extended_targets` | `bool` | OFF: X SAMPLE N ROWS-> Y SAMPLE FROM N-TH ROW TO +M, ON: X SAMPLE N ROWS-> Y SAMPLE: N ROWS PARALLEL TO X + M (TIMESERIES FORMAT)  |
| `show_data_analysis` | `bool` | Runs MI / dcor / correlation analysis |
| `debug_statements` | `bool` | Verbose logging |

**Comparison with mainstream libraries:**

| Capability | **This pipeline** | Darts | GluonTS | PyTorch Forecasting | sktime |
|---|---|---|---|---|---|
| **Per-window normalization** | Yes — against each window's own first row | No — global fit only | No — `InstanceSplitter` slices windows but does not normalize inside them | Partial — `EncoderNormalizer` is fit on each encoding sequence, but it's a target/covariate normalizer, not a general per-window transform | No — user must pipeline with sklearn scaler |
| **Custom target function hook** | Yes — `custom_y_targets_func(future_df, past_df) → list` | No — targets are the series values | No — target is a pre-declared field | No — target column pre-declared in `TimeSeriesDataSet` | No — target is the series |
| **Mixed CE + regression targets** | Yes — one target vector, `ce_mask` decides heads | No | No | Multi-target is regression or classification, not mixed | No |
| **Extended targets** (past targets concatenated onto future chunk) | Yes — `request_copy_with_extended_targets` | No — past and future targets are separate objects | No | No | No |


<details>
<summary><h3>Empirical test — <code>prepare_data</code> end-to-end</h3></summary>

To demonstrate the pipeline runs end-to-end and to measure its throughput, `DataPreparation.py` includes a self-contained test that generates two synthetic datasets, runs `prepare_data` on them in batches, and reports the results.

### Setup

| | `ds_extended` | `ds_custom` |
|---|---|---|
| DataFrames | 100 | 100 |
| Rows per DataFrame | 3,000 | 3,000 |
| Total rows | 300,000 | 300,000 |
| Batches | 10 | 10 |
| DataFrames per batch | 10 | 10 |
| `window_size` | 256 | 256 |
| `output_chunk` | 32 | 32 |
| Mode | Extended targets | Custom target function |
| Target shape | 288 (past 256 + future 32) | 4 (3 regression + 1 classification) |

Both runs use the same 13 input features, the same per-sample log/pct normalization settings, the same meta-feature function, and the same random seed.

### Results

| | `ds_extended` | `ds_custom` |
|---|---|---|
| Samples produced | 23,922 | 24,600 |
| Rejected samples | 678 | 0 |
| X shape per shard | `(2389, 256, 12)` | `(2460, 256, 13)` |
| Y shape per shard | `(2389, 288)` | `(2460, 4)` |
| MF shape per shard | `(2389, 34)` | `(2460, 31)` |
| Total wall time | 534.7 s | 232.0 s |
| Throughput | 44.7 samples/s | 106.0 samples/s |
| Avg load per batch | 0.09 s | 0.08 s |
| Avg prep per batch | 53.30 s | 23.05 s |

Both datasets wrote 10 shards each of `x_NNNN.npy`, `y_NNNN.npy`, and `mf_NNNN.npy` to their own `samples/` folder, and cleaned up their raw CSVs after processing.

### Reading the results

**Load vs prep split.** Loading CSVs takes 0.17% of total time; generating samples takes 99.8%. The bottleneck is CPU inside the sample-generation loop — meta-feature extraction and per-sample normalization — not disk I/O.

**Extended mode vs custom mode.** Extended mode is 2.3× slower because every Y array is 288 elements long (past + future) rather than 4. Each pass over Y — building, NaN/Inf-checking, storing — pays proportionally more. This is a consequence of the target representation, not the pipeline structure.

**X feature count differs between modes.** Extended mode uses `close` as the target, so it is removed from X (12 features). Custom mode uses `target_columns=[]`, so `close` remains an X feature (13 features).

**MF feature count differs between modes.** Extended mode produces 3 additional meta-features that custom mode does not. This is described in the notice below.

### Reproducing

```bash
python DataPreparation.py
```

Optional flags: `--n-dfs`, `--batch-size`, `--window-size`, `--output-chunk`, `--keep-csvs`, `--out-root`. Outputs land in `./dataprep_output/` with one `samples/` folder per dataset containing X, Y, and MF shards. Raw CSVs are deleted after each dataset runs unless `--keep-csvs` is set.

### Notice on the extra meta-features

`prepare_data` currently appends 3 meta-features from a Markov-feature helper whenever `target_columns` is non-empty. This was left in as a default during development and is not optional in this version. It is not used by the custom-target path (which passes empty `target_columns`), which is why `ds_custom` produces 31 MF features while `ds_extended` produces 34.

**These Markov features are being removed in a later version.** Users who do not want them should:

1. Delete the `if len(target_columns) > 0:` block inside `prepare_data` (the block that calls `create_and_get_markov_features`), or
2. Route their extended targets through the custom-target path instead, which bypasses the block entirely.

After removal, the two MF shapes will match.

</details>
---

### `SmOOOter.smoter()`

**Signature:**

```python
smoter(
    data, y,
    k=5, pert=0.02,
    samp_method="balance",
    under_samp=True, drop_na_col=True, drop_na_row=True, replace=False,
    rel_thres=0.5, rel_method="auto", rel_xtrm_type="both",
    rel_coef=1.5, rel_ctrl_pts_rg=None,
)
```

**What it is.** A fork of the SMOGN algorithm (Branco, Torgo & Ribeiro, 2017) with one behavioural change: it returns **only the synthetic samples**, not originals + synthetic combined. The pip `smogn.smoter` returns the merged dataset. This version collects only newly-generated rows in `synth_obs_list`, so the returned DataFrame contains exactly the synthetic samples and nothing else.

**Parameter reference:**

| Parameter | Default | Meaning |
|-----------|---------|---------|
| `data` | — | Input DataFrame (must contain target column) |
| `y` | — | Name of the target column |
| `k` | 5 | Number of nearest neighbours for interpolation |
| `pert` | 0.02 | Gaussian noise magnitude added to interpolated values |
| `samp_method` | `"balance"` | `"balance"` = modest oversample. `"extreme"` = aggressive oversample of rare bins |
| `under_samp` | `True` | Whether to also undersample majority bins |
| `drop_na_col` | `True` | Drop columns containing NaN |
| `drop_na_row` | `True` | Drop rows containing NaN |
| `replace` | `False` | Sampling with replacement |
| `rel_thres` | 0.5 | Relevance threshold above which a value counts as "rare" |
| `rel_method` | `"auto"` | `"auto"` = relevance inferred from distribution. `"manual"` = use `rel_ctrl_pts_rg` |
| `rel_xtrm_type` | `"both"` | Focus on `"high"`, `"low"`, or `"both"` tails |
| `rel_coef` | 1.5 | Box-plot coefficient for automatic relevance estimation |
| `rel_ctrl_pts_rg` | `None` | Manual relevance control points as `(value, relevance, 0)` rows |

**Two wrappers in `DataPreparation.py`:**

- `SmOtE(X_DATA, Y_DATA, MF_DATA=None)` — flattens the sequence dimension, runs SMOGN with relevance control points derived from target frequencies, bins resampled target values back to the nearest original target, then reshapes back to sequences.
- `SmOtE_with_PCA_augmentation(X_DATA, Y_DATA, MF_DATA=None, pca_variance=0.95)` — same flow but runs PCA first. Compresses to 95% variance, runs SMOGN in the reduced space, inverse-transforms back to the original feature space. Uses the local `SmOOOter.smoter` fork, so the returned set is synthetic-only.

**Why PCA before SMOGN.** SMOGN's core step is k-nearest-neighbour interpolation. In a flattened sequence of `window_size × n_features` dimensions — often 19,000+ — Euclidean distances are not informative. This is the classical distance-concentration phenomenon: as dimensionality grows, the ratio of maximum to minimum pairwise distance tends to one, and neighbour selection degenerates into random sampling. PCA projects to a subspace where distances still carry meaning.

**Honest note.** PCA before SMOTE-family methods is a documented technique in the imbalanced-regression literature. What's specific here is applying it to the flattened-sequence representation where dimensionality is artificially inflated by sequence length.

---


<summary><h3><code>RobustScaler.CustomRobustScaler</code></h3></summary>

### Signatures

```python
scaler = CustomRobustScaler()
scaler.partial_fit(filepaths, desc="Fitting", x_as_static=[27, 26])
X_scaled = scaler.transform(X)
X_unscaled = scaler.inverse_transform(X_scaled)
```

### What it does

Subclass of `sklearn.preprocessing.RobustScaler` that fits from a list of `.npy` file paths instead of an in-memory array. For each file it computes q25 / q50 / q75 per feature, accumulates them across shards, and after the last file sets `center_` to the median of the per-shard medians and `scale_` to the median of the per-shard IQRs.

### Why it exists

sklearn's `RobustScaler` does not support `partial_fit` — this is documented behaviour, not an oversight. `StandardScaler` and `MinMaxScaler` support `partial_fit`; `RobustScaler` does not, because the median and IQR are not incrementally computable without storing all data. To fit robust scaling on datasets larger than RAM, there was no existing solution. This class provides one.

### Theoretical soundness

The streaming estimator is the **median-of-medians** for the center and the **median-of-IQRs** for the scale. Both are known robust statistics. Neither equals the exact global median or global IQR — those are not computable without loading all data — but both converge to them for distributions that are not pathologically heavy-tailed. For typical financial features (unimodal, fat-tailed), per-shard medians cluster tightly around the global median and the aggregate is stable.

The `scale_` array is protected against zero variance: if a feature has zero IQR across all shards, its scale is set to 1.0 and the feature passes through unscaled.

### Invertibility

**The scaler is invertible.** `inverse_transform(transform(X)) == X` is mathematically exact — the scaler computes `(x − center_) / scale_` and its inverse is `x' * scale_ + center_`. Numerically, the round-trip error is at the precision limit of the input dtype. For `float32`, that is roughly `1e-7` relative per operation.

X round-trips to `1e-2` absolute error because X contains features reaching magnitudes of `1e3` (raw volume, OBV, volatility). Relative error is `~1e-5`, which is float32 precision. Y round-trips to `1e-6` absolute because Y magnitudes are `~1e-2`. Same scaler, same operations, different input magnitudes.

If exact absolute round-trip is required for X, cast to `float64` before fitting.

### Parameter reference

| Parameter | Type | Meaning |
|-----------|------|---------|
| `filepaths` | `list[str]` | Paths to `.npy` shards |
| `x_as_static` | `list[int]` or `None` | Column indices excluded from fitting (identifiers, group keys, categoricals) |
| `desc` | `str` | Progress bar description |

### Static-column handling

If `x_as_static=[27, 26]` is passed, columns 27 and 26 are excluded before quantile computation. At transform time, only dynamic columns are scaled; static columns pass through unchanged. This is the correct behaviour for categorical features (`session_flag`, `coin`, `timeframe`) and identifiers, which cannot be meaningfully scaled.

### Zero-IQR protection

If a feature has zero interquartile range across all shards, `scale_` is set to 1.0 for that feature. Division by zero is avoided and the feature passes through unscaled. This is the correct fallback for constant or near-constant columns.

### Shape transparency

`__getattribute__` intercepts `transform` and `inverse_transform`. Input of shape `(B, T, F)`, `(B, F)`, or `(T,)` is detected and reshaped internally. Callers never need to flatten.

### Comparison

| Capability | **CustomRobustScaler** | sklearn RobustScaler | sklearn StandardScaler | Darts Scaler |
|---|---|---|---|---|
| Streaming `partial_fit` | Yes | No | Yes | No |
| Fits from file paths | Yes | No | No | No |
| Median-of-medians aggregation | Yes | N/A | N/A | N/A |
| Static-column exclusion | Yes | No | No | No |
| Shape auto-detection | Yes | No | No | No |
| Global fit only | No | Yes | Yes | Yes |

<details>
<summary><h4>Verified on real shards — <code>ds_extended</code> and <code>ds_custom</code></h4></summary>

### Test methodology

Five tests are run on each tensor (X and Y, per dataset):

| Test | Quantity | Threshold |
|------|----------|-----------|
| 1. Residual median | `(true_median − est_median) / est_scale`, in IQR units | see scale below |
| 2. IQR after scaling | `true_IQR / est_scale` | see scale below |
| 3. Streaming drift | Same metric as test 1, reported separately for emphasis | see scale below |
| 4. Static passthrough | `max|raw − scaled|` on static columns | exact (0) |
| 5. Invertibility | `max|inverse(transform(X)) − X|` | float32 relative precision |

**Verdict scale for tests 1–3** (all in IQR units, higher = worse):

| Verdict | Threshold |
|---------|-----------|
| EXCELLENT | ≤ 0.05 |
| GOOD | ≤ 0.15 |
| ACCEPTABLE | ≤ 0.30 |
| QUESTIONABLE | ≤ 0.50 |
| BAD | > 0.50 |

### Setup

| | `ds_extended` | `ds_custom` |
|---|---|---|
| X shape per shard | `(2389, 256, 12)` | `(2460, 256, 13)` |
| Y shape per shard | `(2389, 288)` | `(2460, 4)` |
| X static columns | `[11]` (`session_flag`) | `[12]` (`session_flag`) |
| Y static columns | none | `[3]` (`breakout`) |
| X dynamic columns | 11 | 12 |
| Y dynamic columns | 288 | 3 |
| Shards fit | 10 | 10 |
| Shards verified | 10 | 10 |

### Timing

| | Fit | Transform |
|---|---|---|
| X (`ds_extended`) | 1.28 s | 1.38 s |
| Y (`ds_extended`) | 0.20 s | 0.08 s |
| X (`ds_custom`) | 1.44 s | 1.42 s |
| Y (`ds_custom`) | 0.01 s | 0.02 s |

Ten shards of ~600K rows × 12 features fit in under 1.5 seconds. The bottleneck is `np.load` on each shard, not the percentile computation.

### Results — Test 1 (residual median after scaling)

| | Mean | Max | Verdict |
|---|---|---|---|
| `ds_extended` X | 0.0040 | 0.0085 | EXCELLENT |
| `ds_extended` Y | 0.0071 | 0.0282 | EXCELLENT |
| `ds_custom` X | 0.0041 | 0.0074 | EXCELLENT |
| `ds_custom` Y | 0.0065 | 0.0132 | EXCELLENT |

### Results — Test 2 (IQR after scaling)

| | Mean | Min | Max | Verdict |
|---|---|---|---|---|
| `ds_extended` X | 0.9984 | 0.9493 | 1.0059 | GOOD |
| `ds_extended` Y | 1.0083 | 0.9854 | 1.0353 | EXCELLENT |
| `ds_custom` X | 0.9995 | 0.9536 | 1.0055 | EXCELLENT |
| `ds_custom` Y | 1.1085 | 0.9944 | 1.1660 | ACCEPTABLE |

`ds_custom` Y has only 3 dynamic columns, so per-column IQR estimation has less data to average over. The worst column reaches 1.166, meaning its post-scaling IQR is 16% larger than the target. Within acceptable range for a 3-column tensor.

### Results — Test 3 (streaming drift)

| | Mean | Max | Verdict |
|---|---|---|---|
| `ds_extended` X | 0.0040 | 0.0085 | EXCELLENT |
| `ds_extended` Y | 0.0071 | 0.0282 | EXCELLENT |
| `ds_custom` X | 0.0041 | 0.0074 | EXCELLENT |
| `ds_custom` Y | 0.0065 | 0.0132 | EXCELLENT |

**The load-bearing result.** Theoretical claim: median-of-medians is stable for non-pathologically-heavy-tailed distributions. Measured drift is under 0.03 IQR units on every column of every tensor — including the 288-column Y. The estimator is essentially the true global median on this data.

### Results — Test 4 (static passthrough)

| | Columns | Max diff | Verdict |
|---|---|---|---|
| `ds_extended` X | `[11]` | 0.000e+00 | EXACT |
| `ds_custom` X | `[12]` | 0.000e+00 | EXACT |
| `ds_custom` Y | `[3]` | 0.000e+00 | EXACT |

### Results — Test 5 (invertibility)

| | Max absolute error | Relative precision | Verdict |
|---|---|---|---|
| `ds_extended` X | 1.12e-02 | ~1e-5 | float32 exact |
| `ds_extended` Y | 2.78e-17 | exact | exact |
| `ds_custom` X | 1.36e-02 | ~1e-5 | float32 exact |
| `ds_custom` Y | 5.10e-06 | ~1e-6 | exact |

X round-trips to ~1e-2 absolute error because X contains features reaching magnitudes of `1e3` (raw volume, OBV, volatility). At that magnitude, float32 ULP is `~1e-4`, and chained arithmetic accumulates to `~1e-2` absolute. Relative error stays at float32 precision. Y magnitudes are `~1e-2`, so absolute error is correspondingly small. **The scaler is invertible in both cases; the difference is float32 magnitude, not scaler behaviour.**

If exact absolute round-trip is required for X, cast to `float64` before fitting.

### Summary

| | X | Y |
|---|---|---|
| `ds_extended` | GOOD | EXCELLENT |
| `ds_custom` | EXCELLENT | ACCEPTABLE |

Streaming robust scaling is validated on both datasets. Drift is at the `~1e-2` IQR-units level, well below the `0.05` threshold for EXCELLENT. Static passthrough is byte-exact. Invertibility holds at float32 precision. The only sub-EXCELLENT verdicts are `ds_extended` X IQR (max 1.0059, above 0.05 threshold by 0.0059 — borderline) and `ds_custom` Y IQR (3 dynamic columns, less data to average).

</details>


</details>

---

<details>
<summary><h2>3. RKWixer</h2></summary>

> 📁 **Where:** [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/ImplementedModels/RKWixer/Core/RKWixerTSMixerWrappers.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/ImplementedModels/RKWixer/Core/RKWixerTSMixerWrappers.py) · [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/ImplementedModels/RKWixer/RKWixerApi.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/ImplementedModels/RKWixer/RKWixerApi.py)

### *The Ship of Theseus, in code. Replace every plank — activation, norm, mixer, output, optimizer, loss, data — and ask where "overfitted TSMixer" ends and "new architecture" begins.*

`RKWixer` is a subclass of Darts' `TSMixerModel`. It keeps the shell — chunk lengths, covariates contract, `Trainer` interface, `TimeSeries` compatibility — and rebuilds every internal decision into a constructor argument. When the new arguments sit at their defaults, it *is* TSMixer. When any of them are swapped, it isn't. The boundary between "fork" and "different model" is deliberately left ambiguous: same shell, different internals, and the user decides which side of the line they're on.

#### Signature 

```python
RKWixer(
    # ---- inherited from TSMixerModel ----
    input_chunk_length: int,
    output_chunk_length: int,
    output_chunk_shift: int,
    num_blocks: int,
    hidden_size: int,
    ff_size: int,
    dropout: float,
    use_reversible_instance_norm: bool,
    batch_size: int,
    n_epochs: int,
    loss_fn: nn.Module,
    *args,
    **kwargs,

    # ---- overridden: activation and norm accept objects, not just strings ----
    activation: Union[str, nn.Module],
    norm_type: Union[str, type],

    # ---- new: mixed classification + regression heads ----
    use_cross_entropy: bool,
    ce_mask: List[bool],
    unique_value_lists: List[List],

    # ---- new: optimizer registry ----
    optimizer_kwargs: dict,           # { type, ready, params, lookahead, scheduler }

    # ---- new: layer-ensemble swaps for the two bookend projections ----
    use_custom_fc_hist: bool,
    custom_fc_hist_params: List[Union[str, dict]],
    use_custom_fc_out: bool,
    custom_fc_out_params: List[Union[str, dict]],

    # ---- new: entire mixer block replaceable ----
    hybrid_core_config: HybridConfigDataClass,

    # ---- new: recursive nn.Linear replacement ----
    deep_layer_overwrite: dict,
)
```

#### What Darts' `TSMixerModel` offers

A good, **closed** surface:

| Slot | What you get |
|---|---|
| Data | `TimeSeries` objects only |
| Activation | string from a fixed `ACTIVATIONS` list |
| Norm | string from a fixed `NORMS` list |
| Depth | `_ConditionalMixerLayer` × `num_blocks` — no substitutions |
| `fc_hist` | `nn.Linear` |
| `fc_out` | `nn.Linear` |
| Output | single regression tensor |
| Loss | one `nn.Module`, regression-shaped |
| Optimizer | whatever the base PL module understands from `optimizer_kwargs` |
| Scheduler | same |
| Prediction | `TimeSeries` out |
| Uncertainty | none built in |

#### What RKWixer offers

Same shell, every internal opened.

**1. Activation — object, not just string.** Accepts any `nn.Module`. Injected via a `_build_tsmixer_module` override, with a recursive `_replace_activations` walk as the safety net for sub-blocks that expose `.activation`.

**2. Norm — class, not just string.** Accepts a norm class directly — `nn.LayerNorm`, custom classes, anything with a matching constructor.

**3. Depth and sizes — unchanged, but reinterpreted as budgets.** Under hybrid mixer mode, `hidden_size` and `ff_size` become caps the model distributes across experts.

**4. `fc_hist` — replaceable with any ensemble of layers.** Pass a list of registry strings, custom-module dicts, or both. The ensemble reshapes itself to match the actual data layout via a dummy forward pass at construction time.

**5. `fc_out` — same treatment.** Same list format, same auto-adaptation.

**6. Loss — any `nn.Module`.** Includes learnable softmax-combined loss ensembles and hybrid losses that consume per-target tensors. Not restricted to regression-shaped output.

**7. Data — Darts `TimeSeries` or raw tensors.** `fit_from_dataset` inspects the dataset shape and routes to either the Darts fit path or a pure-tensor custom path. The user does not choose — it just dispatches.

**8. Mixer block — full replacement.** `hybrid_core_config` swaps the whole `_ConditionalMixerLayer` stack for a Mixture-of-Experts block. The block sees the same input/output shapes, so nothing downstream changes. The expert registry is open.

**9. CrossEntropy + regression in one forward pass.** `ce_mask` marks which targets are classification. Per-target heads are built automatically, sized from `unique_value_lists`. Training forward returns a list of per-target tensors; prediction forward concatenates them back into a single tensor.

**10. Target-free mode (`overwritten=True`).** The model runs on covariates only — no past targets required. `n_targets` is inferred from the input shape. A fundamentally different input contract than TSMixer's (the same difference the 'requested_extended_Targets' parameter answers in previous Data Preparation).

**11. Optimizer registry.** `type` accepts `'adamw'`, `'ranger'`, `'muon'`, `'sgd'`, `'adam'`, `'none'`, or `'<primary>+<fallback>'` composition (parameter groups split by tensor dimensionality). `ready` accepts a pre-built optimizer instance or a class. All config-driven.

**12. Optimizer wrapping.** Lookahead via `optimizer_kwargs['lookahead']`. Custom wrapper classes can be attached through the hybrid config.

**13. Scheduler.** `reduce_on_plateau` and `cyclic` slot in through `optimizer_kwargs['scheduler']`, with all kwargs passed through.

**14. Every `nn.Linear` in the model is replaceable.** `deep_layer_overwrite` walks the model post-construction and swaps them all for the chosen class. Shape mismatches are cropped/zero-padded, per-expert parameters resized, routing buffers re-rolled, and the resulting model is Xavier-initialized.

**15. Reversible instance normalization.** Inherited, works in both data modes.

**16. Training-loop hooks auto-swap.** When a hybrid config is set, `training_step`, `on_train_epoch_start`, and `on_train_epoch_end` are transparently replaced with hybrid-aware versions. Same `fit()` call from the user's side.

**17. Prediction dispatch.** `predict()` routes to Darts' `super().predict()` or to a custom tensor path, based on `overwritten`.

**18. Custom prediction pipeline.** A 4-tuple batch layout, custom collate, no `TimeSeries`.

**19. Rolling prediction.** Multi-chunk autoregressive output supported in the custom path.

**20. Uncertainty output.** `predict(..., return_uncertainties=True)` returns Mahalanobis distance on the mixer's latent space plus per-head entropy on CE logits. Fitted on demand. Not present in the base class.

**21. Dual post-training report.** Prints learned softmax weights for any ensemble-swapped layer, MoE gate weights, final expert sizes, and desired-vs-actual expert sizes under varying-capacity mode.

</details>

---

<details>
<summary><h2>4. HybridCore</h2></summary>

> 📁 **Where:** [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutCoreLogics/HybridCoreMixer.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutCoreLogics/HybridCoreMixer.py)

### *Give the mixer a budget. Let it decide how to spend it — fixed, learned, or splitting the parameter count so it can never explode.*

In Darts' TSMixer, the mixer is a stack:

```python
for _ in range(num_blocks):
    layer = _ConditionalMixerLayer(...)
    mixer_layers.append(layer)
```

The exact same block, `num_blocks` times. No alternatives. No choice. That's your mixer.

And everything the base class knows — the activation, the norm type, the dropout rate, the `normalize_before` flag, the FF size — is **consumed inside that one block**. `_ConditionalMixerLayer` is where activations live. It's where normalization lives. It's the only place in the base model where those configuration values actually touch a tensor. One block, one set of wiring, all the config used in one place.

`HybridCoreMixer` is a **single module that is dropped in place of that entire stack**. When `hybrid_core_config` is not `None`, RKWixer calls `HybridCoreMixer(...)` and returns `ModuleList([hybrid_block])` instead of the `num_blocks`-long stack. Same input shape. Same output shape. Nothing downstream changes.

Inside, `HybridCoreMixer` contains:

- **One** default conditional mixer stack (identical to what TSMixer would have built, but sized to fit within a budget)
- **N experts** drawn from a registry
- A **softmax gate** over `[Default] + [expert_1, ..., expert_N]`

Forward: `out = Σ softmax(gate)_i · output_i`. Structurally, a mixture-of-experts on top of the standard mixer.

#### What happens to the config

Here's the important part. **Every configuration value the base class would have consumed inside `_ConditionalMixerLayer` is forwarded to the hybrid block** — activation, dropout, norm type, `normalize_before`, FF size, `num_blocks`, `prediction_length`. Nothing is dropped. Nothing is discarded. The hybrid block receives the full config as `kwargs`.

Then, when the hybrid block builds its experts, **each expert receives the same values**:

- Every registry entry declares which config keys it needs via placeholder strings (`'activation'`, `'dropout'`, `'ff_size'`, `'num_blocks'`, `'prediction_length'`). `_make_entry` resolves those placeholders against the live config and passes the resolved values to the expert's constructor.
- If the user passed a custom activation module, that same module is handed to every core that accepts one. `NBEATSExpert`, `NHiTSExpert`, `TransformerCoreExpert` all accept `activation` and inject it into their internal layers at construction time.
- Dropout is delivered the same way. FF size, depth, and prediction length likewise.
- `_no_activation_override` is set on each expert as it is built, so the recursive `_replace_activations` walk in `CustomTSMixerModule` **does not overwrite** the activation the expert already absorbed.

The net effect: **a core that needs an activation gets one, and a core that doesn't care simply ignores it.** The user configures the model once, and every expert built under it is instantiated with the same settings, at that moment.

#### Two ways an expert can arrive

An expert can be built at model-construction time, or dropped in already-instantiated:

1. **Instantiated at build time.** `_build_expert` receives an entry from the registry and a resolved parameter dict, and constructs the core with those parameters. This is the standard path: the expert absorbs activation, dropout, sizes, and any custom parameters at the moment the model is assembled.

2. **Pre-instantiated by the user.** `HybridConfigDataClass.expert_list` can contain dicts with a `module` key and an `nn_params` mapping. If a value is a live `nn.Parameter` or module reference, it is stored on the mixer and passed **as-is** — the expert does not copy or re-instantiate it. This lets you share a layer across experts, or hand in a module you built outside.

Both paths are supported by the same builder. The difference is only whether the parameters are the current config values or already-built objects.

#### And this holds during resize

When the varying mode resizes an expert, it doesn't just rebuild a fresh one and forget the config. `_resize_core` calls `_make_entry` again with the target sizes, which resolves the same config placeholders, and then `_build_expert` re-applies `_deep_replace_config` on the new expert if the user asked for a deeper linear-layer replacement. So the expert that comes out of a resize is configured identically to the one that came out of initial construction — same activation, same dropout wiring, same replacement rules — just at a different size.


---

### The registry

`ARCHITECTURAL_CORES_REGISTRY` is the list of cores that can become experts. Each entry declares:

- `class` — the `nn.Module` to instantiate
- `params` — parameter template with placeholders (`'hidden_size'`, `'ff_size'`, `'prediction_length'`, `'dropout'`, `'activation'`, `'num_blocks'`) that get resolved from the mixer's config
- `stateful` — whether the expert returns `(out, state)` or just `out`
- `use_x_static` — whether the expert accepts static covariates

**Ready cores:**

| Name | What it is | Source |
|---|---|---|
| `GRU` | `nn.GRU` | PyTorch native |
| `TFT_GRN` | Darts' Gated Residual Network | Darts |
| `NBEATS` | Darts' N-BEATS block | Darts |
| `NHiTS` | Darts' N-HiTS block | Darts |
| `TiDE` | Darts' TiDE module | Darts |
| `Transformer` | Darts' Transformer module | Darts |

Any of these can be specified explicitly, mixed with others, or all requested at once with `expert_list="all"`.

---

### Five modes

`HybridConfigDataClass.mode` chooses how the total hidden-size budget is distributed:

**`original`** — the default mixer keeps the full `hidden_size`; each expert also runs at the full `hidden_size`. No budget splitting. This is the mode you use when you want "standard mixer + extra experts in parallel."

**`split even`** — the budget is split evenly. If there are 3 experts, each gets 1/4 of the total (the default mixer takes 1/4, experts split 3/4). Expert sizes are **fixed at construction**.

**`split unequal`** — the user provides a `fractions` dict (e.g. `{'GRU': 0.15, 'Transformer': 0.20, 'Default': 0.35, ...}`). Sizes are still **fixed at construction**.

**`split even varying`** — the sizes are **learned during training**. Every epoch, hidden sizes and FF sizes are **sampled from a categorical distribution over allowed discrete values**. Experts are **physically resized** in-place to the sampled sizes. At the end of the epoch, the categorical logits are updated with a **policy-gradient** step against the validation-loss delta.

**`split unequal varying`** — reserved, not implemented.

---

### What the varying mode actually does

The mechanism is a small reinforcement-learning loop embedded in the training cycle.

**Setup.** At construction, the model allocates a total hidden budget and a total FF budget. It defines discrete allowed values for both (`hidden` in multiples of 4, `ff` in multiples of 2). It creates two categorical logit parameters:

- `hidden_cat_logits` — shape `(num_experts, num_hidden_options)`
- `ff_cat_logits` — shape `(num_experts, num_ff_options)`

**At the start of each epoch** (`_custom_on_train_epoch_start` in the RKWixer PL module), `maybe_rebuild_cores(epoch)` is called:

1. Sample hidden sizes from `Categorical(logits=hidden_cat_logits)`.
2. Sample FF sizes from `Categorical(logits=ff_cat_logits)`.
3. Store the joint log-probability of the sampled sizes in `self._last_log_prob`.
4. Physically resize each expert to its sampled size.

**At the end of each epoch** (`_custom_on_train_epoch_end`):

1. Compute the epoch's validation loss.
2. Compute `delta_loss = prev_val_loss - current_val_loss` (positive when loss dropped).
3. Normalise: `advantage = delta_loss / prev_val_loss`.
4. Normalise advantage over a 20-epoch rolling window.
5. Compute entropy bonus of the two categoricals.
6. Policy loss: `pg_loss = -advantage · log_prob - entropy_coef · entropy`.
7. Update `hidden_cat_logits` and `ff_cat_logits` with a dedicated AdamW optimizer (`lr=5e-6`).
8. Clip logit gradients to norm 1.

The reward is not the raw loss — it's the **relative improvement**, so absolute loss values don't dominate. The entropy bonus keeps exploration from collapsing.

---

### How the physical resize works

`_resize_core(name, new_hidden, new_ff)`:

1. Build a **fresh** expert with the target sizes.
2. Compute the **scaling blueprint** for the expert — a dictionary that records, per parameter, which dimensions scale with hidden and which with FF, and by what multiplier.
3. Transfer **old weights into new shapes** by top-left cropping where they overlap and zero-padding elsewhere.
4. Resize the input and output projection layers for that expert.
5. Replace the expert in the `ModuleDict`.
6. Tell the optimizer to replace the old parameters with the new ones in its `param_groups` and drop their state (Adam momentum buffers are stale after a shape change).

**The scaling blueprint** is what makes this work for arbitrary cores. `_capture_expert_scaling_blueprint` builds a second dummy expert with deliberately different sizes (`hidden × 3`, `ff × 5`), then compares the two parameter shapes. Any dimension that scales by a consistent multiple of the hidden size difference is marked `'hidden'`; same for FF. It also walks the module's attributes (scalar ints, tuples, `normalized_shape`) and records which ones track hidden/FF. That gives a universal, per-expert recipe for resizing — no per-architecture code needed.

`VariableTracer.TracerInt` supports this. It's an `int` subclass that carries a `kind` ("hidden" or "ff") and a `multiplier` through arithmetic. Where the architecture multiplies `hidden_size` by a constant (like GRU gates using `hidden * 4`), the tracer records the 4. That's how the blueprint knows that this dimension should scale by 4× when hidden scales.

---

### The optimizer wrapper

`StableMoEScaleOptimizer` wraps the base optimizer. It exists because the scale logits and the model parameters need different learning-rate handling:

- The scale logits are **removed** from the base optimizer (the wrapper filters them out of every param group and deletes their optimizer state).
- A **separate** AdamW (`lr=5e-6`) owns only the scale logits, used exclusively by the policy-gradient step.
- The wrapper exposes `update_expert_params(old, new)` so the base optimizer's param groups get remapped when an expert is rebuilt.
- `clear_param_state(params)` drops stale momentum for the resized projection layers.
- `set_epoch(epoch)` handles a warmup — scale logits stay frozen for the first `warmup_pct × total_epochs`.

Without this wrapper, the base optimizer would try to update the logits in the main backward pass — but they're not touched by the forward pass at all, so their gradients would be stale or zero, and Adam state would grow unbounded every time an expert is resized.

---

### What all of this enables

You configure one dictionary, and you get a full MoE with learnable capacity:

```python
cfg = HybridConfigDataClass(
    expert_list="all",
    mode="split even varying",
    user_optimizer_wrapper=StableMoEScaleOptimizer,
    scale_optimizer_cfg=ScaleOptimizerConfig(warmup_pct=0.1),
)
```

Everything else is automatic. The RKWixer PL module detects `hybrid_config is not None` and swaps in the correct `training_step`, `on_train_epoch_start`, and `on_train_epoch_end`. The mixer builds itself, wires its experts, and starts sampling sizes at epoch 1.

The result is a model that doesn't just route between experts — it **decides how much capacity each expert deserves** based on whether giving it more capacity actually improved validation loss.

---

### Why split at all

The split modes exist to **avoid overfitting**.

Running everything at full `hidden_size` (mode `original`) means the total parameter count of the mixer is roughly `N_experts × full_size`. It works, but if your dataset is not large enough to justify it, you'll overfit. The split modes fix that by keeping the **total budget constant** regardless of how many experts you use. Adding a new expert takes capacity from the pool, not from thin air. The overall parameter count stays in the same ballpark as the base model.

- **Smaller dataset** → use a split mode. Cap the total parameter count. Let the model decide how to distribute it.
- **Large dataset** → use `original` (every expert at full size), or a split with roughly equal fractions so no expert is starved.
- **Uncertain which experts deserve capacity** → use `split even varying` and let the policy gradient decide.

The point is never to explode the total parameter size. It's to let the architecture take the shape it needs to take, under a budget that keeps training honest.

</details>

---
<details>
<summary><h2>5. LWSAWSL</h2></summary>

> 📁 **Where:** [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutCoreLogics/LinearWeightedSumAndAdditiveWeightedSumOfLayers.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutCoreLogics/LinearWeightedSumAndAdditiveWeightedSumOfLayers.py)


`LWSAWSL` is a learnable ensemble of heterogeneous layers. It takes a list of candidate experts, verifies each one on real shapes at construction time, adapts the ones that can be adapted, drops the ones that cannot, and combines the survivors with a learned softmax weighting.

The two words that carry the design are **Adapted** and **Surviving**. Every expert that reaches the forward pass has been proven to run on the actual input layout, and every expert has been shape-reconciled to a common output before training starts.

---

### Why a plain `nn.ModuleList` is not enough

The standard pattern for an ensemble in PyTorch is `nn.ModuleList` over a set of experts, with a manual reduction (typically a sum or a softmax-weighted sum) on their outputs. That pattern assumes every expert in the list produces a tensor of the same shape.

The assumption holds when the experts are copies of the same block with different weights. It breaks when they are architecturally different:

- A `Conv1d` and a `Transformer` attention block produce different shapes.
- A bare `ReLU` returns the same shape as its input, which is rarely the target shape.
- `LayerNorm` normalizes over a specified dimension and rejects other layouts.
- `nn.BatchNorm1d` cannot run when the sequence length is 1.

The failure mode is either a runtime crash at the first forward pass, or a silent broadcast that corrupts training. Either way, the shape problem must be solved before the ensemble can be built. LWSAWSL is that solution.

---

### How it works

**1. Candidate collection.** Experts are gathered from two sources, which can be mixed freely:

- A named registry (`LAYERS_REGISTRY`). Each entry declares a class and a parameter template with placeholders — `'__in_features'`, `'__out_features'`, `'__hidden_size'`, `'__dropout'` — that are resolved against the current configuration at build time.
- A user-supplied list. Each entry is a dict with `module`, `nn_params`, and `name` keys, letting a custom class be injected without editing the registry.

The shipped registry contains standard layers (`Linear`, `Identity`, activations, `Dropout`, `LayerNorm`, `BatchNorm1d`), custom layers (`Conv1dTime`, an attention wrapper, `SwiGLU`, `Uncertainty`, `Complex`, `Mobius`, `SpikingLeaky`), and compound layers (`GLU_Gate`, `MLP_Basic`, `ImputePath`, `MomentumMix`). Passing `'all'` uses everything; a subset can be requested by name; `'all'` plus a custom dict appends the custom entry to the full set.

**2. Forward test on a dummy input.** A dummy tensor matching the real input layout is forwarded through every candidate, at construction time, before training begins.

- Success on the original layout → the expert is kept as-is.
- Failure on the original layout but success after transposing the last two axes → the expert is wrapped in a `TransposeExpert` adapter that transposes on every forward. This rescues layers such as `Conv1d` that expect `(B, C, L)` rather than `(B, L, C)`.
- Failure under both layouts → the expert is dropped, with the reason logged.

**3. Shape reconciliation.** Surviving experts are checked against a reference shape:

- Sequence length mismatch → dropped.
- Feature dimension matches the target → kept as-is.
- Feature dimension differs → wrapped in `DimProj`, a small linear projection, then re-tested. If the wrapped expert now produces the target shape, it is kept; otherwise, it is dropped.

**4. Ensemble assembly.** After adaptation, `self.experts` is a curated `nn.ModuleDict` of every survivor. `parallel_weights` is re-initialised to match the final expert count.

The result is that every surviving expert produces exactly the same output shape, and every one of them has been verified to run on the actual input. The softmax-weighted sum is well-defined by construction.

---

### Forward pass

Every expert receives the same input. A gradient hook is registered on each expert's output:

```python
if torch.isnan(grad).any() or torch.isinf(grad).any():
    raise RuntimeError(f"NaN/Inf in gradient of expert '{expert_name}' output")
```

If any expert's gradient contains NaN or Inf, the hook raises with the expert's name attached. This makes gradient explosions traceable to the specific expert that caused them, rather than surfacing as a silent failure several epochs later.

---

### Learnable weights, inspectable output

`parallel_weights` is a single `nn.Parameter` of length `len(experts)`. The forward pass uses `softmax(parallel_weights)` as the mixing coefficients. The weights are not specified by the user — they are learned during training.

After training, `print_weights()` prints the converged softmax over the survivors:

```
[DEBUG] LWSAWSL: FC_HIST_ENCODER
  -> Linear Weighted Sum Weights: [Linear: 0.31, GELU: 0.02, SwiGLU: 0.18, ...]
```

The output of the ensemble is inspectable. An expert converged near zero contributes little and can be pruned. An expert converged to a large weight is carrying the ensemble.

---

### Use inside RKWixer

`LWSAWSL` is used in RKWixer at two projection slots, both exposed as constructor arguments:

**`fc_hist`** — the input projection. Standard TSMixer hard-codes `nn.Linear(in_len, out_len)` to compress the time dimension from input chunk length to output chunk length. When `use_custom_fc_hist=True` is set, the projection becomes an `LWSAWSL` ensemble. Experts receive the transposed tensor `(B, num_features, in_len)` and are adapted to produce `(B, num_features, out_len)`.

**`fc_out`** — the output projection. Standard TSMixer hard-codes `nn.Linear(hidden, target_dim)` to compress the feature dimension. When `use_custom_fc_out=True` is set, the projection becomes an `LWSAWSL` ensemble.

The class is not specific to those two slots. Any projection point in the model that benefits from a heterogeneous ensemble can use it. The registry is a starting set, not a constraint — registered layers and user-supplied modules are equally eligible.

---

### Comparison with a plain `nn.ModuleList + softmax`

| Property | `nn.ModuleList + softmax` | **LWSAWSL** |
|---|---|---|
| Expert output shapes | Assumed to match | Tested at construction |
| Mismatched expert | Crash or silent broadcast | `DimProj` wrap or drop |
| Wrong channel layout | Crash | `TransposeExpert` adapter |
| Wrong feature dimension | Crash | `DimProj` wrap |
| Heterogeneous expert types | Not supported | Any `nn.Module` |
| Per-expert build diagnostics | None | Accept/reject log |
| Gradient safety | None | Per-expert NaN hook |
| Expert sources | Manual list only | Registry + dicts + `'all'` |

`nn.ModuleList` requires the shape problem to be solved before use. LWSAWSL is built to solve it.

---

### Comparison with HybridCore

Both classes adapt experts, but they solve different problems and operate at different times.

- **LWSAWSL** adapts **shapes** at **construction time**. It reconciles experts so they can be combined into a softmax ensemble. After the model is built, the experts do not change structure — only the softmax weights over them train.
- **HybridCore** adapts **sizes** at **training time** (in its varying modes). It samples hidden and FF sizes for each expert at each epoch boundary, physically rebuilds the experts at the sampled sizes, and updates its size-selection logits with a policy-gradient step against validation loss.

| | **LWSAWSL** | **HybridCore** |
|---|---|---|
| Scope | Layer-level ensemble | Mixer-block replacement |
| Adaptation target | Shape / layout | Hidden and FF sizes |
| Time of adaptation | Build time, once | Every epoch, in varying modes |
| Learnable weights over experts | Yes (softmax) | Yes (softmax gate) |
| Learnable expert sizes | No | Yes (`hidden_cat_logits`, `ff_cat_logits`) |
| Physical expert resize | No | Yes, with weight transfer |
| Policy-gradient update | No | Yes (REINFORCE against val-loss delta) |
| Accepts arbitrary `nn.Module` experts | Yes | No — restricted to the architecture registry |
| Diagnostic hooks | NaN hook per expert | NaN hook via callbacks |

In short: LWSAWSL is a **shape-and-combine layer**. HybridCore is a **structure-learning mixer**. They can be used together — HybridCore experts can themselves use LWSAWSL at their internal projection points — but they are not interchangeable.

</details>

---

<details>
<summary><h2>6. UniversalLinear</h2></summary>

> 📁 **Where:** [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/HyperCore.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/HyperCore.py)

### A drop-in replacement for `nn.Linear` that mixes structured matrix parameterizations.

---

### Motivation

An `nn.Linear` layer computes `y = xA + b`, where `A` is an unconstrained `n × m` matrix. Training discovers whatever `A` minimizes the loss. This is the standard assumption, and it is fine for problems without known structure.

For problems *with* structure, the assumption is wasteful. Orthogonal weights, symplectic weights, low-rank weights, and invertible weights each define a subspace of matrix space. Training inside the right subspace reduces effective parameters, speeds convergence, and prevents the model from wandering into regions of matrix space that violate the problem's geometry.

`UniversalLinear` does not choose a single subspace. It computes several structured transformations in parallel and mixes them with a softmax gate.

---

### The registry

Every expert is an `nn.Module` with the same input/output contract as `nn.Linear`. The table lists each expert with the constraint it enforces, what parameters are trained, and a reference for the underlying idea.

| Expert | Does | nn.Parameters | Ref |
|---|---|---|---|
| `linear` | `y = xWᵀ + b` | `linear.weight`, `linear.bias` | — |
| `stiefel` | Orthonormal-column projection | `stiefel.V`, `stiefel.bias`, `stiefel_scale`, `stiefel_bias` | Absil et al. |
| `grassmann` | Rank-r `U_out·diag(s)·U_inᵀ` | `grassmann.U_in`, `grassmann.U_out`, `grassmann.log_s`, `grassmann.bias`, `grassmann_scale`, `grassmann_bias` | Ye & Lim |
| `koopman` | Lift → evolve → project | `koopman.lifting.weight`, `koopman.K.weight`, `koopman.projection.weight`, `koopman.projection.bias`, `koopman_scale`, `koopman_bias` | Lusch et al. |
| `sympletic` ⚠️ | nn.Linear fallback | `sympletic.weight`, `sympletic.bias`, `sympletic_scale`, `sympletic_bias` | Jin et al. |
| `clifrotcom` ⚠️ | nn.Linear fallback | `clifrotcom.weight`, `clifrotcom.bias`, `clifrotcom_scale`, `clifrotcom_bias` | Givens |
| `lie` ⚠️ | nn.Linear fallback | `lie.weight`, `lie.bias`, `lie_scale`, `lie_bias` | Lie algebra |
| `polar` | Spherical-coordinate re-mix | `polar_scale`, `polar_bias` | — |
| `elliptic` | Unit-ball + 2×2 rotation | `ell_radius`, `ell_angle`, `elliptic_scale`, `elliptic_bias` | — |
| `hyperbolic` | Contraction `x / (1 + c‖x‖)` | `hyp_curvature`, `hyperbolic_scale`, `hyperbolic_bias` | Hyperbolic NN |
| `ode` | Euler step `x + 0.1·tanh(x+p)` | `ode_p`, `ode_scale`, `ode_bias` | Neural ODE-adjacent |
| `rotsym` | Shared-angle 2×2 rotations | `rot_sym_angles`, `rotsym_scale`, `rotsym_bias` | Givens-adjacent |
| `rotasym` | Split-angle 2×2 rotations | `rot_asym_angles1`, `rot_asym_angles2`, `rotasym_scale`, `rotasym_bias` | Givens-adjacent |
| `lag` | Depthwise 1D conv over features | `lag_kernel`, `lag_scale`, `lag_bias` | — |
| `bool` | Gated `sigmoid(αx − β)` | `bool_alpha`, `bool_beta`, `bool_scale`, `bool_bias` | GLU family |
| `complex` | Mag/phase on complex pairs | `complex_scale`, `complex_shift`, `complex_bias` ⚠️ collision | Complex NN |
| `chaos` | Logistic map + 2 Lorenz steps | `logistic_r`, `lorenz_s`, `lorenz_rho`, `lorenz_b`, `chaos_scale`, `chaos_bias` | — |
| `kan` | KAN splines, or `sigmoid(ax+b)` fallback | `kan.*` **or** `kan_a`, `kan_b`, `kan_scale`, `kan_bias` | Liu et al., 2024 |
| `fourier` | Random Fourier feature map | `fourier_W` 🔒, `fourier_scale`, `fourier_bias` | Tancik et al., 2020 |
| `logexp` | `exp(clamp(W·log(x) + b))` | `logexp_W`, `logexp_b`, `logexp_scale`, `logexp_bias` | Rahimi & Recht |
| `poly` | `sign(x)·|x|ⁿ` | `poly_a`, `poly_n`, `poly_scale`, `poly_bias` | — |
| `rk6` | One RK-flavoured step | `rk6_coeff`, `rk6_scale`, `rk6_bias` | — |
| `cheby` | Chebyshev-style non-linearity | `cheby_coeff`, `cheby_scale`, `cheby_bias` | — |

Shared across experts (per instance, or shared if `mode='global'`):
`mix_logits` — softmax gate over `[linear] + expert_names`.

Buffers (not parameters):
`route` — fixed random int index in `[0, in_features)`.

Legend: ⚠️ = nn.Linear fallback (no structural constraint applied).
🔒 = `requires_grad=False`.
All experts except `linear` also expose `{name}_scale` and `{name}_bias` of shape `(out_features,)`,
created by the registration loop.

---

### Forward pass

```python
class UniversalLinear(nn.Module):
    expert_names = ['polar', 'elliptic', 'hyperbolic', 'ode', 'clifrotcom',
                    'grassmann', 'koopman', 'lie', 'stiefel', 'sympletic']

    def __init__(self, in_features, out_features, bias=True, mode='global', ...):
        self.linear = nn.Linear(in_features, out_features, bias=bias)
        # one nn.Module per structured expert, plus per-expert scale/bias
        self.mix_logits = nn.Parameter(torch.zeros(num_experts))

    def forward(self, x):
        experts = [self.linear(x), self._polar_forward(x), ...]
        safe_experts = [torch.nan_to_num(out, ...) for out in experts]
        w = F.softmax(self.mix_logits, dim=0)
        return sum(w[i] * safe_experts[i] for i in range(len(safe_experts)))
```

**Trainable:** the mix logits `mix_logits`, the plain linear weight/bias, and every expert's parameters (angles, generators, core matrices, scale, bias, kernel, spline coefficients, etc.). All of them receive gradients and update on every step.

**Fixed:**

- The routing buffer `self.route` — a random index in `[0, in_features)`,
  sampled with replacement. Not a permutation, not trained. It is the
  shape-alignment mechanism for experts whose natural output width differs
  from `out_features`.
- The Fourier frequency buffer `fourier_W`. Fixed at construction,
  `requires_grad=False`.

**NaN handling:** each expert output is passed through `torch.nan_to_num` before entering the softmax sum, so a single failing expert does not poison the mixture.

---

### Recursive replacement

`deep_replace.replace_linear_with_universal(model)` walks a built model and swaps every `nn.Linear` for a `UniversalLinear`. Original weights are copied into the linear submodule by top-left crop. Xavier initialization is applied to the rest of the model afterwards.

```python
replace_linear_with_universal(model, mode='global', verbose=True)
```

- `mode='global'` — all `UniversalLinear` instances share a single `mix_logits` parameter. One gate decides which structures matter across the whole model.
- `mode='instance'` — each instance has its own `mix_logits`. Every layer decides independently.

For a model you did not write — a Darts module, a PyTorch Forecasting module, a research repo — this is a one-line injection of the mixture pattern into every linear layer.

---

### Post-training inspection

The gate weights are inspectable. `WeightsAndLossesCSVLogger` records `softmax(mix_logits)` per epoch, so you can see which experts the model committed to as training progressed. If a subset of experts dominates, that subset is doing the work; the rest can be pruned.

---

### Parameter count

Every expert in the mixture has its own parameters. `UniversalLinear` is a **strict superset** of `nn.Linear` in parameter count, and by a wide margin:

- One plain `nn.Linear` — `in_features × out_features + bias`.
- One `UniversalLinear` with N experts — the plain linear, plus the parameters of every structured expert, plus per-expert scale and bias vectors of length `out_features`, plus the mix logits.

For a model where `deep_replace` swaps every linear layer, this multiplies the parameter count of the affected layers by roughly the number of experts. On models with substantial linear components (transformer FFNs, MLP heads), this can multiply the total model parameters by a large factor.

**This is currently unguarded.** There is no equivalent of the `HybridCore` budget split. Every expert runs at full width, and every swap multiplies parameters.

---

### Relation to other mixture classes

| | **UniversalLinear** | **LWSAWSL** | **HybridCore** |
|---|---|---|---|
| Scope | Single layer | Layer ensemble | Mixer block |
| Expert type | Structured matrix parameterizations | Arbitrary `nn.Module`s | Time-series cores |
| Shape reconciliation | Not applicable — every expert is `n × m` | Handled by `DimProj` + transpose adapter | Handled by per-expert projections |
| Trainable mix weights | Softmax over fixed expert set | Softmax over survivors | Softmax gate |
| Trainable expert sizes | No | No | Yes, in varying modes |
| Parameter growth | Multiplies by expert count | Multiplies by surviving experts | Bounded by budget |
| Build-time validation | None | Yes (dummy forward) | Yes (dummy for blueprint) |
| Runtime size adaptation | None | None | Yes (varying modes) |

`UniversalLinear` is the layer-level mixture. `LWSAWSL` adapts shapes at construction. `HybridCore` learns sizes during training. They compose, but they answer different questions.

---

### Suggested usage

Because `UniversalLinear` multiplies parameters by the expert count when it replaces every linear layer, it should be introduced in two stages.

**Stage 1 — probe.**

Run a deliberately small model, with the base `hidden_size` and `num_blocks` reduced compared to the target configuration, and only a few epochs. Enable `UniversalLinear` with the full expert list. The point of this stage is not to produce a good model — it is to observe which experts the softmax gate commits to. If the gate converges to a subset that is not just `linear`, that subset is doing work the base layer cannot do. If the gate stays near-uniform, the problem does not have the structure any of these experts provide, and the extra parameters are unjustified.

**Stage 2 — targeted replacement.**

Once Stage 1 has identified the experts worth keeping, replace only a few `nn.Linear` layers with `UniversalLinear`, using the reduced expert list. Do not swap every linear in the model. Choose the layers where the extra structure is likely to help, or where the model is already small enough that the added parameters fit within the existing budget. If the total parameter count is already near a hardware limit, either drop to a smaller set of experts or leave the remaining linear layers alone.

The same two-stage pattern applies to `LWSAWSL` and `HybridCore`. Explore in a small, cheap configuration; commit in a targeted configuration; do not blanket-replace every layer just because the mechanism exists.

---

### Known limitations

1. **Parameter explosion.** The mixture is unguarded. Every expert runs at full width, and recursive replacement multiplies total parameters by the expert count. There is no equivalent of the `HybridCore` budget constraint that keeps the total parameter count fixed as experts are added.

2. **Some experts are aliased.** `sympletic`, `clifrotcom`, and `lie` are declared in `expert_names` but currently instantiate `nn.Linear` as a fallback rather than the corresponding structured layer. This is temporary — the structured classes exist but are not wired in.



5. **Random routing.** The `route` buffer maps arbitrary input widths to expert output widths using a fixed random permutation of input features. It is not documented in the docstring and is not learned.

6. **Some experts have gradient dead zones.** `polar` (through `acos` with clamping), `logexp` (double clamping), and `complex` (magnitude / phase) have flat gradient regions. In a mixture, experts with clean gradients can dominate regardless of the underlying fit.

7. **Every expert runs on every forward pass.** There is no top-k routing. The full cost of all experts is paid at inference and training time.

---

### Future work

- **Guard the parameter budget.** Add a `HybridCore`-style split that allocates a total hidden budget across experts, so adding experts does not multiply the total parameter count. The current design has no such constraint.
- **Wire in the structured experts.** Replace the `nn.Linear` fallbacks for `sympletic`, `clifrotcom`, `lie` with the actual classes once `SymplecticLinear` is corrected.
- **Add `top_k` routing.** Only activate the top-k experts per input, with an auxiliary load-balancing loss to keep all experts used.
- **Unit-test each structured layer.** Verify `StiefelLinear` produces orthonormal columns, `LieExpLinear` is invertible, `SymplecticLinear` (after fix) satisfies `Wᵀ J W = J`.
- **Replace random routing.** Either document the shape-alignment trick or replace it with a learned projection per expert.
- **Rename `CliffordRotorComposition`** to `GivensRotationComposition`.

</details>

---

<details>
<summary><h2>8. Generic API — <code>DMO.py</code></h2></summary>

> 📁 **Where:** [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/DMO.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/DMO.py) · [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/ImplementedModels/NormalTrainingWithHeavyDataset.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/ImplementedModels/NormalTrainingWithHeavyDataset.py)

### *One object that turns config + data paths into a trained, saved, reloadable model.*

`DescriptiveModelObject` (DMO) is the top-level orchestrator. It is not a
library. It is the seam between my folder layout and the model family it
trains (`RKWixer`), and it exists so that a full
prep → train → save → predict cycle is **one object with one method per stage**.

Two example scripts in this folder show the object used end to end:

- `train&store_example.py` — full pipeline: pull coin data from MySQL,
  generate features, build DMO, train, save.
- `load&test_example.py` — reload a saved DMO and run a rolling test.
- `CoreTest.py` — bypasses DMO entirely and trains `RKWixer` directly on
  synthetic arrays. Use this if you want to see the model without the
  orchestration layer.

---

### The signature

A DMO is created from two dicts. Every key is flattened onto `self`, so
`self.window_size`, `self.hidden_size`, `self.batch_size`, etc. all exist as
direct attributes — there is no `.config` sub-object.

```python
DescriptiveModelObject(
    model_description: dict = default_general_model_description,
    data_design:       dict = default_data_design,
)
```

**`model_description` — every key the object accepts.**

```python
{
    # Required
    'model_name':               'tsmixer',      # only accepted value
    'memory_efficiency':        True,           # dfs passed as file paths, not arrays
    'epochs':                   350,
    'dedicated_epochs':         50,
    'batch_size':               64,
    'num_blocks':               4,              # TSMixer mixer depth
    'hidden_size':              96,
    'dropout':                  0.05,
    'random_state':             42,
    'learning_rate':            0.0005,

    # Optional — default None
    'custom_loss':              None,           # nn.Module; framework classes get validated, others warn
    'activation':               None,           # nn.Module; defaults to SiLU if None
    'optimizer_kwargs':         None,           # full nested dict passed to RKWixer
    'TrainLossLoggerToUse':     None,           # TrainLossHistory / TrainLossLogger / ContinuousTrainLossLogger

    # Classification head
    'use_classification':       False,
    'classification_threshold': 0.5,
    'classification_mode':      'unique',       # or 'threshold'

    # Hybrid mixer (MoE)
    'use_hybrid_mixer':         False,
    'hybrid_mixer_expert_list': None,           # 'all' or list of registry names

    # LWSAWSL layer ensembles at the two bookend projections
    'use_custom_fc_hist':       False,
    'custom_fc_hist_params':    None,           # list of registry strings and/or custom dicts
    'use_custom_fc_out':        False,
    'custom_fc_out_params':     None,

    'verbose':                  False,
}
```

**`data_design` — every key the object accepts.**

```python
{
    'window_size':               350,           # past timesteps per sample
    'output_chunk_size':         60,            # future timesteps per target
    'using_meta_features':       False,
    'sequential_output':         False,         # auto-set True for tsmixer unless using_custom_targets
    'scaling_method':            'robust',      # 'robust' | 'minmax' | 'yeo-johnson' | 'standard' | 'none'
    'scale_y_data':              True,          # auto-disabled for classification
    'step':                      'custom',      # int, or 'custom' = max(5, window_size // 10)
    'normalize_per_sample':      True,          # per-window normalization
    'show_data_analysis':        False,
    'target_columns':            ['close'],     # empty list when using_custom_targets
    'request_features_names_in_order': True,
    'all_features':              [],            # full ordered feature list
    'log_normalizing_features':  [...],         # subset normalized as log(x / x[0])
    'pct_normalizing_features':  [...],         # subset normalized as (x - x[0]) / x[0] * 100
    'features_to_drop':          ['timestamp'],
    'using_custom_targets':      False,
    'custom_y_targets_func':     None,          # callable(future_df, past_df) -> list
}
```

**Extra keys the object honors but does not declare by default.** If present
in either dict, they are stored on `self` and passed through to the training
call. Used in `train&store_example.py`:

```python
{
    'fallback_epochs':                         5000,
    'using_entropy':                           True,
    'ce_mask':                                 [bool, ...],      # per-target classification flags
    'custom_pre_normalize_mf_function':        None,
    'group_data_columns':                      ['coin', 'timeframe'],
    'meta_features_function':                  callable(window_df, first_row) -> list,
    'special_forward_values_for_custom_targets': {'n_ahead': int, 'm_ahead': str},
}
```

---

### Lifecycle

```python
dmo = DescriptiveModelObject(model_description, data_design)

# Train.  memory_efficiency=True  → dfs is a list of .csv / .npz file paths
#         memory_efficiency=False → dfs is a list of in-memory DataFrames
dmo.train(
    dfs,
    batch_dir="./processed_batches",
    origina_folder_with_dfs_to_erase="./train_batches",
    data_parallelism=False,
)

# Configure prediction input
dmo.store_predictions_samples(x_sample, mf_sample=None)                    # single
dmo.store_predictions_samples_for_batch_predicting(x_samples, mf_samples=None)  # batch

# Predict
preds  = dmo.predict()
preds  = dmo.predict_batch(batch_size=32, parallel=False, total_parallel=8)

# Persist
dmo.store_model_offline(path="./exports/", name="experiment_01")

# Reload
dmo = DescriptiveModelObject.load_model_and_scalers(path="./exports/", name="experiment_01")
preds = dmo.predict()
```

---

### What the two example files do

**`train&store_example.py`** — end-to-end training run.

1. Deletes and recreates the training folder.
2. Builds a `RangeGeometryLoss` and a three-phase `LinearCombinationofLosses`
   with a `HybridCEREGLoss` on top, plus a `LinearCombinationActivators`
   ensemble.
3. Fills `general_model_description` and `data_design` — the latter with
   `using_custom_targets=True` and `extract_future_range_targets` as the
   target function, which returns **6 regression targets + 3 classification
   targets** in one flat list. `ce_mask` tells the hybrid head which is which.
4. Pulls ADA/USDT minute data from MySQL, generates `BasicFeatures` on top,
   aggregates to 15-minute candles, writes `.csv` + `.npz` pairs.
5. Slices the training window, writes one CSV per (coin, timeframe), and
   calls `thisDMO.train(dfs_for_this_train, ...)` with the list of paths.
6. Saves with `thisDMO.store_model_offline(...)`.

**`load&test_example.py`** — reload and rolling test.

1. `DMO.DescriptiveModelObject.load_model_and_scalers(path, name)`.
2. Prints scaler shapes, model attributes, chunk lengths — a manual
   inspection of what was restored.
3. Rebuilds the same feature pipeline for a **different** set of timeframes.
4. Calls `TESTING_FUNCTIONS_COLLECTION.basic_test(...)` and appends the
   response to a CSV.

Together they show both ends: one script that produces the saved artifact,
one that consumes it.

---

### Validation at construction

`perform_incoming_init_params_validity()` runs at `__init__` and raises or
warns on:

| Condition | Action |
|---|---|
| `model_name` not `'tsmixer'` | **raise** `ValueError` |
| `sequential_output=False` while `using_custom_targets=False` | **warn** and auto-set `sequential_output=True` |
| `sequential_output=False` while `using_custom_targets=True` | **print** a warning, do not correct |
| `use_classification=True` with >1 target column | **raise** `ValueError` |
| `use_classification=True` with `scale_y_data=True` | **warn** and auto-disable scaling |
| `custom_loss` is not one of the framework loss classes | **warn** |
| `TrainLossLoggerToUse` is not one of the built-in loggers | **warn** |
| `scaling_method` not in `['robust','minmax','yeo-johnson','standard','none']` | **raise** `ValueError` |

### `__getattr__` — flow-order diagnostics

Accessing an attribute that has not been set yet raises `AttributeError` with
a message naming the stage that should have set it:

- `model` → *"`store_model` has not yet been called, usually this happens after training."*
- `scaling_obj` → *"…usually this happens after Data Preparation."*
- anything containing `_sample` → *"Sample/s for prediction has not yet been configured."*

---

### Disk format

`store_model_offline(path, name)` writes two files:

```
{name}_attributes.pkl        # every attribute except `model` that pickles cleanly
tsmixer__{name}.pth          # the trained model (Darts .save())
```

The attribute dict is built defensively: each attribute is trial-pickled, and
any that fails is skipped with a warning rather than aborting the save.
`model` is always skipped (it goes to the `.pth`).

`load_model_and_scalers(path, name)` reads the `.pkl`, splits it into the two
default dicts plus any extra keys, reconstructs a DMO, and loads the model
from the `.pth`. There is a NumPy RNG compatibility shim for checkpoints
pickled under older NumPy versions — without it, `RKWixer.load` fails on
legacy `.pth` files.

---

### Known rough edges

- The path arguments (`batch_dir`, `origina_folder_with_dfs_to_erase`) default
  to hardcoded `"D:/…"` paths when not passed. Intentional for my machine.
  Always pass explicit paths on any other system.
- `predict()` and `predict_batch()` reference `self.using_entropy`,
  `self.ce_mask`, `self.unique_values_for_each_target`, and
  `self.groupping_params`. These are not declared in either default dict, so
  they must be supplied by the user or come from a loaded attributes pickle.
- Everything that would normally be a logger is a `print()`. No `logging`
  module anywhere in the class.
- No type hints on the public methods.

It is coupled to my folder layout and not meant as a library. It exists so
the shape of a clean interface is visible if you want one. `CoreTest.py`
shows the `RKWixer` + hybrid MoE + custom loss + custom FC stack used end to
end **without** DMO, for the case where you want direct control.

</details>

---

<details>
<summary><h2>9. Loss Toolkit — <code>HybridCEREG.py</code>, <code>LCL.py</code>, and friends</h2></summary>

> 📁 **Where:** [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutTrainLoss/HybridCEREG.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutTrainLoss/HybridCEREG.py) · [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutTrainLoss/LCL.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutTrainLoss/LCL.py) · [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutTrainLoss/HedgeMasterLoss.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutTrainLoss/HedgeMasterLoss.py) · [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutTrainLoss/TradingTrainLoss.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutTrainLoss/TradingTrainLoss.py)

### *A registry of losses, a learnable mixture over them, and one hybrid loss that splits a single prediction tensor into a classification head and a regression head — with the regression core pluggable.*

Most of the losses in this folder exist because the target representation is
not a single scalar per sample. A sample from `train&store_example.py` carries
**9 targets**: 6 regression (`future_high`, `future_low`, `range_width`,
`time_in_inner`, `skew`, `vol_ratio`) and 3 classification (`mode_bucket`,
`vol_regime`, `breakout`). A single `nn.MSELoss` cannot handle that. A single
`nn.CrossEntropyLoss` cannot either. `HybridCEREG.HybridLoss` can, and it lets
you swap the regression half without touching the class.

---

### The composition

Three layers, each usable on its own:

```
GenericLossesCollection.py    →  a dict of loss name → loss function
LCL.LinearCombinationofLosses →  instantiate N losses by name, learn a
                                 softmax weight over them, train the weights
HybridCEREG.HybridLoss        →  split a flat prediction tensor into
                                 per-target slices; CE for classification,
                                 <pluggable regression loss> for regression
```

In `train&store_example.py` they compose like this:

```python
from ...RangeGeometryLoss import RangeGeometryLoss
from ...LCL import LinearCombinationofLosses

geometry_loss = RangeGeometryLoss()                  # any regression loss

ce_mask = [False, False, False, False, False, False,   # 6 regression targets
           True,  True,  True]                          # 3 classification targets

train_loss = LinearCombinationofLosses(
    list_of_losses=['HybridCEREGLoss'],
    params={'phases': 3,
            'percentage_of_all_epochs_for_each_phase': [0.3, 0.3, 0.4],
            'params_of_phases': [(1.0, 1.0, 1.0),
                                 (0.9, 1.1, 1.3),
                                 (0.75, 1.5, 2.0)]},
    dedicated_epochs=2500,
    params_for_each_loss=[{
        'ce_mask': ce_mask,
        'regression_loss': geometry_loss,
    }],
)
```

`LCL` wraps a single loss here, but the same machinery handles five. The
`params_of_phases` list is a three-stage reward/penalty schedule that LCL
applies across training epochs.

---

### What `HybridLoss` actually does

```python
HybridLoss(ce_mask, unique_value_lists, regression_loss=None,
           focal_gamma=2.0, entropy_alpha=0.001)
```

**`_split_flat_prediction(pred)`** walks `ce_mask` and partitions the last
dimension of the prediction tensor. Each `True` position consumes
`len(unique_value_lists[ce_i])` slots; each `False` position consumes 1.
The result is a list of per-target tensors, one for each target the model
was asked to produce.

**CE targets** go through three stacked operations:

1. **Cross-entropy** with optional per-class weights derived from
   `frequency_lists` (inverse-frequency normalized — `set_ce_mask_and_values`).
2. **Focal weighting**: `(1 - pt) ** focal_gamma` multiplied onto the CE
   loss, so hard examples dominate once the easy ones are solved.
3. **Entropy regularization**: `-(p log p).sum()` subtracted from the loss
   with weight `entropy_alpha`. This is what keeps a classification head
   from saturating into a corner during the first few thousand steps.

**Regression targets** are stacked into `(B, T, D)` and passed to
`self.reg_loss`, which is **whatever was passed to the constructor**:

```python
self.reg_loss = regression_loss if regression_loss is not None else nn.MSELoss(reduction='none')
```

That one line is the design decision worth noting. `RangeGeometryLoss`,
`TradingDirectionLoss`, or a bare `nn.MSELoss` all plug in without
modifying `HybridLoss`. The hybrid handles the multi-head bookkeeping; the
regression loss handles the regression geometry.

**Aggregation**: `final = ce_total + reg_loss`, reduced per the caller's
`reduction`. The two halves are unweighted by default — if you want
`alpha * CE + beta * REG`, put that weighting inside the regression loss or
wrap the whole thing in `LCL`.

---

### Techniques worth naming

| Technique | Where | One line |
|---|---|---|
| Per-target CE/regression split | `HybridLoss._split_flat_prediction` | One head, N targets, `ce_mask` decides routing |
| Pluggable regression core | `HybridLoss.__init__(regression_loss=...)` | Any `nn.Module` with the right forward signature |
| Focal weighting | `HybridLoss._compute_per_target_losses` | `(1 − pₜ)^γ` on the CE, γ a constructor arg |
| Entropy regularization | same | `−(p log p).sum()` subtracted, α-tunable |
| Inverse-frequency class weights | `HybridLoss.set_ce_mask_and_values` | `1/count`, normalized, applied via `F.cross_entropy(weight=...)` |
| Learnable mixture over losses | `LCL.LinearCombinationofLosses` | `weights = nn.Parameter(zeros(N))`, `softmax` over `N` losses |
| Phase schedule | `LCL`, `TradingDirectionLoss` | `warmup / medium / harsh` over `dedicated_epochs` |
| Sign-aware multipliers | `TradingDirectionLoss` | `sign(y_pred) != sign(y_true)` → `strong_penalty` |
| Geometry coherence | `RangeGeometryLoss` | `relu(low_pred − high_pred)` + width consistency |
| Sample weighting by target density | `TrainLossWeighting.compute_sample_weights` | Equalizes total weight per histogram bin |

---

### Do domain-specific losses actually help?

Yes. This is not a stylistic choice — it is the difference between optimizing
the wrong objective and a right one.

A plain `nn.MSELoss` makes the model converge to the **conditional mean** of
the target distribution. A plain `nn.L1Loss` makes it converge to the
**conditional median**. `QuantileLoss` makes it converge to a chosen
quantile. `FocalLoss` shifts gradient mass toward misclassified examples.
Every loss function is a different objective, and different objectives
produce different functions at convergence.

For a directional trading problem, the objective is not "predict close
price." The objective is "make decisions that improve risk-adjusted PnL."
That objective is not differentiable, so it has to be **surrogated**. MSE is
the laziest surrogate: it treats a small error in the wrong direction the
same as a small error in the right direction. A domain loss does not.

`TradingDirectionLoss` is the clearest example in this folder. Predictions
with the **opposite sign** to the truth get their squared error multiplied by
`strong_penalty` instead of `reward`. In the warmup phase that is 1.0 vs 1.0
— no difference. In the harsh phase it is 2.0 vs 0.75 — a wrong-direction
error is 2.67× as expensive as a right-direction one. The model is not being
told to predict close; it is being told to **predict in the right direction
first, magnitude second**.

`RangeGeometryLoss` does the same for range targets. It decomposes each
sample into `(high, low, width, time_in_inner, skew, vol_ratio)` and applies
a directional penalty only to `high` and `low`, plus a soft coherence term
that punishes `low_p > high_p`. A raw MSE on the same six numbers would
allow the model to predict a low above the high as long as the squared error
stayed small.

The three-phase schedule (`warmup → medium → harsh`) is the same idea applied
over time. Early epochs are forgiving — the model is allowed to explore
shapes. Later epochs are strict — the model is punished for the failures that
matter at inference. This is not a different loss; it is a different *phase*
of the same loss.

**Summary of the argument.** A loss is not a neutral measuring stick. It is
the objective. If the objective does not match the deployment target, the
model will converge to a solution that minimizes the wrong thing. Custom
losses exist because the deployment target for this framework — directional
positions on crypto futures — is not the same as the deployment target for
image classification or machine translation.

---

### Files in this folder

| File | Role | Load-bearing? |
|---|---|---|
| `HybridCEREG.py` | CE + focal + entropy + pluggable regression, in one loss | **Yes.** Used in every training run with mixed targets. |
| `LCL.py` | Registry of ~30 losses, learnable softmax mixture, phase schedule | **Yes.** The top-level loss in `train&store_example.py`. |
| `GenericLossesCollection.py` | Loss name → function dict; relative-error / log-cosh / SMAPE / etc. | **Yes.** Referenced by LCL. |
| `RangeGeometryLoss.py` | Domain loss for the 6 regression targets | **Domain.** Only useful if your target layout matches `train&store_example.py`. |
| `TradingTrainLoss.py` | Sign-aware weighted MSE + phase schedule | **Domain.** The cleanest example of a direction-aware loss. |
| `TrainLossWeighting.py` | Bin-balanced sample weights | **Infrastructure.** Optional. |

The last three are **domain or infrastructure helpers**. They are not
required to train the models in this repo — `HybridLoss` + `RangeGeometryLoss`
alone reproduces the `train&store_example.py` configuration. `TradingTrainLoss`
is kept as a compact reference for the direction-aware idea; `TrainLossWeighting`
is kept because imbalanced regression targets are a recurring problem in
financial data.

---

### Known rough edges

- **`HybridLoss` ignores `reduction='none'`.** The `else` branch at the end
  of `_compute_per_target_losses` returns `.sum()` — a scalar — regardless
  of what the caller asked for. Only `'mean'` and `'sum'` behave as
  documented.
- **Float equality on class labels.** `_compute_per_target_losses` uses
  `idx_true[true_t == v] = idx`, an exact float comparison. This works
  because `unique_value_lists` and the true targets come from the same
  integer source, but it will silently drop samples if a target ever arrives
  as a rounded float that does not match a listed value.
- **`LCL` swallows exceptions.** `loss.sped_up_version(...)` is wrapped in
  `try / except`. A real bug inside a loss's fast path falls back to the
  slow path silently. Fine for production, dangerous during development.
- **`TrainLossWeighting.compute_sample_weights` has a dead loop.** The first
  `for i in range(n_samples)` computes `sample_weights[i]` and the second
  loop overwrites it. Delete the first loop.
- **Target order mismatch between the label function and `RangeGeometryLoss`.**
  `extract_future_range_targets` returns the 6 regression targets in the
  order `(future_high, future_low, range_width, time_in_inner, skew, vol_ratio)`,
  but `RangeGeometryLoss` unpacks them as `(high, low, width, skew, time_in_inner, vol_ratio)`.
  Positions 3 and 4 are swapped. The magnitude terms still train (both
  quantities are in `[0, 1]`), but the direction-sign logic and the
  width-coherence term are applied to the wrong variables. Fix by reordering
  the return dict in the label function, or by reordering the unpacking in
  `RangeGeometryLoss`.

</details>


---

<details>
<summary><h2>10. Data Extraction and Formatting</h2></summary>

> 📁 **Where:** [`Futures_Statistics/Clients/TradesDownloaderCustom.py`](Futures_Statistics/Clients/TradesDownloaderCustom.py) · [`Futures_Statistics/Clients/OrderBookDownloaderCustom.py`](Futures_Statistics/Clients/OrderBookDownloaderCustom.py) · [`Futures_Statistics/Clients/PremiumIndicesDownloaderCustom.py`](Futures_Statistics/Clients/PremiumIndicesDownloaderCustom.py) · [`Futures_Statistics/Clients/TradesOrderBookDownloader.py`](Futures_Statistics/Clients/TradesOrderBookDownloader.py) · [`Futures_Statistics/Clients/special_features.py`](Futures_Statistics/Clients/special_features.py) · [`Futures_Statistics/Clients/MySQL_DB_FUNCTIONS_COLLECTION.py`](Futures_Statistics/Clients/MySQL_DB_FUNCTIONS_COLLECTION.py)

### *Everything upstream of `DataPreparation`. Five downloaders, one live API scraper, and one file (`MySQL_DB_FUNCTIONS_COLLECTION.py`) that orchestrates loading, merging, and resampling.*

The DataPreparation / BigDataShuffler pipeline (§1, §2) assumes clean per-timeframe DataFrames with continuous timestamps. This section is where those come from.

---

### The five downloaders

All four archive downloaders share the same pattern: monthly Binance archives when the range contains a full month, daily archives for the partial days at both ends. Every URL is a variant of `data.binance.vision/data/futures/um/{monthly|daily}/{type}/{coin}/...`.

| File | Source | What it fetches | Notes |
|---|---|---|---|
| `TradesDownloaderCustom.py` | Binance archive `trades/` | Every taker trade: price, qty, buyer-maker flag | Aggregates to per-timeframe `long_volume`, `short_volume`, `trade_imbalance`, VWAP, OHLC |
| `OrderBookDownloaderCustom.py` | Binance archive `bookDepth/` | Depth snapshots at fixed % offsets from mid | Produces `depth_mean_{N}p` for N ∈ {−5..5}, plus `depth_imbalance` |
| `PremiumIndicesDownloaderCustom.py` | Binance archive `premiumIndexKlines/` | Perp premium index klines | Standard OHLCV + taker buy volume |
| `TradesOrderBookDownloader.py` | `npx binance-fetch` CLI | Same trades data via npm tool | Alternative path, less maintained |
| `special_features.py` | Binance live API + Glassnode | Live 1m klines with derived features; 8h funding; daily on-chain | Different acquisition pattern — HTTP polling, not archives |

**Signatures:**

```python
# TradesDownloaderCustom / OrderBookDownloaderCustom / PremiumIndicesDownloaderCustom
calculate_steps(start_date, end_date, use_monthly, download_dir, coin)  # -> list of (type, id, url, local_zip)
download_and_unzip_steps(steps, download_dir, separate_storage_path=None)
aggregate_and_cleanup_orderbook_depth(csv_file_list, aggregate_timeframe, agg_csv_path, stored_where, chunk_size=10**6)
aggregate_and_cleanup_premiumindices_depth(csv_file_list, aggregate_timeframe, agg_csv_path, stored_where, chunk_size=10**6)
aggregate_and_cleanup(csv_file_list, aggregate_timeframe, agg_csv_path, stored_where, temp_dir, chunk_size=10**6)   # trades

# special_features
download_binance_klines(symbol, interval, start, end)    # -> features df, raw OHLCV dropped
download_binance_funding(symbol, start, end)             # -> fundingRate + markPrice, 8h
download_all(symbol, start, end, save_dir)               # orchestrator for the two above
```

Each of the three archive downloaders has a module-level flag `part = 'download' | 'aggregate'`. The two-phase split exists because on Windows, Python does not always see files written by a previous process until it terminates. **Two runs are more reliable than one.**

**Zero-dominance reporting.** After every aggregation, `count_all_zero_rows` reports what fraction of the output is synthetic (rows inserted by `fix_time_jumps_in_saved_csv` to fill time gaps). This is the single strongest engineering habit in the folder. Fill-gaps-silently is how you train a model to predict zeros.

---

### `MySQL_DB_FUNCTIONS_COLLECTION.py` --**Specific Dataset**

This is the file every training and testing script imports. It is not a downloader — it is the **merge and resample layer** between the downloaders and DataPreparation.

**Three functions matter. The rest of the file is data access and caching infrastructure you can ignore.**

#### The one you want: `get_coin_data_advanced`

```python
get_coin_data_advanced(
    coin,                      # e.g. 'ADA/USDT'
    start_date, end_date,      # strings
    aggregate_timeframe='1h',  # e.g. '1min', '15min', '1h', '4h'
    aggregate_from_back=False, # True → align resample bins to the end of the data
)
```

Loads and merges **six sources** on a common 1-minute timestamp index, then resamples to the target timeframe:

```
OHLCV (from DB → CSV → ccxt live)         base index
Aggregated_Trades/{coin}_...              volume, trade_count, long/short_volume, long/short_count, VWAP
Aggregated_OrderBookDepths/{coin}_...     depth_mean_{N}p, depth_imbalance
Aggregated_PremiumIndices/{coin}_...      open/high/low/close_premium (×100)
ExtraFeatures/{coin}_klines_features_1m   cvd, net_volume, aggression_ratio, log_ret, hl_range, vol_logret_1h
ExtraFeatures/{coin}_funding_8h           fundingRate, markPrice (ffilled to 1m)
```

Every merge is `how='left'` on the timestamp index. The OHLCV 1-minute index is ground truth. Two transforms happen during the merge: the OHLCV OHLC columns are **dropped** (replaced by the trades-aggregated OHLC, which is more granular), and the OHLCV `volume` is replaced by the trades `total_volume`.

This is the function to call if you want a fully-merged, feature-rich per-coin DataFrame.

#### The one you'll also want: `aggregate_df_agg`

```python
aggregate_df_agg(
    df_agg,                        # DataFrame indexed by timestamp
    aggregate_timeframe='1h',
    aggregate_from_back=False,
    additional_aggs=None,          # dict overriding per-column rules
)
```


### Replace these paths before running anything

Every downloader and every consumer hardcodes absolute paths. On any machine but the author's, these fail:

| Where | Path | What it should be |
|---|---|---|
| `MySQL_DB_FUNCTIONS_COLLECTION.py` | `general_folder = 'E:/special/stored_data'` | env var or config |
| Same file | `db_config` hardcoded MySQL credentials | env var |
| Same file | `batch_dir="D:/processed_batches"`, `origina_folder_with_dfs_to_erase="D:/train_batches"` | env var |
| `TradesDownloaderCustom.py` | `download_dir = f'E:/BinanceData/CryptoTrades/Futures/{coin}'` | env var |
| `OrderBookDownloaderCustom.py` | `download_dir = f"E:/BinanceData/CryptoOderbookDepths/Futures/{coin}"` | env var |
| `PremiumIndicesDownloaderCustom.py` | `agg_csv_path = r"C:\Users\james\..."` | env var |
| `special_features.py` | `save_dir = "/tpm_data_Get_to_Stored_data"` | env var |

</details>


---

<details>
<summary><h2>11. Old README.md Version **Ignore!**</h2></summary>
# Here lie all my Python skills — from the days I used to research, back in 2024

This repository is a **research tool**, not a product. It is large (~110k lines of Python) and, honestly, **chaotic** — it grew while I was teaching myself deep learning for financial time series, building and breaking things fast. Folder names like `MODELS_FROM_MY_GRANDPAS_BASEMENT` are jokes I never cleaned up.

I am **not** asking you to read all of it. This README is a **map**: it points only at the engineering I am proud of and that shows a specific, transferable skill. Each section is collapsible — open what interests you.

> **What this demonstrates:** out-of-core data engineering, a config-driven model framework over a messy codebase, deep customization of PyTorch / Lightning / Darts internals, memory- and GPU-aware training, multi-task (classification + regression) learning, and a hand-written library of advanced and **geometric / manifold-constrained** neural layers.

Paths below are shortened; the real base is `Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/` (abbreviated **`…/MGB/`**).

---

## Data engineering

<details>
<summary><b>1 · Multi-exchange data download (Binance, Bybit, MEXC)</b></summary>

**Where:** [`Futures_Statistics/Clients/`](Futures_Statistics/Clients/)

Exchange clients and downloaders behind one interface: `binance_Client.py`, `BYBIT_Client.py`, `MXC_Client.py` (+ a Selenium client for endpoints without a clean API), purpose-built `TradesDownloaderCustom.py` / `OrderBookDownloaderCustom.py` / `PremiumIndicesDownloaderCustom.py`, a shared `GeneralClientInterface.py` with typed `ClientReturnTypes.py`, and a `MySQL_DB_FUNCTIONS_COLLECTION.py` persistence layer.

**Skill:** consuming real, inconsistent third-party APIs; pulling large trade/order-book histories; normalizing them into a database.

> ⚠️ Configure your own keys via environment/local config. **Never commit credentials.**

</details>

<details>
<summary><b>2 · Out-of-core shuffler — shuffling datasets larger than RAM</b></summary>

**Where:** [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutShuffling/BigDataShuffler.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutShuffling/BigDataShuffler.py)

Shuffles data that does **not fit in memory**, chunk-by-chunk on disk — and **measures how well it shuffled**: `normalized_avg_displacement`, `spearman_randomness`, `kendall_tau_randomness`, plus `sign_arrays` which stamps every sample with a global index signature so shuffle quality can be audited afterwards across `x`, `y`, and metadata together.

**Skill:** out-of-core data handling and the discipline to *verify* an operation instead of trusting it.

</details>

<details>
<summary><b>3 · Data preparation pipeline</b></summary>

**Where:** [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/DataPreparation.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/DataPreparation.py) (~3.5k lines)

Raw data → model-ready tensors: feature construction, windowing, scaling (robust / min-max / Yeo-Johnson), continuous **and** categorical target encoding, and serialization to the on-disk format the training loop streams from.

**Skill:** the unglamorous, decisive 80% of ML — reproducible data prep.

</details>

## Frameworks I built

<details>
<summary><b>4 · GREM — a custom case-based prediction engine with its own file format ⭐</b></summary>

**Where:** [`Futures_Statistics/random/G_R_E_M_editor.py`](Futures_Statistics/random/G_R_E_M_editor.py) (~1.1k lines) · [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/GREM.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/GREM.py) · [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/GREM_INTERFACE.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/GREM_INTERFACE.py)

A from-scratch **associative / case-based model**. It stores windows of features as *keys* mapped to outcome *parameters*, then predicts by **nearest-neighbour retrieval** (`scipy` `KDTree`, euclidean distance, Pearson correlation). It has its **own serialization format** (`.grem`) with a `GremFile` (`create` / `save` / load), and windows are normalized relative to their first row so patterns are scale-invariant.

Built on top of it: **GREM "factories"** ([`Futures_Statistics/NN/OurGOOD_CUSTOM_STUFF/GREM_BREAD_AND_CAKE_FACTORIES/`](Futures_Statistics/NN/OurGOOD_CUSTOM_STUFF/GREM_BREAD_AND_CAKE_FACTORIES/)) that build many GREM models in parallel (`concurrent.futures`) over feature/parameter combinations.

**Skill:** designing a non-neural learning algorithm end to end — data model, retrieval, a persistent file format, and a parallel builder — not just calling a library.

</details>

<details>
<summary><b>5 · DMO — a declarative, model-agnostic orchestrator (one config → any model)</b></summary>

**Where:** [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/DMO.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/DMO.py) · examples: `train&store_example.py`, `load&test_example.py`

A single `model_description` dict fully specifies a run — model type, epochs, batch size, architecture size, dropout, learning rate, optimizer (nested kwargs), custom loss, classification-vs-regression mode, hybrid-mixer toggle, memory-efficiency — and DMO builds, trains, saves and reloads it. `decode_model_output` turns raw tensors back into human-readable predictions (regression **and** categorical heads). Serialization handles model + scalers + metadata together (`pickle`/`joblib`/`zip`).

**Skill:** turning a pile of scripts into a **framework** — a clean, reusable, declarative interface over a zoo of models.

</details>

## Training internals — bending the libraries

<details>
<summary><b>6 · RKWixer / TSMixer "overwrites" — extending Darts & Lightning without forking</b></summary>

**Where:** [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/ImplementedModels/RKWixer/`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/ImplementedModels/RKWixer/) — `RKWixerApi.py`, `Core/RKWixerTSMixerWrappers.py`

`PLForecastingModuleCustomOptimizer` overrides `__getattr__` / `__getattribute__` to **swap custom methods onto the Lightning module at runtime** (`_custom_training_step`, `_custom_on_train_epoch_start/end`, `predict_step`, `configure_optimizers`); an `io_processor` decorator reshapes `forward` I/O transparently; optimizers are built per-parameter-group by name.

**Skill:** reading a large third-party library's internals and extending them cleanly.

</details>

<details>
<summary><b>7 · Memory-efficient, GPU-aware training (real-time chunk sizing)</b></summary>

**Where:** `RKWixerApi.py` → `train_core_memory_efficient(...)`, `load_pickles_to_gpu_chunk(..., target_gpu_util=0.5)`

Streams pickled chunks to the GPU and **sizes each chunk to a target GPU utilization at runtime** instead of a fixed batch size that OOMs or wastes the card; `sanitize_batch` / `move_to_device` keep transfers safe. Because Darts doesn't support 16-bit, there's a **hand-written mixed-precision (AMP) training loop** using `autocast` + `GradScaler`.

**Skill:** training big on limited hardware — adapting to the machine you actually have; mixed-precision training from scratch.

</details>

<details>
<summary><b>8 · Parallel / ensemble inference</b></summary>

**Where:** `RKWixerApi.py` → `predict_parallel(...)`, `predict_batch(...)`, `predict(...)`

Splits a large prediction workload across cores/models and recombines it — one API that scales from a single model to an ensemble without changing the caller.

**Skill:** parallelism for throughput; interface design that hides the complexity.

</details>

<details>
<summary><b>9 · Whole-network layer replacement</b></summary>

**Where:** `…/MGB/Utilities/deep_replace.py` → `replace_linear_with_universal` · [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutCoreLogics/LinearWeightedSumAndAdditiveWeightedSumOfLayers.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutCoreLogics/LinearWeightedSumAndAdditiveWeightedSumOfLayers.py)

Recursively walks an `nn.Module` tree and **swaps every `Linear` (or other) layer** for a custom universal layer — retrofitting a library-defined architecture with my own layer behavior without rewriting the model.

**Skill:** metaprogramming over PyTorch module graphs; surgical whole-network modification.

</details>

## The architecture library (hand-written layers)

<details>
<summary><b>10 · Geometric &amp; manifold-constrained layers ⭐⭐</b></summary>

**Where:** [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutCoreLogics/ReadyLayers/`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutCoreLogics/ReadyLayers/)

Neural layers constrained to lie on mathematical manifolds / groups — my own implementations with docstrings:

- **`LieExpLinear`** — weight = `matrix_exp(A)`, guaranteeing an invertible, non-singular transform (true inverse via `exp(-A)`).
- **`KoopmanLinear`** — Koopman-operator style: lift → linear dynamics → project.
- **`StiefelLinear`**, **`GrassmannLinear`**, **`SymplecticLinear`** — layers restricted to the Stiefel / Grassmann / symplectic manifolds.
- **`CliffordRotorComposition`** — Clifford-algebra rotor composition.
- Companions in `AboutCoreLogics/`: `ComplexLayer.py`, `MoebiusLayer.py`, `NeuralODEAttempt.py`, `Uncertainty.py`, `ShapeAdapter.py`, `SWIGLU.py`.

**Skill:** graduate-level geometric deep learning — encoding hard mathematical structure directly into trainable layers.

</details>

<details>
<summary><b>11 · Mixture-of-Experts over state-space models</b></summary>

**Where:** `…/MGB/Utilities/AboutCoreLogics/` → `mamba.py` (`MambaExpert`), `S4.py` (`S4Expert`), `HybridCoreMixer.py`, `StableMoEOptimizerforHybridMixerCore.py`, `ReadyModelsCores/xLSTM.py`

A Mixture-of-Experts where the experts are modern **sequence models** — Mamba (SSM), S4, xLSTM — combined by a hybrid mixer, trained with a custom `StableMoEScaleOptimizer` (wraps a base optimizer, warmup + per-expert LR scaling).

**Skill:** composing SOTA sequence architectures into a trainable MoE with a bespoke optimizer.

> Mamba / S4 build on external packages (`mamba_ssm`, the official S4 repo under `other_research_repos/`); the **expert wrappers, mixer and optimizer are mine**.

</details>

<details>
<summary><b>12 · State-space &amp; Kalman-filter models</b></summary>

**Where:** [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/NKFSSM.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/NKFSSM.py) · `BASIC_KF.py` · `UKFSSM.py` · `MarkovChainsModel.py` · `RegimeShifts.py`

A neural **Kalman-filter state-space model** (`NKFSSM`), a basic Kalman filter, an **unscented** KF variant, plus Markov-chain and regime-shift models.

**Skill:** classical filtering / probabilistic state estimation fused with neural nets.

</details>

## Loss functions & training utilities

<details>
<summary><b>13 · Cross-entropy and regression in one model (hybrid loss)</b></summary>

**Where:** [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutTrainLoss/HybridCEREG.py`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutTrainLoss/HybridCEREG.py) → `HybridLoss`

One loss training **classification and regression targets simultaneously**: a `ce_mask` marks categorical vs. continuous output columns, applying focal-weighted `CrossEntropyLoss` (`focal_gamma`) to the former and a configurable regression loss to the latter, plus an entropy regularizer (`entropy_alpha`).

**Skill:** multi-task learning; mixed-type prediction heads; focal loss for imbalance.

</details>

<details>
<summary><b>14 · Custom losses, optimizers, activations, callbacks</b></summary>

- **Losses:** [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutTrainLoss/`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutTrainLoss/) — `GenericLossesCollection`, `TrainLossWeighting`, `RangeGeometryLoss`, `LCL`.
- **Optimizers:** flexible per-group construction in `configure_optimizers`; `StableMoEScaleOptimizer` (§11).
- **Activations:** [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutActivations/`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Utilities/AboutActivations/) — `ActivationsCollection`, `CompositeActivation`.
- **Callbacks & logging:** `…/AboutCallbacks/` (`CallbacksCollection`, `LossCallbacks`, `GPUUsageCallbacks`), `…/AboutLogging/TrainLoggers.py`.

**Skill:** custom `nn.Module` layers, differentiable losses, and training infrastructure from scratch.

</details>

<details>
<summary><b>15 · Model analysis &amp; capacity auditing</b></summary>

**Where:** `…/MGB/Utilities/ModelAnalysis.py` · `AUDIT_MODEL_CAPACITY.py` · `…/MGB/HPA.py` · robustness helpers `check_nan_inf`, `sanitize_batch`, `cleanup_stored_files`

Tools to inspect model capacity / parameter counts and guard training against NaNs/Infs and stale artifacts.

**Skill:** treating models as things to *measure and audit*, not just run.

</details>

## Numerical methods & reinforcement learning

<details>
<summary><b>16 · Numerical methods &amp; quantitative finance ⭐</b></summary>

**Where:** [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Features/Quant/`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Features/Quant/)

Hand-written numerical mathematics: a **Crank–Nicolson finite-difference PDE solver** (`CrankNikolson.py`), a **Black–Scholes** option-pricing module (`BlackScholesModule.py`), a **4th-order Runge–Kutta** integrator (`RK4.py`), and `QuantFeatures.py`.

**Skill:** implementing real numerical methods (PDE / ODE solvers, option pricing) from the maths up — transferable to any simulation-heavy domain, not just finance.

</details>

<details>
<summary><b>17 · Reinforcement learning</b></summary>

**Where:** [`Futures_Statistics/NN/OurGOOD_CUSTOM_STUFF/DeepQLearning.py`](Futures_Statistics/NN/OurGOOD_CUSTOM_STUFF/DeepQLearning.py)

A Deep Q-Learning implementation for sequential decision-making.

**Skill:** value-based reinforcement learning.

</details>

## Feature engineering

<details>
<summary><b>18 · Feature-engineering library</b></summary>

**Where:** [`Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Features/`](Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/Features/) (`BasicFeatures.py`, `Features/Quant/QuantFeatures.py`, `AlmostNormal/`) · `…/MGB/features_function.py`

Reusable feature transforms over time-series windows, plus a feature-correlation test (`FEATURES_CORRELATION_TEST.py`) to prune redundant features.

**Skill:** building and *selecting* features, not just throwing raw data at a model.

</details>

---

### How to read this repo
- The engineering worth seeing lives under **`…/MGB/`** (yes, the folder is really named that) and `Futures_Statistics/Clients/`.
- Ignore anything named `*OldStuff*`, `to_delete_later_*`, `*_random_s*`, or with a joke name — graveyard files kept for history.
- Trading **strategies** are deliberately **not** showcased here; this README is about the engineering and ML machinery.
- This is research code: expect dead ends and half-experiments. The sections above are the parts I stand behind.

> **Vendored for reference (not mine):** `other_research_repos/` (S4, GRU-D, Informer) — code I studied and wrapped; I don't claim the originals.

</details>

