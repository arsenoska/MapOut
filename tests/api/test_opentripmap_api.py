import os
import json
import urllib.request
import urllib.parse

from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("OPENTRIPMAP_API_KEY")

if not api_key:
    raise ValueError("OpenTripMap API key is missing.")

params = urllib.parse.urlencode({
    "radius": 5000,
    "lon": 20.8016,
    "lat": 41.1231,
    "limit": 100,
    "format": "json",
    "apikey": api_key
})

url = (
    "https://api.opentripmap.com/0.1/en/places/radius?"
    + params
)

try:
    with urllib.request.urlopen(url, timeout=60) as response:
        attractions = json.load(response)

    print(f"\nRetrieved records: {len(attractions)}\n")

    for attraction in attractions:
        print(f"Name: {attraction.get('name')}")
        print(f"ID: {attraction.get('xid')}")
        print(f"Categories: {attraction.get('kinds')}")
        print(f"Rating: {attraction.get('rate')}")
        print(f"Coordinates: {attraction.get('point')}")
        print("-" * 50)

except urllib.error.HTTPError as error:
    print(f"API error: {error.code} - {error.reason}")

except urllib.error.URLError as error:
    print(f"Connection error: {error.reason}")