"""
fetch_wix.py — WIX Deutschland v3.0 (16 Indikatoren: 12 Konjunktur + 4 Struktur)
================================================================================
Neu in v3 (siehe CLAUDE_WIX_V3.md):
  * Bei JEDEM Lauf wird die komplette Quartalshistorie (Q1'06 .. aktuelles
    Quartal) aus den vollen Eurostat-Zeitreihen neu berechnet — keine fest
    eingetragene HIST_Q/HIST_V-Liste mehr. history.json wird jedes Mal neu
    geschrieben (lückenlos, ohne Doppelungen).
  * Monatliche Indikatoren: Durchschnitt der letzten 3 Monate statt Einzelmonat.
  * Exporte real (Eurostat-Volumenindex IVOL_NSA_RT12 statt Nominalwert).
  * Handelsbilanz als Niveau: Saldo der letzten 12 Monate in % des BIP der
    letzten 4 Quartale (statt YoY-Veränderung des Überschusses).
  * Strengere Skalen (Industrie, Exporte, Bau, Arbeitslosenquote inkl.
    Trendstrafe), siehe SCORING.
  * Neue Strukturkennzahlen: Erwerbstätigkeit, Staatsdefizit,
    Bruttoanlageinvestitionen, Sozialabgabenquote.

AUSFÜHREN: python fetch_wix.py
Schreibt:  wix-data.json, history.json, index.html (Datenblock)
"""

import requests, json, re, sys
from datetime import datetime, timezone
from typing import Optional

EUROSTAT     = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data"
HTML_FILE    = "index.html"
DATA_FILE    = "wix-data.json"
HISTORY_FILE = "history.json"
VERSION      = "3.0"

START_Q      = "2006-Q1"   # erstes Quartal der WIX-Historie
FETCH_SINCE_Q = "2004-Q1"  # Vorlauf für YoY-Vergleiche und gleitende 4-Quartals-Summen
FETCH_SINCE_M = "2004-01"
CARD_POINTS  = 16          # Datenpunkte je Indikator-Karte auf der Webseite

# ── Eurostat API ──────────────────────────────────────────────────────────────

def eurostat_series(dataset: str, params: dict, since: str) -> dict:
    """Komplette Zeitreihe ab `since` als {periode: wert}. Alle Dimensionen
    außer time müssen per params auf genau einen Wert festgelegt sein."""
    p = {**params, "format": "JSON", "lang": "EN", "sinceTimePeriod": since}
    try:
        r = requests.get(f"{EUROSTAT}/{dataset}", params=p, timeout=90)
        r.raise_for_status()
        d = r.json()
    except Exception as e:
        print(f"  ⚠ {dataset}: {e}")
        return {}
    try:
        dims    = d["id"]
        t_idx   = dims.index("time")
        for k, sz in zip(dims, d["size"]):
            if k != "time" and sz != 1:
                print(f"  ⚠ {dataset}: Dimension '{k}' nicht eindeutig ({sz} Werte)")
                return {}
        t_cats  = d["dimension"]["time"]["category"]
        periods = [k for k, _ in sorted(t_cats["index"].items(), key=lambda x: x[1])]
        vals    = d.get("value", {})
        return {per: round(float(vals[str(i)]), 3)
                for i, per in enumerate(periods) if str(i) in vals}
    except Exception as e:
        print(f"  ⚠ Parse {dataset}: {e}")
        return {}

