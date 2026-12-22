"""Gold: an estimate of local economic output per hex and per city (milestone 3).

Standard library only.

Method (an estimate, labelled as one everywhere):
  1. For each ANZSIC industry division, national gross value added per worker =
     ABS national accounts GVA by industry (current prices, 2020-21)
     / Census 2021 employed persons in that industry (place of work, Australia).
  2. For each SA2, the average GVA per job = its Census 2021 industry mix by place
     of work, weighted by those national values. Jobs with industry not stated or
     inadequately described get the SA2's average.
  3. Each SA2's estimated output = its jobs x its average GVA per job, placed on
     hexes exactly as the jobs layer places jobs (milestone 1b).
  4. Cities get gold from the hex layer, shared out by where residents live, as
     for city jobs (milestone 2b).

Ownership of dwellings (imputed rent) is not an industry and is left out.
"""
from __future__ import annotations

import json
from collections import defaultdict

from .config import ROOT, load_config
from .hexgrid import Projection, build_grid

RAW = ROOT / "data" / "raw"
GRID = ROOT / "site" / "data" / "grid.geojson"
CITIES = ROOT / "site" / "data" / "cities.geojson"


def industry_rates() -> tuple[dict, dict]:
    src = json.loads((RAW / "abs_gva_industry_employment.json").read_text())
    rates = {}
    for key, v in src["industries"].items():
        name = key.rsplit(" (", 1)[0]
        rates[name] = v["gva_aud_million_2020_21"] * 1e6 / v["employed_census_2021_australia"]
    return rates, src


def sa2_output(sa2s: list[dict], rates: dict) -> dict:
    out = {}
    for sa in sa2s:
        mix = sa.get("industry_pow") or {}
        stated = sum(mix.values())
        if stated > 0:
            per_job = sum(n * rates[k] for k, n in mix.items() if k in rates) / stated
        else:
            per_job = 0.0
        out[sa["code"]] = {"per_job": per_job, "gold": sa["jobs"] * per_job}
    return out


def place_on_hexes(sa2s, mbs, cells, proj, spacing, values: dict) -> dict:
    """Same placement as census.apportion_jobs, but placing each SA2's `gold`."""
    from .census import overlap_shares
    mb_shares = overlap_shares(mbs, cells, proj, spacing)
    sa2_shares = overlap_shares(sa2s, cells, proj, spacing)
    by_name = defaultdict(list)
    for i, mb in enumerate(mbs):
        by_name[mb.get("sa2")].append(i)
    result = {c.id: 0.0 for c in cells}
    for j, sa in enumerate(sa2s):
        amount = values[sa["code"]]["gold"]
        idx = by_name.get(sa["name"], [])
        pop_cached = sum(mbs[i]["persons"] for i in idx)
        inside = 1.0 - sa2_shares[j][1]
        if pop_cached > 0:
            pop_on_grid = sum(mbs[i]["persons"] * (1.0 - mb_shares[i][1]) for i in idx)
            for i in idx:
                if mbs[i]["persons"] <= 0 or pop_on_grid <= 0:
                    continue
                w = amount * inside * mbs[i]["persons"] / pop_on_grid
                for hid, v in mb_shares[i][0].items():
                    result[hid] += w * v
        else:
            for hid, v in sa2_shares[j][0].items():
                result[hid] += amount * v
    return result


def main() -> None:
    from .census import overlap_shares
    from .cities import assign_mesh_blocks

    cfg = load_config()
    b = cfg["bbox"]
    spacing = cfg["hex_spacing_km"]
    proj = Projection(*b.centre)
    cells = build_grid(b, spacing)
    rates, src = industry_rates()
    wpp = json.loads((RAW / "abs_wpp_sa2_2021.json").read_text())
    mb_raw = json.loads((RAW / "abs_mb_2021.json").read_text())
    mbs = mb_raw["mesh_blocks"]
    vals = sa2_output(wpp["sa2s"], rates)
    hexgold = place_on_hexes(wpp["sa2s"], mbs, cells, proj, spacing, vals)

    grid = json.loads(GRID.read_text())
    for f in grid["features"]:
        p = f["properties"]
        g = hexgold.get(p["id"], 0.0)
        p["gold_musd"] = round(g / 1e6, 2)
        p["gold_per_job"] = round(g / p["jobs"]) if p.get("jobs") else None
    total = sum(hexgold.values())
    sa2_rows = sorted(({"name": sa["name"], "jobs": sa["jobs"], "gold_per_job": round(vals[sa["code"]]["per_job"]),
                        "gold_musd": round(vals[sa["code"]]["gold"] / 1e6, 1)} for sa in wpp["sa2s"]),
                      key=lambda r: -r["gold_musd"])
    grid["metadata"]["gold"] = {
        "estimated": True,
        "unit": "AUD million a year, 2020-21 prices",
        "method": "SA2 jobs by place of work (Census 2021) x the SA2's industry mix weighted by national gross value "
                  "added per worker for each industry (ABS national accounts 2020-21 / Census 2021 workers). Placed on "
                  "hexes the same way as jobs. An estimate, not a measured local output.",
        "gva_source": src["gva_source"], "employment_source": src["employment_source"], "licence": src["licence"],
        "gold_musd_on_grid": round(total / 1e6, 1),
        "industry_gva_per_worker": {k: round(v) for k, v in sorted(rates.items(), key=lambda kv: -kv[1])},
        "by_sa2": sa2_rows,
        "excluded": "Ownership of dwellings (imputed rent) is not an industry and is not included.",
    }
    GRID.write_text(json.dumps(grid, separators=(",", ":")))
    print(f"Updated grid.geojson with gold: {total/1e6:,.0f} million AUD estimated on the grid")

    # cities: same resident-weighted sharing as city jobs
    cities = json.loads(CITIES.read_text())
    ucls = json.loads((RAW / "abs_ucl_2021.json").read_text())["ucls"]
    hex_props = {f["properties"]["id"]: f["properties"] for f in grid["features"]}
    members = assign_mesh_blocks(ucls, mbs, proj)
    mb_shares = overlap_shares(mbs, cells, proj, spacing)
    all_res = defaultdict(float)
    for i, (shares, _) in enumerate(mb_shares):
        for hid, v in shares.items():
            all_res[hid] += mbs[i]["persons"] * v
    for f in cities["features"]:
        p = f["properties"]
        city_res = defaultdict(float)
        for i in members.get(p["code"], []):
            for hid, v in mb_shares[i][0].items():
                city_res[hid] += mbs[i]["persons"] * v
        gold = 0.0
        for hid, cp in city_res.items():
            hp = hex_props.get(hid)
            if hp is None or all_res[hid] <= 0:
                continue
            gold += hp["gold_musd"] * min(cp / all_res[hid], 1.0)
        p["gold_musd"] = round(gold, 1)
        p["gold_estimated"] = True
        p["gold_per_job"] = round(gold * 1e6 / p["jobs_hex"]) if p.get("jobs_hex") else None
    cities["metadata"]["gold"] = {
        "estimated": True,
        "definition": "gold_musd: estimated yearly output (AUD million, 2020-21 prices) from the hex gold layer, shared "
                      "out to the city by where residents live, as for city jobs. gold_per_job = gold / jobs_hex.",
    }
    CITIES.write_text(json.dumps(cities, separators=(",", ":")))
    print("Updated cities.geojson with gold")


if __name__ == "__main__":
    main()
