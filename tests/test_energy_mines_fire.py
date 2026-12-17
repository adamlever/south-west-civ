"""Power stations and batteries, mines and quarries, and past fires (milestone 4b).

Checks the committed outputs, so it runs with the standard library only.
"""
import gzip
import json
import unittest

from swciv.build import CITIES_OUT, OUT, ROOT

SITE = OUT.parent


def load(path):
    return json.loads(path.read_text())


class GeneratorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fc = load(SITE / "generators.geojson")

    def test_source_and_licence(self):
        m = self.fc["metadata"]
        self.assertIn("WARDA", m["source"])
        self.assertTrue(m["licence"] and m["service_data_date"])

    def test_operating_only_with_details(self):
        self.assertEqual(len(self.fc["features"]), self.fc["metadata"]["features"])
        self.assertGreaterEqual(len(self.fc["features"]), 5)
        for f in self.fc["features"]:
            p = f["properties"]
            self.assertTrue(p["status"].startswith("Operational"), p["name"])
            for key in ("name", "type", "capacity_mw", "operator"):
                self.assertIn(key, p)
            self.assertIn(p["type"], {"Coal", "Gas", "Diesel", "Battery", "Solar", "Wind"})
            lon, lat = f["geometry"]["coordinates"]
            self.assertTrue(114.9 <= lon <= 116.7 and -35.05 <= lat <= -32.95, p["name"])

    def test_batteries_are_included(self):
        self.assertIn("Battery", self.fc["metadata"]["count_by_type"])


class MineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fc = load(SITE / "mines.geojson")

    def test_source_and_licence(self):
        m = self.fc["metadata"]
        self.assertIn("DMIRS-001", m["source"])
        self.assertIn("CC BY 4.0", m["licence"])

    def test_operating_sites_split_by_kind(self):
        kinds = self.fc["metadata"]["count_by_kind"]
        self.assertEqual(set(kinds), {"Mine", "Quarry or pit", "Processing plant"})
        self.assertEqual(sum(kinds.values()), len(self.fc["features"]))
        for f in self.fc["features"]:
            p = f["properties"]
            self.assertEqual(p["status"], "Operating")
            self.assertTrue(p["name"])
            lon, lat = f["geometry"]["coordinates"]
            self.assertTrue(114.9 <= lon <= 116.7 and -35.05 <= lat <= -32.95, p["name"])

    def test_quarries_are_construction_materials(self):
        for f in self.fc["features"]:
            p = f["properties"]
            if p["kind"] == "Quarry or pit":
                self.assertEqual(p["commodity_group"], "Construction Material", p["name"])
            if p["kind"] == "Mine":
                self.assertNotEqual(p["commodity_group"], "Construction Material", p["name"])


class FireHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fc = load(SITE / "fire_history.geojson")
        cls.meta = cls.fc["metadata"]

    def test_source_and_licence(self):
        self.assertIn("Bushfire Historical Extents", self.meta["source"])
        self.assertIn("CC BY 4.0", self.meta["licence"])
        self.assertTrue(self.meta["service_data_date"])

    def test_years_are_recent_and_consistent(self):
        ref = self.meta["reference_year"]
        first = self.meta["first_year_shown"]
        self.assertEqual(len(self.fc["features"]), self.meta["features"])
        for f in self.fc["features"]:
            p = f["properties"]
            self.assertTrue(first <= p["last_year"] <= ref, p)
            self.assertEqual(p["years_since"], ref - p["last_year"])
            if p["previous_year"] is not None:
                self.assertLess(p["previous_year"], p["last_year"])
            self.assertEqual(f["geometry"]["type"], "MultiPolygon")

    def test_areas_add_up_and_recent_is_less_than_all_time(self):
        total = sum(self.meta["area_km2_by_last_fire_year"].values())
        self.assertAlmostEqual(total, self.meta["area_km2_shown"], delta=0.02 * self.meta["area_km2_shown"])
        recent = self.meta["area_km2_burnt_since_" + self.meta["recent_from"]]
        self.assertGreater(recent, 0)
        self.assertLess(recent, self.meta["area_km2_shown"])
        self.assertLess(self.meta["area_km2_shown"], self.meta["area_km2_ever_recorded"])
        self.assertLess(self.meta["area_km2_ever_recorded"], self.meta["region_box_km2"])

    def test_raw_extracts_cached(self):
        for name in ("nbic_bushfire_historical_extents_v5", "warda_energy_projects", "minedex", "ga_major_power_stations"):
            path = ROOT / "data" / "raw" / f"{name}.geojson.gz"
            self.assertTrue(path.exists(), name)
            with gzip.open(path, "rt", encoding="utf-8") as fh:
                d = json.load(fh)
            self.assertTrue(d["licence"] and d["source"] and d["features"], name)


class CityPanelDataTests(unittest.TestCase):
    def test_cities_have_nearest_sites_and_last_fire(self):
        cities = load(CITIES_OUT)
        for f in cities["features"]:
            p = f["properties"]
            for key in ("nearest_generator", "nearest_mine", "last_fire_nearby"):
                self.assertIn(key, p, p["name"])
            self.assertGreaterEqual(p["nearest_generator"]["km"], 0)
            self.assertGreaterEqual(p["nearest_mine"]["km"], 0)
            if p["last_fire_nearby"]:
                self.assertRegex(p["last_fire_nearby"]["date"], r"^\d{4}-\d{2}-\d{2}$")
                if p["last_fire_inside_city"]:
                    self.assertLessEqual(p["last_fire_inside_city"], p["last_fire_nearby"]["date"])


class ViewerTests(unittest.TestCase):
    def test_viewer_wiring(self):
        site = SITE.parent
        html, js = (site / "index.html").read_text(), (site / "app.js").read_text()
        for needle in ('id="firehist"', 'id="generators"', 'id="mines"'):
            self.assertIn(needle, html)
        for needle in ("data/fire_history.geojson", "data/generators.geojson", "data/mines.geojson",
                       "FIRE_CLASSES", "GEN_STYLE", "MINE_STYLE", "nearest_generator", "last_fire_nearby"):
            self.assertIn(needle, js)


if __name__ == "__main__":
    unittest.main()
