# SpicyBiz

**A starter for tracking businesses that are listed for sale or up for takeover** — around
Chicago, across Illinois, or Illinois plus the nearby states. Which of those it covers, where
the listings come from and what it shows are all still open. This repo is a skeleton to build on,
not a finished app.

Everything in it today runs on **made-up sample listings**. None of them is a real business.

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
data/sample_listings.csv    13 invented listings, one row per business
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
python3 tracker.py                  # builds docs/data.json from the sample CSV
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

- **Region.** `config.json` starts with Illinois plus IN, WI, IA, MO and MI. Presets for
  "Chicago area" and "Illinois only" sit under `region_presets`: copy one into `region`, or
  write your own list of states and cities.
- **Where listings come from.** Nothing fetches real data yet. Options to weigh: entering
  listings by hand into the CSV, a broker's or marketplace's export or API, or email alerts from
  listing sites. Check each site's terms before collecting from it; many don't allow scraping.
- **What counts as a listing.** For sale, takeover and franchise resale are the starting types.
  Add or drop types in `config.json`.
- **What to track over time.** Price cuts, how long a listing has been up, listings that
  disappear. SpicyCar keeps daily snapshots in a CSV for this, if that's a direction you want.
- **What the page shows.** A map, a shortlist, saved notes per business, alerts. All open.

## Adding your own listings

Add rows to a CSV with the same columns as `data/sample_listings.csv`, point `source_file` in
`config.json` at it, and run `python3 tracker.py`. Leave a money field blank when it's unknown;
the page shows a dash rather than a zero.
