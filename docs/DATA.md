# Data

This repository redistributes **code, trained weights and model assets**. It
does **not** redistribute the hindcast targets, and it needs no private data to
sample.

## 1. Model assets (`assets.tar.gz`)

`python -m waveflow setup --weights` downloads 22.1 MB and extracts it at
the repository root. It restores everything the checkpoints need besides the
weights:

| Path | Content |
|---|---|
| `data/hindcast/hk_coordinates.npy` | Hong Kong mesh, 7,788 nodes, `(lat, lon)` |
| `data/hindcast/hk_clusters_512.npz` | 512 patches × 16 nodes, labels + centres |
| `data/hindcast/wave_data_stats.json` | Hong Kong normalization statistics |
| `data/global_hindcast/global_coordinates.npy` | global mesh, 651,652 nodes |
| `data/global_hindcast/global_clusters_2048.npz` | 2,048 patches × 319 points |
| `data/global_hindcast/statistics_4var.json` | global four-variable statistics |
| `data/global_hindcast/statistics.json` | legacy single-variable statistics |
| `data/global_hindcast/ocean_boundary_wkb.npz` | ocean boundary geometry |
| `data/era5/era5_statistics{,_global}.json` | ERA5 normalization statistics |

The normalization values are listed at the end of this file.

## 1b. Hong Kong overtopping assets (in the repository)

The overtopping feature ships its small tables inside the package, so `setup`
is not needed for `waveflow overtopping --demo`:

| Path | Size | Content |
|---|---|---|
| `waveflow/data/hk_overtopping_segments.npz` | ≈150 kB | 7,239 coastline segments with geometry, defence type, seaward normal, driving node, crest freeboard and toe depth (1,215 engineered) |
| `waveflow/data/hk_overtopping_demo_ragasa.npz` | ≈83 kB | Ragasa 2025 peak product: overtopping index, per-segment q quantiles and ensemble-mean Hs on the 7,788 nodes |
| `waveflow/data/hk_overtopping_hko_ragasa.json` | 2 kB | HKO flooding reports and tide-gauge maxima of the event |
| `waveflow/data/hk_coordinates.npy` | 61 kB | Hong Kong mesh coordinates (same 7,788 nodes as the samples) |
| `waveflow/data/hk_overtopping_basemap.webp` | 480 kB | Fig. 6b basemap: downsampled LandsD orthophoto (DATA.GOV.HK, acknowledgement required) |
| `waveflow/data/hk_overtopping_inset_b{1,2,3}.webp` | ≈160 kB | Street-scale crops for the three insets |

Provenance and licences (OSM ODbL, LandsD DTM/SpotHeight, HKO reports) are in
[`docs/THIRD_PARTY.md`](THIRD_PARTY.md); the method is in
[`docs/OVERTAPPING.md`](OVERTAPPING.md).


## 2. Atmospheric forcing (public)

| Source | Use | Access |
|---|---|---|
| ERA5 reanalysis, 0.25°, 3 surface variables (`u10`, `v10`, `msl`) | default inference forcing | WeatherBench2 `gs://weatherbench2/datasets/era5/1959-2023_01_10-full_37-1h-0p25deg-chunk-1.zarr`, anonymous GCS access |
| IFS ENS, 0.25°, 10 members | forecast emulation (`--ens-members`) | WeatherBench2 `gs://weatherbench2/datasets/ifs_ens/2018-2022-1440x721.zarr`, anonymous GCS access |

The CLI fetches and caches these fields on demand under `data/era5/wb2/` and
`data/ifs/wb2_ens/`. ERA5 is Copernicus data (Copernicus licence, attribution);
WeatherBench2 is distributed under CC BY 4.0.

## 3. Hindcast targets (not redistributed)

The Hong Kong and global wave/water-level hindcasts are third-party products.
They were used to train the released models; **sampling does not read them**.
The CLI writes zero-valued anchor files instead, because the sampler consumes
only the timestamp and the atmosphere.

