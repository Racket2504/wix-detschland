# WIX Deutschland — Aufgabe für Claude Code

## Kontext

Der **WIX (Wirtschafts-Index Deutschland)** ist ein zusammengesetzter Index aus
12 harten Wirtschaftskennzahlen. Er läuft als Webseite auf GitHub Pages und wird
monatlich per GitHub Actions automatisch aktualisiert.

Ein Python-Skript (`fetch_wix.py`) holt die Daten von der **Eurostat-API** und
berechnet den WIX. **Das Problem:** Aktuell scheitern ALLE 12 API-Abrufe mit
Fehlern (400 Bad Request oder 404 Not Found). Der WIX zeigt deshalb nur die
fest eingebauten Fallback-Werte statt echter Live-Daten.

## Deine Aufgabe

**Repariere die Eurostat-API-Anbindung in `fetch_wix.py`**, sodass alle 12
Indikatoren echte aktuelle Daten liefern.

### Schritt 1 — Diagnose
Führe zuerst das Testskript aus:
```
python test_eurostat.py
```
Es testet jeden der 12 Indikatoren einzeln und zeigt, welche funktionieren und
welche welchen Fehler werfen. Das ist dein Ausgangspunkt.

### Schritt 2 — Korrigieren
Für jeden fehlerhaften Indikator:
- Prüfe die korrekte Eurostat-Dataset-ID und die gültigen Parameter
- Nützliche Hilfsmittel:
  - Eurostat Data Browser: https://ec.europa.eu/eurostat/databrowser
  - Die API-Query-Struktur: https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{DATASET}?...
  - Tipp: Rufe eine Dataset-URL ohne Filter auf, um alle gültigen
    Dimensionswerte zu sehen, z.B.:
    `https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/sts_inpr_m?geo=DE&format=JSON&lang=EN&lastTimePeriods=1`
- Teste jede Korrektur SOFORT mit einem echten API-Call (das kannst du auf
  diesem Rechner, im Gegensatz zur Cloud-Sandbox)

### Schritt 3 — Bekannte Problemfälle
Diese Datasets warfen 404 (existieren so nicht) — finde die richtigen IDs:
- **Auftragseingänge Industrie** — war `sts_inot_m`. Suche das korrekte Dataset
  für "New orders in industry" (evtl. `sts_inon_m` oder `sti_...`)
- **Exporte/Handelsbilanz** — war `ext_st_27msbec`. Suche Außenhandels-Dataset
  (evtl. `ext_lt_maineu` oder `DS-018995`)
- **Insolvenzen** — war `bsbs_ins_q`. Suche "business registrations bankruptcies"
  (evtl. `sts_rb_q` oder `bd_9bd_sz_cl_r2`)

Diese warfen 400 (Parameter falsch) — korrigiere die Parameter:
- BIP: `unit=CLV_PCH_SM` mit `s_adj=SCA` ist evtl. inkompatibel. Für YoY-Wachstum
  teste `unit=CLV_PCH_SM` OHNE s_adj, oder mit `s_adj=SCA` und einem anderen unit
- Industrie/Einzelhandel/Bau: Parameter `indic` vs `indic_bt` prüfen; NACE-Code
  und unit gegen echte Dimensionswerte abgleichen

### Schritt 4 — Validieren
Wenn alle 12 grün sind:
```
python fetch_wix.py
```
Das sollte den WIX berechnen und `index.html` + `wix-data.json` aktualisieren.
Prüfe, dass die Werte plausibel sind (WIX zwischen 0 und 100).

### Schritt 5 — Hochladen
Committe die korrigierte `fetch_wix.py` (und die aktualisierte index.html/json)
in dein GitHub-Repository. Der monatliche Bot nutzt dann automatisch die
funktionierende Version.

## STAND DEZEMBER 2026: Methodik 3.0 (16 Indikatoren)

Die Tabelle und Formeln weiter unten sind **historisch (v2, 12 Indikatoren)**.
Seit CLAUDE_WIX_V3.md gilt Methodik 3.0: 12 Konjunktur- + 4 Strukturkennzahlen,
Formeln/Gewichte in `fetch_wix.py` (SCORING, WEIGHTS), Begründung und
Validierung in `WIX_V3_VALIDIERUNG.md`. Die Historie wird bei jedem Lauf von
`fetch_wix.py` komplett neu berechnet. Die Sozialabgabenquote (`SOZIAL_SAETZE`)
muss jährlich von Hand ergänzt werden.

## (Historisch, v2) Wichtige Regeln für die WIX-Berechnung

Die Scoring-Formeln und Gewichte dürfen NICHT verändert werden — nur die
Daten-Beschaffung wird repariert. Die 12 Indikatoren mit Gewichten:

| Indikator | Gewicht | Einheit | Turnus |
|-----------|---------|---------|--------|
| BIP-Wachstum | 9% | YoY % | Quartal |
| Industrieproduktion | 9% | YoY % | Monat |
| Auftragseingänge | 7% | YoY % | Monat |
| Exporte | 8% | YoY % | Monat |
| Handelsbilanz | 5% | YoY % | Monat |
| Arbeitslosenquote | 14% | % | Monat |
| Insolvenzen | 8% | YoY % (invertiert) | Monat/Quartal |
| Inflationsrate | 11% | YoY % | Monat |
| Einzelhandel | 9% | YoY % | Monat |
| Bauproduktion | 5% | YoY % | Monat |
| Arbeitsproduktivität | 5% | YoY % | Quartal |
| Staatsschuldenquote | 10% | % BIP | Quartal |

Scoring-Formeln (in fetch_wix.py, Funktion SCORING):
- BIP/Industrie/Aufträge/Bau: `clamp(50 + YoY/5*50)` bzw. `/3` `/4`
- ALQ: `clamp(100 - (r-3)*17)`
- Insolvenzen: `clamp(50 - YoY/30*50)` — invertiert!
- Inflation: `clamp(100 - |r-2|*25)`
- Schulden: `clamp(100 - (r-60)*5)`

WIX = Summe aller (Score × Gewicht).
