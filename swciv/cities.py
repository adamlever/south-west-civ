"""Cities and districts (milestone 2).

Cities are ABS Urban Centres and Localities (UCL) 2021: the ABS geography for
built-up towns. "Urban centres" have 1,000+ people, "bounded localities" 200 to
999. The rural balance ("Remainder of State") is not a city.

Population and dwellings of a city: ABS Census 2021 Mesh Block counts, summing
the Mesh Blocks whose representative point (area centroid of the largest part)
falls inside the UCL polygon. This is an approximation at the UCL boundary
(checked against published UCL populations: within about 0.5%, see docs).

Districts, two kinds, both from real ABS data:
  * Land-use districts: ABS Mesh Block categories inside the city (Commercial,
    Industrial, Education, Hospital/Medical, Parkland). A district is present
    when the city contains at least one Mesh Block of that category.
  * Industry specialisations: the top ANZSIC industry divisions of jobs by
    place of work (ABS Working Population Profile, W09, by SA2). SA2 industry
    jobs are shared between the SA2 and the city in proportion to the SA2's
    Mesh Block area inside the city. This is an ESTIMATE: it assumes jobs of
    each industry are spread evenly across an SA2.
"""
from __future__ import annotations

from collections import Counter, defaultdict

from .census import overlap_shares
from .geom import point_in_polygons, polygon_area, representative_point

# Census population tiers. Thresholds are ours (a game convention), not an ABS classification.
TIERS = [(50000, "Major city"), (10000, "City"), (5000, "Town"), (1000, "Small town"), (0, "Locality")]

LAND_USE_DISTRICTS = {
    "Commercial": "Commercial",
    "Industrial": "Industrial",
    "Education": "Education",
    "Hospital/Medical": "Health",
    "Parkland": "Parkland",
}


def tier_for(pop: float) -> str:
    for floor, name in TIERS:
        if pop >= floor:
            return name
    return TIERS[-1][1]


def _km_polygons(polygons, proj):
    return [[[proj.to_km(p[0], p[1]) for p in ring] for ring in poly] for poly in polygons]


def assign_mesh_blocks(ucls: list[dict], mbs: list[dict], proj) -> dict[str, list[int]]:
    """{ucl code: [indexes of Mesh Blocks whose representative point is inside it]}."""
    shapes = {u["code"]: _km_polygons(u["polygons"], proj) for u in ucls}
    boxes = {}
    for code, ps in shapes.items():
        xs = [p[0] for poly in ps for p in poly[0]]
        ys = [p[1] for poly in ps for p in poly[0]]
        boxes[code] = (min(xs), min(ys), max(xs), max(ys))
    out: dict[str, list[int]] = {u["code"]: [] for u in ucls}
    for i, mb in enumerate(mbs):
        ps = _km_polygons(mb["polygons"], proj)
        pt = representative_point(ps)
        for code, ps_u in shapes.items():
            x0, y0, x1, y1 = boxes[code]
            if x0 <= pt[0] <= x1 and y0 <= pt[1] <= y1 and point_in_polygons(pt, ps_u):
                out[code].append(i)
                break
    return out


