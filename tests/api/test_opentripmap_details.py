import os
import json
import urllib.request
import urllib.parse

from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("OPENTRIPMAP_API_KEY")

if not api_key:
    raise ValueError("OpenTripMap API key is missing.")

attractions = {
    "Samuil's Fortress": "W34093752",
    "Ancient Theatre of Ohrid": "N9042274365",
    "Robev Family House": "N534925163",
    "Paunchev House": "Q38572308",
    "Icon Gallery": "N4180539742"
}

for name, xid in attractions.items():

    params = urllib.parse.urlencode({
        "apikey": api_key
    })

    url = (
        f"https://api.opentripmap.com/0.1/en/places/xid/{xid}?"
        + params
    )

    print(f"\n{'=' * 60}")
    print(name)
    print("=" * 60)

    try:
        with urllib.request.urlopen(url, timeout=60) as response:
            details = json.load(response)

        print(json.dumps(
            details,
            indent=4,
            ensure_ascii=False
        ))

    except urllib.error.HTTPError as error:
        print(f"API error: {error.code} - {error.reason}")

    except urllib.error.URLError as error:
        print(f"Connection error: {error.reason}")