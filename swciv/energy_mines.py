"""Power stations and batteries, and mines and quarries (milestone 4b).

Standard library only.

Inputs are cached extracts of public services (see docs/DECISIONS.md):
  WARDA Energy Project Tracker points (WARDA-009): generators and batteries
  Geoscience Australia Electricity Infrastructure, Major Power Stations: fills a missing capacity
  MINEDEX (DMIRS-001): mines, quarries and processing plants
"""
from __future__ import annotations

import gzip
import json
import math

from .config import ROOT, load_config
from .hexgrid import KM_PER_DEG_LAT, Projection

RAW = ROOT / "data" / "raw"
GEN_OUT = ROOT / "site" / "data" / "generators.geojson"
MINES_OUT = ROOT / "site" / "data" / "mines.geojson"

OPERATING = ("Operational", "Operational - Asset To Be Retired")

# MINEDEX commodity codes -> plain names, only for codes that occur in the kept sites.
COMMODITY_NAMES = {
    "Gvl": "gravel", "Sd": "sand", "Lst": "limestone", "Lsd": "limesand", "Sdc": "sand",
    "Agg": "aggregate", "Bas": "basalt", "PisoGravel": "pisolitic gravel", "Sto": "stone",
    "Aglime": "agricultural lime", "Coal": "coal", "Char": "char", "Shale": "shale",
    "Bx": "bauxite", "Li": "lithium", "Ta": "tantalum", "Sn": "tin", "Ta2O5": "tantalum",
    "SnO2": "tin", "HM": "mineral sands", "Ilm": "ilmenite", "Leu": "leucoxene",
    "Zrn": "zircon", "Rt": "rutile", "Mnz": "monazite", "Sisd": "silica sand",
    "Dst": "dimension stone", "Gran": "granite", "BlackGran": "black granite", "Dlt": "dolerite",
    "Sdst": "sandstone", "Aggm": "aggregate", "TiO2": "titanium dioxide", "IlmRt-syn": "synthetic rutile",
    "Al2O3Bayer": "alumina", "Lst-Lsd": "limestone, limesand", "Timber": "timber", "Si": "silicon",
    "CaO": "lime", "Brck": "brick clay", "H2O": "water", "ChlorAlka": "chlor-alkali",
}


def load_extract(name):
    with gzip.open(RAW / (name + ".gz"), "rt", encoding="utf-8") as fh:
        return json.load(fh)


def commodity_text(code):
    if not code:
        return None
    names = []
    for part in code.split(","):
        n = COMMODITY_NAMES.get(part.strip(), part.strip())
        if n and n not in names:
            names.append(n)
    return ", ".join(names) or None


def km_between(a, b, proj):
    dx = (a[0] - b[0]) * proj.km_per_deg_lon
    dy = (a[1] - b[1]) * proj.km_per_deg_lat if hasattr(proj, "km_per_deg_lat") else (a[1] - b[1]) * KM_PER_DEG_LAT
    return math.hypot(dx, dy)


def build_generators(bbox, proj):
    src = load_extract("warda_energy_projects.geojson")
    ga = load_extract("ga_major_power_stations.geojson")
    ga_pts = [(f["geometry"]["coordinates"], f["properties"]) for f in ga["features"]]
    feats = []
    for f in src["features"]:
        p = f["properties"]
        status = (p.get("status") or "").strip()
        if status not in OPERATING:
            continue
        lon, lat = f["geometry"]["coordinates"][:2]
        if not (bbox.west <= lon <= bbox.east and bbox.south <= lat <= bbox.north):
            continue
        group = (p.get("energy_group") or "").strip()
        kind = {"Battery": "Battery", "Coal": "Coal", "Gas": "Gas", "Diesel": "Diesel",
                "Solar": "Solar", "Wind": "Wind"}.get(group, group or "Other")
        mw = p.get("bess_storage_mw") if kind == "Battery" and p.get("bess_storage_mw") else p.get("production_mw")
        mw_note = None
        if mw is None:
            # fill from the GA layer if a GA station sits within 1 km
            for (gx, gy), gp in ga_pts:
                if km_between((lon, lat), (gx, gy), proj) <= 1.0 and gp.get("generation_capacity_mw"):
                    mw = gp["generation_capacity_mw"]
                    mw_note = "capacity from Geoscience Australia"
                    break
        owner = (p.get("project_owner") or "").strip()
        if owner.lower() in ("", "not knwon", "not known"):
            owner = None
        feats.append({"type": "Feature", "properties": {
            "name": (p.get("project_name") or "").strip(),
            "type": kind,
            "capacity_mw": round(mw, 1) if mw is not None else None,
            "capacity_note": mw_note,
            "storage_mwh": p.get("bess_storage_mwh") if kind == "Battery" else None,
            "status": status,
            "operator": owner,
        }, "geometry": {"type": "Point", "coordinates": [round(lon, 5), round(lat, 5)]}})
    feats.sort(key=lambda f: -(f["properties"]["capacity_mw"] or 0))
    by_type = {}
    for f in feats:
        t = f["properties"]["type"]
        by_type[t] = by_type.get(t, 0) + 1
    meta = {
        "source": src["source"], "licence": src["licence"], "service_data_date": src["service_data_date"],
        "capacity_fill_source": ga["source"] + " (" + ga["licence"] + ", " + ga["service_data_date"] + ")",
        "fetched": src["fetched"], "features": len(feats), "count_by_type": by_type,
        "note": "Operating projects only. Proposed and prospective projects are not shown. "
                "Batteries store energy; their MW is discharge capacity.",
    }
    return {"type": "FeatureCollection", "metadata": meta, "features": feats}


