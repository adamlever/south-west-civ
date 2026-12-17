import json
import unittest

from swciv.build import CITIES_OUT, OUT, build_cities_fc


class CityDetailTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fc = build_cities_fc()
        cls.cities = {f["properties"]["name"]: f["properties"] for f in cls.fc["features"]}
        cls.grid = json.loads(OUT.read_text())

    def test_every_city_has_detail_numbers(self):
        for c in self.cities.values():
            for key in ("citizens", "residents_hex", "jobs_hex", "jobs_per_resident", "jobs_estimated"):
                self.assertIn(key, c, c["name"])
            self.assertEqual(c["citizens"], c["population"])
            self.assertTrue(c["jobs_estimated"])
            self.assertGreaterEqual(c["jobs_hex"], 0)

    def test_residents_from_hex_data_match_citizens(self):
        # both come from the same Mesh Block residents, so they agree apart from rounding
        for c in self.cities.values():
            self.assertAlmostEqual(c["residents_hex"], c["citizens"], delta=1.0, msg=c["name"])

    def test_ratio_is_jobs_over_residents(self):
        for c in self.cities.values():
            self.assertAlmostEqual(c["jobs_per_resident"], c["jobs_hex"] / c["residents_hex"], delta=0.001, msg=c["name"])
            self.assertTrue(0 < c["jobs_per_resident"] < 1.5, c["name"])

    def test_city_jobs_do_not_exceed_jobs_on_the_grid(self):
        total = sum(c["jobs_hex"] for c in self.cities.values())
        self.assertLessEqual(total, self.grid["metadata"]["jobs"]["jobs_on_grid"] + 1)
        self.assertGreater(total, 0)

    def test_top_cities(self):
        by_citizens = sorted(self.cities.values(), key=lambda c: -c["citizens"])[:2]
        self.assertEqual([c["name"] for c in by_citizens], ["Bunbury", "Busselton"])
        by_jobs = sorted(self.cities.values(), key=lambda c: -c["jobs_hex"])[:2]
        self.assertEqual([c["name"] for c in by_jobs], ["Bunbury", "Busselton"])

    def test_written_file_has_detail_numbers(self):
        written = json.loads(CITIES_OUT.read_text())
        for f in written["features"]:
            self.assertIn("jobs_hex", f["properties"])

    def test_viewer_has_detail_panel(self):
        site = CITIES_OUT.parent.parent
        html, js = (site / "index.html").read_text(), (site / "app.js").read_text()
        self.assertIn('id="city-detail"', html)
        self.assertIn('id="city-close"', html)
        for needle in ("showCity", "jobs_hex", "jobs_per_resident", "residents_hex", "estimated"):
            self.assertIn(needle, js)
        self.assertIn("@media (max-width: 700px)", (site / "style.css").read_text())


if __name__ == "__main__":
    unittest.main()
