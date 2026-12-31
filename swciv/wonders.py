"""Wonders chosen by published rules, plus heritage places (milestone 5).

Needs shapely (as the parks step does).

Rules (each wonder records the rule it met and the source):
  W1  World Heritage: every declared World Heritage property (not a buffer zone)
      that intersects the region. Source: DCCEEW, Australia World Heritage Areas.
  W2  National Heritage: every place on the National Heritage List with status
      "Listed place" that intersects the region. Source: DCCEEW, National Heritage
      List Spatial Database (public).
  W3  Natural wonder: every national park (DBCA legislated lands and waters,
      category "National Park") with at least 200 km2 inside the region.
  W4  State heritage: every place on the WA State Register of Heritage Places
      (record type "State Register Place", not its child records) whose mapped
      area is at least 50 hectares (0.5 km2). Source: Heritage Council WA /
      DPLH-006, SLIP public service.

Heritage places: all State Register places in the region, shown as a layer.
"""
from __future__ import annotations

import gzip
import json
from collections import defaultdict

from shapely.geometry import box, mapping, shape
from shapely.ops import unary_union
from shapely.validation import make_valid

from .config import ROOT, load_config
from .parks import _geom_json, to_km

RAW = ROOT / "data" / "raw"
OUT = ROOT / "site" / "data" / "wonders.geojson"
PARKS = ROOT / "site" / "data" / "parks.geojson"

NP_MIN_KM2 = 200.0
STATE_MIN_KM2 = 0.5

RULES = {
    "W1": "World Heritage: a declared World Heritage property (UNESCO World Heritage List) that intersects the region.",
    "W2": "National Heritage: a place on the National Heritage List with status \"Listed place\" that intersects the region.",
    "W3": f"Natural wonder: a national park with at least {NP_MIN_KM2:.0f} km2 inside the region.",
    "W4": f"State heritage: a place on the WA State Register of Heritage Places whose mapped area is at least "
          f"{STATE_MIN_KM2 * 100:.0f} hectares.",
}
SOURCES = {
    "W1": {"name": "Australia, World Heritage Areas", "custodian": "Australian Government Department of Climate Change, Energy, the Environment and Water",
           "licence": "CC BY 4.0", "url": "https://gis.environment.gov.au/gispubmap/rest/services/ogc_services/World_Heritage_Areas/MapServer/0",
           "dataset_updated": "30 June 2026"},
    "W2": {"name": "National Heritage List Spatial Database (NHL) - public", "custodian": "Australian Government Department of Climate Change, Energy, the Environment and Water",
           "licence": "CC BY 4.0", "url": "https://gis.environment.gov.au/gispubmap/rest/services/ogc_services/National_Heritage_List/FeatureServer/0",
           "dataset_updated": "20 November 2026"},
    "W3": {"name": "DBCA Legislated Lands and Waters (DBCA-011)", "custodian": "Department of Biodiversity, Conservation and Attractions",
           "licence": "CC BY-NC 4.0", "url": "https://public-services.slip.wa.gov.au/public/rest/services/SLIP_Public_Services/"},
    "W4": {"name": "Heritage Council WA - State Register (DPLH-006)", "custodian": "Department of Planning, Lands and Heritage / Heritage Council of WA",
           "licence": "CC BY 3.0 AU", "url": "https://public-services.slip.wa.gov.au/public/rest/services/SLIP_Public_Services/People_and_Society/MapServer/7"},
}


def _load(name):
    with gzip.open(RAW / name, "rt") as fh:
        return json.load(fh)


def _area_km2(g, proj):
    return to_km(g, proj).area


def _point(g):
    p = g.representative_point()
    return [round(p.x, 4), round(p.y, 4)]