# Alle Abrufe. (dataset, params, Frequenz). Bereits in v2 funktionierende
# Abrufe sind unverändert, nur der Zeitraum ist jetzt die volle Historie.
SOURCES = {
    # Konjunktur
    "bip":        ("namq_10_gdp",   {"geo":"DE","unit":"CLV_PCH_SM","s_adj":"SCA","na_item":"B1GQ"}, "Q"),
    "industrie":  ("sts_inpr_m",    {"geo":"DE","s_adj":"CA","nace_r2":"B-D","indic_bt":"PRD","unit":"PCH_SM"}, "M"),
    # Exporte REAL: Volumenindex (2021=100), Veränderung M/M-12, unbereinigt.
    # Live geprüft: ext_st_27_2020msbec führt indic_et=IVOL_NSA_RT12, daher
    # ist keine Hilfsrechnung "nominal minus Exportpreise" nötig.
    "exporte":    ("ext_st_27_2020msbec", {"geo":"DE","stk_flow":"EXP","indic_et":"IVOL_NSA_RT12","partner":"WORLD","bclas_bec":"TOTAL"}, "M"),
    "saldo_meur": ("ext_st_27_2020msbec", {"geo":"DE","stk_flow":"BAL_RT","indic_et":"TRD_VAL","partner":"WORLD","bclas_bec":"TOTAL"}, "M"),
    "alq_ilo":    ("une_rt_m",      {"geo":"DE","s_adj":"SA","age":"TOTAL","sex":"T","unit":"PC_ACT"}, "M"),
    "insolvenz":  ("sts_rb_m",      {"geo":"DE","indic_bt":"BKRT","nace_r2":"B-S_X_O_S94","s_adj":"NSA","unit":"PCH_SM"}, "M"),
    # war: prc_hicp_manr (ECOICOP 1) — von Eurostat eingefroren, letzter Wert
    # 12/2025. Nachfolger seit 2026: prc_hicp_minr (ECOICOP ver. 2), live geprüft.
    "inflation":  ("prc_hicp_minr", {"geo":"DE","unit":"RCH_A","coicop18":"TOTAL"}, "M"),
    "einzelhdl":  ("sts_trtu_m",    {"geo":"DE","s_adj":"CA","nace_r2":"G47","indic_bt":"VOL_SLS","unit":"PCH_SM"}, "M"),
    "bau":        ("sts_copr_m",    {"geo":"DE","s_adj":"CA","indic_bt":"PRD","nace_r2":"F","unit":"PCH_SM"}, "M"),
    "produktiv":  ("namq_10_lp_ulc",{"geo":"DE","s_adj":"SCA","na_item":"RLPR_PER","unit":"PCH_SM"}, "Q"),
    "erwerb":     ("namq_10_pe",    {"geo":"DE","s_adj":"SCA","na_item":"EMP_DC","unit":"PCH_SM_PER"}, "Q"),
    # Struktur
    "schulden":   ("gov_10q_ggdebt",{"geo":"DE","unit":"PC_GDP","sector":"S13","na_item":"GD"}, "Q"),
    "defizit_meur":("gov_10q_ggnfa",{"geo":"DE","unit":"MIO_EUR","s_adj":"NSA","sector":"S13","na_item":"B9"}, "Q"),
    "invest":     ("namq_10_gdp",   {"geo":"DE","unit":"CLV_PCH_SM","s_adj":"SCA","na_item":"P51G"}, "Q"),
    # Hilfsreihe: nominales BIP (Nenner für Handelsbilanz- und Defizitquote)
    "bip_meur":   ("namq_10_gdp",   {"geo":"DE","unit":"CP_MEUR","s_adj":"NSA","na_item":"B1GQ"}, "Q"),
}

# ── Auftragseingänge ─────────────────────────────────────────────────────────
# Eurostat disseminiert "New Orders in Industry" nicht (sts_inot_m/sts_inon_m
# existieren nicht). Bleibt wie in v2 auf einem festen Wert.
AUFTRAEGE_FIX = -3.0

