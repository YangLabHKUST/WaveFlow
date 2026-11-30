# Overtopping index (Hong Kong coast)

`waveflow overtopping` turns an ensemble of WaveFlow fields into a **per-segment
coastal overtopping index** for the Hong Kong shoreline:

```
OI(t) = P(q > 1 L/s/m | atmosphere at t)
```

`q` is the EurOtop (2018) mean overtopping discharge at a coastline segment, in
L/s/m; 1 L/s/m is the threshold above which pedestrians, vehicles and buildings
are exposed. `OI` is the fraction of ensemble members that exceed it, so it
carries the model's probability, not just its mean.

```bash
# the paper's Fig. 6b product, no GPU and no run needed
python -m waveflow overtopping --demo --plot

# your own sampling run (a directory with samples/sample_<ts>_ens<NNN>.npz)
python -m waveflow overtopping --run runs/hk_20250924T03 --plot

# a real-time forecast lead
python -m waveflow overtopping --samples-dir runs/forecast_20261127T18/lead_024h/samples --plot
```

Outputs land in `output/overtopping/` (override with `--out`):

| File | Content |
|---|---|
| `overtopping_index.csv` | one row per engineered segment at the map time: `seg_id, coast_type, p_gt1_lpsm, q_med_lpsm, q_p90_lpsm` |
| `overtopping_index.npz` | `p_gt1` (segments × timestamps), `q_med` / `q_p90`, `n_weir_fallback`, the timestamp list and the threshold |
| `figure6b.png` | the Fig. 6b-style hazard map at the territory-mean peak |

## The product

The Hong Kong coastline is split into **7,239 segments** of ≈150 m (OSM
coastline, cross-checked against the LandsD 1:1,000/1:5,000 shoreline). Of
these, **1,215 are engineering defences** — 663 vertical seawalls and 552
sloping revetments — and enter the EurOtop computation; the rest (natural rocky
and sandy shore, low-lying open coast) are drawn for context only.

Every segment carries:

* **crest freeboard** `Rc_land` above MSL — from the LandsD 5 m DTM, replaced
  by the 1:1,000 SpotHeight p90 where the DTM is known to be contaminated,
  and by design values for post-2020 reclamation (provenance in
  `eng_crest_src`: `dtm`, `spot`, `design`, `imputed_nb`, `imputed_def`);
* **toe depth** `h_toe` — the SCHISM hindcast depth at the segment's driving
  ocean node, floored at 1.5 m;
* **seaward normal** and **defence type** — used for wave obliquity and for
  selecting the EurOtop formula.

The static table ships as `waveflow/data/hk_overtopping_segments.npz`
(≈150 kB) together with `hk_overtopping_hko_ragasa.json` (the HKO flooding
reports and tide-gauge maxima of the Ragasa 2025 case) and the demo product
`hk_overtopping_demo_ragasa.npz`.

## Method

For every engineered segment, timestamp and ensemble member:

1. **Nearshore transformation** (no SWAN): depth-limited breaking,
   `Hs_toe = min(Hs, 0.55 h_toe)`; `Tp` unchanged, `Tm10 = Tp / 1.1`.
2. **Freeboard**: `Rc = Rc_land - elev`, so the tide and the surge move the
   crest relative to the still-water level.
3. **Obliquity**: `beta = |Dm - normal|` wrapped to `[0, 180]` and capped at
   80°, entering as `gamma_beta = 1 - 0.0033 beta` (`Dm` is the direction
   waves come **from**).
4. **EurOtop (2018) mean discharge**, dimensionless `Q = q / sqrt(g Hs_toe^3)`:
   * breaking waves, Eq. 5.10: `Q = (0.023/sqrt(tan a)) xi exp(-(2.7 Rc / (xi
     Hs gamma_f gamma_beta))^1.3)`;
   * non-breaking, Eq. 5.11: `Q = 0.09 exp(-(1.5 Rc / (Hs gamma_f
     gamma_beta))^1.3)`;
   * sloping revetments take the **smaller** of the two (EurOtop p. 115),
     `tan a = 0.5`;
   * vertical seawalls, Eq. 7.1: `Q = 0.047 exp(-(2.35 Rc / (Hs gamma_f
     gamma_beta))^1.3)`;
   * saturation cap `Q <= 0.09`.
5. **Submerged crest** (`Rc < 0`): overflow over the weir (Eq. 5.20,
   `0.54 sqrt(g |Rc|^3)`) plus the zero-freeboard overtopping of the segment's
   own formula.
6. **Index**: `OI = fraction of members with q > 1 L/s/m` (NaN members are
   ignored). The map time defaults to the timestamp with the largest
   territory-mean index; `--time` overrides it.

## Reproducing Fig. 6b

`--demo` replays the released Ragasa 2025 peak product (2025-09-24 03 UTC, the
manuscript's "territory peak"): 100 members, the same segment table, crest
proxies and HKO records as the paper. `--demo` also writes the index CSV, so
the numbers in the figure can be checked row by row.

The code path is the same one used for a live run: `--samples-dir` recomputes
`q` from the raw `sample_*.npz` files, and on the paper's M=100 ensemble it
reproduces the analysis product to float32 precision — max `|Δq| = 2.4e-4`
L/s/m and `|ΔOI| = 0` over all 1,215 segments.

The panel uses the same LandsD orthophoto basemap as the manuscript: a
downsampled copy ships with the package (`hk_overtopping_basemap.webp`,
2,200 px wide, alpha 0.85 inside HKSAR and transparent outside, as in the
paper), together with one crop per inset. Imagery is reproduced under the
DATA.GOV.HK terms of use, with acknowledgement to the Government of the Hong
Kong SAR (LandsD) — see [`THIRD_PARTY.md`](THIRD_PARTY.md). If the asset is
missing the figure falls back to Natural Earth land/sea. The data layers —
mesh Hs, coloured segments, HKO points, insets —
match the paper but the basemap does not.

## Limitations

* **Segment scale, not street scale.** A segment's index is driven by the
  model node nearest its midpoint; a 150 m segment with two very different
  crests is represented by one freeboard.
* **Crest proxies are ±1–2 m.** The LandsD DTM is rounded to metres and
  includes vegetation/buildings; the 1.5–12 m clamp and the SpotHeight
  replacement bound the damage but the index is more reliable for the ranking
  of segments than for the absolute value of `q` on one segment.
* **No nearshore wave model.** Depth-limited breaking with a fixed 0.55 index
  replaces shoaling and refraction; `tan a = 0.5` is assumed for all revetments.
* **`beta` uses the segment normal**, not a local bathymetric normal.
* **Submerged-crest counts** are reported per segment as `n_weir_fallback`;
  when that number is large the crest proxy is likely too low.
* The index is an **exposure indicator, not an inundation forecast**: it does
  not route water inland and does not model drainage, waves running up a
  beach, or defence failure.

## Attribution

* Coastline geometry: © OpenStreetMap contributors (ODbL 1.0); the segment
  table is a derived database, distributed under ODbL 1.0.
* Crest freeboard: LandsD 5 m DTM and 1:1,000 SpotHeight (data.gov.hk,
  government open data, attribution required).
* Toe depths: SCHISM Hong Kong hindcast (third-party product, not
  redistributed).
* Flooding reports and tide-gauge maxima: Hong Kong Observatory storm reports
  and press reports of 2025-09-23/24, compiled in
  `hk_overtopping_hko_ragasa.json`.
* Basemap: LandsD digital orthophoto via the HK GeoData Store (DATA.GOV.HK), downsampled and shipped with acknowledgement; Natural Earth (public domain) is the fallback.
