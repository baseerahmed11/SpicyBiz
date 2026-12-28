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
import math
import statistics
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NUMBER_FIELDS = ("asking_price", "annual_revenue", "cash_flow")
EARTH_RADIUS_MILES = 3958.8


def load_config(path=ROOT / "config.json"):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def with_private_center(config, path=ROOT / "config.local.json"):
    """The config measured from the private center in config.local.json, or None without one."""
    if not path.exists():
        return None
    local = load_config(path)
    center = dict(config["region"]["center"], **local["center"])
    region = dict(config["region"], center=center)
    return dict(config, region=region, output_file=local["output_file"])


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


def place_key(city, state):
    """Same key for 'St. Francis' and 'Saint Francis', 'Mt Pleasant' and 'Mount Pleasant'."""
    words = city.lower().replace(".", " ").split()
    short = {"st": "saint", "mt": "mount", "ft": "fort"}
    if words and words[0] in short:
        words[0] = short[words[0]]
    return " ".join(words), state.strip().upper()


def load_places(path=ROOT / "data" / "places.csv"):
    """City coordinates: {(city, state): [(lat, lon), ...]}. A few names occur twice in a state."""
    places = {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            point = (float(row["lat"]), float(row["lon"]))
            places.setdefault(place_key(row["city"], row["state"]), []).append(point)
    return places


def miles_between(a, b):
    """Straight-line miles between two (lat, lon) points."""
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 2 * EARTH_RADIUS_MILES * math.asin(math.sqrt(h))


def distance(listing, region, places):
    """Miles from the region's center to the listing's city, or None when the city is unknown.

    When a state has two places with the same name, the nearer one is used.
    """
    points = places.get(place_key(listing["city"], listing["state"]))
    if not points:
        return None
    center = (region["center"]["lat"], region["center"]["lon"])
    return min(miles_between(center, p) for p in points)


def nearest_area(listing, region, places):
    """(miles, center city) of the closest search area that holds the listing.

    Areas are the region's own center and radius plus any under "also". Returns (None, None)
    when the city is unknown and (miles, None) when it is outside every area.
    """
    areas = [region] + region.get("also", [])
    miles = [distance(listing, a, places) for a in areas]
    if miles[0] is None:
        return None, None
    inside = [(m, a["center"].get("city", "center")) for m, a in zip(miles, areas)
              if m <= a["radius_miles"]]
    return min(inside) if inside else (min(miles), None)


def in_region(listing, region):
    """True when a listing is in one of the region's states (and cities, if any are named).

    A radius, if the region has one, is applied separately in build().
    """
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


SIGNALS = ("years", "staff", "repeat", "handover", "reason")


def clamp(x):
    return max(0.0, min(1.0, x))


def assess(listing, scoring):
    """Score one listing 0-100 and say what kind of lead it is.

    Assumes an all-cash purchase. 30 points price against profit, 30 yearly return on the cash
    after paying a manager, 15 size of profit,
    25 for details in the listing (5 each: 10+ years, staff in place, repeat customers,
    seller helps with the handover, a stated reason for selling).
    """
    price, flow, revenue = (listing[f] for f in ("asking_price", "cash_flow", "annual_revenue"))
    m = multiple(listing)
    if m is None:
        return {"score": None, "verdict": "no numbers", "flags": []}
    managed = flow - scoring["manager_pay"]
    cash_return = managed / price
    signals = [s for s in SIGNALS if s in (listing.get("signals") or "").split()]
    score = (30 * clamp((5 - m) / 3.5) + 30 * clamp((cash_return - 0.05) / 0.30)
             + 15 * clamp(flow / 300000) + 5 * len(signals))
    flags = []
    if listing.get("conflict"):
        flags.append(listing["conflict"])
    if m < 1.2:
        flags.append("Price is about a year of profit or less: too good without proof")
    if revenue and flow / revenue > 0.4:
        flags.append(f"Claims to keep {flow / revenue:.0%} of sales as profit")
    if flags and not listing.get("needs"):
        verdict = "verify first"
    elif listing.get("needs"):
        verdict = "needs license"
    elif cash_return < scoring["min_return"]:
        verdict = "too thin"
    elif listing.get("in_range") == "ask":
        verdict = "ask location"
    else:
        verdict = "worth meeting"
    return {"score": round(score), "profit_with_manager": managed,
            "return_owner_run": round(flow / price, 3), "return_with_manager": round(cash_return, 3),
            "signals_found": signals, "flags": flags, "verdict": verdict}


def years_in_business(listing, today=None):
    """What the listing says ('50+'), else worked out from the year it opened, else ''."""
    if listing.get("years_in_business"):
        return listing["years_in_business"]
    if listing.get("established"):
        return str((today or date.today()).year - int(listing["established"]))
    return ""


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
    radius = region.get("radius_miles")
    places = load_places() if radius is not None else {}
    kept, unplaced = [], []
    for l in listings:
        if not in_region(l, region):
            continue
        miles = near = None
        if radius is not None and not l["city"] and l.get("area"):
            pass  # broker gives only a county or region; in_range says how sure we are
        elif radius is not None:
            miles, near = nearest_area(l, region, places)
            if miles is None:
                unplaced.append(f"{l['id']} {l['name']} ({l['city']}, {l['state']})")
                continue
            if near is None:
                continue
            miles = round(miles, 1)
        kept.append(dict(l, multiple=multiple(l), distance_miles=miles, distance_from=near))
    scoring = config.get("scoring")
    top = []
    if scoring:
        for l in kept:
            l.update(assess(l, scoring))
            l["years_in_business"] = years_in_business(l)
        kept.sort(key=lambda l: -1 if l["score"] is None else l["score"], reverse=True)
        top = [l["id"] for l in kept if l["verdict"] == "worth meeting"][:scoring["top_picks"]]
    else:
        kept.sort(key=lambda l: l["listed_on"], reverse=True)
    return {
        "generated_on": date.today().isoformat(),
        "region": region,
        "sample_data": all(l.get("source") == "sample" for l in kept),
        "unplaced": unplaced,
        "scoring": scoring,
        "top_picks": top,
        "summary": summarize(kept),
        "listings": kept,
    }


def write(config):
    data = build(config)
    out = ROOT / config["output_file"]
    out.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    s = data["summary"]
    print(f"{s['count']} listings in {data['region']['name']} -> {out.relative_to(ROOT)}")
    for name in data["unplaced"]:
        print(f"left out, city not in data/places.csv: {name}", file=sys.stderr)


def main(argv=None):
    config = load_config()
    write(config)
    private = with_private_center(config)
    if private:
        write(private)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
