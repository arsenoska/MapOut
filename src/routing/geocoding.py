
"""Convert a hotel name or address into coordinates."""

import json
import math
import os
import re
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")


# Approximate city centers, used only to validate search results.
DESTINATION_CENTERS = {
    "Ohrid": (41.1170, 20.8016),
    "Skopje": (41.9981, 21.4254),
    "Bitola": (41.0314, 21.3347),
    "Tetovo": (42.0097, 20.9715),
    "Gostivar": (41.7960, 20.9082),
    "Struga": (41.1779, 20.6783),
    "Mavrovo": (41.6550, 20.7340),
    "Kruševo": (41.3689, 21.2489),
}


def distance_km(lat1, lon1, lat2, lon2):
    """Calculate approximate straight-line distance in kilometers."""
    radius = 6371.0

    lat1, lon1, lat2, lon2 = map(
        math.radians, [lat1, lon1, lat2, lon2]
    )

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    return 2 * radius * math.asin(min(1.0, math.sqrt(a)))


def normalize_words(text):
    """Extract lowercase words for simple name matching."""
    return set(re.findall(r"\w+", str(text).lower()))


def find_starting_location(query, destination, *, reference=None):
    """Find a plausible hotel/address near the selected destination."""
    query = str(query).strip()
    destination = str(destination).strip()

    if not query:
        raise ValueError("Please enter a hotel name or address.")

    api_key = os.getenv("ORS_API_KEY")
    if not api_key:
        raise ValueError("ORS_API_KEY is missing from .env.")

    center = reference or DESTINATION_CENTERS.get(destination)

    if center is None:
        raise ValueError(
            f"No location reference available for {destination}."
        )

    # Avoid repeating the city if the user already typed it.
    search_text = query

    if destination.lower() not in query.lower():
        search_text += f", {destination}"

    if "north macedonia" not in search_text.lower():
        search_text += ", North Macedonia"

    params = urlencode({
        "api_key": api_key,
        "text": search_text,
        "boundary.country": "MK",
        "size": 10,
    })

    request = Request(
        f"https://api.heigit.org/pelias/v1/search?{params}",
        headers={"Accept": "application/json"},
    )

    try:
        with urlopen(request, timeout=30) as response:
            data = json.load(response)

    except HTTPError as error:
        if error.code == 429:
            raise RuntimeError(
                "Geocoding rate limit reached. Try again later."
            ) from error

        raise RuntimeError(
            f"Geocoding API error {error.code}"
        ) from error

    except (URLError, TimeoutError) as error:
        raise RuntimeError(
            f"Geocoding connection failed: {error}"
        ) from error

    query_words = normalize_words(query)

    # Generic location words should not count as a hotel-name match.
    ignored_words = {
        "hotel", "hostel", "apartment", "apartments",
        "guesthouse", "street", "road", "north", "macedonia",
        "ohrid", "skopje", "bitola", "tetovo", "gostivar",
        "struga", "mavrovo", "kruševo", "krusevo",
    }

    important_words = query_words - ignored_words - normalize_words(destination)
    if not important_words:
        raise ValueError("Enter a specific hotel name or street address.")

    candidates = []

    for feature in data.get("features", []):
        try:
            longitude, latitude = feature["geometry"]["coordinates"][:2]

            longitude = float(longitude)
            latitude = float(latitude)

            if not (
                math.isfinite(latitude)
                and math.isfinite(longitude)
                and -90 <= latitude <= 90
                and -180 <= longitude <= 180
            ):
                continue

            properties = feature.get("properties", {})
            label = str(properties.get("label", "")).strip()

            if not label:
                continue

            # Reject country, region, and other broad administrative results.
            layer = str(properties.get("layer", "")).lower()

            if layer in {
                "country", "macroregion", "region",
                "macrocounty", "county", "locality",
            }:
                continue

            if label.lower() in {
                "north macedonia",
                "republic of north macedonia",
                destination.lower(),
            }:
                continue

            distance = distance_km(
                center[0], center[1], latitude, longitude
            )

            # A generous radius for city and nearby accommodation.
            if distance > 20:
                continue

            name = str(properties.get("name", label))
            matched_words = normalize_words(name) & important_words

            # If the user gave a distinctive name, require some match.
            if important_words and not matched_words:
                continue

            # Rank matching names first, then closer locations.
            score = len(matched_words) * 10 - distance

            candidates.append({
                "name": label,
                "latitude": latitude,
                "longitude": longitude,
                "score": score,
            })

        except (KeyError, TypeError, ValueError, IndexError):
            continue

    if not candidates:
        raise ValueError(
            "No reliable hotel or address match was found near "
            f"{destination}. Try a more specific name or address, "
            "or skip the starting location."
        )

    candidates.sort(key=lambda item: item["score"], reverse=True)

    best = candidates[0]

    return {
        "name": best["name"],
        "latitude": best["latitude"],
        "longitude": best["longitude"],
    }
