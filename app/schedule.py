# Creato il: 2026-12-01 00:00
from datetime import datetime, time
from zoneinfo import ZoneInfo

ROME = ZoneInfo("Europe/Rome")

# Finestre di rilevazione in ora italiana: (inizio, fine, fine_inclusa).
# Il confronto avviene al minuto: un'esecuzione partita alle 09:00:03 conta come 09:00.
WINDOWS = {
    "morning": (time(6, 30), time(9, 30), True),
    "evening": (time(16, 30), time(19, 30), False),
}


def active_routes(now: datetime | None = None) -> list[str]:
    """Percorsi da rilevare adesso (ora italiana, solo lun-ven)."""
    now = (now or datetime.now(ROME)).astimezone(ROME)
    if now.weekday() > 4:
        return []
    t = now.replace(second=0, microsecond=0).time()
    return [
        name
        for name, (start, end, end_inclusive) in WINDOWS.items()
        if start <= t < end or (end_inclusive and t == end)
    ]
