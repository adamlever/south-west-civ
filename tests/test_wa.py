import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GRID = ROOT / "site" / "wa" / "data" / "grid.geojson"


class WAOverviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fc = json.loads(GRID.read_text())

    def test_grid_size_and_spacing(self):
        m = self.fc["metadata"]
        self.assertEqual(m["hex_spacing_km"], 25.0)
        self.assertEqual(len(self.fc["features"]), m["hexes"])
        self.assertGreater(m["hexes"], 5000)

    def test_every_hex_has_elevation_and_terrain(self):
        for f in self.fc["features"]:
            p = f["properties"]
            self.assertIsNotNone(p["elev_m"])
            self.assertIn(p["terrain"], ("sea", "plains", "hills", "highlands"))
            ring = f["geometry"]["coordinates"][0]
            self.assertEqual(len(ring), 7)
            self.assertEqual(ring[0], ring[-1])

    def test_land_and_sea_both_present(self):
        terrains = {f["properties"]["terrain"] for f in self.fc["features"]}
        self.assertIn("sea", terrains)
        self.assertTrue({"plains", "hills", "highlands"} <= terrains)

    def test_known_places(self):
        # Perth area should be land and low; the open ocean west of Perth should be sea.
        def nearest(lon, lat):
            return min(self.fc["features"], key=lambda f: (f["properties"]["lon"] - lon) ** 2 + (f["properties"]["lat"] - lat) ** 2)["properties"]
        self.assertNotEqual(nearest(115.86, -31.95)["terrain"], "sea")
        self.assertEqual(nearest(113.5, -31.0)["terrain"], "sea")
        # Inland Pilbara is high ground
        self.assertGreater(nearest(118.5, -22.8)["elev_m"], 300)

    def test_hexes_stay_west_of_129(self):
        for f in self.fc["features"]:
            self.assertLessEqual(f["properties"]["lon"], 129.0)

    def test_pages_link_each_other(self):
        self.assertIn('href="wa/"', (ROOT / "site" / "index.html").read_text())
        self.assertIn('href="../"', (ROOT / "site" / "wa" / "index.html").read_text())


if __name__ == "__main__":
    unittest.main()
