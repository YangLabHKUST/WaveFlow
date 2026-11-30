# WaveFlow

**Probabilistic ocean-wave and water-level prediction on unstructured meshes**

WaveFlow is a conditional flow-matching model for ensemble prediction of
significant wave height, peak period, mean direction and water level on
unstructured coastal and global meshes. It conditions on atmospheric fields —
ERA5 reanalysis, or an IFS ensemble when a forecast is being emulated.

This repository contains the **two released checkpoints and the code needed to
sample from them**.

- **Paper**: WaveFlow enables high-resolution prediction of ocean waves and water levels for coastal hazard warning
- **Weights** (CC BY 4.0): [10.5281/zenodo.24106732](https://zenodo.org/records/24591387) · [Hugging Face](https://huggingface.co/tikitaka0345/WaveFlow)
- **Code**: [https://github.com/YangLabHKUST/WaveFlow](https://github.com/YangLabHKUST/WaveFlow) · **Licence**: MIT (code), CC BY 4.0 (weights/data)

![Figure 1](docs/figures/figure1.webp)

**Figure 1 | WaveFlow generates wave and water-level ensembles directly on
unstructured meshes.** **a**, Inputs and outputs: global 10 m winds and mean
sea-level pressure condition Hs, period, mean direction and water level on two
independent unstructured meshes, a global one and a higher-resolution Hong Kong
one. **b**, Ensemble generation by conditional flow matching: each member is
integrated from independent Gaussian noise along the linear path
`x_t = (1-t) x_0 + t x_1` to a sample of `Pr(wave | atmosphere)`. **c**, The
network architecture: mesh nodes are clustered into patches and embedded as
wave tokens, so attention costs `O(P^2) + O(N)` instead of `O(N^2)`;
atmospheric tokens enter the regional model by cross-attention and the global
model by pre-interpolation and concatenation.

## Released models

| Checkpoint | Domain | Variables | Nodes | Params | Epoch |
|---|---|---|---|---|---|
| `waveflow-hk-4var-ep50.pt` | Hong Kong waters | Hs, Tp, Dm, water level | 7,788 | 45.69 M | 50 |
| `waveflow-global-4var-ep200.pt` | global ocean | Hs, Tp, Dm, water level | 651,652 | 966.04 M | 200 |

All checkpoints are EMA-only: the EMA weights are baked into
`model_state_dict` and the non-EMA buffers are preserved. Load them with
`training.use_ema=false` and `sampling.use_ema_for_sampling=false` (the
`waveflow` CLI does this already).

## Install

```bash
conda env create -f environment.yml
conda activate waveflow
python -m waveflow env                 # packages, CUDA, local weights
python -m waveflow setup --weights     # 183.1 MB + 3,883.3 MB + assets
```

`setup` downloads from Hugging Face, verifies the SHA256 checksums listed in
`waveflow/downloads.yaml`, and extracts the mesh assets (coordinates, patch
clusters, normalization statistics, ocean boundary) into `data/`.

## Sample

```bash
# 10 members on the Hong Kong mesh at one timestamp, ERA5 forcing
python -m waveflow sample --model hk --timestamps 20211013T00 --members 10

# 10 members on the global mesh
python -m waveflow sample --model global --timestamps 20220924T00 --members 10 --steps 50
```

Each member is written to `<out>/samples/sample_<timestamp>_ens<NNN>.npz`:

```python
import numpy as np
d = np.load("runs/hk_20211013T00/samples/sample_20211013T00_ens000.npz")
d["sample"]        # (n_nodes, 4) float32, columns hs, tp, dm, elev (physical units)
d["timestamp"]     # "20211013T00"
d["ensemble_index"]  # 0
```

The atmospheric forcing comes from WeatherBench2 on demand (public, anonymous
access); `--era5-dir` points the loader at your own NetCDF frames instead.
See `docs/INFERENCE.md` for the ensemble-of-forcing mode (`--ens-members`), the
output layout, memory and timing.

## Real-time forecast

```bash
python -m waveflow forecast --init latest --leads 24,48,72 --members 10
python -m waveflow forecast --model global --leads 24,48 --members 10
python -m waveflow forecast --init 20261127T18 --leads 24-120:24 --plot
```

The forcing comes from the **IFS ensemble forecast on ECMWF open data**
(stream `enfo`, 0.25°, four cycles a day, steps 0–144 h every 3 h), not from
reanalysis: this is the operational mode. The command picks the newest
published cycle, fetches the three surface fields for the requested members,
averages them, and runs the Hong Kong checkpoint at every lead. Each lead
writes `<out>/lead_<L>h/samples/*.npz`.

GRIB decoding needs `eccodes` (`conda install -c conda-forge eccodes`, or
`pip install --target .deps eccodes`); everything else is already in
`environment.yml`. See `docs/INFERENCE.md` for cycle timing, the frame layout and
the lead-time semantics.

## Plot

```bash
python -m waveflow plot --run runs/hk_20211013T00          # newest run if omitted
python -m waveflow plot --run runs/hk_20211013T00 --var tp --out tp.png
python -m waveflow sample --model hk --timestamps 20211013T00 --plot
```

Each figure shows one member, the ensemble mean and the ensemble spread on the
model mesh, with Natural Earth coastlines; `--var` picks `hs`, `tp`, `dm` or
`elev`. Figures land in `<run>/figures/`.

## Checkpoints

| Name | Model | Params | Size | Epoch | Config |
|---|---|---|---|---|---|
| `waveflow-hk-4var-ep50.pt` | Hong Kong, four variables | 45.69 M | 183.1 MB | 50 | `configs/release/hk_4var.yaml` |
| `waveflow-global-4var-ep200.pt` | global mesh, four variables | 966.04 M | 3,883.3 MB | 200 | `configs/release/global_4var.yaml` |

Each file is a PyTorch checkpoint with `model_state_dict` (the EMA weights,
ready to sample), `epoch`, and the run `config`. The state dict also carries
the mesh buffers (`patch_centroids`, `local_coords_template`, `mask_template`,
`cluster_labels`), so a checkpoint is self-describing once `setup` has restored
`data/`.

Sampling needs no optimizer state: the Hong Kong model peaks at ≈ 6 GB, the
global model at ≈ 11 GB with `batch_size=2`. The ≈ 80 GB figure sometimes
quoted for the global mesh is the training budget.

## Documentation

- `docs/INFERENCE.md` — sampling options, forcing, output format, real-time
  forecast cycles and leads
- `docs/DATA.md` — what `assets.tar.gz` contains, forcing sources,
  normalization statistics
- `docs/THIRD_PARTY.md` — data attribution

## Citing

See `CITATION.cff`. The weights carry their own DOI
([10.5281/zenodo.24106732](https://zenodo.org/records/24591387)); the concept DOI always resolves to the
latest version.
