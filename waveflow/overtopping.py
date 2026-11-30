"""Hong Kong coastal overtopping index from WaveFlow ensembles.

The model predicts four variables per unstructured-mesh node (Hs, Tp, Dm and
water level ``elev``).  This module maps an ensemble of such fields onto the
Hong Kong coastline and turns it into a per-segment **overtopping index**:

    OI(t) = P(q > 1 L/s/m | atmosphere at t)

i.e. the fraction of ensemble members whose EurOtop (2018) mean overtopping
discharge ``q`` exceeds the 1 L/s/m pedestrian-safety threshold.  ``q`` is
computed per coastline segment from the wave conditions at the segment's
driving ocean node, the segment's crest freeboard and the local water level:

* depth-limited breaking at the toe: ``Hs_toe = min(Hs, 0.55 * h_toe)``;
* freeboard ``Rc = Rc_land - elev`` (the model water level moves the crest up
  and down through the tide and the surge);
* breaking waves (Eq. 5.10), non-breaking waves (Eq. 5.11, the envelope used
  for sloping revetments is the **smaller** of the two) and vertical seawalls
  (Eq. 7.1);
* a submerged crest (``Rc < 0``) switches to the overflow formula Eq. 5.20;
* oblique attack enters through ``gamma_beta = 1 - 0.0033 * beta``, with
  ``beta`` the angle between the mean wave direction and the segment's seaward
  normal.

The static segment table (geometry, defence type, crest freeboard, toe depth,
data provenance) ships as ``waveflow/data/hk_overtopping_segments.npz``; it is
the released version of the paper's Hong Kong segment product, so results are
directly comparable with the manuscript's Fig. 6b.

Usage from the CLI::

    python -m waveflow overtopping --run runs/hk_20250924T03 --plot
    python -m waveflow overtopping --samples-dir <dir> --timestamps 20250924T03
    python -m waveflow overtopping --demo --plot     # paper's Ragasa peak

The same functions are importable::

    from waveflow.overtopping import load_segments, index_from_samples
"""
from __future__ import annotations

import math
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np

# --- EurOtop (2018) constants ------------------------------------------------
G = 9.81                 # m/s^2
BREAKER_IDX = 0.55       # depth-limited breaking: Hs_toe <= gamma_b * h_toe
HS_FLOOR = 0.05          # m, guards Hs -> 0 in the dimensionless groups
Q_CAP = 0.09             # saturation cap, dimensionless (Eq. 5.11 asymptote)
TAN_A_REVETMENT = 0.5    # 1:2 sloping revetment (no per-segment slope data)
Q_CRIT_LPSM = 1.0        # L/s/m, pedestrian-safety threshold for the index
BETA_MAX_DEG = 80.0      # obliquity capped at 80 deg (EurOtop validity)
GAMMA_BETA_SLOPE = 0.0033

DATA_DIR = Path(__file__).resolve().parent / "data"
SEGMENTS_NPZ = DATA_DIR / "hk_overtopping_segments.npz"
DEMO_NPZ = DATA_DIR / "hk_overtopping_demo_ragasa.npz"
HKO_JSON = DATA_DIR / "hk_overtopping_hko_ragasa.json"

VARIABLES = ("hs", "tp", "dm", "elev")


