"""Build site/data/grid.geojson from the config and the cached raw data.

Per-cell properties (all real, derived data; nothing is simulated):
  id, q, r        axial hex coordinates
  lon, lat        hex centre
  elev_m          mean Copernicus DEM elevation of the hex's land samples (m)
  land_frac       share of 7 sample points above 0 m (0 = open sea)
  terrain         sea | plains | hills | highlands from elev_m and land_frac
                  (thresholds in config; a simple heuristic, NOT an official
                  classification)
  place, place_type  highest-ranked OSM place inside the hex, if any
  pop             ABS Census 2021 usual-resident persons, apportioned from Mesh
                  Blocks by area overlap (a share, so fractional; 1 d.p.)
  dwellings       the same for ABS dwelling counts (1 d.p.)
Jobs / workers by place of work are NOT here yet (next step), and neither are
Civ-style values (gold, districts, citizens): see ROADMAP.
"""
from __future__ import annotations

import json
import math

from .census import apportion, apportion_jobs
from .cities import add_city_stats, build_cities
from .config import ROOT, load_config
from .hexgrid import SQRT3, Projection, build_grid

RAW = ROOT / "data" / "raw"
OUT = ROOT / "site" / "data" / "grid.geojson"
CITIES_OUT = ROOT / "site" / "data" / "cities.geojson"
PLACE_RANK = {"city": 0, "town": 1, "village": 2}


def summarise(samples: list[float] | None) -> tuple[float | None, float | None]:
    """(mean land elevation, land fraction) from a cell's sample elevations."""
    if not samples:
        return None, None
    land = [v for v in samples if v > 0]
    mean = round(sum(land) / len(land)) if land else 0
    return mean, round(len(land) / len(samples), 2)


def classify(elev_m: float | None, land_frac: float | None, th: dict) -> str:
    if elev_m is None:
        return "unknown"
    if land_frac == 0:
        return "sea"
    if elev_m <= th["plains_max"]:
        return "plains"
    if elev_m <= th["hills_max"]:
        return "hills"
    return "highlands"


def assign_places(cells, places, spacing_km, proj):
    """Give each place to the hex containing it (= the nearest hex centre).

    Where several places share a hex, the highest-ranked (city > town > village)
    wins, then the first alphabetically.
    """
    row_step = 1.5 * spacing_km / SQRT3
    best: dict[str, dict] = {}
    for p in sorted(places, key=lambda p: (PLACE_RANK[p["place"]], p["name"])):
        px, py = proj.to_km(p["lon"], p["lat"])
        r0 = round(py / row_step)
        nearest = None
        for r in range(r0 - 1, r0 + 2):
            q0 = round(px / spacing_km - r / 2)
            for q in range(q0 - 1, q0 + 2):
                d = math.hypot(px - spacing_km * (q + r / 2), py - r * row_step)
                if nearest is None or d < nearest[0]:
                    nearest = (d, f"{q},{r}")
        if nearest[1] in cells:
            best.setdefault(nearest[1], p)
    return best


def build() -> dict:
    cfg = load_config()
    bbox, spacing = cfg["bbox"], cfg["hex_spacing_km"]
    cells = build_grid(bbox, spacing)
    by_id = {c.id: c for c in cells}
    elev = json.loads((RAW / "elevation.json").read_text())
    places = json.loads((RAW / "places.json").read_text())["places"]
    proj = Projection(*bbox.centre)
    placed = assign_places(by_id, places, spacing, proj)
    census_raw = json.loads((RAW / "abs_mb_2021.json").read_text())
    census = apportion(census_raw["mesh_blocks"], cells, proj, spacing)
    pop = census["hexes"]
    jobs_raw = json.loads((RAW / "abs_wpp_sa2_2021.json").read_text())
    jobs = apportion_jobs(jobs_raw["sa2s"], census_raw["mesh_blocks"], cells, proj, spacing)

    features = []
    for c in cells:
        e, land = summarise(elev["elevation_m_by_cell"].get(c.id))
        props = {"id": c.id, "q": c.q, "r": c.r, "elev_m": e, "land_frac": land,
                 "terrain": classify(e, land, cfg["terrain_thresholds_m"]),
                 "lon": round(c.lon, 5), "lat": round(c.lat, 5),
                 "pop": round(pop[c.id]["pop"], 1), "dwellings": round(pop[c.id]["dwellings"], 1),
                 "jobs": round(jobs["hexes"][c.id], 1)}
        if c.id in placed:
            props["place"] = placed[c.id]["name"]
            props["place_type"] = placed[c.id]["place"]
        features.append({"type": "Feature", "properties": props,
                         "geometry": {"type": "Polygon", "coordinates": [[[round(x, 5), round(y, 5)] for x, y in c.ring]]}})
    return {
        "type": "FeatureCollection",
        "metadata": {
            "region": cfg["name"], "hex_spacing_km": spacing,
            "bbox": [bbox.west, bbox.south, bbox.east, bbox.north],
            "sources": [elev["source"], json.loads((RAW / "places.json").read_text())["source"], census_raw["source"], jobs_raw["source"]],
            "census": {**census["stats"], "census_night": census_raw["census_night"],
                       "method": "Mesh Block persons and dwellings shared across hexes by area overlap"},
            "jobs": {**jobs["stats"], "census_night": jobs_raw["census_night"], "estimated": True, "by_sa2": jobs["sa2s"]},
            "note": "Elevation, places and Census 2021 population are real open data. Jobs are ABS SA2 place-of-work totals placed on hexes by an estimate (see docs/DECISIONS.md). Civ values are not built yet.",
        },
        "features": features,
    }


