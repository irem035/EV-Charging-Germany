# EV Charging Germany

![tests](https://github.com/irem035/EV-Charging-Germany/actions/workflows/tests.yml/badge.svg)

**Where is public charging infrastructure for electric vehicles missing in Germany, and where should it be built
next?** An end-to-end data project: 119,000 charging stations from the official register, combined with
population, registered cars and district boundaries, turned into a ranking of districts and an interactive map.

## At a glance

![Where to build next: priority score per district](docs/charts/priority_map.png)

- **Distance is not the main problem:** 98 % of people live within 10 km of a high-power charger (150 kW or more).
- **Capacity is:** Germany has four times the EU minimum charging power (AFIR), but at the current pace 194
  districts will fall below the German median by 2028, together 3,677 MW short. The biggest absolute gaps are in
  big cities (Munich, Düsseldorf, Cologne).
- **Where to build next:** the ranking is led by western rural counties with many electric cars but little public
  charging power: Odenwaldkreis, Calw, Kusel, Uelzen, Hameln-Pyrmont. Six of the top 10 stay in the top 10 in at
  least 75 % of 36 alternative weightings.
- **The 2024 dip:** 17 % fewer new charging stations in 2024, at the same time as 39 % less electric car growth
  after the purchase subsidy ended.
- **Interactive app:** the nearest chargers around your own location (or any German town), filtered by power
  and plug, each with a route button for Google Maps.

<img src="docs/screenshots/app_find_charger.jpg" alt="The app on a phone: chargers near the user in Stuttgart" width="320">

**Skills shown:** messy official CSV files (encoding, header detection, wide-to-long), SQLite, data quality
checks, joining four public sources with different district keys, geospatial nearest-neighbour search
(BallTree, haversine), k-means with silhouette score, a transparent scoring model with a sensitivity analysis,
maps with official boundaries, a Streamlit app, unit tests and GitHub Actions.

## Data

| Source | Content | Licence |
|---|---|---|
| [Bundesnetzagentur, Ladesäulenregister](https://www.bundesnetzagentur.de/ladeinfrastruktur) | all reported public charging stations, status 12 Nov 2026 | CC BY 4.0 |
| [Destatis, Gemeindeverzeichnis](https://www.destatis.de) | population per district and municipality, 31 Dec 2024 | reproduction permitted with source |
| [Kraftfahrt-Bundesamt, FZ1](https://www.kba.de) | cars and electric cars per registration district, 1 Jan 2023–2026 | reproduction permitted with source |
| [BKG, VG2500](https://gdz.bkg.bund.de) | boundaries of Germany, states and districts, 1 Jan 2026 | dl-de/by-2-0, © GeoBasis-DE / BKG 2026 |

The register contains only operators who have completed the notification procedure; the real number of public
charging stations is higher (stated in the file itself).

## First look (status 12 Nov 2026)

| | |
|---|---|
| Charging stations | 119,048 (86,717 normal, 32,331 fast charging) |
| Charging points | 214,453 |
| Federal states / districts | 16 / 401 district names |
| New stations per year | 2021: 9,043 · 2022: 15,243 · 2023: 23,737 · 2024: 19,818 · 2025: 20,364 |
| Most stations | North Rhine-Westphalia 23,139 · Bavaria 22,495 · Baden-Württemberg 19,312 |

## Growth and power

### 1. Growth: strong until 2023, then a plateau

![Public charging stations in Germany: new per month and in total](docs/charts/growth.png)

New stations per year: 2021: 9,043 · 2022: 15,243 · **2023: 23,737** · 2024: 19,818 · 2025: 20,364.
After the record year 2023, fewer stations were added in 2024, and the number recovered only slightly in 2025.
A possible reason (checked in finding 7): the federal purchase subsidy for electric cars (Umweltbonus) ended in
December 2023, so fewer electric cars were registered in 2024. The last months of the register are probably
incomplete because operators register new stations with a delay; comparing older register versions would show
how large this delay is.

### 2. The shift to high-power charging

![Power of new charging points by year](docs/charts/power_mix.png)

Share of new charging points with **150 kW or more**: 2019: 5.8 % → 2021: 11.5 % → 2023: 19.9 % →
**2025: 30.8 %**. New infrastructure is increasingly built for fast charging on the road, not only for
slow charging while parked.

### 3. Map: dense in cities, thin in the north-east

![Public charging stations in Germany](docs/charts/map.png)

The density map shows clusters around Berlin, Hamburg, the Ruhr area, Rhine-Main, Stuttgart and Munich and
large thin areas especially in Mecklenburg-Western Pomerania and Brandenburg. Fast chargers follow the
cities and the motorway network.

### 4. Federal states: cities rely on slow charging, the east on fast charging

![Federal states compared](docs/charts/states.png)

Berlin (14 %) and Hamburg (15 %) have the lowest share of fast charging stations: in cities, many cars are
charged slowly at the kerb. Saxony-Anhalt (43 %), Thuringia (41 %) and Mecklenburg-Western Pomerania (39 %)
have the highest share: with fewer stations overall, fast chargers along main roads make up a larger part.
Absolute numbers mostly reflect population; charging points **per inhabitant and per electric car** follow
below.

## Supply per inhabitant and per electric car

Population per district: Destatis `04-kreise.xlsx` (Zensus 2022 basis). Cars and electric cars: KBA table FZ1
(sheet FZ1.2).

### 5. Germany has 2.6 charging points per 1,000 inhabitants and 14.7 electric cars per point

![Charging supply per federal state](docs/charts/states_per_capita.png)

Electric cars (battery electric and plug-in hybrids) per public charging point: **Saarland 21.5** and
Rhineland-Palatinate 19.0 have the most, i.e. the tightest supply; **Mecklenburg-Western Pomerania 9.0**, Berlin
10.4 and Thuringia 10.5 the fewest. The east has few charging points per inhabitant but also few electric cars, so
each point is shared by fewer cars. Hamburg has the most points per inhabitant (3.5).

### 6. Districts with possible gaps

![Electric cars per public charging point by district](docs/charts/evs_per_point_map.png)

Most electric cars per charging point (districts with at least 2,000 electric cars, fleet districts left out):
Germersheim 33.6, Hochtaunuskreis 33.3, Altenkirchen (Westerwald) 31.5, Wolfenbüttel 30.3, Munich (city) 29.8.
Fewest: Heilbronn (city) 5.1, Vorpommern-Rügen 5.4, Heidelberg 5.8, Oder-Spree 5.8. All values:
[docs/district_indicators.csv](docs/district_indicators.csv), [docs/state_indicators.csv](docs/state_indicators.csv).

Many gaps are in commuter belts around big cities (Hochtaunuskreis near Frankfurt, Germersheim near Karlsruhe and
Mannheim, Wolfenbüttel near Braunschweig). One explanation to check: many people there charge at home in their own
garage, so fewer public points are needed.

### 7. The 2024 dip in new stations matches the electric car market

![Electric car stock change and new stations per year](docs/charts/evs_vs_stations_by_year.png)

| Year | Change in BEV stock | New charging stations |
|---|---|---|
| 2023 | +395,228 | 23,737 |
| 2024 | +242,501 (−39 %) | 19,818 (−17 %) |
| 2025 | +382,145 (+58 %) | 20,364 (+3 %) |

In 2024, after the federal purchase subsidy (Umweltbonus) ended in December 2023, the electric car stock grew by
39 % less than in 2023, and 17 % fewer charging stations were built. With only three years this is a match in
time, not proof of cause. Stock change = new registrations minus deregistrations.

## Where to build next

Data: all 10,957 municipalities with population, geographic centre and degree of urbanisation on
31 Dec 2024, Destatis Gemeindeverzeichnis (`31122024_Auszug_GV.xlsx`).

### 8. Distance is not the problem: 98 % live within 10 km of a high-power charger

![Population within a given distance of the next charger](docs/charts/coverage_curve.png)

For every municipality, the straight-line distance from its geographic centre to the next charger was computed
with a nearest-neighbour search (BallTree, haversine distance).

| Within | fast charger (> 22 kW) | high-power charger (≥ 150 kW) |
|---|---|---|
| 5 km | 92.4 % of the population | 88.4 % |
| 10 km | 99.1 % | 98.0 % |
| 15 km | 100.0 % | 99.8 % |

Only three municipalities with at least 5,000 inhabitants have no high-power charger within 15 km, all in Lusatia
and the Ore Mountains on the eastern border: Spremberg (16 km), Forst (Lausitz) (20 km), Altenberg (16 km).

![Distance from every municipality to the next high-power charger](docs/charts/coverage_map.png)

The remaining white spots are mostly small villages: the Eifel on the border with Belgium and Luxembourg,
Lusatia, and parts of Mecklenburg-Western Pomerania and Brandenburg.

### 9. Germany meets the EU minimum four times over, but big cities are falling behind

The EU regulation AFIR (Regulation (EU) 2023/1804) asks every member state for at least **1.3 kW** of public
charging power per battery electric car and **0.8 kW** per plug-in hybrid. Applied per district as a yardstick
(it is a national target, not a district obligation):

- Germany today: **14,699 MW** installed vs. **3,539 MW** benchmark, ratio **4.2**
- 2028 (electric cars growing at each district's 2023–2026 rate, chargers at each district's build pace of the
  last complete 12 months): 18,753 MW vs. 5,148 MW, ratio 3.6
- No district falls below the EU minimum, today or in 2028.

Because the minimum does not separate districts, a relative target is used: every district should reach at least
the **median supply level** (3.9 × the AFIR benchmark, about 5 kW per battery electric car) in 2028. 194
districts would fall short, together **3,677 MW**. The largest gaps are in big cities: **Munich** (only 1.06 × the
EU minimum in 2028 at the current pace, 418 MW short of the median), Düsseldorf, Cologne, Bonn, Frankfurt.
Munich may be affected by company car registrations as well (BMW). Results:
[docs/district_demand.csv](docs/district_demand.csv).

Missing power values of 10,338 charging points were filled with the median of the same station type
(22 kW normal, 160 kW fast).

### 10. Three district types (k-means)

![District types and charging power per electric car](docs/charts/district_types.png)

k-means on population density, share of people in densely populated municipalities, cars and electric cars per
inhabitant (standardised; k chosen by silhouette score: k = 3, score 0.49) found three types:

| Type | Districts | Inhabitants per km² (median) | Electric cars per 1,000 inh. | Charging kW per electric car |
|---|---|---|---|---|
| Cities | 82 | 1,527 | 20.2 | 5.2 |
| Counties, many electric cars | 239 (99 % in the west) | 178 | 26.7 | 4.4 |
| Counties, few electric cars | 68 (88 % in the east) | 103 | 12.0 | 7.5 |

The model was not told about east and west; it found the split itself from electric cars per inhabitant.

### 11. Priority ranking: where to build next

![Where to build next: priority score per district](docs/charts/priority_map.png)

Each district gets three percentiles (0 = best, 1 = largest gap), and the score is their mean:

1. **Capacity gap 2028:** power missing to reach the median supply level, per 1,000 electric cars
2. **Peer gap:** charging power per electric car compared with districts of the same type
3. **Coverage gap:** share of the population more than 10 km from the next high-power charger

| Rank | District | State | kW per electric car | Share > 10 km from HPC |
|---|---|---|---|---|
| 1 | Odenwaldkreis | Hesse | 1.6 | 19 % |
| 2 | Calw | Baden-Württemberg | 1.5 | 9 % |
| 3 | Kusel | Rhineland-Palatinate | 2.1 | 12 % |
| 4 | Uelzen | Lower Saxony | 2.2 | 15 % |
| 5 | Hameln-Pyrmont | Lower Saxony | 2.2 | 11 % |
| 6 | Oldenburg (county) | Lower Saxony | 2.5 | 12 % |
| 7 | Weilheim-Schongau | Bavaria | 3.0 | 29 % |
| 8 | Biberach | Baden-Württemberg | 2.4 | 8 % |
| 9 | Sigmaringen | Baden-Württemberg | 2.6 | 11 % |
| 10 | Spree-Neiße | Brandenburg | 3.2 | 59 % |

Full list: [docs/priorities.csv](docs/priorities.csv). The top of the list is dominated by **western rural
counties with many electric cars but little public charging power**, i.e. places where electric cars are already
common but the network has not kept up. Big cities have large absolute gaps but rank lower, because their
coverage is good and they are compared with other cities.

### 12. How stable is the ranking?

![How often each district stays in the top 10](docs/charts/priority_stability.png)

The equal weights are a choice, so the ranking was repeated with all 36 weightings in steps of 0.1 where each
signal gets between 0.1 and 0.8 (`src/sensitivity.py`). On average **8.4 of the top 10 stay the same** (minimum 5).
Odenwaldkreis, Calw, Kusel, Uelzen, Hameln-Pyrmont and Oldenburg are in the top 10 in at least 75 % of the
weightings. Leaving out one signal shows what drives the result: without the capacity gap 8 of the top 10 remain,
without the peer gap 7, but **without the coverage gap only 3**. The distance to the next high-power charger is
therefore what separates the top districts. Results: [docs/priority_sensitivity.csv](docs/priority_sensitivity.csv).

**Limitations:** the three signals are weighted equally (a choice, not a law of nature); straight-line distances
from municipality centres underestimate real driving distances in large municipalities; home and workplace
charging, which matters a lot in rural counties, is not in the data; growth rates from three years are uncertain.

### Data quality when combining sources

- **District reform:** Hanau left the Main-Kinzig-Kreis in 2026. The register and the KBA already list it
  separately (that is the 401st district name), the population table (2024) does not. All sources are brought
  to the 2024 boundaries; Hanau is counted with the Main-Kinzig-Kreis.
- **Shared registration office:** the KBA counts Trier (city) and Landkreis Trier-Saarburg as one registration
  district. Indicators per electric car are therefore computed for both together.
- **Different spelling:** "Oldenburg (Oldb)" in the register, "Oldenburg (Oldenburg)" at Destatis.
- **Matching:** district names in the register were matched by name **and** type (city or county), because
  Munich, Karlsruhe, Rostock and others exist both as a city and as a county with the same name. All 401 names were
  matched (400 automatically, Hanau manually).
- **Fleet registrations:** cars are registered where their owner is based. Districts with carmakers or large
  fleet and leasing companies have far more cars per inhabitant (Wolfsburg: 977 per 1,000, median 638) and
  electric cars that are driven elsewhere. Ten districts with clearly more cars or electric cars per inhabitant
  than the median (Wolfsburg, Ingolstadt, Wiesbaden, Euskirchen, Landkreis München and others) are flagged
  and left out of the gap ranking.
- **Placeholder coordinates:** the "Gemeinsames deutsch-luxemburgisches Hoheitsgebiet" (the jointly governed
  border rivers, 0 inhabitants) has the coordinates 0/0 in the municipality list and is left out.

## Data quality

### File format

- Latin-1 encoding instead of UTF-8, semicolon as separator, 10 information lines and a second header row
  before the real header, German decimal commas (`48,442398`) and dates (`11.01.2020`)
- Several values in one field: payment systems and opening hours are lists inside one cell
  (`"RFID-Karte;Onlinezahlungsverfahren"`), several plug types per charging point (`"AC Typ 2 Steckdose; AC Schuko"`)
- Wide format: up to 6 charging points per row, each with its own columns (plug type, power, EVSE ID)
- Third-party developers report that the structure changes between releases without notice. The loader
  therefore **finds the header row itself** and **stops with a clear message** if expected columns are missing.

### Content checks (`src/data_quality.py`, results in [docs/data_quality.csv](docs/data_quality.csv))

| Check | Stations | Share |
|---|---|---|
| Power missing for a charging point (10,338 points) | 7,362 | 6.18 % |
| "Fast" station without any point above 22 kW (fast = more than 22 kW by regulation) | 692 | 0.58 % |
| Station power below its strongest point | 132 | 0.11 % |
| Station power above the sum of its points (only stations where every point has a power value) | 92 | 0.08 % |
| Charging point above 400 kW | 78 | 0.07 % |
| Commissioned before 2009 (incl. 1 October 1992; 8 stations on 17 Dec 2004, probably a placeholder) | 19 | 0.02 % |
| Coordinates outside Germany: typos (Wegberg latitude 55.12 instead of 51.12; Lemgo longitude 4) | 3 | 0.00 % |
| **At least one flag** | **7,664** | **6.4 %** |

Lesson learned: a first version of the check "station power above the sum of its points" flagged 6,234
stations. Almost all of them were stations with a missing point power, so the same problem was counted twice.
Restricting the check to complete stations reduced it to 92.

Further notes:

- **Only active stations:** the register lists stations in operation or maintenance, not removed ones. A history
  built from commissioning dates therefore misses stations that no longer exist (survivorship bias).
- **Sites:** 57,464 stations share their coordinates and operator with another station. This is normal (several
  stations at one car park) and not an error, but analyses of coverage should count sites, not stations.
- **401 district names** for 400 districts in the 2024 population table: the 401st is Hanau, which became an
  independent city in 2026 (see above).

Flags are stored per station in the table `station_flags`, so later analyses can exclude affected stations.

## Interactive app

`app/streamlit_app.py` has two tabs. The app is for users in Germany, so its screen texts are in German
(code and documentation in English):

- **Find a charger:** search from your own location (GPS, the browser asks first) or any of the 10,956 German
  municipalities, optionally filtered by power and plug. The map and a list of cards show the nearest chargers
  with distance, operator, address, power, plugs, number of charging points, opening hours and whether bank cards
  are accepted. "Route" opens the directions in Google Maps (on a phone in the Google Maps app). Stations of one
  operator at the same address are shown as one location (119,045 stations at about 65,000 locations).
  Chargers can be saved as favourites; they are stored in the browser (localStorage, via a small custom
  component in `app/favorites`), so no account is needed.
- **Where to build next:** the priority score as a district map with tooltips and the top 15.

The app reads small files in `app/assets` (written by `src/export_app_data.py`), so it runs without the database.
The search logic is in `app/logic.py`, separate from the page, so it can be tested.

**Prices** are not in the register. Since April 2024 the EU regulation AFIR requires operators to publish ad-hoc
prices; in Germany these are collected on the Mobilithek as DATEX II data. The app already shows a price column if
`app/assets/prices.csv` (columns `station_id`, `price`) exists; loading the Mobilithek feed is the next step.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

22 unit tests for the number parsing, the nearest-neighbour distances, the priority score and the app search
(distances, filters, plug names, route link, merging stations per location). They run on every push with GitHub Actions.

## How to run

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Put the raw files into `data/raw` (register CSV, Destatis and KBA tables, and the VG2500 boundaries as
`vg2500_01-01-2026.utm32s.shape.zip` from the BKG, unzipped to `data/raw/vg2500`). Then:

```bash

python src/load_stations.py   # newest CSV in data/raw -> data/charging.db
python src/data_quality.py    # quality checks -> docs/data_quality.csv, table station_flags
python src/charts.py          # growth, power mix, map, federal states -> docs/charts
python src/load_districts.py  # population (Destatis) and cars (KBA) per district, link to the register
python src/indicators.py      # indicators per district and state -> docs/*_indicators.csv, charts
python src/coverage.py        # distance from every municipality to the next fast charger
python src/demand.py          # AFIR benchmark and 2028 projection per district
python src/priorities.py      # district types (k-means) and priority ranking
python src/sensitivity.py     # stability of the ranking under other weightings
python src/export_app_data.py # small data files for the app -> app/assets
streamlit run app/streamlit_app.py
```

Database `data/charging.db`:

| Table | Content |
|---|---|
| `stations` | one row per charging station, English column names, numbers and dates converted |
| `charge_points` | one row per charging point (long format): plug types, power, EVSE ID |
| `station_flags` | station and failed quality check |
| `load_info` | which file was loaded, encoding, header line |
| `districts` | 400 districts: population, area, cars and electric cars 2023–2026, car unit |
| `district_mapping` | district name in the register → 5-digit district key, with match method |
| `district_indicators` / `unit_indicators` | indicators per district / per car unit, fleet flag |
| `municipality_coverage` | every municipality: population, urbanisation, km to next fast / high-power charger |
| `district_demand` | installed power, AFIR benchmark, 2028 projection, gap to the median supply level |
| `district_types` / `priorities` | district type from k-means; priority score and rank |

## Project structure

```
app/     Streamlit app, its search logic and data files
data/    raw data and database (not in Git)
docs/    charts, result tables, screenshots
src/     pipeline and analyses (geo.py: boundaries and map helpers, utils.py: shared functions)
tests/   unit tests
```

## Licence

Code: MIT (see [LICENSE](LICENSE)). Data: see the table under [Data](#data); charts and app files contain
boundaries © GeoBasis-DE / BKG 2026 (dl-de/by-2-0) and data from the Bundesnetzagentur (CC BY 4.0).
