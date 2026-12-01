"""
validate_v3.py — Vergleich WIX-Methodik v2 vs. v3 auf identischen Eurostat-Daten
=================================================================================
Ändert KEINE Dateien der Webseite. Gibt Markdown-Tabellen auf der Konsole aus:
  1. Vergleich v2 / v3 für ausgewählte Quartale
  2. Sensitivität: Beitrag jedes Indikators zum aktuellen WIX (Score × Gewicht)
  3. Skalen-Check: wie oft liegt jeder Score über die Historie an 0 bzw. 100

v2 wird hier auf denselben Rohdaten nachgerechnet (Quartalsdurchschnitte,
im aktuellen Quartal der jeweils letzte Einzelmonat — wie v2 es tat).
AUSFÜHREN: python validate_v3.py
"""
import json, os, statistics
import fetch_wix as F

# ── v2-Methodik (aus fetch_wix.py v2.0 übernommen) ───────────────────────────
cl = F.cl
V2_SCORING = {
    "bip":       lambda v: cl(50 + v / 3  * 50),
    "industrie": lambda v: cl(50 + v / 5  * 50),
    "auftraege": lambda v: cl(50 + v / 5  * 50),
    "exporte":   lambda v: cl(50 + v / 4  * 50),
    "handelsb":  lambda v: cl(50 + v / 10 * 50),
    "alq":       lambda v: cl(100 - (v - 5) * 17),
    "insolvenz": lambda v: cl(50 - v / 30 * 50),
    "inflation": lambda v: cl(100 - abs(v - 2) * 25),
    "einzelhdl": lambda v: cl(50 + v / 4  * 50),
    "bau":       lambda v: cl(50 + v / 5  * 50),
    "produktiv": lambda v: cl(50 + v / 2  * 50),
    "schulden":  lambda v: cl(100 - (v - 60) * 5),
}
V2_WEIGHTS = {"bip": .09, "industrie": .09, "auftraege": .07, "exporte": .08, "handelsb": .05,
              "alq": .14, "insolvenz": .08, "inflation": .11, "einzelhdl": .09, "bau": .05,
              "produktiv": .05, "schulden": .10}

def months_of(q):
    y, n = F.q_parts(q); return [f"{y}-{m:02d}" for m in range(n*3-2, n*3+1)]

def qavg(monthly, q):
    v = [monthly[m] for m in months_of(q) if m in monthly]
    return sum(v) / len(v) if v else None

def bal_yoy(sal):
    return {m: (sal[m] / abs(sal[F.m_shift(m, -12)]) - 1) * 100
            for m in sal if F.m_shift(m, -12) in sal and sal[F.m_shift(m, -12)] != 0}

def v2_raw(S, q, current: bool):
    r = {}
    hb = bal_yoy(S["saldo_meur"])
    monthly = {"industrie": S["industrie"], "exporte": S["exporte_nom"], "handelsb": hb,
               "alq": {k: v + F.BA_ILO_OFFSET for k, v in S["alq_ilo"].items()},
               "insolvenz": S["insolvenz"], "inflation": S["inflation"],
               "einzelhdl": S["einzelhdl"], "bau": S["bau"]}
    for k, s in monthly.items():
        if current and k != "inflation":        # v2: letzter Einzelmonat
            r[k] = s[max(s)] if s else None
        else:                                   # v2-Historie / Inflation: Quartalsschnitt
            v = qavg(s, q)
            if v is None:                       # Lag: letzter verfügbarer Quartalsschnitt
                qs = sorted({F.q_of_month(m) for m in s if F.q_of_month(m) <= q})
                v = qavg(s, qs[-1]) if qs else None
            r[k] = v
    r["auftraege"] = F.AUFTRAEGE_FIX
    for k in ("bip", "produktiv", "schulden"):
        lq = F.latest_q(S[k], q); r[k] = S[k][lq] if lq else None
    return r

def v2_wix(raw):
    return round(sum(V2_SCORING[k](raw[k]) * V2_WEIGHTS[k] for k in V2_WEIGHTS), 1)