If you have your own hindcast and want to evaluate the model, the layout the
code expects is:

- Hong Kong: `data/hindcast/processed_npz/wave_<YYYYMMDDTHH>.npz` with keys
  `hs`, `tp`, `dm`, `elev`, each `(7788,)`.
- Global four-variable: `data/global_hindcast/npy_files_daily_4var/<yyyy>/global_hindcast_<yyyymmdd>.npy`,
  shape `(8, 651652, 4)`.

Model outputs are plain `.npz` files (see `INFERENCE.md`), so any evaluation
toolchain can read them without this repository.

## Normalization statistics

The checkpoints expect the normalization used in training; the values ship
in `assets.tar.gz` and are reproduced here so they can be reused without
reading a checkpoint.

## Formula

| Variable | Transform |
|---|---|
| `hs`, `tp` | `(log1p(x) - log_mean) / log_std` |
| `dm` (mean direction) | `sin(deg * pi / 180)`, `cos(deg * pi / 180)` |
| `elev` | `(x - mean) / std` |
| ERA5 `u10`, `v10`, `msl` | min-max to `[-1, 1]`: `2 * (x - min) / (max - min) - 1` |

## Global four-variable model (`waveflow-global-4var-ep200.pt`)

File: `data/global_hindcast/statistics_4var.json`

| Field | Value |
|---|---|
| `hs_log_mean` | `0.6473872694388713` |
| `hs_log_std` | `0.4709545400605686` |
| `tp_log_mean` | `1.7516102144848213` |
| `tp_log_std` | `0.5462238820847745` |
| `elev_mean` | `5.8602038639777195e-05` |
| `elev_std` | `0.10928607851676901` |

ERA5 normalization for this model uses
`data/era5/era5_statistics_global.json` (same global min/max as above).

## Hong Kong four-variable model (`waveflow-hk-4var-ep50.pt`)

Files:

- `data/hindcast/wave_data_stats.json`
- `data/era5/era5_statistics.json`

| Field | Value |
|---|---|
| `hs_log_mean` | `0.36917033791542053` |
| `hs_log_std` | `0.27505195140838623` |
| `tp_log_mean` | `1.7348815202713013` |
| `tp_log_std` | `0.47826823592185974` |
| `elev_mean` | `0.10890812124655987` |
| `elev_std` | `0.6584666394000654` |
| ERA5 `u10` min / max | `-30.974777221679688` / `28.76935577392578` |
| ERA5 `v10` min / max | `-29.52313804626465` / `31.740633010864258` |
| ERA5 `msl` min / max | `96123.1796875` / `104037.0078125` |

## Notes

- `msl` is stored in Pa; do not convert to hPa before applying the min-max
  transform.
- `dm` is encoded as two channels, so the normalized tensor has one more
  channel than the raw wave tensor.
- If a statistics file is missing, run:

  ```bash
  python python -m waveflow setup --weights
  ```

  The `assets.tar.gz` archive contains all files listed on this page.

## Published calibration constants (Fig. 5g, BC3)

`reproduce/calib/calib_hk_bc3.json` (5.5 kB) holds the post-hoc **BC3**
calibration used for the Hong Kong forecast panel.  It is a *published
statistic*, fitted on the validation split, not a sample product:

- nine layers by ensemble-mean Hs (0-2.5 m steps plus a frozen top layer
  >2.5 m); per variable a purely additive bias `delta` in the transform space
  (`hs`/`tp` `log(x + 0.01)`, `elev` linear, `dm` circular), spread unchanged
  (`rho == 1`), top layer frozen at `delta = 0`;
- `delta` is interpolated linearly along `log(mu_Hs + 0.01)` between the
  per-layer empirical knots (`knots[u]`, `knots[delta]`);
- applied by `reproduce/apply_calib.py` to fresh member-forced samples; on the
  released raw test samples it reproduces the paper's `test_bc3` samples to
  float32 precision (max abs difference 3e-5).

No ensemble or hindcast value is stored in that file, so it can be
redistributed with the weights.
