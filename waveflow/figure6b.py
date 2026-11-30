"""Reproduction of the manuscript's Fig. 6b: Hong Kong overtopping hazard map.

The figure stacks four data layers on the Hong Kong coastline:

1. the LandsD orthophoto basemap (HK GeoData Store imagery, downsampled and
   shipped as a 0.85-alpha webp; see ``docs/THIRD_PARTY.md``);
2. the model mesh, every node coloured by the ensemble-mean Hs;
3. the engineering coastline, every segment coloured by the overtopping index
   ``P(q > 1 L/s/m)`` (the quantity computed in :mod:`waveflow.overtopping`);
4. the HKO flooding reports of the event (black dots), the HKO tide gauges
   (red triangles) and three street-scale insets around the segments used in
   the paper's panel d, each framed on the main map.

Colours, layer order, colour scales and layout follow the printed panel.  If
the basemap asset is missing the figure falls back to Natural Earth land/sea.

Usage::

    python -m waveflow overtopping --demo --plot
    python -m waveflow overtopping --run runs/hk_20250924T03 --plot
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import numpy as np

# Paper's panel-b map window and inset windows (Ragasa 2025 case)
REGION = (113.80, 114.48, 22.11, 22.60)
INSETS = [
    dict(tag="b1", region=(114.138, 114.188, 22.217, 22.259),
         tag_xy=(114.139, 22.2625), stars=(8032,)),
    dict(tag="b2", region=(114.172, 114.222, 22.432, 22.474),
         tag_xy=(114.173, 22.4775), stars=(8196,)),
    dict(tag="b3", region=(114.209, 114.266, 22.263, 22.309),
         tag_xy=(114.2105, 22.312), stars=(6569,)),
]
STAR_SEGS = (6760, 8196, 8032, 6569)          # paper panel d segments

# label placement: name -> (text, dlon, dlat, ha)
HKO_LABELS = {
    "Chai Wan": ("Chai Wan", 0.001, -0.015, "left"),
    "Cheung Chau": ("Cheung Chau", -0.006, -0.013, "right"),
    "Tseung Kwan O South": ("Tseung Kwan O", 0.010, 0.008, "left"),
    "Sha Tin - Shing Mun River": ("Sha Tin", -0.010, -0.006, "right"),
    "Tai Po - Lam Tsuen River": ("Tai Po", -0.006, -0.032, "right"),
}
GAUGE_LABELS = {
    "Shek Pik": (-0.008, -0.008, "right"),
    "Quarry Bay": (-0.008, 0.006, "right"),
    "Tai Miu Wan": (0.008, 0.006, "left"),
    "Tai Po Kau": (-0.014, 0.007, "right"),
    "Tsim Bei Tsui": (-0.008, 0.006, "right"),
}

DATA_DIR = Path(__file__).resolve().parent / "data"
BASEMAP_WEBP = DATA_DIR / "hk_overtopping_basemap.webp"
BASEMAP_META = DATA_DIR / "hk_overtopping_basemap.json"

# layout (mm)
CANVAS = (170.0, 196.0)
MAP_X, MAP_Y, MAP_W = 10.0, 8.0, 150.0
CBAR_Y, CBAR_W = 122.0, 60.0
INSET_Y, INSET_W, INSET_GAP = 140.0, 46.0, 8.0
LEGEND_Y = 186.0

P_CMAP, P_VMIN, P_VMAX = "plasma", 0.0, 1.0
HS_CMAP = "turbo"
LAND, OCEAN, COAST = "#F2EFE9", "#E6EFF7", "#B3BDC6"
SEG_ALL, SEG_ENG_LW = "#E9E9E9", 0.9
NODE_SIZE, NODE_SIZE_INSET = 5.2, 16.0

_BASEMAP = None


# ---------------------------------------------------------------------------
def _matplotlib():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
        "font.size": 7, "axes.titlesize": 8, "axes.labelsize": 7,
        "xtick.labelsize": 6, "ytick.labelsize": 6, "legend.fontsize": 6,
        "axes.linewidth": 0.6, "xtick.major.width": 0.6,
        "ytick.major.width": 0.6, "xtick.major.size": 2.5,
        "ytick.major.size": 2.5, "pdf.fonttype": 42, "ps.fonttype": 42,
    })
    return plt


def _cartopy(repo: Path | None = None):
    import os

    if repo is None:
        try:
            from . import bootstrap

            repo = bootstrap.REPO
        except Exception:                  # noqa: BLE001 - standalone import
            repo = Path.cwd()
    cache = Path(repo) / "downloads" / "cartopy"
    cache.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("CARTOPY_DATA_DIR", str(cache))
    import cartopy.crs as ccrs
    import cartopy.feature as cfeature

    return ccrs, cfeature


def _basemap():
    """``(rgba image, meta dict)`` of the packaged orthophoto, or ``None``."""
    global _BASEMAP
    if _BASEMAP is None:
        if not (BASEMAP_WEBP.exists() and BASEMAP_META.exists()):
            _BASEMAP = False
        else:
            import matplotlib.pyplot as plt

            _BASEMAP = (plt.imread(str(BASEMAP_WEBP)),
                        json.loads(BASEMAP_META.read_text(encoding="utf-8")))
    return _BASEMAP or None


def _ax(fig, x, y_top, w, h, canvas):
    cw, ch = canvas
    return fig.add_axes([x / cw, 1 - (y_top + h) / ch, w / cw, h / ch])


def _map_ax(fig, x, y_top, w, canvas, ccrs, region=REGION, gridlines=True):
    lon0, lon1, lat0, lat1 = region
    h = w * (lat1 - lat0) / (lon1 - lon0)
    ax = fig.add_axes([x / canvas[0], 1 - (y_top + h) / canvas[1],
                       w / canvas[0], h / canvas[1]],
                      projection=ccrs.PlateCarree())
    ax.set_extent(region, crs=ccrs.PlateCarree())
    if gridlines:
        import matplotlib.ticker as mticker
        from cartopy.mpl.gridliner import LATITUDE_FORMATTER, LONGITUDE_FORMATTER

        gl = ax.gridlines(draw_labels=True, alpha=0.25, lw=0.4, zorder=1)
        gl.top_labels = False
        gl.right_labels = False
        gl.xformatter = LONGITUDE_FORMATTER
        gl.yformatter = LATITUDE_FORMATTER
        gl.xlabel_style = {"size": 8}
        gl.ylabel_style = {"size": 8, "rotation": 90, "va": "center"}
        gl.xlocator = mticker.MultipleLocator(0.2)
        gl.ylocator = mticker.MultipleLocator(0.2)
    return ax, h


def _lines(seg, rows=None):
    if rows is None:
        sl, so = seg.start_lat, seg.start_lon
        el, eo = seg.end_lat, seg.end_lon
    else:
        sl = np.asarray(seg.start_lat)[rows]
        so = np.asarray(seg.start_lon)[rows]
        el = np.asarray(seg.end_lat)[rows]
        eo = np.asarray(seg.end_lon)[rows]
    return [((float(a), float(b)), (float(c), float(d)))
            for a, b, c, d in zip(so, sl, eo, el)]


def _hkt_label(timestamp: str) -> str:
    t = dt.datetime.strptime(str(timestamp), "%Y%m%dT%H")
    hkt = t + dt.timedelta(hours=8)
    return (f"Territory peak: {t:%H:%M} UTC ({hkt:%H:%M} HKT) "
            f"{hkt.day} {hkt:%b %Y}")


# ---------------------------------------------------------------------------
def plot_figure6b(*, p_gt1, seg, hko=None, timestamp="", hs_mean=None,
                  node_lat=None, node_lon=None, out=None, dpi=300,
                  insets=True, title=None, star_segs=STAR_SEGS):
    """Draw the Fig. 6b-style hazard map.

    Parameters
    ----------
    p_gt1 : (E,) array
        Overtopping index per engineered segment, in ``seg.eng_seg_id`` order.
    seg : waveflow.overtopping.Segments
        Segment table (geometry, defence type, engineered mask).
    hko : dict, optional
        HKO records; defaults to the table shipped with the package.
    timestamp : str
        Valid time of the map, ``YYYYMMDDTHH`` (UTC).
    hs_mean : (N,) array, optional
        Ensemble-mean Hs on the 7,788 model nodes; omit to skip that layer.
    out : path, optional
        Output PNG path.
    """
    from matplotlib.collections import LineCollection
    from matplotlib.lines import Line2D

    plt = _matplotlib()
    ccrs, cfeature = _cartopy()
    hko = hko if hko is not None else (seg.hko or {})
    p = np.asarray(p_gt1, dtype=float)
    if p.shape[0] != seg.n_engineered:
        raise SystemExit(f"p_gt1 has {p.shape[0]} values but "
                         f"{seg.n_engineered} engineered segments")
    if hs_mean is not None and (node_lat is None or node_lon is None):
        node_lat, node_lon = _node_coords()

    fig = plt.figure(figsize=(CANVAS[0] / 25.4, CANVAS[1] / 25.4))

    # ---- main map ----------------------------------------------------------
    ax, _ = _map_ax(fig, MAP_X, MAP_Y, MAP_W, CANVAS, ccrs)
    _draw_basemap(ax, ccrs, cfeature, region=REGION)

    sc_hs = None
    if hs_mean is not None:
        hs = np.asarray(hs_mean, dtype=float)
        vmax = max(3.0, float(np.nanpercentile(hs, 97)))
        sc_hs = ax.scatter(node_lon, node_lat, c=hs, s=NODE_SIZE,
                           cmap=HS_CMAP, vmin=0.0, vmax=vmax, lw=0, zorder=2,
                           rasterized=True, transform=ccrs.PlateCarree())

    ax.add_collection(LineCollection(
        _lines(seg), linewidths=0.45, colors=SEG_ALL, zorder=3,
        transform=ccrs.PlateCarree(), capstyle="round"))

    eng_rows = seg.engineered_rows()
    lc = LineCollection(_lines(seg, eng_rows), linewidths=SEG_ENG_LW,
                        zorder=5, transform=ccrs.PlateCarree(),
                        capstyle="round")
    lc.set_array(p)
    lc.set_cmap(P_CMAP)
    lc.set_clim(P_VMIN, P_VMAX)
    ax.add_collection(lc)

    _draw_hko(ax, hko, HKO_LABELS, ccrs, ms=4.6)
    _draw_gauges(ax, hko, GAUGE_LABELS, ccrs, ms=4.8)
    _draw_stars(ax, seg, star_segs, ccrs, ms=6.5)
    if insets:
        _draw_inset_frames(ax, ccrs)
    ax.set_title(title or _hkt_label(timestamp), fontsize=10.5, pad=5)

    # ---- colour bars -------------------------------------------------------
    cax = _ax(fig, MAP_X, CBAR_Y, CBAR_W, 3.6, CANVAS)
    cb = fig.colorbar(lc, cax=cax, orientation="horizontal")
    cb.set_label(r"$P(q > 1$ L/s/m$)$", fontsize=9, labelpad=3.0)
    cb.ax.tick_params(labelsize=8, length=2.5)
    cax2 = _ax(fig, MAP_X + CBAR_W + 20.0, CBAR_Y, CBAR_W, 3.6, CANVAS)
    if sc_hs is not None:
        cbh = fig.colorbar(sc_hs, cax=cax2, orientation="horizontal",
                           extend="max")
        cbh.set_label(r"ens.-mean $H_s$ (m)", fontsize=9, labelpad=3.0)
        cbh.ax.tick_params(labelsize=8, length=2.5)
    else:
        cax2.axis("off")

    # ---- insets ------------------------------------------------------------
    if insets:
        x = MAP_X
        for spec in INSETS:
            axi, _ = _map_ax(fig, x, INSET_Y, INSET_W, CANVAS, ccrs,
                             region=spec["region"], gridlines=False)
            _draw_inset(axi, spec, seg, p, hko, ccrs, cfeature, hs_mean,
                        node_lat, node_lon)
            x += INSET_W + INSET_GAP

    # ---- legend (centred under the insets, as in the printed panel) --------
    fig.legend(handles=_legend_handles(Line2D), loc="upper center", ncol=3,
               frameon=False, fontsize=8.5, handlelength=1.3,
               columnspacing=2.2, borderpad=0.2,
               bbox_to_anchor=(0.5, 1 - LEGEND_Y / CANVAS[1]))

    fig.text(8.0 / CANVAS[0], 1 - 4.0 / CANVAS[1], "b", fontsize=11,
             fontweight="bold", ha="left", va="center")

    target = Path(out) if out else Path("output/overtopping/figure6b.png")
    target.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(target, dpi=dpi)
    plt.close(fig)
    return target


# ---------------------------------------------------------------------------
def _draw_basemap(ax, ccrs, cfeature, region=REGION, tag=None):
    """Orthophoto basemap if packaged (main map or an inset crop), else
    Natural Earth land/sea."""
    bm = _basemap()
    if bm is not None:
        img, meta = bm
        ax.set_facecolor("white")
        if tag is None:
            extent, image = meta["extent"], img
        else:
            extent = meta["insets"].get(tag)
            image = None
            path = DATA_DIR / f"hk_overtopping_inset_{tag}.webp"
            if extent is None or not path.exists():
                extent = None
            else:
                import matplotlib.pyplot as plt

                image = plt.imread(str(path))
        if extent is not None:
            ax.imshow(image, extent=extent, origin="upper", zorder=0,
                      interpolation="bilinear",
                      transform=ccrs.PlateCarree())
            return
    # fallback: Natural Earth
    ax.add_feature(cfeature.OCEAN, facecolor=OCEAN, zorder=0)
    ax.add_feature(cfeature.LAND, facecolor=LAND, zorder=0)
    if tag is None:
        ax.add_feature(cfeature.COASTLINE, edgecolor=COAST, linewidth=0.35,
                       zorder=1)


def _draw_hko(ax, hko, label_map, ccrs, ms=3.2, labels=True):
    for f in hko.get("flooding_locations", []):
        ax.plot(f["lon"], f["lat"], marker="o", ms=ms, mfc="#111111",
                mec="white", mew=0.5, zorder=7, transform=ccrs.PlateCarree())
        if labels and f["name"] in label_map:
            lab, dx, dy, ha = label_map[f["name"]]
            ax.text(f["lon"] + dx, f["lat"] + dy, lab, fontsize=8.5, ha=ha,
                    va="center", color="#111111", zorder=8,
                    transform=ccrs.PlateCarree(),
                    bbox=dict(boxstyle="round,pad=0.12", fc="white",
                              ec="none", alpha=0.85))


def _draw_gauges(ax, hko, label_map, ccrs, ms=3.4, labels=True):
    for g in hko.get("tide_gauge_maxima", []):
        ax.plot(g["lon"], g["lat"], marker="^", ms=ms, mfc="white",
                mec="#B2182B", mew=1.0, zorder=7, transform=ccrs.PlateCarree())
        if labels and g["station"] in label_map:
            dx, dy, ha = label_map[g["station"]]
            ax.text(g["lon"] + dx, g["lat"] + dy, g["station"], fontsize=8.5,
                    ha=ha, va="center", color="#B2182B", zorder=8,
                    transform=ccrs.PlateCarree(),
                    bbox=dict(boxstyle="round,pad=0.12", fc="white",
                              ec="none", alpha=0.85))


def _draw_stars(ax, seg, star_segs, ccrs, ms=6.5):
    if not star_segs:
        return
    pos = {int(s): i for i, s in enumerate(seg.seg_id)}
    for sid in star_segs:
        i = pos.get(int(sid))
        if i is None:
            continue
        ax.plot(seg.mid_lon[i], seg.mid_lat[i], marker="*", ms=ms,
                mfc="#FF00FF", mec="black", mew=0.5, zorder=7,
                transform=ccrs.PlateCarree())


def _draw_inset_frames(ax, ccrs):
    from matplotlib.patches import Rectangle

    for spec in INSETS:
        lon0, lon1, lat0, lat1 = spec["region"]
        ax.add_patch(Rectangle((lon0, lat0), lon1 - lon0, lat1 - lat0,
                               fill=False, edgecolor="black", lw=0.8, ls="--",
                               zorder=9, transform=ccrs.PlateCarree()))
        ax.text(spec["tag_xy"][0], spec["tag_xy"][1], spec["tag"],
                fontsize=9, fontweight="bold", ha="left", va="bottom",
                zorder=9, transform=ccrs.PlateCarree(),
                bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="black",
                          lw=0.6))


def _draw_inset(ax, spec, seg, p, hko, ccrs, cfeature, hs_mean,
                node_lat=None, node_lon=None):
    from matplotlib.collections import LineCollection

    _draw_basemap(ax, ccrs, cfeature, region=spec["region"], tag=spec["tag"])
    ax.set_extent(spec["region"], crs=ccrs.PlateCarree())

    if hs_mean is not None:
        hs = np.asarray(hs_mean, dtype=float)
        vmax = max(3.0, float(np.nanpercentile(hs, 97)))
        ax.scatter(node_lon, node_lat, c=hs, s=NODE_SIZE_INSET,
                   cmap=HS_CMAP, vmin=0.0, vmax=vmax, lw=0, zorder=3,
                   transform=ccrs.PlateCarree())

    ax.add_collection(LineCollection(
        _lines(seg), linewidths=0.4, colors="#E4E4E4", zorder=2,
        transform=ccrs.PlateCarree(), capstyle="round"))
    lc = LineCollection(_lines(seg, seg.engineered_rows()), linewidths=1.0,
                        zorder=5, transform=ccrs.PlateCarree(),
                        capstyle="round")
    lc.set_array(p)
    lc.set_cmap(P_CMAP)
    lc.set_clim(P_VMIN, P_VMAX)
    ax.add_collection(lc)

    _draw_hko(ax, hko, {}, ccrs, ms=4.2, labels=False)
    _draw_gauges(ax, hko, {}, ccrs, ms=4.0, labels=False)
    _draw_stars(ax, seg, spec["stars"], ccrs, ms=9.5)
    ax.text(0.025, 0.975, spec["tag"], transform=ax.transAxes, fontsize=9,
            fontweight="bold", ha="left", va="top", zorder=10,
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none",
                      alpha=0.85))
    for spine in ax.spines.values():
        spine.set_linewidth(0.6)


def _node_coords(n_nodes: int = 7788):
    """Node coordinates: package asset first, then the ``setup`` data tree."""
    try:
        from . import bootstrap

        repo = bootstrap.REPO
    except Exception:                      # noqa: BLE001 - standalone import
        repo = Path(__file__).resolve().parent.parent
    for path in (DATA_DIR / "hk_coordinates.npy",
                 Path("data/hindcast/hk_coordinates.npy"),
                 repo / "data/hindcast/hk_coordinates.npy"):
        if path.exists():
            c = np.load(path)
            if len(c) == n_nodes:
                return c[:, 0], c[:, 1]
    raise SystemExit("missing data/hindcast/hk_coordinates.npy; run "
                     "`python -m waveflow setup --weights` first")


def _legend_handles(Line2D):
    return [
        Line2D([0], [0], marker="o", ls="", ms=3.5, mfc="#111111",
               mec="white", mew=0.5, label="flooding report (HKO)"),
        Line2D([0], [0], marker="*", ls="", ms=6, mfc="#FF00FF",
               mec="black", mew=0.5, label="panel d segment"),
        Line2D([0], [0], marker="^", ls="", ms=4, mfc="white",
               mec="#B2182B", mew=1.0, label="tide gauge (HKO)"),
    ]
