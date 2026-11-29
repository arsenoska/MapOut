
import re
from difflib import SequenceMatcher


EXCLUSION_RULES = {
    "hiking": {
        "hiking", "hike", "trail", "trekking", "trek"
    },
    "climbing": {
        "climbing", "climb", "mountaineering"
    },
    "churches": {
        "church", "churches", "cathedral", "chapel"
    },
    "monasteries": {
        "monastery", "monasteries"
    },
    "mosques": {
        "mosque", "mosques"
    },
    "museums": {
        "museum", "museums"
    },
    "skiing": {
        "ski", "skiing", "ski resort", "ski centre"
    },
    "restaurants": {
        "restaurant", "restaurants"
    },
    "beaches": {
        "beach", "beaches"
    },
    "shopping": {
        "shopping", "market", "bazaar", "mall"
    },
    "nightlife": {
        "nightclub", "nightclubs", "nightlife", "disco"
    },
    "paragliding": {
        "paragliding", "paraglider"
    }
}


FUZZY_THRESHOLD = 0.85
AMBIGUITY_MARGIN = 0.08


def normalize_text(text):
    """Normalize text for consistent comparison."""

    return str(text).lower().strip()


def contains_term(text, term):
    """Check whether a complete term appears in text."""

    return bool(
        re.search(
            r"\b" + re.escape(term) + r"\b",
            text
        )
    )


def resolve_preference(preference):
    """Resolve exact matches and likely spelling mistakes."""

    preference = normalize_text(preference)

    if not preference:
        return None

    # First attempt exact matching.
    for rule, terms in EXCLUSION_RULES.items():

        if preference == rule or preference in terms:
            return rule

    # Avoid fuzzy matching short or multi-word preferences.
    if len(preference) < 5 or len(preference.split()) != 1:
        return None

    # Compare the preference against known exclusion terms.
    candidates = []

    for rule, terms in EXCLUSION_RULES.items():

        similarity = max(
            SequenceMatcher(
                None,
                preference,
                term
            ).ratio()
            for term in terms | {rule}
        )

        candidates.append((rule, similarity))

    candidates.sort(
        key=lambda item: item[1],
        reverse=True
    )

    best_rule, best_score = candidates[0]

    second_score = (
        candidates[1][1]
        if len(candidates) > 1
        else 0.0
    )

    # Accept only sufficiently strong, unambiguous matches.
    if (
        best_score >= FUZZY_THRESHOLD
        and best_score - second_score >= AMBIGUITY_MARGIN
    ):
        return best_rule

    return None


def get_exclusion_terms(preference):
    """Return exclusion terms for a user preference."""

    preference = normalize_text(preference)

    resolved = resolve_preference(preference)

    if resolved is not None:
        return EXCLUSION_RULES[resolved]

    # Preserve literal matching for unknown preferences.
    return {preference} if preference else set()


def get_exclusion_reason(attraction, negative_preferences):
    """Determine whether an attraction should be excluded."""

    name = normalize_text(
        attraction.get("name", "")
    )

    categories = normalize_text(
        attraction.get("categories", "")
    )

    attraction_text = f"{name} {categories}"

    for preference in negative_preferences:

        terms = get_exclusion_terms(preference)

        for term in sorted(terms):

            if contains_term(attraction_text, term):

                resolved = resolve_preference(preference)

                if resolved is not None:
                    return resolved

                return preference

    return None


def filter_attractions(attractions, negative_preferences):
    """Separate allowed and excluded attractions."""

    allowed = []
    excluded = []

    for attraction in attractions:

        reason = get_exclusion_reason(
            attraction,
            negative_preferences
        )

        if reason is not None:

            item = attraction.copy()

            item["_exclusion_reason"] = reason

            excluded.append(item)

        else:

            allowed.append(attraction)

    return allowed, excluded
