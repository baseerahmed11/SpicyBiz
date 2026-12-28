import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

import tracker


def listing(**kw):
    base = {"id": "T-1", "name": "Test", "category": "Retail", "city": "Chicago", "state": "IL",
            "listing_type": "for sale", "asking_price": 200000, "annual_revenue": 500000,
            "cash_flow": 100000, "listed_on": "2026-12-01", "source": "sample"}
    base.update(kw)
    return base


class RegionTest(unittest.TestCase):
    def test_state_filter(self):
        region = {"states": ["IL", "WI"], "cities": []}
        self.assertTrue(tracker.in_region(listing(state="WI"), region))
        self.assertFalse(tracker.in_region(listing(state="OH"), region))

    def test_city_filter(self):
        region = {"states": ["IL"], "cities": ["Chicago"]}
        self.assertTrue(tracker.in_region(listing(city="chicago"), region))
        self.assertFalse(tracker.in_region(listing(city="Rockford"), region))


class RadiusTest(unittest.TestCase):
    region = {"name": "50 mi", "states": ["WI", "IL"], "cities": [],
              "center": {"lat": 42.88863, "lon": -88.03842}, "radius_miles": 50}

    def setUp(self):
        self.places = tracker.load_places()

    def miles(self, city, state):
        return tracker.distance(listing(city=city, state=state), self.region, self.places)

    def test_distances_from_franklin(self):
        self.assertAlmostEqual(self.miles("Franklin", "WI"), 0, delta=0.1)
        self.assertAlmostEqual(self.miles("Milwaukee", "WI"), 12, delta=2)
        self.assertLess(self.miles("Kenosha", "WI"), 50)
        self.assertLess(self.miles("Waukegan", "IL"), 50)
        self.assertGreater(self.miles("Chicago", "IL"), 50)
        self.assertGreater(self.miles("Madison", "WI"), 50)

    def test_second_area_adds_places_without_dropping_any(self):
        region = dict(self.region, center=dict(self.region["center"], city="Franklin"), also=[
            {"center": {"city": "Buffalo Grove", "lat": 42.15141, "lon": -87.95979}, "radius_miles": 15}])

        def near(city, state):
            return tracker.nearest_area(listing(city=city, state=state), region, self.places)[1]
        self.assertEqual(near("Milwaukee", "WI"), "Franklin")
        self.assertEqual(near("Schaumburg", "IL"), "Buffalo Grove")
        self.assertEqual(near("Des Plaines", "IL"), "Buffalo Grove")
        self.assertIsNone(near("Naperville", "IL"))

    def test_city_spellings(self):
        self.assertEqual(self.miles("St. Francis", "WI"), self.miles("Saint Francis", "wi"))
        self.assertEqual(self.miles("Mt Pleasant", "WI"), self.miles("Mount Pleasant", "WI"))

    def test_build_applies_radius_and_reports_unknown_cities(self):
        rows = [listing(id="A", city="Racine", state="WI"), listing(id="B", city="Chicago"),
                listing(id="C", city="Nowhereville", state="WI")]
        with mock.patch.object(tracker, "load_listings", return_value=rows):
            data = tracker.build({"source_file": "x.csv", "region": self.region})
        self.assertEqual([l["id"] for l in data["listings"]], ["A"])
        self.assertEqual(len(data["unplaced"]), 1)
        self.assertIn("Nowhereville", data["unplaced"][0])


