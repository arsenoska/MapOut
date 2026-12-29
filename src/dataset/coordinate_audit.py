"""Read-only screening of MapOut coordinates. Flags are review leads only."""

import argparse
import csv
import math
from collections import Counter, defaultdict
from pathlib import Path

from src.dataset.data_loader import load_attractions
from src.dataset.audit_centres import AUDIT_CENTRES, SETTLEMENTS
from src.routing.geocoding import distance_km


def point(row):
    try:
        lat, lon = float(row["latitude"]), float(row["longitude"])
    except (KeyError, ValueError, TypeError):
        return None
    if -90 <= lat <= 90 and -180 <= lon <= 180:
        return lat, lon
    return None


def audit(rows, threshold=15.0):
    """Compare pins with known approximate centres, never infer an entrance."""
    if not math.isfinite(threshold) or threshold <= 0:
        raise ValueError("Use a positive distance in km")
    pins = defaultdict(list)
    for row in rows:
        pos = point(row)
        if pos is not None:
            pins[pos].append(row["id"])

    for row in rows:
        pos = point(row)
        centre = AUDIT_CENTRES.get(row["city"])
        reasons = []
        km = None
        others = []
        if pos is None:
            reasons.append("invalid")
        else:
            lat, lon = pos
            # Loose national envelope, not a boundary or a municipality test.
            if not (40.8 <= lat <= 42.4 and 20.4 <= lon <= 23.1):
                reasons.append("outside_envelope")
            others = [i for i in pins[pos] if i != row["id"]]
            if others:
                reasons.append("shared_pin")
            if centre is not None:
                km = distance_km(*centre, lat, lon)
                if km > threshold:
                    reasons.append("distance_review")
        status = row.get("geo_status") or ""
        if status == "polygon_assigned_flagged":
            reasons.append("source_flag")
        elif status.startswith(("unmatched_", "polygon_nearest_")):
            reasons.append("boundary_review")
        priority = 1 if set(reasons) & {"invalid", "outside_envelope", "shared_pin"} else 2
        yield {
            "priority": priority if reasons else "",
            "reasons": " | ".join(reasons),
            **{key: row.get(key, "") for key in (
                "id", "city", "name", "primary_type", "latitude", "longitude"
            )},
            "shared_with": " | ".join(map(str, others)),
            "centre_km": "" if km is None else round(km, 2),
            "reference": (
                f"https://www.openstreetmap.org/node/{SETTLEMENTS[row['city']][2]}"
                if row["city"] in SETTLEMENTS else ("geocoding.py" if centre else "")
            ),
            "geo_status": status,
            "source": row.get("source", ""),
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("datasets", nargs="+", type=Path)
    parser.add_argument("--km", type=float, default=15.0)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    # A fresh output folder protects previous reviews and all source files.
    args.out.mkdir(parents=True, exist_ok=False)
    for index, path in enumerate(args.datasets, 1):
        rows = list(audit(load_attractions(path), args.km))
        if not rows:
            raise ValueError(f"Empty dataset: {path}")
        counts = Counter(r for x in rows for r in x["reasons"].split(" | ") if r)
        covered = {x["city"] for x in rows if x["centre_km"] != ""}
        cities = {x["city"] for x in rows}
        rows.sort(key=lambda x: (x["priority"] or 3, x["city"], x["name"]))
        report = args.out / f"{index}_{path.stem}_audit.csv"
        with report.open("x", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            for row in rows:
                # Treat spreadsheet formula prefixes in imported text as text.
                writer.writerow({k: "'" + v if isinstance(v, str) and
                                 v.lstrip().startswith(("=", "+", "-", "@"))
                                 else v for k, v in row.items()})
        print(path.name, len(rows), "records")
        print("Distance coverage:", len(covered), "of", len(cities), "destinations")
        print("Review rows:", sum(bool(x["reasons"]) for x in rows), dict(counts))
        print("Report:", report)


if __name__ == "__main__":
    main()
