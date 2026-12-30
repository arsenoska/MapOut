"""Return one rescheduled day. The client keeps the other days unchanged."""
from datetime import date, timedelta

from src.planning.place_choices import selected_ids
from src.recommendation.stop_reasons import explain_stop
from src.services.trip_service import (
    destination_candidates, generate_trip, load_validated_dataset,
)


def edit_day(preferences, day_place_ids, day_number, action,
             place_id=None, replacement_id=None):
    if len(day_place_ids) != preferences["days"] or not 1 <= day_number <= len(day_place_ids):
        raise ValueError("Send one list of stops per day and a valid day number.")
    if action not in ("remove", "replace", "regenerate"):
        raise ValueError("Unknown edit.")
    if (action == "regenerate") != (place_id is None) or (
            action == "replace") != (replacement_id is not None):
        raise ValueError("Incorrect place IDs for this edit.")
    days = [selected_ids(group) for group in day_place_ids]
    used = {key for group in days for key in group}
    if len(used) != sum(map(len, day_place_ids)):
        raise ValueError("A place cannot appear twice.")
    required = selected_ids(preferences.get("must_visit_ids", []))
    excluded = selected_ids(preferences.get("excluded_ids", []))
    if not used.issuperset(required) or used.intersection(excluded):
        raise ValueError("The original plan conflicts with required or excluded stops.")
    path, rows = load_validated_dataset()
    pool = destination_candidates(rows, preferences["destination"])
    valid = {str(row["id"]) for row in pool}
    if (used | set(excluded)) - valid:
        raise ValueError("A stop is unavailable for this destination.")
    original = days[day_number - 1]
    other = used.difference(original)
    keep = [key for key in original if key in required]
    exact = action != "regenerate"
    target = original.copy()
    blocked = set(excluded) | other
    if exact:
        old = selected_ids([place_id])[0]
        if old not in original or old in keep:
            raise ValueError("Choose an optional stop on this day.")
        if action == "replace":
            new = selected_ids([replacement_id])[0]
            if new not in valid or new in used or new in blocked:
                raise ValueError("Choose an unused, eligible replacement in this destination.")
            target[target.index(old)] = new
        else:
            target.remove(old)
        if not target:
            raise ValueError("Replace the last stop or regenerate the day instead.")
        excluded.append(old)
        blocked.add(old)
    else:
        # Rotate optional suggestions without permanently excluding them.
        blocked.update(set(original) - set(keep))
    try:
        start = date.fromisoformat(preferences["start_date"]) + timedelta(days=day_number - 1)
    except (ValueError, OverflowError) as error:
        raise ValueError("Invalid trip date.") from error
    request = dict(preferences, days=1, start_date=start.isoformat(),
                   must_visit_ids=target if exact else keep, excluded_ids=sorted(blocked))
    result = generate_trip(request, path, rows, exact_stops=exact)
    trip = result.get("itinerary")
    if result["status"] != "success" or not trip or len(trip["days"]) != 1:
        raise ValueError("No feasible edit found. Keep the original day.")
    day = trip["days"][0]
    ids = [str(place["id"]) for place in day["attractions"]]
    actual = set(ids)
    if (not ids or len(ids) != len(actual) or actual & blocked or actual - valid
            or set(keep) - actual or day["minutes"] > preferences["minutes_per_day"]
            or (exact and actual != set(target)) or (not exact and not actual - used)):
        raise ValueError("No feasible edit found. Keep the original day.")
    for stop in day["attractions"]:
        key = str(stop["id"])
        if exact and key not in keep:
            stop.pop("must_visit", None)
            stop["recommendation_reason"] = (
                "You chose this replacement." if key not in used else
                explain_stop(stop) or "Kept from your original day."
            )
    day["schedule"]["day_number"] = day_number
    costs = trip.get("admission_costs", {}).get("daily_costs", [])
    admission = dict(costs[0], day_number=day_number) if costs else None
    days[day_number - 1] = ids
    return {
        "status": "success", "action": action, "dataset": result["dataset"],
        "day_number": day_number, "day": day, "daily_admission": admission,
        "day_place_ids": days, "must_visit_ids": required, "excluded_ids": excluded,
        "added_ids": [key for key in ids if key not in used],
        "removed_ids": [key for key in original if key not in actual],
        "warnings": [w.replace("Day 1:", f"Day {day_number}:") for w in result["warnings"]],
    }
