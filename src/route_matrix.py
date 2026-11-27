"""OpenRouteService travel-time matrix, optionally including a starting point."""
import hashlib
import json
import math
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / '.env')
CACHE_DIR = PROJECT_ROOT / '.cache'
PROFILES = {'walking': 'foot-walking', 'driving': 'driving-car'}


def _coordinates(place):
    try:
        longitude = float(place['longitude'])
        latitude = float(place['latitude'])
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError('Location needs valid latitude and longitude') from error
    if not (math.isfinite(latitude) and math.isfinite(longitude)
            and -90 <= latitude <= 90 and -180 <= longitude <= 180):
        raise ValueError('Invalid location coordinates')
    return [longitude, latitude]


def get_route_matrix(attractions, transport_mode, starting_point=None):
    """Return matrix in minutes/km; start is index 0 when provided.

    With a start: indices 1..N represent the attractions in input order.
    Without a start: indices 0..N-1 represent the attractions.
    """
    if transport_mode not in PROFILES:
        raise ValueError('Use walking or driving')
    if not attractions:
        return {'durations': [], 'distances': []}

    coordinates = [_coordinates(a) for a in attractions]
    if starting_point is not None:
        coordinates.insert(0, _coordinates(starting_point))

    cache_data = json.dumps([transport_mode, coordinates])
    cache_id = hashlib.sha256(cache_data.encode('utf-8')).hexdigest()[:20]
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_file = CACHE_DIR / f'matrix_{cache_id}.json'
    if cache_file.exists():
        with cache_file.open('r', encoding='utf-8') as file:
            return json.load(file)

    api_key = os.getenv('ORS_API_KEY')
    if not api_key:
        raise ValueError('ORS_API_KEY is missing')
    url = f'https://api.heigit.org/openrouteservice/v2/matrix/{PROFILES[transport_mode]}'
    payload = json.dumps({
        'locations': coordinates,
        'metrics': ['distance', 'duration'],
        'units': 'km',
    }).encode('utf-8')
    request = Request(url, data=payload, headers={
        'Authorization': api_key,
        'Content-Type': 'application/json',
        'Accept': 'application/json',
    }, method='POST')
    try:
        with urlopen(request, timeout=60) as response:
            result = json.load(response)
    except HTTPError as error:
        if error.code == 429:
            raise RuntimeError('OpenRouteService rate limit reached. Try later.') from error
        details = error.read().decode('utf-8', errors='replace')
        raise RuntimeError(f'Matrix API error {error.code}: {details}') from error
    except (URLError, TimeoutError) as error:
        raise RuntimeError(f'Matrix connection failed: {error}') from error

    n = len(coordinates)
    durations = result.get('durations')
    distances = result.get('distances')
    if (not isinstance(durations, list) or not isinstance(distances, list)
            or len(durations) != n or len(distances) != n
            or any(not isinstance(row, list) or len(row) != n for row in durations)
            or any(not isinstance(row, list) or len(row) != n for row in distances)):
        raise RuntimeError('Invalid routing matrix response')

    matrix = {
        'durations': [[None if v is None else v / 60 for v in row]
                      for row in durations],
        'distances': distances,
    }
    with cache_file.open('w', encoding='utf-8') as file:
        json.dump(matrix, file, indent=2)
    return matrix