# ── Hauptprogramm ────────────────────────────────────────────────────────────
def main():
    S = F.fetch_sources()
    S["exporte_nom"] = F.eurostat_series("ext_st_27_2020msbec",
        {"geo":"DE","stk_flow":"EXP","indic_et":"TRD_VAL_RT12","partner":"WORLD","bclas_bec":"TOTAL"}, F.FETCH_SINCE_M)
    hist, notes, newest = F.build_history(S)
    by_q = {h["quarter"]: h for h in hist}
    cur = hist[-1]

    # v2 für alle Quartale nachrechnen (frühe Insolvenzen: ältester Wert, wie v2)
    first_ins = qavg(S["insolvenz"], min(F.q_of_month(m) for m in S["insolvenz"]))
    v2 = {}
    for h in hist:
        r = v2_raw(S, h["quarter"], h is cur)
        if r["insolvenz"] is None: r["insolvenz"] = first_ins
        v2[h["quarter"]] = v2_wix(r)

    published = {}
    pub_file = os.path.join("_v2_backup", "history.json")
    if os.path.exists(pub_file):
        published = {h["quarter"]: h["wix"] for h in json.load(open(pub_file, encoding="utf-8"))}

    print("\n\n## 1. Vergleich v2 / v3\n")
    print("| Quartal | v2 veröffentlicht | v2 nachgerechnet (heutige Daten) | v3 | Zone v3 |")
    print("|---|---:|---:|---:|---|")
    for q in ["2009-Q2", "2017-Q3", "2020-Q2", "2022-Q4", "2025-Q4", cur["quarter"]]:
        h = by_q[q]
        pub = published.get(q)
        print(f"| {h['label']} | {pub if pub is not None else '—'} | {v2[q]} | **{h['wix']}** | {F.zone_of(h['wix'])} |")

    print("\n## 2. Sensitivität — Beitrag zum aktuellen WIX " + cur["label"] + f" (Monatsdaten bis {newest})\n")
    print("| Indikator | Rohwert | Score | Gewicht | Beitrag (Punkte) | Abstand zu 50 × Gewicht |")
    print("|---|---:|---:|---:|---:|---:|")
    rows = sorted(F.WEIGHTS, key=lambda k: -(cur["scores"][k] - 50) * F.WEIGHTS[k])
    for k in rows:
        s, w = cur["scores"][k], F.WEIGHTS[k]
        extra = f" (Δ Vj. {cur['raw']['alq_delta']:+.2f})" if k == "alq" else ""
        print(f"| {k} | {cur['raw'][k]}{extra} | {s} | {w*100:.0f} % | {s*w:.2f} | {(s-50)*w:+.2f} |")
    print(f"| **Summe** | | | 100 % | **{cur['wix']}** | {cur['wix']-50:+.1f} |")

    print("\n## 3. Skalen-Check über die Historie (" + f"{hist[0]['label']}–{cur['label']}, n={len(hist)})\n")
    print("| Indikator | Median-Score | Anteil Score = 0 | Anteil Score = 100 | Min Roh | Max Roh |")
    print("|---|---:|---:|---:|---:|---:|")
    for k in F.WEIGHTS:
        sc = [h["scores"][k] for h in hist]; rw = [h["raw"][k] for h in hist]
        z = sum(1 for x in sc if x <= 0) / len(sc) * 100
        o = sum(1 for x in sc if x >= 100) / len(sc) * 100
        print(f"| {k} | {statistics.median(sc):.0f} | {z:.0f} % | {o:.0f} % | {min(rw)} | {max(rw)} |")

    print("\n## 4. Gesamtreihe v3 (und v2 nachgerechnet)\n")
    print("| Quartal | v2 | v3 | Δ |")
    print("|---|---:|---:|---:|")
    for h in hist:
        print(f"| {h['label']} | {v2[h['quarter']]} | {h['wix']} | {h['wix']-v2[h['quarter']]:+.1f} |")
    if notes:
        print("\nHinweise: " + "; ".join(notes))

if __name__ == "__main__":
    main()
