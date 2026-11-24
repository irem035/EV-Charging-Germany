# EV Charging Germany

**Where is public charging infrastructure for electric vehicles missing in Germany, and where should it be built next?**

## Data

**Ladesäulenregister der Bundesnetzagentur** (register of public charging stations)

- File: `Ladesaeulenregister_BNetzA_2026-11-12.csv`, status 12 November 2026
- Source: https://www.bundesnetzagentur.de/ladeinfrastruktur
- Licence: Creative Commons Attribution 4.0 International (CC BY 4.0)
- Contains only operators who have completed the notification procedure; the real number of public charging
  stations is higher (stated in the file itself)

Planned additional data: population and registered electric vehicles per district (Kreis).

## First look (status 12 Nov 2026)

| | |
|---|---|
| Charging stations | 119,048 (86,717 normal, 32,331 fast charging) |
| Charging points | 214,453 |
| Federal states / districts | 16 / 401 district names |
| New stations per year | 2021: 9,043 · 2022: 15,243 · 2023: 23,737 · 2024: 19,818 · 2025: 20,364 |
| Most stations | North Rhine-Westphalia 23,139 · Bavaria 22,495 · Baden-Württemberg 19,312 |

## Findings (phase 2)

### 1. Growth: strong until 2023, then a plateau

![Public charging stations in Germany: new per month and in total](docs/charts/growth.png)

New stations per year: 2021: 9,043 · 2022: 15,243 · **2023: 23,737** · 2024: 19,818 · 2025: 20,364.
After the record year 2023, fewer stations were added in 2024, and the number recovered only slightly in 2025.
A possible reason to check in phase 3: the federal purchase subsidy for electric cars (Umweltbonus) ended in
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
Absolute numbers mostly reflect population; charging points **per inhabitant and per electric car** follow in
phase 3.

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
- **401 district names** for 400 German districts: no spelling variants found; to be checked against the
  official district list when population data is added.

Flags are stored per station in the table `station_flags`, so later analyses can exclude affected stations.

## How to run

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

python src/load_stations.py   # newest CSV in data/raw -> data/charging.db
python src/data_quality.py    # quality checks -> docs/data_quality.csv, table station_flags
python src/charts.py          # growth, power mix, map, federal states -> docs/charts
```

Database `data/charging.db`:

| Table | Content |
|---|---|
| `stations` | one row per charging station, English column names, numbers and dates converted |
| `charge_points` | one row per charging point (long format): plug types, power, EVSE ID |
| `station_flags` | station and failed quality check |
| `load_info` | which file was loaded, encoding, header line |

## Plan

| Phase | Content | Result |
|---|---|---|
| 1. Data | robust loading (encoding, header, decimals), reshape charging points to long format, SQLite, data quality report | ✅ done |
| 2. Understand | growth over time, normal vs. fast charging, map of Germany, federal states compared | ✅ done |
| 3. Combine | population and registered electric vehicles per district: charging points per 1,000 inhabitants and per electric vehicle | supply indicators per district |
| 4. Where to build next | gaps: areas far from the next fast charger, districts with many EVs but few charging points; clustering of district types; growth forecast per district | ranked list and map of gaps |

## Project structure

```
data/   raw and processed data (not in Git)
docs/   reports and charts
src/    pipeline and analyses
```