def build_cities_fc() -> dict:
    cfg = load_config()
    bbox, spacing = cfg["bbox"], cfg["hex_spacing_km"]
    cells = build_grid(bbox, spacing)
    proj = Projection(*bbox.centre)
    ucl_raw = json.loads((RAW / "abs_ucl_2021.json").read_text())
    mb_raw = json.loads((RAW / "abs_mb_2021.json").read_text())
    wpp_raw = json.loads((RAW / "abs_wpp_sa2_2021.json").read_text())
    res = build_cities(ucl_raw["ucls"], mb_raw["mesh_blocks"], wpp_raw["sa2s"], cells, proj, spacing)
    feats = []
    for c in res["cities"]:
        geom = c.pop("geometry")
        feats.append({"type": "Feature", "properties": c,
                      "geometry": {"type": "MultiPolygon", "coordinates": geom}})
    cf = {
        "type": "FeatureCollection",
        "metadata": {
            "region": cfg["name"],
            "sources": [ucl_raw["source"], mb_raw["source"], wpp_raw["source"]],
            "cities": res["stats"],
            "note": "Cities are ABS Urban Centres and Localities 2021. Population is summed from Mesh Block counts "
                    "(approximate at boundaries). Land-use districts are ABS Mesh Block categories. Industry "
                    "specialisations are estimated from SA2 industry-of-employment by place of work.",
        },
        "features": feats,
    }
    add_city_stats(cf, build(), mb_raw["mesh_blocks"], ucl_raw["ucls"], cells, proj, spacing)
    cf["metadata"]["note"] += (" residents_hex and jobs_hex are the hex layers shared out by where each hex's residents live (Mesh Blocks inside the city); "
                               "jobs_hex is estimated.")
    return cf


def main() -> None:
    fc = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(fc, separators=(",", ":")))
    n = len(fc["features"])
    placed = sum("place" in f["properties"] for f in fc["features"])
    print(f"Wrote {OUT.relative_to(ROOT)}: {n} hexes, {placed} with a place, {OUT.stat().st_size/1024:.0f} KB")
    cf = build_cities_fc()
    CITIES_OUT.write_text(json.dumps(cf, separators=(",", ":")))
    print(f"Wrote {CITIES_OUT.relative_to(ROOT)}: {len(cf['features'])} cities, {CITIES_OUT.stat().st_size/1024:.0f} KB")
    # Gold estimate (milestone 3), standard library.
    from .gold import main as gold_main
    gold_main()
    # Parks step adds parks.geojson, burns.geojson and park figures on the grid and cities.
    # It needs shapely; without it, keep whatever park figures are already in the files.
    try:
        import shapely  # noqa: F401
    except ImportError:
        print("shapely not installed: parks and burn layers not rebuilt "
              "(pip install shapely, then python -m swciv.parks)")
    else:
        from .parks import main as parks_main
        parks_main()
        from .firehistory import main as fire_main
        fire_main()
        # Wonders by published rules and State Register heritage places (milestone 5).
        from .wonders import main as wonders_main
        wonders_main()
    # Generators and mines (standard library). Adds nearest sites to the cities.
    from .energy_mines import main as energy_main
    energy_main()


if __name__ == "__main__":
    main()
