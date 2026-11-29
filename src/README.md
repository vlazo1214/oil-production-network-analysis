# Crude oil trade network, 2021–2024

FastAPI + numpy/scipy/python-igraph backend, Node/Express static server and proxy, Docker Compose.

## Run
1. Put your cleaned CSV(s) in `data/`. Required columns:
   `year, exporter_code, exporter, importer_code, importer, product, value_kUSD, quantity_tons`
   One file with all years, or one file per year, both work: the year is read from the `year` column.
2. `docker compose up --build`, open http://localhost:3000.
   The first start aggregates the CSVs and caches the result in `data/cache/` (re-used until a file changes).

Settings (docker-compose.yml): `WEIGHT` = `q` (quantity_tons, default) or `v` (value_kUSD);
`PRODUCT` = optional exact match on the `product` column if the file holds more than one product;
`YEAR_MIN` / `YEAR_MAX` (default 2021 / 2024) = years kept; rows and files outside the range (e.g. `crude_2020.csv`) are ignored everywhere.
Rows with missing or non-positive weights, and self-trade, are dropped. Country names come from the file itself.
Numeric country codes are used as-is; non-numeric codes (e.g. ISO3) are handled too.
Russia and Ukraine are found by name (falling back to codes 643 / 804).

## Model
- Directed weighted network; edge i→j = oil exported by i to j in a year.
- Consumption is fixed: each surviving importer's demand = its baseline imports.
- After a removal, importers re-source the shortfall from surviving exporters, each shipping at most
  (1 + headroom) × baseline exports, via existing partners or (optionally) any exporter. Iterative proportional allocation.
- Metrics: unmet demand, share of countries >10% short, delivered volume, largest connected component.
- Node orders: random (Monte Carlo mean), exports, imports, betweenness, supplier PageRank, supplier eigenvector centrality
  (computed on the reversed graph; falls back to PageRank if it does not converge), optionally re-ranked after each removal.
  Edge orders: random, busiest, smallest.
- **Local vs global:** every robustness curve has a *global* metric (`unmet`, over all surviving countries) and a *local* one
  (`local`: demand-weighted unmet share among the direct customers of the removed countries, or the receivers of the removed routes).
  The gap between them is spillover through competition for spare capacity.
- **Sensitivity** (`/api/sensitivity`): each exporter (or each of the heaviest routes) is removed alone in every year; exporters are
  ranked by global damage with their local/indirect split and most-hit customers, importers by how short they fall on average
  when one of the largest exporters disappears.
- **Groups** (`/api/groups`): predefined country groups (Persian Gulf, Russia & Ukraine, North America, West Africa, former Soviet
  exporters) for removing several countries together via `/api/scenario`. Scenario results also report retained volume,
  connectivity, the share of lost volume other exporters replaced, customers (local) vs everyone else (others), and top spillover countries.
- **Conflict events** (`/api/events`, `server/events.py`): dated Russia–Ukraine war events (sanctions, embargoes, pipeline halts,
  disruptions) with details and sources; simulatable ones can be passed to `/api/scenario` as `events`. Banned routes are cut and
  blocked from regrowing while rerouting, so banned buyers must find other sellers; with `redirect` the exporter keeps its capacity
  and may sell freed barrels elsewhere; offline importers (e.g. Ukraine's refineries) lose their demand. `observed` gives the actual
  yearly flow on each event's routes. Rerouting is shortage-driven, so freed Russian barrels only go to importers left short; the
  real shift of Russian crude to India, China and Türkiye shows in `observed` data, not in the simulation.
- **Simulation vs. what actually happened** (Robustness and Supply shock tabs): the data is one network per year (BACI is annual), so a
  within-year or real-time comparison is **not possible**; "reality" is the real network of a later year measured against the base year
  the simulation starts from, with the base-year demand as the yardstick (shortfall = base imports minus real imports, floored at 0).
  - `/api/robustness/reality` (`server/reality.py`): for each pair of chosen years, the real whole-network outcome (unmet, countries short,
    volume delivered, connected core; `unmet_adj` only lowers the demand baseline when total trade shrank), a *hindsight* removal order
    (exporters or routes ranked by the volume they really lost) simulated as full removals next to what their customers really lost, and
    the biggest real losers/gainers. The UI also shows which removal level of each chosen strategy matches the real damage.
  - `/api/scenario` adds `backtest[laterYear]` to every year's result (`sim._backtest`): modelled vs. real loss on the shocked routes,
    predicted vs. real headline numbers, per-importer shortfall, predicted vs. real gap-fillers, and agreement (correlation, mean error,
    top-5 supplier overlap).
  - Real numbers include everything else that changed (demand, prices, other events), so gaps are not model error alone. Countries are
    aligned by code (`server/align.py`); countries absent from the base year are ignored.
- **Eras analysis:** each year is analysed separately and compared in pairs: 2021 vs 2022 (before the fighting), 2023 vs 2024 (after),
  and 2021 vs 2024 (overall change). The pairing is done in the UI from per-year results.
- Removing an importer also removes its demand, so read "unmet demand" together with "volume delivered".
- Edge removal does not reduce exporter capacity, so with "new suppliers" on it is mostly absorbed; leave it off to see route fragility.

## World map (the network view)
*Network structure* is a single world map; the old force-directed graph is gone. Countries are the nodes: there are no
circles or markers, only land, links and labels.
- **Shading:** each country is shaded by the metric chosen under *Shade countries by* (amber = export-side metrics,
  teal = import-side, violet = betweenness/closeness). Grey-dark land has no recorded trade that year.
- **Links:** curved great-circle arcs from exporter to importer. *Links shown* picks the busiest 40/100/250, or none
  (*Selected only*).
- **Hover** a country to highlight its busiest links; **click** it (or use search or the ranking table) for animated
  links to every partner (amber = sells to, teal = buys from) and the country profile. A single ring marks the selected
  country so tiny ones (Singapore, Bahrain) can be found. Scroll to zoom, drag to pan, *Reset view* to return.
- **Labels** are placed most-important-first and skip anything that would overlap. Their size shrinks slightly as you zoom in (12 px to about 9 px), and more
  (including countries with no trade) appear as there is room; labels outside the view are skipped.
- **Focus mode:** selecting a country fades every country except it and the countries it imports from or exports to, and only those
  names are shown (biggest partners first). Click the sea or press Esc to clear the selection.
- Boundaries: Natural Earth via the `world-atlas` package (50 m), served from `node_modules`, so it works offline.
- Placement: each country is matched to a boundary by **name** (handles BACI-style names such as "USA", "Rep. of Korea",
  "Türkiye"), falling back to its numeric code (including CEPII codes that differ from ISO, e.g. USA 842, India 699).
  Links attach to the centre of each country's largest landmass.
- Entries with no location (e.g. "Free Zones", "Areas, nes", "Bunkers") are listed under the map with their share of
  flow; they still count in every statistic. If a real country is missing, add its spelling to `PAIRS` in `web/public/geo.js`.

API: `GET /api/status|summary|countries|network?year=|country?year=&code=`, `GET /api/groups`, `GET /api/events`, `POST /api/robustness|robustness/reality|scenario|sensitivity`.