def build_cities(ucls, mbs, sa2s, cells, proj, spacing_km, min_grid_share: float = 0.5) -> dict:
    """Return {"cities": [...], "stats": {...}}.

    Cities whose UCL polygon is less than `min_grid_share` on the hex grid are left
    out (they belong to the neighbouring region) and listed in stats.
    """
    members = assign_mesh_blocks(ucls, mbs, proj)
    ucl_shares = overlap_shares(ucls, cells, proj, spacing_km)
    hex_area = None

    # SA2 -> hex area shares, and Mesh Block area by SA2 inside each UCL
    sa2_by_name = {s["name"]: s for s in sa2s}
    mb_km = [_km_polygons(mb["polygons"], proj) for mb in mbs]
    mb_area = [sum(polygon_area(p) for p in ps) for ps in mb_km]

    cities, excluded = [], []
    for u, (shares, outside) in zip(ucls, ucl_shares):
        on_grid = 1.0 - outside
        if on_grid < min_grid_share:
            excluded.append({"name": u["name"].replace(" (L)", ""), "share_on_grid": round(on_grid, 3)})
            continue
        idx = members[u["code"]]
        pop = sum(mbs[i]["persons"] for i in idx)
        dw = sum(mbs[i]["dwellings"] for i in idx)
        cat_area: Counter = Counter()
        cat_n: Counter = Counter()
        sa2_area: Counter = Counter()
        for i in idx:
            cat_area[mbs[i]["category"]] += mb_area[i]
            cat_n[mbs[i]["category"]] += 1
            sa2_area[mbs[i]["sa2"]] += mb_area[i]

        land_use = []
        for cat, label in LAND_USE_DISTRICTS.items():
            if cat_n[cat]:
                land_use.append({"district": label, "mesh_blocks": cat_n[cat], "area_km2": round(cat_area[cat], 2)})
        land_use.sort(key=lambda d: -d["area_km2"])

        # industry specialisations (estimated): weight SA2 industry-by-place-of-work by the
        # share of that SA2's Mesh Block area that lies inside the city
        sa2_total_area: Counter = Counter()
        for i, mb in enumerate(mbs):
            sa2_total_area[mb["sa2"]] += mb_area[i]
        ind: Counter = Counter()
        basis = []
        for sa2_name, a in sa2_area.items():
            sa = sa2_by_name.get(sa2_name)
            if not sa or sa2_total_area[sa2_name] <= 0:
                continue
            w = min(a / sa2_total_area[sa2_name], 1.0)
            basis.append({"sa2": sa2_name, "area_share_in_city": round(w, 3)})
            for name, v in sa.get("industry_pow", {}).items():
                ind[name] += v * w
        ind_total = sum(ind.values())
        top = [{"industry": k, "jobs": round(v), "share": round(v / ind_total, 3)}
               for k, v in ind.most_common(3)] if ind_total else []

        hex_ids = sorted(shares, key=lambda h: -shares[h])
        pt = representative_point(_km_polygons(u["polygons"], proj))
        lon, lat = proj.to_lonlat(*pt)
        cities.append({
            "code": u["code"], "name": u["name"].replace(" (L)", "").replace(" (WA)", ""),
            "ucl_class": "Locality" if u["name"].endswith("(L)") else "Urban centre",
            "tier": tier_for(pop),
            "population": pop, "dwellings": dw,
            "area_km2": u.get("area_sqkm"),
            "lon": round(lon, 5), "lat": round(lat, 5),
            "hex": hex_ids[0] if hex_ids else None,
            "hexes": hex_ids,
            "share_on_grid": round(on_grid, 3),
            "land_use_districts": land_use,
            "top_industries": top,
            "industry_basis": sorted(basis, key=lambda b: -b["area_share_in_city"]),
            "geometry": u["polygons"],
        })
    cities.sort(key=lambda c: -c["population"])
    stats = {
        "cities": len(cities),
        "excluded_mostly_off_grid": excluded,
        "tiers": dict(Counter(c["tier"] for c in cities)),
        "tier_thresholds": {name: floor for floor, name in TIERS},
        "city_population_total": sum(c["population"] for c in cities),
    }
    return {"cities": cities, "stats": stats}


def add_city_stats(cities_fc: dict, grid_fc: dict, mbs: list[dict], ucls: list[dict], cells, proj, spacing_km: float) -> None:
    """Milestone 2b: per-city residents and jobs taken from the hex grid, written into each city's properties.

    Hexes are about 5 km across and cities are often smaller, so a plain area share of a
    hex would spread a town's residents thinly over the hex. Instead each hex's residents
    and jobs are shared out in proportion to where the hex's residents live:

      residents_hex  for each Mesh Block inside the city, its residents on each hex (Mesh
                     Block apportioned to hexes by area, as in milestone 1), divided by all
                     residents of that hex, times the hex's residents. Estimated only in that
                     the Mesh Block apportionment is by area.
      jobs_hex       the same resident shares applied to the hex's jobs. The hex jobs are
                     themselves estimated (SA2 totals placed on hexes), so this is estimated.
      jobs_per_resident  jobs_hex / residents_hex, or None if the city has no residents

    `citizens` is the city's UCL population (Census 2021 usual residents, summed from Mesh Blocks).
    """
    from .census import overlap_shares

    hex_props = {f["properties"]["id"]: f["properties"] for f in grid_fc["features"]}
    members = assign_mesh_blocks(ucls, mbs, proj)
    mb_shares = overlap_shares(mbs, cells, proj, spacing_km)

    all_res: dict[str, float] = defaultdict(float)
    for i, (shares, _) in enumerate(mb_shares):
        for hid, v in shares.items():
            all_res[hid] += mbs[i]["persons"] * v

    for f in cities_fc["features"]:
        p = f["properties"]
        city_res: dict[str, float] = defaultdict(float)
        for i in members.get(p["code"], []):
            for hid, v in mb_shares[i][0].items():
                city_res[hid] += mbs[i]["persons"] * v
        res = jobs = 0.0
        for hid, cp in city_res.items():
            hp = hex_props.get(hid)
            if hp is None or all_res[hid] <= 0:
                continue
            w = min(cp / all_res[hid], 1.0)
            res += hp["pop"] * w
            jobs += hp["jobs"] * w
        p["citizens"] = p["population"]
        p["residents_hex"] = round(res, 1)
        p["jobs_hex"] = round(jobs, 1)
        p["jobs_estimated"] = True
        p["jobs_per_resident"] = round(jobs / res, 3) if res > 0 else None
