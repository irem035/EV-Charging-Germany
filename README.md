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

## Findings (phase 3: per inhabitant and per electric car)

Additional data:

- **Population per district** on 31 Dec 2024 (Zensus 2022 basis): Destatis, Gemeindeverzeichnis table
  `04-kreise.xlsx`, https://www.destatis.de (reproduction permitted with source)
- **Cars and electric cars per registration district** on 1 January 2023–2026: Kraftfahrt-Bundesamt, table
  FZ1 (sheet FZ1.2), https://www.kba.de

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

## Findings (phase 4: where to build next)

Additional data: all 10,957 municipalities with population, geographic centre and degree of urbanisation on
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
  independent city in 2026 (see phase 3).

Flags are stored per station in the table `station_flags`, so later analyses can exclude affected stations.

## How to run

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

python src/load_stations.py   # newest CSV in data/raw -> data/charging.db
python src/data_quality.py    # quality checks -> docs/data_quality.csv, table station_flags
python src/charts.py          # growth, power mix, map, federal states -> docs/charts
python src/load_districts.py  # population (Destatis) and cars (KBA) per district, link to the register
python src/indicators.py      # indicators per district and state -> docs/*_indicators.csv, charts
python src/coverage.py        # distance from every municipality to the next fast charger
python src/demand.py          # AFIR benchmark and 2028 projection per district
python src/priorities.py      # district types (k-means) and priority ranking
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

## Plan

| Phase | Content | Result |
|---|---|---|
| 1. Data | robust loading (encoding, header, decimals), reshape charging points to long format, SQLite, data quality report | ✅ done |
| 2. Understand | growth over time, normal vs. fast charging, map of Germany, federal states compared | ✅ done |
| 3. Combine | population and registered electric vehicles per district: charging points per 1,000 inhabitants and per electric vehicle | ✅ done |
| 4. Where to build next | gaps: areas far from the next fast charger, districts with many EVs but few charging points; clustering of district types; growth forecast per district | ✅ done |

## Project structure

```
data/   raw and processed data (not in Git)
docs/   reports and charts
src/    pipeline and analyses
```