# ── Sozialabgabenquote (manuell gepflegt) ────────────────────────────────────
# Summe der Beitragssätze (Arbeitgeber + Arbeitnehmer) zur gesetzlichen
# Sozialversicherung, Jahresdurchschnitt in %:
#   Rente (GRV) + Kranken (GKV, allgemeiner Satz inkl. durchschnittlichem
#   Zusatzbeitrag bzw. bis 2008 durchschnittlichem Kassensatz inkl. 0,9 %
#   Sonderbeitrag) + Pflege (SPV, Grundsatz ohne Kinderlosenzuschlag) +
#   Arbeitslosen (ALV).
# Unterjährige Änderungen sind zeitanteilig gemittelt (KV 2009: 15,5 % Jan–Jun,
# 14,9 % Jul–Dez; PV 2008: 1,7 % / 1,95 %; PV 2023: 3,05 % / 3,4 %).
# Quellen: Deutsche Rentenversicherung (Beitragssätze seit 1957),
# GKV-Spitzenverband / BMG (allg. Beitragssatz, durchschnittlicher
# Zusatzbeitragssatz lt. Bekanntmachung des BMG), Bundesagentur für Arbeit
# (ALV-Beitragssätze), BMG (Pflegeversicherung, Zahlen und Fakten).
# KEINE API — muss jedes Jahr (i.d.R. im Nov./Dez. nach Bekanntgabe der neuen
# Sätze) von Hand ergänzt werden. Fehlt ein Jahr, wird der letzte Eintrag
# fortgeschrieben und auf der Konsole gewarnt.
#            Jahr:  (Rente, Kranken, Pflege, ALV)
SOZIAL_SAETZE = {
    2006: (19.5, 14.2, 1.7,   6.5),
    2007: (19.9, 14.8, 1.7,   4.2),
    2008: (19.9, 14.9, 1.825, 3.3),
    2009: (19.9, 15.2, 1.95,  2.8),
    2010: (19.9, 14.9, 1.95,  2.8),
    2011: (19.9, 15.5, 1.95,  3.0),
    2012: (19.6, 15.5, 1.95,  3.0),
    2013: (18.9, 15.5, 2.05,  3.0),
    2014: (18.9, 15.5, 2.05,  3.0),
    2015: (18.7, 15.5, 2.35,  3.0),
    2016: (18.7, 15.7, 2.35,  3.0),
    2017: (18.7, 15.7, 2.55,  3.0),
    2018: (18.6, 15.6, 2.55,  3.0),
    2019: (18.6, 15.5, 3.05,  2.5),
    2020: (18.6, 15.7, 3.05,  2.4),
    2021: (18.6, 15.9, 3.05,  2.4),
    2022: (18.6, 15.9, 3.05,  2.4),
    2023: (18.6, 16.2, 3.225, 2.6),
    2024: (18.6, 16.3, 3.4,   2.6),
    2025: (18.6, 17.1, 3.6,   2.6),
    2026: (18.6, 17.5, 3.6,   2.6),
}

def sozialquote(year: int) -> float:
    if year not in SOZIAL_SAETZE:
        last = max(SOZIAL_SAETZE)
        print(f"  ⚠ Sozialabgabenquote: kein Eintrag für {year} — {last} fortgeschrieben. "
              f"Bitte SOZIAL_SAETZE in fetch_wix.py ergänzen!")
        year = last
    return round(sum(SOZIAL_SAETZE[year]), 3)

# ── Arbeitslosenquote: BA-Näherung ───────────────────────────────────────────
# Eurostat liefert nur die ILO-Erwerbslosenquote; eine offene, automatisierbare
# BA-Quote gibt es nicht ohne Registrierung. ILO-Quote + dokumentierter
# Aufschlag (BA lag historisch ca. 2,3–2,7 Punkte über ILO).
BA_ILO_OFFSET = 2.5

# ── Scoring v3 (alle 0–100) ──────────────────────────────────────────────────
# Begründung der Schwellen siehe WIX_V3_VALIDIERUNG.md.

def cl(v, lo=0, hi=100): return max(lo, min(hi, v))

def score_alq(rate: float, delta: float) -> float:
    """4,5 % = 100, 9,5 % = 0 (20 Punkte je Prozentpunkt), zusätzlich
    10 Punkte Abzug je Prozentpunkt Anstieg gegenüber Vorjahr."""
    return cl(100 - (rate - 4.5) * 20 - 10 * max(0.0, delta))

