# Data

The repository ships **code, weights and model assets**. Sampling needs no
private data.

## Model assets (`assets.tar.gz`)

`python -m waveflow setup --weights` downloads 22.1 MB and restores, next to the
checkpoints:

| Path | Content |
|---|---|
| `data/hindcast/hk_coordinates.npy` | Hong Kong mesh, 7,788 nodes, `(lat, lon)` |
| `data/hindcast/hk_clusters_512.npz` | 512 patches × 16 nodes |
| `data/hindcast/wave_data_stats.json` | Hong Kong normalization statistics |
| `data/global_hindcast/global_coordinates.npy` | global mesh, 651,652 nodes |
| `data/global_hindcast/global_clusters_2048.npz` | 2,048 patches × 319 nodes |
| `data/global_hindcast/statistics_4var.json` | global four-variable statistics |
| `data/global_hindcast/ocean_boundary_wkb.npz` | ocean boundary geometry |
| `data/era5/era5_statistics{,_global}.json` | ERA5 normalization statistics |

## Overtopping assets (in the repository)

| Path | Content |
|---|---|
| `waveflow/data/hk_overtopping_segments.npz` | 7,239 Hong Kong coastline segments, 1,215 engineered defences with crest freeboard and toe depth |
| `waveflow/data/hk_overtopping_demo_ragasa.npz` | Ragasa 2025 peak product used by `--demo` |
| `waveflow/data/hk_overtopping_hko_ragasa.json` | HKO flooding and tide-gauge records |
| `waveflow/data/hk_overtopping_basemap.webp`, `..._inset_b*.webp` | orthophoto basemap and inset crops |
| `waveflow/data/hk_coordinates.npy` | Hong Kong mesh coordinates |

Licences are in [`THIRD_PARTY.md`](THIRD_PARTY.md), the method in
[`OVERTOPPING.md`](OVERTOPPING.md).

## Forcing (public)

| Source | Use |
|---|---|
| ERA5 reanalysis, 0.25°, `u10`/`v10`/`msl` | default inference forcing (WeatherBench2, anonymous access) |
| IFS ENS, 0.25°, 10 members | forecast emulation (`--ens-members`) |

Fields are fetched on demand and cached under `data/era5/wb2/` and
`data/ifs/wb2_ens/`.

## Hindcast targets (not redistributed)

The hindcasts are third-party products used for training; sampling does not
read them (the CLI writes zero-valued anchors instead). Samples are plain
`.npz` files, so any evaluation toolchain can read them.

## Normalization

| Variable | Transform |
|---|---|
| `hs`, `tp` | `(log1p(x) - mean) / std` |
| `dm` | `sin` / `cos` of the direction (two channels) |
| `elev` | `(x - mean) / std` |
| ERA5 | min-max to `[-1, 1]` |

The fitted constants ship in the assets listed above.
