"""Optional breaks for V4. A break is a real visit with travel and opening hours."""
import re

from src.recommendation.food_matches import CUISINE, supports_food_request
from src.recommendation.preference_parser import parse_preferences

MEALS = {"restaurant", "fast_food", "food_court", "tavern", "inn"}
DRINKS = {"cafe", "coffee", "coffee_shop", "coffeehouse", "tea",
          "bakery", "pastry", "ice_cream", "confectionery", "bar", "pub"}
CAFE_TYPES = {"cafe", "coffee", "coffee_shop", "coffeehouse"}


def kind(item):
    return (item.get("primary_type") or "").strip().casefold()


def family(item):
    value = kind(item)
    if value in MEALS:
        return "lunch"
    if value in DRINKS:
        return "coffee"
    return None


def break_query(query, requested):
    """Prepend positive preferences, leaving the user's negative clauses intact."""
    parsed = parse_preferences(query)
    positive = " ".join(parsed["positive_preferences"]).casefold()
    negative = " ".join(parsed["negative_preferences"]).casefold()
    additions = []
    if "lunch" in requested and not CUISINE.search(positive):
        additions.append("restaurants")
    if "coffee" in requested:
        additions.append("cafes")

    def eligible(row, interest):
        role = family(row)
        if role and re.search(r"\b(?:food|meals?)\b", negative):
            return False
        if role == "lunch":
            if re.search(r"\b(?:restaurants?|lunch)\b", negative):
                return False
            if CUISINE.search(positive) and not supports_food_request(row, positive):
                return False
        if role == "coffee" and re.search(r"\b(?:caf[eé]s?|coffee)\b", negative):
            return False
        if interest.casefold() == "restaurants":
            return kind(row) in {"restaurant", "tavern"}
        return supports_food_request(row, interest)

    return ", ".join(additions + [query]), eligible


def label(item, requested):
    if "lunch" in requested and kind(item) in {"restaurant", "tavern"}:
        return "lunch"
    if "coffee" in requested and kind(item) in CAFE_TYPES:
        return "coffee"
    return None


def valid_order(items, mixed):
    seen = set()
    previous_food = False
    for item in items:
        group = family(item)
        key = group if mixed else item.get("break_type")
        if key and (key in seen or previous_food):
            return False
        if key:
            seen.add(key)
        previous_food = bool(key)
    return True


def missing_breaks(day, requested):
    found = {row.get("break_type") for row in day["attractions"]}
    return sorted(set(requested) - found)
