# Third-party data and attribution

The repository ships code and the trained weights. The mesh assets that
`setup` downloads are derived from a third-party hindcast; the forcing is
downloaded at run time from public archives. Attribution and terms:

## ERA5 (Copernicus Climate Change Service)

Contains modified Copernicus Climate Change Service information (ERA5
reanalysis, 0.25°). Neither the European Commission nor ECMWF is responsible
for any use that may be made of the information it contains. Copernicus
licence: attribution required.

Downloaded at run time from the WeatherBench2 archive
(`gs://weatherbench2/datasets/era5/...`); no ERA5 field is redistributed here.

## IFS ENS (ECMWF)

Real-time ensemble forecast fields come from ECMWF open data
(<https://data.ecmwf.int/forecasts/>, stream `enfo`, 0.25°) and, for the
archived cases, from WeatherBench2. Attribution: ECMWF. The fields are fetched
at run time, never bundled.

## Hindcast-derived mesh assets

`assets.tar.gz` contains mesh coordinates, patch clusters, normalization
statistics and an ocean-boundary geometry derived from the Hong Kong and global
wave hindcast. The hindcast itself is a third-party product and is **not**
redistributed; the derived assets carry the CC BY 4.0 terms of the weights.

## Cartopy features

Coastlines and land polygons are fetched at run time by `cartopy` from Natural
Earth (public domain) and GSHHS (public domain). Not bundled.

## Hong Kong overtopping assets

`waveflow/data/hk_overtopping_segments.npz` and
`waveflow/data/hk_overtopping_demo_ragasa.npz` are derived datasets, not model
weights:

* **Coastline geometry** — © OpenStreetMap contributors, ODbL 1.0
  (<https://www.openstreetmap.org/copyright>). The segment table is a derived
  database distributed under ODbL 1.0; the code that reads it stays MIT.
  Geometry and segment count were cross-checked against the LandsD
  1:1,000/1:5,000 shoreline, which is not redistributed.
* **Crest freeboard** — Hong Kong LandsD 5 m DTM and 1:1,000 SpotHeight
  (data.gov.hk open data, attribution required), aggregated to one value per
  segment; the terrain rasters themselves are not bundled.
* **Toe depth** — derived from the third-party Hong Kong hindcast; only the
  per-segment depth vector is shipped.
* **Flooding reports and tide-gauge maxima** — Hong Kong Observatory storm
  reports and press reports of 2025-09-23/24
  (`hk_overtopping_hko_ragasa.json`).
* **Basemap of the released figure** — Hong Kong LandsD digital orthophoto,
  served by the HK GeoData Store imagery tile service
  (mapapi.geodata.gov.hk), mosaicked at 0.0001°, downsampled to 2,200 px and
  shipped as `waveflow/data/hk_overtopping_basemap.webp` plus one crop per
  inset. Reproduced under the DATA.GOV.HK terms of use, which permit
  distribution and reproduction with acknowledgement: imagery © Government of
  the Hong Kong SAR (LandsD), DATA.GOV.HK. Natural Earth (public domain) is
  the fallback when the asset is absent.

## WeatherBench2

Attribution: Rasp et al. (2024), WeatherBench 2. The archive is distributed
under CC BY 4.0; fields are downloaded, not redistributed.