SCORING = {
    "bip":       lambda r: cl(50 + r["bip"] / 3 * 50),
    "industrie": lambda r: cl(50 + r["industrie"] / 6 * 50),
    "auftraege": lambda r: cl(50 + r["auftraege"] / 5 * 50),
    "exporte":   lambda r: cl(50 + r["exporte"] / 8 * 50),
    "handelsb":  lambda r: cl(50 + (r["handelsb"] - 4) * 12.5),
    "alq":       lambda r: score_alq(r["alq"], r["alq_delta"]),
    # /2 statt der ursprünglich vorgeschlagenen /1: mit /1 lag der Score in 49 %
    # aller Quartale am Anschlag 100 (siehe WIX_V3_VALIDIERUNG.md).
    "erwerb":    lambda r: cl(50 + r["erwerb"] / 2 * 50),
    "insolvenz": lambda r: cl(50 - r["insolvenz"] / 30 * 50),
    "inflation": lambda r: cl(100 - abs(r["inflation"] - 2) * 25),
    "einzelhdl": lambda r: cl(50 + r["einzelhdl"] / 4 * 50),
    "bau":       lambda r: cl(50 + r["bau"] / 10 * 50),
    "produktiv": lambda r: cl(50 + r["produktiv"] / 2 * 50),
    "schulden":  lambda r: cl(100 - (r["schulden"] - 60) * 5),
    "defizit":   lambda r: cl(50 + (r["defizit"] + 2) * 20),     # +0,5 % = 100, -2 % = 50, -4,5 % = 0
    "invest":    lambda r: cl(50 + r["invest"] / 5 * 50),
    "sozial":    lambda r: cl(100 - (r["sozial"] - 38) * 50 / 3),  # 38 % = 100, 41 % = 50, 44 % = 0
}

WEIGHTS = {
    # Konjunktur 74 %
    "bip":       0.08,
    "industrie": 0.07,
    "auftraege": 0.04,
    "exporte":   0.06,
    "handelsb":  0.03,
    "alq":       0.12,
    "erwerb":    0.04,
    "insolvenz": 0.07,
    "inflation": 0.08,
    "einzelhdl": 0.06,
    "bau":       0.04,
    "produktiv": 0.05,
    # Struktur 26 %
    "schulden":  0.07,
    "defizit":   0.06,
    "invest":    0.06,
    "sozial":    0.07,
}
assert abs(sum(WEIGHTS.values()) - 1.0) < 1e-9, "Gewichte müssen 100 % ergeben"

def score_all(raw: dict) -> dict:
    return {k: round(SCORING[k](raw), 1) for k in WEIGHTS}

def calc_wix(scores: dict) -> float:
    return round(sum(scores[k] * WEIGHTS[k] for k in WEIGHTS), 1)

def zone_of(w: float) -> str:
    return ("Gesund" if w >= 70 else "Stabil" if w >= 55 else
            "Warnung" if w >= 42 else "Kritisch" if w >= 30 else "Systemkrise")

# ── Perioden-Hilfen ──────────────────────────────────────────────────────────

def q_parts(q: str): y, n = q.split("-Q"); return int(y), int(n)
def q_str(y: int, n: int) -> str: return f"{y}-Q{n}"

