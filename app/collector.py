
# Creato il: 2026-11-21
from datetime import datetime, timezone
from .db import connect, initialize
from .provider import fetch_segment_durations, ProviderNotConfigured


def run():
    initialize()

    try:
        request_started_at = datetime.now(timezone.utc)
        observations = fetch_segment_durations()
        response_received_at = datetime.now(timezone.utc)

        if len(observations) != 14:
            raise ValueError(
                f"Attese 14 tratte, ricevute {len(observations)}"
            )

        with connect() as conn:
            for item in observations:
                distance = item["distance_meters"]

                if not isinstance(distance, int) or distance <= 0:
                    raise ValueError(
                        f"Distanza non valida per segmento "
                        f"{item['segment_id']}: {distance}"
                    )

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
                     request_started_at, response_received_at)
                    VALUES (%s,%s,%s,%s,%s,%s,%s)""",
                    (
                        item["segment_id"],
                        item["duration_seconds"],
                        item.get("baseline_seconds"),
                        item.get("deviation_pct"),
                        item.get("static_duration_seconds"),
                        request_started_at,
                        response_received_at
                    )
                )

            conn.execute(
                """INSERT INTO collection_runs
                (status, detail, finished_at)
                VALUES ('ok', %s, now())""",
                (f"{len(observations)} segmenti acquisiti",)
            )

    except ProviderNotConfigured as exc:
        with connect() as conn:
            conn.execute(
                """INSERT INTO collection_runs
                (status, detail, finished_at)
                VALUES ('blocked', %s, now())""",
                (str(exc),)
            )
        print(f"Raccolta non eseguita: {exc}")

    except Exception as exc:
        with connect() as conn:
            conn.execute(
                """INSERT INTO collection_runs
                (status, detail, finished_at)
                VALUES ('error', %s, now())""",
                (repr(exc),)
            )
        raise


if __name__ == "__main__":
    run()
