"""Parks and prescribed-burn layers, plus a simple fire-exposure indicator.

Needs shapely, and only for this step:  pip install shapely
Everything else in the project stays standard library, and `make build` does not
need shapely because the outputs are committed.

Inputs are extracts of public DBCA services, saved by hand (see docs/DECISIONS.md):
  DBCA-011 Legislated Lands and Waters
  DBCA-009 3 Year Burn Options Program (indicative prescribed burns)
  DBCA-007 Burn Options Program (adds status and location to the 2026/27 burns)
DBCA-060 Fire History is not used: its download needs a free SLIP login and it has no public API.
"""
from __future__ import annotations

import json
import math

from .config import ROOT, load_config
from .hexgrid import Projection, build_grid

RAW = ROOT / "data" / "raw"
PARKS_OUT = ROOT / "site" / "data" / "parks.geojson"
BURNS_OUT = ROOT / "site" / "data" / "burns.geojson"
SIMPLIFY_DEG = 0.0005  # about 50 m
EDGE_KM = 2.0          # "near an edge" means within this distance of a park or forest boundary
FOREST_AND_PARK = {
    "National Park", "Nature Reserve", "Conservation Park", "State Forest", "Timber Reserve",
    "Section 5(1)(g) Reserve", "Section 5(1)(h) Reserve",
}


def _shapely():
    try:
        import shapely  # noqa: F401
        from shapely.geometry import box, shape, mapping
        from shapely.ops import unary_union
    except ImportError as exc:  # pragma: no cover
        raise SystemExit("swciv.parks needs shapely: pip install shapely") from exc
    return shapely, box, shape, mapping, unary_union


def _clean(geom_json, shape):
    g = shape(geom_json)
    return g if g.is_valid else g.buffer(0)


def _polys(g):
    if g.geom_type == "Polygon":
        return [g]
    if g.geom_type in ("MultiPolygon", "GeometryCollection"):
        out = []
        for p in g.geoms:
            out += _polys(p)
        return out
    return []


def _round(coords, nd=4):
    if coords and isinstance(coords[0], (int, float)):
        return [round(coords[0], nd), round(coords[1], nd)]
    return [_round(c, nd) for c in coords]


def _geom_json(g, mapping):
    ps = _polys(g)
    return {"type": "MultiPolygon", "coordinates": [_round(mapping(p)["coordinates"]) for p in ps]}




def to_km(g, proj):
    import shapely.affinity
    # translate so the projection origin is the bbox centre, then scale degrees to km
    from .hexgrid import KM_PER_DEG_LAT
    g2 = shapely.affinity.translate(g, -proj.lon0, -proj.lat0)
    return shapely.affinity.scale(g2, proj.km_per_deg_lon, KM_PER_DEG_LAT, origin=(0, 0))


def load_extract(name):
    """Read a cached extract, gzipped to keep the repository small."""
    import gzip
    with gzip.open(RAW / (name + ".gz"), "rt", encoding="utf-8") as fh:
        return json.load(fh)


def build_parks(bbox_poly, shape, mapping):
    src = load_extract("dbca_legislated_lands.geojson")
    feats = []
    for f in src["features"]:
        if not f.get("geometry"):
            continue
        g = _clean(f["geometry"], shape).intersection(bbox_poly)
        if g.is_empty:
            continue
        p = f["properties"]
        name = (p.get("leg_name") or "").strip() or None
        feats.append({
            "type": "Feature",
            "properties": {
                "name": name,
                "category": (p.get("leg_category") or "").strip(),
                "tenure": (p.get("leg_tenure") or "").strip(),
                "area_ha": round(float(p.get("leg_poly_area") or 0), 1),  # source field is in hectares
                "_g": g,
            },
            "geometry": None,
        })
    return feats, src


