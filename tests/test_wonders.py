import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
W = ROOT / "site" / "data" / "wonders.geojson"


class WonderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fc = json.loads(W.read_text())
        cls.wonders = [f for f in cls.fc["features"] if f["properties"].get("feature") != "outline"]

    def test_every_wonder_has_a_published_rule_and_source(self):
        rules = self.fc["metadata"]["rules"]
        for f in self.wonders:
            p = f["properties"]
            self.assertIn(p["rule"], rules)
            self.assertEqual(p["rule_text"], rules[p["rule"]])
            self.assertTrue(p["source"])
            self.assertTrue(p["licence"])

    def test_national_park_rule(self):
        for f in self.wonders:
            if f["properties"]["rule"] == "W3":
                self.assertGreaterEqual(f["properties"]["area_km2_in_region"], 200)

    def test_state_heritage_rule(self):
        for f in self.wonders:
            if f["properties"]["rule"] == "W4":
                self.assertGreaterEqual(f["properties"]["area_km2_in_region"], 0.5)

    def test_counts_match_metadata(self):
        self.assertEqual(len(self.wonders), self.fc["metadata"]["wonders"])
        self.assertEqual(len(self.fc["heritage"]), self.fc["metadata"]["heritage_places"])
        self.assertGreater(len(self.fc["heritage"]), 100)

    def test_points_inside_region(self):
        for f in self.wonders + self.fc["heritage"]:
            lon, lat = f["geometry"]["coordinates"]
            self.assertTrue(114.9 <= lon <= 116.7 and -35.05 <= lat <= -32.95, f["properties"]["name"])

    def test_viewer_has_lenses_and_advisors(self):
        html = (ROOT / "site" / "index.html").read_text()
        js = (ROOT / "site" / "app.js").read_text()
        for lens in ("terrain", "economy", "fire", "tourism"):
            self.assertIn(f'data-lens="{lens}"', html)
        self.assertIn('id="advisor"', html)
        self.assertIn('id="wonders"', html)
        self.assertIn("advisorText", js)


if __name__ == "__main__":
    unittest.main()
