# Overtopping index (Hong Kong coast)

`waveflow overtopping` turns an ensemble into a per-segment **overtopping
index**:

```
OI(t) = P(q > 1 L/s/m | atmosphere at t)
```

`q` is the EurOtop (2018) mean overtopping discharge at a coastline segment, in
L/s/m; 1 L/s/m is the threshold above which pedestrians and buildings are
exposed. `OI` is the fraction of ensemble members that exceed it.

```bash
python -m waveflow overtopping --demo             # paper's Fig. 6b product
python -m waveflow overtopping --run runs/hk_20211013T00
python -m waveflow overtopping --samples-dir runs/forecast_20261127T18/lead_024h/samples
python -m waveflow overtopping --demo --no-plot   # index only, no figure
```

Outputs go to `output/overtopping/` (override with `--out`):

| File | Content |
|---|---|
| `overtopping_index.csv` | per engineered segment at the map time: `seg_id, coast_type, p_gt1_lpsm, q_med_lpsm, q_p90_lpsm` |
| `overtopping_index.npz` | the index for every timestamp, plus q quantiles and the threshold |
| `figure6b.png` | the Fig. 6b-style hazard map |

The map time defaults to the territory-mean peak of the index; `--time`
overrides it.

## Method

The 1,215 engineered defences (663 vertical seawalls, 552 sloping revetments)
of the 7,239 Hong Kong coastline segments enter the computation; the rest are
drawn for context. For every segment, timestamp and member:

1. depth-limited breaking at the toe: `Hs_toe = min(Hs, 0.55 h_toe)`;
2. freeboard `Rc = Rc_land - elev` — the model water level moves the crest;
3. obliquity `gamma_beta = 1 - 0.0033 beta` from the mean wave direction and
   the segment's seaward normal;
4. EurOtop (2018) mean discharge, dimensionless `Q = q / sqrt(g Hs_toe^3)`:
   breaking Eq. 5.10, non-breaking Eq. 5.11 (sloping revetments take the
   smaller of the two, `tan a = 0.5`), vertical walls Eq. 7.1, saturation cap
   `Q <= 0.09`;
5. submerged crest (`Rc < 0`): Eq. 5.20 overflow plus the zero-freeboard
   discharge.

Crest freeboards come from the LandsD DTM/SpotHeight product, toe depths from
the hindcast. `--demo` replays the released Ragasa 2025 peak product
(2025-09-24 03 UTC, 100 members) without a GPU; `--samples-dir` runs the same
code on raw samples, and on that ensemble it reproduces the analysis product to
float32 precision.

## Limitations

Segment scale rather than street scale; crest proxies are good to about 1–2 m;
no nearshore wave model (depth-limited breaking replaces shoaling and
refraction). The index is an exposure indicator, not an inundation forecast.

Attribution for the coastline, crest, imagery and HKO records:
[`THIRD_PARTY.md`](THIRD_PARTY.md).
