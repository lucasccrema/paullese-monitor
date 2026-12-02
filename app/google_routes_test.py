# Creato il: 2026-12-01 00:00
"""Diagnostica una tantum: legge e stampa i tempi Google Routes di un percorso.

Nessun database, nessun file di log, nessuno storico: i risultati sono transitori.
Dalla radice del repository:
    python -m app.google_routes_test            (sera)
    python -m app.google_routes_test morning    (mattino)
"""
from __future__ import annotations

import sys
from datetime import datetime, timezone

from .provider import GoogleRoutesError, ROUTES, fetch_segment_durations


def main() -> int:
    route = sys.argv[1] if len(sys.argv) > 1 else "evening"
    if route not in ROUTES:
        print(f"Percorso sconosciuto: {route!r}. Validi: {list(ROUTES)}")
        return 2

    try:
        rows = fetch_segment_durations(route=route)
    except GoogleRoutesError as exc:
        print(f"ERRORE: {exc}")
        return 1

    print(f"Paullese Monitor - prova percorso '{route}'")
    print("Istante richiesta (UTC):", datetime.now(timezone.utc).isoformat())
    print("Risultati transitori: non vengono salvati.")
    print()
    print(f"{'#':>2} {'Tratta':<44} {'km':>5} {'din.s':>6} {'stat.s':>6} "
          f"{'rit.s':>6} {'km/h st.':>8}  Note")

    problems = 0
    for r in rows:
        km = r["distance_meters"] / 1000
        static = r["static_duration_seconds"]
        speed = km / (static / 3600) if static > 0 else 0.0
        notes = []
        if r.get("suspect"):
            notes.append("DISTANZA ANOMALA (possibile detour)")
        if static <= 0:
            notes.append("statico non valido")
        elif speed > 120 or speed < 15:
            notes.append("velocita statica insolita, da verificare")
        if notes:
            problems += 1
        name = f"{r['from']} -> {r['to']}"
        print(f"{r['segment_id']:>2} {name[:44]:<44} {km:>5.2f} "
              f"{r['duration_seconds']:>6} {static:>6} "
              f"{r['traffic_delay_seconds']:>6} {speed:>8.0f}  {'; '.join(notes)}")

    print()
    print("Totale distanza:", round(sum(x["distance_meters"] for x in rows) / 1000, 1), "km")
    print("Totale traffico:", sum(x["duration_seconds"] for x in rows), "secondi")
    print("Totale statico:", sum(x["static_duration_seconds"] for x in rows), "secondi")
    print("Ritardo rispetto al tempo statico:",
          sum(x["traffic_delay_seconds"] for x in rows), "secondi")
    print()
    print(f"Tratte con segnalazioni: {problems} su {len(rows)}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
