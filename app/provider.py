# Creato il: 2026-11-17 12:39
"""Google Routes API v2 provider for the Paullese routes (evening and morning).

This module fetches live route information and returns it in memory.
It deliberately does not persist Google Maps Content or derive historical
statistics from it.
"""
from __future__ import annotations

import os
import re
from math import asin, cos, radians, sin, sqrt
from typing import Any

import httpx

GOOGLE_ROUTES_URL = "https://routes.googleapis.com/directions/v2:computeRoutes"

# Evening direction: San Donato Milanese -> Crema.
# 15 fixed points produce 14 route legs.
POINTS: list[tuple[str, float, float]] = [
    ("Parcheggio San Donato", 45.432540, 9.262713),
    ("Bugliano", 45.422099, 9.282389),
    ("Zeloforamagno", 45.427529, 9.315989),
    ("Pantigliate", 45.430090, 9.346976),
    ("Caleppio", 45.428594, 9.380019),
    ("Silos", 45.427226, 9.395182),
    ("Rondo TEEM Paullo", 45.418792, 9.426090),
    ("Semaforo Zelo BP", 45.416216, 9.431733),
    ("Confluenza Quartieri", 45.406700, 9.446636),
    ("Ingresso Spino", 45.402336, 9.469861),
    ("Uscita Dovera", 45.385844, 9.544930),
    ("Uscita Vaiano", 45.379430, 9.589031),
    ("Uscita Bagnolo", 45.364094, 9.631819),
    ("Mezzo Via Milano", 45.359472, 9.646279),
    ("Rondo Coop", 45.359988, 9.664386),
]

# Morning direction: Crema -> San Donato Milanese.
# 15 fixed points produce 14 route legs.
MORNING_POINTS: list[tuple[str, float, float]] = [
    ("Rotonda Canne d'organo", 45.368625, 9.673441),
    ("Rondo Ipercoop", 45.360445, 9.664694),
    ("Rondo Mezzo", 45.359449, 9.644570),
    ("Rondo Bagnolo", 45.362372, 9.636805),
    ("Innesto Vaiano", 45.379717, 9.587800),
    ("Innesto Dovera", 45.386498, 9.541804),
    ("Spino", 45.402516, 9.469585),
    ("Semaforo Zelo", 45.415745, 9.432593),
    ("Rondo TEEM Paullo", 45.418591, 9.427561),
    ("Silos", 45.427939, 9.389866),
    ("Tunnel Pantigliate", 45.430672, 9.355715),
    ("Sottopasso Peschiera", 45.427010, 9.309188),
    ("Semaforo via Gela", 45.422243, 9.282636),
    ("Semaforo via Moro", 45.428673, 9.270046),
    ("Parcheggio ATM", 45.430622, 9.258640),
]

ROUTES: dict[str, list[tuple[str, float, float]]] = {
    "evening": POINTS,
    "morning": MORNING_POINTS,
}


class GoogleRoutesError(RuntimeError):
    """Raised when Google Routes cannot provide a valid response."""


class ProviderNotConfigured(GoogleRoutesError):
    """Raised when the provider lacks required configuration (e.g. API key)."""


def _location(point: tuple[str, float, float]) -> dict[str, Any]:
    _, lat, lng = point
    return {"location": {"latLng": {"latitude": lat, "longitude": lng}}}


def _seconds(value: str, field: str) -> int:
    # Routes API durations are protobuf strings, e.g. "123s" or "123.4s".
    match = re.fullmatch(r"([0-9]+(?:\.[0-9]+)?)s", value or "")
    if not match:
        raise GoogleRoutesError(f"Formato {field} non riconosciuto: {value!r}")
    return round(float(match.group(1)))


def _haversine_m(a: tuple[str, float, float], b: tuple[str, float, float]) -> float:
    """Distanza in linea d'aria in metri tra due punti."""
    lat1, lon1, lat2, lon2 = map(radians, (a[1], a[2], b[1], b[2]))
    h = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371000 * asin(sqrt(h))


def fetch_segment_durations(
    api_key: str | None = None, route: str = "evening"
) -> list[dict[str, Any]]:
    """Fetch the live leg durations of a route; results remain in memory only."""
    if route not in ROUTES:
        raise GoogleRoutesError(f"Percorso sconosciuto: {route!r}. Validi: {list(ROUTES)}")
    points = ROUTES[route]

    key = api_key or os.getenv("GOOGLE_MAPS_API_KEY", "").strip()
    if not key:
        raise ProviderNotConfigured(
            "GOOGLE_MAPS_API_KEY non configurata. Impostare la variabile d'ambiente."
        )

    body = {
        "origin": _location(points[0]),
        "destination": _location(points[-1]),
        "intermediates": [_location(p) for p in points[1:-1]],
        "travelMode": "DRIVE",
        "routingPreference": "TRAFFIC_AWARE",
        "languageCode": "it-IT",
        "units": "METRIC",
    }
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": key,
        "X-Goog-FieldMask": (
            "routes.legs.duration,"
            "routes.legs.staticDuration,"
            "routes.legs.distanceMeters"
        ),
    }

    try:
        response = httpx.post(
            GOOGLE_ROUTES_URL,
            json=body,
            headers=headers,
            timeout=30.0,
        )
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        detail = exc.response.text[:1500]
        raise GoogleRoutesError(
            f"Google Routes ha risposto HTTP {exc.response.status_code}: {detail}"
        ) from exc
    except httpx.HTTPError as exc:
        raise GoogleRoutesError(f"Errore di rete verso Google Routes: {exc}") from exc

    try:
        payload = response.json()
        legs = payload["routes"][0]["legs"]
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise GoogleRoutesError(
            f"Risposta Google Routes incompleta o inattesa: {response.text[:1500]}"
        ) from exc

    expected = len(points) - 1
    if len(legs) != expected:
        raise GoogleRoutesError(
            f"Attesi {expected} segmenti, ricevuti {len(legs)}. "
            "Controllare waypoint e risposta API."
        )

    results = []
    for index, leg in enumerate(legs):
        start = points[index][0]
        end = points[index + 1][0]
        duration = _seconds(leg.get("duration", ""), "duration")
        static_duration = _seconds(leg.get("staticDuration", ""), "staticDuration")
        distance = int(leg.get("distanceMeters", 0))
        straight = round(_haversine_m(points[index], points[index + 1]))
        results.append({
            "route": route,
            "segment_id": index + 1,
            "from": start,
            "to": end,
            "duration_seconds": duration,
            "static_duration_seconds": static_duration,
            "traffic_delay_seconds": duration - static_duration,
            "distance_meters": distance,
            "straight_distance_meters": straight,
            # Possibile detour: un waypoint agganciato alla carreggiata o alla
            # rampa sbagliata allunga il percorso ben oltre la linea d'aria.
            "suspect": distance > 2 * straight + 300,
        })
    return results
