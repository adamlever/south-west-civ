import json
import unittest

from swciv.build import CITIES_OUT, RAW, build_cities_fc
from swciv.cities import TIERS, tier_for
from swciv.geom import point_in_polygons, point_in_ring, ring_centroid


class GeomTests(unittest.TestCase):
    square = [(0, 0), (4, 0), (4, 4), (0, 4)]

    def test_point_in_ring(self):
        self.assertTrue(point_in_ring((2, 2), self.square))
        self.assertFalse(point_in_ring((5, 2), self.square))

    def test_hole_is_outside(self):
        hole = [(1, 1), (3, 1), (3, 3), (1, 3)]
        self.assertFalse(point_in_polygons((2, 2), [[self.square, hole]]))
        self.assertTrue(point_in_polygons((0.5, 0.5), [[self.square, hole]]))

    def test_centroid(self):
        cx, cy = ring_centroid(self.square)
        self.assertAlmostEqual(cx, 2)
        self.assertAlmostEqual(cy, 2)


class TierTests(unittest.TestCase):
    def test_tier_boundaries(self):
        self.assertEqual(tier_for(75000), "Major city")
        self.assertEqual(tier_for(50000), "Major city")
        self.assertEqual(tier_for(49999), "City")
        self.assertEqual(tier_for(10000), "City")
        self.assertEqual(tier_for(9999), "Town")
        self.assertEqual(tier_for(5000), "Town")
        self.assertEqual(tier_for(4999), "Small town")
        self.assertEqual(tier_for(1000), "Small town")
        self.assertEqual(tier_for(999), "Locality")
        self.assertEqual(tier_for(0), "Locality")
        self.assertEqual([t[1] for t in TIERS][-1], "Locality")


class CitiesRealDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fc = build_cities_fc()
        cls.cities = {f["properties"]["name"]: f["properties"] for f in cls.fc["features"]}

    def test_city_count_and_yarloop_excluded(self):
        self.assertEqual(len(self.cities), 26)
        self.assertNotIn("Yarloop", self.cities)
        self.assertEqual([e["name"] for e in self.fc["metadata"]["cities"]["excluded_mostly_off_grid"]], ["Yarloop"])

    def test_population_matches_published_ucl_figures(self):
        # ABS 2021 Census QuickStats, Urban Centres and Localities: Bunbury 75,196; Busselton 27,233; Margaret River 7,430
        for name, published in (("Bunbury", 75196), ("Busselton", 27233), ("Margaret River", 7430)):
            self.assertLess(abs(self.cities[name]["population"] - published) / published, 0.01, name)

    def test_tiers(self):
        self.assertEqual(self.cities["Bunbury"]["tier"], "Major city")
        self.assertEqual(self.cities["Busselton"]["tier"], "City")
        self.assertEqual(self.cities["Margaret River"]["tier"], "Town")
        for c in self.cities.values():
            self.assertEqual(c["tier"], tier_for(c["population"]))

    def test_districts_are_real_categories_and_shares_valid(self):
        allowed = {"Commercial", "Industrial", "Education", "Health", "Parkland"}
        for c in self.cities.values():
            for d in c["land_use_districts"]:
                self.assertIn(d["district"], allowed)
                self.assertGreater(d["mesh_blocks"], 0)
            shares = [d["share"] for d in c["top_industries"]]
            self.assertEqual(shares, sorted(shares, reverse=True))
            self.assertLessEqual(sum(shares), 1.0 + 1e-9)
            self.assertLessEqual(len(c["top_industries"]), 3)
        bunbury = {d["district"] for d in self.cities["Bunbury"]["land_use_districts"]}
        self.assertTrue({"Commercial", "Industrial", "Education", "Health"} <= bunbury)

    def test_written_file_matches_build(self):
        written = json.loads(CITIES_OUT.read_text())
        self.assertEqual(written["metadata"]["cities"], self.fc["metadata"]["cities"])
        self.assertEqual(len(written["features"]), len(self.fc["features"]))

    def test_viewer_has_cities_toggle(self):
        site = CITIES_OUT.parent.parent
        self.assertIn('id="cities"', (site / "index.html").read_text())
        js = (site / "app.js").read_text()
        for needle in ("data/cities.geojson", "cityTooltip", "top_industries", "land_use_districts"):
            self.assertIn(needle, js)


if __name__ == "__main__":
    unittest.main()
