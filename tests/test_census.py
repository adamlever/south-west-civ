import io
import json
import unittest
import zipfile

from swciv.build import OUT, RAW, build
from swciv.census import apportion, clip_to_convex, overlap_area, ring_area
from swciv.config import load_config
from swciv.fetch import parse_wa_mb_counts
from swciv.hexgrid import Projection, build_grid

SQUARE = [(0, 0), (4, 0), (4, 4), (0, 4)]  # counter-clockwise


class GeometryTests(unittest.TestCase):
    def test_ring_area(self):
        self.assertAlmostEqual(ring_area(SQUARE), 16)
        self.assertAlmostEqual(ring_area(SQUARE[::-1]), 16)  # unsigned

    def test_clip_inside_overlap_and_disjoint(self):
        inside = [(1, 1), (2, 1), (2, 2), (1, 2)]
        self.assertAlmostEqual(ring_area(clip_to_convex(inside, SQUARE)), 1)
        half = [(2, 0), (6, 0), (6, 4), (2, 4)]
        self.assertAlmostEqual(ring_area(clip_to_convex(half, SQUARE)), 8)
        far = [(10, 10), (11, 10), (11, 11)]
        self.assertEqual(ring_area(clip_to_convex(far, SQUARE)), 0)

    def test_concave_subject_area_is_exact(self):
        # an L shape of area 12 (a 4x4 square minus a 2x2 corner), wholly inside a big clip box
        ell = [(0, 0), (4, 0), (4, 2), (2, 2), (2, 4), (0, 4)]
        big = [(-1, -1), (5, -1), (5, 5), (-1, 5)]
        self.assertAlmostEqual(ring_area(clip_to_convex(ell, big)), 12)
        # clipped by the right half-plane x >= 2 leaves the 2x2 lower-right block
        right = [(2, -1), (5, -1), (5, 5), (2, 5)]
        self.assertAlmostEqual(ring_area(clip_to_convex(ell, right)), 4)

    def test_holes_are_subtracted(self):
        outer = [(0, 0), (4, 0), (4, 4), (0, 4)]
        hole = [(1, 1), (1, 3), (3, 3), (3, 1)]
        self.assertAlmostEqual(overlap_area([outer, hole], SQUARE), 16 - 4)


