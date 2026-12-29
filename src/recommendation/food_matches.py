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
        cuisine = str(row.get("cuisine") or "").casefold()
        if "macedonian" in re.split(r"[,;|/ ]+", cuisine):
            return True
        return any(CUISINE.search(str(row.get(key) or "").casefold())
                   for key in ("description", "name"))
    if CAFE.search(query):
        return kind in {"cafe", "coffee", "coffee_shop", "coffeehouse"}
    return True
