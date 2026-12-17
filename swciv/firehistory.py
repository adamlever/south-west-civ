"""Past fires from the national Bushfire Historical Extents (milestone 4b).

Needs shapely (like swciv.parks). Outputs are committed, so the site and tests do not need it.

DBCA-060 Fire History itself needs a free SLIP login, so this uses the national
Bushfire Historical Extents version 5 from the National Bushfire Intelligence
Capability and Geoscience Australia (Digital Atlas of Australia, CC BY 4.0),
whose Western Australian records come from DBCA.

Output site/data/fire_history.geojson: the region split into areas by the year of
the most recent recorded fire (later fires cover earlier ones), keeping fires from
2016 on, plus the year of the latest earlier fire where there was one.
"""
from __future__ import annotations

import datetime
import gzip
import json

from .config import ROOT, load_config
from .hexgrid import Projection
from .parks import _clean, _geom_json, _polys, to_km

RAW = ROOT / "data" / "raw"
OUT = ROOT / "site" / "data" / "fire_history.geojson"
FIRST_YEAR = 2016          # show fires from this calendar year on (about the last 10 years)
RECENT_FROM = "2021-07-01"  # "last 5 years" = fires from this date to the end of the data
SIMPLIFY_DEG = 0.0005
NEAR_KM = 5.0              # "near" a city: within this distance of the city boundary


def load_fires():
    with gzip.open(RAW / "nbic_bushfire_historical_extents_v5.geojson.gz", "rt", encoding="utf-8") as fh:
        return json.load(fh)


def season_of(date: str) -> str:
    """Australian fire season, July to June, labelled like 2024/25."""
    y, m = int(date[:4]), int(date[5:7])
    start = y if m >= 7 else y - 1
    return f"{start}/{str(start + 1)[2:]}"


