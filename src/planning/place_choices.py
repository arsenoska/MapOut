"""Explicit traveller selections for the live planner."""
from src.recommendation.preference_filter import get_exclusion_reason
from src.recommendation.preference_parser import parse_preferences


def selected_ids(values):
    if not isinstance(values, list):
        raise ValueError("Place IDs must be a list.")
    result = []
    for value in values:
        key = str(value).strip()
        if type(value) not in (str, int) or not key.isascii() or not key.isdigit():
            raise ValueError("Use numeric place IDs.")
        if key not in result:
            result.append(key)
    return result


def select_places(rows, preferences):
    required = selected_ids(preferences.get("must_visit_ids", []))
    excluded = set(selected_ids(preferences.get("excluded_ids", [])))
    if not required and not excluded:
        return rows, {}
    if excluded.intersection(required):
        raise ValueError("A place cannot be both required and excluded.")
    by_id = {str(row["id"]): row for row in rows}
    missing = (set(required) | excluded) - by_id.keys()
    if missing:
        raise ValueError("Unavailable place IDs for this destination: " + ", ".join(sorted(missing)))
    negative = parse_preferences(preferences["interests"])["negative_preferences"]
    chosen = {key: by_id[key] for key in required}
    for place in chosen.values():
        if get_exclusion_reason(place, negative):
            raise ValueError(place["name"] + " conflicts with your exclusions.")
    allowed = [row for row in rows if str(row["id"]) not in excluded]
    if not allowed:
        raise ValueError("All available places were excluded.")
    return allowed, chosen


def check_availability(chosen, available):
    ids = {str(row["id"]) for row in available}
    missing = [row["name"] for key, row in chosen.items() if key not in ids]
    if missing:
        raise ValueError("No usable opening hours or sufficient time for: " + ", ".join(missing))


def planning_rows(ranked, chosen):
    if not chosen:
        return ranked
    by_id = {str(row["id"]): row for row in ranked}
    result = []
    for key, place in chosen.items():
        item = by_id.get(key, place).copy()
        item["must_visit"] = True
        item.setdefault("_best_interest_score", 0.0)
        item["_balanced_rank"] = len(result) - len(chosen)
        result.append(item)
    result.extend(row for row in ranked if str(row["id"]) not in chosen)
    return result


def verify_required(days, chosen):
    visited = {str(p["id"]) for day in days for p in day["attractions"]}
    missed = [row["name"] for key, row in chosen.items() if key not in visited]
    if missed:
        raise ValueError("Could not schedule all requested stops. Try more time or fewer stops. "
                         "Unscheduled: " + ", ".join(missed))
