import json
import unittest

from swciv.build import OUT, RAW, build
from swciv.census import apportion_jobs
from swciv.config import load_config
from swciv.hexgrid import Projection, build_grid


def square(lon, lat, half_km, proj):
    x0, y0 = proj.to_km(lon, lat)
    pts = [(-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)]
    return [[list(proj.to_lonlat(x0 + dx * half_km, y0 + dy * half_km)) for dx, dy in pts]]


class JobsApportionTests(unittest.TestCase):
    """Synthetic SA2s and Mesh Blocks on the real grid, to pin down the method."""

    def setUp(self):
        cfg = load_config()
        self.spacing = cfg["hex_spacing_km"]
        self.cells = build_grid(cfg["bbox"], self.spacing)
        self.proj = Projection(*cfg["bbox"].centre)
        self.c = self.cells[len(self.cells) // 2]

    def _run(self, sa2s, mbs):
        return apportion_jobs(sa2s, mbs, self.cells, self.proj, self.spacing)

    def test_jobs_follow_residents_within_an_sa2(self):
        # one SA2 (a big square) holding two Mesh Blocks: 300 and 100 residents, in different hexes
        by_id = {c.id: c for c in self.cells}
        clon, clat = load_config()["bbox"].centre
        a = min(self.cells, key=lambda c: (c.lon - clon) ** 2 + (c.lat - clat) ** 2)  # central hex, so the SA2 fits on the grid
        b = by_id[f"{a.q + 2},{a.r}"]
        sa2 = {"code": "5", "name": "S", "jobs": 400, "polygons": [square(a.lon, a.lat, 20, self.proj)]}
        mbs = [{"code": "m1", "sa2": "S", "persons": 300, "polygons": [square(a.lon, a.lat, 0.5, self.proj)]},
               {"code": "m2", "sa2": "S", "persons": 100, "polygons": [square(b.lon, b.lat, 0.5, self.proj)]}]
        out = self._run([sa2], mbs)
        self.assertAlmostEqual(out["hexes"][a.id], 300, places=3)
        self.assertAlmostEqual(out["hexes"][b.id], 100, places=3)
        self.assertEqual(out["sa2s"][0]["share_basis"], "residents")

    def test_sa2_total_is_conserved_when_inside_the_grid(self):
        sa2 = {"code": "5", "name": "S", "jobs": 1234, "polygons": [square(self.c.lon, self.c.lat, 8, self.proj)]}
        mbs = [{"code": "m1", "sa2": "S", "persons": 50, "polygons": [square(self.c.lon, self.c.lat, 3, self.proj)]}]
        out = self._run([sa2], mbs)
        self.assertAlmostEqual(sum(out["hexes"].values()), 1234, places=3)

    def test_sa2_without_residents_falls_back_to_area(self):
        sa2 = {"code": "5", "name": "S", "jobs": 90, "polygons": [square(self.c.lon, self.c.lat, 1.0, self.proj)]}
        out = self._run([sa2], [])
        self.assertEqual(out["sa2s"][0]["share_basis"], "area")
        self.assertAlmostEqual(sum(out["hexes"].values()), 90, places=3)

    def test_sa2_outside_the_grid_places_nothing(self):
        sa2 = {"code": "5", "name": "S", "jobs": 500, "polygons": [square(110.0, -30.0, 5, self.proj)]}
        out = self._run([sa2], [])
        self.assertEqual(sum(out["hexes"].values()), 0)


class JobsRealDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads((RAW / "abs_wpp_sa2_2021.json").read_text())
        cls.fc = build()

    def test_raw_cache_is_abs_sa2_jobs(self):
        sa2s = self.raw["sa2s"]
        self.assertEqual(len(sa2s), len({s["code"] for s in sa2s}))
        self.assertTrue(all(len(s["code"]) == 9 and s["jobs"] >= 0 for s in sa2s))
        for s in sa2s:  # components add to the total, within ABS random adjustments
            self.assertLessEqual(abs(s["full_time"] + s["part_time"] + s["away_from_work"] + s["hours_not_stated"] - s["jobs"]), 10)

    def test_jobs_on_grid_do_not_exceed_sa2_totals_and_match_hexes(self):
        j = self.fc["metadata"]["jobs"]
        self.assertLessEqual(j["jobs_on_grid"], j["sa2_jobs_total"])
        self.assertGreater(j["jobs_on_grid"] / j["sa2_jobs_total"], 0.8)
        self.assertAlmostEqual(sum(f["properties"]["jobs"] for f in self.fc["features"]), j["jobs_on_grid"],
                               delta=len(self.fc["features"]) * 0.05)
        for r in j["by_sa2"]:
            self.assertLessEqual(r["jobs_on_grid"], r["jobs"] + 0.1)
            self.assertTrue(0 <= r["share_on_grid"] <= 1)

    def test_jobs_are_flagged_as_estimated_and_viewer_has_jobs_mode(self):
        self.assertTrue(self.fc["metadata"]["jobs"]["estimated"])
        site = OUT.parent.parent
        self.assertIn('value="jobs"', (site / "index.html").read_text())
        for needle in ("layerMode === 'jobs'", "p.jobs", "JOB_STOPS", "m.jobs"):
            self.assertIn(needle, (site / "app.js").read_text())

    def test_bunbury_is_the_biggest_jobs_area(self):
        top = max(self.fc["features"], key=lambda f: f["properties"]["jobs"])["properties"]
        self.assertGreater(top["jobs"], 8000)
        self.assertTrue(all(f["properties"]["jobs"] >= 0 for f in self.fc["features"]))


if __name__ == "__main__":
    unittest.main()