def main() -> None:
    import shapely, time
    T=[time.time()]
    def tick(msg):
        print(msg, round(time.time()-T[0],1), flush=True); T[0]=time.time()
    from shapely.geometry import box, shape
    from shapely.ops import unary_union

    cfg = load_config()
    b = cfg["bbox"]
    bbox_poly = box(b.west, b.south, b.east, b.north)
    proj = Projection(*b.centre)
    src = load_fires()

    fires = []  # (date, type, name, geometry clipped to bbox)
    undated = 0
    for f in src["features"]:
        if not f.get("geometry"):
            continue
        date = f["properties"].get("ignition_date")
        g = _clean(f["geometry"], shape).intersection(bbox_poly)
        if g.is_empty or not _polys(g):
            continue
        if not date:
            undated += 1
            continue
        fires.append((date, f["properties"].get("fire_type"), f["properties"].get("fire_name"), g))
    tick('loaded')
    fires.sort(key=lambda r: r[0])
    latest_date = max(r[0] for r in fires)
    ref_year = int(latest_date[:4])

    by_year: dict[int, list] = {}
    older = []
    for date, _t, _n, g in fires:
        y = int(date[:4])
        if y >= FIRST_YEAR:
            by_year.setdefault(y, []).append(g)
        else:
            older.append((y, g))
    year_union = {y: unary_union(gs) for y, gs in by_year.items()}
    tick('year unions')

    # earlier fires (before FIRST_YEAR), kept one by one with an index, for the "previous fire" lookup
    older_geoms = [shapely.make_valid(g) for _y, g in older]
    older_years = [y for y, _g in older]
    older_tree = shapely.STRtree(older_geoms)

    pieces = []  # (year, geometry of area whose latest fire was that year)
    covered = None
    for y in sorted(year_union, reverse=True):
        yu = shapely.make_valid(year_union[y])
        g = yu if covered is None else yu.difference(covered)
        covered = yu if covered is None else unary_union([covered, yu])
        g = shapely.make_valid(g)
        polys = _polys(g)
        if polys:
            pieces.append((y, shapely.MultiPolygon(polys) if len(polys) > 1 else polys[0]))
    tick('pieces')

    # previous fire: for each part, the latest earlier fire that overlaps it by area
    recent_fires = [(int(d[:4]), shapely.make_valid(g)) for d, _t, _n, g in fires if int(d[:4]) >= FIRST_YEAR]
    recent_tree = shapely.STRtree([g for _y, g in recent_fires])

    def previous_year(piece_year, part):
        best = None
        for i in older_tree.query(part):
            y = older_years[i]
            if (best is None or y > best) and older_geoms[i].intersects(part) \
                    and older_geoms[i].intersection(part).area > 0:
                best = y
        for i in recent_tree.query(part):
            y, g = recent_fires[i]
            if y < piece_year and (best is None or y > best) and g.intersects(part) \
                    and g.intersection(part).area > 0:
                best = y
        return best

    feats = []
    area_by_year: dict[int, float] = {}
    for y, g in pieces:
        for part in _polys(g):
            gs = part.simplify(SIMPLIFY_DEG, preserve_topology=True)
            if gs.is_empty or not _polys(gs):
                continue
            area = to_km(gs, proj).area
            if area < 0.01:
                continue
            area_by_year[y] = area_by_year.get(y, 0.0) + area
            feats.append({"type": "Feature", "properties": {
                "last_year": y,
                "years_since": ref_year - y,
                "previous_year": previous_year(y, part),
                "area_km2": round(area, 2),
            }, "geometry": _geom_json(gs, shapely.geometry.mapping)})

    tick('features')
    recent = unary_union([g for d, _t, _n, g in fires if d >= RECENT_FROM])
    shown = unary_union([g for _y, g in pieces]) if pieces else None
    all_time = unary_union([g for _d, _t, _n, g in fires])
    region_km2 = to_km(bbox_poly, proj).area

    # burnt area by season
    season_geoms: dict[str, list] = {}
    season_counts: dict[str, dict[str, int]] = {}
    for d, t, _n, g in fires:
        s = season_of(d)
        if int(s[:4]) >= FIRST_YEAR - 1:
            season_geoms.setdefault(s, []).append(g)
            c = season_counts.setdefault(s, {})
            c[t or "Unknown"] = c.get(t or "Unknown", 0) + 1
    seasons = {s: round(to_km(unary_union(gs), proj).area, 1) for s, gs in sorted(season_geoms.items())}

    meta = {
        "source": src["source"], "licence": src["licence"], "service_data_date": src["service_data_date"],
        "fetched": src["fetched"], "simplify_deg": SIMPLIFY_DEG,
        "latest_fire_date": latest_date, "reference_year": ref_year, "first_year_shown": FIRST_YEAR,
        "features": len(feats),
        "area_km2_by_last_fire_year": {str(k): round(v, 1) for k, v in sorted(area_by_year.items())},
        "area_km2_burnt_since_" + RECENT_FROM: round(to_km(recent, proj).area, 1),
        "recent_from": RECENT_FROM,
        "area_km2_shown": round(to_km(shown, proj).area, 1) if shown is not None else 0,
        "area_km2_ever_recorded": round(to_km(all_time, proj).area, 1),
        "region_box_km2": round(region_km2, 1),
        "burnt_km2_by_season": seasons,
        "fire_counts_by_season": season_counts,
        "undated_records_skipped": undated,
        "note": "Recorded fire footprints (bushfires and planned burns). Years since the last fire are counted "
                f"to {ref_year}, the year of the latest record ({latest_date}). Records with no date are left out.",
    }
    OUT.write_text(json.dumps({"type": "FeatureCollection", "metadata": meta, "features": feats}, separators=(",", ":")))
    print(f"Wrote {OUT.relative_to(ROOT)}: {len(feats)} features, {OUT.stat().st_size/1024:.0f} KB")

    tick('meta')
    # cities: latest fire inside or within NEAR_KM
    cities_path = ROOT / "site" / "data" / "cities.geojson"
    cities = json.loads(cities_path.read_text())
    km_fires = [(d, t, n, to_km(g, proj)) for d, t, n, g in fires]
    tree = shapely.STRtree([r[3] for r in km_fires])
    for feat in cities["features"]:
        c = to_km(shape(feat["geometry"]), proj)
        zone = c.buffer(NEAR_KM)
        best = None
        inside = None
        for i in tree.query(zone):
            d, t, n, g = km_fires[i]
            if g.intersects(zone) and (best is None or d > best[0]):
                best = (d, t, n, g.intersects(c))
            if g.intersects(c) and (inside is None or d > inside):
                inside = d
        p = feat["properties"]
        if best:
            name = best[2] if best[2] and best[2] != "999" else None
            p["last_fire_nearby"] = {"date": best[0], "type": best[1], "name": name, "inside_city": bool(best[3])}
        else:
            p["last_fire_nearby"] = None
        p["last_fire_inside_city"] = inside
    cities["metadata"]["fire_history"] = {
        "near_km": NEAR_KM,
        "definition": f"last_fire_nearby: the most recent recorded fire (national Bushfire Historical Extents v5) "
                      f"inside the city or within {NEAR_KM:g} km of its boundary. last_fire_inside_city: the most "
                      "recent recorded fire touching the city itself.",
        "source": src["source"],
    }
    cities_path.write_text(json.dumps(cities, separators=(",", ":")))
    print("Updated cities.geojson with last fire nearby")


if __name__ == "__main__":
    main()