# ---------------------------------------------------------------------------
# static assets
# ---------------------------------------------------------------------------
@dataclass
class Segments:
    """Coastline segments plus the per-segment overtopping parameters."""

    seg_id: np.ndarray          # (S,)  drawn segments
    start_lat: np.ndarray
    start_lon: np.ndarray
    end_lat: np.ndarray
    end_lon: np.ndarray
    mid_lat: np.ndarray
    mid_lon: np.ndarray
    normal_deg: np.ndarray
    node_idx: np.ndarray
    coast_type: np.ndarray
    gamma_f: np.ndarray
    engineered: np.ndarray      # (S,) bool
    eng_seg_id: np.ndarray      # (E,) engineered segments, paper order
    eng_crest_proxy: np.ndarray  # (E,) crest freeboard above MSL, m
    eng_crest_proxy_raw: np.ndarray
    eng_h_toe: np.ndarray       # (E,) toe depth, m
    eng_crest_flag: np.ndarray  # (E,) 0 = DTM, 2 = DTM clamped high
    eng_crest_src: np.ndarray   # (E,) dtm / spot / design / imputed_*
    hko: dict

    @property
    def n_engineered(self) -> int:
        return len(self.eng_seg_id)

    def engineered_rows(self) -> np.ndarray:
        """Index of every engineered segment inside the drawn table."""
        pos = {int(s): i for i, s in enumerate(self.seg_id)}
        return np.asarray([pos[int(s)] for s in self.eng_seg_id], dtype=int)

    def engineered_attrs(self) -> tuple[np.ndarray, np.ndarray]:
        """``coast_type`` / ``gamma_f`` of the engineered segments, paper order."""
        rows = self.engineered_rows()
        return self.coast_type[rows], self.gamma_f[rows]


def load_segments(path: str | Path | None = None) -> Segments:
    """Load the released Hong Kong segment table (≈150 kB, ships with the repo)."""
    import json

    path = Path(path or SEGMENTS_NPZ)
    with np.load(path, allow_pickle=False) as z:
        seg = Segments(
            seg_id=z["seg_id"], start_lat=z["start_lat"],
            start_lon=z["start_lon"], end_lat=z["end_lat"],
            end_lon=z["end_lon"], mid_lat=z["mid_lat"], mid_lon=z["mid_lon"],
            normal_deg=z["normal_deg"], node_idx=z["node_idx"],
            coast_type=z["coast_type"], gamma_f=z["gamma_f"],
            engineered=z["engineered"].astype(bool),
            eng_seg_id=z["eng_seg_id"],
            eng_crest_proxy=z["eng_crest_proxy"],
            eng_crest_proxy_raw=z["eng_crest_proxy_raw"],
            eng_h_toe=z["eng_h_toe"],
            eng_crest_flag=z["eng_crest_flag"],
            eng_crest_src=z["eng_crest_src"], hko={})
    hko_path = path.with_name("hk_overtopping_hko_ragasa.json")
    if hko_path.exists():
        seg.hko = json.loads(hko_path.read_text(encoding="utf-8"))
    return seg


def load_hko(path: str | Path | None = None) -> dict:
    """HKO flooding reports and tide-gauge maxima of the Ragasa 2025 case."""
    import json

    return json.loads(Path(path or HKO_JSON).read_text(encoding="utf-8"))


