"""Parks, planned prescribed burns and the fire-exposure indicator (milestone 3).

These check the committed outputs, so they run with the standard library only.
"""
import gzip
import json
import unittest
from pathlib import Path

from swciv.build import CITIES_OUT, OUT, ROOT

SITE = OUT.parent
PARKS = SITE / "parks.geojson"
BURNS = SITE / "burns.geojson"


def load(path):
    return json.loads(Path(path).read_text())


class ParksTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parks = load(PARKS)
        cls.meta = cls.parks["metadata"]

    def test_source_licence_and_date_recorded(self):
        for key in ("source", "licence", "service_data_date", "fetched"):
            self.assertTrue(self.meta.get(key), key)
        self.assertIn("DBCA-011", self.meta["source"])

    def test_features_have_hover_fields(self):
        self.assertEqual(len(self.parks["features"]), self.meta["features"])
        self.assertGreater(len(self.parks["features"]), 1000)
        for f in self.parks["features"]:
            p = f["properties"]
            for key in ("name", "category", "tenure", "area_ha", "area_km2_in_region"):
                self.assertIn(key, p)
            self.assertTrue(p["category"])
            self.assertEqual(f["geometry"]["type"], "MultiPolygon")
            if p["name"]:
                self.assertIn("name_area_km2", p)

    def test_categories_are_known_and_areas_add_up(self):
        known = {"National Park", "Nature Reserve", "Conservation Park", "State Forest", "Timber Reserve",
                 "Section 5(1)(g) Reserve", "Section 5(1)(h) Reserve", "Marine Park",
                 "Section 34A Freehold", "Section 131 Freehold"}
        self.assertLessEqual(set(self.meta["area_km2_by_category"]), known)
        self.assertAlmostEqual(sum(self.meta["area_km2_by_category"].values()), self.meta["area_km2_total"], delta=1.0)
        total = sum(f["properties"]["area_km2_in_region"] for f in self.parks["features"])
        self.assertAlmostEqual(total, self.meta["area_km2_total"], delta=2.0)

    def test_named_park_area_is_sum_of_its_parcels(self):
        sums = {}
        for f in self.parks["features"]:
            p = f["properties"]
            if p["name"]:
                sums[p["name"]] = sums.get(p["name"], 0) + p["area_km2_in_region"]
        for f in self.parks["features"]:
            p = f["properties"]
            if p["name"]:
                self.assertAlmostEqual(p["name_area_km2"], sums[p["name"]], delta=0.05)

    def test_geometries_inside_region_and_rounded(self):
        for f in self.parks["features"][::20]:
            for poly in f["geometry"]["coordinates"]:
                for ring in poly:
                    for lon, lat in ring:
                        self.assertTrue(114.89 <= lon <= 116.71 and -35.06 <= lat <= -32.94, (lon, lat))
                        self.assertEqual(round(lon, 4), lon)

    def test_raw_extracts_are_cached_and_gzipped(self):
        for name in ("dbca_legislated_lands", "dbca_burn_options_3yr", "dbca_burn_options"):
            path = ROOT / "data" / "raw" / f"{name}.geojson.gz"
            self.assertTrue(path.exists(), name)
            with gzip.open(path, "rt", encoding="utf-8") as fh:
                d = json.load(fh)
            self.assertTrue(d["licence"] and d["source"])


class BurnsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.burns = load(BURNS)

    def test_planned_years_only_and_labelled_indicative(self):
        years = {f["properties"]["year"] for f in self.burns["features"]}
        self.assertEqual(years, {"2026/27", "2027/28", "2028/29"})
        self.assertEqual(set(self.burns["metadata"]["area_km2_by_year"]), years)
        self.assertIn("Indicative", self.burns["metadata"]["note"])
        self.assertIn("DBCA-009", self.burns["metadata"]["source"])

    def test_burn_fields(self):
        # burn ids are only assigned for the current program year
        ids = [f["properties"]["burnid"] for f in self.burns["features"] if f["properties"]["year"] == "2026/27"]
        self.assertTrue(all(ids))
        self.assertEqual(len(ids), len(set(ids)))
        for f in self.burns["features"]:
            p = f["properties"]
            for key in ("burnid", "year", "location", "status", "area_ha"):
                self.assertIn(key, p)
            self.assertGreater(p["area_ha"], 0)


class ExposureTests(unittest.TestCase):
    def test_every_hex_has_shares_between_0_and_1(self):
        grid = load(OUT)
        self.assertEqual(grid["metadata"]["exposure"]["edge_km"], 2.0)
        self.assertIn("not a BAL rating", grid["metadata"]["exposure"]["definition"])
        for f in grid["features"]:
            p = f["properties"]
            self.assertTrue(0 <= p["edge_share"] <= 1, p["id"])
            self.assertTrue(0 <= p["park_share"] <= 1, p["id"])

    def test_cities_have_park_figures(self):
        cities = load(CITIES_OUT)
        self.assertIn("parks", cities["metadata"])
        for f in cities["features"]:
            p = f["properties"]
            self.assertGreaterEqual(p["park_km2_within_2km"] + 0.01, p["park_km2_within_city"], p["name"])
            self.assertTrue(0 <= p["edge_share"] <= 1, p["name"])


class ViewerParksTests(unittest.TestCase):
    def test_viewer_wiring(self):
        site = SITE.parent
        html, js = (site / "index.html").read_text(), (site / "app.js").read_text()
        for needle in ('id="parks"', 'id="burns"', 'value="edge"', 'id="overlay-legend"'):
            self.assertIn(needle, html)
        for needle in ("data/parks.geojson", "data/burns.geojson", "PARK_COLOURS", "BURN_COLOURS",
                       "edge_share", "not a BAL rating", "park_km2_within_2km"):
            self.assertIn(needle, js)

    def test_every_park_category_has_a_colour(self):
        js = (SITE.parent / "app.js").read_text()
        for cat in load(PARKS)["metadata"]["area_km2_by_category"]:
            self.assertIn(f"'{cat}'", js, cat)


if __name__ == "__main__":
    unittest.main()
