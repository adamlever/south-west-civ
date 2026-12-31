"""Resumable, rate-limited elevation fetch for the WA overview grid.

Writes each batch of 100 sample elevations to data/raw/wa_elevation_chunks/<start>.json
as soon as it arrives, so an interruption loses at most one batch. Skips batches already
saved. Waits for the next hour when Open-Meteo reports its hourly limit.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request

from .config import ROOT
from .hexgrid import build_grid, sample_points
from .wa import BATCH, ELEVATION_URL, SPACING_KM, WA_BBOX

CHUNKS = ROOT / "data" / "raw" / "wa_elevation_chunks"


def points():
    cells = build_grid(WA_BBOX, SPACING_KM)
    return [(c.id, lon, lat) for c in cells for lon, lat in sample_points(c, WA_BBOX, SPACING_KM)]


def main(start_at: int = 0) -> None:
    CHUNKS.mkdir(parents=True, exist_ok=True)
    pts = points()
    for i in range(start_at, len(pts), BATCH):
        path = CHUNKS / f"{i:06d}.json"
        if path.exists():
            continue
        chunk = pts[i:i + BATCH]
        qs = urllib.parse.urlencode({
            "latitude": ",".join(f"{lat:.5f}" for _, _, lat in chunk),
            "longitude": ",".join(f"{lon:.5f}" for _, lon, _ in chunk),
        })
        while True:
            try:
                req = urllib.request.Request(f"{ELEVATION_URL}?{qs}", headers={"User-Agent": "south-west-civ/0.1"})
                with urllib.request.urlopen(req, timeout=60) as r:
                    body = json.loads(r.read())
                if "elevation" in body and len(body["elevation"]) == len(chunk):
                    break
                reason = str(body.get("reason", body))
            except urllib.error.HTTPError as e:
                reason = f"HTTP {e.code}"
            except Exception as e:
                reason = str(e)
            wait = 600 if "Hourly" in reason or "Daily" in reason else 60
            print(f"  {i}: waiting {wait}s: {reason}", flush=True)
            time.sleep(wait)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(body["elevation"]))
        tmp.replace(path)
        if (i // BATCH) % 20 == 0:
            print(f"  saved batch starting {i}/{len(pts)}", flush=True)
        time.sleep(3.0)
    print("all batches saved", flush=True)


if __name__ == "__main__":
    import sys
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
