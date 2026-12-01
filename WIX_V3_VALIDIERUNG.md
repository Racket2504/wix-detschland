# WIX Methodik 3.0 – Validierung (Stand 1.12.2026)

Datenbasis: Eurostat-Abruf am 1.12.2026. Aktuelles Quartal = Q3'26 (neuestes BIP-Quartal),
Monatsdaten bis 09/2026 (Exporte und Insolvenzen bis 08/2026). Schulden und Defizit
reichen bis Q2'26 und werden für Q3'26 fortgeschrieben (Publikations-Lag).
Tabellen neu erzeugen mit `python validate_v3.py`.

## Ergebnis in einem Satz

**WIX v3 für Q3'26: 51,3 → Warnzone** (v2 auf heutigen Daten: 60,9 nachgerechnet bzw. 62,8 mit dem
unveränderten v2-Skript; am 1.11.2026 zeigte v2 noch 70,8).

Schon der Sprung von 70,8 (1.11.) auf 62,8 (1.12.) im **unveränderten** v2-Skript zeigt das Problem:
Ein einziger neuer Monat mit anderen Basiseffekten bei Exporten, Handelsbilanz und Bau hat den Index
um 8 Punkte bewegt, ohne dass sich die Lage nennenswert geändert hätte.

## Datenproblem nebenbei gefunden: Inflation war eingefroren

`prc_hicp_manr` (HICP, ECOICOP 1) wird von Eurostat nicht mehr fortgeschrieben: der letzte Wert ist
12/2025. v2 hat deshalb seit Monaten eine Inflation von 2,3 % angezeigt. Nachfolger ist
**`prc_hicp_minr`** (ECOICOP ver. 2, `unit=RCH_A`, `coicop18=TOTAL`), live geprüft, Daten bis 11/2026.
Aktueller 3-Monats-Schnitt (Jul–Sep 2026): 3,0 %.

## 1. Vergleich v2 / v3

| Quartal | v2 veröffentlicht | v2 nachgerechnet (heutige Daten) | v3 | Zone v3 |
|---|---:|---:|---:|---|
| Q2'09 | 23,2 | 23,3 | **28,9** | Systemkrise |
| Q3'17 | 82,7 | 82,9 | **80,2** | Gesund |
| Q2'20 | 43,6 | 43,7 | **42,2** | Warnung |
| Q4'22 | 45,7 | 45,9 | **45,7** | Warnung |
| Q4'25 | 64,3 | 66,5 | **56,5** | Stabil |
| Q3'26 (aktuell) | 70,8 (1.11.) | 60,9 | **51,3** | Warnung |

### Plausibilität

| Prüfpunkt | v3 | Bewertung |
|---|---|---|
| Finanzkrise tief | Q1'09–Q4'09: 29,6 / 28,9 / 24,6 / 25,4 | ✓ Systemkrise |
| Boom 2017/18 hoch | Q1'17–Q2'18: 72,1–80,2 | ✓ Gesund |
| Krise 2020 deutlich niedriger | Q2'20 42,2, Q3'20 39,9 | ✓ Warnung bis Kritisch |
| Krise 2022/23 deutlich niedriger | Q4'22 45,7, Q1'23–Q3'23 42,1 / 41,7 / 38,4 | ✓ Warnung bis Kritisch |
| Aktuelle Lage Warn- bis Stabilzone | Q3'26 51,3, seit Q1'23 zwischen 38 und 57 | ✓ Warnung |

Ehrliche Einschränkungen:

* **Finanzkrise etwas höher als in v2** (29 statt 23). Grund: Die neuen Strukturkennzahlen waren
  2009 gut (Defizit -1,2 %, Handelsbilanz 5,4 % BIP, Erwerbstätigkeit +0,2 %, Sozialabgaben 39,9 %).
  Das ist korrekt: Deutschland ging 2009 mit soliden Staatsfinanzen in die Krise.
* **Q2'21 = 75,1** ist ein Basiseffekt-Ausreißer (BIP, Industrie und Exporte gegenüber dem
  Corona-Tief 2020). Die 3-Monats-Glättung hilft bei Monatsrauschen, aber nicht gegen
  Vorjahresvergleiche mit einem Krisenquartal. v2 lag dort bei 83,1.
* **Q1'10** springt von 25 auf 55: das Gegenstück zur Krise, dieselbe Ursache.

## 2. Sensitivität: Beitrag zum aktuellen WIX Q3'26

Score × Gewicht. Die letzte Spalte zeigt, wie stark ein Indikator den WIX über bzw. unter die
neutrale 50 zieht.