def mine_kind(p):
    t, sub, stage = p.get("site_type_"), p.get("site_sub_t"), p.get("site_stage")
    if stage != "Operating":
        return None
    if t == "Mine":
        return "Quarry or pit" if p.get("commodity") == "CONSTRUCTION MATERIAL" else "Mine"
    if t == "Infrastructure" and sub == "Processing Plant":
        return "Processing plant"
    return None


def build_mines(bbox):
    src = load_extract("minedex.geojson")
    feats = []
    for f in src["features"]:
        p = f["properties"]
        kind = mine_kind(p)
        if not kind:
            continue
        lon, lat = f["geometry"]["coordinates"][:2]
        if not (bbox.west <= lon <= bbox.east and bbox.south <= lat <= bbox.north):
            continue
        feats.append({"type": "Feature", "properties": {
            "name": (p.get("site_title") or "").strip(),
            "kind": kind,
            "site_subtype": p.get("site_sub_t"),
            "commodity": commodity_text(p.get("site_commo")),
            "commodity_group": (p.get("commodity") or "").title() or None,
            "status": p.get("site_stage"),
            "project": (p.get("proj_title") or "").strip() or None,
            "site_code": p.get("site_code"),
        }, "geometry": {"type": "Point", "coordinates": [round(lon, 5), round(lat, 5)]}})
    feats.sort(key=lambda f: (f["properties"]["kind"], f["properties"]["name"]))
    by_kind, by_commodity = {}, {}
    for f in feats:
        k = f["properties"]["kind"]
        by_kind[k] = by_kind.get(k, 0) + 1
        if k == "Mine":
            c = f["properties"]["commodity_group"]
            by_commodity[c] = by_commodity.get(c, 0) + 1
    meta = {
        "source": src["source"], "licence": src["licence"], "service_data_date": src["service_data_date"],
        "fetched": src["fetched"], "features": len(feats), "count_by_kind": by_kind,
        "operating_mines_by_commodity_group": by_commodity,
        "note": "Operating sites only. MINEDEX does not give an operator field; the project name is shown instead.",
    }
    return {"type": "FeatureCollection", "metadata": meta, "features": feats}


def _dist_point_to_geom_km(pt, geom, proj):
    """Distance in km from a lon/lat point to a city polygon, 0 if inside."""
    from shapely.geometry import Point, shape
    from .parks import to_km
    g = to_km(shape(geom), proj)
    return g.distance(to_km(Point(pt), proj))


def add_nearest_to_cities(gens, mines):
    try:
        import shapely  # noqa: F401
    except ImportError:
        print("shapely not installed: nearest power station and mine not added to cities")
        return
    b = load_config()["bbox"]
    proj = Projection(*b.centre)
    path = ROOT / "site" / "data" / "cities.geojson"
    cities = json.loads(path.read_text())
    for feat in cities["features"]:
        p = feat["properties"]
        for key, fc, label in (("nearest_generator", gens, "generator"), ("nearest_mine", mines, "mine")):
            best = None
            for f in fc["features"]:
                d = _dist_point_to_geom_km(f["geometry"]["coordinates"], feat["geometry"], proj)
                if best is None or d < best[0]:
                    best = (d, f["properties"])
            q = best[1]
            info = {"name": q["name"], "km": round(best[0], 1)}
            if label == "generator":
                info.update(type=q["type"], capacity_mw=q["capacity_mw"])
            else:
                info.update(kind=q["kind"], commodity=q["commodity"])
            p[key] = info
    cities["metadata"]["nearest"] = {
        "definition": "Distance in km from the city boundary (0 if inside) to the nearest operating generator or battery, "
                      "and to the nearest operating mine, quarry or processing plant.",
    }
    path.write_text(json.dumps(cities, separators=(",", ":")))


def main() -> None:
    b = load_config()["bbox"]
    proj = Projection(*b.centre)
    gens = build_generators(b, proj)
    GEN_OUT.write_text(json.dumps(gens, separators=(",", ":")))
    print(f"Wrote {GEN_OUT.relative_to(ROOT)}: {len(gens['features'])} generators, {GEN_OUT.stat().st_size/1024:.0f} KB")
    mines = build_mines(b)
    MINES_OUT.write_text(json.dumps(mines, separators=(",", ":")))
    print(f"Wrote {MINES_OUT.relative_to(ROOT)}: {len(mines['features'])} sites, {MINES_OUT.stat().st_size/1024:.0f} KB")
    add_nearest_to_cities(gens, mines)


if __name__ == "__main__":
    main()
