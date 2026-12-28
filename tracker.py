"""SpicyBiz tracker: turns a list of business listings into the data the page shows.

This is a starter. Today it reads one CSV of made-up sample listings, keeps the ones
inside the region set in config.json, and writes docs/data.json for the page.

Where the real listings come from is still an open choice (see the README). Whatever
source you pick, make it produce rows with the same columns as
data/sample_listings.csv and the rest of this file keeps working.

Run it:  python3 tracker.py
"""

import csv
import json
import statistics
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NUMBER_FIELDS = ("asking_price", "annual_revenue", "cash_flow")


def load_config(path=ROOT / "config.json"):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_listings(path):
    """Read listings from a CSV. Blank money fields become None, not 0."""
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            for field in NUMBER_FIELDS:
                value = (row.get(field) or "").strip()
                row[field] = int(value) if value else None
            rows.append(row)
    return rows


def in_region(listing, region):
    """True when a listing is in one of the region's states (and cities, if any are named)."""
    states = {s.upper() for s in region.get("states", [])}
    cities = {c.lower() for c in region.get("cities", [])}
    if states and listing["state"].upper() not in states:
        return False
    if cities and listing["city"].lower() not in cities:
        return False
    return True


def multiple(listing):
    """Asking price divided by yearly cash flow: a rough 'years to pay back' number."""
    price, flow = listing["asking_price"], listing["cash_flow"]
    if not price or not flow:
        return None
    return round(price / flow, 2)


def summarize(listings):
    prices = [l["asking_price"] for l in listings if l["asking_price"]]
    multiples = [m for m in (multiple(l) for l in listings) if m is not None]
    by_type = {}
    for l in listings:
        by_type[l["listing_type"]] = by_type.get(l["listing_type"], 0) + 1
    return {
        "count": len(listings),
        "median_asking": int(statistics.median(prices)) if prices else None,
        "median_multiple": round(statistics.median(multiples), 2) if multiples else None,
        "by_type": by_type,
    }


def build(config):
    listings = load_listings(ROOT / config["source_file"])
    region = config["region"]
    kept = [dict(l, multiple=multiple(l)) for l in listings if in_region(l, region)]
    kept.sort(key=lambda l: l["listed_on"], reverse=True)
    return {
        "generated_on": date.today().isoformat(),
        "region": region,
        "sample_data": all(l.get("source") == "sample" for l in kept),
        "summary": summarize(kept),
        "listings": kept,
    }


def main(argv=None):
    config = load_config()
    data = build(config)
    out = ROOT / config["output_file"]
    out.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    s = data["summary"]
    print(f"{s['count']} listings in {data['region']['name']} -> {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
