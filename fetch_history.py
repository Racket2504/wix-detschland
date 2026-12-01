"""
fetch_history.py — nur noch Komfort-Wrapper (seit WIX v3.0)
===========================================================
Seit v3 berechnet fetch_wix.py bei JEDEM Lauf die komplette Quartalshistorie
neu und schreibt history.json selbst. Die Logik, die früher hier stand
(volle Eurostat-Zeitreihen, Quartalsraster, Auffüllen früher Quartale), ist
nach fetch_wix.py umgezogen: build_history().

Dieses Skript schreibt NUR history.json (z.B. zum Prüfen), ohne index.html
oder wix-data.json anzufassen.

AUSFÜHREN: python fetch_history.py
"""
import json
import fetch_wix as F

def main():
    S = F.fetch_sources()
    hist, notes, newest = F.build_history(S)
    F.check_history(hist)
    for n in notes:
        print(f"  ↳ {n}")
    with open(F.HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(hist, f, indent=2, ensure_ascii=False)
    print(f"\n✓ {len(hist)} Quartale -> {F.HISTORY_FILE}")
    for q in ["2009-Q2", "2017-Q3", "2020-Q2", "2022-Q4", "2025-Q4", hist[-1]["quarter"]]:
        hit = next((h for h in hist if h["quarter"] == q), None)
        print(f"  {q}: {hit['wix'] if hit else '—'}")

if __name__ == "__main__":
    main()
