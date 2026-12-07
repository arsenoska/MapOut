import re
from difflib import SequenceMatcher


EXCLUSION_RULES = {
    "hiking": {
        "hiking", "hike", "trail", "trekking", "trek"
    },
    "climbing": {
        "climbing", "climb", "mountaineering"
    },
    "religious buildings": {
        "religious building", "religious buildings",
        "religious site", "religious sites",
        "church", "churches", "cathedral", "chapel",
        "monastery", "monasteries", "mosque",
        "mosques", "tekke", "temple", "synagogue",
        "basilica"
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
        "ski", "skiing", "ski resort", "ski centre",
        "ski center"
    },
    "restaurants": {
        "restaurant", "restaurants"
    },
    "beaches": {
        "beach", "beaches"
    },
    "shopping": {
        "shopping", "market", "markets", "bazaar",
        "bazaars", "mall", "shopping centre",
        "shopping center"
    },
    "nightlife": {
        "nightclub", "nightclubs", "nightlife", "disco"
    },
    "paragliding": {
        "paragliding", "paraglider"
    },
    "amusement parks": {
        "amusement park", "amusement parks",
        "theme park", "theme parks",
        "amusement or theme park", "luna park",
        "funfair"
    },
    "water parks": {
        "water park", "water parks",
        "aquapark", "aqua park"
    },
    "aquariums": {
        "aquarium", "aquariums"
    },
    "zoos": {
        "zoo", "zoos", "zoological park"
    },
    "libraries": {
        "library", "libraries"
    },
    "galleries": {
        "gallery", "galleries",
        "art gallery", "art galleries"
    },
    "theatres": {
        "theatre", "theatres", "theater", "theaters"
    },
    "fortresses": {
        "fortress", "fortresses", "castle", "castles"
    },
    "waterfalls": {
        "waterfall", "waterfalls"
    },
    "caves": {
        "cave", "caves"
    },
    "archaeological sites": {
        "archaeological site", "archaeological sites",
        "archaeological ruins", "archaeology"
    },
    "cafes": {
        "cafe", "cafes", "café", "cafés",
        "coffee shop", "coffee shops"
    },
    "playgrounds": {
        "playground", "playgrounds",
        "indoor play centre", "indoor play center"
    },
    "monuments": {
        "monument", "monuments"
    }
}


FUZZY_THRESHOLD = 0.85
AMBIGUITY_MARGIN = 0.08


def normalize_text(text):
    """Normalize text and structured type identifiers."""

    if text is None:
        return ""

    if isinstance(text, (list, tuple, set)):
        text = " ".join(str(item) for item in text)

    text = str(text).lower().strip()

    # Convert structured identifiers into readable terms.
    text = re.sub(r"[_/|\-]+", " ", text)

    # Remove unnecessary whitespace.
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def contains_term(text, term):
    """Check whether a complete term appears in text."""

    text = normalize_text(text)
    term = normalize_text(term)

    if not term:
        return False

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

    # Prioritize exact rule names.
    if preference in EXCLUSION_RULES:
        return preference

    # Match alternative expressions.
    for rule, terms in EXCLUSION_RULES.items():

        if rule == "religious buildings":
            continue

        if preference in terms:
            return rule

    # Match general religious-building expressions.
    if preference in EXCLUSION_RULES["religious buildings"]:
        return "religious buildings"

    # Avoid fuzzy matching short or multi-word preferences.
    if len(preference) < 5 or len(preference.split()) != 1:
        return None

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

    # Accept only strong, unambiguous matches.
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


def build_exclusion_text(attraction):
    """Build identifying text from attraction metadata."""

    fields = (
        "name",
        "name_local",
        "categories",
        "primary_type",
        "type",
        "subcategory"
    )

    values = [
        normalize_text(attraction.get(field, ""))
        for field in fields
    ]

    return " ".join(
        value for value in values if value
    )


# Match explicit access requirements, not incidental mentions of hiking.
HIKING_ACCESS_PATTERNS = (
    r"\b(?:reached|accessible|accessed) (?:only )?(?:on foot via|by|via) (?:a |the |marked )?(?:mountain |hiking )?trails?\b",
    r"\b(?:full day|half day) hike\b",
    r"\b(?:reached|accessible|accessed) (?:only )?on foot (?:from|along|via|through) (?:the |a )?(?:park |mountain |hiking )?trails?\b",
    r"\b(?:day hike|multi day hike|trekking) (?:destination|goal|objective)\b",
    r"\b(?:requires?|requiring) (?:a |an )?(?:long |short |strenuous )?(?:hike|hiking|trek)\b",
    r"\b(?:hiking|trekking) (?:goal|destination|objective)\b",
    r"\b(?:reached|accessible|accessed) (?:only )?by (?:a |an )?(?:[\w]+ ){0,6}(?:hike|trek)\b",
)


def requires_hiking(attraction):
    description = normalize_text(attraction.get("description", ""))
    return any(re.search(pattern, description) for pattern in HIKING_ACCESS_PATTERNS)


def get_exclusion_reason(attraction, negative_preferences):
    """Determine whether an attraction should be excluded."""

    attraction_text = build_exclusion_text(attraction)

    for preference in negative_preferences:

        if resolve_preference(preference) == "hiking" and requires_hiking(attraction):
            return "hiking"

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
