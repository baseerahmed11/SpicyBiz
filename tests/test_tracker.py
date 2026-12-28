import unittest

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
        self.assertTrue(data["sample_data"])


if __name__ == "__main__":
    unittest.main()
