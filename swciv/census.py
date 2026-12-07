"""ABS 2021 Census population on hexes, by area-weighted apportionment.

Inputs (real ABS data only, cached in data/raw/abs_mb_2021.json by `make fetch`):
  * Mesh Block counts, Census 2021: usual-resident persons and dwellings per
    Mesh Block (the smallest ASGS unit; confidentialised by the ABS).
  * ASGS Edition 3 (2021) Mesh Block boundaries, lightly simplified.

Method: each Mesh Block's counts are shared across the hexes it overlaps, in
proportion to the overlapping area. That assumes people are spread evenly
across a Mesh Block. Mesh Blocks are small where people live (a few hundred
people at most, usually a street or two), so the error is small in towns and
largest in big rural or bushland blocks. See docs/DECISIONS.md.

All geometry maths is done in the same local km projection as the hex grid,
so area *shares* are consistent even though absolute areas carry the
projection's small error (about 1.5%). Pure standard library.
"""
from __future__ import annotations

from collections import defaultdict

from .hexgrid import SQRT3, Projection, hex_corners_km


def ring_area(ring: list[tuple[float, float]]) -> float:
    """Unsigned shoelace area of a ring (closed or not)."""
    s = 0.0
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return abs(s) / 2.0


def clip_to_convex(ring: list[tuple[float, float]], clip: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Sutherland-Hodgman: clip a (possibly concave) ring to a convex polygon.

    `clip` must be counter-clockwise. For concave subjects the result can carry
    zero-width bridges, which add no area, so the *area* is exact.
    """
    out = list(ring)
    m = len(clip)
    for i in range(m):
        if not out:
            break
        ax, ay = clip[i]
        bx, by = clip[(i + 1) % m]
        ex, ey = bx - ax, by - ay

        def side(p):
            return ex * (p[1] - ay) - ey * (p[0] - ax)  # > 0 means inside (left)

        inp, out = out, []
        prev = inp[-1]
        sp = side(prev)
        for cur in inp:
            sc = side(cur)
            if sc >= 0:
                if sp < 0:
                    t = sp / (sp - sc)
                    out.append((prev[0] + t * (cur[0] - prev[0]), prev[1] + t * (cur[1] - prev[1])))
                out.append(cur)
            elif sp >= 0:
                t = sp / (sp - sc)
                out.append((prev[0] + t * (cur[0] - prev[0]), prev[1] + t * (cur[1] - prev[1])))
            prev, sp = cur, sc
    return out


def overlap_area(rings: list[list[tuple[float, float]]], hex_ring: list[tuple[float, float]]) -> float:
    """Area of (outer ring minus holes) inside a convex hex. rings[0] is the outer ring."""
    total = ring_area(clip_to_convex(rings[0], hex_ring)) if len(rings[0]) >= 3 else 0.0
    if total:
        for hole in rings[1:]:
            if len(hole) >= 3:
                total -= ring_area(clip_to_convex(hole, hex_ring))
    return max(total, 0.0)


def hex_polygons_km(cells, proj: Projection, spacing_km: float) -> dict:
    """{hex id: (counter-clockwise corner list in km, (xmin, ymin, xmax, ymax))}."""
    radius = spacing_km / SQRT3
    out = {}
    for c in cells:
        cx, cy = proj.to_km(c.lon, c.lat)
        pts = hex_corners_km(cx, cy, radius)  # corners at -30, 30, 90... degrees: counter-clockwise
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        out[c.id] = (pts, (min(xs), min(ys), max(xs), max(ys)))
    return out


def overlap_shares(units: list[dict], cells, proj: Projection, spacing_km: float) -> list[tuple[dict[str, float], float]]:
    """For each polygon unit, the share of its area inside each hex, plus the share outside every hex.

    Returns one (shares, outside_share) per unit: shares maps hex id -> area share.
    The denominator is the unit's own (simplified) polygon area, computed in the
    local km projection, so the shares and outside_share sum to 1 for a unit with
    area. Where simplified parts overlap slightly the shares are capped at 1.
    """
    hexes = hex_polygons_km(cells, proj, spacing_km)
    bucket = max(spacing_km, 1.0)
    index = defaultdict(list)
    for hid, (_, (x0, y0, x1, y1)) in hexes.items():
        for bx in range(int(x0 // bucket), int(x1 // bucket) + 1):
            for by in range(int(y0 // bucket), int(y1 // bucket) + 1):
                index[(bx, by)].append(hid)
    out = []
    for u in units:
        areas: dict[str, float] = defaultdict(float)
        u_area = 0.0
        for poly in u["polygons"]:
            rings = [[proj.to_km(lon, lat) for lon, lat in ring] for ring in poly]
            a = ring_area(rings[0]) - sum(ring_area(h) for h in rings[1:])
            u_area += max(a, 0.0)
            xs = [p[0] for p in rings[0]]
            ys = [p[1] for p in rings[0]]
            cand = set()
            for bx in range(int(min(xs) // bucket), int(max(xs) // bucket) + 1):
                for by in range(int(min(ys) // bucket), int(max(ys) // bucket) + 1):
                    cand.update(index.get((bx, by), ()))
            for hid in cand:
                hpts, (hx0, hy0, hx1, hy1) = hexes[hid]
                if max(xs) < hx0 or min(xs) > hx1 or max(ys) < hy0 or min(ys) > hy1:
                    continue
                ov = overlap_area(rings, hpts)
                if ov > 0:
                    areas[hid] += ov
        shares = {hid: min(ov / u_area, 1.0) for hid, ov in areas.items()} if u_area > 0 else {}
        inside = min(sum(shares.values()), 1.0)
        out.append((shares, 1.0 - inside))
    return out


def apportion(mbs: list[dict], cells, proj: Projection, spacing_km: float) -> dict:
    """Share each Mesh Block's persons and dwellings across overlapping hexes.

    `mbs`: [{"code", "persons", "dwellings", "polygons": [[ring, hole, ...], ...]}]
    with rings as [lon, lat] lists. Returns
    {"hexes": {id: {"pop": float, "dwellings": float}}, "stats": {...}}.
    Each Mesh Block is normalised by its own (simplified) polygon area, so a
    block wholly inside the grid is conserved exactly. Only the share that falls
    outside every hex (beyond the grid edge) is lost, and that is reported.
    """
    hexes = hex_polygons_km(cells, proj, spacing_km)
    bucket = max(spacing_km, 1.0)
    index = defaultdict(list)
    for hid, (_, (x0, y0, x1, y1)) in hexes.items():
        for bx in range(int(x0 // bucket), int(x1 // bucket) + 1):
            for by in range(int(y0 // bucket), int(y1 // bucket) + 1):
                index[(bx, by)].append(hid)

    result = {hid: {"pop": 0.0, "dwellings": 0.0} for hid in hexes}
    covered_pop = covered_dw = total_pop = total_dw = 0.0
    for mb in mbs:
        persons, dwellings = mb["persons"], mb["dwellings"]
        total_pop += persons
        total_dw += dwellings
        areas: dict[str, float] = defaultdict(float)
        mb_area = 0.0
        for poly in mb["polygons"]:
            rings = [[proj.to_km(lon, lat) for lon, lat in ring] for ring in poly]
            a = ring_area(rings[0]) - sum(ring_area(h) for h in rings[1:])
            mb_area += max(a, 0.0)
            xs = [p[0] for p in rings[0]]
            ys = [p[1] for p in rings[0]]
            cand = set()
            for bx in range(int(min(xs) // bucket), int(max(xs) // bucket) + 1):
                for by in range(int(min(ys) // bucket), int(max(ys) // bucket) + 1):
                    cand.update(index.get((bx, by), ()))
            for hid in cand:
                hpts, (hx0, hy0, hx1, hy1) = hexes[hid]
                if max(xs) < hx0 or min(xs) > hx1 or max(ys) < hy0 or min(ys) > hy1:
                    continue
                ov = overlap_area(rings, hpts)
                if ov > 0:
                    areas[hid] += ov
        if mb_area <= 0:
            continue
        for hid, ov in areas.items():
            share = min(ov / mb_area, 1.0)
            result[hid]["pop"] += persons * share
            result[hid]["dwellings"] += dwellings * share
            covered_pop += persons * share
            covered_dw += dwellings * share
    stats = {
        "mesh_blocks": len(mbs),
        "mb_persons_total": int(total_pop),
        "mb_dwellings_total": int(total_dw),
        "persons_on_grid": round(covered_pop),
        "dwellings_on_grid": round(covered_dw),
    }
    return {"hexes": result, "stats": stats}


def apportion_jobs(sa2s: list[dict], mbs: list[dict], cells, proj: Projection, spacing_km: float,
                   mb_shares=None, sa2_shares=None) -> dict:
    """Place ABS SA2 jobs-by-place-of-work onto hexes. The result is an ESTIMATE within each SA2.

    Two steps, per SA2:
      1. How much of the SA2 is on the grid: the share of the SA2 polygon's area
         that falls inside the hexes. Using the polygon (not the cached Mesh
         Blocks) matters for SA2s that stick out past the edge of the region,
         because the Mesh Block cache only covers the region plus a small pad.
      2. Where inside the SA2 those jobs go. Split across the SA2's Mesh Blocks
         in proportion to their residents, then each Mesh Block's jobs are split
         across hexes by area overlap. If the SA2 has no residents in the Mesh
         Block cache, its jobs are spread by area over the SA2 polygon instead.

    Mesh Blocks are matched to SA2s by SA2 name. `mb_shares` / `sa2_shares` can be
    passed in to reuse overlap_shares() results.
    Returns {"hexes": {id: jobs}, "sa2s": [per-SA2 rows], "stats": {...}}.
    """
    mb_shares = mb_shares or overlap_shares(mbs, cells, proj, spacing_km)
    sa2_shares = sa2_shares or overlap_shares(sa2s, cells, proj, spacing_km)
    by_name: dict[str, list[int]] = defaultdict(list)
    for i, mb in enumerate(mbs):
        by_name[mb.get("sa2")].append(i)

    result = {c.id: 0.0 for c in cells}
    rows = []
    tot_jobs = placed = 0.0
    for j, sa in enumerate(sa2s):
        jobs = sa["jobs"]
        tot_jobs += jobs
        idx = by_name.get(sa["name"], [])
        pop_cached = sum(mbs[i]["persons"] for i in idx)
        inside = 1.0 - sa2_shares[j][1]
        hexjobs: dict[str, float] = defaultdict(float)
        if pop_cached > 0:
            basis = "residents"
            # population of the SA2's cached Mesh Blocks that lies on the grid, used to
            # renormalise so the SA2's on-grid jobs equal jobs * inside
            pop_on_grid = sum(mbs[i]["persons"] * (1.0 - mb_shares[i][1]) for i in idx)
            for i in idx:
                if mbs[i]["persons"] <= 0 or pop_on_grid <= 0:
                    continue
                w = jobs * inside * mbs[i]["persons"] / pop_on_grid
                for hid, v in mb_shares[i][0].items():
                    hexjobs[hid] += w * v
        else:
            basis = "area"
            for hid, v in sa2_shares[j][0].items():
                hexjobs[hid] += jobs * v
        on_grid = sum(hexjobs.values())
        for hid, v in hexjobs.items():
            result[hid] += v
        placed += on_grid
        rows.append({"code": sa["code"], "name": sa["name"], "jobs": jobs,
                     "share_on_grid": round(inside, 4), "share_basis": basis,
                     "jobs_on_grid": round(on_grid, 1)})
    stats = {"sa2s": len(sa2s), "sa2_jobs_total": int(tot_jobs), "jobs_on_grid": round(placed),
             "method": "SA2 jobs (WPP W01B) placed on grid by the share of the SA2 polygon's area on the grid, "
                       "then split within the SA2 across Mesh Blocks by residents and onto hexes by area. "
                       "Estimated within each SA2."}
    return {"hexes": result, "sa2s": rows, "stats": stats}
