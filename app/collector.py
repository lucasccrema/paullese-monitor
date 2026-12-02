# Creato il: 2026-11-21
import sys
from datetime import datetime, timezone
from .db import connect, initialize
from .provider import fetch_segment_durations, ProviderNotConfigured, ROUTES
from .schedule import active_routes


def collect_route(route: str) -> None:
    expected = len(ROUTES[route]) - 1

    try:
        request_started_at = datetime.now(timezone.utc)
        observations = fetch_segment_durations(route=route)
        response_received_at = datetime.now(timezone.utc)

        if len(observations) != expected:
            raise ValueError(
                f"[{route}] Attese {expected} tratte, ricevute {len(observations)}"
            )

        suspect = [o["segment_id"] for o in observations if o.get("suspect")]
        if suspect:
            raise ValueError(
                f"[{route}] Distanza anomala (possibile detour) sulle tratte {suspect}"
            )

        with connect() as conn:
            for item in observations:
                distance = item["distance_meters"]

                if not isinstance(distance, int) or distance <= 0:
                    raise ValueError(
                        f"[{route}] Distanza non valida per segmento "
                        f"{item['segment_id']}: {distance}"
                    )

                # La tabella segments ha una riga per id e descrive il percorso
                # serale: per il mattino NON va aggiornata, altrimenti le
                # distanze serali verrebbero sovrascritte.
                if route == "evening":
                    conn.execute(
                        """UPDATE segments
                           SET distance_meters = %s
                           WHERE segment_id = %s""",
                        (distance, item["segment_id"])
                    )

                conn.execute(
                    """INSERT INTO segment_observations
                    (segment_id, duration_seconds, baseline_seconds,
                     deviation_pct, static_duration_seconds,
                     request_started_at, response_received_at, route)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (
                        item["segment_id"],
                        item["duration_seconds"],
                        item.get("baseline_seconds"),
                        item.get("deviation_pct"),
                        item.get("static_duration_seconds"),
                        request_started_at,
                        response_received_at,
                        route
                    )
                )

            conn.execute(
                """INSERT INTO collection_runs
                (status, detail, finished_at)
                VALUES ('ok', %s, now())""",
                (f"[{route}] {len(observations)} segmenti acquisiti",)
            )

    except ProviderNotConfigured as exc:
        with connect() as conn:
            conn.execute(
                """INSERT INTO collection_runs
                (status, detail, finished_at)
                VALUES ('blocked', %s, now())""",
                (f"[{route}] {exc}",)
            )
        print(f"Raccolta non eseguita: {exc}")

    except Exception as exc:
        with connect() as conn:
            conn.execute(
                """INSERT INTO collection_runs
                (status, detail, finished_at)
                VALUES ('error', %s, now())""",
                (f"[{route}] {exc!r}",)
            )
        raise


def run(forced_routes: list[str] | None = None) -> None:
    # Il filtro orario sta PRIMA di initialize(): fuori fascia non si tocca il DB.
    routes = forced_routes or active_routes()
    if not routes:
        print("Fuori finestra di monitoraggio: nessuna rilevazione")
        return
    initialize()
    for route in routes:
        collect_route(route)


if __name__ == "__main__":
    # Uso normale (batch pianificato): python -m app.collector
    # Prova manuale fuori orario:      python -m app.collector morning
    # La prova manuale SCRIVE nel DB righe con orario non rappresentativo.
    forced = sys.argv[1:]
    unknown = [r for r in forced if r not in ROUTES]
    if unknown:
        raise SystemExit(f"Percorso sconosciuto: {unknown}. Validi: {list(ROUTES)}")
    run(forced)
