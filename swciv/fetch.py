"""Download the raw open data used by the build and cache it under data/raw/.

Run `make fetch` only when refreshing; `make build` works offline from the cache.

Sources
- Elevation: Open-Meteo Elevation API (Copernicus DEM GLO-90, CC BY 4.0).
  Sea reads as 0 m.
- Places: OpenStreetMap via Overpass API (ODbL).
- Census: ABS Census 2021 Mesh Block counts (persons, dwellings; CC BY 4.0) joined to
  ASGS 2021 Mesh Block boundaries from the ABS ArcGIS service (CC BY 4.0).
"""
from __future__ import annotations

import datetime as dt
import io
import json
import re
import xml.etree.ElementTree as ET
import zipfile
import time
import urllib.parse
import urllib.request

from .config import ROOT, load_config
from .hexgrid import build_grid, sample_points

RAW = ROOT / "data" / "raw"
UA = "south-west-civ/0.1 (https://github.com/adamlever/south-west-civ)"
OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
]
ELEVATION_URL = "https://api.open-meteo.com/v1/elevation"
MB_COUNTS_URL = ("https://www.abs.gov.au/census/guide-census-data/mesh-block-counts/2021/"
                 "Mesh%20Block%20Counts%2C%202021.xlsx")
MB_BOUNDARY_URL = "https://geo.abs.gov.au/arcgis/rest/services/ASGS2021/MB/FeatureServer/0/query"
MB_PAGE = 2000  # service maxRecordCount
MB_SIMPLIFY_DEG = 0.0002  # about 20 m: vertex thinning done by the ABS service
BATCH = 100  # Open-Meteo's per-request coordinate limit


def _get(url: str, data: bytes | None = None, timeout: int = 60) -> bytes:
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _retry(fn, attempts: int = 4):
    for i in range(attempts):
        try:
            return fn()
        except Exception as exc:  # network flakiness is expected
            if i == attempts - 1:
                raise
            print(f"  retry after error: {exc}")
            time.sleep(2 * (i + 1))


def fetch_elevation(cfg: dict) -> None:
    bbox, spacing = cfg["bbox"], cfg["hex_spacing_km"]
    cells = build_grid(bbox, spacing)
    points = [(c.id, lon, lat) for c in cells for lon, lat in sample_points(c, bbox, spacing)]
    values: list[float] = []
    for i in range(0, len(points), BATCH):
        chunk = points[i:i + BATCH]
        qs = urllib.parse.urlencode({
            "latitude": ",".join(f"{lat:.5f}" for _, _, lat in chunk),
            "longitude": ",".join(f"{lon:.5f}" for _, lon, _ in chunk),
        })
        body = json.loads(_retry(lambda: _get(f"{ELEVATION_URL}?{qs}")))
        values.extend(body["elevation"])
        print(f"  elevation {len(values)}/{len(points)}", flush=True)
        time.sleep(0.3)
    out: dict[str, list[float]] = {}
    for (cid, _, _), v in zip(points, values):
        out.setdefault(cid, []).append(v)
    payload = {
        "source": "Open-Meteo Elevation API (Copernicus DEM GLO-90), CC BY 4.0",
        "fetched": dt.date.today().isoformat(),
        "spacing_km": spacing,
        "samples_per_cell": "centre + 6 points at 0.6 x radius toward each corner",
        "elevation_m_by_cell": out,
    }
    (RAW / "elevation.json").write_text(json.dumps(payload, separators=(",", ":")))


def fetch_places(cfg: dict) -> None:
    b = cfg["bbox"]
    types = "|".join(cfg["town_place_types"])
    query = (f'[out:json][timeout:60];node["place"~"^({types})$"]'
             f'({b.south},{b.west},{b.north},{b.east});out;')
    data = urllib.parse.urlencode({"data": query}).encode()
    last = None
    for url in OVERPASS_ENDPOINTS:
        try:
            body = json.loads(_retry(lambda: _get(url, data, timeout=60), attempts=2))
            break
        except Exception as exc:
            last = exc
            print(f"  {url} failed: {exc}")
    else:
        raise RuntimeError(f"all Overpass endpoints failed: {last}")
    places = [
        {"osm_id": e["id"], "name": e["tags"].get("name"), "place": e["tags"]["place"],
         "lon": e["lon"], "lat": e["lat"]}
        for e in body["elements"] if e.get("tags", {}).get("name")
    ]
    places.sort(key=lambda p: (p["place"], p["name"]))
    payload = {
        "source": "OpenStreetMap contributors via Overpass API, ODbL",
        "fetched": dt.date.today().isoformat(),
        "places": places,
    }
    (RAW / "places.json").write_text(json.dumps(payload, indent=1))