def main() -> None:
    from .hexgrid import Projection
    cfg = load_config()
    b = cfg["bbox"]
    proj = Projection(*b.centre)
    region = box(b.west, b.south, b.east, b.north)
    wonders = []
    heritage = []

    def add(rule, name, geom, kind, extra=None):
        g = make_valid(geom).intersection(region)
        if g.is_empty:
            return
        props = {"name": name, "rule": rule, "rule_text": RULES[rule], "kind": kind,
                 "source": SOURCES[rule]["name"], "licence": SOURCES[rule]["licence"],
                 "area_km2_in_region": round(_area_km2(g, proj), 2)}
        props.update(extra or {})
        wonders.append({"type": "Feature", "properties": props,
                        "geometry": {"type": "Point", "coordinates": _point(g)},
                        "outline": _geom_json(g.simplify(0.0005, preserve_topology=True), mapping)})

    for f in _load("dcceew_world_heritage_wa.geojson.gz")["features"]:
        p = f["properties"]
        if p.get("STATUS") == "Declared property":
            add("W1", p["NAME"], shape(f["geometry"]), "World Heritage",
                {"inscribed": p.get("INSCRIBED"), "criteria_natural": p.get("NATURAL"), "criteria_cultural": p.get("CULTURAL")})
    for f in _load("dcceew_national_heritage_wa.geojson.gz")["features"]:
        p = f["properties"]
        if p.get("STATUS") == "Listed place":
            add("W2", p["NAME"], shape(f["geometry"]), "National Heritage", {"class": p.get("CLASS")})

    parks = json.loads(PARKS.read_text())
    by_name = defaultdict(list)
    for f in parks["features"]:
        p = f["properties"]
        if p.get("category") == "National Park" and p.get("name"):
            by_name[p["name"]].append(make_valid(shape(f["geometry"])))
    np_rows = []
    for name, gs in by_name.items():
        u = unary_union(gs).intersection(region)
        np_rows.append((name, _area_km2(u, proj), u))
    for name, a, u in sorted(np_rows, key=lambda r: -r[1]):
        if a >= NP_MIN_KM2:
            add("W3", name, u, "National park")

    seen = set()
    state_rows = []
    for f in _load("dplh_state_register_sw.geojson.gz")["features"]:
        p = f["properties"]
        g = make_valid(shape(f["geometry"]))
        if not g.intersects(region):
            continue
        # Some records have parts far away (e.g. a group of post boxes); keep only the part in the region.
        g = make_valid(g.intersection(region))
        a = _area_km2(g, proj)
        if p.get("her_record") == "State Register Place":
            heritage.append({"type": "Feature", "properties": {
                "place_no": int(p["place_no"]), "name": (p.get("place_name") or "").strip(),
                "location": p.get("location"), "lga": p.get("lga"), "area_ha": round(a * 100, 1),
                "more_info": p.get("more_info")},
                "geometry": {"type": "Point", "coordinates": _point(g)}})
            state_rows.append((a, p, g))
    for a, p, g in sorted(state_rows, key=lambda r: -r[0]):
        key = int(p["place_no"])
        if a >= STATE_MIN_KM2 and key not in seen:
            seen.add(key)
            add("W4", p["place_name"].strip(), g, "State Register place",
                {"place_no": key, "lga": p.get("lga"), "more_info": p.get("more_info")})

    order = {"W1": 0, "W2": 1, "W3": 2, "W4": 3}
    wonders.sort(key=lambda w: (order[w["properties"]["rule"]], -w["properties"]["area_km2_in_region"]))
    outlines = [{"type": "Feature", "properties": dict(w["properties"], feature="outline"), "geometry": w.pop("outline")}
                for w in wonders if w["properties"]["rule"] in ("W1", "W2", "W3")]
    counts = defaultdict(int)
    for w in wonders:
        counts[w["properties"]["rule"]] += 1
    fc = {"type": "FeatureCollection",
          "metadata": {
              "rules": RULES, "sources": SOURCES, "fetched": "2026-12-31",
              "wonders": len(wonders), "by_rule": dict(counts),
              "heritage_places": len(heritage),
              "national_parks_in_region": len(np_rows),
              "note": "Wonders are chosen only by the rules listed here. A rule with no matching place in the region "
                      "gives no wonders. Areas are measured inside the region.",
          },
          "features": wonders + outlines,
          "heritage": heritage}
    OUT.write_text(json.dumps(fc, separators=(",", ":")))
    print(f"Wrote wonders.geojson: {len(wonders)} wonders {dict(counts)}, {len(heritage)} State Register places")
    for w in wonders:
        p = w["properties"]
        print(" ", p["rule"], p["name"], p["area_km2_in_region"])


if __name__ == "__main__":
    main()
