# SpicyBiz

**Tracks and ranks businesses that are listed for sale or up for takeover** — within
60 miles of Franklin, Wisconsin, or 15 miles of Buffalo Grove, Illinois. Where the listings come from and what it shows are still open. This is an early
version.

`data/listings.csv` holds real public listings, gathered December 28, 2026. Figures are what sellers state, not verified.

## The idea, loosely

Somebody shopping for a small business wants to see what is out there without checking a dozen
sites one at a time: what is for sale, what someone wants taken over, what it asks, and roughly
what it earns. SpicyBiz collects those listings in one place, keeps the ones in the region you
care about, and shows them on one page.

A first useful number is already on the page: the **multiple**, asking price divided by yearly
cash flow. It is a rough "how many years until it pays for itself", and a quick way to spot
listings worth a closer look.

## What's here

```
config.json                 the region and listing types to track (start here)
data/listings.csv           real listings, one row per business
data/sample_listings.csv    13 invented listings, kept for reference
data/places.csv             coordinates of Wisconsin and Illinois cities, for the radius
tracker.py                  reads the listings, keeps the ones in the region, writes docs/data.json
docs/                       the page (GitHub Pages can serve this folder as is)
  index.html                tiles + a filterable table
  app.js                    fills the page from data.json
  design-system/            a pinned copy of the SpicyChicken design system
tests/                      a few tests for tracker.py
.github/workflows/check.yml runs the tests on every push
```

The layout follows SpicyCar, another SpicyChicken tracker: one Python script, one config file,
a CSV as the ledger, and a static page under `docs/`. No server and no database.

## Run it

You need Python 3.10 or newer. Nothing to install.

```
python3 tracker.py                  # builds docs/data.json from data/listings.csv
python3 -m http.server -d docs 8000 # then open http://localhost:8000
python3 -m unittest discover -s tests -t . -v
```

To put the page online, turn on GitHub Pages in the repo's settings with **main** and the
**/docs** folder.

## The design system

The page uses the [SpicyChicken design system](https://github.com/spicyChicken59/design-system)
the same way SpicyCar does: a **pinned copy** lives in `docs/design-system/`, and
`docs/design-system/provenance.json` records the exact commit and a fingerprint of every file.
The page links `design-system/sc.css` and `design-system/sc-theme.js`; every class it uses starts
with `sc-`. Dark by default, with a light/dark/auto toggle.

To see what's available, open the design system's `styleguide.html` and `templates/` (the
`screener.html` and `dashboard.html` templates fit this kind of page). To update the pinned copy
from a newer version of the design system:

```
git clone https://github.com/spicyChicken59/design-system
node design-system/build/vendor.mjs SpicyBiz/docs/design-system
```

Don't edit the files in `docs/design-system/` by hand; style your own additions in a separate file.
The SpicyChicken mark in `docs/design-system/assets/` is not under the MIT licence; see the design
system's LICENSE.

## Open choices (yours to make)

- **Region.** Set to 60 miles around Franklin, WI (Milwaukee County), which reaches into northern
  Illinois, plus 15 miles around Buffalo Grove, IL. More areas go under `also`. Change `center` or `radius_miles` in `config.json`, or copy another preset from
  `region_presets` into `region`.
- **Where listings come from.** Listings are added to the CSV by hand after reading public pages. Options to weigh: entering
  listings by hand into the CSV, a broker's or marketplace's export or API, or email alerts from
  listing sites. Check each site's terms before collecting from it; many don't allow scraping.
- **What counts as a listing.** For sale, takeover and franchise resale are the starting types.
  Add or drop types in `config.json`.
- **What to track over time.** Price cuts, how long a listing has been up, listings that
  disappear. SpicyCar keeps daily snapshots in a CSV for this, if that's a direction you want.
- **What the page shows.** A map, a shortlist, saved notes per business, alerts. All open.

## How the radius works

Distance is a straight line from Franklin to the listing's city center, not driving miles.
City coordinates come from `data/places.csv`, which covers Wisconsin and Illinois only; for a
center elsewhere, add that area's cities. A listing whose city isn't in the file is left out and
named when `tracker.py` runs. If a state has two places with the same name, the nearer one counts.

City coordinates: [GeoNames](https://www.geonames.org/) (CC BY 4.0, trimmed, one wrong point
removed), with smaller places from
[US-Cities-Database](https://github.com/kelvins/US-Cities-Database) (MIT, © 2017 Kelvin S. do Prado).

### Measuring from an exact address

This repo is public, so `config.json` uses the city of Franklin. To measure from an exact point,
create `config.local.json` (git ignores it):

```
{ "center": { "lat": 0.0, "lon": 0.0 }, "output_file": "docs/data.local.json" }
```

`tracker.py` then also builds `docs/data.local.json`, which the page uses on localhost only.
Neither file should ever be committed.

## Financing and years in business

`financing` is `SBA`, `owner`, `bank` or blank, with the listing's own claim in `financing_note`. Blank
means the listing doesn't say. `years_in_business` holds what the listing states; when only an opening
year is known, put it in `established` and the years are worked out.

## How listings are scored

Out of 100: price against profit (30), yearly return on an all-cash purchase after paying a manager (30), size of the profit
(15), and what the listing says (25: ten or more years, staff in place, repeat customers, seller helps
with the handover, reason for selling). The assumptions sit under `scoring` in `config.json`.

A listing is held back as **verify first** when its figures conflict, when it asks about a year of
profit or less, or when it claims to keep over 40% of sales. Those are often errors, not bargains.

## Adding your own listings

Add rows to a CSV with the same columns as `data/sample_listings.csv`, point `source_file` in
`config.json` at it, and run `python3 tracker.py`. Leave a money field blank when it's unknown;
the page shows a dash rather than a zero.
