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

## Data quality findings so far

- **File format:** Latin-1 encoding instead of UTF-8, semicolon as separator, 10 information lines before the
  header, a second header row above it, German decimal commas (`48,442398`) and dates (`11.01.2020`)
- **Several values in one field:** payment systems and opening hours are lists inside one cell
  (`"RFID-Karte;Onlinezahlungsverfahren"`)
- **Wide format:** up to 6 charging points per row, each with its own columns (plug type, power, EVSE ID)
- **Implausible values:** earliest commissioning date 1 October 1992; one station with coordinates outside
  Germany; up to 1,800 kW per station
- **Only active stations:** the register lists stations in operation or maintenance, not removed ones. A history
  built from commissioning dates therefore misses stations that no longer exist (survivorship bias).
- **401 district names** although Germany has 400 districts: to be checked for spelling variants
- Third-party developers report that the CSV structure changes between releases without notice

## Plan

| Phase | Content | Result |
|---|---|---|
| 1. Data | robust loading (encoding, header, decimals), reshape charging points to long format, SQLite, data quality report | clean database + data quality report |
| 2. Understand | growth over time, normal vs. fast charging, map of Germany, federal states compared | charts and map |
| 3. Combine | population and registered electric vehicles per district: charging points per 1,000 inhabitants and per electric vehicle | supply indicators per district |
| 4. Where to build next | gaps: areas far from the next fast charger, districts with many EVs but few charging points; clustering of district types; growth forecast per district | ranked list and map of gaps |

## Project structure

```
data/   raw and processed data (not in Git)
docs/   reports and charts
src/    pipeline and analyses
```
