import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GRID = ROOT / "site" / "data" / "grid.geojson"
CITIES = ROOT / "site" / "data" / "cities.geojson"


class GoldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.grid = json.loads(GRID.read_text())
        cls.cities = json.loads(CITIES.read_text())

    def test_every_hex_has_gold(self):
        for f in self.grid["features"]:
            g = f["properties"]["gold_musd"]
            self.assertGreaterEqual(g, 0)
            if not f["properties"].get("jobs"):
                self.assertLessEqual(g, 0.05)  # rounding only

    def test_gold_total_matches_sa2s_within_clipping(self):
        # SA2s along the region edge extend beyond the grid, so the grid holds a little less
        meta = self.grid["metadata"]["gold"]
        hexes = sum(f["properties"]["gold_musd"] for f in self.grid["features"])
        sa2 = sum(r["gold_musd"] for r in meta["by_sa2"])
        self.assertGreater(hexes, 0.7 * sa2)
        self.assertLessEqual(hexes, sa2 * 1.01)

    def test_estimate_labelled(self):
        self.assertTrue(self.grid["metadata"]["gold"]["estimated"])
        self.assertTrue(self.cities["metadata"]["gold"]["estimated"])

    def test_rates_are_plausible(self):
        rates = self.grid["metadata"]["gold"]["industry_gva_per_worker"]
        self.assertEqual(len(rates), 19)
        for v in rates.values():
            self.assertTrue(50_000 < v < 2_000_000)
        self.assertEqual(max(rates, key=rates.get), "Mining")

    def test_cities_have_gold(self):
        for f in self.cities["features"]:
            p = f["properties"]
            self.assertIn("gold_musd", p)
            self.assertTrue(p["gold_estimated"])
            if p.get("jobs_hex"):
                self.assertGreater(p["gold_musd"], 0)

    def test_viewer_has_gold_mode(self):
        html = (ROOT / "site" / "index.html").read_text()
        js = (ROOT / "site" / "app.js").read_text()
        self.assertIn('value="gold"', html)
        self.assertIn("goldColour", js)
        self.assertIn("An estimate, not a measured figure", js)


if __name__ == "__main__":
    unittest.main()