def main() -> None:
    shapely, box, shape, mapping, unary_union = _shapely()
    cfg = load_config()
    b = cfg["bbox"]
    bbox_poly = box(b.west, b.south, b.east, b.north)
    proj = Projection(*b.centre)
    cells = build_grid(b, cfg["hex_spacing_km"])

    # ---------- parks ----------
    park_feats, src = build_parks(bbox_poly, shape, mapping)
    out = []
    cat_area: dict[str, float] = {}
    for f in park_feats:
        g = f["properties"].pop("_g")
        area_km2 = to_km(g, proj).area
        f["properties"]["area_km2_in_region"] = round(area_km2, 3)
        cat = f["properties"]["category"]
        cat_area[cat] = cat_area.get(cat, 0.0) + area_km2
        gs = g.simplify(SIMPLIFY_DEG, preserve_topology=True)
        if gs.is_empty or not _polys(gs):
            gs = g
        f["geometry"] = _geom_json(gs, mapping)
        out.append(f)
    # area of each named park, summed over its parcels (full resolution, before clipping effects are lost)
    name_area: dict[str, float] = {}
    for f in out:
        n = f["properties"]["name"]
        if n:
            name_area[n] = name_area.get(n, 0.0) + f["properties"]["area_km2_in_region"]
    for f in out:
        n = f["properties"]["name"]
        if n:
            f["properties"]["name_area_km2"] = round(name_area[n], 2)
    parks_fc = {
        "type": "FeatureCollection",
        "metadata": {
            "source": src["source"], "licence": src["licence"], "service_data_date": src["service_data_date"],
            "fetched": src["fetched"], "simplify_deg": SIMPLIFY_DEG,
            "features": len(out),
            "area_km2_by_category": {k: round(v, 1) for k, v in sorted(cat_area.items(), key=lambda kv: -kv[1])},
            "area_km2_total": round(sum(cat_area.values()), 1),
        },
        "features": out,
    }
    PARKS_OUT.write_text(json.dumps(parks_fc, separators=(",", ":")))
    print(f"Wrote {PARKS_OUT.relative_to(ROOT)}: {len(out)} features, {PARKS_OUT.stat().st_size/1024:.0f} KB")

    # ---------- prescribed burns (indicative) ----------
    b3 = load_extract("dbca_burn_options_3yr.geojson")
    b1 = load_extract("dbca_burn_options.geojson")
    extra = {f["properties"]["burnid"]: f["properties"] for f in b1["features"]}
    burns = []
    year_area: dict[str, float] = {}
    for f in b3["features"]:
        if not f.get("geometry"):
            continue
        g = _clean(f["geometry"], shape).intersection(bbox_poly)
        if g.is_empty:
            continue
        p = f["properties"]
        bid = (p["burnid"] or "").strip()
        # later program years often have no burn id yet, so only join real ids
        e = extra.get(bid, {}) if bid else {}
        area = to_km(g, proj).area
        year_area[p["fin_yr"]] = year_area.get(p["fin_yr"], 0.0) + area
        gs = g.simplify(SIMPLIFY_DEG, preserve_topology=True)
        if gs.is_empty or not _polys(gs):
            gs = g
        burns.append({"type": "Feature", "properties": {
            "burnid": (p["burnid"] or "").strip() or None, "year": p["fin_yr"], "region": p.get("region"),
            "location": (e.get("location") or "").strip() or None,
            "status": (e.get("status") or "").strip() or None,
            "area_ha": round(float(p.get("hectares") or 0)),
            "area_km2_in_region": round(area, 2),
        }, "geometry": _geom_json(gs, mapping)})
    burns_fc = {
        "type": "FeatureCollection",
        "metadata": {
            "source": b3["source"], "licence": b3["licence"], "service_data_date": b3["service_data_date"],
            "fetched": b3["fetched"], "simplify_deg": SIMPLIFY_DEG, "features": len(burns),
            "area_km2_by_year": {k: round(v, 1) for k, v in sorted(year_area.items())},
            "note": "Indicative planned prescribed burns only. Not a record of burns that happened.",
        },
        "features": burns,
    }
    BURNS_OUT.write_text(json.dumps(burns_fc, separators=(",", ":")))
    print(f"Wrote {BURNS_OUT.relative_to(ROOT)}: {len(burns)} features, {BURNS_OUT.stat().st_size/1024:.0f} KB")

    # ---------- exposure indicator and city park figures ----------
    land = [to_km(_clean(f["geometry"], shape), proj) for f in park_feats
            if f["properties"]["category"] in FOREST_AND_PARK]
    # park_feats geometries were popped; reload from source for the analysis at full resolution
    land = []
    allpark = []
    for f in src["features"]:
        if not f.get("geometry"):
            continue
        g = to_km(_clean(f["geometry"], shape), proj)
        allpark.append(g)
        if (f["properties"].get("leg_category") or "").strip() in FOREST_AND_PARK:
            land.append(g)
    land_u = unary_union(land)
    allpark_u = unary_union(allpark)
    edge_zone = land_u.boundary.buffer(EDGE_KM)

    grid_path = ROOT / "site" / "data" / "grid.geojson"
    grid = json.loads(grid_path.read_text())
    from shapely.geometry import Polygon
    for feat in grid["features"]:
        h = to_km(Polygon(feat["geometry"]["coordinates"][0]), proj)
        feat["properties"]["edge_share"] = round(h.intersection(edge_zone).area / h.area, 3)
        feat["properties"]["park_share"] = round(h.intersection(land_u).area / h.area, 3)
    grid["metadata"]["exposure"] = {
        "edge_km": EDGE_KM,
        "definition": f"edge_share = share of the hex within {EDGE_KM:g} km of the boundary of DBCA parks, reserves and state forest "
                      "(marine parks excluded). park_share = share of the hex inside them. An indicator only, not a BAL rating.",
        "source": src["source"],
    }
    grid_path.write_text(json.dumps(grid, separators=(",", ":")))

    cities_path = ROOT / "site" / "data" / "cities.geojson"
    cities = json.loads(cities_path.read_text())
    from shapely.geometry import shape as shp
    for feat in cities["features"]:
        c = to_km(shp(feat["geometry"]), proj)
        near = c.buffer(EDGE_KM)
        p = feat["properties"]
        p["park_km2_within_city"] = round(c.intersection(allpark_u).area, 2)
        p["park_km2_within_2km"] = round(near.intersection(allpark_u).area, 2)
        p["edge_share"] = round(c.intersection(edge_zone).area / c.area, 3)
    cities["metadata"]["parks"] = {
        "edge_km": EDGE_KM,
        "definition": "park_km2_within_city: DBCA legislated lands and waters inside the city boundary. "
                      "park_km2_within_2km: the same within the city plus 2 km around it. "
                      "edge_share: share of the city within 2 km of a park or forest boundary (indicator, not a BAL rating).",
    }
    cities_path.write_text(json.dumps(cities, separators=(",", ":")))
    print("Updated grid.geojson and cities.geojson with park figures")


if __name__ == "__main__":
    main()