| Indikator | Rohwert | Score | Gewicht | Beitrag | Zug ggü. 50 |
|---|---:|---:|---:|---:|---:|
| Staatsschulden | 63,4 % BIP | 83,0 | 7 % | 5,81 | +2,31 |
| Inflation | 3,0 % | 75,0 | 8 % | 6,00 | +2,00 |
| Produktivität | +1,6 % | 90,0 | 5 % | 4,50 | +2,00 |
| BIP | +1,1 % | 68,3 | 8 % | 5,46 | +1,46 |
| Exporte (real) | +2,8 % | 67,3 | 6 % | 4,04 | +1,04 |
| Arbeitslosenquote | 6,57 % (+0,27 Pp. ggü. Vj.) | 55,9 | 12 % | 6,71 | +0,71 |
| Handelsbilanz | 4,4 % BIP | 55,1 | 3 % | 1,65 | +0,15 |
| Bau | -0,1 % | 49,4 | 4 % | 1,98 | -0,02 |
| Industrie | -0,4 % | 46,4 | 7 % | 3,25 | -0,25 |
| Erwerbstätigkeit | -0,5 % | 37,5 | 4 % | 1,50 | -0,50 |
| Investitionen | -1,1 % | 39,0 | 6 % | 2,34 | -0,66 |
| Insolvenzen | +9,1 % | 34,9 | 7 % | 2,44 | -1,06 |
| Einzelhandel | -1,5 % | 31,2 | 6 % | 1,87 | -1,13 |
| Auftragseingänge | -3,0 % (fest) | 20,0 | 4 % | 0,80 | -1,20 |
| Sozialabgabenquote | 42,3 % | 28,3 | 7 % | 1,98 | -1,52 |
| Staatsdefizit | -3,7 % BIP | 16,0 | 6 % | 0,96 | -2,04 |
| **Summe** | | | 100 % | **51,3** | +1,3 |

**Was den Wert noch stützt:** die (im EU-Vergleich) niedrige Schuldenquote, die Inflation
nahe am Ziel, das BIP-Plus von 1,1 % und die Produktivität. Die Produktivität ist allerdings
teilweise ein Spiegel sinkender Beschäftigung (BIP +1,1 % bei Erwerbstätigkeit -0,5 %).

**Was ihn drückt:** Defizit, Sozialabgaben, Einzelhandel, Insolvenzen, sinkende
Erwerbstätigkeit und schwache Investitionen, also genau die Belastungen, die v2 nicht abbildete.

## 3. Begründung der Schwellen

Statistische Basis: Median und Standardabweichung (σ) der Rohwerte Q1'06–Q3'26.

| Indikator | Formel | Begründung | Median / σ |
|---|---|---|---|
| BIP | 50 + YoY/3 × 50 | unverändert; ±3 % ≈ 1 σ | 1,4 / 2,9 |
| Industrie | 50 + YoY/6 × 50 | ±6 % ≈ 1 σ; v2 (/5) war bei normalen Schwankungen zu schnell am Anschlag | 0,0 / 6,6 |
| Exporte | 50 + YoY/8 × 50 | real und 3M-geglättet; ±8 % ≈ 1 σ; v2 (/4) gab schon bei +4 % volle Punkte | 0,0 / 8,0 |
| Handelsbilanz | 50 + (S−4) × 12,5 | Niveau statt Veränderung, so gibt es keine Basiseffekte mehr; 4 % = neutral, 8 % = 100 | 6,3 / 1,4 |
| Bau | 50 + YoY/10 × 50 | Bau ist witterungsbedingt sehr volatil; /10 ≈ 2 σ, Bau bewegt den WIX nur bei großen Ausschlägen | 0,1 / 4,8 |
| Arbeitslosenquote | 100 − (r−4,5) × 20 − 10 × Anstieg | 4,5 % ≈ Vollbeschäftigung (unter dem bisherigen Tiefstwert der Näherung, 5,4 %); 9,5 % = 0 entspricht der Lage 2005/06; Trendstrafe, weil ein Anstieg um 1 Pp. in einem Jahr ein klassisches Rezessionssignal ist | 6,6 / 2,0 |
| Erwerbstätigkeit | 50 + YoY/2 × 50 | ±2 % ≈ historische Extremwerte; /1 (Vorschlag) war zu 49 % am Anschlag, siehe unten | 0,9 / 0,7 |
| Defizit | 50 + (d+2) × 20 | −3 % = Maastricht-Grenze (Score 30); −2 % ≈ vertretbares Dauerniveau (50); Überschuss ≥ 0,5 % = 100 | −0,8 / 2,0 |
| Investitionen | 50 + YoY/5 × 50 | Investitionen schwanken etwa 1,5-mal so stark wie das BIP; ±5 % ≈ 1 σ | 1,4 / 4,3 |
| Sozialabgaben | 100 − (s−38) × 50/3 | 40 % = politische „Sozialgarantie“-Marke (Score 67); 41 % = neutral; 44 % = 0 | 40,0 / 0,8 |

### Skalen-Check gegen die Historie (Anteil der Quartale am Anschlag)

