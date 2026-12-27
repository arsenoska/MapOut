"""Rank attractions using categories and keywords without AI."""

import re

from src.dataset.validator import valid_categories

from src.recommendation.attraction_rules import (
    get_specific_interest_rules,
    matches_specific_interest,
    normalize_type,
)

from src.recommendation.preference_filter import contains_term

from src.recommendation.shared_pipeline import (
    run_recommendation_pipeline
)


# Common words that do not describe travel interests.
STOP_WORDS = set(
    "a an the i me my we our to of in on at for from "
    "with and or is are be that this it some something "
    "somewhere place places would like want enjoy love "
    "prefer visit see explore discover experience find go".split()
)


# Reuse the categories already supported by MapOut.
CATEGORIES = {
    name.casefold()
    for name in valid_categories
}


# Fixed vocabulary for traditional category matching.
KEYWORDS = {
    "history": (
        "historical heritage ancient medieval fortress "
        "castle monument architecture ruins"
    ),
    "culture": (
        "cultural heritage traditional religion religious "
        "church monastery mosque village"
    ),
    "nature": (
        "natural landscape lake river waterfall mountain "
        "forest scenery wildlife cave"
    ),
    "adventure": (
        "hiking hike trail climbing trekking outdoor "
        "sports exploration"
    ),
    "food": (
        "restaurant cuisine dining gastronomy meal "
        "cafe bakery traditional"
    ),
    "relaxation": (
        "relax relaxing peaceful quiet rest scenic calm spa"
    ),
    "art": (
        "artistic gallery painting exhibition sculpture crafts"
    ),
    "entertainment": (
        "nightlife recreation festival leisure amusement fun"
    ),
    "museum": (
        "exhibition collection artefact artifact "
        "educational display"
    ),
    "beach": (
        "swimming swim sunbathing lakeshore waterfront"
    ),
    "shopping": (
        "shop market bazaar souvenir craft handicraft"
    ),
    "archaeology": (
        "archaeological excavation ancient civilization "
        "civilisation ruins"
    ),
    "family": (
        "children child kids recreation playground"
    ),
    "literature": (
        "literary poetry poet writer author book library"
    ),
    "music": (
        "musical musician concert performance"
    ),
}


def tokenize(text):
    """Extract meaningful words and normalize common plurals."""

    words = set()

    for word in re.findall(
        r"[^\W_]+",
        str(text or "").casefold()
    ):

        if word in STOP_WORDS:
            continue

        if len(word) > 4 and word.endswith("ies"):
            word = word[:-3] + "y"

        elif word.endswith(
            ("ches", "shes", "xes", "sses", "zes")
        ):
            word = word[:-2]

        elif (
            len(word) > 3
            and word.endswith("s")
            and not word.endswith(("ss", "us", "is"))
        ):
            word = word[:-1]

        words.add(word)

    return words


# Prepare the vocabulary once instead of repeating
# the same processing for every attraction.
VOCABULARY = {
    key: tokenize(value)
    for key, value in KEYWORDS.items()
}


def prepare_attraction(item):
    """Prepare attraction information for keyword matching."""

    categories = item.get("categories", "")

    if isinstance(categories, str):
        categories = categories.split("|")

    categories = {
        category.strip().casefold()
        for category in categories
    }

    fields = (
        "name",
        "name_local",
        "city",
        "region",
        "type",
        "subcategory"
    )

    metadata = tokenize(
        " ".join(
            str(item.get(key) or "")
            for key in fields
        )
    )

    metadata.update(
        tokenize(
            normalize_type(item.get("primary_type"))
        )
    )

    metadata.update(
        tokenize(" ".join(categories))
    )

    vocabulary = set()

    for category in categories:
        vocabulary.update(
            VOCABULARY.get(category, set())
        )

    description = tokenize(
        item.get("description")
    )

    return categories, metadata, description, vocabulary


def calculate_baseline_rankings(attractions, interests):
    """Calculate deterministic relevance for each interest."""

    prepared = [
        prepare_attraction(item)
        for item in attractions
    ]

    rankings = {}

    for interest in dict.fromkeys(interests):

        query = interest.strip().casefold()
        words = tokenize(query)

        specific = bool(
            get_specific_interest_rules(interest)
        )

        ranked = []

        for item, fields in zip(attractions, prepared):

            categories, metadata, description, vocabulary = fields

            # Apply the same specific attraction requirements
            # used by the AI recommender.
            valid = matches_specific_interest(
                item,
                interest
            )

            score = 0.0

            # Exact category matching from the original baseline.
            if valid and query in CATEGORIES:

                score = float(query in categories)

            elif valid and words:

                # Each keyword contributes its strongest match.
                points = sum(
                    100 if word in metadata else
                    85 if word in description else
                    75 if word in vocabulary else 0
                    for word in words
                )

                score = points / (100 * len(words))

                # Give additional importance to complete phrases.
                if (
                    len(words) > 1
                    and contains_term(
                        item.get("description", ""),
                        query
                    )
                ):
                    score = max(score, 0.95)

                # Recognize confirmed attraction type matches.
                if specific:
                    score = max(score, 0.65)

            # Preserve compatibility with the shared ranking logic.
            ranked.append({
                **item,
                "_neural_score": 0.0,
                "_symbolic_score": score,
                "_baseline_score": score,
                "_hybrid_score": score,
                "_specific_interest_match": valid,
            })

        # Equal scores preserve the original dataset order.
        ranked.sort(
            key=lambda item: item["_baseline_score"],
            reverse=True
        )

        rankings[interest] = ranked

    return rankings


def recommend_attractions_baseline(
    attractions,
    user_interests,
    min_relevance=0.65
):
    """Generate recommendations without neural embeddings."""

    return run_recommendation_pipeline(
        attractions,
        user_interests,
        calculate_baseline_rankings,
        min_relevance
    )