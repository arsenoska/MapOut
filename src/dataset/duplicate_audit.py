"""Review possible duplicate places across categories, preserving original IDs."""
import csv
import math
import re
import sys
import unicodedata
from collections import defaultdict
from difflib import SequenceMatcher
from itertools import combinations
from pathlib import Path

CYRILLIC = str.maketrans(dict(zip(
    'абвгдѓежзѕијклљмнњопрстќуфхцчџш',
    'a b v g d gj e z z dz i j k l lj m n nj o p r s t kj u f h c c dz s'.split()
)))


def names(row):
    result = set()
    for field in ('name', 'name_local'):
        value = (row.get(field) or '').casefold().translate(CYRILLIC)
        value = ''.join(c for c in unicodedata.normalize('NFD', value)
                        if not unicodedata.combining(c))
        words = re.findall(r'[^\W_]+', value)
        if words:
            result.add(' '.join(words))
            result.add(' '.join(sorted(words)))
    return result


def osm(row):
    value = (row.get('source') or '').strip()
    match = re.fullmatch(r'OpenStreetMap \(ODbL\) ([nwr]\d+)', value)
    if match:
        return match[1]
    match = re.fullmatch(r'https?://(?:www\.)?openstreetmap\.org/(node|way|relation)/(\d+)/?', value)
    return match[1][0] + match[2] if match else None


def unique_places(rows):
    """Only collapse copies with identical OSM object and matching place details."""
    seen = set()
    for row in rows:
        obj = osm(row)
        fields = tuple(str(row.get(k) or '').strip().casefold()
                       for k in ('city', 'name', 'primary_type', 'latitude', 'longitude'))
        if obj and all(fields):
            key = (obj, fields)
            if key in seen:
                continue
            seen.add(key)
        yield row


def distance(a, b):
    lat, lon, y, x = map(math.radians, map(float, (
        a['latitude'], a['longitude'], b['latitude'], b['longitude'])))
    h = math.sin((lat-y)/2)**2 + math.cos(lat)*math.cos(y)*math.sin((lon-x)/2)**2
    return 12742000 * math.asin(math.sqrt(min(1, h)))


def review(rows):
    groups = defaultdict(list)
    for i, row in enumerate(rows):
        groups[row['city'].strip().casefold()].append(i)
    labels = [names(r) for r in rows]
    objects = [osm(r) for r in rows]
    seen = set()
    for indices in groups.values():
        for i, j in combinations(indices, 2):
            a, b = rows[i], rows[j]
            meters = distance(a, b)
            types = {a.get('primary_type'), b.get('primary_type')}
            if objects[i] and objects[i] == objects[j]:
                reason = 'Same OSM object'
            elif labels[i] & labels[j]:
                reason = 'Matching name or reordered words'
            elif meters < 1:
                reason = 'Shared pin'
            elif meters <= 50 and types == {'church', 'monastery'}:
                reason = 'Church near monastery'
            elif meters <= 150 and len(types) == 1 and any(
                min(len(u), len(v)) >= 5 and SequenceMatcher(None, u, v).ratio() >= .88
                for u in labels[i] for v in labels[j]
            ):
                reason = 'Similar nearby names'
            else:
                continue
            seen.add((i,j))
            yield a, b, reason, round(meters, 1)
    # An OSM object can also be assigned to multiple destinations.
    by_object = defaultdict(list)
    for i, obj in enumerate(objects):
        if obj:
            by_object[obj].append(i)
    for indices in by_object.values():
        for i, j in combinations(indices, 2):
            if (i,j) not in seen:
                yield rows[i], rows[j], 'Same OSM object', round(distance(rows[i],rows[j]),1)


if __name__ == '__main__':
    from src.dataset.data_loader import get_active_dataset_path, load_attractions
    path = get_active_dataset_path()
    rows = load_attractions(path)
    output = Path(sys.argv[1])
    pairs = list(review(rows))
    with output.open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        fields = ('id','city','name','name_local','primary_type','source')
        writer.writerow(['reason','metres'] + [k+'_'+s for s in ('a','b') for k in fields])
        for a,b,reason,meters in pairs:
            writer.writerow([reason,meters] + [r.get(k,'') for r in (a,b) for k in fields])
    print(path.name, '| Places:',len(rows),'| Review pairs:',len(pairs))
    print('Exact OSM copies:',len(rows)-len(list(unique_places(rows))))
    print('Report:',output)
