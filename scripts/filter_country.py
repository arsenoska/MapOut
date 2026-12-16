import json
import urllib.request

from pathlib import Path
from shapely.geometry import Point, shape
from shapely.ops import unary_union
from shapely.prepared import prep


ROOT = Path(__file__).resolve().parents[1]

import sys

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.dataset.json_storage import (
    save_json_atomic,
    load_json
)


RAW_FILE = ROOT / "data/raw/opentripmap_places.json"

BOUNDARY_DIR = ROOT / "data/boundaries"
BOUNDARY_FILE = BOUNDARY_DIR / "north_macedonia.geojson"
METADATA_FILE = BOUNDARY_DIR / "boundary_metadata.json"

PROCESSED_DIR = ROOT / "data/processed"
OUTPUT_FILE = PROCESSED_DIR / "opentripmap_macedonia.json"

BOUNDARY_API = (
    "https://www.geoboundaries.org/api/"
    "current/gbOpen/MKD/ADM0/"
)


def save_json(path, data):
    save_json_atomic(path, data)


def download_boundary():
    if BOUNDARY_FILE.exists() and METADATA_FILE.exists():
        print("Using saved national boundary.")
        return

    print("Downloading North Macedonia boundary...")

    request = urllib.request.Request(
    BOUNDARY_API,
    headers={
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/json"
    }
)

    with urllib.request.urlopen(
        request, timeout=60
    ) as response:
        metadata = json.load(response)

    download_url = metadata["gjDownloadURL"]

    request = urllib.request.Request(
    download_url,
    headers={
        "User-Agent": "Mozilla/5.0"
    }
)

    with urllib.request.urlopen(
        request, timeout=120
    ) as response:
        boundary = json.load(response)

    save_json(BOUNDARY_FILE, boundary)
    save_json(METADATA_FILE, metadata)

    print("Boundary downloaded successfully.")
    print(f"Source: {metadata.get('boundarySource')}")
    print(f"Licence: {metadata.get('boundaryLicense')}")


def main():
    BOUNDARY_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    download_boundary()

    with BOUNDARY_FILE.open(encoding="utf-8") as file:
        boundary_data = json.load(file)

    geometries = [
        shape(feature["geometry"])
        for feature in boundary_data["features"]
    ]

    country_boundary = unary_union(geometries)

    if country_boundary.is_empty or not country_boundary.is_valid:
        raise ValueError("Invalid country boundary.")

    prepared_boundary = prep(country_boundary)

    with RAW_FILE.open(encoding="utf-8") as file:
        attractions = json.load(file)

    inside_country = []
    outside_country = []
    invalid_coordinates = []

    print("\nFiltering geographical locations...")

    for attraction in attractions:
        try:
            lon = float(attraction["point"]["lon"])
            lat = float(attraction["point"]["lat"])

            if not (-180 <= lon <= 180 and -90 <= lat <= 90):
                raise ValueError("Invalid coordinates.")

            point = Point(lon, lat)

            if prepared_boundary.covers(point):
                inside_country.append(attraction)
            else:
                outside_country.append(attraction)

        except (KeyError, TypeError, ValueError):
            invalid_coordinates.append(attraction)

    save_json(OUTPUT_FILE, inside_country)

    print("\nMapOut - Geographical Filtering")
    print("=" * 50)

    print(f"Original records: {len(attractions)}")
    print(f"Inside North Macedonia: {len(inside_country)}")
    print(f"Outside North Macedonia: {len(outside_country)}")
    print(f"Invalid coordinates: {len(invalid_coordinates)}")

    print("=" * 50)
    print(f"Filtered dataset saved to: {OUTPUT_FILE}")
    print("Original raw dataset remains unchanged.")


if __name__ == "__main__":
    main()