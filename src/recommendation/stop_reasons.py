"""Explain scheduled stops using the planner's recorded selection evidence."""
from src.recommendation.food_matches import CUISINE, supports_food_request


def cuisine_embedding_rows(rows):
    """Include known cuisine in model text while preserving IDs, order and display text."""
    result = []
    for row in rows:
        description = row.get("description") or ""
        if (supports_food_request(row, "Macedonian cuisine")
                and not CUISINE.search(description.casefold())):
            row = dict(row, description="Macedonian cuisine. " + description)
        result.append(row)
    return result


def explain_stop(row):
    if row.get("must_visit"):
        return "You chose this place as a must-visit."
    interest = row.get("_matched_interest")
    meal = row.get("break_type")
    if meal == "coffee":
        return "A coffee stop for the break you requested."
    if meal == "lunch":
        if interest and CUISINE.search(interest.casefold()) and supports_food_request(row, interest):
            return "This lunch stop also matches your request for Macedonian cuisine."
        return "A lunch stop for the break you requested."
    if not interest:
        return None
    kind = (row.get("primary_type") or "").strip().replace("_", " ").lower()
    if CUISINE.search(interest.casefold()) and supports_food_request(row, interest):
        return "This place is listed as serving the Macedonian cuisine you asked for."
    if kind in ("cafe", "coffee shop", "coffeehouse", "coffee") and interest.casefold() in (
            "cafe", "cafes", "café", "cafés", "coffee", "coffee shops"):
        return "You asked for cafés, and this stop is listed as a coffee spot."
    categories = row.get("categories") or []
    if isinstance(categories, str):
        categories = categories.split("|")
    if kind and kind not in ("other", "unknown", "yes") and any(
            str(c).strip().casefold() == interest.casefold() for c in categories):
        return f"This {kind} is listed under {interest.lower()}, one of your interests."
    return f"MapOut matched this stop to your interest in “{interest}”."


def explain_day(day):
    for stop in day["attractions"]:
        reason = explain_stop(stop)
        if reason:
            stop["recommendation_reason"] = reason