| Indikator | Median-Score | Score = 0 | Score = 100 |
|---|---:|---:|---:|
| BIP | 73 | 7 % | 19 % |
| Industrie | 50 | 8 % | 13 % |
| Exporte | 50 | 7 % | 11 % |
| Handelsbilanz | 78 | 0 % | 2 % |
| Arbeitslosenquote | 56 | 20 % | 0 % |
| Erwerbstätigkeit | 72 | 0 % | 1 % |
| Insolvenzen | 58 | 1 % | 0 % |
| Inflation | 83 | 7 % | 1 % |
| Einzelhandel | 61 | 2 % | 11 % |
| Bau | 50 | 1 % | 6 % |
| Produktivität | 68 | 10 % | 20 % |
| Staatsschulden | 68 | 2 % | 5 % |
| Staatsdefizit | 73 | 4 % | 28 % |
| Investitionen | 64 | 6 % | 17 % |
| Sozialabgaben | 68 | 0 % | 0 % |

Auffälligkeiten:

1. **Erwerbstätigkeit: Skala nach Prüfung von /1 auf /2 geändert (Entscheidung 1.12.2026).**
   Mit der ursprünglich vorgeschlagenen Skala /1 lag der Score in 49 % aller Quartale bei 100,
   weil +1 % Beschäftigungswachstum 2006–2019 normal war; gute und sehr gute Jahre waren nicht
   zu unterscheiden. Mit /2 (+2 % = 100, ≈ Höchstwert der Historie) sind es noch 1 %, der
   Median-Score sinkt von 95 auf 72. Aktueller WIX: 51,3 statt 50,8 (Erwerbstätigkeit -0,5 % →
   37,5 statt 25 Punkte). Diese Änderung folgt aus dem Skalen-Check und nicht aus einem Zielwert.

Weitere Auffälligkeiten (berichtet, **nicht** nachjustiert):

2. **Handelsbilanz-Neutralwert 4 % liegt unter dem historischen Median (6,3 %).** Die Skala ist
   für die Vergangenheit also eher großzügig (Median-Score 78). Ich habe sie bewusst nicht
   angehoben: Sehr hohe Überschüsse sind kein eindeutiges Gesundheitszeichen (die EU wertet
   Leistungsbilanzüberschüsse über 6 % als Ungleichgewicht). Gewicht nur 3 %.
3. **Arbeitslosenquote 20 % am Boden:** 2006–2009 lag die BA-Quote bei 8–12 %. Das ist korrekt
   abgebildet.
4. **Defizit 28 % bei 100:** die Überschussjahre 2012–2019, ebenfalls korrekt.
5. **Auftragseingänge** stehen weiter auf festen -3 % (Score 20), weil Eurostat die Reihe nicht
   veröffentlicht. Das kostet den WIX in jedem Quartal pauschal 1,2 Punkte gegenüber neutral.

## 4. Was sich technisch geändert hat

* `fetch_wix.py` lädt bei jedem Lauf die vollen Zeitreihen ab 2004 und berechnet **alle Quartale
  Q1'06 bis zum aktuellen BIP-Quartal neu** (`build_history`). Es gibt keine HIST_Q/HIST_V mehr.
  Die Prüfung auf Lücken und Doppelungen läuft bei jedem Lauf mit. Aktuell: 83 Quartale, lückenlos,
  Q2'26 = 54,5.
* `history.json` wird bei jedem Lauf neu geschrieben.
* Monatsindikatoren: Mittel der letzten 3 verfügbaren Monate (bei historischen Quartalen also der
  Quartalsdurchschnitt). Hängt eine Reihe hinterher, rutscht das Fenster auf die letzten 3
  vorhandenen Monate (höchstens 12 Monate alt).
* Quartalsreihen mit Lag (Schulden, Defizit) werden höchstens 4 Quartale fortgeschrieben, mit
  Hinweis in der Konsole und in `wix-data.json` → `notes`.
* Insolvenzen: Die Eurostat-Reihe (YoY) beginnt erst 01/2016. Frühere Quartale werden wie in v2
  mit dem ältesten Wert aufgefüllt.
* Fehlt eine Eurostat-Reihe komplett (API-Fehler), bricht das Skript ab, **ohne** Dateien zu
  ändern. Die Seite behält dann den letzten gültigen Stand, und der Workflow-Lauf wird rot.
* Die Kartenverläufe (letzte 16 Quartale) und die Scores kommen jetzt aus Python (`WIX_SERIES`),
  die Gewichte aus `WIX_WEIGHTS`. Die von Hand gepflegten Kurvenwerte und die JavaScript-Kopie der
  Formeln sind entfallen.
* **Sozialabgabenquote:** Tabelle `SOZIAL_SAETZE` in `fetch_wix.py`. Sie muss jedes Jahr ergänzt
  werden, sobald die neuen Beitragssätze feststehen (Zusatzbeitrag: Bekanntmachung des BMG im
  Herbst). Fehlt ein Jahr, wird der letzte Wert fortgeschrieben und gewarnt.