def q_shift(q: str, k: int) -> str:
    y, n = q_parts(q); i = y * 4 + (n - 1) + k
    return q_str(i // 4, i % 4 + 1)

def quarter_range(start: str, end: str) -> list:
    out, q = [], start
    while q_parts(q) <= q_parts(end):
        out.append(q); q = q_shift(q, 1)
    return out

def m_shift(m: str, k: int) -> str:
    y, mo = map(int, m.split("-")); i = y * 12 + (mo - 1) + k
    return f"{i // 12}-{i % 12 + 1:02d}"

def q_last_month(q: str) -> str:
    y, n = q_parts(q); return f"{y}-{n*3:02d}"

def q_of_month(m: str) -> str:
    y, mo = map(int, m.split("-")); return q_str(y, (mo - 1) // 3 + 1)

def format_period(p: str) -> str:
    try:
        if "-Q" in p:
            y, q = p.split("-Q"); return f"Q{q}'{y[2:]}"
        y, m = p.split("-"); return f"{m}/{y[2:]}"
    except Exception:
        return p

# ── Ableitungen je Quartal ───────────────────────────────────────────────────

def avg3(monthly: dict, end_m: str) -> Optional[float]:
    """Durchschnitt der letzten 3 verfügbaren Monate bis einschließlich end_m.
    Liegt die Reihe zurück (Publikations-Lag), rutscht das Fenster auf die
    letzten 3 vorhandenen Monate (max. 12 Monate alt). Vor Reihenbeginn: None."""
    ms = [m for m in sorted(monthly) if m <= end_m]
    if not ms or ms[-1] < m_shift(end_m, -12):
        return None
    last = ms[-3:]
    return sum(monthly[m] for m in last) / len(last)

def latest_q(quarterly: dict, q: str, max_lag: int = 4) -> Optional[str]:
    """Letztes verfügbares Quartal ≤ q (max. max_lag Quartale zurück)."""
    ks = [k for k in sorted(quarterly) if k <= q]
    if not ks or q_parts(ks[-1]) < q_parts(q_shift(q, -max_lag)):
        return None
    return ks[-1]

def sum4(quarterly: dict, q_end: str) -> Optional[float]:
    qs = [q_shift(q_end, -i) for i in range(4)]
    if all(x in quarterly for x in qs):
        return sum(quarterly[x] for x in qs)
    return None

def compute_raw(S: dict, q: str, end_m: str, notes: list) -> Optional[dict]:
    """Rohwerte aller 16 Indikatoren für Quartal q. end_m = letzter Monat des
    3-Monats-Fensters (= Quartalsende; beim aktuellen Quartal ggf. neuester
    verfügbarer Monat)."""
    r = {}
    # Monatliche Wachstumsraten: 3-Monats-Durchschnitt
    for k in ("industrie", "exporte", "insolvenz", "inflation", "einzelhdl", "bau"):
        r[k] = avg3(S[k], end_m)
    r["auftraege"] = AUFTRAEGE_FIX

    # Arbeitslosenquote (BA-Näherung) + Veränderung zum Vorjahreszeitraum
    a_now  = avg3(S["alq_ilo"], end_m)
    a_prev = avg3(S["alq_ilo"], m_shift(end_m, -12))
    r["alq"] = None if a_now is None else a_now + BA_ILO_OFFSET
    r["alq_delta"] = None if (a_now is None or a_prev is None) else a_now - a_prev

    # Quartalsreihen: letzter verfügbarer Wert ≤ q
    for k in ("bip", "produktiv", "erwerb", "schulden", "invest"):
        lq = latest_q(S[k], q)
        r[k] = S[k][lq] if lq else None
        if lq and lq != q:
            notes.append(f"{format_period(q)}: {k} aus {format_period(lq)} fortgeschrieben (Publikations-Lag)")

    # Staatsdefizit: gleitend 4 Quartale, Summe B9 / Summe BIP nominal
    lq = latest_q(S["defizit_meur"], q)
    r["defizit"] = None
    if lq:
        num, den = sum4(S["defizit_meur"], lq), sum4(S["bip_meur"], lq)
        if num is not None and den:
            r["defizit"] = num / den * 100
            if lq != q:
                notes.append(f"{format_period(q)}: defizit aus 4 Quartalen bis {format_period(lq)} (Publikations-Lag)")

    # Handelsbilanz: Saldo der letzten 12 Monate / BIP der letzten 4 Quartale
    r["handelsb"] = None
    sal = S["saldo_meur"]
    ms = [m for m in sorted(sal) if m <= end_m]
    if ms:
        m_end = ms[-1]
        last12 = [m_shift(m_end, -i) for i in range(12)]
        bq = latest_q(S["bip_meur"], q_of_month(m_end))
        if all(m in sal for m in last12) and bq:
            den = sum4(S["bip_meur"], bq)
            if den:
                r["handelsb"] = sum(sal[m] for m in last12) / den * 100

    r["sozial"] = sozialquote(q_parts(q)[0])
    return r

def fill_early(rows: list, keys: list) -> None:
    """Füllt Indikatoren, deren Eurostat-Reihe erst später beginnt (z.B.
    Insolvenzen ab 2015), rückwärts mit dem ältesten verfügbaren Wert — wie v2."""
    for k in keys:
        first = next((row["raw"][k] for row in rows if row["raw"].get(k) is not None), None)
        if first is None:
            continue
        n = 0
        for row in rows:
            if row["raw"].get(k) is not None:
                break
            row["raw"][k] = first; n += 1
        if n:
            print(f"  ↳ {k}: Reihe beginnt später — {n} frühe Quartale mit ältestem Wert ({round(first,2)}) aufgefüllt")

# ── Daten holen + Historie berechnen ─────────────────────────────────────────

def fetch_sources() -> dict:
    print("Hole komplette Zeitreihen von Eurostat...\n")
    S = {}
    for k, (ds, params, freq) in SOURCES.items():
        S[k] = eurostat_series(ds, params, FETCH_SINCE_Q if freq == "Q" else FETCH_SINCE_M)
        ks = sorted(S[k])
        print(f"  {k:13s} {ds:22s} {len(ks):4d} Werte  {ks[0] if ks else '—'} .. {ks[-1] if ks else '—'}")
    return S

RAW_KEYS = list(WEIGHTS) + ["alq_delta"]

def build_history(S: dict) -> tuple:
    """Gibt (history_rows, notes) zurück. Letzte Zeile = aktuelles Quartal
    (= neuestes BIP-Quartal), dessen monatliche Indikatoren die neuesten
    3 verfügbaren Monate verwenden."""
    cur_q = sorted(S["bip"])[-1]
    quarters = quarter_range(START_Q, cur_q)
    # neuester Monat über alle Monatsreihen (für das 3M-Fenster des aktuellen Quartals)
    newest_m = max(max(S[k]) for k in ("industrie", "exporte", "alq_ilo", "einzelhdl", "bau") if S[k])
    notes, rows = [], []
    for q in quarters:
        end_m = max(newest_m, q_last_month(q)) if q == cur_q else q_last_month(q)
        raw = compute_raw(S, q, end_m, notes if q == cur_q else [])
        rows.append({"quarter": q, "label": format_period(q), "raw": raw})

    fill_early(rows, RAW_KEYS)

    hist = []
    for row in rows:
        raw = row["raw"]
        missing = [k for k in RAW_KEYS if raw.get(k) is None]
        if missing:
            print(f"  ⚠ {row['label']}: fehlende Werte {missing} — Quartal übersprungen")
            continue
        raw = {k: round(v, 2) for k, v in raw.items()}
        scores = score_all(raw)
        hist.append({"quarter": row["quarter"], "label": row["label"],
                     "wix": calc_wix(scores), "raw": raw, "scores": scores})
    return hist, notes, newest_m

def check_history(hist: list) -> None:
    labels = [h["quarter"] for h in hist]
    assert len(labels) == len(set(labels)), "Doppelte Quartale in der Historie!"
    expected = quarter_range(labels[0], labels[-1])
    gaps = sorted(set(expected) - set(labels))
    if gaps:
        print(f"  ⚠ Lücken in der Historie: {gaps}")
    else:
        print(f"  ✓ Historie lückenlos: {format_period(labels[0])} .. {format_period(labels[-1])} "
              f"({len(labels)} Quartale, keine Doppelungen)")

# ── Ausgabe ──────────────────────────────────────────────────────────────────

def build_json(hist: list, newest_m: str, notes: list) -> dict:
    cur = hist[-1]
    now = datetime.now(timezone.utc)
    tail = hist[-CARD_POINTS:]
    series = {k: {"raw":   [h["raw"][k] for h in tail],
                  "score": [h["scores"][k] for h in tail]} for k in WEIGHTS}
    return {
        "version":        VERSION,
        "generated":      now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "updated":        now.strftime("%Y-%m-%d"),
        "current_period": cur["label"],
        "newest_month":   newest_m,
        "current_wix":    cur["wix"],
        "zone":           zone_of(cur["wix"]),
        "weights":        WEIGHTS,
        "raw":            cur["raw"],
        "scores":         cur["scores"],
        "contributions":  {k: round(cur["scores"][k] * WEIGHTS[k], 2) for k in WEIGHTS},
        "notes":          notes,
        "series_quarters": [h["label"] for h in tail],
        "series":         series,
        "history":        {"quarters": [h["label"] for h in hist],
                           "values":   [h["wix"] for h in hist]},
    }

def update_html(wix: dict):
    try:
        with open(HTML_FILE, "r", encoding="utf-8") as f:
            html = f.read()
    except FileNotFoundError:
        print(f"  ⚠ {HTML_FILE} nicht gefunden.")
        return
    h = wix["history"]
    block = f"""// === WIX DATA v3 — AUTO-AKTUALISIERT VON fetch_wix.py ===
// Stand: {wix['generated']} UTC
const WIX_VERSION = "{wix['version']}";
const WIX_CURRENT = {wix['current_wix']};
const WIX_PERIOD  = "{wix['current_period']}";
const WIX_ZONE    = "{wix['zone']}";
const WIX_UPDATED = "{wix['updated']}";
const WIX_Q = {json.dumps(h['quarters'])};
const WIX_V = {json.dumps(h['values'])};
const WIX_WEIGHTS = {json.dumps(wix['weights'])};
const WIX_RAW = {json.dumps(wix['raw'], indent=2)};
const WIX_SCORES = {json.dumps(wix['scores'], indent=2)};
const WIX_SERIES_Q = {json.dumps(wix['series_quarters'])};
const WIX_SERIES = {json.dumps(wix['series'])};
// === END WIX DATA ==="""
    new_html, n = re.subn(r"// === WIX DATA.*?// === END WIX DATA ===",
                          lambda _m: block, html, flags=re.DOTALL)
    if n == 0:
        print("  ⚠ Daten-Marker nicht gefunden!")
        return
    with open(HTML_FILE, "w", encoding="utf-8") as f:
        f.write(new_html)
    print(f"  ✓ {HTML_FILE} aktualisiert")

REQUIRED = [k for k in SOURCES]

def main():
    print(f"\n{'='*64}\nWIX Deutschland v{VERSION} — {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC}\n{'='*64}\n")
    S = fetch_sources()
    failed = [k for k in REQUIRED if not S.get(k)]
    if failed:
        # Lieber die letzte gültige Seite stehen lassen als eine falsche Historie schreiben.
        print(f"\n✗ Abbruch: Eurostat-Reihen fehlen: {failed}. Keine Dateien geändert.")
        sys.exit(1)

    print()
    hist, notes, newest_m = build_history(S)
    check_history(hist)
    for n_ in notes:
        print(f"  ↳ {n_}")

    wix = build_json(hist, newest_m, notes)
    cur = hist[-1]
    print(f"\n{'='*64}\nWIX {wix['current_period']} (Monatsdaten bis {newest_m}): "
          f"{wix['current_wix']}  →  {wix['zone']}\n{'='*64}")
    for k in WEIGHTS:
        s = cur["scores"][k]
        bar = '█' * int(s / 10) + '░' * (10 - int(s / 10))
        print(f"  {k:10s} {bar} {s:5.1f}/100 × {WEIGHTS[k]*100:4.0f}% = {s*WEIGHTS[k]:5.2f}   (Roh: {cur['raw'][k]})")
    print(f"  (ALQ-Veränderung ggü. Vorjahr: {cur['raw']['alq_delta']:+.2f} Pp.)")

    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(wix, f, indent=2, ensure_ascii=False)
    print(f"\n✓ {DATA_FILE} gespeichert")
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(hist, f, indent=2, ensure_ascii=False)
    print(f"✓ {HISTORY_FILE} gespeichert ({len(hist)} Quartale)")
    update_html(wix)
    print("\nFertig.\n")

if __name__ == "__main__":
    main()
