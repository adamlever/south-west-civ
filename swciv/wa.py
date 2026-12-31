"""All-of-WA overview grid (milestone 6, first slice).

Standard library only. Builds a coarser hex grid (default 25 km spacing) over
Western Australia, with mean elevation, land share and terrain class from the
Copernicus DEM via Open-Meteo, the same method as the South West grid.

Usage:
  python3 -m swciv.wa fetch   download elevation samples to data/raw/wa_elevation.json.gz
  python3 -m swciv.wa         build site/wa/data/grid.geojson from the cached samples
"""
from __future__ import annotations

import datetime as dt
import gzip
import json
import sys
import time
import urllib.parse
import urllib.request

from .build import summarise, classify
from .config import ROOT
from .hexgrid import Bbox, Projection, build_grid, hex_area_km2, sample_points

WA_BBOX = Bbox(west=112.5, south=-35.3, east=129.0, north=-13.4)
SPACING_KM = 25.0
RAW = ROOT / "data" / "raw" / "wa_elevation.json.gz"
OUT = ROOT / "site" / "wa" / "data" / "grid.geojson"
ELEVATION_URL = "https://api.open-meteo.com/v1/elevation"
BATCH = 100
THRESHOLDS = {"plains_max": 100, "hills_max": 250}


def fetch() -> None:
    cells = build_grid(WA_BBOX, SPACING_KM)
    points = [(c.id, lon, lat) for c in cells for lon, lat in sample_points(c, WA_BBOX, SPACING_KM)]
    values: list[float] = []
    for i in range(0, len(points), BATCH):
        chunk = points[i:i + BATCH]
        qs = urllib.parse.urlencode({
            "latitude": ",".join(f"{lat:.5f}" for _, _, lat in chunk),
            "longitude": ",".join(f"{lon:.5f}" for _, lon, _ in chunk),
        })
        for attempt in range(6):
            try:
                req = urllib.request.Request(f"{ELEVATION_URL}?{qs}", headers={"User-Agent": "south-west-civ/0.1"})
                with urllib.request.urlopen(req, timeout=60) as r:
                    body = json.loads(r.read())
                break
            except Exception as e:  # rate limit or transient error
                wait = 20 * (attempt + 1)
                print(f"  retry in {wait}s: {e}", flush=True)
                time.sleep(wait)
        else:
            raise RuntimeError("elevation download failed")
        values.extend(body["elevation"])
        if (i // BATCH) % 25 == 0:
            print(f"  elevation {len(values)}/{len(points)}", flush=True)
        time.sleep(1.0)
    out: dict[str, list[float]] = {}
    for (cid, _, _), v in zip(points, values):
        out.setdefault(cid, []).append(v)
    payload = {
        "source": "Open-Meteo Elevation API (Copernicus DEM GLO-90), CC BY 4.0",
        "fetched": dt.date.today().isoformat(),
        "bbox": WA_BBOX.__dict__, "spacing_km": SPACING_KM,
        "samples_per_cell": "centre + 6 points at 0.6 x radius toward each corner",
        "elevation_m_by_cell": out,
    }
    with gzip.open(RAW, "wt") as fh:
        json.dump(payload, fh, separators=(",", ":"))
    print(f"wrote {RAW.relative_to(ROOT)}: {len(out)} cells")


def build() -> dict:
    with gzip.open(RAW, "rt") as fh:
        elev = json.load(fh)
    spacing = elev["spacing_km"]
    cells = build_grid(WA_BBOX, spacing)
    proj = Projection(*WA_BBOX.centre)
    radius = spacing / 3 ** 0.5
    feats = []
    for c in cells:
        samples = elev["elevation_m_by_cell"].get(c.id)
        e, land = summarise(samples) if samples else (None, None)
        ring = [[round(x, 4), round(y, 4)] for x, y in c.ring]
        feats.append({"type": "Feature", "properties": {
            "id": c.id, "q": c.q, "r": c.r, "elev_m": e, "land_frac": land,
            "terrain": classify(e, land, THRESHOLDS),
            "lon": round(c.lon, 5), "lat": round(c.lat, 5)},
            "geometry": {"type": "Polygon", "coordinates": [ring]}})
    land_cells = [f for f in feats if f["properties"]["terrain"] not in ("sea", "unknown")]
    meta = {
        "region": "Western Australia (overview)",
        "bbox": WA_BBOX.__dict__, "hex_spacing_km": spacing,
        "hex_area_km2": round(hex_area_km2(spacing), 1),
        "hexes": len(feats), "land_hexes": len(land_cells),
        "sources": [elev["source"]],
        "elevation_fetched": elev["fetched"],
        "note": "Coarse overview grid. Elevation is the mean of 7 sample points; land share is the share of those "
                "points above 0 m. The local projection is centred on WA, so hex shapes and areas are approximate "
                "away from the centre. Hexes east of 129 degrees east (South Australia and the Northern Territory) "
                "are not included. Population is not yet on this grid.",
    }
    return {"type": "FeatureCollection", "metadata": meta, "features": feats}


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "fetch":
        fetch()
        return
    fc = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(fc, separators=(",", ":")))
    m = fc["metadata"]
    print(f"Wrote {OUT.relative_to(ROOT)}: {m['hexes']} hexes, {m['land_hexes']} with land, {OUT.stat().st_size/1024:.0f} KB")


if __name__ == "__main__":
    main()
