import os
import json
import time
import urllib.request
import urllib.parse
import urllib.error

from pathlib import Path
from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[1]

load_dotenv(ROOT / ".env")

API_KEY = os.getenv("OPENTRIPMAP_API_KEY")

BASE_URL = (
    "https://api.opentripmap.com/0.1/en/places/bbox"
)

RAW_DIR = ROOT / "data" / "raw"

OUTPUT_FILE = RAW_DIR / "opentripmap_places.json"
CHECKPOINT_FILE = RAW_DIR / "collection_checkpoint.json"

LIMIT = 500
REQUEST_DELAY = 0.5

# Bounding rectangle covering North Macedonia
COUNTRY_BOUNDS = (20.4, 40.8, 23.1, 42.4)

MAX_REQUESTS_PER_RUN = 1000

request_count = 0


def save_json(path, data):
    temporary_path = path.with_suffix(".tmp")

    with temporary_path.open(
        "w", encoding="utf-8"
    ) as file:
        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=2
        )

    temporary_path.replace(path)


def api_request(bounds, response_format):
    global request_count

    if request_count >= MAX_REQUESTS_PER_RUN:
        raise RuntimeError("Request limit for this run reached.")

    lon_min, lat_min, lon_max, lat_max = bounds

    params = urllib.parse.urlencode({
        "lon_min": lon_min,
        "lat_min": lat_min,
        "lon_max": lon_max,
        "lat_max": lat_max,
        "kinds": "interesting_places",
        "format": response_format,
        "limit": LIMIT,
        "apikey": API_KEY
    })

    url = f"{BASE_URL}?{params}"

    time.sleep(REQUEST_DELAY)

    request_count += 1

    with urllib.request.urlopen(
        url, timeout=60
    ) as response:
        return json.load(response)


def split_area(bounds):
    lon_min, lat_min, lon_max, lat_max = bounds

    lon_mid = (lon_min + lon_max) / 2
    lat_mid = (lat_min + lat_max) / 2

    return [
        (lon_min, lat_min, lon_mid, lat_mid),
        (lon_mid, lat_min, lon_max, lat_mid),
        (lon_min, lat_mid, lon_mid, lat_max),
        (lon_mid, lat_mid, lon_max, lat_max)
    ]


def save_progress(places, pending_areas):
    save_json(
        CHECKPOINT_FILE,
        {
            "places": list(places.values()),
            "pending_areas": pending_areas
        }
    )

    save_json(
        OUTPUT_FILE,
        list(places.values())
    )


def main():
    if not API_KEY:
        raise ValueError(
            "OpenTripMap API key is missing."
        )

    RAW_DIR.mkdir(parents=True, exist_ok=True)

    places = {}
    pending_areas = [COUNTRY_BOUNDS]

    if CHECKPOINT_FILE.exists():
        with CHECKPOINT_FILE.open(
            encoding="utf-8"
        ) as file:
            checkpoint = json.load(file)

        places = {
            place["xid"]: place
            for place in checkpoint["places"]
        }

        pending_areas = checkpoint["pending_areas"]

        print("Resuming previous collection.")

    print("\nMapOut - OpenTripMap Data Collection")
    print("=" * 50)

    try:
        while pending_areas:
            bounds = pending_areas[0]

            count_result = api_request(
                bounds, "count"
            )

            count = int(count_result["count"])

            print(f"\nArea: {bounds}")
            print(f"Available records: {count}")

            if count >= LIMIT:
                pending_areas = (
                    split_area(bounds)
                    + pending_areas[1:]
                )

                print("Dividing area into smaller areas.")

            elif count == 0:
                pending_areas.pop(0)

            else:
                results = api_request(
                    bounds, "json"
                )

                if not isinstance(results, list):
                    raise RuntimeError(
                        "Unexpected API response."
                    )

                if len(results) < count:
                    raise RuntimeError(
                        "Incomplete API response."
                    )

                for place in results:
                    xid = place["xid"]
                    places[xid] = place

                pending_areas.pop(0)

                print(f"Retrieved: {len(results)}")
                print(f"Total unique IDs: {len(places)}")

            save_progress(
                places, pending_areas
            )

            print(
                f"Remaining areas: {len(pending_areas)}"
            )

    except urllib.error.HTTPError as error:
        print(f"\nAPI error: {error.code}")

    except urllib.error.URLError:
        print("\nConnection error.")

    except KeyboardInterrupt:
        print("\nCollection paused by user.")

    except RuntimeError as error:
        print(f"\nCollection paused: {error}")

    finally:
        save_progress(places, pending_areas)

        print("\n" + "=" * 50)
        print(f"Total unique IDs: {len(places)}")
        print(f"API requests: {request_count}")
        print(f"Remaining areas: {len(pending_areas)}")
        print(f"Dataset saved to: {OUTPUT_FILE}")

        if not pending_areas:
            print("Collection completed!")
        else:
            print("Run the script again to resume.")


if __name__ == "__main__":
    main()