class AssessTest(unittest.TestCase):
    scoring = {"manager_pay": 70000, "min_return": 0.15, "top_picks": 5}

    def verdict(self, **kw):
        return tracker.assess(listing(**kw), self.scoring)["verdict"]

    def test_yearly_profit_paying_cash(self):
        a = tracker.assess(listing(asking_price=400000, cash_flow=210000), self.scoring)
        self.assertEqual(a["profit_with_manager"], 140000)
        self.assertEqual(a["return_with_manager"], 0.35)
        self.assertEqual(a["return_owner_run"], 0.525)

    def test_verdicts(self):
        good = dict(asking_price=400000, cash_flow=200000, annual_revenue=800000)
        self.assertEqual(self.verdict(**good), "worth meeting")
        self.assertEqual(self.verdict(**good, in_range="ask"), "ask location")
        self.assertEqual(self.verdict(**good, needs="license"), "needs license")
        self.assertEqual(self.verdict(**good, conflict="two figures"), "verify first")
        self.assertEqual(self.verdict(**{**good, "asking_price": 200000}), "verify first")
        self.assertEqual(self.verdict(**{**good, "annual_revenue": 300000}), "verify first")
        self.assertEqual(self.verdict(**{**good, "cash_flow": 90000}), "too thin")
        self.assertEqual(self.verdict(cash_flow=None), "no numbers")


class ListingFieldsTest(unittest.TestCase):
    def test_years_in_business(self):
        today = date(2026, 12, 28)
        self.assertEqual(tracker.years_in_business({"years_in_business": "50+"}, today), "50+")
        self.assertEqual(tracker.years_in_business({"established": "1965"}, today), "61")
        self.assertEqual(tracker.years_in_business({}, today), "")

    def test_listings_file_is_clean(self):
        rows = tracker.load_listings(tracker.ROOT / "data" / "listings.csv")
        self.assertEqual(len({r["id"] for r in rows}), len(rows))
        for r in rows:
            with self.subTest(r["id"]):
                self.assertIn(r["financing"], ("", "SBA", "owner", "bank"))
                self.assertEqual(bool(r["financing"]), bool(r["financing_note"]))
                self.assertIn(r["in_range"], ("yes", "likely", "ask"))
                self.assertTrue(r["url"].startswith("https://"))
                self.assertTrue(r["contact"] and r["asking_price"] and r["cash_flow"])
                self.assertNotIn("liquor store", r["name"].lower())


class PrivateCenterTest(unittest.TestCase):
    config = {"output_file": "docs/data.json",
              "region": {"name": "R", "center": {"lat": 1, "lon": 2}, "radius_miles": 60}}

    def test_private_center_never_touches_public_config(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "config.local.json"
            self.assertIsNone(tracker.with_private_center(self.config, path))
            path.write_text('{"center": {"lat": 3, "lon": 4}, "output_file": "docs/data.local.json"}')
            private = tracker.with_private_center(self.config, path)
        self.assertEqual(private["region"]["center"], {"lat": 3, "lon": 4})
        self.assertEqual(private["region"]["radius_miles"], 60)
        self.assertEqual(private["output_file"], "docs/data.local.json")
        self.assertEqual(self.config["region"]["center"], {"lat": 1, "lon": 2})


class NumbersTest(unittest.TestCase):
    def test_multiple(self):
        self.assertEqual(tracker.multiple(listing()), 2.0)
        self.assertIsNone(tracker.multiple(listing(cash_flow=None)))

    def test_summary(self):
        s = tracker.summarize([listing(), listing(asking_price=400000, listing_type="takeover")])
        self.assertEqual(s["count"], 2)
        self.assertEqual(s["median_asking"], 300000)
        self.assertEqual(s["by_type"], {"for sale": 1, "takeover": 1})


class BuildTest(unittest.TestCase):
    def test_sample_build_stays_in_region(self):
        config = tracker.load_config()
        data = tracker.build(config)
        states = set(config["region"]["states"])
        self.assertTrue(data["listings"])
        self.assertTrue(all(l["state"] in states for l in data["listings"]))
        self.assertFalse(data["sample_data"])
        by_id = {l["id"]: l for l in data["listings"]}
        self.assertTrue(data["top_picks"])
        for i in data["top_picks"]:
            self.assertEqual(by_id[i]["verdict"], "worth meeting")
            self.assertTrue(by_id[i]["url"] and by_id[i]["contact"])


if __name__ == "__main__":
    unittest.main()
