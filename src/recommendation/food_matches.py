"""Narrow food-specific eligibility checks for live V4 trip planning."""
import re

CAFE = re.compile(r"\b(?:caf[eé]s?|coffee(?: shops?| houses?)?|coffeehouses?)\b")
CUISINE = re.compile(
    r"\b(?:(?:traditional |local )?macedonian (?:food|cuisine|cooking|dishes|meals?|restaurants?)"
    r"|(?:traditional|local) (?:food|cuisine|dishes) (?:from|of) (?:north )?macedonia)\b"
)
MEAL_TYPES = {"restaurant", "tavern", "fast_food", "food_court", "inn"}


def supports_food_request(row, interest):
    """A match for one interest never disqualifies a place from another."""
    query = " ".join(interest.casefold().split())
    kind = str(row.get("primary_type") or "").strip().casefold()
    if CUISINE.search(query):
        if kind not in MEAL_TYPES:
            return False
        # V4 also stores OSM cuisine tags as sentences in the description.
        description = str(row.get("description") or "").casefold()
        for tags in re.findall(r"\blisted for ([^.]+)", description):
            if "macedonian" in {tag.strip() for tag in re.split(r"[,;|/]", tags)}:
                return True
        # Restaurant's own menu: https://restoransvsofija.mk/en_US/
        if (str(row.get("id")) == "7581" and row.get("city") == "Ohrid"
                and row.get("name") == "St. Sofija" and kind == "restaurant"):
            return True
        cuisine = str(row.get("cuisine") or "").casefold()
        if "macedonian" in re.split(r"[,;|/ ]+", cuisine):
            return True
        return any(CUISINE.search(str(row.get(key) or "").casefold())
                   for key in ("description", "name"))
    if CAFE.search(query):
        return kind in {"cafe", "coffee", "coffee_shop", "coffeehouse"}
    return True

def unscheduled_cuisine_places(rows, data, result):
    """Offer separate leads only when cuisine is unmatched and hours are missing."""
    if result.get("negative_preferences"):
        return []
    if not any(CUISINE.search(q.casefold()) for q in result.get("unsupported_interests", [])):
        return []
    places = []
    for row in rows:
        key = int(row["id"])
        if data["operations"].get(key, {}).get("hours_status") != "unknown":
            continue
        if data["schedules"].get(key):
            continue
        if (row.get("primary_type") in {"restaurant", "tavern"}
                and supports_food_request(row, "Macedonian cuisine")):
            places.append(row["name"])
    return list(dict.fromkeys(places))[:3]