def load_demo(path: str | Path | None = None) -> dict:
    """The paper's Ragasa peak-time product, used by ``--demo``.

    Holds the overtopping index at the territorial peak, the ensemble-mean Hs
    on all 7,788 nodes and per-segment q quantiles.
    """
    with np.load(path or DEMO_NPZ, allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


# ---------------------------------------------------------------------------
# sampling runs
# ---------------------------------------------------------------------------
def discover_samples(samples_dir: str | Path) -> tuple[list[str], int]:
    """``(timestamps, members)`` present in a ``sample_<ts>_ens<NNN>.npz`` tree."""
    files = sorted(Path(samples_dir).glob("sample_*_ens*.npz"))
    if not files:
        raise SystemExit(f"no sample_*.npz under {samples_dir}")
    members = 0
    stamps: set[str] = set()
    for f in files:
        ts, _, ens = f.stem[len("sample_"):].rpartition("_ens")
        stamps.add(ts)
        if ens.isdigit():
            members = max(members, int(ens) + 1)
    return sorted(stamps), members


def load_samples(samples_dir: str | Path, timestamps, members: int,
                 node_idx, workers: int = 16) -> np.ndarray:
    """Read ``(T, M, S, 4)`` physical wave fields at the segments' nodes.

    Missing files stay ``NaN`` and are excluded from the statistics, so a run
    with fewer members than requested still produces a valid index.
    """
    samples_dir = Path(samples_dir)
    node_idx = np.asarray(node_idx, dtype=int)
    out = np.full((len(timestamps), members, len(node_idx), 4), np.nan,
                  dtype=np.float32)

    def one(job):
        i, k, path = job
        with np.load(path) as d:
            return i, k, d["sample"][node_idx, :].astype(np.float32)

    jobs = []
    for i, ts in enumerate(timestamps):
        for k in range(members):
            path = samples_dir / f"sample_{ts}_ens{k:03d}.npz"
            if path.exists():
                jobs.append((i, k, path))
    if not jobs:
        raise SystemExit(f"no matching sample files under {samples_dir}")
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for i, k, arr in ex.map(one, jobs, chunksize=8):
            out[i, k] = arr
    return out


# ---------------------------------------------------------------------------
# EurOtop (2018)
# ---------------------------------------------------------------------------
def overtopping_q(waves: np.ndarray, coast_type, gamma_f, normal_deg,
                  h_toe, rc_land) -> tuple[np.ndarray, np.ndarray]:
    """Mean overtopping discharge ``q`` (L/s/m) for every segment/time/member.

    Parameters
    ----------
    waves : (T, M, S, 4)
        ``hs, tp, dm, elev`` in physical units.
    coast_type : (S,) str
        ``revetment_slope`` or ``seawall_vertical``.
    gamma_f : (S,) float
        Roughness / permeability reduction factor (0.8 revetment, 1.0 wall).
    normal_deg : (S,) float
        Seaward normal of each segment (deg), used for wave obliquity.
    h_toe : (S,) float
        Water depth at the toe, m.
    rc_land : (S,) float
        Crest freeboard above MSL, m.

    Returns
    -------
    q : (S, T, M) float32, L/s/m
    n_weir : (S,) int32
        Number of (time, member) cells where the crest was submerged.
    """
    hs = waves[:, :, :, 0].transpose(2, 0, 1).astype(np.float64)   # (S, T, M)
    tp = waves[:, :, :, 1].transpose(2, 0, 1).astype(np.float64)
    dm = waves[:, :, :, 2].transpose(2, 0, 1).astype(np.float64)
    el = waves[:, :, :, 3].transpose(2, 0, 1).astype(np.float64)

    h_toe = np.asarray(h_toe, dtype=np.float64)[:, None, None]
    rc_land = np.asarray(rc_land, dtype=np.float64)[:, None, None]
    gf = np.asarray(gamma_f, dtype=np.float64)[:, None, None]
    normal = np.asarray(normal_deg, dtype=np.float64)[:, None, None]

    hs_toe = np.minimum(hs, BREAKER_IDX * h_toe)
    hs_safe = np.maximum(hs_toe, HS_FLOOR)
    tm10 = np.maximum(tp / 1.1, 1.0)          # calm members: Tp -> 0 guard
    rc = rc_land - el                         # still-water freeboard

    beta = np.abs((dm - normal + 180.0) % 360.0 - 180.0)          # [0, 180]
    beta = np.minimum(beta, BETA_MAX_DEG)
    g_beta = 1.0 - GAMMA_BETA_SLOPE * beta

    norm = np.sqrt(G * hs_safe ** 3)          # sqrt(g Hs_toe^3)
    is_rev = (np.asarray(coast_type) == "revetment_slope")[:, None, None]
    is_vert = (np.asarray(coast_type) == "seawall_vertical")[:, None, None]
    if not np.all(is_rev | is_vert):
        bad = np.unique(np.asarray(coast_type)[~(is_rev | is_vert)[:, 0, 0]])
        raise SystemExit(f"unexpected coast_type among engineered segments: {bad}")

    # breaking (Eq. 5.10, berm factor gamma_b = 1); the base of the exponential
    # is clipped at 0 so a submerged crest does not produce NaN here
    xi = TAN_A_REVETMENT / np.sqrt(2.0 * np.pi * hs_safe / (G * tm10 ** 2))
    q_br = ((0.023 / math.sqrt(TAN_A_REVETMENT)) * xi
            * np.exp(-np.power(np.maximum(
                2.7 * rc / (xi * hs_safe * gf * g_beta), 0.0), 1.3)))
    # non-breaking (Eq. 5.11; gamma_star = 1, no storm wall)
    q_nb = 0.09 * np.exp(-np.power(np.maximum(
        1.5 * rc / (hs_safe * gf * g_beta), 0.0), 1.3))
    # vertical wall (Eq. 7.1, note the 1.3 power)
    q_vt = 0.047 * np.exp(-np.power(np.maximum(
        2.35 * rc / (hs_safe * gf * g_beta), 0.0), 1.3))

    # sloping revetments take the smaller of the two envelopes (EurOtop p. 115)
    q_dimless = np.where(is_rev, np.minimum(q_br, q_nb), 0.0)
    q_dimless = np.where(is_vert, q_vt, q_dimless)
    q_dimless = np.minimum(q_dimless, Q_CAP)
    q = q_dimless * norm                     # m3/s/m

    # submerged crest: overflow over the weir plus zero-freeboard overtopping
    weir = rc < 0.0
    if weir.any():
        q0_br = (0.023 / math.sqrt(TAN_A_REVETMENT)) * xi     # Eq. 5.10 at Rc=0
        q0 = np.where(is_rev, np.minimum(q0_br, Q_CAP), 0.0)
        q0 = np.where(is_vert, 0.047, q0)
        q_over = 0.54 * np.sqrt(G * np.abs(rc) ** 3)          # Eq. 5.20
        q = np.where(weir, q_over + q0 * norm, q)
    n_weir = weir.sum(axis=(1, 2))

    return (q * 1000.0).astype(np.float32), n_weir.astype(np.int32)


def overtopping_index(q: np.ndarray, crit: float = Q_CRIT_LPSM) -> dict:
    """Aggregate ``(S, T, M)`` discharge into the per-segment index.

    Returns ``p_gt1`` (S, T) — the overtopping index — plus per-segment
    quantiles ``q_med`` / ``q_p90`` (S, T) and the member count actually used.
    """
    finite = np.isfinite(q)
    n_valid = finite.sum(axis=2)
    p_gt1 = np.where(n_valid > 0,
                     ((q > crit) & finite).sum(axis=2) / np.maximum(n_valid, 1),
                     np.nan).astype(np.float32)
    qf = np.where(finite, q, np.nan)
    with np.errstate(all="ignore"):
        import warnings

        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", category=RuntimeWarning)
            q_med = np.nanmedian(qf, axis=2).astype(np.float32)
            q_p90 = np.nanpercentile(qf, 90, axis=2).astype(np.float32)
            q_mean = np.nanmean(qf, axis=2).astype(np.float32)
    return {"p_gt1": p_gt1, "q_med": q_med, "q_p90": q_p90,
            "q_mean": q_mean, "n_valid": n_valid.astype(np.int32)}


def index_from_samples(samples_dir: str | Path, seg: Segments,
                       timestamps=None, members: int = 0,
                       crit: float = Q_CRIT_LPSM) -> dict:
    """Full path: sample files -> EurOtop ``q`` -> overtopping index.

    ``timestamps`` / ``members`` default to whatever the directory holds.
    """
    found_ts, found_members = discover_samples(samples_dir)
    timestamps = list(timestamps) if timestamps else found_ts
    members = int(members or found_members)
    if not timestamps:
        raise SystemExit("no timestamps to process")

    coast, gamma = seg.engineered_attrs()
    waves = load_samples(samples_dir, timestamps, members, seg.node_idx[
        seg.engineered_rows()])
    q, n_weir = overtopping_q(waves, coast, gamma, seg.normal_deg[
        seg.engineered_rows()], seg.eng_h_toe, seg.eng_crest_proxy)
    idx = overtopping_index(q, crit)
    idx.update(q=q, n_weir=n_weir, timestamps=list(timestamps),
               members=members, crit=float(crit),
               missing=int(np.isnan(waves[..., 0]).all(axis=2).sum()))
    return idx


def peak_time_index(p_gt1: np.ndarray) -> int:
    """Timestamp with the largest territory-mean overtopping index."""
    with np.errstate(all="ignore"):
        mean_p = np.nanmean(p_gt1, axis=0)
    return int(np.nanargmax(mean_p))
