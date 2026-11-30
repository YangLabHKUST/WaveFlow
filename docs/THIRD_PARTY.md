# Third-party data and attribution

The repository ships code, weights and small derived tables. The hindcast and
the atmospheric fields are **not** redistributed; they are downloaded at run
time or used only to derive the bundled tables.

## Bundled derived data

* **Hong Kong coastline segments** — © OpenStreetMap contributors, ODbL 1.0
  (<https://www.openstreetmap.org/copyright>). The segment table is a derived
  database distributed under ODbL 1.0; the code that reads it is MIT.
* **Crest freeboards** — Hong Kong LandsD 5 m DTM and 1:1,000 SpotHeight
  (data.gov.hk, attribution required), aggregated to one value per segment; no
  raster is bundled.
* **Toe depths** — derived from the third-party hindcast (vector only).
* **Orthophoto basemap** — Hong Kong LandsD digital orthophoto via the HK
  GeoData Store (mapapi.geodata.gov.hk), downsampled. Reproduced under the
  DATA.GOV.HK terms of use: imagery © Government of the Hong Kong SAR
  (LandsD), DATA.GOV.HK.
* **Flooding reports and tide-gauge maxima** — Hong Kong Observatory storm
  reports and press reports of 2025-09-23/24.

## Fetched at run time, never bundled

* **ERA5** — Copernicus Climate Change Service. Contains modified Copernicus
  information; neither the European Commission nor ECMWF is responsible for any
  use of it. Copernicus licence: attribution required.
* **IFS ENS** — ECMWF open data (`enfo`) and WeatherBench2. Attribution: ECMWF.
* **WeatherBench2** — Rasp et al. (2024), CC BY 4.0.
* **Cartopy features** — Natural Earth and GSHHS, public domain.

## Licences

Code: MIT ([`LICENSE`](../LICENSE)). Weights, mesh assets and the derived
tables: CC BY 4.0 ([`LICENSE-WEIGHTS.md`](../LICENSE-WEIGHTS.md)).