def parse_wa_mb_counts(xlsx: bytes) -> dict[str, dict]:
    """Western Australia sheet ('Table 5') of the ABS Mesh Block counts workbook.

    Standard library only: reads the sheet XML and shared strings directly.
    Returns {mb_code: {"category", "area_sqkm", "dwellings", "persons"}}.
    """
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    z = zipfile.ZipFile(io.BytesIO(xlsx))
    wb = z.read("xl/workbook.xml").decode()
    rid = re.search(r'<sheet [^>]*name="Table 5"[^>]*r:id="([^"]+)"', wb).group(1)
    rels = z.read("xl/_rels/workbook.xml.rels").decode()
    target = re.search(r'<Relationship [^>]*Id="%s"[^>]*Target="([^"]+)"' % rid, rels)
    if not target:
        target = re.search(r'<Relationship [^>]*Target="([^"]+)"[^>]*Id="%s"' % rid, rels)
    sheet = "xl/" + target.group(1)
    strings = []
    for _, el in ET.iterparse(z.open("xl/sharedStrings.xml")):
        if el.tag == ns + "si":
            strings.append("".join(t.text or "" for t in el.iter(ns + "t")))
            el.clear()
    out: dict[str, dict] = {}
    for _, row in ET.iterparse(z.open(sheet)):
        if row.tag != ns + "row":
            continue
        vals = {}
        for c in row.findall(ns + "c"):
            col = re.match(r"[A-Z]+", c.get("r")).group()
            v = c.find(ns + "v")
            if v is None:
                continue
            vals[col] = strings[int(v.text)] if c.get("t") == "s" else v.text
        row.clear()
        code = vals.get("A", "")
        if re.fullmatch(r"\d{11}", code) and "D" in vals and "E" in vals:
            out[code] = {"category": vals.get("B"), "area_sqkm": float(vals["C"]) if "C" in vals else None,
                         "dwellings": int(float(vals["D"])), "persons": int(float(vals["E"]))}
    return out


def _round_ring(ring, nd=5):
    return [[round(x, nd), round(y, nd)] for x, y in ring]


def fetch_census(cfg: dict) -> None:
    """Mesh Block persons and dwellings plus boundaries for every WA Mesh Block
    touching the region bbox (padded 0.06 degrees so edge hexes are complete)."""
    b = cfg["bbox"]
    pad = 0.06
    env = f"{b.west - pad},{b.south - pad},{b.east + pad},{b.north + pad}"
    print("  downloading ABS Mesh Block counts (about 15 MB)...", flush=True)
    counts = parse_wa_mb_counts(_retry(lambda: _get(MB_COUNTS_URL, timeout=300)))
    print(f"  {len(counts)} WA Mesh Blocks in the counts file")
    mbs, seen, offset = [], set(), 0  # the service can repeat a feature across pages: dedupe by code
    while True:
        qs = urllib.parse.urlencode({
            "where": "state_code_2021='5'", "geometry": env, "geometryType": "esriGeometryEnvelope",
            "inSR": 4326, "spatialRel": "esriSpatialRelIntersects",
            "outFields": "mb_code_2021,sa2_name_2021", "outSR": 4326, "geometryPrecision": 5,
            "maxAllowableOffset": MB_SIMPLIFY_DEG, "orderByFields": "objectid",
            "resultRecordCount": MB_PAGE, "resultOffset": offset, "f": "geojson"})
        body = json.loads(_retry(lambda: _get(f"{MB_BOUNDARY_URL}?{qs}", timeout=120)))
        feats = body["features"]
        for f in feats:
            code = f["properties"]["mb_code_2021"]
            if code in seen:
                continue
            seen.add(code)
            if code not in counts:
                raise RuntimeError(f"Mesh Block {code} has boundaries but no counts")
            g = f["geometry"]
            polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
            c = counts[code]
            mbs.append({"code": code, "sa2": f["properties"]["sa2_name_2021"], "category": c["category"],
                        "area_sqkm": c["area_sqkm"], "persons": c["persons"], "dwellings": c["dwellings"],
                        "polygons": [[_round_ring(r) for r in poly] for poly in polys]})
        print(f"  boundaries {len(mbs)}", flush=True)
        if len(feats) < MB_PAGE and not body.get("exceededTransferLimit"):
            break
        offset += len(feats)
    expected = json.loads(_retry(lambda: _get(f"{MB_BOUNDARY_URL}?" + urllib.parse.urlencode({
        "where": "state_code_2021='5'", "geometry": env, "geometryType": "esriGeometryEnvelope",
        "inSR": 4326, "spatialRel": "esriSpatialRelIntersects", "returnCountOnly": "true", "f": "json"}))))["count"]
    if len(mbs) != expected:
        raise RuntimeError(f"expected {expected} Mesh Blocks, got {len(mbs)}")
    mbs.sort(key=lambda m: m["code"])
    payload = {
        "source": "ABS Census 2021 Mesh Block counts and ASGS Edition 3 (2021) Mesh Block boundaries, CC BY 4.0",
        "counts_url": MB_COUNTS_URL,
        "boundary_url": MB_BOUNDARY_URL,
        "fetched": dt.date.today().isoformat(),
        "census_night": "2021-08-10",
        "counts": "persons = usual residents; dwellings = dwelling count; both as released (confidentialised) by the ABS",
        "boundary_simplification_deg": MB_SIMPLIFY_DEG,
        "bbox_padding_deg": pad,
        "mesh_blocks": mbs,
    }
    (RAW / "abs_mb_2021.json").write_text(json.dumps(payload, separators=(",", ":")))


def main(argv: list[str] | None = None) -> None:
    import sys
    what = (argv if argv is not None else sys.argv[1:]) or ["places", "elevation", "census"]
    RAW.mkdir(parents=True, exist_ok=True)
    cfg = load_config()
    if "places" in what:
        print("Fetching places...")
        fetch_places(cfg)
    if "census" in what:
        print("Fetching ABS census (Mesh Blocks)...")
        fetch_census(cfg)
    if "elevation" in what:
        print("Fetching elevation...")
        fetch_elevation(cfg)


if __name__ == "__main__":
    main()
