"""Shared deterministic attraction matching rules."""

import re


# Specific attraction requirements need explicit evidence.
# Broad semantic similarity alone is not sufficient.
SPECIFIC_INTEREST_RULES = {
    "aquarium": {
        "aquarium", "aquariums", "aquaria",
        "public aquarium", "marine aquarium"
    },
    "amusement park": {
        "amusement park", "amusement parks",
        "theme park", "theme parks",
        "funfair", "fun park", "fun parks",
        "lunapark", "luna park"
    },
    "water park": {
        "water park", "water parks",
        "waterpark", "waterparks",
        "aqua park", "aqua parks", "aquapark"
    },
    "zoo": {
        "zoo", "zoos",
        "zoological garden", "zoological park"
    },
    "traditional market": {
        "traditional market", "traditional markets",
        "historic market", "historic markets",
        "old bazaar", "old bazaars"
    },
    "handicrafts": {
        "handicraft", "handicrafts",
        "local crafts", "traditional crafts",
        "artisan crafts", "craft shops"
    },
    "library": {
        "library", "libraries",
        "biblioteka", "biblioteki"
    },
    "literary museum": {
        "literary museum", "literary museums",
        "literature museum", "literature museums",
        "writers museum", "writer museum"
    },
    "museum": {
        "museum", "museums"
    },
    "restaurant": {
        "restaurant", "restaurants",
        "tavern", "taverns",
        "eatery", "eateries"
    },
    "church": {
        "church", "churches",
        "cathedral", "cathedrals",
        "chapel", "chapels"
    },
    "monastery": {
        "monastery", "monasteries"
    },
    "mosque": {
        "mosque", "mosques"
    },
    "beach": {
        "beach", "beaches", "plaža"
    },
    "art gallery": {
        "art gallery", "art galleries",
        "gallery", "galleries"
    },
    "fortress": {
        "fortress", "fortresses",
        "castle", "castles",
        "citadel", "citadels"
    },
    "waterfall": {
        "waterfall", "waterfalls"
    },
    "cave": {
        "cave", "caves", "cavern", "caverns"
    },
    "archaeological site": {
        "archaeological site", "archaeological sites",
        "ancient ruins", "archaeology",
        "archaeological park"
    },
    "ski resort": {
        "ski resort", "ski resorts",
        "ski centre", "ski center",
        "ski area", "ski areas"
    }
}


# Aliases for structured attraction types in the enriched dataset.
TYPE_ALIASES = {
    "amusement_or_theme_park": "amusement park theme park",
    "castle_fortress": "castle fortress",
    "gallery": "art gallery",
    "archaeological_site": "archaeological site",
    "ruins": "ancient ruins",
    "water_park": "water park",
    "ski_resort": "ski resort",
}


def normalize_type(value):
    """Convert structured type identifiers into readable phrases."""

    value = str(value or "").strip().lower()

    if value == "unknown":
        return ""

    return TYPE_ALIASES.get(
        value,
        value.replace("_", " ")
    )


def contains_term(text, term):
    """Check for a complete word or phrase."""

    return re.search(
        r"(?<!\w)" + re.escape(term) + r"(?!\w)",
        text,
        flags=re.IGNORECASE
    ) is not None


def get_specific_interest_rules(interest):
    """Identify recognizable specific attraction requirements."""

    interest = interest.lower().strip()

    literary = any(
        contains_term(interest, term)
        for term in SPECIFIC_INTEREST_RULES["literary museum"]
    )

    return [
        terms
        for key, terms in SPECIFIC_INTEREST_RULES.items()
        if not (literary and key == "museum")
        if any(
            contains_term(interest, term)
            for term in terms
        )
    ]


def matches_specific_interest(attraction, interest):
    """
    Check whether an attraction contains evidence
    for a specific requested attraction type.

    General interests continue using semantic matching.
    """

    rules = get_specific_interest_rules(interest)

    if not rules:
        return True

    categories = attraction.get("categories", "")

    if isinstance(categories, (list, tuple, set)):
        categories = " ".join(categories)

    # Use identifying fields rather than broad semantic
    # similarity or incidental mentions in descriptions.
    evidence = " ".join([
        str(attraction.get("name", "")),
        str(categories),
        str(attraction.get("type", "")),
        str(attraction.get("subcategory", "")),
        str(attraction.get("name_local", "")),
        normalize_type(attraction.get("primary_type", ""))
    ]).lower()

    def matches_rule(terms):

        if terms == SPECIFIC_INTEREST_RULES["traditional market"]:

            return any(
                contains_term(evidence, term)
                for term in (
                    "bazaar",
                    "bazaars",
                    "traditional market",
                    "historic market",
                    "čaršija",
                    "carsija",
                    "bezisten"
                )
            )

        if terms == SPECIFIC_INTEREST_RULES["handicrafts"]:

            # Require identifying evidence or explicit craft activity.
            if any(
                contains_term(evidence, term)
                for term in (
                    "handicraft",
                    "handicrafts",
                    "handmade",
                    "craft shop",
                    "craft shops",
                    "artisan",
                    "craft workshop"
                )
            ):
                return True

            description = str(
                attraction.get("description", "") or ""
            ).lower()

            return any(
                contains_term(description, term)
                for term in (
                    "craft shops",
                    "local crafts",
                    "traditional crafts",
                    "handicrafts",
                    "handmade paper",
                    "woodwork"
                )
            )

        if terms == SPECIFIC_INTEREST_RULES["literary museum"]:

            if any(
                contains_term(evidence, term)
                for term in terms
            ):
                return True

            return (
                contains_term(evidence, "museum")
                and contains_term(evidence, "literature")
            )

        return any(
            contains_term(evidence, term)
            for term in terms
        )

    return all(
        matches_rule(terms)
        for terms in rules
    )
