import io, json, tempfile, unittest, xml.dom.minidom, zipfile
from pathlib import Path
from app import export, generate

def run(p, prev=None, **kw):
    return generate(p, prev, use_ai=False, **kw)

class Tests(unittest.TestCase):
    def check(self, out):
        for f in out["floors"]:
            xml.dom.minidom.parseString(f["svg"])
            self.assertIn("$INSUNITS\n70\n2", f["dxf"])
            for layer in ("WALLS", "DOORS", "WINDOWS", "FURNITURE", "DIMENSIONS", "ROOM_LABELS", "HATCH", "TITLE"):
                self.assertIn(f"\n{layer}\n", f["dxf"])
            self.assertIn("POLYLINE", f["dxf"])

    def test_basic(self):
        self.check(run("30x40 plot, 2 bedrooms, 1 bathroom, 1 kitchen, 1 living room"))

    def test_two_floors(self):
        out = run("30x40 plot, 3 bedrooms, 2 bathrooms, 2 floors")
        self.assertEqual(len(out["floors"]), 2)
        self.check(out)

    def test_three_floors_from_wording(self):
        out = run("30x40 plot, 3 bedrooms, generate first and second floor too")
        self.assertEqual([f["name"] for f in out["floors"]], ["Ground floor", "First floor", "Second floor"])
        self.check(out)

    def test_custom_sizes(self):
        out = run("30x40 plot, 18x17 living room, 12x12 bedroom")
        self.assertEqual(out["spec"]["bedrooms"], 2)
        self.assertEqual(out["spec"]["sizes"], {"living": [18, 17], "bedroom": [12, 12]})
        self.check(out)

    def test_change_redraws(self):
        a = run("30x40 plot, 2 bedrooms")
        b = run("add a study", a["spec"])
        self.assertEqual((b["spec"]["width"], b["spec"]["study"]), (30, 1))
        self.assertNotEqual(a["floors"][0]["svg"], b["floors"][0]["svg"])

    def test_regenerate_gives_new_layouts(self):
        p = "30x40 plot, 3 bedrooms, 2 bathrooms, 2 floors, dining, study"
        first = run(p)
        seen, spec = [first["signature"]], first["spec"]
        for i in range(5):
            nxt = run(p, spec, regenerate=True, variant=first["variant"] + 1 + i, avoid=seen)
            self.assertNotIn(nxt["signature"], seen)
            self.check(nxt)
            seen.append(nxt["signature"])
            first = {**first, "variant": nxt["variant"]}

    def test_many_distinct_layouts(self):
        from engine import build, params, DesignError
        from parser import understand
        spec = understand("30x40 plot, 3 bedrooms, 2 bathrooms, 2 floors, living room, kitchen, dining", None, False)
        sigs = set()
        for v in range(60):
            try:
                sigs.add(repr([[(r["name"], r["x"], r["y"], r["w"], r["d"]) for r in f["rooms"]] for f in build(spec, params(v))]))
            except DesignError:
                pass
        self.assertGreaterEqual(len(sigs), 55)

    def test_same_variant_is_repeatable(self):
        a, b = (run("30x40 plot, 3 bedrooms", variant=4) for _ in range(2))
        self.assertEqual(a["signature"], b["signature"])

    def test_every_variant_valid(self):
        for v in range(12):
            self.check(run("35x45 plot, 4 bedrooms, 3 bathrooms, 2 floors, dining, study, pooja", variant=v))

    def test_rejects(self):
        for p in ("0x40 plot", "30x40 plot, 40x40 living room", "20x25 plot, 4 bedrooms, 3 bathrooms"):
            with self.assertRaises(ValueError):
                run(p)

    # --- new features ---
    def test_metres_and_area_input(self):
        self.assertEqual((run("9x12 m plot, 2 bedrooms")["spec"]["width"], run("9x12 m plot")["spec"]["length"]), (29.5, 39.4))
        a = run("1200 sq ft house, 2 bedrooms")
        self.assertEqual((a["spec"]["width"], a["spec"]["length"]), (30, 40))
        self.assertTrue(a["spec"]["notes"])

    def test_form_overrides_text(self):
        out = generate("30x40 plot, 2 bedrooms", None, False, form={"bedrooms": 3, "floors": 2})
        self.assertEqual((out["spec"]["bedrooms"], out["spec"]["floors"]), (3, 2))
        out = generate("", None, False, form={"unit": "m", "width": 9, "length": 12, "bedrooms": 2})
        self.assertEqual(out["spec"]["width"], 29.5)

    def test_parking_garden_and_site_layers(self):
        out = run("35x60 plot, 3 bedrooms, parking, garden")
        self.assertEqual(out["spec"]["setbacks"]["front"], 17)
        d = out["floors"][0]["dxf"]
        self.assertIn("\nPARKING\n", d)
        self.assertIn("\nLANDSCAPE\n", d)
        self.assertIn("MAIN GATE", d)

    def test_summary_cost_and_vastu(self):
        out = run("30x40 plot, 3 bedrooms, 2 floors, vastu, rate 1000 per sq ft")
        s = out["summary"]
        self.assertEqual(s["cost"], s["total_built_up"] * 1000)
        self.assertEqual(len(s["floors"]), 2)
        self.assertLessEqual(s["vastu"][0], s["vastu"][1])

    def test_lock_keeps_front_choices(self):
        from engine import params
        a, b = params(7), params(9, lock=7)
        self.assertEqual((a["mirror"], a["cw"], a["fadj"]), (b["mirror"], b["cw"], b["fadj"]))
        self.check(run("30x40 plot, 3 bedrooms", variant=9, lock=7))

    def test_export_zip_and_pdf(self):
        out = run("30x40 plot, 3 bedrooms, 2 floors", variant=3)
        z, mime, _ = export(out["spec"], out["variant"], None, "zip")
        names = zipfile.ZipFile(io.BytesIO(z)).namelist()
        self.assertEqual(mime, "application/zip")
        for n in ("Ground_floor.svg", "First_floor.dxf", "civime_plans.pdf", "summary.txt"):
            self.assertIn(n, names)
        p, mime, _ = export(out["spec"], out["variant"], None, "pdf")
        self.assertTrue(p.startswith(b"%PDF-1.4") and p.rstrip().endswith(b"%%EOF"))
        self.assertEqual(p.count(b"/Type /Page "), 4)          # two plans, elevation, section
        for n in ("Front_elevation.dxf", "Section_A-A.svg"):
            self.assertIn(n, names)

    def test_elevation_section_hero_and_preview(self):
        out = run("30x40 plot, 3 bedrooms, 2 floors")
        self.assertEqual([e["name"] for e in out["extras"]], ["Front elevation", "Section A-A"])
        for e in out["extras"]:
            xml.dom.minidom.parseString(e["svg"])
            self.assertIn("\nTITLE\n", e["dxf"])
        xml.dom.minidom.parseString(out["hero"])
        self.assertNotIn("<text", out["hero"])
        self.assertTrue(out["preview"])

    def test_preview_matches_next_regenerate(self):
        p = "30x40 plot, 3 bedrooms, 2 floors"
        a = run(p, avoid=[])
        nxt = run(p, a["spec"], regenerate=True, variant=a["variant"] + 1, avoid=[a["signature"]])
        from engine import design
        from export import primitives, svg
        spec = a["spec"]
        floors, v, sig, _ = design(spec, a["variant"] + 1, {a["signature"]}, None)
        self.assertEqual((v, sig), (nxt["variant"], nxt["signature"]))

    def test_irregular_plots(self):
        for p in ("30x40 plot, rear width 26, 2 bedrooms", "30x40 plot, right side 34, 2 bedrooms"):
            out = run(p)
            self.check(out)
            self.assertIn("IRREGULAR", out["floors"][0]["dxf"])
        with self.assertRaises(ValueError):                    # inscribed rectangle too small: refused, not resized
            run("30x40 plot, rear width 24, 3 bedrooms")

    def test_friendly_warnings(self):
        from app import friendly
        self.assertIn("too small", friendly("Study: no clear space for desk."))
        self.assertIn("outside wall", friendly("Bathroom has no window (no outside wall)."))

    def test_learn_from_dxf_round_trip(self):
        import learn_from_dxf
        out = run("30x40 plot, 3 bedrooms, 2 bathrooms, living room, kitchen, dining")
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "plan.dxf"
            path.write_text(out["floors"][0]["dxf"])
            learned = learn_from_dxf.learn([str(path)])
        self.assertGreaterEqual(learned["bedroom"]["n"], 1)
        self.assertIn("kitchen", learned)

if __name__ == "__main__":
    unittest.main()
