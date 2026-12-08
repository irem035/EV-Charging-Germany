# Ladesäulen in Deutschland

![tests](https://github.com/irem035/EV-Charging-Germany/actions/workflows/tests.yml/badge.svg)

**Wo fehlen in Deutschland öffentliche Ladesäulen für Elektroautos, und wo sollte man als Nächstes bauen?**
Für dieses Datenprojekt wurden die 119.000 Ladesäulen aus dem offiziellen Register mit Einwohnerzahlen,
zugelassenen Autos und Kreisgrenzen verknüpft. Am Ende stehen eine Rangliste der Kreise und eine interaktive Karte.

## Auf einen Blick

![Wo zuerst bauen: Priorität pro Kreis](docs/charts/priority_map.png)

- Fast alle wohnen nah genug an einer Ultraschnellladesäule (150 kW oder mehr): 98 % haben höchstens 10 km bis
  zur nächsten. Die Entfernung ist also nicht das Hauptproblem.
- Eher fehlt Leistung. Insgesamt hat Deutschland viermal so viel Ladeleistung, wie die EU mindestens verlangt
  (AFIR). Trotzdem liegen 195 Kreise unter dem deutschen Mittelwert, und zusammen fehlen ihnen 2.828 MW. In
  absoluten Zahlen sind die Lücken in Großstädten am größten (München, Frankfurt, Düsseldorf).
- Ganz oben in der Rangliste stehen Landkreise im Westen, in denen schon viele E-Autos fahren, es aber wenig
  öffentliche Ladeleistung gibt: Odenwaldkreis, Calw, Uelzen, Kusel, Hameln-Pyrmont. Sieben der Top 10 bleiben
  auch bei mindestens 75 % von 36 anderen Gewichtungen in den Top 10.
- 2024 kamen 17 % weniger neue Ladesäulen dazu. Im selben Jahr wuchs die Zahl der E-Autos um 39 % weniger,
  nachdem die Kaufprämie weggefallen war.
- Die App zeigt die nächsten Ladesäulen am eigenen Standort oder in jedem deutschen Ort. Man kann nach Leistung
  und Stecker filtern, und jede Säule hat einen Route-Knopf für Google Maps.

<img src="docs/screenshots/app_find_charger.jpg" alt="Die App auf dem Handy: Ladesäulen in der Nähe in Stuttgart" width="320">

Was im Projekt steckt: Behörden-CSV-Dateien, die erst aufgeräumt werden mussten (Zeichenkodierung, Kopfzeile
finden, breites in langes Format), SQLite, Prüfung der Datenqualität, vier öffentliche Quellen mit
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

Im Register stehen nur Betreiber, die das Anzeigeverfahren abgeschlossen haben. In Wirklichkeit gibt es also mehr
öffentliche Ladesäulen. Das steht auch so in der Datei selbst.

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
2023 war das Rekordjahr. 2024 kamen weniger dazu, 2025 nur wenig mehr. Ein möglicher Grund, den Ergebnis 7
genauer anschaut: Die staatliche Kaufprämie für E-Autos (Umweltbonus) lief im Dezember 2023 aus, und 2024 wurden
weniger E-Autos zugelassen. Die letzten Monate im Register sind wahrscheinlich noch unvollständig, weil Betreiber
neue Säulen erst verspätet melden. Wie groß diese Verspätung ist, ließe sich mit älteren Ausgaben des Registers
herausfinden.

### 2. Der Wechsel zum Ultraschnellladen

![Leistung der neuen Ladepunkte pro Jahr](docs/charts/power_mix.png)

Anteil der neuen Ladepunkte mit **150 kW oder mehr**: 2019: 5,8 % → 2021: 11,5 % → 2023: 19,9 % →
**2025: 30,8 %**. Neue Säulen sind also immer öfter zum schnellen Laden unterwegs gedacht und nicht nur zum
langsamen Laden beim Parken.

### 3. Karte: dicht in den Städten, dünn im Nordosten

![Öffentliche Ladesäulen in Deutschland](docs/charts/map.png)

Auf der Dichtekarte sieht man Häufungen um Berlin, Hamburg, das Ruhrgebiet, Rhein-Main, Stuttgart und München.
Dazwischen gibt es große Flächen mit wenigen Säulen, vor allem in Mecklenburg-Vorpommern und Brandenburg.
Schnelllader stehen dort, wo Städte und Autobahnen sind.

### 4. Bundesländer: Städte laden langsam, der Osten schnell

![Bundesländer im Vergleich](docs/charts/states.png)

In Berlin (14 %) und Hamburg (15 %) ist der Anteil an Schnellladeeinrichtungen am kleinsten, weil in Städten
viele Autos langsam am Straßenrand laden. Am größten ist er in Sachsen-Anhalt (43 %), Thüringen (41 %) und
Mecklenburg-Vorpommern (39 %). Dort gibt es insgesamt weniger Säulen, deshalb machen die Schnelllader an den
Hauptstraßen einen größeren Teil aus. Die absoluten Zahlen hängen vor allem an der Einwohnerzahl. Wie es **pro
Einwohner und pro E-Auto** aussieht, kommt weiter unten.

## Versorgung pro Einwohner und pro E-Auto

Einwohner pro Kreis: Destatis `04-kreise.xlsx` (Basis Zensus 2022). Autos und E-Autos: KBA-Tabelle FZ1
(Blatt FZ1.2).

### 5. Deutschland hat 2,6 Ladepunkte pro 1.000 Einwohner und 14,7 E-Autos pro Ladepunkt

![Versorgung pro Bundesland](docs/charts/states_per_capita.png)

Gezählt sind E-Autos pro öffentlichem Ladepunkt, reine E-Autos und Plug-in-Hybride zusammen. Am knappsten ist es
im **Saarland mit 21,5**, danach kommt Rheinland-Pfalz mit 19,0. Am wenigsten Autos teilen sich einen Ladepunkt in
**Mecklenburg-Vorpommern (9,0)**, Berlin (10,4) und Thüringen (10,5). Der Osten hat zwar wenige Ladepunkte pro
Einwohner, aber auch wenige E-Autos, und so kommen auf einen Ladepunkt weniger Autos. Die meisten Ladepunkte pro
Einwohner hat Hamburg (3,5).

### 6. Kreise mit möglichen Lücken

![E-Autos pro öffentlichem Ladepunkt nach Kreis](docs/charts/evs_per_point_map.png)

Die meisten E-Autos pro Ladepunkt haben Germersheim (33,6), der Hochtaunuskreis (33,3), Altenkirchen (Westerwald)
(31,5), Wolfenbüttel (30,3) und München (Stadt) (29,8). Mitgezählt sind nur Kreise mit mindestens 2.000 E-Autos
und ohne viele Firmenzulassungen. Am anderen Ende liegen Heilbronn (Stadt) mit 5,1, Vorpommern-Rügen mit 5,4,
Heidelberg mit 5,8 und Oder-Spree mit 5,8. Alle Werte: [docs/district_indicators.csv](docs/district_indicators.csv),
[docs/state_indicators.csv](docs/state_indicators.csv).

Viele dieser Lücken liegen im Pendlergürtel um Großstädte (Hochtaunuskreis bei Frankfurt, Germersheim bei
Karlsruhe und Mannheim, Wolfenbüttel bei Braunschweig). Vielleicht laden dort viele Menschen zu Hause in der
eigenen Garage und brauchen weniger öffentliche Ladepunkte. Geprüft ist das aber nicht.

### 7. Der Einbruch 2024 passt zum E-Auto-Markt

![Zuwachs an E-Autos und neue Ladeeinrichtungen pro Jahr](docs/charts/evs_vs_stations_by_year.png)

| Jahr | Zuwachs an reinen E-Autos | Neue Ladeeinrichtungen |
|---|---|---|
| 2023 | +395.228 | 23.737 |
| 2024 | +242.501 (−39 %) | 19.818 (−17 %) |
| 2025 | +382.145 (+58 %) | 20.364 (+3 %) |

Im Dezember 2023 fiel die Kaufprämie (Umweltbonus) weg. 2024 wuchs der Bestand an E-Autos dann um 39 % weniger
als 2023, und es wurden 17 % weniger Ladeeinrichtungen gebaut. Bei nur drei Jahren ist das ein zeitlicher
Zusammenhang und kein Beweis für eine Ursache. Zuwachs heißt hier: Neuzulassungen minus Abmeldungen.

## Wo zuerst bauen?

Grundlage sind alle 10.957 Gemeinden mit Einwohnern, Mittelpunkt und Verstädterungsgrad am 31.12.2024 aus dem
Destatis-Gemeindeverzeichnis (`31122024_Auszug_GV.xlsx`).

### 8. Die Entfernung ist nicht das Problem: 98 % wohnen höchstens 10 km von einem Ultraschnelllader entfernt

![Anteil der Bevölkerung bis zu einer bestimmten Entfernung zur nächsten Ladesäule](docs/charts/coverage_curve.png)

Für jede Gemeinde wurde die Luftlinie von ihrem Mittelpunkt bis zur nächsten Ladesäule berechnet. Das läuft über
eine Suche nach dem nächsten Punkt (BallTree, Haversine-Entfernung).

| Bis | Schnelllader (> 22 kW) | Ultraschnelllader (≥ 150 kW) |
|---|---|---|
| 5 km | 92,4 % der Bevölkerung | 88,4 % |
| 10 km | 99,1 % | 98,0 % |
| 15 km | 100,0 % | 99,8 % |

Nur drei Gemeinden mit 5.000 Einwohnern oder mehr haben im Umkreis von 15 km keinen Ultraschnelllader. Alle drei
liegen an der Ostgrenze, in der Lausitz und im Erzgebirge: Spremberg (16 km), Forst (Lausitz) (20 km), Altenberg
(16 km).

![Entfernung von jeder Gemeinde zum nächsten Ultraschnelllader](docs/charts/coverage_map.png)

Die übrigen weißen Flecken sind meist kleine Dörfer. Sie liegen in der Eifel an der Grenze zu Belgien und
Luxemburg, in der Lausitz und in Teilen von Mecklenburg-Vorpommern und Brandenburg.

### 9. Viermal das EU-Minimum, aber Großstädte liegen zurück

Nach der EU-Verordnung AFIR (Verordnung (EU) 2023/1804) braucht jeder Mitgliedsstaat mindestens **1,3 kW**
öffentliche Ladeleistung pro reinem E-Auto und **0,8 kW** pro Plug-in-Hybrid. Eigentlich ist das ein Ziel für das
ganze Land und keine Pflicht für einzelne Kreise. Hier dient es trotzdem als Maßstab pro Kreis:

- Deutschland: **14.699 MW** installiert, Maßstab **3.539 MW**, also das **4,2-Fache**
- Kein Kreis liegt unter dem EU-Minimum.

Zum Vergleichen der Kreise taugt das Minimum deshalb nicht. Stattdessen gibt es ein relatives Ziel: Jeder Kreis
sollte mindestens den **Mittelwert (Median)** erreichen. Das ist das 4,4-Fache des AFIR-Maßstabs, ungefähr 5,8 kW
pro reinem E-Auto. 195 Kreise schaffen das nicht, und zusammen fehlen ihnen **2.828 MW**. Am größten sind die
Lücken in Großstädten. **München** kommt nur auf das 1,3-Fache des EU-Minimums, bis zum Median fehlen 313 MW.
Danach folgen Frankfurt, Düsseldorf, Köln und Stuttgart. In München können auch Firmenwagen eine Rolle spielen
(BMW). Ergebnisse: [docs/district_demand.csv](docs/district_demand.csv).

Eine **Vorhersage** für die nächsten Jahre gibt es absichtlich nicht. Keine Quelle sagt zuverlässig, wo neue
Ladesäulen gebaut werden, und eine Vorhersage würde nur die Vergangenheit weiterschreiben.

Bei 10.338 Ladepunkten fehlte die Leistung. Dort wurde der Median derselben Art eingesetzt (22 kW Normalladen,
160 kW Schnellladen).

### 10. Drei Kreistypen (k-Means)

![Kreistypen und Ladeleistung pro E-Auto](docs/charts/district_types.png)

Für k-Means wurden Bevölkerungsdichte, der Anteil der Menschen in dicht besiedelten Gemeinden sowie Autos und
E-Autos pro Einwohner standardisiert. k wurde über den Silhouettenwert gewählt (k = 3, Wert 0,49). Herausgekommen
sind drei Typen:

| Typ | Kreise | Einwohner pro km² (Median) | E-Autos pro 1.000 Einwohner | Ladeleistung pro E-Auto (kW) |
|---|---|---|---|---|
| Städte | 82 | 1.527 | 20,2 | 5,2 |
| Landkreise, viele E-Autos | 239 (99 % im Westen) | 178 | 26,7 | 4,4 |
| Landkreise, wenige E-Autos | 68 (88 % im Osten) | 103 | 12,0 | 7,5 |

Ob ein Kreis im Osten oder im Westen liegt, wusste das Modell nicht. Die Trennung hat es trotzdem gefunden, und
zwar über die E-Autos pro Einwohner.

### 11. Rangliste: wo zuerst bauen?

![Wo zuerst bauen: Priorität pro Kreis](docs/charts/priority_map.png)

Jeder Kreis bekommt drei Perzentile (0 = am besten, 1 = größte Lücke), und die Priorität ist ihr Mittelwert:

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

Die ganze Liste steht in [docs/priorities.csv](docs/priorities.csv). Oben landen vor allem **Landkreise im Westen
mit vielen E-Autos und wenig öffentlicher Ladeleistung**. Dort sind E-Autos schon verbreitet, aber das Ladenetz
ist nicht mitgewachsen. Großstädte haben zwar große absolute Lücken, stehen aber weiter unten: Die nächste Säule
ist dort nicht weit, und sie werden nur mit anderen Städten verglichen.

### 12. Wie stabil ist die Rangliste?

![Wie oft jeder Kreis in den Top 10 bleibt](docs/charts/priority_stability.png)

Dass alle drei Lücken gleich viel zählen, ist eine Entscheidung. Darum wurde die Rangliste mit allen 36
Gewichtungen in 0,1-Schritten neu berechnet, bei denen jede Lücke zwischen 0,1 und 0,8 bekommt
(`src/sensitivity.py`). Im Schnitt **bleiben 8,2 der Top 10 gleich**, mindestens 4. Odenwaldkreis, Calw, Uelzen,
Kusel, Hameln-Pyrmont, Spree-Neiße und Oldenburg sind bei mindestens 75 % der Gewichtungen in den Top 10.

Lässt man eine Lücke ganz weg, sieht man, was das Ergebnis trägt. Ohne die Leistungslücke bleiben 8 der Top 10,
ohne die Vergleichslücke 7, ohne die Entfernungslücke aber **nur 3**. Was die Spitzenkreise vom Rest abhebt, ist
also vor allem die Entfernung zum nächsten Ultraschnelllader. Ergebnisse:
[docs/priority_sensitivity.csv](docs/priority_sensitivity.csv).

Das Modell hat auch Grenzen. Die drei Lücken zählen gleich viel, und das ist eine Entscheidung, kein Naturgesetz.
Die Luftlinie vom Gemeindemittelpunkt ist in großen Gemeinden kürzer als die echte Fahrstrecke. Und Laden zu Hause
oder beim Arbeitgeber, das auf dem Land sehr wichtig ist, fehlt in den Daten.

### Datenqualität beim Verknüpfen der Quellen

- Kreisreform: Hanau ist 2026 aus dem Main-Kinzig-Kreis ausgetreten. Register und KBA führen Hanau schon getrennt
  (daher der 401. Kreisname), die Einwohnertabelle von 2024 noch nicht. Alle Quellen werden deshalb auf die
  Grenzen von 2024 gebracht, und Hanau zählt zum Main-Kinzig-Kreis.
- Gemeinsame Zulassungsstelle: Trier (Stadt) und der Landkreis Trier-Saarburg sind beim KBA ein einziger
  Zulassungsbezirk. Werte pro E-Auto gibt es deshalb nur für beide zusammen.
- Andere Schreibweise: Im Register heißt es „Oldenburg (Oldb)“, bei Destatis „Oldenburg (Oldenburg)“.
- Zuordnung: Kreisnamen aus dem Register werden über Name **und** Art (Stadt oder Landkreis) zugeordnet. München,
  Karlsruhe, Rostock und andere gibt es nämlich als Stadt und als Landkreis mit gleichem Namen. Zugeordnet wurden
  alle 401 Namen, 400 automatisch und Hanau von Hand.
- Firmenzulassungen: Autos werden dort angemeldet, wo der Halter sitzt. In Kreisen mit Autoherstellern oder großen
  Flotten- und Leasingfirmen gibt es deshalb viel mehr Autos pro Einwohner (Wolfsburg: 977 pro 1.000, Median 638)
  und E-Autos, die eigentlich woanders fahren. Zehn Kreise mit deutlich mehr Autos oder E-Autos pro Einwohner als
  der Median (Wolfsburg, Ingolstadt, Wiesbaden, Euskirchen, Landkreis München und andere) sind markiert und kommen
  nicht in die Rangliste.
- Platzhalter-Koordinaten: Das „Gemeinsame deutsch-luxemburgische Hoheitsgebiet“ (die gemeinsam verwalteten
  Grenzflüsse, 0 Einwohner) steht im Gemeindeverzeichnis mit den Koordinaten 0/0 und wird weggelassen.

## Datenqualität

### Dateiformat

- Latin-1 statt UTF-8, Semikolon als Trennzeichen, 10 Infozeilen und eine zweite Kopfzeile vor der echten
  Kopfzeile, deutsche Dezimalkommas (`48,442398`) und Datumsangaben (`11.01.2020`)
- Mehrere Werte in einem Feld: Bezahlsysteme und Öffnungszeiten stehen als Liste in einer Zelle
  (`"RFID-Karte;Onlinezahlungsverfahren"`), mehrere Steckertypen pro Ladepunkt (`"AC Typ 2 Steckdose; AC Schuko"`)
- Breites Format: bis zu 6 Ladepunkte pro Zeile, jeder mit eigenen Spalten (Stecker, Leistung, EVSE-ID)
- Andere Entwickler berichten, dass sich der Aufbau zwischen zwei Ausgaben ohne Ankündigung ändert. Deshalb
  **sucht das Ladeskript die Kopfzeile selbst** und **bricht mit einer klaren Meldung ab**, wenn erwartete Spalten
  fehlen.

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

Ein Fehler aus der ersten Version: Die Prüfung „Leistung größer als die Summe der Ladepunkte“ hat damals 6.234
Einrichtungen markiert. Fast alle davon hatten einen Ladepunkt ohne Leistung, dasselbe Problem wurde also doppelt
gezählt. Jetzt schaut die Prüfung nur auf vollständige Einrichtungen, und es bleiben 92.

Außerdem:

- Im Register stehen nur Säulen, die in Betrieb oder in Wartung sind, keine abgebauten. Ein Verlauf aus den
  Inbetriebnahme-Daten fehlt deshalb um Säulen, die es nicht mehr gibt (Survivorship Bias).
- 57.464 Einrichtungen haben dieselben Koordinaten und denselben Betreiber wie eine andere. Das ist normal, weil
  mehrere Säulen auf einem Parkplatz stehen, und kein Fehler. Für die Versorgung sollte man aber Standorte zählen
  und nicht Einrichtungen.
- Es gibt 401 Kreisnamen, aber nur 400 Kreise in der Einwohnertabelle von 2024. Der 401. ist Hanau, seit 2026
  kreisfrei (siehe oben).

Jede Auffälligkeit wird pro Einrichtung in der Tabelle `station_flags` gespeichert. So können spätere Analysen
betroffene Säulen ausschließen.

## Interaktive App

`app/streamlit_app.py` hat zwei Tabs:

- **Ladesäule finden:** Gesucht wird ab dem eigenen Standort (GPS, der Browser fragt vorher) oder ab einer der
  10.956 deutschen Gemeinden, auf Wunsch gefiltert nach Leistung und Stecker. Karte und Liste zeigen die nächsten
  Ladesäulen mit Entfernung, Betreiber, Adresse, Leistung, Steckern, Anzahl der Ladepunkte, Öffnungszeiten und ob
  man mit Bankkarte zahlen kann. Über „Route“ öffnet sich der Weg in Google Maps, auf dem Handy in der
  Google-Maps-App. Säulen eines Betreibers an derselben Adresse erscheinen als ein Standort (119.045 Einrichtungen
  an etwa 65.000 Standorten).
- **Wo fehlen Ladesäulen?** Hier gibt es die Priorität als Kreiskarte mit Infofenstern und die Top 15.

Die App braucht keine Datenbank. Sie liest nur kleine Dateien in `app/assets`, die `src/export_app_data.py`
schreibt. Die Suche liegt in `app/logic.py`, getrennt von der Seite, damit man sie testen kann.

Preise stehen nicht im Register. Seit April 2024 müssen Betreiber laut AFIR ihre Ad-hoc-Preise veröffentlichen,
und in Deutschland werden sie auf der Mobilithek als DATEX-II-Daten gesammelt. Eine Preisspalte ist in der App
schon vorbereitet. Sie erscheint, sobald es `app/assets/prices.csv` (Spalten `station_id`, `price`) gibt. Als
Nächstes müssten also die Daten der Mobilithek geladen werden.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

Die 22 Unit-Tests prüfen das Einlesen von Zahlen, die Entfernungen zum nächsten Punkt, die Priorität und die Suche
in der App (Entfernungen, Filter, Steckernamen, Route-Link, Zusammenfassen von Säulen pro Standort). GitHub
Actions lässt sie bei jedem Push laufen.

## Ausführen

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Die Rohdateien gehören nach `data/raw`: die Register-CSV, die Tabellen von Destatis und KBA und die VG2500-Grenzen
vom BKG als `vg2500_01-01-2026.utm32s.shape.zip`, entpackt nach `data/raw/vg2500`. Danach:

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
