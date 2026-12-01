# Packaged Hong Kong overtopping tables

Small derived datasets used by `python -m waveflow overtopping`. They ship in
the repository (not in `assets.tar.gz`) because they are kilobytes, not
megabytes, and because the demo runs without `setup`.

| File | Content |
|---|---|
| `hk_overtopping_segments.npz` | 7,239 coastline segments (≈150 m): endpoints, midpoint, seaward normal, driving model node, defence type (`seawall_vertical`, `revetment_slope`, `natural_rocky`, `natural_sandy`, `lowlying_open`), roughness `gamma_f`, and for the 1,215 engineered segments the crest freeboard (`eng_crest_proxy`, m above MSL), the toe depth (`eng_h_toe`, m) and the crest provenance (`eng_crest_flag`, `eng_crest_src` ∈ `dtm`, `spot`, `design`, `imputed_nb`, `imputed_def`). |
| `hk_overtopping_demo_ragasa.npz` | Typhoon Ragasa (2518) peak product at 2025-09-24T03 UTC: overtopping index `p_gt1_lpsm` per engineered segment, `q_med_lpsm` / `q_p90_lpsm`, ensemble-mean Hs on all 7,788 nodes, node coordinates and the member count. |
| `hk_overtopping_hko_ragasa.json` | HKO flooding reports (`flooding_locations`) and tide-gauge maxima (`tide_gauge_maxima`) of the event, used for the map markers. |
| `hk_overtopping_basemap.webp` | Fig. 6b basemap: LandsD orthophoto (HK GeoData Store), downsampled to 2,200 px, alpha 0.85 inside HKSAR, transparent outside. |
| `hk_overtopping_inset_b{1,2,3}.webp` | Street-scale crops for the three insets (Aberdeen, Tai Po, Tseung Kwan O). |
| `hk_overtopping_basemap.json` | Extents of the main map and the three insets, plus attribution. |
| `hk_coordinates.npy` | `(7788, 2)` float32 `(lat, lon)` of the Hong Kong mesh; the values match `data/hindcast/hk_coordinates.npy` restored by `setup` (that file is float64, same node order, max difference 4e-6). |

The engineered-segment order of the per-segment arrays follows the paper's
analysis product, which is why the released code reproduces the manuscript's
`P(q > 1 L/s/m)` exactly (max `|Δq| = 2.4e-4` L/s/m on the M=100 ensemble).

## Provenance and licences

* **Segments** — built from the OSM coastline, cross-checked against the LandsD
  1:1,000/1:5,000 shoreline, with imagery-reviewed defence-type corrections.
  © OpenStreetMap contributors, ODbL 1.0; this derived table is distributed
  under ODbL 1.0. The code that reads it remains MIT.
* **Crest freeboards** — LandsD 5 m DTM and 1:1,000 SpotHeight survey
  (data.gov.hk open data, attribution required), aggregated per segment;
  terrain rasters are not redistributed.
* **Toe depths** — from the third-party Hong Kong hindcast; only the
  per-segment vector ships.
* **HKO records** — Hong Kong Observatory storm reports and press reports of
  2025-09-23/24 (see `docs/THIRD_PARTY.md`).
* **Basemap imagery** — LandsD digital orthophoto via the HK GeoData Store
  (mapapi.geodata.gov.hk), reproduced under the DATA.GOV.HK terms of use with
  acknowledgement to the Government of the Hong Kong SAR (LandsD).

Regenerating these files needs the paper's analysis pipeline
(`scripts/compute_overtopping_saola.py` in the research repository) and its
licensed inputs; they are released here as a fixed product.