class ApportionTests(unittest.TestCase):
    def setUp(self):
        self.cfg = load_config()
        self.spacing = self.cfg["hex_spacing_km"]
        self.cells = build_grid(self.cfg["bbox"], self.spacing)
        self.proj = Projection(*self.cfg["bbox"].centre)

    def _mb(self, lon, lat, half_km, persons, dwellings=0):
        """A square Mesh Block of side 2*half_km centred on (lon, lat)."""
        pts = [(-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)]
        x0, y0 = self.proj.to_km(lon, lat)
        ring = [list(self.proj.to_lonlat(x0 + dx * half_km, y0 + dy * half_km)) for dx, dy in pts]
        return {"code": "t", "persons": persons, "dwellings": dwellings, "polygons": [[ring]]}

    def test_block_inside_one_hex_goes_wholly_to_it(self):
        c = self.cells[len(self.cells) // 2]
        out = apportion([self._mb(c.lon, c.lat, 0.5, 100, 40)], self.cells, self.proj, self.spacing)
        self.assertAlmostEqual(out["hexes"][c.id]["pop"], 100, places=6)
        self.assertAlmostEqual(out["hexes"][c.id]["dwellings"], 40, places=6)
        self.assertAlmostEqual(sum(h["pop"] for h in out["hexes"].values()), 100, places=6)

    def test_block_on_a_shared_edge_is_split_and_conserved(self):
        by_id = {c.id: c for c in self.cells}
        a = next(c for c in self.cells if f"{c.q + 1},{c.r}" in by_id)
        b = by_id[f"{a.q + 1},{a.r}"]
        mid = ((a.lon + b.lon) / 2, (a.lat + b.lat) / 2)  # on the shared vertical edge
        out = apportion([self._mb(*mid, 1.0, 200)], self.cells, self.proj, self.spacing)["hexes"]
        self.assertAlmostEqual(out[a.id]["pop"], 100, places=4)
        self.assertAlmostEqual(out[b.id]["pop"], 100, places=4)
        self.assertAlmostEqual(sum(h["pop"] for h in out.values()), 200, places=4)

    def test_block_outside_grid_is_reported_not_added(self):
        out = apportion([self._mb(110.0, -30.0, 1.0, 50)], self.cells, self.proj, self.spacing)
        self.assertEqual(out["stats"]["persons_on_grid"], 0)
        self.assertEqual(out["stats"]["mb_persons_total"], 50)


def _tiny_xlsx(rows: list[list]) -> bytes:
    """A minimal workbook with a 'Table 5' sheet (strings are shared strings, like the ABS file)."""
    strings: list[str] = []

    def sidx(s):
        strings.append(s)
        return len(strings) - 1

    xml_rows = []
    for i, row in enumerate(rows, start=1):
        cells = []
        for col, v in zip("ABCDEF", row):
            if v is None:
                continue
            if isinstance(v, str):
                cells.append(f'<c r="{col}{i}" t="s"><v>{sidx(v)}</v></c>')
            else:
                cells.append(f'<c r="{col}{i}"><v>{v}</v></c>')
        xml_rows.append(f'<row r="{i}">{"".join(cells)}</row>')
    ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("xl/workbook.xml", f'<workbook xmlns="{ns}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                   '<sheets><sheet name="Table 5" sheetId="1" r:id="rId1"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels", '<Relationships><Relationship Id="rId1" Type="x" Target="worksheets/sheet1.xml"/></Relationships>')
        z.writestr("xl/worksheets/sheet1.xml", f'<worksheet xmlns="{ns}"><sheetData>{"".join(xml_rows)}</sheetData></worksheet>')
        z.writestr("xl/sharedStrings.xml", f'<sst xmlns="{ns}">' + "".join(f"<si><t>{s}</t></si>" for s in strings) + "</sst>")
    return buf.getvalue()


class ParseTests(unittest.TestCase):
    def test_parse_counts_keeps_blank_area_rows_and_skips_headers_and_footers(self):
        data = _tiny_xlsx([
            ["Table 5. Western Australia"],
            ["MB_CODE_2021", "MB_CATEGORY_NAME_2021", "AREA_ALBERS_SQKM", "Dwelling", "Person", "State"],
            ["50000010000", "Residential", 0.0357, 32, 67, 5],
            ["50000020000", "Parkland", 0.5, 0, 0, 5],
            ["50000990000", "Offshore", None, 4, 6, 5],  # the ABS leaves area blank on a few rows
            ["© Commonwealth of Australia 2022"],
        ])
        out = parse_wa_mb_counts(data)
        self.assertEqual(set(out), {"50000010000", "50000020000", "50000990000"})
        self.assertEqual(out["50000010000"]["persons"], 67)
        self.assertEqual(out["50000010000"]["dwellings"], 32)
        self.assertIsNone(out["50000990000"]["area_sqkm"])


class RealDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads((RAW / "abs_mb_2021.json").read_text())
        cls.fc = build()

    def test_raw_cache_is_complete_abs_data(self):
        mbs = self.raw["mesh_blocks"]
        self.assertEqual(len(mbs), len({m["code"] for m in mbs}))
        self.assertTrue(all(m["code"].startswith("5") and len(m["code"]) == 11 for m in mbs))
        self.assertGreater(sum(m["persons"] for m in mbs), 150_000)

    def test_most_population_lands_on_the_grid(self):
        s = self.fc["metadata"]["census"]
        self.assertGreater(s["persons_on_grid"] / s["mb_persons_total"], 0.97)
        self.assertLessEqual(s["persons_on_grid"], s["mb_persons_total"])
        total = sum(f["properties"]["pop"] for f in self.fc["features"])
        self.assertAlmostEqual(total, s["persons_on_grid"], delta=len(self.fc["features"]) * 0.05)  # 1 d.p. rounding

    def test_known_places_have_plausible_population(self):
        by_place = {f["properties"].get("place"): f["properties"] for f in self.fc["features"]}
        for town, floor in (("Busselton", 5000), ("Bunbury", 4000), ("Margaret River", 5000), ("Dunsborough", 3000)):
            self.assertGreater(by_place[town]["pop"], floor, town)
        self.assertTrue(all(f["properties"]["pop"] >= 0 for f in self.fc["features"]))

    def test_open_sea_hexes_are_empty_and_written_file_matches(self):
        for f in self.fc["features"]:
            if f["properties"]["terrain"] == "sea":
                self.assertLess(f["properties"]["pop"], 200)
        written = json.loads(OUT.read_text())
        self.assertEqual(written["metadata"]["census"], self.fc["metadata"]["census"])


class ViewerTests(unittest.TestCase):
    """The viewer is plain JS with no build step, so check the wiring the data relies on."""

    def test_population_mode_is_wired_up(self):
        site = OUT.parent.parent
        html, js = (site / "index.html").read_text(), (site / "app.js").read_text()
        self.assertIn('value="population"', html)
        for needle in ("layerMode === 'population'", "p.pop", "p.dwellings", "POP_STOPS", "m.census"):
            self.assertIn(needle, js)

    def test_properties_the_viewer_reads_exist_in_the_data(self):
        props = json.loads(OUT.read_text())["features"][0]["properties"]
        for key in ("pop", "dwellings", "terrain", "elev_m", "land_frac"):
            self.assertIn(key, props)


if __name__ == "__main__":
    unittest.main()
