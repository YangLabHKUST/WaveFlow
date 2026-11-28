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

## WeatherBench2

Attribution: Rasp et al. (2024), WeatherBench 2. The archive is distributed
under CC BY 4.0; fields are downloaded, not redistributed.
