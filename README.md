# Ladesäulen in Deutschland

![tests](https://github.com/irem035/EV-Charging-Germany/actions/workflows/tests.yml/badge.svg)

**Wo fehlen in Deutschland öffentliche Ladesäulen für Elektroautos, und wo sollten als Nächstes welche gebaut
werden?** Ein Datenprojekt von Anfang bis Ende: 119.000 Ladesäulen aus dem offiziellen Register, verknüpft mit
Einwohnern, zugelassenen Autos und Kreisgrenzen. Daraus entstehen eine Rangliste der Kreise und eine interaktive
Karte.

## Auf einen Blick

![Wo zuerst bauen: Priorität pro Kreis](docs/charts/priority_map.png)

- **Die Entfernung ist nicht das Hauptproblem:** 98 % der Menschen wohnen höchstens 10 km von einer
  Ultraschnellladesäule (150 kW oder mehr) entfernt.
- **Die Leistung ist es:** Deutschland hat viermal so viel Ladeleistung, wie die EU mindestens verlangt (AFIR).
  Trotzdem liegen 195 Kreise unter dem deutschen Mittelwert, zusammen fehlen 2.828 MW. Die größten Lücken in
  absoluten Zahlen haben Großstädte (München, Frankfurt, Düsseldorf).
- **Wo zuerst bauen:** An der Spitze der Rangliste stehen Landkreise im Westen mit vielen E-Autos, aber wenig
  öffentlicher Ladeleistung: Odenwaldkreis, Calw, Uelzen, Kusel, Hameln-Pyrmont. Sieben der Top 10 bleiben bei
  mindestens 75 % von 36 anderen Gewichtungen in den Top 10.
- **Der Einbruch 2024:** 17 % weniger neue Ladesäulen im Jahr 2024, zur selben Zeit wie 39 % weniger Zuwachs bei
  E-Autos nach dem Ende der Kaufprämie.
- **Interaktive App:** die nächsten Ladesäulen am eigenen Standort (oder in jedem deutschen Ort), gefiltert nach
  Leistung und Stecker, jeweils mit Route-Knopf für Google Maps.

<img src="docs/screenshots/app_find_charger.jpg" alt="Die App auf dem Handy: Ladesäulen in der Nähe in Stuttgart" width="320">

**Gezeigte Fähigkeiten:** unordentliche Behörden-CSV-Dateien (Zeichenkodierung, Kopfzeile finden, breites in
langes Format), SQLite, Prüfung der Datenqualität, Verknüpfung von vier öffentlichen Quellen mit
unterschiedlichen Kreisschlüsseln, Suche nach dem nächsten Punkt (BallTree, Haversine), k-Means mit
Silhouettenwert, ein nachvollziehbares Punktemodell mit Sensitivitätsanalyse, Karten mit amtlichen Grenzen,
eine Streamlit-App, Unit-Tests und GitHub Actions.

## Daten

| Quelle | Inhalt | Lizenz |
|---|---|---|
| [Bundesnetzagentur, Ladesäulenregister](https://www.bundesnetzagentur.de/ladeinfrastruktur) | alle gemeldeten öffentlichen Ladesäulen, Stand 12.11.2026 | CC BY 4.0 |
| [Destatis, Gemeindeverzeichnis](https://www.destatis.de) | Einwohner pro Kreis und Gemeinde, Stand 31.12.2024 | Vervielfältigung mit Quellenangabe erlaubt |
| [Kraftfahrt-Bundesamt, FZ1](https://www.kba.de) | Autos und E-Autos pro Zulassungsbezirk, 1.1.2023–2026 | Vervielfältigung mit Quellenangabe erlaubt |
| [BKG, VG2500](https://gdz.bkg.bund.de) | Grenzen von Deutschland, Bundesländern und Kreisen, Stand 1.1.2026 | dl-de/by-2-0, © GeoBasis-DE / BKG 2026 |

Das Register enthält nur Betreiber, die das Anzeigeverfahren abgeschlossen haben. Es gibt also mehr öffentliche
Ladesäulen, als im Register stehen (das steht auch in der Datei selbst).

## Erster Überblick (Stand 12.11.2026)

| | |
|---|---|
| Ladeeinrichtungen | 119.048 (86.717 Normalladen, 32.331 Schnellladen) |
| Ladepunkte | 214.453 |
| Bundesländer / Kreise | 16 / 401 Kreisnamen |
| Neue Ladeeinrichtungen pro Jahr | 2021: 9.043 · 2022: 15.243 · 2023: 23.737 · 2024: 19.818 · 2025: 20.364 |
| Die meisten Ladeeinrichtungen | Nordrhein-Westfalen 23.139 · Bayern 22.495 · Baden-Württemberg 19.312 |

## Wachstum und Leistung

### 1. Wachstum: stark bis 2023, danach ein Plateau

![Öffentliche Ladesäulen in Deutschland: neu pro Monat und insgesamt](docs/charts/growth.png)

Neue Ladeeinrichtungen pro Jahr: 2021: 9.043 · 2022: 15.243 · **2023: 23.737** · 2024: 19.818 · 2025: 20.364.
Nach dem Rekordjahr 2023 kamen 2024 weniger dazu, 2025 nur wenig mehr. Ein möglicher Grund (geprüft in
Ergebnis 7): Die staatliche Kaufprämie für E-Autos (Umweltbonus) endete im Dezember 2023, deshalb wurden 2024
weniger E-Autos zugelassen. Die letzten Monate im Register sind wahrscheinlich unvollständig, weil Betreiber
neue Säulen erst verspätet melden. Ein Vergleich mit älteren Ausgaben des Registers würde zeigen, wie groß diese
Verspätung ist.

### 2. Der Wechsel zum Ultraschnellladen

![Leistung der neuen Ladepunkte pro Jahr](docs/charts/power_mix.png)

Anteil der neuen Ladepunkte mit **150 kW oder mehr**: 2019: 5,8 % → 2021: 11,5 % → 2023: 19,9 % →
**2025: 30,8 %**. Neue Ladesäulen werden immer öfter für schnelles Laden unterwegs gebaut und nicht nur für
langsames Laden beim Parken.

### 3. Karte: dicht in den Städten, dünn im Nordosten

![Öffentliche Ladesäulen in Deutschland](docs/charts/map.png)

Die Dichtekarte zeigt Häufungen um Berlin, Hamburg, das Ruhrgebiet, Rhein-Main, Stuttgart und München und große
dünn versorgte Flächen, vor allem in Mecklenburg-Vorpommern und Brandenburg. Schnelllader folgen den Städten und
dem Autobahnnetz.

### 4. Bundesländer: Städte laden langsam, der Osten schnell

![Bundesländer im Vergleich](docs/charts/states.png)

Berlin (14 %) und Hamburg (15 %) haben den kleinsten Anteil an Schnellladeeinrichtungen: In Städten werden viele
Autos langsam am Straßenrand geladen. Sachsen-Anhalt (43 %), Thüringen (41 %) und Mecklenburg-Vorpommern (39 %)
haben den größten Anteil: Weil es insgesamt weniger Säulen gibt, machen Schnelllader an den Hauptstraßen einen
größeren Teil aus. Die absoluten Zahlen spiegeln vor allem die Einwohnerzahl. Ladepunkte **pro Einwohner und pro
E-Auto** folgen weiter unten.

## Versorgung pro Einwohner und pro E-Auto

Einwohner pro Kreis: Destatis `04-kreise.xlsx` (Basis Zensus 2022). Autos und E-Autos: KBA-Tabelle FZ1
(Blatt FZ1.2).

### 5. Deutschland hat 2,6 Ladepunkte pro 1.000 Einwohner und 14,7 E-Autos pro Ladepunkt

![Versorgung pro Bundesland](docs/charts/states_per_capita.png)

E-Autos (reine E-Autos und Plug-in-Hybride) pro öffentlichem Ladepunkt: Die meisten, also die knappste
Versorgung, haben **das Saarland mit 21,5** und Rheinland-Pfalz mit 19,0. Die wenigsten haben
**Mecklenburg-Vorpommern mit 9,0**, Berlin mit 10,4 und Thüringen mit 10,5. Der Osten hat wenige Ladepunkte pro
Einwohner, aber auch wenige E-Autos, deshalb teilen sich weniger Autos einen Ladepunkt. Hamburg hat die meisten
Ladepunkte pro Einwohner (3,5).

### 6. Kreise mit möglichen Lücken

![E-Autos pro öffentlichem Ladepunkt nach Kreis](docs/charts/evs_per_point_map.png)

Die meisten E-Autos pro Ladepunkt (Kreise mit mindestens 2.000 E-Autos, ohne Kreise mit vielen
Firmenzulassungen): Germersheim 33,6, Hochtaunuskreis 33,3, Altenkirchen (Westerwald) 31,5, Wolfenbüttel 30,3,
München (Stadt) 29,8. Die wenigsten: Heilbronn (Stadt) 5,1, Vorpommern-Rügen 5,4, Heidelberg 5,8, Oder-Spree
5,8. Alle Werte: [docs/district_indicators.csv](docs/district_indicators.csv),
[docs/state_indicators.csv](docs/state_indicators.csv).

Viele Lücken liegen im Pendlergürtel um Großstädte (Hochtaunuskreis bei Frankfurt, Germersheim bei Karlsruhe und
Mannheim, Wolfenbüttel bei Braunschweig). Eine Erklärung, die man prüfen müsste: Dort laden viele Menschen zu
Hause in der eigenen Garage und brauchen deshalb weniger öffentliche Ladepunkte.

### 7. Der Einbruch 2024 passt zum E-Auto-Markt

![Zuwachs an E-Autos und neue Ladeeinrichtungen pro Jahr](docs/charts/evs_vs_stations_by_year.png)

| Jahr | Zuwachs an reinen E-Autos | Neue Ladeeinrichtungen |
|---|---|---|
| 2023 | +395.228 | 23.737 |
| 2024 | +242.501 (−39 %) | 19.818 (−17 %) |
| 2025 | +382.145 (+58 %) | 20.364 (+3 %) |

2024, nach dem Ende der Kaufprämie (Umweltbonus) im Dezember 2023, wuchs der Bestand an E-Autos um 39 % weniger
als 2023, und es wurden 17 % weniger Ladeeinrichtungen gebaut. Bei nur drei Jahren ist das ein zeitlicher
Zusammenhang, kein Beweis für eine Ursache. Zuwachs = Neuzulassungen minus Abmeldungen.

## Wo zuerst bauen?

Daten: alle 10.957 Gemeinden mit Einwohnern, Mittelpunkt und Verstädterungsgrad am 31.12.2024, Destatis
Gemeindeverzeichnis (`31122024_Auszug_GV.xlsx`).

### 8. Die Entfernung ist nicht das Problem: 98 % wohnen höchstens 10 km von einem Ultraschnelllader entfernt

![Anteil der Bevölkerung bis zu einer bestimmten Entfernung zur nächsten Ladesäule](docs/charts/coverage_curve.png)

Für jede Gemeinde wurde die Luftlinie von ihrem Mittelpunkt zur nächsten Ladesäule berechnet, mit einer Suche
nach dem nächsten Punkt (BallTree, Haversine-Entfernung).

| Bis | Schnelllader (> 22 kW) | Ultraschnelllader (≥ 150 kW) |
|---|---|---|
| 5 km | 92,4 % der Bevölkerung | 88,4 % |
| 10 km | 99,1 % | 98,0 % |
| 15 km | 100,0 % | 99,8 % |

Nur drei Gemeinden mit mindestens 5.000 Einwohnern haben im Umkreis von 15 km keinen Ultraschnelllader, alle in
der Lausitz und im Erzgebirge an der Ostgrenze: Spremberg (16 km), Forst (Lausitz) (20 km), Altenberg (16 km).

![Entfernung von jeder Gemeinde zum nächsten Ultraschnelllader](docs/charts/coverage_map.png)

Die übrigen weißen Flecken sind meist kleine Dörfer: die Eifel an der Grenze zu Belgien und Luxemburg, die
Lausitz und Teile von Mecklenburg-Vorpommern und Brandenburg.

### 9. Deutschland erfüllt das EU-Minimum viermal, aber Großstädte fallen zurück

Die EU-Verordnung AFIR (Verordnung (EU) 2023/1804) verlangt von jedem Mitgliedsstaat mindestens **1,3 kW**
öffentliche Ladeleistung pro reinem E-Auto und **0,8 kW** pro Plug-in-Hybrid. Hier wird das als Maßstab pro Kreis
benutzt (eigentlich ist es ein Ziel für das ganze Land, keine Pflicht für Kreise):

- Deutschland: **14.699 MW** installiert, Maßstab **3.539 MW**, also das **4,2-Fache**
- Kein Kreis liegt unter dem EU-Minimum.

Weil das Minimum die Kreise nicht unterscheidet, wird ein relatives Ziel benutzt: Jeder Kreis sollte mindestens
den **Mittelwert (Median)** erreichen, das 4,4-Fache des AFIR-Maßstabs, etwa 5,8 kW pro reinem E-Auto. 195 Kreise
liegen darunter, zusammen fehlen **2.828 MW**. Die größten Lücken haben Großstädte: **München** (nur das 1,3-Fache
des EU-Minimums, 313 MW fehlen bis zum Median), Frankfurt, Düsseldorf, Köln, Stuttgart. In München können auch
Firmenwagen eine Rolle spielen (BMW). Ergebnisse: [docs/district_demand.csv](docs/district_demand.csv).

Es gibt bewusst **keine Vorhersage** für die nächsten Jahre: Keine Quelle sagt zuverlässig, wo Ladesäulen gebaut
werden. Eine Vorhersage würde nur die Vergangenheit fortschreiben.

Bei 10.338 Ladepunkten fehlte die Leistung. Sie wurde mit dem Median derselben Art ergänzt (22 kW Normalladen,
160 kW Schnellladen).

### 10. Drei Kreistypen (k-Means)

![Kreistypen und Ladeleistung pro E-Auto](docs/charts/district_types.png)

k-Means mit Bevölkerungsdichte, Anteil der Menschen in dicht besiedelten Gemeinden, Autos und E-Autos pro
Einwohner (standardisiert; k über den Silhouettenwert gewählt: k = 3, Wert 0,49) findet drei Typen:

| Typ | Kreise | Einwohner pro km² (Median) | E-Autos pro 1.000 Einwohner | Ladeleistung pro E-Auto (kW) |
|---|---|---|---|---|
| Städte | 82 | 1.527 | 20,2 | 5,2 |
| Landkreise, viele E-Autos | 239 (99 % im Westen) | 178 | 26,7 | 4,4 |
| Landkreise, wenige E-Autos | 68 (88 % im Osten) | 103 | 12,0 | 7,5 |

Das Modell wusste nichts von Ost und West. Es hat die Trennung selbst gefunden, über die E-Autos pro Einwohner.

### 11. Rangliste: wo zuerst bauen?

![Wo zuerst bauen: Priorität pro Kreis](docs/charts/priority_map.png)

Jeder Kreis bekommt drei Perzentile (0 = am besten, 1 = größte Lücke). Die Priorität ist ihr Mittelwert:

1. **Leistungslücke:** Leistung, die heute bis zum Median fehlt, pro 1.000 E-Autos
2. **Vergleichslücke:** Ladeleistung pro E-Auto im Vergleich mit Kreisen desselben Typs
3. **Entfernungslücke:** Anteil der Bevölkerung, der mehr als 10 km vom nächsten Ultraschnelllader entfernt wohnt

| Platz | Kreis | Bundesland | kW pro E-Auto | Anteil > 10 km bis Ultraschnelllader |
|---|---|---|---|---|
| 1 | Odenwaldkreis | Hessen | 1,6 | 19 % |
| 2 | Calw | Baden-Württemberg | 1,5 | 9 % |
| 3 | Uelzen | Niedersachsen | 2,2 | 15 % |
| 4 | Kusel | Rheinland-Pfalz | 2,1 | 12 % |
| 5 | Hameln-Pyrmont | Niedersachsen | 2,2 | 11 % |
| 6 | Spree-Neiße | Brandenburg | 3,2 | 59 % |
| 7 | Oldenburg (Landkreis) | Niedersachsen | 2,5 | 12 % |
| 8 | Biberach | Baden-Württemberg | 2,4 | 8 % |
| 9 | Sigmaringen | Baden-Württemberg | 2,6 | 11 % |
| 10 | Weilheim-Schongau | Bayern | 3,0 | 29 % |

Ganze Liste: [docs/priorities.csv](docs/priorities.csv). Oben stehen vor allem **Landkreise im Westen mit vielen
E-Autos, aber wenig öffentlicher Ladeleistung**, also Orte, an denen E-Autos schon verbreitet sind, das Ladenetz
aber nicht mitgewachsen ist. Großstädte haben große absolute Lücken, stehen aber weiter unten: Die Entfernung zur
nächsten Säule ist dort klein, und sie werden nur mit anderen Städten verglichen.

### 12. Wie stabil ist die Rangliste?

![Wie oft jeder Kreis in den Top 10 bleibt](docs/charts/priority_stability.png)

Gleiche Gewichte sind eine Entscheidung. Deshalb wurde die Rangliste mit allen 36 Gewichtungen in Schritten von
0,1 wiederholt, bei denen jede Lücke zwischen 0,1 und 0,8 bekommt (`src/sensitivity.py`). Im Durchschnitt
**bleiben 8,2 der Top 10 gleich** (mindestens 4). Odenwaldkreis, Calw, Uelzen, Kusel, Hameln-Pyrmont, Spree-Neiße
und Oldenburg sind bei mindestens 75 % der Gewichtungen in den Top 10. Lässt man eine Lücke ganz weg, sieht man,
was das Ergebnis bestimmt: Ohne die Leistungslücke bleiben 8 der Top 10, ohne die Vergleichslücke 7, aber **ohne
die Entfernungslücke nur 3**. Die Entfernung zum nächsten Ultraschnelllader trennt also die Spitzenkreise vom
Rest. Ergebnisse: [docs/priority_sensitivity.csv](docs/priority_sensitivity.csv).

**Grenzen:** Die drei Lücken zählen gleich viel (eine Entscheidung, kein Naturgesetz). Die Luftlinie vom
Gemeindemittelpunkt unterschätzt die echte Fahrstrecke in großen Gemeinden. Laden zu Hause und beim Arbeitgeber,
das auf dem Land sehr wichtig ist, steht nicht in den Daten.

### Datenqualität beim Verknüpfen der Quellen

- **Kreisreform:** Hanau ist 2026 aus dem Main-Kinzig-Kreis ausgetreten. Register und KBA führen Hanau schon
  getrennt (das ist der 401. Kreisname), die Einwohnertabelle (2024) noch nicht. Alle Quellen werden auf die
  Grenzen von 2024 gebracht; Hanau zählt zum Main-Kinzig-Kreis.
- **Gemeinsame Zulassungsstelle:** Das KBA zählt Trier (Stadt) und den Landkreis Trier-Saarburg als einen
  Zulassungsbezirk. Werte pro E-Auto werden deshalb für beide zusammen berechnet.
- **Andere Schreibweise:** „Oldenburg (Oldb)“ im Register, „Oldenburg (Oldenburg)“ bei Destatis.
- **Zuordnung:** Kreisnamen aus dem Register werden über Name **und** Art (Stadt oder Landkreis) zugeordnet, weil
  es München, Karlsruhe, Rostock und andere als Stadt und als Landkreis mit gleichem Namen gibt. Alle 401 Namen
  wurden zugeordnet (400 automatisch, Hanau von Hand).
- **Firmenzulassungen:** Autos werden dort angemeldet, wo der Halter sitzt. Kreise mit Autoherstellern oder großen
  Flotten- und Leasingfirmen haben viel mehr Autos pro Einwohner (Wolfsburg: 977 pro 1.000, Median 638) und
  E-Autos, die woanders fahren. Zehn Kreise mit deutlich mehr Autos oder E-Autos pro Einwohner als der Median
  (Wolfsburg, Ingolstadt, Wiesbaden, Euskirchen, Landkreis München und andere) werden markiert und nicht in die
  Rangliste aufgenommen.
- **Platzhalter-Koordinaten:** Das „Gemeinsame deutsch-luxemburgische Hoheitsgebiet“ (die gemeinsam verwalteten
  Grenzflüsse, 0 Einwohner) hat im Gemeindeverzeichnis die Koordinaten 0/0 und wird weggelassen.

## Datenqualität

### Dateiformat

- Latin-1 statt UTF-8, Semikolon als Trennzeichen, 10 Infozeilen und eine zweite Kopfzeile vor der echten
  Kopfzeile, deutsche Dezimalkommas (`48,442398`) und Datumsangaben (`11.01.2020`)
- Mehrere Werte in einem Feld: Bezahlsysteme und Öffnungszeiten stehen als Liste in einer Zelle
  (`"RFID-Karte;Onlinezahlungsverfahren"`), mehrere Steckertypen pro Ladepunkt (`"AC Typ 2 Steckdose; AC Schuko"`)
- Breites Format: bis zu 6 Ladepunkte pro Zeile, jeder mit eigenen Spalten (Stecker, Leistung, EVSE-ID)
- Andere Entwickler berichten, dass sich der Aufbau zwischen Ausgaben ohne Ankündigung ändert. Das Ladeskript
  **sucht die Kopfzeile deshalb selbst** und **bricht mit einer klaren Meldung ab**, wenn erwartete Spalten fehlen.

### Inhaltliche Prüfungen (`src/data_quality.py`, Ergebnisse in [docs/data_quality.csv](docs/data_quality.csv))

| Prüfung | Ladeeinrichtungen | Anteil |
|---|---|---|
| Leistung eines Ladepunkts fehlt (10.338 Ladepunkte) | 7.362 | 6,18 % |
| „Schnellladeeinrichtung“ ohne Ladepunkt über 22 kW (Schnellladen = mehr als 22 kW laut Verordnung) | 692 | 0,58 % |
| Leistung der Einrichtung kleiner als ihr stärkster Ladepunkt | 132 | 0,11 % |
| Leistung der Einrichtung größer als die Summe ihrer Ladepunkte (nur wenn jeder Ladepunkt eine Leistung hat) | 92 | 0,08 % |
| Ladepunkt über 400 kW | 78 | 0,07 % |
| In Betrieb vor 2009 (darunter 1. Oktober 1992; 8 Einrichtungen am 17.12.2004, vermutlich ein Platzhalter) | 19 | 0,02 % |
| Koordinaten außerhalb Deutschlands: Tippfehler (Wegberg Breite 55,12 statt 51,12; Lemgo Länge 4) | 3 | 0,00 % |
| **Mindestens eine Auffälligkeit** | **7.664** | **6,4 %** |

Gelernt: Eine erste Version der Prüfung „Leistung größer als die Summe der Ladepunkte“ markierte 6.234
Einrichtungen. Fast alle hatten einen Ladepunkt ohne Leistung, dasselbe Problem wurde also doppelt gezählt. Seit
die Prüfung nur vollständige Einrichtungen betrachtet, sind es 92.

Weitere Hinweise:

- **Nur aktive Ladesäulen:** Das Register führt Säulen in Betrieb oder Wartung, keine abgebauten. Ein Verlauf aus
  den Inbetriebnahme-Daten fehlt deshalb um Säulen, die es nicht mehr gibt (Survivorship Bias).
- **Standorte:** 57.464 Einrichtungen haben dieselben Koordinaten und denselben Betreiber wie eine andere. Das ist
  normal (mehrere Säulen auf einem Parkplatz) und kein Fehler, aber für die Versorgung sollte man Standorte
  zählen, nicht Einrichtungen.
- **401 Kreisnamen** bei 400 Kreisen in der Einwohnertabelle von 2024: Der 401. ist Hanau, seit 2026 kreisfrei
  (siehe oben).

Auffälligkeiten werden pro Einrichtung in der Tabelle `station_flags` gespeichert, damit spätere Analysen
betroffene Säulen ausschließen können.

## Interaktive App

`app/streamlit_app.py` hat zwei Tabs:

- **Ladesäule finden:** Suche ab dem eigenen Standort (GPS, der Browser fragt vorher) oder ab einer der 10.956
  deutschen Gemeinden, auf Wunsch gefiltert nach Leistung und Stecker. Karte und Kartenliste zeigen die nächsten
  Ladesäulen mit Entfernung, Betreiber, Adresse, Leistung, Steckern, Anzahl der Ladepunkte, Öffnungszeiten und ob
  man mit Bankkarte zahlen kann. „Route“ öffnet den Weg in Google Maps (auf dem Handy in der Google-Maps-App).
  Säulen eines Betreibers an derselben Adresse werden als ein Standort gezeigt (119.045 Einrichtungen an etwa
  65.000 Standorten).
- **Wo fehlen Ladesäulen?** Die Priorität als Kreiskarte mit Infofenstern und die Top 15.

Die App liest kleine Dateien in `app/assets` (geschrieben von `src/export_app_data.py`) und läuft deshalb ohne die
Datenbank. Die Suche steht in `app/logic.py`, getrennt von der Seite, damit sie getestet werden kann.

**Preise** stehen nicht im Register. Seit April 2024 müssen Betreiber nach der EU-Verordnung AFIR ihre Ad-hoc-Preise
veröffentlichen; in Deutschland werden sie auf der Mobilithek als DATEX-II-Daten gesammelt. Die App zeigt schon
eine Preisspalte, wenn es `app/assets/prices.csv` (Spalten `station_id`, `price`) gibt. Der nächste Schritt wäre,
die Daten der Mobilithek zu laden.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

22 Unit-Tests für das Einlesen von Zahlen, die Entfernungen zum nächsten Punkt, die Priorität und die Suche in der
App (Entfernungen, Filter, Steckernamen, Route-Link, Zusammenfassen von Säulen pro Standort). Sie laufen bei
jedem Push mit GitHub Actions.

## Ausführen

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Die Rohdateien kommen nach `data/raw` (Register-CSV, Tabellen von Destatis und KBA und die VG2500-Grenzen als
`vg2500_01-01-2026.utm32s.shape.zip` vom BKG, entpackt nach `data/raw/vg2500`). Dann:

```bash
python src/load_stations.py   # neueste CSV in data/raw -> data/charging.db
python src/data_quality.py    # Qualitätsprüfungen -> docs/data_quality.csv, Tabelle station_flags
python src/charts.py          # Wachstum, Leistung, Karte, Bundesländer -> docs/charts
python src/load_districts.py  # Einwohner (Destatis) und Autos (KBA) pro Kreis, Verknüpfung mit dem Register
python src/indicators.py      # Kennzahlen pro Kreis und Bundesland -> docs/*_indicators.csv, Diagramme
python src/coverage.py        # Entfernung von jeder Gemeinde zum nächsten Schnelllader
python src/demand.py          # AFIR-Maßstab und Lücke pro Kreis
python src/priorities.py      # Kreistypen (k-Means) und Rangliste
python src/sensitivity.py     # Stabilität der Rangliste bei anderen Gewichten
python src/export_app_data.py # kleine Datendateien für die App -> app/assets
streamlit run app/streamlit_app.py
```

Datenbank `data/charging.db`:

| Tabelle | Inhalt |
|---|---|
| `stations` | eine Zeile pro Ladeeinrichtung, englische Spaltennamen, Zahlen und Datum umgewandelt |
| `charge_points` | eine Zeile pro Ladepunkt (langes Format): Stecker, Leistung, EVSE-ID |
| `station_flags` | Ladeeinrichtung und nicht bestandene Prüfung |
| `load_info` | welche Datei geladen wurde, Kodierung, Kopfzeile |
| `districts` | 400 Kreise: Einwohner, Fläche, Autos und E-Autos 2023–2026, Zulassungsbezirk |
| `district_mapping` | Kreisname im Register → 5-stelliger Kreisschlüssel, mit Art der Zuordnung |
| `district_indicators` / `unit_indicators` | Kennzahlen pro Kreis / pro Zulassungsbezirk, Markierung Firmenzulassungen |
| `municipality_coverage` | jede Gemeinde: Einwohner, Verstädterung, km zum nächsten Schnell- / Ultraschnelllader |
| `district_demand` | installierte Leistung, AFIR-Maßstab, Lücke zum Median |
| `district_types` / `priorities` | Kreistyp aus k-Means; Priorität und Platz |

## Projektaufbau

```
app/     Streamlit-App, ihre Suchlogik und Datendateien
data/    Rohdaten und Datenbank (nicht in Git)
docs/    Diagramme, Ergebnistabellen, Screenshots
src/     Datenpipeline und Analysen (geo.py: Grenzen und Kartenhilfen, utils.py: gemeinsame Funktionen)
tests/   Unit-Tests
```

## Lizenz

Code: MIT (siehe [LICENSE](LICENSE)). Daten: siehe Tabelle unter [Daten](#daten). Diagramme und App-Dateien
enthalten Grenzen © GeoBasis-DE / BKG 2026 (dl-de/by-2-0) und Daten der Bundesnetzagentur (CC BY 4.0).
